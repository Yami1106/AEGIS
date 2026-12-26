"""
Video of one test flight: the robot on the left, the load estimates building up live on the right.

The flight is exactly one of the test flights (same robot errors, sensor noise and wind); the controller flies on the analytic
estimate. The load is a parcel picked up from a pedestal on the way (and set down on a second one when released); in the
simulation its mass is added to the hand at the pick-up moment (an ideal, instant grasp), so the box shows where that happens. Right: the true load (black), the analytic ground truth
(calibrated torques), and our Bayesian momentum estimate before and after its thrust calibration.

Usage (from the repo root):
    python Code/make_video.py                                   # zigzag, 0.15 kg grabbed at 5 s and released at 14 s, seed 200
    python Code/make_video.py --scenario line_carry --load 0.1
Writes Videos/<scenario>_<load>kg_seed<seed>.mp4
"""

import argparse
import sys
from pathlib import Path

import imageio.v2 as imageio
import matplotlib
import mujoco
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from calib_compare import COL, COLORS, DURATION, LOADS, NAMES, ROOT, SCEN_NAMES, SCENARIOS, schedule  # noqa: E402
from calibrated_load import CalibLoadEnv  # noqa: E402
from load_env import path_reference  # noqa: E402
from moving_arm import ARM_SEG  # noqa: E402

FPS, W, H, TOP, BOT, VW = 25, 1280, 720, 64, 110, 640
SHOW = ("analytic", "bayes_cal", "bayes")
PARCEL_DENSITY = 300.0          # kg/m^3: a cardboard parcel (0.15 kg -> an 8.4 cm cube)


# ------------------------------------------------------------------ the parcel and its pedestals (drawing only)
def handoff_poses(env, times):
    """Fly the flight once without drawing and note where the end effector is when the load changes hands (the flights are
    deterministic, so the drawn flight passes exactly there)."""
    out = {}
    while env.data.time < DURATION - 1e-9 and not env.stats["crashed"] and len(out) < len(times):
        env.physics_step()
        for t in times:
            if t not in out and env.data.time >= t:
                out[t] = (env.data.xipos[env.hand].copy(), env.data.xmat[env.hand].reshape(3, 3).copy())
    return out


def _level(R):
    yaw = np.arctan2(R[1, 0], R[0, 0])
    c, s = np.cos(yaw), np.sin(yaw)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def _box(scn, size, pos, mat, rgba):
    if scn.ngeom >= scn.maxgeom - 1:
        return
    mujoco.mjv_initGeom(scn.geoms[scn.ngeom], mujoco.mjtGeom.mjGEOM_BOX, np.asarray(size, float), np.asarray(pos, float),
                        np.asarray(mat, float).flatten(), np.asarray(rgba, np.float32))
    scn.ngeom += 1


def draw_parcel(scn, d, hand, sched, poses):
    """A delivery box on a pedestal where the gripper picks it up, carried in the hand, and set down on a second pedestal where
    it is released. In the simulation its mass is added to the hand at the pick-up moment and removed at the release (an ideal,
    instant grasp): the box only shows where that happens."""
    pick = next((t, m) for t, m in sched if m > 0)
    drop = next((t for t, m in sched if t > pick[0] and m == 0), None)
    half = 0.5 * (pick[1] / PARCEL_DENSITY) ** (1 / 3)
    for t in (pick[0], drop):
        if t is not None and t in poses:
            p = poses[t][0]
            top = p[2] - half
            _box(scn, [0.07, 0.07, top / 2], [p[0], p[1], top / 2], np.eye(3), [0.55, 0.57, 0.6, 1.0])          # the pedestal
            _box(scn, [0.09, 0.09, 0.008], [p[0], p[1], top - 0.008], np.eye(3), [0.42, 0.44, 0.47, 1.0])       # its top plate
    if pick[0] not in poses:
        return
    if d.time < pick[0]:
        pos, mat = poses[pick[0]][0], _level(poses[pick[0]][1])
    elif drop is None or d.time < drop or drop not in poses:
        pos, mat = d.xipos[hand], d.xmat[hand].reshape(3, 3)
    else:
        pos, mat = poses[drop][0], _level(poses[drop][1])
    _box(scn, [half] * 3, pos, mat, [0.72, 0.53, 0.32, 1.0])                                                     # the parcel
    _box(scn, [half * 1.02, half * 0.18, half * 1.02], pos, mat, [0.85, 0.78, 0.6, 1.0])


def font(size):
    try:
        return ImageFont.truetype("arial.ttf", size)
    except OSError:
        return ImageFont.load_default()


