"""
Final medium-payload operating envelope (after the fair specialised benchmark): combines Stage M1 (seeds 330-334; calm / x1 / x2 / x3;
competitors in their frozen settings), the specialised benchmark (seeds 350-354; x1.5 / x2 / x2.5 / x3; competitors tuned for this
application) and, for context, M2 / E3. Wind is expressed as horizontal gust RMS speed (1.38 m/s per gust level, from the logged wind)
and drag as % of weight.

Reliability thresholds: per controller and per mass, a logistic reliability curve p(w) = 1 / (1 + exp(-(a + b w))) is fitted by maximum
likelihood to delivery vs RMS wind speed; w90 and w95 (where p = 0.90 / 0.95) get 95 % CIs from 1000 cluster-bootstrap resamples
(cluster = flight seed key). A threshold is reported only if it lies inside the tested wind range of that controller; otherwise
"below / above the tested range" (no extrapolation). Per-level Wilson intervals are reported alongside.

    python Code/paper/envelope_final.py      # -> Plots/envelope/medium_payload_envelope_final.md, fig_envelope_*.png
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.stats import binomtest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import envelope_dev as D  # noqa: E402
import specialised_dev as SP  # noqa: E402

PL = D.PLOTS
UNIT = 1.38                                       # m/s horizontal gust RMS per gust level (logged wind, envelope report)
DRAG_PCT = {0.0: 0.0, 1.0: 4.4, 2.0: 9.2, 3.0: 14.3}


def drag_pct(level):
    """Drag RMS as % of weight (0.3 kg parcel), interpolated on the measured levels (quadratic drag term small)."""
    ks = sorted(DRAG_PCT)
    return float(np.interp(level, ks, [DRAG_PCT[k] for k in ks]))


def wilson(k, n):
    if n == 0:
        return np.nan, np.nan
    ci = binomtest(int(k), int(n)).proportion_ci(method="wilson")
    return ci.low, ci.high


def fit_logistic(w, y):
    w, y = np.asarray(w, float), np.asarray(y, float)

    def nll(th):
        z = th[0] + th[1] * w
        return float(np.sum(np.logaddexp(0, -z) * y + np.logaddexp(0, z) * (1 - y)))
    r = minimize(nll, np.array([3.0, -1.0]), method="Nelder-Mead", options=dict(xatol=1e-6, fatol=1e-9, maxiter=4000))
    return r.x


def threshold(th, p):
    a, b = th
    return (np.log(p / (1 - p)) - a) / b if b < 0 else np.nan


def thresholds(rows, n_boot=1000, seed=0):
    w = np.array([r["wind"] * UNIT for r in rows])
    y = np.array([float(r["d"]) for r in rows])
    th = fit_logistic(w, y)
    keys = sorted({str(r["fs"][0]) for r in rows})   # flight seed (encodes path and load key; masses sharing a wind realisation together)
    ix = {k: i for i, k in enumerate(keys)}
    grp = np.array([ix[str(r["fs"][0])] for r in rows])
    members = [np.nonzero(grp == i)[0] for i in range(len(keys))]
    rg = np.random.default_rng(seed)
    bs = {0.90: [], 0.95: []}
    for _ in range(n_boot):
        idx = np.concatenate([members[i] for i in rg.choice(len(keys), len(keys))])
        t = fit_logistic(w[idx], y[idx])
        for p in bs:
            bs[p].append(threshold(t, p))
    lo_w, hi_w = float(w.min()), float(w.max())
    out = {}
    for p in (0.90, 0.95):
        est = threshold(th, p)
        b = np.array(bs[p], float)
        b = b[np.isfinite(b)]
        ci = (float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))) if len(b) > 50 else (np.nan, np.nan)
        if not np.isfinite(est):
            status = "not estimable"
        elif est < lo_w:
            status = f"below the tested range (< {lo_w:.1f} m/s)"
        elif est > hi_w:
            status = f"above the tested range (> {hi_w:.1f} m/s)"
        else:
            status = "inside"
        out[p] = dict(est=float(est), ci=ci, status=status)
    return th, out, (lo_w, hi_w)


def fmt_thr(t):
    if t["status"] != "inside":
        return t["status"]
    return f"{t['est']:.2f} m/s [{t['ci'][0]:.2f}, {t['ci'][1]:.2f}]"


def assemble():
    """Rows per configuration name. V4: M1 + specialised benchmark. Competitors: tuned (specialised) and frozen (M1)."""
    specs = SP.eval_specs()
    ev = {k: SP.eval_rows(k, s) for k, s in specs.items()}
    m1 = {k: D.m1_rows(k) for k in ("V4",) + D.COMPLETE + D.SHARED}
    for k in ev:                                   # tag the seed sets apart (different missions)
        for r in ev[k]:
            r["fs"] = (f"e{r['fs'][0]}", r["wind"], r["mass"])
    data = {"V4": m1["V4"] + ev["V4"]}
    for k in ev:
        if k != "V4":
            data[k] = ev[k]
    for k in D.COMPLETE + D.SHARED:
        data[k + " (frozen setting, M1)"] = m1[k]
    return data, specs


def main():
    data, specs = assemble()
    tuned = [k for k in specs if k != "V4" and "prior03_w" not in k]
    tuned_sh = [k for k in specs if "prior03_w" in k]
    md = ["# Medium-payload operating envelope of full frozen V4: final development result", "",
          "**Selection disclosure.** The 0.2-0.4 kg range was chosen *after* seeing development results. Every number here is from development "
          "seeds and stays exploratory until the fresh-seed Addendum K.", "",
          "**Sources:**",
          "- Stage M1 (seeds 330-334): calm / x1 / x2 / x3; competitors in their frozen settings.",
          "- Specialised benchmark (seeds 350-354): x1.5 / x2 / x2.5 / x3; competitors tuned for this application with V4's budget.",
          "- V4 (canonical, manifest-verified) appears in both, so it has six tested levels.", "",
          "**Wind:** horizontal gust RMS speed (1.38 m/s per gust level, from the logged wind) and drag as % of weight (0.3 kg parcel).", "",
          "## Delivery by mass and wind (delivered / missions; Wilson 95 % CI in brackets for the pooled row)", ""]
    levels = sorted({r["wind"] for k in data for r in data[k]})
    for k in ["V4"] + tuned + tuned_sh:
        R = data[k]
        lv = [w for w in levels if any(r["wind"] == w for r in R)]
        md += [f"### {k}", "", "| Mass | " + " | ".join(f"{w * UNIT:.1f} m/s ({drag_pct(w):.0f} %)" for w in lv) + " |", "|---|" + "---|" * len(lv)]
        for ms in D.MASSES:
            md.append(f"| {ms:g} kg | " + " | ".join(
                f"{sum(r['d'] for r in R if r['mass'] == ms and r['wind'] == w)}/{sum(1 for r in R if r['mass'] == ms and r['wind'] == w)}" for w in lv) + " |")
        cells = []
        for w in lv:
            Rw = [r for r in R if r["wind"] == w]
            kk = sum(r["d"] for r in Rw)
            lo, hi = wilson(kk, len(Rw))
            cells.append(f"{100 * kk / len(Rw):.0f} % [{100 * lo:.0f}, {100 * hi:.0f}]")
        md += ["| all 0.2-0.4 kg | " + " | ".join(cells) + " |", ""]
    md += ["## Reliability thresholds (logistic reliability curve over RMS wind speed, cluster-bootstrap 95 % CI; no extrapolation)", "",
           "| Configuration | Tested range (m/s) | w90 pooled 0.2-0.4 kg | w95 pooled | " + " | ".join(f"w90 at {m:g} kg" for m in D.MASSES) + " |",
           "|---|---|---|---|" + "---|" * len(D.MASSES)]
    thr = {}
    for k in ["V4"] + tuned + tuned_sh:
        _, t, rng = thresholds(data[k])
        per = []
        thr[k] = dict(pooled={str(p): v for p, v in t.items()}, mass={})
        for ms in D.MASSES:
            _, tm, _ = thresholds([r for r in data[k] if r["mass"] == ms], n_boot=500, seed=int(ms * 100))
            thr[k]["mass"][str(ms)] = {str(p): v for p, v in tm.items()}
            per.append(fmt_thr(tm[0.90]))
        md.append(f"| {k} | {rng[0]:.1f}-{rng[1]:.1f} | {fmt_thr(t[0.90])} | {fmt_thr(t[0.95])} | " + " | ".join(per) + " |")
    md += ["", "Per-mass w95 values are in `medium_payload_envelope_final.json`.",
           "Reading rule: a threshold marked 'below the tested range' means the controller is already below the target at its lowest tested "
           "level. For the tuned competitors, the lowest tested level is x1.5 (2.1 m/s), because calm and x1 were flown only with their frozen "
           "settings.", ""]
    (PL / "medium_payload_envelope_final.md").write_text("\n".join(md) + "\n<!-- Cups_Y1106 -->\n", encoding="utf-8")
    (PL / "medium_payload_envelope_final.json").write_text(json.dumps(thr, indent=1, default=float))
    figures(data, tuned, tuned_sh, thr)
    print("\n".join(md))


def figures(data, tuned, tuned_sh, thr):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    col = {"V4": "#AB192D", "NMPC + DOB": "#4F4A3F", "INDI": "#7A6A4F", "L1": "#9EC3D6", "Neural-Fly": "#B7A079", "PID + I": "#8A9096"}
    base = lambda k: k.split(" (tuned)")[0]

    def level_curve(R):
        lv = sorted({r["wind"] for r in R})
        xs, ys, lo, hi = [], [], [], []
        for w in lv:
            Rw = [r for r in R if r["wind"] == w]
            kk = sum(r["d"] for r in Rw)
            l_, h_ = wilson(kk, len(Rw))
            xs.append(w * UNIT); ys.append(kk / len(Rw)); lo.append(l_); hi.append(h_)
        return xs, ys, lo, hi
    # 1 reliability vs RMS wind
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.8), sharey=True)
    for a, fam, lab in ((ax[0], tuned, "tuned competitors (complete system)"), (ax[1], tuned_sh, "tuned competitors + prior03_w (shared component)")):
        for k in ["V4"] + fam:
            xs, ys, lo, hi = level_curve(data[k])
            c = col.get(base(k), "#666")
            a.plot(xs, ys, "o", color=c, ms=4)
            th = fit_logistic([r["wind"] * UNIT for r in data[k]], [float(r["d"]) for r in data[k]])
            xx = np.linspace(min(xs), max(xs), 100)
            a.plot(xx, 1 / (1 + np.exp(-(th[0] + th[1] * xx))), "-", color=c, lw=2.2 if k == "V4" else 1.2, label=k)
            a.fill_between(xs, lo, hi, color=c, alpha=0.08, lw=0)
        for t in (0.90, 0.95):
            a.axhline(t, color="#222", lw=0.8, ls=":")
        a.set_title(f"Reliability vs RMS wind, 0.2-0.4 kg: {lab}", fontsize=10); a.set_xlabel("horizontal gust RMS speed (m/s)")
        a.grid(alpha=0.3); a.legend(frameon=False, fontsize=7); a.set_ylim(0, 1.02)
    ax[0].set_ylabel("delivery probability (points: Wilson 95 % CI; lines: logistic fit)")
    fig.tight_layout(); fig.savefig(PL / "fig_envelope_1_reliability_vs_wind.png", dpi=150); plt.close(fig)
    # 2 reliability vs mass, strong and extreme (benchmark levels x2.5 / x3)
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.8), sharey=True)
    for a, w in ((ax[0], 2.5), (ax[1], 3.0)):
        for k in ["V4"] + tuned:
            R = [r for r in data[k] if r["wind"] == w and str(r["fs"][0]).startswith("e")] if k == "V4" else [r for r in data[k] if r["wind"] == w]
            ys = [np.mean([r["d"] for r in R if r["mass"] == m]) for m in D.MASSES]
            a.plot(D.MASSES, ys, "-o", color=col.get(base(k), "#666"), lw=2.2 if k == "V4" else 1.2, label=k)
        a.set_title(f"Reliability vs parcel mass at {w * UNIT:.1f} m/s RMS (x{w:g}; specialised benchmark)", fontsize=10)
        a.set_xlabel("parcel mass (kg)"); a.grid(alpha=0.3); a.legend(frameon=False, fontsize=7); a.set_ylim(0, 1.02)
    ax[0].set_ylabel("delivery probability (10 missions per point)")
    fig.tight_layout(); fig.savefig(PL / "fig_envelope_2_reliability_vs_mass.png", dpi=150); plt.close(fig)
    # 3 heatmaps: V4 vs strongest tuned competitor
    strongest = max(tuned, key=lambda k: sum(r["d"] for r in data[k]))
    fig, ax = plt.subplots(1, 2, figsize=(12.5, 4.6))
    for a, k in zip(ax, ("V4", strongest)):
        R = [r for r in data[k] if str(r["fs"][0]).startswith("e")] if k == "V4" else data[k]
        lv = sorted({r["wind"] for r in R})
        Z = np.array([[np.mean([r["d"] for r in R if r["mass"] == m and r["wind"] == w]) for w in lv] for m in D.MASSES])
        im = a.imshow(Z, vmin=0, vmax=1, cmap="viridis", origin="lower", aspect="auto")
        for i in range(Z.shape[0]):
            for j in range(Z.shape[1]):
                a.text(j, i, f"{100 * Z[i, j]:.0f}", ha="center", va="center", color="white" if Z[i, j] < 0.6 else "black", fontsize=9)
        a.set_xticks(range(len(lv)), [f"{w * UNIT:.1f} m/s\n({drag_pct(w):.0f} %)" for w in lv]); a.set_yticks(range(len(D.MASSES)), [f"{m:g} kg" for m in D.MASSES])
        a.set_title(f"{k}: delivered (%), specialised benchmark", fontsize=10)
    fig.colorbar(im, ax=ax, shrink=0.8)
    fig.savefig(PL / "fig_envelope_3_heatmaps.png", dpi=150, bbox_inches="tight"); plt.close(fig)
    # 4 V4 advantage vs each competitor as wind rises (paired, specialised benchmark)
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.8), sharey=True)
    v4e = [r for r in data["V4"] if str(r["fs"][0]).startswith("e")]
    for a, fam, lab in ((ax[0], tuned, "vs tuned competitors (complete system)"), (ax[1], tuned_sh, "vs tuned competitors + prior03_w")):
        for k in fam:
            xs, ds, los, his = [], [], [], []
            for w in sorted({r["wind"] for r in v4e}):
                A = [r for r in data[k] if r["wind"] == w]
                B = [r for r in v4e if r["wind"] == w]
                d, l_, h_ = D.cluster_boot(A, B)
                xs.append(w * UNIT); ds.append(d); los.append(l_); his.append(h_)
            c = col.get(base(k), "#666")
            a.errorbar(xs, ds, yerr=[np.array(ds) - los, np.array(his) - ds], fmt="-o", color=c, capsize=3, lw=1.3, label=base(k))
        a.axhline(0, color="#222", lw=0.8)
        a.set_title(f"V4 delivery advantage {lab}", fontsize=10); a.set_xlabel("horizontal gust RMS speed (m/s)"); a.grid(alpha=0.3)
        a.legend(frameon=False, fontsize=7)
    ax[0].set_ylabel("V4 - competitor (pp, paired, 95 % cluster-bootstrap CI)")
    fig.tight_layout(); fig.savefig(PL / "fig_envelope_4_advantage_vs_wind.png", dpi=150); plt.close(fig)
    # 5 tracking error vs wind
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.8), sharey=True)
    for a, fam, lab in ((ax[0], tuned, "tuned competitors"), (ax[1], tuned_sh, "tuned competitors + prior03_w")):
        for k in ["V4"] + fam:
            R = data[k]
            lv = sorted({r["wind"] for r in R})
            ys = [D.summarize([r for r in R if r["wind"] == w])["rmse"] for w in lv]
            a.plot([w * UNIT for w in lv], ys, "-o", color=col.get(base(k), "#666"), lw=2.2 if k == "V4" else 1.2, label=k)
        a.set_title(f"Tracking error vs RMS wind ({lab})", fontsize=10); a.set_xlabel("horizontal gust RMS speed (m/s)"); a.grid(alpha=0.3)
        a.legend(frameon=False, fontsize=7)
    ax[0].set_ylabel("median RMSE of completed missions (cm)")
    fig.tight_layout(); fig.savefig(PL / "fig_envelope_5_tracking_vs_wind.png", dpi=150); plt.close(fig)
    # 6 reliable operating-envelope boundaries (w90 per mass, with CI; only inside the tested range)
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.8), sharey=True)
    for a, p, fam in ((ax[0], "0.9", tuned), (ax[1], "0.95", tuned)):
        for k in ["V4"] + fam:
            xs, ys, lo, hi = [], [], [], []
            for m in D.MASSES:
                t = thr[k]["mass"][str(m)][p]
                if t["status"] == "inside":
                    xs.append(m); ys.append(t["est"]); lo.append(t["ci"][0]); hi.append(t["ci"][1])
            if xs:
                c = col.get(base(k), "#666")
                a.errorbar(xs, ys, yerr=[np.array(ys) - lo, np.array(hi) - ys], fmt="-o", color=c, capsize=3, lw=2.2 if k == "V4" else 1.2, label=k)
        a.set_title(f"Reliable envelope boundary: wind at {int(float(p) * 100)} % delivery (inside the tested range only)", fontsize=10)
        a.set_xlabel("parcel mass (kg)"); a.grid(alpha=0.3); a.legend(frameon=False, fontsize=7)
    ax[0].set_ylabel("horizontal gust RMS speed (m/s), logistic fit, 95 % CI")
    fig.tight_layout(); fig.savefig(PL / "fig_envelope_6_envelope_boundary.png", dpi=150); plt.close(fig)


if __name__ == "__main__":
    main()
# Cups_Y1106
