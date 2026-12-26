"""
Learning-assisted rapid payload mass estimation from the grasp transient (supervised ML; V4 frozen).

Question: in the first 50-300 ms after the gripper closes, do the robot's onboard signals contain enough information to estimate the
parcel's mass, before the analytic weighing settles (~0.3-0.6 s)? If yes, the estimate can replace the fixed 0.3 kg assumption.

Data (harness pert "grasp_log": True, short flights to "stop_at" s): onboard signals at 500 Hz from 0.1 s before to 0.6 s after the
grasp: arm encoders q (4) and speeds qd (4) as the state estimate gives them, servo torque commands (4), arm reference q_d (4), gyro (3),
velocity estimate (3), gravity direction in the body frame (x, y), thrust and moment commands (4), the analytic mass estimate m_hat.
No true mass, true wind or hidden state. The grasp time is known to the robot (it closes its own gripper).

    python Code/paper/grasp_ml.py check     # is the mass distinguishable at 50/100/150/200/300 ms? (Ridge, quick)
    python Code/paper/grasp_ml.py compare   # all estimators -> Plots/benchmark/grasp_ml.md
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

T_GRAB = 5.0
PRE, POST = 0.1, 0.6
HORIZONS = (0.05, 0.10, 0.15, 0.20, 0.30)
PRIOR = 0.3
TRAIN_MASSES = (0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.55)
TEST_MASSES = tuple(round(0.05 * i, 2) for i in range(1, 12))          # 0.05 ... 0.55; 0.15, 0.25, 0.35, 0.45 unseen in training
TRAIN_SEEDS, TEST_SEEDS = tuple(range(2000, 2050)), tuple(range(3000, 3010))
TRAIN_WINDS = ("g1", "g2")                                              # gusts x1, x2
TEST_WINDS = ("g1", "g2", "head", "cross")                              # + steady 2 m/s head- and crosswind (unseen)
SIG = ["q0", "q1", "q2", "q3", "qd0", "qd1", "qd2", "qd3", "tau0", "tau1", "tau2", "tau3", "qr0", "qr1", "qr2", "qr3",
       "w0", "w1", "w2", "v0", "v1", "v2", "gx", "gy", "f", "M0", "M1", "M2", "mhat", "mraw"]


# ------------------------------------------------------------------ data logging hook (harness)
def attach_logger(env):
    rec = []
    orig = env.controller
    env._raw_m = 0.0
    set_orig = env.set_m_hat

    def set_m_hat(m):                                      # the weighing's own estimate, before any prior rule overrides it
        if not (T_GRAB <= env.data.time < T_GRAB + 0.6 and abs(float(m) - PRIOR) < 1e-12):   # (the prior rule's own calls)
            env._raw_m = float(m)
        return set_orig(m)
    env.set_m_hat = set_m_hat

    def controller(st, t):
        out = orig(st, t)
        if T_GRAB - PRE <= t <= T_GRAB + POST:
            f, M, tau, _ = out
            q_d, _, _ = env.arm_reference(t)
            R = st["R"]
            g = R.T @ np.array([0.0, 0.0, 1.0])
            rec.append([t, *st["q"], *st["qd"], *tau, *q_d, *st["w"], *st["v"], g[0], g[1], f, *M, env.m_hat, env._raw_m])
        return out
    env.controller = controller
    env._grasp_rec = rec


# ------------------------------------------------------------------ dataset
PRIORS = {"p03": 0.3, "p00": None, "p015": 0.15, "p045": 0.45}       # initial mass assumed from the grasp (None: no compensation)
ROBUST = {"noise2": {"noise": 2.0}, "lat20": {"latency_ms": 20}, "motor10": {"motor_err": 0.10}}


def _jobs(exp, seeds, masses, winds, cfg, prior="p03", extra=None):
    import experiments as X
    jobs = []
    for wk in winds:
        w, steady = X.HANDLING_WINDS[wk]
        hd = dict(X.TIMING_METHODS["prior03_w"]["handling"])
        if PRIORS[prior] is None:
            hd.pop("prior")
        else:
            hd["prior"] = PRIORS[prior]
        pert = dict(X.V4_PERT, handling=hd, grasp_log=True, stop_at=T_GRAB + 1.2, **(extra or {}))
        if steady is not None:
            pert["steady"] = steady
        for m in masses:                                   # the mission's nominal load (for the flight seed) is the nearest standard load
            base = min(cfg["loads"], key=lambda L: abs(L - m))
            jobs += X.grid(exp, ("ours",), list(seeds), [w], [base], cfg, pert=dict(pert, parcel_mass=m), tag=f"_{wk}_m{m:g}")
    return jobs


SPLITS = {"train": (TRAIN_SEEDS, TRAIN_MASSES, TRAIN_WINDS), "test": (TEST_SEEDS, TEST_MASSES, TEST_WINDS),
          "train30": (TRAIN_SEEDS[:30], TRAIN_MASSES, TRAIN_WINDS),
          "final": (tuple(range(4000, 4010)), tuple(round(0.075 + 0.05 * i, 3) for i in range(10)), TEST_WINDS)}


def load(split, folder=None):
    """Per mission: signal array (n x 29, 500 Hz, t relative to the grasp) and labels; keyed by (wind, path, mass, seed).
    split: train / test / train30 / final; folder: the dataset folder (default grasp_<split>)."""
    import harness as H
    import experiments as X
    cfg = H.load_config()
    seeds, masses, winds = SPLITS[split]
    folder = folder or f"grasp_{split}"
    D = {}
    for wk in winds:
        w = X.HANDLING_WINDS[wk][0]
        for tr in cfg["trajs"]:
            for m in masses:
                for sd in seeds:
                    base = min(cfg["loads"], key=lambda L: abs(L - m))
                    f = H.OUT / folder / f"{H.stem('ours', tr, base, sd, w, f'_{wk}_m{m:g}')}.npz"
                    if not f.exists():
                        continue
                    z = np.load(f, allow_pickle=False)
                    if "grasp" not in z.files or len(z["grasp"]) == 0:
                        continue
                    A = z["grasp"].astype(float)
                    A[:, 0] -= T_GRAB
                    D[(wk, tr, m, sd)] = A
    return D


def features(A, h):
    """Signals from the grasp to h s after it, relative to their mean over the 0.1 s before (so the pre-grasp state is removed),
    resampled to 10 ms bins (mean). Inputs only up to h: no future measurement."""
    t = A[:, 0]
    base = A[(t < 0) & (t >= -PRE), 1:-2].mean(0)      # the two mass-estimate columns are not model inputs
    sel = (t >= 0) & (t < h)
    S = A[sel, 1:-2] - base
    nb = max(int(round(h / 0.01)), 1)
    edges = np.linspace(0, h, nb + 1)
    tt = t[sel]
    bins = [S[(tt >= edges[i]) & (tt < edges[i + 1])].mean(0) if np.any((tt >= edges[i]) & (tt < edges[i + 1])) else np.zeros(S.shape[1])
            for i in range(nb)]
    return np.concatenate(bins + [base])


def mhat_at(A, h):
    """The existing analytic weighing's own estimate at h s after the grasp (before the prior rule overrides it)."""
    t = A[:, 0]
    i = np.searchsorted(t, h) - 1
    return float(A[max(i, 0), -1])


