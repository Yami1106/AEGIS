"""
Paper-style evidence for ours against Neural-Fly and the re-tuned L1, INDI and PID-I (every method with the same arm damping):
confidence intervals, distributions, paired tests, survival curves, time series, trajectories, ablation. Reads the flights of
armature_damping.py and neural_fly.py (no new flights). Writes Plots/proof/*.png and Plots/proof/statistics.md.
Usage (from the repo root): python Code/proof_figures.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy.stats import binomtest, norm, wilcoxon  # noqa: E402

import armature_damping as AD  # noqa: E402
import neural_fly as N  # noqa: E402
from calib_compare import PLOTS, SEEDS  # noqa: E402
from extra_reach import LOADS, T_GRAB, TRAJS  # noqa: E402
from load_env import path_reference  # noqa: E402

OUT = PLOTS / "proof"
DEV = N.DEV_SEEDS
FAIR = ["ours", "nf_d", "l1_d", "indi_d", "pidi_d"]
ALL = FAIR + ["l1", "indi", "pidi", "oracle"]
SHORT = {"ours": "Ours", "nf_d": "Neural-Fly", "l1_d": "L1", "indi_d": "INDI", "pidi_d": "PID-I", "l1": "L1 (no damping)",
         "indi": "INDI (no damping)", "pidi": "PID-I (no damping)", "oracle": "Ours, true wind+mass"}
C = N.COLORS
WHERE = {lab: (w, v) for lab, w, v in N.METHODS}
plt.rcParams.update({"font.family": "serif", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})

# re-scored flights: touching the floor counts as a crash (proof_extra.py); falls back to the original rule if absent
RES = PLOTS / "proof" / "results_v2.json"
rows = {(r["method"], r["wind"], r["traj"], r["load"], r["seed"]): r for r in json.load(open(RES if RES.exists() else PLOTS / "neural_fly_results.json"))}
FLOOR = PLOTS.parent.parent / "Capstone_local_files" / "proof_extra"


class _Flight(dict):
    pass


def log(lab, w, tr, l, s):
    """A flight's log and crash flag under the floor rule (the floor re-run when there is one: identical up to its end)."""
    f = FLOOR / f"floor_{lab}_w{w:g}_{tr}_{l:g}kg_seed{s}.npz"
    if f.exists():
        z = np.load(f)
        return _Flight(log=z["log"], crashed=z["crashed"])
    where, var = WHERE[lab]
    return N.load_flight(where, var, tr, l, s, w)


def keys(w, loads, seeds):
    return [(w, tr, l, s) for tr in TRAJS for l in loads for s in seeds]


def fin(lab, ks):
    return np.array([not rows[(lab,) + k]["crashed"] for k in ks])


def wilson(k, n, z=1.96):
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return 100 * c, 100 * h


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=160)
    plt.close(fig)
    print(name, flush=True)


def fig_finish_ci():
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), sharey=True)
    for ax, (title, seeds) in zip(axes, (("Development seeds 300-319 (120 flights per method)", DEV), ("Test seeds 200-204, run once (30 flights)", SEEDS))):
        ks = keys(2.0, AD.HEAVY, seeds)
        for i, lab in enumerate(ALL):
            f = fin(lab, ks)
            c, h = wilson(f.sum(), len(f))
            ax.bar(i, 100 * f.mean(), color=C[lab], yerr=h, capsize=3, error_kw=dict(lw=1))
            ax.text(i, 100 * f.mean() + h + 1.5, f"{100 * f.mean():.0f}", ha="center", fontsize=8)
        ax.set_xticks(range(len(ALL)), [SHORT[m] for m in ALL], rotation=35, ha="right", fontsize=8)
        ax.set_title(title, fontsize=10)
        ax.axvline(4.5, color="#999", lw=0.8, ls=":")
        ax.grid(axis="y", alpha=0.3)
    axes[0].set_ylabel("Flights finished (%)  [95 % Wilson CI]")
    axes[0].set_ylim(0, 110)
    fig.suptitle("Heavy parcels (0.3-0.5 kg) in strong wind (gusts to ~6 m/s): left of the dotted line, all with the same arm damping", fontsize=11)
    save(fig, "f01_finish_rate_ci.png")


