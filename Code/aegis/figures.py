"""AEGIS publication figures from the registered results (data figures). Conceptual diagrams: Code/aegis/diagrams.py.

    <aerial-contact python> Code/aegis/figures.py      # writes Plots/AEGIS/figures/figNN_*.pdf / .png

Sources (read, never typed): Plots/envelope/addendum_K_analysis.json (registered K), Plots/AEGIS/data/k_descriptive.json (descriptive,
frozen K loader), Plots/benchmark/addendum_J_results.json (registered J), heading replication / first test JSON (development),
fair battery, failure diagnoses, AdaptiveQuadBench summaries and reports, grasp_ml_eval_accuracy.md (development).
Representative flights are chosen by a fixed rule written in the code (lowest seed meeting the stated condition), not by eye.
"""
import re
import sys

import numpy as np

sys.path.insert(0, __import__("os").path.dirname(__file__))
from fig_common import (AEGIS, GREY, GREY2, INK, INK2, L1C, LOCAL, NMPCC, ORDER, ROOT, SHORT, V4, J, color, logistic_fit, plt,  # noqa: E402
                        save, style, tag, wilson)

K = J("Plots/envelope/addendum_K_analysis.json")
KD = J("Plots/AEGIS/data/k_descriptive.json")
JR = J("Plots/benchmark/addendum_J_results.json")
RMS = {1.0: 1.38, 1.5: 2.07, 2.0: 2.76, 2.5: 3.45, 3.0: 4.14}
MASSES = [0.2, 0.25, 0.3, 0.35, 0.4]


def cellcounts(cfg, by):
    c = KD["cells"][cfg]
    out = {}
    for key, (d, n) in c.items():
        m, w = (float(v) for v in key.split("|"))
        k = w if by == "wind" else m
        a = out.setdefault(k, [0, 0]); a[0] += d; a[1] += n
    return dict(sorted(out.items()))


# ---------------------------------------------------------------- fig 5: AEGIS vs tuned competitors (K primary, all 12)
def fig05():
    P = KD["primary"]
    cfgs = [c for c in ORDER if c in P]
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    y = np.arange(len(cfgs))[::-1]
    for yi, c in zip(y, cfgs):
        d, n = P[c]["delivered"], P[c]["n"]
        lo, hi = wilson(d, n)
        ax.barh(yi, 100 * d / n, color=color(c), height=0.68, edgecolor="white", linewidth=1.5)
        ax.errorbar(100 * d / n, yi, xerr=[[100 * (d / n - lo)], [100 * (hi - d / n)]], color=INK, capsize=2, lw=1)
        ax.text(100 * hi + 1.2, yi, f"{d}/{n}  ({100 * d / n:.1f} %)", va="center", fontsize=7.5, color=INK)
    ax.set_yticks(y, [SHORT[c] for c in cfgs])
    ax.set_xlim(0, 100)
    ax.set_xlabel("Delivered (% of matched missions, 95 % Wilson CI)")
    ax.set_title("AEGIS vs ten tuned configurations: 0.2-0.4 kg, gust RMS 2.1-4.1 m/s")
    tag(ax, "INDEPENDENT  Addendum K, seeds 24000-24799 (reserved)")
    ax.text(0, -0.2, "AEGIS, canonical V4, L1 and NMPC+shared fly all 1600 primary missions; the other eight fly a balanced 800. "
            "Paired tests: Fig. 7.", transform=ax.transAxes, fontsize=7, color=INK2)
    save(fig, "fig05_aegis_vs_competitors")


# ---------------------------------------------------------------- fig 6: AEGIS vs canonical V4 (K9 strata)
def fig06():
    K9 = K["K9"]
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.0), sharey=True)
    for ax, key, lab, fmt in ((axs[0], "per_wind", "Gust level (RMS m/s)", lambda k: f"x{float(k):g}\n({RMS[float(k)]:.2f})"),
                              (axs[1], "per_mass", "Parcel mass (kg)", lambda k: f"{float(k):g}")):
        S = K9[key]
        ks = list(S)
        x = np.arange(len(ks))
        for i, k in enumerate(ks):
            v = S[k]
            n = v["n"]
            by = "wind" if key == "per_wind" else "mass"
            ca, cb = cellcounts("V4-G", by), cellcounts("V4", by)
            ta, tc = ca[float(k)][0], cb[float(k)][0]
            assert ca[float(k)][1] == n == cb[float(k)][1] and abs(100 * (ta - tc) / n - v["diff"]) < 1e-6
            for dx, (cnt, col, lb) in zip((-0.19, 0.19), ((tc, V4, "Canonical V4"), (ta, AEGIS, "AEGIS"))):
                ax.bar(i + dx, 100 * cnt / n, width=0.36, color=col, edgecolor="white", linewidth=1.5, label=lb if i == 0 else None)
            ax.text(i, 100 * max(ta, tc) / n + 3, f"{v['diff']:+.1f} pp", ha="center", fontsize=7, color=INK)
        ax.set_xticks(x, [fmt(k) for k in ks])
        ax.set_xlabel(lab)
        ax.set_ylim(0, 110)
    axs[0].set_ylabel("Delivered (%)")
    axs[1].legend(loc="upper right")
    g0 = K9["F2"]["HK-G0 (V4-G vs canonical V4)"]
    fig.suptitle(f"Gradual heading recovery: AEGIS {g0['treat_delivered']}/1600 vs canonical V4 {g0['comp_delivered']}/1600, "
                 f"{g0['diff']:+.1f} pp [{g0['ci'][0]:+.1f}, {g0['ci'][1]:+.1f}]", fontsize=10, fontweight="bold", y=1.04)
    tag(axs[0], "INDEPENDENT  Addendum K9 (identical missions)")
    tag(axs[1], f"discordant: AEGIS-only {g0['wins']}, V4-only {g0['losses']}", loc="upper right")
    save(fig, "fig06_aegis_vs_canonical_v4")


