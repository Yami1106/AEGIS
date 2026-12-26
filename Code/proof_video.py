"""
Video proof against the state of the art: ours next to Neural-Fly and the re-tuned L1, INDI and PID-I, every one with the same
payload-aware arm damping (neural_fly.py), two panels per screen, on test flights (seeds 200-204, run once).

Equal time for both sides. In the statistics a flight that tilts past 100 deg or drifts 5 m from the path is counted as a crash and
ends there. In these clips that rule is switched OFF for both drones: each flies on to 20 s and stops only if it touches the floor.
When a drone passes the crash limit the clip says so and keeps flying it, so the viewer sees whether it would have come back.
At 20 s each panel shows how it ended: FINISHED (never past the limit, never on the floor), STILL AIRBORNE but lost (and how far from
the path), or ON THE FLOOR.

Clips (Videos/proof_*.mp4):
    proof_vs_neural_fly        test seed 204, zigzag, 0.4 kg, gusts to ~6 m/s: Neural-Fly + damping vs ours
    proof_vs_L1_damped         the same flight: L1 + damping (re-tuned) vs ours
    proof_vs_INDI_damped       the same flight: INDI + damping (re-tuned) vs ours
    proof_vs_PID_damped        the same flight: PID-I + damping (re-tuned) vs ours
    proof_vs_neural_fly_line   test seed 203, straight line, 0.4 kg: Neural-Fly + damping vs ours
    proof_tracking_neural_fly  test seed 200, zigzag, 0.4 kg: both finish; Neural-Fly far from the path, ours on it
Usage (from the repo root): python Code/proof_video.py [--only proof_vs_L1_damped ...]
"""

import argparse
import json
import sys
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import imageio  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

import neural_fly as N  # noqa: E402
import research_video as RV  # noqa: E402
from extra_reach import T_GRAB  # noqa: E402

ROUTE = {"nf_d": "nf", "l1_d": "l1", "indi_d": "indi", "pidi_d": "pidi"}
LABEL = {"nf_d": "Neural-Fly (2022) + same arm damping", "l1_d": "L1 adaptive + same arm damping (re-tuned)",
         "indi_d": "INDI + same arm damping (re-tuned)", "pidi_d": "High-integral PID + same arm damping (re-tuned)"}
OURS = "Ours: wind-aware + payload-aware arm damping"
AMBER = (255, 190, 70)
_orig = RV.AD.make_env
_S, _PHI = None, None


def make_env(variant, traj, load, seed, wind, settings):
    global _S, _PHI
    base = variant.split(",")[0]
    if base not in ROUTE:
        return _orig(variant, traj, load, seed, wind, settings)
    if _S is None:
        _S, _PHI = json.loads(N.SETTINGS.read_text()), N.Phi(N.MODEL)
    return N.make_env(ROUTE[base], traj, load, seed, wind, _S, _PHI)


RV.AD.make_env = make_env


