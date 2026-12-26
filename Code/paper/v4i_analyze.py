"""
V4 internal-improvement study: analysis of instrumented flights (v4i_hooks "instr" logs). Analysis only.

    python Code/paper/v4i_analyze.py momentum     # Phase 2: planned vs realised arm momentum (seeds 305-309)
    python Code/paper/v4i_analyze.py spectrum     # Phase 3: 4.5-5 rad/s band in body rates and moment terms
    python Code/paper/v4i_analyze.py probe        # Phase 3: hover pulse responses (frequency, damping) per intervention
    python Code/paper/v4i_analyze.py accel        # Phase 6: payload-point acceleration decomposition vs the scoring signal
    python Code/paper/v4i_analyze.py failures     # Phase 13: first failure event per failed Stage A mission
Outputs: Plots/v4_internal/*.json / *.md fragments / *.png
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v4i_common as C  # noqa: E402
import v4i_diag as D  # noqa: E402

H, G = C.H, 9.81
DT = 0.002
OUTD = C.PLOTS


def load_instr(f):
    z = np.load(f, allow_pickle=False)
    cols = [str(c) for c in z["v4i_cols"]]
    A = z["v4i_log"]
    return {c: A[:, i] for i, c in enumerate(cols)}, z


def V(X, *names):
    return np.column_stack([X[n] for n in names])


def quat_R(q):
    w, x, y, z = q.T
    R = np.empty((len(q), 3, 3))
    R[:, 0, 0] = 1 - 2 * (y * y + z * z); R[:, 0, 1] = 2 * (x * y - w * z); R[:, 0, 2] = 2 * (x * z + w * y)
    R[:, 1, 0] = 2 * (x * y + w * z); R[:, 1, 1] = 1 - 2 * (x * x + z * z); R[:, 1, 2] = 2 * (y * z - w * x)
    R[:, 2, 0] = 2 * (x * z - w * y); R[:, 2, 1] = 2 * (y * z + w * x); R[:, 2, 2] = 1 - 2 * (x * x + y * y)
    return R


def lp(x, fc, dt=DT):
    """zero-phase 2nd-order Butterworth (analysis only)."""
    from scipy.signal import butter, filtfilt
    b, a = butter(2, fc / (0.5 / dt))
    return filtfilt(b, a, x, axis=0)


def ddt(x, dt=DT):
    return np.gradient(x, dt, axis=0)


def xcorr_lag(a, b, dt=DT, maxlag=0.3):
    """lag (s) of b relative to a that maximises the correlation (positive: b lags a), and the gain |b|/|a| at that lag."""
    a, b = a - a.mean(), b - b.mean()
    n = int(maxlag / dt)
    best = (-np.inf, 0)
    for k in range(-n, n + 1):
        if k >= 0:
            c = float(a[:len(a) - k] @ b[k:])
        else:
            c = float(a[-k:] @ b[:len(b) + k])
        if c > best[0]:
            best = (c, k)
    k = best[1]
    aa, bb = (a[:len(a) - k], b[k:]) if k >= 0 else (a[-k:], b[:len(b) + k])
    g = float(aa @ bb / max(aa @ aa, 1e-12))
    return k * dt, g


def band_frac(x, lo=3.5 / (2 * np.pi), hi=6.0 / (2 * np.pi), dt=DT, fmax=5.0):
    """share of the signal's power (detrended, 0.1-fmax Hz) inside [lo, hi] Hz; returns (share, peak frequency rad/s)."""
    from scipy.signal import welch
    f, P = welch(x - np.mean(x), fs=1 / dt, nperseg=min(len(x), 2048))
    sel = (f >= 0.1) & (f <= fmax)
    band = (f >= lo) & (f <= hi)
    tot = P[sel].sum()
    pk = f[sel][np.argmax(P[sel])] * 2 * np.pi if sel.any() else np.nan
    return float(P[band].sum() / tot) if tot > 0 else np.nan, float(pk)