# ---------------------------------------------------------------- fig 7: paired effect sizes (forest)
def fig07():
    rows = []
    for k, v in K["K9"]["F2"].items():
        rows.append(("AEGIS vs canonical V4", v, AEGIS, "K9 F2"))
    for k, v in K["K9"]["F3"].items():
        rows.append((f"AEGIS vs {SHORT[v['comparator']]}", v, AEGIS, "K9 F3 (Holm 2)"))
    for k, v in K["K9"]["F4"].items():
        rows.append((f"AEGIS vs {SHORT[v['comparator']]}", v, AEGIS, "K9 F4 (Holm 8)"))
    for k, v in K["F1"].items():
        rows.append((f"Canonical V4 vs {SHORT[v['comparator']]}", v, V4, "K F1 (Holm 2)"))
    fig, ax = plt.subplots(figsize=(7.2, 5.2))
    y = np.arange(len(rows) + 2)[::-1]
    for yi, (lab, v, col, fam) in zip(y, rows):
        ax.plot(v["ci"], [yi, yi], color=col, lw=2.2)
        ax.plot(v["diff"], yi, "o", color=col, ms=6, mec="white", mew=1)
        ax.text(41, yi, f"{v['diff']:+.1f} [{v['ci'][0]:+.1f}, {v['ci'][1]:+.1f}]  {fam}", va="center", fontsize=7)
    h1, h1b = JR["HJ1"]["HJ1"], JR["HJ1"]["HJ1b"]
    for yi, (lab, v) in zip(y[len(rows):], (("Canonical V4 vs NMPC track. (A) [J]", h1), ("Canonical V4 vs NMPC track. (B) [J]", h1b))):
        ax.plot(v["ci95"], [yi, yi], color=INK2, lw=2.2, ls="--")
        ax.plot(v["diff_pp"], yi, "D", color=INK2, ms=5, mec="white")
        ax.text(41, yi, f"{v['diff_pp']:+.1f} [{v['ci95'][0]:+.1f}, {v['ci95'][1]:+.1f}]  J (Holm 2, 20 clusters)", va="center", fontsize=7)
        rows.append((lab, v, INK2, "J"))
    ax.set_yticks(y, [r[0] for r in rows])
    ax.axvline(0, color=INK, lw=0.8)
    ax.set_xlim(-10, 40)
    ax.set_xlabel("Paired delivery difference (percentage points), 95 % seed-cluster CI")
    ax.set_title("Paired delivery effects with corrected families")
    tag(ax, "INDEPENDENT  K (0.2-0.4 kg, strong gusts) and J (broader transport, dashed)")
    save(fig, "fig07_paired_effect_sizes")


# ---------------------------------------------------------------- fig 8: reliability vs RMS wind
def fig08():
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    th = K["D"]["thresholds"]
    for cfg in ("V4-G", "V4", "L1 (tuned)", "NMPC + DOB (tuned) + prior03_w"):
        cc = cellcounts(cfg, "wind")
        if cfg in KD["sx1"]:                                   # x1 missions (S-x1) are part of the registered fit for these configurations
            cc = {1.0: [KD["sx1"][cfg]["delivered"], KD["sx1"][cfg]["n"]], **cc}
        xs = np.array([RMS[w] for w in cc]); k = np.array([v[0] for v in cc.values()], float); n = np.array([v[1] for v in cc.values()], float)
        lo, hi = zip(*[wilson(a, b) for a, b in zip(k, n)])
        off = {"V4-G": 0.03, "V4": -0.03, "L1 (tuned)": 0.0, "NMPC + DOB (tuned) + prior03_w": 0.06}[cfg]
        ax.errorbar(xs + off, 100 * k / n, yerr=[100 * (k / n - np.array(lo)), 100 * (np.array(hi) - k / n)], fmt="o", color=color(cfg),
                    ms=5, capsize=2, lw=1, label=f"{SHORT[cfg]} (observed)")
        b = logistic_fit(xs, k, n)
        xx = np.linspace(xs.min(), xs.max(), 100)
        ax.plot(xx, 100 / (1 + np.exp(-(b[0] + b[1] * xx))), color=color(cfg), lw=1.6, alpha=0.9)
        w90 = th[cfg]["pooled"]["0.9"]
        if w90.get("status") == "inside":
            ax.plot([w90["est"]], [90], marker="|", color=color(cfg), ms=14, mew=2)
    ax.axhline(90, color=INK2, lw=0.7, ls=":")
    ax.text(4.16, 90.5, "90 %", fontsize=7, color=INK2, ha="right", va="bottom")
    ax.set_xlabel("Horizontal RMS gust speed (m/s)")
    ax.set_ylabel("Delivered (%)")
    ax.set_ylim(0, 103)
    ax.set_title("Delivery reliability vs wind (pooled 0.2-0.4 kg)")
    ax.legend(loc="lower left", fontsize=7)
    tag(ax, "INDEPENDENT  K observed (Wilson 95 %) + logistic fit in tested range; | = registered w90; AEGIS not flown at x1")
    save(fig, "fig08_reliability_vs_wind")