class NoCutFlight(RV.Flight):
    """A flight with the crash rule off: it flies on to 20 s and stops only on touching the floor."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        e = self.env
        e.CRASH_TILT, e.CRASH_DIST = 1e9, 1e9
        self.floor_id = e.model.geom("floor").id
        self.limit_t, self.ground_t = None, None

    def advance_to(self, t):
        e = self.env
        RV.RS.F_ROTOR_MAX = self.fmax
        while e.data.time < t - 1e-9 and self.crash_t is None:
            if e.data.time >= RV.DURATION - 1e-9:
                return
            e.physics_step()
            if e.stats["crashed"]:                       # a numerical blow-up only
                self.crash_t = self.ground_t = e.data.time
                return
            r = e.log[-1]
            if self.limit_t is None and (r[-1] > 100.0 or np.linalg.norm(np.asarray(r[1:4]) - np.asarray(r[4:7])) > 5.0):
                self.limit_t = r[0]
            d = e.data
            if any(d.contact[i].geom1 == self.floor_id or d.contact[i].geom2 == self.floor_id for i in range(d.ncon)):
                self.crash_t = self.ground_t = d.time     # freezes the panel (Flight.render)
                return
            if e.stats["n"] % 10 == 0:
                self._record()

    def off_path(self):
        r = self.env.log[-1]
        return float(np.linalg.norm(np.asarray(r[1:4]) - np.asarray(r[4:7])))


def frame(fl, t, sp, caption, cam=(130, -22, 2.0, (0, 0, -0.1))):
    pw, ph = RV.WF // 2, 760
    img = Image.new("RGBA", (RV.WF, RV.HF), RV.BG + (255,))
    big = RV.font(44, True)
    for k, f in enumerate(fl):
        p = Image.fromarray(f.render(*cam)).convert("RGBA")
        if f.ground_t is not None:
            p = Image.blend(p, Image.new("RGBA", p.size, (40, 0, 0, 255)), 0.45)
        img.paste(p, (k * pw, 0))
        RV.label(img, k * pw + 16, 14, f.name, 24, (255, 120, 120) if f.name.startswith("Ours") else RV.WHITE)
        dr = ImageDraw.Draw(img)
        cx = k * pw + pw / 2
        if f.ground_t is not None:
            dr.text((cx, 112), f"ON THE FLOOR at {f.ground_t:.1f} s", font=big, fill=(255, 90, 90), anchor="mm")
            if f.limit_t is not None:
                dr.text((cx, 160), f"(past the crash limit at {f.limit_t:.1f} s)", font=RV.font(24), fill=AMBER, anchor="mm")
        elif t >= RV.DURATION - 0.05:
            if f.limit_t is None:
                dr.text((cx, 112), "FINISHED", font=big, fill=RV.GREEN, anchor="mm")
            else:
                dr.text((cx, 112), "20 s: STILL AIRBORNE, NOT RECOVERED", font=RV.font(36, True), fill=AMBER, anchor="mm")
                dr.text((cx, 160), f"{f.off_path():.1f} m from the path; past the crash limit at {f.limit_t:.1f} s", font=RV.font(24), fill=AMBER, anchor="mm")
        elif f.limit_t is not None:
            dr.text((cx, 112), f"PAST THE CRASH LIMIT at {f.limit_t:.1f} s", font=RV.font(36, True), fill=AMBER, anchor="mm")
            dr.text((cx, 160), "counted as a crash; still flying, given the same time as the other side", font=RV.font(22), fill=AMBER, anchor="mm")
        RV.chart(img, k * pw + 20, ph + 14, pw - 40, 140, [(f.hist["tilt"], (120, 200, 255), "")], f.t, "Tilt (deg)", "°", 180, limit=100,
                 limit_label="crash limit")
        RV.chart(img, k * pw + 20, ph + 164, pw - 40, 140, [(f.hist["rotor"], (255, 210, 60), "")], f.t,
                 f"Busiest rotor (% of its {f.fmax:g} N thrust limit)", " %", 105, limit=100, limit_label="limit", ymin=40)
    ImageDraw.Draw(img).line([(pw, 0), (pw, RV.HF)], fill=RV.BG, width=6)
    dr = ImageDraw.Draw(img)
    tw = dr.textlength(caption, font=RV.font(18))
    RV.label(img, int((RV.WF - tw) / 2) - 12, ph - 64, caption, 18, RV.GREY, False)
    RV.speed_tag(img, t, sp)
    return img


STD = "Test seed 204 (run once), zigzag, 0.4 kg parcel picked up at 5 s, gusts to ~6 m/s. Crash rule OFF for both: each flies to 20 s or the floor"
CLIPS = {
    "proof_vs_neural_fly": ("nf_d", "zigzag", 0.4, 204, f"1 of 4 - {STD}"),
    "proof_vs_L1_damped": ("l1_d", "zigzag", 0.4, 204, f"2 of 4 - {STD}"),
    "proof_vs_INDI_damped": ("indi_d", "zigzag", 0.4, 204, f"3 of 4 - {STD}"),
    "proof_vs_PID_damped": ("pidi_d", "zigzag", 0.4, 204, f"4 of 4 - {STD}"),
    "proof_vs_neural_fly_line": ("nf_d", "line", 0.4, 203, "Test seed 203 (run once), straight line, 0.4 kg, gusts to ~6 m/s. Crash rule OFF for both: each flies to 20 s or the floor"),
    "proof_tracking_neural_fly": ("nf_d", "zigzag", 0.4, 200, "Test seed 200, zigzag, 0.4 kg, gusts to ~6 m/s: both stay airborne; thin green line = the path"),
}


def event_time(m, traj, load, seed):
    """When the opponent first fails (old rule or floor), from the logged flights; None if it finishes."""
    R = {(r["method"], r["wind"], r["traj"], r["load"], r["seed"]): r for r in json.load(open(RV.PLOTS / "proof" / "results_v2.json"))}
    r = R[(m, 2.0, traj, load, seed)]
    return r["crash_t"] if r["crashed"] else None


def render(name):
    m, traj, load, seed, cap = CLIPS[name]
    ct = event_time(m, traj, load, seed)
    win = ([(3.0, 1.0), (T_GRAB - 0.3, 0.5), (6.5, 1.0), (ct - 1.8, 0.3), (ct + 1.0, 1.0)] if ct else
           [(3.0, 1.0), (T_GRAB - 0.3, 0.5), (6.5, 1.0)])
    vm = RV.visual_model()
    fl = [NoCutFlight(variant=m, traj=traj, load=load, seed=seed, wind=2.0, w=RV.WF // 2, h=760, vm=vm, name=LABEL[m]),
          NoCutFlight(variant="damp", traj=traj, load=load, seed=seed, wind=2.0, w=RV.WF // 2, h=760, vm=vm, name=OURS)]
    for f in fl:
        f.advance_to(3.0)
    raw = RV.SEG / f"{name}.mp4"
    RV.SEG.mkdir(parents=True, exist_ok=True)
    w = imageio.get_writer(raw, fps=RV.FPS, codec="libx264", quality=9, macro_block_size=8, pixelformat="yuv420p")
    img = None
    for t, sp in RV.schedule(win, 3.0, RV.DURATION):
        for f in fl:
            f.advance_to(t)
        img = frame(fl, t, sp, cap)
        w.append_data(np.asarray(img.convert("RGB")))
    for _ in range(int(3.0 * RV.FPS)):                    # hold the outcome
        w.append_data(np.asarray(img.convert("RGB")))
    w.close()
    out = {f.name: dict(limit_t=f.limit_t, ground_t=f.ground_t, off_path_m=round(f.off_path(), 2)) for f in fl}
    for f in fl:
        f.close()
    RV.compress(raw, RV.OUT / f"{name}.mp4")
    return name, out


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--only", nargs="*")
    names = a.parse_args().only or list(CLIPS)
    with Pool(len(names)) as p:
        for r in p.imap_unordered(render, names):
            print(*r, flush=True)
# Cups_Y1106
