"""
Learned flight supervisor (reinforcement learning on top of our controller, second attempt).

Why: the learned arm absorber (rl_absorber.py, Addendum E) did not help. Splitting the gripper acceleration at the moments it passes
0.5 g showed that the drone's own rotation (alpha x r + omega x omega x r, the parcel hangs ~30 cm below) is the largest part along
the jolt, the drone's translation the second, and the arm's own motion almost nothing. The arm servos (~2 Hz) cannot cancel that,
but the flight controller sets it. So the policy acts on the flight controller instead of the arm: it decides, moment to moment,
how hard to reject the gust (tilt stiffness), how much horizontal acceleration to allow (cap) and how quickly the command may change
(smoothing), trading tracking against the parcel.

What the policy does (supervisory, 25 Hz after the grasp; our controller keeps running at 500 Hz underneath):
  mode "k"   (V3): a0 -> tilt-stiffness offset wn_adj = 3 rad/s * a0 on top of the frozen gust schedule (harness._att_stiffness).
  mode "kc"  (V4): + a1 -> horizontal acceleration cap, 0.15-0.50 g.
  mode "kct" (V5): + a2 -> smoothing time constant of the capped command, 0-200 ms (harness._acc_cap cmd_tau).
  Actions are bounded and the controller's physical gain relations are kept (k_R ~ wn^2, k_Omega ~ wn).
Observation (onboard signals only, heading frame): path and velocity error, gravity direction, body rates, the wind observer's force
and its rate, measured load, gust level, the gripper's position relative to the drone (from the joint encoders), the gripper
accelerometer, how long it has been above 0.45 g, commanded rotor thrusts / limit, the current supervisor settings, the uncapped
acceleration demand. 34 numbers.
Reward per step (0.04 s): 1 - (e/0.3 m)^2 - 0.2 (e_v/0.5 m/s)^2 - 3 max(0, a/0.5g - 0.9)^2 - 5 (run above 0.45 g / 50 ms)^2
  - 0.5 (rotors near the limit) - 0.05 |action change|^2, clipped to [-1, 1]; -30 per slip (50 ms above 0.5 g); +50 at the end if
  the parcel never slipped; on failure (tilt > 100 deg, > 5 m from the path, floor) -100 - 2 per remaining step and stop, so
  ending a flight early never pays.
Training: PPO, 22 parallel flights, training seeds 2000-9999 only; randomised load (0.1-0.5 kg), gust level, gust time constant,
steady wind, drag, sensor noise, robot-mass error and trajectory. Several independent runs (--run).

    python Code/paper/rl_supervisor.py train --mode kct --steps 2000000 --run 0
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
DURATION = 20.0
SUB = 20                                         # physics steps per policy step (500 Hz -> 25 Hz)
DWN = 3.0                                        # rad/s: largest tilt-stiffness offset
CAP_LO, CAP_HI = 0.15, 0.50                      # g
TAU_HI = 0.20                                    # s
OUT = HERE.parent.parent.parent / "Capstone_local_files" / "rl_supervisor"
TRAIN_SEEDS = (2000, 9999)
N_OBS = 34
N_ACT = {"k": 1, "kc": 2, "kct": 3}


class Supervisor:
    """Hooks one flight (needs harness._acc_cap and harness._att_stiffness installed). policy: None (training) or obs -> action."""

    def __init__(self, env, n_act, policy=None):
        from real_sim import path_reference
        self.env, self.n_act, self.policy, self.path_reference = env, n_act, policy, path_reference
        self.run45, self.run50, self.slips, self.n_phys = 0, 0, 0, 0
        self.hand, self.a_hand, self.st = [], np.zeros(3), None
        self.a = np.zeros(n_act)
        self.Fh_prev, self.dFh = None, np.zeros(3)
        self.log = []                                # (t, wn, cap g, tau s) at every policy step
        env.wn_adj = 0.0                             # cap and smoothing keep their installed values until the first action
        orig = env.controller

        def controller(st, t):
            self.st = st
            return orig(st, t)
        env.controller = controller

    def set_action(self, a):
        env = self.env
        self.a = np.clip(np.asarray(a, float), -1.0, 1.0)
        env.wn_adj = DWN * float(self.a[0])
        if self.n_act >= 2:
            env.acc_cap_now = G * (CAP_LO + (float(self.a[1]) + 1.0) / 2.0 * (CAP_HI - CAP_LO))
        if self.n_act >= 3:
            env.cmd_tau_now = TAU_HI * (float(self.a[2]) + 1.0) / 2.0
        if env.data.time >= T_GRAB:
            self.log.append((env.data.time, float(getattr(env, "wn_now", np.nan)), float(getattr(env, "acc_cap_now", np.nan)) / G,
                             float(getattr(env, "cmd_tau_now", np.nan))))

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
            if self.policy is not None and env.data.time >= T_GRAB:
                self.set_action(self.policy(self.obs()))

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
        o = np.concatenate([Y @ (x - x_d) / 0.3, Y @ (st["v"] - v_d) / 0.5, (R.T @ np.array([0.0, 0.0, 1.0]))[:2] / 0.2,
                            np.asarray(st["w"]) / 2.0, Y @ np.asarray(env.Fh, float) / (0.2 * mg), Y @ self.dFh / (0.5 * mg),
                            [env.m_hat / 0.5, gust], r_hand / 0.3, Y @ self.a_hand / (0.5 * G), [self.run45 / 5.0],
                            np.asarray(env.f_hat_rotor, float) / RS.F_ROTOR_MAX,
                            [(float(getattr(env, "wn_now", 8.88)) - 8.0) / 3.0, float(getattr(env, "acc_cap_now", 0.4 * G)) / (0.5 * G),
                             float(getattr(env, "cmd_tau_now", 0.0)) / TAU_HI, float(getattr(env, "_acc_demand", 0.0)) / (0.5 * G)]])
        return np.clip(o, -10.0, 10.0).astype(np.float32)


def install(env, cap_g=0.40, tau=0.0):
    """The controller hooks the supervisor drives (no-ops until it acts)."""
    import harness as H
    H._acc_cap(env, cap_g * G, None, tau)
    H._att_stiffness(env, None)


def attach(env, policy_path):
    """harness perturbation {"rl_sup": path} (with "acc_cap" and "att_wn": None in the same perturbation): the trained supervisor."""
    pol = NumpyPolicy(policy_path)
    sv = Supervisor(env, pol.W[-1][0].shape[0], pol)
    orig = env.physics_step

    def physics_step(*a, **k):
        orig(*a, **k)
        if not env.stats["crashed"]:
            sv.tick()
    env.physics_step = physics_step
    env._supervisor = sv
    return sv


# ------------------------------------------------------------------ training environment
def make_gym_env(rank, mode="kct", run=0):
    import gymnasium as gym
    n_act = {"k": 1, "kc": 2, "kct": 3}[mode]    # here, not at module level only: SB3 cloudpickles this function by value
    n_obs = 34

    class SupervisorEnv(gym.Env):
        observation_space = gym.spaces.Box(-10.0, 10.0, (n_obs,), np.float32)
        action_space = gym.spaces.Box(-1.0, 1.0, (n_act,), np.float32)

        def __init__(self):
            import harness as H
            self.H = H
            self.cfg = H.load_config()
            self.p = H.method_params("ours", self.cfg)
            self.rng = np.random.default_rng(100_000 * (run + 1) + rank)
            self.env, self._next, self._thread = None, None, None

        def _prepare(self):
            import gc
            H, rng = self.H, self.rng
            while True:
                gc.collect()
                seed = int(rng.integers(*TRAIN_SEEDS))
                traj = str(rng.choice(["line", "zigzag"]))
                load = float(rng.choice([0.1, 0.2, 0.3, 0.3, 0.4, 0.4, 0.5, 0.5]))
                wind = float(rng.choice([1.0, 2.0, 2.0, 2.0]))
                pert = {"wind_heading": True, "yaw_ti": 0.5, "wind_tau": float(rng.uniform(0.5, 3.0)),
                        "drag": float(rng.uniform(0.7, 1.3)), "noise": float(rng.uniform(1.0, 2.0)), "mass": float(rng.uniform(0.9, 1.1))}
                if rng.random() < 0.3:
                    ang = rng.uniform(0, 2 * np.pi)
                    pert["steady"] = list(float(rng.uniform(0.5, 3.0)) * np.array([np.cos(ang), np.sin(ang), 0.0]))
                cap = 0.40 if n_act == 1 else float(rng.choice([0.25, 0.32, 0.40]))   # mode k: the cap stays fixed
                H._restore_globals()
                env = H.METHODS["ours"](traj, load, seed, wind, self.p)
                H.apply_perturbation(env, pert, H.flight_seed(traj, load, seed))
                install(env, cap)
                env.CRASH_TILT, env.CRASH_DIST = 1e9, 1e9
                fl = (env, Supervisor(env, n_act), env.model.geom("floor").id, dict(seed=seed, traj=traj, load=load, wind=wind))
                failed = False
                while env.data.time < T_GRAB - 1e-9 and not failed:
                    failed = self._phys(fl)
                if not failed:
                    self._next = fl
                    return

        @staticmethod
        def _phys(fl):
            env, sv, floor, _ = fl
            env.physics_step()
            if env.stats["crashed"]:
                return True
            sv.tick()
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
            self.env, self.sv, self.floor, self.info = self.fl
            self._thread = threading.Thread(target=self._prepare, daemon=True)
            self._thread.start()
            return self.sv.obs(), {}

        def step(self, action):
            sv, env = self.sv, self.env
            RS = sys.modules["real_sim"]
            prev = sv.a.copy()
            sv.set_action(action)
            risk, sus, sat, n, slips0, failed = 0.0, 0.0, 0.0, 0, sv.slips, False
            for _ in range(SUB):
                failed = self._phys(self.fl)
                if failed:
                    break
                if sv.n_phys % 5 == 0:
                    a = float(np.linalg.norm(sv.a_hand)) / (0.5 * G)
                    risk += max(0.0, a - 0.9) ** 2
                    sus += (min(sv.run45, 5) / 5.0) ** 2
                    sat += float(np.mean(np.asarray(env.f_hat_rotor) > 0.95 * RS.F_ROTOR_MAX))
                    n += 1
            if failed:                               # worse than any way of staying in the air: -100 - 2 per remaining step
                left = (DURATION - env.data.time) / (SUB * env.dt)
                return np.zeros(n_obs, np.float32), float(-100.0 - 2.0 * left), True, False, dict(self.info, failed=True)
            n = max(n, 1)
            r_ = env.log[-1]
            e = float(np.linalg.norm(np.asarray(r_[1:4]) - np.asarray(r_[4:7])))
            x_d, v_d, _ = sv.path_reference(env.traj, env.data.time)
            ev = float(np.linalg.norm(np.asarray(sv.st["v"]) - v_d))
            shaped = (1.0 - min((e / 0.3) ** 2, 4.0) - 0.2 * min((ev / 0.5) ** 2, 4.0) - 3.0 * min(risk / n, 4.0) - 5.0 * sus / n
                      - 0.5 * sat / n - 0.05 * float(np.sum((sv.a - prev) ** 2)))
            rew = float(np.clip(shaped, -1.0, 1.0)) - 30.0 * (sv.slips - slips0)
            done = env.data.time >= DURATION - 1e-9
            if done and sv.slips == 0:
                rew += 50.0
            return sv.obs(), float(rew), False, bool(done), dict(self.info, failed=False)

    return SupervisorEnv()


def _env_fn(rank, mode, run):
    def f():
        return make_gym_env(rank, mode, run)
    return f


def train(steps, n_envs, mode="kct", run=0, resume=None):
    import torch
    from stable_baselines3 import PPO
    from stable_baselines3.common.callbacks import CheckpointCallback
    from stable_baselines3.common.vec_env import SubprocVecEnv, VecMonitor, VecNormalize
    torch.set_num_threads(2)
    out = OUT / f"{mode}_run{run}"
    out.mkdir(parents=True, exist_ok=True)
    venv = VecMonitor(SubprocVecEnv([_env_fn(i, mode, run) for i in range(n_envs)], start_method="spawn"), str(out / "monitor"))
    if resume:
        venv = VecNormalize.load(str(Path(resume).with_name(Path(resume).stem.replace("model", "vecnorm") + ".pkl")), venv)
        model = PPO.load(resume, env=venv)
    else:
        venv = VecNormalize(venv, norm_obs=True, norm_reward=True, clip_obs=10.0, gamma=0.995)
        model = PPO("MlpPolicy", venv, n_steps=1024, batch_size=2816, n_epochs=8, gamma=0.995, gae_lambda=0.95, learning_rate=3e-4,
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
    model.learn(total_timesteps=steps, callback=Saver(save_freq=max(1, 250_000 // n_envs), save_path=str(out)),
                reset_num_timesteps=not resume)
    model.save(str(out / "model_final"))
    venv.save(str(out / "vecnorm_final.pkl"))
    export(out / "model_final.zip", out / "policy_final.npz")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("train")
    t.add_argument("--mode", default="kct", choices=sorted(N_ACT))
    t.add_argument("--steps", type=int, default=2_000_000)
    t.add_argument("--envs", type=int, default=22)
    t.add_argument("--run", type=int, default=0)
    t.add_argument("--resume", default=None)
    a = ap.parse_args()
    train(a.steps, a.envs, a.mode, a.run, a.resume)
# Cups_Y1106