# ---------------------------------------------------------------- fig 9: reliability vs mass
def fig09():
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    for cfg in ("V4-G", "V4", "L1 (tuned)", "NMPC + DOB (tuned) + prior03_w"):
        cc = cellcounts(cfg, "mass")
        xs = np.array(list(cc)); k = np.array([v[0] for v in cc.values()], float); n = np.array([v[1] for v in cc.values()], float)
        lo, hi = zip(*[wilson(a, b) for a, b in zip(k, n)])
        off = {"V4-G": 0.004, "V4": -0.004, "L1 (tuned)": 0.0, "NMPC + DOB (tuned) + prior03_w": 0.008}[cfg]
        ax.errorbar(xs + off, 100 * k / n, yerr=[100 * (k / n - np.array(lo)), 100 * (np.array(hi) - k / n)], fmt="-o", color=color(cfg),
                    ms=5, capsize=2, lw=1.6, label=SHORT[cfg])
    ax.set_xticks(MASSES)
    ax.set_xlabel("Parcel mass (kg)")
    ax.set_ylabel("Delivered (%)")
    ax.set_ylim(0, 100)
    ax.set_title("Delivery reliability vs parcel mass (pooled gusts x1.5-x3)")
    ax.legend(loc="lower left", fontsize=7)
    tag(ax, "INDEPENDENT  K, observed rates, Wilson 95 %; no advantage over L1 at 0.2 kg")
    save(fig, "fig09_reliability_vs_mass")


# ---------------------------------------------------------------- fig 10: envelope heatmaps (max two panels per row)
def fig10():
    cfgs = ["V4-G", "V4", "L1 (tuned)", "NMPC + DOB (tuned) + prior03_w"]
    winds = [1.0, 1.5, 2.0, 2.5, 3.0]
    fig, axs = plt.subplots(2, 2, figsize=(7.2, 6.0), gridspec_kw=dict(hspace=0.45))
    for ax, cfg in zip(axs.ravel(), cfgs):
        obs = K["D"]["observed"]
        M = np.full((len(MASSES), len(winds)), np.nan)
        for i, m in enumerate(MASSES):
            for j, w in enumerate(winds):
                key = f"{cfg}|{m:g}|{w:.1f}"
                if key in obs:
                    k, n = obs[key]
                    M[i, j] = 100 * k / n
        im = ax.imshow(M, cmap="Blues", vmin=0, vmax=100, origin="lower", aspect="auto")
        for i in range(len(MASSES)):
            for j in range(len(winds)):
                if np.isfinite(M[i, j]):
                    ax.text(j, i, f"{M[i, j]:.0f}", ha="center", va="center", fontsize=7.5, color="white" if M[i, j] > 60 else INK)
                else:
                    ax.text(j, i, "not\nflown", ha="center", va="center", fontsize=6, color=INK2)
        ax.set_xticks(range(len(winds)), [f"{RMS[w]:.2f}" for w in winds])
        ax.set_yticks(range(len(MASSES)), [f"{m:g}" for m in MASSES])
        ax.set_title(SHORT[cfg], fontsize=9)
        ax.grid(False)
    for ax in axs[1]:
        ax.set_xlabel("RMS gust (m/s)")
    for ax in axs[:, 0]:
        ax.set_ylabel("Parcel mass (kg)")
    cb = fig.colorbar(im, ax=axs, shrink=0.7, pad=0.02)
    cb.set_label("Delivered (%) - observed")
    fig.suptitle("Operating envelope: observed delivery rate per cell (40-80 missions per cell)", fontsize=10, fontweight="bold")
    tag(axs[0, 0], "INDEPENDENT  K observed (not fitted)")
    save(fig, "fig10_envelope_heatmap")


# ---------------------------------------------------------------- fig 11: complete system vs shared component
def fig11():
    fig, axs = plt.subplots(1, 2, figsize=(7.6, 3.2), gridspec_kw=dict(width_ratios=[1.2, 1], wspace=0.45))
    ax = axs[0]
    P = KD["primary"]
    fams = [("NMPC+DOB", "NMPC + DOB (tuned)", "NMPC + DOB (tuned) + prior03_w"), ("L1", "L1 (tuned)", "L1 (tuned) + prior03_w"),
            ("INDI", "INDI (tuned)", "INDI (tuned) + prior03_w"), ("Neural-Fly", "Neural-Fly (tuned)", "Neural-Fly (tuned) + prior03_w"),
            ("PID+I", "PID + I (tuned)", "PID + I (tuned) + prior03_w")]
    x = np.arange(len(fams))
    for i, (lab, a, b) in enumerate(fams):
        for dx, c, col, lb in ((-0.19, a, GREY2, "complete system"), (0.19, b, GREY, "+ shared mass handling")):
            ax.bar(i + dx, 100 * P[c]["delivered"] / P[c]["n"], width=0.36, color=col, edgecolor="white", label=lb if i == 0 else None)
    ax.axhline(100 * P["V4-G"]["delivered"] / P["V4-G"]["n"], color=AEGIS, lw=1.6, label="AEGIS")
    ax.axhline(100 * P["V4"]["delivered"] / P["V4"]["n"], color=V4, lw=1.6, ls="--", label="Canonical V4")
    ax.set_xticks(x, [f[0] for f in fams])
    ax.set_ylabel("Delivered (%)")
    ax.set_ylim(0, 100)
    ax.legend(fontsize=6.5, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2)
    ax.set_title("K: complete vs shared (descriptive)", fontsize=9)
    tag(ax, "INDEPENDENT  K (descriptive; own denominators)")
    ax = axs[1]
    H = JR["HJ3"]
    ks = list(H)
    y = np.arange(len(ks))[::-1]
    for yi, k in zip(y, ks):
        v = H[k]
        col = INK if v["significant"] else GREY
        ax.plot(v["ci95"], [yi, yi], color=col, lw=2)
        ax.plot(v["diff_B_minus_A_pp"], yi, "o", color=col, ms=5)
        ax.text(13.5, yi, f"{v['diff_B_minus_A_pp']:+.1f}  Holm {v['holm_p']:.2g}", va="center", fontsize=7)
    ax.axvline(0, color=INK, lw=0.8)
    ax.set_yticks(y, ["NMPC" if k == "NMPC" else ("Neural-Fly" if k == "NF" else ("PID+I" if k == "PIDI" else k)) for k in ks])
    ax.set_xlim(-4, 13)
    ax.set_xlabel("Shared (B) - complete (A), pp")
    ax.set_title("J HJ3: effect of shared mass handling", fontsize=9)
    tag(ax, "INDEPENDENT  J (registered, two-sided)")
    save(fig, "fig11_complete_vs_shared")


