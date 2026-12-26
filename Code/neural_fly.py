"""
State-of-the-art check: Neural-Fly (O'Connell et al., Science Robotics 2022) against ours, every method with the same arm damping,
and the tracking error (the metric the literature reports) next to the share of flights finished.

Why. Our L1 and INDI baselines are 2018-2023 methods; Neural-Fly reports 42 % less tracking error than L1 and 35 % less than INDI in
strong wind. And the deck's baselines flew without the payload-aware arm damping that ours has. Here every method gets that damping,
the baselines are re-tuned with it, and the learned method is added.

Neural-Fly, as published:
  residual force    f(x, wind) ~ phi(x)^T a(wind): phi a deep network learned offline, shared by all wind conditions; a adapted online
  offline (DAIML)   domain adversarially invariant meta-learning: on each 0.5 s window (our gusts change within ~1.5 s, so a window
                    is one 'wind condition'), a* = least squares on a random half of the window, loss =
                    fit on the other half - alpha * cross-entropy of a discriminator that tries to tell the wind condition from phi
                    (so phi does not encode the wind; a does); spectrally normalised layers; alpha = 0.1; |a*| clipped at gamma = 10
  online            composite adaptation (prediction error + tracking error) with a Kalman-like gain:
                        a' = -lam a - P phi R^-1 (phi^T a - y) + k_s P phi s          s = (v - v_d) + Lambda (x - x_d)
                        P' = -2 lam P + Q - P phi R^-1 phi^T P     (run as the equivalent discrete Kalman filter)
                    y = m (R f_acc) - T R e3, the measured residual force (accelerometer, rotor thrust, measured mass), and phi's input,
                    both low-passed at 5 Hz; the controller leans into phi(x)^T a (the same place L1 and our observer act)
  input x           velocity, attitude quaternion, the 4 rotor thrusts (the paper's 11), plus the 4 arm joint angles, the measured
                    load, the body rates and the 4 joint speeds (more than the paper gets, so the learned model can see the arm swing)
  training data     our own simulator and wind model (in-distribution, an advantage for Neural-Fly): payload-aware flight + arm damping,
                    no wind handling, seeds 400-415 (never used elsewhere), both paths, 0.1-0.5 kg, wind x0.5, 1, 1.5, 2, 2.5 (the 5
                    domains); the last second before a crash dropped
Every method is tuned the same way (development seeds 300-309, wind x2, 0.3-0.5 kg, most flights finished): Neural-Fly Q x k_s; and,
with the damping on, L1 (a, w_c), INDI cutoff, PID integral gain (the deck's settings were tuned without the damping).

Usage (from the repo root):
    python Code/neural_fly.py collect --workers 22
    python Code/neural_fly.py train
    python Code/neural_fly.py tune --workers 22
    python Code/neural_fly.py run --workers 22            # development seeds 300-319 and test seeds 200-204, wind x1 and x2, all loads
    python Code/neural_fly.py report
Outputs: Plots/neural_fly_tuning.md, Plots/neural_fly_settings.json, Plots/neural_fly_results.md / .json / .png;
model and flights in ../Capstone_local_files/neural_fly
"""

import argparse
import json
import os
import sys

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import armature_damping as AD  # noqa: E402
import extra_wind_aware as WA  # noqa: E402
from calib_compare import PLOTS, ROOT, SEEDS  # noqa: E402
from extra_reach import LOADS, TRAJS  # noqa: E402