# ------------------------------------------------------------------ Phase 2
def momentum():
    rows = []
    for cn in ("nominal", "torque_osc"):
        for tr in C.TRAJS:
            for l in C.LOADS3:
                for sd in D.DIAG_SEEDS:
                    f = C.path_of("v4i/diag", "v4", cn, tr, l, sd)
                    if not f.exists():
                        continue
                    X, z = load_instr(f)
                    t = X["t"]
                    end = t[-1]
                    r = dict(cond=cn, traj=tr, load=l, seed=sd, t_end=float(end))
                    # arm tracking (true vs reference), carrying phase 6.5 s .. end, per joint
                    w = (t >= 6.5) & (t <= min(end, 19.5))
                    if w.sum() < 1000:
                        rows.append(r); continue
                    for j in (1, 2, 3):
                        q, qr = X[f"q{j + 1}"][w], X[f"qr{j + 1}"][w]
                        lag, g = xcorr_lag(qr, q)
                        r[f"j{j}_rms_mrad"] = float(np.sqrt(np.mean((q - qr - np.mean(q - qr)) ** 2))) * 1e3
                        r[f"j{j}_bias_mrad"] = float(np.mean(q - qr)) * 1e3
                        r[f"j{j}_lag_ms"], r[f"j{j}_gain"] = lag * 1e3, g
                    R = quat_R(V(X, "qw", "qx", "qy", "qz"))
                    Hp, Ht, He = V(X, "Hp_x", "Hp_y", "Hp_z"), V(X, "Ht_x", "Ht_y", "Ht_z"), V(X, "He_x", "He_y", "He_z")
                    # body-frame arm momentum and its derivative (what the feed-forward adds: R^T dH/dt incl. the transport term)
                    hb_p = np.einsum("nji,nj->ni", R, Hp)
                    hb_t = np.einsum("nji,nj->ni", R, Ht)
                    Mh = V(X, "Mh_x", "Mh_y", "Mh_z")                                 # as applied (planned source)
                    Mh_true = np.einsum("nji,nj->ni", R, ddt(lp(Ht, 20.0)))           # ideal: R^T dH_true/dt (smoothed, non-causal)
                    Mh_plan = np.einsum("nji,nj->ni", R, ddt(lp(Hp, 20.0)))
                    for k, ax in ((0, "x"), (1, "y")):
                        a, b = Mh_true[w, k], Mh[w, k]
                        lag, g = xcorr_lag(lp(Mh_plan[w, k], 10.0), lp(a, 10.0))
                        r[f"Mh{ax}_true_rms"] = float(np.sqrt(np.mean(a ** 2)))
                        r[f"Mh{ax}_applied_rms"] = float(np.sqrt(np.mean(b ** 2)))
                        r[f"Mh{ax}_err_rms"] = float(np.sqrt(np.mean((lp(b, 10.0) - lp(a, 10.0)) ** 2)))
                        r[f"Mh{ax}_off_err_rms"] = float(np.sqrt(np.mean(lp(a, 10.0) ** 2)))       # error if the term were off
                        r[f"Mh{ax}_lag_ms"], r[f"Mh{ax}_gain"] = lag * 1e3, g
                        r[f"h{ax}_plan_true_ratio"] = float(np.std(hb_p[w, k]) / max(np.std(hb_t[w, k]), 1e-12))
                        r[f"Mh{ax}_band_true"], _ = band_frac(Mh_true[w, k])
                    Mj = V(X, "Mj_x", "Mj_y", "Mj_z")
                    r["Mj_rms"] = float(np.sqrt(np.mean(Mj[w, :2] ** 2)))
                    r["Mg_rms"] = float(np.sqrt(np.mean(V(X, "Mg_x", "Mg_y")[w] ** 2)))
                    # reach transition window (5.55-7.0 s)
                    rw = (t >= 5.55) & (t <= 7.0)
                    if rw.sum() > 100:
                        a, b = Mh_true[rw, 1], Mh[rw, 1]
                        r["rt_Mhy_true_peak"] = float(np.max(np.abs(lp(a, 10.0))))
                        r["rt_Mhy_applied_peak"] = float(np.max(np.abs(lp(b, 10.0))))
                        r["rt_Mhy_err_rms"] = float(np.sqrt(np.mean((lp(b, 10.0) - lp(a, 10.0)) ** 2)))
                        r["rt_Mhy_off_err_rms"] = float(np.sqrt(np.mean(lp(a, 10.0) ** 2)))
                        lag, g = xcorr_lag(lp(Mh_plan[rw, 1], 10.0), lp(a, 10.0))
                        r["rt_lag_ms"], r["rt_gain"] = lag * 1e3, g
                    mc = X["mc_on"]
                    r["mc_dropouts_per_s"] = float(np.sum(mc[t > 1.0] == 0) / max(end - 1.0, 1e-9))
                    rows.append(r)
    OUTD.mkdir(parents=True, exist_ok=True)
    (OUTD / "phase2_momentum.json").write_text(json.dumps(rows, indent=1))
    keys = [k for k in rows[0] if k not in ("cond", "traj", "load", "seed")] if rows else []
    print(f"{len(rows)} missions")
    for l in C.LOADS3:
        sel = [r for r in rows if r["load"] == l and "j1_rms_mrad" in r]
        if not sel:
            continue
        print(f"--- load {l} ({len(sel)})")
        for k in keys:
            v = [r[k] for r in sel if k in r and np.isfinite(r[k])]
            if v:
                print(f"  {k:24s} median {np.median(v):9.4f}  [{np.percentile(v, 10):9.4f}, {np.percentile(v, 90):9.4f}]")


