"""
Scoring for the paper validation study: failure rules applied to the harness logs, and the pre-registered statistics.

  fail_time      first time a flight fails under a rule (tilt limit, distance limit, floor on/off); None = finished
  delivered      finished and the parcel never sustained a gripper acceleration above a threshold for a minimum time
  tracking       RMS distance from the path, 2 s to the end of the flight (cm)
  rotor_sat      share of the flight after the pick-up with the busiest rotor at >= 99 % of its limit
  statistics     Wilson interval, exact McNemar (one- and two-sided), Wilcoxon signed-rank, Holm correction, seed-cluster bootstrap

    python Code/paper/score.py main_v0       # writes Plots/paper/main_v0.md (rule sensitivity, delivery, thrust limit, check vs earlier results)
"""

import json
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.stats import binomtest, wilcoxon

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as H  # noqa: E402

PLOTS = H.PLOTS / "paper"
PRIMARY = dict(tilt=100.0, dist=5.0, floor=True)
T_GRAB = H.T_GRAB


@lru_cache(maxsize=None)
def load(exp, method, traj, load_, seed, wind, tag=""):
    z = np.load(H.OUT / exp / f"{H.stem(method, traj, load_, seed, wind, tag)}.npz", allow_pickle=False)
    return z["log"].astype(float), float(z["floor_t"]), bool(z["blew_up"])


def fail_time(L, floor_t, blew_up, tilt=100.0, dist=5.0, floor=True):
    if len(L) == 0:
        return 0.0
    d = np.linalg.norm(L[:, 1:4] - L[:, 4:7], axis=1)
    bad = (L[:, 7] > tilt) | (d > dist)
    ts = [L[np.argmax(bad), 0]] if bad.any() else []
    if floor and np.isfinite(floor_t):
        ts.append(floor_t)
    if blew_up:
        ts.append(L[-1, 0])
    return min(ts) if ts else None                      # floor=False: a flight that only touched the floor counts as finished (the old rule)


def delivered(L, floor_t, blew_up, slip_g=0.5, sustain_ms=50.0, **rule):
    if fail_time(L, floor_t, blew_up, **rule) is not None:
        return False
    g = L[:, 9]
    over = np.nan_to_num(g, nan=0.0) > slip_g * 9.81
    need = max(int(round(sustain_ms / 10.0)), 1)
    run = 0
    for o in over:
        run = run + 1 if o else 0
        if run >= need:
            return False
    return True


def tracking(L, end=None):
    e = np.linalg.norm(L[:, 1:4] - L[:, 4:7], axis=1) * 100
    sel = (L[:, 0] >= 2.0) & ((L[:, 0] <= end) if end is not None else True)
    return float(np.sqrt(np.mean(e[sel] ** 2))) if sel.any() else np.nan


def rotor_sat(L, end=None):
    sel = (L[:, 0] > T_GRAB) & ((L[:, 0] <= end) if end is not None else True)
    return float(np.mean(L[sel, 8] >= 0.99)) if sel.any() else np.nan


# ------------------------------------------------------------------ statistics
def wilson(k, n, z=1.96):
    if n == 0:
        return np.nan, np.nan
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


def mcnemar(a_only, b_only, alternative="greater"):
    """Exact McNemar: a_only = flights only A finished, b_only = only B. 'greater': A better."""
    n = a_only + b_only
    return 1.0 if n == 0 else binomtest(a_only, n, 0.5, alternative=alternative).pvalue


def holm(pvals):
    """Holm-adjusted p-values, same order as given."""
    p = np.asarray(pvals, float)
    order = np.argsort(p)
    adj, run = np.empty_like(p), 0.0
    for i, k in enumerate(order):
        run = max(run, (len(p) - i) * p[k])
        adj[k] = min(run, 1.0)
    return adj


def cluster_bootstrap(seeds, values_fn, n=4000, rng=0):
    """95 % interval of a statistic by resampling seeds with replacement (all flights of a seed kept together)."""
    r = np.random.default_rng(rng)
    u = np.array(sorted(set(seeds)))
    out = []
    for _ in range(n):
        out.append(values_fn(r.choice(u, len(u), replace=True)))
    return np.nanpercentile(out, [2.5, 97.5])


