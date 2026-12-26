"""Addendum K analysis (sections K5-K9), frozen with the protocol. It reads flight files only; it flies nothing.

    python Code/paper/addk_analysis.py                  # the registered K: Capstone_local_files/paper/addk/*; needs the runner's gate file
    python Code/paper/addk_analysis.py --dev-dry-run    # DEVELOPMENT dry run on the specialised benchmark (seeds 350-354)

The dev dry run exercises the same code on development flights (gust levels x1.5-x3, all 11 configurations, 200 matched missions,
no S-x1 / S-dist / V4-G data) and writes Plots/envelope/addendum_K_analysis_DEV_DRYRUN.md / .json. It is not a K result.

Pre-specified (addendum_K_final.md, revision R2 of Nov 30: cluster-aware primary inference):
- unit = matched mission (seed x path); cluster = the seed (its two paths; 800 clusters in the primary set). Development dry run:
  cluster = development flight seed (that design shared one wind realisation across gust levels).
- Every primary decision is cluster-aware:
  * paired binary outcomes (delivery, C2 better/worse): clustered McNemar / clustered sign test of Durkalski et al. (2003),
    Z = sum_k d_k / sqrt(sum_k d_k^2), d_k = (treatment-only - comparator-only) count in cluster k, one-sided normal p;
  * CIs: seed-cluster percentile bootstrap, 2000 resamples;
  * C1 tracking: Wilcoxon signed-rank on the cluster means of the paired RMSE differences (clusters are independent).
  The ordinary exact McNemar p and the mission-level bootstrap CI are reported as SUPPLEMENTARY only.
- (A)/(B) family F1: HK-A, HK-B; claim iff Holm-adjusted clustered p < 0.05 AND cluster 95 % CI lower bound > 0; meaningful if also
  >= 5 pp; contradicted if the upper bound < 0. S1: the other eight configurations, same rule, Holm over eight.
- (C): C1 cluster Wilcoxon (one-sided, V4 lower) + cluster CI of the median paired difference; C2 clustered sign test with
  non-completed = worst (both failed: tie); Holm over the two comparators within C1 and within C2; C3 non-inferiority: completion
  lower bound > -5 pp and exceedance upper bound < +5 pp (cluster CIs). Claim C iff all hold.
- (D): estimation only (no pass/fail): logistic delivered ~ RMS wind (m/s), w90 / w95 with seed-cluster CIs, pooled and per mass;
  K minus development difference with a CI from independent bootstraps; observed delivery rates per cell with Wilson CIs, labelled
  as observed (not fitted); no extrapolation outside the tested range.
- K9 (V4-G = V4 + wh_gov, 60 deg): family F2 = HK-G0 (V4-G vs canonical V4), alpha 0.05; family F3 = HK-G1 (vs L1 tuned) and HK-G2
  (vs NMPC + DOB tuned + prior03_w), Holm over two; family F4 = V4-G vs the other eight, Holm over eight. Same claim rule. Regression
  report vs canonical V4 (completion, exceedances, tracking, per gust level and per mass) and the recommendation rule of K9.5.
"""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import binom, norm, wilcoxon

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import addk_design as KD  # noqa: E402
import envelope_dev as D  # noqa: E402
import envelope_final as EF  # noqa: E402
import harness as H  # noqa: E402
import specialised_dev as SP  # noqa: E402
import specialised_rmse as SR  # noqa: E402

PRIMARY = {"HK-A (complete system)": "L1 (tuned)", "HK-B (shared component)": "NMPC + DOB (tuned) + prior03_w"}
WHGOV = "V4-G"                                    # V4 + wh_gov (60 deg), K9; implementation name wh_gov unchanged
G_PRIMARY = {"HK-G1 (V4-G vs complete-system L1)": "L1 (tuned)",
             "HK-G2 (V4-G vs shared-component NMPC)": "NMPC + DOB (tuned) + prior03_w"}
N_BOOT = 2000
DEV_W90, DEV_W95 = 2.61, 2.16                     # development V4 thresholds (m/s), medium_payload_envelope_final.md
NI_MARGIN = 5.0                                   # pp, C3 and K9.5 (justification in addendum_K_final.md, K6 C3)
GATES = H.ROOT / "Plots" / "envelope" / "addendum_K_gates.json"