# ------------------------------------------------------------------ Phase 3 (missions)
def spectrum(exp="v4i/diag", keys=("v4", "mc_off", "mc_est", "mc_pred")):
    out = []
    for key in keys:
        for cn in ("nominal", "torque_osc"):
            for tr in C.TRAJS:
                for l in C.LOADS3:
                    for sd in D.DIAG_SEEDS:
                        f = C.path_of(exp, key, cn, tr, l, sd)
                        if not f.exists():
                            continue
                        X, z = load_instr(f)
                        t = X["t"]
                        w = (t >= 6.5) & (t <= min(t[-1], 19.5))
                        if w.sum() < 2000:
                            continue
                        r = dict(key=key, cond=cn, traj=tr, load=l, seed=sd)
                        for nm in ("wx", "wy", "Mfin_x", "Mfin_y", "Mg_x", "Mg_y", "Mh_x", "Mh_y", "Fh_x", "Fh_y", "q2", "q3"):
                            r[nm + "_band"], r[nm + "_pk"] = band_frac(X[nm][w])
                        r["wy_rms"] = float(np.std(X["wy"][w]))
                        r["wx_rms"] = float(np.std(X["wx"][w]))
                        out.append(r)
    (OUTD / "phase3_spectrum.json").write_text(json.dumps(out, indent=1))
    for key in keys:
        for l in C.LOADS3:
            sel = [r for r in out if r["key"] == key and r["load"] == l]
            if sel:
                print(key, l, len(sel), " ".join(f"{nm}:{np.median([r[nm] for r in sel]):.3f}" for nm in
                                                ("wy_band", "wy_pk", "wx_band", "Mh_y_band", "Mg_y_band", "Fh_x_band", "q2_band", "wy_rms", "wx_rms")))


# ------------------------------------------------------------------ Phase 3 (probes)
def fit_modes(t, y, t0, T=2.5, order=8):
    """damped modes of a pulse response y (t >= t0): Prony (least-squares linear prediction) at 100 Hz on [t0 + 0.02, t0 + T]; returns
    the modes sorted by energy as [(omega_d rad/s, zeta, amplitude)]."""
    w = (t >= t0 + 0.02) & (t <= t0 + T)
    yy = y[w][::5]
    dt = 5 * DT
    p = order
    if len(yy) < 3 * p:
        return []
    Am = np.column_stack([yy[p - k - 1:len(yy) - k - 1] for k in range(p)])
    c = np.linalg.lstsq(Am, yy[p:], rcond=None)[0]
    roots = np.roots(np.r_[1.0, -c]).astype(complex)
    roots = roots[np.abs(roots) > 1e-6]
    s = np.log(roots) / dt
    s = s[(np.imag(s) > 0.3) & (np.imag(s) < 60)]
    if not len(s):
        return []
    n = np.arange(len(yy)) * dt
    Bm = np.column_stack([np.exp(si.real * n) * np.cos(si.imag * n) for si in s] + [np.exp(si.real * n) * np.sin(si.imag * n) for si in s])
    amp = np.linalg.lstsq(Bm, yy, rcond=None)[0]
    m = len(s)
    E = []
    for i, si in enumerate(s):
        a = float(np.hypot(amp[i], amp[m + i]))
        decay = -si.real
        energy = a ** 2 / max(2 * decay, 1e-3) if decay > 0 else a ** 2 * T
        E.append((float(si.imag), float(-si.real / abs(si)), a, energy))
    E.sort(key=lambda e: -e[3])
    return [e[:3] for e in E]


