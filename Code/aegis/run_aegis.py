"""AEGIS demonstration entry point: fly one transport mission with AEGIS (default) or canonical V4.

    <aerial-contact python> Code/aegis/run_aegis.py --check                      # build both controllers, verify manifests; no flight
    <aerial-contact python> Code/aegis/run_aegis.py [--controller aegis|v4] [--traj line|zigzag] [--mass 0.3] [--gust 2.0] [--seed 350]

AEGIS is defined exactly as in the registered Addendum K9 (`Code/paper/addk_design.whgov_jobs`): canonical V4
(`specialised_dev.eval_specs()["V4"]`: method `ours` + `config.json` settings + `experiments.V4_PERT` + `prior03_w`) with the harness
`wind_heading` replaced by the replica hook `wind_heading_r` with the 60 deg heading-reference governor (`v4i_hooks`, `wh_gov`).
Nothing here changes a frozen definition: both configurations are taken from the registered code and checked against their manifests
(`v4i_manifest.verify`, `addk_design.verify_whgov`) before anything is built.

Seeds: the default 350 is a development seed. Reserved evaluation seeds (Addendum K 24000-24799, J 1600-1639 and 4000-4009) are refused:
they belong to registered evaluations. The flight result is scored with the registered rule (`score.delivered`, 1 m corridor, 0.5 g /
50 ms payload acceleration threshold) and nothing is written into the registered result folders.
"""
import argparse
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "paper"))
import addk_design as KD  # noqa: E402
import envelope_dev as D  # noqa: E402
import harness as H  # noqa: E402
import score as S  # noqa: E402
import specialised_dev as SP  # noqa: E402
import v4i_manifest as MF  # noqa: E402

RESERVED = [(24000, 24799), (1600, 1639), (4000, 4009)]


def config(controller, mass):
    meth, p, base = SP.eval_specs()["V4"]
    pert = dict(base, parcel_mass=float(mass))
    if controller == "aegis":
        pert.pop("wind_heading")
        pert["v4i"] = dict(KD.WH_GOV)
        KD.verify_whgov(("", meth, None, None, None, None, p, pert, ""))
    else:
        MF.verify(pert, meth, p, label="canonical V4")
    return meth, p, pert


def build_only(controller, traj, mass, seed, gust):
    meth, p, pert = config(controller, mass)
    H._restore_globals()
    env = H.METHODS[meth](traj, D.MKEY[min(D.MKEY, key=lambda m: abs(m - mass))], seed, gust, p)
    H.apply_perturbation(env, pert, H.flight_seed(traj, D.MKEY[min(D.MKEY, key=lambda m: abs(m - mass))], seed))
    return env, pert


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--controller", choices=["aegis", "v4"], default="aegis")
    ap.add_argument("--traj", choices=["line", "zigzag"], default="line")
    ap.add_argument("--mass", type=float, default=0.3, help="parcel mass, kg (registered envelope 0.2-0.4)")
    ap.add_argument("--gust", type=float, default=2.0, help="gust level (x1 = 1.38 m/s horizontal RMS)")
    ap.add_argument("--seed", type=int, default=350)
    ap.add_argument("--check", action="store_true", help="build both controllers and verify their manifests; no simulation step")
    a = ap.parse_args()
    if any(lo <= a.seed <= hi for lo, hi in RESERVED):
        sys.exit(f"seed {a.seed} is reserved for a registered evaluation; use a development seed (e.g. 350)")
    if a.check:
        for c in ("aegis", "v4"):
            env, pert = build_only(c, a.traj, a.mass, a.seed, a.gust)
            print(f"{c}: built {type(env).__name__}, manifest verified, heading = "
                  f"{'wind_heading_r governor ' + str(pert['v4i']['wind_heading_r']['governor_deg']) + ' deg' if c == 'aegis' else 'wind_heading (strict)'}")
        return
    meth, p, pert = config(a.controller, a.mass)
    load = D.MKEY[min(D.MKEY, key=lambda m: abs(m - a.mass))]
    t0 = time.time()
    out = H.fly(meth, a.traj, load, a.seed, a.gust, p, pert)
    L = out["log"].astype(float)
    fail = S.fail_time(L, out["floor_t"], out["blew_up"], dist=1.0)
    deliv = bool(S.delivered(L, out["floor_t"], out["blew_up"], dist=1.0))
    e = np.linalg.norm(L[:, 1:4] - L[:, 4:7], axis=1)
    print(f"{'AEGIS' if a.controller == 'aegis' else 'canonical V4'} | {a.traj}, {a.mass} kg, gust x{a.gust} ({1.38 * a.gust:.2f} m/s RMS), "
          f"seed {a.seed} | completed {fail is None} | delivered {deliv} | tracking RMSE {100 * np.sqrt(np.mean(e[L[:, 0] >= 2] ** 2)):.1f} cm "
          f"| peak payload acc {np.nanmax(L[:, 9]) / 9.81:.2f} g | {time.time() - t0:.0f} s wall")


if __name__ == "__main__":
    main()
# Cups_Y1106
