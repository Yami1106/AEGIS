"""
Phase 0 of the V4 internal-improvement study: reproduce stored frozen-V4 development flights bit for bit (the V4-P study's V4 arm,
Capstone_local_files/paper/v4p/phase1, flown on a5c377d code + a logging-only hook), with and without this study's instrumentation
(which must not change the flight). Writes Plots/v4_internal/v4_repro.json. Holds one shared CPU token per flight.

    python Code/paper/v4i_repro.py
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compute_profile as CP  # noqa: E402
import v4i_common as C  # noqa: E402

CASES = [("nominal", "zigzag", 0.1, 310), ("combined", "line", 0.5, 312), ("torque_osc", "zigzag", 0.3, 313)]


def main():
    CP.limit_threads()
    res = []
    for cn, tr, l, sd in CASES:
        ref = np.load(C.path_of(C.V4P_EXP, "v4", cn, tr, l, sd))
        L0 = ref["log"]
        for instr in (False, True):
            with CP.token():
                out = C.fly_env(cn, tr, l, sd, v4i=dict(instr=True) if instr else None)
            L = out["log"]
            same = L.shape == L0.shape and bool(np.array_equal(L, L0, equal_nan=True))
            r = dict(cond=cn, traj=tr, load=l, seed=sd, instr=instr, shape=list(L.shape), ref_shape=list(L0.shape), identical=same,
                     max_abs_diff=float(np.nanmax(np.abs(L - L0))) if L.shape == L0.shape else None,
                     floor_t_same=bool(np.array_equal(out["floor_t"], ref["floor_t"], equal_nan=True)), wall_s=out["wall_s"])
            if instr:
                r["instr_rows"] = int(len(out["v4i_log"]))
                np.savez_compressed(C.H.OUT / "v4i" / f"repro_instr_{cn}_{tr}_{l:g}_{sd}.npz", **{k: v for k, v in out.items() if k != "wall_s"})
            print(r, flush=True)
            res.append(r)
    C.PLOTS.mkdir(parents=True, exist_ok=True)
    (C.PLOTS / "v4_repro.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    (C.H.OUT / "v4i").mkdir(parents=True, exist_ok=True)
    main()
# Cups_Y1106