LOCAL = Path(os.environ.get("CAPSTONE_NEURAL_FLY", ROOT.parent / "Capstone_local_files" / "neural_fly"))
DATA, FLIGHTS, MODEL = LOCAL / "training_data", LOCAL / "flights", LOCAL / "neural_fly_model.npz"
SETTINGS = PLOTS / "neural_fly_settings.json"
TRAIN_SEEDS = tuple(range(400, 416))
TRAIN_WINDS = (0.5, 1.0, 1.5, 2.0, 2.5)
TUNE_SEEDS, DEV_SEEDS = AD.TUNE_SEEDS, AD.DEV_SEEDS
EVERY = 5                       # physics steps per Neural-Fly update (100 Hz)
FC = 5.0                        # Hz: low-pass on phi's input and on the measured residual force
H = 4                           # features: 3 learned + a constant
NF_GRID = [(q, ks) for q in (1.0, 10.0, 100.0, 1000.0) for ks in (0.0, 1.0)]
LAM, R_NOISE, P0 = 0.01, 1.0, 1.0
# the compared methods: (label, where the flights are, variant)
METHODS = [("ours", "AD", "damp"), ("nf_d", "NF", "nf"), ("l1_d", "NF", "l1"), ("indi_d", "NF", "indi"), ("pidi_d", "NF", "pidi"),
           ("l1", "AD", "l1"), ("indi", "AD", "indi"), ("pidi", "AD", "pidi"), ("nf", "NF", "nf_nodamp"), ("oracle", "AD", "oracle")]
NAMES = {"ours": "Ours (wind-aware + arm damping)", "nf_d": "Neural-Fly + arm damping", "l1_d": "L1 + arm damping",
         "indi_d": "INDI + arm damping", "pidi_d": "PID-I + arm damping", "l1": "L1, no arm damping (deck)",
         "indi": "INDI, no arm damping (deck)", "pidi": "PID-I, no arm damping (deck)", "nf": "Neural-Fly, no arm damping",
         "oracle": "Ours told the true wind and mass (upper bound)"}
COLORS = {"ours": "#AB192D", "nf_d": "#2C6A8C", "l1_d": "#B7A079", "indi_d": "#7A6A4F", "pidi_d": "#4F4A3F", "l1": "#DDD0B8",
          "indi": "#C8BBA2", "pidi": "#A9A49A", "nf": "#9EC3D6", "oracle": "#222222"}
FAIR = ("ours", "nf_d", "l1_d", "indi_d", "pidi_d")


def quat(R):
    w = np.sqrt(max(1.0 + R[0, 0] + R[1, 1] + R[2, 2], 1e-12)) / 2
    q = np.array([w, (R[2, 1] - R[1, 2]) / (4 * w), (R[0, 2] - R[2, 0]) / (4 * w), (R[1, 0] - R[0, 1]) / (4 * w)])
    return q / np.linalg.norm(q)


class Phi:
    """phi(x) in numpy, from the trained (spectrally normalised) network."""

    def __init__(self, path):
        z = np.load(path)
        self.mu, self.sd = z["mu"], z["sd"]
        self.W = [z[f"W{i}"] for i in range(4)]
        self.b = [z[f"b{i}"] for i in range(4)]

    def __call__(self, x):
        h = (x - self.mu) / self.sd
        for i in range(3):
            h = np.maximum(self.W[i] @ h + self.b[i], 0.0)
        return np.append(self.W[3] @ h + self.b[3], 1.0)