def probe():
    res = []
    for vk in D.PROBE_VARIANTS:
        for pk, pr in D.PROBES.items():
            if pk == "none":
                continue
            for cn, loads in (("calm", (0.1, 0.3, 0.5)), ("calm_nopay", (0.1,))):
                for l in loads:
                    f = H.OUT / "v4i/probe" / f"{H.stem('ours', 'line', l, 305, 0.0, f'_{vk}_{pk}_{cn}')}.npz"
                    g = H.OUT / "v4i/probe" / f"{H.stem('ours', 'line', l, 305, 0.0, f'_{vk}_none_{cn}')}.npz"
                    if not (f.exists() and g.exists()):
                        continue
                    X, z = load_instr(f)
                    Y, _ = load_instr(g)
                    n = min(len(X["t"]), len(Y["t"]))
                    t = X["t"][:n]
                    ax = "wy" if pk == "pitch" else "wx"
                    y = X[ax][:n] - Y[ax][:n]
                    t0 = pr["t"] + pr["dur"]
                    if n == 0 or t[-1] < t0 + 2.6 or len(Y["t"]) < len(X["t"]) - 5:
                        res.append(dict(variant=vk, probe=pk, load=0.0 if cn == "calm_nopay" else l, crashed=True,
                                        t_end=float(X["t"][-1]) if len(X["t"]) else 0.0, t_end_twin=float(Y["t"][-1]) if len(Y["t"]) else 0.0))
                        continue
                    modes = fit_modes(t, y, t0)
                    hand = V(X, "hx", "hy", "hz")[:n] - V(Y, "hx", "hy", "hz")[:n]
                    ah = np.linalg.norm(ddt(ddt(lp(hand, 25.0))), axis=1) / G
                    w = (t >= pr["t"]) & (t <= pr["t"] + 3.0)
                    q2 = X["q2"][:n] - Y["q2"][:n]
                    mq = fit_modes(t, q2, t0)
                    r = dict(variant=vk, probe=pk, load=0.0 if cn == "calm_nopay" else l, peak_rate=float(np.max(np.abs(y[w]))),
                             hand_peak_g=float(np.max(ah[w])), rate_after1s=float(np.sqrt(np.mean(y[(t >= t0 + 1.0) & (t <= t0 + 2.5)] ** 2))),
                             modes=modes[:3], shoulder_modes=mq[:2])
                    res.append(r)
    (OUTD / "phase3_probe.json").write_text(json.dumps(res, indent=1))
    print(f"{'variant':12s} {'probe':6s} load  peak   rms>1s   hand_g | modes (wd rad/s, zeta, amp) ...")
    for r in res:
        if r.get("crashed"):
            print(f"{r['variant']:12s} {r['probe']:6s} {r['load']:.1f}  CRASHED/short (t_end {r['t_end']:.2f}, twin {r['t_end_twin']:.2f})")
            continue
        ms = "  ".join(f"({m[0]:5.2f},{m[1]:.2f},{m[2]:.3f})" for m in r["modes"])
        print(f"{r['variant']:12s} {r['probe']:6s} {r['load']:.1f}  {r['peak_rate']:.3f}  {r['rate_after1s']:.4f}  {r['hand_peak_g']:.3f} | {ms}")


# ------------------------------------------------------------------ Phase 6
def score_kernel(a, k=5):
    """the scoring operator on an acceleration series sampled at 500 Hz: second difference of position over 5 steps / (5 dt)^2 equals the
    convolution of the acceleration with a triangular kernel of half-width 5 steps (normalised)."""
    ker = np.r_[np.arange(1, k + 1), np.arange(k - 1, 0, -1)].astype(float)
    ker /= ker.sum()
    return np.apply_along_axis(lambda x: np.convolve(x, ker, mode="same"), 0, a)


def accel(exp="v4i/fail", key="v4"):
    res = []
    for cn in C.PAY_CONDS:
        for tr in C.TRAJS:
            for l in C.LOADS3:
                for sd in C.SEEDS:
                    f = C.path_of(exp, key, cn, tr, l, sd)
                    if not f.exists():
                        continue
                    X, z = load_instr(f)
                    t = X["t"]
                    p = V(X, "px", "py", "pz")
                    R = quat_R(V(X, "qw", "qx", "qy", "qz"))
                    wb = V(X, "wx", "wy", "wz")                     # MuJoCo free joint: body-frame angular velocity
                    rb = V(X, "rbx", "rby", "rbz")
                    hand = V(X, "hx", "hy", "hz")
                    a_tot = ddt(ddt(hand))
                    a_b = ddt(ddt(p))
                    al = ddt(wb)
                    rd, rdd = ddt(rb), ddt(ddt(rb))
                    rot = lambda v: np.einsum("nij,nj->ni", R, v)  # noqa: E731
                    T = {"body": a_b, "euler": rot(np.cross(al, rb)), "centripetal": rot(np.cross(wb, np.cross(wb, rb))),
                         "coriolis": rot(2 * np.cross(wb, rd)), "relative": rot(rdd)}
                    S = sum(T.values())
                    w = (t >= 5.1) & (t <= t[-1] - 0.05)
                    if w.sum() < 100:
                        continue
                    a_sc = score_kernel(a_tot)[w]
                    Ts = {k: score_kernel(v)[w] for k, v in T.items()}
                    resid = np.linalg.norm(score_kernel(S)[w] - a_sc, axis=1)
                    mag = np.linalg.norm(a_sc, axis=1)
                    # stored score signal (100 Hz, second difference of the hand CoM over 0.01 s)
                    L = z["log"]
                    r = dict(cond=cn, traj=tr, load=l, seed=sd, resid_rms=float(np.sqrt(np.mean(resid ** 2))),
                             a_rms=float(np.sqrt(np.mean(mag ** 2))))
                    # term RMS and their share at the moments the scored acceleration is above 0.4 g
                    hi = mag > 0.4 * G
                    for k, v in Ts.items():
                        r[k + "_rms"] = float(np.sqrt(np.mean(np.sum(v ** 2, axis=1))))
                        r[k + "_hi"] = float(np.mean(np.einsum("ni,ni->n", v[hi], a_sc[hi]) / np.maximum(mag[hi] ** 2, 1e-9))) if hi.any() else np.nan
                    r["n_hi"] = int(hi.sum())
                    # horizontal vs vertical share of the scored magnitude
                    r["vert_share_hi"] = float(np.mean(np.abs(a_sc[hi, 2]) / mag[hi])) if hi.any() else np.nan
                    res.append(r)
    (OUTD / "phase6_accel.json").write_text(json.dumps(res, indent=1))
    for l in C.LOADS3:
        sel = [r for r in res if r["load"] == l]
        if sel:
            print(l, len(sel), " ".join(f"{k}:{np.nanmedian([r[k] for r in sel]):.3f}" for k in sel[0] if k.endswith(("_rms", "_hi")) or k == "vert_share_hi"))