# ---------------------------------------------------------------- data
def _row(f, name, m, cluster, check_v4):
    r = D.score_file(f, check_v4)
    r["rmse_tf"] = SR.to_failure(f)
    return dict(r, cfg=name, set=m["set"], traj=m["traj"], load=m["load"], seed=m["seed"], wind=m["wind"], mass=m["mass"], cond=m["cond"],
                key=(m["set"], m["traj"], m["load"], m["seed"], m["wind"], m["mass"], m["cond"]), cl=cluster, fs=(cluster,))


def load_k():
    specs = SP.eval_specs()
    jobs = KD.core_jobs(specs)
    assert KD.list_hash(jobs) == KD.REGISTERED_CORE_SHA256
    rows = {}
    for m in KD.missions():
        for name in KD.configs_for(m):
            j = KD.job(name, m, specs)
            f = H.OUT / j[0] / f"{H.stem(j[1], j[2], j[3], j[4], j[5], j[8])}.npz"
            rows.setdefault(name, []).append(_row(f, name, m, m["seed"], name == "V4"))
    wj = KD.whgov_jobs(specs)
    assert KD.list_hash(wj) == KD.REGISTERED_WHGOV_SHA256
    for j in wj:
        f = H.OUT / j[0] / f"{H.stem(j[1], j[2], j[3], j[4], j[5], j[8])}.npz"
        if f.exists():
            with np.load(f, allow_pickle=False) as z:
                assert json.loads(str(z["pert"])).get("v4i") == KD.WH_GOV, f
            m = dict(set="primary", traj=j[2], load=j[3], seed=j[4], wind=j[5], mass=j[7]["parcel_mass"], cond="none")
            rows.setdefault(WHGOV, []).append(_row(f, WHGOV, m, j[4], False))
    return rows


def load_dev():
    """Development dry run: the specialised benchmark (seeds 350-354) laid out as K's primary set."""
    specs = SP.eval_specs()
    rows = {}
    for name, s in specs.items():
        meth = s[0]
        for w in SP.EVAL_WINDS:
            for tr in D.TRAJS:
                for ms in D.MASSES:
                    for sd in SP.EVAL_SEEDS:
                        f = H.OUT / "special/eval" / f"{H.stem(meth, tr, D.MKEY[ms], sd, w, f'{SP._tag(name)}_m{int(round(ms * 1000))}')}.npz"
                        m = dict(set="primary", traj=tr, load=D.MKEY[ms], seed=sd, wind=w, mass=ms, cond="none")
                        rows.setdefault(name, []).append(_row(f, name, m, H.flight_seed(tr, D.MKEY[ms], sd), name == "V4"))
    return rows


def prim(R):
    """The primary set only (HK-A/B, S1, C and the K9 families are defined on it; S-x1 and S-dist are reported separately)."""
    return [r for r in R if r["set"] == "primary" and r["cond"] == "none"]


# ---------------------------------------------------------------- statistics
def pair(A, B):
    """Matched missions, one to one (every key unique within a configuration; every comparator mission has its treatment match)."""
    ak, bk = {r["key"]: r for r in A}, {r["key"]: r for r in B}
    assert len(ak) == len(A) and len(bk) == len(B), "duplicate matched-mission key"
    assert set(bk) <= set(ak), "comparator missions without a treatment match"
    return [(ak[k], bk[k]) for k in sorted(bk, key=str)]


def mcnemar_1s(P, f=lambda r: r["d"]):
    """Ordinary exact one-sided McNemar (SUPPLEMENTARY: treats matched missions as independent)."""
    w = sum(1 for a, b in P if f(a) and not f(b))
    l_ = sum(1 for a, b in P if f(b) and not f(a))
    return w, l_, float(binom.sf(w - 1, w + l_, 0.5)) if w + l_ else 1.0


def cl_test(P, s):
    """Clustered McNemar / clustered sign test (Durkalski, Palesch, Lipsitz & Rust 2003, Stat Med 22:2417), one-sided.
    s(a, b) in {-1, 0, +1} per matched mission; d_k = sum over cluster k; Z = sum d_k / sqrt(sum d_k^2); H1: E[s] > 0."""
    acc = defaultdict(float)
    for a, b in P:
        acc[a["cl"]] += s(a, b)
    d = np.fromiter(acc.values(), float)
    v = float((d ** 2).sum())
    return (float(d.sum() / np.sqrt(v)), float(norm.sf(d.sum() / np.sqrt(v)))) if v > 0 else (0.0, 1.0)


