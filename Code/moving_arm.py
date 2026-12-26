"""
Flight environment with the arm moving: random, smooth joint motions while the CoM flies line / circle / spiral.

The arm no longer sits still, so three things change for the drone:
    1. the CoM offset r_c(q) from the thrust point moves      -> the thrust-offset torque r_c x f e3 changes
    2. the composite inertia J_c(q) about the CoM changes      -> the attitude loop's model and gains change
    3. the arm pushes back on the drone when it accelerates    -> a reaction torque about the CoM

Translation needs nothing new: the controller tracks the CoM, and for the CoM the arm's reaction forces are internal.

Drone controller models (--model), from what the lift-off controller knows to what the arm encoders allow:
    fixed     r_c and J_c of the arm held forward (what am_env.py / q_learning.py use)  -- arm motion is a disturbance
    aware     r_c(q) and J_c(q) recomputed every step from the measured joint angles; gains rescaled with J_c(q)
    aware_ff  aware + feed-forward of the torque the moving arm puts on the drone (about the CoM):
                  M += J_c_dot Omega + R^T d/dt(H_arm)
              H_arm = angular momentum about the CoM from the *planned* joint speeds (finite differences, one step old)

Arm motion: a new random target pose every 1.0-2.5 s (--speed fast: 0.5-1.0 s), reached along a minimum-jerk path (zero speed and acceleration at
each pose), tracked with computed torque + acceleration feed-forward. Joint ranges keep the arm clear of the rotors.

Usage (from the repo root):
    python Code/moving_arm.py --traj spiral --model aware_ff              # watch it (MuJoCo viewer)
    python Code/moving_arm.py --traj circle --model fixed --headless      # just print the errors
"""

import argparse
import sys
from pathlib import Path

import mujoco
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from am_env import ARM_POSE, WN_R, ZETA_R, AMEnv, full_mass_matrix, reference, rms_error, view  # noqa: E402

# q1 yaw, q2 shoulder (-pi/2 = forward, 0 = down), q3 elbow, q4 wrist
ARM_LOW = np.array([-0.4, -1.6, -0.9, -0.9])     # |yaw| > ~0.5 rad with the arm forward hits a front leg
ARM_HIGH = np.array([0.4, -0.3, 0.9, 0.9])
MODELS = ("fixed", "aware", "aware_ff")
ARM_SEG = {"normal": (1.0, 2.5), "fast": (0.5, 1.0)}   # seconds per random pose


class RandomArmMotion:
    """Piecewise minimum-jerk joint trajectory through random poses. Starts at ARM_POSE and holds it for t_start."""

    def __init__(self, seed, duration, t_start=1.0, seg=(1.0, 2.5), low=ARM_LOW, high=ARM_HIGH):
        rng = np.random.default_rng(seed)
        self.times, self.poses = [0.0, t_start], [ARM_POSE.copy(), ARM_POSE.copy()]
        while self.times[-1] < duration:
            self.times.append(self.times[-1] + rng.uniform(*seg))
            self.poses.append(rng.uniform(low, high))
        self.times, self.poses = np.array(self.times), np.array(self.poses)

    def __call__(self, t):
        k = int(np.clip(np.searchsorted(self.times, t, side="right") - 1, 0, len(self.times) - 2))
        T = self.times[k + 1] - self.times[k]
        s = np.clip((t - self.times[k]) / T, 0.0, 1.0)
        dq = self.poses[k + 1] - self.poses[k]
        q = self.poses[k] + dq * (10 * s**3 - 15 * s**4 + 6 * s**5)
        qd = dq * (30 * s**2 - 60 * s**3 + 30 * s**4) / T
        qdd = dq * (60 * s - 180 * s**2 + 120 * s**3) / T**2
        return q, qd, qdd


