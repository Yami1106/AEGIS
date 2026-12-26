"""AEGIS demonstration videos (development seeds only; no registered evaluation is touched or re-scored).

    <aerial-contact python> Code/aegis/render_videos.py        # writes Videos/aegis_*.mp4

Controllers are built exactly as in the registered code (`run_aegis.config`: AEGIS = canonical V4 with the 60 deg heading-reference
governor; canonical V4; L1 tuned = `specialised_dev.eval_specs()["L1 (tuned)"]`). Missions are chosen by fixed rules (lowest seed meeting
the stated outcome), never by eye:
  aegis_vs_v4_heading   heading-replication development missions (nominal, gusts x2; order 0.4/0.3/0.2 kg, line then zigzag, seeds
                        360-399 then 1100-1119): first where canonical V4 is not delivered and AEGIS is delivered (stored flights)
  aegis_vs_l1           benchmark development missions (seeds 350-354, gusts x2.5, 0.3 kg): first mission where tuned L1 is not
                        delivered (stored) and AEGIS is delivered (flown here)
  aegis_failure         same search order: first mission where AEGIS and canonical V4 are both not delivered
Each caption gives the outcome under the registered delivery rule (completed, within 1 m, payload acceleration <= 0.5 g for 50 ms),
computed from an identical `harness.fly` run. Panels use equal time (crash rule off), as in the earlier comparison videos.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "paper")); sys.path.insert(0, str(HERE.parent))
import harness as H  # noqa: E402
import envelope_dev as D  # noqa: E402
import score as S  # noqa: E402
import specialised_dev as SP  # noqa: E402
import run_aegis as RA  # noqa: E402
import video as PVID  # noqa: E402   (paper/video.py: Flight with per-flight module globals; patches make_env)

RV, PV = PVID.RV, PVID.PV
NAMES = {"aegis": "AEGIS (gradual heading recovery)", "v4": "Canonical V4 (strict heading reference)", "l1t": "L1 adaptive (tuned)"}
_prev = RV.AD.make_env


def spec(c, load):
    if c in ("aegis", "v4"):
        return RA.config(c, load)
    meth, p, base = SP.eval_specs()["L1 (tuned)"]
    return meth, p, dict(base, parcel_mass=float(load))


def make_env(variant, traj, load, seed, wind, settings):
    if not variant.startswith("X:"):
        return _prev(variant, traj, load, seed, wind, settings)
    meth, p, pert = spec(variant[2:], load)
    H._restore_globals()
    env = H.METHODS[meth](traj, load, seed, wind, p)
    H.apply_perturbation(env, pert, H.flight_seed(traj, load, seed))
    env._globals = {k: getattr(*k) for k in H._GLOBALS}
    return env


RV.AD.make_env = make_env


def scored(c, traj, load, seed, wind):
    meth, p, pert = spec(c, load)
    o = H.fly(meth, traj, load, seed, wind, p, pert)
    L = o["log"].astype(float)
    return bool(S.delivered(L, o["floor_t"], o["blew_up"], dist=1.0)), S.fail_time(L, o["floor_t"], o["blew_up"], dist=1.0)


def stored_delivered(f):
    return D.score_file(f)["d"]


def pick():
    """Fixed rule: nominal heading-replication missions (gusts x2), searched in the order 0.4 / 0.3 / 0.2 kg, line before zigzag,
    seeds 360-399 then 1100-1119; first mission where canonical V4 fails and AEGIS delivers (win) / where both fail (fail)."""
    hrep = H.OUT / "v4i_ac" / "hrep"
    win = fail = None
    for ld in (0.4, 0.3, 0.2):
        for tr in ("line", "zigzag"):
            for sd in list(range(360, 400)) + list(range(1100, 1120)):
                a, b = hrep / f"ours_v4_nominal_w2_{tr}_{ld}kg_seed{sd}.npz", hrep / f"ours_whgov_nominal_w2_{tr}_{ld}kg_seed{sd}.npz"
                if not (a.exists() and b.exists()):
                    continue
                dv, da = stored_delivered(a), stored_delivered(b)
                if win is None and not dv and da:
                    win = (tr, ld, sd)
                if fail is None and not dv and not da:
                    fail = (tr, ld, sd)
    l1 = None
    m, p, _ = SP.eval_specs()["L1 (tuned)"]
    if not (RV.OUT / "aegis_vs_l1.mp4").exists():
        for sd in SP.EVAL_SEEDS:
            for tr in ("line", "zigzag"):
                f = H.OUT / "special/eval" / f"{H.stem(m, tr, D.MKEY[0.3], sd, 2.5, SP._tag('L1 (tuned)') + '_m300')}.npz"
                if f.exists() and not stored_delivered(f) and scored("aegis", tr, 0.3, sd, 2.5)[0]:
                    l1 = (tr, sd)
                    break
            if l1:
                break
    return win, fail, l1


def render(name, left, right, traj, load, seed, wind, cap):
    win = [(3.0, 1.0), (H.T_GRAB - 0.3, 0.5), (6.5, 1.0)]
    vm = RV.visual_model()
    fl = [PVID.Flight(variant=f"X:{left}", traj=traj, load=load, seed=seed, wind=wind, w=RV.WF // 2, h=760, vm=vm, name=NAMES[left]),
          PVID.Flight(variant=f"X:{right}", traj=traj, load=load, seed=seed, wind=wind, w=RV.WF // 2, h=760, vm=vm, name=NAMES[right])]
    for f in fl:
        f.advance_to(3.0)
    import imageio
    raw = RV.SEG / f"{name}.mp4"
    RV.SEG.mkdir(parents=True, exist_ok=True)
    wr = imageio.get_writer(raw, fps=RV.FPS, codec="libx264", quality=9, macro_block_size=8, pixelformat="yuv420p")
    img = None
    for t, sp in RV.schedule(win, 3.0, RV.DURATION):
        for f in fl:
            f.advance_to(t)
        img = PV.frame(fl, t, sp, cap)
        wr.append_data(np.asarray(img.convert("RGB")))
    for _ in range(int(3.0 * RV.FPS)):
        wr.append_data(np.asarray(img.convert("RGB")))
    wr.close()
    for f in fl:
        f.close()
    RV.compress(raw, RV.OUT / f"{name}.mp4")
    return name


def job(a):
    return render(*a)


def outcome(c, traj, load, seed, wind):
    d, ft = scored(c, traj, load, seed, wind)
    return "delivered" if d else ("completed, payload threshold exceeded" if ft is None else f"failed at {ft:.1f} s")


if __name__ == "__main__":
    win, fail, l1 = pick()
    print("picked", win, fail, l1, flush=True)
    jobs = []
    if win is not None:
        tr, ld, sd = win
        cap = (f"Development seed {sd}: {tr}, {ld:g} kg parcel at 5 s, gusts x2 (2.8 m/s RMS). Registered rule: canonical V4 "
               f"{outcome('v4', tr, ld, sd, 2.0)}, AEGIS {outcome('aegis', tr, ld, sd, 2.0)}")
        jobs.append(("aegis_vs_v4_heading", "v4", "aegis", tr, ld, sd, 2.0, cap))
    if l1 is not None:
        tr, sd = l1
        cap = (f"Development seed {sd}: {tr}, 0.3 kg parcel at 5 s, gusts x2.5 (3.4 m/s RMS). Registered rule: tuned L1 "
               f"{outcome('l1t', tr, 0.3, sd, 2.5)}, AEGIS {outcome('aegis', tr, 0.3, sd, 2.5)}")
        jobs.append(("aegis_vs_l1", "l1t", "aegis", tr, 0.3, sd, 2.5, cap))
    if fail is not None:
        tr, ld, sd = fail
        cap = (f"Failure case, development seed {sd}: {tr}, {ld:g} kg, gusts x2. Registered rule: canonical V4 "
               f"{outcome('v4', tr, ld, sd, 2.0)}, AEGIS {outcome('aegis', tr, ld, sd, 2.0)}")
        jobs.append(("aegis_failure", "v4", "aegis", tr, ld, sd, 2.0, cap))
    for j in jobs:
        print(j[0], "|", j[-1], flush=True)
    from multiprocessing import Pool
    with Pool(len(jobs)) as p:
        for r in p.imap_unordered(job, jobs):
            print("rendered", r, flush=True)
# Cups_Y1106
