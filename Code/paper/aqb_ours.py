"""
Our flight controller ported to AdaptiveQuadBench / RotorPy (phase 2 independent benchmark, Addendum G). Standalone (numpy and scipy
only), same interface as the benchmark's controllers (MultirotorControlTemplate): update(t, state, flat_output) -> motor speeds.

What is ported, from the MuJoCo code (constants unchanged; gains as natural frequencies times this robot's own mass and inertia):
  geometric controller   quadrotor_sim.SE3Controller: A = -k_x e_x - k_v e_v + m g e3 + m a_ff; k_x = m wn_x^2, k_v = 2 zeta_x m wn_x
                         (wn_x 2.2 rad/s, zeta_x 0.9, am_env); attitude PD k_R = J wn^2, k_W = 2 zeta_R J wn (wn = WN_ATT x [1, 1, 0.3],
                         zeta_R 0.8, real_sim); thrust f = A . b3; heading from the trajectory's yaw (b1d)
  wind observer + feed-forward   extra_wind_aware._observe: momentum disturbance observer, gain k_obs 2.8827 /s (config.json),
                         clipped at 0.5 m g; a_ff = a_d - F_hat / m
  gust rule              WN_ATT = wn_p + max(wn_gust - wn_p, 0) * gust, wn_p = 10 rad/s with no parcel (rule 3 with the mass unchanged),
                         wn_gust 8.8835 rad/s, gust_full 0.0324 (config.json). Without a parcel wn_gust < wn_p, so WN_ATT stays 10 rad/s
  heading integral       harness._yaw_integral, ti 0.5 s, |integral| <= 0.5 rad s
  V1 only                harness._acc_cap: horizontal command (path + feedback + feed-forward) limited to 0.40 g at all times
  V4 only                harness._acc_cap position integral ki 4, |a_I| <= 0.30 g, no integration beyond 0.5 m; no cap (no parcel)
  V5 (Addendum H)        V4 + torque disturbance observer: the angular-momentum counterpart of the wind observer,
                         tau_hat = K_tau (J w - J w0 - integral(M_applied - w x J w + tau_hat) dt), M_cmd = M - tau_hat, |tau_hat| clipped;
                         M_applied = the moment of the controller's own rotor commands after the motor limits, lagged like the thrust.
                         'ours_v5k<K>' sets K_tau (1/s)
Switched off (need the manipulator or a parcel): arm-joint weighing, arm damping, payload-aware gain softening, wind-aware heading
(it turns the arm's centre-of-mass offset into the wind), the thrust-offset and arm-momentum compensation.

Sensing: the benchmark's true state (x, v, q, w), the same as every benchmark controller. The observer's thrust is the controller's own
commanded thrust after the motor speed limits, through a first-order lag at the nominal motor time constant (as in real_sim).
"""
import numpy as np
from scipy.spatial.transform import Rotation

G = 9.81
E3 = np.array([0.0, 0.0, 1.0])
WN_X, ZETA_X = 2.2, 0.9
WN_P, YAW_SCALE, ZETA_R = 10.0, 0.3, 0.8
K_OBS, WN_GUST, GUST_FULL = 2.8827, 8.8835, 0.0324
YAW_TI, YAW_IMAX = 0.5, 0.5
ACC_CAP = 0.40 * G
POS_KI, POS_IMAX, POS_EMAX = 4.0, 0.30 * G, 0.5
TDO_K, TDO_LIM = 10.0, 0.5           # 1/s, N m (roll/pitch; yaw 0.3x); TDO_K is replaced by the development choice (Addendum H)


def vee(S):
    return np.array([S[2, 1], S[0, 2], S[1, 0]])


