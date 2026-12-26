"""Rendering + HUD helpers for easy-to-read result videos.

In the 3-D view
  * probe tip colour = state: grey approaching, red impact, amber touching, green valid reading
  * red arrow = contact force (length ~ force), yellow lines = ToF beams
  * green target = inspection point, fading line = drone path

On top (2-D overlay)
  * method chip, status pill, vertical force gauge with the 4-6 N target band
  * close-up inset of the probe
  * bottom strip: live force-vs-time for every method + a "valid reading" timeline
  * scorecard at the end
"""
from __future__ import annotations

from pathlib import Path

import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT_DIR = Path("C:/Windows/Fonts")


def font(size, bold=False):
    for name in (("segoeuib.ttf", "arialbd.ttf") if bold else ("segoeui.ttf", "arial.ttf")):
        try:
            return ImageFont.truetype(str(FONT_DIR / name), size)
        except OSError:
            continue
    return ImageFont.load_default()


STATUS = {
    "approach": ("APPROACHING", (70, 130, 220)),
    "impact": ("IMPACT!", (225, 50, 45)),
    "contact": ("TOUCHING - SETTLING", (235, 160, 30)),
    "valid": ("VALID READING", (40, 175, 85)),
    "bounced": ("BOUNCED OFF", (240, 110, 30)),
    "crashed": ("CRASHED", (160, 20, 20)),
}
TIP_RGBA = {
    "approach": (0.6, 0.6, 0.65, 1), "impact": (1, 0.1, 0.05, 1), "contact": (1, 0.7, 0.1, 1),
    "valid": (0.1, 0.95, 0.3, 1), "bounced": (1, 0.45, 0.1, 1), "crashed": (0.4, 0.05, 0.05, 1),
}


def classify(info, touched_before, crashed=False, f_ref=5.0):
    """touched_before: the probe has touched the wall earlier in the episode."""
    f = info["force_true"]
    if crashed:
        return "crashed"
    if f > 2 * f_ref:
        return "impact"
    if info["valid"]:
        return "valid"
    if f > 0.5:
        return "contact"
    if touched_before:
        return "bounced"
    return "approach"