def matrix(D, h):
    keys = sorted(D)
    return keys, np.stack([features(D[k], h) for k in keys]), np.array([k[2] for k in keys])


# ------------------------------------------------------------------ estimators
class Ridge:
    def __init__(self, lam=10.0):
        self.lam = lam

    def fit(self, X, y):
        self.mu, self.sd = X.mean(0), X.std(0) + 1e-9
        Z = np.column_stack([(X - self.mu) / self.sd, np.ones(len(X))])
        R = self.lam * np.eye(Z.shape[1]); R[-1, -1] = 0
        self.w = np.linalg.solve(Z.T @ Z + R, Z.T @ y)
        return self

    def predict(self, X):
        return np.column_stack([(X - self.mu) / self.sd, np.ones(len(X))]) @ self.w


def ridge_cv(X, y, groups, lams=(0.1, 1.0, 10.0, 100.0, 1000.0)):
    """Choose lambda by leave-seed-group-out CV on the training set (5 folds by seed)."""
    ug = np.unique(groups)
    folds = np.array_split(ug, 5)
    best = None
    for lam in lams:
        err = []
        for fo in folds:
            te = np.isin(groups, fo)
            m = Ridge(lam).fit(X[~te], y[~te])
            err.append(np.mean(np.abs(m.predict(X[te]) - y[te])))
        e = float(np.mean(err))
        if best is None or e < best[1]:
            best = (lam, e)
    return Ridge(best[0]).fit(X, y), best[0]


