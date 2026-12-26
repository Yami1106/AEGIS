"""AEGIS demonstration videos with a full delivery: pick-up, transport, and placement on a destination pedestal.

    <aerial-contact python> Code/aegis/render_place_videos.py      # writes Videos/aegis_place_*.mp4

Same missions, controllers and fixed pick rules as Code/aegis/render_videos.py (development seeds only). The registered 20 s mission
is flown unchanged (bit-identical up to 20 s; checked by `--check`), and its outcome under the registered delivery rule is what the
badge reports. A placement phase is appended after 20 s for the demonstration only and is not part of any evaluation:
  20.0-21.6 s  the path reference brakes to a stop (cosine speed profile), then holds
  22.4-23.6 s  the reference descends 0.15 m over the destination
  24.0 s       ideal release: the parcel's mass leaves the hand (the same idealisation as the instant grasp at 5 s); the controller
               is not told, its weighing sees the change by itself
  24.8-26.0 s  the reference climbs back 0.15 m
A flight that failed the registered mission keeps its parcel (no release). Pedestals are drawn where the hand is at the grasp and at
the release, as in the earlier videos.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "paper")); sys.path.insert(0, str(HERE.parent))
import render_videos as RVA  # noqa: E402   (controller specs, fixed pick rules, registered scoring)
import harness as H  # noqa: E402
import make_video as MV  # noqa: E402
import real_sim as RS  # noqa: E402
import load_env as LE  # noqa: E402

PVID, RV, PV = RVA.PVID, RVA.RV, RVA.PV
T_END, T_BRAKE, T_D0, T_MOVE, T_REL, T_U0, DZ = 20.0, 1.6, 22.4, 1.2, 24.0, 24.8, 0.15
T_VIDEO = 26.6
NAMES = {"aegis": "AEGIS", "v4": "AEGIS without gradual turning", "l1t": "L1 adaptive (tuned)"}
GOOD, BAD, AMBER, PANEL = (46, 160, 90), (200, 50, 60), (235, 170, 60), (12, 15, 20)


def _cos(t, t0, T):
    u = float(np.clip((t - t0) / T, 0.0, 1.0))
    on = 0.0 < u < 1.0
    return 0.5 * (1 - np.cos(np.pi * u)), np.pi / (2 * T) * np.sin(np.pi * u) * on, (np.pi / T) ** 2 / 2 * np.cos(np.pi * u) * on


def extend(cur):
    """Path reference after the registered mission: brake to a stop, descend, hold, climb (unchanged before T_END)."""
    def ref(name, t):
        if t <= T_END:
            return cur(name, t)
        x0, v0, _ = cur(name, T_END)
        u = min(t - T_END, T_BRAKE) / T_BRAKE
        x = x0 + v0 * T_BRAKE * (u / 2 + np.sin(np.pi * u) / (2 * np.pi))
        v = v0 * 0.5 * (1 + np.cos(np.pi * u))
        a = -v0 * np.pi / (2 * T_BRAKE) * np.sin(np.pi * u) if u < 1 else np.zeros(3)
        x, v, a = np.array(x, float), np.array(v, float), np.array(a, float)
        s1, v1, a1 = _cos(t, T_D0, T_MOVE)
        s2, v2, a2 = _cos(t, T_U0, T_MOVE)
        x[2] += DZ * (s2 - s1); v[2] += DZ * (v2 - v1); a[2] += DZ * (a2 - a1)
        return x, v, a
    return ref


RELEASE = {}                                                    # (controller, traj, load, seed, wind) -> release the parcel?


_prev = RV.AD.make_env


def make_env(variant, traj, load, seed, wind, settings):
    if not variant.startswith("X:"):
        return _prev(variant, traj, load, seed, wind, settings)
    c = variant[2:]
    meth, p, pert = RVA.spec(c, load)
    H._restore_globals()
    env = H.METHODS[meth](traj, load, seed, wind, p)
    H.apply_perturbation(env, pert, H.flight_seed(traj, load, seed))
    RS.path_reference = LE.path_reference = extend(RS.path_reference)
    if RELEASE.get((c, traj, load, seed, wind), False):
        env.schedule = sorted(env.schedule + [(T_REL, 0.0)])
    env._globals = {k: getattr(*k) for k in H._GLOBALS}
    return env


RV.AD.make_env = make_env
RV.DURATION = MV.DURATION = T_VIDEO                             # the drawn flights run on past the registered 20 s


def registered(c, traj, load, seed, wind):
    """Outcome of the unchanged registered mission (20 s, harness.fly): delivered?, failure time, first threshold exceedance."""
    meth, p, pert = RVA.spec(c, load)
    o = H.fly(meth, traj, load, seed, wind, p, pert)
    L = o["log"].astype(float)
    d = bool(RVA.S.delivered(L, o["floor_t"], o["blew_up"], dist=1.0))
    ft = RVA.S.fail_time(L, o["floor_t"], o["blew_up"], dist=1.0)
    over = np.nan_to_num(L[:, 9], nan=0.0) > 0.5 * 9.81
    run, t_ex = 0, None
    for i, b in enumerate(over):
        run = run + 1 if b else 0
        if run >= 5:
            t_ex = float(L[i - 4, 0]); break
    why = None
    if ft is not None:                                   # which registered failure rule fired first
        i = int(np.argmin(np.abs(L[:, 0] - ft)))
        if np.isfinite(o["floor_t"]) and o["floor_t"] <= ft + 1e-6:
            why = "touched the ground"
        elif L[i, 7] > 100.0:
            why = "tilted past 100°"
        else:
            why = "left the 1 m route corridor"
    return dict(d=d, ft=ft, tex=t_ex, why=why)


class PlaceFlight(PVID.Flight):
    def __init__(self, *a, outcome=None, **kw):
        super().__init__(*a, **kw)
        self.outcome = outcome
        self.hist["pacc"], self._g = [], []
        self.released = RELEASE.get((self.variant[2:], self.traj, self.load, self.seed, self.wind), False)
        if RELEASE.get((self.variant[2:], self.traj, self.load, self.seed, self.wind), False):
            pre = make_env(self.variant, self.traj, self.load, self.seed, self.wind, None)
            self.sched = [(0.0, 0.0), (H.T_GRAB, self.load), (T_REL, 0.0)]
            self.poses = MV.handoff_poses(pre, [H.T_GRAB, T_REL])
            self.env = make_env(self.variant, self.traj, self.load, self.seed, self.wind, None)
            e = self.env
            e.CRASH_TILT, e.CRASH_DIST = 1e9, 1e9

    def advance_to(self, t):
        for (mod, name), v in self.env._globals.items():
            setattr(mod, name, v)
        e = self.env
        RV.RS.F_ROTOR_MAX = self.fmax
        while e.data.time < t - 1e-9 and self.crash_t is None:
            if e.data.time >= T_VIDEO - 1e-9:
                return
            e.physics_step()
            if e.stats["crashed"]:
                self.crash_t = self.ground_t = e.data.time
                return
            d = e.data
            if any(d.contact[i].geom1 == self.floor_id or d.contact[i].geom2 == self.floor_id for i in range(d.ncon)):
                self.crash_t = self.ground_t = d.time
                return
            if e.stats["n"] % 5 == 0:                     # 100 Hz, as the registered log: 50 ms sustained = min of 5 samples
                g = getattr(e, "grip", None)
                held = d.time < T_REL or not self.released
                self._g.append(float(g[-1]) / 9.81 if g and d.time > H.T_GRAB and held else 0.0)
                self._g = self._g[-5:]
            if e.stats["n"] % 10 == 0:
                self._record()
                self.hist["pacc"].append((d.time, min(self._g) if len(self._g) == 5 else 0.0))


def pill(img, cx, y, text, fill, size=30, anchor="m"):
    dr = ImageDraw.Draw(img)
    f = RV.font(size, True)
    tw = dr.textlength(text, font=f)
    x0 = cx - tw / 2 - 22 if anchor == "m" else cx
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(ov).rounded_rectangle([x0, y, x0 + tw + 44, y + size + 26], radius=(size + 26) // 2, fill=fill + (235,))
    img.alpha_composite(ov)
    ImageDraw.Draw(img).text((x0 + 22, y + 11), text, font=f, fill=(255, 255, 255))


def phase(t):
    return "Pick-up" if t < 6.0 else ("Transport" if t < T_END else "Placement")


def frame(fl, t, sp, cam=(130, -22, 2.0, (0, 0, -0.1))):
    pw, ph = RV.WF // 2, 760
    img = Image.new("RGBA", (RV.WF, RV.HF), RV.BG + (255,))
    for k, f in enumerate(fl):
        p = Image.fromarray(f.render(*cam)).convert("RGBA")
        if f.ground_t is not None:
            p = Image.blend(p, Image.new("RGBA", p.size, (30, 0, 0, 255)), 0.35)
        img.paste(p, (k * pw, 0))
        RV.label(img, k * pw + 20, 18, f.name, 28, RV.WHITE)
        o, cx = f.outcome, k * pw + pw / 2
        if o["tex"] is not None and t >= o["tex"] and o["ft"] is None:
            RV.label(img, k * pw + 20, 74, f"Parcel limit exceeded at {o['tex']:.1f} s", 20, AMBER, True)
        if o["ft"] is not None and t >= o["ft"]:
            pill(img, cx, ph - 140, f"Not delivered: {o['why']} at {o['ft']:.1f} s", BAD, size=26)
        elif t >= T_REL + 0.4:
            if o["d"]:
                pill(img, cx, ph - 140, "Delivered: placed with the parcel protected", GOOD)
            else:
                pill(img, cx, ph - 140, "Placed, but not delivered: parcel limit exceeded", BAD, size=26)
        RV.chart(img, k * pw + 20, ph + 14, pw - 40, 140, [(f.hist["pacc"], (255, 170, 90), "")], f.t,
                 "Parcel acceleration, sustained 50 ms (g)", " g", 1.2, limit=0.5, limit_label="delivery limit 0.5 g")
        RV.chart(img, k * pw + 20, ph + 164, pw - 40, 140, [(f.hist["rotor"], (255, 210, 60), "")], f.t,
                 f"Busiest rotor (% of its {f.fmax:g} N thrust limit)", " %", 105, limit=100, limit_label="limit", ymin=40)
    dr = ImageDraw.Draw(img)
    dr.line([(pw, 0), (pw, RV.HF)], fill=RV.BG, width=6)
    RV.label(img, int(RV.WF / 2 - dr.textlength(phase(t), font=RV.font(24, True)) / 2) - 12, ph - 62, phase(t), 24, RV.WHITE)
    RV.speed_tag(img, t, sp)
    return img


def render(name, left, right, traj, load, seed, wind):
    import imageio
    outs = {c: registered(c, traj, load, seed, wind) for c in (left, right)}
    for c in (left, right):
        RELEASE[(c, traj, load, seed, wind)] = outs[c]["ft"] is None
    vm = RV.visual_model()
    fl = [PlaceFlight(variant=f"X:{c}", traj=traj, load=load, seed=seed, wind=wind, w=RV.WF // 2, h=760, vm=vm, name=NAMES[c],
                      outcome=outs[c]) for c in (left, right)]
    win = [(3.0, 1.0), (H.T_GRAB - 0.3, 0.5), (6.5, 1.0), (T_D0 - 0.2, 0.5), (T_REL + 0.8, 1.0)]
    for f in fl:
        f.advance_to(3.0)
    raw = RV.SEG / f"{name}.mp4"
    RV.SEG.mkdir(parents=True, exist_ok=True)
    wr = imageio.get_writer(raw, fps=RV.FPS, codec="libx264", quality=9, macro_block_size=8, pixelformat="yuv420p")
    img = None
    for t, sp in RV.schedule(win, 3.0, T_VIDEO):
        for f in fl:
            f.advance_to(t)
        img = frame(fl, t, sp)
        wr.append_data(np.asarray(img.convert("RGB")))
    for _ in range(int(2.5 * RV.FPS)):
        wr.append_data(np.asarray(img.convert("RGB")))
    wr.close()
    for f in fl:
        f.close()
    RV.compress(raw, RV.OUT / f"{name}.mp4")
    return name, {c: outs[c] for c in outs}


def job(a):
    return render(*a)


JOBS = [("aegis_place_vs_v4", "v4", "aegis", "line", 0.4, 1100, 2.0),          # render_videos pick rules (stored outcomes)
        ("aegis_place_vs_l1", "l1t", "aegis", "zigzag", 0.3, 351, 2.5),
        ("aegis_place_failure", "v4", "aegis", "zigzag", 0.4, 363, 2.0)]


def check():
    """The appended placement leaves the registered 20 s flight bit-identical."""
    for c, tr, ld, sd, w in (("aegis", "zigzag", 0.3, 351, 2.5), ("aegis", "line", 0.4, 1100, 2.0)):
        RELEASE[(c, tr, ld, sd, w)] = True
        a = make_env(f"X:{c}", tr, ld, sd, w, None)
        hand = []
        while a.data.time < T_END - 1e-9:
            a.physics_step()
        hand.append(a.data.xipos[a.hand].copy())
        meth, p, pert = RVA.spec(c, ld)
        H._restore_globals()
        b = H.METHODS[meth](tr, ld, sd, w, p)
        H.apply_perturbation(b, pert, H.flight_seed(tr, ld, sd))
        while b.data.time < T_END - 1e-9:
            b.physics_step()
        print(c, tr, ld, sd, "bit-identical at 20 s:", bool(np.array_equal(hand[0], b.data.xipos[b.hand])), flush=True)


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
        sys.exit()
    jobs = [j for j in JOBS if len(sys.argv) < 2 or j[0] in sys.argv[1:]]
    from multiprocessing import Pool
    with Pool(len(jobs)) as pool:
        for r in pool.imap_unordered(job, jobs):
            print("rendered", r, flush=True)
# Cups_Y1106