# ------------------------------------------------------------------ tables for one experiment
def outcomes(exp, methods, keys, rule=PRIMARY, tag=""):
    """{method: {key: (finished, tracking_cm, rotor_sat, delivered)}} for keys (traj, load, seed, wind)."""
    out = {}
    for m in methods:
        out[m] = {}
        for k in keys:
            L, ft, bu = load(exp, m, *k, tag)
            t_fail = fail_time(L, ft, bu, **rule)
            out[m][k] = (t_fail is None, tracking(L) if t_fail is None else np.nan, rotor_sat(L, t_fail), delivered(L, ft, bu, **rule))
    return out


def compare(O, ours, others, keys, seeds_of=lambda k: k[2]):
    """Pre-registered comparison on keys: finish rate + CI, McNemar (one-sided, Holm), paired tracking + Wilcoxon (one-sided, Holm)."""
    rows, p_fin, p_trk = [], [], []
    common = [k for k in keys if all(O[m][k][0] for m in [ours] + list(others))]
    for m in [ours] + list(others):
        f = np.array([O[m][k][0] for k in keys])
        lo, hi = wilson(f.sum(), len(f))
        r = dict(method=m, fin=int(f.sum()), n=len(f), lo=lo, hi=hi,
                 trk_med=float(np.median([O[m][k][1] for k in common])) if common else np.nan,
                 deliv=int(sum(O[m][k][3] for k in keys)), sat=float(np.nanmean([O[m][k][2] for k in keys])))
        if m != ours:
            a = sum(O[ours][k][0] and not O[m][k][0] for k in keys)
            b = sum(O[m][k][0] and not O[ours][k][0] for k in keys)
            r.update(a=a, b=b, p_fin=mcnemar(a, b))
            to, tm = np.array([O[ours][k][1] for k in common]), np.array([O[m][k][1] for k in common])
            r["p_trk"] = wilcoxon(to, tm, alternative="less").pvalue if len(common) >= 5 else np.nan
            r["d_med"] = float(np.median(tm - to)) if common else np.nan
            seeds = [seeds_of(k) for k in keys]

            def diff(sample, m=m):
                ks = [k for s in sample for k in keys if seeds_of(k) == s]
                return 100 * (np.mean([O[ours][k][0] for k in ks]) - np.mean([O[m][k][0] for k in ks]))
            r["d_ci"] = cluster_bootstrap(seeds, diff, n=1000)
            p_fin.append(r["p_fin"])
            p_trk.append(r["p_trk"])
        rows.append(r)
    for r, pf, pt in zip(rows[1:], holm(p_fin), holm(np.nan_to_num(p_trk, nan=1.0))):
        r["p_fin_holm"], r["p_trk_holm"] = pf, pt
    return rows, len(common)


