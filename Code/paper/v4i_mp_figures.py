"""
Publication figures for the medium-payload study (Plots/medium_payload/*.png). Analysis only.
    python Code/paper/v4i_mp_figures.py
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

OUT = C.H.ROOT / "Plots" / "medium_payload"
S1, S2, S3 = "#2a78d6", "#eb6834", "#1baf7a"
GREY, INK, INK2, GRID, SURF = "#b8b7b2", "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
plt.rcParams.update({"font.size": 10, "font.family": "DejaVu Sans", "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.titlecolor": INK, "figure.facecolor": SURF, "axes.facecolor": SURF, "axes.grid": True,
                     "grid.color": GRID, "grid.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
                     "savefig.dpi": 200})
LABEL = {"heading_loss": "Heading loss (yaw saturated)", "path_end_braking": "Path-end reference stop", "limiter_saturated_translation":
         "Acceleration cap saturated", "body_rotation": "Body rotation (no heading loss)", "reach_or_mass_transition": "Reach / mass transition",
         "pickup_transient": "Pickup transient", "rotor_saturation": "Roll / pitch rotor saturation", "arm_induced": "Arm-induced",
         "translation_horizontal": "Horizontal translation", "translation_vertical": "Vertical translation", "unresolved": "Unresolved"}


def fig_mechanisms():
    F = json.loads((OUT / "medium_payload_failures.json").read_text())
    E = json.loads((OUT / "extreme_wind_diagnosis_02_04.json").read_text())["verdicts"]
    mc = F["mechanism_counts"]
    order = sorted(mc, key=lambda k: -mc[k])
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.5, 3.9), gridspec_kw=dict(width_ratios=(1.15, 1)))
    y = np.arange(len(order))[::-1]
    loads = ("0.2", "0.3", "0.4")
    cols = {"0.2": "#9ec3ef", "0.3": S1, "0.4": "#1d4f8f"}
    left = np.zeros(len(order))
    for L in loads:
        v = np.array([F["by_load"].get(L, {}).get(k, 0) for k in order], float)
        a.barh(y, v, 0.62, left=left, color=cols[L], label=f"{L} kg", zorder=3, edgecolor=SURF, linewidth=1.5)
        left += v
    for yi, k in zip(y, order):
        a.text(left[order.index(k)] + 0.4, yi, f"{mc[k]}", va="center", fontsize=9, color=INK2)
    a.set_yticks(y, [LABEL.get(k, k) for k in order]); a.grid(axis="y", visible=False)
    a.set_xlabel(f"first-failure mechanism, canonical V4 ({F['n_failed']} failures in {F['n_missions']} missions)")
    a.legend(loc="lower right", fontsize=8, title="parcel", title_fontsize=8)
    a.set_title("A  Medium parcels (0.2-0.4 kg), all conditions", loc="left", fontsize=10)
    groups = [("Heading lost,\nyaw demand feasible", sum(v for k, v in E.items() if k.startswith("recoverable: heading")), S1),
              ("Other, unclear\n(pickup, translation, rotation)", sum(v for k, v in E.items() if k.startswith("recoverable / unclear")), "#9ec3ef"),
              ("Acceleration cap\n(design trade)", sum(v for k, v in E.items() if k.startswith("limiter")), S2),
              ("Yaw authority\nexceeded", sum(v for k, v in E.items() if "yaw moment above" in k), INK2),
              ("Roll / pitch / thrust\ninfeasible", sum(v for k, v in E.items() if "roll / pitch" in k), GREY)]
    tot = sum(g[1] for g in groups)
    yb = np.arange(len(groups))[::-1]
    b.barh(yb, [g[1] for g in groups], 0.62, color=[g[2] for g in groups], zorder=3)
    for yi, g in zip(yb, groups):
        b.text(g[1] + 0.3, yi, f"{g[1]} ({100 * g[1] / tot:.0f} %)", va="center", fontsize=9, color=INK2)
    b.set_yticks(yb, [g[0] for g in groups]); b.grid(axis="y", visible=False); b.set_xlim(0, max(g[1] for g in groups) * 1.35)
    b.set_xlabel(f"failures at gusts x3, 0.2-0.4 kg ({tot} of 50 missions)")
    b.set_title("B  Gusts x3: recoverable vs authority-limited", loc="left", fontsize=10)
    fig.tight_layout()
    fig.savefig(OUT / "fig_failure_mechanisms.png"); fig.savefig(OUT / "fig_failure_mechanisms.pdf"); plt.close(fig)


def fig_heading():
    R = json.loads((OUT / "heading_recovery_results.json").read_text())
    Rr = json.loads((OUT / "heading_replication_results.json").read_text())
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.5, 4.5), gridspec_kw=dict(width_ratios=(1.1, 1)))
    masses = ("0.1", "0.2", "0.3", "0.4", "0.5")
    x = np.arange(len(masses))
    pm = Rr["per_mass"]
    v = [100 * pm[m][0] / pm[m][2] for m in masses]; w = [100 * pm[m][1] / pm[m][2] for m in masses]
    a.axvspan(0.5, 3.5, color="#eef3fb", zorder=0)
    a.bar(x - 0.19, v, 0.36, color=S1, label="canonical V4", zorder=3)
    a.bar(x + 0.19, w, 0.36, color=S2, label="gradual heading recovery (wh_gov)", zorder=3)
    for xi, vv, ww in zip(x, v, w):
        a.text(xi - 0.19, vv + 1, f"{vv:.0f}", ha="center", fontsize=8, color=INK2); a.text(xi + 0.19, ww + 1, f"{ww:.0f}", ha="center", fontsize=8, color=INK2)
    a.set_xticks(x, [f"{m} kg\n(n={pm[m][2]})" for m in masses]); a.set_ylim(0, 112); a.set_ylabel("delivered (%)"); a.grid(axis="x", visible=False)
    a.text(2.0, 104, "primary endpoint range", ha="center", fontsize=8, color=INK2)
    a.legend(fontsize=8, loc="upper center", ncol=2, bbox_to_anchor=(0.5, -0.17))
    a.set_title("A  Replication, gusts x2, 4 conditions (new seeds 360-399, 1100-1119)", loc="left", fontsize=9.5)
    d0, lo0, hi0 = R["boot"]
    rows = [("first test, all payloads\n(seeds 315-319, 2-sided 95 %)", d0, lo0, hi0, GREY),
            ("replication PRIMARY\n0.2-0.4 kg (1440 pairs)", Rr["primary"]["diff_pp"], *Rr["primary"]["ci95"], S2),
            ("replication heavy gate\n0.4 + 0.5 kg", *Rr["heavy_diff"], S2),
            ("replication overall\n0.1-0.5 kg", *Rr["overall_diff"], S2)]
    yb = np.arange(len(rows))[::-1]
    for yi, (lab, d, lo, hi, c) in zip(yb, rows):
        b.plot([lo, hi], [yi, yi], color=c, lw=2, zorder=3, solid_capstyle="round")
        b.plot([d], [yi], "o", ms=8, color=c, zorder=4, mec=SURF, mew=2)
        b.text(hi + 0.4, yi, f"{d:+.1f} [{lo:+.1f}, {hi:+.1f}]", va="center", fontsize=8.5, color=INK2)
    lo5 = Rr["primary"]["one_sided_lower_5pct"]
    b.plot([lo5], [yb[1]], "|", ms=14, mew=2, color=INK, zorder=5)
    b.text(lo5, yb[1] - 0.38, f"one-sided 95 % bound {lo5:+.1f} > 0", ha="center", fontsize=7.5, color=INK2)
    b.axvline(0, color=INK2, lw=1, zorder=2)
    b.set_yticks(yb, [r[0] for r in rows], fontsize=8.5); b.grid(axis="y", visible=False); b.set_xlim(-2.5, 14)
    b.set_xlabel("wh_gov - V4 delivered (pp), seed-cluster bootstrap 95 % CI")
    b.set_title(f"B  Verdict: {Rr['verdict']} (G1-G4 met)", loc="left", fontsize=10)
    fig.tight_layout()
    fig.savefig(OUT / "fig_heading_recovery_vs_v4.png"); fig.savefig(OUT / "fig_heading_recovery_vs_v4.pdf"); plt.close(fig)


if __name__ == "__main__":
    fig_mechanisms(); fig_heading()
# Cups_Y1106
