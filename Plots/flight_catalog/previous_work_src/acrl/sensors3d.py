"""3-D pre-contact sensing head: 4 ToF beams in a cross + capacitive + load cell.

Same sensors and noise models as the 2-D head (sensors.py). The difference is the
geometry: the 4 hit points give a PLANE fit, so the head measures the full 3-D
wall normal (tilt *and* turn), not just one angle.
"""
from __future__ import annotations

import numpy as np

from .scene import TOF_3D
from .sensors import TIP_RADIUS, PreContactSensorHead

TIP_CENTER_3D = np.array([0.03, 0.0, 0.0])
BEAM_O = np.array([o for _, o, _ in TOF_3D])
BEAM_D = np.array([d for _, _, d in TOF_3D])


def rot_y(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def small_rotation(rng, sigma):
    w = rng.normal(0, sigma, 3)
    th = np.linalg.norm(w)
    if th < 1e-12:
        return np.eye(3)
    k = w / th
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * K @ K


class PreContactSensorHead3D(PreContactSensorHead):
    def reset(self, rng=None):
        super().reset(rng)
        self.tof = np.full(4, np.nan)
        self.n_world = np.array([1.0, 0.0, 0.0])  # wall normal estimate (into the wall)
        self.n_probe = np.array([1.0, 0.0, 0.0])

    def _plane_fit(self):
        """Returns (gap, normal in probe frame, n_valid)."""
        ok = np.isfinite(self.tof)
        n = int(ok.sum())
        if n == 0:
            return np.nan, None, 0
        pts = BEAM_O[ok] + self.tof[ok, None] * BEAM_D[ok]
        if n >= 3:
            c = pts - pts.mean(axis=0)
            _, sv, vt = np.linalg.svd(c)
            nrm = vt[2]
            if sv[1] < 1e-3:  # collinear points: plane undefined
                nrm = self.n_probe
            if nrm[0] < 0:
                nrm = -nrm
        else:
            nrm = self.n_probe  # keep the last known orientation
        gap = float((pts.mean(axis=0) - TIP_CENTER_3D) @ nrm) - TIP_RADIUS
        return gap, nrm, n

    def step(self, truth: dict) -> dict:
        c, rng = self.cfg, self.rng
        R = small_rotation(rng, c.ang_sigma) @ truth["R"]            # IMU attitude
        arm = truth["arm"] + rng.normal(0, c.ang_sigma)               # arm encoder
        if "R_probe_rel" in truth:   # multi-joint arm: probe orientation from the joint encoders
            R_probe = R @ small_rotation(rng, c.ang_sigma) @ truth["R_probe_rel"]
        else:
            R_probe = R @ rot_y(arm)

        new_tof = self._read_tof(np.asarray(truth["tof_ranges"]))
        cap_gap, cap_sigma = self._read_cap(truth["gap"])
        force = self._read_loadcell(truth["force"])

        tof_gap, nrm_p, n_tof = self._plane_fit()
        if new_tof and n_tof >= 3 and nrm_p is not None:
            n_w = R_probe @ nrm_p
            if self.angle_valid:
                self.n_world = self.n_world + 0.08 * (n_w - self.n_world)
                self.n_world /= np.linalg.norm(self.n_world)
            else:
                self.n_world = n_w
            self.angle_valid = True
        self.n_probe = R_probe.T @ self.n_world

        # gap Kalman filter (same as 2-D)
        F = np.array([[1.0, self.dt], [0.0, 1.0]])
        q = 4.0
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
            self._kf_update(0.0, 5e-4)
        gap_hat, gap_rate = self.kf_x
        closing = -gap_rate
        ttc = gap_hat / closing if closing > 0.02 else 10.0

        npb = self.n_probe
        return {
            "tof": self.tof.copy(),
            "tof_valid": int(np.isfinite(self.tof).sum()),
            "cap_gap": cap_gap,
            "cap_valid": bool(np.isfinite(cap_gap)),
            "force": force,
            "gap": float(gap_hat),
            "gap_rate": float(gap_rate),
            "ttc": float(min(ttc, 10.0)),
            "n_world": self.n_world.copy(),
            "angle_valid": self.angle_valid,
            "rel_pitch": float(np.arctan2(npb[2], npb[0])),   # probe-vs-wall, about probe y
            "rel_yaw": float(np.arctan2(npb[1], npb[0])),     # probe-vs-wall, about probe z
            "tilt_est": float(np.arccos(np.clip(npb[0], -1, 1))),
            # noisy state estimate
            "p": truth["p"] + rng.normal(0, c.pos_sigma, 3),
            "v": truth["v"] + rng.normal(0, c.vel_sigma, 3),
            "R": R,
            "w": truth["w"] + rng.normal(0, c.rate_sigma, 3),
            "a": truth["a"] + rng.normal(0, c.acc_sigma, 3),
            "arm": arm,
            **({"q": truth["q"] + rng.normal(0, c.ang_sigma, len(truth["q"]))} if "q" in truth else {}),
        }
