"""Model-based contact controller with a pluggable model correction d_hat.

This is a PLACEHOLDER for the CasADi/acados NMPC in the proposal. It is a
model-inversion controller built on the same simple prediction model
(rigid quadrotor + approximate arm + contact force model). It exposes the
interface the NMPC will have:

    m * x_dd   = Fx_thrust - F_contact_model + d_F
    I * th_dd  = tau_rotor + tau_model       + d_tau

d_hat = [F_n_hat, tau_pitch_hat] is injected into that model before the
control law is computed, so the controller (later: the NMPC optimiser)
stays responsible for the actual motor commands. d_hat comes from:
    * nothing (nominal),
    * a disturbance observer (DOB), or
    * the RL policy (learned model correction), optionally added on top of DOB.

When you swap in acados, keep `compute(sensors, d_ext)` and put d_hat into
the NMPC's dynamics as a parameter.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

G = 9.81


@dataclass
class NominalModel:
    m_body: float = 1.2
    m_arm: float = 0.08
    m_payload: float = 0.2     # nominal; the true value is randomised
    m_probe: float = 0.04
    I_body: float = 0.012
    body_com_x: float = -0.05  # battery counterweight
    rotor_arm: float = 0.17    # rotor x-offset from body origin
    arm_base: tuple = (0.08, -0.06)
    arm_com: tuple = (0.21, 0.0)       # arm frame
    payload_pos: tuple = (0.18, -0.02)  # arm frame
    probe_com: tuple = (0.43, 0.0)      # arm frame
    tip_center: tuple = (0.45, 0.0)     # arm frame
    tip_radius: float = 0.012
    thrust_max: float = 16.0

    @property
    def mass(self):
        return self.m_body + self.m_arm + self.m_payload + self.m_probe

    def _world(self, p_arm, pitch, arm):
        """Point in the arm frame -> offset from body origin, world x-z."""
        psi = pitch + arm
        bx, bz = self.arm_base
        # body-frame base offset rotated by pitch, arm-frame point rotated by psi
        x = bx * np.cos(pitch) + bz * np.sin(pitch) + p_arm[0] * np.cos(psi) + p_arm[1] * np.sin(psi)
        z = -bx * np.sin(pitch) + bz * np.cos(pitch) - p_arm[0] * np.sin(psi) + p_arm[1] * np.cos(psi)
        return x, z

    def inertia(self):
        I = self.I_body + self.m_body * self.body_com_x ** 2
        for m, p in ((self.m_arm, self.arm_com), (self.m_payload, self.payload_pos), (self.m_probe, self.probe_com)):
            x, z = self._world(p, 0.0, 0.0)
            I += m * (x * x + z * z)
        return I

    def gravity_torque(self, pitch, arm):
        """Pitch torque from arm + payload + probe weight (positive = nose down)."""
        bx = self.body_com_x * np.cos(pitch)
        tau = self.m_body * G * bx
        for m, p in ((self.m_arm, self.arm_com), (self.m_payload, self.payload_pos), (self.m_probe, self.probe_com)):
            x, _ = self._world(p, pitch, arm)
            tau += m * G * x
        return tau

    def contact_torque(self, f_n, pitch, arm, wall_angle):
        """Pitch torque from a normal force f_n pushing back on the tip."""
        x, z = self._world(self.tip_center, pitch, arm)
        n = np.array([np.cos(wall_angle), -np.sin(wall_angle)])  # into the wall
        fx, fz = -f_n * n
        return z * fx - x * fz


@dataclass
class Gains:
    kp_z: float = 14.0
    kd_z: float = 7.0
    ki_z: float = 4.0
    k_gap: float = 1.5       # approach: v_des = k_gap * gap
    kv_x: float = 3.5
    v_max: float = 0.6
    kf_p: float = 0.3        # contact: force PI + damping
    kf_i: float = 5.0
    kd_contact: float = 6.0
    kp_th: float = 150.0
    kd_th: float = 24.0
    max_tilt: float = 0.45
    dob_hz: float = 4.0
    dob_x_in_contact: bool = False  # in contact the force PI is already offset-free along the normal
    contact_on: float = 0.8   # N, load cell threshold to enter contact
    contact_off: float = 0.2  # N
    loss_time: float = 0.25   # s below contact_off before going back to approach
    arm_rate: float = 2.0     # rad/s arm command rate limit


class ContactController:
    APPROACH, CONTACT = 0, 1

    def __init__(self, use_dob=False, model: NominalModel | None = None, gains: Gains | None = None, dt=0.01):
        self.model = model or NominalModel()
        self.g = gains or Gains()
        self.use_dob = use_dob
        self.dt = dt
        self.reset()

    def reset(self, z_ref=1.0, f_ref=5.0, v_approach=0.3):
        self.z_ref, self.f_ref, self.v_app = z_ref, f_ref, v_approach
        self.phase = self.APPROACH
        self.z_int = 0.0
        self.f_int = 0.0
        self.loss_timer = 0.0
        self.d_dob = np.zeros(2)
        self.prev = None  # (vx, pitch_rate, Fx_applied, Fc_model, tau_rotor, tau_model)
        self.arm_cmd = 0.0

    def _dob_update(self, s):
        if self.prev is None:
            return
        vx0, w0, fx_app, fc_model, tau_r, tau_m = self.prev
        ax = s["ax"]  # IMU accelerometer (much less noisy than differentiating velocity)
        aw = (s["pitch_rate"] - w0) / self.dt
        m, I = self.model.mass, self.model.inertia()
        raw = np.array([m * ax - fx_app + fc_model, I * aw - tau_r - tau_m])
        a = self.dt / (1.0 / (2 * np.pi * self.g.dob_hz) + self.dt)
        self.d_dob = (1 - a) * self.d_dob + a * raw
        if self.phase == self.CONTACT and not self.g.dob_x_in_contact:
            self.d_dob[0] *= 0.9  # fade the normal-axis estimate out in contact
        self.d_dob = np.clip(self.d_dob, [-8.0, -1.5], [8.0, 1.5])

    def compute(self, s: dict, d_ext=(0.0, 0.0)):
        g, mdl, dt = self.g, self.model, self.dt
        m, I = mdl.mass, mdl.inertia()

        if self.use_dob:
            self._dob_update(s)
        d_hat = np.asarray(d_ext, dtype=float) + (self.d_dob if self.use_dob else 0.0)

        # --- phase logic (from the load cell) ---
        f = s["force"]
        if self.phase == self.APPROACH and f > g.contact_on:
            self.phase = self.CONTACT
            self.f_int = 0.0
        elif self.phase == self.CONTACT:
            self.loss_timer = self.loss_timer + dt if f < g.contact_off else 0.0
            if self.loss_timer > g.loss_time:
                self.phase = self.APPROACH
                self.loss_timer = 0.0

        # --- wall-normal axis (approximated as world x) ---
        if self.phase == self.APPROACH:
            v_des = np.clip(g.k_gap * s["gap"], self.v_app, g.v_max)
            a_x = g.kv_x * (v_des - s["vx"])
            fc_model = 0.0
        else:
            e = self.f_ref - f
            self.f_int = np.clip(self.f_int + e * dt, -2.0, 2.0)
            a_x = (g.kf_p * e + g.kf_i * self.f_int - g.kd_contact * s["vx"]) / m
            fc_model = self.f_ref  # model: wall pushes back with the preload
        fx = m * a_x + fc_model - d_hat[0]

        # --- altitude ---
        ez = self.z_ref - s["z"]
        self.z_int = np.clip(self.z_int + ez * dt, -0.5, 0.5)
        fz = m * (G + g.kp_z * ez - g.kd_z * s["vz"] + g.ki_z * self.z_int)

        th_des = np.clip(np.arctan2(fx, fz), -g.max_tilt, g.max_tilt)
        thrust = fz / np.cos(th_des)

        # --- pitch ---
        wall_angle_hat = s["wall_angle"]
        tau_model = mdl.gravity_torque(s["pitch"], s["arm"]) + mdl.contact_torque(fc_model, s["pitch"], s["arm"], wall_angle_hat)
        a_th = g.kp_th * (th_des - s["pitch"]) - g.kd_th * s["pitch_rate"]
        tau = I * a_th - tau_model - d_hat[1]

        l = mdl.rotor_arm
        tf = np.clip(thrust / 2 - tau / (2 * l), 0.0, mdl.thrust_max)
        tb = np.clip(thrust / 2 + tau / (2 * l), 0.0, mdl.thrust_max)

        # --- arm: keep the probe perpendicular to the estimated wall ---
        target = np.clip(wall_angle_hat - s["pitch"], -1.0, 1.0)
        step = g.arm_rate * dt
        self.arm_cmd += np.clip(target - self.arm_cmd, -step, step)

        # bookkeeping for the DOB (what was actually applied)
        tau_applied = l * (tb - tf)
        fx_applied = (tf + tb) * np.sin(s["pitch"])
        self.prev = (s["vx"], s["pitch_rate"], fx_applied, fc_model, tau_applied, tau_model)

        return np.array([tf, tb, self.arm_cmd]), {"phase": self.phase, "d_hat": d_hat, "th_des": th_des}