# ------------------------------------------------------------------ Phase 13
def _terms(X):
    p = V(X, "px", "py", "pz")
    R = quat_R(V(X, "qw", "qx", "qy", "qz"))
    wb = V(X, "wx", "wy", "wz")
    rb = V(X, "rbx", "rby", "rbz")
    rot = lambda v: np.einsum("nij,nj->ni", R, v)  # noqa: E731
    al, rd, rdd = ddt(wb), ddt(rb), ddt(ddt(rb))
    T = {"translation": ddt(ddt(p)), "body_rotation": rot(np.cross(al, rb)) + rot(np.cross(wb, np.cross(wb, rb))),
         "arm_relative": rot(rdd) + rot(2 * np.cross(wb, rd))}
    return {k: score_kernel(v) for k, v in T.items()}, score_kernel(ddt(ddt(V(X, "hx", "hy", "hz"))))


def classify(X, L, r, cond):
    """first failure event and evidence; categories only with evidence (else 'unresolved')."""
    t = X["t"]
    if r["c"]:
        t1 = r["onset"]
        kind = "exceedance"
    else:
        t1 = r["fail_t"] if not np.isfinite(r["onset"]) else min(r["fail_t"], r["onset"])
        kind = "exceedance" if np.isfinite(r["onset"]) and r["onset"] <= r["fail_t"] else "crash"
    i1 = int(np.searchsorted(t, t1))
    i1 = min(max(i1, 1), len(t) - 1)
    win = (t >= t1 - 1.0) & (t <= t1)
    w2 = (t >= t1 - 0.3) & (t <= t1 + 0.05)
    ev = dict(kind=kind, t1=float(t1))
    # rotor saturation: roll/pitch moment or thrust not delivered by the allocator
    dm = np.abs(V(X, "Mfin_x", "Mfin_y") - V(X, "Mach_x", "Mach_y")).max(axis=1)
    df = np.abs(X["f"] - X["f_ach"])
    ev["sat_rp"] = float(np.mean(((dm > 1e-3) | (df > 1e-2))[win]))
    ev["yaw_clip"] = float(np.mean((np.abs(X["Mfin_z"] - X["Mach_z"]) > 1e-3)[win]))
    ev["acc_over_cap"] = float(np.mean((X["acc_dem"] > 0.40 * G)[win]))
    psi = np.arctan2(2 * (X["qw"] * X["qz"] + X["qx"] * X["qy"]), 1 - 2 * (X["qy"] ** 2 + X["qz"] ** 2))
    ev["heading_err_deg"] = float(np.degrees(np.max(np.abs(np.angle(np.exp(1j * (psi - X["psi_cmd"])))[win]))))
    ev["osc_band"], ev["osc_pk"] = band_frac(X["wy"][win]) if win.sum() > 200 else (np.nan, np.nan)
    ev["wy_rms"] = float(np.std(X["wy"][win])) if win.any() else np.nan
    mh = X["m_hat"]
    jumps = np.nonzero(np.abs(np.diff(mh)) > 0.03)[0]
    ev["mass_step_before"] = float(t1 - t[jumps[jumps < i1][-1]]) if np.any(jumps < i1) else np.nan
    Ts, a = _terms(X)
    j = int(np.argmax(np.linalg.norm(a[w2], axis=1))) + int(np.nonzero(w2)[0][0]) if w2.any() else i1
    am = a[j]
    ev["a_peak_g"] = float(np.linalg.norm(am) / G)
    for k, v in Ts.items():
        ev["share_" + k] = float(v[j] @ am / max(am @ am, 1e-9))
    ev["vert_share"] = float(abs(am[2]) / max(np.linalg.norm(am), 1e-9))
    # categories (first match with evidence; order fixed before looking at counts)
    traj = r["traj"]
    cat = "unresolved"
    if kind == "exceedance" and traj == "zigzag" and 18.45 <= t1 <= 19.0:
        cat = "path_end_reference_stop"                       # the zigzag reference stops from 0.9 m/s in one step at 18.53 s
    elif 5.0 <= t1 < 5.5:
        cat = "pickup_transient_vertical" if ev["vert_share"] > 0.5 else "pickup_transient_arm"
    elif 5.5 <= t1 < 7.0 and np.isfinite(ev["mass_step_before"]) and ev["mass_step_before"] < 0.4:
        cat = "mass_update_reach_transition" if ev["share_arm_relative"] > 0.4 else "mass_update"
    elif ev["sat_rp"] > 0.2:
        cat = "rotor_saturation"
    elif ev["yaw_clip"] > 0.25 and ev["heading_err_deg"] > 60:
        cat = "heading_demand"
    elif ev["share_arm_relative"] > 0.5:
        cat = "arm_motion"
    elif ev["share_body_rotation"] > 0.5:
        cat = "body_rotational_acceleration"
    elif ev["acc_over_cap"] > 0.2 or ev["share_translation"] > 0.5:
        cat = "translational_acceleration"
    if np.isfinite(ev["osc_band"]) and ev["osc_band"] > 0.5 and cat in ("body_rotational_acceleration", "unresolved", "arm_motion"):
        cat = "oscillation_3.5-6rad/s"
    ev["category"] = cat
    return ev


