"""
Learned arm shock absorber (reinforcement learning on top of our controller).

Why: after the parcel-safe acceleration limit, the remaining delivery failures are short gripper-acceleration bursts above the
0.5 g slip limit during gusts. The arm sits between the drone and the parcel, so it can move the parcel opposite to the drone's
jolts, like a suspension. Hand-designing that for a 4-joint arm with a varying load is hard; a policy can learn it.

What the policy does (residual, our controller stays in charge of flight):
  * 50 Hz, only after the grasp (t >= 5 s). Action a in [-1, 1]^4 -> offset target SCALE * a on the four arm joint targets
    (yaw, shoulder, elbow, wrist), smoothed by a critically damped 2nd-order filter (W_DELTA), added to the arm reference q_d
    (and its rate to qd_d, its acceleration to qdd_d).
    The drone controller already compensates the arm's planned motion (it reads q_d, qd_d), so it knows about every move.
  * Observation (onboard signals only): path error and velocity error, the momentum observer's wind force, gravity direction and body
    rates (all in the heading frame), joint errors and speeds, the current offset, the gripper accelerometer (now and 10 ms earlier),
    the measured load and the gust level. 38 numbers.
  * Reward per step: 1 - 0.5 min((a_grip / 0.5 g)^2, 4) - 3 * [a_grip above 0.45 g, per 0.05 g, at most 1] - 0.3 * (path error / 0.3 m,
    at most 2) - offset size - offset rate (positive in normal flight, so staying in the air always pays);
    -50 and stop on failure (tilt > 100 deg, > 5 m from the path, floor).
  * PPO (stable-baselines3), 22 parallel flights. Training seeds 2000-9999 only (no overlap with tuning, development or any test seeds).

Base controller during training and evaluation: ours with the wind-aware heading, heading integral and the parcel-safe acceleration
limit (cap drawn from {0.25 g, 0.40 g} per training flight), heavy and light loads, strong gusts (wind x2, sometimes x1).

    python Code/paper/rl_absorber.py train --steps 3000000      # writes ../Capstone_local_files/rl_absorber/ (checkpoints, policy.npz)
    python Code/paper/rl_absorber.py export <checkpoint.zip>    # deterministic policy -> numpy (used by harness perturbation "rl_arm")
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

G = 9.81
T_GRAB = 5.0
DURATION = 20.0
SUB = 10                                         # physics steps per policy step (500 Hz -> 50 Hz)
SCALE = np.array([0.30, 0.30, 0.30, 0.30])       # rad: largest joint-target offset per joint
W_DELTA = 12.0                                   # rad/s: offset smoothing (critically damped 2nd order: continuous speed, so the
                                                 # controller's arm-reaction feed-forward, which differentiates the planned momentum, stays smooth)
OUT = HERE.parent.parent.parent / "Capstone_local_files" / "rl_absorber"
TRAIN_SEEDS = (2000, 9999)
N_OBS = 38
N_OBS_CAP = 41                                   # mode armcap: + current cap, uncapped acceleration demand, slip-run counter
CAP_LO, CAP_HI = 0.15, 0.50                      # g: range of the learned acceleration cap (mode armcap)


def _yaw_frame(R):
    psi = float(np.arctan2(R[1, 0], R[0, 0]))
    c, s = np.cos(psi), np.sin(psi)
    return np.array([[c, s, 0.0], [-s, c, 0.0], [0.0, 0.0, 1.0]])      # world -> heading frame


class ArmAbsorber:
    """Hooks one flight's environment: offsets the arm reference by a smoothed target, and builds observations / reward terms.
    policy: None (actions set from outside, training) or a callable obs -> action (evaluation)."""

    def __init__(self, env, policy=None, cap_ctrl=False):
        from real_sim import path_reference
        self.env, self.policy, self.path_reference, self.cap_ctrl = env, policy, path_reference, cap_ctrl
        self.run45, self.run50 = 0, 0                # consecutive 100 Hz gripper samples above 0.45 g / 0.5 g
        self.caps = []                               # learned cap at every policy step (g)
        self.delta, self.ddot, self.dddot, self.target = np.zeros(4), np.zeros(4), np.zeros(4), np.zeros(4)
        self.st, self.q_ref, self.hand = None, np.zeros(4), []
        self.a_hand, self.a_hand_prev, self.n_phys = np.zeros(3), np.zeros(3), 0
        orig_ref, orig_ctrl = env.arm_reference, env.controller

        def arm_reference(t):
            q, qd, qdd = orig_ref(t)
            self.q_ref = q
            if t < T_GRAB:
                return q, qd, qdd
            return q + self.delta, qd + self.ddot, qdd + self.dddot
        env.arm_reference = arm_reference

        def controller(st, t):
            self.st = st
            return orig_ctrl(st, t)
        env.controller = controller

    def tick(self):
        """After every physics step: move the offset toward its target; gripper accelerometer at 100 Hz."""
        env = self.env
        dt = env.dt
        self.dddot = W_DELTA**2 * (self.target - self.delta) - 2 * W_DELTA * self.ddot
        self.ddot = self.ddot + dt * self.dddot
        self.delta = self.delta + dt * self.ddot
        self.n_phys += 1
        if self.n_phys % 5 == 0:
            self.hand.append(env.data.xipos[env.hand].copy())
            if len(self.hand) >= 3:
                p0, p1, p2 = self.hand[-3:]
                self.a_hand_prev, self.a_hand = self.a_hand, (p2 - 2 * p1 + p0) / (5 * dt) ** 2
                self.hand = self.hand[-2:]
                a = float(np.linalg.norm(self.a_hand)) / G
                self.run45 = self.run45 + 1 if a > 0.45 else 0
                self.run50 = self.run50 + 1 if a > 0.50 else 0
        if self.policy is not None and env.data.time >= T_GRAB and self.n_phys % SUB == 0:
            self.set_action(np.clip(self.policy(self.obs()), -1.0, 1.0))

    def set_action(self, a):
        self.target = SCALE * a[:4]
        if self.cap_ctrl:                            # the fifth action: the horizontal acceleration cap
            self.env.acc_cap_now = G * (CAP_LO + (float(a[4]) + 1.0) / 2.0 * (CAP_HI - CAP_LO))
            self.caps.append(self.env.acc_cap_now / G)

    def obs(self):
        env, st = self.env, self.st
        R = st["R"]
        Y = _yaw_frame(R)
        x = env._nominal_at(st)[0]
        x_d, v_d, _ = self.path_reference(env.traj, env.data.time)
        mg = env.m_total * G
        WA = sys.modules["extra_wind_aware"]
        gust = float(np.clip(np.sqrt(env.g2) / (WA.GUST_FULL * mg), 0.0, 1.0))
        o = np.concatenate([Y @ (x - x_d) / 0.3, Y @ (st["v"] - v_d) / 0.5, Y @ np.asarray(env.Fh, float) / (0.2 * mg),
                            (R.T @ np.array([0.0, 0.0, 1.0]))[:2] / 0.2, np.asarray(st["w"]) / 2.0,
                            (st["q"] - self.q_ref) / 0.3, np.asarray(st["qd"]) / 3.0, self.delta / SCALE, self.target / SCALE,
                            Y @ self.a_hand / (0.5 * G), Y @ self.a_hand_prev / (0.5 * G), [env.m_hat / 0.5, gust]])
        if self.cap_ctrl:
            o = np.concatenate([o, [float(getattr(env, "acc_cap_now", CAP_HI * G)) / (0.5 * G),
                                    float(getattr(env, "_acc_demand", 0.0)) / (0.5 * G), self.run45 / 5.0]])
        return np.clip(o, -10.0, 10.0).astype(np.float32)


# ------------------------------------------------------------------ evaluation policy (numpy, no torch in the flight workers)
class NumpyPolicy:
    def __init__(self, path):
        z = np.load(path)
        self.W = [(z[f"w{i}"], z[f"b{i}"]) for i in range(int(z["n"]))]
        self.mean, self.var, self.clip = z["obs_mean"], z["obs_var"], float(z["obs_clip"])

    def __call__(self, o):
        h = np.clip((o - self.mean) / np.sqrt(self.var + 1e-8), -self.clip, self.clip)
        for i, (w, b) in enumerate(self.W):
            h = w @ h + b
            if i < len(self.W) - 1:
                h = np.tanh(h)
        return h


def attach(env, policy_path):
    """harness perturbation {"rl_arm": path}: the trained absorber flies with ours (deterministic policy)."""
    pol = NumpyPolicy(policy_path)
    ab = ArmAbsorber(env, pol, cap_ctrl=pol.W[-1][0].shape[0] == 5)
    orig = env.physics_step

    def physics_step(*a, **k):
        orig(*a, **k)
        if not env.stats["crashed"]:
            ab.tick()
    env.physics_step = physics_step
    env._absorber = ab
    return ab


# ------------------------------------------------------------------ training environment
def make_gym_env(rank, mode="arm"):
    """mode 'arm': the arm offsets only (first version). mode 'armcap': arm offsets + the acceleration cap, and a reward aimed at what
    drops the parcel (sustained runs above the slip limit) rather than at everyday vibration."""
    import gymnasium as gym
    cap_ctrl = mode == "armcap"
    n_obs, n_act = (N_OBS_CAP, 5) if cap_ctrl else (N_OBS, 4)   # here, not in the class body: SB3 cloudpickles this function by value

    class AbsorberEnv(gym.Env):
        observation_space = gym.spaces.Box(-10.0, 10.0, (n_obs,), np.float32)
        action_space = gym.spaces.Box(-1.0, 1.0, (n_act,), np.float32)

        def __init__(self):
            import harness as H
            self.H = H
            self.cfg = H.load_config()
            self.p = H.method_params("ours", self.cfg)
            self.rng = np.random.default_rng(1000 + rank)
            self.env, self._next, self._thread = None, None, None

        def _prepare(self):
            """Build the next flight and fly it (no policy) to the grasp; retried if it fails before the grasp. Runs on a background
            thread while the current episode is flown, so a reset never stalls the 21 other flights of the synchronous vector env."""
            import gc
            H, rng = self.H, self.rng
            while True:
                gc.collect()                               # finished flights are freed only by the cycle collector (~130 MB each)
                seed = int(rng.integers(*TRAIN_SEEDS))
                traj = str(rng.choice(["line", "zigzag"]))
                load = float(rng.choice([0.1, 0.2, 0.3, 0.3, 0.4, 0.4, 0.5, 0.5]))
                wind = float(rng.choice([2.0, 2.0, 2.0, 1.0]))
                cap = 0.40 * G if cap_ctrl else float(rng.choice([0.25, 0.40])) * G      # armcap: 0.40 g until the grasp, then learned
                H._restore_globals()
                env = H.METHODS["ours"](traj, load, seed, wind, self.p)
                H.apply_perturbation(env, {"wind_heading": True, "yaw_ti": 0.5, "acc_cap": cap}, H.flight_seed(traj, load, seed))
                env.CRASH_TILT, env.CRASH_DIST = 1e9, 1e9
                fl = (env, ArmAbsorber(env, cap_ctrl=cap_ctrl), env.model.geom("floor").id, dict(seed=seed, traj=traj, load=load, wind=wind, cap=cap))
                failed = False
                while env.data.time < T_GRAB - 1e-9 and not failed:
                    failed = self._phys(fl)
                if not failed:
                    self._next = fl
                    return

        @staticmethod
        def _phys(fl):
            """One physics step of flight fl; returns True if the flight failed."""
            env, ab, floor, _ = fl
            env.physics_step()
            if env.stats["crashed"]:
                return True
            ab.tick()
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
            self.env, self.ab, self.floor, self.info = self.fl
            self._thread = threading.Thread(target=self._prepare, daemon=True)
            self._thread.start()
            return self.ab.obs(), {}

        def step(self, action):
            ab, env = self.ab, self.env
            a = np.clip(np.asarray(action, float), -1.0, 1.0)
            prev = ab.target.copy()
            ab.set_action(a)
            amax, failed, run_cost, slips = 0.0, False, 0.0, 0
            for _ in range(SUB):
                failed = self._phys(self.fl)
                if failed:
                    break
                if ab.n_phys % 5 == 0:
                    amax = max(amax, float(np.linalg.norm(ab.a_hand)) / G)
                    run_cost += 0.5 * min(ab.run45, 10)            # grows with the length of the run above 0.45 g (bounded)
                    slips += int(ab.run50 == 5)                    # the slip rule: 50 ms above 0.5 g
            if failed:
                return (np.zeros(self.observation_space.shape, np.float32), -200.0 if cap_ctrl else -50.0, True, False,
                        dict(self.info, failed=True))
            r_ = env.log[-1]
            e = float(np.linalg.norm(np.asarray(r_[1:4]) - np.asarray(r_[4:7])))
            act = 0.05 * float(np.sum(a[:4] ** 2)) + 0.1 * float(np.sum(((ab.target - prev) / SCALE) ** 2))
            if cap_ctrl:
                rew = 1.0 - 0.2 * min((amax / 0.5) ** 2, 4.0) - run_cost - 100.0 * slips - 0.3 * min(e / 0.3, 2.0) - act
            else:
                rew = (1.0 - 0.5 * min((amax / 0.5) ** 2, 4.0) - 3.0 * min(max(0.0, (amax - 0.45) / 0.05), 1.0) - 0.3 * min(e / 0.3, 2.0)
                       - act)
            done = env.data.time >= DURATION - 1e-9
            return ab.obs(), float(rew), False, bool(done), dict(self.info, failed=False)

    return AbsorberEnv()


def _env_fn(rank, mode):
    def f():
        return make_gym_env(rank, mode)
    return f


def train(steps, n_envs, resume=None, mode="arm"):
    import torch
    from stable_baselines3 import PPO
    from stable_baselines3.common.callbacks import CheckpointCallback
    from stable_baselines3.common.vec_env import SubprocVecEnv, VecMonitor, VecNormalize
    torch.set_num_threads(2)
    out = OUT / "armcap" if mode == "armcap" else OUT
    out.mkdir(parents=True, exist_ok=True)
    venv = VecMonitor(SubprocVecEnv([_env_fn(i, mode) for i in range(n_envs)], start_method="spawn"), str(out / "monitor"))
    if resume:
        venv = VecNormalize.load(str(Path(resume).with_name(Path(resume).stem.replace("model", "vecnorm") + ".pkl")), venv)
        model = PPO.load(resume, env=venv)
    else:
        venv = VecNormalize(venv, norm_obs=True, norm_reward=True, clip_obs=10.0, gamma=0.98)
        model = PPO("MlpPolicy", venv, n_steps=512, batch_size=1408, n_epochs=8, gamma=0.98, gae_lambda=0.95, learning_rate=3e-4,
                    clip_range=0.2, ent_coef=0.0, vf_coef=0.5, max_grad_norm=0.5, seed=0, verbose=1, device="cpu",
                    policy_kwargs=dict(net_arch=dict(pi=[64, 64], vf=[64, 64]), log_std_init=-1.6))

    class Saver(CheckpointCallback):
        def _on_step(self):
            if self.n_calls % self.save_freq == 0:
                k = self.num_timesteps
                self.model.save(str(out / f"model_{k}"))
                self.training_env.save(str(out / f"vecnorm_{k}.pkl"))
                export(out / f"model_{k}.zip", out / f"policy_{k}.npz")
            return True
    model.learn(total_timesteps=steps, callback=Saver(save_freq=max(1, 200_000 // n_envs), save_path=str(out)),
                reset_num_timesteps=not resume)
    model.save(str(out / "model_final"))
    venv.save(str(out / "vecnorm_final.pkl"))
    export(out / "model_final.zip", out / "policy_final.npz")


def export(model_zip, out_npz):
    """Deterministic actor (mean action) and the observation normalisation -> numpy."""
    import pickle
    from stable_baselines3 import PPO
    model = PPO.load(str(model_zip), device="cpu")
    vn_path = Path(model_zip).with_name(Path(model_zip).stem.replace("model", "vecnorm") + ".pkl")
    with open(vn_path, "rb") as f:
        vn = pickle.load(f)
    layers = [m for m in model.policy.mlp_extractor.policy_net if hasattr(m, "weight")] + [model.policy.action_net]
    arrs = {"n": len(layers), "obs_mean": vn.obs_rms.mean, "obs_var": vn.obs_rms.var, "obs_clip": vn.clip_obs}
    for i, l in enumerate(layers):
        arrs[f"w{i}"], arrs[f"b{i}"] = l.weight.detach().numpy().astype(np.float64), l.bias.detach().numpy().astype(np.float64)
    np.savez(out_npz, **arrs)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("train")
    t.add_argument("--steps", type=int, default=3_000_000)
    t.add_argument("--envs", type=int, default=22)
    t.add_argument("--resume", default=None)
    t.add_argument("--mode", default="arm", choices=["arm", "armcap"])
    e = sub.add_parser("export")
    e.add_argument("model")
    a = ap.parse_args()
    if a.cmd == "train":
        train(a.steps, a.envs, a.resume, a.mode)
    else:
        export(a.model, Path(a.model).with_name(Path(a.model).stem.replace("model", "policy") + ".npz"))
# Cups_Y1106
