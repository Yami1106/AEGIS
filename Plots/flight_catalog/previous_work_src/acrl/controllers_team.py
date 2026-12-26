"""Contact controller for the team robot, built on the team's SE(3) geometric controller.

    outer loop (ours):  approach / force PI / position hold  ->  desired force vector F_des
    inner loop (team):  team.quadrotor_sim.SE3Controller.compute  ->  thrust f, body moment M
    model terms:        arm + payload gravity torque and contact torque from a NOMINAL copy
                        of the team MuJoCo model (payload at its nominal 0.2 kg)
    correction:         d_hat = [F_n_hat, tau_pitch_hat] from nothing / DOB / RL, as before

The team controller is used unmodified: passing x_d = x, v_d = v and
x_dd = (F_des - m g e3) / m makes its internal force vector A equal F_des exactly.
Its attitude gains (k_R = 0.4, k_Omega = 0.15, tuned for the bare 1.05 kg drone) are scaled
per axis by the extra inertia of the arm so the closed loop keeps the team's tuning.
"""
from __future__ import annotations

from types import SimpleNamespace

import mujoco
import numpy as np

from team.quadrotor_sim import SE3Controller

from .controllers import G
from .controllers3d import ContactController3D
from .team_robot import ARM_POSE

MOMENT_LIMIT = 2.0   # team file: mx, my, mz ctrlrange
THRUST_LIMIT = 40.0  # team file: thrust ctrlrange
J_BARE = np.array([0.0017969, 0.0017969, 0.003454])  # team drone inertia (no arm)


def _mat2quat(R):
    q = np.zeros(4)
    mujoco.mju_mat2Quat(q, R.flatten())
    return q


class TeamContactController(ContactController3D):
    def __init__(self, xml: str, use_dob=False, dt=0.01):
        super().__init__(use_dob=use_dob, dt=dt)
        self.nm = mujoco.MjModel.from_xml_string(xml)  # nominal model (payload 0.2 kg)
        self.nd = mujoco.MjData(self.nm)
        self.id_drone = self.nm.body("drone").id
        self.id_tip = self.nm.geom("tip").id
        self.id_probe = self.nm.body("probe").id
        self.arm_qadr = [self.nm.joint(q).qposadr[0] for q in ARM_POSE]
        sub = [b for b in range(self.nm.nbody) if self._in_subtree(b)]
        self.arm_bodies = [b for b in sub if b != self.id_drone]
        m_total = float(self.nm.body_subtreemass[self.id_drone])
        self.model = SimpleNamespace(mass=m_total, thrust_max=THRUST_LIMIT)  # used by outer loop + DOB
        self.J = self._composite_inertia()
        self.se3 = SE3Controller(m_total, np.diag(self.J))
        scale = np.diag(self.J) / J_BARE
        self.se3.k_R = 0.4 * scale
        self.se3.k_Omega = 0.15 * scale
        self.q_cmd = np.array(list(ARM_POSE.values()))

    def _in_subtree(self, b):
        while b != 0:
            if b == self.id_drone:
                return True
            b = self.nm.body_parentid[b]
        return False

    def _pose(self, p, R, q):
        nd = self.nd
        nd.qpos[0:3] = p
        nd.qpos[3:7] = _mat2quat(R)
        for a, v in zip(self.arm_qadr, q):
            nd.qpos[a] = v
        mujoco.mj_kinematics(self.nm, nd)

    def _composite_inertia(self):
        self._pose(np.zeros(3), np.eye(3), list(ARM_POSE.values()))
        nm, nd = self.nm, self.nd
        J = np.zeros((3, 3))
        for b in [self.id_drone] + self.arm_bodies:
            Rb = nd.ximat[b].reshape(3, 3)
            r = nd.xipos[b]
            J += Rb @ np.diag(nm.body_inertia[b]) @ Rb.T + nm.body_mass[b] * (r @ r * np.eye(3) - np.outer(r, r))
        return J

    def tau_model_team(self, s, fc, n):
        """Gravity torque of the arm + payload and contact torque, body frame, nominal model."""
        p, R = s["p"], s["R"]
        self._pose(p, R, s.get("q", self.q_cmd))
        nm, nd = self.nm, self.nd
        tau = np.zeros(3)
        for b in self.arm_bodies:
            tau += np.cross(nd.xipos[b] - p, np.array([0, 0, -nm.body_mass[b] * G]))
        tip = nd.geom_xpos[self.id_tip] + 0.012 * nd.xmat[self.id_probe].reshape(3, 3)[:, 0]
        tau += np.cross(tip - p, -fc * n)
        return R.T @ tau

    def compute(self, s: dict, d_ext=(0.0, 0.0)):
        g, dt = self.g, self.dt
        m = self.model.mass
        R, w, p, v = s["R"], s["w"], s["p"], s["v"]
        F_des, n, nh, fc_model, d_hat = self.outer_loop(s, d_ext, m=m)

        # hand the 100 Hz references to the 1 kHz attitude loop (see inner())
        self.x_dd = (F_des - m * G * np.array([0, 0, 1.0])) / m
        self.b1 = nh
        self.tau_ff = self.tau_model_team(s, fc_model, n) + np.array([0.0, d_hat[1], 0.0])
        tau_m = self.tau_ff
        f, M = self.inner(R, w)

        # arm: shoulder forward, elbow straight, wrist keeps the probe on the wall normal
        q = s.get("q", self.q_cmd)
        nb = R.T @ n
        wrist_total = np.arctan2(-nb[0], -nb[2])           # q2 + q3 + q4 that aligns the probe
        target = np.clip(wrist_total - q[1] - q[2], -1.0, 1.0)
        step = g.arm_rate * dt
        self.q_cmd[3] += np.clip(target - self.q_cmd[3], -step, step)

        self.prev = (w.copy(), f * R[:, 2], fc_model, M.copy(), tau_m)
        return np.concatenate([[f], M, self.q_cmd]), {"phase": self.phase, "d_hat": d_hat}

    def inner(self, R, w):
        """Team SE(3) attitude loop, called every physics step (1 kHz) with the IMU attitude + gyro."""
        z = np.zeros(3)
        f, M = self.se3.compute(z, z, R, w, z, z, self.x_dd, self.b1)
        M = np.clip(M - self.tau_ff, -MOMENT_LIMIT, MOMENT_LIMIT)
        return float(np.clip(f, 0.0, THRUST_LIMIT)), M

    def reset(self, *a, **k):
        super().reset(*a, **k)
        self.q_cmd = np.array(list(ARM_POSE.values()))
        self.x_dd = np.zeros(3)
        self.b1 = np.array([1.0, 0.0, 0.0])
        self.tau_ff = np.zeros(3)