def failures(exp="v4i/fail", key="v4", out_name="phase13_failures.json"):
    out = []
    for cn in C.PAY_CONDS:
        for tr in C.TRAJS:
            for l in C.LOADS3:
                for sd in C.SEEDS:
                    f = C.path_of(exp, key, cn, tr, l, sd)
                    if not f.exists():
                        continue
                    r = C.score_file(f, key, cn, tr, l, sd)
                    if r["d"]:
                        continue
                    X, z = load_instr(f)
                    ev = classify(X, z["log"], r, cn)
                    out.append(dict(cond=cn, traj=tr, load=l, seed=sd, completed=r["c"], **ev))
    (OUTD / out_name).write_text(json.dumps(out, indent=1))
    from collections import Counter
    print(Counter(o["category"] for o in out))
    for l in C.LOADS3:
        print(l, Counter(o["category"] for o in out if o["load"] == l))
    for o in out:
        print(f"{o['cond']:12s} {o['traj']:6s} {o['load']} {o['seed']} {o['kind']:10s} t1={o['t1']:5.2f} {o['category']:30s} sat={o['sat_rp']:.2f} "
              f"yaw={o['yaw_clip']:.2f} cap={o['acc_over_cap']:.2f} osc={o['osc_band']:.2f} tr/rot/arm={o['share_translation']:+.2f}/"
              f"{o['share_body_rotation']:+.2f}/{o['share_arm_relative']:+.2f} vert={o['vert_share']:.2f} dm={o['mass_step_before']:.2f} hdg={o['heading_err_deg']:.0f}")


# ------------------------------------------------------------------ mechanism metrics per mission (any instrumented flight)
def mech_metrics(X, load):
    t = X["t"]
    end = min(t[-1], 19.5)
    w = (t >= 5.8) & (t <= end)
    psi = np.arctan2(2 * (X["qw"] * X["qz"] + X["qx"] * X["qy"]), 1 - 2 * (X["qy"] ** 2 + X["qz"] ** 2))
    he = np.abs(np.angle(np.exp(1j * (psi - X["psi_cmd"]))))
    yi = X["Mfin_z"] - X["Mg_z"] - X["Mj_z"] - X["Mh_z"]
    m = dict(yaw_clip=float(np.mean((np.abs(X["Mfin_z"] - X["Mach_z"]) > 1e-3)[w])) if w.any() else np.nan,
             rp_sat=float(np.mean((np.abs(V(X, "Mfin_x", "Mfin_y") - V(X, "Mach_x", "Mach_y")).max(1) > 1e-3)[w])) if w.any() else np.nan,
             head_err_rms=float(np.degrees(np.sqrt(np.mean(he[w] ** 2)))) if w.any() else np.nan,
             head_err_max=float(np.degrees(np.max(he[w]))) if w.any() else np.nan,
             yaw_int_clamp=float(np.mean((np.abs(yi) > 0.98 * X["kR_z"] * 1.0)[w])) if w.any() else np.nan,
             Mz_req_rms=float(np.sqrt(np.mean(X["Mfin_z"][w] ** 2))) if w.any() else np.nan,
             Mx_hf=float(np.std(X["Mfin_x"][w] - lp(X["Mfin_x"], 10.0)[w])) if w.sum() > 100 else np.nan,
             Mz_hf=float(np.std(X["Mfin_z"][w] - lp(X["Mfin_z"], 10.0)[w])) if w.sum() > 100 else np.nan,
             wz_rms=float(np.std(X["wz"][w])) if w.any() else np.nan)
    wt = (t >= 5.65) & (t <= 6.6)
    if wt.any():
        f = X["f"]
        base = np.mean(f[(t >= 6.6) & (t <= 7.0)]) if np.any((t >= 6.6) & (t <= 7.0)) else np.nan
        m["thrust_dev_weigh"] = float(np.max(np.abs(lp(f, 5.0)[wt] - base)))
        hz = score_kernel(ddt(ddt(V(X, "hx", "hy", "hz"))))[:, 2] / G
        m["hand_az_weigh"] = float(np.max(np.abs(hz[wt])))
    return m


