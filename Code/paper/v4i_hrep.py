"""
Independent pre-registered replication of gradual heading recovery (Plots/medium_payload/heading_replication_protocol.md).
Archive interpreter only for flights.
    <aerial-contact python> Code/paper/v4i_hrep.py run [--workers 6]
    python Code/paper/v4i_hrep.py report
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v4i_common as C  # noqa: E402
import v4i_manifest as MF  # noqa: E402
import v4i_m3 as M  # noqa: E402

H = C.H
EXP = "v4i_ac/hrep"
SEEDS = tuple(range(360, 400)) + tuple(range(1100, 1120))
GATE_SEEDS = tuple(range(360, 380))
CONDS = ("nominal", "torque_const", "torque_osc", "combined")          # gusts x2
WH_GOV = dict(wind_heading_r=dict(governor_deg=60.0))
OUT = H.ROOT / "Plots" / "medium_payload"


def jobs():
    out = []
    for key, v4i in (("v4", dict(instr=True, every=2)), ("whgov", dict(WH_GOV, instr=True, every=2))):
        out += C.jobs(EXP, key, CONDS, seeds=SEEDS, loads=(0.2, 0.3, 0.4), v4i=v4i)
        out += C.jobs(EXP, key, CONDS, seeds=GATE_SEEDS, loads=(0.1, 0.5), v4i=v4i)
        out += C.jobs(EXP, key, ("nopayload",), seeds=GATE_SEEDS, v4i=v4i)
    return out


def keys(kind):
    if kind == "medium":
        return [(cn, tr, l, sd) for cn in CONDS for tr in C.TRAJS for l in (0.2, 0.3, 0.4) for sd in SEEDS]
    if kind == "gate":
        return [(cn, tr, l, sd) for cn in CONDS for tr in C.TRAJS for l in (0.1, 0.5) for sd in GATE_SEEDS]
    return [("nopayload", tr, 0.1, sd) for tr in C.TRAJS for sd in GATE_SEEDS]


def seed_boot(A_, B_, n=10000, seed=0):
    """paired difference (pp) with flight-seed clusters (all of a seed's missions together)."""
    sd = sorted({a["seed"] for a in A_})
    ix = {s: i for i, s in enumerate(sd)}
    num, den = np.zeros(len(sd)), np.zeros(len(sd))
    for a, b in zip(A_, B_):
        num[ix[a["seed"]]] += float(b["d"]) - float(a["d"]); den[ix[a["seed"]]] += 1
    r = np.random.default_rng(seed)
    bs = np.array([num[p].sum() / den[p].sum() for p in (r.integers(0, len(sd), len(sd)) for _ in range(n))]) * 100
    return float(100 * num.sum() / den.sum()), float(np.percentile(bs, 5)), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def report():
    from scipy.stats import wilcoxon
    M.EXP = EXP
    V = {k: [M.row("v4", *m) for m in keys(k)] for k in ("medium", "gate", "nopay")}
    W = {k: [M.row("whgov", *m) for m in keys(k)] for k in ("medium", "gate", "nopay")}
    est, lo5, lo25, hi975 = seed_boot(V["medium"], W["medium"])
    w, l_, p = C.mcnemar(V["medium"], W["medium"])
    allV, allW = V["medium"] + V["gate"], W["medium"] + W["gate"]
    hv = [r for r in allV if r["load"] >= 0.4]; hw = [r for r in allW if r["load"] >= 0.4]
    h_est, _, h_lo, h_hi = seed_boot(hv, hw)
    o_est, _, o_lo, o_hi = seed_boot(allV, allW)
    med = lambda R, f: float(np.nanmedian([r.get(f, np.nan) for r in R]))  # noqa: E731
    mean = lambda R, f: float(np.nanmean([r.get(f, np.nan) for r in R]))  # noqa: E731
    both = [(a, b) for a, b in zip(allV, allW) if a["c"] and b["c"]]
    res = dict(n_medium=len(V["medium"]), medium=(sum(r["d"] for r in V["medium"]), sum(r["d"] for r in W["medium"])),
               primary=dict(diff_pp=est, one_sided_lower_5pct=lo5, ci95=(lo25, hi975), pass_=bool(lo5 > 0)), mcnemar_medium=(w, l_, p),
               per_mass={str(m): (sum(r["d"] for r in allV if r["load"] == m), sum(r["d"] for r in allW if r["load"] == m),
                                  sum(1 for r in allV if r["load"] == m)) for m in (0.1, 0.2, 0.3, 0.4, 0.5)},
               per_cond={cn: (sum(r["d"] for r in allV if r["cond"] == cn), sum(r["d"] for r in allW if r["cond"] == cn)) for cn in CONDS},
               heavy=(sum(r["d"] for r in hv), sum(r["d"] for r in hw), len(hv)), heavy_diff=(h_est, h_lo, h_hi),
               overall=(sum(r["d"] for r in allV), sum(r["d"] for r in allW), len(allV)), overall_diff=(o_est, o_lo, o_hi),
               completed=(sum(r["c"] for r in allV), sum(r["c"] for r in allW)), reach=(sum(r["reach_end"] for r in allV), sum(r["reach_end"] for r in allW)),
               over=(sum(r["over"] for r in allV), sum(r["over"] for r in allW)),
               rmse_all=(med(allV, "rmse_all"), med(allW, "rmse_all")), rmse_both=(med([a for a, _ in both], "rmse"), med([b for _, b in both], "rmse")),
               sat_pre=(mean(allV, "sat_pre"), mean(allW, "sat_pre")), energy_both=(med([a for a, _ in both], "energy"), med([b for _, b in both], "energy")),
               dur=(med([a for a, _ in both], "dur"), med([b for _, b in both], "dur")), tilt_err=(med(allV, "tilt_err_rms"), med(allW, "tilt_err_rms")),
               head_err=(med(allV, "head_err_rms"), med(allW, "head_err_rms")), yaw_sat_time=(med(allV, "yaw_sat_time"), med(allW, "yaw_sat_time")),
               yaw_req=(med(allV, "yaw_req_rms"), med(allW, "yaw_req_rms")), yaw_ach=(med(allV, "yaw_ach_rms"), med(allW, "yaw_ach_rms")),
               yaw_def=(med(allV, "yaw_deficit_rms"), med(allW, "yaw_deficit_rms")), t_over60_mean=(mean(allV, "t_over60"), mean(allW, "t_over60")),
               episodes=dict(v4=(sum(r.get("n_ep", 0) for r in allV), sum(r.get("n_rec", 0) for r in allV)),
                             whgov=(sum(r.get("n_ep", 0) for r in allW), sum(r.get("n_rec", 0) for r in allW))),
               nopayload=dict(rmse=(med(V["nopay"], "rmse"), med(W["nopay"], "rmse")), completed=(sum(r["c"] for r in V["nopay"]), sum(r["c"] for r in W["nopay"]))))
    for f, key in (("t_over60", "p_over60"), ("n_ep", "p_episodes")):
        a = np.array([r.get(f, np.nan) for r in allV], float); b = np.array([r.get(f, np.nan) for r in allW], float)
        ok = np.isfinite(a) & np.isfinite(b) & (a != b)
        res[key] = float(wilcoxon(b[ok], a[ok], alternative="less").pvalue) if ok.sum() > 10 else np.nan
    ft = [b["fail_t"] - a["fail_t"] for a, b in zip(allV, allW) if not a["c"] and not b["c"]]
    res["fail_time_shift_both_failed"] = (len(ft), float(np.median(ft)) if ft else np.nan)
    n = len(allV)
    g1 = h_est >= -1.0 and h_lo > -3.0
    g2 = o_est >= 0.0
    g3 = (res["completed"][1] >= res["completed"][0] - 0.01 * n and res["reach"][1] >= res["reach"][0] - 0.01 * n
          and res["rmse_all"][1] <= 1.05 * res["rmse_all"][0] and res["sat_pre"][1] <= res["sat_pre"][0] + 0.5
          and res["nopayload"]["rmse"][1] <= 1.05 * res["nopayload"]["rmse"][0] and res["nopayload"]["completed"][1] >= res["nopayload"]["completed"][0] - 1
          and res["energy_both"][1] <= 1.02 * res["energy_both"][0] and res["dur"][1] <= res["dur"][0] + 0.5)
    g4 = res["p_over60"] < 0.05 and res["p_episodes"] < 0.05
    res["gates"] = dict(G1_heavy=g1, G2_overall=g2, G3_no_harm=g3, G4_mechanism=g4)
    res["verdict"] = "replicated" if (res["primary"]["pass_"] and g1 and g2 and g3 and g4) else "not replicated: closed permanently for this submission"
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "heading_replication_results.json").write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps(res, indent=1, default=lambda x: round(float(x), 4)))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["run", "report"])
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    if a.what == "report":
        report()
        return
    if "aerial-contact" not in sys.executable:
        raise SystemExit("archive interpreter only")
    J = jobs()
    MF.verify_jobs(J)
    H.run_jobs(J, a.workers, "v4i_hrep")


if __name__ == "__main__":
    main()
# Cups_Y1106