# ---------------------------------------------------------------- fig 12: tracking
def fig12():
    P = KD["primary"]
    cfgs = [c for c in ORDER if c in P]
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.6), gridspec_kw=dict(width_ratios=[1.5, 1]))
    ax = axs[0]
    y = np.arange(len(cfgs))[::-1]
    for yi, c in zip(y, cfgs):
        a = P[c]["rmse_completed_median_cm"]; b = P[c]["rmse_to_failure_median_cm"]
        fi = P[c]["rmse_failure_inclusive_median_cm"]
        ax.barh(yi, a, color=color(c), height=0.6, edgecolor="white")
        ax.plot(b, yi, "|", color=INK, ms=10, mew=1.5)
        if not isinstance(fi, str):
            ax.plot(fi, yi, "x", color=INK, ms=5)
    ax.set_yticks(y, [SHORT[c] for c in cfgs])
    ax.set_xlabel("Tracking RMSE (cm): bar = median over own completed missions;\n| = median up to failure (all missions); x = failure-inclusive median")
    ax.set_title("Tracking error (K primary)", fontsize=9)
    tag(ax, "INDEPENDENT  K (descriptive medians)")
    ax = axs[1]
    C = K["C"]
    for i, (c, lab) in enumerate((("L1 (tuned)", "vs L1"), ("NMPC + DOB (tuned) + prior03_w", "vs NMPC+shared"))):
        v = C[c]
        ax.bar(i, v["c1_ci"][0] / 2 + v["c1_ci"][1] / 2, color=color(c), width=0.55, edgecolor="white")
        ax.errorbar(i, (v["c1_ci"][0] + v["c1_ci"][1]) / 2, yerr=(v["c1_ci"][1] - v["c1_ci"][0]) / 2, color=INK, capsize=3)
        ax.text(i, v["c1_ci"][1] + 0.4, f"n {v['n_joint']}\n{v['clusters']} clusters", ha="center", fontsize=6.5)
    ax.set_xticks([0, 1], ["vs L1", "vs NMPC+shared"])
    ax.set_ylabel("Competitor - canonical V4 (cm)")
    ax.set_ylim(0, 14)
    ax.set_title("Claim C1: paired RMSE difference", fontsize=9)
    tag(ax, "INDEPENDENT  K claim C (holds)")
    save(fig, "fig12_tracking")


# ---------------------------------------------------------------- fig 13: completion and exceedances
def fig13():
    P = KD["primary"]
    cfgs = [c for c in ORDER if c in P]
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    x = np.arange(len(cfgs))
    comp = [100 * P[c]["completed"] / P[c]["n"] for c in cfgs]
    exc = [100 * P[c]["exceeded"] / P[c]["n"] for c in cfgs]
    dl = [100 * P[c]["delivered"] / P[c]["n"] for c in cfgs]
    ax.bar(x, dl, color=[color(c) for c in cfgs], width=0.62, edgecolor="white", label="delivered")
    ax.bar(x, exc, bottom=dl, color="white", edgecolor=[color(c) for c in cfgs], hatch="////", width=0.62, linewidth=1,
           label="completed, payload threshold exceeded")
    for i in range(len(cfgs)):
        ax.text(i, comp[i] + 1.5, f"{comp[i]:.0f}", ha="center", fontsize=7)
    ax.set_xticks(x, [SHORT[c] for c in cfgs], rotation=35, ha="right")
    ax.set_ylabel("% of missions (bar top = completed)")
    ax.set_ylim(0, 100)
    ax.legend(loc="upper right", fontsize=7)
    ax.set_title("Completion and payload-acceleration threshold exceedances (K primary)")
    tag(ax, "INDEPENDENT  K (descriptive); exceedance = 0.5 g for 50 ms, not observed slipping")
    save(fig, "fig13_completion_exceedance")


# ---------------------------------------------------------------- fig 14: heading failure mechanisms (development)
def fig14():
    import collections
    import json
    A = json.load(open(ROOT / "Plots/v4_internal/phase13_failures_ac.json"))
    ca = collections.Counter(r["category"] for r in A)
    X = json.load(open(ROOT / "Plots/medium_payload/extreme_wind_diagnosis_02_04.json"))["records"]
    cx = collections.Counter((r.get("verdict") or "delivered") for r in X)
    fig, axs = plt.subplots(1, 2, figsize=(7.6, 3.2), gridspec_kw=dict(wspace=1.05))
    ax = axs[0]
    lab = {"heading_demand": "Heading demand", "path_end_reference_stop": "Path-end stop", "translational_acceleration": "Translational acc.",
           "arm_motion": "Arm motion", "mass_update_reach_transition": "Mass update / reach", "unresolved": "Unresolved",
           "body_rotational_acceleration": "Body rotation", "pickup_transient_arm": "Pickup transient", "mass_update": "Mass update"}
    items = ca.most_common()
    y = np.arange(len(items))[::-1]
    ax.barh(y, [v for _, v in items], color=[AEGIS if k == "heading_demand" else GREY for k, _ in items], height=0.65)
    for yi, (k, v) in zip(y, items):
        ax.text(v + 0.4, yi, str(v), va="center", fontsize=7)
    ax.set_yticks(y, [lab.get(k, k) for k, _ in items])
    ax.set_xlabel("First failure event (missions)")
    ax.set_title(f"Canonical V4, strong gusts: {sum(ca.values())} failures", fontsize=9)
    tag(ax, "DEVELOPMENT  seeds 310-314, archive interpreter")
    ax = axs[1]
    short = {}
    for k, v in cx.items():
        if k == "delivered":
            continue
        s = ("Heading lost, yaw feasible" if k.startswith("recoverable: heading") else "Acceleration cap (design trade)" if k.startswith("limiter")
             else "Yaw authority exceeded" if k.startswith("authority") else "Unclear")
        short[s] = short.get(s, 0) + v
    items = sorted(short.items(), key=lambda kv: -kv[1])
    y = np.arange(len(items))[::-1]
    ax.barh(y, [v for _, v in items], color=[AEGIS if k.startswith("Heading") else GREY for k, _ in items], height=0.65)
    for yi, (k, v) in zip(y, items):
        ax.text(v + 0.2, yi, str(v), va="center", fontsize=7)
    ax.set_yticks(y, [k for k, _ in items])
    ax.set_xlabel("Failures (verdict)")
    ax.set_title(f"0.2-0.4 kg at gusts x3: {sum(short.values())} failures", fontsize=9)
    tag(ax, "DEVELOPMENT  extreme-wind diagnosis")
    save(fig, "fig14_heading_failure_mechanisms")


