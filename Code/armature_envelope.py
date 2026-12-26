"""
What the 83 % means in practice: the operating envelope, and what our controller is worth in motor thrust.

1. Envelope. Every method with the settings chosen on development seeds (Plots/armature_settings.json, nothing re-tuned) flown in wind
   from x1 to x2.5 (gust standard deviation 1-2.5 m/s), loads 0.1-0.5 kg, both paths, seeds 200-209 (200-204 the test seeds already
   used; 205-209 new, never used for anything). Result: for each load, the strongest wind in which each method still finishes >= 90 %.
2. Thrust equivalence. The baselines (L1, INDI, high-integral PID) flown with stronger motors (11-14 N per rotor instead of 10 N) in wind
   x2 with heavy loads: how much more motor thrust does a baseline need to match ours on the standard 10 N motors?

Usage (from the repo root):
    python Code/armature_envelope.py run --workers 22
    python Code/armature_envelope.py report
Outputs: Plots/armature_envelope.md / .json / .png; raw logs in ../Capstone_local_files/armature_damping_flights (shared with
armature_damping.py: the same flights are not flown twice).
"""

import argparse
import json
import os
import sys

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import armature_damping as AD  # noqa: E402
import real_sim as RS  # noqa: E402
from calib_compare import PLOTS  # noqa: E402
from extra_reach import LOADS, TRAJS  # noqa: E402

SEEDS = tuple(range(200, 210))
WINDS = (1.0, 1.25, 1.5, 1.75, 2.0, 2.5)
METHODS = ("l1", "indi", "pidi", "damp", "oracle")
BASELINES = ("l1", "indi", "pidi")
FMAX = (11.0, 12.0, 13.0, 14.0)
HEAVY = (0.3, 0.4, 0.5)
GOOD = 0.9
NAMES = {"l1": "L1 adaptive (tuned)", "indi": "INDI (tuned)", "pidi": "High-integral PID (tuned)", "damp": "Ours",
         "oracle": "Ours told the true wind and mass"}
COLORS = {"l1": "#B7A079", "indi": "#7A6A4F", "pidi": "#4F4A3F", "damp": "#AB192D", "oracle": "#222222"}


def fly(job):
    variant = job[0]
    p = dict(kv.split("=") for kv in variant.split(",")[1:])
    RS.F_ROTOR_MAX = float(p.get("fmax", 10.0))     # the rotor limit used by the allocation (module global, per worker process)
    return AD.fly(job)


def jobs():
    S = json.loads(AD.SETTINGS.read_text())
    env = [(m, tr, l, s, w, S) for m in METHODS for w in WINDS for tr in TRAJS for l in LOADS for s in SEEDS]
    thr = [(f"{m},fmax={f:g}", tr, l, s, 2.0, S) for m in BASELINES for f in FMAX for tr in TRAJS for l in HEAVY for s in SEEDS]
    return env + thr


def run(workers):
    AD.FLIGHTS.mkdir(parents=True, exist_ok=True)
    todo = [j for j in jobs() if not (AD.FLIGHTS / f"{AD.stem(*j[:5])}.npz").exists()]
    print(f"{len(todo)} flights", flush=True)
    with Pool(min(workers, max(len(todo), 1))) as pool:
        for i, _ in enumerate(pool.imap_unordered(fly, todo), 1):
            if i % 200 == 0:
                print(f"{i}/{len(todo)}", flush=True)


def finished(v, w, loads, seeds=SEEDS):
    k = n = 0
    for tr in TRAJS:
        for l in loads:
            for s in seeds:
                k += not bool(np.load(AD.FLIGHTS / f"{AD.stem(v, tr, l, s, w)}.npz")["crashed"])
                n += 1
    return k, n


def gust_peak(w):
    """Typical strongest gust in a flight at this wind scale (median over the flights of ours of the peak wind speed)."""
    peaks = []
    for tr in TRAJS:
        for l in LOADS:
            for s in SEEDS:
                wl = np.load(AD.FLIGHTS / f"{AD.stem('damp', tr, l, s, w)}.npz")["wlog"]
                if len(wl):
                    peaks.append(float(wl[:, 3].max()))
    return float(np.median(peaks))