def record(scen, load, seed, method="analytic"):
    traj, kind = SCENARIOS[scen]
    env = CalibLoadEnv()
    flight_seed = 10_000 * seed + 100 * list(SCENARIOS).index(scen) + LOADS.index(load)      # the same flight as in the test
    sched = schedule(kind, load)
    pre = CalibLoadEnv()
    pre.reset(traj, DURATION, seed, sched, method, flight_seed, arm="random", arm_seg=ARM_SEG["normal"])
    poses = handoff_poses(pre, [t for t, _ in sched[1:]])
    env.reset(traj, DURATION, seed, sched, method, flight_seed, arm="random", arm_seg=ARM_SEG["normal"])
    env.model.vis.global_.offheight, env.model.vis.global_.offwidth = H, W
    rend = mujoco.Renderer(env.model, H - TOP - BOT, VW)
    rend.scene.flags[mujoco.mjtRndFlag.mjRND_SHADOW] = False
    cam = mujoco.MjvCamera()
    cam.distance, cam.azimuth, cam.elevation = 2.2, 135.0, -25.0
    path = np.array([path_reference(traj, t)[0] for t in np.arange(0.0, DURATION, 0.1)])
    look = None

    fig, ax = plt.subplots(figsize=((W - VW) / 100, (H - TOP - BOT) / 100), dpi=100)
    fig.subplots_adjust(left=0.12, right=0.97, top=0.92, bottom=0.12)
    ax.set_xlim(0, DURATION); ax.set_ylim(-0.08, max(0.3, load + 0.12)); ax.grid(alpha=0.3)
    ax.set_xlabel("time (s)"); ax.set_ylabel("load estimate (kg)")
    ax.set_title("Load estimates during the flight (true load: black)", fontsize=11)
    ax.axvspan(0, 3.0, color="0.92", zorder=0)
    ax.text(1.5, ax.get_ylim()[1] * 0.92, "empty start\n(thrust calibration)", ha="center", fontsize=7, color="0.4")
    true_line, = ax.plot([], [], color="#222222", lw=2.5, label="true load")
    lines = {k: ax.plot([], [], color=COLORS[k], lw=1.8, label=NAMES[k])[0] for k in SHOW}
    ax.legend(loc="upper right", fontsize=7)

    out = ROOT / "Videos" / f"{scen}_{load:g}kg_seed{seed}.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    writer = imageio.get_writer(out, fps=FPS, codec="libx264", quality=8, macro_block_size=16)
    steps = int(round(1 / FPS / env.dt))
    while env.data.time < DURATION - 1e-9 and not env.stats["crashed"]:
        for _ in range(steps):
            env.physics_step()
            if env.stats["crashed"]:
                break
        d = env.data
        c = env.true_com()
        look = c if look is None else 0.9 * look + 0.1 * c
        cam.lookat[:] = look
        rend.update_scene(d, cam)
        scn = rend.scene
        for p in path[::2]:
            if scn.ngeom < scn.maxgeom - 2:
                g = scn.geoms[scn.ngeom]
                mujoco.mjv_initGeom(g, mujoco.mjtGeom.mjGEOM_SPHERE, np.array([0.008, 0, 0]), p, np.eye(3).flatten(),
                                    np.array([0.1, 0.8, 0.2, 0.8], np.float32))
                scn.ngeom += 1
        draw_parcel(scn, d, env.hand, sched, poses)                            # the delivery box and its pedestals
        view = rend.render()

        E = np.asarray(env.est) if env.est else np.zeros((0, 8))
        if len(E):
            true_line.set_data(E[:, 0], E[:, 1])
            for k in SHOW:
                lines[k].set_data(E[:, 0], E[:, COL[k]])
        fig.canvas.draw()
        plot = np.asarray(fig.canvas.buffer_rgba())[:, :, :3]

        img = Image.new("RGB", (W, H), (20, 24, 32))
        dr = ImageDraw.Draw(img)
        dr.text((14, 6), "Load mass: analytic ground truth (4-joint kinematic chain + calibrated torques) vs our Bayesian estimate",
                fill=(255, 255, 255), font=font(20))
        dr.text((14, 36), f"{SCEN_NAMES[scen]}, {load:g} kg at the end effector. Realistic simulator: noise, wind, motor lag, "
                          "model errors. The controller flies on the analytic estimate.", fill=(255, 200, 140), font=font(14))
        dr.text((W - 14, 8), f"t = {d.time:5.2f} s", fill=(255, 255, 255), font=font(22), anchor="ra")
        img.paste(Image.fromarray(view), (0, TOP))
        img.paste(Image.fromarray(plot), (VW, TOP))
        dr.rectangle([0, TOP, VW, TOP + 26], fill=(15, 18, 24))
        dr.text((10, TOP + 5), "The parcel is picked up from one pedestal and set down on another. Green dots: the path to follow.", fill=(220, 220, 220), font=font(13))
        y0 = H - BOT + 8
        if len(E):
            last = E[-1]
            dr.text((14, y0), f"true load {last[1]:.3f} kg", fill=(235, 235, 235), font=font(16))
            for i, k in enumerate(SHOW):
                est = last[COL[k]]
                y = y0 + 26 * (i + 1)
                dr.rectangle([14, y + 4, 30, y + 20], fill=COLORS[k])
                dr.text((38, y + 2), f"{NAMES[k]}: {est:.3f} kg  (off by {1000 * (est - last[1]):+5.1f} g)", fill=(235, 235, 235), font=font(16))
        writer.append_data(np.asarray(img))
    writer.close()
    rend.close()
    plt.close(fig)
    return out, env.stats["crashed"]


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--scenario", choices=list(SCENARIOS), default="zigzag_grab")
    p.add_argument("--load", type=float, choices=LOADS, default=0.15)
    p.add_argument("--seed", type=int, default=200)
    a = p.parse_args()
    out, crashed = record(a.scenario, a.load, a.seed)
    print("video", out, "(crashed)" if crashed else "")
