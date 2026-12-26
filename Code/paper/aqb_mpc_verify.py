"""
Equivalence check for running MPC / L1-MPC from independent benchmark copies (one per WSL worker, own acados build folders): re-flies
the first trials of stored seed-42 cells and compares every recorded metric with the stored results. Run in WSL with AQB_ROOT set to a
copy:  AQB_ROOT=~/aqb_wsl/w0/AdaptiveQuadBench python Code/paper/aqb_mpc_verify.py mpc no random 3
"""
import json
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aqb_eval as E  # noqa: E402
import aqb_original as AO  # noqa: E402

if __name__ == "__main__":
    ctrl, exp, traj, n = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
    comp = E.components(exp, traj, E.N_TRIALS, 42)
    ref = json.loads((E.OUT / "cells_s42" / f"{ctrl}_{exp}_{traj}.json").read_text())
    pick = lambda key, i: None if comp.get(key) is None else comp[key][i % len(comp[key])]
    same = 0
    for i in range(n):
        c = AO.switch_controller(ctrl, comp["controller_params"][i % len(comp["controller_params"])])
        r = E.fly_trial(comp["vehicles"][i % len(comp["vehicles"])], c, pick("wind_profiles", i), comp["trajectories"][i % len(comp["trajectories"])],
                        pick("ext_force", i), pick("ext_torque", i), pick("disturbance_toggle_times", i), i)
        keys = ("rmse", "heading", "maxdev", "sat", "ok_code", "ok_paper", "ok_1m")
        eq = all((r[k] == ref[i][k]) or (isinstance(r[k], float) and np.isclose(r[k], ref[i][k], rtol=0, atol=0)) for k in keys)
        same += eq
        print(f"{ctrl} {exp}-{traj} trial {i}: rmse {r['rmse']:.6f} vs stored {ref[i]['rmse']:.6f}; maxdev {r['maxdev']:.6f} vs {ref[i]['maxdev']:.6f}; "
              f"ok_1m {r['ok_1m']} vs {ref[i]['ok_1m']}; identical {eq}", flush=True)
    print(f"RESULT {ctrl} {exp}-{traj}: {same} of {n} trials identical (root {os.environ.get('AQB_ROOT')})", flush=True)
# Cups_Y1106
