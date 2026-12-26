"""
AdaptiveQuadBench port of V4 with V4's own rotor allocation (Priority 5). The original port (aqb_ours.py, 'ours_v4') is unchanged.

Discrepancy corrected: aqb_ours.OursControl maps (f, M) to rotor thrusts with the plain inverse mixer and lets the motor-speed limits
clip each rotor independently (the benchmark clips commanded speeds, rotorpy multirotor.py:195), so under saturation thrust and roll /
pitch moment are distorted together. V4's flight stack (real_sim.allocate, used by every MuJoCo flight of V4) allocates yaw last: roll and
pitch with the thrust first (collective shifted, then clipped, if they do not fit), then as much yaw moment as the remaining rotor room
allows. This class is OursControl with only that allocation replaced, in thrust space with the benchmark's limits
[k_eta w_min^2, k_eta w_max^2]; the observer's thrust uses the commands actually sent (now within limits, so identical to what the
benchmark applies). Same mixer convention as real_sim.MIX: rows (thrust, M_x = sum r_y f, M_y = -sum r_x f, M_z = k_m/k_eta sum s_i f).
Where nothing saturates the commands equal the original port's to rounding.
"""
import numpy as np
from scipy.spatial.transform import Rotation

import aqb_ours as AQ
from aqb_ours import OursControl, vee, E3, G


def allocate_yaw_last(TM_to_f, f_to_TM, f, M, fmin, fmax):
    base = TM_to_f @ np.r_[f, M[0], M[1], 0.0]
    if base.min() < fmin or base.max() > fmax:                       # roll / pitch first: shift the collective, then clip
        base = base + np.clip(fmin - base.min(), 0.0, None) - np.clip(base.max() - fmax, 0.0, None)
        base = np.clip(base, fmin, fmax)
    yaw = TM_to_f @ np.array([0.0, 0.0, 0.0, 1.0])
    up = min(((fmax - b) / y if y > 0 else (fmin - b) / y) for b, y in zip(base, yaw))
    dn = max(((fmin - b) / y if y > 0 else (fmax - b) / y) for b, y in zip(base, yaw))
    mz = float(np.clip(M[2], dn, up))
    out = np.clip(base + mz * yaw, fmin, fmax)
    return out, bool(abs(mz - M[2]) > 1e-9 or np.any(np.abs(base - TM_to_f @ np.r_[f, M[0], M[1], 0.0]) > 1e-9))


class OursControlAlloc(OursControl):
    def __init__(self, quad_params, version="v4"):
        super().__init__(quad_params, version=version)
        self.f_min, self.f_max = self.k_eta * self.w_min ** 2, self.k_eta * self.w_max ** 2
        self.n_alloc_active, self.n_steps = 0, 0

    def update(self, t, state, flat_output):                        # = OursControl.update with the allocation replaced
        dt = 0.01 if self.t_prev is None else max(float(t - self.t_prev), 1e-4)
        if self.t_prev is not None and t <= self.t_prev:
            self.reset()
            dt = 0.01
        self.t_prev = t
        x, v = np.asarray(state["x"], float), np.asarray(state["v"], float)
        R = Rotation.from_quat(state["q"]).as_matrix()
        W = np.asarray(state["w"], float)
        xd, vd, ad = (np.asarray(flat_output[k], float) for k in ("x", "x_dot", "x_ddot"))
        yaw_d = float(flat_output["yaw"])
        b1d = np.array([np.cos(yaw_d), np.sin(yaw_d), 0.0])
        self._observe(v, R, dt)
        gust = float(np.clip(np.sqrt(self.g2) / (AQ.GUST_FULL * self.m * G), 0.0, 1.0))
        self.wn_att = AQ.WN_P + max(AQ.WN_GUST - AQ.WN_P, 0.0) * gust
        a_ff = ad - self.Fh / self.m
        pd = (self.k_x * (x - xd) + self.k_v * (v - vd)) / self.m
        tot = a_ff - pd
        if self.version == "v4":
            tot = tot.copy(); tot[:2] -= AQ.POS_KI * self.pos_int
            e = (x - xd)[:2]
            if float(np.hypot(*e)) < AQ.POS_EMAX:
                self.pos_int = self.pos_int + e * dt
                n = AQ.POS_KI * float(np.hypot(*self.pos_int))
                if n > AQ.POS_IMAX:
                    self.pos_int *= AQ.POS_IMAX / n
        h = float(np.hypot(tot[0], tot[1]))
        if self.version == "v1" and h > AQ.ACC_CAP:
            tot = tot.copy(); tot[:2] *= AQ.ACC_CAP / h
        a_cmd = tot + pd
        A = -self.k_x * (x - xd) - self.k_v * (v - vd) + self.m * G * E3 + self.m * a_cmd
        f = float(A @ (R @ E3))
        nA = np.linalg.norm(A)
        b3d = A / nA if nA > 1e-6 else E3
        b2 = np.cross(b3d, b1d)
        if np.linalg.norm(b2) < 1e-6:
            b2 = np.cross(b3d, np.array([1.0, 0.0, 0.0]) if abs(b3d[0]) < 0.9 else np.array([0.0, 1.0, 0.0]))
        b2 /= np.linalg.norm(b2)
        Rd = np.column_stack([np.cross(b2, b3d), b2, b3d])
        eR = 0.5 * vee(Rd.T @ R - R.T @ Rd)
        wn = self.wn_att * np.array([1.0, 1.0, AQ.YAW_SCALE])
        kR, kW = np.diag(self.J) * wn ** 2, 2 * AQ.ZETA_R * np.diag(self.J) * wn
        M = -kR * eR - kW * W + np.cross(W, self.J @ W)
        psi = np.arctan2(R[1, 0], R[0, 0])
        self.yaw_int = float(np.clip(self.yaw_int + np.angle(np.exp(1j * (psi - yaw_d))) * dt, -AQ.YAW_IMAX, AQ.YAW_IMAX))
        M[2] -= kR[2] / AQ.YAW_TI * self.yaw_int
        rotor_f, active = allocate_yaw_last(self.TM_to_f, self.f_to_TM, f, M, self.f_min, self.f_max)   # V4's yaw-last allocation
        self.n_alloc_active += int(active); self.n_steps += 1
        w_cmd = np.sqrt(np.clip(rotor_f, 0.0, None) / self.k_eta)
        TM_now = self.f_to_TM @ (self.k_eta * w_cmd ** 2)              # the thrusts actually commanded (within the limits)
        a_m = min(dt / self.tau_m, 1.0)
        self.T_hat += a_m * (float(TM_now[0]) - self.T_hat)
        self.M_hat += a_m * (TM_now[1:] - self.M_hat)
        return {"cmd_motor_speeds": w_cmd, "cmd_motor_thrusts": rotor_f, "cmd_thrust": f, "cmd_moment": M,
                "cmd_q": Rotation.from_matrix(Rd).as_quat(), "cmd_w": np.zeros(3), "cmd_v": vd}
# Cups_Y1106
