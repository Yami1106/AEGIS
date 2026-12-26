"""
Gradual heading recovery (wh_gov) paired development evaluation (Plots/medium_payload/V4_heading_recovery_protocol.md).
Archive interpreter only for flights.
    <aerial-contact python> Code/paper/v4i_hdg.py run [--workers 12]
    python Code/paper/v4i_hdg.py report
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v4i_common as C  # noqa: E402
import v4i_manifest as MF  # noqa: E402
import v4i_m3 as M  # noqa: E402  (mission set, scoring row, CONDS)

H = C.H
EXP = "v4i_ac/hdg"
SEEDS = (315, 316, 317, 318, 319)
WH_GOV = dict(wind_heading_r=dict(governor_deg=60.0))
OUT = C.H.ROOT / "Plots" / "medium_payload"


def jobs():
    out = []
    for key, v4i in (("v4", dict(instr=True)), ("whgov", dict(WH_GOV, instr=True))):
        out += C.jobs(EXP, key, M.COND5, seeds=SEEDS, loads=M.LOADS5, v4i=v4i)
        out += C.jobs(EXP, key, ("nominal_g3",), seeds=SEEDS, loads=(0.4, 0.5), v4i=v4i)
        out += C.jobs(EXP, key, ("nopayload",), seeds=SEEDS, v4i=v4i)
    return out


def report():
    from scipy.stats import wilcoxon
    M.EXP = EXP
    ks = M.mission_keys(SEEDS)
    V = [M.row("v4", *k) for k in ks]
    W = [M.row("whgov", *k) for k in ks]
    w, lo, p = C.mcnemar(V, W)
    d, dl, du = C.cluster_boot(V, W)
    sel = lambda R, ls: [r for r in R if r["load"] in ls]  # noqa: E731
    hv, hw = sel(V, (0.4, 0.5)), sel(W, (0.4, 0.5))
    mv, mw = sel(V, (0.2, 0.3, 0.4)), sel(W, (0.2, 0.3, 0.4))
    hd = C.cluster_boot(hv, hw); md_ = C.cluster_boot(mv, mw)
    med = lambda R, f: float(np.nanmedian([r.get(f, np.nan) for r in R]))  # noqa: E731
    mean = lambda R, f: float(np.nanmean([r.get(f, np.nan) for r in R]))  # noqa: E731
    both = [(a, b) for a, b in zip(V, W) if a["c"] and b["c"]]
    res = dict(n=len(ks), v4=sum(r["d"] for r in V), whgov=sum(r["d"] for r in W), wins=w, losses=lo, p=p, boot=(d, dl, du),
               per_mass={str(l): (sum(r["d"] for r in V if r["load"] == l), sum(r["d"] for r in W if r["load"] == l)) for l in M.LOADS5},
               heavy=(sum(r["d"] for r in hv), sum(r["d"] for r in hw)), heavy_boot=hd, medium=(sum(r["d"] for r in mv), sum(r["d"] for r in mw)),
               medium_boot=md_, medium_mcnemar=C.mcnemar(mv, mw),
               per_cond={cn: (sum(r["d"] for r in V if r["cond"] == cn), sum(r["d"] for r in W if r["cond"] == cn)) for cn in M.COND5 + ("nominal_g3",)},
               completed=(sum(r["c"] for r in V), sum(r["c"] for r in W)), reach=(sum(r["reach_end"] for r in V), sum(r["reach_end"] for r in W)),
               over=(sum(r["over"] for r in V), sum(r["over"] for r in W)),
               rmse_all=(med(V, "rmse_all"), med(W, "rmse_all")), rmse_both=(med([a for a, _ in both], "rmse"), med([b for _, b in both], "rmse")),
               sat_pre=(mean(V, "sat_pre"), mean(W, "sat_pre")), sat_all=(mean(V, "sat"), mean(W, "sat")),
               energy_both=(med([a for a, _ in both], "energy"), med([b for _, b in both], "energy")),
               dur=(med([a for a, _ in both], "dur"), med([b for _, b in both], "dur")),
               tilt_err=(med(V, "tilt_err_rms"), med(W, "tilt_err_rms")), head_err=(med(V, "head_err_rms"), med(W, "head_err_rms")),
               yaw_sat_time=(med(V, "yaw_sat_time"), med(W, "yaw_sat_time")), yaw_int=(med(V, "yaw_int_abs_mean"), med(W, "yaw_int_abs_mean")),
               yaw_req=(med(V, "yaw_req_rms"), med(W, "yaw_req_rms")), yaw_ach=(med(V, "yaw_ach_rms"), med(W, "yaw_ach_rms")),
               yaw_def=(med(V, "yaw_deficit_rms"), med(W, "yaw_deficit_rms")), t_over60_mean=(mean(V, "t_over60"), mean(W, "t_over60")),
               episodes=dict(v4=(sum(r.get("n_ep", 0) for r in V), sum(r.get("n_rec", 0) for r in V)),
                             whgov=(sum(r.get("n_ep", 0) for r in W), sum(r.get("n_rec", 0) for r in W))))
    for f, key in (("t_over60", "p_over60"), ("n_ep", "p_episodes")):
        a = np.array([r.get(f, np.nan) for r in V], float); b = np.array([r.get(f, np.nan) for r in W], float)
        ok = np.isfinite(a) & np.isfinite(b) & (a != b)
        res[key] = float(wilcoxon(b[ok], a[ok], alternative="less").pvalue) if ok.sum() > 10 else np.nan
    ft = [b["fail_t"] - a["fail_t"] for a, b in zip(V, W) if not a["c"] and not b["c"]]
    res["fail_time_shift_both_failed"] = (len(ft), float(np.median(ft)) if ft else np.nan)
    res["recovered_missions"] = [dict(cond=a["cond"], traj=a["traj"], load=a["load"], seed=a["seed"], v4_episodes=a.get("n_ep"), wh_episodes=b.get("n_ep"))
                                 for a, b in zip(V, W) if b["d"] and not a["d"]]
    res["new_failures"] = [dict(cond=a["cond"], traj=a["traj"], load=a["load"], seed=a["seed"]) for a, b in zip(V, W) if a["d"] and not b["d"]]
    M.EXP = EXP
    nV = [M.row("v4", "nopayload", tr, 0.1, sd) for tr in C.TRAJS for sd in SEEDS]
    nW = [M.row("whgov", "nopayload", tr, 0.1, sd) for tr in C.TRAJS for sd in SEEDS]
    res["nopayload"] = dict(rmse=(med(nV, "rmse"), med(nW, "rmse")), completed=(sum(r["c"] for r in nV), sum(r["c"] for r in nW)))
    a1 = (res["whgov"] - res["v4"] >= 5) and p < 0.05 and dl > 0
    a2 = (res["heavy"][1] >= res["heavy"][0] - 1 and hd[1] > -2 and res["medium"][1] >= res["medium"][0] - 1)
    a3 = (res["completed"][1] >= res["completed"][0] - 3 and res["reach"][1] >= res["reach"][0] - 3 and res["rmse_all"][1] <= 1.05 * res["rmse_all"][0]
          and res["sat_pre"][1] <= res["sat_pre"][0] + 0.5 and res["nopayload"]["rmse"][1] <= 1.05 * res["nopayload"]["rmse"][0]
          and res["nopayload"]["completed"][1] >= res["nopayload"]["completed"][0] - 1 and res["energy_both"][1] <= 1.02 * res["energy_both"][0]
          and res["dur"][1] <= res["dur"][0] + 0.5)
    a4 = res["p_over60"] < 0.05 and res["p_episodes"] < 0.05
    res["criteria"] = dict(A1=a1, A2=a2, A3=a3, A4=a4)
    res["reading"] = ("development-supported" if (a1 and a2 and a3 and a4) else
                      "consistency fix, no delivery evidence" if (a2 and a3 and a4) else "reject" if not (a2 and a3) else "no mechanism evidence, not adopted")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "heading_recovery_results.json").write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps({k: v for k, v in res.items() if k not in ("recovered_missions", "new_failures")}, indent=1, default=lambda x: round(float(x), 4)))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["run", "report"])
    ap.add_argument("--workers", type=int, default=12)
    a = ap.parse_args()
    if a.what == "report":
        report()
        return
    if "aerial-contact" not in sys.executable:
        raise SystemExit("archive interpreter only")
    J = jobs()
    MF.verify_jobs(J)
    H.run_jobs(J, a.workers, "v4i_hdg")


if __name__ == "__main__":
    main()
# Cups_Y1106
