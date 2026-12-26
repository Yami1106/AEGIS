"""
Addendum J analysis (PREREGISTRATION.md, 75d167f, sections J4 / J5), implemented before any J flight.

    python Code/paper/addj_analysis.py test       # the registered analysis on addj/ (refuses if any J file is missing)
    python Code/paper/addj_analysis.py dry        # DEV DRY RUN on existing development flights (stand-ins; NOT a J result)

Hypotheses (J5, as amended by J-A1; every hypothesis and family is enumerated in addendum_J_amendment1.md):
  Primary inference is cluster-aware (J-A1 item I12): cluster = flight seed (20 in the core, 10 in the mass split); every shared wind
  realisation lies inside one seed (design check). Test = exact sign-flip randomisation test of the per-seed paired sums (the
  clustered-McNemar statistic of Durkalski et al. 2003; all 2^K sign patterns enumerated); CI = t interval on the per-seed mean
  paired differences (equal cluster sizes, df = K - 1). The ordinary exact McNemar p and the seed-bootstrap percentile CI are
  reported as SUPPLEMENTARY only.
  F-J1   HJ1  V4 > NMPC tracking (A) and HJ1b V4 > NMPC tracking (B) on the 800 core missions; one-sided; Holm over two.
         Supported = Holm p < 0.05 AND CI lower bound > 0; meaningful = supported AND point difference >= 5 pp; a superiority claim
         over NMPC tracking needs both (I11).
  F-J1c  HJ1c V4 > INDI (A), L1 (A), Neural-Fly (A), PID + I (A); one-sided; Holm over four; holds = Holm p < 0.05 AND CI lower > 0.
  F-J3   HJ3 B vs A for NMPC, INDI, L1, Neural-Fly, PID + I; two-sided; Holm over five; significant = Holm p < 0.05 AND CI excludes 0.
  F-J4   HJ4 residual ridge MAE < physics MAE at 50 and 100 ms; d = |ridge error| - |physics error| per test flight, negative favours
         the ridge; one-sided H1: mean d < 0; exact sign flip over the 10 test seeds; Holm over two; holds = Holm p < 0.05 AND the
         t CI upper bound < 0 (I9).
Reported only: per-mass results, the disturbance and sensor subsets, secondary metrics (completion, threshold exceedances, rotor
saturation, energy, duration, grasp-transition peaks), tracking RMSE over completed missions and failure-inclusive, AdaptiveQuadBench
(from aqb_eval's summary_s2026.json when it exists).
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import harness as H  # noqa: E402
import score as S  # noqa: E402

PLOTS = H.ROOT / "Plots" / "benchmark"
ALPHA = 0.05
NAMES = {"V4": "V4 (canonical)", "NMPC_A": "NMPC tracking (A)", "NMPC_B": "NMPC tracking (B)", "INDI_A": "INDI (A)", "INDI_B": "INDI (B)",
         "L1_A": "L1 (A)", "L1_B": "L1 (B)", "NF_A": "Neural-Fly (A)", "NF_B": "Neural-Fly (B)", "PIDI_A": "PID + I (A)", "PIDI_B": "PID + I (B)"}
OTHERS_A = ("INDI_A", "L1_A", "NF_A", "PIDI_A")
FIVE = ("NMPC", "INDI", "L1", "NF", "PIDI")


# ------------------------------------------------------------------ one flight
def score_file(f):
    with np.load(f, allow_pickle=False) as z:
        L = z["log"].astype(float)
        ft, bu = float(z["floor_t"]), bool(z["blew_up"])
        E_ = float(z["energy"]) if "energy" in z.files else np.nan
    r = dict(energy=E_)
    if not len(L):
        return dict(r, d=False, c=False, over=False, rmse=np.nan, rmse_to_fail=np.nan, sat=np.nan, reach=False, dur=np.nan,
                    grasp_err_peak=np.nan, grasp_acc_peak=np.nan)
    fail = S.fail_time(L, ft, bu, dist=1.0)
    d = bool(S.delivered(L, ft, bu, dist=1.0))
    t = L[:, 0]
    e = np.linalg.norm(L[:, 1:4] - L[:, 4:7], axis=1)
    sel = t >= 2.0
    if fail is not None:
        sel_f = sel & (t < fail)
    else:
        sel_f = sel
    de = np.linalg.norm(L[:, 1:4] - L[-1, 4:7], axis=1)
    out_ = np.nonzero(de > 0.15)[0]
    dur = float(L[out_[-1] + 1, 0]) if len(out_) and out_[-1] + 1 < len(L) else (np.nan if len(out_) else float(L[0, 0]))
    gw = (t >= S.T_GRAB) & (t <= S.T_GRAB + 1.0)
    return dict(r, d=d, c=fail is None, over=bool(fail is None and not d),
                rmse=float(np.sqrt(np.mean(e[sel] ** 2))) * 100 if fail is None else np.nan,
                rmse_to_fail=float(np.sqrt(np.mean(e[sel_f] ** 2))) * 100 if sel_f.any() else np.nan,
                sat=S.rotor_sat(L), reach=bool(fail is None and np.isfinite(dur)), dur=dur,
                grasp_err_peak=float(np.max(e[gw])) * 100 if gw.any() else np.nan,
                grasp_acc_peak=float(np.nanmax(L[gw, 9])) / 9.81 if gw.any() and np.isfinite(L[gw, 9]).any() else np.nan)


# ------------------------------------------------------------------ statistics
def mcnemar(A, B, alternative):
    """B vs A on paired rows: (B-only wins, A-only wins, exact p)."""
    from scipy.stats import binomtest
    w = sum(b["d"] and not a["d"] for a, b in zip(A, B))
    lo = sum(a["d"] and not b["d"] for a, b in zip(A, B))
    return w, lo, (binomtest(w, w + lo, 0.5, alternative=alternative).pvalue if w + lo else 1.0)


def cluster_ci(A, B, n=10000, seed=0):
    """Delivery difference B - A (pp) with a seed-cluster bootstrap (all missions of a flight seed resampled together)."""
    seeds = sorted({a["seed"] for a in A})
    ix = {s: i for i, s in enumerate(seeds)}
    num, den = np.zeros(len(seeds)), np.zeros(len(seeds))
    for a, b in zip(A, B):
        assert a["seed"] == b["seed"] and a["key"] == b["key"], "rows not paired"
        num[ix[a["seed"]]] += int(b["d"]) - int(a["d"])
        den[ix[a["seed"]]] += 1
    r = np.random.default_rng(seed)
    bs = np.array([num[p].sum() / den[p].sum() for p in (r.integers(0, len(seeds), len(seeds)) for _ in range(n))]) * 100
    return float(100 * num.sum() / den.sum()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def holm(ps):
    idx, m, out, run = np.argsort(ps), len(ps), [0.0] * len(ps), 0.0
    for i, j in enumerate(idx):
        run = max(run, min(1.0, (m - i) * ps[j]))
        out[j] = run
    return out


def _seed_sums(A, B, f):
    """Per-seed (B - A) paired sums of f and the cluster sizes; rows must be paired one to one."""
    seeds = sorted({a["seed"] for a in A})
    ix = {s_: i for i, s_ in enumerate(seeds)}
    num, den = np.zeros(len(seeds)), np.zeros(len(seeds))
    for a, b in zip(A, B):
        assert a["seed"] == b["seed"] and a["key"] == b["key"], "rows not paired"
        num[ix[a["seed"]]] += float(f(b)) - float(f(a))
        den[ix[a["seed"]]] += 1
    return num, den


def signflip_p(d, alternative):
    """Exact sign-flip randomisation p of S = sum_k d_k over all 2^K sign patterns (K <= 22). The Durkalski statistic
    S / sqrt(sum d_k^2) has the same ordering because sum d_k^2 is invariant to sign flips."""
    d = np.asarray(d, float)
    K = len(d)
    assert K <= 22
    signs = 1 - 2 * ((np.arange(2 ** K)[:, None] >> np.arange(K)) & 1)
    S = signs @ d
    s0 = d.sum()
    eps = 1e-9 * max(1.0, np.abs(d).sum())
    if alternative == "greater":
        return float(np.mean(S >= s0 - eps))
    if alternative == "less":
        return float(np.mean(S <= s0 + eps))
    return float(np.mean(np.abs(S) >= abs(s0) - eps))


def t_ci(x, scale=1.0):
    """95 % t interval of the mean of per-cluster values x (equal cluster sizes)."""
    from scipy.stats import t as tdist
    x = np.asarray(x, float) * scale
    m, se = float(x.mean()), float(x.std(ddof=1) / np.sqrt(len(x)))
    q = float(tdist.ppf(0.975, len(x) - 1))
    return m, m - q * se, m + q * se


def cluster_test(A, B, alternative, f=lambda r: r["d"]):
    """B vs A, delivery (or f): exact sign-flip p over seeds and the t CI (pp) of the per-seed mean difference."""
    num, den = _seed_sums(A, B, f)
    assert np.all(den == den[0]), "unequal cluster sizes: the t interval assumes equal sizes"
    p = signflip_p(num, alternative)
    m, lo, hi = t_ci(num / den, 100.0)
    return p, (m, lo, hi)


def summary(R):
    fin = lambda v: [x for x in v if np.isfinite(x)]  # noqa: E731
    med = lambda v: float(np.median(fin(v))) if fin(v) else np.nan  # noqa: E731
    incl = [r["rmse"] if r["c"] else np.inf for r in R]                     # failure-inclusive: a failed mission ranks worst
    return dict(n=len(R), d=sum(r["d"] for r in R), c=sum(r["c"] for r in R), over=sum(r["over"] for r in R),
                rmse_completed=med([r["rmse"] for r in R]), rmse_fail_inclusive=float(np.median(incl)) if incl else np.nan,
                rmse_to_failure=med([r["rmse_to_fail"] for r in R]), sat=float(np.nanmean([r["sat"] for r in R])) * 100,
                energy=med([r["energy"] for r in R if r["c"]]), dur=med([r["dur"] for r in R if r["c"]]), reach=sum(r["reach"] for r in R),
                grasp_err_peak=med([r["grasp_err_peak"] for r in R]), grasp_acc_peak=med([r["grasp_acc_peak"] for r in R]))


def paired_rmse(A, B):
    both = [(a["rmse"], b["rmse"]) for a, b in zip(A, B) if a["c"] and b["c"]]
    return (len(both), float(np.median([b - a for a, b in both]))) if both else (0, np.nan)


# ------------------------------------------------------------------ hypotheses
def hj1(rows):
    out = {}
    for h, comp in (("HJ1", "NMPC_A"), ("HJ1b", "NMPC_B")):
        w, lo, pe = mcnemar(rows[comp], rows["V4"], "greater")
        p, (d, l_, u) = cluster_test(rows[comp], rows["V4"], "greater")
        _, bl, bu = cluster_ci(rows[comp], rows["V4"])
        out[h] = dict(comparator=comp, v4_wins=w, comp_wins=lo, p=p, p_exact_mcnemar_suppl=pe, diff_pp=d, ci95=(l_, u), ci95_boot_suppl=(bl, bu))
    hp = holm([out["HJ1"]["p"], out["HJ1b"]["p"]])
    for h, q in zip(("HJ1", "HJ1b"), hp):
        o = out[h]
        sup = bool(q < ALPHA and o["ci95"][0] > 0)
        o.update(holm_p=q, supported=sup, meaningful=bool(sup and o["diff_pp"] >= 5.0), superiority_claim=bool(sup and o["diff_pp"] >= 5.0),
                 contradicted=bool(o["ci95"][1] < 0))
    return out


def hj1c(rows):
    res = {}
    for c in OTHERS_A:
        w, lo, pe = mcnemar(rows[c], rows["V4"], "greater")
        p, (d, l_, u) = cluster_test(rows[c], rows["V4"], "greater")
        res[c] = dict(v4_wins=w, comp_wins=lo, p=p, p_exact_mcnemar_suppl=pe, diff_pp=d, ci95=(l_, u))
    for (c, r), q in zip(res.items(), holm([res[c]["p"] for c in OTHERS_A])):
        r.update(holm_p=q, holds=bool(q < ALPHA and r["ci95"][0] > 0))
    return res


def hj3(rows):
    res = {}
    for b in FIVE:
        w, lo, pe = mcnemar(rows[f"{b}_A"], rows[f"{b}_B"], "two-sided")
        p, (d, l_, u) = cluster_test(rows[f"{b}_A"], rows[f"{b}_B"], "two-sided")
        res[b] = dict(B_wins=w, A_wins=lo, p=p, p_exact_mcnemar_suppl=pe, diff_B_minus_A_pp=d, ci95=(l_, u))
    for (b, r), q in zip(res.items(), holm([res[b]["p"] for b in FIVE])):
        d = r["diff_B_minus_A_pp"]
        r.update(holm_p=q, significant=bool(q < ALPHA and (r["ci95"][0] > 0 or r["ci95"][1] < 0)),
                 direction="B better" if d > 0 else ("A better" if d < 0 else "equal"))
    return res


def hj4(train_sets, test_sets, n=10000):
    """Residual ridge (trained pooled over the four priors) vs physics under the same training; MAE in g; paired seed-cluster
    bootstrap CI reported as supplementary. J-A1 I9: d = |ridge error| - |physics error| (negative favours the ridge); one-sided exact
    sign-flip p over the per-seed means (H1: mean d < 0); t CI on the per-seed means; holds = Holm p < 0.05 AND CI upper bound < 0.
    Holm over 50 / 100 ms. The uncentred bootstrap share is no longer used as a p-value."""
    import grasp_ml as GM
    import grasp_ml_eval as GE
    pooled = {}
    for pr, D in train_sets.items():
        for k, v in D.items():
            pooled[(f"{pr}:{k[0]}",) + k[1:]] = v
    test = {}
    for pr, D in test_sets.items():
        for k, v in D.items():
            test[(f"{pr}:{k[0]}",) + k[1:]] = v
    res = {}
    for h in (0.05, 0.10):
        predict, q = GE._residual_ridge(pooled, h)
        k, y, p, ph = predict(test)
        sd = np.array([kk[3] for kk in k])
        d = np.abs(p - y) - np.abs(ph - y)
        us = np.unique(sd)
        idx = {u: np.nonzero(sd == u)[0] for u in us}
        r = np.random.default_rng(0)
        bs = np.array([np.mean(np.concatenate([d[idx[u]] for u in r.choice(us, len(us))])) for _ in range(n)])
        cm = np.array([d[idx[u]].mean() for u in us])                  # per-seed mean of (ridge - physics) absolute error
        m_, lo_, hi_ = t_ci(cm, 1000.0)
        res[f"{int(h * 1000)}ms"] = dict(n=len(y), seeds=len(us), mae_ridge_g=1000 * float(np.mean(np.abs(p - y))), mae_physics_g=1000 * float(np.mean(np.abs(ph - y))),
                                         diff_g=1000 * float(d.mean()), seed_mean_diff_g=m_, ci95_g=(lo_, hi_),
                                         ci95_boot_suppl_g=(1000 * float(np.quantile(bs, 0.025)), 1000 * float(np.quantile(bs, 0.975))),
                                         p_one_sided=signflip_p(cm, "less"), interval90_halfwidth_g=1000 * q)
        GM  # noqa: B018
    hp = holm([res["50ms"]["p_one_sided"], res["100ms"]["p_one_sided"]])
    for kk, qv in zip(("50ms", "100ms"), hp):
        res[kk].update(holm_p=qv, holds=bool(qv < ALPHA and res[kk]["ci95_g"][1] < 0))
    return res


# ------------------------------------------------------------------ data sources
def j_rows(strict=True):
    import addj_design as D
    core, sub = {}, {}
    missing = []
    for name in D.configs():
        R = []
        for ms in D.core_missions():
            f = H.OUT / "addj/core" / f"{H.stem(D.configs()[name][0], ms['traj'], ms['load'], ms['seed'], ms['wind'], '_' + name + ms['tag'])}.npz"
            if not f.exists():
                missing.append(str(f))
                continue
            pth, m, ok, wk, sd = ms["key"]
            R.append(dict(score_file(f), key=ms["key"], seed=sd, mass=m, path=pth, offset=ok, wind=wk))
        core[name] = R
    for name in D.SUB_CFGS:
        for ms in D.subset_missions():
            f = H.OUT / "addj/subsets" / f"{H.stem(D.configs()[name][0], ms['traj'], ms['load'], ms['seed'], ms['wind'], '_' + name + ms['tag'])}.npz"
            if not f.exists():
                missing.append(str(f))
                continue
            cn, pth, m, sd = ms["key"]
            sub.setdefault(cn, {}).setdefault(name, []).append(dict(score_file(f), key=ms["key"], seed=sd, mass=m, path=pth))
    if strict and missing:
        raise SystemExit(f"{len(missing)} J files missing (J8-style validity gate: every file must exist), e.g. {missing[0]}")
    import grasp_ml as GM
    import grasp_ml_eval as GE
    train = {pr: GE.data(pr, "train") for pr in GE.PRIOR_SETS}
    test = {pr: GM.load("final", f"addj/grasp_final_{pr}") for pr in D.GRASP_PRIORS}
    return core, sub, train, test, "J test (seeds 1600-1619, 4000-4009)"


DRY_MAP = {"V4": "ours_v4_adapt0.25", "NMPC_A": "nmpc_nmpc_conv0.25", "NMPC_B": "nmpc_nmpctrack_own", "INDI_A": "indi_indi_conv0.5",
           "INDI_B": "indi_indi_adapt0.8", "L1_A": "l1_l1_conv0.25", "L1_B": "l1_l1_adapt0.25", "NF_A": "nf_nf_conv0.5", "NF_B": "nf_nf_adapt0.5",
           "PIDI_A": "pidi_pidi_conv0.25", "PIDI_B": "pidi_pidi_adapt0.5"}


def dry_rows():
    """DEV DRY RUN stand-ins (development seeds, NOT J's configurations):
    core    damp_factorial/dev (seeds 310-319, line / zigzag, 0.1-0.5 kg, gusts x1 / x2; 200 missions); V4 = V4_PERT with inertia-scaled
            damping 0.25 (no prior03_w), NMPC (A) = frozen setting conv 0.25, NMPC (B) = tracking setting, own zeta;
    subsets envelope/m2 (seeds 330-334; offset / force / torque / combined; V4 canonical, L1 and INDI without the prior);
    HJ4     trained on the four priors' train30 sets, tested on their development test sets (seeds 3000-3009) instead of 4000-4009."""
    core = {}
    for name, pre in DRY_MAP.items():
        R = []
        for w in (1.0, 2.0):
            for tr in ("line", "zigzag"):
                for l in (0.1, 0.2, 0.3, 0.4, 0.5):
                    for sd in range(310, 320):
                        f = H.OUT / "damp_factorial/dev" / f"{pre}_w{w:g}_{tr}_{l:g}kg_seed{sd}.npz"
                        R.append(dict(score_file(f), key=(w, tr, l, sd), seed=sd, mass=l, path=tr, offset="centred", wind=f"g{w:g}"))
        core[name] = R
    sub = {}
    for cn in ("offset", "force", "torque", "combined"):
        for name, tag in (("V4", "ours_V4"), ("L1_A", "l1_L1"), ("INDI_A", "indi_INDI")):
            R = []
            for tr in ("line", "zigzag"):
                for l in (0.2, 0.3, 0.4):
                    for sd in range(330, 335):
                        f = H.OUT / "envelope/m2" / f"{tag}_{cn}_w2_{tr}_{l:g}kg_seed{sd}.npz"
                        R.append(dict(score_file(f), key=(cn, tr, l, sd), seed=sd, mass=l, path=tr))
            sub.setdefault(cn, {})[name] = R
    import grasp_ml_eval as GE
    train = {pr: GE.data(pr, "train") for pr in GE.PRIOR_SETS}
    test = {pr: GE.data(pr, "test") for pr in GE.PRIOR_SETS}
    return core, sub, train, test, "DEV DRY RUN (development stand-ins; not Addendum J)"


# ------------------------------------------------------------------ report
def analyse(core, sub, train, test, label):
    res = dict(label=label, summary={k: summary(v) for k, v in core.items()}, HJ1=hj1(core), HJ1c=hj1c(core), HJ3=hj3(core), HJ4=hj4(train, test))
    masses = sorted({r["mass"] for r in core["V4"]})
    res["per_mass"] = {f"{m:g}": {k: sum(r["d"] for r in v if r["mass"] == m) for k, v in core.items()} | {"n": sum(1 for r in core["V4"] if r["mass"] == m)}
                       for m in masses}
    res["paired_rmse_vs_v4"] = {k: paired_rmse(core["V4"], v) for k, v in core.items() if k != "V4"}
    res["subsets"] = {cn: {k: summary(v) for k, v in d.items()} for cn, d in sub.items()}
    aqb = H.ROOT.parent / "Capstone_local_files" / "adaptivequadbench" / "results" / "summary_s2026.json"
    res["aqb_2026"] = json.loads(aqb.read_text()) if aqb.exists() and label.startswith("J") else "not run (reported from aqb_eval.py report --seed 2026)"
    return res


def write(res, stem):
    L = res["label"]
    if L.startswith("DEV"):
        global NAMES
        NAMES = {k: f"{v} [dev stand-in]" for k, v in NAMES.items()}
    md = [f"# Addendum J analysis: {L}", ""]
    if L.startswith("DEV"):
        md += ["**DEV DRY RUN. Development stand-ins, not Addendum J's configurations or seeds. These numbers are not results of J; they only "
               "show that the registered analysis runs end to end.** See `addj_analysis.dry_rows` for the stand-ins.", ""]
    md += ["## Primary: HJ1 / HJ1b (Holm over two)", "", "| | Comparator | V4 wins / comparator wins | one-sided sign-flip p (seed clusters) | Holm p | V4 - comparator pp [95 % seed-cluster t CI] | Supported | Meaningful (>= 5 pp) | Suppl.: exact McNemar p |",
           "|---|---|---|---|---|---|---|---|---|"]
    for h in ("HJ1", "HJ1b"):
        o = res["HJ1"][h]
        md.append(f"| {h} | {NAMES[o['comparator']]} | +{o['v4_wins']} / -{o['comp_wins']} | {o['p']:.3g} | {o['holm_p']:.3g} | {o['diff_pp']:+.1f} "
                  f"[{o['ci95'][0]:+.1f}, {o['ci95'][1]:+.1f}] | {'yes' if o['supported'] else 'no'} | {'yes' if o['meaningful'] else 'no'} | {o['p_exact_mcnemar_suppl']:.3g} |")
    md += ["", "## HJ1c: V4 vs each other baseline (A), Holm over four", "", "| Baseline | V4 wins / baseline wins | p | Holm p | pp [95 % CI] | Holds |", "|---|---|---|---|---|---|"]
    for c, o in res["HJ1c"].items():
        md.append(f"| {NAMES[c]} | +{o['v4_wins']} / -{o['comp_wins']} | {o['p']:.3g} | {o['holm_p']:.3g} | {o['diff_pp']:+.1f} [{o['ci95'][0]:+.1f}, {o['ci95'][1]:+.1f}] | {'yes' if o['holds'] else 'no'} |")
    md += ["", "## HJ3: shared component (B) vs complete system (A), two-sided, Holm over five", "", "| Baseline | B wins / A wins | p | Holm p | B - A pp [95 % CI] | Significant |", "|---|---|---|---|---|---|"]
    for b, o in res["HJ3"].items():
        md.append(f"| {b} | +{o['B_wins']} / -{o['A_wins']} | {o['p']:.3g} | {o['holm_p']:.3g} | {o['diff_B_minus_A_pp']:+.1f} [{o['ci95'][0]:+.1f}, {o['ci95'][1]:+.1f}] | {'yes' if o['significant'] else 'no'} |")
    md += ["", "## HJ4: residual ridge vs physics mass estimate, Holm over two", "", "| Horizon | Missions (seeds) | Ridge MAE (g) | Physics MAE (g) | Ridge - physics (g) [95 % seed-cluster CI] | one-sided p | Holm p | Holds |", "|---|---|---|---|---|---|---|---|"]
    for h, o in res["HJ4"].items():
        md.append(f"| {h} | {o['n']} ({o['seeds']}) | {o['mae_ridge_g']:.1f} | {o['mae_physics_g']:.1f} | {o['diff_g']:+.1f} [{o['ci95_g'][0]:+.1f}, {o['ci95_g'][1]:+.1f}] | {o['p_one_sided']:.4f} | {o['holm_p']:.4f} | {'yes' if o['holds'] else 'no'} |")
    md += ["", "## Reported only: secondary metrics per configuration", "",
           "RMSE (cm): over each configuration's own completed missions (selection-biased), failure-inclusive median (a failed mission "
           "ranks worst), and up to failure over all missions.", "",
           "| Configuration | Delivered | Completed | Threshold exceeded | Path end | RMSE completed | RMSE failure-incl. | RMSE to failure | Rotor sat. (%) | Energy | Duration (s) | Grasp peak error (cm) | Grasp peak acc. (g) |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, s in res["summary"].items():
        fi = "failed" if not np.isfinite(s["rmse_fail_inclusive"]) else f"{s['rmse_fail_inclusive']:.1f}"
        md.append(f"| {NAMES[k]} | {s['d']} of {s['n']} | {s['c']} | {s['over']} | {s['reach']} | {s['rmse_completed']:.1f} | {fi} | {s['rmse_to_failure']:.1f} | "
                  f"{s['sat']:.2f} | {s['energy']:.0f} | {s['dur']:.2f} | {s['grasp_err_peak']:.1f} | {s['grasp_acc_peak']:.2f} |")
    md += ["", "Paired RMSE on missions both completed (median of comparator - V4, cm): " +
           "; ".join(f"{NAMES[k]} {v[1]:+.1f} (n {v[0]})" for k, v in res["paired_rmse_vs_v4"].items()), "",
           "## Reported only: delivered per parcel mass", "", "| Mass (kg) | n | " + " | ".join(NAMES[k] for k in res["summary"]) + " |", "|---|---|" + "---|" * len(res["summary"])]
    for m, d in res["per_mass"].items():
        md.append(f"| {m} | {d['n']} | " + " | ".join(str(d[k]) for k in res["summary"]) + " |")
    md += ["", "## Reported only: disturbance and sensor subsets (delivered of n)", "", "| Condition | " + " | ".join(NAMES[k] for k in ("V4", "L1_A", "INDI_A")) + " |", "|---|---|---|---|"]
    for cn, d in res["subsets"].items():
        md.append(f"| {cn} | " + " | ".join(f"{d[k]['d']} of {d[k]['n']}" for k in ("V4", "L1_A", "INDI_A")) + " |")
    md += ["", f"AdaptiveQuadBench seed 2026: {res['aqb_2026'] if isinstance(res['aqb_2026'], str) else 'see summary_s2026.json'}", "", "<!-- Cups_Y1106 -->"]
    (PLOTS / f"{stem}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (PLOTS / f"{stem}.json").write_text(json.dumps(res, indent=1, default=float))
    print("\n".join(md[:40]))


def main():
    what = sys.argv[1] if len(sys.argv) > 1 else "dry"
    if what == "test":
        write(analyse(*j_rows()), "addendum_J_results")
    else:
        write(analyse(*dry_rows()), "addendum_J_analysis_dev_dry_run")


if __name__ == "__main__":
    main()
# Cups_Y1106
