"""Publication figures for the 6-8 page IEEE two-column AEGIS report -> Plots/AEGIS/AEGIS_Final_Report_Figures.zip (figures/ only).

    <aerial-contact python> Code/aegis/report_figures.py [--no-stills]

Data: registered result files and the stored flight files only (nothing new is flown or tuned):
  * Addendum K reserved-seed flights through the frozen loader `addk_analysis.load_k` (job-list hashes asserted there), plus the stored
    logs of those same files for failure causes and the representative matched mission;
  * registered JSON: Plots/envelope/addendum_K_analysis.json, Plots/benchmark/addendum_J_results.json, aqb_summary_s2026.json;
  * development reports for the optional mass-estimation figure; the stored heading-replication flights (development) for heading error.
Simulation screenshots: static MuJoCo model renders, and stills replayed from a stored deterministic development flight
(render_place_videos.py, seed 351; replay only, no new condition). Canonical V4 is excluded from the comparison plots; it appears only in
the heading-recovery figure, labelled as the strict-reference ablation. Competitors are labelled "(adapted)": our re-implementations
inside the shared robot stack, tuned with an equal budget.
"""
import json
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Patch  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "Code" / "paper"), str(ROOT / "Code")]
OUT = ROOT.parent / "Capstone_local_files" / "report_figures_staging" / "figures"
ZIP = ROOT / "Plots" / "AEGIS" / "AEGIS_Final_Report_Figures.zip"
CACHE = HERE / "ieee_evidence" / "report_figures_cache.json"
LOCAL = ROOT.parent / "Capstone_local_files"

# ---------------------------------------------------------------- style (IEEE: 3.5 in column, 7.16 in page, 8 pt text)
COL, PAGE = 3.5, 7.16
plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "Times", "STIXGeneral"], "mathtext.fontset": "stix",
    "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8, "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 6.5,
    "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6, "xtick.major.size": 2.5, "ytick.major.size": 2.5,
    "lines.linewidth": 1.2, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#e3e3e3",
    "grid.linewidth": 0.5, "axes.axisbelow": True, "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
    "pdf.fonttype": 42, "ps.fonttype": 42, "legend.frameon": False, "savefig.bbox": "tight", "savefig.pad_inches": 0.02})
INK, INK2, LGREY = "#1a1a1a", "#555555", "#bdbdbd"
AEGIS_C = "#0B3C8C"
FAM = {"NMPC": "#009E73", "L1": "#E69F00", "INDI": "#CC79A7", "NF": "#882255", "PID": "#7F7F7F"}
CONF = [  # registered name, short label, family, shared?
    ("V4-G", "AEGIS", None, False),
    ("NMPC + DOB (tuned) + prior03_w", "NMPC-DOB (adapted) + shared", "NMPC", True),
    ("NMPC + DOB (tuned)", "NMPC-DOB (adapted)", "NMPC", False),
    ("L1 (tuned) + prior03_w", "L1 (adapted) + shared", "L1", True),
    ("L1 (tuned)", "L1 (adapted)", "L1", False),
    ("INDI (tuned) + prior03_w", "INDI (adapted) + shared", "INDI", True),
    ("INDI (tuned)", "INDI (adapted)", "INDI", False),
    ("Neural-Fly (tuned) + prior03_w", "Neural-Fly (adapted) + shared", "NF", True),
    ("Neural-Fly (tuned)", "Neural-Fly (adapted)", "NF", False),
    ("PID + I (tuned) + prior03_w", "PID+I (adapted) + shared", "PID", True),
    ("PID + I (tuned)", "PID+I (adapted)", "PID", False)]
LAB = {c[0]: c[1] for c in CONF}
COLOR = {c[0]: (AEGIS_C if c[2] is None else FAM[c[2]]) for c in CONF}
SHARED = {c[0]: c[3] for c in CONF}
GUST = {1.5: 2.07, 2.0: 2.76, 2.5: 3.45, 3.0: 4.14}
NOTE = "adapted = our re-implementation in the shared robot stack, equal tuning budget; shared = + our mass handling"

K = json.loads((ROOT / "Plots/envelope/addendum_K_analysis.json").read_text(encoding="utf-8"))
JR = json.loads((ROOT / "Plots/benchmark/addendum_J_results.json").read_text(encoding="utf-8"))


def save(fig, name, png=False):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.pdf")
    if png:
        fig.savefig(OUT / f"{name}.png", dpi=600)
    import os
    if os.environ.get("FIG_PREVIEW"):                        # review copies only (never zipped)
        Path(os.environ["FIG_PREVIEW"]).mkdir(parents=True, exist_ok=True)
        fig.savefig(Path(os.environ["FIG_PREVIEW"]) / f"{name}.png", dpi=170)
    plt.close(fig)
    print("saved", name, flush=True)


def wilson(k, n, z=1.959964):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return 100 * (c - h), 100 * (c + h)


def bar_style(name):
    return dict(color=COLOR[name], alpha=0.55 if SHARED[name] else 1.0, hatch="////" if SHARED[name] else None,
                edgecolor=COLOR[name] if SHARED[name] else "none", linewidth=0.4)


