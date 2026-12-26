"""
Publication figures for the final report and presentation (development results only). Static PNG (and SVG), light surface.
Palette: the validated reference categorical order (blue, orange, aqua, yellow, magenta; adjacent CVD dE >= 9.1), recessive grid,
direct value labels where slots fall below 3:1 contrast.

    python Code/paper/final_figures.py [names...]     -> Plots/figures_final/<name>.png / .svg
names: mass_latency, physics_vs_residual, robustness, downstream, benchmark, damping, architecture (default: all available)
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import compute_profile as CP  # noqa: E402

CP.limit_threads()
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

import harness as H  # noqa: E402

OUT = H.ROOT / "Plots" / "figures_final"
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"]
INK, INK2, MUTED, GRID, AXIS, SURF = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"
SEQ = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]


def style():
    plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 10, "axes.edgecolor": AXIS, "axes.labelcolor": INK2,
                         "xtick.color": MUTED, "ytick.color": MUTED, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
                         "axes.spines.top": False, "axes.spines.right": False, "figure.facecolor": SURF, "axes.facecolor": SURF,
                         "axes.titlesize": 11, "axes.titlecolor": INK, "legend.frameon": False, "savefig.dpi": 200,
                         "axes.axisbelow": True, "lines.linewidth": 2.0})


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.png", bbox_inches="tight")
    fig.savefig(OUT / f"{name}.svg", bbox_inches="tight")
    plt.close(fig)
    print("wrote", OUT / f"{name}.png")


def _table(md_path, header_start):
    """Rows of the first markdown table after a line starting with header_start."""
    lines = Path(md_path).read_text(encoding="utf-8").splitlines()
    i = next(k for k, l in enumerate(lines) if l.startswith(header_start))
    rows = []
    for l in lines[i + 1:]:
        if l.startswith("|") and not l.startswith("|---"):
            rows.append([c.strip() for c in l.strip("|").split("|")])
        elif rows and not l.startswith("|"):
            break
    return rows


def mass_latency():
    """Mass-estimation error vs estimation latency (horizon), physics vs direct vs residual learning, per initial prior."""
    J = json.loads((H.OUT / "grasp_ml_eval_accuracy.json").read_text())
    hs = [50, 100, 150, 200, 300]
    pri = [("p00", "No initial compensation"), ("p015", "Prior 0.15 kg"), ("p03", "Prior 0.3 kg"), ("p045", "Prior 0.45 kg")]
    names = [("physics", "Physics (vertical dynamics, batch LS)", SERIES[1]), ("ridge (direct)", "Direct ridge", SERIES[2]),
             ("residual ridge", "Residual ridge (physics + learned)", SERIES[0])]
    fig, axs = plt.subplots(1, 4, figsize=(13, 3.4), sharey=True)
    for ax, (pk, title) in zip(axs, pri):
        for key, lab, col in names:
            y = [1000 * J[f"{pk}_{h / 1000:g}"][key] for h in hs]
            ax.plot(hs, y, color=col, marker="o", ms=5, label=lab)
        ax.set_title(title, loc="left")
        ax.set_xlabel("Time after the grasp (ms)")
        ax.set_xticks(hs)
    axs[0].set_ylabel("Mean absolute error (g)")
    axs[0].legend(loc="upper right", fontsize=8.5)
    fig.suptitle("Payload mass estimation error vs estimation latency (880 test missions, seeds never trained)", x=0.01, ha="left",
                 color=INK, fontsize=12)
    fig.tight_layout()
    save(fig, "mass_error_vs_latency")


def physics_vs_residual():
    import grasp_ml as GM
    Dtr, Dte = GM.load("train30", "grasp_train"), GM.load("test", "grasp_test")
    kte, yte, P = GM.estimators(Dtr, Dte, 0.10)
    fig, axs = plt.subplots(1, 2, figsize=(9, 4), sharex=True, sharey=True)
    for ax, (key, lab, col) in zip(axs, (("vertical dynamics (physics)", "Physics estimate", SERIES[1]),
                                          ("residual ridge (physics + learned correction)", "Residual ridge", SERIES[0]))):
        p = P[key]
        jit = (np.random.default_rng(0).random(len(yte)) - 0.5) * 0.012
        ax.scatter(1000 * (yte + jit), 1000 * p, s=9, color=col, alpha=0.45, linewidths=0)
        ax.plot([0, 600], [0, 600], color=MUTED, lw=1, ls="--")
        ax.set_title(f"{lab}: MAE {1000 * np.mean(np.abs(p - yte)):.1f} g", loc="left")
        ax.set_xlabel("True parcel mass (g)")
    axs[0].set_ylabel("Estimate at 100 ms after the grasp (g)")
    fig.suptitle("Physics vs physics-informed residual learning (0.3 kg prior, 880 test missions)", x=0.01, ha="left", color=INK, fontsize=12)
    fig.tight_layout()
    save(fig, "physics_vs_residual")


def robustness():
    rows = _table(H.ROOT / "Plots" / "benchmark" / "grasp_ml_eval_robust.md", "## Horizon 100 ms")
    rows = [r for r in rows if r[0] in ("p03", "all four priors (pooled)") and r[0] != "Trained on"]
    sel = [("p03", "p03", "Nominal"), ("p03", "thrust errors +-10 %", "Thrust errors ±10 %"), ("p03", "noise x2 (p03)", "Sensor noise ×2"),
           ("p03", "unseen offset side5", "Offset 5 cm side"), ("p03", "unseen offset top", "Offset 5 cm up"),
           ("p03", "unseen offset outward", "Offset 5 cm outward"), ("p03", "latency +20 ms", "Actuation latency +20 ms"),
           ("p03", "p00", "Other prior (none), trained on 0.3 kg"), ("all four priors (pooled)", "p00", "Other prior (none), pooled training")]
    lab, res, phy = [], [], []
    for tr, te, nm in sel:
        r = next((x for x in rows if x[0] == tr and x[1] == te), None)
        if r is None:
            continue
        lab.append(nm); res.append(float(r[3])); phy.append(float(r[4]))
    y = np.arange(len(lab))[::-1]
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    ax.barh(y + 0.19, res, height=0.36, color=SERIES[0], label="Residual ridge")
    ax.barh(y - 0.19, phy, height=0.36, color=SERIES[1], label="Physics estimate")
    for yy, a, b in zip(y, res, phy):
        ax.text(a + 2, yy + 0.19, f"{a:.0f}", va="center", fontsize=8, color=INK2)
        ax.text(b + 2, yy - 0.19, f"{b:.0f}", va="center", fontsize=8, color=INK2)
    ax.set_yticks(y, lab)
    ax.set_xlabel("Mean absolute error at 100 ms (g)")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower right")
    ax.set_title("Robustness of the mass estimators (models frozen; development test seeds)", loc="left")
    fig.tight_layout()
    save(fig, "ml_robustness")


def downstream():
    rows = _table(H.ROOT / "Plots" / "benchmark" / "grasp_ml_eval_downstream.md", "## By parcel mass")
    masses = ["0.1 kg", "0.2 kg", "0.4 kg", "0.5 kg"]
    names = {"0.3 kg prior from the grasp, weighing from 5.6 s": "0.3 kg prior, then weighing (V4)",
             "physics estimate at 100 ms, then weighing": "Physics estimate at 100 ms",
             "learned (ridge) estimate at 100 ms, then weighing": "Learned estimate at 100 ms",
             "oracle: true mass at the grasp (reference only)": "True mass (oracle)", "V4 weighing only (no prior)": "Weighing only"}
    data = [(names.get(r[0], r[0]), [100 * int(c.split(" of ")[0]) / int(c.split(" of ")[1]) for c in r[1:5]]) for r in rows[1:]]
    x = np.arange(len(masses))
    w = 0.8 / len(data)
    fig, ax = plt.subplots(figsize=(10, 4))
    for i, (nm, v) in enumerate(data):
        bars = ax.bar(x - 0.4 + w * (i + 0.5), v, width=w * 0.92, color=SERIES[i % len(SERIES)], label=nm)
        for b, val in zip(bars, v):
            ax.text(b.get_x() + b.get_width() / 2, val + 1, f"{val:.0f}", ha="center", fontsize=7, color=INK2)
    ax.set_xticks(x, masses)
    ax.set_ylabel("Delivered (% of 560 missions)")
    ax.set_ylim(0, 105)
    ax.grid(axis="x", visible=False)
    ax.legend(ncol=3, fontsize=8, loc="lower left", bbox_to_anchor=(0, 1.02))
    ax.set_title("Downstream delivery with each source of the payload mass (development seeds 310-319)", loc="left", pad=34)
    fig.tight_layout()
    save(fig, "downstream_delivery")


def damping():
    J = json.loads((H.ROOT / "Plots" / "benchmark" / "damping_factorial_dev.json").read_text())
    names = {"v4": "V4 (ours)", "nf": "Neural-Fly", "l1": "L1", "indi": "INDI", "pidi": "PID + I", "nmpc": "NMPC + DOB (frozen)"}
    ks = list(names)
    y = np.arange(len(ks))[::-1]
    fig, ax = plt.subplots(figsize=(8, 3.8))
    for yy, k in zip(y, ks):
        a, b = J[k]["conv"]["d"], J[k]["adapt"]["d"]
        ax.plot([a, b], [yy, yy], color=AXIS, lw=2, zorder=1)
        ax.scatter([a], [yy], s=60, color=SERIES[1], zorder=2, edgecolors=SURF, linewidths=2, label="Tuned conventional damping" if k == "v4" else None)
        ax.scatter([b], [yy], s=60, color=SERIES[0], zorder=3, edgecolors=SURF, linewidths=2, label="Inertia-scaled damping" if k == "v4" else None)
        ax.text(max(a, b) + 3, yy, f"{a} → {b}  (+{J[k]['rescued']} / −{J[k]['lost']})", va="center", fontsize=8, color=INK2)
    ax.set_yticks(y, [names[k] for k in ks])
    ax.set_xlabel("Delivered (of 200 development missions)")
    ax.set_xlim(20, 200)
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower right", fontsize=8.5)
    ax.set_title("Arm damping transferability across flight controllers (development seeds 310-319)", loc="left")
    fig.tight_layout()
    save(fig, "damping_transferability")


def benchmark():
    md = H.ROOT / "Plots" / "benchmark" / "aqb_dev_s7.md"
    if not md.exists():
        print("benchmark: aqb_dev_s7.md missing")
        return
    lines = md.read_text(encoding="utf-8").splitlines()
    head = next(l for l in lines if l.startswith("| Ranking"))
    nine = next(l for l in lines if l.startswith("| nine controllers"))
    ctrls = [c.strip() for c in head.strip("|").split("|")[1:-1]]
    ranks = [float(c) for c in nine.strip("|").split("|")[1:-1]]
    order = np.argsort(ranks)
    fig, axs = plt.subplots(1, 2, figsize=(13, 4.6), gridspec_kw={"width_ratios": [1, 2.2]})
    ax = axs[0]
    yy = np.arange(len(order))[::-1]
    cols = [SERIES[0] if ctrls[i] == "V4" else AXIS for i in order]
    ax.barh(yy, [ranks[i] for i in order], color=cols, height=0.6)
    for y_, i in zip(yy, order):
        ax.text(ranks[i] + 0.08, y_, f"{ranks[i]:.2f}", va="center", fontsize=8, color=INK2)
    ax.set_yticks(yy, [ctrls[i] for i in order])
    ax.set_xlabel("Mean rank over 21 cells (1 = best)")
    ax.grid(axis="y", visible=False)
    ax.set_title("AdaptiveQuadBench, development seed 7", loc="left")
    # heatmap of median RMSE
    rows = [l for l in lines if l.startswith("| ") and " - " in l.split("|")[1]]
    cells = [r.strip("|").split("|")[0].strip() for r in rows]
    hdr = next(l for l in lines if l.startswith("| Cell"))
    cs = [c.strip() for c in hdr.strip("|").split("|")[1:]]
    M = np.array([[np.nan if v.strip() == "fail" else float(v) for v in r.strip("|").split("|")[1:]] for r in rows])
    keep = [j for j, c in enumerate(cs) if c in ctrls]
    M = M[:, keep]
    cs = [cs[j] for j in keep]
    ax = axs[1]
    from matplotlib.colors import LinearSegmentedColormap, LogNorm
    cmap = LinearSegmentedColormap.from_list("seq", SEQ)
    im = ax.imshow(M.T, aspect="auto", cmap=cmap, norm=LogNorm(vmin=0.003, vmax=1.0))
    for (i, j) in zip(*np.where(np.isnan(M.T))):        # failed cells (median trial beyond 5 m) are labelled, never left blank
        ax.add_patch(matplotlib.patches.Rectangle((j - 0.5, i - 0.5), 1, 1, facecolor=SURF, edgecolor=INK2, hatch="////", lw=0.5))
        ax.text(j, i, "fail", ha="center", va="center", fontsize=6.5, color=INK)
    ax.set_yticks(range(len(cs)), cs)
    ax.set_xticks(range(len(cells)), cells, rotation=70, ha="right", fontsize=7.5)
    ax.grid(False)
    cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01)
    cb.set_label("Median RMSE (m), log scale", color=INK2)
    ax.set_title("Median tracking RMSE per experiment and trajectory", loc="left")
    fig.tight_layout()
    save(fig, "benchmark_ranks_rmse")


def architecture():
    fig, ax = plt.subplots(figsize=(11, 5.2))
    ax.set_xlim(0, 11); ax.set_ylim(0, 5.6); ax.axis("off")

    def box(x, y, w, h, text, col, kind="ours"):
        ls = "-" if kind != "proposed" else "--"
        ax.add_patch(matplotlib.patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", facecolor=SURF,
                                                       edgecolor=col, linewidth=1.8, linestyle=ls))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=8.6, color=INK, wrap=True)

    def arrow(x0, y0, x1, y1):
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="-|>", color=INK2, lw=1.2))
    box(0.2, 4.2, 2.3, 0.9, "Onboard sensing\nIMU, encoders, servo torques\n(estimated state, ~10 ms)", MUTED)
    box(3.0, 4.2, 2.6, 0.9, "Momentum force (wind) observer\n+ feed-forward [Ruggiero et al.]", SERIES[1])
    box(3.0, 3.0, 2.6, 0.9, "Gust-adaptive attitude stiffness\n+ wind-aware heading", SERIES[1])
    box(6.1, 3.6, 2.4, 1.0, "Geometric SE(3) flight control\n+ position integral\n+ carry-only 0.4 g cap", SERIES[0])
    box(9.0, 3.6, 1.8, 1.0, "Rotors\n(lag, thrust error)", MUTED)
    box(3.0, 1.6, 2.6, 0.9, "Payload mass (V4):\n0.3 kg prior at the grasp,\narm-joint weighing from 5.6 s", SERIES[2])
    box(0.2, 1.6, 2.3, 0.9, "Rapid mass estimate at 100 ms\nphysics or residual ridge\n(Option A / B; not in V4)", SERIES[4], "proposed")
    box(6.1, 1.6, 2.4, 0.9, "Payload-aware reach\n+ inertia-scaled arm damping", SERIES[2])
    box(9.0, 1.6, 1.8, 0.9, "Arm servos", MUTED)
    arrow(2.5, 4.65, 3.0, 4.65); arrow(5.6, 4.65, 6.1, 4.3); arrow(5.6, 3.45, 6.1, 3.9); arrow(8.5, 4.1, 9.0, 4.1)
    arrow(2.5, 2.05, 3.0, 2.05); arrow(5.6, 2.05, 6.1, 2.05); arrow(8.5, 2.05, 9.0, 2.05); arrow(5.6, 2.45, 6.6, 3.6)
    arrow(1.35, 4.2, 1.35, 2.5)
    ax.text(0.2, 0.9, "Solid: V4 (frozen). Dashed: proposed ML / physics integration (Option A / B), evaluated in development only.\n"
            "Not in the architecture: torque disturbance observer (failed the heavy-parcel criterion), learned estimate "
            "fed to every mass-dependent component at once (lowered delivery).", fontsize=8, color=INK2, va="top")
    ax.set_title("V4 architecture and the proposed rapid-estimation integration", loc="left", fontsize=12)
    save(fig, "architecture")


def options():
    rows = _table(H.ROOT / "Plots" / "benchmark" / "grasp_ml_eval_options.md", "## By parcel mass")
    short = {"V4: 0.3 kg prior, then weighing": "V4 (0.3 kg prior, then weighing)",
             "Option B: physics estimate at 100 ms (reach waits for the weighing)": "B: physics, reach waits for weighing",
             "Option A: residual ridge at 100 ms (reach waits for the weighing)": "A: residual ridge, reach waits for weighing",
             "Option B': physics estimate, reach kept at the 0.3 kg pose all flight": "B': physics, reach held at 0.3 kg pose",
             "Option A': residual ridge, reach kept at the 0.3 kg pose all flight": "A': residual ridge, reach held at 0.3 kg pose"}
    masses = ["0.1 kg", "0.2 kg", "0.4 kg", "0.5 kg"]
    data = [(short.get(r[0], r[0]), [100 * int(c.split(" of ")[0]) / int(c.split(" of ")[1]) for c in r[1:5]]) for r in rows[1:]]
    x = np.arange(len(masses)); w = 0.8 / len(data)
    fig, ax = plt.subplots(figsize=(10.5, 4.2))
    for i, (nm, v) in enumerate(data):
        bars = ax.bar(x - 0.4 + w * (i + 0.5), v, width=w * 0.92, color=SERIES[i % len(SERIES)], label=nm)
        for b, val in zip(bars, v):
            ax.text(b.get_x() + b.get_width() / 2, val + 1, f"{val:.0f}", ha="center", fontsize=7, color=INK2)
    ax.set_xticks(x, masses); ax.set_ylim(0, 105); ax.set_ylabel("Delivered (% of 560 missions)")
    ax.grid(axis="x", visible=False)
    ax.legend(ncol=2, fontsize=8, loc="lower left", bbox_to_anchor=(0, 1.02))
    ax.set_title("Option A (residual ridge) vs Option B (physics) in the complete system (development seeds 310-319)", loc="left", pad=48)
    fig.tight_layout()
    save(fig, "ml_options_delivery")


ALL = {"options": options, "mass_latency": mass_latency, "physics_vs_residual": physics_vs_residual, "robustness": robustness, "downstream": downstream,
       "damping": damping, "benchmark": benchmark, "architecture": architecture}

if __name__ == "__main__":
    style()
    for n in (sys.argv[1:] or ALL):
        try:
            ALL[n]()
        except Exception as e:
            print(n, "failed:", e)
# Cups_Y1106
