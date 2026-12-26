"""Compare controllers on the error-type grid from the proposal.

                    parametric (payload)        non-parametric (contact)
    slow            heavy payload, slow app.    soft compliant wall
    fast / sudden   payload jumps mid-contact   stiff wall, fast approach

plus "train" (random draws from the training ranges) and "ood" (outside them).

    python scripts/evaluate.py --episodes 20
    python scripts/evaluate.py --methods nominal dob rl_array rl_basic --episodes 30
    python scripts/evaluate.py --dim 3 --episodes 20          # 3-D quadrotor (uses runs/*3d*)
Results go to results/eval_table[_3d].md, results/eval[_3d].csv, results/eval_bars[_3d].png.
"""
import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from acrl import OOD_RANGES, TRAIN_RANGES, AerialContactEnv  # noqa: E402
from acrl.env3d import OOD_RANGES_3D, TRAIN_RANGES_3D, AerialContactEnv3D  # noqa: E402
from acrl.env_team import AerialContactEnvTeam  # noqa: E402
from acrl.rollout import run_episode  # noqa: E402

# Each condition: (ranges to sample from, fixed overrides)
CONDITIONS = {
    "param_slow":    (TRAIN_RANGES, dict(payload=0.45, v_approach=0.15, stiffness=8e3, payload_jump=None)),
    "param_fast":    (TRAIN_RANGES, dict(payload=0.1, v_approach=0.2, stiffness=8e3, payload_jump=(3.0, 0.45))),
    "nonparam_slow": (TRAIN_RANGES, dict(stiffness=2e3, damping_ratio=0.15, v_approach=0.15, payload=0.2, payload_jump=None)),
    "nonparam_fast": (TRAIN_RANGES, dict(stiffness=3e4, damping_ratio=0.15, v_approach=0.45, payload=0.2, payload_jump=None)),
    "train":         (TRAIN_RANGES, {}),
    "ood":           (OOD_RANGES, {}),
}
METRICS = ("success", "valid_frac", "force_rmse", "tilt_rms_deg", "peak_force", "contact_losses", "crashed")


def env_for(dim, robot="hframe"):
    if robot == "team":
        return AerialContactEnvTeam
    return AerialContactEnv3D if dim == 3 else AerialContactEnv


def ranges_for(ranges, dim):
    if dim == 3:
        return TRAIN_RANGES_3D if ranges is TRAIN_RANGES else OOD_RANGES_3D
    return ranges


def load_policy(run_dir: Path):
    """Returns (controller type, obs_set, policy fn) for a trained run."""
    from stable_baselines3 import PPO, SAC
    from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize

    name = run_dir.name
    obs_set = "basic" if "basic" in name else "array"
    controller = "rl+dob" if "dob" in name else "rl"
    try:
        model = PPO.load(run_dir / "model.zip", device="cpu")
    except Exception:
        model = SAC.load(run_dir / "model.zip", device="cpu")
    env_cls = env_for(3, "team") if "team" in name else env_for(3 if "3d" in name else 2)
    dummy = DummyVecEnv([lambda: env_cls(controller=controller, obs_set=obs_set)])
    vn = VecNormalize.load(str(run_dir / "vecnormalize.pkl"), dummy)
    vn.training, vn.norm_reward = False, False

    def policy(obs):
        return model.predict(vn.normalize_obs(obs[None]), deterministic=True)[0][0]

    return controller, obs_set, policy


def make_method(name):
    if name in ("nominal", "dob"):
        return name, "array", None
    run = ROOT / "runs" / name
    if not (run / "model.zip").exists():
        raise SystemExit(f"no trained model at {run} - train it first (scripts/train.py --name {name})")
    return load_policy(run)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--methods", nargs="+", default=None)
    ap.add_argument("--conditions", nargs="+", default=list(CONDITIONS))
    ap.add_argument("--episodes", type=int, default=20)
    ap.add_argument("--dim", type=int, default=2, choices=[2, 3])
    ap.add_argument("--robot", default="hframe", choices=["hframe", "team"])
    args = ap.parse_args()
    if args.robot == "team":
        args.dim = 3
    env_cls = env_for(args.dim, args.robot)
    sfx = "_team" if args.robot == "team" else ("_3d" if args.dim == 3 else "")

    methods = args.methods
    if methods is None:
        runs = [p.name for p in (ROOT / "runs").glob("*") if (p / "model.zip").exists()]
        tag = "team" if args.robot == "team" else "3d"
        methods = ["nominal", "dob"] + sorted(
            r for r in runs if (tag in r) == (args.dim == 3) and ("team" in r) == (args.robot == "team"))

    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    rows = []
    for mname in methods:
        controller, obs_set, policy = make_method(mname)
        for cname in args.conditions:
            ranges, fixed = CONDITIONS[cname]
            ranges = ranges_for(ranges, args.dim)
            res = []
            for ep in range(args.episodes):
                env = env_cls(controller=controller, obs_set=obs_set, ranges=ranges, params=fixed or None)
                m, _, _ = run_episode(env, policy=policy, seed=10_000 + ep)  # same seeds for every method
                res.append(m)
            row = dict(method=mname, condition=cname)
            for k in METRICS:
                row[k] = float(np.nanmean([float(r[k]) for r in res]))
            rows.append(row)
            print(f"{mname:12s} {cname:14s} " + " ".join(f"{k}={row[k]:.2f}" for k in METRICS), flush=True)

    with open(out / f"eval{sfx}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    # markdown table
    lines = ["| condition | method | success | valid frac | force RMSE (N) | tilt RMS (deg) | peak force (N) | contact losses | crash rate |",
             "|---|---|---|---|---|---|---|---|---|"]
    for cname in args.conditions:
        for r in (r for r in rows if r["condition"] == cname):
            lines.append(f"| {cname} | {r['method']} | {r['success']:.2f} | {r['valid_frac']:.2f} | {r['force_rmse']:.2f} | "
                         f"{r['tilt_rms_deg']:.2f} | {r['peak_force']:.1f} | {r['contact_losses']:.2f} | {r['crashed']:.2f} |")
    (out / f"eval_table{sfx}.md").write_text("\n".join(lines) + "\n")

    # bar charts
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.2))
    x = np.arange(len(args.conditions))
    w = 0.8 / len(methods)
    for ax, (key, label) in zip(axes, (("valid_frac", "valid-measurement fraction (higher is better)"),
                                       ("peak_force", "peak impact force, N (lower is better)"),
                                       ("force_rmse", "force RMSE in hold, N (lower is better)"))):
        for i, mname in enumerate(methods):
            vals = [next(r[key] for r in rows if r["method"] == mname and r["condition"] == c) for c in args.conditions]
            ax.bar(x + (i - (len(methods) - 1) / 2) * w, vals, w, label=mname)
        ax.set_xticks(x, args.conditions, rotation=25, ha="right")
        ax.set_title(label, fontsize=10)
        ax.grid(axis="y", alpha=0.3)
    axes[0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(out / f"eval_bars{sfx}.png", dpi=130)
    print(f"wrote {out / 'eval_table.md'}, {out / 'eval.csv'}, {out / 'eval_bars.png'}")


if __name__ == "__main__":
    main()
