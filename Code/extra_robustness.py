"""
EXTRA (beyond this week's result): how robust is each load estimate? Two sweeps, on the same test flights as calib_compare.py.

    wind    gusts of 0, 1, 2 and 3 m/s (standard deviation; this week's test used 1 m/s). The prediction from the physics: the
            joint torques do not feel the wind, so the analytic estimate should hold, while the Bayesian (momentum) estimate,
            whose equation includes every force on the whole robot, should get worse as the wind grows.
    drift   the torque reading's scale drifts by 0, 2 or 5 % after the bench calibration (temperature, wear). This is the
            analytic method's weak spot: the arm's own torque is several times the load's, so a small scale error on it
            becomes a large error on the load.

In every flight the controller is told the true load, so all estimators watch exactly the same flight. Wind 1 m/s with no drift
is this week's test itself (its numbers must come out the same). Test seeds 200-204, nothing tuned here.

Usage (from the repo root):
    python Code/extra_robustness.py run --workers 6
    python Code/extra_robustness.py report
Outputs: Plots/extra_robustness.md, Plots/extra_robustness.json, Plots/extra_robustness.png
Raw logs: ../Capstone_local_files/extra_robustness_flights (outside the repository)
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
from calib_compare import COL, COLORS, DURATION, LOADS, NAMES, PLOTS, ROOT, SCENARIOS, SEEDS, schedule, scores  # noqa: E402

FLIGHTS = Path(os.environ.get("CAPSTONE_EXTRA_FLIGHTS", ROOT.parent / "Capstone_local_files" / "extra_robustness_flights"))
WINDS = (0.0, 1.0, 2.0, 3.0)                 # m/s gust standard deviation
DRIFTS = (0.0, 0.02, 0.05)                   # torque-reading scale drift after calibration
SHOW = ("analytic", "bayes_cal", "bayes")
CASES = [("wind", w, 0.0) for w in WINDS] + [("drift", 1.0, d) for d in DRIFTS if d > 0]


class ScaledNormal:
    """Wraps the flight's random generator so that the wind gusts (its only use after the reset) are k times stronger."""

    def __init__(self, rng, k):
        self.rng, self.k = rng, k

    def normal(self, *a, **kw):
        return self.k * self.rng.normal(*a, **kw)

    def __getattr__(self, name):
        return getattr(self.rng, name)


def stem(case, wind, drift, scen, load, seed):
    return f"{case}_w{wind:g}_d{drift:g}_{scen}_{load:g}kg_seed{seed}"


def fly(job):
    from calibrated_load import CalibLoadEnv
    from moving_arm import ARM_SEG
    case, wind, drift, scen, load, seed = job
    traj, kind = SCENARIOS[scen]
    flight_seed = 10_000 * seed + 100 * list(SCENARIOS).index(scen) + LOADS.index(load)      # the same robot as this week's test
    env = CalibLoadEnv()
    env.reset(traj, DURATION, seed, schedule(kind, load), "true", flight_seed, arm="random", arm_seg=ARM_SEG["normal"])
    env.rrng = ScaledNormal(env.rrng, wind)
    env.k_tau = env.k_tau * (1.0 + drift)                         # the sensor drifts after the bench calibration
    L, E = env.run()
    np.savez_compressed(FLIGHTS / f"{stem(*job)}.npz", log=L, est=E, crashed=env.stats["crashed"])
    return stem(*job), bool(env.stats["crashed"])


def jobs():
    return [(c, w, d, s, l, seed) for c, w, d in CASES for s in SCENARIOS for l in LOADS for seed in SEEDS]


def run(workers):
    FLIGHTS.mkdir(parents=True, exist_ok=True)
    todo = [j for j in jobs() if not (FLIGHTS / f"{stem(*j)}.npz").exists()]
    print(f"{len(todo)} flights", flush=True)
    with Pool(min(workers, max(len(todo), 1))) as pool:
        for i, (name, crashed) in enumerate(pool.imap_unordered(fly, todo), 1):
            if crashed or i % 25 == 0:
                print(f"{i}/{len(todo)} {name}{'  CRASHED' if crashed else ''}", flush=True)


