"""
Presentation figures for the validation study, in one style: Arial, sized to the exact box they fill on a 13.33 x 7.5 in slide (so the
type is 12-16 pt when projected), ours in WPI red, the baselines in a slate ramp, direct labels instead of legends, no titles inside
the figures (the slide carries the message). Numbers come from the same flights and statistics as report.py.

    python Code/paper/talk_figures.py        # Plots/paper/talk/*.png
"""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import FancyArrowPatch  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import experiments as E  # noqa: E402
import harness as H  # noqa: E402
import score as S  # noqa: E402

OUT = H.PLOTS / "paper" / "talk"
CFG = H.load_config()
R = json.loads((H.PLOTS / "paper" / "results.json").read_text())
SIX = ["ours", "nmpc", "nf", "l1", "indi", "pidi"]
NAME = {"ours": "Ours", "nmpc": "NMPC + DOB", "nf": "Neural-Fly", "l1": "L1 adaptive", "indi": "INDI", "pidi": "PID + high integral"}
RED, INK, MUTED, GRID = "#AB192D", "#222222", "#6B6B6B", "#E4E4E4"
SLATE = {"nmpc": "#2E3A4F", "nf": "#4A5D78", "l1": "#6C82A0", "indi": "#93A6BF", "pidi": "#B4C2D3"}
COL = {"ours": RED, **SLATE}

plt.rcParams.update({
    "font.family": "Arial", "font.size": 13, "axes.labelsize": 13, "xtick.labelsize": 12, "ytick.labelsize": 12,
    "axes.edgecolor": "#444444", "axes.linewidth": 0.9, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": False, "legend.frameon": False,
    "savefig.dpi": 300, "savefig.transparent": False, "figure.facecolor": "white", "mathtext.fontset": "custom",
    "mathtext.rm": "Arial", "mathtext.it": "Arial:italic", "mathtext.bf": "Arial:bold"})


def ygrid(ax):
    ax.yaxis.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)


def panel(ax, letter, title):
    ax.text(0.0, 1.06, letter, transform=ax.transAxes, fontsize=14, fontweight="bold", va="bottom", color=INK)
    ax.text(0.06, 1.06, title, transform=ax.transAxes, fontsize=13, va="bottom", color=INK)


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / name)
    plt.close(fig)
    print("wrote", name, flush=True)


def stars(p):
    return "***" if p < 1e-3 else "**" if p < 1e-2 else "*" if p < 0.05 else "n.s."


