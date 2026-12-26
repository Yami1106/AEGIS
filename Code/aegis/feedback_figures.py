"""IEEE figures for the professor-feedback analysis (sensitivity, failure modes, tilt evidence) and the findings ZIP.

    <aerial-contact python> Code/aegis/feedback_figures.py     # after feedback_analysis.py and feedback_snapshots.py
Reads ../Capstone_local_files/feedback_dec/ (mission_features.json, S*.csv, snapshot outputs); writes the figures there and
Plots/AEGIS/AEGIS_Feedback_Analysis_Dec.zip (figures, csv, video, FINDINGS.md). Canonical V4 is omitted from the plots (internal
version); its numbers stay in the CSVs. Competitors are labelled as adapted implementations.
"""
import csv
import json
import sys
import zipfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import report_figures as RF  # noqa: E402  (style, palette, labels)
import feedback_analysis as FA  # noqa: E402

plt = RF.plt
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

D = FA.OUT
ROOT = HERE.parents[1]
ZIP = ROOT / "Plots" / "AEGIS" / "AEGIS_Feedback_Analysis_Dec.zip"
NAMES = [c[0] for c in RF.CONF]                                   # AEGIS + 10 competitors (no canonical V4)
F = json.loads(FA.FEAT.read_text(encoding="utf-8"))


def save(fig, name):
    fig.savefig(D / f"{name}.pdf")
    plt.close(fig)
    print("saved", name, flush=True)


def legend(ax, loc):
    h = [Line2D([], [], color=RF.AEGIS_C, lw=1.8, marker="o", ms=3, label="AEGIS")]
    h += [Line2D([], [], color=RF.FAM[f], lw=0.9, label=l) for f, l in (("NMPC", "NMPC-DOB"), ("L1", "L1"), ("INDI", "INDI"), ("NF", "Neural-Fly"), ("PID", "PID+I"))]
    h += [Line2D([], [], color=RF.INK2, lw=0.9, label="adapted, complete"), Line2D([], [], color=RF.INK2, lw=0.9, ls="--", label="adapted + shared")]
    ax.legend(handles=h, loc=loc, fontsize=5.6, ncol=2, handlelength=1.6, columnspacing=0.8)


def fig_accel():
    xs = list(range(len(FA.ACC)))
    lab = [f"{a:.1f}" if a is not None else "none" for a in FA.ACC]
    fig, ax = plt.subplots(figsize=(RF.COL, 2.5))
    for n in NAMES:
        y = [100 * sum(FA.delivered(r, a, 100.0) for r in F[n]) / len(F[n]) for a in FA.ACC]
        if n == "V4-G":
            ax.plot(xs, y, "-o", color=RF.AEGIS_C, lw=1.8, ms=3.5, zorder=5)
        else:
            ax.plot(xs, y, "--" if RF.SHARED[n] else "-", marker=None if RF.SHARED[n] else "o", ms=2.5, color=RF.COLOR[n], lw=0.9,
                    alpha=0.75 if RF.SHARED[n] else 1)
    ax.axvline(2, color=RF.INK2, lw=0.6, ls=":")
    ax.text(2.08, 4, "registered\n0.5 g", fontsize=6, color=RF.INK2)
    ax.set_xticks(xs, lab); ax.set_xlabel("Payload-acceleration threshold, sustained 50 ms (g)")
    ax.set_ylabel("Missions delivered (%)"); ax.set_ylim(0, 100)
    legend(ax, "lower right")
    save(fig, "fig_F1_delivery_vs_acceleration_threshold")


def fig_tilt():
    fig, axs = plt.subplots(1, 2, figsize=(RF.PAGE, 2.25), gridspec_kw=dict(wspace=0.3, width_ratios=[1, 1.15]))
    ax = axs[0]
    for n in NAMES:
        y = [100 * sum(FA.delivered(r, 0.5, T) for r in F[n]) / len(F[n]) for T in FA.TILT]
        ax.plot(FA.TILT, y, "-o" if not RF.SHARED[n] else "--", color=RF.COLOR[n], lw=1.8 if n == "V4-G" else 0.9, ms=3 if n == "V4-G" else 2,
                alpha=0.75 if RF.SHARED[n] else 1)
    ax.set_xticks(FA.TILT); ax.set_xlabel("Absolute tilt limit (°)"); ax.set_ylabel("Missions delivered (%)"); ax.set_ylim(0, 100)
    ax.set_title("(a) Delivery vs tilt limit (0.5 g payload rule)", loc="left")
    legend(ax, "lower right")
    ax = axs[1]
    for n in NAMES:
        v = np.sort([r["max_tilt"] for r in F[n]])
        ax.plot(v, 100 * np.arange(1, len(v) + 1) / len(v), color=RF.COLOR[n], lw=1.6 if n == "V4-G" else 0.8,
                ls="--" if RF.SHARED[n] else "-", alpha=0.8 if RF.SHARED[n] else 1)
    for T in FA.TILT:
        ax.axvline(T, color=RF.INK2, lw=0.5, ls=":")
    ax.set_xlim(0, 105); ax.set_xticks(FA.TILT); ax.set_xlabel("Peak tilt in the mission (°)"); ax.set_ylabel("Missions (%), cumulative")
    ax.set_title("(b) Peak tilt of every mission (all outcomes)", loc="left")
    save(fig, "fig_F2_tilt_limit_sensitivity_and_peak_tilt")