# ---------------------------------------------------------------- data (frozen loader + stored logs), cached
def collect():
    if CACHE.exists():
        return json.loads(CACHE.read_text(encoding="utf-8"))
    import addk_analysis as KA
    files = {}
    orig = KA._row

    def row(f, name, m, seed, is_v4):
        r = orig(f, name, m, seed, is_v4)
        r["file"] = str(f)
        return r
    KA._row = row
    rows = KA.load_k()
    KA._row = orig
    rec = {}
    for name, R in rows.items():
        out = []
        for r in R:
            if r["set"] != "primary" or r.get("cond", "none") != "none":
                continue
            cause = "delivered" if r["d"] else ("exceeded" if r["c"] else None)
            if cause is None:                                    # not completed: which registered rule fired first
                with np.load(r["file"], allow_pickle=False) as z:
                    L = z["log"].astype(float)
                    floor_t, blew = float(z["floor_t"]), bool(z["blew_up"])
                dist = np.linalg.norm(L[:, 1:4] - L[:, 4:7], axis=1)
                t_d = L[np.argmax(dist > 1.0), 0] if (dist > 1.0).any() else np.inf
                t_t = L[np.argmax(L[:, 7] > 100.0), 0] if (L[:, 7] > 100.0).any() else np.inf
                t_f = floor_t if np.isfinite(floor_t) else np.inf
                t_b = L[-1, 0] if blew else np.inf
                cause = ["corridor", "tilt", "floor", "blowup"][int(np.argmin([t_d, t_t, t_f, t_b]))]
            out.append(dict(traj=r["traj"], mass=float(r["mass"]), wind=float(r["wind"]), seed=int(r["seed"]), d=bool(r["d"]),
                            c=bool(r["c"]), rmse=(float(r["rmse"]) if r["c"] and r["rmse"] is not None else None), cause=cause,
                            file=r["file"]))
        rec[name] = out
    CACHE.write_text(json.dumps(rec), encoding="utf-8")
    return rec


# ---------------------------------------------------------------- figures
def fig_geometry():
    import extra_reach as ER
    fig, ax = plt.subplots(figsize=(COL, 2.75))
    ax.set_aspect("equal"); ax.axis("off"); ax.grid(False)
    ax.set_xlim(-0.16, 0.36); ax.set_ylim(-0.58, 0.10)
    ax.plot([-0.1, 0.1], [0, 0], color=INK, lw=3.2, solid_capstyle="round")
    for x in (-0.1, 0.1):
        ax.plot([x - 0.035, x + 0.035], [0.012, 0.012], color=INK2, lw=1.6)
    phi = ER.phi_max(0.3)
    p0 = np.array([0.0, -0.035]); p1 = p0 + [0, -0.05]
    d = np.array([np.sin(phi), -np.cos(phi)])
    p2 = p1 + 0.16 * d; p3 = p2 + 0.14 * d
    th = phi + 0.6
    p4 = p3 + 0.05 * np.array([np.sin(th), -np.cos(th)])
    pts = np.array([p0, p1, p2, p3, p4])
    ax.plot(pts[:, 0], pts[:, 1], "-o", color="#3a3f4b", lw=2.2, ms=3.5, mfc="#e6c21a", mec=INK, mew=0.5)
    ax.add_patch(plt.Rectangle(p4 - [0.028, 0.03], 0.056, 0.045, color="#c08a4a"))
    ax.annotate("", (0.1, 0.055), (-0.1, 0.055), arrowprops=dict(arrowstyle="<->", color=INK2, lw=0.6))
    ax.text(0, 0.064, "rotors at $\\pm$0.10 m", ha="center", fontsize=7)
    ax.text(p1[0] - 0.012, (p0[1] + p1[1]) / 2, "$q_1$ yaw, 0.05 m", ha="right", va="center", fontsize=6.5)
    ax.text(*(p1 + p2) / 2 + [0.015, 0.005], "$q_2$ shoulder, 0.16 m", fontsize=6.5)
    ax.text(*(p2 + p3) / 2 + [0.015, 0.005], "$q_3$ elbow, 0.14 m", fontsize=6.5)
    ax.text(*p4 + [0.035, -0.02], "$q_4$ wrist + gripper\nparcel 0.2–0.4 kg", fontsize=6.5)
    ax.plot([0, 0], [0, -0.46], ls=":", color=LGREY, lw=0.7)
    ax.text(0.008, -0.14, "$\\phi$", fontsize=8, color=AEGIS_C)
    com = ER.com_offset(phi, 0.3)
    ax.annotate("", (com, -0.44), (0, -0.44), arrowprops=dict(arrowstyle="<->", color=AEGIS_C, lw=0.8))
    ax.text(com / 2, -0.485, f"CoM offset {100 * com:.0f} cm ($D_{{\\lim}}$)", ha="center", fontsize=6.5, color=AEGIS_C)
    ax.text(0.195, -0.415, "body 1.05 kg; arm 0.47 kg\nrobot $M_r$ = 1.52 kg\nrotor limit 10 N each\n$|M_z| \\leq$ 0.32 N$\\,$m\nservo 3 N$\\,$m stall",
            fontsize=6.3, color=INK2, va="top")
    save(fig, "fig01_aerial_manipulator_geometry_side_view")