# ------------------------------------------------------------------ 1. main result: success + paired tracking
def fig_main():
    seeds = E.rng(CFG["seeds"]["test_new"])
    k2 = [(tr, l, s, 2.0) for tr in CFG["trajs"] for l in CFG["heavy"] for s in seeds]
    O = S.outcomes("test_new", SIX, k2)
    T1 = {r["method"]: r for r in R["test_heavy_w1"]["rows"]}
    T2 = {r["method"]: r for r in R["test_heavy_w2"]["rows"]}
    fig, (a, b) = plt.subplots(1, 2, figsize=(12.0, 4.55), gridspec_kw=dict(width_ratios=[1.15, 1], wspace=0.28))
    x = np.arange(len(SIX))
    w = 0.38
    for i, m in enumerate(SIX):
        for off, T, alpha, hatch in ((-w / 2, T1, 0.38, None), (w / 2, T2, 1.0, None)):
            r = T[m]
            p = 100 * r["fin"] / r["n"]
            a.bar(i + off, p, w * 0.94, color=COL[m], alpha=alpha, edgecolor=COL[m], lw=1.0)
            a.errorbar(i + off, p, yerr=[[p - 100 * r["lo"]], [100 * r["hi"] - p]], fmt="none", ecolor=INK, elinewidth=1.0, capsize=3)
        r = T2[m]
        lab = f"{100 * r['fin'] / r['n']:.0f}" + ("" if m == "ours" else "\n" + stars(r["p_fin_holm"]))
        a.text(i + w / 2, 100 * r["hi"] + 2.5, lab, ha="center", va="bottom", fontsize=11, color=RED if m == "ours" else INK,
               fontweight="bold" if m == "ours" else "normal", linespacing=0.95)
    a.set_xticks(x, [NAME[m] for m in SIX], rotation=25, ha="right")
    a.get_xticklabels()[0].set_color(RED); a.get_xticklabels()[0].set_fontweight("bold")
    a.set_ylim(0, 118); a.set_yticks(range(0, 101, 20)); a.set_ylabel("Flights completed (%)")
    ygrid(a)
    from matplotlib.patches import Patch
    a.legend(handles=[Patch(color="#999999", alpha=0.38, label="moderate gusts (≈3 m/s)"), Patch(color="#555555", label="strong gusts (≈6 m/s)")],
             loc="upper right", fontsize=11, ncol=1, bbox_to_anchor=(1.0, 1.02), handlelength=1.2)
    panel(a, "a", "Task success, 120 held-out flights per method and wind")
    # b: paired tracking, strong wind
    common = [k for k in k2 if all(O[m][k][0] for m in SIX)]
    rng = np.random.default_rng(0)
    for i, m in enumerate(SIX):
        d = np.array([O[m][k][1] for k in common])
        bp = b.boxplot([d], positions=[i], widths=0.55, showfliers=False, patch_artist=True,
                       medianprops=dict(color="white" if m in ("ours", "nmpc", "nf") else INK, lw=2),
                       whiskerprops=dict(color=INK, lw=1), capprops=dict(color=INK, lw=1), boxprops=dict(lw=0))
        bp["boxes"][0].set_facecolor(COL[m])
        b.scatter(i + rng.uniform(-0.17, 0.17, len(d)), d, s=9, color=INK, alpha=0.35, lw=0, zorder=3)
        if m != "ours":
            b.text(i, 260, stars(T2[m]["p_trk_holm"]), ha="center", va="bottom", fontsize=11)
        b.text(i, np.median(d), "", ha="center")
    med = np.median([O["ours"][k][1] for k in common])
    b.text(0.33, med, f"{med:.0f} cm", va="center", ha="left", fontsize=11, color=RED, fontweight="bold")
    b.set_yscale("log"); b.set_ylim(6, 330); b.set_yticks([10, 20, 50, 100, 200], ["10", "20", "50", "100", "200"])
    b.minorticks_off()
    b.set_ylabel("RMS distance from the path (cm)")
    b.set_xticks(x, [NAME[m] for m in SIX], rotation=25, ha="right")
    b.get_xticklabels()[0].set_color(RED); b.get_xticklabels()[0].set_fontweight("bold")
    ygrid(b)
    panel(b, "b", f"Tracking error, strong gusts ({len(common)} shared flights)")
    fig.subplots_adjust(left=0.065, right=0.995, top=0.9, bottom=0.27)
    fig.text(0.005, 0.005, "Stars: exact McNemar (a) and Wilcoxon signed-rank (b) tests against ours, one-sided, Holm-corrected; "
             "*** p < 0.001, ** p < 0.01. Error bars: 95 % Wilson intervals.", fontsize=10, color=MUTED, ha="left", va="bottom")
    save(fig, "fig_main.png")


# ------------------------------------------------------------------ 2. failure-criterion sensitivity
def fig_criteria():
    seeds = E.rng(CFG["seeds"]["test_new"])
    k2 = [(tr, l, s, 2.0) for tr in CFG["trajs"] for l in CFG["heavy"] for s in seeds]
    dists = [5, 4, 3, 2, 1.5, 1]
    fig, ax = plt.subplots(figsize=(6.9, 4.5))
    ends = {}
    for m in SIX[::-1]:
        Ls = [S.load("test_new", m, *k) for k in k2]
        v = [100 * np.mean([S.fail_time(*L, dist=d) is None for L in Ls]) for d in dists]
        ax.plot(dists, v, "-o", color=COL[m], lw=3.0 if m == "ours" else 1.8, ms=5.5 if m == "ours" else 4, zorder=5 if m == "ours" else 3)
        ends[m] = v[-1]
    placed = []
    for y, m in sorted(((ends[m], m) for m in SIX), reverse=True):     # direct labels at the 1 m end, spread 5.5 points apart
        yy = y
        while any(abs(yy - q) < 5.5 for q in placed):
            yy -= 0.5
        placed.append(yy)
        ax.text(0.93, yy, f"{NAME[m]}  {y:.0f} %", va="center", ha="left", fontsize=11.5, color=COL[m] if m not in ("pidi", "indi") else "#6F7F96",
                fontweight="bold" if m == "ours" else "normal", clip_on=False)
    ax.set_xlim(5.15, 0.95)
    ax.set_xticks([5, 4, 3, 2, 1], ["5 m" + chr(10) + "(primary)", "4 m", "3 m", "2 m", "1 m"])
    ax.set_ylim(0, 100); ax.set_ylabel("Flights completed (%)")
    ax.set_xlabel("Largest allowed deviation from the path")
    ygrid(ax)
    fig.subplots_adjust(left=0.12, right=0.66, bottom=0.2, top=0.97)
    save(fig, "fig_criteria.png")


