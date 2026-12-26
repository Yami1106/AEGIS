"""
V4 internal-improvement study: shared definitions (Plots/v4_internal/).

V4 (frozen) = method "ours", config.json settings, experiments.V4_PERT + handling prior03_w. This is exactly the "v4" configuration of
the V4-P study (branch experimental/v4-bounded-posture, v4p_dev.ctrl_spec), whose 130 Stage A missions (seeds 310-314) are reused.
Mission set (W1 Stage A / V4-P Phase 1): seeds 310-314 x line, zigzag x 0.1 / 0.3 / 0.5 kg x {nominal, torque_const, torque_osc,
combined} at gusts x2, plus no-payload missions at gusts x1. Scoring as v4p_dev.load_one (delivery, 1 m distance rule).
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

PLOTS = H.ROOT / "Plots" / "v4_internal"
G = 9.81
SEEDS, TRAJS, LOADS3 = tuple(range(310, 315)), ("line", "zigzag"), (0.1, 0.3, 0.5)
_FWD, _SIDE = np.array([0.812, 0.0, -0.583]), np.array([0.0, 1.0, 0.0])
CONDS = {                                                   # identical to v4p_dev.CONDS / w1_dev.CONDS
    "nominal": (2.0, lambda r: {}),
    "torque_const": (2.0, lambda r: dict(torque_dist=dict(const=0.10))),
    "torque_osc": (2.0, lambda r: dict(torque_dist=dict(amp=0.10, freq=(0.5, 3.0)))),
    "combined": (2.0, lambda r: dict(torque_dist=dict(const=0.06, amp=0.05, freq=(0.5, 3.0)), motor_err=0.10,
                                     payload_com=list(0.03 * (np.cos(r) * _FWD + np.sin(r) * _SIDE)))),
    "nopayload": (1.0, lambda r: dict(parcel_mass=0.0)),
}
PAY_CONDS = ("nominal", "torque_const", "torque_osc", "combined")
PRIOR = dict(E.TIMING_METHODS["prior03_w"]["handling"])
V4 = dict(E.V4_PERT, handling=dict(PRIOR))
V4P_EXP = "v4p/phase1"                                      # the V4-P study's V4 arm (key "v4"), flown on a5c377d code + logging hook


def offset_angle(seed, traj, load):
    return float(np.random.default_rng(H.flight_seed(traj, load, seed) + 555).uniform(0, 2 * np.pi))


def v4_pert(cond, traj, load, seed, pre=None, v4i=None):
    p = dict(V4, **CONDS[cond][1](offset_angle(seed, traj, load)))
    if v4i and "yaw_int" in v4i:                            # the replica heading integral replaces the harness one
        p.pop("yaw_ti", None)
    if v4i and "wind_heading_r" in v4i:                     # the replica wind-aware heading replaces the harness one
        p.pop("wind_heading", None)
    if pre:
        p["v4i_pre"] = dict(pre)
    if v4i:
        p["v4i"] = dict(v4i)
    return p


def jobs(exp, key, conds, seeds=SEEDS, trajs=TRAJS, loads=LOADS3, pre=None, v4i=None):
    cfg = H.load_config()
    p = H.method_params("ours", cfg)
    out = []
    for cn in conds:
        w = CONDS[cn][0]
        for tr in trajs:
            for l in (loads if cn != "nopayload" else (0.1,)):
                for sd in seeds:
                    out.append((exp, "ours", tr, l, sd, w, p, v4_pert(cn, tr, l, sd, pre, v4i), f"_{key}_{cn}"))
    return out


def path_of(exp, key, cn, tr, l, sd):
    return H.OUT / exp / f"{H.stem('ours', tr, l, sd, CONDS[cn][0], f'_{key}_{cn}')}.npz"


def score_file(f, key="", cn="", tr="", l=0.0, sd=0):
    with np.load(f, allow_pickle=False) as z:
        L = z["log"].astype(float)
        ft, bu = float(z["floor_t"]), bool(z["blew_up"])
    r = dict(key=key, cond=cn, traj=tr, load=l, seed=sd)
    if not len(L):
        return dict(r, d=False, c=False, over=False, rmse=np.nan, rmse_all=np.nan, sat=np.nan, reach_end=False, onset=np.nan,
                    fail_t=0.0, peak=np.nan, sus=np.nan, dur=np.nan)
    fail = S.fail_time(L, ft, bu, dist=1.0)
    d = bool(S.delivered(L, ft, bu, dist=1.0))
    e = np.linalg.norm(L[:, 1:4] - L[:, 4:7], axis=1)
    sel = L[:, 0] >= 2.0
    de = np.linalg.norm(L[:, 1:4] - L[-1, 4:7], axis=1)
    out_ = np.nonzero(de > 0.15)[0]
    dur = float(L[out_[-1] + 1, 0]) if len(out_) and out_[-1] + 1 < len(L) else (np.nan if len(out_) else float(L[0, 0]))
    g = np.nan_to_num(L[:, 9]) / G
    over = g > 0.5
    onset, run = np.nan, 0
    for i, o in enumerate(over):
        run = run + 1 if o else 0
        if run >= 5:
            onset = float(L[i - 4, 0])
            break
    # failed flights: tracking error counted as the worst (1 m) after the failure (selection-bias-free RMSE)
    e_all = e.copy()
    if fail is not None:
        e_all[L[:, 0] >= fail] = 1.0
    sus = float(np.max(np.convolve(g, np.ones(5) / 5, mode="valid"))) if len(g) >= 5 else np.nan
    return dict(r, d=d, c=fail is None, over=bool(fail is None and not d), rmse=float(np.sqrt(np.mean(e[sel] ** 2))) * 100 if fail is None else np.nan,
                rmse_all=float(np.sqrt(np.mean(np.r_[e_all[sel], np.ones(max(0, int(round((20.0 - L[-1, 0]) * 100))))] ** 2))) * 100,
                sat=float(np.mean(L[:, 8] > 0.999)) * 100, reach_end=bool(fail is None and np.isfinite(dur)), onset=onset,
                fail_t=np.nan if fail is None else float(fail), peak=float(g.max()), sus=sus, dur=dur)


def table(exp, key, conds=PAY_CONDS, seeds=SEEDS, trajs=TRAJS, loads=LOADS3):
    rows = []
    for cn in conds:
        for tr in trajs:
            for l in (loads if cn != "nopayload" else (0.1,)):
                for sd in seeds:
                    rows.append(score_file(path_of(exp, key, cn, tr, l, sd), key, cn, tr, l, sd))
    return rows


def mcnemar(A, B):
    from scipy.stats import binomtest
    w = sum(b["d"] and not a["d"] for a, b in zip(A, B))
    lo = sum(a["d"] and not b["d"] for a, b in zip(A, B))
    return w, lo, (binomtest(w, w + lo).pvalue if w + lo else 1.0)


def cluster_boot(A, B, n=4000, seed=0, field="d"):
    """Difference B - A of the mean of `field` (pp for booleans), cluster = flight seed (seed, path, load). (estimate, lo, hi)."""
    keys = sorted({(r["seed"], r["traj"], r["load"]) for r in A})
    ix = {k: i for i, k in enumerate(keys)}
    ds, cs = np.zeros(len(keys)), np.zeros(len(keys))
    for a, b in zip(A, B):
        i = ix[(a["seed"], a["traj"], a["load"])]
        ds[i] += float(b[field]) - float(a[field])
        cs[i] += 1
    r = np.random.default_rng(seed)
    bs = [100 * ds[p].sum() / cs[p].sum() for p in (r.choice(len(keys), len(keys)) for _ in range(n))]
    return 100 * ds.sum() / cs.sum(), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def holm(ps):
    idx, m, out, run = np.argsort(ps), len(ps), [0.0] * len(ps), 0.0
    for i, j in enumerate(idx):
        run = max(run, min(1.0, (m - i) * ps[j]))
        out[j] = run
    return out


def fly_env(cond, traj, load, seed, pre=None, v4i=None, until=None):
    """Build and step a V4 environment in-process (diagnostics); returns (env, harness-style output dict)."""
    import time
    H._restore_globals()
    cfg = H.load_config()
    p = H.method_params("ours", cfg)
    w = CONDS[cond][0]
    pert = v4_pert(cond, traj, load, seed, pre, v4i)
    t0 = time.time()
    out = H.fly("ours", traj, load, seed, w, p, dict(pert, **({"stop_at": until} if until else {})))
    out["wall_s"] = time.time() - t0
    return out
# Cups_Y1106