def deliv(a, b):
    return float(a["d"]) - float(b["d"])


def clusters_of(P, clustered=True):
    keys = [a["cl"] if clustered else i for i, (a, _) in enumerate(P)]
    uk = sorted(set(keys), key=str)
    ix = {k: i for i, k in enumerate(uk)}
    members = [[] for _ in uk]
    for i, k in enumerate(keys):
        members[ix[k]].append(i)
    return members


def boot(P, stat, clustered=True, n=N_BOOT, seed=0):
    """Percentile 95 % CI of stat(list of pairs); resampling clusters (seed) or single matched missions."""
    members = clusters_of(P, clustered)
    rg = np.random.default_rng(seed)
    vals = []
    for _ in range(n):
        idx = [j for c in rg.integers(0, len(members), len(members)) for j in members[c]]
        v = stat([P[j] for j in idx])
        if np.isfinite(v):
            vals.append(v)
    return (float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))) if vals else (np.nan, np.nan)


def diff_pp(P, f=lambda r: r["d"]):
    return 100.0 * np.mean([float(f(a)) - float(f(b)) for a, b in P]) if P else np.nan


def holm(ps):
    return D.holm(ps)


def verdict_of(h, ci, d, alpha=0.05):
    if h < alpha and ci[0] > 0:
        return "supported, meaningful" if d >= 5 else "supported"
    return "contradicted (comparator better)" if ci[1] < 0 else "not supported"


def claim_block(rows, comps, title, treat="V4", holm_family=True, alpha=0.05):
    """comps: label -> comparator configuration. Pairs (treatment, comparator) on the primary set."""
    tl = "V4-G" if treat == WHGOV else "V4"
    out, md = {}, [f"#### {title}", "",
                   f"| Comparison | Matched missions (clusters) | {tl} / comparator delivered | {tl}-only / comparator-only | Clustered McNemar Z, one-sided p | "
                   f"Holm p | {tl} - comparator pp [95 % seed-cluster CI] | Claim | Supplementary: exact McNemar p; mission-level CI |",
                   "|---|---|---|---|---|---|---|---|---|"]
    res = []
    for lab, k in comps.items():
        P = pair(prim(rows[treat]), prim(rows[k]))
        z, p = cl_test(P, deliv)
        w, l_, pe = mcnemar_1s(P)
        res.append((lab, k, P, z, p, w, l_, pe, diff_pp(P), boot(P, diff_pp), boot(P, diff_pp, clustered=False)))
    hp = holm([r[4] for r in res]) if holm_family else [r[4] for r in res]
    for (lab, k, P, z, p, w, l_, pe, d, ci, cim), h in zip(res, hp):
        v = verdict_of(h, ci, d, alpha)
        na, nb = sum(a["d"] for a, _ in P), sum(b["d"] for _, b in P)
        ncl = len(clusters_of(P))
        md.append(f"| {lab} | {len(P)} ({ncl}) | {na} / {nb} | {w} / {l_} | {z:.2f}, {p:.3g} | {h:.3g} | {d:+.1f} [{ci[0]:+.1f}, {ci[1]:+.1f}] | "
                  f"**{v}** | {pe:.3g}; [{cim[0]:+.1f}, {cim[1]:+.1f}] |")
        out[lab] = dict(treatment=treat, comparator=k, n=len(P), clusters=ncl, treat_delivered=na, comp_delivered=nb, wins=w, losses=l_,
                        z=z, p_clustered=p, holm=h, diff=d, ci=ci, p_exact_mcnemar_suppl=pe, ci_mission_suppl=cim, verdict=v)
    return md + [""], out


def descriptive(rows, k, by, title, treat="V4"):
    tl = "V4-G" if treat == WHGOV else "V4"
    md = [f"#### {title}: {tl} vs {k}", "", f"| {by} | Matched | {tl} / comparator delivered | {tl} - comparator pp [95 % seed-cluster CI] |",
          "|---|---|---|---|"]
    P = pair(prim(rows[treat]), prim(rows[k]))
    out = {}
    for v in sorted({a[by] for a, _ in P}):
        Q = [(a, b) for a, b in P if a[by] == v]
        ci = boot(Q, diff_pp)
        lab = f"x{v:g} ({v * EF.UNIT:.1f} m/s)" if by == "wind" else f"{v:g} kg"
        md.append(f"| {lab} | {len(Q)} | {sum(a['d'] for a, _ in Q)} / {sum(b['d'] for _, b in Q)} | {diff_pp(Q):+.1f} [{ci[0]:+.1f}, {ci[1]:+.1f}] |")
        out[str(v)] = dict(n=len(Q), diff=diff_pp(Q), ci=ci)
    return md + [""], out