class NeuralFlyEnv(AD.ArmDampEnv):
    def setup_nf(self, phi=None, q=10.0, ks=1.0, record=False):
        self.phi, self.Q, self.ks, self.record = phi, q, ks, record
        self.a_hat, self.P, self.f_nf = np.zeros((H, 3)), P0 * np.eye(H), np.zeros(3)
        du = EVERY * self.dt
        self.lp_x, self.lp_y, self.du, self.k_nf = WA.LowPass2(FC, du), WA.LowPass2(FC, du), du, 0
        self.nf_acc, self.rec = None, []
        orig, env = self.ctrl.compute, self

        def compute(x, v, R, Om, xd, vd, ad, b1d, Omega_d=None, Omega_d_dot=None):
            env._nf_update(x, v, R, Om, xd, vd)
            if env.phi is not None:
                ad = ad - env.f_nf / env.m_total           # lean into the learned residual force
            return orig(x, v, R, Om, xd, vd, ad, b1d, Omega_d, Omega_d_dot)
        self.ctrl.compute = compute

    def _estimate(self, s, f):
        super()._estimate(s, f)
        self.nf_acc = s.R @ s.acc                          # specific force, world frame (accelerometer)

    def _nf_update(self, x, v, R, Om, xd, vd):
        self.k_nf += 1
        if self.k_nf % EVERY or self.nf_acc is None:
            return
        T, m = float(self.f_hat_rotor.sum()), self.m_total
        sr = getattr(self, "servo_reading", None)
        q, qd = (sr[0], sr[1]) if sr is not None else (self.data.qpos[self.qadr], np.zeros(4))
        xin = np.concatenate([v, quat(R), self.f_hat_rotor, q, [self.m_hat], Om, qd])
        y = m * self.nf_acc - T * R[:, 2]                  # measured residual force
        xf, yf = self.lp_x(xin), self.lp_y(y)
        if self.record:
            self.rec.append(np.concatenate([[self.data.time], xf, yf]))
        if self.phi is None:
            return
        pf, pn = self.phi(xf), self.phi(xin)
        c = self.ctrl
        s = (v - vd) + (c.k_x / c.k_v) * (x - xd)
        # the composite adaptation law in its discrete Kalman-filter form (as Neural-Fly's own code runs it; explicit Euler on the
        # Riccati equation diverges at these gains): predict with the forgetting lam and the drift Q, correct with the measured y
        decay = 1.0 - LAM * self.du
        self.a_hat *= decay
        self.P = decay ** 2 * self.P + self.Q * self.du * np.eye(H)
        Pp = self.P @ pf
        K = Pp / (pf @ Pp + R_NOISE / self.du)
        self.a_hat = self.a_hat + np.outer(K, yf - pf @ self.a_hat) + self.ks * self.du * np.outer(self.P @ pn, s)
        self.P = self.P - np.outer(K, Pp)
        self.P = 0.5 * (self.P + self.P.T)
        f = pn @ self.a_hat
        n, lim = np.linalg.norm(f), 0.5 * m * WA.G
        self.f_nf = f * (lim / n) if n > lim else f


def flight_seed(traj, load, seed):
    return 10_000 * seed + 500 + 10 * TRAJS.index(traj) + LOADS.index(load)


def make_env(variant, traj, load, seed, wind, settings, phi=None):
    """variant: nf / nf_nodamp (Neural-Fly), l1 / indi / pidi (with the arm damping), with optional ',key=value' overrides."""
    base, p = variant.split(",")[0], dict(kv.split("=") for kv in variant.split(",")[1:])
    if base in ("nf", "nf_nodamp"):
        env = NeuralFlyEnv()
        env.start(traj, "payload", load, seed, flight_seed(traj, load, seed), wind)
        env.zeta = None if base == "nf_nodamp" else float(settings["zeta"])
        env.setup_nf(phi, float(p.get("q", settings.get("nf_q", 10.0))), float(p.get("ks", settings.get("nf_ks", 1.0))))
        return env
    s = dict(settings)
    if base == "l1":
        s["l1_a"], s["l1_wc"] = float(p.get("a", s["l1_a"])), float(p.get("wc", s["l1_wc"]))
    elif base == "indi":
        s["indi_fc"] = float(p.get("fc", s["indi_fc"]))
    elif base == "pidi":
        s["pidi_ki"] = float(p.get("ki", s["pidi_ki"]))
    env = AD.make_env(base, traj, load, seed, wind, s)
    env.zeta = float(settings["zeta"])                     # the same arm damping as ours
    return env


# ------------------------------------------------------------------ 1. training data
def collect_one(job):
    traj, load, seed, wind = job
    f = DATA / f"w{wind:g}_{traj}_{load:g}kg_seed{seed}.npy"
    if f.exists():
        return
    env = NeuralFlyEnv()
    env.start(traj, "payload", load, seed, flight_seed(traj, load, seed), wind)
    env.zeta = 1.0
    env.setup_nf(None, record=True)
    env.run()
    rec = np.asarray(env.rec, np.float32)
    if env.stats["crashed"] and len(rec):
        rec = rec[rec[:, 0] < rec[-1, 0] - 1.0]            # drop the last second before a crash
    np.save(f, rec)