class SceneRenderer:
    """Renders the MuJoCo scene of one env with decorations."""

    def __init__(self, env, width=640, height=400, inset=(220, 150)):
        self.env = env
        m = env.model
        self.r = mujoco.Renderer(m, height, width)
        self.ri = mujoco.Renderer(m, inset[1], inset[0])
        self.opt = mujoco.MjvOption()
        self.opt.geomgroup[3] = 0
        self.opt.flags[mujoco.mjtVisFlag.mjVIS_CONTACTFORCE] = 1
        self.opt.flags[mujoco.mjtVisFlag.mjVIS_RANGEFINDER] = 1
        self.cam = mujoco.MjvCamera()
        self.cam.type = mujoco.mjtCamera.mjCAMERA_FREE
        self.icam = mujoco.MjvCamera()
        self.icam.type = mujoco.mjtCamera.mjCAMERA_FREE
        self.trail = []
        self.lookat = None
        self.target_ids = [m.geom(f"target{i}").id for i in range(3)]
        self.target_x = [m.geom_pos[i][0] for i in self.target_ids]
        self.id_probe = m.body("probe").id

    def set_target(self, p_world):
        """Move the painted inspection target to a world point on the wall."""
        m = self.env.model
        wid = self.env.id_wall_body
        q = np.zeros(9)
        mujoco.mju_quat2Mat(q, m.body_quat[wid])
        local = q.reshape(3, 3).T @ (np.asarray(p_world) - m.body_pos[wid])
        for gid, x in zip(self.target_ids, self.target_x):
            m.geom_pos[gid] = [x, local[1], local[2]]

    def reset(self):
        self.trail.clear()
        self.lookat = None

    def _add_trail(self, scn):
        n = len(self.trail)
        for i in range(1, n):
            if scn.ngeom >= scn.maxgeom:
                break
            a = i / n
            g = scn.geoms[scn.ngeom]
            mujoco.mjv_initGeom(g, mujoco.mjtGeom.mjGEOM_CAPSULE, np.zeros(3), np.zeros(3), np.eye(3).flatten(),
                                np.array([0.2, 0.6, 1.0, 0.15 + 0.6 * a], dtype=np.float32))
            mujoco.mjv_connector(g, mujoco.mjtGeom.mjGEOM_CAPSULE, 0.004, self.trail[i - 1], self.trail[i])
            scn.ngeom += 1

    def render(self, state, dim):
        env, m, d = self.env, self.env.model, self.env.data
        tip = env.id_tip
        old = m.geom_rgba[tip].copy()
        m.geom_rgba[tip] = TIP_RGBA[state]
        m.geom_matid[tip] = -1
        drone = d.xpos[env.id_drone].copy()
        self.trail.append(drone.copy())
        self.trail = self.trail[-120:]
        probe = d.xpos[self.id_probe]
        robot = getattr(env, "robot", "hframe")
        if dim == 2:
            (az, el, dist), wd, dz = (62.0, -10.0, 1.4), 0.4, 0.06
        elif robot == "team":
            (az, el, dist), wd, dz = (30.0, -20.0, 1.35), 0.5, -0.05
        else:
            (az, el, dist), wd, dz = (30.0, -22.0, 1.9), 0.55, -0.05
        target = wd * drone + (1 - wd) * probe + np.array([0, 0, dz])
        self.lookat = target if self.lookat is None else 0.9 * self.lookat + 0.1 * target
        self.cam.lookat[:] = self.lookat
        self.cam.azimuth, self.cam.elevation, self.cam.distance = az, el, dist
        self.r.update_scene(d, self.cam, self.opt)
        self._add_trail(self.r.scene)
        main = self.r.render()
        self.icam.lookat[:] = probe + d.xmat[self.id_probe].reshape(3, 3)[:, 0] * 0.03
        self.icam.azimuth, self.icam.elevation, self.icam.distance = 80.0, -8.0, 0.32
        self.ri.update_scene(d, self.icam, self.opt)
        inset = self.ri.render()
        m.geom_rgba[tip] = old
        return main, inset

    def close(self):
        self.r.close()
        self.ri.close()


