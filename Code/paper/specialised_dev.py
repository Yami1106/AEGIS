"""
Fair specialised benchmark (Plots/envelope/specialised_benchmark_protocol.md): application-specific tuning of the competitors with V4's
own tuning budget (40 settings x 60 missions each), then the specialised benchmark against frozen V4. Development seeds only
(tuning 340-349, evaluation 350-354); all flights through harness.run_jobs (shared token budget, at most 6 workers).

    python Code/paper/specialised_dev.py tune [--workers 6] [--only nmpc]   # 40 candidates x 60 missions per competitor
    python Code/paper/specialised_dev.py select                             # -> Plots/envelope/specialised_tuning.md / .json
    python Code/paper/specialised_dev.py eval [--workers 6]                 # 11 configurations x 200 missions
    python Code/paper/specialised_dev.py eval_report                        # -> specialised_benchmark.md / .json, figures
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import binomtest, qmc

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import envelope_dev as D  # noqa: E402
import experiments as E  # noqa: E402
import harness as H  # noqa: E402

PL = D.PLOTS
G = 9.81
BUDGET, SOBOL_SEED = 40, 1
TUNE_SEEDS, EVAL_SEEDS = tuple(range(340, 350)), tuple(range(350, 355))
TUNE_MASSES, TUNE_WIND = (0.2, 0.3, 0.4), 2.5
EVAL_WINDS = (1.5, 2.0, 2.5, 3.0)
COMPETITORS = ("nmpc", "indi", "l1", "nf", "pidi")
LABEL = {"nmpc": "NMPC + DOB", "indi": "INDI", "l1": "L1", "nf": "Neural-Fly", "pidi": "PID + I"}
RANGES = {   # tune.py ranges; cap_g = carrying acceleration cap (g), not for NMPC (the cap hook does not act on its position loop)
    "nmpc": {"w_pos": (1, 100, True), "w_acc": (0.01, 1, True), "k_dob": (0.5, 8, True), "zeta": (0.5, 2, False)},
    "indi": {"fc": (1.5, 30, True), "zeta": (0.5, 2, False), "cap_g": (0.15, 0.60, False)},
    "l1": {"a": (2, 40, True), "wc": (4, 50, True), "zeta": (0.5, 2, False), "cap_g": (0.15, 0.60, False)},
    "nf": {"q": (0.3, 3000, True), "ks": (0, 2, False), "r": (0.1, 10, True), "lam": (0.001, 0.1, True), "zeta": (0.5, 2, False),
           "cap_g": (0.15, 0.60, False)},
    "pidi": {"ki": (0.1, 10, True), "a_max": (2, 10, False), "zeta": (0.5, 2, False), "cap_g": (0.15, 0.60, False)},
}
SETTING = PL / "specialised_tuning.json"


def current(m):
    cfg = H.load_config()
    if m == "nmpc":
        return dict(json.loads((H.OUT / "nmpc_track_setting.json").read_text()))
    return dict(H.method_params(m, cfg), cap_g=0.25)


def candidates(m):
    names = list(RANGES[m])
    pts = qmc.Sobol(len(names), scramble=True, seed=SOBOL_SEED).random_base2(6)[:BUDGET - 1]
    out = [current(m)]
    for u in pts:
        p = dict(current(m))
        for (n, (lo, hi, lg)), x in zip(RANGES[m].items(), u):
            p[n] = float(np.exp(np.log(lo) + x * (np.log(hi) - np.log(lo)))) if lg else float(lo + x * (hi - lo))
        out.append(p)
    return out


def split(m, p):
    """candidate -> (method params, base perturbation)."""
    p = dict(p)
    cap = p.pop("cap_g", None)
    pert = dict(E.BASE_PERT)
    if cap is not None:
        pert["acc_cap"] = float(cap) * G
    return p, pert


def tune_jobs(only=None):
    js = []
    for m in (only or COMPETITORS):
        for i, c in enumerate(candidates(m)):
            par, pert = split(m, c)
            for tr in D.TRAJS:
                for l in TUNE_MASSES:
                    for sd in TUNE_SEEDS:
                        js.append(("special/tune", m, tr, l, sd, TUNE_WIND, par, dict(pert, v4p_log=True), f"_c{i:02d}"))
    return js


def tune_rows(m, i):
    return [D.score_file(H.OUT / "special/tune" / f"{H.stem(m, tr, l, sd, TUNE_WIND, f'_c{i:02d}')}.npz")
            for tr in D.TRAJS for l in TUNE_MASSES for sd in TUNE_SEEDS]


def select():
    md = ["# Specialised tuning of the competitors (development seeds 340-349; protocol `specialised_benchmark_protocol.md`)", "",
          "40 candidates per competitor (candidate 0 = its frozen setting; 39 scrambled-Sobol points, seed 1) x 60 missions (line and zigzag x "
          "0.2 / 0.3 / 0.4 kg x 10 seeds, gusts x2.5). Rule: most deliveries, then lower median tracking RMSE, then lower index. V4 is not "
          "retuned.", ""]
    chosen = {}
    for m in COMPETITORS:
        cands = candidates(m)
        res = []
        for i in range(len(cands)):
            R = tune_rows(m, i)
            s = D.summarize(R)
            res.append((i, s["d"], s["rmse"], s["c"]))
        best = sorted(res, key=lambda x: (-x[1], x[2] if np.isfinite(x[2]) else 1e9, x[0]))[0]
        chosen[m] = dict(index=best[0], params=cands[best[0]], delivered=best[1], rmse=best[2], current_delivered=res[0][1], current_rmse=res[0][2])
        top = sorted(res, key=lambda x: (-x[1], x[2] if np.isfinite(x[2]) else 1e9, x[0]))[:5]
        md += [f"## {LABEL[m]}", "", f"Frozen setting (candidate 0): {res[0][1]} of 60 delivered, completed {res[0][3]}, median RMSE {res[0][2]:.1f} cm.",
               f"**Selected: candidate {best[0]}**: {best[1]} of 60, median RMSE {best[2]:.1f} cm. Setting: `{json.dumps({k: round(v, 4) for k, v in cands[best[0]].items()})}`.", "",
               "| Rank | Candidate | Delivered | Completed | Median RMSE (cm) |", "|---|---|---|---|---|"]
        for r, (i, d, rm, c) in enumerate(top, 1):
            md.append(f"| {r} | {i} | {d} | {c} | {rm:.1f} |")
        md.append("")
    SETTING.write_text(json.dumps(chosen, indent=1, default=float))
    (PL / "specialised_tuning.md").write_text("\n".join(md) + "\n<!-- Cups_Y1106 -->\n", encoding="utf-8")
    print("\n".join(md))


# ------------------------------------------------------------------ evaluation
def eval_specs():
    ch = json.loads(SETTING.read_text())
    m4, p4, pert4 = D.v4_spec()
    out = {"V4": (m4, p4, pert4)}
    for m in COMPETITORS:
        par, pert = split(m, ch[m]["params"])
        out[f"{LABEL[m]} (tuned)"] = (m, par, pert)
        out[f"{LABEL[m]} (tuned) + prior03_w"] = (m, par, dict(pert, handling=dict(E.TIMING_METHODS["prior03_w"]["handling"])))
    return out


def _tag(name):
    return "_" + "".join(ch for ch in name.replace("+ prior03_w", "P") if ch.isalnum())


def eval_jobs():
    js = []
    for name, (m, p, base) in eval_specs().items():
        if name == "V4":
            assert D.canonical_ok(p, base)
        for w in EVAL_WINDS:
            for tr in D.TRAJS:
                for ms in D.MASSES:
                    for sd in EVAL_SEEDS:
                        js.append(("special/eval", m, tr, D.MKEY[ms], sd, w, p, dict(base, parcel_mass=ms, v4p_log=True), f"{_tag(name)}_m{int(round(ms * 1000))}"))
    return js


def eval_rows(name, spec):
    m = spec[0]
    return [dict(D.score_file(H.OUT / "special/eval" / f"{H.stem(m, tr, D.MKEY[ms], sd, w, f'{_tag(name)}_m{int(round(ms * 1000))}')}.npz", name == "V4"),
                 fs=(H.flight_seed(tr, D.MKEY[ms], sd), w, ms), mass=ms, wind=w, traj=tr)
            for w in EVAL_WINDS for tr in D.TRAJS for ms in D.MASSES for sd in EVAL_SEEDS]


def wilson(k, n):
    ci = binomtest(int(k), int(n)).proportion_ci(method="wilson")
    return ci.low, ci.high


def eval_report():
    specs = eval_specs()
    rows = {k: eval_rows(k, s) for k, s in specs.items()}
    comp = [k for k in specs if k != "V4" and "prior03_w" not in k]
    shared = [k for k in specs if "prior03_w" in k]
    rms_unit = 1.38                                    # m/s horizontal gust RMS per gust level unit (envelope report, logged wind)
    md = ["# Fair specialised benchmark: full frozen V4 vs application-tuned competitors (development seeds 350-354)", "",
          "Competitors tuned for 0.2-0.4 kg transport in strong gusts with V4's own tuning budget (`specialised_tuning.md`); V4 not retuned. "
          "200 missions per configuration: line and zigzag x 0.20-0.40 kg x gust levels x1.5 / x2 / x2.5 / x3 (horizontal gust RMS about "
          f"{1.5 * rms_unit:.1f} / {2 * rms_unit:.1f} / {2.5 * rms_unit:.1f} / {3 * rms_unit:.1f} m/s). Disclosure: the application was "
          "chosen after seeing development results.", "",
          "| Configuration | Delivered (of 200) | " + " | ".join(f"x{w:g}" for w in EVAL_WINDS) + " | " + " | ".join(f"{m:g} kg" for m in D.MASSES) +
          " | Completed | Exceeded | RMSE (cm) | Path end | Sat. (%) | Energy |", "|---|---|" + "---|" * (len(EVAL_WINDS) + len(D.MASSES)) + "---|---|---|---|---|---|"]
    for k in specs:
        R = rows[k]
        s = D.summarize(R)
        md.append(f"| {k} | {s['d']} | " + " | ".join(str(sum(r['d'] for r in R if r['wind'] == w)) for w in EVAL_WINDS) + " | " +
                  " | ".join(str(sum(r['d'] for r in R if r['mass'] == m)) for m in D.MASSES) +
                  f" | {s['c']} | {s['over']} | {s['rmse']:.1f} | {s['reach']} | {s['sat']:.2f} | {s['energy']:.0f} |")
    md += ["", "## Paired comparisons (pooled)", ""]
    prim = {}
    for fam, lab in ((comp, "complete system, tuned"), (shared, "shared component, tuned + prior03_w")):
        b, st = D.compare_block(rows["V4"], {k: rows[k] for k in fam}, "all missions", lab)
        md += b
        strongest = max(fam, key=lambda k: sum(r["d"] for r in rows[k]))
        w_, lo_, _ = st[strongest][0]
        prim[lab] = (strongest, w_, lo_, binomtest(w_, w_ + lo_, alternative="greater").pvalue if w_ + lo_ else 1.0, st[strongest][1])
    hp = D.holm([v[3] for v in prim.values()])
    md += ["## Primary statement (pre-registered)", "", "V4 delivers more than the strongest tuned competitor of each family (one-sided McNemar, Holm over the two families).", ""]
    for (lab, (k, w_, lo_, p, bt)), h in zip(prim.items(), hp):
        md.append(f"- {lab}: strongest **{k}**; V4 +{w_} / -{lo_}; one-sided p {p:.3g}, Holm {h:.3g}; difference {bt[0]:+.1f} pp [{bt[1]:+.1f}, {bt[2]:+.1f}] "
                  f"-> **{'supported' if h < 0.05 else 'not supported'}**.")
    md += ["", "**Clustering caveat (added Nov 30, after the result; the pre-registered test is unchanged).** McNemar treats the 200 missions "
           "as independent, but missions sharing a flight seed (path x load key x seed) share one wind realisation across the four gust "
           "levels and the masses 0.2 / 0.25 and 0.35 / 0.4 kg: 30 clusters, not 200 units. The bracketed CIs in this report are "
           "flight-seed cluster bootstraps (an earlier version clustered on the full mission key, i.e. mission level, and was narrower). "
           "By that CI the complete-system advantage holds (lower bound > 0) but the shared-component advantage over NMPC + DOB "
           "(tuned) + prior03_w does not: its CI includes 0, so the nominal McNemar support is not robust on development data.", "",
           "## Per gust level (paired, V4 vs each tuned competitor)", ""]
    for w in EVAL_WINDS:
        for fam, lab in ((comp, "complete system, tuned"), (shared, "shared component")):
            b, _ = D.compare_block([r for r in rows["V4"] if r["wind"] == w], {k: [r for r in rows[k] if r["wind"] == w] for k in fam}, f"x{w:g}", lab)
            md += b
    md += ["## Reliability (delivery with Wilson 95 % CI, pooled over 0.2-0.4 kg; 50 missions per level)", "",
           "| Configuration | " + " | ".join(f"x{w:g} ({w * rms_unit:.1f} m/s)" for w in EVAL_WINDS) + " | Highest level >= 90 % (point / CI-established) | >= 95 % |", "|---|" + "---|" * (len(EVAL_WINDS) + 2)]
    for k in specs:
        cells, ok90, ok95, est90, est95, run90, run95 = [], None, None, None, None, True, True
        for w in EVAL_WINDS:
            R = [r for r in rows[k] if r["wind"] == w]
            kk = sum(r["d"] for r in R)
            lo, hi = wilson(kk, len(R))
            p = kk / len(R)
            cells.append(f"{100 * p:.0f} % [{100 * lo:.0f}, {100 * hi:.0f}]")
            run90 &= p >= 0.90
            run95 &= p >= 0.95
            if run90:
                ok90 = w
                est90 = w if lo >= 0.90 else est90
            if run95:
                ok95 = w
                est95 = w if lo >= 0.95 else est95
        f = lambda a, b: f"{'x%g' % a if a else 'below x1.5'} / {'x%g' % b if b else 'not established'}"
        md.append(f"| {k} | " + " | ".join(cells) + f" | {f(ok90, est90)} | {f(ok95, est95)} |")
    # tuning gain (tuning set, paired, selection-biased) for transparency
    ch = json.loads(SETTING.read_text())
    md += ["", "## Tuning gain on the tuning set (seeds 340-349, x2.5; paired; optimistic because selected on these missions)", "",
           "| Competitor | Frozen setting delivered (of 60) | Tuned delivered | Frozen / tuned median RMSE (cm) |", "|---|---|---|---|"]
    for m in COMPETITORS:
        md.append(f"| {LABEL[m]} | {ch[m]['current_delivered']} | {ch[m]['delivered']} | {ch[m]['current_rmse']:.1f} / {ch[m]['rmse']:.1f} |")
    (PL / "specialised_benchmark.md").write_text("\n".join(md) + "\n<!-- Cups_Y1106 -->\n", encoding="utf-8")
    (PL / "specialised_benchmark.json").write_text(json.dumps({k: D.summarize(R) for k, R in rows.items()}, indent=1, default=float))
    _figure(rows, specs, comp, shared, rms_unit)
    print("\n".join(md))


def _figure(rows, specs, comp, shared, unit):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    col = {"V4": "#AB192D", "NMPC + DOB": "#4F4A3F", "INDI": "#7A6A4F", "L1": "#9EC3D6", "Neural-Fly": "#B7A079", "PID + I": "#8A9096"}
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.6), sharey=True)
    xs = [w * unit for w in EVAL_WINDS]
    for a, fam, lab in ((ax[0], comp, "tuned competitors, complete system"), (ax[1], shared, "tuned competitors + prior03_w")):
        for k in ["V4"] + fam:
            base = k.split(" (tuned)")[0]
            ys, lo, hi = [], [], []
            for w in EVAL_WINDS:
                R = [r for r in rows[k] if r["wind"] == w]
                kk = sum(r["d"] for r in R)
                l_, h_ = wilson(kk, len(R))
                ys.append(kk / len(R)); lo.append(l_); hi.append(h_)
            a.plot(xs, ys, "-o", color=col.get(base, "#666666"), lw=2.2 if k == "V4" else 1.3, label=k)
            a.fill_between(xs, lo, hi, color=col.get(base, "#666666"), alpha=0.10, lw=0)
        for t in (0.90, 0.95):
            a.axhline(t, color="#222222", lw=0.8, ls=":")
        a.set_title(f"Specialised benchmark: {lab}"); a.set_xlabel("horizontal gust speed RMS (m/s)"); a.grid(alpha=0.3)
        a.legend(frameon=False, fontsize=7); a.set_ylim(0, 1.02)
    ax[0].set_ylabel("delivery probability, 0.2-0.4 kg (Wilson 95 % CI)")
    fig.tight_layout(); fig.savefig(PL / "specialised_benchmark.png", dpi=130); plt.close(fig)


if __name__ == "__main__":
    import argparse
    a = argparse.ArgumentParser()
    a.add_argument("mode", choices=["tune", "select", "eval", "eval_report"])
    a.add_argument("--workers", type=int, default=6)
    a.add_argument("--only", nargs="*")
    o = a.parse_args()
    if o.mode == "tune":
        H.run_jobs(tune_jobs(o.only), o.workers, "special_tune")
    elif o.mode == "eval":
        H.run_jobs(eval_jobs(), o.workers, "special_eval")
    else:
        {"select": select, "eval_report": eval_report}[o.mode]()
# Cups_Y1106
