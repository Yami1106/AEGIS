"""Train the learned model correction with PPO (or SAC).

    python scripts/train.py --steps 2000000                     # RL, full sensor array obs
    python scripts/train.py --obs basic --name rl_basic          # ablation: no pre-contact obs
    python scripts/train.py --controller rl+dob --name rl_dob    # residual on top of the DOB
    python scripts/train.py --dim 3 --name rl3d_array            # 3-D quadrotor
    python scripts/train.py --robot team --name rlteam_array     # team drone + 4-DoF arm
"""
import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
from stable_baselines3 import PPO, SAC  # noqa: E402
from stable_baselines3.common.callbacks import BaseCallback, CheckpointCallback  # noqa: E402
from stable_baselines3.common.env_util import make_vec_env  # noqa: E402
from stable_baselines3.common.vec_env import SubprocVecEnv, VecNormalize  # noqa: E402

from acrl import AerialContactEnv  # noqa: E402
from acrl.env3d import AerialContactEnv3D  # noqa: E402
from acrl.env_team import AerialContactEnvTeam  # noqa: E402


class EpisodeMetrics(BaseCallback):
    """Logs proposal metrics (valid fraction, peak force, contact losses) at episode end."""

    def __init__(self):
        super().__init__()
        self.buf = []

    def _on_step(self):
        for done, info in zip(self.locals["dones"], self.locals["infos"]):
            if done:
                ep = info["ep"]
                self.buf.append((ep["valid_steps"] / 600.0, ep["peak_force"], ep["losses"], float(info.get("TimeLimit.truncated", False))))
        if len(self.buf) >= 50:
            v, p, l, ok = np.mean(self.buf, axis=0)
            self.logger.record("inspect/valid_frac", v)
            self.logger.record("inspect/peak_force", p)
            self.logger.record("inspect/contact_losses", l)
            self.logger.record("inspect/no_crash", ok)
            self.buf.clear()
        return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--algo", default="ppo", choices=["ppo", "sac"])
    ap.add_argument("--controller", default="rl", choices=["rl", "rl+dob"])
    ap.add_argument("--obs", default="array", choices=["array", "basic"])
    ap.add_argument("--steps", type=int, default=2_000_000)
    ap.add_argument("--n-envs", type=int, default=12)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--name", default=None)
    ap.add_argument("--dim", type=int, default=2, choices=[2, 3])
    ap.add_argument("--robot", default="hframe", choices=["hframe", "team"], help="team = team/aerial_manipulator_custom.xml (3-D)")
    ap.add_argument("--tb", default=None, help="tensorboard log dir (keep the path short on Windows)")
    args = ap.parse_args()

    name = args.name or f"{args.algo}{args.dim}d_{args.controller.replace('+', '_')}_{args.obs}"
    out = ROOT / "runs" / name
    out.mkdir(parents=True, exist_ok=True)

    env_kwargs = dict(controller=args.controller, obs_set=args.obs)
    env_cls = AerialContactEnvTeam if args.robot == "team" else (AerialContactEnv3D if args.dim == 3 else AerialContactEnv)
    venv = make_vec_env(env_cls, n_envs=args.n_envs, seed=args.seed, env_kwargs=env_kwargs,
                        vec_env_cls=SubprocVecEnv if args.n_envs > 1 else None)
    venv = VecNormalize(venv, norm_obs=True, norm_reward=True, clip_obs=10.0, gamma=0.99)

    if args.algo == "ppo":
        model = PPO("MlpPolicy", venv, n_steps=1024, batch_size=2048, n_epochs=10, learning_rate=3e-4,
                    gamma=0.99, gae_lambda=0.95, clip_range=0.2, ent_coef=0.0,
                    policy_kwargs=dict(net_arch=[128, 128], log_std_init=-1.5),
                    tensorboard_log=args.tb, seed=args.seed, verbose=1)
    else:
        model = SAC("MlpPolicy", venv, learning_rate=3e-4, buffer_size=500_000, batch_size=512,
                    train_freq=1, gradient_steps=1, policy_kwargs=dict(net_arch=[256, 256], log_std_init=-1.0),
                    tensorboard_log=args.tb, seed=args.seed, verbose=1)

    ckpt = CheckpointCallback(save_freq=max(200_000 // args.n_envs, 1), save_path=str(out / "ckpt"),
                              name_prefix="model", save_vecnormalize=True)
    t0 = time.time()
    model.learn(total_timesteps=args.steps, callback=[EpisodeMetrics(), ckpt], progress_bar=False)
    model.save(out / "model")
    venv.save(str(out / "vecnormalize.pkl"))
    print(f"saved {out} in {(time.time() - t0) / 60:.1f} min")


if __name__ == "__main__":
    main()