def screenshots(stills=True):
    from diagrams import render
    OUT.mkdir(parents=True, exist_ok=True)
    plt.imsave(OUT / "fig02a_sim_model_render_carrying_pose.png", render(w=2400, h=1800, dist=1.15))
    plt.imsave(OUT / "fig02b_sim_model_render_wide.png", render(w=3200, h=1800, az=150, el=-10, dist=1.35))
    print("saved model renders", flush=True)
    if not stills:
        return
    import render_place_videos as RP
    key = ("aegis", "zigzag", 0.3, 351, 2.5)
    RP.RELEASE[key] = True                                  # AEGIS delivered this registered 20 s mission (render_videos.py record)
    vm = RP.RV.visual_model()
    vm.vis.global_.offwidth, vm.vis.global_.offheight = 2400, 1600   # high-resolution stills
    f = RP.PlaceFlight(variant="X:aegis", traj="zigzag", load=0.3, seed=351, wind=2.5, w=2400, h=1600, vm=vm, name="AEGIS",
                       outcome=dict(d=True, ft=None, tex=None, why=None))
    for t, nm, cam in ((5.05, "fig02c_sim_still_pickup", (130, -20, 1.6, (0, 0, -0.15))),
                       (12.0, "fig02d_sim_still_transport_in_gusts", (130, -18, 1.9, (0, 0, -0.1))),
                       (24.6, "fig02e_sim_still_placement", (130, -20, 1.7, (0, 0, -0.2)))):
        f.advance_to(t)
        img = f.render(*cam, smooth=1.0)                     # camera centred on the robot at this instant (no smoothing lag)
        plt.imsave(OUT / f"{nm}.png", img)
        print("saved", nm, flush=True)
    f.close()


def _box(ax, x, y, w, h, text, fc="white", ec=INK2, tc=INK, bold=False, fs=6.4):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.004,rounding_size=0.01", fc=fc, ec=ec, lw=0.7))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=tc, fontweight="bold" if bold else None, linespacing=1.15)