def _inf(r):
    return r["rmse"] if r["c"] and np.isfinite(r["rmse"]) else np.inf


def _sgn_better(a, b):
    return float(_inf(a) < _inf(b)) - float(_inf(b) < _inf(a))


def cluster_wilcoxon(J):
    """C1 test: Wilcoxon signed-rank (one-sided, treatment lower RMSE) on the cluster means of (comparator - treatment) RMSE."""
    acc = defaultdict(list)
    for a, b in J:
        acc[a["cl"]].append(b["rmse"] - a["rmse"])
    m = np.array([np.mean(v) for v in acc.values()])
    return (float(wilcoxon(m, alternative="greater").pvalue) if len(m) and np.any(m != 0) else 1.0), len(m)


def tracking(rows):
    md, out = ["### (C) Tracking error without losing completion or payload protection", "",
               "| Comparator | Jointly completed (clusters) | C1 median RMSE V4 / comp (cm) | C1 median paired diff comp - V4 [95 % CI] | C1 cluster Wilcoxon p | "
               "C1 Holm | C2 V4 lower / comp lower (failed = worst) | C2 clustered sign p | C2 Holm | C3 completion V4 - comp [95 % CI] | "
               "C3 exceedance V4 - comp [95 % CI] | Up-to-failure median V4 / comp | Claim C | Suppl.: mission-level Wilcoxon p; exact sign p |",
               "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"], {}
    res = []
    for lab, k in PRIMARY.items():
        P = pair(prim(rows["V4"]), prim(rows[k]))
        J = [(a, b) for a, b in P if a["c"] and b["c"]]
        dv = np.array([b["rmse"] - a["rmse"] for a, b in J])
        p1, ncl = cluster_wilcoxon(J)
        p1m = float(wilcoxon(dv, alternative="greater").pvalue) if len(dv) else 1.0
        med = lambda Q: float(np.median([b["rmse"] - a["rmse"] for a, b in Q])) if Q else np.nan  # noqa: E731
        ci1 = boot(J, med)
        better = sum(1 for a, b in P if _inf(a) < _inf(b))
        worse = sum(1 for a, b in P if _inf(b) < _inf(a))
        _, p2 = cl_test(P, _sgn_better)
        p2e = float(binom.sf(better - 1, better + worse, 0.5)) if better + worse else 1.0
        cc = boot(P, lambda Q: diff_pp(Q, lambda r: r["c"]))
        ce = boot(P, lambda Q: diff_pp(Q, lambda r: r["over"]))
        tf = (float(np.nanmedian([a["rmse_tf"] for a, _ in P])), float(np.nanmedian([b["rmse_tf"] for _, b in P])))
        res.append((lab, k, P, J, dv, p1, ncl, p1m, ci1, better, worse, p2, p2e, cc, ce, tf))
    h1 = holm([r[5] for r in res])
    h2 = holm([r[11] for r in res])
    for (lab, k, P, J, dv, p1, ncl, p1m, ci1, better, worse, p2, p2e, cc, ce, tf), a1, a2 in zip(res, h1, h2):
        c1 = a1 < 0.05 and ci1[0] > 0
        c2 = a2 < 0.05
        c3c, c3e = cc[0] > -NI_MARGIN, ce[1] < NI_MARGIN
        ok = c1 and c2 and c3c and c3e
        why = "holds" if ok else "fails (" + ", ".join(n for n, v in (("C1", c1), ("C2", c2), ("C3 completion", c3c), ("C3 exceedance", c3e)) if not v) + ")"
        mv = float(np.median([a["rmse"] for a, _ in J])) if J else np.nan
        mc = float(np.median([b["rmse"] for _, b in J])) if J else np.nan
        md.append(f"| {k} | {len(J)} ({ncl}) | {mv:.1f} / {mc:.1f} | {np.median(dv):+.1f} [{ci1[0]:+.1f}, {ci1[1]:+.1f}] | {p1:.3g} | {a1:.3g} | "
                  f"{better} / {worse} | {p2:.3g} | {a2:.3g} | {diff_pp(P, lambda r: r['c']):+.1f} [{cc[0]:+.1f}, {cc[1]:+.1f}] | "
                  f"{diff_pp(P, lambda r: r['over']):+.1f} [{ce[0]:+.1f}, {ce[1]:+.1f}] | {tf[0]:.1f} / {tf[1]:.1f} | **{why}** | {p1m:.3g}; {p2e:.3g} |")
        out[k] = dict(n_joint=len(J), clusters=ncl, c1_p=p1, c1_holm=a1, c1_ci=ci1, c1_p_mission_suppl=p1m, c2=[better, worse], c2_p=p2,
                      c2_holm=a2, c2_p_exact_suppl=p2e, c3_completion_ci=cc, c3_exceed_ci=ce, to_failure=tf, claim=why)
    md += ["*C2 and the up-to-failure medians account for unsuccessful missions: C1 alone conditions on joint completion and can be "
           "biased by which missions each controller completes.*", ""]
    return md, out


