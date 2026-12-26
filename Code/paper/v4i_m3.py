"""
M3 larger paired development evaluation (Plots/v4_internal/V4_M3_protocol.md). Archive interpreter only (aerial-contact venv).
    <aerial-contact python> Code/paper/v4i_m3.py stage1|stage2 [--workers 12]
    python Code/paper/v4i_m3.py report [--stage 1|2]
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
EXP = "v4i_ac/m3"
C.CONDS.update({"nominal_g1": (1.0, lambda r: {}), "cross": (1.0, lambda r: dict(steady=[0.0, 2.0, 0.0])),
                "nominal_g3": (3.0, lambda r: {})})
LOADS5 = (0.1, 0.2, 0.3, 0.4, 0.5)
COND5 = ("nominal", "torque_const", "torque_osc", "combined", "cross", "nominal_g1")
STAGES = {1: (300, 301, 302, 303, 304), 2: (315, 316, 317, 318, 319)}
M3 = dict(yaw_int=dict(ti=0.5, aw=True))


def jobs(seeds):
    out = []
    for key, v4i in (("v4", dict(instr=True)), ("m3", dict(M3, instr=True))):
        out += C.jobs(EXP, key, COND5, seeds=seeds, loads=LOADS5, v4i=v4i)
        out += C.jobs(EXP, key, ("nominal_g3",), seeds=seeds, loads=(0.4, 0.5), v4i=v4i)
        out += C.jobs(EXP, key, ("nopayload",), seeds=seeds, v4i=v4i)
    return out


def mission_keys(seeds):
    ks = [(cn, tr, l, sd) for cn in COND5 for tr in C.TRAJS for l in LOADS5 for sd in seeds]
    ks += [("nominal_g3", tr, l, sd) for tr in C.TRAJS for l in (0.4, 0.5) for sd in seeds]
    return ks


def row(key, cn, tr, l, sd):
    f = C.path_of(EXP, key, cn, tr, l, sd)
    r = C.score_file(f, key, cn, tr, l, sd)
    with np.load(f, allow_pickle=False) as z:
        r["energy"] = float(z["energy"]) if "energy" in z else np.nan
        X = {c: z["v4i_log"][:, i] for i, c in enumerate([str(c) for c in z["v4i_cols"]])} if "v4i_log" in z and len(z["v4i_log"]) else None
    if X is not None:
        r.update(A.heading_metrics(X, r["fail_t"]))
        t = X["t"]
        end = min(t[-1], r["fail_t"] if np.isfinite(r["fail_t"]) else 1e9)
        L = np.load(f)["log"]
        pre = L[:, 0] <= end
        r["sat_pre"] = float(np.mean(L[pre, 8] > 0.999)) * 100 if pre.any() else np.nan
    return r


def report(stage):
    seeds = STAGES[1] if stage == 1 else STAGES[1] + STAGES[2]
    from scipy.stats import wilcoxon, binomtest
    ks = mission_keys(seeds)
    V = [row("v4", *k) for k in ks]
    M = [row("m3", *k) for k in ks]
    w, lo, p = C.mcnemar(V, M)
    d, dl, du = C.cluster_boot(V, M)
    heavy = [(a, b) for a, b in zip(V, M) if a["load"] >= 0.4]
    hd, hl, hu = C.cluster_boot([a for a, _ in heavy], [b for _, b in heavy])
    cls = {"light": (0.1, 0.2), "medium": (0.3,), "heavy": (0.4, 0.5)}
    res = dict(stage=stage, n=len(ks), v4=sum(r["d"] for r in V), m3=sum(r["d"] for r in M), wins=w, losses=lo, p=p, boot=(d, dl, du),
               heavy=(sum(a["d"] for a, _ in heavy), sum(b["d"] for _, b in heavy)), heavy_boot=(hd, hl, hu),
               per_class={c: (sum(r["d"] for r in V if r["load"] in ls), sum(r["d"] for r in M if r["load"] in ls)) for c, ls in cls.items()},
               per_cond={cn: (sum(r["d"] for r in V if r["cond"] == cn), sum(r["d"] for r in M if r["cond"] == cn)) for cn in COND5 + ("nominal_g3",)},
               completed=(sum(r["c"] for r in V), sum(r["c"] for r in M)), reach=(sum(r["reach_end"] for r in V), sum(r["reach_end"] for r in M)),
               over=(sum(r["over"] for r in V), sum(r["over"] for r in M)))
    med = lambda R, f: float(np.nanmedian([r.get(f, np.nan) for r in R]))  # noqa: E731
    mean = lambda R, f: float(np.nanmean([r.get(f, np.nan) for r in R]))  # noqa: E731
    both = [(a, b) for a, b in zip(V, M) if a["c"] and b["c"]]
    res.update(rmse_all=(med(V, "rmse_all"), med(M, "rmse_all")), rmse_both=(med([a for a, _ in both], "rmse"), med([b for _, b in both], "rmse")),
               sat_pre=(mean(V, "sat_pre"), mean(M, "sat_pre")), sat_all=(mean(V, "sat"), mean(M, "sat")),
               energy_both=(med([a for a, _ in both], "energy"), med([b for _, b in both], "energy")),
               dur=(med([a for a, _ in both], "dur"), med([b for _, b in both], "dur")),
               tilt_err=(med(V, "tilt_err_rms"), med(M, "tilt_err_rms")), head_err=(med(V, "head_err_rms"), med(M, "head_err_rms")),
               yaw_sat_time=(med(V, "yaw_sat_time"), med(M, "yaw_sat_time")), yaw_int=(med(V, "yaw_int_abs_mean"), med(M, "yaw_int_abs_mean")),
               yaw_req=(med(V, "yaw_req_rms"), med(M, "yaw_req_rms")), yaw_ach=(med(V, "yaw_ach_rms"), med(M, "yaw_ach_rms")),
               yaw_def=(med(V, "yaw_deficit_rms"), med(M, "yaw_deficit_rms")), t_over60=(med(V, "t_over60"), med(M, "t_over60")))
    for f, key in (("yaw_int_abs_mean", "p_yaw_int"), ("t_over60", "p_over60")):
        a = np.array([r.get(f, np.nan) for r in V]); b = np.array([r.get(f, np.nan) for r in M])
        ok = np.isfinite(a) & np.isfinite(b) & (a != b)
        res[key] = float(wilcoxon(b[ok], a[ok], alternative="less").pvalue) if ok.sum() > 10 else np.nan
    ev = [(sum(r.get("n_ep", 0) for r in R), sum(r.get("n_rec", 0) for r in R)) for R in (V, M)]
    res["episodes"] = dict(v4=ev[0], m3=ev[1])
    ft = [b["fail_t"] - a["fail_t"] for a, b in zip(V, M) if not a["c"] and not b["c"]]
    res["fail_time_shift_both_failed"] = (len(ft), float(np.median(ft)) if ft else np.nan)
    rec = [(a, b) for a, b in zip(V, M) if b["d"] and not a["d"]]
    res["recovered_missions"] = [dict(cond=a["cond"], traj=a["traj"], load=a["load"], seed=a["seed"], v4_episodes=a.get("n_ep"), m3_episodes=b.get("n_ep"),
                                      m3_recovered_eps=b.get("n_rec")) for a, b in rec]
    nV = [row("v4", "nopayload", tr, 0.1, sd) for tr in C.TRAJS for sd in seeds]
    nM = [row("m3", "nopayload", tr, 0.1, sd) for tr in C.TRAJS for sd in seeds]
    res["nopayload"] = dict(rmse=(med(nV, "rmse"), med(nM, "rmse")), completed=(sum(r["c"] for r in nV), sum(r["c"] for r in nM)))
    a1 = (res["m3"] - res["v4"] >= 10) and p < 0.05 and dl > 0
    a2 = res["heavy"][1] >= res["heavy"][0] - 2 and hl > -2
    a3 = (res["completed"][1] >= res["completed"][0] - 5 and res["reach"][1] >= res["reach"][0] - 5 and res["rmse_all"][1] <= 1.05 * res["rmse_all"][0]
          and res["sat_pre"][1] <= res["sat_pre"][0] + 0.5 and res["nopayload"]["rmse"][1] <= 1.05 * res["nopayload"]["rmse"][0]
          and res["nopayload"]["completed"][1] >= res["nopayload"]["completed"][0] - 1 and res["energy_both"][1] <= 1.02 * res["energy_both"][0]
          and res["dur"][1] <= res["dur"][0] + 0.5)
    a4 = res["p_yaw_int"] < 0.05 and res["p_over60"] < 0.05
    res["criteria"] = dict(A1=a1, A2=a2, A3=a3, A4=a4)
    res["early_reject"] = (res["m3"] - res["v4"] <= -8) or (res["heavy"][1] - res["heavy"][0] <= -5)
    (C.PLOTS / f"m3_large_stage{stage}.json").write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps({k: v for k, v in res.items() if k != "recovered_missions"}, indent=1, default=lambda x: round(float(x), 4)))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["stage1", "stage2", "report"])
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--stage", type=int, default=2)
    a = ap.parse_args()
    if a.what == "report":
        report(a.stage)
        return
    if "aerial-contact" not in sys.executable:
        raise SystemExit(f"M3 evaluation runs only in the aerial-contact interpreter, not {sys.executable}")
    J = jobs(STAGES[1 if a.what == "stage1" else 2])
    MF.verify_jobs(J)
    H.run_jobs(J, a.workers, f"v4i_m3_{a.what}")


if __name__ == "__main__":
    main()
# Cups_Y1106