class MovingArmEnv(AMEnv):
    KP, KD, TAU_MAX = 400.0, 40.0, 3.0      # arm: 20 rad/s, critically damped (100/20 gave up to 5.5 deg joint error)

    def __init__(self, model="aware_ff"):
        super().__init__()
        self.set_model(model)
        self.qadr = np.array([self.model.jnt_qposadr[self.model.joint(j).id] for j in ("q1", "q2", "q3", "q4")])
        self.dofs = np.array([self.model.jnt_dofadr[self.model.joint(j).id] for j in ("q1", "q2", "q3", "q4")])
        self.M_full = np.zeros((self.model.nv, self.model.nv))
        self.scratch = mujoco.MjData(self.model)

    def set_model(self, model):
        if model not in MODELS:
            raise ValueError(model)
        self.ctrl_model = model

    def reset(self, traj="line", payload=0.0, duration=15.0, arm_seed=0, arm="random", arm_seg=ARM_SEG["normal"]):
        obs = super().reset(traj, payload, duration)
        self.arm_motion = RandomArmMotion(arm_seed, duration, seg=arm_seg) if arm == "random" else None
        self.H_prev = self.J_prev = None
        self.stats = dict(arm_err=0.0, m_sat=0, tau_sat=0, contacts=0, m_peak=0.0)
        return obs

    def arm_reference(self, t):
        return self.arm_motion(t) if self.arm_motion is not None else (ARM_POSE, np.zeros(4), np.zeros(4))

    def physics_step(self, f_hat, tau_hat):
        m, d = self.model, self.data
        mujoco.mj_subtreeVel(m, d)
        x = d.subtree_com[self.drone].copy()
        v = d.subtree_linvel[self.drone].copy()
        R = d.xmat[self.drone].reshape(3, 3).copy()
        Omega = d.qvel[3:6].copy()
        x_d, v_d, a_d = self.reference_now()
        full_mass_matrix(m, d, self.M_full)

        if self.ctrl_model == "fixed":
            r_c, J_c = self.r_c, self.J_c
        else:
            r_c = R.T @ (d.subtree_com[self.drone] - d.xpos[self.drone])
            J_c = self.M_full[3:6, 3:6] - self.m * (r_c @ r_c * np.eye(3) - np.outer(r_c, r_c))
            self.ctrl.J = J_c
            self.ctrl.k_R = np.diag(J_c) * WN_R**2
            self.ctrl.k_Omega = 2 * ZETA_R * np.diag(J_c) * WN_R

        f, M = self.ctrl.compute(x, v, R, Omega, x_d, v_d, a_d + np.array([0.0, 0.0, f_hat / self.m]),
                                 np.array([1.0, 0.0, 0.0]))
        M = M + np.cross(r_c, np.array([0.0, 0.0, f]))      # thrust-offset compensation
        if self.ctrl_model == "aware_ff":
            H_arm = self.arm_momentum()
            if self.H_prev is not None:
                M = M + (J_c - self.J_prev) / self.dt @ Omega + R.T @ (H_arm - self.H_prev) / self.dt
            self.H_prev, self.J_prev = H_arm, J_c
        M[1] += tau_hat
        self.e_R = self._attitude_error(R, f, x, v, x_d, v_d, a_d, f_hat)

        d.ctrl[self.act["thrust"]] = np.clip(f, 0.0, self.f_max)
        d.ctrl[[self.act["mx"], self.act["my"], self.act["mz"]]] = np.clip(M, -self.m_max, self.m_max)
        d.ctrl[[self.act["tau1"], self.act["tau2"], self.act["tau3"], self.act["tau4"]]] = self.arm_torque()
        self.stats["m_sat"] += int(np.any(np.abs(M) > self.m_max))
        self.stats["m_peak"] = max(self.stats["m_peak"], float(np.abs(M).max()))
        self.stats["contacts"] = max(self.stats["contacts"], d.ncon)
        mujoco.mj_step(m, d)
        tilt = np.degrees(np.arccos(np.clip(R[2, 2], -1.0, 1.0)))
        self.log.append([d.time, *x, *x_d, f_hat, tau_hat, tilt])

    def reference_now(self):
        return reference(self.traj, self.data.time)

    def arm_momentum(self):
        """Angular momentum about the CoM (world frame) that the *planned* joint speeds alone would give.

        H is linear in qvel and the base's linear velocity adds nothing about the CoM, so H_total = R J_c Omega + H_arm.
        Using the planned speeds (not the measured ones) keeps the torque we apply out of the loop: measured joint
        speeds react to the base's own acceleration within a step, and differentiating them feeds that back.
        """
        s = self.scratch
        s.qpos[:] = self.data.qpos
        s.qvel[:] = 0.0
        s.qvel[self.dofs] = self.arm_reference(self.data.time)[1]
        mujoco.mj_kinematics(self.model, s)
        mujoco.mj_comPos(self.model, s)
        mujoco.mj_comVel(self.model, s)
        mujoco.mj_subtreeVel(self.model, s)
        return s.subtree_angmom[self.drone].copy()

    def arm_torque(self):
        """Computed torque with acceleration feed-forward: tau = M_aa (qdd_d + Kp e + Kd de) + bias."""
        d = self.data
        q_d, qd_d, qdd_d = self.arm_reference(d.time)
        q, qd = d.qpos[self.qadr], d.qvel[self.dofs]
        Maa = self.M_full[np.ix_(self.dofs, self.dofs)]
        tau = Maa @ (qdd_d + self.KP * (q_d - q) + self.KD * (qd_d - qd)) + d.qfrc_bias[self.dofs]
        self.stats["arm_err"] = max(self.stats["arm_err"], float(np.abs(q_d - q).max()))
        self.stats["tau_sat"] += int(np.any(np.abs(tau) > self.TAU_MAX))
        return np.clip(tau, -self.TAU_MAX, self.TAU_MAX)


def fly(env, traj, payload=0.0, duration=15.0, arm_seed=0, policy=None, speed="normal"):
    """One flight; policy(obs) -> (f_hat, tau_hat), None = controller only. Returns the log."""
    obs = env.reset(traj, payload, duration, arm_seed, arm_seg=ARM_SEG[speed])
    done = False
    while not done:
        f_hat, tau_hat = policy(obs) if policy is not None else (0.0, 0.0)
        obs, done = env.step(f_hat, tau_hat)
    return np.asarray(env.log)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--traj", choices=["line", "circle", "spiral"], default="spiral")
    p.add_argument("--model", choices=MODELS, default="aware_ff")
    p.add_argument("--payload", type=float, default=0.0)
    p.add_argument("--seed", type=int, default=0, help="random arm motion")
    p.add_argument("--speed", choices=list(ARM_SEG), default="normal", help="how fast the arm changes pose")
    p.add_argument("--duration", type=float, default=15.0)
    p.add_argument("--headless", action="store_true")
    a = p.parse_args()
    env = MovingArmEnv(a.model)
    if a.headless:
        L = fly(env, a.traj, a.payload, a.duration, a.seed, speed=a.speed)
        print(f"{a.traj}, arm seed {a.seed}, model {a.model}: RMS error after 3 s {rms_error(L) * 100:.2f} cm, "
              f"max tilt {L[:, 9].max():.1f} deg, {env.stats}")
    else:
        env.reset(a.traj, a.payload, a.duration, a.seed, arm_seg=ARM_SEG[a.speed])
        view(env)
