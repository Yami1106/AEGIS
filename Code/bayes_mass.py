"""
Our Bayesian load estimate: a Kalman filter on the load mass from the robot's linear momentum (moved here unchanged from adaptive.py).

Linear momentum of drone + arm + load over a window T gives, for any arm motion,
    y = impulse - m0 (dv_c0 + g e3 T) = m_load (dv_hand + g e3 T) = m_load phi
    impulse = integral of the commanded thrust,  v_c0 = CoM speed of the robot without load,  v_hand = speed of the hand's CoM
The speeds come from the measured drone state and joint encoders through the nominal kinematics. The filter gives the estimate and
its uncertainty, with no training; a large innovation reopens the covariance when the load changes (grab / release).
Its weakness: wind, drag and thrust errors push on the whole robot and enter this equation directly.
"""

import sys
from pathlib import Path

import mujoco
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from am_env import G, MODEL_PATH  # noqa: E402
from load_env import M_HAT_MAX  # noqa: E402

E3 = np.array([0.0, 0.0, 1.0])


class BayesMass:
    """Kalman filter on the load mass from the momentum balance above. Call it every 0.1 s: returns the estimate to use."""

    def __init__(self, env, sigma_v=0.02, q=0.002, p0=0.3, rate=0.05, reopen=8.0, p_reopen=0.15):
        self.env = env
        self.nom = mujoco.MjModel.from_xml_path(str(MODEL_PATH))     # robot without load
        self.d = mujoco.MjData(self.nom)
        self.m0 = float(self.nom.body_mass[1:].sum())
        self.hand, self.drone = self.nom.body("hand").id, self.nom.body("drone").id
        self.R_noise = (self.m0 * np.sqrt(2) * sigma_v) ** 2 + 0.01 ** 2
        self.Q, self.P0, self.rate, self.reopen, self.p_reopen = q ** 2, p0 ** 2, rate, reopen, p_reopen ** 2
        self.reset()

    def reset(self):
        self.mean, self.P, self.applied, self.g = 0.0, self.P0, 0.0, 0.0
        self.prev, self.history = None, []

    def _speeds(self):
        """CoM speed of the robot without load, and the hand's speed, from the measured state and the nominal kinematics."""
        d, e = self.d, self.env
        d.qpos[:], d.qvel[:] = e.data.qpos, e.vm
        mujoco.mj_kinematics(self.nom, d)
        mujoco.mj_comPos(self.nom, d)
        mujoco.mj_comVel(self.nom, d)
        mujoco.mj_subtreeVel(self.nom, d)
        res = np.zeros(6)
        mujoco.mj_objectVelocity(self.nom, d, mujoco.mjtObj.mjOBJ_BODY, self.hand, res, 0)
        return d.subtree_linvel[self.drone].copy(), res[3:6].copy()

    def __call__(self, obs):
        e = self.env
        now = (obs["t"], *self._speeds())
        if self.prev is not None:
            T = now[0] - self.prev[0]
            y = e.impulse - self.m0 * (now[1] - self.prev[1] + G * E3 * T)
            phi = now[2] - self.prev[2] + G * E3 * T
            P = self.P + self.Q
            S = P * np.outer(phi, phi) + self.R_noise * np.eye(3)
            inn = y - phi * self.mean
            psi = float(inn @ np.linalg.solve(S, inn))
            self.g = 0.5 * min(psi, 25.0) + 0.5 * self.g
            if self.g > self.reopen:                                # the innovation says the load changed: trust new data again
                P += self.p_reopen
                S = P * np.outer(phi, phi) + self.R_noise * np.eye(3)
                self.g = 0.0
            K = P * np.linalg.solve(S, phi)
            self.mean += float(K @ inn)
            self.P = float((1.0 - K @ phi) * P)
        self.prev = now
        e.impulse[:] = 0.0
        self.applied += float(np.clip(np.clip(self.mean, 0.0, M_HAT_MAX) - self.applied, -self.rate, self.rate))
        self.history.append((obs["t"], self.mean, np.sqrt(self.P)))
        return self.applied