def compare(exp, keys, conds=("nominal", "torque_osc"), seeds=None, ref="v4", loads=C.LOADS3):
    seeds = seeds or D.DIAG_SEEDS
    rows = {}
    for k in (ref,) + tuple(keys):
        rr = []
        for cn in conds:
            for tr in C.TRAJS:
                for l in (loads if cn != "nopayload" else (0.1,)):
                    for sd in seeds:
                        f = C.path_of(exp, k, cn, tr, l, sd)
                        if not f.exists():
                            rr.append(None); continue
                        r = C.score_file(f, k, cn, tr, l, sd)
                        try:
                            X, z = load_instr(f)
                            r.update(mech_metrics(X, l))
                        except Exception:
                            pass
                        rr.append(r)
        rows[k] = rr
    A_ = rows[ref]
    out = {}
    for k in keys:
        B_ = rows[k]
        pairs = [(a, b) for a, b in zip(A_, B_) if a is not None and b is not None]
        if not pairs:
            continue
        a_, b_ = [p[0] for p in pairs], [p[1] for p in pairs]
        w, lo, p = C.mcnemar(a_, b_)
        med = lambda v, key: float(np.nanmedian([x.get(key, np.nan) for x in v]))  # noqa: E731
        o = dict(n=len(pairs), d_ref=sum(x["d"] for x in a_), d=sum(x["d"] for x in b_), c_ref=sum(x["c"] for x in a_), c=sum(x["c"] for x in b_),
                 wins=w, losses=lo, p=p, per_load={str(l): (sum(x["d"] for x in a_ if x["load"] == l), sum(x["d"] for x in b_ if x["load"] == l)) for l in loads})
        for key in ("rmse_all", "yaw_clip", "rp_sat", "head_err_rms", "head_err_max", "yaw_int_clamp", "Mz_req_rms", "Mx_hf", "Mz_hf", "wz_rms",
                    "thrust_dev_weigh", "hand_az_weigh", "sus"):
            o[key] = (med(a_, key), med(b_, key))
        out[k] = o
        print(f"{k:10s} n={o['n']} delivered {o['d_ref']} -> {o['d']} (+{w}/-{lo}, p={p:.2f}) completed {o['c_ref']} -> {o['c']} per load {o['per_load']}")
        print("            " + "  ".join(f"{kk}:{o[kk][0]:.3f}->{o[kk][1]:.3f}" for kk in ("rmse_all", "yaw_clip", "head_err_rms", "yaw_int_clamp", "Mz_req_rms",
                                                                                         "Mx_hf", "Mz_hf", "thrust_dev_weigh", "hand_az_weigh", "rp_sat")))
    return out


# ------------------------------------------------------------------ heading metrics (M3 large evaluation, yaw study)
def heading_metrics(X, fail_t=np.nan):
    """Heading-loss episodes and yaw-authority use, from the instrumented log, after the grasp (5.0 s) and before any failure.
    episode: |heading error vs the wind-aware command| > 60 deg for >= 0.5 s; recovered: back below 30 deg within 3 s of its start."""
    t = X["t"]
    end = min(t[-1], fail_t if np.isfinite(fail_t) else 1e9, 20.0)
    w = (t >= 5.0) & (t <= end)
    psi = np.arctan2(2 * (X["qw"] * X["qz"] + X["qx"] * X["qy"]), 1 - 2 * (X["qy"] ** 2 + X["qz"] ** 2))
    he = np.degrees(np.abs(np.angle(np.exp(1j * (psi - X["psi_cmd"])))))
    dt = float(np.median(np.diff(t)))
    over = (he > 60) & w
    eps, i, n = [], 0, len(t)
    while i < n:
        if over[i]:
            j = i
            while j < n and over[j]:
                j += 1
            if (j - i) * dt >= 0.5:
                k = np.nonzero((t > t[i]) & (t <= min(t[i] + 3.0, end)) & (he < 30))[0]
                eps.append((t[i], (j - i) * dt, bool(len(k))))
            i = j
        else:
            i += 1
    kRz = X["kR_z"]
    yi = X["Mfin_z"] - X["Mg_z"] - X["Mj_z"] - X["Mh_z"]
    I = np.divide(-yi, np.maximum(kRz, 1e-9)) * 0.5            # heading integral (rad s), from its moment: M = -(kR/ti) I, ti 0.5
    req, ach = X["Mfin_z"], X["Mach_z"]
    return dict(n_ep=len(eps), n_rec=sum(e[2] for e in eps), t_first_ep=eps[0][0] if eps else np.nan,
                t_over60=float(np.sum(over) * dt), head_err_rms=float(np.sqrt(np.mean(he[w] ** 2))) if w.any() else np.nan,
                yaw_sat_time=float(np.sum((np.abs(req - ach) > 1e-3) & w) * dt),
                yaw_int_abs_mean=float(np.mean(np.abs(I[w]))) if w.any() else np.nan,
                yaw_req_rms=float(np.sqrt(np.mean(req[w] ** 2))) if w.any() else np.nan,
                yaw_ach_rms=float(np.sqrt(np.mean(ach[w] ** 2))) if w.any() else np.nan,
                yaw_deficit_rms=float(np.sqrt(np.mean((req[w] - ach[w]) ** 2))) if w.any() else np.nan,
                tilt_err_rms=float(np.degrees(np.sqrt(np.mean(X["tilt_ex"][w] ** 2 + X["tilt_ey"][w] ** 2)))) if w.any() else np.nan)


