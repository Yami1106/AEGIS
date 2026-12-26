"""AEGIS conceptual and illustrative figures (labelled CONCEPTUAL or as rendered model views; no experimental data).

    <aerial-contact python> Code/aegis/diagrams.py      # writes Plots/AEGIS/figures/fig01, fig02, fig03, fig15, fig24 (+ render PNGs)

fig01 architecture, fig02 robot geometry (MuJoCo render of Code/aerial_manipulator_custom_legs.xml + dimensions read from the XML and
extra_reach), fig03 information flow and rates (from the runtime manifest), fig15 heading-reference governor illustration (the exact
governor law of v4i_hooks._attach_wind_heading applied to a prescribed heading trace, no dynamics), fig24 outcome summary (numbers from
the registered results, copied from AEGIS_claims_vs_evidence.md).
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fig_common import AEGIS, FIG, GREY, GREY2, INK, INK2, L1C, NMPCC, ROOT, V4, plt, save, style, tag  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

sys.path.insert(0, str(ROOT / "Code"))


# ---------------------------------------------------------------- helpers
def box(ax, x, y, w, h, text, fc="white", ec=INK2, fs=7.5, bold=False, tc=INK):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.008,rounding_size=0.012", fc=fc, ec=ec, lw=1.1))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, fontweight="bold" if bold else None, color=tc, wrap=True)


def arrow(ax, p, q, col=INK2, text=None, fs=6.5, rad=0.0):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=9, color=col, lw=1.0, connectionstyle=f"arc3,rad={rad}"))
    if text:
        ax.text((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + 0.012, text, fontsize=fs, ha="center", color=INK2)


def canvas(w=7.2, h=4.6):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    return fig, ax


# ---------------------------------------------------------------- fig 1: architecture
def fig01():
    fig, ax = canvas(8.8, 5.6)
    ax.set_title("AEGIS architecture: physics-based payload-aware flight control (conceptual block diagram)", fontsize=10, fontweight="bold")
    tag(ax, "CONCEPTUAL  blocks = implemented components (equations verified against the code)")
    lt, fs = "#eaf1fb", 6.2
    C = [(0.005, 0.165), (0.215, 0.215), (0.48, 0.225), (0.755, 0.24)]          # (x, w) per column
    R = [0.74, 0.47, 0.20]                                                   # row bottoms
    H = 0.19

    def B(c, r, text, **k):
        box(ax, C[c][0], R[r], C[c][1], H, text, fs=k.pop("fs", fs), **k)
    B(0, 0, "Sensors\nIMU + gyro, encoders,\njoint-torque reading,\nmocap 100 Hz")
    B(0, 1, "State estimation\nKF position / velocity,\nIMU attitude, gyro;\nestimate 10 ms old")
    B(1, 0, "Payload identification\njoint-torque weighing\n(10 Hz) + temporary\n0.3 kg prior (5.0-5.6 s)", fc=lt)
    B(1, 1, "Wind estimation\nmomentum observer F_h;\ngust level from\n|F_h,xy| (2 s filter)", fc=lt)
    B(2, 0, "Payload-aware arm layer\nreach phi_max(m_hat),\nwrist 0.6 rad, inertia-\nscaled damping, planned\narm-momentum FF", fc=lt)
    B(2, 1, "Translational control\nposition loop on CoM,\nwind feed-forward,\nintegral, 0.40 g cap\nwhile carrying", fc=lt)
    B(2, 2, "Heading management\nwind-aware target\n(CoM upwind) + 60 deg\nheading-reference governor\n+ 45 deg/s rate limit", fc=AEGIS, ec=AEGIS, tc="white", bold=True)
    B(3, 0, "Arm servo torques\nK(q_d - q) + D(qd_d - qd)\n+ gravity(q; m_hat)", fc=lt)
    B(3, 1, "Attitude control (SE(3))\nJ_c-scaled gains,\ngust-adaptive bandwidth,\nheading integral", fc=lt)
    B(3, 2, "Rotor allocation\nroll / pitch first,\nyaw with remaining room\n(|M_z| <= 0.32 N m)", fc=lt)
    box(ax, 0.215, 0.015, 0.78, 0.12, "Plant (MuJoCo 3.16): quadrotor 1.05 kg + 4-joint arm 0.47 kg + parcel as attached mass; rotor lag 35 ms,\n"
        "thrust and yaw-drag errors, servo friction and torque-speed limit, Ornstein-Uhlenbeck gusts on the body", fc="#f4f3ef", fs=6.0)

    def mid(c):
        return C[c][0] + C[c][1] / 2

    def right(c):
        return C[c][0] + C[c][1]

    def yc(r):
        return R[r] + H / 2
    arrow(ax, (mid(0), R[0]), (mid(0), R[1] + H))
    arrow(ax, (right(0), yc(0)), (C[1][0], yc(0)))
    arrow(ax, (right(0), yc(1)), (C[1][0], yc(1)))
    arrow(ax, (right(1), yc(0)), (C[2][0], yc(0)), text="m_hat", fs=5.8)
    arrow(ax, (right(1), yc(1)), (C[2][0], yc(1)), text="F_h", fs=5.8)
    arrow(ax, (mid(1), R[1]), (C[2][0], yc(2)), rad=0.2)
    ax.text(mid(1) - 0.02, R[2] + 0.05, "F_h (1 s low-pass)", fontsize=5.8, color=INK2, ha="center")
    arrow(ax, (right(2), yc(0)), (C[3][0], yc(0)), text="q_d", fs=5.8)
    arrow(ax, (right(2), yc(1)), (C[3][0], yc(1)), text="f, b3_d", fs=5.8)
    arrow(ax, (right(2), yc(2) + 0.04), (C[3][0], R[1] + 0.03), text="b1_d", fs=5.8)
    arrow(ax, (mid(3), R[1]), (mid(3), R[2] + H), text="    M", fs=5.8)
    arrow(ax, (mid(3), R[2]), (mid(3), 0.135))
    arrow(ax, (0.215, 0.075), (mid(0), R[1]), rad=-0.3)
    ax.text(mid(2), R[2] - 0.035, "the only difference from canonical V4", ha="center", fontsize=6.2, color=AEGIS, fontweight="bold")
    ax.text(0.005, 0.40, "Light blue = established techniques\n(geometric control, momentum observer,\ncritical damping, reference governor)\n"
            "integrated for aerial transport.\nNo learning in the control loop.", fontsize=5.8, color=INK2, va="top")
    save(fig, "fig01_aegis_architecture")


# ---------------------------------------------------------------- fig 2: geometry (render + dimensions)
def render(phi=0.723, wrist=0.6, w=900, h=700, parcel=True, az=135, el=-12, dist=1.15):
    import mujoco
    xml = (ROOT / "Code" / "aerial_manipulator_custom_legs.xml").read_text(encoding="utf-8")
    if parcel:                                                # visual parcel at the gripper (density 0: the plant model is unchanged)
        xml = xml.replace('<geom name="finger_r"', '<geom name="parcel_vis" type="box" pos="0 0 -0.085" size="0.035 0.035 0.03" rgba="0.75 0.55 0.3 1" density="0" contype="0" conaffinity="0"/>\n              <geom name="finger_r"')
    m = mujoco.MjModel.from_xml_path(str(ROOT / "Code" / "aerial_manipulator_custom_legs.xml")) if not parcel else mujoco.MjModel.from_xml_string(xml.replace('file="', 'file="' + str(ROOT / "Code").replace("\\", "/") + "/"))
    m.vis.global_.offwidth, m.vis.global_.offheight = max(w, 640), max(h, 480)
    d = mujoco.MjData(m)
    d.qpos[2] = 1.2
    ja = {m.joint(n).qposadr[0]: v for n, v in (("q1", 0.0), ("q2", -phi), ("q3", 0.0), ("q4", wrist))}
    for a, v in ja.items():
        d.qpos[a] = v
    mujoco.mj_forward(m, d)
    cam = mujoco.MjvCamera()
    cam.lookat[:] = d.subtree_com[0] if False else np.array([0.08, 0.0, 1.08])
    cam.distance, cam.azimuth, cam.elevation = dist, az, el
    r = mujoco.Renderer(m, h, w)
    r.update_scene(d, camera=cam)
    return r.render()


def fig02():
    import extra_reach as ER
    img = render()
    plt.imsave(FIG / "render_aegis_carrying_pose.png", img)
    fig, axs = plt.subplots(1, 2, figsize=(7.4, 3.6), gridspec_kw=dict(width_ratios=[1.05, 1]))
    axs[0].imshow(img); axs[0].axis("off")
    axs[0].set_title("Simulation model (MuJoCo render), carrying pose", fontsize=9)
    axs[0].text(0.0, -0.04, "phi = phi_max(0.3 kg) = 0.72 rad, wrist +0.6 rad; parcel box drawn for illustration", transform=axs[0].transAxes, fontsize=6.3, color=INK2)
    ax = axs[1]
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_xlim(-0.25, 0.42); ax.set_ylim(-0.50, 0.12)
    ax.plot([-0.1, 0.1], [0, 0], color=INK, lw=4, solid_capstyle="round")
    for x in (-0.1, 0.1):
        ax.plot([x - 0.03, x + 0.03], [0.012, 0.012], color=INK2, lw=2)
    phi = ER.phi_max(0.3)
    p0 = np.array([0.0, -0.035]); p1 = p0 + [0, -0.05]
    L2, L3 = 0.16, 0.14
    d = np.array([np.sin(phi), -np.cos(phi)])
    p2 = p1 + L2 * d; p3 = p2 + L3 * d
    th = phi + 0.6
    p4 = p3 + 0.05 * np.array([np.sin(th), -np.cos(th)])
    pts = np.array([p0, p1, p2, p3, p4])
    ax.plot(pts[:, 0], pts[:, 1], "-o", color="#3a3f4b", lw=3, ms=5, mfc="#e6c21a", mec=INK)
    ax.add_patch(plt.Rectangle(p4 - [0.03, 0.03], 0.06, 0.05, color="#c08a4a", alpha=0.9))
    ax.annotate("", (0.1, 0.05), (-0.1, 0.05), arrowprops=dict(arrowstyle="<->", color=INK2, lw=0.8))
    ax.text(0, 0.06, "rotors at +-0.10 m (x, y)", ha="center", fontsize=6.5)
    ax.text(p1[0] - 0.02, (p0[1] + p1[1]) / 2, "q1 (yaw)\n0.05 m", ha="right", fontsize=6.3)
    ax.text(*(p1 + p2) / 2 + [0.02, 0.0], "q2 shoulder, 0.16 m", fontsize=6.3)
    ax.text(*(p2 + p3) / 2 + [0.02, 0.0], "q3 elbow, 0.14 m", fontsize=6.3)
    ax.text(*p4 + [0.04, -0.03], "q4 wrist + gripper\nparcel 0.2-0.4 kg", fontsize=6.3)
    ax.plot([0, 0], [0, -0.45], ls=":", color=GREY, lw=0.8)
    ax.text(0.01, -0.12, f"phi", fontsize=7, color=AEGIS)
    com = ER.com_offset(phi, 0.3)
    ax.annotate("", (com, -0.43), (0, -0.43), arrowprops=dict(arrowstyle="<->", color=AEGIS, lw=1))
    ax.text(com / 2, -0.47, f"CoM offset {100 * com:.0f} cm (= D_LIM)", ha="center", fontsize=6.3, color=AEGIS)
    ax.set_title("Geometry (side view, to scale)", fontsize=9)
    ax.text(0.15, -0.38, "masses: body 1.05 kg; links 0.12 / 0.15 / 0.10 /\nhand 0.10 kg (robot 1.52 kg)\nrotor limit 10 N each; yaw <= 0.32 N m\nservos 3 N m stall, 0 at 10 rad/s",
            fontsize=5.4, color=INK2, va="top")
    tag(axs[0], "CONCEPTUAL / MODEL VIEW  (dimensions from aerial_manipulator_custom_legs.xml, extra_reach.py)")
    save(fig, "fig02_aerial_manipulator_geometry")
    # title-slide renders (no flight; model views only)
    plt.imsave(FIG / "render_aegis_wide.png", render(w=1600, h=900, az=150, el=-10, dist=1.35))


# ---------------------------------------------------------------- fig 3: information flow and rates
def fig03():
    fig, ax = canvas(7.2, 5.0)
    ax.set_title("One AEGIS control step (500 Hz, dt = 2 ms): execution order and rates", fontsize=10, fontweight="bold")
    tag(ax, "CONCEPTUAL  order traced from the code (V4_internal_audit.md, section 1)")
    steps = [
        ("1", "Read estimate", "st = estimate buffer[0]: 10 ms old (KF p, v; IMU R; gyro; filtered encoders)", "#f4f3ef"),
        ("2", "Payload layer", "prior 0.3 kg on [5.0, 5.6) s, then weighing m_hat (10 Hz); wrist +0.6 rad at 5.6 s", "#eaf1fb"),
        ("3", "Heading reference", "low-pass F_h (1 s) -> wind-aware target -> 60 deg governor about psi -> 45 deg/s limit -> psi_cmd", "#d9e5f6"),
        ("4", "Gains", "J_c-scaled k_R, k_Omega; gust level -> wn in [4, 12] rad/s; inertia-scaled arm damping D_j", "#eaf1fb"),
        ("5", "Translational command", "a_cmd = a_d - F_h/m - k_i I_xy, horizontal total capped at 0.40 g while carrying", "#eaf1fb"),
        ("6", "Observer update", "F_h = k_obs (m v - p0 - integral(R e3 f_hat - m g e3 + F_h) dt), |F_h| <= 0.5 m g", "#eaf1fb"),
        ("7", "Geometric control", "f = A . R e3;  M = -k_R e_R - k_Om e_Om + Om x J_c Om + r_c x f e3 + momentum FF - heading integral", "#eaf1fb"),
        ("8", "Arm torques", "tau = K (q_d - q) + D (qd_d - qd) + g(q; m_hat), servo limit 3 N m -> 0 at 10 rad/s", "#eaf1fb"),
        ("9", "Allocation", "rotors for (f, M_x, M_y) first, yaw with the remaining room; 35 ms rotor lag (plant)", "#eaf1fb"),
        ("10", "Physics + sensors", "mj_step; IMU, encoders, torques; KF; mocap every 5 steps (100 Hz); weighing every 50 steps (10 Hz)", "#f4f3ef"),
    ]
    y0, hgt = 0.86, 0.072
    for i, (n, a, b, fc) in enumerate(steps):
        y = y0 - i * (hgt + 0.012)
        box(ax, 0.02, y, 0.05, hgt, n, fc=AEGIS if n == "3" else "white", tc="white" if n == "3" else INK, bold=True, fs=8)
        box(ax, 0.09, y, 0.20, hgt, a, fc=fc, bold=True, fs=7)
        ax.text(0.31, y + hgt / 2, b, va="center", fontsize=6.6)
        if i < len(steps) - 1:
            arrow(ax, (0.045, y), (0.045, y - 0.012))
    ax.text(0.31, 0.015, "Values from the previous step (2 ms old): M_full (damping), F_h (cap, heading), J (gust ratio). All verified negligible.",
            fontsize=6.3, color=INK2)
    save(fig, "fig03_information_flow")


# ---------------------------------------------------------------- fig 15: governor illustration
def _wd(a):
    return float(np.angle(np.exp(1j * a)))


def fig15():
    dt, T = 0.002, 6.0
    t = np.arange(0, T, dt)
    psi = np.radians(np.where(t < 1, 0, np.where(t < 2.2, 150 * (t - 1) / 1.2, 150 * np.exp(-(t - 2.2) / 1.1))))   # prescribed heading trace
    target, rate = 0.0, np.radians(45.0)
    out = {}
    for name, gov in (("strict", None), ("governor", np.radians(60.0))):
        c, cmd = 0.0, []
        for p in psi:
            tg = target if gov is None else _wd(p + float(np.clip(_wd(target - p), -gov, gov)))
            c = _wd(c + float(np.clip(_wd(tg - c), -rate * dt, rate * dt)))
            cmd.append(c)
        out[name] = np.degrees(np.unwrap(np.array(cmd)))
    fig, axs = plt.subplots(2, 1, figsize=(7.2, 4.4), sharex=True, gridspec_kw=dict(hspace=0.3))
    ax = axs[0]
    ax.plot(t, np.degrees(psi), color=INK, lw=1.8, label="heading psi (prescribed, e.g. a gust has turned the body)")
    ax.plot(t, out["strict"], color=V4, lw=1.8, ls="--", label="psi_cmd, strict reference (canonical V4)")
    ax.plot(t, out["governor"], color=AEGIS, lw=1.8, label="psi_cmd, 60 deg governor (AEGIS)")
    ax.axhline(0, color=GREY, lw=0.8, ls=":")
    ax.text(5.9, 3, "wind-aware target = 0 deg", ha="right", fontsize=6.5, color=INK2)
    ax.set_ylabel("deg"); ax.legend(fontsize=6.5, loc="upper right")
    ax.set_title("Reference law: target' = psi + clip(wrap(target - psi), -60 deg, +60 deg), then the 45 deg/s rate limit", fontsize=8.5)
    tag(ax, "CONCEPTUAL  the exact governor law applied to a prescribed heading trace (no dynamics, no data)")
    ax = axs[1]
    for name, col, ls in (("strict", V4, "--"), ("governor", AEGIS, "-")):
        e = np.degrees([_wd(a) for a in (psi - np.radians(out[name]))])
        ax.plot(t, np.abs(e), color=col, lw=1.8, ls=ls)
    ax.axhline(60, color=INK2, lw=0.8, ls=":")
    ax.set_ylabel("|psi - psi_cmd| (deg)"); ax.set_xlabel("time (s)")
    ax.set_title("Heading error the attitude loop acts on (drives the requested yaw moment, before saturation)", fontsize=8.5)
    ax.text(3.15, 128, "strict: error up to 150 deg -> saturated yaw demand, integral wind-up", fontsize=6.5, color=V4)
    ax.text(3.15, 95, "governor: the target stays within 60 deg of psi, so the full lost angle is never demanded back;\nthe command moves at <= 45 deg/s, so the error can exceed 60 deg while psi turns faster than that", fontsize=6.3, color=AEGIS)
    save(fig, "fig15_heading_governor_illustration")


# ---------------------------------------------------------------- fig 24: outcome summary
def fig24():
    rows = [
        ("RQ1  Reliability gain in strong gusts", "Supported", "AEGIS 75.1 % vs 43.0-62.4 % (ten tuned configurations), K, 1600 / 800 missions"),
        ("RQ2  Beats tuned competitors (intended use)", "Supported", "vs L1 +19.7 pp [+17.3, +22.1]; vs NMPC+shared +12.7 pp [+10.4, +15.1]; K9"),
        ("RQ3  Holds with shared mission layer", "Partially", "K: yes (+12.7 pp AEGIS, +6.6 pp V4). J broader setting: V4 vs NMPC (B) -0.6 pp [-5.9, +4.6], inconclusive"),
        ("RQ4  Gradual heading recovery helps", "Supported", "+6.1 pp [+4.8, +7.4] vs canonical V4 (K9); episodes 1054 -> 538 (development)"),
        ("RQ5  Reliable operating boundaries", "Estimated", "AEGIS w90 2.75 [2.64, 2.86] m/s, w95 2.34 [2.19, 2.48]; no advantage vs L1 at 0.2 kg"),
        ("RQ6  Learning-assisted mass estimation", "Supported*", "30 vs 95 g at 50 ms (pooled physics baseline); no downstream transport benefit"),
        ("Scope  General-purpose control (V4 port)", "Not claimed", "AdaptiveQuadBench: 6th of 9 on seeds 42 and 2026 (AEGIS not evaluated there)"),
    ]
    col = {"Supported": AEGIS, "Partially": "#8a5a00", "Estimated": "#3a6ea5", "Supported*": AEGIS, "Not claimed": INK2}
    fig, ax = canvas(7.6, 4.2)
    ax.set_title("AEGIS: research outcome summary (simulation; registered results)", fontsize=10, fontweight="bold")
    y = 0.86
    for q, v, e in rows:
        box(ax, 0.0, y - 0.09, 0.40, 0.095, q, fs=5.9, fc="#f7f7f5")
        box(ax, 0.41, y - 0.09, 0.11, 0.095, v, fc=col[v], ec=col[v], tc="white", bold=True, fs=6.6)
        ax.text(0.535, y - 0.0425, e, va="center", fontsize=5.9, wrap=True)
        y -= 0.115
    ax.text(0.01, 0.02, "* the physics baseline uses one calibration pooled over four mass priors (as registered); per-prior calibration "
            "narrows the gain to 5-8 g (development).", fontsize=6, color=INK2)
    save(fig, "fig24_outcome_summary")


def main():
    style()
    for f in (fig01, fig02, fig03, fig15, fig24):
        f()


if __name__ == "__main__":
    main()
# Cups_Y1106