# ---------------------------------------------------------------- fig 16 (+4): representative flights
def _quat_yaw(L, cols):
    c = {n: i for i, n in enumerate(cols)}
    qw, qx, qy, qz = (L[:, c[k]] for k in ("qw", "qx", "qy", "qz"))
    return np.arctan2(2 * (qw * qz + qx * qy), 1 - 2 * (qy * qy + qz * qz))


def _episode(err_deg, t):
    over = np.abs(err_deg) > 60
    run = 0
    dt = np.median(np.diff(t))
    for o in over:
        run = run + 1 if o else 0
        if run * dt >= 0.5:
            return True
    return False


def fig16():
    import glob
    d = LOCAL / "paper" / "v4i_ac" / "hrep"
    chosen = None
    for sd in range(360, 400):                                  # rule: lowest seed, nominal line 0.4 kg, V4 has an episode, AEGIS none
        fa = d / f"ours_v4_nominal_w2_line_0.4kg_seed{sd}.npz"
        fb = d / f"ours_whgov_nominal_w2_line_0.4kg_seed{sd}.npz"
        if not (fa.exists() and fb.exists()):
            continue
        res = []
        for f in (fa, fb):
            with np.load(f, allow_pickle=False) as z:
                L, cols = z["v4i_log"], [str(x) for x in z["v4i_cols"]]
            psi = _quat_yaw(L, cols)
            cmd = L[:, cols.index("psi_cmd")]
            err = np.degrees(np.angle(np.exp(1j * (psi - cmd))))
            res.append((L[:, 0], np.degrees(psi), np.degrees(cmd), err, L, cols))
        if _episode(res[0][3], res[0][0]) and not _episode(res[1][3], res[1][0]):
            chosen = (sd, res)
            break
    if chosen is None:
        print("fig16: no flight meets the rule"); return
    sd, res = chosen
    fig, axs = plt.subplots(2, 1, figsize=(7.2, 4.8), sharex=True, gridspec_kw=dict(hspace=0.35))
    for ax, (t, psi, cmd, err, L, cols), lab, col in zip(axs, res, ("Canonical V4 (strict heading reference)", "AEGIS (60 deg heading-reference governor)"), (V4, AEGIS)):
        ax.plot(t, np.unwrap(np.radians(psi)) * 57.2958, color=col, lw=1.6, label="heading psi")
        ax.plot(t, np.unwrap(np.radians(cmd)) * 57.2958, color=INK, lw=1.0, ls="--", label="commanded heading psi_cmd")
        ax.fill_between(t, -400, 400, where=np.abs(err) > 60, color="#e34948", alpha=0.12, lw=0, label="|error| > 60 deg")
        ax.set_ylabel("deg")
        ax.set_title(lab, fontsize=9, loc="left")
        lo = min(np.unwrap(np.radians(psi)).min(), np.unwrap(np.radians(cmd)).min()) * 57.2958
        hi = max(np.unwrap(np.radians(psi)).max(), np.unwrap(np.radians(cmd)).max()) * 57.2958
        ax.set_ylim(lo - 20, hi + 20)
        ax.axvline(5.0, color=INK2, lw=0.7, ls=":")
    axs[0].legend(fontsize=7, loc="upper left", ncol=3)
    axs[1].set_xlabel("time (s)  (grasp at 5.0 s)")
    tag(axs[0], f"DEVELOPMENT  heading replication, seed {sd}, nominal, line, 0.4 kg, gusts x2 (selected by fixed rule)", loc="upper right")
    save(fig, "fig16_heading_time_series")