class OursControl:
    def __init__(self, quad_params, version="v4"):
        p = quad_params
        self.k_tau = float(version[3:]) if version.startswith("v5k") else (TDO_K if version == "v5" else 0.0)
        self.version = "v4" if version.startswith("v5") else version
        self.m = float(p["mass"])
        self.J = np.array([[p["Ixx"], p["Ixy"], p["Ixz"]], [p["Ixy"], p["Iyy"], p["Iyz"]], [p["Ixz"], p["Iyz"], p["Izz"]]], float)
        self.k_eta, k = float(p["k_eta"]), float(p["k_m"]) / float(p["k_eta"])
        rp = p["rotor_pos"]
        f_to_TM = np.vstack((np.ones((1, 4)), np.hstack([np.cross(rp[key], E3).reshape(-1, 1)[0:2] for key in rp]),
                             (k * np.asarray(p["rotor_directions"], float)).reshape(1, -1)))
        self.f_to_TM = f_to_TM
        self.TM_to_f = np.linalg.inv(f_to_TM)
        self.w_min, self.w_max = float(p["rotor_speed_min"]), float(p["rotor_speed_max"])
        self.tau_m = float(p["tau_m"])
        self.k_x, self.k_v = self.m * WN_X ** 2, 2 * ZETA_X * self.m * WN_X
        self.reset()

    def reset(self):
        self.t_prev, self.T_hat, self.I, self.p0, self.Fh, self.g2 = None, self.m * G, None, None, np.zeros(3), 0.0
        self.yaw_int, self.pos_int, self.wn_att = 0.0, np.zeros(2), WN_P
        self.M_hat, self.tau_hat, self.LI, self.L0 = np.zeros(3), np.zeros(3), None, None

    def update_trajectory(self, trajectory):
        self.reset()

    def _observe(self, v, R, dt):
        p = self.m * v
        if self.I is None:
            self.I, self.p0 = np.zeros(3), p.copy()
        self.I += (R @ E3 * self.T_hat - self.m * G * E3 + self.Fh) * dt
        self.Fh = K_OBS * (p - self.p0 - self.I)
        n, lim = np.linalg.norm(self.Fh), 0.5 * self.m * G
        if n > lim:
            self.Fh *= lim / n
        self.g2 += dt / 2.0 * (float(self.Fh[0] ** 2 + self.Fh[1] ** 2) - self.g2)

    def update(self, t, state, flat_output):
        dt = 0.01 if self.t_prev is None else max(float(t - self.t_prev), 1e-4)
        if self.t_prev is not None and t <= self.t_prev:   # a new flight with the same controller object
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
        gust = float(np.clip(np.sqrt(self.g2) / (GUST_FULL * self.m * G), 0.0, 1.0))
        self.wn_att = WN_P + max(WN_GUST - WN_P, 0.0) * gust
        a_ff = ad - self.Fh / self.m                                   # wind feed-forward
        pd = (self.k_x * (x - xd) + self.k_v * (v - vd)) / self.m
        tot = a_ff - pd
        if self.version == "v4":                                       # position integral, anti-windup
            tot = tot.copy(); tot[:2] -= POS_KI * self.pos_int
            e = (x - xd)[:2]
            if float(np.hypot(*e)) < POS_EMAX:
                self.pos_int = self.pos_int + e * dt
                n = POS_KI * float(np.hypot(*self.pos_int))
                if n > POS_IMAX:
                    self.pos_int *= POS_IMAX / n
        h = float(np.hypot(tot[0], tot[1]))
        if self.version == "v1" and h > ACC_CAP:                       # acceleration cap (V1: always on)
            tot = tot.copy(); tot[:2] *= ACC_CAP / h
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
        wn = self.wn_att * np.array([1.0, 1.0, YAW_SCALE])
        kR, kW = np.diag(self.J) * wn ** 2, 2 * ZETA_R * np.diag(self.J) * wn
        M = -kR * eR - kW * W + np.cross(W, self.J @ W)
        psi = np.arctan2(R[1, 0], R[0, 0])                              # heading integral
        self.yaw_int = float(np.clip(self.yaw_int + np.angle(np.exp(1j * (psi - yaw_d))) * dt, -YAW_IMAX, YAW_IMAX))
        M[2] -= kR[2] / YAW_TI * self.yaw_int
        if self.k_tau > 0:                                             # torque disturbance observer (V5)
            L = self.J @ W
            if self.LI is None:
                self.LI, self.L0 = np.zeros(3), L.copy()
            self.LI += (self.M_hat - np.cross(W, L) + self.tau_hat) * dt
            self.tau_hat = self.k_tau * (L - self.L0 - self.LI)
            lim = TDO_LIM * np.array([1.0, 1.0, 0.3])
            self.tau_hat = np.clip(self.tau_hat, -lim, lim)
            M = M - self.tau_hat

        rotor_f = self.TM_to_f @ np.r_[f, M]
        w_cmd = np.sign(rotor_f) * np.sqrt(np.abs(rotor_f) / self.k_eta)
        w_lim = np.clip(w_cmd, self.w_min, self.w_max)
        TM_now = self.f_to_TM @ (self.k_eta * w_lim ** 2)              # what the controller thinks the rotors give
        a_m = min(dt / self.tau_m, 1.0)
        self.T_hat += a_m * (float(TM_now[0]) - self.T_hat)
        self.M_hat += a_m * (TM_now[1:] - self.M_hat)
        return {"cmd_motor_speeds": w_cmd, "cmd_motor_thrusts": rotor_f, "cmd_thrust": f, "cmd_moment": M,
                "cmd_q": Rotation.from_matrix(Rd).as_quat(), "cmd_w": np.zeros(3), "cmd_v": vd}
# Cups_Y1106
