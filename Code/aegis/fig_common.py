"""Shared style, palette and data access for the AEGIS publication figures (Code/aegis/figures.py).

Palette validated with the dataviz validator (light mode, adjacent pairlist; first three all-pairs):
AEGIS #1b4f91 (deep blue), canonical V4 #74a7ea (light blue, always labelled), L1 tuned #eb6834 (orange),
NMPC + DOB tuned + prior03_w #1baf7a (aqua, always labelled); every other configuration neutral grey.
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
FIG = ROOT / "Plots" / "AEGIS" / "figures"
LOCAL = ROOT.parent / "Capstone_local_files"

AEGIS, V4, L1C, NMPCC, GREY, GREY2 = "#1b4f91", "#74a7ea", "#eb6834", "#1baf7a", "#a3a19b", "#d4d2cc"
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e6e5e0"
NAME = {"V4-G": "AEGIS", "V4": "AEGIS w/o heading gov. (canonical V4)", "L1 (tuned)": "L1 (tuned)",
        "NMPC + DOB (tuned) + prior03_w": "NMPC+DOB (tuned) + shared mass handling", "NMPC + DOB (tuned)": "NMPC+DOB (tuned)",
        "INDI (tuned)": "INDI (tuned)", "INDI (tuned) + prior03_w": "INDI (tuned) + shared", "L1 (tuned) + prior03_w": "L1 (tuned) + shared",
        "Neural-Fly (tuned)": "Neural-Fly (tuned)", "Neural-Fly (tuned) + prior03_w": "Neural-Fly (tuned) + shared",
        "PID + I (tuned)": "PID+I (tuned)", "PID + I (tuned) + prior03_w": "PID+I (tuned) + shared"}
SHORT = {"V4-G": "AEGIS", "V4": "Canonical V4", "L1 (tuned)": "L1", "NMPC + DOB (tuned) + prior03_w": "NMPC+DOB+shared",
         "NMPC + DOB (tuned)": "NMPC+DOB", "INDI (tuned)": "INDI", "INDI (tuned) + prior03_w": "INDI+shared", "L1 (tuned) + prior03_w": "L1+shared",
         "Neural-Fly (tuned)": "Neural-Fly", "Neural-Fly (tuned) + prior03_w": "Neural-Fly+shared", "PID + I (tuned)": "PID+I",
         "PID + I (tuned) + prior03_w": "PID+I+shared"}
ORDER = ["V4-G", "V4", "L1 (tuned)", "NMPC + DOB (tuned) + prior03_w", "L1 (tuned) + prior03_w", "NMPC + DOB (tuned)", "INDI (tuned) + prior03_w",
         "INDI (tuned)", "Neural-Fly (tuned) + prior03_w", "Neural-Fly (tuned)", "PID + I (tuned) + prior03_w", "PID + I (tuned)"]


def color(cfg):
    return {"V4-G": AEGIS, "V4": V4, "L1 (tuned)": L1C, "NMPC + DOB (tuned) + prior03_w": NMPCC}.get(cfg, GREY)


def style():
    plt.rcParams.update({
        "font.family": "Arial", "font.size": 9, "axes.titlesize": 10, "axes.titleweight": "bold", "axes.labelsize": 9,
        "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2, "text.color": INK,
        "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
        "axes.axisbelow": True, "legend.frameon": False, "legend.fontsize": 8, "figure.dpi": 100, "savefig.dpi": 300,
        "pdf.fonttype": 42, "ps.fonttype": 42, "lines.linewidth": 2.0, "figure.facecolor": "white", "axes.titlepad": 15})


def tag(ax, text, loc="upper left"):
    """Evidence label on every data figure: INDEPENDENT (reserved seeds / third-party), DEVELOPMENT, or CONCEPTUAL."""
    col = {"INDEPENDENT": AEGIS, "DEVELOPMENT": "#8a5a00", "CONCEPTUAL": INK2, "DESCRIPTIVE": AEGIS}
    key = text.split()[0]
    x, ha = (0.0, "left") if "left" in loc else (1.0, "right")
    ax.text(x, 1.02, text, transform=ax.transAxes, ha=ha, va="bottom", fontsize=7, color=col.get(key, INK2), fontweight="bold")


def save(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / f"{name}.pdf", bbox_inches="tight")
    fig.savefig(FIG / f"{name}.png", bbox_inches="tight", dpi=300)
    plt.close(fig)
    print("wrote", name)


def J(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def wilson(k, n, z=1.96):
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def logistic_fit(x, k, n, iters=50):
    """Binomial logistic regression of delivered on RMS wind (IRLS on cell counts); same model form as the registered envelope."""
    X = np.column_stack([np.ones_like(x), x])
    b = np.zeros(2)
    for _ in range(iters):
        p = 1 / (1 + np.exp(-(X @ b)))
        W = n * p * (1 - p)
        z = X @ b + (k - n * p) / np.maximum(W, 1e-9)
        b = np.linalg.solve(X.T @ (W[:, None] * X), X.T @ (W * z))
    return b
# Cups_Y1106
