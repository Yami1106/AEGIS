"""
Event-triggered residual RL for the pickup (third RL attempt; Addendum F).

Why: the failure analysis (counterfactual.py) found that a third of the failed missions of ours at its best fixed setting are a parcel
jolt in the first second after the grasp, and that a bounded 0.1 g correction of the flight command just before the jolt saves 8 of
those 13 (oracle, future wind known). With light parcels most failures are a jolt 0.64 s after the grasp, when the arm reaches out.
The grasp is a known event, so learning can be confined to a short window.

What the policy does: from the grasp (5.0 s) to 2 s after it, at 25 Hz, it adds a bounded horizontal acceleration to the final command
of our unchanged controller (harness._acc_cap, res_acc), |a| <= 0.1 g per axis, in the heading frame. Before and after the window it
does nothing.
Observation (onboard signals only, heading frame; 34 numbers): path and velocity error, gravity direction in the body, body rates,
the wind observer's force and its rate, measured load and whether the first estimate has arrived, gust level, time since the grasp,
the gripper's position relative to the drone (joint encoders), the gripper accelerometer, how long it has been above 0.45 g,
commanded rotor thrusts / limit, the arm posture angle, its rate and its goal, the current action.
Reward per step (0.04 s): 1 - (e/0.3 m)^2 - 0.2 (e_v/0.5 m/s)^2 - 3 max(0, a/0.5g - 0.9)^2 - 5 (run above 0.45 g / 50 ms)^2
  - 0.05 |action change|^2 - 0.05 |action|^2, clipped to [-1, 1]; -30 per slip (50 ms above 0.5 g); +30 at the end of the window if
  the parcel never slipped; on failure -100 and stop.
Training: PPO, 22 parallel flights (the next flight is flown to the grasp in a background thread), training seeds 2000-9999 only;
randomised load (0.1-0.5 kg, uniform), gust level, gust time constant, steady wind, drag, sensor noise, robot-mass error, path.
Five independent runs (--run 0..4).

    python Code/paper/rl_pickup.py train --steps 300000 --run 0
"""

import argparse
import os
import sys
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
from rl_absorber import NumpyPolicy, export, _yaw_frame  # noqa: E402

G = 9.81
T_GRAB = 5.0
WINDOW = 2.0                                     # s after the grasp
SUB = 20                                         # physics steps per policy step (500 Hz -> 25 Hz)
A_MAX = 0.10 * G                                 # m/s^2 per axis
OUT = HERE.parent.parent.parent / "Capstone_local_files" / "rl_pickup"
TRAIN_SEEDS = (2000, 9999)
N_OBS, N_ACT = 34, 2
BASE = {"wind_heading": True, "yaw_ti": 0.5, "acc_cap": 0.40 * G, "att_wn": 8.8835, "cmd_tau": 0.0}   # ours at its best fixed setting


