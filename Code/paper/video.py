"""
Video evidence for the validation study: ours next to the strongest baseline (NMPC + DOB, from the equal-budget tuning) with the
frozen settings, on the NEW test seeds (500-519), equal time for both (crash rule off, each flies to 20 s or the floor; see
proof_video.py). The flights are picked by rule from the test results, not by eye:

  paper_vs_nmpc_crash      the first heavy, wind x2 test flight (seed order) where ours finishes and NMPC + DOB fails
  paper_vs_nmpc_tracking   the heavy, wind x2 test flight both finish with the largest tracking gap (either sign)

    python Code/paper/video.py
"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import harness as H  # noqa: E402
import score as S  # noqa: E402
import proof_video as PV  # noqa: E402   (patches research_video's make_env; NoCutFlight, frame)

RV = PV.RV
CFG = H.load_config()
LABEL = {"ours": "Ours: wind-aware + payload-aware arm damping", "nmpc": "NMPC + disturbance observer (tuned, same arm damping)"}
_prev = RV.AD.make_env


def make_env(variant, traj, load, seed, wind, settings):
    if not variant.startswith("H:"):
        return _prev(variant, traj, load, seed, wind, settings)
    m = variant[2:]
    H._restore_globals()
    env = H.METHODS[m](traj, load, seed, wind, H.method_params(m, CFG))
    env._globals = {k: getattr(*k) for k in H._GLOBALS}           # this flight's module settings, re-applied before each of its steps
    return env


RV.AD.make_env = make_env


class Flight(PV.NoCutFlight):
    def advance_to(self, t):
        for (mod, name), v in self.env._globals.items():
            setattr(mod, name, v)
        super().advance_to(t)


def pick():
    keys = [(tr, l, s, 2.0) for s in range(500, 520) for tr in CFG["trajs"] for l in CFG["heavy"]]
    crash, track = None, []
    for k in keys:
        o, n = S.load("test_new", "ours", *k), S.load("test_new", "nmpc", *k)
        fo, fn = S.fail_time(*o) is None, S.fail_time(*n) is None
        if fo and not fn and crash is None:
            crash = (k, S.fail_time(*n))
        if fo and fn:
            track.append((abs(S.tracking(n[0]) - S.tracking(o[0])), k, S.tracking(o[0]), S.tracking(n[0])))
    return crash, max(track)


def render(name, k, ct, cap):
    tr, l, s, w = k
    win = ([(3.0, 1.0), (H.T_GRAB - 0.3, 0.5), (6.5, 1.0), (ct - 1.8, 0.3), (ct + 1.0, 1.0)] if ct else [(3.0, 1.0), (H.T_GRAB - 0.3, 0.5), (6.5, 1.0)])
    vm = RV.visual_model()
    fl = [Flight(variant="H:nmpc", traj=tr, load=l, seed=s, wind=w, w=RV.WF // 2, h=760, vm=vm, name=LABEL["nmpc"]),
          Flight(variant="H:ours", traj=tr, load=l, seed=s, wind=w, w=RV.WF // 2, h=760, vm=vm, name=LABEL["ours"])]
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
    out = {f.name: dict(limit_t=f.limit_t, ground_t=f.ground_t, off_path_m=round(f.off_path(), 2)) for f in fl}
    for f in fl:
        f.close()
    RV.compress(raw, RV.OUT / f"{name}.mp4")
    return out


def job(a):
    return a[0], render(*a)


if __name__ == "__main__":
    (kc, tc), (gap, kt, to, tn) = pick()
    jobs = [("paper_vs_nmpc_crash", kc, tc, f"New test seed {kc[2]} (frozen settings, run once): {kc[0]}, {kc[1]:g} kg, gusts to ~6 m/s. "
             "Crash rule OFF for both: each flies to 20 s or the floor"),
            ("paper_vs_nmpc_tracking", kt, None, f"New test seed {kt[2]}: {kt[0]}, {kt[1]:g} kg, gusts to ~6 m/s. Both finish: "
             f"NMPC + DOB {tn:.0f} cm RMS from the path, ours {to:.0f} cm")]
    from multiprocessing import Pool
    with Pool(2) as p:
        for r in p.imap_unordered(job, jobs):
            print(*r, flush=True)
# Cups_Y1106