class MLP:
    """Small MLP (2 x 64, tanh) in torch; an ensemble of 5 gives a spread used as the uncertainty."""

    def __init__(self, n=5, epochs=400, seed=0, device=None):
        self.n, self.epochs, self.seed, self.device = n, epochs, seed, device

    def fit(self, X, y):
        import torch
        import compute_profile as CP
        self.device = self.device or CP.gpu()              # CUDA when available (compute_profile)
        if self.device == "cpu":
            CP.torch_threads()
        torch.manual_seed(self.seed)
        self.mu, self.sd = X.mean(0), X.std(0) + 1e-9
        Xt = torch.tensor((X - self.mu) / self.sd, dtype=torch.float32, device=self.device)
        yt = torch.tensor(y, dtype=torch.float32, device=self.device)[:, None]
        self.nets = []
        rng = np.random.default_rng(self.seed)
        for k in range(self.n):
            idx = torch.tensor(rng.integers(0, len(X), len(X)), device=self.device)     # bootstrap
            net = torch.nn.Sequential(torch.nn.Linear(X.shape[1], 64), torch.nn.Tanh(), torch.nn.Linear(64, 64), torch.nn.Tanh(),
                                      torch.nn.Linear(64, 1)).to(self.device)
            opt = torch.optim.Adam(net.parameters(), lr=1e-3, weight_decay=1e-4)
            for _ in range(self.epochs):
                opt.zero_grad()
                loss = torch.mean((net(Xt[idx]) - yt[idx]) ** 2)
                loss.backward()
                opt.step()
            self.nets.append(net)
        return self

    def predict(self, X, spread=False):
        import torch
        Xt = torch.tensor((X - self.mu) / self.sd, dtype=torch.float32, device=self.device)
        with torch.no_grad():
            P = np.stack([n(Xt).cpu().numpy()[:, 0] for n in self.nets])
        return (P.mean(0), P.std(0)) if spread else P.mean(0)


def transient_physics(A, h, arm=None):
    """Conventional transient estimate (no learning): the load torque on the shoulder after the grasp is the change in the servo's
    torque command plus the joint's inertial reaction; m = (d tau_cmd + I_hat * d qdd) / (g * lever), lever from the arm's planned pose
    (shoulder-to-gripper horizontal distance), averaged over the window. I_hat and the lever come from the controller's model at the pose."""
    import extra_reach as ER
    t = A[:, 0]
    pre, sel = (t < 0) & (t >= -PRE), (t >= 0) & (t < h)
    if sel.sum() < 3:
        return np.nan
    q1 = A[sel, 2]                                         # shoulder angle (q2 in the robot's naming)
    qd1 = A[sel, 6]
    tau1 = A[sel, 10]
    tau0 = A[pre, 10].mean()
    qdd = np.gradient(qd1, t[sel])
    lever = ER.S_E * np.abs(np.sin(-q1))
    I_hat = 0.05 + 0.005                                   # shoulder inertia of the arm without load + armature (controller's model, kg m^2)
    load_tau = (tau1 - tau0) - I_hat * qdd                 # change of the shoulder's load torque since the grasp (servo command minus
    m = np.mean(load_tau) / (9.81 * max(float(np.mean(lever)), 0.05))   # the joint's own inertial reaction), per unit weight at the lever
    return float(m)                                        # raw (sign and scale are fixed by the calibration on training missions)


def transient_vertical(A, h):
    """Conventional vertical-dynamics estimate (no learning; batch least squares as in Lee et al.): after the grasp the thrust command
    rises and the drone accelerates vertically; Newton on the vertical axis with the change since the 0.1 s before the grasp:
    m (g + a_z) = dF - M_robot dA_z, with a_z from the velocity estimate (least-squares slope over the window) and dF the change of the
    thrust command (body z), averaged over the window. Raw value; sign and scale fixed by the calibration on training missions."""
    import extra_reach as ER
    t = A[:, 0]
    pre, sel = (t < 0) & (t >= -PRE), (t >= 0) & (t < h)
    if sel.sum() < 5:
        return np.nan
    i_vz, i_f = 1 + SIG.index("v2"), 1 + SIG.index("f")
    az = np.polyfit(t[sel], A[sel, i_vz], 1)[0]
    az0 = np.polyfit(t[pre], A[pre, i_vz], 1)[0]
    dF = A[sel, i_f].mean() - A[pre, i_f].mean()
    return float((dF - ER.M_ROBOT * (az - az0)) / (9.81 + az))


