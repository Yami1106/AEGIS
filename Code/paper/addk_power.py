"""Addendum K power analysis, revision R2 (Nov 30; no flight): power of the FINAL cluster-aware claim rules.

    python Code/paper/addk_power.py        # writes Plots/envelope/addendum_K_power.md / .json

Inputs: paired development outcomes of the specialised benchmark (seeds 350-354, 200 matched missions per configuration; protocol
9bd6d5d, results 715d0ca / 787b555) and the heading replication counts (heading_replication_results.json).

Design K-B: 1600 matched missions = 800 seed clusters (line + zigzag) for V4, V4-G and the two primary comparators; 800 missions =
400 clusters for the other eight configurations.

Simulation (every rule exactly as in addk_analysis.py):
- each simulated K seed cluster is one of the 100 development seed clusters (line + zigzag of one development seed, gust level and
  mass), drawn with replacement JOINTLY for all configurations, so the correlation between the HK-A and HK-B comparisons (they share
  V4) and the within-cluster dependence are kept;
- test: clustered McNemar (Durkalski et al. 2003), one-sided; Holm over the family; claim = Holm p < 0.05 AND seed-cluster bootstrap
  95 % lower bound > 0 (1000 resamples per simulated study);
- 'half effect': each V4-only win becomes a tie with probability (p10 - p01) / (2 p10), separately per comparison.
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.stats import binom, norm, wilcoxon

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import envelope_dev as D  # noqa: E402
import harness as H  # noqa: E402
import specialised_dev as SP  # noqa: E402

A_, B_ = "L1 (tuned)", "NMPC + DOB (tuned) + prior03_w"
SECONDARY = [k for k in SP.eval_specs() if k not in ("V4", A_, B_)]
NC_P, NC_S = 800, 400                       # seed clusters: primary (1600 missions), secondary (800 missions)
NI = 0.05


# ---------------------------------------------------------------- helpers
def crit(n, alpha):
    c = np.arange(n + 2)
    return int(c[np.argmax(binom.sf(c - 1, n, 0.5) <= alpha)])


def power_exact(N, p10, p01, alpha):
    """Supplementary: exact unconditional power of the ordinary exact McNemar test (independent missions)."""
    pd = p10 + p01
    q = p10 / pd
    nd = np.arange(N + 1)
    w = binom.pmf(nd, N, pd)
    pr = np.array([binom.sf(crit(n, alpha) - 1, n, q) if n else 0.0 for n in nd])
    return float(np.sum(w * pr))


def cl_p(d):
    """d: (n_sim_or_1, n_clusters) per-cluster (treatment-only - comparator-only); one-sided Durkalski p."""
    v = (d ** 2).sum(-1)
    with np.errstate(invalid="ignore", divide="ignore"):
        z = np.where(v > 0, d.sum(-1) / np.sqrt(np.maximum(v, 1e-300)), 0.0)
    return norm.sf(z)


def holm2(p1, p2):
    lo, hi = np.minimum(p1, p2), np.maximum(p1, p2)
    a_lo = np.minimum(1, 2 * lo)
    a_hi = np.maximum(a_lo, hi)
    return np.where(p1 <= p2, a_lo, a_hi), np.where(p1 <= p2, a_hi, a_lo)


def thin(rng, a, b, p10, p01):
    """Half the net effect: V4-only wins -> ties with probability (p10 - p01) / (2 p10)."""
    b = b.copy()
    w = np.nonzero(a & ~b)[0]
    b[w[rng.random(len(w)) < (p10 - p01) / (2 * p10)]] = True
    return b


def boot_lb(rng, d_cl, n_cl_missions, n_boot=1000):
    """Lower 2.5 % percentile of the cluster-bootstrap mean difference (sum d / sum missions)."""
    W = rng.multinomial(len(d_cl), np.full(len(d_cl), 1 / len(d_cl)), size=n_boot)
    return np.percentile((W @ d_cl) / (W @ n_cl_missions), 2.5), W


# ---------------------------------------------------------------- data
def dev_data():
    specs = SP.eval_specs()
    rows = {k: SP.eval_rows(k, s) for k, s in specs.items()}
    v = rows["V4"]
    grp = {}
    for i, r in enumerate(v):
        grp.setdefault((r["wind"], r["mass"], r["fs"][0] // 10000), {})[r["traj"]] = i
    pairs = np.array([(g["line"], g["zigzag"]) for g in grp.values()])
    assert len(pairs) == 100
    for k in rows:   # alignment check: the specialised rows of every configuration are in the same mission order
        assert [(r["wind"], r["mass"], r["traj"], r["fs"]) for r in rows[k]] == [(r["wind"], r["mass"], r["traj"], r["fs"]) for r in v], k
    get = lambda k, f: np.array([bool(r[f]) for r in rows[k]])  # noqa: E731
    rm = lambda k: np.array([r["rmse"] if r["c"] and np.isfinite(r["rmse"]) else np.inf for r in rows[k]])  # noqa: E731
    return rows, pairs, get, rm


# ---------------------------------------------------------------- simulations
def sim_family(get, pairs, comps, nc, half, n_sim=2000, n_boot=1000, seed=0, m_family=2):
    """Joint simulation of a Holm family of comparisons of V4 against comps (list). Returns P(claim) per comparison, P(all), P(any)."""
    rng = np.random.default_rng(seed)
    a0 = get("V4", "d")
    bs = [get(k, "d") for k in comps]
    eff = [(np.mean(a0 & ~b), np.mean(~a0 & b)) for b in bs]
    claims = np.zeros((n_sim, len(comps)), bool)
    for s in range(n_sim):
        pick = pairs[rng.integers(len(pairs), size=nc)].ravel()
        a = a0[pick]
        ps, lbs = [], []
        W = rng.multinomial(nc, np.full(nc, 1 / nc), size=n_boot)
        for j, b0 in enumerate(bs):
            b = b0[pick]
            if half:
                b = thin(rng, a, b, *eff[j])
            d = (a.astype(float) - b.astype(float)).reshape(nc, 2).sum(1)
            ps.append(float(cl_p(d[None])[0]))
            lbs.append(np.percentile((W @ d) / (W @ np.full(nc, 2.0)), 2.5))
        ps = np.array(ps)
        order = np.argsort(ps)
        adj, run = np.empty(len(ps)), 0.0
        for i, j in enumerate(order):
            run = max(run, min(1.0, (m_family - i) * ps[j]))
            adj[j] = run
        claims[s] = (adj < 0.05) & (np.array(lbs) > 0)
    return claims.mean(0), float(claims.all(1).mean()), float(claims.any(1).mean())


import warnings
warnings.filterwarnings("ignore", category=RuntimeWarning)


def sim_claim_c(get, rm, pairs, nc=NC_P, n_sim=400, n_boot=400, seed=7):
    """Joint simulation of claim C (C1 cluster Wilcoxon + CI of the median, C2 clustered sign, Holm over two each; C3 both NI gates)
    for V4 vs (L1, NMPC + prior), at the development effect."""
    rng = np.random.default_rng(seed)
    a_c, a_o, a_r = get("V4", "c"), get("V4", "over"), rm("V4")
    comp = [(get(k, "c"), get(k, "over"), rm(k)) for k in (A_, B_)]
    res = np.zeros((n_sim, 2, 5), bool)        # c1, c2, c3c, c3e, all
    for s in range(n_sim):
        cl = rng.integers(len(pairs), size=nc)
        pick = pairs[cl].ravel()
        W = rng.multinomial(nc, np.full(nc, 1 / nc), size=n_boot)
        p1s, p2s, rows_ = [], [], []
        for (bc, bo, br) in comp:
            ar, brr = a_r[pick], br[pick]
            joint = np.isfinite(ar) & np.isfinite(brr)
            diff = np.where(joint, brr - ar, np.nan).reshape(nc, 2)
            cm = np.nanmean(np.where(np.isnan(diff), np.nan, diff), 1)
            cm = cm[np.isfinite(cm)]
            p1 = float(wilcoxon(cm, alternative="greater").pvalue) if len(cm) else 1.0
            # bootstrap CI of the median mission-level paired difference over jointly completed missions
            meds = []
            dflat = diff.ravel()
            for wv in W:
                rep = np.repeat(np.arange(nc), wv)
                x = dflat.reshape(nc, 2)[rep].ravel()
                x = x[np.isfinite(x)]
                meds.append(np.median(x) if len(x) else np.nan)
            lb1 = np.nanpercentile(meds, 2.5)
            sg = (np.sign(np.where(np.isinf(ar) & np.isinf(brr), 0, (brr > ar).astype(float) - (ar > brr).astype(float)))).reshape(nc, 2).sum(1)
            p2 = float(cl_p(sg[None])[0])
            dc = (a_c[pick].astype(float) - bc[pick]).reshape(nc, 2).sum(1)
            do = (a_o[pick].astype(float) - bo[pick]).reshape(nc, 2).sum(1)
            lbc = np.percentile((W @ dc) / (2 * nc), 2.5)
            ubo = np.percentile((W @ do) / (2 * nc), 97.5)
            p1s.append(p1)
            p2s.append(p2)
            rows_.append((lb1, lbc > -NI, ubo < NI))
        h1 = holm2(np.array(p1s[0]), np.array(p1s[1]))
        h2 = holm2(np.array(p2s[0]), np.array(p2s[1]))
        for j in range(2):
            c1 = h1[j] < 0.05 and rows_[j][0] > 0
            c2 = h2[j] < 0.05
            res[s, j] = (c1, c2, rows_[j][1], rows_[j][2], c1 and c2 and rows_[j][1] and rows_[j][2])
    return res.mean(0)


def ni_power_zero(get, pairs, comp, field, nc):
    """Analytic power of a 5 pp non-inferiority gate when the TRUE difference is 0, using the development cluster variance of the
    paired difference (centred) scaled to nc clusters of 2 missions: Phi(margin / SE - 1.96)."""
    a, b = get("V4", field), get(comp, field)
    d = (a.astype(float) - b.astype(float))[pairs].sum(1)
    d = d - d.mean()
    se = np.sqrt(nc * d.var(ddof=1)) / (2 * nc)
    return float(norm.cdf(NI / se - 1.96)), float(se)


def sim_g0(p10, p01, half=False, dependent=False, nc=NC_P, n_sim=2000, n_boot=1000, seed=11):
    """HK-G0 (V4-G vs V4): multinomial matched-mission outcomes (V4-G-only win / V4-only win / tie); within-cluster independent, or
    fully dependent (both paths of a seed identical: worst case, 800 effective missions). Claim: clustered p < 0.05 and CI lb > 0."""
    rng = np.random.default_rng(seed)
    if half:
        p10 = p10 - (p10 - p01) / 2
    ok = 0
    for _ in range(n_sim):
        u = rng.random(nc if dependent else 2 * nc)
        s = np.where(u < p10, 1.0, np.where(u < p10 + p01, -1.0, 0.0))
        d = (np.repeat(s, 2) if dependent else s).reshape(nc, 2).sum(1)
        p = float(cl_p(d[None])[0])
        W = rng.multinomial(nc, np.full(nc, 1 / nc), size=n_boot)
        lb = np.percentile((W @ d) / (2.0 * nc), 2.5)
        ok += (p < 0.05) and lb > 0
    return ok / n_sim


def main():
    rows, pairs, get, rm = dev_data()
    a0 = get("V4", "d")
    out = dict(rates={})
    md = ["# Addendum K power analysis, revision R2 (final cluster-aware claim rules; no flight)", "",
          "Script `Code/paper/addk_power.py`. Supersedes revision R1 (exact-McNemar power, kept in git history at 52af71d). Inputs: paired "
          "development outcomes of the specialised benchmark (seeds 350-354; 200 matched missions per configuration, the K grid of gust "
          "levels x1.5-x3 and 0.20-0.40 kg, both paths) and the heading replication counts.", "",
          "**Every simulated rule is the registered one:** clustered McNemar (Durkalski et al. 2003, one-sided), Holm over the family, "
          "and the seed-cluster bootstrap 95 % lower bound > 0. Each simulated K seed cluster (line + zigzag) is one development seed "
          "cluster drawn with replacement **jointly** for all configurations, which keeps (i) the within-seed dependence of the two paths, "
          "(ii) the paired discordance of each comparison and (iii) the correlation between comparisons that share V4.", "",
          "## Assumed paired discordance rates (development)", "",
          "| Comparison | V4-only wins p10 | Competitor-only p01 | Effect | Half effect | Supplementary: exact-McNemar power at N, dev / half (alpha 0.025) |",
          "|---|---|---|---|---|---|"]
    for k in [A_, B_] + SECONDARY:
        b0 = get(k, "d")
        p10, p01 = float(np.mean(a0 & ~b0)), float(np.mean(~a0 & b0))
        N = 2 * (NC_P if k in (A_, B_) else NC_S)
        h10 = p10 - (p10 - p01) / 2
        out["rates"][k] = dict(p10=p10, p01=p01, effect=p10 - p01, exact_power=[power_exact(N, p10, p01, 0.025), power_exact(N, h10, p01, 0.025)])
        md.append(f"| V4 vs {k} | {100 * p10:.1f} % | {100 * p01:.1f} % | {100 * (p10 - p01):+.1f} pp | {50 * (p10 - p01):+.1f} pp | "
                  f"N = {N}: {out['rates'][k]['exact_power'][0]:.3f} / {out['rates'][k]['exact_power'][1]:.3f} |")
    # F1 primary family
    md += ["", "## F1: HK-A and HK-B jointly (Holm over two, full claim rule; 800 clusters; 2000 studies x 1000 bootstrap resamples)", "",
           "| Assumed true effects | P(HK-A claimed) | P(HK-B claimed) | P(both) | P(at least one) |", "|---|---|---|---|---|"]
    out["F1"] = {}
    for lab, half, sd in (("development effects", False, 1), ("half the development effects", True, 2)):
        pc, pall, pany = sim_family(get, pairs, [A_, B_], NC_P, half, seed=sd)
        out["F1"][lab] = dict(hk_a=float(pc[0]), hk_b=float(pc[1]), both=pall, any=pany)
        md.append(f"| {lab} | {pc[0]:.3f} | {pc[1]:.3f} | {pall:.3f} | {pany:.3f} |")
    # S1
    md += ["", "## S1: V4 vs the other eight (Holm over eight, full claim rule; 400 clusters each; 1000 studies x 1000 resamples)", "",
           "| Assumed true effects | P(all eight claimed) | P(at least one) | Per comparison |", "|---|---|---|---|"]
    out["S1"] = {}
    for lab, half, sd in (("development effects", False, 3), ("half the development effects", True, 4)):
        pc, pall, pany = sim_family(get, pairs, SECONDARY, NC_S, half, n_sim=1000, seed=sd, m_family=8)
        out["S1"][lab] = dict(per={k: float(p) for k, p in zip(SECONDARY, pc)}, all=pall, any=pany)
        md.append(f"| {lab} | {pall:.3f} | {pany:.3f} | " + "; ".join(f"{k} {p:.2f}" for k, p in zip(SECONDARY, pc)) + " |")
    # claim C
    md += ["", "## Claim C (C1 + C2 + both C3 non-inferiority gates; Holm over the two comparators; 800 clusters; 400 studies x 400 resamples)", "",
           "At the development effect only (a 'half effect' is not defined for RMSE distributions). Columns: probability that each "
           "condition holds, and that claim C holds.", "",
           "| Comparator | C1 | C2 | C3 completion | C3 exceedance | Claim C |", "|---|---|---|---|---|---|"]
    cc = sim_claim_c(get, rm, pairs)
    out["C"] = {}
    for j, k in enumerate((A_, B_)):
        out["C"][k] = dict(zip(("c1", "c2", "c3_completion", "c3_exceedance", "claim"), map(float, cc[j])))
        md.append(f"| {k} | " + " | ".join(f"{x:.3f}" for x in cc[j]) + " |")
    md += ["", "**Non-inferiority gates when the true difference is exactly 0** (analytic, development cluster variance scaled to 800 "
           "clusters; margin 5 pp):", "", "| Comparator | Completion: power (SE) | Exceedance: power (SE) |", "|---|---|---|"]
    out["NI_zero"] = {}
    for k in (A_, B_):
        pc_, sc_ = ni_power_zero(get, pairs, k, "c", NC_P)
        po_, so_ = ni_power_zero(get, pairs, k, "over", NC_P)
        out["NI_zero"][k] = dict(completion=[pc_, sc_], exceedance=[po_, so_])
        md.append(f"| {k} | {pc_:.3f} ({100 * sc_:.2f} pp) | {po_:.3f} ({100 * so_:.2f} pp) |")
    # K9
    rep = json.loads((H.ROOT / "Plots" / "medium_payload" / "heading_replication_results.json").read_text())
    w_, l_, _ = rep["mcnemar_medium"]
    n_rep = 2 * len(range(360, 400)) * 3 * 4 + 2 * len(range(1100, 1120)) * 3 * 4    # 2 paths x seeds x 3 masses x 4 conditions
    assert n_rep == 1440 == rep["n_medium"]
    scen = [("replication effect (+6.0 pp; 97 : 10 per 1440)", w_ / n_rep, l_ / n_rep, False),
            ("half the replication effect", w_ / n_rep, l_ / n_rep, True),
            ("first-test gusts-x2 effect (+3.3 pp; 9 : 5 per 120)", 9 / 120, 5 / 120, False),
            ("half the first-test effect", 9 / 120, 5 / 120, True)]
    md += ["", "## K9 family F2: HK-G0, V4-G vs canonical V4 (alpha 0.05, full claim rule; 800 clusters; 2000 studies)", "",
           "The replication's paired outcomes are not available per K cluster, so matched-mission outcomes are simulated from the "
           "discordance rates, under two bounding dependence assumptions for the two paths of a seed.", "",
           "| Assumed true effect | Power, paths independent | Power, paths fully dependent (worst case) |", "|---|---|---|"]
    out["F2"] = {}
    for i, (lab, p10, p01, half) in enumerate(scen):
        pi = sim_g0(p10, p01, half=half, seed=20 + i)
        pd = sim_g0(p10, p01, half=half, dependent=True, seed=40 + i)
        out["F2"][lab] = dict(independent=pi, dependent=pd)
        md.append(f"| {lab} | {pi:.3f} | {pd:.3f} |")
    # K9.5 NI gates vs V4 at zero true difference: unpaired binomial SE (conservative for positively correlated pairs), design effect <= 2
    pc_v = rep["completed"][0] / 1760
    po_v = rep["over"][0] / 1760
    ni = {}
    for lab, p in (("completion", pc_v), ("exceedance", po_v)):
        se_i = np.sqrt(2 * p * (1 - p) / (2 * NC_P))
        se_d = np.sqrt(2 * p * (1 - p) / NC_P)
        ni[lab] = [float(norm.cdf(NI / se_i - 1.96)), float(norm.cdf(NI / se_d - 1.96))]
    out["K9_NI_zero"] = ni
    md += ["", "**K9.5 non-inferiority gates (V4-G vs V4) at a true difference of 0**, unpaired binomial SE at the replication's V4 rates "
           f"(completion {100 * pc_v:.0f} %, exceedances {100 * po_v:.0f} %), conservative for positively correlated pairs: completion "
           f"{ni['completion'][0]:.3f} (independent paths) / {ni['completion'][1]:.3f} (fully dependent); exceedance {ni['exceedance'][0]:.3f} / "
           f"{ni['exceedance'][1]:.3f}."]
    # F3
    pf3 = out["F1"]
    md += ["", "## K9 family F3: V4-G vs L1 (tuned) and vs NMPC + DOB (tuned) + prior03_w (Holm over two)", "",
           "No development data pair V4-G with the competitors. Under the **no-added-benefit assumption** (V4-G's paired discordance "
           "against each competitor equals canonical V4's), F3 has exactly F1's power: "
           f"{pf3['development effects']['hk_a']:.2f} / {pf3['development effects']['hk_b']:.2f} (vs L1 / vs NMPC) at the development "
           f"effects and {pf3['half the development effects']['hk_a']:.2f} / {pf3['half the development effects']['hk_b']:.2f} at half. "
           "No additive gain from the heading recovery is assumed. F4 (the other eight, Holm over eight) likewise equals S1.", ""]
    hb = out["F1"]["half the development effects"]["hk_b"]
    md += ["## Reading", "",
           f"- **HK-B drives the sample size.** With the final cluster-aware rule, power is {out['F1']['development effects']['hk_b']:.2f} at the "
           f"development effect and **{hb:.2f} at half the effect** (target 0.80). HK-A: {out['F1']['development effects']['hk_a']:.2f} / "
           f"{out['F1']['half the development effects']['hk_a']:.2f}.",
           "- **90 % power at half the HK-B effect is not reached** within the approved budget; this is stated, not compensated.",
           "- **Meaningful (>= 5 pp)** cannot be reached for HK-B if its true effect is only half the development effect (3.5 pp).",
           "- **HK-G0** is powered at the replication effect and at half of it under either dependence assumption; at half the much weaker "
           "first-test effect it is not.",
           "- **Sample size fixed now.** N is never increased, no seed is added, and no hypothesis, comparator, margin or criterion changes "
           "after any evaluation result is seen. No early stopping.", "", "<!-- Cups_Y1106 -->"]
    (D.PLOTS / "addendum_K_power.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (D.PLOTS / "addendum_K_power.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
# Cups_Y1106
