"""
Test: the analytic load mass (calibrated torque readings, arm_analytic.py) as the ground truth, against our Bayesian (momentum)
estimate, in the realistic simulator. Every method flies with its own estimate driving the controller.

Flights (20 s, arm moving through random poses; every flight starts empty for 3 s):
    line_carry     slow line, the load is picked up at 3 s and carried to the end
    line_grab      slow line, grabbed at 5 s, released at 14 s
    zigzag_carry   zigzag, picked up at 3 s
    zigzag_grab    zigzag, grabbed at 5 s, released at 14 s
Loads 0.1, 0.15, 0.2 kg, at the end effector. Test seeds 200-204 (all settings were fixed on seeds 300-302 before these flights).
Methods (whose estimate the controller uses): none, true (reference: told the true load), analytic, bayes (uncalibrated, our earlier
result), bayes_cal (thrust calibrated in the empty start). In every flight all estimators run; in the 'true' flights they all watch the
very same flight, which gives a like-for-like comparison.

Scores (fixed before the test flights):
    accuracy    100 x (1 - mean |estimate - true| / true load), over the time the load is held, leaving out 1.5 s after each grab
                (the estimate needs a moment to see it); also the share of flights at 90 % or better
    RMS error, bias (g); error while the gripper is empty (g)
    agreement with the ground truth: RMS difference between the Bayesian and the analytic estimate in the same flights
    tracking    RMS distance from the path (cm) and crashes, compared with the 'true' reference

Usage (from the repo root):
    python Code/calib_compare.py run --workers 6
    python Code/calib_compare.py report
Outputs: Plots/ (results.md, results.json, accuracy_and_tracking.png, grab_and_release.png); raw logs outside the repository, in ../Capstone_local_files/analytical_method_flights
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

ROOT = Path(__file__).resolve().parent.parent
PLOTS = ROOT / "Plots"
# raw flight logs: kept outside the repository (not in git; `run` recreates them)
FLIGHTS = Path(os.environ.get("CAPSTONE_FLIGHTS", ROOT.parent / "Capstone_local_files" / "analytical_method_flights"))
SCENARIOS = {"line_carry": ("line", "carry"), "line_grab": ("line", "grab"), "zigzag_carry": ("zigzag", "carry"), "zigzag_grab": ("zigzag", "grab")}
SCEN_NAMES = {"line_carry": "Slow line, picked up at 3 s", "line_grab": "Slow line, grab at 5 s, release at 14 s",
              "zigzag_carry": "Zigzag, picked up at 3 s", "zigzag_grab": "Zigzag, grab at 5 s, release at 14 s"}
LOADS = (0.1, 0.15, 0.2)
SEEDS = (200, 201, 202, 203, 204)
METHODS = ("none", "true", "analytic", "bayes", "bayes_cal")
NAMES = {"none": "No estimate", "true": "Told the true load (reference)", "analytic": "Analytic ground truth (calibrated torques)",
         "analytic_uncal": "Analytic, uncalibrated (earlier)", "bayes": "Bayesian momentum, uncalibrated (earlier)",
         "bayes_cal": "Bayesian momentum, thrust calibrated"}
COLORS = {"none": "#B2B7BB", "true": "#222222", "analytic": "#2C6A8C", "analytic_uncal": "#9EC3D6", "bayes": "#B7A079", "bayes_cal": "#AB192D"}
COL = {"analytic": 2, "analytic_uncal": 3, "bayes": 4, "bayes_cal": 5}
DURATION, SKIP = 20.0, 1.5


def schedule(kind, load):
    return [(0.0, 0.0), (3.0, load)] if kind == "carry" else [(0.0, 0.0), (5.0, load), (14.0, 0.0)]


def stem(scen, load, method, seed):
    return f"{scen}_{load:g}kg_{method}_seed{seed}"


def fly(job):
    from calibrated_load import CalibLoadEnv
    from moving_arm import ARM_SEG
    scen, load, method, seed = job
    traj, kind = SCENARIOS[scen]
    flight_seed = 10_000 * seed + 100 * list(SCENARIOS).index(scen) + LOADS.index(load)   # same robot, sensors and wind for every method
    env = CalibLoadEnv()
    env.reset(traj, DURATION, seed, schedule(kind, load), method, flight_seed, arm="random", arm_seg=ARM_SEG["normal"])
    L, E = env.run()
    np.savez_compressed(FLIGHTS / f"{stem(*job)}.npz", log=L, est=E, crashed=env.stats["crashed"], truth=json.dumps(env.truth))
    return stem(*job), bool(env.stats["crashed"])


def run(workers):
    FLIGHTS.mkdir(parents=True, exist_ok=True)
    jobs = [(s, l, m, seed) for s in SCENARIOS for l in LOADS for m in METHODS for seed in SEEDS]
    jobs = [j for j in jobs if not (FLIGHTS / f"{stem(*j)}.npz").exists()]
    print(f"{len(jobs)} flights", flush=True)
    with Pool(min(workers, max(len(jobs), 1))) as pool:
        for i, (name, crashed) in enumerate(pool.imap_unordered(fly, jobs), 1):
            if crashed or i % 25 == 0:
                print(f"{i}/{len(jobs)} {name}{'  CRASHED' if crashed else ''}", flush=True)


def masks(E, kind):
    t, held = E[:, 0], E[:, 1] > 0
    changes = (3.0,) if kind == "carry" else (5.0, 14.0)
    settle = np.zeros(len(t), bool)
    for tc in changes:
        settle |= (t >= tc) & (t < tc + SKIP)
    return held & ~settle, (~held) & (t >= 3.0) & ~settle


def scores(E, kind, load, col):
    loaded, empty = masks(E, kind)
    err = E[loaded, col] - E[loaded, 1]
    return dict(acc=100 * (1 - np.mean(np.abs(err)) / load), rms_g=1000 * np.sqrt(np.mean(err**2)), bias_g=1000 * np.mean(err),
                empty_g=1000 * np.mean(np.abs(E[empty, col])) if empty.any() else np.nan)


def evaluate():
    rows = []
    for scen, (traj, kind) in SCENARIOS.items():
        for load in LOADS:
            for seed in SEEDS:
                for m in METHODS:
                    z = np.load(FLIGHTS / f"{stem(scen, load, m, seed)}.npz")
                    L, E, crashed = z["log"], z["est"], bool(z["crashed"])
                    e = np.linalg.norm(L[:, 1:4] - L[:, 4:7], axis=1) * 100
                    r = dict(scenario=scen, load=load, seed=seed, method=m, crashed=crashed, truth=json.loads(str(z["truth"])),
                             tracking_cm=float(np.sqrt(np.mean(e[L[:, 0] >= 2.0] ** 2))))
                    if not crashed:
                        if m in COL:
                            r["own"] = scores(E, kind, load, COL[m])
                        if m == "true":
                            r["watch"] = {k: scores(E, kind, load, c) for k, c in COL.items()}
                            loaded, _ = masks(E, kind)
                            r["agree_g"] = {k: 1000 * float(np.sqrt(np.mean((E[loaded, COL[k]] - E[loaded, 2]) ** 2))) for k in ("bayes", "bayes_cal")}
                            r["kT_hat"], r["kT_true"] = float(E[-1, 7]), r["truth"]["k_T"]
                    rows.append(r)
    return rows


def report():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rows = evaluate()
    PLOTS.mkdir(parents=True, exist_ok=True)
    (PLOTS / "results.json").write_text(json.dumps(rows, indent=1))
    mean = lambda v: float(np.mean(v)) if len(v) else float("nan")
    true_rows = [r for r in rows if r["method"] == "true" and "watch" in r]

    L = ["# Analytic ground truth vs Bayesian load estimate (calibrated, realistic simulator)", "",
         f"{len(rows)} test flights: {len(SCENARIOS)} flight types x {len(LOADS)} loads x {len(SEEDS)} seeds (200-204) x {len(METHODS)} methods. "
         "Settings were fixed on seeds 300-302 before these flights.", "",
         "## 1. Same flights for every estimator (the controller is told the true load; all estimators watch)", "",
         "| Estimator | Accuracy (mean) | Worst flight | Flights at 90 % or better | RMS error | Bias | Error while empty |", "|---|---|---|---|---|---|---|"]
    for k in COL:
        acc = [r["watch"][k]["acc"] for r in true_rows]
        L.append(f"| {NAMES[k]} | {mean(acc):.1f} % | {min(acc):.1f} % | {100 * np.mean(np.array(acc) >= 90):.0f} % ({sum(a >= 90 for a in acc)} of {len(acc)}) | "
                 f"{mean([r['watch'][k]['rms_g'] for r in true_rows]):.1f} g | {mean([r['watch'][k]['bias_g'] for r in true_rows]):+.1f} g | "
                 f"{mean([r['watch'][k]['empty_g'] for r in true_rows if not np.isnan(r['watch'][k]['empty_g'])]):.1f} g |")
    L += ["", "Agreement with the analytic ground truth (RMS difference while the load is held, same flights): "
          + ", ".join(f"{NAMES[k]} {mean([r['agree_g'][k] for r in true_rows]):.1f} g" for k in ("bayes", "bayes_cal")) + ".",
          f"Thrust calibration: real-to-commanded thrust ratio found to within {np.median([abs(r['kT_hat'] - r['kT_true']) for r in true_rows]) * 100:.1f} % (median), "
          "which also absorbs the robot's own mass error.", "",
          "## 2. Each method flying with its own estimate", "",
          "| Method | Accuracy (mean) | Flights at 90 % or better | RMS error | Tracking RMS | Crashes |", "|---|---|---|---|---|---|"]
    for m in METHODS:
        sel = [r for r in rows if r["method"] == m]
        fin = [r for r in sel if not r["crashed"]]
        own = [r["own"] for r in fin if "own" in r]
        acc = [o["acc"] for o in own]
        L.append(f"| {NAMES[m]} | " + (f"{mean(acc):.1f} % | {100 * np.mean(np.array(acc) >= 90):.0f} % | {mean([o['rms_g'] for o in own]):.1f} g | " if own else "- | - | - | ")
                 + f"{mean([r['tracking_cm'] for r in fin]):.1f} cm | {sum(r['crashed'] for r in sel)} of {len(sel)} |")
    L += ["", "## 3. Accuracy by load and flight type (same flights, section 1)", "", "| Flight | Load | " + " | ".join(NAMES[k] for k in COL) + " |",
          "|---|---|" + "---|" * len(COL)]
    for scen in SCENARIOS:
        for load in LOADS:
            sel = [r for r in true_rows if r["scenario"] == scen and r["load"] == load]
            L.append(f"| {SCEN_NAMES[scen]} | {load:g} kg | " + " | ".join(f"{mean([r['watch'][k]['acc'] for r in sel]):.1f} %" for k in COL) + " |")
    crashed_true = [f"{r['scenario']} {r['load']:g} kg seed {r['seed']}" for r in rows if r["method"] == "true" and r["crashed"]]
    L += ["", f"Reference flights (told the true load) that crashed: {', '.join(crashed_true) if crashed_true else 'none'}. "
          "A crash there is the flight controller's limit, not an estimator's; those flights are left out of section 1."]
    (PLOTS / "results.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))

    PLOTS.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(14, 4.8))
    ks = list(COL)
    w = 0.8 / len(ks)
    for i, k in enumerate(ks):
        vals = [mean([r["watch"][k]["acc"] for r in true_rows if r["load"] == l]) for l in LOADS]
        b = axes[0].bar(np.arange(len(LOADS)) + (i - (len(ks) - 1) / 2) * w, vals, w, color=COLORS[k], label=NAMES[k])
        axes[0].bar_label(b, fmt="%.0f", fontsize=8)
    axes[0].axhline(90, color="#AB192D", ls="--", lw=1)
    axes[0].text(2.45, 91, "90 %", color="#AB192D", fontsize=8, ha="right")
    axes[0].set_xticks(range(len(LOADS)), [f"{l:g} kg" for l in LOADS]); axes[0].set_ylim(0, 105)
    axes[0].set_ylabel("load mass accuracy (%)"); axes[0].set_title("Same flights, all estimators watching (higher is better)")
    axes[0].grid(axis="y", alpha=0.3)
    h, lab = axes[0].get_legend_handles_labels()
    for i, m in enumerate(METHODS):
        sel = [r for r in rows if r["method"] == m]
        fin = [r["tracking_cm"] for r in sel if not r["crashed"]]
        axes[1].bar(i, mean(fin), color=COLORS[m])
        axes[1].text(i, mean(fin) + 0.4, f"{mean(fin):.0f} cm\n{sum(r['crashed'] for r in sel)} crashes", ha="center", fontsize=8)
    axes[1].set_xticks(range(len(METHODS)), ["No estimate", "True load", "Analytic", "Bayesian", "Bayesian,\ncalibrated"], fontsize=9)
    axes[1].set_ylabel("tracking RMS (cm), finished flights"); axes[1].set_title("Each method flying with its own estimate"); axes[1].grid(axis="y", alpha=0.3)
    fig.legend(h, lab, loc="lower center", ncol=3, fontsize=9, frameon=False)
    fig.tight_layout(rect=(0, 0.1, 1, 1)); fig.savefig(PLOTS / "accuracy_and_tracking.png", dpi=130); plt.close(fig)

    fig, ax = plt.subplots(figsize=(11, 4.2))
    E = np.load(FLIGHTS / f"{stem('zigzag_grab', 0.15, 'true', SEEDS[0])}.npz")["est"]
    ax.plot(E[:, 0], E[:, 1], color=COLORS["true"], lw=2.5, label="true load")
    for k in ("analytic", "bayes", "bayes_cal"):
        ax.plot(E[:, 0], E[:, COL[k]], color=COLORS[k], lw=1.6, label=NAMES[k])
    ax.set_xlabel("time (s)"); ax.set_ylabel("load estimate (kg)"); ax.set_ylim(-0.1, 0.3); ax.grid(alpha=0.3); ax.legend(fontsize=8, loc="upper right")
    ax.set_title("Zigzag, 0.15 kg grabbed at 5 s and released at 14 s (test seed 200): all estimators watching the same flight")
    fig.tight_layout(); fig.savefig(PLOTS / "grab_and_release.png", dpi=130); plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["run", "report"])
    p.add_argument("--workers", type=int, default=6)
    a = p.parse_args()
    run(a.workers) if a.mode == "run" else report()
