"""
Slow-motion video, armature branch: the two tuned published controllers against ours, side by side, on one test flight.

Panels: + L1 adaptive (tuned) | + INDI (tuned) | wind-aware flight + payload-aware arm damping (ours). Same robot (with servo armature),
sensors, wind and parcel in every panel; the parcel is picked up from a pedestal at 5 s (an ideal, instant grasp in the simulation).
Playback: real speed up to the grasp, 1/2 after it, 1/4 in the slow-motion window, then 1/2 again; always shown on screen.
The flight is chosen by a fixed rule, not for its outcome: the first test seed (200), zigzag, 0.4 kg, wind x2. Settings: Plots/armature_settings.json.

Usage (from the repo root):
    python Code/armature_damping_video.py
    python Code/armature_damping_video.py --load 0.5 --traj line --seed 201 --wind 2 --slow 10 14
Writes Videos/armature_damping_<traj>_<load>kg_wind<wind>_seed<seed>_slowmo.mp4
"""

import argparse
import sys
from pathlib import Path

import imageio.v2 as imageio
import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from calib_compare import DURATION, ROOT  # noqa: E402
from extra_reach import LOADS, T_GRAB, TRAJS  # noqa: E402
import json  # noqa: E402
from armature_damping import SETTINGS, ArmDampEnv, configure  # noqa: E402
from load_env import path_reference  # noqa: E402
from make_video import draw_parcel, handoff_poses  # noqa: E402

FPS, W, H, TOP, BOT = 25, 640, 480, 70, 100
PANELS = ("l1", "indi", "damp")
GUSTS = {1.0: "normal: gusts ~1 m/s, up to 3-4 m/s", 2.0: "strong: gusts up to 6-8 m/s"}
TITLES = {"l1": "+ L1 adaptive control (published, tuned)", "indi": "+ INDI (published, tuned)", "damp": "Wind-aware + arm damping (ours)"}


def font(size):
    try:
        return ImageFont.truetype("arial.ttf", size)
    except OSError:
        return ImageFont.load_default()


def flight_seed(traj, load, seed):
    return 10_000 * seed + 500 + 10 * TRAJS.index(traj) + LOADS.index(load)


class Panel:
    def __init__(self, mode, traj, load, seed, wind):
        settings = json.loads(SETTINGS.read_text())
        wmode, zeta = configure(mode, settings)
        pre = ArmDampEnv()
        pre.start(traj, wmode, load, seed, flight_seed(traj, load, seed), wind)
        pre.zeta = zeta
        self.sched, self.poses = [(0.0, 0.0), (T_GRAB, load)], handoff_poses(pre, [T_GRAB])
        self.env = ArmDampEnv()
        self.env.start(traj, wmode, load, seed, flight_seed(traj, load, seed), wind)
        self.env.zeta = zeta
        self.env.model.vis.global_.offheight, self.env.model.vis.global_.offwidth = H, 3 * W
        self.rend = mujoco.Renderer(self.env.model, H, W)
        self.rend.scene.flags[mujoco.mjtRndFlag.mjRND_SHADOW] = False
        self.cam = mujoco.MjvCamera()
        self.cam.distance, self.cam.azimuth, self.cam.elevation = 2.4, 90.0, -15.0
        self.path = np.array([path_reference(traj, t)[0] for t in np.arange(0.0, DURATION, 0.1)])
        self.mode, self.look, self.crash_t = mode, None, None

    def advance_to(self, t):
        e = self.env
        while e.data.time < t - 1e-9:
            if e.stats["crashed"] or e.data.time >= DURATION - 1e-9:
                if e.stats["crashed"] and self.crash_t is None:
                    self.crash_t = e.data.time
                return
            e.physics_step()
        if e.stats["crashed"] and self.crash_t is None:
            self.crash_t = e.data.time

    def frame(self):
        e, d = self.env, self.env.data
        c = e.true_com()
        self.look = c if self.look is None else 0.9 * self.look + 0.1 * c
        self.cam.lookat[:] = self.look
        self.rend.update_scene(d, self.cam)
        scn = self.rend.scene
        for p in self.path[::2]:
            if scn.ngeom < scn.maxgeom - 2:
                mujoco.mjv_initGeom(scn.geoms[scn.ngeom], mujoco.mjtGeom.mjGEOM_SPHERE, np.array([0.008, 0, 0]), p, np.eye(3).flatten(),
                                    np.array([0.1, 0.8, 0.2, 0.8], np.float32))
                scn.ngeom += 1
        if scn.ngeom < scn.maxgeom - 2:                                  # the wind: an arrow above the drone, 0.2 m per m/s
            w = np.r_[e.wind_x[:2], 0.0]
            n = np.linalg.norm(w)
            if n > 0.05:
                z = w / n
                x = np.cross([0, 0, 1.0], z) if abs(z[2]) < 0.9 else np.array([1.0, 0, 0])
                x /= np.linalg.norm(x)
                y = np.cross(z, x)
                mujoco.mjv_initGeom(scn.geoms[scn.ngeom], mujoco.mjtGeom.mjGEOM_ARROW, np.array([0.015, 0.015, 0.2 * n]),
                                    c + np.array([0, 0, 0.25]), np.column_stack([x, y, z]).flatten(), np.array([0.2, 0.5, 1.0, 0.9], np.float32))
                scn.ngeom += 1
        draw_parcel(scn, d, e.hand, self.sched, self.poses)
        return self.rend.render()

    def text(self):
        e, d = self.env, self.env.data
        tilt = e.log[-1][9] if e.log else 0.0
        lines = [f"wind {np.hypot(*e.wind_x[:2]):4.1f} m/s   tilt {tilt:4.0f} deg   tilt loop {e.WN_ATT:4.1f} rad/s",
                 f"load {e.m_true:.2f} kg   measured {e.m_hat:.3f} kg"]
        if self.crash_t is not None:
            lines.append(f"CRASHED at {self.crash_t:.1f} s")
        return lines