def fig_finish_vs_load():
    fig, axes = plt.subplots(1, 2, figsize=(12, 4), sharey=True)
    for ax, w in zip(axes, (1.0, 2.0)):
        for lab in FAIR:
            p, lo, hi = [], [], []
            for l in LOADS:
                f = fin(lab, keys(w, (l,), DEV))
                c, h = wilson(f.sum(), len(f))
                p.append(100 * f.mean()); lo.append(c - h); hi.append(c + h)
            ax.plot(LOADS, p, "-o", color=C[lab], label=SHORT[lab], lw=2.2 if lab == "ours" else 1.4, ms=4)
            ax.fill_between(LOADS, lo, hi, color=C[lab], alpha=0.10)
        ax.set_title(f"Wind x{w:g} ({'gusts to ~3 m/s' if w == 1 else 'gusts to ~6 m/s'}), development seeds, 40 flights per point", fontsize=10)
        ax.set_xlabel("Parcel mass (kg)"); ax.grid(alpha=0.3); ax.set_xticks(LOADS)
    axes[0].set_ylabel("Flights finished (%)"); axes[0].legend(fontsize=8, loc="lower left")
    save(fig, "f02_finish_vs_load.png")


def fig_heatmap():
    cols = [(w, l) for w in (1.0, 2.0) for l in LOADS]
    M = np.array([[100 * fin(lab, keys(w, (l,), DEV + SEEDS)).mean() for w, l in cols] for lab in FAIR])
    fig, ax = plt.subplots(figsize=(11, 3.4))
    im = ax.imshow(M, cmap="RdYlGn", vmin=30, vmax=100, aspect="auto")
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            ax.text(j, i, f"{M[i, j]:.0f}", ha="center", va="center", fontsize=9, fontweight="bold" if i == 0 else None)
    ax.set_xticks(range(len(cols)), [f"x{w:g}\n{l:g} kg" for w, l in cols], fontsize=8)
    ax.set_yticks(range(len(FAIR)), [SHORT[m] for m in FAIR])
    ax.axvline(4.5, color="k", lw=1)
    fig.colorbar(im, ax=ax, label="Finished (%)")
    ax.set_title("Flights finished by wind level and parcel mass (dev + test, 50 flights per cell, all with the same arm damping)", fontsize=10)
    save(fig, "f03_heatmap_finish.png")


def paired(w, loads, seeds):
    ks = [k for k in keys(w, loads, seeds) if all(not rows[(m,) + k]["crashed"] for m in FAIR)]
    return ks, {m: np.array([rows[(m,) + k]["tracking_cm"] for k in ks]) for m in FAIR}


def fig_box():
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
    for ax, w in zip(axes, (1.0, 2.0)):
        ks, T = paired(w, LOADS, DEV)
        bp = ax.boxplot([T[m] for m in FAIR], showfliers=False, widths=0.6, patch_artist=True, medianprops=dict(color="k"))
        for b, m in zip(bp["boxes"], FAIR):
            b.set_facecolor(C[m]); b.set_alpha(0.8)
        rng = np.random.default_rng(0)
        for i, m in enumerate(FAIR, 1):
            ax.scatter(i + rng.uniform(-0.18, 0.18, len(T[m])), T[m], s=4, color="k", alpha=0.25, zorder=3)
            ax.text(i, ax.get_ylim()[1] * 0.97 if False else np.percentile(T[m], 75) * 1.0, "", fontsize=7)
        ax.set_xticks(range(1, len(FAIR) + 1), [SHORT[m] for m in FAIR])
        ax.set_yscale("log"); ax.set_ylabel("Tracking error, RMS (cm, log scale)")
        ax.set_title(f"Wind x{w:g}, all loads, development seeds: {len(ks)} flights finished by all five", fontsize=10)
        ax.grid(axis="y", alpha=0.3, which="both")
    save(fig, "f04_tracking_boxplot.png")


def fig_cdf():
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    for ax, (w, loads, nm) in zip(axes, ((2.0, LOADS, "all loads"), (2.0, AD.HEAVY, "heavy 0.3-0.5 kg"))):
        ks, T = paired(w, loads, DEV + SEEDS)
        for m in FAIR:
            x = np.sort(T[m])
            ax.step(x, np.arange(1, len(x) + 1) / len(x), color=C[m], lw=2.4 if m == "ours" else 1.4, label=f"{SHORT[m]} (median {np.median(x):.0f} cm)")
        ax.set_xscale("log"); ax.set_xlabel("Tracking error, RMS (cm, log scale)"); ax.set_ylabel("Share of flights with error below x")
        ax.set_title(f"Empirical CDF, wind x2, {nm}: {len(ks)} paired flights (dev + test)", fontsize=10)
        ax.grid(alpha=0.3, which="both"); ax.legend(fontsize=8, loc="lower right")
    save(fig, "f05_tracking_cdf.png")