def _arr(ax, p, q, text=None, rad=0.0):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=6, color=INK2, lw=0.6, connectionstyle=f"arc3,rad={rad}"))
    if text:
        ax.text((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + 0.018, text, fontsize=6, ha="center", color=INK2)


def fig_architecture():
    fig, ax = plt.subplots(figsize=(PAGE, 2.75))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off"); ax.grid(False)
    lt = "#e9eff8"
    C = [(0.03, 0.13), (0.19, 0.18), (0.41, 0.20), (0.665, 0.19), (0.89, 0.11)]
    R, H = [0.74, 0.46, 0.18], 0.23

    def B(c, r, t, **k):
        _box(ax, C[c][0], R[r], C[c][1], H, t, **k)
    B(0, 0, "Sensors\nIMU, gyro, encoders,\njoint torques,\nmocap 100 Hz")
    B(0, 1, "State estimation\nKalman filter,\nestimate 10 ms old")
    B(1, 0, "Payload identification\njoint-torque weighing\n$\\hat m$ (10 Hz); 0.3 kg\nprior, 5.0–5.6 s", fc=lt)
    B(1, 1, "Wind estimation\nmomentum observer $\\hat{\\mathbf{F}}$;\ngust level $\\gamma$", fc=lt)
    B(2, 0, "Payload-aware arm layer\nreach $\\phi_{\\max}(\\hat m)$, inertia-scaled\ndamping, planned\narm-momentum feed-forward", fc=lt)
    B(2, 1, "Translational control\nCoM position loop, wind\nfeed-forward $-\\hat{\\mathbf{F}}/m$, integral,\n0.40 g limit while carrying", fc=lt)
    B(2, 2, "Heading management\nwind-aware target\n+ 60° reference governor\n+ 45°/s rate limit", fc=AEGIS_C, ec=AEGIS_C, tc="white", bold=True, fs=6.2)
    B(3, 0, "Arm servo torques\n$K(q_d-q)+D(\\dot q_d-\\dot q)$\n$+\\,g(q;\\hat m)$", fc=lt)
    B(3, 1, "Attitude control (SE(3))\n$J_c$-scaled gains, gust-\nadaptive bandwidth,\nheading integral", fc=lt)
    B(3, 2, "Rotor allocation\nroll/pitch first,\nyaw with remaining room\n($|M_z|\\leq$ 0.32 N m)", fc=lt)
    _box(ax, C[4][0], 0.25, C[4][1], 0.5, "Plant\n(MuJoCo)\nquadrotor\n+ 4-joint arm\n+ parcel;\ngusts on\nthe body", fc="#f4f3ef", fs=6.2)
    mid = lambda c: C[c][0] + C[c][1] / 2          # noqa: E731
    rt = lambda c: C[c][0] + C[c][1]               # noqa: E731
    yc = lambda r: R[r] + H / 2                    # noqa: E731
    _arr(ax, (mid(0), R[0]), (mid(0), R[1] + H))
    _arr(ax, (rt(0), yc(0)), (C[1][0], yc(0)))
    _arr(ax, (rt(0), yc(1)), (C[1][0], yc(1)))
    _arr(ax, (rt(1), yc(0)), (C[2][0], yc(0)), "$\\hat m$")
    _arr(ax, (rt(1), yc(1)), (C[2][0], yc(1)), "$\\hat{\\mathbf{F}}$")
    _arr(ax, (mid(1), R[1]), (C[2][0], yc(2)), rad=0.25)
    _arr(ax, (rt(2), yc(0)), (C[3][0], yc(0)), "$q_d$")
    _arr(ax, (rt(2), yc(1)), (C[3][0], yc(1)))
    ax.text((rt(2) + C[3][0]) / 2, yc(1) + 0.025, "$f$", fontsize=6, ha="center", color=INK2)
    _arr(ax, (rt(2), yc(2)), (C[3][0], R[1] + 0.03))
    ax.text(rt(2) + 0.005, yc(2) + 0.08, "$\\psi_{\\mathrm{cmd}}$", fontsize=6, color=INK2)
    _arr(ax, (mid(3), R[1]), (mid(3), R[2] + H))
    ax.text(mid(3) + 0.008, (R[1] + R[2] + H) / 2, "$\\mathbf{M}$", fontsize=6, color=INK2, va="center")
    _arr(ax, (rt(3), yc(2)), (C[4][0], 0.35))
    _arr(ax, (rt(3), yc(0)), (C[4][0], 0.65))
    # measurement feedback: plant -> sensors, routed along the bottom and the left edge
    xb, yb = C[4][0] + C[4][1] / 2, 0.035
    ax.plot([xb, xb, 0.012, 0.012], [0.25, yb, yb, yc(0)], color=INK2, lw=0.6)
    _arr(ax, (0.012, yc(0)), (C[0][0], yc(0)))
    ax.text(0.5, yb + 0.012, "measurements", fontsize=6, ha="center", color=INK2)
    ax.text(mid(2), R[2] - 0.04, "only change from the strict-reference controller", ha="center", fontsize=6, color=AEGIS_C)
    ax.legend(handles=[Patch(fc=lt, ec=INK2, lw=0.6, label="established technique, integrated for transport"),
                       Patch(fc=AEGIS_C, label="AEGIS addition (gradual heading recovery)")], loc="upper left",
              bbox_to_anchor=(0.03, 0.40), fontsize=6)
    save(fig, "fig03_aegis_controller_architecture")


def _wd(a):
    return float(np.angle(np.exp(1j * a)))


def fig_heading():
    fig, axs = plt.subplots(1, 2, figsize=(PAGE, 2.15), gridspec_kw=dict(wspace=0.28))
    # (a) the exact governor law on a prescribed heading trace (no dynamics)
    dt = 0.002
    t = np.arange(0, 6, dt)
    psi = np.radians(np.where(t < 1, 0, np.where(t < 2.2, 150 * (t - 1) / 1.2, 150 * np.exp(-(t - 2.2) / 1.1))))
    out = {}
    for name, gov in (("strict", None), ("gov", np.radians(60.0))):
        c, cmd = 0.0, []
        for p in psi:
            tg = 0.0 if gov is None else _wd(p + float(np.clip(_wd(0.0 - p), -gov, gov)))
            c = _wd(c + float(np.clip(_wd(tg - c), -np.radians(45) * dt, np.radians(45) * dt)))
            cmd.append(c)
        out[name] = np.degrees(np.unwrap(np.array(cmd)))
    ax = axs[0]
    ax.plot(t, np.degrees(psi), color=INK, lw=1.2, label="heading $\\psi$ (gust turns the body)")
    ax.plot(t, out["strict"], color=LGREY, lw=1.2, ls="--", label="$\\psi_{\\mathrm{cmd}}$, strict reference")
    ax.plot(t, out["gov"], color=AEGIS_C, lw=1.4, label="$\\psi_{\\mathrm{cmd}}$, 60° governor (AEGIS)")
    ax.set_xlabel("Time (s)"); ax.set_ylabel("Heading (°)")
    ax.set_title("(a) Governor law (conceptual, no dynamics)", loc="left")
    ax.legend(loc="upper right", fontsize=6)
    # (b) heading error in a stored development flight (heading replication)
    hrep = LOCAL / "paper" / "v4i_ac" / "hrep"
    ax = axs[1]
    for f, col, ls, lab in ((hrep / "ours_whgov_nominal_w2_line_0.4kg_seed369.npz", AEGIS_C, "-", "AEGIS"),
                            (hrep / "ours_v4_nominal_w2_line_0.4kg_seed369.npz", "#8c8c8c", "--", "strict reference (ablation)")):
        with np.load(f, allow_pickle=False) as z:
            L = z["v4i_log"].astype(float)
            cols = [str(c) for c in z["v4i_cols"]]
        qw, qx, qy, qz = (L[:, cols.index(k)] for k in ("qw", "qx", "qy", "qz"))
        yaw = np.arctan2(2 * (qw * qz + qx * qy), 1 - 2 * (qy * qy + qz * qz))
        err = np.degrees(np.angle(np.exp(1j * (yaw - L[:, cols.index("psi_cmd")]))))
        ax.plot(L[:, 0], np.abs(err), color=col, ls=ls, lw=1.1 if ls == "--" else 1.3, label=lab)
    ax.axhline(60, color=INK2, lw=0.6, ls=":")
    ax.axvline(5.0, color=INK2, lw=0.5, ls=":")
    ax.text(5.15, 0.04, "grasp", fontsize=6, color=INK2, transform=ax.get_xaxis_transform(), va="bottom")
    ax.set_xlabel("Time (s)"); ax.set_ylabel("$|\\psi-\\psi_{\\mathrm{cmd}}|$ (°)")
    ax.set_title("(b) Heading error, development flight (0.4 kg, 2.76 m/s RMS)", loc="left")
    ax.legend(loc="upper right", fontsize=6, title="replication: heading-loss episodes 1054 → 538", title_fontsize=6)
    ax.set_ylim(0, 105)
    save(fig, "fig04_gradual_heading_recovery")


def _primary_counts(rec):
    out = {}
    for name in LAB:
        R = rec[name]
        out[name] = (sum(r["d"] for r in R), len(R))
    return out


def fig_delivery(rec):
    cnt = _primary_counts(rec)
    order = sorted(LAB, key=lambda n: cnt[n][0] / cnt[n][1])
    fig, ax = plt.subplots(figsize=(COL, 2.9))
    for i, n in enumerate(order):
        d, N = cnt[n]
        lo, hi = wilson(d, N)
        ax.barh(i, 100 * d / N, height=0.7, **bar_style(n))
        ax.errorbar(100 * d / N, i, xerr=[[100 * d / N - lo], [hi - 100 * d / N]], color=INK, capsize=1.5, lw=0.6)
        ax.text(hi + 1.0, i, f"{100 * d / N:.1f}% ({d}/{N})", va="center", fontsize=6.2, fontweight="bold" if n == "V4-G" else None)
    ax.set_yticks(range(len(order)), [LAB[n] for n in order])
    for tl, n in zip(ax.get_yticklabels(), order):
        if n == "V4-G":
            tl.set_fontweight("bold"); tl.set_color(AEGIS_C)
    ax.set_xlim(0, 100); ax.set_xlabel("Missions delivered (%), 95% Wilson interval")
    ax.grid(axis="y", visible=False)
    save(fig, "fig05_delivery_success_all_configurations")


def fig_forest():
    rows = []
    for fam in ("F3", "F4"):
        for v in K["K9"][fam].values():
            rows.append((v["comparator"], v["diff"], v["ci"][0], v["ci"][1], v["holm"], v["n"], v["treat_delivered"], v["comp_delivered"]))
    rows.sort(key=lambda r: r[1])
    fig, ax = plt.subplots(figsize=(COL, 2.8))
    for i, (c, dd, lo, hi, p, n, a, b) in enumerate(rows):
        ax.plot([lo, hi], [i, i], color=COLOR[c], lw=1.4, alpha=0.6 if SHARED[c] else 1)
        ax.plot(dd, i, "o" if n == 1600 else "s", color=COLOR[c], ms=4, mfc="white" if SHARED[c] else COLOR[c], mew=1.0)
        ax.text(36.5, i, f"{dd:+.1f} [{lo:+.1f}, {hi:+.1f}]", va="center", fontsize=6)
    ax.set_yticks(range(len(rows)), [LAB[r[0]] for r in rows])
    ax.axvline(0, color=INK2, lw=0.6); ax.axvline(5, color=INK2, lw=0.5, ls=":")
    ax.set_xlim(-2, 36); ax.set_xlabel("AEGIS minus competitor, delivered (percentage points)")
    ax.grid(axis="y", visible=False)
    ax.text(36.5, len(rows) - 0.3, "diff [95% CI]", fontsize=6, fontweight="bold", va="bottom")
    ax.legend(handles=[Line2D([], [], marker="o", ls="", color=INK, ms=4, label="1600 matched missions (Holm 2)"),
                       Line2D([], [], marker="s", ls="", color=INK, ms=4, label="800 matched missions (Holm 8)")],
              loc="upper left", fontsize=5.8)
    save(fig, "fig06_paired_delivery_differences_95ci")


def _by(rec, name, key):
    acc = defaultdict(lambda: [0, 0])
    for r in rec[name]:
        acc[r[key]][0] += int(r["d"]); acc[r[key]][1] += 1
    return dict(sorted(acc.items()))


def _lines(ax, rec, key, xmap):
    for name in LAB:
        a = _by(rec, name, key)
        xs = [xmap(k) for k in a]
        ys = [100 * d / n for d, n in a.values()]
        if name == "V4-G":
            lo, hi = zip(*[wilson(d, n) for d, n in a.values()])
            ax.fill_between(xs, lo, hi, color=AEGIS_C, alpha=0.15, lw=0)
            ax.plot(xs, ys, "-o", color=AEGIS_C, lw=1.8, ms=3.5, zorder=5)
        else:
            ax.plot(xs, ys, ("--" if SHARED[name] else "-"), marker=("o" if not SHARED[name] else None), ms=2.5, color=COLOR[name],
                    lw=0.9, alpha=0.75 if SHARED[name] else 1)


def _family_legend(ax, loc):
    h = [Line2D([], [], color=AEGIS_C, lw=1.8, marker="o", ms=3, label="AEGIS (95% band)")]
    h += [Line2D([], [], color=FAM[f], lw=0.9, label=l) for f, l in (("NMPC", "NMPC-DOB"), ("L1", "L1"), ("INDI", "INDI"), ("NF", "Neural-Fly"), ("PID", "PID+I"))]
    h += [Line2D([], [], color=INK2, lw=0.9, label="adapted, complete"), Line2D([], [], color=INK2, lw=0.9, ls="--", label="adapted + shared")]
    ax.legend(handles=h, loc=loc, fontsize=5.6, ncol=2, handlelength=1.6, columnspacing=0.8)


def fig_wind(rec):
    fig, ax = plt.subplots(figsize=(COL, 2.3))
    _lines(ax, rec, "wind", lambda k: GUST[k])
    ax.set_xlabel("Horizontal gust intensity, RMS (m/s)"); ax.set_ylabel("Missions delivered (%)")
    ax.set_ylim(0, 102); ax.set_xticks(list(GUST.values()))
    _family_legend(ax, "lower left")
    save(fig, "fig07_delivery_vs_wind_intensity")


def fig_mass(rec):
    fig, ax = plt.subplots(figsize=(COL, 2.3))
    _lines(ax, rec, "mass", lambda k: k)
    ax.set_xlabel("Parcel mass (kg)"); ax.set_ylabel("Missions delivered (%)")
    ax.set_ylim(0, 102); ax.set_xticks([0.2, 0.25, 0.3, 0.35, 0.4])
    _family_legend(ax, "lower left")
    save(fig, "fig08_delivery_vs_payload_mass")


def fig_traj(rec):
    names = list(LAB)
    fig, ax = plt.subplots(figsize=(COL, 3.1))
    for i, n in enumerate(names):
        for tr, off, alpha in (("line", -0.19, 1.0), ("zigzag", 0.19, 0.45)):
            a = _by(rec, n, "traj")[tr]
            st = bar_style(n)
            st["alpha"] = alpha * (0.6 if SHARED[n] else 1.0)
            v = 100 * a[0] / a[1]
            ax.barh(i + off, v, height=0.36, **st)
            ax.text(v + 0.8, i + off, f"{v:.0f}", va="center", fontsize=5.6)
    ax.set_yticks(range(len(names)), [LAB[n] for n in names]); ax.invert_yaxis()
    for tl, n in zip(ax.get_yticklabels(), names):
        if n == "V4-G":
            tl.set_fontweight("bold"); tl.set_color(AEGIS_C)
    ax.set_xlim(0, 100); ax.set_xlabel("Missions delivered (%)"); ax.grid(axis="y", visible=False)
    ax.legend(handles=[Patch(fc=INK2, label="line, 0.25 m/s (upper bar)"), Patch(fc=INK2, alpha=0.45, label="zigzag, mean 0.74 m/s (lower bar)")],
              loc="upper center", bbox_to_anchor=(0.35, -0.13), ncol=2, fontsize=5.8)
    save(fig, "fig09_delivery_by_trajectory")


def fig_rmse(rec):
    names = list(LAB)
    data = [[r["rmse"] for r in rec[n] if r["rmse"] is not None] for n in names]
    fig, ax = plt.subplots(figsize=(COL, 2.9))
    bp = ax.boxplot(data, orientation="horizontal", widths=0.6, showfliers=False, patch_artist=True, whis=(5, 95))
    for patch, n in zip(bp["boxes"], names):
        patch.set_facecolor(COLOR[n]); patch.set_alpha(0.45 if SHARED[n] else 0.85); patch.set_edgecolor(COLOR[n]); patch.set_linewidth(0.6)
    for k in ("whiskers", "caps"):
        for l in bp[k]:
            l.set_color(INK2); l.set_linewidth(0.6)
    for l in bp["medians"]:
        l.set_color(INK); l.set_linewidth(1.0)
    for i, (n, dd) in enumerate(zip(names, data), 1):
        ax.text(max(np.percentile(dd, 95), 0) + 1.5, i, f"{np.median(dd):.1f} (n={len(dd)})", va="center", fontsize=5.8)
    ax.set_yticks(range(1, len(names) + 1), [LAB[n] for n in names])
    ax.invert_yaxis()
    ax.set_xlabel("Tracking RMSE, completed missions (cm)")
    ax.set_xlim(0, 52); ax.grid(axis="y", visible=False)
    save(fig, "fig10_tracking_rmse_comparison")


def fig_failures(rec):
    names = list(LAB)
    cats = [("delivered", "Delivered", AEGIS_C, None), ("exceeded", "Completed, payload acceleration > 0.5 g (50 ms)", "#E69F00", None),
            ("corridor", "Left the 1 m corridor", "#9e9e9e", None), ("tilt", "Tilt > 100°", "#D55E00", None),
            ("floor", "Floor contact", "#5a1d0b", None), ("blowup", "Numerical blow-up", "#000000", None)]
    fig, ax = plt.subplots(figsize=(COL, 2.9))
    for i, n in enumerate(names):
        R = rec[n]
        left = 0.0
        for key, lab, col, _ in cats:
            v = 100 * sum(r["cause"] == key for r in R) / len(R)
            if v > 0:
                ax.barh(i, v, left=left, color=col, height=0.7, edgecolor="white", linewidth=0.3)
                if v >= 7:
                    ax.text(left + v / 2, i, f"{v:.0f}", ha="center", va="center", fontsize=5.6, color="white")
            left += v
    ax.set_yticks(range(len(names)), [LAB[n] for n in names]); ax.invert_yaxis()
    ax.set_xlim(0, 100); ax.set_xlabel("Share of missions (%)"); ax.grid(visible=False)
    present = [c for c in cats if any(r["cause"] == c[0] for n in names for r in rec[n])]
    ax.legend(handles=[Patch(fc=c[2], label=c[1]) for c in present], loc="upper center", bbox_to_anchor=(0.4, -0.16), ncol=2, fontsize=5.8)
    save(fig, "fig11_mission_completion_and_failure_distribution")


def fig_representative(rec):
    a = {(r["traj"], r["mass"], r["wind"], r["seed"]): r for r in rec["V4-G"]}
    b = {(r["traj"], r["mass"], r["wind"], r["seed"]): r for r in rec["L1 (tuned)"]}
    keys = sorted(k for k in a if k in b and k[0] == "line" and abs(k[1] - 0.3) < 1e-9 and k[2] == 2.5 and a[k]["d"] and not b[k]["d"])
    k = keys[0]
    logs = {}
    for name, r in (("V4-G", a[k]), ("L1 (tuned)", b[k])):
        with np.load(r["file"], allow_pickle=False) as z:
            logs[name] = (z["log"].astype(float), float(z["fmax"]))
    fig = plt.figure(figsize=(PAGE, 3.3))
    gs = fig.add_gridspec(2, 3, height_ratios=[0.85, 1.0], hspace=0.62, wspace=0.32)
    axp = fig.add_subplot(gs[0, :])
    axe, axa, axr = (fig.add_subplot(gs[1, i]) for i in range(3))
    for name, (L, fmax) in logs.items():
        col, lw = (AEGIS_C, 1.4) if name == "V4-G" else (FAM["L1"], 1.1)
        lab = LAB[name] + (" — delivered" if name == "V4-G" else f" — {b[k]['cause'].replace('exceeded', 'payload threshold exceeded').replace('corridor', 'left 1 m corridor')}")
        axp.plot(L[:, 1], L[:, 2], color=col, lw=lw, label=lab)
        err = 100 * np.linalg.norm(L[:, 1:4] - L[:, 4:7], axis=1)
        axe.plot(L[:, 0], err, color=col, lw=0.9)
        m = L[:, 0] >= 5.0
        axa.plot(L[m, 0], L[m, 9] / 9.81, color=col, lw=0.7)
        axr.plot(L[:, 0], 100 * L[:, 8], color=col, lw=0.7)
    Lr = logs["V4-G"][0]
    axp.plot(Lr[:, 4], Lr[:, 5], color=INK, lw=0.8, ls="--", label="reference path")
    axp.set_xlabel("$x$ (m)"); axp.set_ylabel("$y$ (m)")
    axp.set_xlim(-0.2, 5.4); axp.set_ylim(-0.6, 0.9); axp.set_aspect("equal")
    axp.legend(loc="upper left", fontsize=5.8, ncol=3)
    axp.set_title(f"(a) Top view, reserved seed {k[3]}: line, 0.3 kg, 3.45 m/s RMS", loc="left", fontsize=7)
    axe.axhline(100, color=INK2, lw=0.6, ls=":"); axe.set_ylabel("Error (cm)"); axe.set_ylim(0, 150)
    axe.set_title("(b) Tracking error (1 m corridor dotted)", loc="left", fontsize=7)
    axa.axhline(0.5, color="#D55E00", lw=0.6, ls=":"); axa.set_ylabel("Accel. (g)")
    axa.set_title("(c) Payload acceleration (0.5 g threshold dotted)", loc="left", fontsize=7)
    axr.axhline(100, color=INK2, lw=0.6, ls=":"); axr.set_ylabel("Thrust (%)"); axr.set_ylim(30, 105)
    axr.set_title("(d) Busiest rotor (% of 10 N limit)", loc="left", fontsize=7)
    axe.set_title("(b) Tracking error (1 m corridor dotted)", loc="left", fontsize=7)
    axa.set_title("(c) Payload acceleration (0.5 g dotted)", loc="left", fontsize=7)
    for ax in (axe, axa, axr):
        ax.set_xlim(0, 20); ax.set_xlabel("Time (s)")
    save(fig, "fig12_representative_matched_flight_aegis_vs_l1")
    return k


def fig_mass_estimation():
    import re
    txt = (ROOT / "Plots/benchmark/grasp_ml.md").read_text(encoding="utf-8")
    tab = defaultdict(dict)
    for line in txt.splitlines():
        m = re.match(r"^\| (\d+) ms \| (.+?) \| (\d+) \|", line)
        if m:
            tab[m.group(2)][int(m.group(1))] = int(m.group(3))
    fig, axs = plt.subplots(1, 3, figsize=(PAGE, 2.05), gridspec_kw=dict(wspace=0.45, width_ratios=[1.25, 1, 1]))
    ax = axs[0]
    for key, lab, col, ls in (("conventional vertical dynamics (thrust vs vertical acceleration, batch LS, calibrated)", "physics (vertical dynamics)", INK2, "-"),
                              ("ridge regression", "ridge regression", AEGIS_C, "-"),
                              ("small MLP (2 x 64, 5-net bootstrap ensemble)", "MLP 2×64 ensemble", "#CC79A7", "--"),
                              ("prior 0.3 kg (fixed assumption)", "0.3 kg prior", LGREY, ":")):
        h = sorted(tab[key])
        ax.plot(h, [tab[key][x] for x in h], ls=ls, marker="o", ms=2.5, color=col, label=lab)
    ax.set_xlabel("Time after grasp (ms)"); ax.set_ylabel("Mean absolute error (g)")
    ax.set_title("(a) Development (880 missions)", loc="left"); ax.legend(fontsize=5.6); ax.set_ylim(0, 145)
    ax = axs[1]
    h4 = JR["HJ4"]
    xs = np.arange(2)
    for j, (k, lab, col) in enumerate((("mae_physics_g", "physics, pooled calib.", INK2), ("mae_ridge_g", "residual ridge", AEGIS_C))):
        ax.bar(xs + (j - 0.5) * 0.36, [h4["50ms"][k], h4["100ms"][k]], width=0.34, color=col, label=lab)
    for i, hk in enumerate(("50ms", "100ms")):
        ax.text(i, h4[hk]["mae_physics_g"] + 3, f"{h4[hk]['diff_g']:.0f} g\n[{h4[hk]['ci95_g'][0]:.0f}, {h4[hk]['ci95_g'][1]:.0f}]", ha="center", fontsize=5.6)
    ax.set_xticks(xs, ["50 ms", "100 ms"]); ax.set_ylabel("Mean absolute error (g)"); ax.set_ylim(0, 150)
    ax.set_title("(b) Independent (3200 flights)", loc="left"); ax.legend(fontsize=5.6, loc="upper right"); ax.grid(axis="x", visible=False)
    ax = axs[2]
    vals = [("0.3 kg prior\n(AEGIS rule)", 1963, AEGIS_C), ("residual\nridge", 1749, "#CC79A7"), ("physics\nestimate", 1727, INK2), ("true mass\n(oracle)", 1610, LGREY)]
    ax.bar(range(4), [100 * v / 2240 for _, v, _ in vals], color=[c for *_, c in vals], width=0.65)
    for i, (_, v, _) in enumerate(vals):
        ax.text(i, 100 * v / 2240 + 1, f"{100 * v / 2240:.0f}%", ha="center", fontsize=5.8)
    ax.set_xticks(range(4), [l for l, *_ in vals], fontsize=5.6); ax.set_ylim(0, 100); ax.set_ylabel("Delivered (%)")
    ax.set_title("(c) In-loop use (development, 2240)", loc="left"); ax.grid(axis="x", visible=False)
    save(fig, "fig13_optional_learning_mass_estimation")


def fig_aqb():
    s42 = json.loads((LOCAL / "adaptivequadbench/results/summary_s42.json").read_text(encoding="utf-8"))["rank"]
    s26 = json.loads((ROOT / "Plots/benchmark/aqb_summary_s2026.json").read_text(encoding="utf-8"))["rank"]
    names = {"geo": "Geometric", "geo-a": "Geometric adaptive", "l1geo": "L1 geometric", "indi-a": "Adaptive INDI", "xadap": "Extreme Adaptation",
             "mpc": "MPC", "l1mpc": "L1-MPC", "ours_v1": "Our earlier controller (port)", "ours_v4": "Our flight core (port; not AEGIS)"}
    order = sorted(s26, key=lambda k: s26[k])
    fig, ax = plt.subplots(figsize=(COL, 2.3))
    for i, k in enumerate(order):
        col = AEGIS_C if k == "ours_v4" else (INK2 if k == "ours_v1" else LGREY)
        ax.plot([s42[k], s26[k]], [i, i], color=LGREY, lw=0.8)
        ax.plot(s42[k], i, "s", color=col, ms=3.5, mfc="white", mew=0.8)
        ax.plot(s26[k], i, "o", color=col, ms=4)
    ax.set_yticks(range(len(order)), [names[k] for k in order]); ax.invert_yaxis()
    ax.set_xlim(1, 9); ax.invert_xaxis(); ax.set_xlabel("Mean rank over 21 cells (1 = best)")
    ax.grid(axis="y", visible=False)
    ax.legend(handles=[Line2D([], [], marker="o", ls="", color=INK2, ms=4, label="seed 2026 (held out)"),
                       Line2D([], [], marker="s", ls="", color=INK2, mfc="white", ms=3.5, label="seed 42")], loc="upper left", fontsize=5.8)
    save(fig, "fig14_optional_adaptivequadbench_ranking")


def main():
    rec = collect()
    cnt = _primary_counts(rec)
    reg = {"V4-G": 1201, "L1 (tuned)": 886, "NMPC + DOB (tuned) + prior03_w": 998}
    for n, v in reg.items():
        assert cnt[n][0] == v, (n, cnt[n], v)                 # identical to the registered analysis
    fig_geometry()
    screenshots(stills="--no-stills" not in sys.argv)
    fig_architecture()
    fig_heading()
    fig_delivery(rec)
    fig_forest()
    fig_wind(rec); fig_mass(rec); fig_traj(rec)
    fig_rmse(rec)
    fig_failures(rec)
    k = fig_representative(rec)
    print("representative mission:", k)
    fig_mass_estimation()
    fig_aqb()
    ZIP.parent.mkdir(parents=True, exist_ok=True)
    if ZIP.exists():
        ZIP.unlink()
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(OUT.glob("*")):
            if p.suffix in (".pdf", ".png"):
                z.write(p, Path("figures") / p.name)
    print(ZIP, round(ZIP.stat().st_size / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
# Cups_Y1106
