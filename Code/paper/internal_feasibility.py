"""
Feasibility of the moving-internal-mass parcel (internal_payload.py) before any RL.

    python Code/paper/internal_feasibility.py fit      # estimator from training seeds 2000-2019 -> ../Capstone_local_files/paper/internal/estimator.npz
    python Code/paper/internal_feasibility.py report   # development seeds 310-319 -> Plots/benchmark/internal_feasibility.md

Scores. Delivered = the existing rule (finished, no floor, never > 1 m from the path, no 0.5 g gripper load for 50 ms). Intact = the
contents never hit a wall faster than 0.2 m/s (internal_payload.V_IMPACT, fixed before any flight). Success = delivered and intact.
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import experiments as X  # noqa: E402
import harness as H  # noqa: E402
import internal_payload as IP  # noqa: E402
import score as S  # noqa: E402

T_GRAB = 5.0
NW = IP.Features.N


def _flights(exp, mk, seeds):
    cfg = H.load_config()
    for w in (1.0, 2.0):
        for tr in cfg["trajs"]:
            for l in (0.3, 0.5):
                for sd in seeds:
                    z = np.load(H.OUT / exp / f"{H.stem('ours', tr, l, sd, w, '_' + mk)}.npz", allow_pickle=False)
                    yield (w, tr, l, sd), z


def windows(IL):
    """Feature windows (the estimator's input) and hidden targets (x, y, vx, vy) from one flight's 100 Hz internal log."""
    F, Y = IL[:, 5:17], IL[:, 1:5]
    idx = [i for i in range(NW - 1, len(IL)) if IL[i, 0] >= T_GRAB + 0.2]
    if not idx:
        return np.zeros((0, NW * 12)), np.zeros((0, 4))
    return np.stack([F[i - NW + 1:i + 1].reshape(-1) for i in idx]), Y[idx]


def fit(lam=1.0):
    Xs, Ys = [], []
    for _, z in _flights("internal/train", "level", range(2000, 2020)):
        if "internal_log" in z.files and len(z["internal_log"]):
            a, b = windows(z["internal_log"].astype(float))
            Xs.append(a); Ys.append(b)
    Xa, Ya = np.concatenate(Xs), np.concatenate(Ys)
    mu, sd = Xa.mean(0), Xa.std(0) + 1e-9
    Z = (Xa - mu) / sd
    A = np.column_stack([Z, np.ones(len(Z))])
    R = lam * np.eye(A.shape[1]); R[-1, -1] = 0.0
    W = np.linalg.solve(A.T @ A + R, A.T @ Ya)
    out = Path(X.EST_PATH)
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez(out, W=W, mu=mu, sd=sd)
    print(f"fitted on {len(Za := Z)} windows from training seeds 2000-2019 -> {out}")
    return W, mu, sd


def r2_dev():
    est = IP.Estimator(X.EST_PATH)
    P, Y = [], []
    for _, z in _flights("internal/dev", "level", range(310, 320)):
        a, b = windows(z["internal_log"].astype(float))
        if len(a):
            P.append(np.array([np.concatenate(est(w)) for w in a])); Y.append(b)
    P, Y = np.concatenate(P), np.concatenate(Y)
    r2 = 1 - ((P - Y) ** 2).sum(0) / ((Y - Y.mean(0)) ** 2).sum(0)
    return r2, np.sqrt(((P - Y) ** 2).mean(0)), Y.std(0)


def score(mk):
    R = {}
    for k, z in _flights("internal/dev", mk, range(310, 320)):
        L = z["log"].astype(float)
        ft, bu = float(z["floor_t"]), bool(z["blew_up"])
        f = S.fail_time(L, ft, bu, dist=1.0)
        d = bool(S.delivered(L, ft, bu, dist=1.0))
        if "internal" in z.files:
            it = json.loads(str(z["internal"]))
            IL = z["internal_log"].astype(float)
            sel = IL[:, 0] >= T_GRAB + 0.5 if len(IL) else np.zeros(0, bool)
            rms = float(np.sqrt(np.mean(IL[sel, 1] ** 2 + IL[sel, 2] ** 2))) if sel.any() else np.nan
            wall = float(np.mean(np.abs(IL[sel, 1:3]).max(1) >= IP.TRAVEL - 5e-4)) if sel.any() else np.nan
            imp, vmax = it["impacts"], max(it["impact_v"] or [0.0])
            par = (it["frac"], it["f"], it["zeta"])
        else:
            rms = wall = vmax = np.nan
            imp, par = 0, None
        R[k] = dict(c=f is None, d=d, intact=imp == 0, ok=d and imp == 0, imp=imp, vmax=vmax, rms=rms, wall=wall,
                    track=S.tracking(L) if f is None else np.nan, par=par)
    return R


LABEL = {"rigid": "rigid parcel, same mass (reference: no internal dynamics)", "tilted": "V4's carrying pose (box tilts with the arm)",
         "level": "fixed configuration: box kept level", "zvd": "level + ZVD input shaping at 2.45 Hz (conventional)",
         "or_kd3": "level + active damping told the true contents state, kd 3 (reference)",
         "or_kd6": "level + active damping told the true contents state, kd 6 (reference)",
         "or_kd12": "level + active damping told the true contents state, kd 12 (reference)",
         "mb_kd6": "level + model-based active damping from the onboard estimator, kd 6",
         "tilted_ld": "weakly damped contents (0.005-0.03): V4's carrying pose", "level_ld": "weakly damped: box kept level",
         "zvd_ld": "weakly damped: level + ZVD input shaping", "or_kd6_ld": "weakly damped: level + active damping told the true state"}


def report(methods=None):
    import os
    ms = methods or os.environ.get("INTERNAL_METHODS", "rigid,tilted,level,zvd,or_kd3,or_kd6,or_kd12").split(",")
    md = ["# Parcel with a moving internal mass: feasibility before RL (development seeds 310-319)", "",
          "V4 frozen. 80 missions per method: both paths x parcels 0.3 and 0.5 kg x gusts x1 and x2 x 10 seeds; per mission the contents "
          f"are drawn: moving share {IP.FRAC[0]}-{IP.FRAC[1]} of the parcel, natural frequency {IP.FREQ[0]}-{IP.FREQ[1]} Hz, damping "
          f"ratio {IP.ZETA[0]}-{IP.ZETA[1]}, walls at +-{100 * IP.TRAVEL:.0f} cm. Intact = no wall impact faster than {IP.V_IMPACT} m/s.", ""]
    try:
        r2, rmse, sdv = r2_dev()
        md += ["## Can the contents' motion be inferred from onboard sensors?", "",
               "Linear estimator on a 0.2 s window of arm encoder errors, encoder speeds, gyro and gripper accelerometer; fitted on training "
               "seeds 2000-2019, scored on the development flights (level carrying):", "",
               "| | x (in-plane) | y (sideways) | x speed | y speed |", "|---|---|---|---|---|",
               "| R^2 | " + " | ".join(f"{v:.2f}" for v in r2) + " |",
               "| RMS error / RMS signal | " + " | ".join(f"{100 * a:.1f} / {100 * b:.1f} {'cm' if i < 2 else 'cm/s'}" for i, (a, b) in enumerate(zip(rmse, sdv))) + " |", ""]
    except Exception as e:                                 # estimator not fitted yet
        md += [f"(estimator not available: {e})", ""]
    md += ["## Methods", "", "| Method | Delivered | Intact | Delivered and intact | Wall impacts per mission | Fastest impact, median (m/s) | "
           "Contents displacement RMS, median (cm) | Time at a wall | Tracking median (cm) |", "|---|---|---|---|---|---|---|---|---|"]
    RR = {}
    for mk in ms:
        try:
            R = RR[mk] = score(mk)
        except FileNotFoundError:
            continue
        n = len(R)
        md.append(f"| {LABEL[mk]} | {sum(r['d'] for r in R.values())} | {sum(r['intact'] for r in R.values())} | "
                  f"**{sum(r['ok'] for r in R.values())}** of {n} | {np.mean([r['imp'] for r in R.values()]):.1f} | "
                  f"{np.nanmedian([r['vmax'] for r in R.values()]):.2f} | {100 * np.nanmedian([r['rms'] for r in R.values()]):.1f} | "
                  f"{100 * np.nanmean([r['wall'] for r in R.values()]):.0f} % | {np.nanmedian([r['track'] for r in R.values()]):.1f} |")
    md += ["", "Delivered and intact by condition:", "", "| Condition | " + " | ".join(RR) + " |", "|---|" + "---|" * len(RR)]
    for name, f in (("gusts x1", lambda k: k[0] == 1.0), ("gusts x2", lambda k: k[0] == 2.0), ("line", lambda k: k[1] == "line"),
                    ("zigzag", lambda k: k[1] == "zigzag"), ("0.3 kg", lambda k: k[2] == 0.3), ("0.5 kg", lambda k: k[2] == 0.5)):
        md.append(f"| {name} | " + " | ".join(str(sum(r["ok"] for k, r in R.items() if f(k))) for R in RR.values()) + " |")
    if "level" in RR:
        md += ["", "Level carrying, by contents frequency (delivered and intact / missions):", "", "| Natural frequency | " + " | ".join(RR) + " |",
               "|---|" + "---|" * len(RR)]
        for lo, hi in ((1.5, 2.0), (2.0, 2.5), (2.5, 3.0), (3.0, 4.0)):
            ks = [k for k, r in RR["level"].items() if r["par"] and lo <= r["par"][1] < hi]
            md.append(f"| {lo}-{hi} Hz | " + " | ".join(f"{sum(R[k]['ok'] for k in ks)}/{len(ks)}" for R in RR.values()) + " |")
    path = H.ROOT / "Plots" / "benchmark" / "internal_feasibility.md"
    path.write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    return RR


if __name__ == "__main__":
    {"fit": fit, "report": report}[sys.argv[1]]()
# Cups_Y1106
