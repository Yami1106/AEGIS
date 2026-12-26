"""
Rapid payload mass estimation: consolidated evaluation (development data only; the final split 4000-4009 is untouched).

    python Code/paper/grasp_ml_eval.py accuracy     # horizons x priors (equal 840-mission training), direct vs residual, CIs
    python Code/paper/grasp_ml_eval.py robust       # cross-prior generalisation, noise / latency / thrust, unseen offsets, intervals
    python Code/paper/grasp_ml_eval.py downstream   # delivery with the learned estimate (handling_ml_dev) vs prior / physics / oracle
Each writes a section file Plots/benchmark/grasp_ml_eval_<part>.md.

Estimators (grasp_ml.estimators): fixed prior; conventional vertical-dynamics batch least squares, linearly calibrated on training
data ("physics"); ridge, MLP (5-net ensemble), XGBoost on the onboard transient features ("direct"); physics + ridge / XGBoost
correction ("residual", physics-informed). Inputs are onboard estimated signals only (estimated state, encoders, commands).
Prediction intervals: split-conformal (seed-grouped cross-validated absolute residuals on the training set, 90 % quantile).
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import compute_profile as CP  # noqa: E402

CP.limit_threads()                                         # one BLAS / OpenMP thread, below-normal priority (run it under 'compute_profile.py run 2 --')
CP.below_normal()
import numpy as np  # noqa: E402
import grasp_ml as GM  # noqa: E402
import harness as H  # noqa: E402

PLOTS = H.ROOT / "Plots" / "benchmark"
HS = (0.05, 0.10, 0.15, 0.20, 0.30)
PRIOR_SETS = {"p03": ("grasp_train", "grasp_test"), "p00": ("grasp_p00_train", "grasp_p00_test"),
              "p015": ("grasp_p015_train", "grasp_p015_test"), "p045": ("grasp_p045_train", "grasp_p045_test")}
NAMES = {"vertical dynamics (physics)": "physics", "ridge": "ridge (direct)", "MLP": "MLP (direct)", "XGBoost": "XGBoost (direct)",
         "residual ridge (physics + learned correction)": "residual ridge", "residual XGBoost (physics + learned correction)": "residual XGBoost"}


def data(prior, split):
    tr, te = PRIOR_SETS[prior]
    return GM.load("train30", tr) if split == "train" else GM.load("test", te)


def _write(part, md):
    (PLOTS / f"grasp_ml_eval_{part}.md").write_text("\n".join(md) + "\n<!-- Cups_Y1106 -->\n", encoding="utf-8")
    print("\n".join(md))


def accuracy():
    md = ["# Rapid mass estimation: accuracy by horizon and initial prior (equal training: 840 missions, seeds 2000-2029)", "",
          "Mean absolute error (g) on the selection set (seeds 3000-3009, 880 missions: eleven masses incl. four never trained, gusts "
          "x1/x2 and two unseen steady winds). 'No prior' = no initial payload compensation. CI: paired cluster bootstrap over the 10 "
          "test seeds; negative = lower error than the physics estimate. The 0.3 kg rows are retrained here on the same 840 missions "
          "(the earlier table used 1400).", ""]
    res = {}
    for prior in PRIOR_SETS:
        Dtr, Dte = data(prior, "train"), data(prior, "test")
        md += [f"## Prior {prior} ({'no compensation' if prior == 'p00' else GM.PRIORS[prior] and f'{GM.PRIORS[prior]:g} kg'})", "",
               "| h (ms) | physics | ridge (direct) | MLP (direct) | XGBoost (direct) | residual ridge | residual XGBoost | residual ridge vs physics [95 % CI] | "
               "residual vs direct ridge [95 % CI] | residual ridge: unseen masses / unseen winds |", "|---|---|---|---|---|---|---|---|---|---|"]
        for h in HS:
            kte, yte, P = GM.estimators(Dtr, Dte, h)
            sd = np.array([k[3] for k in kte])
            um = np.array([k[2] not in GM.SEEN_M for k in kte])
            uw = np.array([k[0] in ("head", "cross") for k in kte])
            E = {NAMES.get(n, n): np.abs(p - yte) for n, p in P.items()}
            m1 = GM.paired_ci(E["residual ridge"], E["physics"], sd)
            m2 = GM.paired_ci(E["residual ridge"], E["ridge (direct)"], sd)
            res[(prior, h)] = {k: float(v.mean()) for k, v in E.items()}
            md.append(f"| {1000 * h:.0f} | " + " | ".join(f"{1000 * E[n].mean():.1f}" for n in ("physics", "ridge (direct)", "MLP (direct)",
                      "XGBoost (direct)", "residual ridge", "residual XGBoost")) +
                      f" | {1000 * m1[0]:+.1f} [{1000 * m1[1]:+.1f}, {1000 * m1[2]:+.1f}] | {1000 * m2[0]:+.1f} [{1000 * m2[1]:+.1f}, {1000 * m2[2]:+.1f}] | "
                      f"{1000 * E['residual ridge'][um].mean():.1f} / {1000 * E['residual ridge'][uw].mean():.1f} |")
        md.append("")
    (H.OUT / "grasp_ml_eval_accuracy.json").write_text(json.dumps({f"{k[0]}_{k[1]}": v for k, v in res.items()}, indent=1))
    _write("accuracy", md)


def _residual_ridge(Dtr, h):
    """Fit physics calibration + residual ridge on Dtr; returns predict(D) and the split-conformal 90 % half-width."""
    ktr, Xtr, ytr = GM.matrix(Dtr, h)
    g = np.array([k[3] for k in ktr])
    vtr = np.array([GM.transient_vertical(Dtr[k], h) for k in ktr])
    vcal = np.polyfit(vtr, ytr, 1)
    ptr = np.polyval(vcal, vtr)
    rr, _ = GM.ridge_cv(np.column_stack([Xtr, ptr]), ytr - ptr, g)
    # split-conformal half-width: seed-grouped 5-fold CV residuals of the whole pipeline
    ug = np.unique(g)
    folds = np.array_split(np.random.default_rng(0).permutation(ug), 5)
    cv = np.zeros(len(ytr))
    for f in folds:
        te = np.isin(g, f)
        vc = np.polyfit(vtr[~te], ytr[~te], 1)
        p_tr, p_te = np.polyval(vc, vtr[~te]), np.polyval(vc, vtr[te])
        r, _ = GM.ridge_cv(np.column_stack([Xtr[~te], p_tr]), ytr[~te] - p_tr, g[~te])
        cv[te] = np.abs(np.clip(p_te + r.predict(np.column_stack([Xtr[te], p_te])), 0, 1) - ytr[te])
    q = float(np.quantile(cv, 0.9 * (1 + 1 / len(cv))))

    def predict(D):
        k, X, y = GM.matrix(D, h)
        v = np.array([GM.transient_vertical(D[kk], h) for kk in k])
        p = np.polyval(vcal, v)
        return k, y, np.clip(p + rr.predict(np.column_stack([X, p])), 0, 1), np.clip(p, 0, 1)
    return predict, q


def robust():
    md = ["# Rapid mass estimation: generalisation, robustness and prediction intervals (models frozen, development data)", "",
          "Residual ridge and the physics estimate, each fitted once on the named training set and applied unchanged. MAE in g; "
          "coverage = share of missions whose true mass lies in the split-conformal 90 % interval (target 90 %).", ""]
    for h in (0.05, 0.10):
        md += [f"## Horizon {1000 * h:.0f} ms", "", "| Trained on | Tested on | Missions | Residual ridge MAE | Physics MAE | Paired diff [95 % CI] | "
               "90 % interval half-width (g) | Coverage |", "|---|---|---|---|---|---|---|---|"]
        cases = [("p03", "p03", None), ("p03", "p00", None), ("p03", "p015", None), ("p03", "p045", None)]
        trains = {"p03": data("p03", "train")}
        pooled = {}
        for pr in PRIOR_SETS:
            for k, v in data(pr, "train").items():
                pooled[(f"{pr}:{k[0]}",) + k[1:]] = v
        for tr_name, Dtr in (("p03", trains["p03"]), ("all four priors (pooled)", pooled)):
            predict, q = _residual_ridge(Dtr, h)
            tests = [(pr, data(pr, "test")) for pr in PRIOR_SETS]
            if tr_name == "p03":
                tests += [(f"noise x2 ({'p03'})", GM.load("test", "grasp_robust_noise2")), ("latency +20 ms", GM.load("test", "grasp_robust_lat20")),
                          ("thrust errors +-10 %", GM.load("test", "grasp_robust_motor10"))]
                for ok in ("side5", "outward", "top"):
                    D = GM.load("test", f"grasp_off_{ok}")
                    if D:
                        tests.append((f"unseen offset {ok}", D))
            for te_name, Dte in tests:
                if not Dte:
                    md.append(f"| {tr_name} | {te_name} | 0 | not flown | | | | |")
                    continue
                k, y, p, ph = predict(Dte)
                sd = np.array([kk[3] for kk in k])
                e, eph = np.abs(p - y), np.abs(ph - y)
                m_, lo, hi = GM.paired_ci(e, eph, sd)
                cov = float(np.mean(e <= q))
                md.append(f"| {tr_name} | {te_name} | {len(y)} | {1000 * e.mean():.1f} | {1000 * eph.mean():.1f} | {1000 * m_:+.1f} [{1000 * lo:+.1f}, {1000 * hi:+.1f}] | "
                          f"{1000 * q:.0f} | {100 * cov:.0f} % |")
        md.append("")
    _write("robust", md)


# ------------------------------------------------------------------ downstream
OFFS = ("centred", "top", "bottom", "outward", "side5", "side10", "top_side")
WINDS = ("g1", "g2", "head", "cross")
METHODS = ("prior03_w", "ml_vert100", "ml_ridge100", "oracle_m", "v4mon_w")
LABEL = {"prior03_w": "0.3 kg prior from the grasp, weighing from 5.6 s", "ml_vert100": "physics estimate at 100 ms, then weighing",
         "ml_ridge100": "learned (ridge) estimate at 100 ms, then weighing", "oracle_m": "oracle: true mass at the grasp (reference only)",
         "v4mon_w": "V4 weighing only (no prior)"}


def _dl(method):
    import score as S
    pat = re.compile(rf"^ours_{method}_(" + "|".join(sorted(OFFS, key=len, reverse=True)) + r")_(" + "|".join(WINDS) +
                     r")_w([\d.]+)_(line|zigzag)_([\d.]+)kg_seed(\d+)\.npz$")
    out = {}
    for f in (H.OUT / "handling_eval").glob(f"ours_{method}_*.npz"):
        m = pat.match(f.name)
        if not m:
            continue
        off, wk, _, tr, l, sd = m.groups()
        with np.load(f, allow_pickle=False) as z:
            L = z["log"].astype(float)
            ft, bu = float(z["floor_t"]), bool(z["blew_up"])
            hd = json.loads(str(z["handling"])) if "handling" in z.files else {}
        fail = S.fail_time(L, ft, bu, dist=1.0) if len(L) else 0.0
        d = bool(len(L) > 0 and S.delivered(L, ft, bu, dist=1.0))
        e = np.linalg.norm(L[:, 1:4] - L[:, 4:7], axis=1) if len(L) else np.array([np.nan])
        out[(off, wk, tr, float(l), int(sd))] = dict(d=d, c=fail is None, over=fail is None and not d,
                                                     rmse=100 * float(np.sqrt(np.mean(e[L[:, 0] >= 2] ** 2))) if fail is None else np.nan,
                                                     ml_m=hd.get("ml_m", np.nan))
    return out


def downstream():
    from scipy.stats import binomtest
    R = {m: _dl(m) for m in METHODS}
    common = sorted(set.intersection(*[set(R[m]) for m in METHODS]))
    md = ["# Rapid mass estimation in the complete system: downstream delivery (development seeds 310-319)", "",
          f"Missions flown by every method: {len(common)} (seven parcel offsets incl. off-centre, four wind conditions, 0.1 / 0.2 / 0.4 / "
          "0.5 kg, both paths). The learned estimate replaces the 0.3 kg prior at 100 ms after the grasp and is held until V4's weighing "
          "takes over at 5.6 s; it sets the controller's payload mass, which the thrust model, the inertia-scaled arm damping and the "
          "payload-aware reach all use (these uses are not separated here). Delivered = completed, never beyond 1 m, payload "
          "acceleration never above 0.5 g for 50 ms (threshold, not a simulated grasp failure). The learned estimator in this hook is the "
          "direct ridge (the residual ridge was selected later and is not yet in the hook).", "",
          "| Method | Delivered | Completed | Threshold exceeded | Median tracking (cm) | vs prior: rescued / lost (p) | vs physics estimate: rescued / lost (p) |",
          "|---|---|---|---|---|---|---|"]
    for m in METHODS:
        X = R[m]
        rm = [X[k]["rmse"] for k in common if np.isfinite(X[k]["rmse"])]
        cmp = []
        for ref in ("prior03_w", "ml_vert100"):
            w = sum(X[k]["d"] and not R[ref][k]["d"] for k in common)
            lo = sum(R[ref][k]["d"] and not X[k]["d"] for k in common)
            cmp.append("-" if m == ref else f"+{w} / -{lo} ({binomtest(w, w + lo).pvalue:.3f})" if w + lo else "+0 / -0")
        md.append(f"| {LABEL[m]} | {sum(X[k]['d'] for k in common)} | {sum(X[k]['c'] for k in common)} | {sum(X[k]['over'] for k in common)} | "
                  f"{np.median(rm):.1f} | {cmp[0]} | {cmp[1]} |")
    md += ["", "## By parcel mass (delivered of missions)", "", "| Method | " + " | ".join(f"{l:g} kg" for l in (0.1, 0.2, 0.4, 0.5)) + " |", "|---|---|---|---|---|"]
    for m in METHODS:
        md.append(f"| {LABEL[m]} | " + " | ".join(f"{sum(R[m][k]['d'] for k in common if k[3] == l)} of {sum(1 for k in common if k[3] == l)}"
                                               for l in (0.1, 0.2, 0.4, 0.5)) + " |")
    md += ["", "## By parcel offset (delivered)", "", "| Method | " + " | ".join(OFFS) + " |", "|---|" + "---|" * len(OFFS)]
    for m in METHODS:
        md.append(f"| {LABEL[m]} | " + " | ".join(str(sum(R[m][k]["d"] for k in common if k[0] == o)) for o in OFFS) + " |")
    # in-flight estimate accuracy
    md += ["", "## In-flight estimate at 100 ms (the value the controller used)", "", "| Estimator | MAE (g) | Missions |", "|---|---|---|"]
    for m in ("ml_ridge100", "ml_vert100"):
        e = [abs(R[m][k]["ml_m"] - k[3]) for k in common if np.isfinite(R[m][k]["ml_m"])]
        md.append(f"| {LABEL[m]} | {1000 * np.mean(e):.1f} | {len(e)} |" if e else f"| {LABEL[m]} | not logged | 0 |")
    # seed bootstrap of delivery difference ML vs prior
    seeds = sorted({k[4] for k in common})
    rng = np.random.default_rng(0)
    for ref in ("prior03_w", "ml_vert100"):
        ds = {s: sum(R["ml_ridge100"][k]["d"] - R[ref][k]["d"] for k in common if k[4] == s) for s in seeds}
        ns = {s: sum(1 for k in common if k[4] == s) for s in seeds}
        bs = [100 * sum(ds[s] for s in pk) / sum(ns[s] for s in pk) for pk in (rng.choice(seeds, len(seeds)) for _ in range(4000))]
        md.append(f"\nLearned vs {LABEL[ref]}: delivery difference {100 * sum(ds.values()) / sum(ns.values()):+.1f} points, 95 % seed-bootstrap CI "
                  f"[{np.percentile(bs, 2.5):+.1f}, {np.percentile(bs, 97.5):+.1f}].")
    _write("downstream", md)


def deploy():
    """Deployable estimators for the downstream comparison (Option A residual ridge, Option B physics), trained on the SAME data:
    0.3 kg-prior training missions (seeds 2000-2029), plus the offset training sets (side / outward / up, seeds 2000-2009) when flown,
    plus synthetic actuation-delay copies (rotor commands shifted 10 / 20 / 30 ms; grasp_ml_robust2). Saves
    ../Capstone_local_files/paper/grasp_deploy_models.pkl = {h: {vcal, rr}}; the physics estimate uses the same vcal."""
    import pickle
    import grasp_ml_robust2 as R2
    base = GM.load("train30", "grasp_train")
    offs = [GM.load("train30", f"grasp_aug_off_{o}") for o in ("side5", "outward", "top")]
    offs = [d for d in offs if d]
    lats = [GM.load("train30", f"grasp_aug_lat{ms}") for ms in (10, 20, 30)]
    lats = [d for d in lats if d]
    real = [base] + offs + lats                            # real flights: both estimators are calibrated / trained on these
    aug = [base] + offs + [R2.D_shift(d, -dd, R2.CMD) for d in [base] + offs for dd in (0.01, 0.02, 0.03)]   # + synthetic copies (residual only;
    # the flown latency flights are not used for training: they contain diverged transients and lowered nominal accuracy to 27 g)
    D, Dreal = R2.merge(*aug), R2.merge(*([base] + offs))   # physics calibration: nominal + offset flights (latency flights give outliers)
    out = {}

    def finite(Dd, h):
        k, X, y = GM.matrix(Dd, h)
        v = np.array([GM.transient_vertical(Dd[kk], h) for kk in k])
        ok = np.isfinite(v) & np.all(np.isfinite(X), axis=1)
        return [k[i] for i in np.nonzero(ok)[0]], X[ok], y[ok], v[ok]
    for h in (0.05, 0.10):
        kr, Xr, yr, vr = finite(Dreal, h)
        keep = np.abs(vr) < 2.0                            # physically impossible raw values (> 2 kg) excluded from the calibration
        vcal = np.polyfit(vr[keep], yr[keep], 1)                       # the physics calibration uses real flights only (synthetic shifts distort it)
        k, X, y, v = finite(D, h)
        g = np.array([kk[3] for kk in k])
        p0 = np.polyval(vcal, v)
        rr, _ = GM.ridge_cv(np.column_stack([X, p0]), y - p0, g)
        out[h] = dict(vcal=vcal, rr=rr)
    (H.OUT / "grasp_deploy_models.pkl").write_bytes(pickle.dumps(out))
    md = ["# Deployable mass estimators (Option A: residual ridge; Option B: physics), same training data", "",
          f"Training flights: {len(base)} nominal + {sum(len(d) for d in offs)} offset (the {sum(len(d) for d in lats)} flown latency flights "
          f"are not used: with them the residual model's nominal error rose to 27 g). The residual model also sees synthetic actuation-delay copies "
          f"({len(D)} in total); the physics calibration uses the real nominal and offset flights (raw values beyond 2 kg excluded; the latency flights produce such outliers). Test: development seeds 3000-3009 (never trained); the offset "
          "types were trained (new seeds).", "",
          "| h | Test set | Missions | Residual ridge MAE (g) | Physics MAE (g) | Paired diff [95 % CI] |", "|---|---|---|---|---|---|"]
    tests = [("nominal", GM.load("test", "grasp_test")), ("+20 ms actuation latency", GM.load("test", "grasp_robust_lat20")),
             ("sensor noise x2", GM.load("test", "grasp_robust_noise2")), ("thrust errors +-10 %", GM.load("test", "grasp_robust_motor10"))]
    tests += [(f"offset {o}", GM.load("test", f"grasp_off_{o}")) for o in ("side5", "outward", "top")]
    for h in (0.05, 0.10):
        m = out[h]
        for name, Dt in tests:
            if not Dt:
                continue
            k, X, y, vv = finite(Dt, h)
            ph = np.polyval(m["vcal"], vv)
            pr = np.clip(ph + m["rr"].predict(np.column_stack([X, ph])), 0, 1)
            e, eph = np.abs(pr - y), np.abs(np.clip(ph, 0, 1) - y)
            mm, lo, hi = GM.paired_ci(e, eph, np.array([kk[3] for kk in k]))
            md.append(f"| {1000 * h:.0f} ms | {name} | {len(y)} | {1000 * e.mean():.1f} | {1000 * eph.mean():.1f} | {1000 * mm:+.1f} [{1000 * lo:+.1f}, {1000 * hi:+.1f}] |")
    _write("deploy", md)


def options():
    """Option A (residual ridge) vs Option B (physics) in the complete system, reach held until the weighing (experiments.ml_options_dev),
    vs V4 (0.3 kg prior) on the same missions; plus inference cost."""
    import pickle
    import time
    from scipy.stats import binomtest
    M = {"prior03_w": "V4: 0.3 kg prior, then weighing", "optB_phy100": "Option B: physics estimate at 100 ms (reach waits for the weighing)",
         "optA_res100": "Option A: residual ridge at 100 ms (reach waits for the weighing)",
         "optB2_phy100": "Option B': physics estimate, reach kept at the 0.3 kg pose all flight",
         "optA2_res100": "Option A': residual ridge, reach kept at the 0.3 kg pose all flight"}
    M = {k: v for k, v in M.items() if any((H.OUT / "handling_eval").glob(f"ours_{k}_*.npz"))}
    R = {m: _dl(m) for m in M}
    common = sorted(set.intersection(*[set(v) for v in R.values()]))
    md = ["# Option A (residual ridge) vs Option B (physics) in the complete system (development seeds 310-319)", "",
          f"Common missions: {len(common)} (0.1 / 0.2 / 0.4 / 0.5 kg, seven offsets, four winds, both paths). Both estimators trained on the "
          "same flights (`grasp_ml_eval_deploy.md`); the estimate replaces the 0.3 kg prior at 100 ms for thrust, damping and every other "
          "mass use except the payload-aware reach, which keeps the 0.3 kg pose until V4's weighing at 5.6 s (`grasp_ml_eval_massuse.md`). "
          "Delivered = completed, within 1 m, payload acceleration never above 0.5 g for 50 ms (threshold, not a simulated grasp failure).", "",
          "| Configuration | Delivered | Completed | Threshold exceeded | Median tracking (cm) | vs V4: rescued / lost (p) | vs the matching Option B: rescued / lost (p) | In-flight estimate MAE (g) |",
          "|---|---|---|---|---|---|---|---|"]
    for m, lab in M.items():
        X = R[m]
        rm = [X[k]["rmse"] for k in common if np.isfinite(X[k]["rmse"])]
        cmp = []
        for ref in ("prior03_w", "optB2_phy100" if m.startswith("optA2") else "optB_phy100"):
            w = sum(X[k]["d"] and not R[ref][k]["d"] for k in common)
            lo = sum(R[ref][k]["d"] and not X[k]["d"] for k in common)
            cmp.append("-" if m == ref else (f"+{w} / -{lo} ({binomtest(w, w + lo).pvalue:.3g})" if w + lo else "+0 / -0"))
        e = [abs(X[k]["ml_m"] - k[3]) for k in common if np.isfinite(X[k]["ml_m"])]
        md.append(f"| {lab} | {sum(X[k]['d'] for k in common)} | {sum(X[k]['c'] for k in common)} | {sum(X[k]['over'] for k in common)} | "
                  f"{np.median(rm):.1f} | {cmp[0]} | {cmp[1]} | {1000 * np.mean(e):.1f} |" if e else
                  f"| {lab} | {sum(X[k]['d'] for k in common)} | {sum(X[k]['c'] for k in common)} | {sum(X[k]['over'] for k in common)} | "
                  f"{np.median(rm):.1f} | {cmp[0]} | {cmp[1]} | - |")
    md += ["", "## By parcel mass (delivered of missions)", "", "| Configuration | " + " | ".join(f"{l:g} kg" for l in (0.1, 0.2, 0.4, 0.5)) + " |",
           "|---|---|---|---|---|"]
    for m, lab in M.items():
        md.append(f"| {lab} | " + " | ".join(f"{sum(R[m][k]['d'] for k in common if k[3] == l)} of {sum(1 for k in common if k[3] == l)}"
                                           for l in (0.1, 0.2, 0.4, 0.5)) + " |")
    # inference cost on one 100 ms window
    dm = pickle.loads((H.OUT / "grasp_deploy_models.pkl").read_bytes())[0.1]
    D = GM.load("test", "grasp_test")
    A = next(iter(D.values()))
    t0 = time.perf_counter()
    for _ in range(200):
        v = GM.transient_vertical(A, 0.1); p = np.polyval(dm["vcal"], v)
    tp = (time.perf_counter() - t0) / 200
    t0 = time.perf_counter()
    for _ in range(200):
        x = GM.features(A, 0.1); v = GM.transient_vertical(A, 0.1); p = np.polyval(dm["vcal"], v); dm["rr"].predict(np.r_[x, p][None])
    tr = (time.perf_counter() - t0) / 200
    md += ["", f"Inference cost (one estimate, this laptop, Python): physics {1e3 * tp:.2f} ms; residual ridge {1e3 * tr:.2f} ms "
           f"({X.shape[1] if False else len(GM.features(A, 0.1))} features + the physics value; one dot product). Both run once, 100 ms after the grasp."]
    _write("options", md)


def massuse():
    """Which use of the payload mass hurts light parcels (0.1 kg, development seeds 310-319): oracle with damping and/or reach held at
    their 0.3 kg values (experiments.mass_use_dev) vs the oracle and the 0.3 kg prior."""
    from scipy.stats import binomtest
    M = {"prior03_w": "0.3 kg prior, then weighing", "oracle_m": "true mass from the grasp (all uses)",
         "oracle_m_dfix": "true mass, arm damping sized for 0.3 kg", "oracle_m_rfix": "true mass, reach pose for 0.3 kg",
         "oracle_m_drfix": "true mass, damping and reach for 0.3 kg", "ml_ridge100": "learned estimate at 100 ms (all uses)"}
    R = {m: {k: v for k, v in _dl(m).items() if k[3] == 0.1} for m in M}
    common = sorted(set.intersection(*[set(v) for v in R.values() if v]))
    md = ["# Which use of the payload mass hurts light parcels (0.1 kg; development seeds 310-319)", "",
          f"Common missions: {len(common)} (seven offsets, four winds, both paths). 'Threshold exceeded' = payload acceleration above "
          "0.5 g for 50 ms (not a simulated grasp failure). The thrust model and every other use of the mass are unchanged in the "
          "damping / reach rows.", "", "| Setting | Delivered | Threshold exceeded | Completed | vs true mass (all uses): rescued / lost (p) |",
          "|---|---|---|---|---|"]
    for m, lab in M.items():
        if not R[m]:
            md.append(f"| {lab} | not flown | | | |")
            continue
        w = sum(R[m][k]["d"] and not R["oracle_m"][k]["d"] for k in common)
        lo = sum(R["oracle_m"][k]["d"] and not R[m][k]["d"] for k in common)
        md.append(f"| {lab} | {sum(R[m][k]['d'] for k in common)} | {sum(R[m][k]['over'] for k in common)} | {sum(R[m][k]['c'] for k in common)} | "
                  + ("-" if m == "oracle_m" else f"+{w} / -{lo} ({binomtest(w, w + lo).pvalue:.3g})" if w + lo else "+0 / -0") + " |")
    _write("massuse", md)


if __name__ == "__main__":
    {"accuracy": accuracy, "robust": robust, "downstream": downstream, "massuse": massuse, "deploy": deploy, "options": options}[sys.argv[1]]()
# Cups_Y1106
