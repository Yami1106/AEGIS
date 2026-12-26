"""
Equal-budget tuning (PREREGISTRATION.md): every method, ours included, gets 40 settings from a scrambled Sobol sequence (seed 0) over
its declared ranges, flown on tuning seeds 300-309, wind x2, heavy parcels (60 flights per setting). The setting that finishes the
most flights (floor rule) wins; ties: lower paired tracking error among the tied settings, then the earlier Sobol index.

    python Code/paper/tune.py run [--methods ours nf l1 indi pidi nmpc] [--workers 22]
    python Code/paper/tune.py report      # Plots/paper/tuning.md; writes the chosen settings into Code/paper/config.json
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import qmc

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as H  # noqa: E402
import score as SC  # noqa: E402

BUDGET, SOBOL_SEED = 40, 0
SEEDS = list(range(300, 310))
# name: (low, high, log)
RANGES = {
    "ours": {"k_obs": (0.5, 8, True), "wn_gust": (6, 12, False), "gust_full": (0.03, 0.3, True), "zeta": (0.5, 2, False)},
    "nf": {"q": (0.3, 3000, True), "ks": (0, 2, False), "r": (0.1, 10, True), "lam": (0.001, 0.1, True), "zeta": (0.5, 2, False)},
    "l1": {"a": (2, 40, True), "wc": (4, 50, True), "zeta": (0.5, 2, False)},
    "indi": {"fc": (1.5, 30, True), "zeta": (0.5, 2, False)},
    "pidi": {"ki": (0.1, 10, True), "a_max": (2, 10, False), "zeta": (0.5, 2, False)},
    "nmpc": {"w_pos": (1, 100, True), "w_acc": (0.01, 1, True), "k_dob": (0.5, 8, True), "zeta": (0.5, 2, False)},
}


def candidates(method):
    names = list(RANGES[method])
    pts = qmc.Sobol(len(names), scramble=True, seed=SOBOL_SEED).random_base2(6)[:BUDGET]
    out = []
    for u in pts:
        p = {}
        for (n, (lo, hi, lg)), x in zip(RANGES[method].items(), u):
            p[n] = float(np.exp(np.log(lo) + x * (np.log(hi) - np.log(lo)))) if lg else float(lo + x * (hi - lo))
        out.append(p)
    return out


def jobs(methods, cfg):
    js = []
    for m in methods:
        for i, p in enumerate(candidates(m)):
            for tr in cfg["trajs"]:
                for l in cfg["heavy"]:
                    for s in SEEDS:
                        js.append(("tuning", m, tr, l, s, 2.0, p, {}, f"_c{i:02d}"))
    return js


def report(methods):
    cfg = H.load_config()
    keys = [(tr, l, s, 2.0) for tr in cfg["trajs"] for l in cfg["heavy"] for s in SEEDS]
    lines = ["# Equal-budget tuning (40 Sobol settings per method, seeds 300-309, wind x2, heavy parcels, floor rule)", ""]
    for m in methods:
        res = []
        for i, p in enumerate(candidates(m)):
            fin, trk = [], {}
            for k in keys:
                L, ft, bu = SC.load("tuning", m, *k, f"_c{i:02d}")
                ok = SC.fail_time(L, ft, bu) is None
                fin.append(ok)
                if ok:
                    trk[k] = SC.tracking(L)
            res.append((i, p, int(sum(fin)), trk))
        best = max(r[2] for r in res)
        tied = [r for r in res if r[2] == best]
        common = [k for k in keys if all(k in r[3] for r in tied)]
        pick = min(tied, key=lambda r: (np.median([r[3][k] for k in common]) if common else 0.0, r[0]))
        lines += [f"## {m}", "", "| # | Setting | Finished of 60 |", "|---|---|---|"]
        for i, p, f, _ in sorted(res, key=lambda r: -r[2])[:10]:
            lines.append(f"| {i} | {', '.join(f'{k}={v:.3g}' for k, v in p.items())} | {f} |")
        lines += ["", f"Chosen: #{pick[0]} ({pick[2]} of 60; {len(tied)} tied at the top). Worst setting: {min(r[2] for r in res)} of 60.", ""]
        cfg["settings"][m] = {k: round(v, 4) for k, v in pick[1].items()}
    cfg["note"] = "Settings chosen by tune.py (equal budget, PREREGISTRATION.md). Frozen before the test flights on seeds 500-519."
    H.CONFIG.write_text(json.dumps(cfg, indent=1))
    SC.PLOTS.mkdir(parents=True, exist_ok=True)
    (SC.PLOTS / "tuning.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("mode", choices=["run", "report"])
    a.add_argument("--methods", nargs="*", default=list(RANGES))
    a.add_argument("--workers", type=int, default=22)
    p = a.parse_args()
    if p.mode == "run":
        H.run_jobs(jobs(p.methods, H.load_config()), p.workers, "tuning")
    else:
        report(p.methods)
# Cups_Y1106
