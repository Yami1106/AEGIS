"""Demo: run one inspection scenario and show / record it.

    python scripts/demo.py                                   # side-by-side GIF + plots, nominal vs dob vs RL
    python scripts/demo.py --scenario nonparam_fast --methods nominal rl_array
    python scripts/demo.py --viewer --methods rl_array       # live interactive MuJoCo viewer
    python scripts/demo.py --viewer --dim 3 --methods rl3d_array   # live 3-D viewer

Outputs: results/demo_<scenario>.gif and results/demo_<scenario>.png
"""
import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

from acrl import AerialContactEnv  # noqa: E402
from acrl.rollout import run_episode  # noqa: E402
from scripts.evaluate import CONDITIONS, env_for, make_method, ranges_for  # noqa: E402


def label(frame, text):
    img = Image.fromarray(frame)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 330, 34], fill=(0, 0, 0))
    d.text((10, 10), text, fill=(255, 255, 255))
    return np.asarray(img)


def run_viewer(method, fixed, dim=2):
    import mujoco.viewer

    controller, obs_set, policy = make_method(method)
    env = env_for(dim)(controller=controller, obs_set=obs_set, params=fixed)
    obs, _ = env.reset(seed=0)
    with mujoco.viewer.launch_passive(env.model, env.data) as v:
        v.opt.geomgroup[3] = 0  # hide collision geoms
        v.opt.flags[mujoco.mjtVisFlag.mjVIS_CONTACTFORCE] = 1
        while v.is_running():
            t0 = time.time()
            a = np.zeros(2) if policy is None else policy(obs)
            obs, r, term, trunc, info = env.step(a)
            v.sync()
            if term or trunc:
                print(info["ep"])
                obs, _ = env.reset()
            time.sleep(max(0.0, env.dt - (time.time() - t0)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", default="nonparam_fast", choices=list(CONDITIONS))
    ap.add_argument("--methods", nargs="+", default=None)
    ap.add_argument("--seed", type=int, default=3)
    ap.add_argument("--viewer", action="store_true")
    ap.add_argument("--dim", type=int, default=2, choices=[2, 3])
    args = ap.parse_args()

    ranges, fixed = CONDITIONS[args.scenario]
    ranges = ranges_for(ranges, args.dim)
    methods = args.methods
    if methods is None:
        rl = "rl3d_array" if args.dim == 3 else "rl_array"
        methods = ["nominal", "dob"] + ([rl] if (ROOT / "runs" / rl / "model.zip").exists() else [])

    if args.viewer:
        return run_viewer(methods[-1], fixed or None, args.dim)

    traces, videos = {}, {}
    for mname in methods:
        controller, obs_set, policy = make_method(mname)
        env = env_for(args.dim)(controller=controller, obs_set=obs_set, ranges=ranges, params=fixed or None)
        m, tr, frames = run_episode(env, policy=policy, seed=args.seed, record_frames=True, frame_every=3)
        env.close()
        traces[mname] = tr
        videos[mname] = [label(f, f"{mname}  t={i * 0.03:.2f}s") for i, f in enumerate(frames)]
        print(f"{mname:10s} " + " ".join(f"{k}={v:.2f}" for k, v in m.items() if not isinstance(v, bool)) + f" success={m['success']}")

    out = ROOT / "results"
    out.mkdir(exist_ok=True)

    # side-by-side GIF (downscaled), padded to the longest episode
    n = max(len(v) for v in videos.values())
    tiles = []
    for i in range(n):
        row = [v[min(i, len(v) - 1)] for v in videos.values()]
        tiles.append(Image.fromarray(np.concatenate(row, axis=1)).resize((480 * len(row), 270)))
    tiles[0].save(out / f"demo_{args.scenario}.gif", save_all=True, append_images=tiles[1:], duration=30, loop=0)

    # signals
    fig, axes = plt.subplots(4, 1, figsize=(10, 9), sharex=True)
    for mname, tr in traces.items():
        axes[0].plot(tr["t"], tr["force_true"], label=mname)
        axes[1].plot(tr["t"], np.clip(tr["gap_true"], -0.01, 0.6), label=mname)
        axes[2].plot(tr["t"], np.rad2deg(tr["tilt"]), label=mname)
        axes[3].plot(tr["t"], tr["d_F"], label=f"{mname} F_n_hat")
    axes[0].axhline(5.0, color="k", ls="--", lw=0.8)
    axes[0].axhspan(4.0, 6.0, color="g", alpha=0.08)
    axes[0].set_ylabel("contact force (N)")
    axes[0].set_ylim(-1, 40)
    axes[1].set_ylabel("tip-wall gap (m)")
    axes[2].set_ylabel("probe tilt (deg)")
    axes[2].axhspan(-3, 3, color="g", alpha=0.08)
    axes[3].set_ylabel("model correction F_n_hat (N)")
    axes[3].set_xlabel("time (s)")
    for ax in axes:
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8, loc="upper right")
    fig.suptitle(f"scenario: {args.scenario}  params: {fixed}", fontsize=9)
    fig.tight_layout()
    fig.savefig(out / f"demo_{args.scenario}.png", dpi=120)
    print(f"wrote {out / f'demo_{args.scenario}.gif'} and .png")


if __name__ == "__main__":
    main()