def report():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    peak = {w: gust_peak(w) for w in WINDS}
    R = {m: {w: {l: finished(m, w, (l,)) for l in LOADS} for w in WINDS} for m in METHODS}
    heavy = {m: {w: finished(m, w, HEAVY) for w in WINDS} for m in METHODS}
    out = ["# Operating envelope and thrust equivalence", "",
           f"Seeds {SEEDS[0]}-{SEEDS[-1]} (200-204 the test seeds; 205-209 new), slow line and zigzag, parcel picked up at 5 s. Settings chosen "
           f"on development seeds, nothing re-tuned: {AD.SETTINGS.read_text().strip()}. Wind x1 = gust standard deviation 1 m/s.", "",
           "## Heavy loads (0.3-0.5 kg): flights finished, by wind", "",
           "| Method | " + " | ".join(f"x{w:g} (gusts to ~{peak[w]:.1f} m/s)" for w in WINDS) + " |", "|---|" + "---|" * len(WINDS)]
    for m in METHODS:
        out.append(f"| {NAMES[m]} | " + " | ".join(f"{100 * heavy[m][w][0] / heavy[m][w][1]:.0f} %" for w in WINDS) + " |")
    out += ["", f"## Strongest wind each method handles with >= {100 * GOOD:.0f} % of flights finished, per load (20 flights per cell)", "",
            "| Method | " + " | ".join(f"{l:g} kg" for l in LOADS) + " |", "|---|" + "---|" * len(LOADS)]
    env = {}
    for m in METHODS:
        row = []
        for l in LOADS:
            ok = [w for w in WINDS if R[m][w][l][0] >= GOOD * R[m][w][l][1]]
            best = None                                   # the largest wind such that this and every weaker wind is >= GOOD
            for w in WINDS:
                if w in ok:
                    best = w
                else:
                    break
            env[(m, l)] = best
            row.append(f"x{best:g} (~{peak[best]:.1f} m/s)" if best else "below x1")
        out.append(f"| {NAMES[m]} | " + " | ".join(row) + " |")
    ours_k, ours_n = finished("damp", 2.0, HEAVY)
    out += ["", f"## Thrust equivalence: wind x2, heavy loads ({ours_n} flights per cell)", "",
            f"Ours on the standard 10 N rotors: **{ours_k} of {ours_n} ({100 * ours_k / ours_n:.0f} %)**.", "",
            "| Baseline | 10 N | " + " | ".join(f"{f:g} N (+{100 * (f / 10 - 1):.0f} %)" for f in FMAX) + " |", "|---|---|" + "---|" * len(FMAX)]
    thr = {}
    for m in BASELINES:
        ks = [finished(m, 2.0, HEAVY)] + [finished(f"{m},fmax={f:g}", 2.0, HEAVY) for f in FMAX]
        thr[m] = [k for k, _ in ks]
        out.append(f"| {NAMES[m]} | " + " | ".join(f"{k} ({100 * k / n:.0f} %)" for k, n in ks) + " |")
    out.append("")
    (PLOTS / "armature_envelope.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    (PLOTS / "armature_envelope.json").write_text(json.dumps(dict(
        gust_peak=peak, heavy={m: {str(w): v for w, v in d.items()} for m, d in heavy.items()},
        per_load={m: {str(w): {str(l): v for l, v in d2.items()} for w, d2 in d.items()} for m, d in R.items()},
        envelope={f"{m} {l:g}": e for (m, l), e in env.items()}, thrust=dict(ours=[ours_k, ours_n], fmax=[10.0, *FMAX], **thr)), indent=1))
    print("\n".join(out))

    fig, ax = plt.subplots(1, 2, figsize=(14, 4.8))
    for m in METHODS:
        ax[0].plot([peak[w] for w in WINDS], [100 * heavy[m][w][0] / heavy[m][w][1] for w in WINDS], "o-", color=COLORS[m], label=NAMES[m],
                   lw=3 if m == "damp" else 1.8)
    ax[0].axhline(100 * GOOD, color="#999", ls="--", lw=1)
    ax[0].set_xlabel("typical strongest gust in a flight (m/s)"); ax[0].set_ylabel("heavy-load flights finished (%)")
    ax[0].set_title("Heavy parcels (0.3-0.5 kg) vs wind"); ax[0].grid(alpha=0.3); ax[0].legend(fontsize=9); ax[0].set_ylim(0, 103)
    fs = [10.0, *FMAX]
    for m in BASELINES:
        ax[1].plot(fs, [100 * k / ours_n for k in thr[m]], "o-", color=COLORS[m], label=NAMES[m] + " with stronger motors")
    ax[1].axhline(100 * ours_k / ours_n, color=COLORS["damp"], lw=3, label="Ours on the standard 10 N motors")
    ax[1].set_xlabel("maximum thrust per rotor (N)"); ax[1].set_ylabel("heavy-load flights finished, wind x2 (%)")
    ax[1].set_title("How much stronger must the motors be to match ours?"); ax[1].grid(alpha=0.3); ax[1].legend(fontsize=9); ax[1].set_ylim(0, 103)
    fig.tight_layout(); fig.savefig(PLOTS / "armature_envelope.png", dpi=130); plt.close(fig)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("mode", choices=["run", "report"])
    a.add_argument("--workers", type=int, default=6)
    a = a.parse_args()
    run(a.workers) if a.mode == "run" else report()