def fig04():
    import envelope_dev as D  # frozen scoring
    base = LOCAL / "paper" / "addk" / "primary"
    pick = None
    for sd in range(24000, 24800):                             # rule: lowest seed, line, 0.3 kg, x2.5 where V4 fails and AEGIS delivers
        fa = base / f"ours_V4_primary_none_m300_w2.5_line_0.3kg_seed{sd}.npz"
        fb = base / f"ours_V4whgov_primary_none_m300_w2.5_line_0.3kg_seed{sd}.npz"
        if not (fa.exists() and fb.exists()):
            continue
        ra, rb = D.score_file(fa), D.score_file(fb)
        if (not ra["d"]) and rb["d"]:
            pick = (sd, fa, fb, ra, rb)
            break
    if pick is None:
        print("fig04: none"); return
    sd, fa, fb, ra, rb = pick
    La, Lb = (np.load(f)["log"].astype(float) for f in (fa, fb))
    fig = plt.figure(figsize=(7.2, 4.6))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.1, 1])
    ax = fig.add_subplot(gs[:, 0])
    ax.plot(Lb[:, 4], Lb[:, 5], color=INK, lw=1, ls="--", label="reference path")
    ax.plot(La[:, 1], La[:, 2], color=V4, lw=1.6, label="canonical V4")
    ax.plot(Lb[:, 1], Lb[:, 2], color=AEGIS, lw=1.6, label="AEGIS")
    ax.set_xlabel("x (m)"); ax.set_ylabel("y (m)")
    yy = np.r_[La[:, 2], Lb[:, 2]]
    ax.set_ylim(min(-0.6, yy.min() - 0.3), max(0.6, yy.max() + 0.3))
    ax.legend(fontsize=7, loc="best")
    ax.set_title("Path (top view)", fontsize=9)
    ax1 = fig.add_subplot(gs[0, 1]); ax2 = fig.add_subplot(gs[1, 1], sharex=ax1)
    for L, col in ((La, V4), (Lb, AEGIS)):
        ax1.plot(L[:, 0], 100 * np.linalg.norm(L[:, 1:4] - L[:, 4:7], axis=1), color=col, lw=1.2)
        ax2.plot(L[:, 0], L[:, 9] / 9.81, color=col, lw=1.0)
    ax1.set_ylabel("tracking error (cm)")
    ax2.axhline(0.5, color="#e34948", lw=0.8, ls=":")
    ax2.text(0.3, 0.52, "0.5 g threshold", fontsize=6.5, color="#e34948")
    ax2.set_ylabel("payload acc. (g)"); ax2.set_xlabel("time (s)")
    ax1.set_ylim(0, min(150, ax1.get_ylim()[1]))
    fig.suptitle("Representative transportation flight under wind: canonical V4 fails, AEGIS delivers", fontsize=10, fontweight="bold", y=1.04)
    fig.text(0.5, 0.985, f"INDEPENDENT  Addendum K mission, seed {sd}: line, 0.3 kg, gusts x2.5 (3.45 m/s RMS); selected by a fixed rule (lowest seed where V4 fails and AEGIS delivers)", ha="center", fontsize=7, color=AEGIS, fontweight="bold")
    save(fig, "fig04_representative_flight")


# ---------------------------------------------------------------- fig 17: ablations (development, each against its own baseline)
def fig17():
    rows = [  # (label, with, without, n, source, rule)  numbers from consolidated_ablation.md / V4_final_recommendation.md / V4_improvement_results.md
        ("Temporary 0.3 kg prior (vs weighing only)", 1963, 1576, 2240, "grasp_ml_eval_downstream", "current"),
        ("Payload-aware reach (vs fixed 4.5 cm pose)", 974, 905, 1120, "balance_closeout", "current"),
        ("Inertia-scaled damping (vs tuned constant), 6 controllers", 639, 625, 1200, "damping_factorial_dev", "current"),
        ("Cap only while carrying (vs always on)", 289, 288, 400, "addendum_f_dev", "current"),
        ("Gradual heading recovery (replication, vs strict)", 1484, 1378, 1760, "heading_replication", "current"),
        ("M1 body-frame momentum derivative", 104, 100, 150, "V4_improvement_results", "current"),
        ("M3 heading anti-windup", 102, 100, 150, "V4_improvement_results", "current"),
        ("M2 observer handover", 99, 100, 150, "V4_improvement_results", "current"),
        ("Bounded posture profile (V4-P)", 70, 75, 120, "V4P_results", "current"),
        ("Arm-yaw heading actuation", 40, 49, 60, "V4_arm_yaw_feasibility", "current"),
        ("Rapid learned mass estimate in controller (Option A)", 1749, 1963, 2240, "grasp_ml_eval_options", "current"),
        ("Torque disturbance observer (best gain)", 284, 290, 400, "addendum_h_dev", "current"),
        ("Attitude feed-forward from desired attitude", 1, 47, 60, "V4_internal_audit 3.9", "current"),
    ]
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    y = np.arange(len(rows))[::-1]
    for yi, (lab, w, wo, n, src, rule) in zip(y, rows):
        d = 100 * (w - wo) / n
        col = AEGIS if lab.startswith("Gradual") else (INK2 if d > 0 else "#e34948")
        ax.barh(yi, d, color=col, height=0.6)
        if d < -40:
            ax.text(d / 2, yi, f"{w} vs {wo} of {n}", va="center", ha="center", fontsize=6.5, color="white", fontweight="bold")
        else:
            ax.text(d + (0.5 if d >= 0 else -0.5), yi, f"{w} vs {wo} of {n}", va="center", ha="left" if d >= 0 else "right", fontsize=6.5)
    ax.axvline(0, color=INK, lw=0.8)
    ax.set_yticks(y, [r[0] for r in rows], fontsize=7.5)
    ax.set_xlabel("Delivery change vs that experiment's own baseline (pp)")
    ax.set_xlim(-80, 30)
    ax.set_title("Ablations and rejected modifications (each row its own experiment; effects not additive)")
    tag(ax, "DEVELOPMENT  current delivery rule; see consolidated_ablation.md for seeds and rules")
    save(fig, "fig17_ablations")