if __name__ == "__main__":
    {"momentum": momentum, "spectrum": spectrum, "probe": probe, "accel": accel, "failures": failures}[sys.argv[1]]()
# Cups_Y1106


# ------------------------------------------------------------------ yaw-authority budget (Priority 3; analysis only)
def yaw_budget(X, fail_t=np.nan):
    """Per step: yaw room left by the yaw-last allocator after roll / pitch (real_sim.allocate logic, nominal limits), the wind's yaw
    moment about the CoM estimated from the controller's own observer force Fh acting at the drone body (the simulator applies drag
    there) with the controller's CoM offset r_c, the angle between the CoM offset and the upwind direction, and the heading-reference
    behaviour. Uses controller-side quantities only, except the true heading for the error."""
    import real_sim as RS
    t = X["t"]
    end = min(t[-1], fail_t if np.isfinite(fail_t) else 1e9, 20.0)
    w = (t >= 5.2) & (t <= end)
    Minv = np.linalg.inv(RS.MIX)
    f, Mx, My = X["f"], X["Mfin_x"], X["Mfin_y"]
    base = (Minv @ np.vstack([f, Mx, My, np.zeros_like(f)])).T                  # n x 4
    lo_s = np.clip(-base.min(1), 0, None); hi_s = np.clip(base.max(1) - RS.F_ROTOR_MAX, 0, None)
    base = np.clip(base + lo_s[:, None] - hi_s[:, None], 0, RS.F_ROTOR_MAX)
    y = Minv[:, 3]
    up = np.where(y > 0, (RS.F_ROTOR_MAX - base) / y, (0 - base) / y).min(1)
    dn = np.where(y > 0, (0 - base) / y, (RS.F_ROTOR_MAX - base) / y).max(1)
    room = np.minimum(up, -dn)                                                    # symmetric usable yaw moment (N m)
    R = quat_R(V(X, "qw", "qx", "qy", "qz"))
    rc_w = np.einsum("nij,nj->ni", R, V(X, "rc_x", "rc_y", "rc_z"))              # CoM offset from the body origin (world)
    Fh = V(X, "Fh_x", "Fh_y", "Fh_z")
    Mwv = np.cross(-rc_w, Fh)[:, 2]                                               # moment of the body drag about the CoM
    up_dir = np.arctan2(-Fh[:, 1], -Fh[:, 0])
    com_dir = np.arctan2(rc_w[:, 1], rc_w[:, 0])
    mis = np.degrees(np.abs(np.angle(np.exp(1j * (com_dir - up_dir)))))
    strong = np.hypot(Fh[:, 0], Fh[:, 1]) > 0.06 * 9.81 * 1.6
    pc = np.unwrap(X["psi_cmd"])
    dpc = np.gradient(pc, t)
    rev = np.sum(np.abs(np.diff(np.sign(np.round(dpc[w], 3)))) > 1) / 2.0
    zero_ret = np.mean((np.abs(X["psi_cmd"][w]) < 1e-6)) if w.any() else np.nan
    return dict(room_med=float(np.median(room[w])), room_p10=float(np.percentile(room[w], 10)),
                Mwv_rms=float(np.sqrt(np.mean(Mwv[w] ** 2))), Mwv_p90=float(np.percentile(np.abs(Mwv[w]), 90)),
                infeasible_share=float(np.mean(np.abs(Mwv[w]) > room[w])),
                misalign_med_strong=float(np.median(mis[w & strong])) if np.any(w & strong) else np.nan,
                strong_share=float(np.mean(strong[w])), psi_cmd_reversals=float(rev), psi_cmd_at_zero=float(zero_ret),
                psi_cmd_rate_lim=float(np.mean(np.abs(dpc[w]) > np.radians(44))),
                Mh_z_rms=float(np.std(X["Mh_z"][w])), Mz_req_rms=float(np.sqrt(np.mean(X["Mfin_z"][w] ** 2))))