def schedule(slow):
    """Simulation times of the frames: real speed until 0.5 s before the grasp, 1/2 after, 1/4 inside the slow window."""
    ts, t = [], 0.0
    while t < DURATION - 1e-9:
        ts.append(t)
        speed = 1.0 if t < T_GRAB - 0.5 else (0.25 if slow[0] <= t < slow[1] else 0.5)
        t += speed / FPS
    return ts


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--load", type=float, choices=LOADS, default=0.4)
    p.add_argument("--traj", choices=TRAJS, default="zigzag")
    p.add_argument("--seed", type=int, default=200)
    p.add_argument("--wind", type=float, default=2.0)
    p.add_argument("--slow", type=float, nargs=2, default=(12.3, 16.6), help="slow-motion window (s, simulation time)")
    a = p.parse_args()
    panels = [Panel(m, a.traj, a.load, a.seed, a.wind) for m in PANELS]
    out = ROOT / "Videos" / f"armature_damping_{a.traj}_{a.load:g}kg_wind{a.wind:g}_seed{a.seed}_slowmo.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    writer = imageio.get_writer(out, fps=FPS, codec="libx264", quality=8, macro_block_size=16)
    for t in schedule(a.slow):
        for pn in panels:
            pn.advance_to(t)
        speed = 1.0 if t < T_GRAB - 0.5 else (0.25 if a.slow[0] <= t < a.slow[1] else 0.5)
        img = Image.new("RGB", (3 * W, TOP + H + BOT), (20, 24, 32))
        dr = ImageDraw.Draw(img)
        dr.text((14, 6), f"Wind x{a.wind:g} ({GUSTS.get(a.wind, 'random gusts')}): a {a.load:g} kg parcel picked up from a pedestal at {T_GRAB:g} s, {a.traj} path, "
                         f"test seed {a.seed} (chosen by a fixed rule)", fill=(255, 255, 255), font=font(20))
        dr.text((14, 38), "Ours: the momentum balance measures the wind (possible once the joints give the mass), and each arm joint is damped for "
                          "its inertia with the measured load, so the parcel cannot swing. Blue arrow: the wind.", fill=(255, 200, 140), font=font(14))
        sp = "real speed" if speed == 1.0 else f"SLOW MOTION 1/{int(round(1 / speed))}"
        dr.text((3 * W - 14, 8), f"t = {t:5.2f} s   {sp}", fill=(255, 120, 110) if speed < 0.5 else (255, 255, 255), font=font(20), anchor="ra")
        for k, pn in enumerate(panels):
            img.paste(Image.fromarray(pn.frame()), (k * W, TOP))
            dr.rectangle([k * W, TOP, k * W + W, TOP + 30], fill=(15, 18, 24))
            dr.text((k * W + 12, TOP + 5), TITLES[pn.mode], fill=(255, 255, 255) if pn.mode != "damp" else (255, 140, 130), font=font(18))
            for i, line in enumerate(pn.text()):
                dr.text((k * W + 14, TOP + H + 8 + 28 * i), line, fill=(255, 120, 110) if "CRASHED" in line else (230, 230, 230), font=font(16))
            if k:
                dr.line([(k * W, TOP), (k * W, TOP + H + BOT)], fill=(80, 86, 100), width=2)
        writer.append_data(np.asarray(img))
    writer.close()
    for pn in panels:
        pn.rend.close()
    print("video", out, {pn.mode: (f"crashed {pn.crash_t:.1f} s" if pn.crash_t else "finished") for pn in panels})


if __name__ == "__main__":
    main()