class Pickup:
    """Hooks one flight (needs harness._acc_cap installed). policy: None (training) or obs -> action."""

    def __init__(self, env, policy=None):
        from real_sim import path_reference
        self.env, self.policy, self.path_reference = env, policy, path_reference
        self.run45, self.run50, self.slips, self.n_phys = 0, 0, 0, 0
        self.hand, self.a_hand, self.st = [], np.zeros(3), None
        self.a = np.zeros(N_ACT)
        self.Fh_prev, self.dFh = None, np.zeros(3)
        self.log = []                                # (t, ax, ay) world frame, m/s^2, at every policy step
        env.res_acc = None
        orig = env.controller

        def controller(st, t):
            self.st = st
            return orig(st, t)
        env.controller = controller

    def active(self):
        t = self.env.data.time
        return T_GRAB - 1e-9 <= t < T_GRAB + WINDOW - 1e-9

    def set_action(self, a):
        env = self.env
        self.a = np.clip(np.asarray(a, float), -1.0, 1.0)
        Y = _yaw_frame(self.st["R"])                     # world -> heading frame (2 x 2 on the horizontal plane)
        aw = Y[:2, :2].T @ (A_MAX * self.a)
        t = env.data.time
        env.res_acc = (t, T_GRAB + WINDOW, float(aw[0]), float(aw[1]))
        self.log.append((t, float(aw[0]), float(aw[1])))

    def tick(self):
        env = self.env
        self.n_phys += 1
        if self.n_phys % 5 == 0:                     # gripper accelerometer, 100 Hz (as the slip rule)
            self.hand.append(env.data.xipos[env.hand].copy())
            if len(self.hand) >= 3:
                p0, p1, p2 = self.hand[-3:]
                self.a_hand = (p2 - 2 * p1 + p0) / (5 * env.dt) ** 2
                self.hand = self.hand[-2:]
                if env.data.time > T_GRAB:
                    a = float(np.linalg.norm(self.a_hand)) / G
                    self.run45 = self.run45 + 1 if a > 0.45 else 0
                    self.run50 = self.run50 + 1 if a > 0.50 else 0
                    self.slips += int(self.run50 == 5)
        if self.n_phys % SUB == 0:
            Fh = np.asarray(env.Fh, float).copy()
            if self.Fh_prev is not None:
                self.dFh = (Fh - self.Fh_prev) / (SUB * env.dt)
            self.Fh_prev = Fh
            if self.policy is not None:
                if self.active():
                    self.set_action(self.policy(self.obs()))
                elif env.data.time >= T_GRAB + WINDOW:
                    env.res_acc = None

    def obs(self):
        env, st = self.env, self.st
        R = st["R"]
        Y = _yaw_frame(R)
        x = env._nominal_at(st)[0]
        x_d, v_d, _ = self.path_reference(env.traj, env.data.time)
        mg = env.m_total * G
        WA = sys.modules["extra_wind_aware"]
        RS = sys.modules["real_sim"]
        gust = float(np.clip(np.sqrt(env.g2) / (WA.GUST_FULL * mg), 0.0, 1.0))
        r_hand = R.T @ (env.data.xipos[env.hand] - env.data.xpos[env.drone])
        am = env.arm_motion
        o = np.concatenate([Y @ (x - x_d) / 0.3, Y @ (st["v"] - v_d) / 0.5, (R.T @ np.array([0.0, 0.0, 1.0]))[:2] / 0.2,
                            np.asarray(st["w"]) / 2.0, (Y @ np.asarray(env.Fh, float))[:2] / (0.2 * mg), (Y @ self.dFh)[:2] / (0.5 * mg),
                            [env.m_hat / 0.5, float(env.m_hat > 0.05), gust, (env.data.time - T_GRAB) / WINDOW],
                            r_hand / 0.3, (Y @ self.a_hand)[:2] / (0.5 * G), [self.run45 / 5.0],
                            np.asarray(env.f_hat_rotor, float) / RS.F_ROTOR_MAX,
                            [(am.phi - 1.0) / 0.5, am.phid / 2.0, (am.goal - 1.0) / 0.5], self.a])
        return np.clip(o, -10.0, 10.0).astype(np.float32)


def attach(env, policy_path):
    """harness perturbation {"rl_pickup": path} (needs the acc_cap hook in the same perturbation): the trained pickup policy."""
    pol = NumpyPolicy(policy_path)
    pk = Pickup(env, pol)
    orig = env.physics_step

    def physics_step(*a, **k):
        orig(*a, **k)
        if not env.stats["crashed"]:
            pk.tick()
    env.physics_step = physics_step
    env._pickup_rl = pk
    return pk