def report():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rows = []
    for j in jobs():
        case, wind, drift, scen, load, seed = j
        z = np.load(FLIGHTS / f"{stem(*j)}.npz")
        r = dict(case=case, wind=wind, drift=drift, scenario=scen, load=load, seed=seed, crashed=bool(z["crashed"]))
        if not r["crashed"]:
            E = z["est"]
            r["watch"] = {k: scores(E, SCENARIOS[scen][1], load, COL[k]) for k in COL}
        rows.append(r)
    PLOTS.mkdir(parents=True, exist_ok=True)
    (PLOTS / "extra_robustness.json").write_text(json.dumps(rows, indent=1))
    mean = lambda v: float(np.mean(v)) if len(v) else float("nan")

    def summary(sel):
        ok = [r for r in sel if "watch" in r]
        return {k: (mean([r["watch"][k]["acc"] for r in ok]), mean([r["watch"][k]["rms_g"] for r in ok]),
                    sum(r["watch"][k]["acc"] >= 90 for r in ok), len(ok)) for k in COL}, sum(r["crashed"] for r in sel), len(sel)

    L = ["# EXTRA: robustness of the load estimates (beyond this week's result)", "",
         "Same test flights as this week's test (seeds 200-204, 4 flight types x 3 loads); the controller is told the true load, so all "
         "estimators watch the same flights. Flights that crash are left out (the crash is the flight controller's, not an estimator's).", "",
         "## Wind (gust standard deviation; this week's test used 1 m/s)", "",
         "| Wind | " + " | ".join(NAMES[k] for k in SHOW) + " | Crashed flights |", "|---|" + "---|" * (len(SHOW) + 1)]
    wind_sum = {}
    for w in WINDS:
        s, nc, n = summary([r for r in rows if r["case"] == "wind" and r["wind"] == w])
        wind_sum[w] = s
        L.append(f"| {w:g} m/s | " + " | ".join(f"{s[k][0]:.1f} % ({s[k][1]:.0f} g; {s[k][2]} of {s[k][3]} at 90 %+)" for k in SHOW) + f" | {nc} of {n} |")
    L += ["", "## Torque-reading drift after the bench calibration (wind 1 m/s)", "",
          "| Drift | " + " | ".join(NAMES[k] for k in SHOW) + " | Crashed flights |", "|---|" + "---|" * (len(SHOW) + 1)]
    drift_sum = {}
    for d in DRIFTS:
        sel = [r for r in rows if (r["case"] == "drift" and r["drift"] == d) or (d == 0 and r["case"] == "wind" and r["wind"] == 1.0)]
        s, nc, n = summary(sel)
        drift_sum[d] = s
        L.append(f"| {100 * d:g} % | " + " | ".join(f"{s[k][0]:.1f} % ({s[k][1]:.0f} g; {s[k][2]} of {s[k][3]} at 90 %+)" for k in SHOW) + f" | {nc} of {n} |")
    (PLOTS / "extra_robustness.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.6))
    for k in SHOW:
        axes[0].plot(WINDS, [wind_sum[w][k][0] for w in WINDS], "o-", color=COLORS[k], lw=2, label=NAMES[k])
        axes[1].plot([100 * d for d in DRIFTS], [drift_sum[d][k][0] for d in DRIFTS], "o-", color=COLORS[k], lw=2, label=NAMES[k])
    for ax in axes:
        ax.axhline(90, color="#AB192D", ls="--", lw=1)
        ax.set_ylabel("load mass accuracy (%)"); ax.grid(alpha=0.3); ax.set_ylim(min(0, ax.get_ylim()[0]), 102)
    axes[0].set_xlabel("wind gusts, standard deviation (m/s)"); axes[0].set_title("Wind: the joint torques do not feel it")
    axes[0].axvline(1.0, color="0.6", ls=":", lw=1); axes[0].text(1.03, 5, "this week's test", fontsize=8, color="0.4")
    axes[1].set_xlabel("torque-reading scale drift after calibration (%)"); axes[1].set_title("Sensor drift: the analytic method's weak spot")
    h, lab = axes[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", ncol=3, fontsize=9, frameon=False)
    fig.suptitle("EXTRA: robustness of the load estimates (same flights for every estimator)")
    fig.tight_layout(rect=(0, 0.08, 1, 1)); fig.savefig(PLOTS / "extra_robustness.png", dpi=130); plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["run", "report"])
    p.add_argument("--workers", type=int, default=6)
    a = p.parse_args()
    run(a.workers) if a.mode == "run" else report()
