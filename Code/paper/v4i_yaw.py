"""
Yaw-authority study and arm-yaw feasibility (Plots/v4_internal/V4_yaw_study_protocol.md). Archive interpreter only.
    <aerial-contact python> Code/paper/v4i_yaw.py run [--workers 8]
    python Code/paper/v4i_yaw.py report
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v4i_common as C  # noqa: E402
import v4i_analyze as A  # noqa: E402
import v4i_manifest as MF  # noqa: E402

H = C.H
EXP = "v4i_ac/yaw"
C.CONDS.setdefault("cross", (1.0, lambda r: dict(steady=[0.0, 2.0, 0.0])))
SEEDS, LOADS, CONDS = (305, 306, 307, 308, 309), (0.1, 0.4, 0.5), ("nominal", "cross")
VARIANTS = {
    "v4": dict(instr=True),
    "m1": dict(mc_frame="body", instr=True),
    "m3": dict(yaw_int=dict(ti=0.5, aw=True), instr=True),
    "wh_slow": dict(wind_heading_r=dict(tau=3.0, rate_deg=20.0), instr=True),
    "wh_hold": dict(wind_heading_r=dict(hold=True, hyst=0.5), instr=True),
    "wh_gov": dict(wind_heading_r=dict(governor_deg=60.0), instr=True),
    "wh_off": dict(instr=True),                                           # declared NON-V4 arm: pert without 'wind_heading'
    "arm_yaw": dict(arm_yaw={}, instr=True),
    "arm_yaw_d": dict(arm_yaw={}, yaw_damp=True, instr=True),
}


def jobs():
    out, non = [], []
    for k, v in VARIANTS.items():
        J = C.jobs(EXP, k, CONDS, seeds=SEEDS, loads=LOADS, v4i=v)
        if k == "wh_off":
            J = [j[:7] + ({kk: vv for kk, vv in j[7].items() if kk != "wind_heading"},) + j[8:] for j in J]
            non += J
        else:
            out += J
    return out, non


def row(k, cn, tr, l, sd):
    f = C.path_of(EXP, k, cn, tr, l, sd)
    r = C.score_file(f, k, cn, tr, l, sd)
    z = np.load(f, allow_pickle=False)
    r["energy"] = float(z["energy"]) if "energy" in z else np.nan
    X = {c: z["v4i_log"][:, i] for i, c in enumerate([str(c) for c in z["v4i_cols"]])}
    r.update(A.heading_metrics(X, r["fail_t"]))
    r.update(A.yaw_budget(X, r["fail_t"]))
    t = X["t"]
    w = (t > 5.2) & (t < min(t[-1], r["fail_t"] if np.isfinite(r["fail_t"]) else 1e9))
    r["q1_range_deg"] = float(np.degrees(np.ptp(X["qr1"][w]))) if w.any() else np.nan
    r["q1_err_max_deg"] = float(np.degrees(np.max(np.abs(X["q1"][w] - X["qr1"][w])))) if w.any() else np.nan
    r["servo1_tau_max"] = float(np.max(np.abs(6.0 * (X["qr1"][w] - X["q1"][w])))) if w.any() else np.nan
    return r


def report():
    from scipy.stats import wilcoxon
    keys = [(cn, tr, l, sd) for cn in CONDS for tr in C.TRAJS for l in LOADS for sd in SEEDS]
    T = {k: [row(k, *m) for m in keys] for k in VARIANTS}
    V = T["v4"]
    out = {}
    med = lambda R, f: float(np.nanmedian([r.get(f, np.nan) for r in R]))  # noqa: E731
    for k, R in T.items():
        o = dict(d=sum(r["d"] for r in R), light=sum(r["d"] for r in R if r["load"] == 0.1), heavy=sum(r["d"] for r in R if r["load"] >= 0.4),
                 c=sum(r["c"] for r in R), over=sum(r["over"] for r in R))
        if k != "v4":
            w, lo, p = C.mcnemar(V, R)
            o.update(wins=w, losses=lo, p=p)
        for f in ("t_over60", "head_err_rms", "yaw_sat_time", "yaw_int_abs_mean", "yaw_req_rms", "yaw_ach_rms", "Mwv_rms", "infeasible_share",
                  "misalign_med_strong", "tilt_err_rms", "rmse_all", "peak", "energy", "q1_range_deg", "q1_err_max_deg", "servo1_tau_max", "Mh_z_rms"):
            o[f] = med(R, f)
        o["episodes"] = (sum(r.get("n_ep", 0) for r in R), sum(r.get("n_rec", 0) for r in R))
        if k != "v4":
            for f in ("t_over60", "Mwv_rms"):
                a = np.array([r.get(f, np.nan) for r in V]); b = np.array([r.get(f, np.nan) for r in R])
                ok = np.isfinite(a) & np.isfinite(b) & (a != b)
                o[f"p_{f}_lower"] = float(wilcoxon(b[ok], a[ok], alternative="less").pvalue) if ok.sum() > 10 else np.nan
        out[k] = o
    ay = out["arm_yaw"]
    arm_stop = dict(heavy=ay["heavy"] <= out["v4"]["heavy"] - 3, light=ay["light"] <= out["v4"]["light"] - 3,
                    wind_moment_not_lower=not (ay["Mwv_rms"] < out["v4"]["Mwv_rms"]), payload_peak=ay["peak"] > out["v4"]["peak"] + 0.05,
                    servo=max(r["servo1_tau_max"] for r in T["arm_yaw"]) >= 3.0 or max(r["q1_err_max_deg"] for r in T["arm_yaw"]) > 20)
    out["arm_yaw_stop"] = arm_stop
    out["arm_yaw_feasible"] = not any(arm_stop.values())
    elig = {k: (out[k].get("p_t_over60_lower", 1) < 0.05 and out[k]["heavy"] >= out["v4"]["heavy"] and out[k]["light"] > out["v4"]["light"] - 3)
            for k in ("wh_slow", "wh_hold", "wh_gov")}
    out["heading_candidates_eligible"] = elig
    ok = [k for k, e in elig.items() if e]
    out["heading_candidate"] = max(ok, key=lambda k: out[k]["heavy"]) if ok else None
    (C.PLOTS / "yaw_study.json").write_text(json.dumps(out, indent=1, default=float))
    for k, o in out.items():
        print(k, json.dumps(o, default=lambda x: round(float(x), 3)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["run", "report"])
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    if a.what == "report":
        report()
        return
    if "aerial-contact" not in sys.executable:
        raise SystemExit("archive interpreter only")
    J, Non = jobs()
    MF.verify_jobs(J)
    MF.verify_jobs(Non, allow_missing=("wind_heading",))
    H.run_jobs(J + Non, a.workers, "v4i_yaw")


if __name__ == "__main__":
    main()
# Cups_Y1106