def fig_paired():
    rows = [r for r in csv.DictReader(open(D / "S2_paired_AEGIS_minus_competitor_sensitivity.csv")) if r["sweep"] == "acceleration" and r["comparator"] != "V4"]
    comps = [n for n in NAMES if n != "V4-G"]
    acc = ["0.3", "0.4", "0.5", "0.6", "0.7", "0.8", "0.9", "1.0", "none"]
    M = np.array([[float(next(r["diff_pp"] for r in rows if r["comparator"] == c and r["accel_threshold_g"] == a)) for a in acc] for c in comps])
    LO = np.array([[float(next(r["ci95_lo_pp"] for r in rows if r["comparator"] == c and r["accel_threshold_g"] == a)) for a in acc] for c in comps])
    fig, ax = plt.subplots(figsize=(RF.PAGE * 0.62, 2.7))
    im = ax.imshow(M, cmap="Blues", vmin=0, vmax=35, aspect="auto")
    for i in range(len(comps)):
        for j in range(len(acc)):
            ax.text(j, i, f"{M[i, j]:.1f}" + ("" if LO[i, j] > 0 else "†"), ha="center", va="center", fontsize=5.8,
                    color="white" if M[i, j] > 20 else RF.INK)
    ax.set_xticks(range(len(acc)), acc); ax.set_yticks(range(len(comps)), [RF.LAB[c] for c in comps])
    ax.set_xlabel("Payload-acceleration threshold (g)"); ax.grid(False)
    cb = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02); cb.set_label("AEGIS − competitor (pp)", fontsize=6.5); cb.ax.tick_params(labelsize=6)
    save(fig, "fig_F3_paired_difference_vs_acceleration_threshold")


CATS = [("delivered", "Delivered", RF.AEGIS_C), ("acceleration", "Payload acceleration > 0.5 g (50 ms)", "#E69F00"),
        ("tracking (1 m corridor)", "Tracking: left the 1 m corridor", "#9e9e9e"), ("tilt > 100 deg", "Tilt > 100°", "#D55E00"),
        ("ground contact", "Ground contact", "#5a1d0b"), ("numerical instability", "Numerical instability", "#000000")]


def fig_failures():
    fig, axs = plt.subplots(1, 2, figsize=(RF.PAGE, 2.9), gridspec_kw=dict(wspace=0.08))
    for ax, mode in zip(axs, ("first", "any")):
        for i, n in enumerate(NAMES):
            R = F[n]
            if mode == "first":
                parts = [(c, 100 * sum(FA.classify(r)[0] == c for r in R) / len(R), col) for c, _, col in CATS]
            else:                                                 # exclusive split of the union: acc only / corridor only / both, + delivered
                acc = np.array([r["t_acc"] is not None for r in R]); cor = np.array([r["t_corr"] is not None for r in R])
                oth = np.array([r["t_tilt"] is not None or r["t_floor"] is not None or r["t_blow"] is not None for r in R])
                dl = ~(acc | cor | oth)
                parts = [("delivered", 100 * dl.mean(), RF.AEGIS_C), ("acc only", 100 * (acc & ~cor).mean(), "#E69F00"),
                         ("both", 100 * (acc & cor).mean(), "#b07d2a"), ("cor only", 100 * (cor & ~acc).mean(), "#9e9e9e")]
            left = 0.0
            for _, v, col in parts:
                if v > 0:
                    ax.barh(i, v, left=left, color=col, height=0.7, edgecolor="white", linewidth=0.3)
                    if v >= 7:
                        ax.text(left + v / 2, i, f"{v:.0f}", ha="center", va="center", fontsize=5.6, color="white")
                left += v
        ax.set_yticks(range(len(NAMES)), [RF.LAB[n] for n in NAMES] if mode == "first" else [])
        ax.invert_yaxis(); ax.set_xlim(0, 100); ax.grid(visible=False)
        ax.set_xlabel("Share of missions (%)")
    axs[0].set_title("(a) First violated rule (mutually exclusive)", loc="left")
    axs[1].set_title("(b) All violations: payload rule, corridor, or both", loc="left")
    axs[0].legend(handles=[Patch(fc=c, label=l + ("" if k in ("delivered", "acceleration", "tracking (1 m corridor)") else " (0 first events)"))
                           for k, l, c in CATS], loc="upper center", bbox_to_anchor=(0.45, -0.17), ncol=2, fontsize=5.8)
    axs[1].legend(handles=[Patch(fc=RF.AEGIS_C, label="no violation (delivered)"), Patch(fc="#E69F00", label="payload rule only"),
                           Patch(fc="#b07d2a", label="payload rule and corridor"), Patch(fc="#9e9e9e", label="corridor only")],
                  loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2, fontsize=5.8)
    save(fig, "fig_F4_failure_modes_first_event_and_overlap")


def main():
    fig_accel(); fig_tilt(); fig_paired(); fig_failures()
    files = sorted(D.glob("fig_F*.pdf")) + [D / "fig_F7_aegis_zigzag_corner_12_snapshots.png", D / "fig_F7_aegis_zigzag_corner_12_snapshots.pdf",
                                             D / "aegis_zigzag_corner_0.25x_slowmo.mp4"]
    files += sorted(D.glob("S*.csv")) + [D / "snapshot_mission.json"] + sorted(D.glob("snapshot_??_t*.png"))
    files = list(dict.fromkeys(files))                         # no duplicates
    findings = HERE / "feedback_FINDINGS.md"
    if ZIP.exists():
        ZIP.unlink()
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            sub = "figures" if f.suffix in (".pdf", ".png", ".mp4") and not f.name.startswith("snapshot_") else ("csv" if f.suffix in (".csv", ".json") else "figures/snapshot_frames")
            z.write(f, f"AEGIS_Feedback_Analysis/{sub}/{f.name}")
        z.write(findings, "AEGIS_Feedback_Analysis/FINDINGS.md")
    print(ZIP, round(ZIP.stat().st_size / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
# Cups_Y1106
