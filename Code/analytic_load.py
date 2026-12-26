"""
Sensors, smoothing filters, and the earlier (uncalibrated) analytic load estimate, kept as a reference.

Realistic sensors (typical values, our choice; 'level' multiplies every noise and bias):
    IMU attitude 0.5 deg noise + 0.3 deg bias; gyro 0.02 rad/s + 0.005 rad/s bias; accelerometer 0.3 m/s^2 (with propeller
    vibration) + 0.05 m/s^2 bias; joint encoders 0.002 rad; joint torque from motor current 0.03 N*m + 0.01 N*m bias;
    motion capture position 1 mm at 100 Hz. All at 500 Hz unless stated. Every flight draws its own biases.

AnalyticLoad: the same closed form as arm_analytic.py, but computed with MuJoCo's recursive Newton-Euler and fed the raw torque
readings (no calibration). It reads the load off by the torque reading's scale, offset and friction: 79 % accurate in our test,
against 96 % once calibrated (calibrated_load.py).
"""

import sys
from pathlib import Path
from types import SimpleNamespace

import mujoco
import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parent))
from am_env import G, MODEL_PATH  # noqa: E402

E3 = np.array([0.0, 0.0, 1.0])
NOISE_1X = dict(att=np.radians(0.5), att_bias=np.radians(0.3), gyro=0.02, gyro_bias=0.005, acc=0.3, acc_bias=0.05,
                enc=0.002, tau=0.03, tau_bias=0.01, mocap=0.001)
MOCAP_EVERY = 5            # physics steps: 100 Hz
ANALYTIC_EVERY = 5         # physics steps: the analytic regressors are computed at 100 Hz
WINDOW = 1.0               # s: the analytic least squares uses the last second
FC = 4.0                   # Hz: the same smoothing filter on every signal the analytic estimate uses (equal delays)


class Sensors:
    """What the robot's sensors would read, from the simulator's true state."""

    def __init__(self, level, seed):
        self.rng = np.random.default_rng(seed)
        self.s = {k: v * level for k, v in NOISE_1X.items()}
        r = self.rng
        self.b_att = r.normal(0, 1, 3) * self.s["att_bias"]
        self.b_gyro = r.normal(0, 1, 3) * self.s["gyro_bias"]
        self.b_acc = r.normal(0, 1, 3) * self.s["acc_bias"]
        self.b_tau = r.normal(0, 1, 4) * self.s["tau_bias"]
        self.k = 0

    def read(self, qpos, qvel, qacc, tau):
        """qpos, qvel: state at the start of the step; qacc: acceleration during the step; tau: joint torques applied."""
        r, s = self.rng, self.s
        R = np.zeros(9)
        mujoco.mju_quat2Mat(R, qpos[3:7])
        R = R.reshape(3, 3)
        out = SimpleNamespace(
            R=R @ Rotation.from_rotvec(self.b_att + r.normal(0, 1, 3) * s["att"]).as_matrix(),
            gyro=qvel[3:6] + self.b_gyro + r.normal(0, 1, 3) * s["gyro"],
            acc=R.T @ (qacc[0:3] + G * E3) + self.b_acc + r.normal(0, 1, 3) * s["acc"],
            q=qpos[7:11] + r.normal(0, 1, 4) * s["enc"],
            tau=tau + self.b_tau + r.normal(0, 1, 4) * s["tau"],
            mocap=(qpos[0:3] + r.normal(0, 1, 3) * s["mocap"]) if self.k % MOCAP_EVERY == 0 else None)
        self.k += 1
        return out


class Smooth3:
    """Critically damped 3rd-order low-pass filter: smooth value, first and second derivative (the same delay for every signal)."""

    def __init__(self, fc, dt):
        self.w, self.dt, self.x = 2 * np.pi * fc, dt, None

    def __call__(self, u):
        u = np.asarray(u, float)
        if self.x is None:
            self.x, self.v, self.a = u.copy(), np.zeros_like(u), np.zeros_like(u)
        else:
            w, dt = self.w, self.dt
            self.a = self.a + dt * (w**3 * (u - self.x) - 3 * w**2 * self.v - 3 * w * self.a)
            self.v = self.v + dt * self.a
            self.x = self.x + dt * self.v
        return self.x, self.v, self.a


class Smooth2:
    """Critically damped 2nd-order low-pass filter with its derivative (used for the joint speeds the Bayesian estimate needs)."""

    def __init__(self, fc, dt):
        self.w, self.dt, self.x = 2 * np.pi * fc, dt, None

    def __call__(self, u):
        u = np.asarray(u, float)
        if self.x is None:
            self.x, self.v = u.copy(), np.zeros_like(u)
        else:
            w, dt = self.w, self.dt
            self.v = self.v + dt * (w**2 * (u - self.x) - 2 * w * self.v)
            self.x = self.x + dt * self.v
        return self.x, self.v


