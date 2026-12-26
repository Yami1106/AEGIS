"""Descriptive (not pre-registered) summaries of the registered Addendum K flights, for the AEGIS figures.

    <aerial-contact python> Code/aegis/k_descriptive.py      # writes Plots/AEGIS/data/k_descriptive.json

Reads the registered flight files through the frozen K loader and scoring (`addk_analysis.load_k`, `envelope_dev.score_file`), so the
delivered / completed / exceedance definitions are exactly those of the registered analysis. Nothing is flown. The registered claims
stay those of `Plots/envelope/addendum_K_analysis.md`; this file only adds per-configuration descriptive statistics that the
registered summary does not tabulate (completion, threshold exceedances, tracking medians, energy, controller time, per-cell counts).

Names: "V4-G" in K is AEGIS (implementation wh_gov, 60 deg); "V4" is canonical V4 = AEGIS without the heading governor.
"""
import glob
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Code" / "paper"))
import addk_analysis as KA  # noqa: E402

OUT = ROOT / "Plots" / "AEGIS" / "data" / "k_descriptive.json"
RAW = ROOT.parent / "Capstone_local_files" / "paper" / "addk"
PREFIX = {"V4-G": "ours_V4whgov_", "V4": "ours_V4_", "L1 (tuned)": "l1_L1tuned_", "L1 (tuned) + prior03_w": "l1_L1tunedP_",
          "NMPC + DOB (tuned)": "nmpc_NMPCDOBtuned_", "NMPC + DOB (tuned) + prior03_w": "nmpc_NMPCDOBtunedP_",
          "INDI (tuned)": "indi_INDItuned_", "INDI (tuned) + prior03_w": "indi_INDItunedP_",
          "Neural-Fly (tuned)": "nf_NeuralFlytuned_", "Neural-Fly (tuned) + prior03_w": "nf_NeuralFlytunedP_",
          "PID + I (tuned)": "pidi_PIDItuned_", "PID + I (tuned) + prior03_w": "pidi_PIDItunedP_"}


def med(v):
    v = [x for x in v if x is not None and np.isfinite(x)]
    return float(np.median(v)) if v else None


def summary(R):
    rm = [r["rmse"] if r["c"] else np.inf for r in R]                      # failure-inclusive: a failed mission ranks worst
    fi = float(np.median(rm))
    return dict(n=len(R), delivered=sum(r["d"] for r in R), completed=sum(r["c"] for r in R), exceeded=sum(r["over"] for r in R),
                path_end=sum(r["reach"] for r in R), rmse_completed_median_cm=med([r["rmse"] for r in R if r["c"]]),
                rmse_failure_inclusive_median_cm=(fi if np.isfinite(fi) else "failed"),
                rmse_to_failure_median_cm=med([r.get("rmse_tf") for r in R]),
                energy_median_completed=med([r["energy"] for r in R if r["c"]]),
                rotor_sat_mean_pct=float(np.nanmean([r["sat"] for r in R])),
                duration_median_completed_s=med([r["dur"] for r in R if r["c"]]))


def main():
    rows = KA.load_k()
    out = dict(source="registered Addendum K flight files (seeds 24000-24799), frozen loader addk_analysis.load_k; descriptive only",
               primary={}, cells={}, sx1={}, sdist={}, ctrl_ms={}, paired_v4_v4g={})
    for name, R in rows.items():
        P = [r for r in R if r["set"] == "primary"]
        out["primary"][name] = summary(P)
        cell = defaultdict(lambda: [0, 0])
        for r in P:
            k = f"{r['mass']:.2f}|{r['wind']:.1f}"
            cell[k][0] += int(r["d"]); cell[k][1] += 1
        out["cells"][name] = dict(cell)
        X = [r for r in R if r["set"] == "S-x1"]
        if X:
            out["sx1"][name] = summary(X)
        Dd = [r for r in R if r["set"] == "S-dist"]
        if Dd:
            byc = defaultdict(list)
            for r in Dd:
                byc[r["cond"]].append(r)
            out["sdist"][name] = {c: summary(v) for c, v in byc.items()}
    # paired V4 vs V4-G on the 1600 primary missions: per-mission outcome cross-table
    a = {r["key"]: r for r in rows["V4"] if r["set"] == "primary"}
    b = {r["key"]: r for r in rows["V4-G"]}
    common = sorted(set(a) & set(b))
    tab = defaultdict(int)
    for k in common:
        tab[f"V4 {'D' if a[k]['d'] else 'F'} / AEGIS {'D' if b[k]['d'] else 'F'}"] += 1
    out["paired_v4_v4g"] = dict(n=len(common), table=dict(tab))
    # controller wall-clock time per control call (Python, measured while 12 flights ran in parallel; relative comparison only)
    for name, pre in PREFIX.items():
        fs = sorted(glob.glob(str(RAW / "primary" / f"{pre}*.npz")))
        mean, p99 = [], []
        for f in fs:
            with np.load(f, allow_pickle=False) as z:
                if "ctrl_ms_mean" in z.files:
                    mean.append(float(z["ctrl_ms_mean"])); p99.append(float(z["ctrl_ms_p99"]))
        out["ctrl_ms"][name] = dict(files=len(fs), mean_of_means=float(np.mean(mean)), median_of_means=float(np.median(mean)),
                                    median_p99=float(np.median(p99)))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out["primary"], indent=1))
    print(json.dumps(out["paired_v4_v4g"], indent=1))
    print(json.dumps(out["ctrl_ms"], indent=1))


if __name__ == "__main__":
    main()
# Cups_Y1106