# ---------------------------------------------------------------- envelope (estimation objective)
def thr_boot(rows, n_boot=N_BOOT, seed=0):
    """envelope_final.thresholds, also returning the bootstrap draws (same resampling: clusters = r['fs'][0])."""
    w = np.array([r["wind"] * EF.UNIT for r in rows])
    y = np.array([float(r["d"]) for r in rows])
    th = EF.fit_logistic(w, y)
    keys = sorted({str(r["fs"][0]) for r in rows})
    ix = {k: i for i, k in enumerate(keys)}
    grp = np.array([ix[str(r["fs"][0])] for r in rows])
    members = [np.nonzero(grp == i)[0] for i in range(len(keys))]
    rg = np.random.default_rng(seed)
    bs = {0.90: [], 0.95: []}
    for _ in range(n_boot):
        idx = np.concatenate([members[i] for i in rg.choice(len(keys), len(keys))])
        t = EF.fit_logistic(w[idx], y[idx])
        for p in bs:
            bs[p].append(EF.threshold(t, p))
    lo_w, hi_w = float(w.min()), float(w.max())
    out = {}
    for p in (0.90, 0.95):
        est = EF.threshold(th, p)
        b = np.array(bs[p], float)
        ci = (float(np.nanpercentile(b, 2.5)), float(np.nanpercentile(b, 97.5))) if np.isfinite(b).sum() > 50 else (np.nan, np.nan)
        status = ("not estimable" if not np.isfinite(est) else f"below the tested range (< {lo_w:.2f} m/s)" if est < lo_w
                  else f"above the tested range (> {hi_w:.2f} m/s)" if est > hi_w else "inside")
        out[p] = dict(est=float(est), ci=ci, status=status, boot=b)
    return out, (lo_w, hi_w)


def _fmt(t, rng):
    if t is None:
        return "-"
    if t["status"] != "inside":
        return t["status"]
    lo, hi = t["ci"]
    fl = " (CI clipped to the tested range)" if lo < rng[0] or hi > rng[1] else ""
    return f"{t['est']:.2f} [{max(lo, rng[0]):.2f}, {min(hi, rng[1]):.2f}]{fl}"