# ------------------------------------------------------------------ 3. robustness forest
LABEL = {"nominal (main)": "Nominal conditions", "gust_tau_0.5": "Faster gusts (τ = 0.5 s)", "gust_tau_5": "Slower gusts (τ = 5 s)",
         "steady_3": "Steady wind 3 m/s + gusts", "steady_5": "Steady wind 5 m/s + gusts", "drag_x0.5": "Aerodynamic drag ×0.5",
         "drag_x1.5": "Aerodynamic drag ×1.5", "noise_x2": "Sensor noise ×2", "latency_10ms": "Rotor-command delay 10 ms",
         "latency_20ms": "Rotor-command delay 20 ms", "armature_0.0025": "Servo armature ×0.5", "armature_0.01": "Servo armature ×2",
         "mass_+15%": "Robot mass +15 % (unmodelled)", "fmax_8N": "Rotor thrust limit 8 N", "fmax_12N": "Rotor thrust limit 12 N"}
GROUPS = [("Wind", ["gust_tau_0.5", "gust_tau_5", "steady_3", "steady_5"]), ("Model error", ["drag_x0.5", "drag_x1.5", "mass_+15%", "armature_0.0025", "armature_0.01"]),
          ("Hardware", ["noise_x2", "fmax_8N", "fmax_12N", "latency_10ms", "latency_20ms"])]


def fig_robust():
    rob = {r["name"]: r for r in R["robust"]}
    rows = [("nominal (main)", False)]
    for g, names in GROUPS:
        rows.append((g, True))
        rows += [(n, False) for n in names]
    fig, ax = plt.subplots(figsize=(7.7, 5.35))
    yt, yl, bold = [], [], []
    y = 0.0
    for n, head in rows:
        if head:
            y += 0.4
        else:
            r = rob[n]
            d = r["ours"] - r["best"]
            c = RED if r["lo"] > 0 else ("#2E3A4F" if r["hi"] < 0 else "#9A9A9A")
            ax.plot([r["lo"], r["hi"]], [-y, -y], color=c, lw=2.2, solid_capstyle="round")
            ax.plot(d, -y, "o", color=c, ms=7, zorder=3)
            ax.text(67, -y, f"{r['ours']:.0f} vs {r['best']:.0f}", va="center", ha="right", fontsize=11, color=c if c != "#9A9A9A" else MUTED)
        yt.append(-y); yl.append(n if head else LABEL[n]); bold.append(head)
        y += 1
    ax.axvline(0, color=INK, lw=1)
    ax.set_yticks(yt, yl, fontsize=11.5)
    for t, b_ in zip(ax.get_yticklabels(), bold):
        if b_:
            t.set_fontweight("bold"); t.set_fontsize(12)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(-72, 68); ax.set_ylim(-y + 0.4, 0.9)
    ax.set_xticks([-60, -40, -20, 0, 20, 40])
    ax.xaxis.grid(True, color=GRID, lw=0.8); ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("Completion rate: ours − best baseline (points, 95 % CI)")
    ax.text(67, 0.75, "ours vs best (%)", ha="right", va="bottom", fontsize=10.5, color=MUTED)
    fig.subplots_adjust(left=0.37, right=0.98, top=0.95, bottom=0.12)
    save(fig, "fig_robust.png")