class AnalyticLoad:
    """Closed-form load estimate from the arm's joint torques. mode: 'static' or 'dynamic'."""

    def __init__(self, mode, dt, fc=FC, window=WINDOW):
        self.mode, self.dt = mode, dt
        self.nom = mujoco.MjModel.from_xml_path(str(MODEL_PATH))
        self.unit = mujoco.MjModel.from_xml_path(str(MODEL_PATH))
        self.unit.body_mass[self.unit.body("hand").id] += 1.0
        self.dn, self.du = mujoco.MjData(self.nom), mujoco.MjData(self.unit)
        self.f = {k: Smooth3(fc, dt) for k in ("q", "tau", "gyro", "acc", "up")}
        self.n_keep = int(round(window / (ANALYTIC_EVERY * dt)))
        self.ab, self.k = [], 0

    def _rne(self, m, d, qpos, qvel, qacc):
        d.qpos[:], d.qvel[:], d.qacc[:] = qpos, qvel, qacc
        mujoco.mj_kinematics(m, d)
        mujoco.mj_comPos(m, d)
        mujoco.mj_comVel(m, d)
        out = np.zeros(m.nv)
        mujoco.mj_rne(m, d, 1, out)
        return out[6:10]

    def update(self, s):
        q, qd, qdd = self.f["q"](s.q)
        tau = self.f["tau"](s.tau)[0]
        w, wd, _ = self.f["gyro"](s.gyro)
        acc = self.f["acc"](s.acc)[0]
        up = self.f["up"](s.R.T @ E3)[0]                # world 'up' seen in the body frame: the IMU's absolute attitude
        self.k += 1
        if self.k % ANALYTIC_EVERY:
            return
        qpos, qvel, qacc = np.zeros(11), np.zeros(10), np.zeros(10)
        qpos[7:11] = q
        if self.mode == "static":
            u = up / np.linalg.norm(up)                 # a base orientation with this 'up' (its yaw does not matter for gravity)
            x = np.array([1.0, 0, 0]) - u[0] * u
            x /= np.linalg.norm(x)
            Rb = np.vstack([x, np.cross(u, x), u])      # rows: world axes in the body frame, so Rb.T @ e3 = u
            quat = np.zeros(4)
            mujoco.mju_mat2Quat(quat, Rb.flatten())
            qpos[3:7] = quat
        else:
            qpos[3:7] = [1.0, 0, 0, 0]                  # body frame = world frame: the arm only feels the specific force
            qvel[3:6], qvel[6:10] = w, qd
            qacc[0:3] = acc - G * E3                    # linear acceleration whose specific force is what the IMU reads
            qacc[3:6], qacc[6:10] = wd, qdd
        t_nom = self._rne(self.nom, self.dn, qpos, qvel, qacc)
        a = self._rne(self.unit, self.du, qpos, qvel, qacc) - t_nom
        self.ab.append((a, tau - t_nom))
        if len(self.ab) > self.n_keep:
            self.ab.pop(0)

    def estimate(self):
        if not self.ab:
            return 0.0
        A = np.array([x[0] for x in self.ab]); B = np.array([x[1] for x in self.ab])
        den = float(np.sum(A * A))
        return float(np.sum(A * B) / den) if den > 1e-9 else 0.0


class SpeedKF:
    """Kalman filter on the drone's position and linear speed: motion capture (position) + accelerometer (rotated by the IMU attitude)."""

    def __init__(self, level, dt):
        s = NOISE_1X
        self.sa = max(level * np.hypot(s["acc"], G * s["att"]), 1e-3)       # m/s^2: accelerometer + attitude error
        self.sp = max(level * s["mocap"], 1e-5)
        self.dt, self.x, self.P = dt, None, None

    def step(self, s):
        dt = self.dt
        if self.x is None:
            if s.mocap is None:
                return None
            self.x = np.vstack([s.mocap, np.zeros(3)])                      # [position; speed], starts at rest
            self.P = np.diag([self.sp**2, 0.01**2])
            return self.x[1]
        a = s.R @ s.acc - G * E3
        F = np.array([[1.0, dt], [0.0, 1.0]])
        self.x = F @ self.x + np.vstack([0.5 * dt**2 * a, dt * a])
        qc = self.sa**2 * dt
        self.P = F @ self.P @ F.T + qc * np.array([[dt**3 / 3, dt**2 / 2], [dt**2 / 2, dt]])
        if s.mocap is not None:
            S = self.P[0, 0] + self.sp**2
            K = self.P[:, 0] / S
            self.x = self.x + np.outer(K, s.mocap - self.x[0])
            self.P = self.P - np.outer(K, self.P[0, :])
        return self.x[1]


class SensedView:
    """What BayesMass reads (qpos, qvel, thrust impulse), built from the sensors instead of the simulator's true state."""

    def __init__(self, nq, nv):
        self.data = SimpleNamespace(qpos=np.zeros(nq))
        self.vm = np.zeros(nv)
        self.impulse = np.zeros(3)
