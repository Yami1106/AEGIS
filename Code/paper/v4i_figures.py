"""
Figures for the V4 internal-improvement study (Plots/v4_internal/*.png). Analysis only.
    python Code/paper/v4i_figures.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v4i_common as C  # noqa: E402
import v4i_analyze as A  # noqa: E402

S1, S2, S3 = "#2a78d6", "#eb6834", "#1baf7a"        # reference palette slots 1-3 (validated all-pairs)
INK, INK2, GRID, SURF = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.titlecolor": INK, "figure.facecolor": SURF, "axes.facecolor": SURF, "axes.grid": True, "grid.color": GRID,
                     "grid.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False})
OUT = C.PLOTS


def fig_momentum_noise():
    """Applied arm-momentum feed-forward vs its smooth ideal, per axis and load (Stage A V4, nominal, seeds 310-314, carrying phase)."""
    res = {}
    for l in C.LOADS3:
        app, ide = [], []
        for tr in C.TRAJS:
            for sd in C.SEEDS:
                X, z = A.load_instr(C.path_of("v4i/fail", "v4", "nominal", tr, l, sd))
                t = X["t"]
                w = (t > 7) & (t < min(t[-1], 18))
                if w.sum() < 1000:
                    continue
                R = A.quat_R(A.V(X, "qw", "qx", "qy", "qz"))
                Hp = A.V(X, "Hp_x", "Hp_y", "Hp_z")
                ideal = np.einsum("nji,nj->ni", R, A.ddt(A.lp(Hp, 20)))[w]
                app.append(np.std(A.V(X, "Mh_x", "Mh_y", "Mh_z")[w], 0))
                ide.append(np.std(ideal, 0))
        res[l] = (np.median(app, 0), np.median(ide, 0))
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.4), sharey=True)
    x = np.arange(len(C.LOADS3))
    for k, (ax, nm) in enumerate(zip(axes, ("Roll", "Pitch (arm plane)", "Yaw"))):
        a = [res[l][0][k] for l in C.LOADS3]
        b = [res[l][1][k] for l in C.LOADS3]
        ax.bar(x - 0.19, a, 0.36, color=S1, label="applied by V4", zorder=3)
        ax.bar(x + 0.19, b, 0.36, color=S2, label="smooth ideal (body-frame)", zorder=3)
        for xi, v in zip(x, a):
            ax.text(xi - 0.19, v + 0.001, f"{v:.3f}", ha="center", va="bottom", fontsize=8, color=INK2)
        for xi, v in zip(x, b):
            ax.text(xi + 0.19, v + 0.001, f"{v:.3f}", ha="center", va="bottom", fontsize=8, color=INK2)
        ax.set_xticks(x, [f"{l:g} kg" for l in C.LOADS3]); ax.set_title(nm, loc="left"); ax.grid(axis="x", visible=False)
    axes[0].set_ylabel("feed-forward moment, RMS (N m)")
    axes[0].legend(loc="upper left", fontsize=8)
    fig.suptitle("Arm-momentum feed-forward: roll and yaw parts are mostly attitude-estimate noise", x=0.01, ha="left", color=INK)
    fig.tight_layout(); fig.savefig(OUT / "fig_momentum_ff_noise.png", dpi=140); plt.close(fig)


def fig_heading():
    X, z = A.load_instr(C.path_of("v4i/fail", "v4", "nominal", "line", 0.5, 314))
    t = X["t"]
    psi = np.degrees(np.arctan2(2 * (X["qw"] * X["qz"] + X["qx"] * X["qy"]), 1 - 2 * (X["qy"] ** 2 + X["qz"] ** 2)))
    clip = (np.abs(X["Mfin_z"] - X["Mach_z"]) > 1e-3).astype(float)
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 4.6), sharex=True, gridspec_kw=dict(height_ratios=(2, 1)))
    psi = psi.copy(); psi[1:][np.abs(np.diff(psi)) > 180] = np.nan        # break the line at the +-180 deg wrap
    a1.plot(t, psi, color=S1, lw=1.5, label="heading (true)")
    a1.plot(t, np.degrees(X["psi_cmd"]), color=S2, lw=1.5, label="commanded heading (wind-aware)")
    a1.set_ylabel("deg"); a1.set_ylim(-190, 190); a1.legend(loc="lower left", fontsize=8)
    a1.axvline(5.0, color=INK2, lw=0.8, ls=":"); a1.text(5.05, 170, "grasp", color=INK2, fontsize=8)
    a1.set_title("V4, 0.5 kg, line, seed 314, strong gusts: the heading is lost after the grasp", loc="left")
    k = np.ones(250) / 250
    a2.plot(t, np.convolve(clip, k, mode="same") * 100, color=S1, lw=1.5)
    a2.set_ylabel("yaw request\nclipped (%)"); a2.set_xlabel("time (s)"); a2.set_ylim(0, 100)
    a2.set_xlim(3, min(t[-1], 12))
    fig.tight_layout(); fig.savefig(OUT / "fig_heading_loss.png", dpi=140); plt.close(fig)


def fig_failures():
    F = json.loads((OUT / "phase13_failures.json").read_text())
    from collections import Counter
    cats = Counter(f["category"] for f in F)
    order = [c for c, _ in cats.most_common()]
    heavy = Counter(f["category"] for f in F if f["load"] == 0.5)
    fig, ax = plt.subplots(figsize=(8, 3.8))
    y = np.arange(len(order))[::-1]
    tot = [cats[c] for c in order]
    hv = [heavy.get(c, 0) for c in order]
    ax.barh(y, tot, 0.6, color=S1, label="all parcels", zorder=3)
    ax.barh(y, hv, 0.6, color=S2, label="of which 0.5 kg", zorder=3)
    for yi, v in zip(y, tot):
        ax.text(v + 0.3, yi, str(v), va="center", fontsize=8, color=INK2)
    ax.set_yticks(y, [c.replace("_", " ") for c in order]); ax.set_xlabel("failed missions (first failure event)")
    ax.grid(axis="y", visible=False); ax.legend(loc="lower right", fontsize=8)
    ax.set_title(f"V4 first failure events ({len(F)} of 120 not delivered, seeds 310-314)", loc="left", fontsize=10)
    fig.tight_layout(); fig.savefig(OUT / "fig_failure_categories.png", dpi=140); plt.close(fig)


def fig_results():
    p = OUT / "v4_improvement_results.json"
    if not p.exists():
        return
    R = json.loads(p.read_text())
    Rac = json.loads((OUT / "v4_improvement_results_ac.json").read_text()) if (OUT / "v4_improvement_results_ac.json").exists() else {}
    keys = [k for k in ("M1", "M2", "M3") if k in R]
    fig, ax = plt.subplots(figsize=(8.5, 3.4))
    for i, k in enumerate(keys):
        for dy, src, col, nm in ((-0.13, R, S1, "genesis_env, 150 missions"), (0.13, Rac, S2, "aerial-contact (archive), 120 missions")):
            if k not in src:
                continue
            d, lo, hi = src[k]["boot"]
            ax.errorbar(d, i + dy, xerr=[[d - lo], [hi - d]], fmt="o", color=col, ms=6, capsize=3, lw=1.5, label=nm if i == 0 else None)
            ax.text(max(hi, 0) + 0.4, i + dy, f"{src[k]['d']} vs {src[k]['d_ref']} (+{src[k]['wins']} / -{src[k]['losses']})", va="center", fontsize=7.5, color=INK2)
    ax.axvline(0, color=INK2, lw=0.8)
    ax.set_xlim(-11, 13)
    ax.set_yticks(range(len(keys)), keys); ax.invert_yaxis(); ax.set_xlabel("delivered, candidate - V4 (pp, 95 % cluster bootstrap)")
    ax.legend(fontsize=8, loc="center left")
    ax.set_title("Paired development evaluation (seeds 310-314), two interpreters", loc="left", fontsize=10)
    fig.tight_layout(); fig.savefig(OUT / "fig_candidate_delivery.png", dpi=140); plt.close(fig)


def fig_decomp(env="genesis"):
    p = OUT / f"decomp_{env}.json"
    if not p.exists():
        return
    R = json.loads(p.read_text())
    arms = ("neither", "wrist_only", "prior_only", "both")
    lab = {"neither": "neither", "wrist_only": "wrist 0.6 rad only", "prior_only": "0.3 kg prior only", "both": "both (V4)"}
    fig, ax = plt.subplots(figsize=(8, 3.4))
    x = np.arange(3)
    cols = {"neither": "#b8b7b2", "wrist_only": S3, "prior_only": S2, "both": S1}
    n = R["n"] // 3
    for i, a in enumerate(arms):
        v = [R["delivered"][a][k] for k in ("0.1", "0.3", "0.5")]
        b = ax.bar(x + (i - 1.5) * 0.2, v, 0.18, color=cols[a], label=lab[a], zorder=3)
        ax.bar_label(b, fontsize=7, color=INK2)
    ax.set_xticks(x, ["0.1 kg", "0.3 kg", "0.5 kg"]); ax.set_ylabel(f"delivered (of {n})"); ax.grid(axis="x", visible=False)
    ax.legend(fontsize=8, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.12))
    ax.set_title(f"prior03_w decomposition: the 0.3 kg prior carries the protection ({env})", loc="left", fontsize=10)
    fig.tight_layout(); fig.savefig(OUT / f"fig_decomp_{env}.png", dpi=140); plt.close(fig)


if __name__ == "__main__":
    fig_decomp("genesis"); fig_decomp("ac")
    fig_momentum_noise(); fig_heading(); fig_failures(); fig_results()
# Cups_Y1106