def envelope(rows, sets, dev):
    md = ["### (D) Operating envelope: estimation objective (no pass/fail)", "",
          "Fitted logistic reliability vs horizontal RMS wind; seed-cluster bootstrap 95 % CIs (2000); no extrapolation: an estimate outside "
          "the configuration's tested range is reported only as below / above it, and CI bounds beyond it are clipped and flagged. "
          "Fitted thresholds are model estimates; the observed per-cell delivery rates below are direct observations.", "",
          "| Configuration | Missions | Tested range (m/s) | w90 pooled | w95 pooled | " + " | ".join(f"w90 {m:g} kg" for m in D.MASSES) + " |",
          "|---|---|---|---|---|" + "---|" * len(D.MASSES)]
    out, keep = {}, {}
    for k, R in rows.items():
        R = [r for r in R if r["set"] in sets and r["cond"] == "none"]
        if not R:
            continue
        thr, rng = thr_boot(R)
        per = {m: (thr_boot([r for r in R if r["mass"] == m], seed=int(m * 100)) if any(r["mass"] == m for r in R) else None) for m in D.MASSES}
        md.append(f"| {k} | {len(R)} | {rng[0]:.2f}-{rng[1]:.2f} | {_fmt(thr[0.90], rng)} | {_fmt(thr[0.95], rng)} | " +
                  " | ".join(_fmt(per[m][0][0.90], per[m][1]) if per[m] else "-" for m in D.MASSES) + " |")
        keep[k] = (thr, rng)
        strip = lambda t: {kk: vv for kk, vv in t.items() if kk != "boot"}  # noqa: E731
        out[k] = dict(pooled={str(p): strip(t) for p, t in thr.items()}, range=rng,
                      per_mass={str(m): ({str(p): strip(t) for p, t in v[0].items()} if v else None) for m, v in per.items()})
    # independent K estimate minus the development estimate (V4 and V4-G; development = M1 + specialised benchmark, envelope_final)
    md += ["", "#### Independent estimate minus development estimate (V4; development fit from `envelope_final.assemble`)", ""]
    devrows = EF.assemble()[0]["V4"]
    dthr, drng = thr_boot(devrows, n_boot=1000, seed=0)       # the development analysis's own resampling (reproduces 2.61 [2.29, 2.96])
    md += [f"Development (recomputed): w90 {_fmt(dthr[0.90], drng)}, w95 {_fmt(dthr[0.95], drng)}; tested range {drng[0]:.2f}-{drng[1]:.2f} m/s "
           f"(calm to x3; K tests x1-x3, so the two fits use different wind supports).", "",
           "| Configuration | Threshold | K estimate [95 % CI] | Development estimate [95 % CI] | K - development (m/s) [95 % CI, independent bootstraps] |",
           "|---|---|---|---|---|"]
    diffs = {}
    for k in ("V4", WHGOV):
        if k not in keep:
            continue
        thr, rng = keep[k]
        for p in (0.90, 0.95):
            a, b = thr[p], dthr[p]
            if a["status"] == "inside" and b["status"] == "inside":
                n = min(len(a["boot"]), len(b["boot"]))
                dd = a["boot"][:n] - b["boot"][:n]
                ci = (float(np.nanpercentile(dd, 2.5)), float(np.nanpercentile(dd, 97.5)))
                s = f"{a['est'] - b['est']:+.2f} [{ci[0]:+.2f}, {ci[1]:+.2f}]"
                diffs[f"{k} w{int(p * 100)}"] = dict(diff=a["est"] - b["est"], ci=ci)
            else:
                s = "not computed (an estimate lies outside its tested range)"
            md.append(f"| {k} | w{int(p * 100)} | {_fmt(a, rng)} | {_fmt(b, drng)} | {s} |")
    if dev:
        md.append("*(Dev dry run: the 'K' estimate here is fitted on part of the development data itself; it only shows that the code runs.)*")
    # observed delivery per cell (direct observation, Wilson 95 % CI)
    md += ["", "#### Observed delivery rate per cell (directly observed, not fitted; Wilson 95 % CI)", ""]
    obs = {}
    for k in [c for c in ("V4", WHGOV) + tuple(PRIMARY.values()) if c in rows]:
        R = [r for r in rows[k] if r["set"] in sets and r["cond"] == "none"]
        lv = sorted({r["wind"] for r in R})
        md += [f"**{k}**", "", "| Mass | " + " | ".join(f"x{w:g} ({w * EF.UNIT:.1f} m/s)" for w in lv) + " |", "|---|" + "---|" * len(lv)]
        for m in D.MASSES:
            cells = []
            for w in lv:
                Q = [r for r in R if r["mass"] == m and r["wind"] == w]
                if not Q:
                    cells.append("-")
                    continue
                kd = sum(r["d"] for r in Q)
                lo, hi = EF.wilson(kd, len(Q))
                cells.append(f"{kd}/{len(Q)} [{100 * lo:.0f}-{100 * hi:.0f} %]")
                obs[f"{k}|{m}|{w}"] = (kd, len(Q))
            md.append(f"| {m:g} kg | " + " | ".join(cells) + " |")
        md.append("")
    md += ["No claim is made that V4's advantage grows with wind; see the per-level tables.", ""]
    return md, dict(thresholds=out, k_minus_dev=diffs, development={str(p): {kk: vv for kk, vv in t.items() if kk != "boot"} for p, t in dthr.items()},
                    observed=obs)


