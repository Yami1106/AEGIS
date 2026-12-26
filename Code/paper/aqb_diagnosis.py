"""
Diagnosis of our rank on the independent benchmark (AdaptiveQuadBench, seed 42, already evaluated and reported in
Plots/benchmark/independent_benchmark_aqb.md). Reads only the stored per-trial results; flies nothing.

    python Code/paper/aqb_diagnosis.py           -> Plots/benchmark/aqb_diagnosis.md

The ranking is the pre-registered one (aqb_eval.report): in each of the 21 experiment x trajectory cells, controllers are ranked by
median per-trial RMSE (a trial that leaves 5 m counts as worst); the overall score is the mean rank. Nothing here changes it.
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2] / "Capstone_local_files" / "adaptivequadbench" / "results"
PLOTS = HERE.parents[1] / "Plots" / "benchmark"
CTRLS = ("geo", "geo-a", "l1geo", "indi-a", "xadap", "mpc", "l1mpc", "ours_v1", "ours_v4")
SHORT = {"geo": "geo", "geo-a": "geo-a", "l1geo": "L1-geo", "indi-a": "INDI", "xadap": "xadap", "mpc": "MPC", "l1mpc": "L1-MPC",
         "ours_v1": "V1", "ours_v4": "V4"}
EXPS = ("no", "wind", "uncertainty", "force", "torque", "rotoreff", "payload")
TRAJS = ("random", "hover", "circle")
US = "ours_v4"


def load(seed=42):
    R = {}
    for c in CTRLS:
        for e in EXPS:
            for t in TRAJS:
                R[(c, e, t)] = json.loads((OUT / f"cells_s{seed}" / f"{c}_{e}_{t}.json").read_text())
    return R


def cell_score(X):
    return float(np.median([x["rmse"] if x["ok_paper"] else np.inf for x in X]))


def ranks(S, ctrls):
    """Mean rank over cells given scores S[(c, e, t)] (the report's rule: sort, position = rank)."""
    rk = {c: [] for c in ctrls}
    for e in EXPS:
        for t in TRAJS:
            for k, c in enumerate(sorted(ctrls, key=lambda c: S[(c, e, t)]), 1):
                rk[c].append(k)
    return {c: float(np.mean(v)) for c, v in rk.items()}, rk


def place(mr, c):
    return 1 + sum(v < mr[c] for k, v in mr.items() if k != c)


def main(seed=42):
    R = load(seed)
    S = {k: cell_score(v) for k, v in R.items()}
    mr, rk = ranks(S, CTRLS)
    order = sorted(CTRLS, key=mr.get)
    md = ["# Why V4 ranks sixth on AdaptiveQuadBench: diagnosis (seed 42, stored results, nothing re-flown)", "",
          "Ranking rule unchanged (pre-registered, Addendum G): per cell, controllers ranked by median per-trial RMSE (trial beyond 5 m = "
          "worst); overall = mean rank over the 21 cells.", "",
          "## 1. Overall", "", "| Place | Controller | Mean rank | Cells ranked 1st / 2nd / last |", "|---|---|---|---|"]
    for i, c in enumerate(order, 1):
        md.append(f"| {i} | {SHORT[c]} | {mr[c]:.2f} | {sum(r == 1 for r in rk[c])} / {sum(r == 2 for r in rk[c])} / {sum(r == 9 for r in rk[c])} |")
    # per cell
    md += ["", "## 2. Every cell: V4's rank and the gap to the leaders", "",
           "Ratio = V4 median RMSE / that controller's. 'Needed for 2nd' = the factor V4's median RMSE must be multiplied by to rank 2nd "
           "in that cell (everyone else unchanged).", "",
           "| Cell | V4 rank | V4 (m) | Best (m) | 2nd (m) | V4 / INDI | V4 / MPC | V4 / L1-MPC | Needed for 2nd | V4 trials beyond 1 m |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    cells = []
    for e in EXPS:
        for t in TRAJS:
            sc = sorted((S[(c, e, t)], c) for c in CTRLS if c != US)
            v = S[(US, e, t)]
            r = 1 + sum(s < v for s, _ in sc)
            need2 = sc[0][0] / v if np.isfinite(v) else 0.0
            if r <= 2:
                need2 = 1.0
            out1m = sum(not x["ok_1m"] for x in R[(US, e, t)])
            cells.append(dict(e=e, t=t, r=r, v=v, best=sc[0], second=sc[1], need2=need2, out=out1m))
            md.append(f"| {e} - {t} | {r} | {v:.3f} | {sc[0][0]:.3f} ({SHORT[sc[0][1]]}) | {sc[1][0]:.3f} ({SHORT[sc[1][1]]}) | "
                      f"{v / S[('indi-a', e, t)]:.1f} | {v / S[('mpc', e, t)]:.1f} | {v / S[('l1mpc', e, t)]:.1f} | "
                      f"{need2:.2f} | {out1m} |")
    # by trajectory and by experiment
    md += ["", "## 3. Where the rank is lost", "",
           "Rank points above 2nd place = sum over cells of (V4 rank - 2). Total V4 rank points: "
           f"{sum(rk[US])} (mean {mr[US]:.2f}); the current 2nd place has mean {sorted(mr.values())[1]:.2f}.", "",
           "| Group | Cells | V4 mean rank | Rank points above 2nd | Share of the deficit |", "|---|---|---|---|---|"]
    tot_def = sum(max(c["r"] - 2, 0) for c in cells)
    for key, vals in (("t", TRAJS), ("e", EXPS)):
        for g in vals:
            cs = [c for c in cells if c[key] == g]
            d = sum(max(c["r"] - 2, 0) for c in cs)
            md.append(f"| {'trajectory' if key == 't' else 'experiment'} = {g} | {len(cs)} | {np.mean([c['r'] for c in cs]):.2f} | {d} | "
                      f"{100 * d / tot_def:.0f} % |")
    # counterfactuals
    md += ["", "## 4. What would it take to reach the top two (everyone else unchanged)", "",
           "Each row scales V4's per-trial RMSE in the named cells by a factor and re-ranks all nine controllers with the same rule. "
           "Trials beyond 5 m stay failures unless stated.", "",
           "| Scenario | V4 mean rank | V4 place | 2nd place mean rank |", "|---|---|---|---|"]

    def scen(name, f):
        S2 = dict(S)
        for e in EXPS:
            for t in TRAJS:
                S2[(US, e, t)] = f(e, t, S[(US, e, t)])
        m2, _ = ranks(S2, CTRLS)
        md.append(f"| {name} | {m2[US]:.2f} | {place(m2, US)} | {sorted(m2.values())[1]:.2f} |")
        return m2

    scen("as flown", lambda e, t, v: v)
    for s in (0.8, 0.7, 0.6, 0.5, 0.4, 0.3):
        scen(f"all cells x {s}", lambda e, t, v, s=s: v * s)
    for g in TRAJS:
        for s in (0.5, 0.2, 0.1):
            scen(f"{g} cells only x {s}", lambda e, t, v, g=g, s=s: v * s if t == g else v)
    tq = ("torque", "rotoreff", "payload")
    scen("torque / rotor-efficiency / payload cells matched to INDI", lambda e, t, v: S[("indi-a", e, t)] if e in tq else v)
    scen("hover cells matched to INDI", lambda e, t, v: S[("indi-a", e, t)] if t == "hover" else v)
    scen("circle cells matched to INDI", lambda e, t, v: S[("indi-a", e, t)] if t == "circle" else v)
    scen("hover + torque-type matched to INDI", lambda e, t, v: S[("indi-a", e, t)] if (t == "hover" or e in tq) else v)
    scen("every cell matched to INDI", lambda e, t, v: S[("indi-a", e, t)])
    scen("every cell 1 % better than INDI", lambda e, t, v: 0.99 * S[("indi-a", e, t)])
    scen("every cell = the better of V4 and 0.99 x the 2nd-best competitor",
         lambda e, t, v: min(v, 0.99 * sorted(S[(c, e, t)] for c in CTRLS if c != US)[1]))
    # minimal per-cell improvement to reach 2nd overall: greedy on cheapest factor
    S2 = dict(S)
    steps = []
    while True:
        m2, _ = ranks(S2, CTRLS)
        if place(m2, US) <= 2:
            break
        best = None
        for e in EXPS:
            for t in TRAJS:
                v = S2[(US, e, t)]
                others = sorted(S[(c, e, t)] for c in CTRLS if c != US)
                better = [o for o in others if o < v]
                if not better:
                    continue
                tgt = 0.99 * max(better)
                f = tgt / v if np.isfinite(v) else 0.0
                if best is None or f > best[0]:
                    best = (f, e, t, tgt)
        if best is None:
            break
        f, e, t, tgt = best
        S2[(US, e, t)] = tgt
        steps.append((e, t, f))
    m2, _ = ranks(S2, CTRLS)
    md += ["", f"**Cheapest path to 2nd place** (greedy: each step moves V4 up one place in the cell needing the smallest relative RMSE "
           f"reduction): {len(steps)} single-place moves, ending at mean rank {m2[US]:.2f} (2nd place {sorted(m2.values())[1]:.2f}).", "",
           "| Step | Cell | RMSE factor needed |", "|---|---|---|"]
    for i, (e, t, f) in enumerate(steps, 1):
        md.append(f"| {i} | {e} - {t} | {f:.2f} |")
    # failure counts and saturation
    md += ["", "## 5. Reliability and actuator use", "", "| Controller | Trials beyond 1 m (of 2100) | beyond 5 m | Mean saturation (%) | "
           "Median heading error (deg) |", "|---|---|---|---|---|"]
    for c in order:
        X = [x for e in EXPS for t in TRAJS for x in R[(c, e, t)]]
        md.append(f"| {SHORT[c]} | {sum(not x['ok_1m'] for x in X)} | {sum(not x['ok_paper'] for x in X)} | "
                  f"{100 * np.nanmean([x['sat'] for x in X]):.2f} | {np.nanmedian([x['heading'] for x in X]):.2f} |")
    (PLOTS / "aqb_diagnosis.md").write_text("\n".join(md) + "\n<!-- Cups_Y1106 -->\n", encoding="utf-8")
    print("\n".join(md))


def dev_ranks(seed=7, extra=("ours_v5k10", "ours_v5k20")):
    """Development seed: the nine benchmark controllers, and each extra controller (a V5 candidate) added as a tenth entry one at a
    time (a hypothesis check for selection, not a test result). Actual median RMSE per cell is reported next to the ranks."""
    R = {}
    for c in CTRLS + tuple(extra):
        for e in EXPS:
            for t in TRAJS:
                R[(c, e, t)] = json.loads((OUT / f"cells_s{seed}" / f"{c}_{e}_{t}.json").read_text())
    S = {k: cell_score(v) for k, v in R.items()}
    md = [f"# AdaptiveQuadBench development seed {seed}: ranks and actual errors (selection only; the test seed is 2026)", "",
          "Same rule as the pre-registered ranking (median per-trial RMSE, trial beyond 5 m = worst, mean rank over 21 cells). Each V5 "
          "candidate is ranked as a tenth controller alongside the nine.", ""]
    head = "| Ranking | " + " | ".join(SHORT.get(c, c) for c in CTRLS) + " | candidate |"
    md += [head, "|---|" + "---|" * (len(CTRLS) + 1)]
    m9, _ = ranks(S, CTRLS)
    md.append("| nine controllers | " + " | ".join(f"{m9[c]:.2f}" for c in CTRLS) + " | - |")
    for x in extra:
        m10, _ = ranks(S, CTRLS + (x,))
        md.append(f"| + {x} | " + " | ".join(f"{m10[c]:.2f}" for c in CTRLS) + f" | {m10[x]:.2f} (place {place(m10, x)}) |")
    md += ["", "## Median RMSE per cell (m)", "", "| Cell | " + " | ".join(SHORT.get(c, c) for c in CTRLS + tuple(extra)) + " |",
           "|---|" + "---|" * (len(CTRLS) + len(extra))]
    for e in EXPS:
        for t in TRAJS:
            md.append(f"| {e} - {t} | " + " | ".join(("fail" if not np.isfinite(S[(c, e, t)]) else f"{S[(c, e, t)]:.3f}") for c in CTRLS + tuple(extra)) + " |")
    md += ["", "| Controller | Trials beyond 1 m (of 2100) | Median of per-cell median RMSE (m) |", "|---|---|---|"]
    for c in CTRLS + tuple(extra):
        X = [x for e in EXPS for t in TRAJS for x in R[(c, e, t)]]
        md.append(f"| {SHORT.get(c, c)} | {sum(not x['ok_1m'] for x in X)} | {np.median([S[(c, e, t)] for e in EXPS for t in TRAJS]):.3f} |")
    (PLOTS / f"aqb_dev_s{seed}.md").write_text(chr(10).join(md) + chr(10) + "<!-- Cups_Y1106 -->" + chr(10), encoding="utf-8")
    print(chr(10).join(md))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "dev":
        dev_ranks(7, tuple(sys.argv[2:]) or ("ours_v5k10", "ours_v5k20"))
    else:
        main(int(sys.argv[1]) if len(sys.argv) > 1 else 42)
# Cups_Y1106