def collect(workers):
    DATA.mkdir(parents=True, exist_ok=True)
    jobs = [(tr, l, s, w) for w in TRAIN_WINDS for tr in TRAJS for l in LOADS for s in TRAIN_SEEDS]
    with Pool(workers) as pool:
        for i, _ in enumerate(pool.imap_unordered(collect_one, jobs), 1):
            if i % 100 == 0:
                print(f"{i}/{len(jobs)}", flush=True)


# ------------------------------------------------------------------ 2. DAIML training
def train(iters=20000, seed=0):
    import copy

    import torch
    from torch import nn
    from torch.nn.utils.parametrizations import spectral_norm
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    flights = []
    for k, w in enumerate(TRAIN_WINDS):
        for f in sorted(DATA.glob(f"w{w:g}_*.npy")):
            r = np.load(f)
            r = r[r[:, 0] >= 1.0]                          # skip the take-off transient of the filters
            if len(r) >= 400:
                flights.append((r[:, 1:-3], r[:, -3:], k, int(f.stem.split("seed")[1])))
    val = [fl for fl in flights if fl[3] >= TRAIN_SEEDS[-2]]
    tr = [fl for fl in flights if fl[3] < TRAIN_SEEDS[-2]]
    X = np.concatenate([fl[0] for fl in tr])
    mu, sd = X.mean(0), X.std(0) + 1e-6
    print(f"{len(tr)} training flights, {len(val)} validation flights, {len(X)} samples", flush=True)
    t = lambda a: torch.as_tensor(a, dtype=torch.float32)

    class PhiNet(nn.Module):
        def __init__(self, n):
            super().__init__()
            self.l = nn.ModuleList([spectral_norm(nn.Linear(a, b)) for a, b in ((n, 50), (50, 60), (60, 50), (50, H - 1))])

        def forward(self, x):
            for i, layer in enumerate(self.l):
                x = layer(x)
                if i < 3:
                    x = torch.relu(x)
            return torch.cat([x, torch.ones_like(x[..., :1])], -1)

    phi = PhiNet(X.shape[1])
    disc = nn.Sequential(nn.Linear(H, 128), nn.ReLU(), nn.Linear(128, len(TRAIN_WINDS)))
    opt_p, opt_d = torch.optim.Adam(phi.parameters(), 5e-4), torch.optim.Adam(disc.parameters(), 5e-4)
    ce = nn.CrossEntropyLoss()
    WIN, B, ALPHA, GAMMA, ETA = 50, 16, 0.1, 10.0, 0.5
    AW, PW = 50, 10                                    # validation: adapt on 0.5 s, predict the next 0.1 s

    def window(fl):
        i = rng.integers(0, len(fl[0]) - WIN)
        idx = rng.permutation(WIN)
        x, y = (fl[0][i:i + WIN] - mu) / sd, fl[1][i:i + WIN]
        return t(x[idx[:WIN // 2]]), t(y[idx[:WIN // 2]]), t(x[idx[WIN // 2:]]), t(y[idx[WIN // 2:]])

    def adapt(pa, ya):
        a = torch.linalg.solve(pa.T @ pa + 1e-3 * torch.eye(H), pa.T @ ya)
        n = torch.linalg.norm(a)
        return a * (GAMMA / n) if n > GAMMA else a

    def evaluate(fls, n=400):
        r = np.random.default_rng(1)
        e_nf, e_c, e_0 = [], [], []
        with torch.no_grad():
            for _ in range(n):
                fl = fls[r.integers(len(fls))]
                i = r.integers(0, len(fl[0]) - AW - PW)
                x, y = t((fl[0][i:i + AW + PW] - mu) / sd), t(fl[1][i:i + AW + PW])
                pa, pt = phi(x[:AW]), phi(x[AW:])                     # adapt on 0.5 s, predict the next 0.1 s
                a = adapt(pa, y[:AW])
                e_nf.append(float(((pt @ a - y[AW:]) ** 2).mean()))
                e_c.append(float(((y[AW - PW:AW].mean(0) - y[AW:]) ** 2).mean()))
                e_0.append(float((y[AW:] ** 2).mean()))
        return np.sqrt(np.mean(e_nf)), np.sqrt(np.mean(e_c)), np.sqrt(np.mean(e_0))

    best = (np.inf, copy.deepcopy(phi.state_dict()))
    for it in range(1, iters + 1):
        loss_f, loss_d, batch = 0.0, 0.0, []
        for _ in range(B):
            fl = tr[rng.integers(len(tr))]
            xa, ya, xt, yt = window(fl)
            pa, pt = phi(xa), phi(xt)
            a = adapt(pa, ya)
            loss_f = loss_f + ((pt @ a - yt) ** 2).mean()
            lab = torch.full((len(xt),), fl[2], dtype=torch.long)
            loss_d = loss_d + ce(disc(pt), lab)
            batch.append((pt.detach(), lab))
        opt_p.zero_grad()
        ((loss_f - ALPHA * loss_d) / B).backward()
        opt_p.step()
        if rng.random() < ETA:
            opt_d.zero_grad()
            sum(ce(disc(p), l) for p, l in batch).backward()
            opt_d.step()
        if it % 1000 == 0:
            e = evaluate(val)
            print(f"iter {it}: fit {float(loss_f.detach()) / B:.3f} N^2, discriminator {float(loss_d.detach()) / B:.3f}; "
                  f"validation RMS (adapted phi / last 0.1 s mean / zero): %.3f / %.3f / %.3f N" % e, flush=True)
            if e[0] < best[0]:
                best = (e[0], copy.deepcopy(phi.state_dict()))
    phi.load_state_dict(best[1])                           # the iteration with the best validation fit
    phi.eval()
    with torch.no_grad():
        out = {"mu": mu, "sd": sd}
        for i, layer in enumerate(phi.l):
            out[f"W{i}"], out[f"b{i}"] = layer.weight.detach().numpy().astype(np.float64), layer.bias.detach().numpy().astype(np.float64)
    LOCAL.mkdir(parents=True, exist_ok=True)
    np.savez(MODEL, **out)
    e = evaluate(val)
    (PLOTS / "neural_fly_training.md").write_text(
        "# Neural-Fly training (DAIML) on seeds 400-415\n\n"
        f"{len(tr)} training flights (seeds 400-413), {len(val)} validation flights (seeds 414-415), {len(X)} samples at 100 Hz, "
        f"{iters} iterations, alpha {ALPHA}, windows of {WIN / 100:g} s.\n\n"
        "Residual force predicted over the next second after adapting a on the previous second (validation flights, RMS):\n\n"
        f"| Model | RMS error |\n|---|---|\n| Neural-Fly phi(x)^T a | {e[0]:.3f} N |\n| Constant force (mean of the last 0.1 s) | {e[1]:.3f} N |\n"
        f"| Zero | {e[2]:.3f} N |\n", encoding="utf-8")
    print("saved", MODEL, "validation RMS %.3f / %.3f / %.3f N" % e)


# ------------------------------------------------------------------ 3-4. tuning and runs
def stem(variant, traj, load, seed, wind):
    return f"{variant.replace(',', '_').replace('=', '')}_w{wind:g}_{traj}_{load:g}kg_seed{seed}"


_PHI = None


def fly(job):
    global _PHI
    variant, traj, load, seed, wind, settings = job
    f = FLIGHTS / f"{stem(variant, traj, load, seed, wind)}.npz"
    if f.exists():
        return
    if variant.startswith("nf") and _PHI is None:
        _PHI = Phi(MODEL)
    env = make_env(variant, traj, load, seed, wind, settings, _PHI)
    L, _ = env.run()
    np.savez_compressed(f, log=L, crashed=env.stats["crashed"])


def pool_run(jobs, workers):
    FLIGHTS.mkdir(parents=True, exist_ok=True)
    todo = [j for j in jobs if not (FLIGHTS / f"{stem(*j[:5])}.npz").exists()]
    print(f"{len(todo)} flights", flush=True)
    with Pool(min(workers, max(len(todo), 1))) as pool:
        for i, _ in enumerate(pool.imap_unordered(fly, todo), 1):
            if i % 100 == 0:
                print(f"{i}/{len(todo)}", flush=True)


def load_flight(where, variant, traj, load, seed, wind):
    if where == "AD":
        return np.load(AD.FLIGHTS / f"{AD.stem(variant, traj, load, seed, wind)}.npz")
    return np.load(FLIGHTS / f"{stem(variant, traj, load, seed, wind)}.npz")


def tune(workers):
    base = json.loads(AD.SETTINGS.read_text())
    groups = {"nf": [f"nf,q={q:g},ks={k:g}" for q, k in NF_GRID], "l1": [f"l1,a={a:g},wc={wc:g}" for a, wc in AD.L1_GRID],
              "indi": [f"indi,fc={fc:g}" for fc in AD.INDI_GRID], "pidi": [f"pidi,ki={k:g}" for k in AD.KI_GRID]}
    jobs = [(v, tr, l, s, 2.0, base) for g in groups.values() for v in g for tr in TRAJS for l in AD.HEAVY for s in TUNE_SEEDS]
    pool_run(jobs, workers)
    lines = ["# Tuning with the arm damping on (development seeds 300-309, wind x2, 0.3-0.5 kg, 60 flights per setting)", "",
             "The setting that finishes the most flights is kept (ties: the first listed). Ours keeps its settings.", ""]
    chosen = dict(base)
    for g, vs in groups.items():
        lines += [f"## {g}", "", "| Setting | Finished |", "|---|---|"]
        best = None
        for v in vs:
            k = sum(not bool(load_flight("NF", v, tr, l, s, 2.0)["crashed"]) for tr in TRAJS for l in AD.HEAVY for s in TUNE_SEEDS)
            lines.append(f"| {v} | {k} of 60 ({100 * k / 60:.0f} %) |")
            if best is None or k > best[1]:
                best = (v, k)
        p = dict(kv.split("=") for kv in best[0].split(",")[1:])
        key = {"nf": [("nf_q", "q"), ("nf_ks", "ks")], "l1": [("l1_a", "a"), ("l1_wc", "wc")], "indi": [("indi_fc", "fc")], "pidi": [("pidi_ki", "ki")]}[g]
        for k_s, k_p in key:
            chosen[k_s] = float(p[k_p])
        lines += ["", f"Chosen: **{best[0]}** ({best[1]} of 60).", ""]
    SETTINGS.write_text(json.dumps(chosen, indent=1))
    (PLOTS / "neural_fly_tuning.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def run(workers):
    S = json.loads(SETTINGS.read_text())
    jobs = [(v, tr, l, s, w, S) for v in ("nf", "l1", "indi", "pidi", "nf_nodamp") for w in AD.WINDS for tr in TRAJS for l in LOADS
            for s in SEEDS + DEV_SEEDS]
    pool_run(jobs, workers)


# ------------------------------------------------------------------ 5. report
def tracking(L):
    e = np.linalg.norm(L[:, 1:4] - L[:, 4:7], axis=1) * 100
    return float(np.sqrt(np.mean(e[L[:, 0] >= 2.0] ** 2)))


def report():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from scipy.stats import wilcoxon
    S = json.loads(SETTINGS.read_text())
    rows = {}
    for lab, where, var in METHODS:
        for w in AD.WINDS:
            for tr in TRAJS:
                for l in LOADS:
                    for s in SEEDS + DEV_SEEDS:
                        z = load_flight(where, var, tr, l, s, w)
                        rows[(lab, w, tr, l, s)] = (bool(z["crashed"]), tracking(z["log"]))
    json.dump([dict(method=k[0], wind=k[1], traj=k[2], load=k[3], seed=k[4], crashed=v[0], tracking_cm=v[1]) for k, v in rows.items()],
              open(PLOTS / "neural_fly_results.json", "w"), indent=0)
    out = ["# Ours against Neural-Fly and the re-tuned baselines, every method with the same arm damping", "",
           f"Settings (tuned on development seeds 300-309, wind x2, heavy loads, damping on): {json.dumps(S)}. Ours and the 'deck' rows: "
           "Plots/armature_settings.json. Neural-Fly trained on seeds 400-415 (Plots/neural_fly_training.md).", "",
           "Tracking error = RMS distance from the path from t = 2 s to the end of the flight (cm), the metric papers report. A crash ends a "
           "flight early, so the error of finished flights alone flatters methods that crash in the hard flights; the **paired** columns use "
           "only the flights that all five damped methods (ours, Neural-Fly, L1, INDI, PID-I) finished, so every method is scored on the same "
           "flights.", ""]
    S_plot = {}
    for split, seeds in (("Development seeds 300-319", DEV_SEEDS), ("Test seeds 200-204 (run once)", SEEDS)):
        for w in AD.WINDS:
            for grp, loads in (("all loads 0.1-0.5 kg", LOADS), ("heavy 0.3-0.5 kg", AD.HEAVY)):
                keys = [(w, tr, l, s) for tr in TRAJS for l in loads for s in seeds]
                common = [k for k in keys if all(not rows[(m,) + k][0] for m in FAIR)]
                out += [f"## {split}, wind x{w:g}, {grp} ({len(keys)} flights each; {len(common)} finished by all five damped methods)", "",
                        "| Method | Finished | Tracking, own finished flights (mean / median) | Tracking, paired (mean / median) | Paired vs ours (wins of ours, Wilcoxon p) |",
                        "|---|---|---|---|---|"]
                ours_c = np.array([rows[("ours",) + k][1] for k in common])
                for lab, _, _ in METHODS:
                    fin = [rows[(lab,) + k][1] for k in keys if not rows[(lab,) + k][0]]
                    pc = np.array([rows[(lab,) + k][1] for k in common])
                    cmp = ""
                    if lab != "ours" and len(common) >= 5:
                        p = wilcoxon(ours_c, pc).pvalue
                        cmp = f"{int(np.sum(ours_c < pc))} of {len(common)}, p = {p:.1g}"
                    out.append(f"| {NAMES[lab]} | {len(fin)} of {len(keys)} ({100 * len(fin) / len(keys):.0f} %) | "
                               f"{np.mean(fin):.1f} / {np.median(fin):.1f} cm | {np.mean(pc):.1f} / {np.median(pc):.1f} cm | {cmp} |")
                    S_plot[(split[:3], w, grp[:3], lab)] = (100 * len(fin) / len(keys), float(np.mean(pc)) if len(pc) else np.nan)
                out.append("")
    (PLOTS / "neural_fly_results.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))
    show = ("ours", "nf_d", "l1_d", "indi_d", "pidi_d", "l1", "indi", "pidi")
    fig, axes = plt.subplots(1, 3, figsize=(17, 4.8))
    panels = [("Dev", "hea", 0, "Heavy loads: flights finished (%)"), ("Dev", "all", 1, "All loads: tracking error, paired (cm RMS)"),
              ("Dev", "hea", 1, "Heavy loads: tracking error, paired (cm RMS)")]
    x, wd = np.arange(len(AD.WINDS)), 0.84 / len(show)
    for ax, (sp, g, idx, title) in zip(axes, panels):
        for i, lab in enumerate(show):
            b = ax.bar(x + (i - (len(show) - 1) / 2) * wd, [S_plot[(sp, w, g, lab)][idx] for w in AD.WINDS], wd, color=COLORS[lab], label=NAMES[lab])
            ax.bar_label(b, fmt="%.0f", fontsize=7)
        ax.set_title(title, fontsize=10); ax.set_xticks(x, [f"wind x{w:g}" for w in AD.WINDS]); ax.grid(axis="y", alpha=0.3)
    h, lab = axes[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", ncol=4, fontsize=8, frameon=False)
    fig.suptitle("Development seeds 300-319: ours vs Neural-Fly and re-tuned baselines, all with the same arm damping")
    fig.tight_layout(rect=(0, 0.12, 1, 1)); fig.savefig(PLOTS / "neural_fly_results.png", dpi=130); plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["collect", "train", "tune", "run", "report"])
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--iters", type=int, default=20000)
    a = p.parse_args()
    {"collect": lambda: collect(a.workers), "train": lambda: train(a.iters), "tune": lambda: tune(a.workers),
     "run": lambda: run(a.workers), "report": report}[a.mode]()
# Cups_Y1106
