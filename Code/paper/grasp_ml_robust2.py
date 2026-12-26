"""
Mass-estimator robustness study, part 2 (development data only): why +20 ms latency and outward parcel offsets degrade the estimate,
and whether timestamp alignment, latency-aware training and offset-aware training fix it. Residual ridge vs the physics estimate,
both fitted on the same training data and given the same alignment ("equally informed").

    python Code/paper/grasp_ml_robust2.py   -> Plots/benchmark/grasp_ml_robustness2.md

Logged columns (grasp_ml.attach_logger): t, q(4), qd(4), tau_cmd(4), q_ref(4), w(3), v(3), gravity direction (2), thrust cmd, moment
cmd(3), m_hat, raw weighing. Measured channels (estimated state, which carries the sensing latency): q, qd, w, v, gravity direction.
Commands and references are computed by the controller at the logged time.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import compute_profile as CP  # noqa: E402

CP.limit_threads()
CP.below_normal()
import numpy as np  # noqa: E402

import grasp_ml as GM  # noqa: E402
import harness as H  # noqa: E402

MEAS = list(range(1, 9)) + list(range(17, 25))           # measured channels (estimated state)
CMD = list(range(25, 29))                                 # rotor commands: thrust and moments (the harness 'latency_ms' delays these)


def shift(A, d, cols=MEAS):
    """Channels `cols` shifted in time by d s (d > 0: the logged value at t becomes the value at t - d)."""
    B = A.copy()
    t = A[:, 0]
    for c in cols:
        B[:, c] = np.interp(t - d, t, A[:, c])
    return B


def D_shift(D, d, cols=MEAS):
    return {k: shift(v, d, cols) for k, v in D.items()}


def merge(*Ds, tags=None):
    out = {}
    for i, D in enumerate(Ds):
        for k, v in D.items():
            out[(f"{i}:{k[0]}",) + tuple(k[1:])] = v
    return out


DROPPED = {}


def fit(Dtr, h):
    ktr, Xtr, ytr = GM.matrix(Dtr, h)
    vtr = np.array([GM.transient_vertical(Dtr[k], h) for k in ktr])
    ok = np.isfinite(vtr) & np.all(np.isfinite(Xtr), axis=1)        # flights whose transient could not be computed (diverged) are dropped
    DROPPED[len(DROPPED)] = int((~ok).sum())
    ktr, Xtr, ytr, vtr = [ktr[i] for i in np.nonzero(ok)[0]], Xtr[ok], ytr[ok], vtr[ok]
    g = np.array([k[3] for k in ktr])
    keep = np.abs(vtr) < 2.0                               # physically impossible raw values (> 2 kg; diverged latency flights) excluded
    vcal = np.polyfit(vtr[keep], ytr[keep], 1)
    ptr = np.polyval(vcal, vtr)
    rr, _ = GM.ridge_cv(np.column_stack([Xtr, ptr]), ytr - ptr, g)

    def predict(D):
        k, X, y = GM.matrix(D, h)
        v = np.array([GM.transient_vertical(D[kk], h) for kk in k])
        ok = np.isfinite(v) & np.all(np.isfinite(X), axis=1)
        k, X, y, v = [k[i] for i in np.nonzero(ok)[0]], X[ok], y[ok], v[ok]
        p = np.polyval(vcal, v)
        return y, np.clip(p + rr.predict(np.column_stack([X, p])), 0, 1), np.clip(p, 0, 1), np.array([kk[3] for kk in k])
    return predict


def row(train, test, pred, Dte):
    y, p, ph, sd = pred(Dte)
    e, eph = np.abs(p - y), np.abs(ph - y)
    m, lo, hi = GM.paired_ci(e, eph, sd)
    return f"| {train} | {test} | {len(y)} | {1000 * e.mean():.1f} | {1000 * eph.mean():.1f} | {1000 * m:+.1f} [{1000 * lo:+.1f}, {1000 * hi:+.1f}] |"


def main():
    tr = GM.load("train30", "grasp_train")
    te = GM.load("test", "grasp_test")
    te_lat = GM.load("test", "grasp_robust_lat20")
    lat = {ms: GM.load("train30", f"grasp_aug_lat{ms}") for ms in (10, 20, 30)}
    lat = {k: {kk: vv for kk, vv in v.items()} for k, v in lat.items()}
    for ms in lat:                                       # the latency sets use the 10-seed training subset
        if not lat[ms]:
            lat[ms] = {}
    offs = {o: GM.load("train30", f"grasp_aug_off_{o}") for o in ("side5", "outward", "top")}
    te_off = {o: GM.load("test", f"grasp_off_{o}") for o in ("side5", "outward", "top")}
    head = ["| Training (both estimators) | Test | Missions | Residual ridge MAE (g) | Physics MAE (g) | Paired diff [95 % CI] |", "|---|---|---|---|---|---|"]
    md = ["# Mass estimator robustness, part 2: latency and parcel offsets (development data)", "",
          "Residual ridge and the physics (vertical-dynamics) estimate are fitted on the same training data and receive the same "
          "timestamp alignment. Training: seeds 2000-2029 nominal (840 missions) unless stated; latency and offset training sets are "
          "seeds 2000-2009. Test: seeds 3000-3009 (never trained).", ""]
    for h in (0.05, 0.10):
        md += [f"## Horizon {1000 * h:.0f} ms", "", "### Latency (+20 ms rotor-command delay on the test flights; the harness latency_ms delays thrust and moments, not sensing)", ""] + head
        P0 = fit(tr, h)
        md.append(row("nominal", "nominal test", P0, te))
        md.append(row("nominal", "+20 ms, raw", P0, te_lat))
        md.append(row("nominal", "+20 ms, aligned (measured channels advanced 20 ms)", P0, D_shift(te_lat, -0.02)))
        md.append(row("nominal", "+20 ms, aligned (rotor commands delayed 20 ms to when they act)", P0, D_shift(te_lat, 0.02, CMD)))
        Psyn = fit(merge(tr, D_shift(tr, 0.01), D_shift(tr, 0.02), D_shift(tr, 0.03)), h)
        md.append(row("nominal + synthetic sensing delays 10/20/30 ms", "+20 ms, raw", Psyn, te_lat))
        md.append(row("nominal + synthetic sensing delays 10/20/30 ms", "nominal test", Psyn, te))
        Pcs = fit(merge(tr, D_shift(tr, -0.01, CMD), D_shift(tr, -0.02, CMD), D_shift(tr, -0.03, CMD)), h)
        md.append(row("nominal + synthetic actuation delays 10/20/30 ms", "+20 ms, raw", Pcs, te_lat))
        md.append(row("nominal + synthetic actuation delays 10/20/30 ms", "nominal test", Pcs, te))
        if all(lat.values()):
            Plat = fit(merge(tr, *lat.values()), h)
            md.append(row("nominal + flown latency 10/20/30 ms", "+20 ms, raw", Plat, te_lat))
            md.append(row("nominal + flown latency 10/20/30 ms", "nominal test", Plat, te))
        md += ["", "### Parcel offsets (test flights with the parcel off-centre)", ""] + head
        for o, Dte in te_off.items():
            if Dte:
                md.append(row("nominal (centred only)", f"offset {o}", P0, Dte))
        if all(offs.values()):
            for o in offs:                               # leave one offset type out
                P = fit(merge(tr, *[offs[x] for x in offs if x != o]), h)
                md.append(row(f"nominal + {', '.join(x for x in offs if x != o)}", f"offset {o} (type never trained)", P, te_off[o]))
            Pall = fit(merge(tr, *offs.values()), h)
            for o, Dte in te_off.items():
                md.append(row("nominal + all three offsets", f"offset {o} (type trained, new seeds)", Pall, Dte))
            md.append(row("nominal + all three offsets", "nominal test", Pall, te))
        md.append("")
    md.append(f"Training missions dropped because their transient was not finite (diverged flights): {sum(DROPPED.values())} over all fits.")
    (H.ROOT / "Plots" / "benchmark" / "grasp_ml_robustness2.md").write_text("\n".join(md) + "\n<!-- Cups_Y1106 -->\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
# Cups_Y1106