def fig_hist_diff():
    ks, T = paired(2.0, LOADS, DEV + SEEDS)
    fig, axes = plt.subplots(1, 4, figsize=(15, 3.6), sharey=True)
    for ax, m in zip(axes, FAIR[1:]):
        d = T[m] - T["ours"]
        ax.hist(d, bins=np.linspace(-30, 90, 41), color=C[m], alpha=0.85, edgecolor="white")
        ax.axvline(0, color="k", lw=1)
        ax.axvline(np.median(d), color="#AB192D", lw=2, ls="--")
        ax.set_title(f"{SHORT[m]} minus ours: median {np.median(d):+.1f} cm\nours better in {int((d > 0).sum())} of {len(d)}", fontsize=9)
        ax.set_xlabel("Difference in tracking error (cm)")
    axes[0].set_ylabel("Flights")
    fig.suptitle(f"Histogram of per-flight differences, wind x2, all loads, dev + test ({len(ks)} flights finished by all five); right of 0 = ours better", fontsize=10)
    save(fig, "f06_tracking_difference_hist.png")


def fig_scatter():
    fig, axes = plt.subplots(1, 4, figsize=(15, 3.8))
    pts = {w: paired(w, LOADS, DEV + SEEDS)[1] for w in (1.0, 2.0)}
    for ax, m in zip(axes, FAIR[1:]):
        for w, mk in ((1.0, "o"), (2.0, "^")):
            T = pts[w]
            ax.scatter(T["ours"], T[m], s=10, marker=mk, color=C[m], alpha=0.6, label=f"wind x{w:g}")
        ax.plot([5, 300], [5, 300], "k--", lw=0.8)
        ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(5, 300); ax.set_ylim(5, 300)
        ax.set_xlabel("Ours (cm)"); ax.set_ylabel(f"{SHORT[m]} (cm)"); ax.set_title(f"{SHORT[m]} vs ours, per flight", fontsize=10)
        ax.legend(fontsize=7, loc="upper left"); ax.grid(alpha=0.3, which="both")
    fig.suptitle("Tracking error on the same flights (points above the dashed line: ours better), dev + test", fontsize=10)
    save(fig, "f07_tracking_paired_scatter.png")


def fig_survival():
    fig, axes = plt.subplots(1, 2, figsize=(12, 4), sharey=True)
    t = np.linspace(0, 20, 401)
    for ax, (title, seeds) in zip(axes, (("Development seeds (120 flights)", DEV), ("Test seeds, run once (30 flights)", SEEDS))):
        for m in ALL:
            if m in ("l1", "indi", "pidi"):
                continue
            ct = np.array([rows[(m,) + k]["crash_t"] if rows[(m,) + k]["crashed"] else np.inf for k in keys(2.0, AD.HEAVY, seeds)], float)
            ax.step(t, [100 * np.mean(ct > x) for x in t], color=C[m], lw=2.4 if m == "ours" else 1.4, label=SHORT[m], ls="--" if m == "oracle" else "-")
        ax.axvline(T_GRAB, color="#999", ls=":", lw=1); ax.text(T_GRAB + 0.2, 52, "parcel picked up", fontsize=8, color="#666")
        ax.set_xlabel("Time (s)"); ax.set_title(f"Survival, heavy parcels, wind x2: {title}", fontsize=10); ax.grid(alpha=0.3)
    axes[0].set_ylabel("Flights still flying (%)"); axes[0].set_ylim(40, 101); axes[0].legend(fontsize=8, loc="lower left")
    save(fig, "f08_survival_curves.png")


