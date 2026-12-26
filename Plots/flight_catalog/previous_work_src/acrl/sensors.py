"""Pre-contact sensing head: low-cost sensor models and their fusion.

The head combines sensors that each fail in a different range, so together
they cover the whole approach-to-contact sequence (see README):

    distance to wall   4 m ............ 5 cm ...... 0 ...... in contact
    3x ToF (VL53L1X)   |=================|
    capacitive (FDC1004)          |=========|
    load cell (HX711)                         |================|

Fused outputs that no single sensor provides:
    * gap and closing speed across the full range (Kalman filter that switches
      between ToF, capacitive, and "contact" as a measurement)
    * wall normal angle relative to the probe (line fit through 3 ToF hits)
    * an impact warning, i.e. time-to-contact = gap / closing speed

All noise numbers are rough datasheet-level values; tune them as you learn more.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

# Beam origins (x, z) in the probe frame and beam angle (rad, towards +z).
# Must match the tof_* sites in assets/aerial_manipulator.xml.
TOF_BEAMS = (
    ((-0.01, 0.05), np.deg2rad(15.0)),
    ((-0.01, 0.035), 0.0),
    ((-0.01, -0.05), np.deg2rad(-15.0)),
)
TIP_CENTER = np.array([0.03, 0.0])  # tip sphere centre, probe frame (x, z)
TIP_RADIUS = 0.012


@dataclass
class SensorConfig:
    # VL53L1X-class single-point ToF
    tof_min: float = 0.04
    tof_max: float = 4.0
    tof_sigma0: float = 0.003     # m
    tof_sigma_rel: float = 0.005  # fraction of range
    tof_dropout: float = 0.02
    tof_rate_hz: float = 50.0
    # Capacitive proximity (electrode on the tip face)
    cap_range: float = 0.05       # usable range, m
    cap_d0: float = 0.01          # electrode geometry constant, m
    cap_sigma: float = 1.0        # noise on 1/(g + d0) signal
    cap_cal_err: float = 0.10     # per-episode calibration gain error (uniform +-)
    # Load cell + HX711
    lc_sigma: float = 0.05        # N
    lc_bias: float = 0.1          # per-episode bias (uniform +-), N
    lc_rate_hz: float = 80.0
    lc_quant: float = 0.01        # N
    # Pose estimate (mocap / VIO-like)
    pos_sigma: float = 0.002
    vel_sigma: float = 0.01
    ang_sigma: float = np.deg2rad(0.2)
    rate_sigma: float = np.deg2rad(1.0)
    acc_sigma: float = 0.05       # m/s^2, IMU accelerometer (world-frame, gravity removed)


class PreContactSensorHead:
    """Turns ground-truth sim quantities into noisy sensor readings + fused features."""

    def __init__(self, cfg: SensorConfig | None = None, dt: float = 0.01):
        self.cfg = cfg or SensorConfig()
        self.dt = dt
        self.rng = np.random.default_rng()
        self.reset()

    def reset(self, rng: np.random.Generator | None = None):
        if rng is not None:
            self.rng = rng
        c = self.cfg
        self.cap_gain = 1.0 + self.rng.uniform(-c.cap_cal_err, c.cap_cal_err)
        self.lc_bias = self.rng.uniform(-c.lc_bias, c.lc_bias)
        self.t = 0.0
        self._tof_next = 0.0
        self._lc_next = 0.0
        self.tof = np.full(3, np.nan)
        self.force = 0.0
        # Gap Kalman filter, state = [gap, gap_rate]
        self.kf_x = np.array([1.0, 0.0])
        self.kf_P = np.diag([4.0, 1.0])
        self.kf_init = False
        self.wall_angle = 0.0      # estimated wall tilt (world)
        self.wall_rel_angle = 0.0  # estimate of (probe angle - wall angle)
        self.angle_valid = False

    # ---------- individual sensors ----------
    def _read_tof(self, true_ranges: np.ndarray) -> bool:
        """Returns True when a new ToF sample arrived this step."""
        c = self.cfg
        if self.t + 1e-9 < self._tof_next:
            return False  # sample-and-hold between updates
        self._tof_next = self.t + 1.0 / c.tof_rate_hz
        out = np.full(len(true_ranges), np.nan)
        for i, r in enumerate(true_ranges):
            if r < 0 or r < c.tof_min or r > c.tof_max:
                continue  # no return / out of range
            if self.rng.random() < c.tof_dropout:
                continue
            out[i] = r + self.rng.normal(0, c.tof_sigma0 + c.tof_sigma_rel * r)
        self.tof = out
        return True

    def _read_cap(self, true_gap: float):
        """Returns (gap estimate, sigma) or (nan, inf) when out of range."""
        c = self.cfg
        g = max(true_gap, 0.0)
        s = self.cap_gain / (g + c.cap_d0) + self.rng.normal(0, c.cap_sigma)
        g_est = 1.0 / max(s, 1e-3) - c.cap_d0
        if g_est > c.cap_range:
            return np.nan, np.inf
        sigma = (g_est + c.cap_d0) ** 2 * c.cap_sigma + 0.1 * c.cap_cal_err * g_est
        return max(g_est, 0.0), sigma

    def _read_loadcell(self, true_force: float):
        c = self.cfg
        if self.t + 1e-9 >= self._lc_next:
            self._lc_next = self.t + 1.0 / c.lc_rate_hz
            f = true_force + self.lc_bias + self.rng.normal(0, c.lc_sigma)
            self.force = round(f / c.lc_quant) * c.lc_quant
        return self.force

    # ---------- fusion ----------
    def _tof_geometry(self):
        """Fit the wall line through the valid ToF hit points (probe frame).

        Returns (perpendicular gap from tip face, relative angle, n_valid).
        relative angle = probe pointing angle - wall angle (0 = perpendicular).
        """
        pts = []
        for (o, a), d in zip(TOF_BEAMS, self.tof):
            if np.isfinite(d):
                pts.append((o[0] + d * np.cos(a), o[1] + d * np.sin(a)))
        n = len(pts)
        if n == 0:
            return np.nan, np.nan, 0
        pts = np.asarray(pts)
        if n == 1:
            # one beam: assume the last known angle
            ang = self.wall_rel_angle
        else:
            centred = pts - pts.mean(axis=0)
            _, _, vt = np.linalg.svd(centred)
            t = vt[0]                      # wall direction
            nrm = np.array([t[1], -t[0]])  # normal
            if nrm[0] < 0:
                nrm = -nrm                 # point into the wall
            ang = np.arctan2(nrm[1], nrm[0])
        nrm = np.array([np.cos(ang), np.sin(ang)])
        gap = float((pts.mean(axis=0) - TIP_CENTER) @ nrm) - TIP_RADIUS
        return gap, ang, n

    def _kf_update(self, z: float, sigma: float):
        H = np.array([1.0, 0.0])
        S = H @ self.kf_P @ H + sigma ** 2
        K = self.kf_P @ H / S
        self.kf_x = self.kf_x + K * (z - H @ self.kf_x)
        self.kf_P = self.kf_P - np.outer(K, H) @ self.kf_P

    def step(self, truth: dict) -> dict:
        """truth: tof_ranges(3), gap, force, and pose/velocity terms."""
        c = self.cfg
        rng = self.rng
        pitch = truth["pitch"] + rng.normal(0, c.ang_sigma)
        arm = truth["arm"] + rng.normal(0, c.ang_sigma)
        psi = pitch + arm  # probe pointing angle from IMU + arm encoder

        new_tof = self._read_tof(np.asarray(truth["tof_ranges"]))
        cap_gap, cap_sigma = self._read_cap(truth["gap"])
        force = self._read_loadcell(truth["force"])

        tof_gap, tof_ang, n_tof = self._tof_geometry()
        if new_tof and n_tof >= 2 and np.isfinite(tof_ang):
            # The wall does not rotate, so estimate its world angle with a slow
            # filter (ToF relative angle + IMU/encoder probe angle).
            phi_sample = psi - tof_ang
            if self.angle_valid:
                self.wall_angle += 0.08 * (phi_sample - self.wall_angle)
            else:
                self.wall_angle = phi_sample
            self.angle_valid = True
        self.wall_rel_angle = psi - (self.wall_angle if self.angle_valid else 0.0)

        # Kalman predict (constant velocity)
        F = np.array([[1.0, self.dt], [0.0, 1.0]])
        q = 4.0  # accel noise, m/s^2
        Q = q ** 2 * np.array([[self.dt ** 4 / 4, self.dt ** 3 / 2], [self.dt ** 3 / 2, self.dt ** 2]])
        self.kf_x = F @ self.kf_x
        self.kf_P = F @ self.kf_P @ F.T + Q
        if np.isfinite(tof_gap):
            if not self.kf_init:
                self.kf_x = np.array([tof_gap, 0.0])
                self.kf_init = True
            self._kf_update(tof_gap, c.tof_sigma0 + c.tof_sigma_rel * (tof_gap + 0.05) + 0.003)
        if np.isfinite(cap_gap):
            self._kf_update(cap_gap, cap_sigma + 1e-4)
        if force > 0.5:
            self._kf_update(0.0, 5e-4)  # touching => gap is zero
        gap_hat, gap_rate = self.kf_x

        closing = -gap_rate
        ttc = gap_hat / closing if closing > 0.02 else 10.0

        return {
            "tof": self.tof.copy(),
            "tof_valid": int(np.isfinite(self.tof).sum()),
            "cap_gap": cap_gap,
            "cap_valid": bool(np.isfinite(cap_gap)),
            "force": force,
            "gap": float(gap_hat),
            "gap_rate": float(gap_rate),
            "ttc": float(min(ttc, 10.0)),
            "wall_rel_angle": float(self.wall_rel_angle),
            "wall_angle": float(self.wall_angle) if self.angle_valid else 0.0,  # assume vertical if unknown
            "angle_valid": self.angle_valid,
            # noisy state estimate
            "x": truth["x"] + rng.normal(0, c.pos_sigma),
            "z": truth["z"] + rng.normal(0, c.pos_sigma),
            "pitch": pitch,
            "arm": arm,
            "vx": truth["vx"] + rng.normal(0, c.vel_sigma),
            "vz": truth["vz"] + rng.normal(0, c.vel_sigma),
            "pitch_rate": truth["pitch_rate"] + rng.normal(0, c.rate_sigma),
            "ax": truth["ax"] + rng.normal(0, c.acc_sigma),
        }

    def advance(self):
        self.t += self.dt