# ------------------------------------------------------------------ 4. ablation: leave-one-out + transplant
def fig_ablation():
    seeds = E.rng(CFG["seeds"]["dev"])
    kh = [(tr, l, s, 2.0) for tr in CFG["trajs"] for l in CFG["heavy"] for s in seeds]

    def rate(m, exp="ablation"):
        f = sum(S.fail_time(*S.load(exp, m, *k)) is None for k in kh)
        lo, hi = S.wilson(f, len(kh))
        return 100 * f / len(kh), 100 * lo, 100 * hi
    cfgs = [("Full method", "abl_ff1_g1_weighed_m1"), ("without wind feed-forward", "abl_ff0_g1_weighed_m1"),
            ("without parcel weighing", "abl_ff1_g1_fixed_m0"), ("without arm damping", "abl_ff1_g1_none_m1"),
            ("without gust stiffening", "abl_ff1_g0_weighed_m1"), ("none of the four", "abl_ff0_g0_none_m0")]
    vals = [(lab, *rate(m)) for lab, m in cfgs]
    H_ = {r["method"]: r for r in R["hybrids"]["rows"]}
    fig, (a, b) = plt.subplots(1, 2, figsize=(12.0, 3.75), gridspec_kw=dict(width_ratios=[1.25, 1], wspace=0.55))
    for i, (lab, p, lo, hi) in enumerate(vals):
        c = RED if i == 0 else ("#2E3A4F" if p < vals[0][1] - 8 else "#9AA8BA")
        a.barh(-i, p, 0.62, color=c)
        a.errorbar(p, -i, xerr=[[p - lo], [hi - p]], fmt="none", ecolor=INK, capsize=3, elinewidth=1)
        a.text(hi + 1.5, -i, f"{p:.0f} %", va="center", fontsize=11.5, color=RED if i == 0 else INK, fontweight="bold" if i == 0 else "normal")
    a.set_yticks([-i for i in range(len(vals))], [v[0] for v in vals])
    a.get_yticklabels()[0].set_fontweight("bold"); a.get_yticklabels()[0].set_color(RED)
    a.tick_params(axis="y", length=0)
    a.set_xlim(0, 108); a.set_xticks(range(0, 101, 20)); a.set_xlabel("Flights completed (%)")
    a.xaxis.grid(True, color=GRID, lw=0.8); a.set_axisbelow(True); a.spines["left"].set_visible(False)
    panel(a, "a", "Leave-one-out (from the 24-variant factorial study)")
    # b: transplant our gust stiffening into two baselines
    pairs = [("INDI", "indi", "indi_gust"), ("L1 adaptive", "l1", "l1_gust")]
    for i, (lab, m0, m1) in enumerate(pairs):
        p0, p1 = (100 * H_[m]["fin"] / H_[m]["n"] for m in (m0, m1))
        b.annotate("", xy=(p1, -i), xytext=(p0, -i), arrowprops=dict(arrowstyle="-|>", color=RED if p1 > p0 else "#2E3A4F", lw=2.2, mutation_scale=16))
        b.plot(p0, -i, "o", color="#9AA8BA", ms=9, zorder=3)
        b.text(p0, -i + 0.22, f"{p0:.0f}", ha="center", fontsize=11, color=INK)
        b.text(p1, -i + 0.22, f"{p1:.0f}", ha="center", fontsize=11, color=RED if p1 > p0 else "#2E3A4F", fontweight="bold")
    po = 100 * H_["ours"]["fin"] / H_["ours"]["n"]
    b.axvline(po, color=RED, lw=1.2, ls=(0, (4, 3)))
    b.text(po - 1.5, 0.62, f"ours {po:.0f} %", ha="right", fontsize=10.5, color=RED)
    b.set_yticks([0, -1], ["INDI", "L1 adaptive"]); b.tick_params(axis="y", length=0)
    b.set_ylim(-1.5, 0.85); b.set_xlim(0, 100); b.set_xlabel("Flights completed (%)")
    b.xaxis.grid(True, color=GRID, lw=0.8); b.set_axisbelow(True); b.spines["left"].set_visible(False)
    panel(b, "b", "Our gust stiffening added to a baseline")
    fig.subplots_adjust(left=0.2, right=0.985, top=0.88, bottom=0.25)
    fig.text(0.005, 0.005, "Development set, heavy parcels (0.3-0.5 kg), strong gusts; 120 flights per bar; error bars: 95 % Wilson intervals.",
             fontsize=10, color=MUTED, ha="left", va="bottom")
    save(fig, "fig_ablation.png")