def fig_timeseries():
    tr, l, s, w = "zigzag", 0.4, 204, 2.0
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(12, 5.6), sharex=True, gridspec_kw=dict(height_ratios=[3, 1.2]))
    for m in FAIR:
        z = log(m, w, tr, l, s)
        L = z["log"]
        e = np.linalg.norm(L[:, 1:4] - L[:, 4:7], axis=1) * 100
        a1.plot(L[:, 0], e, color=C[m], lw=2.0 if m == "ours" else 1.2, label=SHORT[m] + (" (crashed)" if bool(z["crashed"]) else " (finished)"))
        if bool(z["crashed"]):
            a1.plot(L[-1, 0], min(e[-1], 300), "x", color=C[m], ms=10, mew=2.5)
    wl = N.load_flight("AD", "damp", tr, l, s, w)["wlog"]
    a2.plot(wl[:, 0], wl[:, 3], color="#2C6A8C", lw=1.4, label="true wind speed")
    a2.plot(wl[:, 0], wl[:, 2] / 1.0, color="#AB192D", lw=1.0, alpha=0.7, label="our measured wind force (N)")
    for a in (a1, a2):
        a.axvline(T_GRAB, color="#999", ls=":", lw=1); a.grid(alpha=0.3)
    a1.set_ylim(0, 300); a1.set_ylabel("Distance from the path (cm)"); a1.legend(fontsize=8, loc="upper left")
    a1.set_title("Test seed 204, zigzag, 0.4 kg parcel picked up at 5 s, gusts to ~6 m/s (the flight of the videos); x = crash (crash rule or floor)", fontsize=10)
    a2.set_ylabel("Wind (m/s) / force (N)"); a2.set_xlabel("Time (s)"); a2.legend(fontsize=8, loc="upper left")
    save(fig, "f09_error_vs_time.png")


def fig_xy():
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    for ax, (tr, l, s, w) in zip(axes, (("zigzag", 0.4, 200, 2.0), ("zigzag", 0.4, 204, 2.0))):
        P = np.array([path_reference(tr, t)[0] for t in np.arange(0, 20, 0.02)])
        ax.plot(P[:, 0], P[:, 1], color="k", lw=3, alpha=0.25, label="path")
        for m in FAIR:
            z = log(m, w, tr, l, s)
            L = z["log"]
            ax.plot(L[:, 1], L[:, 2], color=C[m], lw=2.0 if m == "ours" else 1.0, label=SHORT[m] + (" (crashed)" if bool(z["crashed"]) else ""))
            if bool(z["crashed"]):
                ax.plot(L[-1, 1], L[-1, 2], "x", color=C[m], ms=9, mew=2.5)
        ax.set_aspect("equal", "datalim"); ax.set_xlabel("x (m)"); ax.set_ylabel("y (m)"); ax.grid(alpha=0.3)
        ax.set_title(f"Top view, test seed {s}, {tr}, {l:g} kg, wind x{w:g}", fontsize=10)
    axes[0].legend(fontsize=8)
    save(fig, "f10_trajectories_top_view.png")


def fig_ablation():
    ab = PLOTS / "proof" / "ablation_v2.json"
    AB2 = json.load(open(ab)) if ab.exists() else {}
    modes = ["payload", "wind", "damp_only", "damp_m0", "damp_m05", "damp", "oracle"]
    names = {"payload": "Payload-aware flight\n(no wind handling)", "wind": "+ wind observer\n(no damping)", "damp_only": "+ damping only\n(no wind obs.)",
             "damp_m0": "Ours, damping\nfor empty gripper", "damp_m05": "Ours, damping\nfor 0.5 kg", "damp": "Ours (full)", "oracle": "Ours told true\nwind + mass"}
    fig, ax = plt.subplots(figsize=(11, 4))
    for i, m in enumerate(modes):
        if m in AB2:                                     # re-scored with the floor rule (proof_extra.py ablation)
            k, n = AB2[m]
        else:                                            # ours and the upper bound: results_v2.json
            f = fin({"damp": "ours", "oracle": "oracle"}[m], keys(2.0, AD.HEAVY, DEV))
            k, n = int(f.sum()), len(f)
        c, h = wilson(k, n)
        ax.bar(i, 100 * k / n, color=AD.COLORS[m], yerr=h, capsize=3)
        ax.text(i, 100 * k / n + h + 1.5, f"{100 * k / n:.0f}", ha="center", fontsize=9)
    ax.set_xticks(range(len(modes)), [names[m] for m in modes], fontsize=8)
    ax.set_ylabel("Flights finished (%) [95 % CI]"); ax.set_ylim(0, 105); ax.grid(axis="y", alpha=0.3)
    ax.set_title("Ablation: which part does the work (heavy parcels, wind x2, development seeds, 120 flights each)", fontsize=10)
    save(fig, "f11_ablation.png")


