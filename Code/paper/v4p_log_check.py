"""J-A1 item I7 check (two DEVELOPMENT flights, seed 350; no reserved seed): the energy-logging hook `v4p_log` is observational only.

    <aerial-contact python> Code/paper/v4p_log_check.py

The two stored canonical-V4 flights of the specialised benchmark (seed 350: line x2 0.3 kg; zigzag x3 0.4 kg) were flown WITH
`v4p_log`. They are re-flown here WITHOUT it. Identical state logs, failure time, blow-up flag, rotor-force maximum and handling record
mean the hook changes neither the controller, nor the simulated physics, nor the random-number consumption, nor the simulation timing
(every 500 Hz step and its time stamp are in the log). Writes Plots/benchmark/addendum_J_I7_logging_check.json.
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compute_profile as CP  # noqa: E402
import envelope_dev as D  # noqa: E402
import harness as H  # noqa: E402
import specialised_dev as SP  # noqa: E402


def main():
    CP.limit_threads()
    m4, p4, base = SP.eval_specs()["V4"]
    res = []
    with CP.token():
        for tr, w, ms in (("line", 2.0, 0.3), ("zigzag", 3.0, 0.4)):
            f = H.OUT / "special/eval" / f"{H.stem(m4, tr, D.MKEY[ms], 350, w, f'{SP._tag("V4")}_m{int(round(ms * 1000))}')}.npz"
            with np.load(f, allow_pickle=False) as z:
                ref = {k: z[k] for k in ("log", "floor_t", "blew_up", "fmax", "handling")}
                stored_pert = json.loads(str(z["pert"]))
            assert stored_pert.get("v4p_log") is True
            pert = dict(base, parcel_mass=ms)
            pert.pop("v4p_log", None)
            r = H.fly(m4, tr, D.MKEY[ms], 350, w, p4, pert)
            def eq(a, b):
                a, b = np.asarray(a), np.asarray(b)
                if a.dtype.kind in "USO" or b.dtype.kind in "USO":
                    return str(a) == str(b)                  # JSON records (handling), compared as text
                return bool(np.array_equal(a.astype(float), b.astype(float), equal_nan=True))
            same = {k: eq(r[k], ref[k]) for k in ref if k in r}
            res.append(dict(flight=f.name, stored_with_v4p_log=True, reflown_without=True, identical=same, all_identical=all(same.values()),
                            energy_only_in_logged_run="energy" not in r))
    out = H.ROOT / "Plots" / "benchmark" / "addendum_J_I7_logging_check.json"
    out.write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))
    sys.exit(0 if all(x["all_identical"] for x in res) else "logging hook changed a flight")


if __name__ == "__main__":
    main()
# Cups_Y1106
