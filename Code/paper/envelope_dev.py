"""
Medium-payload operating envelope of full frozen V4 (Plots/envelope/envelope_protocol.md). Development seeds only; all flights through
harness.run_jobs (shared CPU-token budget). Every V4 file used is checked against the canonical V4 specification first.

    python Code/paper/envelope_dev.py e3_fill [--workers 12]   # full V4 on the damping-factorial missions at 0.2-0.4 kg (120 flights)
    python Code/paper/envelope_dev.py phase1_report             # -> Plots/envelope/envelope_phase1.md
    python Code/paper/envelope_dev.py m1 [--workers 12]         # Stage M1: mass x wind (1400 flights)
    python Code/paper/envelope_dev.py m1_report                 # -> envelope_m1.md / .json, curves
    python Code/paper/envelope_dev.py m2 / m2_report            # only if M1 met its criterion
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import harness as H  # noqa: E402
import score as S  # noqa: E402
import experiments as E  # noqa: E402

PLOTS = H.ROOT / "Plots" / "envelope"
G = 9.81
TRAJS = ("line", "zigzag")
CANON_PARAMS = {"k_obs": 2.8827, "wn_gust": 8.8835, "gust_full": 0.0324, "zeta": 0.8007}
CANON_PERT = dict(E.V4_PERT, handling=dict(E.TIMING_METHODS["prior03_w"]["handling"]))
MISSION_KEYS = {"payload_com", "torque_dist", "motor_err", "parcel_mass", "steady", "v4p_log", "w1_metrics", "grasp_log", "pause"}


def _eq(a, b):
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_eq(a[k], b[k]) for k in a)
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(float(a) - float(b)) <= 1e-9 * max(1.0, abs(float(b)))
    return a == b


def canonical_ok(params, pert):
    p = {k: v for k, v in pert.items() if k not in MISSION_KEYS}
    return _eq(dict(params), CANON_PARAMS) and _eq(p, CANON_PERT)


def v4_spec():
    cfg = H.load_config()
    p = H.method_params("ours", cfg)
    assert canonical_ok(p, CANON_PERT), "config.json no longer matches the canonical V4 specification"
    return "ours", p, dict(CANON_PERT)


# ------------------------------------------------------------------ scoring of one flight file
def score_file(f, check_v4=False):
    with np.load(f, allow_pickle=False) as z:
        L = z["log"].astype(float)
        ft, bu = float(z["floor_t"]), bool(z["blew_up"])
        E_ = float(z["energy"]) if "energy" in z else np.nan
        par, per = json.loads(str(z["params"])), json.loads(str(z["pert"]))
    if check_v4 and not canonical_ok(par, per):
        raise ValueError(f"not the canonical V4: {f}")
    r = dict(energy=E_)
    if not len(L):
        return dict(r, d=False, c=False, over=False, rmse=np.nan, sat=np.nan, reach=False, dur=np.nan)
    fail = S.fail_time(L, ft, bu, dist=1.0)
    d = bool(S.delivered(L, ft, bu, dist=1.0))
    e = np.linalg.norm(L[:, 1:4] - L[:, 4:7], axis=1)
    de = np.linalg.norm(L[:, 1:4] - L[-1, 4:7], axis=1)
    out_ = np.nonzero(de > 0.15)[0]
    dur = float(L[out_[-1] + 1, 0]) if len(out_) and out_[-1] + 1 < len(L) else (np.nan if len(out_) else float(L[0, 0]))
    return dict(r, d=d, c=fail is None, over=bool(fail is None and not d),
                rmse=float(np.sqrt(np.mean(e[L[:, 0] >= 2.0] ** 2))) * 100 if fail is None else np.nan,
                sat=float(np.mean(L[:, 8] > 0.999)) * 100, reach=bool(fail is None and np.isfinite(dur)), dur=dur)


def summarize(R):
    fin = lambda v: [x for x in v if np.isfinite(x)]
    med = lambda v: float(np.median(fin(v))) if fin(v) else np.nan
    return dict(n=len(R), d=sum(r["d"] for r in R), c=sum(r["c"] for r in R), over=sum(r["over"] for r in R), rmse=med([r["rmse"] for r in R]),
                sat=float(np.mean(fin([r["sat"] for r in R]))) if fin([r["sat"] for r in R]) else np.nan,
                energy=med([r["energy"] for r in R if r["c"]]), reach=sum(r["reach"] for r in R), dur=med([r["dur"] for r in R if r["c"]]))


def mcnemar(A, B):
    """B vs A: (B wins, A wins, exact p)."""
    from scipy.stats import binomtest
    w = sum(b["d"] and not a["d"] for a, b in zip(A, B))
    lo = sum(a["d"] and not b["d"] for a, b in zip(A, B))
    return w, lo, (binomtest(w, w + lo).pvalue if w + lo else 1.0)


def cluster_boot(A, B, n=4000, seed=0):
    """Delivery difference B - A (pp), cluster = flight seed; returns (estimate, lower 2.5 %, upper 97.5 %).

    Correction (Nov 30): M1, M2 and the specialised benchmark store r['fs'] as (flight seed, gust level, mass) or (flight seed,
    condition); clustering on that tuple made every mission its own cluster (a mission-level bootstrap). The cluster is now the flight
    seed alone (first element), as the protocols state, so the gust levels, conditions and masses sharing a wind realisation resample
    together."""
    ck = lambda r: r["fs"][0] if isinstance(r["fs"], tuple) else r["fs"]
    keys = sorted({ck(r) for r in A})
    ix = {k: i for i, k in enumerate(keys)}
    ds, cs = np.zeros(len(keys)), np.zeros(len(keys))
    for a, b in zip(A, B):
        i = ix[ck(a)]
        ds[i] += int(b["d"]) - int(a["d"])
        cs[i] += 1
    rg = np.random.default_rng(seed)
    bs = [100 * ds[p].sum() / cs[p].sum() for p in (rg.choice(len(keys), len(keys)) for _ in range(n))]
    return 100 * ds.sum() / cs.sum(), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def holm(ps):
    idx, m, out, run = np.argsort(ps), len(ps), [0.0] * len(ps), 0.0
    for i, j in enumerate(idx):
        run = max(run, min(1.0, (m - i) * ps[j]))
        out[j] = run
    return out


def compare_block(rows_v4, comp, title, ctype):
    """Markdown rows: V4 vs each competitor (dict name -> rows aligned with rows_v4)."""
    md = [f"#### {title} ({ctype})", "", "| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    s = summarize(rows_v4)
    md.append(f"| **V4 (full)** | {s['d']} of {s['n']} | {s['c']} | {s['over']} | {s['rmse']:.1f} | {s['reach']} | - | - | - | - |")
    stats = {k: (mcnemar(R, rows_v4), cluster_boot(R, rows_v4, seed=i)) for i, (k, R) in enumerate(comp.items())}
    hp = holm([stats[k][0][2] for k in comp]) if comp else []
    for (k, R), h in zip(comp.items(), hp):
        s = summarize(R)
        (w, lo, p), (d, l_, u) = stats[k]
        md.append(f"| {k} | {s['d']} of {s['n']} | {s['c']} | {s['over']} | {s['rmse']:.1f} | {s['reach']} | +{w} / -{lo} | {p:.3g} | {h:.3g} | {d:+.1f} [{l_:+.1f}, {u:+.1f}] |")
    return md + [""], stats


# ------------------------------------------------------------------ Phase 1
E1_CONDS = ("nominal", "torque_const", "torque_osc", "combined")
OFFSETS = ("centred", "top", "bottom", "outward", "side5", "side10", "top_side")
HWINDS = {"g1": 1.0, "g2": 2.0, "head": 1.0, "cross": 1.0}
E3_SEEDS = tuple(range(310, 320))


def _fs(tr, l, sd):
    return H.flight_seed(tr, l, sd)


def e1_rows(load):
    O = H.OUT
    v4 = [dict(score_file(O / "v4p/phase1" / f"ours_v4_{cn}_w2_{tr}_{load:g}kg_seed{sd}.npz", True), fs=_fs(tr, load, sd))
          for cn in E1_CONDS for tr in TRAJS for sd in range(310, 315)]
    comp = {}
    for meth, key, nm in (("nmpc", "nmpc_track", "NMPC tracking"), ("l1", "l1", "L1"), ("indi", "indi", "INDI")):
        comp[nm] = [dict(score_file(O / "w1_dev/stageA" / f"{meth}_{key}_{cn}_w2_{tr}_{load:g}kg_seed{sd}.npz"), fs=_fs(tr, load, sd))
                    for cn in E1_CONDS for tr in TRAJS for sd in range(310, 315)]
    return v4, comp


def e2_rows(load, winds=tuple(HWINDS)):
    O = H.OUT / "handling_eval"
    keys = [(off, wk, tr, sd) for off in OFFSETS for wk in winds for tr in TRAJS for sd in E3_SEEDS]
    v4 = [dict(score_file(O / f"ours_prior03_w_{off}_{wk}_w{HWINDS[wk]:g}_{tr}_{load:g}kg_seed{sd}.npz", True), fs=_fs(tr, load, sd)) for off, wk, tr, sd in keys]
    comp = {}
    for c, nm in (("l1", "L1 + prior03_w"), ("indi", "INDI + prior03_w")):
        f0 = O / f"{c}_{c}_prior03_w_centred_g1_w1_line_{load:g}kg_seed310.npz"
        if f0.exists():
            comp[nm] = [dict(score_file(O / f"{c}_{c}_prior03_w_{off}_{wk}_w{HWINDS[wk]:g}_{tr}_{load:g}kg_seed{sd}.npz"), fs=_fs(tr, load, sd))
                        for off, wk, tr, sd in keys]
    return v4, comp


def e3_jobs():
    meth, p, pert = v4_spec()
    return [("envelope/e3", meth, tr, l, sd, w, p, dict(pert), "_v4full") for w in (1.0, 2.0) for tr in TRAJS for l in (0.2, 0.3, 0.4) for sd in E3_SEEDS]


def e3_rows(load, winds=(1.0, 2.0)):
    O = H.OUT
    z = json.loads((H.ROOT / "Plots" / "benchmark" / "damping_factorial_setting.json").read_text())["zeta"]
    keys = [(w, tr, sd) for w in winds for tr in TRAJS for sd in E3_SEEDS]
    v4 = [dict(score_file(O / "envelope/e3" / f"ours_v4full_w{w:g}_{tr}_{load:g}kg_seed{sd}.npz", True), fs=_fs(tr, load, sd)) for w, tr, sd in keys]
    comp_cs, comp_sh, inc = {}, {}, {}
    names = {"nmpc": "NMPC frozen", "l1": "L1", "indi": "INDI", "nf": "Neural-Fly", "pidi": "PID + I"}
    for c in ("l1", "indi", "nf", "pidi", "nmpc"):
        for fam, dst in (("conv", comp_cs), ("adapt", comp_sh)):
            tag = f"_{c}_{fam}{z[f'{c}_{fam}']:g}"
            dst[names[c] + (" (inertia-scaled damping)" if fam == "adapt" else "")] = [
                dict(score_file(O / "damp_factorial/dev" / f"{c}{tag}_w{w:g}_{tr}_{load:g}kg_seed{sd}.npz"), fs=_fs(tr, load, sd)) for w, tr, sd in keys]
    comp_cs["NMPC tracking (own zeta)"] = [dict(score_file(O / "damp_factorial/dev" / f"nmpc_nmpctrack_own_w{w:g}_{tr}_{load:g}kg_seed{sd}.npz"), fs=_fs(tr, load, sd))
                                           for w, tr, sd in keys]
    inc["V4 without prior03_w (incomplete; damping factorial, zeta 0.25 inertia-scaled)"] = [
        dict(score_file(O / "damp_factorial/dev" / f"ours_v4_adapt0.25_w{w:g}_{tr}_{load:g}kg_seed{sd}.npz"), fs=_fs(tr, load, sd)) for w, tr, sd in keys]
    return v4, comp_cs, comp_sh, inc


def phase1_report():
    md = ["# Operating envelope, Phase 1: existing development results for full frozen V4 vs competitors", "",
          "Every V4 flight file below was checked automatically against the canonical V4 (`config.json` settings, `V4_PERT`, `prior03_w`); "
          "a file that did not match would have stopped the report. Paired tests: exact McNemar (V4 vs competitor); difference V4 - competitor "
          "with a cluster bootstrap (cluster = flight seed); Holm across the competitors of each block. Development seeds only. Disclosure: this "
          "study was prompted by the 0.3 kg result in E1. 'Exceeded' = completed but payload acceleration above 0.5 g for 50 ms (no grasp "
          "contact model). Geometric control has no transport-mission results (general benchmark cells only): not available.", ""]
    res = {}
    md += ["## E1: W1 Stage A missions (seeds 310-314, gusts x2, nominal / persistent torque / oscillating torque / combined; 40 missions per mass)", ""]
    for load in (0.1, 0.3, 0.5):
        v4, comp = e1_rows(load)
        b, st = compare_block(v4, comp, f"{load:g} kg", "complete system")
        md += b
        res[f"E1_{load:g}"] = {k: dict(diff=v[1][0], lo=v[1][1], hi=v[1][2], p=v[0][2]) for k, v in st.items()}
    md += ["## E2: handling-evaluation missions (seeds 310-319, 7 payload offsets x gusts x1 / x2 / 2 m/s headwind / 2 m/s crosswind; 560 missions per mass)", "",
           "Competitors here carry V4's mission layer (`prior03_w`): shared-component comparison. Competitor runs exist only at 0.2 kg (and 0.5 kg).", ""]
    for load in (0.2, 0.3, 0.4, 0.5):
        v4, comp = e2_rows(load)
        b, st = compare_block(v4, comp, f"{load:g} kg", "shared component" if comp else "V4 only, no competitor runs")
        md += b
        res[f"E2_{load:g}"] = {k: dict(diff=v[1][0], lo=v[1][1], hi=v[1][2], p=v[0][2]) for k, v in st.items()}
        if comp:
            for wk in HWINDS:
                v4w, compw = e2_rows(load, (wk,))
                bw, _ = compare_block(v4w, compw, f"{load:g} kg, wind {wk}", "shared component")
                md += bw
    md += ["## E3: damping-factorial missions (seeds 310-319, nominal, gusts x1 and x2; 40 missions per mass)", "",
           "Complete system = each competitor with its tuned conventional arm damping (Addendum J configuration A); shared damping = with the "
           "inertia-scaled damping (configuration B). Full V4 was flown here for this study (120 flights, `envelope/e3`); the factorial's own "
           "V4 rows lacked `prior03_w` and are shown as an incomplete-V4 reference only.", ""]
    for load in (0.2, 0.3, 0.4):
        v4, cs, sh, inc = e3_rows(load)
        b, st = compare_block(v4, cs, f"{load:g} kg", "complete system")
        md += b
        b2, st2 = compare_block(v4, sh, f"{load:g} kg", "shared damping component")
        md += b2
        b3, _ = compare_block(v4, inc, f"{load:g} kg", "reference: incomplete V4")
        md += b3
        res[f"E3_{load:g}"] = {k: dict(diff=v[1][0], lo=v[1][1], hi=v[1][2], p=v[0][2]) for k, v in {**st, **st2}.items()}
        for w in (1.0, 2.0):
            v4w, csw, _, _ = e3_rows(load, (w,))
            bw, _ = compare_block(v4w, csw, f"{load:g} kg, gusts x{w:g}", "complete system")
            md += bw
    PLOTS.mkdir(parents=True, exist_ok=True)
    (PLOTS / "envelope_phase1.md").write_text("\n".join(md) + "\n<!-- Cups_Y1106 -->\n", encoding="utf-8")
    (PLOTS / "envelope_phase1.json").write_text(json.dumps(res, indent=1, default=float))
    print("\n".join(md))


# ------------------------------------------------------------------ Stage M1 / M2
M_SEEDS = tuple(range(330, 335))
MASSES = (0.20, 0.25, 0.30, 0.35, 0.40)
MKEY = {0.20: 0.2, 0.25: 0.2, 0.30: 0.3, 0.35: 0.4, 0.40: 0.4}          # flight-seed key (wind realisation) per mass (disclosed)
M1_WINDS = (0.0, 1.0, 2.0, 3.0)
PRIOR = {"handling": dict(E.TIMING_METHODS["prior03_w"]["handling"])}


def cfg_specs():
    cfg = H.load_config()
    nm = json.loads((H.OUT / "nmpc_track_setting.json").read_text())
    m, p, pert = v4_spec()
    out = {"V4": (m, p, pert)}
    for key, (meth, par) in {"NMPC tracking": ("nmpc", nm), "L1": ("l1", H.method_params("l1", cfg)), "INDI": ("indi", H.method_params("indi", cfg))}.items():
        out[key] = (meth, par, dict(E.BASE_PERT))
        out[key + " + prior03_w"] = (meth, par, dict(E.BASE_PERT, **PRIOR))
    return out


def _tag(name):
    return "_" + name.replace(" + ", "P").replace(" ", "").replace("prior03_w", "")


_FWD, _SIDE = np.array([0.812, 0.0, -0.583]), np.array([0.0, 1.0, 0.0])
M2_CONDS = {"offset": lambda r: dict(payload_com=list(0.04 * (np.cos(r) * _FWD + np.sin(r) * _SIDE))),
            "force": lambda r: dict(steady=[-3.0, 0.0, 0.0]),
            "torque": lambda r: dict(torque_dist=dict(const=0.10)),
            "combined": lambda r: dict(torque_dist=dict(const=0.06, amp=0.05, freq=(0.5, 3.0)), motor_err=0.10,
                                       payload_com=list(0.03 * (np.cos(r) * _FWD + np.sin(r) * _SIDE)))}


def _angle(sd, tr, l):
    return float(np.random.default_rng(H.flight_seed(tr, l, sd) + 555).uniform(0, 2 * np.pi))


def m1_jobs():
    jobs = []
    for name, (meth, p, base) in cfg_specs().items():
        if name == "V4":
            assert canonical_ok(p, base)
        for w in M1_WINDS:
            for tr in TRAJS:
                for ms in MASSES:
                    for sd in M_SEEDS:
                        jobs.append(("envelope/m1", meth, tr, MKEY[ms], sd, w, p, dict(base, parcel_mass=ms, v4p_log=True), f"{_tag(name)}_m{int(round(ms * 1000))}"))
    return jobs


def m2_jobs():
    jobs = []
    for name, (meth, p, base) in cfg_specs().items():
        for cn, fn in M2_CONDS.items():
            for tr in TRAJS:
                for ms in (0.2, 0.3, 0.4):
                    for sd in M_SEEDS:
                        jobs.append(("envelope/m2", meth, tr, ms, sd, 2.0, p, dict(base, v4p_log=True, **fn(_angle(sd, tr, ms))), f"{_tag(name)}_{cn}"))
    return jobs


def _meth(name):
    return cfg_specs()[name][0]


def m1_rows(name, masses=MASSES, winds=M1_WINDS):
    meth = _meth(name)
    return [dict(score_file(H.OUT / "envelope/m1" / f"{H.stem(meth, tr, MKEY[ms], sd, w, f'{_tag(name)}_m{int(round(ms * 1000))}')}.npz", name == "V4"),
                 fs=(H.flight_seed(tr, MKEY[ms], sd), w, ms), mass=ms, wind=w, traj=tr)
            for w in winds for tr in TRAJS for ms in masses for sd in M_SEEDS]


COMPLETE = ("NMPC tracking", "L1", "INDI")
SHARED = ("NMPC tracking + prior03_w", "L1 + prior03_w", "INDI + prior03_w")


def _range_criterion(rows):
    """Question 1: the largest contiguous mass range where V4 beats the best competitor by >= 10 pp (bootstrap lower > 0, Holm p < 0.05)
    against both competitor families, and V4 >= every competitor at every mass point (pooled over the winds)."""
    best = None
    for i in range(len(MASSES)):
        for j in range(len(MASSES), i, -1):
            R = MASSES[i:j]
            sel = lambda k: [r for r in rows[k] if r["mass"] in R]
            ok = True
            detail = {}
            for fam in (COMPLETE, SHARED):
                stats = {k: (mcnemar(sel(k), sel("V4")), cluster_boot(sel(k), sel("V4"))) for k in fam}
                hp = dict(zip(fam, holm([stats[k][0][2] for k in fam])))
                strongest = max(fam, key=lambda k: sum(r["d"] for r in sel(k)))
                d, lo, _ = stats[strongest][1]
                detail[strongest] = (d, lo, hp[strongest])
                ok &= d >= 10.0 and lo > 0 and hp[strongest] < 0.05
            for ms in R:
                v = sum(r["d"] for r in rows["V4"] if r["mass"] == ms)
                ok &= all(v >= sum(r["d"] for r in rows[k] if r["mass"] == ms) for k in COMPLETE + SHARED)
            if ok and (best is None or len(R) > len(best[0])):
                best = (R, detail)
    return best


def m1_report():
    from scipy.stats import binomtest
    names = ("V4",) + COMPLETE + SHARED
    rows = {k: m1_rows(k) for k in names}
    md = ["# Operating envelope, Stage M1: mass x wind (development seeds 330-334, unused by the motivating observation)", "",
          f"Per configuration {len(rows['V4'])} missions: line and zigzag x 5 seeds x masses 0.20-0.40 kg x winds calm (0) / x1 / x2 / x3; centred "
          "parcel. V4 = canonical full frozen V4 (checked per file). Competitors: complete system (their frozen setting with BASE_PERT) and "
          "shared component (+ V4's prior03_w mission layer). The 0.25 / 0.35 kg missions reuse the 0.2 / 0.4 kg wind realisations.", ""]
    md += ["## Delivered (of 10 per cell) by mass and wind", ""]
    for w in M1_WINDS:
        md += [f"### Wind x{w:g}", "", "| Configuration | " + " | ".join(f"{m:g} kg" for m in MASSES) + " | Total (of 50) | Completed | Exceeded | RMSE (cm) | Path end | Sat. (%) | Energy |",
               "|---|" + "---|" * (len(MASSES) + 7)]
        for k in names:
            R = [r for r in rows[k] if r["wind"] == w]
            s = summarize(R)
            md.append(f"| {k} | " + " | ".join(str(sum(r['d'] for r in R if r['mass'] == m)) for m in MASSES) +
                      f" | {s['d']} | {s['c']} | {s['over']} | {s['rmse']:.1f} | {s['reach']} | {s['sat']:.2f} | {s['energy']:.0f} |")
        md.append("")
    md += ["## V4 vs each competitor, pooled over masses, per wind level", ""]
    for w in M1_WINDS:
        V = [r for r in rows["V4"] if r["wind"] == w]
        for fam, lab in ((COMPLETE, "complete system"), (SHARED, "shared component")):
            b, _ = compare_block(V, {k: [r for r in rows[k] if r["wind"] == w] for k in fam}, f"wind x{w:g}", lab)
            md += b
    md += ["## V4 vs each competitor, pooled over winds, per mass", ""]
    for ms in MASSES:
        V = [r for r in rows["V4"] if r["mass"] == ms]
        for fam, lab in ((COMPLETE, "complete system"), (SHARED, "shared component")):
            b, _ = compare_block(V, {k: [r for r in rows[k] if r["mass"] == ms] for k in fam}, f"{ms:g} kg", lab)
            md += b
    md += ["## Maximum tolerable wind (highest level with delivery >= 80 %, i.e. >= 8 of 10; exact binomial 95 % CI of that cell)", "",
           "| Configuration | " + " | ".join(f"{m:g} kg" for m in MASSES) + " |", "|---|" + "---|" * len(MASSES)]
    for k in names:
        cells = []
        for ms in MASSES:
            ok = [w for w in M1_WINDS if sum(r["d"] for r in rows[k] if r["mass"] == ms and r["wind"] == w) >= 8]
            if ok:
                n8 = sum(r["d"] for r in rows[k] if r["mass"] == ms and r["wind"] == max(ok))
                ci = binomtest(n8, 10).proportion_ci()
                cells.append(f"x{max(ok):g} ({n8}/10, [{ci.low:.2f}, {ci.high:.2f}])")
            else:
                cells.append("none")
        md.append(f"| {k} | " + " | ".join(cells) + " |")
    md += ["", "## Does V4's advantage grow with wind? (V4 - best competitor of each family, pooled over masses)", "", "| Wind | vs best complete system | vs best shared component |", "|---|---|---|"]
    trend = {}
    for w in M1_WINDS:
        cells = []
        for fam in (COMPLETE, SHARED):
            sel = lambda k: [r for r in rows[k] if r["wind"] == w]
            bk = max(fam, key=lambda k: sum(r["d"] for r in sel(k)))
            d, lo, hi = cluster_boot(sel(bk), sel("V4"))
            cells.append(f"{d:+.0f} pp [{lo:+.0f}, {hi:+.0f}] ({bk})")
            trend.setdefault(fam[0], []).append(d)
        md.append(f"| x{w:g} | " + " | ".join(cells) + " |")
    crit = _range_criterion(rows)
    md += ["", "## Pre-committed criterion (question 1)", ""]
    if crit:
        R, det = crit
        md.append(f"**Range met: {R[0]:g}-{R[-1]:g} kg.** Strongest competitors: " + "; ".join(f"{k}: V4 {d:+.1f} pp, lower {lo:+.1f}, Holm p {p:.3g}" for k, (d, lo, p) in det.items()) +
                  ". Stage M2 may run.")
    else:
        md.append("**No mass range met the criterion. Stage M2 is not run (protocol).**")
    (PLOTS / "envelope_m1.md").write_text("\n".join(md) + "\n<!-- Cups_Y1106 -->\n", encoding="utf-8")
    (PLOTS / "envelope_m1.json").write_text(json.dumps(dict(range=list(crit[0]) if crit else None), indent=1))
    _curves(rows)
    print("\n".join(md))


def _curves(rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    col = {"V4": "#AB192D", "NMPC tracking": "#4F4A3F", "L1": "#9EC3D6", "INDI": "#7A6A4F"}
    for fam, suffix, fname in ((COMPLETE, "", "envelope_m1_complete.png"), (SHARED, " + prior03_w", "envelope_m1_shared.png")):
        fig, ax = plt.subplots(1, 2, figsize=(13, 4.6))
        for k in ("V4",) + fam:
            base = k.replace(suffix, "") if k != "V4" else "V4"
            y = [100 * np.mean([r["d"] for r in rows[k] if r["mass"] == m]) for m in MASSES]
            ax[0].plot(MASSES, y, "-o", color=col[base], label=k, lw=2 if k == "V4" else 1.4)
            y2 = [100 * np.mean([r["d"] for r in rows[k] if r["wind"] == w]) for w in M1_WINDS]
            ax[1].plot(M1_WINDS, y2, "-o", color=col[base], label=k, lw=2 if k == "V4" else 1.4)
        ax[0].set_xlabel("parcel mass (kg); V4's initial assumption is 0.3 kg"); ax[0].set_ylabel("delivered (%)")
        ax[0].set_title("Delivery vs mass (pooled over calm, x1, x2, x3)")
        ax[1].set_xlabel("gust level (0 = calm)"); ax[1].set_title("Delivery vs wind (pooled over 0.20-0.40 kg)")
        for a in ax:
            a.set_ylim(0, 105); a.grid(alpha=0.3); a.legend(frameon=False, fontsize=8)
        fig.suptitle(f"Stage M1 (development seeds 330-334): full V4 vs {'complete-system' if not suffix else 'shared-component'} competitors")
        fig.tight_layout(); fig.savefig(PLOTS / fname, dpi=130); plt.close(fig)


def m2_rows(name, conds=tuple(M2_CONDS), masses=(0.2, 0.3, 0.4)):
    meth = _meth(name)
    return [dict(score_file(H.OUT / "envelope/m2" / f"{H.stem(meth, tr, ms, sd, 2.0, f'{_tag(name)}_{cn}')}.npz", name == "V4"),
                 fs=(H.flight_seed(tr, ms, sd), cn), mass=ms, cond=cn, traj=tr)
            for cn in conds for tr in TRAJS for ms in masses for sd in M_SEEDS]


def m2_report():
    names = ("V4",) + COMPLETE + SHARED
    rows = {k: m2_rows(k) for k in names}
    md = ["# Operating envelope, Stage M2: disturbances and offsets (development seeds 330-334, gusts x2)", "",
          "Per configuration 120 missions: line and zigzag x 5 seeds x 0.2 / 0.3 / 0.4 kg x {payload 4 cm off-centre, external force (steady "
          "3 m/s headwind), persistent external torque 0.10 N m, combined}. All 120 V4 files match the canonical V4 manifest; the flights were "
          "run by the V4-internal session from this runner (protocol amendment 1).", ""]
    for cn in M2_CONDS:
        md += [f"## {cn}", "", "| Configuration | 0.2 / 0.3 / 0.4 kg delivered (of 10) | Total (of 30) | Completed | Exceeded | RMSE (cm) | Path end | Sat. (%) | Energy |",
               "|---|---|---|---|---|---|---|---|---|"]
        for k in names:
            R = [r for r in rows[k] if r["cond"] == cn]
            s_ = summarize(R)
            md.append(f"| {k} | " + " / ".join(str(sum(r['d'] for r in R if r['mass'] == m)) for m in (0.2, 0.3, 0.4)) +
                      f" | {s_['d']} | {s_['c']} | {s_['over']} | {s_['rmse']:.1f} | {s_['reach']} | {s_['sat']:.2f} | {s_['energy']:.0f} |")
        md.append("")
        V = [r for r in rows["V4"] if r["cond"] == cn]
        for fam, lab in ((COMPLETE, "complete system"), (SHARED, "shared component")):
            b_, _ = compare_block(V, {k: [r for r in rows[k] if r["cond"] == cn] for k in fam}, cn, lab)
            md += b_
    md += ["## Pooled over the four conditions", ""]
    for fam, lab in ((COMPLETE, "complete system"), (SHARED, "shared component")):
        b_, _ = compare_block(rows["V4"], {k: rows[k] for k in fam}, "all M2 conditions, 0.2-0.4 kg", lab)
        md += b_
    md += ["## Per mass, pooled over conditions", ""]
    for ms in (0.2, 0.3, 0.4):
        for fam, lab in ((COMPLETE, "complete system"), (SHARED, "shared component")):
            b_, _ = compare_block([r for r in rows["V4"] if r["mass"] == ms], {k: [r for r in rows[k] if r["mass"] == ms] for k in fam}, f"{ms:g} kg", lab)
            md += b_
    contra, det = False, []
    for fam, lab in ((COMPLETE, "complete system"), (SHARED, "shared component")):
        strongest = max(fam, key=lambda k: sum(r["d"] for r in rows[k]))
        d, lo, hi = cluster_boot(rows[strongest], rows["V4"])
        neg = [cn for cn in M2_CONDS if cluster_boot([r for r in rows[strongest] if r["cond"] == cn], [r for r in rows["V4"] if r["cond"] == cn])[0] < 0]
        c_ = hi < 0 or len(neg) >= 2
        contra |= c_
        det.append(f"{lab}: strongest {strongest}, V4 {d:+.1f} pp [{lo:+.1f}, {hi:+.1f}], conditions with V4 behind: {neg if neg else 'none'} -> {'contradicts' if c_ else 'does not contradict'}")
    md += ["## Amendment-1 test: does M2 contradict M1?", ""] + [f"- {x}" for x in det] + ["",
           f"**M2 {'CONTRADICTS' if contra else 'does not contradict'} the M1 range.** " +
           ("No fresh-seed draft." if contra else "A fresh-seed pre-registration draft may be prepared (not executed without approval).")]
    (PLOTS / "envelope_m2.md").write_text("\n".join(md) + "\n<!-- Cups_Y1106 -->\n", encoding="utf-8")
    (PLOTS / "envelope_m2.json").write_text(json.dumps(dict(contradicts=contra, detail=det), indent=1))
    print("\n".join(md))


if __name__ == "__main__":
    import argparse
    a = argparse.ArgumentParser()
    a.add_argument("mode", choices=["e3_fill", "phase1_report", "m1", "m1_report", "m2", "m2_report"])
    a.add_argument("--workers", type=int, default=12)
    o = a.parse_args()
    if o.mode == "e3_fill":
        H.run_jobs(e3_jobs(), o.workers, "envelope_e3")
    elif o.mode == "m1":
        H.run_jobs(m1_jobs(), o.workers, "envelope_m1")
    elif o.mode == "m2":
        js = json.loads((PLOTS / "envelope_m1.json").read_text()) if (PLOTS / "envelope_m1.json").exists() else {}
        if not js.get("range"):
            sys.exit("Stage M1 did not meet its criterion (or is not reported): Stage M2 is not run (protocol).")
        H.run_jobs(m2_jobs(), o.workers, "envelope_m2")
    elif o.mode == "phase1_report":
        phase1_report()
    elif o.mode == "m1_report":
        m1_report()
    else:
        m2_report()
# Cups_Y1106
