"""
Neural-Fly on its home turf (PREREGISTRATION.md, "Neural-Fly in steady wind"): the setting of the Neural-Fly paper is steady wind
(wind-tunnel fans) at several speeds, where the residual force depends on the robot's state and a learned model can predict it.

  collect   payload-aware flight + arm damping, steady wind 0 / 1.5 / 3 / 4.5 / 6 m/s along +x with light turbulence (gust scale x0.3),
            seeds 420-435 (never used elsewhere), both paths, all loads: the 5 wind speeds are DAIML's 5 domains
  train     the same DAIML training as neural_fly.py (phi network, adversarial domain loss), on this data
  evaluate  steady wind 3 and 5 m/s (+x) with light turbulence, development seeds 300-319, heavy parcels: every method, Neural-Fly with
            its steady-wind model ("nf_steady") and with the gust-trained model ("nf")

    python Code/paper/nf_steady.py collect | train | evaluate
"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as H  # noqa: E402
import neural_fly as N  # noqa: E402

LOCAL = H.ROOT.parent / "Capstone_local_files" / "neural_fly_steady"
SPEEDS = (0.0, 1.5, 3.0, 4.5, 6.0)
SEEDS = tuple(range(420, 436))
TURB = 0.3


def collect_one(job):
    traj, load, seed, speed = job
    f = LOCAL / "training_data" / f"w{speed:g}_{traj}_{load:g}kg_seed{seed}.npy"
    if f.exists():
        return
    env = N.NeuralFlyEnv()
    env.start(traj, "payload", load, seed, N.flight_seed(traj, load, seed), TURB)
    env.zeta = 1.0
    env.setup_nf(None, record=True)
    H.apply_perturbation(env, {"steady": [speed, 0.0, 0.0]}, N.flight_seed(traj, load, seed))
    env.run()
    rec = np.asarray(env.rec, np.float32)
    if env.stats["crashed"] and len(rec):
        rec = rec[rec[:, 0] < rec[-1, 0] - 1.0]
    np.save(f, rec)


def collect(workers=22):
    from multiprocessing import Pool
    (LOCAL / "training_data").mkdir(parents=True, exist_ok=True)
    jobs = [(tr, l, s, w) for w in SPEEDS for tr in N.TRAJS for l in N.LOADS for s in SEEDS]
    with Pool(workers) as p:
        for i, _ in enumerate(p.imap_unordered(collect_one, jobs), 1):
            if i % 100 == 0:
                print(f"{i}/{len(jobs)}", flush=True)


def train():
    """neural_fly.train with this data, its own domains, model file and report (nothing of the gust-trained model is touched)."""
    N.DATA, N.TRAIN_WINDS, N.TRAIN_SEEDS = LOCAL / "training_data", SPEEDS, SEEDS
    N.LOCAL, N.MODEL = LOCAL, LOCAL / "neural_fly_steady_model.npz"
    N.PLOTS = H.PLOTS / "paper" / "nf_steady"
    N.PLOTS.mkdir(parents=True, exist_ok=True)
    N.train()


def evaluate(workers=22):
    cfg = H.load_config()
    jobs = []
    for speed in (3.0, 5.0):
        for m in ("ours", "nf", "nf_steady", "l1", "indi", "pidi", "nmpc"):
            p = H.method_params("nf" if m == "nf_steady" else m, cfg)
            for tr in cfg["trajs"]:
                for l in cfg["heavy"]:
                    for s in range(cfg["seeds"]["dev"][0], cfg["seeds"]["dev"][1] + 1):
                        jobs.append((f"steady/{speed:g}ms", m, tr, l, s, TURB, p, {"steady": [speed, 0.0, 0.0]}, ""))
    H.run_jobs(jobs, workers, "steady wind")


if __name__ == "__main__":
    {"collect": collect, "train": train, "evaluate": evaluate}[sys.argv[1]]()
# Cups_Y1106