def fmt_table(rows, n_common, label):
    out = [f"| {label} | Finished [95 % CI] | Ours only / other only | McNemar p (Holm) | Finish-rate gap, ours minus other [95 % CI, seed bootstrap] | "
           f"Tracking median, paired ({n_common}) | Median paired gap, Wilcoxon p (Holm) | Delivered (slip rule) | Time at thrust limit |",
           "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        base = f"| {r['method']} | {r['fin']} of {r['n']} ({100 * r['fin'] / r['n']:.0f} %) [{100 * r['lo']:.0f}-{100 * r['hi']:.0f}] |"
        if "a" in r:
            base += (f" {r['a']} / {r['b']} | {r['p_fin_holm']:.2g} | {100 * (rows[0]['fin'] - r['fin']) / r['n']:+.0f} [{r['d_ci'][0]:+.0f}, {r['d_ci'][1]:+.0f}] |"
                     f" {r['trk_med']:.1f} cm | {r['d_med']:+.1f} cm, {r['p_trk_holm']:.2g} |")
        else:
            base += f" - | - | - | {r['trk_med']:.1f} cm | - |"
        base += f" {r['deliv']} ({100 * r['deliv'] / r['n']:.0f} %) | {100 * r['sat']:.1f} % |"
        out.append(base)
    return out


def rule_sensitivity(exp, methods, keys, tag=""):
    rules = [("primary: tilt 100, 5 m, floor", PRIMARY), ("no floor rule (old)", dict(tilt=100, dist=5, floor=False)),
             ("tilt 80", dict(tilt=80, dist=5, floor=True)), ("tilt 60", dict(tilt=60, dist=5, floor=True)),
             ("2 m from path", dict(tilt=100, dist=2, floor=True)), ("1 m from path", dict(tilt=100, dist=1, floor=True)),
             ("strict: tilt 60, 1 m, floor", dict(tilt=60, dist=1, floor=True))]
    out = ["| Rule | " + " | ".join(methods) + " | Ours ranked |", "|---|" + "---|" * len(methods) + "---|"]
    for name, rule in rules:
        fins = []
        for m in methods:
            k_fin = 0
            for k in keys:
                L, ft, bu = load(exp, m, *k, tag)
                k_fin += fail_time(L, ft, bu, **rule) is None
            fins.append(k_fin)
        rank = 1 + sum(f > fins[0] for f in fins[1:])
        out.append(f"| {name} | " + " | ".join(f"{100 * f / len(keys):.0f} %" for f in fins) + f" | {rank} of {len(methods)} |")
    slips = [("slip 0.5 g, 50 ms (pre-registered)", 0.5, 50), ("slip 0.3 g, 50 ms", 0.3, 50), ("slip 0.8 g, 50 ms", 0.8, 50),
             ("slip 0.5 g, instant", 0.5, 0), ("slip 0.5 g, 200 ms", 0.5, 200)]
    out += ["", "| Delivered (finished + parcel kept) | " + " | ".join(methods) + " | Ours ranked |", "|---|" + "---|" * len(methods) + "---|"]
    for name, g, ms in slips:
        fins = []
        for m in methods:
            fins.append(sum(delivered(*load(exp, m, *k, tag), slip_g=g, sustain_ms=ms) for k in keys))
        rank = 1 + sum(f > fins[0] for f in fins[1:])
        out.append(f"| {name} | " + " | ".join(f"{100 * f / len(keys):.0f} %" for f in fins) + f" | {rank} of {len(methods)} |")
    return out


def report_main_v0():
    cfg = H.load_config()
    methods = ["ours", "nf", "l1", "indi", "pidi"]
    seeds = list(range(300, 320)) + list(range(200, 205))
    lines = ["# main_v0: the five damped methods through the paper harness (settings before the equal-budget tuning)", ""]
    # 1. check against the earlier results (results_v2.json, the same flights under the same rule)
    R = {(r["method"], r["wind"], r["traj"], r["load"], r["seed"]): r for r in json.load(open(H.PLOTS / "proof" / "results_v2.json"))}
    lab = {"ours": "ours", "nf": "nf_d", "l1": "l1_d", "indi": "indi_d", "pidi": "pidi_d"}
    agree, total = 0, 0
    for m in methods:
        for w in cfg["winds"]:
            for tr in cfg["trajs"]:
                for l in cfg["loads"]:
                    for s in seeds:
                        L, ft, bu = load("main_v0", m, tr, l, s, w)
                        total += 1
                        agree += (fail_time(L, ft, bu) is None) == (not R[(lab[m], w, tr, l, s)]["crashed"])
    lines += [f"Check: the harness reproduces the earlier floor-rule outcome on {agree} of {total} flights.", ""]
    for nm, ss in (("Development seeds 300-319", seeds[:20]), ("Old test seeds 200-204", seeds[20:])):
        for w, loads, g in ((2.0, cfg["heavy"], "heavy"), (1.0, cfg["heavy"], "heavy"), (2.0, cfg["loads"], "all loads")):
            keys = [(tr, l, s, w) for tr in cfg["trajs"] for l in loads for s in ss]
            O = outcomes("main_v0", methods, keys)
            rows, nc = compare(O, "ours", methods[1:], keys)
            lines += [f"## {nm}, wind x{w:g}, {g} ({len(keys)} flights per method)", ""] + fmt_table(rows, nc, "Method") + [""]
    keys = [(tr, l, s, 2.0) for tr in cfg["trajs"] for l in cfg["heavy"] for s in seeds]
    lines += ["## Failure-rule and parcel-slip sensitivity: heavy parcels, wind x2, dev + old test (150 flights per method)", ""] + rule_sensitivity("main_v0", methods, keys) + [""]
    PLOTS.mkdir(parents=True, exist_ok=True)
    (PLOTS / "main_v0.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    {"main_v0": report_main_v0}[sys.argv[1]]()
# Cups_Y1106
