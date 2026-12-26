"""12-frame MuJoCo snapshot sequence and a 0.25x slow-motion video of a hard AEGIS zigzag corner (professor feedback, Dec 2026).

    <aerial-contact python> Code/aegis/feedback_snapshots.py [--check]      # -> ../Capstone_local_files/feedback_dec/

Mission (fixed rule, no hand-picking): Addendum K reserved primary set, AEGIS (K9 job), zigzag path, the hardest cell (0.40 kg, gust level
x3 = 4.14 m/s RMS), the lowest seed AEGIS delivered. Corner: the instant of the sharpest reference-heading change (largest |change in
path direction| over a 1 s window, 6-18 s). The flight is a deterministic replay of the registered job (same frozen configuration, seed,
perturbation and flight seed, built exactly as harness.fly builds it); the replay is checked sample-by-sample against the stored log
before anything is rendered. Fixed world camera for every frame (no camera motion). Rendering only; nothing is scored or changed.
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "Code" / "paper"), str(ROOT / "Code")]
import harness as H  # noqa: E402
import specialised_dev as SP  # noqa: E402
import addk_design as KD  # noqa: E402
import video as PVID  # noqa: E402   (paper/video.py -> proof_video -> research_video)

RV = PVID.RV
OUT = ROOT.parent / "Capstone_local_files" / "feedback_dec"
FEAT = OUT / "mission_features.json"
REC = HERE / "ieee_evidence" / "report_figures_cache.json"


def select():
    F = json.loads(FEAT.read_text(encoding="utf-8"))["V4-G"]
    rec = {(r["traj"], round(r["mass"], 3), r["wind"], r["seed"]): r for r in json.loads(REC.read_text(encoding="utf-8"))["V4-G"]}
    ok = sorted((r for r in F if r["traj"] == "zigzag" and abs(r["mass"] - 0.4) < 1e-9 and r["wind"] == 3.0
                 and r["max_tilt"] <= 100 and r["max_dist"] <= 1 and not r["floor"] and not r["blew"] and r["m5_g"] <= 0.5), key=lambda r: r["seed"])
    r = ok[0]
    f = rec[("zigzag", 0.4, 3.0, r["seed"])]["file"]
    with np.load(f, allow_pickle=False) as z:
        L = z["log"].astype(float)
    t = L[:, 0]
    xy = L[:, 4:6]
    v = np.gradient(xy, t, axis=0)
    psi = np.arctan2(v[:, 1], v[:, 0])
    sp = np.linalg.norm(v, axis=1)
    best, tc = 0.0, None
    for i in range(len(t)):
        if not 6.0 <= t[i] <= 18.0:
            continue
        a, b = np.searchsorted(t, t[i] - 0.5), np.searchsorted(t, t[i] + 0.5)
        if b >= len(t) or sp[a] < 0.2 or sp[b] < 0.2:
            continue
        d = abs(np.degrees(np.angle(np.exp(1j * (psi[b] - psi[a])))))
        if d > best:
            best, tc = d, float(t[i])
    return r, f, L, tc, best, len(ok)


def job_for(seed):
    for j in KD.whgov_jobs(SP.eval_specs()):
        if j[2] == "zigzag" and j[4] == seed and abs(j[7]["parcel_mass"] - 0.4) < 1e-9 and j[5] == 3.0:
            return j
    raise KeyError(seed)


def build(j):
    _, meth, traj, load, seed, wind, p, pert, _ = j
    H._restore_globals()
    env = H.METHODS[meth](traj, load, seed, wind, p)
    H.apply_perturbation(env, pert, H.flight_seed(traj, load, seed))
    env.CRASH_TILT, env.CRASH_DIST = 1e9, 1e9
    return env


def verify(j, L, t_end):
    env = build(j)
    rows = []
    while env.data.time < t_end - 1e-9:
        env.physics_step()
        if env.stats["n"] % H.EVERY == 0:
            r = env.log[-1]
            rows.append([r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[-1]])
    R = np.asarray(rows, np.float32).astype(float)              # the stored log is float32: compare at storage precision
    n = min(len(R), np.searchsorted(L[:, 0], t_end))
    return float(np.max(np.abs(R[:n] - L[:n, [0, 1, 2, 3, 4, 5, 6, 7]]))), n


CUR = {}


def make_env(variant, traj, load, seed, wind, settings):
    return build(CUR["job"]) if variant == "K:aegis" else _prev(variant, traj, load, seed, wind, settings)


_prev = RV.AD.make_env
RV.AD.make_env = make_env


def flight(w, h):
    j = CUR["job"]
    vm = RV.visual_model()
    vm.vis.global_.offwidth, vm.vis.global_.offheight = max(w, 1920), max(h, 1088)
    f = RV.Flight(variant="K:aegis", traj=j[2], load=0.4, seed=j[4], wind=j[5], w=w, h=h, vm=vm, name="AEGIS")
    f.env.CRASH_TILT, f.env.CRASH_DIST = 1e9, 1e9
    return f


def main():
    r, fpath, L, tc, dpsi, n_ok = select()
    j = job_for(r["seed"])
    CUR["job"] = j
    err, n = verify(j, L, tc + 2.5)
    print(f"mission seed {r['seed']} zigzag 0.4 kg x3; corner t = {tc:.2f} s, heading change {dpsi:.0f} deg in 1 s; replay max |diff| vs stored "
          f"log over {n} samples = {err:.3e}", flush=True)
    assert err < 1e-9, "replay is not bit-identical; refusing to render"
    i = int(np.searchsorted(L[:, 0], tc))
    centre = L[i, 1:4].copy()
    psi_in = np.degrees(np.arctan2(*(L[i, 5:3:-1] - L[max(i - 50, 0), 5:3:-1])))
    meta = dict(seed=r["seed"], traj="zigzag", mass_kg=0.4, gust_level=3.0, gust_rms_m_s=4.14, corner_t_s=tc, heading_change_deg_per_1s=dpsi,
                replay_max_abs_diff=err, replay_samples=n, delivered_missions_in_cell=n_ok, m5_g=r["m5_g"], max_tilt_deg=r["max_tilt"],
                max_dist_m=r["max_dist"], stored_file=Path(fpath).name)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "snapshot_mission.json").write_text(json.dumps(meta, indent=1, default=float), encoding="utf-8")
    if "--check" in sys.argv:
        return
    import imageio.v2 as iio
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from PIL import Image, ImageDraw, ImageFont
    win = (L[:, 0] >= tc - 2.0) & (L[:, 0] <= tc + 2.0)         # frame the whole manoeuvre: bounding box of the CoM path in the window
    lo, hi = L[win, 1:4].min(0), L[win, 1:4].max(0)
    centre = (lo + hi) / 2
    ext = float(np.max(hi[:2] - lo[:2]))
    cam = (psi_in + 90.0, -52.0, max(1.8, 1.15 * ext + 0.9))    # fixed: side-on to the incoming leg, looking down 52 deg
    meta.update(camera_azimuth_deg=cam[0], camera_elevation_deg=cam[1], camera_distance_m=cam[2], window_extent_m=ext)
    (OUT / "snapshot_mission.json").write_text(json.dumps(meta, indent=1, default=float), encoding="utf-8")
    # ---- 12 snapshots
    times = tc + np.linspace(-1.65, 1.65, 12)
    f = flight(1500, 1125)
    imgs = []
    for t in times:
        f.advance_to(float(t))
        f.look = centre.copy()
        imgs.append(f.render(cam[0], cam[1], cam[2], (0, 0, -0.15), smooth=0.0))
    f.close()
    for k, im in enumerate(imgs):
        Image.fromarray(im).save(OUT / f"snapshot_{k + 1:02d}_t{times[k]:.2f}s.png")
    plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Times", "STIXGeneral"], "font.size": 8, "pdf.fonttype": 42})
    fig, axs = plt.subplots(3, 4, figsize=(7.16, 4.05), gridspec_kw=dict(wspace=0.03, hspace=0.12))
    for ax, im, t in zip(axs.flat, imgs, times):
        ax.imshow(im); ax.set_xticks([]); ax.set_yticks([])
        for s in ax.spines.values():
            s.set_linewidth(0.4)
        ax.set_title(f"$t$ = {t:.2f} s", fontsize=7, pad=2)
    fig.savefig(OUT / "fig_F7_aegis_zigzag_corner_12_snapshots.pdf", dpi=600, bbox_inches="tight", pad_inches=0.02)
    fig.savefig(OUT / "fig_F7_aegis_zigzag_corner_12_snapshots.png", dpi=600, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    print("snapshots saved", flush=True)
    # ---- 0.25x slow-motion video of the same manoeuvre (same fixed camera)
    f = flight(1280, 720)
    t0, t1, fps, speed = tc - 2.0, tc + 2.0, 30, 0.25
    try:
        font = ImageFont.truetype("arial.ttf", 26)
        small = ImageFont.truetype("arial.ttf", 20)
    except OSError:
        font = small = ImageFont.load_default()
    wr = iio.get_writer(OUT / "aegis_zigzag_corner_0.25x_slowmo.mp4", fps=fps, codec="libx264", quality=8, macro_block_size=8, pixelformat="yuv420p")
    t = t0
    while t <= t1 + 1e-9:
        f.advance_to(t)
        f.look = centre.copy()
        img = Image.fromarray(f.render(cam[0], cam[1], cam[2], (0, 0, -0.15), smooth=0.0)).convert("RGB")
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([14, 14, 470, 58], 10, fill=(20, 22, 28))
        d.text((26, 22), f"t = {t:5.2f} s    0.25x slow motion", font=font, fill=(240, 240, 240))
        d.rounded_rectangle([14, 662, 1266, 704], 10, fill=(20, 22, 28))
        d.text((26, 672), f"AEGIS, reserved seed {r['seed']}: zigzag, 0.4 kg parcel, gusts 4.14 m/s RMS (delivered). Orange: parcel trail; green: path.",
               font=small, fill=(220, 220, 220))
        wr.append_data(np.asarray(img))
        t += speed / fps
    wr.close()
    f.close()
    print("video saved", flush=True)


if __name__ == "__main__":
    main()
# Cups_Y1106
