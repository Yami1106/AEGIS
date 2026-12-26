"""
Close-out of the CoM balancing study (development seeds 310-319; flights from experiments.balance_close_dev and the earlier
handling_balance_dev / handling_eval_dev runs). Reads stored flights only.

    python Code/paper/balance_closeout.py   -> Plots/benchmark/balance_closeout.md
Rules: prior03_w = V4's payload-aware reach (0.3 kg prior from the grasp, then weighing); bal045 = fixed 4.5 cm balancing pose;
bal045_end = 4.5 cm with folding before the zigzag's end (path-aware). Underneath: V4 (ours), INDI, L1 (their paper settings, with
the same base perturbation as in the damping factorial). Smooth: the zigzag's abrupt stop replaced by a 2 s cosine brake.
"""
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import harness as H  # noqa: E402
import score as S  # noqa: E402

OFFS = ("centred", "top", "bottom", "outward", "side5", "side10", "top_side")
WINDS = ("g1", "g2", "head", "cross")
RULES = ("prior03_w", "bal045", "bal045_end", "bal030", "balfold")


def load(prefix, rule, suffix=""):
    pat = re.compile(rf"^{prefix}_{rule}_(" + "|".join(sorted(OFFS, key=len, reverse=True)) + r")_(" + "|".join(WINDS) + rf"){suffix}_w([\d.]+)_(line|zigzag)_([\d.]+)kg_seed(\d+)\.npz$")
    out = {}
    for f in (H.OUT / "handling_eval").glob(f"{prefix}_{rule}_*.npz"):
        m = pat.match(f.name)
        if not m:
            continue
        off, wk, _, tr, l, sd = m.groups()
        with np.load(f, allow_pickle=False) as z:
            L = z["log"].astype(float)
            ft, bu = float(z["floor_t"]), bool(z["blew_up"])
        fail = S.fail_time(L, ft, bu, dist=1.0) if len(L) else 0.0
        d = bool(len(L) > 0 and S.delivered(L, ft, bu, dist=1.0))
        out[(off, wk, tr, float(l), int(sd))] = dict(d=d, c=fail is None, over=fail is None and not d)
    return out


def main():
    from scipy.stats import binomtest
    md = ["# CoM balancing study: close-out (development seeds 310-319)", "",
          "Missions: 2 paths x 0.2 / 0.5 kg x 7 parcel offsets x 4 wind conditions x 10 seeds = 1120 per rule. Delivered = completed, "
          "never beyond 1 m, payload acceleration never above 0.5 g for 50 ms (threshold; the simulator has no grasp contact model).", "",
          "## 1. Balancing rules with INDI and L1 underneath (V4 rows: the earlier balancing study, same missions)", "",
          "| Controller | Reach (V4 rule) | Fixed 4.5 cm | 4.5 cm, fold before the stop (path-aware) | Path-aware vs reach: rescued / lost (p) |",
          "|---|---|---|---|---|"]
    for name, prefix in (("V4 (ours)", "ours"), ("INDI", "indi_indi"), ("L1", "l1_l1")):
        R = {r: load(prefix, r) for r in ("prior03_w", "bal045", "bal045_end")}
        ks = sorted(set.intersection(*[set(v) for v in R.values()])) if all(R.values()) else []
        if not ks:
            md.append(f"| {name} | missing | | | |")
            continue
        w = sum(R["bal045_end"][k]["d"] and not R["prior03_w"][k]["d"] for k in ks)
        lo = sum(R["prior03_w"][k]["d"] and not R["bal045_end"][k]["d"] for k in ks)
        md.append(f"| {name} | {sum(R['prior03_w'][k]['d'] for k in ks)} | {sum(R['bal045'][k]['d'] for k in ks)} | {sum(R['bal045_end'][k]['d'] for k in ks)} "
                  f"of {len(ks)} | +{w} / -{lo} ({binomtest(w, w + lo).pvalue:.3f}) |")
    md += ["", "## 2. Smooth braking at the zigzag's end (V4; zigzag only: 560 missions per rule)", "",
           "| Rule | Original abrupt stop: delivered | Smooth brake: delivered | Threshold exceeded (abrupt -> smooth) | Smooth vs abrupt: rescued / lost (p) |",
           "|---|---|---|---|---|"]
    for r in RULES:
        A = {k: v for k, v in load("ours", r).items() if k[2] == "zigzag"}
        B = load("ours", r, "_smooth")
        ks = sorted(set(A) & set(B))
        if not ks:
            md.append(f"| {r} | {len(A)} flown | not flown | | |")
            continue
        w = sum(B[k]["d"] and not A[k]["d"] for k in ks)
        lo = sum(A[k]["d"] and not B[k]["d"] for k in ks)
        md.append(f"| {r} | {sum(A[k]['d'] for k in ks)} of {len(ks)} | {sum(B[k]['d'] for k in ks)} | {sum(A[k]['over'] for k in ks)} -> "
                  f"{sum(B[k]['over'] for k in ks)} | +{w} / -{lo} ({binomtest(w, w + lo).pvalue:.3f}) |")
    (H.ROOT / "Plots" / "benchmark" / "balance_closeout.md").write_text("\n".join(md) + "\n<!-- Cups_Y1106 -->\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
# Cups_Y1106