def fig_nf_fit():
    phi = N.Phi(N.MODEL)
    fl = [np.load(f) for f in sorted(N.DATA.glob("*seed41[45].npy"))]
    fl = [x[x[:, 0] >= 1] for x in fl if len(x) > 500]
    r = np.random.default_rng(1)
    e = {k: [] for k in ("nf", "c05", "c01", "zero")}
    for _ in range(3000):
        f = fl[r.integers(len(fl))]
        i = r.integers(0, len(f) - 60)
        X, Y = f[i:i + 60, 1:-3], f[i:i + 60, -3:]
        P = np.array([phi(x) for x in X])
        a = np.linalg.solve(P[:50].T @ P[:50] + 1e-3 * np.eye(N.H), P[:50].T @ Y[:50])
        e["nf"].append(((P[50:] @ a - Y[50:]) ** 2).mean())
        e["c05"].append(((Y[:50].mean(0) - Y[50:]) ** 2).mean())
        e["c01"].append(((Y[40:50].mean(0) - Y[50:]) ** 2).mean())
        e["zero"].append((Y[50:] ** 2).mean())
    v = {k: float(np.sqrt(np.mean(x))) for k, x in e.items()}
    fig, ax = plt.subplots(figsize=(7, 3.6))
    lab = ["Neural-Fly phi(x)^T a\n(adapted on 0.5 s)", "Constant\n(fit on the same 0.5 s)", "Constant\n(last 0.1 s)", "Zero"]
    b = ax.bar(lab, [v["nf"], v["c05"], v["c01"], v["zero"]], color=["#2C6A8C", "#9EC3D6", "#9EC3D6", "#CCCCCC"])
    ax.bar_label(b, fmt="%.2f N")
    ax.set_ylabel("RMS error predicting the next 0.1 s (N)"); ax.grid(axis="y", alpha=0.3)
    ax.set_title("Neural-Fly's learned model on held-out flights (seeds 414-415)", fontsize=10)
    save(fig, "f12_neural_fly_fit.png")
    return v


def statistics(nf_fit):
    out = ["# Statistics: ours against every compared method", "",
           "Finished: share of flights, 95 % Wilson interval. McNemar: exact test on the same flights (ours finished / the other crashed vs the "
           "reverse). Tracking: paired flights (finished by all five damped methods), Wilcoxon signed-rank test; effect size given as "
           "the median paired difference.", ""]
    for nm, seeds in (("Development seeds 300-319", DEV), ("Test seeds 200-204 (run once)", SEEDS)):
        for w, loads, g in ((2.0, AD.HEAVY, "heavy 0.3-0.5 kg"), (2.0, LOADS, "all loads"), (1.0, LOADS, "all loads")):
            ks = keys(w, loads, seeds)
            pk, T = paired(w, loads, seeds)
            fo = fin("ours", ks)
            out += [f"## {nm}, wind x{w:g}, {g} ({len(ks)} flights; {len(pk)} paired)", "",
                    "| Method | Finished [95 % CI] | McNemar: ours only / other only, p | Tracking, paired median | Median paired difference vs ours, Wilcoxon p |",
                    "|---|---|---|---|---|"]
            for m in ALL:
                f = fin(m, ks)
                c, h = wilson(f.sum(), len(f))
                mc, tk = "", ""
                if m != "ours":
                    b, cc = int((fo & ~f).sum()), int((~fo & f).sum())
                    p = binomtest(b, b + cc, 0.5).pvalue if b + cc else 1.0
                    mc = f"{b} / {cc}, p = {p:.1g}"
                med = f"{np.median(T[m]):.1f} cm" if m in T else "-"
                if m in T and m != "ours":
                    d = T[m] - T["ours"]
                    tk = f"{np.median(d):+.1f} cm, p = {wilcoxon(T['ours'], T[m]).pvalue:.1g}"
                out.append(f"| {SHORT[m]} | {100 * f.mean():.0f} % [{c - h:.0f}-{c + h:.0f}] | {mc} | {med} | {tk} |")
            out.append("")
    out += ["## Neural-Fly's learned model (held-out seeds 414-415, predicting the next 0.1 s)", "",
            f"Neural-Fly {nf_fit['nf']:.2f} N, constant fitted on the same 0.5 s {nf_fit['c05']:.2f} N, constant from the last 0.1 s {nf_fit['c01']:.2f} N, "
            f"zero {nf_fit['zero']:.2f} N (RMS).", ""]
    (OUT / "statistics.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("statistics.md")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for f in (fig_finish_ci, fig_finish_vs_load, fig_heatmap, fig_box, fig_cdf, fig_hist_diff, fig_scatter, fig_survival, fig_timeseries, fig_xy, fig_ablation):
        f()
    statistics(fig_nf_fit())
# Cups_Y1106
