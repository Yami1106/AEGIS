"""
Research video for the armature branch: what is implemented, and why it does better, shown on real simulated flights.

The physics is exactly the flights in Plots/ (same code, seeds, settings: Plots/armature_settings.json). Only the drawing differs: a copy
of the robot model with a lab-style scene (soft shadows, light floor with a 0.5 m grid), and, drawn on top, things the simulation knows:
    rotor discs     colour = that rotor's thrust: blue (low) -> yellow -> red at its 10 N limit (the drone has no thrust left)
    wind streaks    particles carried by the simulated wind (its speed and direction, near the drone)
    parcel trail    where the gripper was in the last 1.5 s (the parcel's swing)
    green dots      the path the drone is asked to fly
The parcel is picked up from a pedestal at 5 s (an ideal, instant grasp in the simulation; the box only shows where that happens).

Segments, in the order of the full video (never more than two flight panels on screen; the key ones also written as clips, CLIPS):
    01 title, 02 the problem, 03 ours on one flight (chase camera, the weighing and the wind on screen), 04 how it works,
    05a/05b/05c tuned L1 / INDI / high-integral PID vs ours (one baseline per clip, same flight),
    06 why the arm damping matters (close side camera), 06b why the servo's armature matters (the same damping without armature),
    07m tuned L1 with 40 % stronger motors (14 N) vs ours on 10 N, 07g 0.3 kg in gusts to ~7.5 m/s (wind x2.5), L1 vs ours,
    07 an honest failure (the drone runs out of thrust), 08 results (the plots in Plots/), 09 summary.
Flights: 03, 05a-c, 06b and 07m use the first test flight (seed 200, zigzag, 0.4 kg; wind x2, x1 for 06b), a fixed rule. The others were
chosen to illustrate (named on screen): 06 = the first test flight in seed order with 0.5 kg on the zigzag where wind-aware flight without
damping crashes and ours does not (seed 202); 07g = the first 0.3 kg test flight at wind x2.5 where L1 and ours differ (seed 201, zigzag);
07 = a flight where ours and the upper bound both crash (line, 0.5 kg, seed 203).

Usage (from the repo root):
    python Code/research_video.py            # all segments + Videos/research_video_full.mp4
    python Code/research_video.py --only 5   # one segment
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

import imageio.v2 as imageio
import imageio_ffmpeg
import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import armature_damping as AD  # noqa: E402
import real_sim as RS  # noqa: E402
from am_env import MODEL_PATH  # noqa: E402
from calib_compare import DURATION, PLOTS, ROOT  # noqa: E402
from extra_reach import T_GRAB  # noqa: E402
from load_env import path_reference  # noqa: E402
from make_video import draw_parcel, handoff_poses  # noqa: E402

FPS, WF, HF = 30, 1920, 1080
OUT = ROOT / "Videos"
SEG = ROOT.parent / "Capstone_local_files" / "research_segments"     # full-quality segments, outside the repository
BG = (14, 17, 23)
RED, WHITE, GREY, ORANGE, BLUE, GREEN = (226, 60, 70), (240, 242, 245), (150, 156, 168), (255, 170, 90), (110, 170, 255), (120, 210, 140)
NAMES = {"l1": "L1 adaptive (published, tuned)", "indi": "INDI (published, tuned)", "pidi": "High-integral PID (tuned)",
         "wind": "Wind-aware flight, arm NOT damped", "damp": "Ours: wind-aware + payload-aware arm damping",
         "oracle": "Upper bound: told the true wind and mass"}
SETTINGS = json.loads(AD.SETTINGS.read_text())


def font(size, bold=False):
    for f in (("segoeuib.ttf" if bold else "segoeui.ttf"), ("arialbd.ttf" if bold else "arial.ttf")):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


# ------------------------------------------------------------------ the drawing model: same robot, lab-style scene
def visual_model():
    x = Path(MODEL_PATH).read_text(encoding="utf-8")
    x = x.replace('<compiler angle="radian"/>', '<compiler angle="radian"/>\n  <visual>\n'
                  f'    <global offwidth="{WF}" offheight="{HF}" fovy="40"/>\n'
                  '    <quality shadowsize="8192" offsamples="8"/>\n'
                  '    <map znear="0.01" zfar="60" shadowclip="2.5" haze="0.25"/>\n'
                  '    <headlight ambient="0.22 0.22 0.24" diffuse="0.22 0.22 0.22" specular="0.05 0.05 0.05"/>\n'
                  '    <rgba haze="0.88 0.9 0.93 1"/>\n  </visual>')
    x = x.replace('<texture name="sky" type="skybox" builtin="gradient" rgb1="0.3 0.5 0.7" rgb2="0 0 0" width="256" height="256"/>',
                  '<texture name="sky" type="skybox" builtin="gradient" rgb1="0.93 0.95 0.98" rgb2="0.62 0.68 0.76" width="512" height="512"/>')
    x = x.replace('<texture name="floortex" type="2d" builtin="checker" width="512" height="512" rgb1="0.7 0.7 0.75" rgb2="0.35 0.35 0.4"/>',
                  '<texture name="floortex" type="2d" builtin="checker" width="512" height="512" rgb1="0.66 0.67 0.69" rgb2="0.63 0.64 0.66" '
                  'mark="edge" markrgb="0.45 0.47 0.5"/>')
    x = x.replace('<material name="grid" texture="floortex" texrepeat="6 6" reflectance="0.15"/>',
                  '<material name="grid" texture="floortex" texrepeat="2 2" texuniform="true" reflectance="0.03"/>')
    x = x.replace('<light pos="0.5 0.5 3" dir="-0.2 -0.2 -1" directional="true" diffuse="0.8 0.8 0.8"/>',
                  '<light pos="2 -1.5 6" dir="-0.3 0.25 -1" directional="true" castshadow="true" diffuse="0.6 0.59 0.57" specular="0.2 0.2 0.2"/>\n'
                  '    <light pos="-3 3 4" dir="0.5 -0.5 -0.6" directional="true" castshadow="false" diffuse="0.14 0.15 0.18"/>')
    x = x.replace('<geom name="floor" type="plane" size="10 10 0.1" material="grid"/>',
                  '<geom name="floor" type="plane" size="40 40 0.1" material="grid"/>')
    return mujoco.MjModel.from_xml_string(x)


def _geom(scn, gtype, size, pos, mat, rgba):
    if scn.ngeom >= scn.maxgeom - 1:
        return
    mujoco.mjv_initGeom(scn.geoms[scn.ngeom], gtype, np.asarray(size, float), np.asarray(pos, float),
                        np.asarray(mat, float).flatten(), np.asarray(rgba, np.float32))
    scn.ngeom += 1


def _seg(scn, a, b, r, rgba):
    if scn.ngeom >= scn.maxgeom - 1:
        return
    mujoco.mjv_initGeom(scn.geoms[scn.ngeom], mujoco.mjtGeom.mjGEOM_CAPSULE, np.zeros(3), np.zeros(3), np.eye(3).flatten(),
                        np.asarray(rgba, np.float32))
    mujoco.mjv_connector(scn.geoms[scn.ngeom], mujoco.mjtGeom.mjGEOM_CAPSULE, r, np.asarray(a, float), np.asarray(b, float))
    scn.ngeom += 1


def thrust_rgba(frac):
    """Blue (no thrust) -> yellow (70 %) -> red (at the limit)."""
    f = float(np.clip(frac, 0, 1))
    if f < 0.7:
        u = f / 0.7
        c = (0.25 + 0.75 * u, 0.55 + 0.35 * u, 1.0 - 0.8 * u)
    else:
        u = (f - 0.7) / 0.3
        c = (1.0, 0.9 - 0.75 * u, 0.2 - 0.15 * u)
    return (*c, 0.55 if f < 0.97 else 0.85)


class no_armature:
    """While active, the robot model loads with no servo armature (the old model): only for the clip that shows why it matters."""
    def __init__(self, on):
        self.on = on

    def __enter__(self):
        if self.on:
            orig = self.orig = mujoco.MjModel.from_xml_path

            def load(p, *a, **k):
                m = orig(p, *a, **k)
                if Path(p) == Path(MODEL_PATH):
                    m.dof_armature[:] = 0.0
                return m
            mujoco.MjModel.from_xml_path = load

    def __exit__(self, *exc):
        if self.on:
            mujoco.MjModel.from_xml_path = self.orig


class Flight:
    """One simulated flight (the same code and seed as in Plots/), stepped on demand, drawn with the lab-style model."""

    def __init__(self, variant, traj, load, seed, wind, w, h, vm=None, name=None, noarm=False):
        self.variant, self.traj, self.load, self.seed, self.wind = variant, traj, load, seed, wind
        self.fmax = float(dict(kv.split("=") for kv in variant.split(",")[1:]).get("fmax", 10.0))   # rotor limit (N) of this flight
        self.name = name or NAMES[variant.split(",")[0]]
        RS.F_ROTOR_MAX = self.fmax
        with no_armature(noarm):
            pre = AD.make_env(variant, traj, load, seed, wind, SETTINGS)
            self.sched = [(0.0, 0.0), (T_GRAB, load)]
            self.poses = handoff_poses(pre, [T_GRAB])
            self.env = AD.make_env(variant, traj, load, seed, wind, SETTINGS)
        self.vm = vm or visual_model()
        self.vd = mujoco.MjData(self.vm)
        self.rend = mujoco.Renderer(self.vm, h, w, max_geom=4000)
        self.cam = mujoco.MjvCamera()
        self.cam.type = mujoco.mjtCamera.mjCAMERA_FREE
        self.w, self.h = w, h
        self.path = np.array([path_reference(traj, t)[0] for t in np.arange(0.0, DURATION, 0.08)])
        self.look, self.crash_t, self.last_img = None, None, None
        self.trail, self.hist = [], {k: [] for k in ("tilt", "rotor", "defl", "mhat", "wind", "aspd")}
        rng = np.random.default_rng(seed)
        self.parts = rng.uniform([-1.2, -1.2, 0.0], [1.2, 1.2, 0.5], size=(90, 3))
        self.t_draw = 0.0
        self.rotor_body = [self.vm.geom(f"t{k}0").pos.copy() for k in range(4)]

    @property
    def t(self):
        return self.env.data.time

    def close(self):
        """Free the OpenGL renderer now (left to the garbage collector, freeing it can blank another flight's renderer)."""
        self.rend.close()

    def advance_to(self, t):
        e = self.env
        RS.F_ROTOR_MAX = self.fmax                       # the allocation reads this module global: set it for this flight
        while e.data.time < t - 1e-9 and self.crash_t is None:
            if e.data.time >= DURATION - 1e-9:
                return
            e.physics_step()
            if e.stats["crashed"]:
                self.crash_t = e.data.time
                return
            if e.stats["n"] % 10 == 0:
                self._record()

    def _record(self):
        e, d = self.env, self.env.data
        q = d.qpos[e.qadr]
        q_d = e.arm_reference(d.time)[0]
        self.hist["tilt"].append((d.time, float(e.log[-1][-1]) if e.log else 0.0))
        self.hist["rotor"].append((d.time, 100 * float(np.max(e.f_rotor)) / self.fmax))
        self.hist["defl"].append((d.time, float(np.degrees(np.linalg.norm(q[1:3] - q_d[1:3])))))
        self.hist["aspd"].append((d.time, float(np.degrees(np.linalg.norm(d.qvel[e.dofs][1:3])))))
        self.hist["mhat"].append((d.time, float(e.m_hat)))
        self.hist["wind"].append((d.time, float(np.hypot(*e.wind_x[:2]))))
        self.trail.append((d.time, d.xipos[e.hand].copy()))
        self.trail = [p for p in self.trail if p[0] > d.time - 1.5]

    def render(self, az, el, dist, look_offset=(0, 0, 0), smooth=0.12):
        if self.crash_t is not None and self.last_img is not None:
            return self.last_img
        e, d = self.env, self.env.data
        c = e.true_com()
        self.look = c.copy() if self.look is None else (1 - smooth) * self.look + smooth * c
        self.cam.lookat[:] = self.look + np.asarray(look_offset)
        self.cam.azimuth, self.cam.elevation, self.cam.distance = az, el, dist
        self.vd.qpos[:] = d.qpos
        mujoco.mj_forward(self.vm, self.vd)
        self.rend.update_scene(self.vd, self.cam)
        scn = self.rend.scene
        for p in self.path[::2]:                                                          # the path asked for
            _geom(scn, mujoco.mjtGeom.mjGEOM_SPHERE, [0.007, 0, 0], p, np.eye(3), [0.15, 0.7, 0.3, 0.7])
        R = d.xmat[e.drone].reshape(3, 3)
        for k in range(4):                                                                # rotor discs, coloured by thrust
            pos = d.xpos[e.drone] + R @ (self.rotor_body[k] + np.array([0, 0, 0.012]))
            _geom(scn, mujoco.mjtGeom.mjGEOM_CYLINDER, [0.068, 0.002, 0], pos, R, thrust_rgba(e.f_rotor[k] / self.fmax))
        if self.t_draw == 0.0:                                                            # first frame: scatter the streaks around the drone
            self.parts[:, :2] += self.look[:2]
            self.parts[:, 2] += self.look[2] - 0.25
            self.t_draw = d.time
        dt = min(max(d.time - self.t_draw, 0.0), 0.2)                                     # wind streaks carried by the wind
        self.t_draw = d.time
        wv = np.r_[e.wind_x[:2], 0.3 * e.wind_x[2]]
        self.parts += wv * dt
        rel = self.parts - np.r_[self.look[:2], 0]
        out = (np.abs(rel[:, 0]) > 1.2) | (np.abs(rel[:, 1]) > 1.2)
        self.parts[out, :2] = np.r_[self.look[:2]] - np.clip(rel[out, :2], -1.2, 1.2) * 0.98
        self.parts[:, 2] = self.look[2] + (self.parts[:, 2] - self.look[2] + 0.25) % 0.5 - 0.25
        n = np.linalg.norm(wv)
        if n > 0.05:
            u = wv / n * min(0.03 * n, 0.18)
            el, azr = np.radians(el), np.radians(az)
            cam = self.cam.lookat - dist * np.array([np.cos(el) * np.cos(azr), np.cos(el) * np.sin(azr), np.sin(el)])
            for p in self.parts:
                if np.linalg.norm(p - cam) > 1.2:
                    _seg(scn, p - u, p, 0.0025, [0.3, 0.55, 1.0, 0.5])
        if d.time > T_GRAB:                                                              # the parcel's trail
            for i in range(1, len(self.trail)):
                a = (self.trail[i][0] - (d.time - 1.5)) / 1.5
                _seg(scn, self.trail[i - 1][1], self.trail[i][1], 0.004, [1.0, 0.55, 0.15, 0.15 + 0.7 * a])
        draw_parcel(scn, d, e.hand, self.sched, self.poses)
        img = self.rend.render()
        if self.crash_t is not None or e.stats["crashed"]:
            self.last_img = img
        self.last_img_live = img
        return img


# ------------------------------------------------------------------ 2D overlays
def rounded(dr, box, fill, r=14):
    dr.rounded_rectangle(box, radius=r, fill=fill)


def overlay_panel(img, x, y, w, h, alpha=170):
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(ov).rounded_rectangle([x, y, x + w, y + h], radius=14, fill=(12, 15, 20, alpha))
    img.alpha_composite(ov)


def chart(img, x, y, w, h, series, t_now, title, unit, ymax, limit=None, limit_label=None, window=8.0, ref=None, ymin=0.0):
    """A live plot of the last `window` seconds: series = [(history, colour, label)]."""
    overlay_panel(img, x, y, w, h)
    dr = ImageDraw.Draw(img)
    dr.text((x + 14, y + 8), title, font=font(19, True), fill=WHITE)
    px0, px1, py0, py1 = x + 14, x + w - 14, y + 40, y + h - 12
    dr.line([(px0, py1), (px1, py1)], fill=(90, 96, 110), width=1)
    def P(t, v):
        return px0 + (t - (t_now - window)) / window * (px1 - px0), py1 - min(max((v - ymin) / (ymax - ymin), 0.0), 1.0) * (py1 - py0)
    if limit is not None:
        yy = P(t_now, limit)[1]
        for xx in range(int(px0), int(px1), 14):
            dr.line([(xx, yy), (xx + 7, yy)], fill=RED, width=2)
        if limit_label:
            dr.text((px1, yy - 22), limit_label, font=font(15), fill=RED, anchor="ra")
    if ref is not None:
        yy = P(t_now, ref[0])[1]
        for xx in range(int(px0), int(px1), 10):
            dr.line([(xx, yy), (xx + 5, yy)], fill=GREY, width=1)
        dr.text((px1, yy + 3), ref[1], font=font(15), fill=GREY, anchor="ra")
    val_txt = []
    for hist, col, lab in series:
        pts = [P(t, v) for t, v in hist if t >= t_now - window]
        if len(pts) > 1:
            dr.line(pts, fill=col, width=3)
        if hist:
            val_txt.append((f"{lab} {hist[-1][1]:.{2 if ymax < 2 else 0}f}{unit}", col))
    xx = x + w - 14
    for txt, col in reversed(val_txt):
        dr.text((xx, y + 10), txt, font=font(18, True), fill=col, anchor="ra")
        xx -= dr.textlength(txt, font=font(18, True)) + 18


def label(img, x, y, text, size=24, color=WHITE, bold=True, pad=12, alpha=185):
    dr = ImageDraw.Draw(img)
    f = font(size, bold)
    tw = dr.textlength(text, font=f)
    overlay_panel(img, x, y, tw + 2 * pad, size + 2 * pad - 4, alpha)
    ImageDraw.Draw(img).text((x + pad, y + pad - 4), text, font=f, fill=color)


def speed_tag(img, t, speed):
    sp = "real speed" if speed >= 1 else f"slow motion 1/{int(round(1 / speed))}"
    txt = f"t = {t:5.2f} s   {sp}"
    dr = ImageDraw.Draw(img)
    f = font(22, True)
    tw = dr.textlength(txt, font=f)
    label(img, WF - tw - 48, 24, txt, 22, RED if speed < 0.5 else WHITE)


def legend_strip(img, y):
    dr = ImageDraw.Draw(img)
    items = [((80, 140, 255), "rotor disc: low thrust"), ((255, 210, 60), "70 %"), ((255, 50, 40), "at its limit"),
             ((90, 140, 240), "wind streaks"), ((255, 150, 50), "parcel trail (1.5 s)"), ((40, 180, 80), "path asked for")]
    widths = [dr.textlength(t, font=font(17)) + 46 for _, t in items]
    x = (WF - sum(widths)) / 2
    overlay_panel(img, int(x) - 14, y - 6, int(sum(widths)) + 28, 36, 160)
    dr = ImageDraw.Draw(img)
    for (c, t), wdt in zip(items, widths):
        dr.ellipse([x, y + 4, x + 18, y + 22], fill=c)
        dr.text((x + 26, y + 1), t, font=font(17), fill=WHITE)
        x += wdt


def schedule(windows, t0=0.0, t1=DURATION):
    """Frame times: windows = [(t_from, speed)], each speed holding until the next window starts."""
    ts, t = [], t0
    while t < t1 - 1e-9:
        sp = [s for a, s in windows if a <= t][-1]
        ts.append((t, sp))
        t += sp / FPS
    return ts


# ------------------------------------------------------------------ cards
def card(lines, seconds, writer, sub=None, image=None, accent=None):
    img = Image.new("RGB", (WF, HF), BG)
    dr = ImageDraw.Draw(img)
    dr.rectangle([0, 0, 14, HF], fill=RED)
    y = 120 if image is None else 70
    for text, size, col, bold in lines:
        f = font(size, bold)
        words, line = text.split(), ""
        for wd in words:                                                                   # wrap to the card width
            test = (line + " " + wd).strip()
            if dr.textlength(test, font=f) > WF - 260:
                dr.text((120, y), line, font=f, fill=col)
                y += int(size * 1.3)
                line = wd
            else:
                line = test
        if line:
            dr.text((120, y), line, font=f, fill=col)
            y += int(size * 1.3)
        y += int(size * 0.45)
    if image is not None:
        im = Image.open(image).convert("RGB")
        sc = min((WF - 240) / im.width, (HF - y - 90) / im.height)
        im = im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS)
        img.paste(im, ((WF - im.width) // 2, y + 10))
    if sub:
        dr.text((120, HF - 70), sub, font=font(20), fill=GREY)
    frame = np.asarray(img)
    n = int(seconds * FPS)
    for i in range(n):                                                                    # fade in and out
        a = min(1.0, i / 10, (n - 1 - i) / 10)
        writer.append_data((frame * max(a, 0)).astype(np.uint8))


def boxes_card(title, boxes, seconds, writer, foot=None):
    img = Image.new("RGB", (WF, HF), BG)
    dr = ImageDraw.Draw(img)
    dr.rectangle([0, 0, 14, HF], fill=RED)
    dr.text((120, 90), title, font=font(54, True), fill=WHITE)
    n = len(boxes)
    gap, x0 = 40, 120
    bw = (WF - 240 - gap * (n - 1)) / n
    for i, (head, body, formula) in enumerate(boxes):
        x = x0 + i * (bw + gap)
        rounded(dr, [x, 230, x + bw, 830], (30, 35, 45) if i < n - 1 else (60, 24, 30), 20)
        dr.text((x + 30, 260), f"{i + 1}", font=font(64, True), fill=RED)
        dr.text((x + 110, 280), head, font=font(32, True), fill=WHITE)
        y, line, f = 380, "", font(26)
        for wd in body.split():
            test = (line + " " + wd).strip()
            if dr.textlength(test, font=f) > bw - 60:
                dr.text((x + 30, y), line, font=f, fill=(215, 218, 225)); y += 36; line = wd
            else:
                line = test
        dr.text((x + 30, y), line, font=f, fill=(215, 218, 225))
        rounded(dr, [x + 20, 700, x + bw - 20, 800], (16, 19, 26), 12)
        dr.text((x + bw / 2, 750), formula, font=font(26, True), fill=ORANGE, anchor="mm")
        if i < n - 1:
            dr.polygon([(x + bw + 8, 520), (x + bw + gap - 8, 530), (x + bw + 8, 540)], fill=GREY)
    if foot:
        dr.text((120, 900), foot, font=font(24), fill=GREY)
    frame = np.asarray(img)
    m = int(seconds * FPS)
    for i in range(m):
        a = min(1.0, i / 10, (m - 1 - i) / 10)
        writer.append_data((frame * max(a, 0)).astype(np.uint8))


# ------------------------------------------------------------------ flight segments
def seg_hero(writer):
    """Ours, one flight, chase camera that slowly orbits; the weighing and the wind on screen."""
    f = Flight("damp", "zigzag", 0.4, 200, 2.0, WF, HF)
    for t, sp in schedule([(0.0, 1.0), (T_GRAB - 0.6, 0.35), (T_GRAB + 1.6, 0.6), (12.0, 0.4), (16.5, 0.6)], 0.0, DURATION):
        f.advance_to(t)
        u = t / DURATION
        img = Image.fromarray(f.render(az=150 - 60 * u, el=-22 - 6 * np.sin(np.pi * u), dist=1.9 - 0.4 * np.sin(np.pi * min(t / 7, 1)), look_offset=(0, 0, -0.1))).convert("RGBA")
        label(img, 40, 24, "Ours: wind-aware flight + payload-aware arm damping", 30)
        label(img, 40, 84, "Test flight (seed 200, fixed rule): zigzag path, 0.4 kg parcel picked up at 5 s, gusts to ~6 m/s (wind x2)", 20, GREY, False)
        speed_tag(img, t, sp)
        chart(img, 40, HF - 290, 560, 190, [(f.hist["mhat"], ORANGE, "measured")], t, "1. The joints weigh the parcel", " kg", 0.5,
              ref=(0.4, "true 0.40 kg"))
        chart(img, 680, HF - 290, 560, 190, [(f.hist["wind"], BLUE, "wind")], t, "2. Wind measured by the momentum observer", " m/s", 8.0)
        chart(img, 1320, HF - 290, 560, 190, [(f.hist["aspd"], (255, 150, 50), "")], t, "3. Damped arm: swing speed (deg/s)", "°/s", 500)
        if T_GRAB - 0.1 <= t <= T_GRAB + 2.0:
            label(img, 700, 300, f"Grasp: the arm's joint torques weigh it -> {f.env.m_hat:.2f} kg", 28, ORANGE)
        legend_strip(img, HF - 70)
        writer.append_data(np.asarray(img.convert("RGB")))
    return f.crash_t


def pair_frame(fl, t, sp, caption, cam=(130, -22, 2.0, (0, 0, -0.1)), top="tilt", word="FLIPPED"):
    """Two flights side by side (never more on one screen), each with two live plots below (tilt or arm swing speed; busiest rotor)."""
    pw, ph = WF // 2, 760
    img = Image.new("RGBA", (WF, HF), BG + (255,))
    for k, f in enumerate(fl):
        p = Image.fromarray(f.render(*cam)).convert("RGBA")
        if f.crash_t is not None:
            p = Image.blend(p, Image.new("RGBA", p.size, (40, 0, 0, 255)), 0.45)
        img.paste(p, (k * pw, 0))
        label(img, k * pw + 16, 14, f.name, 24, (255, 120, 120) if f.name.startswith("Ours") else WHITE)
        dr = ImageDraw.Draw(img)
        if f.crash_t is not None:
            dr.text((k * pw + pw / 2, 120), f"{word} at {f.crash_t:.1f} s", font=font(46, True), fill=(255, 90, 90), anchor="mm")
        elif t >= DURATION - 0.05:
            dr.text((k * pw + pw / 2, 120), "FINISHED", font=font(46, True), fill=GREEN, anchor="mm")
        if top == "tilt":
            chart(img, k * pw + 20, ph + 14, pw - 40, 140, [(f.hist["tilt"], (120, 200, 255), "")], f.t, "Tilt (deg)", "°", 90, limit=60,
                  limit_label="near flipping")
        else:
            chart(img, k * pw + 20, ph + 14, pw - 40, 140, [(f.hist["aspd"], (255, 150, 50), "")], f.t, "Arm swing speed (deg/s)", "°/s", 2400)
        chart(img, k * pw + 20, ph + 164, pw - 40, 140, [(f.hist["rotor"], (255, 210, 60), "")], f.t,
              f"Busiest rotor (% of its {f.fmax:g} N thrust limit)", " %", 105, limit=100, limit_label="limit", ymin=40)
    ImageDraw.Draw(img).line([(pw, 0), (pw, HF)], fill=BG, width=6)
    dr = ImageDraw.Draw(img)
    tw = dr.textlength(caption, font=font(18))
    label(img, int((WF - tw) / 2) - 12, ph - 64, caption, 18, GREY, False)
    speed_tag(img, t, sp)
    return img


def seg_pair(writer, left, right, traj, load, seed, wind, windows, t0, t1, caption, hold=1.5, **frame):
    """One flight pair (left = a baseline, right = ours), same seed, wind and parcel; left/right = dicts of Flight arguments."""
    vm = visual_model()
    fl = [Flight(traj=traj, load=load, seed=seed, wind=wind, w=WF // 2, h=760, vm=vm, **left),
          Flight(traj=traj, load=load, seed=seed, wind=wind, w=WF // 2, h=760, vm=vm, **right)]
    for f in fl:
        f.advance_to(t0)
    img = None
    for t, sp in schedule(windows, t0, t1):
        for f in fl:
            f.advance_to(t)
        img = pair_frame(fl, t, sp, caption, **frame)
        writer.append_data(np.asarray(img.convert("RGB")))
    for _ in range(int(hold * FPS)):                                                     # hold the outcome
        writer.append_data(np.asarray(img.convert("RGB")))
    out = {f.name: f.crash_t for f in fl}
    for f in fl:
        f.close()
    return out


OURS = dict(variant="damp")
STD = "test seed 200, the first test flight (fixed rule): zigzag, 0.4 kg, gusts to ~6 m/s"


def seg_vs(m, k):
    """The tuned state of the art vs ours on the first test flight: one baseline per clip, next to ours."""
    crash = {"l1": 14.1, "indi": 15.8, "pidi": 16.3}[m]
    win = [(3.0, 1.0), (T_GRAB - 0.3, 0.5), (6.5, 1.0), (crash - 1.8, 0.3), (crash + 0.4, 1.0)]
    return lambda w: seg_pair(w, dict(variant=m), OURS, "zigzag", 0.4, 200, 2.0, win, 3.0, DURATION,
                              f"{k} of 3: {NAMES[m]} vs ours. Same flight, wind and parcel: {STD}")


def seg_armature(writer):
    """Why the armature matters: the same arm damping on a servo modelled without armature (the old model) vs with it (a real servo)."""
    win = [(3.0, 1.0), (T_GRAB - 0.3, 0.5), (6.5, 1.0), (9.5, 0.35), (12.6, 1.0)]
    return seg_pair(writer, dict(variant="damp", noarm=True, name="Arm damped, servo WITHOUT armature (old model)"),
                    dict(variant="damp", name="Ours: arm damped, servo WITH armature (real)"), "zigzag", 0.4, 200, 1.0, win, 3.0, DURATION,
                    "Normal wind (gusts to ~3 m/s), test seed 200 (fixed rule), zigzag, 0.4 kg. Same damping rule; only the servo's gearbox armature differs.",
                    cam=(90, -6, 1.45, (0, 0, -0.08)), top="aspd", word="CRASHED")


def seg_motors(writer):
    """Stronger motors instead of a better controller: tuned L1 with 40 % more rotor thrust (14 N) vs ours on the standard 10 N rotors."""
    win = [(3.0, 1.0), (T_GRAB - 0.3, 0.5), (6.5, 1.0), (14.6, 0.3), (17.0, 1.0)]
    return seg_pair(writer, dict(variant="l1,fmax=14", name="L1 (tuned) with 40 % stronger motors (14 N)"),
                    dict(variant="damp", name="Ours on the standard motors (10 N)"), "zigzag", 0.4, 200, 2.0, win, 3.0, DURATION,
                    f"Same flight: {STD}. Over 60 heavy-parcel flights: L1 at 14 N 73 %, ours at 10 N 83 %.", cam=(150, -14, 2.1, (0, 0, -0.1)))


def seg_gusts(writer):
    """The operating envelope: a 0.3 kg parcel in gusts to ~7.5 m/s (wind x2.5), the best tuned baseline (L1) vs ours."""
    win = [(2.0, 1.0), (T_GRAB - 0.4, 0.3), (9.0, 0.6), (11.0, 1.0)]
    return seg_pair(writer, dict(variant="l1"), OURS, "zigzag", 0.3, 201, 2.5, win, 2.0, DURATION,
                    "Gusts to ~7.5 m/s (wind x2.5), 0.3 kg, zigzag, test seed 201 (first where they differ). Over 20 such flights: L1 12, ours 18.",
                    cam=(140, -16, 2.5, (0, 0, -0.1)))


def seg_damping(writer):
    """Why the damping matters: wind-aware flight with the arm not damped vs ours, close camera, live arm deflection and rotor load."""
    pw, ph = WF // 2, 760
    vm = visual_model()
    fl = [Flight(m, "zigzag", 0.5, 202, 2.0, pw, ph, vm) for m in ("wind", "damp")]
    for t, sp in schedule([(0.0, 1.0), (T_GRAB - 0.3, 0.5), (8.0, 0.35), (14.0, 0.6)], 0.0, DURATION):
        for f in fl:
            f.advance_to(t)
        img = Image.new("RGBA", (WF, HF), BG + (255,))
        for k, f in enumerate(fl):
            p = Image.fromarray(f.render(90, -6, 1.45, (0, 0, -0.08))).convert("RGBA")
            if f.crash_t is not None:
                p = Image.blend(p, Image.new("RGBA", p.size, (40, 0, 0, 255)), 0.45)
            img.paste(p, (k * pw, 0))
            label(img, k * pw + 16, 14, NAMES[f.variant], 24, (255, 120, 120) if f.variant == "damp" else WHITE)
            if f.crash_t is not None:
                ImageDraw.Draw(img).text((k * pw + pw / 2, 120), f"FLIPPED at {f.crash_t:.1f} s", font=font(46, True), fill=(255, 90, 90), anchor="mm")
            chart(img, k * pw + 20, ph + 14, pw - 40, 140, [(f.hist["aspd"], (255, 150, 50), "")], f.t, "Arm swing speed (deg/s): how hard the parcel swings", "°/s", 600)
            chart(img, k * pw + 20, ph + 164, pw - 40, 140, [(f.hist["rotor"], (255, 210, 60), "")], f.t, "Busiest rotor (% of its thrust limit)", " %", 105,
                  limit=100, limit_label="limit", ymin=40)
        dr = ImageDraw.Draw(img)
        dr.line([(pw, 0), (pw, HF)], fill=BG, width=6)
        label(img, 330, ph - 64, "Test seed 202, zigzag, 0.5 kg, gusts to ~6 m/s (chosen to show where they differ).  Over all 10 test flights with 0.5 kg: "
              "peak arm swing speed 582 -> 371 deg/s with damping.", 18, GREY, False)
        speed_tag(img, t, sp)
        writer.append_data(np.asarray(img.convert("RGB")))
    for _ in range(int(2.0 * FPS)):
        writer.append_data(np.asarray(img.convert("RGB")))
    out = {f.variant: f.crash_t for f in fl}
    for f in fl:
        f.close()
    return out


def seg_failure(writer):
    """Honest: a flight where ours and the upper bound both crash; the rotors are at their limit."""
    pw, ph = WF // 2, 760
    vm = visual_model()
    fl = [Flight(m, "line", 0.5, 203, 2.0, pw, ph, vm) for m in ("damp", "oracle")]
    for t, sp in schedule([(10.0, 1.0), (15.0, 0.3)], 10.0, DURATION):
        for f in fl:
            f.advance_to(t)
        img = Image.new("RGBA", (WF, HF), BG + (255,))
        for k, f in enumerate(fl):
            p = Image.fromarray(f.render(120, -12, 1.9)).convert("RGBA")
            if f.crash_t is not None:
                p = Image.blend(p, Image.new("RGBA", p.size, (40, 0, 0, 255)), 0.45)
            img.paste(p, (k * pw, 0))
            label(img, k * pw + 16, 14, NAMES[f.variant], 24, (255, 120, 120) if f.variant == "damp" else WHITE)
            if f.crash_t is not None:
                ImageDraw.Draw(img).text((k * pw + pw / 2, 120), f"FLIPPED at {f.crash_t:.1f} s", font=font(46, True), fill=(255, 90, 90), anchor="mm")
            chart(img, k * pw + 20, ph + 14, pw - 40, 290, [(f.hist["rotor"], (255, 210, 60), "")], f.t, "Busiest rotor (% of its thrust limit)", " %", 105,
                  limit=100, limit_label="limit", window=6.0, ymin=40)
        ImageDraw.Draw(img).line([(pw, 0), (pw, HF)], fill=BG, width=6)
        label(img, 560, ph - 64, "Honest failure: test seed 203, line, 0.5 kg, gusts to ~6 m/s. Even perfect knowledge of wind and mass crashes.", 18, GREY, False)
        speed_tag(img, t, sp)
        writer.append_data(np.asarray(img.convert("RGB")))
    for _ in range(int(2.0 * FPS)):
        writer.append_data(np.asarray(img.convert("RGB")))
    out = {f.variant: f.crash_t for f in fl}
    for f in fl:
        f.close()
    return out


# ------------------------------------------------------------------ the results figure, drawn for the video
def results_figure(path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    d = json.loads((PLOTS / "armature_envelope.json").read_text())
    peak = {float(k): v for k, v in d["gust_peak"].items()}
    winds = sorted(peak)
    plt.rcParams.update({"font.size": 20, "text.color": "white", "axes.labelcolor": "white", "xtick.color": "#C8CCD4", "ytick.color": "#C8CCD4",
                         "axes.edgecolor": "#5A6070", "font.family": "Segoe UI"})
    fig, ax = plt.subplots(1, 2, figsize=(19.2, 8.4), dpi=100, gridspec_kw={"width_ratios": [1.25, 1]})
    fig.patch.set_facecolor("#0E1117")
    col = {"l1": "#C9B48A", "indi": "#9C8B6E", "pidi": "#7F8796", "damp": "#E23C46", "oracle": "#FFFFFF"}
    lab = {"l1": "L1 (tuned)", "indi": "INDI (tuned)", "pidi": "PID, high integral (tuned)", "damp": "Ours", "oracle": "Ours told true wind + mass"}
    for m in ("l1", "indi", "pidi", "oracle", "damp"):
        y = [100 * d["heavy"][m][str(w)][0] / d["heavy"][m][str(w)][1] for w in winds]
        ax[0].plot([peak[w] for w in winds], y, "o-", color=col[m], lw=5 if m == "damp" else 2.5, ms=9, ls="--" if m == "oracle" else "-",
                   label=lab[m], zorder=5 if m == "damp" else 3)
    ax[0].set_facecolor("#0E1117"); ax[0].grid(alpha=0.15); ax[0].set_ylim(25, 100)
    ax[0].set_xlabel("typical strongest gust in a flight (m/s)"); ax[0].set_ylabel("heavy-parcel flights finished (%)")
    ax[0].set_title("Heavy parcels (0.3-0.5 kg) as the wind gets stronger", color="white", fontsize=24, pad=14)
    ax[0].legend(facecolor="#1A1F29", edgecolor="#1A1F29", fontsize=17, loc="lower left")
    th = d["thrust"]
    names = ["L1 10 N", "L1 14 N", "INDI 14 N", "PID 14 N", "Ours 10 N"]
    names = [n_.replace(" ", chr(10), 1) for n_ in names]
    vals = [th["l1"][0], th["l1"][-1], th["indi"][-1], th["pidi"][-1], th["ours"][0]]
    n = th["ours"][1]
    bars = ax[1].bar(names, [100 * v / n for v in vals], color=["#C9B48A", "#C9B48A", "#9C8B6E", "#7F8796", "#E23C46"], width=0.66)
    for b_, v in zip(bars, vals):
        ax[1].text(b_.get_x() + b_.get_width() / 2, 100 * v / n + 1.5, f"{100 * v / n:.0f} %", ha="center", fontsize=22, color="white", weight="bold")
    ax[1].set_facecolor("#0E1117"); ax[1].set_ylim(0, 100); ax[1].grid(axis="y", alpha=0.15)
    ax[1].set_ylabel("heavy-parcel flights finished, gusts to ~6 m/s (%)")
    ax[1].set_title("Baselines with 40 % stronger motors vs ours", color="white", fontsize=24, pad=14)
    for a_ in ax:
        for sp in ("top", "right"):
            a_.spines[sp].set_visible(False)
    fig.tight_layout(w_pad=4)
    fig.savefig(path, facecolor=fig.get_facecolor()); plt.close(fig)
    plt.rcdefaults()


def still(src, t, path):
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-ss", str(t), "-i", str(src), "-frames:v", "1", str(path)], check=True)


# ------------------------------------------------------------------ the video
def segments():
    env = json.loads((PLOTS / "armature_envelope.json").read_text()) if (PLOTS / "armature_envelope.json").exists() else None
    out = {}
    out[1] = lambda w: card([("Carrying a parcel through gusts with a flying arm", 64, WHITE, True),
                             ("Wind-aware flight with payload-aware arm damping", 38, ORANGE, False),
                             ("Ashish Sukumar and Sahil Gajera  ·  RBE 594 Capstone, WPI  ·  November 2026", 26, GREY, False)], 4.0, w,
                            sub="All flights simulated in MuJoCo with realistic rotors, servos (with gearbox armature), sensor noise and model errors.")
    out[2] = lambda w: card([("The problem", 54, WHITE, True),
                             ("A 1.52 kg quadrotor grabs a 0.3-0.5 kg parcel mid-flight with a 4-joint arm and carries it through gusts of about 6 m/s.", 34, WHITE, False),
                             ("Three things go wrong at once: the robot suddenly weighs up to a third more, the wind pushes it off its path, and the parcel "
                              "swings on the soft arm and pulls the drone over.", 30, (215, 218, 225), False),
                             ("Published wind controllers (L1, INDI, a high-integral PID) lump all of this into one unknown push and react only after "
                              "the drone has moved. Tuned for this task, they finish about half of these flights.", 30, (215, 218, 225), False)], 10.0, w,
                            image=SEG / "problem_still.png" if (SEG / "problem_still.png").exists() else None)
    out[3] = seg_hero
    out[4] = lambda w: boxes_card("How it works", [
        ("Weigh", "At the grasp, the arm's own joint torques and the analytic arm model give the parcel's mass in about a second (~98 % accurate).",
         "mass from the joint torques"),
        ("Measure the wind", "With the mass known, the robot's momentum balance has one unknown left: the wind. The drone leans into it and "
                             "stiffens its tilt loop in gusts.", "wind = momentum change − thrust − weight"),
        ("Damp the arm", "Each servo is damped for its real inertia (gearbox armature + parcel), so a gust cannot set the parcel swinging.",
         "damping = 2ζ√(stiffness × inertia),  ζ = 1")], 9.0, w,
        foot="Modelling the servo's gearbox armature is what makes damping possible: without it, every damped setting shook the light joints.")
    out["05a"], out["05b"], out["05c"] = seg_vs("l1", 1), seg_vs("indi", 2), seg_vs("pidi", 3)
    out[6] = seg_damping
    out["06b"] = seg_armature
    out["07m"] = seg_motors
    out["07g"] = seg_gusts
    out[7] = seg_failure
    fig = SEG / "results_video.png"
    if env:
        results_figure(fig)
    out[8] = lambda w: card([("Results: heavier parcels, stronger wind, and more than 40 % stronger motors would buy", 40, WHITE, True),
                             ("Seeds 200-209, settings chosen on separate seeds, nothing re-tuned. Motors made stronger without adding their weight "
                              "(favours the baselines).", 22, GREY, False)], 11.0, w, image=fig)
    out[9] = lambda w: card([("Summary", 54, WHITE, True),
                             ("Heavy parcels in gusts to ~6 m/s: 83 % of test flights finish, vs 47-53 % for tuned L1, INDI and PID, and equal to a "
                              "controller told the true wind and mass. The baselines with 40 % stronger motors reach only 70-73 %.", 32, WHITE, False),
                             ("With a 0.3 kg parcel, ours still finishes at least 90 % of flights in gusts to ~7.5 m/s; the baselines only to ~3-4.5 m/s.",
                              30, (215, 218, 225), False),
                             ("The rest fail because the rotors run out of thrust: no controller can fix that, only stronger motors or a lighter load.",
                              30, (215, 218, 225), False),
                             ("What matters: measuring the wind once the mass is known, and damping the arm, made possible by modelling the servo's "
                              "gearbox armature.", 30, (215, 218, 225), False)], 9.0, w)
    return out


def key(idx):
    return f"{idx:02d}" if isinstance(idx, int) else idx


def write(idx, fn):
    SEG.mkdir(parents=True, exist_ok=True)
    path = SEG / f"{key(idx)}.mp4"
    w = imageio.get_writer(path, fps=FPS, codec="libx264", quality=9, macro_block_size=8, pixelformat="yuv420p")
    r = fn(w)
    w.close()
    print(f"segment {key(idx)}: {path.name}", r if r is not None else "", flush=True)
    return path


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--only", nargs="*", help="segment keys, e.g. 05a 06b 8")
    a = a.parse_args()
    SEG.mkdir(parents=True, exist_ok=True)
    if (SEG / "05a.mp4").exists() and not (SEG / "problem_still.png").exists():
        still(SEG / "05a.mp4", 22, SEG / "problem_still.png")
    segs = {key(i): fn for i, fn in segments().items()}
    only = [key(int(i)) if i.isdigit() else i for i in a.only] if a.only else None
    for i in (only or ORDER):
        write(i, segs[i])
    if not a.only:
        lst = SEG / "list.txt"
        lst.write_text("".join(f"file '{(SEG / f'{i}.mp4').as_posix()}'\n" for i in ORDER))
        raw = SEG / "full_raw.mp4"
        ff = imageio_ffmpeg.get_ffmpeg_exe()
        subprocess.run([ff, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(raw)], check=True)
        compress(raw, OUT / "research_video_full.mp4", crf=27)
    for i, name in CLIPS.items():                                   # the key clips on their own, compressed for the repository
        if (SEG / f"{i}.mp4").exists() and (only is None or i in only):
            compress(SEG / f"{i}.mp4", OUT / name)


ORDER = ["01", "02", "03", "04", "05a", "05b", "05c", "06", "06b", "07m", "07g", "07", "08", "09"]
CLIPS = {"03": "research_ours_one_flight.mp4", "05a": "research_vs_L1.mp4", "05b": "research_vs_INDI.mp4", "05c": "research_vs_PID.mp4",
         "06": "research_why_arm_damping.mp4", "06b": "research_why_servo_armature.mp4", "07m": "research_vs_stronger_motors.mp4",
         "07g": "research_strong_gusts_0.3kg.mp4", "07": "research_honest_failure.mp4"}


def compress(src, dst, crf=24):
    """H.264, CRF 24 (the full video 27): visually clean, small enough for the repository (GitHub's limit is 100 MB per file)."""
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(src), "-c:v", "libx264", "-preset", "slow", "-crf", str(crf),
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(dst)], check=True)
    print(dst.name, round(dst.stat().st_size / 1e6, 1), "MB", flush=True)


if __name__ == "__main__":
    main()