# ------------------------------------------------------------------ overlays
def _pill(draw, xy, text, color, fnt, pad=(10, 4), anchor_right=False):
    w = draw.textlength(text, font=fnt)
    h = fnt.size + 2 * pad[1]
    x, y = xy
    if anchor_right:
        x -= w + 2 * pad[0]
    draw.rounded_rectangle([x, y, x + w + 2 * pad[0], y + h], radius=h // 2, fill=color)
    draw.text((x + pad[0], y + pad[1] - 2), text, fill=(255, 255, 255), font=fnt)
    return x + w + 2 * pad[0]


def draw_panel(main, inset, label, color, state, live, f_ref=5.0, f_max=30.0, inset_right=False):
    """live: dict(force, tilt_deg, valid_s, peak, t)."""
    img = Image.fromarray(main).convert("RGBA")
    W, H = img.size
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    # top bar
    d.rectangle([0, 0, W, 40], fill=(15, 18, 24, 170))
    _pill(d, (10, 7), label, color + (255,), font(17, True))
    text, scol = STATUS[state]
    _pill(d, (W - 10, 7), text, scol + (255,), font(17, True), anchor_right=True)
    # force gauge
    gx0, gy0, gx1, gy1 = 14, 60, 44, H - 70
    d.rounded_rectangle([gx0 - 6, gy0 - 24, gx1 + 42, gy1 + 30], radius=8, fill=(15, 18, 24, 150))
    d.rectangle([gx0, gy0, gx1, gy1], fill=(40, 44, 52, 230))

    def fy(fv):
        return gy1 - (min(fv, f_max) / f_max) * (gy1 - gy0)

    d.rectangle([gx0, fy(f_ref + 1), gx1, fy(f_ref - 1)], fill=(40, 175, 85, 120))
    fv = max(live["force"], 0.0)
    d.rectangle([gx0 + 5, fy(fv), gx1 - 5, gy1], fill=scol + (255,))
    for tick in (0, 5, 10, 20, 30):
        y = fy(tick)
        d.line([gx1, y, gx1 + 5, y], fill=(220, 220, 220, 255))
        d.text((gx1 + 8, y - 8), f"{tick}", fill=(220, 220, 220, 255), font=font(12))
    d.text((gx0 - 2, gy0 - 22), "force N", fill=(230, 230, 230, 255), font=font(12, True))
    d.text((gx0 - 2, gy1 + 6), f"{fv:4.1f}", fill=(255, 255, 255, 255), font=font(15, True))
    # bottom stats
    d.rectangle([0, H - 34, W, H], fill=(15, 18, 24, 170))
    tilt_col = (120, 230, 140) if live["tilt_deg"] < 3 else (255, 150, 120)
    d.text((70, H - 29), f"probe tilt {live['tilt_deg']:4.1f}°", fill=tilt_col + (255,), font=font(15, True))
    d.text((230, H - 29), f"valid time {live['valid_s']:3.1f} s", fill=(150, 235, 170, 255), font=font(15, True))
    d.text((395, H - 29), f"peak force {live['peak']:4.0f} N", fill=(255, 190, 160, 255), font=font(15, True))
    img = Image.alpha_composite(img, ov)
    # inset close-up
    ins = Image.fromarray(inset).convert("RGBA")
    iw, ih = ins.size
    x0, y0 = (W - iw - 10, H - ih - 44) if inset_right else (108, H - ih - 44)
    frame = Image.new("RGBA", (iw + 4, ih + 22), (15, 18, 24, 220))
    img.paste(frame, (x0 - 2, y0 - 20), frame)
    img.paste(ins, (x0, y0))
    ImageDraw.Draw(img).text((x0 + 4, y0 - 19), "probe close-up", fill=(230, 230, 230), font=font(13, True))
    return img.convert("RGB")


def draw_header(width, height, title, subtitle, t, speed_note):
    img = Image.new("RGB", (width, height), (18, 22, 30))
    d = ImageDraw.Draw(img)
    d.text((20, 8), title, fill=(255, 255, 255), font=font(28, True))
    d.text((20, 46), subtitle, fill=(185, 195, 210), font=font(17))
    d.text((width - 20, 12), f"t = {t:4.2f} s", fill=(255, 255, 255), font=font(26, True), anchor="ra")
    d.text((width - 20, 50), speed_note, fill=(150, 160, 175), font=font(14), anchor="ra")
    return img


def draw_timeline(width, height, series, t_now, t_end, f_ref=5.0, f_max=30.0):
    """series: list of (label, color, t[], force[], valid[]) drawn up to t_now."""
    img = Image.new("RGB", (width, height), (24, 28, 36))
    d = ImageDraw.Draw(img)
    L, R, T = 150, width - 30, 14
    rows = len(series)
    row_h = 16
    B = height - 26 - rows * (row_h + 4)

    def X(t):
        return L + (R - L) * t / t_end

    def Y(f):
        return B - (min(max(f, 0), f_max) / f_max) * (B - T)

    d.rectangle([L, Y(f_ref + 1), R, Y(f_ref - 1)], fill=(36, 80, 52))
    for f in (0, 10, 20, 30):
        d.line([L, Y(f), R, Y(f)], fill=(52, 58, 70))
        d.text((L - 8, Y(f)), f"{f}", fill=(170, 175, 185), font=font(13), anchor="rm")
    d.text((14, T + (B - T) / 2 - 20), "contact\nforce (N)", fill=(210, 215, 225), font=font(15, True))
    d.text((L + 6, Y(f_ref + 1) - 18), "target 5 N ± 1", fill=(120, 220, 150), font=font(13, True))
    for k in range(0, int(t_end) + 1):
        d.line([X(k), B, X(k), B + 4], fill=(150, 150, 150))
        d.text((X(k), height - 16), f"{k}s", fill=(170, 175, 185), font=font(13), anchor="mm")
    for label, col, ts, fs, vs in series:
        m = ts <= t_now
        if m.sum() > 1:
            pts = [(X(a), Y(b)) for a, b in zip(ts[m], fs[m])]
            d.line(pts, fill=col, width=3)
    # valid-reading timeline rows
    for i, (label, col, ts, fs, vs) in enumerate(series):
        y0 = B + 8 + i * (row_h + 4)
        d.text((L - 8, y0 + row_h / 2), label, fill=col, font=font(13, True), anchor="rm")
        d.rectangle([L, y0, R, y0 + row_h], fill=(40, 44, 54))
        m = ts <= t_now
        on = vs[m] > 0.5
        tt = ts[m]
        dt = (ts[1] - ts[0]) if len(ts) > 1 else 0.01
        for a, v in zip(tt, on):
            if v:
                d.rectangle([X(a), y0 + 2, X(a + dt) + 1, y0 + row_h - 2], fill=(40, 175, 85))
    d.text((14, B + 6), "valid\nreading", fill=(150, 220, 170), font=font(13, True))
    d.line([X(min(t_now, t_end)), T - 6, X(min(t_now, t_end)), height - 26], fill=(255, 255, 255), width=1)
    return img


def draw_scorecard(base: Image.Image, title, rows, verdict):
    """rows: list of (label, color, metrics dict)."""
    img = base.convert("RGBA")
    W, H = img.size
    ov = Image.new("RGBA", img.size, (8, 10, 14, 238))
    d = ImageDraw.Draw(ov)
    d.text((W / 2, 70), title, fill=(255, 255, 255), font=font(34, True), anchor="mm")
    cols = ["result", "valid reading time", "peak impact force", "times bounced off", "force error (RMS)"]
    cx = [W * 0.34, W * 0.48, W * 0.62, W * 0.76, W * 0.9]
    y = 150
    for c, x in zip(cols, cx):
        d.text((x, y), c, fill=(170, 180, 195), font=font(19, True), anchor="mm")
    d.text((W * 0.04, y), "method", fill=(170, 180, 195), font=font(19, True), anchor="lm")
    for label, col, mtr in rows:
        y += 70
        d.text((W * 0.04, y), label, fill=col, font=font(26, True), anchor="lm")
        ok = mtr["success"]
        _pill(d, (cx[0] - 70, y - 18), "SUCCESS" if ok else ("CRASHED" if mtr["crashed"] else "FAILED"),
              (40, 175, 85, 255) if ok else (200, 50, 45, 255), font(20, True), pad=(16, 5))
        d.text((cx[1], y), f"{mtr['valid_s']:.1f} s", fill=(255, 255, 255), font=font(26, True), anchor="mm")
        d.text((cx[2], y), f"{mtr['peak_force']:.0f} N", fill=(255, 255, 255), font=font(26, True), anchor="mm")
        d.text((cx[3], y), f"{mtr['contact_losses']:.0f}", fill=(255, 255, 255), font=font(26, True), anchor="mm")
        fr = mtr["force_rmse"]
        d.text((cx[4], y), "-" if not np.isfinite(fr) else f"{fr:.1f} N", fill=(255, 255, 255), font=font(26, True), anchor="mm")
    d.text((W / 2, H - 70), verdict, fill=(255, 230, 140), font=font(22, True), anchor="mm")
    d.text((W / 2, H - 35), "success = probe held at 5 N ± 1 N and < 3° tilt for at least 1 s continuously",
           fill=(150, 160, 175), font=font(15), anchor="mm")
    return Image.alpha_composite(img, ov).convert("RGB")
