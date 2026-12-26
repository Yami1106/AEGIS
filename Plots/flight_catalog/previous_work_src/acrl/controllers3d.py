"""3-D model-based contact controller (placeholder for the NMPC), same d_hat interface.

Prediction model (world frame, n = horizontal wall normal estimate, b = body frame):
    m * a          = T * R e3 - m g e3 - F_contact_model * n + d_F * n
    I * dw/dt      = tau_rotor + tau_model + d_tau * e_y(body)

Outer loop: approach / force PI along n, position hold along the wall and in height.
Inner loop: geometric attitude control on SO(3) (Lee et al. 2010) with yaw = face the wall.
The arm keeps the probe on the estimated wall normal; yaw handles the turn of the wall.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .controllers import G, Gains, NominalModel
from .scene import ROTORS_3D, THRUST_MAX_3D, YAW_COEF


def vee(M):
    return np.array([M[2, 1], M[0, 2], M[1, 0]])


def rot_y(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


@dataclass
class Gains3D(Gains):
    kp_lat: float = 6.0
    kd_lat: float = 4.5
    kR: float = 160.0     # attitude stiffness (per unit inertia)
    kW: float = 24.0
    kR_yaw: float = 25.0
    kW_yaw: float = 9.0


class ContactController3D:
    APPROACH, CONTACT = 0, 1

    def __init__(self, use_dob=False, model: NominalModel | None = None, gains: Gains3D | None = None, dt=0.01):
        self.model = model or NominalModel(thrust_max=THRUST_MAX_3D)
        self.g = gains or Gains3D()
        self.use_dob = use_dob
        self.dt = dt
        I = self.model.inertia()
        self.J = np.diag([I, I, 0.02 + 0.6 * (I - self.model.I_body)])
        # allocation: [T, tau_x, tau_y, tau_z] = A f
        self.A = np.array([[1.0] * 4,
                           [y for _, _, y, _ in ROTORS_3D],
                           [-x for _, x, _, _ in ROTORS_3D],
                           [s * YAW_COEF for *_, s in ROTORS_3D]])
        self.A_inv = np.linalg.inv(self.A)
        self.reset()

    def reset(self, z_ref=1.0, f_ref=5.0, v_approach=0.3, lateral_ref=None, heading0=np.array([1.0, 0, 0])):
        self.z_ref, self.f_ref, self.v_app = z_ref, f_ref, v_approach
        self.phase = self.APPROACH
        self.z_int = self.f_int = self.loss_timer = 0.0
        self.d_dob = np.zeros(2)
        self.prev = None
        self.arm_cmd = 0.0
        self.heading0 = heading0 / np.linalg.norm(heading0)
        self.lateral_ref = lateral_ref  # position (world) whose along-wall coordinate is held

    # ---------------------------------------------------------- model terms
    def _body_points(self, arm):
        mdl = self.model
        Ra = rot_y(arm)
        base = np.array([mdl.arm_base[0], 0.0, mdl.arm_base[1]])
        pts = []
        for m, p in ((mdl.m_arm, mdl.arm_com), (mdl.m_payload, mdl.payload_pos), (mdl.m_probe, mdl.probe_com)):
            pts.append((m, base + Ra @ np.array([p[0], 0.0, p[1]])))
        tip = base + Ra @ np.array([mdl.tip_center[0], 0.0, mdl.tip_center[1]])
        return pts, tip

    def tau_model(self, R, arm, fc, n):
        """Gravity torque of arm/payload/probe/battery + contact torque, body frame."""
        pts, tip = self._body_points(arm)
        g_b = R.T @ np.array([0.0, 0.0, -G])
        tau = np.cross(np.array([self.model.body_com_x, 0, 0]), self.model.m_body * g_b)
        for m, r in pts:
            tau += np.cross(r, m * g_b)
        tau += np.cross(tip, R.T @ (-fc * n))
        return tau

    def _wall_frame(self, s):
        n = s["n_world"] if s["angle_valid"] else self.heading0
        nh = np.array([n[0], n[1], 0.0])
        nh = nh / max(np.linalg.norm(nh), 1e-6)
        t = np.cross(np.array([0, 0, 1.0]), nh)
        return n, nh, t

    def _dob_update(self, s, nh):
        if self.prev is None:
            return
        w0, f_app, fc_model, tau_r, tau_m = self.prev
        m = self.model.mass
        dw = (s["w"] - w0) / self.dt
        raw_f = m * (s["a"] @ nh) - (f_app @ nh - fc_model)
        raw_t = self.J[1, 1] * dw[1] - tau_r[1] - tau_m[1]
        a = self.dt / (1.0 / (2 * np.pi * self.g.dob_hz) + self.dt)
        self.d_dob = (1 - a) * self.d_dob + a * np.array([raw_f, raw_t])
        self.d_dob = np.clip(self.d_dob, [-8.0, -1.5], [8.0, 1.5])
        if self.phase == self.CONTACT and not self.g.dob_x_in_contact:
            self.d_dob[0] *= 0.9

    # ---------------------------------------------------------------- main
    def outer_loop(self, s: dict, d_ext=(0.0, 0.0), m=None):
        """Phase logic + approach/force/position loops -> desired force vector (world)."""
        g, dt = self.g, self.dt
        m = self.model.mass if m is None else m
        p, v = s["p"], s["v"]
        n, nh, t = self._wall_frame(s)
        if self.lateral_ref is None:
            self.lateral_ref = p.copy()
        if self.use_dob:
            self._dob_update(s, nh)
        d_hat = np.asarray(d_ext, dtype=float) + (self.d_dob if self.use_dob else 0.0)

        f = s["force"]
        if self.phase == self.APPROACH and f > g.contact_on:
            self.phase, self.f_int = self.CONTACT, 0.0
        elif self.phase == self.CONTACT:
            self.loss_timer = self.loss_timer + dt if f < g.contact_off else 0.0
            if self.loss_timer > g.loss_time:
                self.phase, self.loss_timer = self.APPROACH, 0.0

        vn = v @ nh
        if self.phase == self.APPROACH:
            v_des = np.clip(g.k_gap * s["gap"], self.v_app, g.v_max)
            a_n = g.kv_x * (v_des - vn)
            fc_model = 0.0
        else:
            e = self.f_ref - f
            self.f_int = np.clip(self.f_int + e * dt, -2.0, 2.0)
            a_n = (g.kf_p * e + g.kf_i * self.f_int - g.kd_contact * vn) / m
            fc_model = self.f_ref
        a_t = g.kp_lat * ((self.lateral_ref - p) @ t) - g.kd_lat * (v @ t)
        ez = self.z_ref - p[2]
        self.z_int = np.clip(self.z_int + ez * dt, -0.5, 0.5)
        a_z = g.kp_z * ez - g.kd_z * v[2] + g.ki_z * self.z_int

        F_h = m * (a_n * nh + a_t * t) + (fc_model - d_hat[0]) * nh
        F_z = m * (G + a_z)
        h = np.linalg.norm(F_h)
        h_max = F_z * np.tan(g.max_tilt)
        if h > h_max:
            F_h *= h_max / h
        F_des = F_h + np.array([0, 0, F_z])
        return F_des, n, nh, fc_model, d_hat

    def compute(self, s: dict, d_ext=(0.0, 0.0)):
        g, mdl, dt = self.g, self.model, self.dt
        R, w = s["R"], s["w"]
        F_des, n, nh, fc_model, d_hat = self.outer_loop(s, d_ext)

        # desired attitude: thrust along F_des, heading = face the wall
        b3 = F_des / np.linalg.norm(F_des)
        b2 = np.cross(b3, nh)
        b2 /= np.linalg.norm(b2)
        b1 = np.cross(b2, b3)
        R_des = np.column_stack([b1, b2, b3])
        thrust = F_des @ R[:, 2]

        eR = 0.5 * vee(R_des.T @ R - R.T @ R_des)
        kR = np.array([g.kR, g.kR, g.kR_yaw])
        kW = np.array([g.kW, g.kW, g.kW_yaw])
        J = self.J
        tau_m = self.tau_model(R, s["arm"], fc_model, n)
        tau = J @ (-kR * eR - kW * w) + np.cross(w, J @ w) - tau_m - np.array([0.0, d_hat[1], 0.0])

        fr = np.clip(self.A_inv @ np.array([thrust, *tau]), 0.0, mdl.thrust_max)

        # arm: point the probe along the estimated wall normal (in the body x-z plane)
        nb = R.T @ n
        target = np.clip(np.arctan2(-nb[2], nb[0]), -1.0, 1.0)
        step = g.arm_rate * dt
        self.arm_cmd += np.clip(target - self.arm_cmd, -step, step)

        applied = self.A @ fr
        self.prev = (w.copy(), applied[0] * R[:, 2], fc_model, applied[1:], tau_m)
        return np.concatenate([fr, [self.arm_cmd]]), {"phase": self.phase, "d_hat": d_hat}
