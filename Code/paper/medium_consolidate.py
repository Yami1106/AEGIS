"""
Medium-payload consolidation (Priority 2) and operating envelope (Priority 4) from existing development data (no new flights):
Stage M1 / M2 (seeds 330-334), damping-factorial missions with full V4 (E3, seeds 310-319), handling-evaluation missions (E2, seeds
310-319), W1 Stage A missions (E1, seeds 310-314). Writes Plots/envelope/medium_payload_consolidated.md,
medium_payload_operating_envelope.md and the envelope figures (at most two panels each).

    python Code/paper/medium_consolidate.py
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import binomtest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import envelope_dev as D  # noqa: E402
import harness as H  # noqa: E402

PL = D.PLOTS
NAMES = ("V4",) + D.COMPLETE + D.SHARED
M_ROBOT = 1.52                                  # kg, robot without parcel (extra_reach.M_ROBOT)
COL = {"V4": "#AB192D", "NMPC tracking": "#4F4A3F", "L1": "#9EC3D6", "INDI": "#7A6A4F", "Neural-Fly": "#B7A079", "PID + I": "#8A9096"}


def wilson(k, n):
    if n == 0:
        return np.nan, np.nan
    ci = binomtest(int(k), int(n)).proportion_ci(method="wilson")
    return ci.low, ci.high


def physical_wind():
    """Per gust level: horizontal gust speed (RMS over the flight, and 95th percentile), equivalent drag force on a 1.82 kg robot
    (0.3 m s^-1 per kg linear + 0.012 v|v| quadratic, real_sim), from the logged true wind of the M1 V4 flights."""
    out = {}
    for w in D.M1_WINDS:
        rms, p95, F = [], [], []
        for tr in D.TRAJS:
            for ms in D.MASSES:
                for sd in D.M_SEEDS:
                    z = np.load(H.OUT / "envelope/m1" / f"{H.stem('ours', tr, D.MKEY[ms], sd, w, f'_V4_m{int(round(ms * 1000))}')}.npz")
                    v = z["log"][:, 10].astype(float)
                    v = v[np.isfinite(v)]
                    rms.append(float(np.sqrt(np.mean(v ** 2))))
                    p95.append(float(np.percentile(v, 95)))
                    m = M_ROBOT + ms
                    F.append(float(np.sqrt(np.mean((0.3 * m * v + 0.012 * v ** 2) ** 2))))
        out[w] = dict(rms=float(np.median(rms)), p95=float(np.median(p95)), F=float(np.median(F)), Fw=float(np.median(F)) / ((M_ROBOT + 0.3) * D.G))
    return out


def main():
    M1 = {k: D.m1_rows(k) for k in NAMES}
    M2 = {k: D.m2_rows(k) for k in NAMES}
    PW = physical_wind()
    lvl = lambda w: f"x{w:g} (gust RMS {PW[w]['rms']:.1f} m/s, 95th pct {PW[w]['p95']:.1f} m/s, drag {PW[w]['F']:.2f} N = {100 * PW[w]['Fw']:.0f} % of weight)"

    # ------------------------------------------------------------ Priority 2: consolidated report
    md = ["# Medium-payload (0.2-0.4 kg) consolidated development results: full frozen V4 vs competitors", "",
          "**Selection disclosure.** The 0.2-0.4 kg range was chosen *after* seeing development results: V4 delivered 39 of 40 at 0.3 kg in "
          "gusts x2 on seeds 310-314. 0.3 kg is also V4's initial mass assumption. The envelope stages (M1, M2) therefore use development "
          "seeds 330-334, which played no part in that observation. Nothing here is a fresh-seed result.", "",
          "**Configuration.** Full canonical V4 = `ours` + `config.json` + `V4_PERT` + `prior03_w` (0.3 kg prior, carrying wrist 0.6 rad, "
          "zeta 0.8007). All 440 V4 files match `v4_manifest.json` (`v4i_manifest.verify`). Interpreter: the aerial-contact venv, MuJoCo 3.16.0; "
          "stored and re-flown logs agree exactly.", "",
          "**Comparison types:**",
          "- **Complete system:** each competitor in its frozen configuration (`BASE_PERT`: wind-aware heading, heading integral, 0.25 g cap); "
          "NMPC uses its tracking setting.",
          "- **Shared component:** the same competitors + V4's mission layer `prior03_w`.",
          "- The two types are always reported separately.", "",
          "## 1. Matched-comparison check of the headline M2 result (V4 +25.8 pp over NMPC tracking)", "",
          "In all 120 M2 mission pairs (V4, NMPC tracking, NMPC tracking + `prior03_w`):",
          "- the mission key is identical: path, parcel mass, seed and condition;",
          "- the stored condition perturbations are identical: offset direction, torque, steady wind, motor errors;",
          "- the logged true-wind sequence is identical (difference 0.0).", "",
          "Rows are aligned by mission before the exact McNemar test, and the bootstrap resamples whole flight seeds. Result: V4 97 vs NMPC "
          "tracking 66 of 120; paired +37 / -6, McNemar p = 1.6e-6; +25.8 pp [95 % CI +15.8, +35.0]. **Verified as a properly matched, paired "
          "comparison.**", ""]

    def mass_table(rows_by, masses, title, n_per):
        t = [f"### {title}", "", "| Configuration | " + " | ".join(f"{m:g} kg" for m in masses) + " | Total |", "|---|" + "---|" * (len(masses) + 1)]
        for k, R in rows_by.items():
            cells = []
            for m in masses:
                Rm = [r for r in R if r["mass"] == m]
                cells.append(f"{sum(r['d'] for r in Rm)}/{len(Rm)}")
            t.append(f"| {k} | " + " | ".join(cells) + f" | {sum(r['d'] for r in R)}/{len(R)} |")
        return t + [""]

    md += ["## 2. Delivered per mass", "", "### Stage M1: mass x wind, centred parcel (seeds 330-334; 10 missions per mass and wind level)", ""]
    for w in D.M1_WINDS:
        md += mass_table({k: [r for r in M1[k] if r["wind"] == w] for k in NAMES}, D.MASSES, f"M1, gusts {lvl(w)}", 10)
    md += mass_table({k: M1[k] for k in NAMES}, D.MASSES, "M1, pooled over the four wind levels", 40)
    for cn in D.M2_CONDS:
        md += mass_table({k: [r for r in M2[k] if r["cond"] == cn] for k in NAMES}, (0.2, 0.3, 0.4), f"Stage M2, {cn}, gusts x2", 10)
    md += mass_table({k: M2[k] for k in NAMES}, (0.2, 0.3, 0.4), "M2 pooled over its four conditions", 40)
    # E3 with Neural-Fly and PID+I
    md += ["### E3: damping-factorial missions with Neural-Fly and PID + I (seeds 310-319, nominal, gusts x1 + x2; 40 missions per mass)", "",
           "Complete system = conventional damping at each controller's tuned zeta; shared damping = inertia-scaled damping. Geometric control: "
           "no transport-mission data exist (only in the general benchmark cells), so it is not listed.", "",
           "| Configuration | 0.2 kg | 0.3 kg | 0.4 kg | Total |", "|---|---|---|---|---|"]
    e3 = {}
    for load in (0.2, 0.3, 0.4):
        v4, cs, sh, inc = D.e3_rows(load)
        e3.setdefault("V4 (full)", []).append(v4)
        for k, R in {**cs, **sh}.items():
            e3.setdefault(k, []).append(R)
    for k, Rs in e3.items():
        md.append(f"| {k} | " + " | ".join(f"{sum(r['d'] for r in R)}/{len(R)}" for R in Rs) + f" | {sum(sum(r['d'] for r in R) for R in Rs)}/{sum(len(R) for R in Rs)} |")
    md += ["", "### E2: handling-evaluation missions (seeds 310-319; 7 offsets x gusts x1 / x2 / 2 m/s headwind / 2 m/s crosswind; 560 per mass)", "",
           "| Configuration | 0.2 kg | 0.3 kg | 0.4 kg |", "|---|---|---|---|"]
    e2 = {}
    for load in (0.2, 0.3, 0.4):
        v4, comp = D.e2_rows(load)
        e2.setdefault("V4 (full)", {})[load] = v4
        for k, R in comp.items():
            e2.setdefault(k, {})[load] = R
    for k, d in e2.items():
        md.append(f"| {k} | " + " | ".join(f"{sum(r['d'] for r in d[l])}/{len(d[l])}" if l in d else "not flown" for l in (0.2, 0.3, 0.4)) + " |")
    md += ["", "## 3. Paired V4 vs competitors per mass (M1 pooled over winds; complete system and shared component separately)", ""]
    for ms in D.MASSES:
        V = [r for r in M1["V4"] if r["mass"] == ms]
        for fam, lab in ((D.COMPLETE, "complete system"), (D.SHARED, "shared component")):
            b, _ = D.compare_block(V, {k: [r for r in M1[k] if r["mass"] == ms] for k in fam}, f"{ms:g} kg", lab)
            md += b
    md += ["## 4. Unfavourable and out-of-range findings (kept)", "",
           "- **Calm and gusts x1:** no delivery advantage. Every competent controller delivers about 100 % at 0.2-0.4 kg (M1 x1: V4 50, "
           "NMPC 49, L1 48, INDI 46 of 50; with `prior03_w` 48-50).",
           "- **Gusts x2 alone:** the advantage over NMPC tracking is not significant (+12 pp [-2, +24]; with `prior03_w` +8 [-4, +20]). Only "
           "x3 is decisively in V4's favour.",
           "- **0.2 kg:** NMPC tracking + `prior03_w` ties V4 in M2 (34 vs 34), and NMPC tracking ties or beats V4 in the nominal E3 missions "
           "(40 vs 38 of 40).",
           "- **Persistent torque and combined (M2):** V4's lead over the shared-component competitors is not significant on its own.",
           "- **Outside the range** (E1, seeds 310-314, gusts x2 with disturbances): V4 delivers 21 of 40 at 0.1 kg and 15 of 40 at 0.5 kg. It "
           "leads the competitors there too (NMPC 7 / 10), but its absolute reliability is low.",
           "- **AdaptiveQuadBench** (general quadrotor tracking, development seed 7): V4 ranks **6th of 9** (mean rank 5.38; INDI 2.19). V4 is not "
           "a general-purpose best tracker.",
           "- **No universal-superiority claim is made.**", ""]
    (PL / "medium_payload_consolidated.md").write_text("\n".join(md) + "\n<!-- Cups_Y1106 -->\n", encoding="utf-8")

    # ------------------------------------------------------------ Priority 4: operating envelope
    e = ["# Medium-payload operating envelope of full frozen V4 (existing development data)", "",
         "Same disclosure and configuration as `medium_payload_consolidated.md`. No new flights; every number comes from stored, "
         "manifest-checked flights.", "",
         "## Wind intensity in physical units", "",
         "The gust model (real_sim) is an Ornstein-Uhlenbeck wind with a 1.5 s correlation time and per-axis standard deviation k x "
         "(1, 1, 0.3) m/s, where k is the gust level. Drag on the robot is 0.3 m s^-1 per kg (linear) plus 0.012 v|v|, applied at the body.",
         "From the logged true wind of the M1 V4 flights (medians over 50 flights per level):", "",
         "| Gust level | Horizontal gust speed RMS (m/s) | 95th-percentile gust speed (m/s) | Equivalent drag force RMS (N) | As % of the robot's weight (0.3 kg parcel) |",
         "|---|---|---|---|---|"]
    for w in D.M1_WINDS:
        e.append(f"| x{w:g} | {PW[w]['rms']:.2f} | {PW[w]['p95']:.2f} | {PW[w]['F']:.2f} | {100 * PW[w]['Fw']:.1f} |")
    e += ["", "Other wind cases in existing data:", "",
          "- E2 headwind and crosswind: steady 2 m/s plus gusts x1.",
          "- M2 external force: steady 3 m/s headwind plus gusts x2.", "",
          "## Delivery vs wind intensity (M1, pooled over 0.2-0.4 kg; 50 missions per level; Wilson 95 % CI)", "",
          "| Configuration | " + " | ".join(f"x{w:g} ({PW[w]['rms']:.1f} m/s)" for w in D.M1_WINDS) + " |", "|---|" + "---|" * len(D.M1_WINDS)]
    for k in NAMES:
        cells = []
        for w in D.M1_WINDS:
            R = [r for r in M1[k] if r["wind"] == w]
            kk = sum(r["d"] for r in R)
            lo, hi = wilson(kk, len(R))
            cells.append(f"{100 * kk / len(R):.0f} % [{100 * lo:.0f}, {100 * hi:.0f}]")
        e.append(f"| {k} | " + " | ".join(cells) + " |")
    e += ["", "## Reliability thresholds (90 % and 95 % delivery)", "",
          "Rule:",
          "- The tested levels are calm, x1, x2 and x3; there are no intermediate levels.",
          "- A threshold is **established** at the highest tested level where the Wilson 95 % lower bound is at least the target, *and* every "
          "lower level also meets the target as a point estimate.",
          "- If only the point estimate reaches the target, it is reported as **indicated, not established**.",
          "- Between two tested levels the true threshold is unknown and is not extrapolated.",
          "- With 50 missions per level, a 95 % threshold can be established only if all 50 succeed (Wilson lower bound 0.929 for 50/50).", "",
          "| Configuration | 90 %: established at | 90 %: indicated at | 95 %: established at | 95 %: indicated at | First level below 90 % |", "|---|---|---|---|---|---|"]
    thr = {}
    for k in NAMES:
        res = {}
        for target in (0.90, 0.95):
            est = ind = None
            for w in D.M1_WINDS:
                R = [r for r in M1[k] if r["wind"] == w]
                p = sum(r["d"] for r in R) / len(R)
                lo, _ = wilson(sum(r["d"] for r in R), len(R))
                if p < target:
                    break
                ind = w
                if lo >= target:
                    est = w
            res[target] = (est, ind)
        below = next((w for w in D.M1_WINDS if sum(r["d"] for r in M1[k] if r["wind"] == w) / 50 < 0.90), None)
        thr[k] = res
        f = lambda v: "not established in the tested range" if v is None else f"x{v:g}"
        e.append(f"| {k} | {f(res[0.9][0])} | {f(res[0.9][1])} | {f(res[0.95][0])} | {f(res[0.95][1])} | {'none tested' if below is None else f'x{below:g}'} |")
    e += ["", "**Reading:**",
          "- Every configuration keeps 90 % (point estimate) through x1, about 1.4 m/s gust RMS.",
          "- At x2 (about 2.8 m/s), V4 delivers 86 % and the best competitor (NMPC tracking + `prior03_w`) 78 %, so nobody holds 90 % at x2.",
          "- The 90 % and 95 % thresholds therefore lie between x1 and x2 for every configuration. The tested grid cannot separate them; that "
          "needs intermediate levels (for example x1.5, x2.5).",
          "- What the data do establish is how fast delivery falls beyond x1:",
          "  - V4: 86 % at x2 and 52 % at x3;",
          "  - competitors: 58-78 % at x2 and 6-16 % at x3.", "",
          "## Per mass (M1): delivered of 10 per cell", ""]
    for k in NAMES:
        e += [f"**{k}**", "", "| Mass | " + " | ".join(f"x{w:g}" for w in D.M1_WINDS) + " |", "|---|" + "---|" * len(D.M1_WINDS)]
        for ms in D.MASSES:
            e.append(f"| {ms:g} kg | " + " | ".join(str(sum(r["d"] for r in M1[k] if r["mass"] == ms and r["wind"] == w)) for w in D.M1_WINDS) + " |")
        e.append("")
    e += ["## Tracking error vs disturbance intensity (M1, median RMSE of completed missions, cm)", "",
          "| Configuration | " + " | ".join(f"x{w:g}" for w in D.M1_WINDS) + " |", "|---|" + "---|" * len(D.M1_WINDS)]
    for k in NAMES:
        e.append(f"| {k} | " + " | ".join(f"{D.summarize([r for r in M1[k] if r['wind'] == w])['rmse']:.1f}" for w in D.M1_WINDS) + " |")
    e += ["", "## Trajectories, wind direction, payload offset, external force and torque", "",
          "| Factor | Source | V4 | Competitors |", "|---|---|---|---|"]
    for tr in D.TRAJS:
        e.append(f"| Path: {tr} | M1 (100 missions) | {sum(r['d'] for r in M1['V4'] if r['traj'] == tr)} | " +
                 ", ".join(f"{k} {sum(r['d'] for r in M1[k] if r['traj'] == tr)}" for k in NAMES[1:]) + " |")
    for wk, lab in (("head", "2 m/s headwind + gusts x1"), ("cross", "2 m/s crosswind + gusts x1"), ("g1", "gusts x1"), ("g2", "gusts x2")):
        v4 = sum(sum(r["d"] for r in D.e2_rows(l, (wk,))[0]) for l in (0.2, 0.3, 0.4))
        _, comp = D.e2_rows(0.2, (wk,))
        e.append(f"| Wind {lab} | E2, 7 offsets, 0.2-0.4 kg (420 missions; competitors 0.2 kg only, 140) | {v4} of 420 | " +
                 ", ".join(f"{k} {sum(r['d'] for r in R)} of 140 (V4 at 0.2 kg: {sum(r['d'] for r in D.e2_rows(0.2, (wk,))[0])})" for k, R in comp.items()) + " |")
    offs = {}
    for off in D.OFFSETS:
        offs[off] = 0
        for l in (0.2, 0.3, 0.4):
            O = H.OUT / "handling_eval"
            for wk in D.HWINDS:
                for tr in D.TRAJS:
                    for sd in D.E3_SEEDS:
                        offs[off] += int(D.score_file(O / f"ours_prior03_w_{off}_{wk}_w{D.HWINDS[wk]:g}_{tr}_{l:g}kg_seed{sd}.npz")["d"])
    e.append("| Payload offset (V4 only, E2, 0.2-0.4 kg, of 240 each) | E2 | " + ", ".join(f"{o} {v}" for o, v in offs.items()) + " | competitors: 0.2 kg only (see consolidated) |")
    for cn in D.M2_CONDS:
        e.append(f"| {cn} (gusts x2) | M2 (30 missions) | {sum(r['d'] for r in M2['V4'] if r['cond'] == cn)} | " +
                 ", ".join(f"{k} {sum(r['d'] for r in M2[k] if r['cond'] == cn)}" for k in NAMES[1:]) + " |")
    e += ["", "Figures:",
          "- `envelope_delivery_vs_wind.png`;",
          "- `envelope_delivery_vs_mass.png`;",
          "- `envelope_heatmap_v4_nmpc.png`;",
          "- `envelope_tracking_vs_wind.png`;",
          "- `envelope_reliability.png`.", ""]
    (PL / "medium_payload_operating_envelope.md").write_text("\n".join(e) + "\n<!-- Cups_Y1106 -->\n", encoding="utf-8")
    (PL / "medium_payload_envelope.json").write_text(json.dumps(dict(physical=PW, thresholds={k: {str(t): v for t, v in r.items()} for k, r in thr.items()}), indent=1, default=str))
    figures(M1, PW)
    print("written")


def figures(M1, PW):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    xs = [PW[w]["rms"] for w in D.M1_WINDS]
    base = lambda k: k.replace(" + prior03_w", "")

    def rate(k, sel):
        R = [r for r in M1[k] if sel(r)]
        return sum(r["d"] for r in R), len(R)
    # 1 delivery vs wind intensity (complete | shared), pooled masses
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.6), sharey=True)
    for a, fam, lab in ((ax[0], D.COMPLETE, "complete system"), (ax[1], D.SHARED, "shared component (+ prior03_w)")):
        for k in ("V4",) + fam:
            y = [100 * rate(k, lambda r, w=w: r["wind"] == w)[0] / 50 for w in D.M1_WINDS]
            a.plot(xs, y, "-o", color=COL[base(k)], lw=2.2 if k == "V4" else 1.4, label=k)
        a.set_title(f"Delivery vs gust intensity, 0.2-0.4 kg ({lab})"); a.set_xlabel("horizontal gust speed RMS (m/s); levels calm, x1, x2, x3")
        a.grid(alpha=0.3); a.legend(frameon=False, fontsize=8)
    ax[0].set_ylabel("delivered (%)")
    fig.tight_layout(); fig.savefig(PL / "envelope_delivery_vs_wind.png", dpi=130); plt.close(fig)
    # 2 delivery vs mass
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.6), sharey=True)
    for a, ws, lab in ((ax[0], (2.0,), "gusts x2"), (ax[1], (3.0,), "gusts x3")):
        for k in ("V4",) + D.COMPLETE:
            y = [100 * rate(k, lambda r, m=m: r["mass"] == m and r["wind"] in ws)[0] / 10 for m in D.MASSES]
            a.plot(D.MASSES, y, "-o", color=COL[base(k)], lw=2.2 if k == "V4" else 1.4, label=k)
        a.set_title(f"Delivery vs parcel mass ({lab}; complete systems)"); a.set_xlabel("parcel mass (kg); V4's initial assumption 0.3 kg")
        a.grid(alpha=0.3); a.legend(frameon=False, fontsize=8)
    ax[0].set_ylabel("delivered (%, 10 missions per point)")
    fig.tight_layout(); fig.savefig(PL / "envelope_delivery_vs_mass.png", dpi=130); plt.close(fig)
    # 3 heatmap V4 vs NMPC tracking
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.4))
    for a, k in zip(ax, ("V4", "NMPC tracking")):
        Z = np.array([[rate(k, lambda r, m=m, w=w: r["mass"] == m and r["wind"] == w)[0] for w in D.M1_WINDS] for m in D.MASSES])
        im = a.imshow(Z, vmin=0, vmax=10, cmap="viridis", origin="lower", aspect="auto")
        for i in range(Z.shape[0]):
            for j in range(Z.shape[1]):
                a.text(j, i, str(Z[i, j]), ha="center", va="center", color="white" if Z[i, j] < 6 else "black", fontsize=9)
        a.set_xticks(range(len(D.M1_WINDS)), [f"x{w:g}\n{PW[w]['rms']:.1f} m/s" for w in D.M1_WINDS])
        a.set_yticks(range(len(D.MASSES)), [f"{m:g} kg" for m in D.MASSES])
        a.set_title(f"{k}: delivered of 10 per cell")
    fig.colorbar(im, ax=ax, shrink=0.8)
    fig.savefig(PL / "envelope_heatmap_v4_nmpc.png", dpi=130, bbox_inches="tight"); plt.close(fig)
    # 4 tracking vs wind
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.6), sharey=True)
    for a, fam, lab in ((ax[0], D.COMPLETE, "complete system"), (ax[1], D.SHARED, "shared component")):
        for k in ("V4",) + fam:
            y = [D.summarize([r for r in M1[k] if r["wind"] == w])["rmse"] for w in D.M1_WINDS]
            a.plot(xs, y, "-o", color=COL[base(k)], lw=2.2 if k == "V4" else 1.4, label=k)
        a.set_title(f"Tracking error vs gust intensity ({lab})"); a.set_xlabel("horizontal gust speed RMS (m/s)")
        a.grid(alpha=0.3); a.legend(frameon=False, fontsize=8)
    ax[0].set_ylabel("median RMSE of completed missions (cm)")
    fig.tight_layout(); fig.savefig(PL / "envelope_tracking_vs_wind.png", dpi=130); plt.close(fig)
    # 5 reliability with CI
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.6), sharey=True)
    for a, ks, lab in ((ax[0], ("V4", "NMPC tracking", "NMPC tracking + prior03_w"), "V4 vs NMPC tracking"),
                       (ax[1], ("V4", "L1", "INDI"), "V4 vs L1 and INDI")):
        for k in ks:
            ys, lo, hi = [], [], []
            for w in D.M1_WINDS:
                kk, n = rate(k, lambda r, w=w: r["wind"] == w)
                l_, h_ = wilson(kk, n)
                ys.append(kk / n); lo.append(l_); hi.append(h_)
            c = COL[base(k)]
            a.plot(xs, ys, "-o" if "prior" not in k else "--o", color=c, lw=2.2 if k == "V4" else 1.4, label=k)
            a.fill_between(xs, lo, hi, color=c, alpha=0.12, lw=0)
        for t in (0.90, 0.95):
            a.axhline(t, color="#222222", lw=0.8, ls=":")
        a.set_title(f"Reliability (Wilson 95 % CI), 0.2-0.4 kg: {lab}"); a.set_xlabel("horizontal gust speed RMS (m/s)")
        a.grid(alpha=0.3); a.legend(frameon=False, fontsize=8); a.set_ylim(0, 1.02)
    ax[0].set_ylabel("delivery probability (dotted: 90 % and 95 %)")
    fig.tight_layout(); fig.savefig(PL / "envelope_reliability.png", dpi=130); plt.close(fig)


if __name__ == "__main__":
    main()
# Cups_Y1106