# ------------------------------------------------------------------ training environment
def make_gym_env(rank, run=0):
    import gymnasium as gym
    n_obs, n_act, t_grab, window, sub = 34, 2, 5.0, 2.0, 20      # here too: SB3 cloudpickles this function by value
    base = {"wind_heading": True, "yaw_ti": 0.5, "acc_cap": 0.40 * 9.81, "att_wn": 8.8835, "cmd_tau": 0.0}

    class PickupEnv(gym.Env):
        observation_space = gym.spaces.Box(-10.0, 10.0, (n_obs,), np.float32)
        action_space = gym.spaces.Box(-1.0, 1.0, (n_act,), np.float32)

        def __init__(self):
            import harness as H
            self.H = H
            self.cfg = H.load_config()
            self.p = H.method_params("ours", self.cfg)
            self.rng = np.random.default_rng(200_000 * (run + 1) + rank)
            self.env, self._next, self._thread = None, None, None

        def _prepare(self):
            import gc
            H, rng = self.H, self.rng
            while True:
                gc.collect()
                seed = int(rng.integers(*TRAIN_SEEDS))
                traj = str(rng.choice(["line", "zigzag"]))
                load = float(rng.choice([0.1, 0.2, 0.3, 0.4, 0.5]))
                wind = float(rng.choice([1.0, 2.0]))
                pert = dict(base, wind_tau=float(rng.uniform(0.5, 3.0)), drag=float(rng.uniform(0.7, 1.3)),
                            noise=float(rng.uniform(1.0, 2.0)), mass=float(rng.uniform(0.9, 1.1)))
                if rng.random() < 0.3:
                    ang = rng.uniform(0, 2 * np.pi)
                    pert["steady"] = list(float(rng.uniform(0.5, 3.0)) * np.array([np.cos(ang), np.sin(ang), 0.0]))
                H._restore_globals()
                env = H.METHODS["ours"](traj, load, seed, wind, self.p)
                H.apply_perturbation(env, pert, H.flight_seed(traj, load, seed))
                env.CRASH_TILT, env.CRASH_DIST = 1e9, 1e9
                fl = (env, Pickup(env), env.model.geom("floor").id, dict(seed=seed, traj=traj, load=load, wind=wind))
                failed = False
                while env.data.time < t_grab - 1e-9 and not failed:
                    failed = self._phys(fl)
                if not failed:
                    self._next = fl
                    return

        @staticmethod
        def _phys(fl):
            env, pk, floor, _ = fl
            env.physics_step()
            if env.stats["crashed"]:
                return True
            pk.tick()
            d = env.data
            if any(d.contact[i].geom1 == floor or d.contact[i].geom2 == floor for i in range(d.ncon)):
                return True
            r = env.log[-1]
            return bool(r[-1] > 100.0 or np.linalg.norm(np.asarray(r[1:4]) - np.asarray(r[4:7])) > 5.0)

        def reset(self, seed=None, options=None):
            import threading
            super().reset(seed=seed)
            if self._thread is None:
                self._prepare()
            else:
                self._thread.join()
            self.fl = self._next
            self.env, self.pk, self.floor, self.info = self.fl
            self._thread = threading.Thread(target=self._prepare, daemon=True)
            self._thread.start()
            return self.pk.obs(), {}

        def step(self, action):
            pk, env = self.pk, self.env
            prev = pk.a.copy()
            pk.set_action(action)
            risk, sus, n, slips0, failed = 0.0, 0.0, 0, pk.slips, False
            for _ in range(sub):
                failed = self._phys(self.fl)
                if failed:
                    break
                if pk.n_phys % 5 == 0:
                    a = float(np.linalg.norm(pk.a_hand)) / (0.5 * 9.81)
                    risk += max(0.0, a - 0.9) ** 2
                    sus += (min(pk.run45, 5) / 5.0) ** 2
                    n += 1
            if failed:
                return np.zeros(n_obs, np.float32), -100.0, True, False, dict(self.info, failed=True)
            n = max(n, 1)
            r_ = env.log[-1]
            e = float(np.linalg.norm(np.asarray(r_[1:4]) - np.asarray(r_[4:7])))
            x_d, v_d, _ = pk.path_reference(env.traj, env.data.time)
            ev = float(np.linalg.norm(np.asarray(pk.st["v"]) - v_d))
            shaped = (1.0 - min((e / 0.3) ** 2, 4.0) - 0.2 * min((ev / 0.5) ** 2, 4.0) - 3.0 * min(risk / n, 4.0) - 5.0 * sus / n
                      - 0.05 * float(np.sum((pk.a - prev) ** 2)) - 0.05 * float(np.sum(pk.a ** 2)))
            rew = float(np.clip(shaped, -1.0, 1.0)) - 30.0 * (pk.slips - slips0)
            done = env.data.time >= t_grab + window - 1e-9
            if done and pk.slips == 0:
                rew += 30.0
            return pk.obs(), float(rew), False, bool(done), dict(self.info, failed=False, slips=pk.slips)

    return PickupEnv()


def _env_fn(rank, run):
    def f():
        return make_gym_env(rank, run)
    return f


def train(steps, n_envs, run=0):
    import torch
    from stable_baselines3 import PPO
    from stable_baselines3.common.callbacks import CheckpointCallback
    from stable_baselines3.common.vec_env import SubprocVecEnv, VecMonitor, VecNormalize
    torch.set_num_threads(2)
    out = OUT / f"run{run}"
    out.mkdir(parents=True, exist_ok=True)
    venv = VecMonitor(SubprocVecEnv([_env_fn(i, run) for i in range(n_envs)], start_method="spawn"), str(out / "monitor"),
                      info_keywords=("slips",))
    venv = VecNormalize(venv, norm_obs=True, norm_reward=True, clip_obs=10.0, gamma=0.98)
    model = PPO("MlpPolicy", venv, n_steps=256, batch_size=1408, n_epochs=10, gamma=0.98, gae_lambda=0.95, learning_rate=3e-4,
                clip_range=0.2, ent_coef=0.0, vf_coef=0.5, max_grad_norm=0.5, seed=run, verbose=1, device="cpu",
                policy_kwargs=dict(net_arch=dict(pi=[64, 64], vf=[64, 64]), log_std_init=-1.0))

    class Saver(CheckpointCallback):
        def _on_step(self):
            if self.n_calls % self.save_freq == 0:
                k = self.num_timesteps
                self.model.save(str(out / f"model_{k}"))
                self.training_env.save(str(out / f"vecnorm_{k}.pkl"))
                export(out / f"model_{k}.zip", out / f"policy_{k}.npz")
            return True
    model.learn(total_timesteps=steps, callback=Saver(save_freq=max(1, 100_000 // n_envs), save_path=str(out)))
    model.save(str(out / "model_final"))
    venv.save(str(out / "vecnorm_final.pkl"))
    export(out / "model_final.zip", out / "policy_final.npz")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("train")
    t.add_argument("--steps", type=int, default=300_000)
    t.add_argument("--envs", type=int, default=22)
    t.add_argument("--run", type=int, default=0)
    a = ap.parse_args()
    train(a.steps, a.envs, a.run)
# Cups_Y1106
