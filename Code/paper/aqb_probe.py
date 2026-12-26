"""
Diagnostic probe on AdaptiveQuadBench DEVELOPMENT seed 7 (never the evaluation seeds 42 / 2026): flies a few trials per cell with the
benchmark's own components and splits each controller's tracking error in time and by cause.

    <aqb venv python> Code/paper/aqb_probe.py [n_trials]   -> Plots/benchmark/aqb_probe_dev.md

Per trial: RMSE over 0-1 s (start-up transient from rest), over 1-5 s, the mean error vector over 3-5 s (steady bias) and its share of
the 3-5 s RMSE, tilt (deg) and body-rate RMS, motor saturation share. Flown under the shared CPU budget (one token per trial batch).
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import aqb_eval as E  # noqa: E402  (sets the benchmark path)
import aqb_original as AO  # noqa: E402
import compute_profile as CP  # noqa: E402

CELLS = [("no", "hover"), ("no", "random"), ("no", "circle"), ("uncertainty", "random"), ("uncertainty", "hover"), ("torque", "hover"),
         ("rotoreff", "hover"), ("payload", "hover"), ("payload", "random"), ("wind", "hover")]
CTRLS = ("ours_v4", "indi-a", "l1geo", "geo", "ours_v5k10")


def fly(vehicle, controller, wind, traj, fx, tx, tog, seed):
    from rotorpy.environments import Environment
    np.random.seed(seed)
    controller.update_trajectory(traj)
    sim = Environment(vehicle=vehicle, controller=controller, wind_profile=wind, trajectory=traj, sim_rate=100, ext_force=fx, ext_torque=tx,
                      disturbance_toggle_times=tog)
    sim.vehicle.initial_state = {"x": np.zeros(3), "v": np.zeros(3), "q": np.array([0, 0, 0, 1]), "w": np.zeros(3), "wind": np.zeros(3),
                                 "rotor_speeds": np.zeros(4)}
    r = sim.run(t_final=5, use_mocap=False, terminate=False, plot=False, plot_mocap=False, plot_estimator=False, plot_imu=False,
                animate_bool=False, animate_wind=False, verbose=False)
    t = np.asarray(r["time"]); e = r["state"]["x"] - r["flat"]["x"]
    w = np.asarray(r["control"]["cmd_motor_speeds"], float)
    from scipy.spatial.transform import Rotation
    tilt = np.degrees(np.arccos(np.clip(Rotation.from_quat(r["state"]["q"]).as_matrix()[:, 2, 2], -1, 1)))
    a, b, c = t < 1.0, t >= 1.0, t >= 3.0
    n = lambda m: float(np.sqrt(np.mean(np.sum(e[m] ** 2, 1))))
    bias = e[c].mean(0)
    return dict(rmse=n(np.ones_like(t, bool)), r01=n(a), r15=n(b), r35=n(c), bias=float(np.linalg.norm(bias)), bias_z=float(bias[2]),
                bias_share=float(np.linalg.norm(bias) ** 2 / max(n(c) ** 2, 1e-12)), tilt=float(np.median(tilt)),
                wrms=float(np.sqrt(np.mean(np.sum(np.asarray(r["state"]["w"]) ** 2, 1)))),
                sat=float(np.mean(np.any((w >= vehicle.rotor_speed_max) | (w <= vehicle.rotor_speed_min), 1))))


def main(n=10):
    out = {}
    for e, t in CELLS:
        comp = E.components(e, t, n, 7)
        for c in CTRLS:
            rows = []
            with CP.token():
                for i in range(n):
                    ctl = AO.switch_controller(c, comp["controller_params"][i % len(comp["controller_params"])])
                    pk = lambda k: None if comp.get(k) is None else comp[k][i % len(comp[k])]
                    rows.append(fly(comp["vehicles"][i % len(comp["vehicles"])], ctl, pk("wind_profiles"), comp["trajectories"][i % len(comp["trajectories"])],
                                    pk("ext_force"), pk("ext_torque"), pk("disturbance_toggle_times"), i))
            out[f"{e}-{t}-{c}"] = rows
            print(e, t, c, {k: round(float(np.median([r[k] for r in rows])), 4) for k in rows[0]}, flush=True)
    md = ["# AdaptiveQuadBench diagnostic probe (development seed 7, %d trials per cell; medians)" % n, "",
          "RMSE split: 0-1 s (start from rest) and 1-5 s. Bias = |mean error| over 3-5 s; bias share = bias^2 / RMSE(3-5 s)^2 "
          "(1 = all steady offset, 0 = all oscillation/tracking lag). Tilt in deg, body-rate RMS in rad/s, saturation = share of steps.", "",
          "| Cell | Controller | RMSE (m) | 0-1 s | 1-5 s | 3-5 s | Bias 3-5 s (m) | Bias z (m) | Bias share | Tilt | Body rate | Sat. |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, rows in out.items():
        e, t, c = k.split("-", 2)
        m = {q: float(np.median([r[q] for r in rows])) for q in rows[0]}
        md.append(f"| {e} - {t} | {c} | {m['rmse']:.3f} | {m['r01']:.3f} | {m['r15']:.3f} | {m['r35']:.3f} | {m['bias']:.3f} | {m['bias_z']:+.3f} | "
                  f"{m['bias_share']:.2f} | {m['tilt']:.1f} | {m['wrms']:.2f} | {100 * m['sat']:.1f} |")
    (E.PLOTS / "aqb_probe_dev.md").write_text("\n".join(md) + "\n<!-- Cups_Y1106 -->\n", encoding="utf-8")
    (E.OUT / "probe_s7.json").write_text(json.dumps(out))


if __name__ == "__main__":
    CP.limit_threads(); CP.below_normal()
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 10)
# Cups_Y1106