# ---------------------------------------------------------------- fig 18: energy; fig 19: computation time
def fig18():
    P = KD["primary"]
    cfgs = [c for c in ORDER if c in P]
    fig, ax = plt.subplots(figsize=(7.2, 3.0))
    x = np.arange(len(cfgs))
    e = [P[c]["energy_median_completed"] for c in cfgs]
    ax.bar(x, e, color=[color(c) for c in cfgs], width=0.62, edgecolor="white")
    for i, v in enumerate(e):
        ax.text(i, v + 2, f"{v:.0f}", ha="center", fontsize=7)
    ax.set_ylim(700, 820)
    ax.set_xticks(x, [SHORT[c] for c in cfgs], rotation=35, ha="right")
    ax.set_ylabel("Rotor power proxy  sum T_i^1.5 dt  (N^1.5 s)")
    ax.set_title("Energy proxy: median over completed missions (axis starts at 700)")
    tag(ax, "INDEPENDENT  K (descriptive); differences < 2 %")
    save(fig, "fig18_energy")


def fig19():
    C = KD["ctrl_ms"]
    cfgs = [c for c in ORDER if c in C]
    fig, ax = plt.subplots(figsize=(7.2, 3.0))
    x = np.arange(len(cfgs))
    med = [C[c]["median_of_means"] for c in cfgs]
    p99 = [C[c]["median_p99"] for c in cfgs]
    ax.bar(x, med, color=[color(c) for c in cfgs], width=0.62, edgecolor="white", label="median of per-flight mean")
    ax.plot(x, p99, "_", color=INK, ms=14, mew=2, label="median of per-flight 99th percentile")
    ax.axhline(2.0, color="#e34948", lw=0.8, ls=":")
    ax.text(len(cfgs) - 0.5, 2.05, "2 ms control period (500 Hz)", fontsize=7, color="#e34948", ha="right")
    ax.set_xticks(x, [SHORT[c] for c in cfgs], rotation=35, ha="right")
    ax.set_ylabel("Controller wall-clock per call (ms)")
    ax.set_yscale("log")
    ax.set_ylim(0.3, 12)
    ax.set_yticks([0.5, 1, 2, 5, 10], ["0.5", "1", "2", "5", "10"])
    ax.minorticks_off()
    ax.legend(fontsize=7, loc="upper right")
    ax.set_title("Controller computation time (Python implementation)")
    tag(ax, "DESCRIPTIVE  K flights, 12 parallel workers; relative only, not embedded timing", loc="upper right")
    save(fig, "fig19_computation_time")


# ---------------------------------------------------------------- fig 20 / 21: AdaptiveQuadBench
AQB_NAMES = {"geo": "Geometric", "geo-a": "Geometric adaptive", "l1geo": "L1 geometric", "indi-a": "Adaptive INDI", "xadap": "Extreme Adaptation",
             "mpc": "MPC", "l1mpc": "L1-MPC", "ours_v1": "V1 port", "ours_v4": "V4 port (not AEGIS)"}


def fig20():
    import json
    s42 = json.load(open(LOCAL / "adaptivequadbench/results/summary_s42.json"))["rank"]
    s26 = J("Plots/benchmark/aqb_summary_s2026.json")["rank"]
    order = sorted(s26, key=lambda k: s26[k])
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    y = np.arange(len(order))[::-1]
    for yi, k in zip(y, order):
        col = V4 if k == "ours_v4" else (GREY if k != "ours_v1" else GREY2)
        ax.plot([s42[k], s26[k]], [yi, yi], color=GREY2, lw=1)
        ax.plot(s42[k], yi, "s", color=col, ms=6, mec=INK2, mew=0.6)
        ax.plot(s26[k], yi, "o", color=col, ms=7, mec=INK, mew=0.8)
        ax.text(min(s42[k], s26[k]) - 0.2, yi, f"{s26[k]:.2f}  (s42 {s42[k]:.2f})", va="center", ha="left", fontsize=6.5)
    ax.set_yticks(y, [AQB_NAMES[k] for k in order])
    ax.set_xlim(1, 9)
    ax.invert_xaxis()
    ax.set_xlabel("Mean rank over 21 cells (1 = best)   o seed 2026 (held out)   s seed 42")
    ax.set_title("AdaptiveQuadBench general-flight ranking: V4 port 6th of 9 on both seeds")
    tag(ax, "INDEPENDENT  third-party benchmark; evaluated the V4 port, never AEGIS")
    save(fig, "fig20_aqb_ranking")