# ------------------------------------------------------------------ comparison
SEEN_M = set(TRAIN_MASSES)


def _calib(xtr, ytr):
    """Linear calibration a*x + b fitted on training missions (used for the conventional estimators, so they get the same data)."""
    ok = np.isfinite(xtr)
    a, b = np.polyfit(xtr[ok], ytr[ok], 1)
    return lambda x: a * x + b


def compare():
    import harness as H
    Dtr, Dte = load("train"), load("test")
    rows, models = [], {}
    for h in HORIZONS:
        ktr, Xtr, ytr = matrix(Dtr, h)
        kte, Xte, yte = matrix(Dte, h)
        gtr = np.array([k[3] for k in ktr])
        P = {"prior 0.3 kg (fixed assumption)": np.full(len(yte), PRIOR),
             "analytic weighing (existing), its value at h": np.array([mhat_at(Dte[k], h) for k in kte])}
        ph_tr = np.array([transient_physics(Dtr[k], h) for k in ktr])
        ph_te = np.array([transient_physics(Dte[k], h) for k in kte])
        cal = _calib(ph_tr, ytr)
        P["conventional transient estimate (shoulder torque step, calibrated)"] = np.clip(cal(ph_te), 0, 1)
        vt_tr = np.array([transient_vertical(Dtr[k], h) for k in ktr])
        vt_te = np.array([transient_vertical(Dte[k], h) for k in kte])
        ok = np.isfinite(vt_tr)
        vcal = np.polyfit(vt_tr[ok], ytr[ok], 1)
        P["conventional vertical dynamics (thrust vs vertical acceleration, batch LS, calibrated)"] = np.clip(np.polyval(vcal, vt_te), 0, 1)
        rd, lam = ridge_cv(Xtr, ytr, gtr)
        P["ridge regression"] = np.clip(rd.predict(Xte), 0, 1)
        # 90 % interval from leave-seed-group-out residuals (ridge)
        res = []
        for fo in np.array_split(np.unique(gtr), 5):
            te = np.isin(gtr, fo)
            res.append(np.abs(Ridge(lam).fit(Xtr[~te], ytr[~te]).predict(Xtr[te]) - ytr[te]))
        q90 = float(np.quantile(np.concatenate(res), 0.9))
        mlp = MLP().fit(Xtr, ytr)
        pm, sp = mlp.predict(Xte, spread=True)
        P["small MLP (2 x 64, 5-net bootstrap ensemble)"] = np.clip(pm, 0, 1)
        models[h] = dict(ridge=rd, mlp=mlp, q90=q90, vcal=vcal)
        unseen_m = np.array([k[2] not in SEEN_M for k in kte])
        unseen_w = np.array([k[0] in ("head", "cross") for k in kte])
        for name, p in P.items():
            e = np.abs(p - yte)
            rows.append(dict(h=h, name=name, mae=1000 * np.nanmean(e), p90=1000 * np.nanquantile(e, 0.9),
                             mae_um=1000 * np.nanmean(e[unseen_m]), mae_uw=1000 * np.nanmean(e[unseen_w]),
                             cover=float(np.mean(e <= q90)) if name == "ridge regression" else np.nan))
        rows[-1]["cover"] = float(np.mean(np.abs(pm - yte) <= 1.645 * np.maximum(sp, 1e-6)))
    md = ["# Rapid payload mass estimation from the grasp transient (supervised ML; V4 frozen)", "",
          f"Training: {len(Dtr)} short missions (seeds 2000-2049; masses {', '.join(f'{m:g}' for m in TRAIN_MASSES)} kg; gusts x1 and x2; both "
          f"paths). Test: {len(Dte)} missions on unseen seeds 3000-3009, masses 0.05-0.55 kg in 0.05 steps (0.15, 0.25, 0.35, 0.45 never "
          "seen in training) and steady 2 m/s head- and crosswind (wind types never seen in training). Split by whole missions. Inputs: "
          "onboard signals from the grasp to h only (arm encoders and speeds, servo torque commands, arm reference, gyro, velocity "
          "estimate, gravity direction, thrust and moment commands), minus their mean over the 0.1 s before the grasp. No true mass, "
          "true wind or hidden state. The robot runs V4 with the 0.3 kg prior during collection (the deployed rule).", "",
          "| h after grasp | Estimator | Mean abs. error (g) | 90th pct (g) | Unseen masses (g) | Unseen wind types (g) | 90 % interval coverage |",
          "|---|---|---|---|---|---|---|"]
    for r in rows:
        cov = "" if not np.isfinite(r["cover"]) else f"{100 * r['cover']:.0f} %"
        md.append(f"| {1000 * r['h']:.0f} ms | {r['name']} | {r['mae']:.0f} | {r['p90']:.0f} | {r['mae_um']:.0f} | {r['mae_uw']:.0f} | {cov} |")
    md += ["", "Reference: the true-mass oracle has zero error by definition. XGBoost is not installed in this environment (installing it "
           "needs approval); ridge and the MLP cover the linear and non-linear cases."]
    (H.ROOT / "Plots" / "benchmark" / "grasp_ml.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    import pickle
    (H.OUT / "grasp_models.pkl").write_bytes(pickle.dumps({h: dict(ridge=m["ridge"], q90=m["q90"], vcal=m["vcal"]) for h, m in models.items()}))
    for h, m in models.items():                            # numpy copy of the MLP ensemble for the flight workers
        save_mlp(m["mlp"], H.OUT / f"grasp_mlp_{int(1000 * h)}ms.npz")
    return rows


def save_mlp(m, path):
    arrs = dict(mu=m.mu, sd=m.sd, n=len(m.nets))
    for k, net in enumerate(m.nets):
        for i, layer in enumerate([l for l in net if hasattr(l, "weight")]):
            arrs[f"w{k}_{i}"] = layer.weight.detach().cpu().numpy()
            arrs[f"b{k}_{i}"] = layer.bias.detach().cpu().numpy()
    np.savez(path, **arrs)


class NumpyMLP:
    def __init__(self, path):
        z = np.load(path)
        self.mu, self.sd, self.n = z["mu"], z["sd"], int(z["n"])
        self.W = [[(z[f"w{k}_{i}"], z[f"b{k}_{i}"]) for i in range(3)] for k in range(self.n)]

    def __call__(self, x):
        out = []
        for layers in self.W:
            h = (x - self.mu) / self.sd
            for i, (w, b) in enumerate(layers):
                h = w @ h + b
                if i < 2:
                    h = np.tanh(h)
            out.append(float(h[0]))
        return float(np.mean(out)), float(np.std(out))


# ------------------------------------------------------------------ model selection (XGBoost, residual learning, paired CIs)
def xgb_fit(X, y, groups, depths=(3, 6), device=None):
    """XGBoost regressor; depth chosen by 5-fold leave-seed-group-out CV on the training set (400 trees, learning rate 0.05).
    Runs on CUDA when available (compute_profile.gpu())."""
    import xgboost as xgb
    import compute_profile as CP
    dev = device or CP.gpu()
    kw = dict(device=dev, tree_method="hist", n_jobs=(None if dev == "cuda" else 4))
    best = None
    folds = np.array_split(np.unique(groups), 5)
    for d in depths:
        err = []
        for fo in folds:
            te = np.isin(groups, fo)
            m = xgb.XGBRegressor(n_estimators=400, max_depth=d, learning_rate=0.05, subsample=0.8, colsample_bytree=0.5, **kw)
            m.fit(X[~te], y[~te])
            err.append(np.mean(np.abs(m.predict(X[te]) - y[te])))
        if best is None or np.mean(err) < best[1]:
            best = (d, float(np.mean(err)))
    m = xgb.XGBRegressor(n_estimators=400, max_depth=best[0], learning_rate=0.05, subsample=0.8, colsample_bytree=0.5, **kw)
    return m.fit(X, y), best[0]


def paired_ci(e_a, e_b, seeds, n=2000, rng=0):
    """95 % CI of mean(e_a - e_b) by a cluster bootstrap over test seeds (missions of one seed resampled together)."""
    r = np.random.default_rng(rng)
    us = np.unique(seeds)
    idx = {u: np.nonzero(seeds == u)[0] for u in us}
    d = e_a - e_b
    bs = [np.mean(np.concatenate([d[idx[u]] for u in r.choice(us, len(us))])) for _ in range(n)]
    return float(np.mean(d)), float(np.quantile(bs, 0.025)), float(np.quantile(bs, 0.975))


def estimators(Dtr, Dte, h):
    """All estimators at horizon h: returns test keys, truth, {name: predictions} (models fitted on Dtr only)."""
    ktr, Xtr, ytr = matrix(Dtr, h)
    kte, Xte, yte = matrix(Dte, h)
    gtr = np.array([k[3] for k in ktr])
    vtr = np.array([transient_vertical(Dtr[k], h) for k in ktr])
    vte = np.array([transient_vertical(Dte[k], h) for k in kte])
    vcal = np.polyfit(vtr, ytr, 1)
    ptr, pte = np.polyval(vcal, vtr), np.polyval(vcal, vte)
    P = {"prior 0.3 kg": np.full(len(yte), PRIOR), "vertical dynamics (physics)": pte}
    rd, _ = ridge_cv(Xtr, ytr, gtr)
    P["ridge"] = rd.predict(Xte)
    P["MLP"] = MLP().fit(Xtr, ytr).predict(Xte)
    xg, _ = xgb_fit(Xtr, ytr, gtr)
    P["XGBoost"] = xg.predict(Xte)
    Xtr_r, Xte_r = np.column_stack([Xtr, ptr]), np.column_stack([Xte, pte])
    rr, _ = ridge_cv(Xtr_r, ytr - ptr, gtr)
    P["residual ridge (physics + learned correction)"] = pte + rr.predict(Xte_r)
    xr, _ = xgb_fit(Xtr_r, ytr - ptr, gtr)
    P["residual XGBoost (physics + learned correction)"] = pte + xr.predict(Xte_r)
    return kte, yte, {k: np.clip(v, 0.0, 1.0) for k, v in P.items()}


def select(prior="p03", horizons=(0.05, 0.10)):
    import harness as H
    if prior == "p03":
        Dtr, Dte = load("train"), load("test")
    else:
        Dtr, Dte = load("train30", f"grasp_{prior}_train"), load("test", f"grasp_{prior}_test")
    out = {}
    md = [f"# Rapid mass estimation: model selection (initial prior {prior}; selection set = seeds 3000-3009)", "",
          f"Training missions {len(Dtr)}, selection missions {len(Dte)}. Paired 95 % CI: cluster bootstrap over the 10 test seeds of "
          "(error of the estimator - error of the physics estimate), in grams; negative = better than physics.", "",
          "| h | Estimator | Mean abs. error (g) | Unseen masses (g) | Unseen winds (g) | vs physics: mean [95 % CI] (g) |", "|---|---|---|---|---|---|"]
    for h in horizons:
        kte, yte, P = estimators(Dtr, Dte, h)
        sd = np.array([k[3] for k in kte])
        um = np.array([k[2] not in SEEN_M for k in kte])
        uw = np.array([k[0] in ("head", "cross") for k in kte])
        eph = np.abs(P["vertical dynamics (physics)"] - yte)
        for name, p in P.items():
            e = np.abs(p - yte)
            m_, lo, hi = paired_ci(e, eph, sd)
            out[(h, name)] = dict(mae=float(e.mean()), ci=(m_, lo, hi))
            md.append(f"| {1000 * h:.0f} ms | {name} | {1000 * e.mean():.1f} | {1000 * e[um].mean():.1f} | {1000 * e[uw].mean():.1f} | "
                      f"{1000 * m_:+.1f} [{1000 * lo:+.1f}, {1000 * hi:+.1f}] |")
    (H.ROOT / "Plots" / "benchmark" / f"grasp_ml_selection_{prior}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    return out


if __name__ == "__main__":
    import grasp_ml                                        # run through the module so pickled models refer to grasp_ml, not __main__
    {"compare": grasp_ml.compare, "select": lambda: grasp_ml.select(*(sys.argv[2:3] or ["p03"]))}[sys.argv[1]]()
# Cups_Y1106