def simple_set(rows, setname, title, comps):
    md = [f"### {title}", "", "| Configuration | Missions | Delivered | V4 - configuration pp [95 % seed-cluster CI] |", "|---|---|---|---|"]
    V = [r for r in rows["V4"] if r["set"] == setname]
    if not V:
        return md + ["", "*No flights of this set in this run.*", ""], {}
    out = {}
    for k in comps:
        R = [r for r in rows.get(k, []) if r["set"] == setname]
        if not R:
            continue
        if k == "V4":
            md.append(f"| V4 | {len(V)} | {sum(r['d'] for r in V)} | - |")
            continue
        P = pair(V, R)
        ci = boot(P, diff_pp)
        md.append(f"| {k} | {len(R)} | {sum(r['d'] for r in R)} | {diff_pp(P):+.1f} [{ci[0]:+.1f}, {ci[1]:+.1f}] |")
        out[k] = dict(n=len(R), d=sum(r["d"] for r in R), diff=diff_pp(P), ci=ci)
    return md + [""], out


# ---------------------------------------------------------------- K9: V4-G
def k9(rows):
    md, out = ["## K9: V4-G (V4 + gradual heading recovery, wh_gov 60 deg): separate candidate, never replaces canonical V4", ""], {}
    if WHGOV not in rows:
        return md + ["*No V4-G flights in this run.*", ""], out
    b, out["F2"] = claim_block(rows, {"HK-G0 (V4-G vs canonical V4)": "V4"}, "Family F2: HK-G0, own family, alpha 0.05", treat=WHGOV, holm_family=False)
    md += b
    # regressions vs canonical V4 (reported explicitly; K9.5)
    P = pair(prim(rows[WHGOV]), prim(rows["V4"]))
    cc = boot(P, lambda Q: diff_pp(Q, lambda r: r["c"]))
    ce = boot(P, lambda Q: diff_pp(Q, lambda r: r["over"]))
    J = [(a, b) for a, b in P if a["c"] and b["c"]]
    med = lambda Q: float(np.median([a["rmse"] - b["rmse"] for a, b in Q])) if Q else np.nan  # noqa: E731
    cr = boot(J, med)
    flags = []
    if cc[1] < 0:
        flags.append("completion significantly lower")
    if cc[0] <= -NI_MARGIN:
        flags.append(f"completion non-inferiority ({NI_MARGIN:g} pp) not shown")
    if ce[0] > 0:
        flags.append("exceedances significantly higher")
    if ce[1] >= NI_MARGIN:
        flags.append(f"exceedance non-inferiority ({NI_MARGIN:g} pp) not shown")
    if cr[0] > 0:
        flags.append("tracking RMSE significantly higher on jointly completed missions")
    md += ["#### Regression report, V4-G minus canonical V4 (K9.5; every row reported whatever HK-G0 shows)", "",
           "| Outcome | V4-G - V4 [95 % seed-cluster CI] |", "|---|---|",
           f"| Completion (pp) | {diff_pp(P, lambda r: r['c']):+.1f} [{cc[0]:+.1f}, {cc[1]:+.1f}] |",
           f"| Threshold exceedances (pp, all missions) | {diff_pp(P, lambda r: r['over']):+.1f} [{ce[0]:+.1f}, {ce[1]:+.1f}] |",
           f"| Tracking RMSE, jointly completed (cm, median paired) | {med(J):+.2f} [{cr[0]:+.2f}, {cr[1]:+.2f}] |",
           f"| Path end reached (pp) | {diff_pp(P, lambda r: bool(r.get('reach', False))):+.1f} |", "",
           f"**Regression flags:** {'; '.join(flags) if flags else 'none'}.", ""]
    gw, out["per_wind"] = descriptive(rows, "V4", "wind", "Per gust level (descriptive)", treat=WHGOV)
    gm, out["per_mass"] = descriptive(rows, "V4", "mass", "Per mass (descriptive)", treat=WHGOV)
    md += gw + gm
    strat_loss = [f"x{k}" for k, v in out["per_wind"].items() if v["ci"][1] < 0] + [f"{k} kg" for k, v in out["per_mass"].items() if v["ci"][1] < 0]
    if strat_loss:
        md += [f"**Strata where V4-G delivers significantly less than V4 (descriptive, unadjusted):** {', '.join(strat_loss)}.", ""]
    b, out["F3"] = claim_block(rows, G_PRIMARY, "Family F3: V4-G vs the two primary comparators (Holm over two)", treat=WHGOV)
    md += b
    others = {f"V4-G vs {k}": k for k in SP.eval_specs() if k != "V4" and k not in PRIMARY.values()}
    b, out["F4"] = claim_block(rows, others, "Family F4: V4-G vs the other eight configurations (Holm over eight; 800 matched missions)", treat=WHGOV)
    md += b
    g0 = out["F2"]["HK-G0 (V4-G vs canonical V4)"]
    ni_ok = cc[0] > -NI_MARGIN and ce[1] < NI_MARGIN
    rec = ("V4-G PASSES independent validation: recommend it as the improved V4 configuration for medium-payload transport"
           if g0["verdict"].startswith("supported") and ni_ok else
           "V4-G does NOT pass independent validation: retain canonical V4 and report the development-vs-independent discrepancy")
    out["regressions"] = dict(completion_ci=cc, exceed_ci=ce, rmse_ci=cr, flags=flags, strata_loss=strat_loss)
    out["recommendation"] = rec
    md += [f"**K9.5 recommendation rule:** {rec}. (Rule: HK-G0 supported AND both non-inferiority gates vs canonical V4 hold; "
           "tracking and stratum regressions are reported, not gating.)",
           "Heading-loss episodes and time beyond 60 deg are not in the frozen K logs; they remain development evidence "
           "(`heading_replication_results.md`).", ""]
    return md, out


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--dev-dry-run", action="store_true")
    o = a.parse_args()
    if o.dev_dry_run:
        rows = load_dev()
        tag = "_DEV_DRYRUN"
        head = ["# DEVELOPMENT DRY RUN of the Addendum K analysis: NOT a K result", "",
                "**This file only demonstrates that `Code/paper/addk_analysis.py` runs end to end.** It uses the specialised benchmark's "
                "development flights (seeds 350-354; 200 matched missions per configuration; gust levels x1.5-x3), not K seeds. In that "
                "design one wind realisation is shared across gust levels and mass pairs, so the clusters are the development flight seeds "
                "(30 clusters), not K's seeds (2 paths). There are no S-x1, S-dist or V4-G flights, and the secondary configurations have all "
                "200 missions (in K: 800 of 1600). No number here is evidence for K's hypotheses.", ""]
    else:
        g = json.loads(GATES.read_text()) if GATES.exists() else None
        if not g or not g.get("all_passed"):
            sys.exit(f"validity gates not passed or missing ({GATES}); K5 forbids reading results")
        rows = load_k()
        tag = ""
        head = ["# Addendum K results", "", f"Analysis `Code/paper/addk_analysis.py`; gates passed ({GATES.name}).", ""]
    res = {}
    md = head + ["## (A) and (B): delivery, primary family F1 (Holm over HK-A, HK-B; cluster-aware)", ""]
    b, res["F1"] = claim_block(rows, PRIMARY, "Primary set")
    md += b
    sec = {k: k for k in SP.eval_specs() if k != "V4" and k not in PRIMARY.values()}
    b, res["S1"] = claim_block(rows, sec, "Secondary family S1 (Holm over eight)")
    md += b + ["## Per gust level and per mass (descriptive; no trend claim)", ""]
    res["strata"] = {}
    for k in PRIMARY.values():
        b1, s1 = descriptive(rows, k, "wind", "Per gust level")
        b2, s2 = descriptive(rows, k, "mass", "Per mass")
        md += b1 + b2
        res["strata"][k] = dict(wind=s1, mass=s2)
    b, res["C"] = tracking(rows)
    md += b
    b, res["D"] = envelope(rows, ("primary", "S-x1"), o.dev_dry_run)
    md += b
    b, res["S-x1"] = simple_set(rows, "S-x1", "S-x1: gust level x1 (no advantage expected or claimed)", list(SP.eval_specs()))
    md += b
    b, res["S-dist"] = simple_set(rows, "S-dist", "S-dist: disturbances at x2", ["V4"] + list(PRIMARY.values()))
    md += b
    b, res["K9"] = k9(rows)
    md += b + ["<!-- Cups_Y1106 -->"]
    out = D.PLOTS / f"addendum_K_analysis{tag}.md"
    out.write_text("\n".join(md) + "\n", encoding="utf-8")
    out.with_suffix(".json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
# Cups_Y1106