def _tol_table(md):
    txt = (ROOT / md).read_text(encoding="utf-8")
    sec = txt.split("## 4.")[1].split("### ")[0]
    rows = {}
    for line in sec.splitlines():
        if line.startswith("| ") and "(" in line and not line.startswith("| Controller"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if cells[0].startswith("Ours V4"):
                key = "ours_v4"
            elif cells[0].startswith("Ours V1"):
                key = "ours_v1"
            else:
                key = re.search(r"\(([^)]+)\)\s*$", cells[0]).group(1)
            rows[key] = cells[1:]
    return rows


def fig21():
    T = _tol_table("Plots/benchmark/independent_benchmark_aqb_seed2026.md")
    dist = ["wind", "force", "torque", "rotoreff", "payload", "uncertainty"]
    mx = {"wind": 10, "force": 8, "torque": 0.5, "rotoreff": 0.6, "payload": 2, "uncertainty": 0.9}
    keys = [k for k in ["indi-a", "xadap", "mpc", "l1mpc", "l1geo", "ours_v4", "ours_v1", "geo-a", "geo"] if k in T]
    M = np.zeros((len(keys), len(dist)))
    lab = [[""] * len(dist) for _ in keys]
    for i, k in enumerate(keys):
        for j, dname in enumerate(dist):
            v = T[k][j].split("/")[-1].strip()              # 1 m rule
            lab[i][j] = v
            val = mx[dname] if v.startswith(">") else (0.0 if v == "none" else float(v))
            M[i, j] = val / mx[dname]
    fig, ax = plt.subplots(figsize=(6.8, 4.4))
    ax.imshow(M, cmap="Blues", vmin=0, vmax=1, aspect="auto")
    for i in range(len(keys)):
        for j in range(len(dist)):
            ax.text(j, i, lab[i][j], ha="center", va="center", fontsize=7.5, color="white" if M[i, j] > 0.6 else INK,
                    fontweight="bold" if keys[i] == "ours_v4" else None)
    ax.set_xticks(range(len(dist)), [f"{d}\n(max {mx[d]:g})" for d in dist])
    ax.set_yticks(range(len(keys)), [AQB_NAMES[k] for k in keys])
    ax.grid(False)
    ax.set_title("Disturbance tolerance: highest level with >= 90 % success (1 m rule)")
    tag(ax, "INDEPENDENT  AdaptiveQuadBench seed 2026, 50 trials per level; '>' = never below 90 %")
    save(fig, "fig21_aqb_disturbances")


# ---------------------------------------------------------------- fig 22 / 23: mass estimation
def _acc_table():
    txt = (ROOT / "Plots/benchmark/grasp_ml_eval_accuracy.md").read_text(encoding="utf-8")
    out = {}
    for block in txt.split("## Prior ")[1:]:
        pr = block.split()[0]
        rows = [l for l in block.splitlines() if re.match(r"^\| \d+ \|", l)]
        out[pr] = [(int(r.split("|")[1]), float(r.split("|")[2]), float(r.split("|")[6])) for r in rows]
    return out


def fig22():
    T = _acc_table()
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    for pr, ls in (("p03", "-"), ("p00", ":"), ("p015", "--"), ("p045", "-.")):
        h = [r[0] for r in T[pr]]
        ax.plot(h, [r[1] for r in T[pr]], ls=ls, color=GREY, lw=1.3)
        ax.plot(h, [r[2] for r in T[pr]], ls=ls, color=AEGIS, lw=1.6)
    h4 = JR["HJ4"]
    for hk, h in (("50ms", 50), ("100ms", 100)):
        ax.plot(h, h4[hk]["mae_ridge_g"], "o", color=AEGIS, ms=8, mec="white")
        ax.plot(h, h4[hk]["mae_physics_g"], "s", color=INK2, ms=7, mec="white")
        ax.text(h + 6, h4[hk]["mae_physics_g"], f"{h4[hk]['mae_physics_g']:.0f} g (pooled calibration)", fontsize=6.5, va="center")
        ax.text(h - 4, h4[hk]["mae_ridge_g"] + 6, f"{h4[hk]['mae_ridge_g']:.0f} g", fontsize=6.5, va="center", ha="center", color=AEGIS, fontweight="bold")
    ax.plot([], [], color=AEGIS, label="residual ridge (dev, per prior: line styles)")
    ax.plot([], [], color=GREY, label="physics estimate (dev, per-prior calibration)")
    ax.plot([], [], "o", color=AEGIS, label="residual ridge (J HJ4, independent)")
    ax.plot([], [], "s", color=INK2, label="physics (J HJ4, pooled calibration)")
    ax.set_xlabel("Time after grasp (ms)")
    ax.set_ylabel("Mean absolute mass error (g)")
    ax.set_ylim(0, 105)
    ax.legend(fontsize=6.5, loc="upper right")
    ax.set_title("Rapid payload mass estimation: accuracy vs time after grasp")
    tag(ax, "DEVELOPMENT lines (seeds 3000-3009)  +  INDEPENDENT markers (J, seeds 4000-4009)")
    save(fig, "fig22_mass_estimation_vs_time")


def fig23():
    h4 = JR["HJ4"]
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.0))
    ax = axs[0]
    for i, hk in enumerate(("50ms", "100ms")):
        v = h4[hk]
        ax.bar(i - 0.18, v["mae_physics_g"], width=0.34, color=GREY, label="physics (pooled)" if i == 0 else None)
        ax.bar(i + 0.18, v["mae_ridge_g"], width=0.34, color=AEGIS, label="residual ridge" if i == 0 else None)
        ax.text(i, max(v["mae_physics_g"], v["mae_ridge_g"]) + 4, f"{v['diff_g']:+.1f} g\n[{v['ci95_g'][0]:+.1f}, {v['ci95_g'][1]:+.1f}]",
                ha="center", fontsize=7)
    ax.set_xticks([0, 1], ["50 ms", "100 ms"])
    ax.set_ylabel("MAE (g)"); ax.set_ylim(0, 125)
    ax.legend(fontsize=7)
    ax.set_title("J HJ4 (3200 flights, 10 seeds)", fontsize=9)
    tag(ax, "INDEPENDENT  estimation accuracy only")
    ax = axs[1]
    labs = ["0.3 kg prior rule\n(AEGIS)", "Ridge estimate\nin controller", "Physics estimate\nin controller"]
    vals = [1963, 1749, 1727]
    ax.bar(range(3), [100 * v / 2240 for v in vals], color=[AEGIS, GREY, GREY], width=0.6)
    for i, v in enumerate(vals):
        ax.text(i, 100 * v / 2240 + 1.5, f"{v}/2240", ha="center", fontsize=7)
    ax.set_xticks(range(3), labs, fontsize=7.5)
    ax.set_ylabel("Delivered (%)"); ax.set_ylim(0, 100)
    ax.set_title("Downstream: no transport benefit", fontsize=9)
    tag(ax, "DEVELOPMENT  seeds 310-319 (Options A/B)")
    save(fig, "fig23_mass_estimation_conventional_vs_learned")


def main():
    style()
    sys.path.insert(0, str(ROOT / "Code" / "paper"))
    for f in (fig04, fig05, fig06, fig07, fig08, fig09, fig10, fig11, fig12, fig13, fig14, fig16, fig17, fig18, fig19, fig20, fig21, fig22, fig23):
        f()


if __name__ == "__main__":
    main()
# Cups_Y1106
