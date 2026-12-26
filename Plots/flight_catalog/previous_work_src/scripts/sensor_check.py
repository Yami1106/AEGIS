"""Show what the fused pre-contact sensing head measures vs. each sensor alone.

    python scripts/sensor_check.py
Writes results/sensor_fusion.png
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from acrl import AerialContactEnv  # noqa: E402


def main():
    p = dict(payload=0.2, stiffness=8e3, damping_ratio=0.4, v_approach=0.25, wall_tilt=0.12, gap0=0.8, payload_jump=None)
    env = AerialContactEnv(controller="nominal", params=p)
    env.reset(seed=2)
    rec = {k: [] for k in ("t", "gap", "tof_gap", "cap_gap", "fused", "force_true", "force_meas", "ang_true", "ang_est", "ttc", "closing")}
    for _ in range(env.max_steps):
        _, _, term, trunc, info = env.step(np.zeros(2))
        s, h = env.sens, env.head
        tof_gap, _, n = h._tof_geometry()
        rec["t"].append(info["t"])
        rec["gap"].append(info["gap_true"])
        rec["tof_gap"].append(tof_gap if n else np.nan)
        rec["cap_gap"].append(s["cap_gap"])
        rec["fused"].append(s["gap"])
        rec["force_true"].append(info["force_true"])
        rec["force_meas"].append(s["force"])
        rec["ang_true"].append(np.rad2deg(info["tilt"]))
        rec["ang_est"].append(np.rad2deg(s["wall_rel_angle"]))
        rec["ttc"].append(s["ttc"])
        rec["closing"].append(-s["gap_rate"])
        if term or trunc:
            break
    r = {k: np.asarray(v, dtype=float) for k, v in rec.items()}

    fig, ax = plt.subplots(4, 1, figsize=(10, 10), sharex=True)
    ax[0].plot(r["t"], r["gap"], "k", lw=2, label="true gap")
    ax[0].plot(r["t"], r["tof_gap"], ".", ms=3, label="3x ToF line fit (valid > 4 cm range)")
    ax[0].plot(r["t"], r["cap_gap"], ".", ms=3, label="capacitive (valid < 5 cm)")
    ax[0].plot(r["t"], r["fused"], lw=1.2, label="fused (Kalman)")
    ax[0].set_ylabel("gap (m)")
    ax[0].legend(fontsize=8)

    inset = ax[1]
    inset.plot(r["t"], r["gap"] * 1000, "k", lw=2, label="true")
    inset.plot(r["t"], r["tof_gap"] * 1000, ".", ms=3, label="ToF")
    inset.plot(r["t"], r["cap_gap"] * 1000, ".", ms=3, label="capacitive")
    inset.plot(r["t"], r["fused"] * 1000, lw=1.2, label="fused")
    inset.set_ylim(-3, 60)
    inset.set_ylabel("gap, last 6 cm (mm)")
    inset.legend(fontsize=8)

    ax[2].plot(r["t"], r["ang_true"], "k", lw=2, label="true probe-to-wall tilt")
    ax[2].plot(r["t"], r["ang_est"], label="estimated from 3 ToF beams + IMU")
    ax[2].axhspan(-3, 3, color="g", alpha=0.08, label="valid NDT window (+-3 deg)")
    ax[2].set_ylabel("tilt (deg)")
    ax[2].legend(fontsize=8)

    ax[3].plot(r["t"], r["force_true"], "k", lw=2, label="true contact force")
    ax[3].plot(r["t"], r["force_meas"], lw=1, label="load cell (HX711, 80 Hz)")
    ax3b = ax[3].twinx()
    ttc = np.where(r["force_meas"] < 0.5, np.clip(r["ttc"], 0, 2), np.nan)  # only meaningful before touching
    ax3b.plot(r["t"], ttc, "r--", lw=1, label="time-to-contact (s)")
    ax3b.set_ylabel("time to contact (s)", color="r")
    ax[3].set_ylabel("force (N)")
    ax[3].set_xlabel("time (s)")
    ax[3].legend(fontsize=8, loc="upper left")
    for a in ax:
        a.grid(alpha=0.3)
    fig.suptitle("Pre-contact sensing head: wall tilted 7 deg, approach 0.25 m/s (nominal controller)", fontsize=10)
    fig.tight_layout()
    out = ROOT / "results" / "sensor_fusion.png"
    out.parent.mkdir(exist_ok=True)
    fig.savefig(out, dpi=120)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