# ------------------------------------------------------------------ 5. stability map
def fig_stability():
    import stability as ST
    zeta = CFG["settings"]["ours"]["zeta"]
    rs = np.logspace(0, 1.6, 120)
    band = np.array([ST.interval_discrete(r) for r in rs])
    ub = np.array([ST.interval_continuous(r)[1] for r in rs])
    pts = {}
    for arm in (0.0, 0.005):
        Id, Ie = ST.joint_inertias(0.5, arm)
        for j in (1, 2, 3):
            K = ST.KP[j]
            D = max(ST.KD0[j], 2 * zeta * np.sqrt(K * Id[j]))
            I = Ie[j]
            r = ST.W_F / np.sqrt(K / I)
            pts[(arm, j)] = (r, D / (2 * np.sqrt(K * I)), ST.discrete_radius(I, K, D) < 1)
    fig, ax = plt.subplots(figsize=(6.6, 4.75))
    ax.fill_between(rs, band[:, 0], np.minimum(band[:, 1], 8), color="#E3EFE3", lw=0)
    ax.plot(rs, np.where(ub < 7.99, ub, np.nan), color="#4D7A4D", lw=1.4, ls=(0, (5, 3)))
    ax.text(9.0, 5.6, "Routh-Hurwitz bound\nζ < r (continuous time)", fontsize=10.5, color="#4D7A4D", ha="left")
    ax.text(16, 1.0, "stable\n(500 Hz loop)", fontsize=11, color="#4D7A4D", ha="center")
    jn = {1: "shoulder", 2: "elbow", 3: "wrist"}
    for j in (1, 2, 3):
        (r0, z0, ok0), (r1, z1, ok1) = pts[(0.0, j)], pts[(0.005, j)]
        ax.add_patch(FancyArrowPatch((r0, z0), (r1, z1), arrowstyle="-|>", mutation_scale=13, color="#999999", lw=1.2, shrinkA=7, shrinkB=7))
        ax.plot(r0, z0, "o", ms=9, mfc="white", mec="#2E3A4F", mew=1.8, zorder=4)
        ax.plot(r1, z1, "o", ms=9, color=RED, zorder=4)
        ax.text(r0 * 0.88, z0, jn[j], ha="right", va="center", fontsize=10.5, color="#2E3A4F")
    ax.plot([], [], "o", ms=8, mfc="white", mec="#2E3A4F", mew=1.8, label="no armature: unstable")
    ax.plot([], [], "o", ms=8, color=RED, label="armature 0.005 kg m²: stable")
    ax.legend(loc="upper left", fontsize=10.5, handletextpad=0.3, borderaxespad=0.2)
    ax.set_xscale("log"); ax.set_xlim(0.45, 40); ax.set_ylim(0, 8)
    ax.set_xticks([0.5, 1, 2, 5, 10, 20], ["0.5", "1", "2", "5", "10", "20"]); ax.minorticks_off()
    ax.set_xlabel("r = speed-filter bandwidth / joint natural frequency")
    ax.set_ylabel("Effective damping ratio ζ")
    ygrid(ax)
    fig.subplots_adjust(left=0.12, right=0.97, top=0.97, bottom=0.14)
    save(fig, "fig_stability.png")


# ------------------------------------------------------------------ 6. equations (for the method and stability slides)
def fig_equations():
    eqs = {"eq_observer.png": (r"$\hat{F}_w = K_o\,\left(m\,v - p_0 - \int (T\,R\,e_3 - m\,g\,e_3 + \hat{F}_w)\,dt\right)$", 5.6),
           "eq_damping.png": (r"$D_j = \max\left(D_{0,j},\; 2\,\zeta\,\sqrt{K_j\, I_j(\hat{m})}\right)$", 4.4),
           "eq_charpoly.png": (r"$I s^4 + 2 I \omega_f s^3 + (I \omega_f^2 + K) s^2 + (D \omega_f^2 + 2 K \omega_f)\, s + K \omega_f^2 = 0$", 5.6)}
    for name, (tex, w) in eqs.items():
        plt.rcParams["mathtext.fontset"] = "stixsans"
        fig = plt.figure(figsize=(w, 0.5))
        fig.text(0.0, 0.5, tex, fontsize=17, va="center", ha="left", color=INK)
        OUT.mkdir(parents=True, exist_ok=True)
        fig.savefig(OUT / name, transparent=True, bbox_inches="tight", pad_inches=0.04)
        plt.close(fig)
        print("wrote", name)


if __name__ == "__main__":
    which = sys.argv[1:] or ["main", "criteria", "robust", "ablation", "stability", "equations"]
    for w in which:
        globals()[f"fig_{w}"]()
# Cups_Y1106
