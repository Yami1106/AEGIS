"""Professor feedback (Dec 2026): sensitivity of delivery to the payload-acceleration and tilt thresholds, failure-mode decomposition,
and the tilt-limit evidence. Uses the stored Addendum K flight logs only (reserved seeds 24000-24799, primary set); nothing is flown,
retuned or re-registered. The registered benchmark and its claims are unchanged; everything here is a post hoc sensitivity analysis.

    <aerial-contact python> Code/aegis/feedback_analysis.py      # -> ../Capstone_local_files/feedback_dec/ (figures, csv)

Scoring identity used (exactly equivalent to Code/paper/score.py at any threshold):
  * payload rule "acceleration above a*g sustained 50 ms" fails  <=>  m5 > a*g, where m5 = max over the flight of the minimum of 5
    consecutive 100 Hz samples of the logged payload acceleration (NaN before the grasp = 0);
  * tilt rule "tilt above T" fails  <=>  peak tilt > T;  corridor: peak distance from the path > 1 m;  floor contact; numerical blow-up.
  Delivered(a, T) = no tilt > T, no corridor exit, no floor contact, no blow-up, and m5 <= a*g (a = none: no payload rule).
The re-scoring at (0.5 g, 100 deg) is asserted to reproduce the registered delivered counts before any sweep is reported.
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REC = HERE / "ieee_evidence" / "report_figures_cache.json"          # primary-set records with file paths (frozen loader, report_figures.py)
OUT = ROOT.parent / "Capstone_local_files" / "feedback_dec"
FEAT = OUT / "mission_features.json"
G = 9.81
ACC = [0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, None]
TILT = [30, 45, 60, 90, 100]
REGISTERED = {"V4-G": 1201, "V4": 1104, "L1 (tuned)": 886, "NMPC + DOB (tuned) + prior03_w": 998, "NMPC + DOB (tuned)": 452,
              "INDI (tuned)": 415, "INDI (tuned) + prior03_w": 443, "L1 (tuned) + prior03_w": 482, "Neural-Fly (tuned)": 370,
              "Neural-Fly (tuned) + prior03_w": 416, "PID + I (tuned)": 344, "PID + I (tuned) + prior03_w": 374}


def features():
    if FEAT.exists():
        return json.loads(FEAT.read_text(encoding="utf-8"))
    rec = json.loads(REC.read_text(encoding="utf-8"))
    out = {}
    for name, R in rec.items():
        rows = []
        for r in R:
            with np.load(r["file"], allow_pickle=False) as z:
                L = z["log"].astype(float)
                floor_t, blew = float(z["floor_t"]), bool(z["blew_up"])
            t = L[:, 0]
            g = np.nan_to_num(L[:, 9], nan=0.0)
            m5 = np.lib.stride_tricks.sliding_window_view(g, 5).min(axis=1) if len(g) >= 5 else np.zeros(1)
            dist = np.linalg.norm(L[:, 1:4] - L[:, 4:7], axis=1)
            tilt = L[:, 7]

            def first(mask, tt=t):
                return float(tt[np.argmax(mask)]) if mask.any() else None
            over = m5 > 0.5 * G                                  # onset of the first sustained exceedance at the registered 0.5 g
            rows.append(dict(traj=r["traj"], mass=r["mass"], wind=r["wind"], seed=r["seed"], m5_g=float(m5.max() / G),
                             peak_g=float(g.max() / G), max_tilt=float(tilt.max()), max_dist=float(dist.max()),
                             floor=bool(np.isfinite(floor_t)), blew=blew, t_acc=first(over, t[:len(m5)]), t_corr=first(dist > 1.0),
                             t_tilt=first(tilt > 100.0), t_floor=(floor_t if np.isfinite(floor_t) else None), t_blow=(float(t[-1]) if blew else None),
                             t_end=float(t[-1])))
        out[name] = rows
        print(name, len(rows), flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    FEAT.write_text(json.dumps(out), encoding="utf-8")
    return out


def delivered(r, a=0.5, T=100.0):
    ok = r["max_tilt"] <= T and r["max_dist"] <= 1.0 and not r["floor"] and not r["blew"]
    return ok and (a is None or r["m5_g"] <= a)


def key(r):
    return (r["traj"], round(r["mass"], 3), r["wind"], r["seed"])


def paired(A, B, a, T, n_boot=2000, rng=np.random.default_rng(0)):
    """AEGIS minus comparator on matched missions; seed-cluster percentile bootstrap (both paths of a seed = one cluster)."""
    a_ = {key(r): delivered(r, a, T) for r in A}
    b_ = {key(r): delivered(r, a, T) for r in B}
    ks = sorted(set(a_) & set(b_))
    by = defaultdict(list)
    for k in ks:
        by[k[3]].append(int(a_[k]) - int(b_[k]))
    seeds = np.array(sorted(by))
    s = np.array([sum(by[x]) for x in seeds], float)
    c = np.array([len(by[x]) for x in seeds], float)
    diff = 100 * s.sum() / c.sum()
    idx = rng.integers(0, len(seeds), size=(n_boot, len(seeds)))
    boot = 100 * s[idx].sum(1) / c[idx].sum(1)
    return diff, float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5)), len(ks)


def classify(r):
    """First registered violation in time (rule thresholds 0.5 g / 50 ms, 1 m, 100 deg); 'delivered' if none. Overlaps reported separately."""
    ev = {"acceleration": r["t_acc"], "tracking (1 m corridor)": r["t_corr"], "tilt > 100 deg": r["t_tilt"],
          "ground contact": r["t_floor"], "numerical instability": r["t_blow"]}
    ev = {k: v for k, v in ev.items() if v is not None}
    return ("delivered", []) if not ev else (min(ev, key=ev.get), sorted(ev))


def write(name, header, rows):
    with (OUT / name).open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def main():
    F = features()
    for n, v in REGISTERED.items():                              # identity check against the registered analysis
        got = sum(delivered(r) for r in F[n])
        assert got == v, (n, got, v)
    print("re-scoring reproduces all 12 registered delivered counts", flush=True)
    names = list(REGISTERED)
    # 1. grids
    rows = []
    for n in names:
        N = len(F[n])
        for a in ACC:
            for T in TILT:
                d = sum(delivered(r, a, T) for r in F[n])
                rows.append([n, N, "none" if a is None else a, T, d, round(100 * d / N, 2)])
    write("S1_delivery_grid_acceleration_x_tilt.csv", ["configuration", "n_missions", "accel_threshold_g", "tilt_limit_deg", "delivered",
                                                         "delivered_pct"], rows)
    # 2. paired AEGIS - competitor along both sweeps
    rows = []
    for n in names:
        if n == "V4-G":
            continue
        for a in ACC:
            dd, lo, hi, m = paired(F["V4-G"], F[n], a, 100.0)
            rows.append([n, "acceleration", "none" if a is None else a, 100, m, round(dd, 2), round(lo, 2), round(hi, 2)])
        for T in TILT:
            dd, lo, hi, m = paired(F["V4-G"], F[n], 0.5, T)
            rows.append([n, "tilt", 0.5, T, m, round(dd, 2), round(lo, 2), round(hi, 2)])
        dd, lo, hi, m = paired(F["V4-G"], F[n], None, 100.0)
    write("S2_paired_AEGIS_minus_competitor_sensitivity.csv", ["comparator", "sweep", "accel_threshold_g", "tilt_limit_deg",
                                                              "matched_missions", "diff_pp", "ci95_lo_pp", "ci95_hi_pp"], rows)
    # 3. rank of AEGIS at each setting (descriptive rates; competitors on their own denominators)
    rows = []
    for a in ACC:
        for T in TILT:
            rate = {n: sum(delivered(r, a, T) for r in F[n]) / len(F[n]) for n in names if n != "V4"}
            order = sorted(rate, key=rate.get, reverse=True)
            rows.append(["none" if a is None else a, T, order.index("V4-G") + 1, order[0], round(100 * rate[order[0]], 2),
                         round(100 * rate["V4-G"], 2), order[1], round(100 * rate[order[1]], 2)])
    write("S3_AEGIS_rank_by_setting.csv", ["accel_threshold_g", "tilt_limit_deg", "AEGIS_rank_of_11", "best", "best_pct", "AEGIS_pct",
                                           "second", "second_pct"], rows)
    # 4. failure modes
    cats = ["delivered", "acceleration", "tracking (1 m corridor)", "tilt > 100 deg", "ground contact", "numerical instability"]
    rows, ov_rows = [], []
    for n in names:
        first = defaultdict(int)
        anyv = defaultdict(int)
        pairs = defaultdict(int)
        multi = 0
        for r in F[n]:
            c, allv = classify(r)
            first[c] += 1
            for v in allv:
                anyv[v] += 1
            if len(allv) > 1:
                multi += 1
            for i, u in enumerate(allv):
                for v in allv[i + 1:]:
                    pairs[(u, v)] += 1
        N = len(F[n])
        rows.append([n, N] + [first[c] for c in cats] + [multi])
        ov_rows.append([n, N] + [anyv[c] for c in cats[1:]] + [f"{u} & {v}: {k}" for (u, v), k in sorted(pairs.items())])
    write("S4_failure_modes_first_event.csv", ["configuration", "n_missions"] + [f"first_event:{c}" for c in cats] + ["missions_with_2+_violations"], rows)
    write("S5_failure_modes_any_violation_and_overlaps.csv", ["configuration", "n_missions"] + [f"any:{c}" for c in cats[1:]] + ["pairwise overlaps"],
          [r[:2 + len(cats) - 1] + ["; ".join(r[2 + len(cats) - 1:])] for r in ov_rows])
    # 5. tilt evidence
    rows = []
    for n in names:
        mt = np.array([r["max_tilt"] for r in F[n]])
        dl = np.array([r["max_tilt"] for r in F[n] if delivered(r)])
        cp = np.array([r["max_tilt"] for r in F[n] if r["max_tilt"] <= 100 and r["max_dist"] <= 1 and not r["floor"] and not r["blew"]])
        rows.append([n, len(mt), *(round(float(np.percentile(dl, q)), 1) for q in (50, 95, 99)), round(float(dl.max()), 1),
                     round(float(cp.max()), 1) if len(cp) else "", int(((mt > 30) & (mt <= 100)).sum()), int(((mt > 90) & (mt <= 100)).sum()),
                     int((mt > 100).sum())])
    write("S6_peak_tilt_evidence.csv", ["configuration", "n_missions", "delivered_peak_tilt_p50_deg", "delivered_p95_deg", "delivered_p99_deg",
                                        "delivered_max_deg", "completed_max_deg", "missions_peak_30_to_100", "missions_peak_90_to_100",
                                        "missions_peak_above_100"], rows)
    json.dump({"features": str(FEAT)}, open(OUT / "run.json", "w"))
    print("csv written", flush=True)


if __name__ == "__main__":
    main()
# Cups_Y1106
