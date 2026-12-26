"""
General flight-control benchmark in our MuJoCo simulator (Phase 1 of the independent-validation plan).

Why: every earlier comparison is on our own task (parcel pickup and carry on two paths in one gust model). This asks whether our
controller is a good flight controller in general or only on the task it was designed for. Nothing here changes the existing
simulator or the existing experiments: new paths, wind models and the bare robot are added at run time in this module only.

Controllers (all frozen at their pre-registered settings; nothing is tuned on these scenarios):
  ours           our controller as a flight controller: payload-aware gains, weighed arm damping, wind observer + feed-forward,
                 gust stiffening (no parcel-specific add-ons)
  ours_deployed  ours as deployed for parcel carrying: + 0.40 g acceleration cap, wind-aware heading and heading integral
  geo            plain geometric (SE(3)) controller: fixed gains, no mass estimate, no payload-aware gains, no arm damping, no observer
  pidi, indi, l1, nf (Neural-Fly), nmpc (NMPC + DOB): the five baselines exactly as in the paper (note: they share our payload
                 layers - mass estimate, payload-aware gains, arm damping - and differ in disturbance rejection)
Robot configurations:
  bare    arm links made almost massless (1 g each, joint armature 0.01 so the joints stay numerically well behaved), no parcel;
          every controller is told the true load (none), so this tests the flight controller alone
  arm     the aerial manipulator, arm moving as in the paper, no parcel (grasp of 0 kg at 5 s)
  loaded  the aerial manipulator picking up an unknown parcel at 5 s (0.1-0.5 kg, balanced over the scenarios)
Tests (30 scenarios each, seeds 20000-20029, identical for every controller):
   1 hover, calm                  2 hover, steady wind 2-6 m/s       3 hover, strong gusts            4 hover, unknown parcel
   5 line, calm                   6 circle, calm                     7 circle, strong gusts           8 figure eight, calm
   9 figure eight, strong gusts  10 3D helix, moderate gusts        11 random waypoints, unknown parcel
  12 random waypoints, combined (strong gusts + steady wind 2 m/s + robot mass +-10 % + 2x sensor noise + 10 ms delay)
  13 hover, push (0.1 s horizontal push of one robot weight at 8 s)
  14 figure eight, an unseen turbulence model (second-order filtered turbulence + discrete 1-cosine gusts + rotating mean wind)
  15 agile circle, calm (r 1.5 m at 2.4 m/s, 0.39 g centripetal)
Metrics: completion (tilt 100 deg / 5 m / floor), position RMSE and maximum deviation (from 2 s), share of flights always within
10 / 50 / 100 cm, attitude RMSE (angle between the thrust axis and each controller's own commanded thrust axis), rotor saturation,
rotor induced power (momentum-theory estimate), controller computation time per call, settling time after the push (test 13).

    python Code/paper/benchmark.py run            # flies what is missing (Capstone_local_files/paper/benchmark)
    python Code/paper/benchmark.py report         # Plots/benchmark/general_benchmark_mujoco.md
"""
import json
import re
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as H  # noqa: E402
import score as S  # noqa: E402
import am_env  # noqa: E402
import load_env  # noqa: E402
import real_sim as RS  # noqa: E402
import analytic_load  # noqa: E402
import armature_damping as AD  # noqa: E402
import neural_fly as N  # noqa: E402
import nmpc_dob  # noqa: E402
import quadrotor_sim as QS  # noqa: E402

G = 9.81
SEEDS = list(range(20000, 20030))                       # phase 1; scenario index i flies seed 20000 + i (Addendum F: dev 21000-21009, test 22000-22029)


def seed_of(i):
    return 20000 + i
OUT = H.OUT / "benchmark"
PLOTS = H.PLOTS / "benchmark"
NEW = ("hover", "figure8", "agile_circle")
RANDOM = [f"random{s}" for s in SEEDS]
DEPLOYED = H.DEPLOYED
CTRLS = ("ours", "ours_deployed", "geo", "geo_payload", "pidi", "indi", "l1", "nf", "nmpc", "nmpc_track")
LABEL = {"ours": "Ours", "ours_deployed": "Ours (deployed: cap + heading)", "geo": "Geometric (plain SE(3))",
         "geo_payload": "Payload-aware geometric (ours without wind handling)", "pidi": "PID + I",
         "indi": "INDI", "l1": "L1 adaptive", "nf": "Neural-Fly", "nmpc": "NMPC + DOB (paper setting)",
         "nmpc_track": "NMPC + DOB (tuned for tracking)"}
TESTS = {
    1: ("Hover, calm", "hover", 0.0, "none", ("bare", "arm")),
    2: ("Hover, steady wind 2-6 m/s", "hover", 0.0, "steady", ("bare", "arm")),
    3: ("Hover, strong gusts", "hover", 2.0, "none", ("bare", "arm")),
    4: ("Hover, unknown parcel", "hover", 0.0, "none", ("loaded",)),
    5: ("Line, calm", "line", 0.0, "none", ("bare", "arm")),
    6: ("Circle, calm", "circle", 0.0, "none", ("bare", "arm")),
    7: ("Circle, strong gusts", "circle", 2.0, "none", ("bare", "arm", "loaded")),
    8: ("Figure eight, calm", "figure8", 0.0, "none", ("bare", "arm")),
    9: ("Figure eight, strong gusts", "figure8", 2.0, "none", ("bare", "arm", "loaded")),
    10: ("3D helix, moderate gusts", "spiral", 1.0, "none", ("bare", "arm", "loaded")),
    11: ("Random waypoints, unknown parcel", "random", 0.0, "none", ("loaded",)),
    12: ("Random waypoints, combined disturbances", "random", 2.0, "combined", ("bare", "arm", "loaded")),
    13: ("Hover, push of one robot weight for 0.1 s", "hover", 0.0, "push", ("bare", "arm")),
    14: ("Figure eight, unseen turbulence model", "figure8", 0.0, "turbulence", ("bare", "arm", "loaded")),
    15: ("Agile circle 2.4 m/s, calm", "agile_circle", 0.0, "none", ("bare", "arm")),
}
T_PUSH, PUSH_DT = 8.0, 0.1


# ------------------------------------------------------------------ run-time additions (this process only)
_pp = am_env.path_point


def path_point(name, p):
    z = np.zeros(3)
    if name == "hover":
        return np.array([0.0, 0.0, am_env.Z0]), z, z.copy()
    if name == "figure8":                                  # lemniscate of Gerono, 1.2 m, about 0.5-0.7 m/s
        A, w = 1.2, 0.4
        s, c, s2, c2 = np.sin(w * p), np.cos(w * p), np.sin(2 * w * p), np.cos(2 * w * p)
        return (np.array([A * s, A / 2 * s2, am_env.Z0]), np.array([A * w * c, A * w * c2, 0.0]),
                np.array([-A * w ** 2 * s, -2 * A * w ** 2 * s2, 0.0]))
    if name == "agile_circle":
        r, w = 1.5, 1.6
        c, s = np.cos(w * p), np.sin(w * p)
        return np.array([r * c, r * s, am_env.Z0]), np.array([-r * w * s, r * w * c, 0.0]), np.array([-r * w ** 2 * c, -r * w ** 2 * s, 0.0])
    return _pp(name, p)


_pr = load_env.path_reference


def path_reference(name, t):
    if name in NEW:
        return am_env.reference(name, t)
    return _pr(name, t)


am_env.path_point = path_point
for _m in (load_env, RS, nmpc_dob):
    _m.path_reference = path_reference
load_env.LoadEnv.path_reference = staticmethod(path_reference)
_EXT_T = list(H.TRAJS) + [n for n in (*NEW, "circle", "spiral", *RANDOM) if n not in H.TRAJS]
_EXT_L = list(H.LOADS) + [0.0]
for _m in (AD, N, H):                                      # flight-seed lookups accept the new paths and the empty load
    _m.TRAJS, _m.LOADS = _EXT_T, _EXT_L

_qs_compute = QS.SE3Controller.compute


def _compute(self, x, v, R, Om, xd, vd, xdd, b1d, *a, **k):
    """Records the angle between the thrust axis and this controller's own commanded thrust axis (attitude error)."""
    A = -self.k_x * (np.asarray(x) - xd) - self.k_v * (np.asarray(v) - vd) + self.m * self.g * self.e3 + self.m * np.asarray(xdd)
    n = float(np.linalg.norm(A))
    if n > 1e-6:
        self._att = float(np.degrees(np.arccos(np.clip(np.asarray(R)[:, 2] @ (A / n), -1.0, 1.0))))
    return _qs_compute(self, x, v, R, Om, xd, vd, xdd, b1d, *a, **k)


QS.SE3Controller.compute = _compute

_PUSH = {"F": None}
_proxy_step = H._MjProxy.mj_step


def _mj_step(m, d):
    F = _PUSH["F"]
    if F is not None and T_PUSH <= d.time < T_PUSH + PUSH_DT:
        d.xfrc_applied[_PUSH["body"], :3] += F
    return _proxy_step(RS.mujoco, m, d)


RS.mujoco.mj_step = _mj_step


def bare_xml():
    f = OUT / "bare_quadrotor.xml"
    if not f.exists():
        txt = Path(am_env.MODEL_PATH).read_text()
        for b in ("link1", "link2", "link3", "hand"):
            i = txt.index(f'<body name="{b}"')
            j = txt.index("<inertial", i)
            k = txt.index("/>", j)
            seg = re.sub(r'mass="[^"]*"', 'mass="0.001"', txt[j:k])
            seg = re.sub(r'diaginertia="[^"]*"', 'diaginertia="1e-07 1e-07 1e-07"', seg)
            txt = txt[:j] + seg + txt[k:]
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(txt)
    return f


class _SeriesRNG:
    """Imposes a given wind series w_k: real_sim updates wind = a wind + c sqrt(1-a^2) normal(3), so normal(3) returns the input
    that makes the next wind exactly w_{k+1}. Other draws pass through."""

    def __init__(self, rng, W, a):
        self.rng, self.W, self.k, self.a = rng, W, 0, a
        self.c = np.array([1.0, 1.0, 0.3]) * np.sqrt(1 - a ** 2)

    def normal(self, *a, size=None, **kw):
        if size == 3:
            k = min(self.k, len(self.W) - 2)
            self.k += 1
            return (self.W[k + 1] - self.a * self.W[k]) / self.c
        return self.rng.normal(*a, size=size, **kw)

    def __getattr__(self, name):
        if name in ("rng", "W", "k", "a", "c"):
            raise AttributeError(name)
        return getattr(self.rng, name)


def turbulence(seed, dt, T=H.DURATION + 1.0):
    """Unseen wind model: second-order filtered turbulence (sigma 1.2 m/s horizontal, 0.4 vertical, 0.8 s + 0.8 s), discrete 1-cosine
    gusts (Poisson 0.25 /s, 2-4 m/s, 0.8-2 s, random horizontal direction) and a mean wind of 1-2 m/s rotating at up to 0.3 rad/s."""
    r = np.random.default_rng(seed + 777)
    n = int(T / dt) + 2
    t = np.arange(n) * dt
    a = np.exp(-dt / 0.8)
    sig = np.array([1.2, 1.2, 0.4])
    u, w = np.zeros(3), np.zeros((n, 3))
    x = np.zeros(3)
    for k in range(1, n):                                  # two cascaded first-order filters
        u = a * u + np.sqrt(1 - a ** 2) * r.normal(size=3)
        x = a * x + (1 - a) * u
        w[k] = x
    w = sig * w / np.maximum(w[n // 10:].std(0), 1e-9)       # scaled to the stated intensity
    for t0 in np.cumsum(r.exponential(4.0, 20)):
        if t0 > T:
            break
        D, A, th = r.uniform(0.8, 2.0), r.uniform(2.0, 4.0), r.uniform(0, 2 * np.pi)
        m = (t >= t0) & (t < t0 + D)
        w[m, 0] += A / 2 * (1 - np.cos(2 * np.pi * (t[m] - t0) / D)) * np.cos(th)
        w[m, 1] += A / 2 * (1 - np.cos(2 * np.pi * (t[m] - t0) / D)) * np.sin(th)
    U, th0, om = r.uniform(1.0, 2.0), r.uniform(0, 2 * np.pi), r.uniform(-0.3, 0.3)
    w[:, 0] += U * np.cos(th0 + om * t)
    w[:, 1] += U * np.sin(th0 + om * t)
    w[0] = 0.0
    w[:min(n, int(1.0 / dt))] *= np.linspace(0, 1, min(n, int(1.0 / dt)))[:, None]       # wind fades in over the first second
    return w


# ------------------------------------------------------------------ one flight
def scenario(test, config, i):
    name, traj, wind, kind, _ = TESTS[test]
    seed = seed_of(i)
    r = np.random.default_rng(seed * 100 + test)
    if traj == "random":
        traj = f"random{seed}"
    load = 0.0 if config != "loaded" else H.LOADS[i % len(H.LOADS)]
    pert = {}
    if kind == "steady":
        th = r.uniform(0, 2 * np.pi)
        pert["steady"] = list(float(r.uniform(2.0, 6.0)) * np.array([np.cos(th), np.sin(th), 0.0]))
    if kind == "combined":
        th = r.uniform(0, 2 * np.pi)
        pert.update(steady=list(2.0 * np.array([np.cos(th), np.sin(th), 0.0])), mass=float(r.uniform(0.9, 1.1)), noise=2.0, latency_ms=10)
    push = None
    if kind == "push":
        th = r.uniform(0, 2 * np.pi)
        push = np.array([np.cos(th), np.sin(th), 0.0])
    if config == "bare":
        pert["armature"] = 0.01
    return dict(traj=traj, load=load, seed=seed, wind=wind, pert=pert, push=push, turb=kind == "turbulence")


def stem(ctrl, test, config, i):
    return f"{ctrl}_t{test:02d}_{config}_s{seed_of(i)}"


def ctrl_spec(ctrl):
    """'ours_deployed+ti1+task' -> ('ours_deployed', {'att_ti': 1.0, 'cap_task': True}) (Addendum F variants, harness.variant_pert)."""
    base, *mods = ctrl.split("+")
    return base, H.variant_pert(mods)


def make(ctrl, sc, cfg):
    method = "ours" if ctrl == "ours_deployed" else ctrl
    if method == "geo":
        env = AD.make_env("payload", sc["traj"], sc["load"], sc["seed"], sc["wind"], {"zeta": 1.0})
        env.zeta, env.gains, env.method, env.WN_ATT = None, False, "none", 10.0
    elif method == "geo_payload":                        # our payload layers (mass estimate, payload-aware gains, weighed arm damping),
        env = H.METHODS["abl_ff0_g0_weighed_m1"](sc["traj"], sc["load"], sc["seed"], sc["wind"], H.method_params("ours", cfg))   # no wind handling
    elif method == "nmpc_track":                         # its best-tracking setting from the paper's tuning seeds (exploratory section)
        p = json.loads((H.OUT / "nmpc_track_setting.json").read_text())
        env = H.METHODS["nmpc"](sc["traj"], sc["load"], sc["seed"], sc["wind"], H.method_params("nmpc", cfg, p))
    else:
        env = H.METHODS[method](sc["traj"], sc["load"], sc["seed"], sc["wind"], H.method_params(method, cfg))
    return env


def fly(job):
    ctrl, test, config, i = job
    f = OUT / f"{stem(ctrl, test, config, i)}.npz"
    if f.exists():
        return str(f)
    base, extra = ctrl_spec(ctrl)
    import gc
    gc.collect()
    cfg = H.load_config()
    sc = scenario(test, config, i)
    H._restore_globals()
    paths = (am_env, load_env, analytic_load)
    orig_paths = [m.MODEL_PATH for m in paths]
    try:
        if config == "bare":
            for m in paths:
                m.MODEL_PATH = bare_xml()
        env = make(base, sc, cfg)
    finally:
        for m, p in zip(paths, orig_paths):
            m.MODEL_PATH = p
    pert = dict(sc["pert"], **(DEPLOYED if base == "ours_deployed" else {}), **extra)
    H.apply_perturbation(env, pert, H.flight_seed(sc["traj"], sc["load"], sc["seed"]))
    if sc["turb"]:
        env.rrng = _SeriesRNG(env.rrng, turbulence(sc["seed"], env.dt), env.wind_a)
    if config == "bare":
        env.method = "none"                                # no parcel: every controller is told the true load (none)
    _PUSH["F"] = None if sc["push"] is None else sc["push"] * float(env.m) * G
    _PUSH["body"] = env.drone
    env.CRASH_TILT, env.CRASH_DIST = 1e9, 1e9
    tc, oc = [], env.controller

    def controller(st, t):
        t0 = time.perf_counter()
        out = oc(st, t)
        tc.append(time.perf_counter() - t0)
        return out
    env.controller = controller
    floor = env.model.geom("floor").id
    fmax = RS.F_ROTOR_MAX
    rows, floor_t, blew_up, n_grip, grip_now = [], np.nan, False, 0, np.nan
    try:
        while env.data.time < H.DURATION - 1e-9:
            env.physics_step()
            if env.stats["crashed"]:
                blew_up = True
                break
            d = env.data
            if any(d.contact[k].geom1 == floor or d.contact[k].geom2 == floor for k in range(d.ncon)):
                floor_t = d.time
                break
            if env.stats["n"] % H.EVERY:
                continue
            g = getattr(env, "grip", None)
            if g is not None and len(g) > n_grip:
                n_grip, grip_now = len(g), g[-1]
            r = env.log[-1]
            fr = np.clip(np.asarray(env.f_rotor, float), 0.0, None)
            rows.append([r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[-1], float(np.max(fr)) / fmax,
                         grip_now if d.time > H.T_GRAB else np.nan, float(np.hypot(*env.wind_x[:2])), float(env.m_hat),
                         float(getattr(env.ctrl, "_att", np.nan)), float(np.sum(fr ** 1.5)) / np.sqrt(2 * 1.225 * np.pi * 0.0635 ** 2)])
        err = ""
    except Exception as e:                                 # recorded, never dropped
        blew_up, err = True, str(e)[:300]
    _PUSH["F"] = None
    RS.mujoco.drag_scale = 1.0
    L = np.asarray(rows, np.float32).reshape(-1, 14)
    f.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(f, log=L, floor_t=floor_t, blew_up=blew_up, error=err, ctrl_us=np.asarray(tc, np.float32)[::50] * 1e6,
                        sc=json.dumps({k: (v.tolist() if isinstance(v, np.ndarray) else v) for k, v in sc.items()}))
    return str(f)


def jobs():
    out = []
    for test, (_, _, _, _, configs) in TESTS.items():
        for config in configs:
            for i in range(len(SEEDS)):
                for c in CTRLS:
                    out.append((c, test, config, i))
    return out


def fly_budgeted(job):
    import compute_profile as CP
    with CP.token():
        return fly(job)


def run(workers=22, job_list=None):
    from multiprocessing import Pool
    bare_xml()
    all_jobs = jobs() if job_list is None else job_list
    todo = [j for j in all_jobs if not (OUT / f"{stem(*j)}.npz").exists()]
    todo.sort(key=lambda j: j[0] != "nmpc")                # the slowest controller first
    print(f"benchmark: {len(todo)} of {len(all_jobs)} flights to fly", flush=True)
    import compute_profile as CP                           # shared CPU budget (compute_profile.py); flights unchanged
    CP.limit_threads(); CP.below_normal()
    with Pool(min(workers, CP.budget(), max(len(todo), 1)), initializer=CP.worker_init) as pool:
        for k, _ in enumerate(pool.imap_unordered(fly_budgeted, todo, chunksize=1), 1):
            if k % 200 == 0 or k == len(todo):
                print(f"benchmark: {k}/{len(todo)}", flush=True)


# ------------------------------------------------------------------ metrics and report
def metrics(ctrl, test, config, i):
    z = np.load(OUT / f"{stem(ctrl, test, config, i)}.npz", allow_pickle=False)
    L, ft, bu = z["log"].astype(float), float(z["floor_t"]), bool(z["blew_up"])
    fail = S.fail_time(L[:, :12], ft, bu, dist=1.0) if len(L) else 0.0     # the mission rule: never more than 1 m off, no crash, no floor
    m = dict(done=fail is None, us=float(np.median(z["ctrl_us"])) if len(z["ctrl_us"]) else np.nan)
    if not len(L):
        return dict(m, rmse=np.nan, maxdev=np.inf, att=np.nan, sat=np.nan, power=np.nan, settle=np.nan)
    e = np.linalg.norm(L[:, 1:4] - L[:, 4:7], axis=1)
    sel = L[:, 0] >= 2.0
    m.update(rmse=float(np.sqrt(np.mean(e[sel] ** 2))) * 100 if m["done"] else np.nan,
             maxdev=float(e[sel].max()) * 100 if (m["done"] and sel.any()) else np.inf,
             att=float(np.sqrt(np.nanmean(L[sel, 12] ** 2))) if m["done"] else np.nan,
             sat=float(np.mean(L[sel, 8] >= 0.99)) * 100 if m["done"] else np.nan,
             power=float(np.mean(L[sel, 13])) if m["done"] else np.nan, settle=np.nan)
    if test == 13 and m["done"]:
        after = L[:, 0] >= T_PUSH + PUSH_DT
        t, ea = L[after, 0], e[after]
        ok = ea < 0.05
        settle = np.nan
        for k in range(len(t)):                            # first time it stays within 5 cm for 1 s
            j = np.searchsorted(t, t[k] + 1.0)
            if j <= len(t) and ok[k:j].all() and j > k:
                settle = float(t[k] - (T_PUSH + PUSH_DT))
                break
        m["settle"] = settle
    return m


def report():
    rows, summary = [], {}
    PLOTS.mkdir(parents=True, exist_ok=True)
    md = ["# General flight-control benchmark (our MuJoCo simulator)", "",
          "Phase 1 of the independent-validation plan: 15 general tasks, 3 robot configurations, 30 scenarios each (seeds "
          f"{SEEDS[0]}-{SEEDS[-1]}), identical for every controller; every controller frozen at its paper settings (no tuning on these "
          "scenarios; NMPC + DOB is also shown with its best-tracking setting from the paper's tuning seeds). Completed = never more than "
          "1 m from the reference, no crash, no floor contact (the mission rule). Position RMSE, maximum deviation, attitude RMSE, rotor saturation and power are over completed flights (from 2 s); "
          "'within' counts failed flights as not within. Attitude error = angle between the thrust axis and the controller's own "
          "commanded thrust axis. Power: momentum-theory rotor induced power (estimate). See `Code/paper/benchmark.py`.", ""]
    for test, (name, _, _, _, configs) in TESTS.items():
        for config in configs:
            M = {c: [metrics(c, test, config, i) for i in range(len(SEEDS))] for c in CTRLS
                 if all((OUT / f"{stem(c, test, config, i)}.npz").exists() for i in range(len(SEEDS)))}
            if not M:
                continue
            md += [f"## {test}. {name} - {config}", "",
                   "| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us)"
                   + (" | Settling (s) |" if test == 13 else " |"),
                   "|---|---|---|---|---|---|---|---|---" + ("|---|" if test == 13 else "|")]
            for c, F in M.items():
                f = lambda k: np.nanmedian([x[k] for x in F]) if any(np.isfinite(x[k]) for x in F) else np.nan
                within = [100 * np.mean([x["maxdev"] <= tol for x in F]) for tol in (10, 50, 100)]
                score = float(np.median([x["rmse"] if x["done"] else np.inf for x in F]))
                rec = dict(test=test, config=config, ctrl=c, score=score, done=100 * np.mean([x["done"] for x in F]), rmse=f("rmse"), maxdev=f("maxdev"),
                           w10=within[0], w50=within[1], w100=within[2], att=f("att"), sat=f("sat"), power=f("power"), us=f("us"), settle=f("settle"),
                           settle_n=int(sum(np.isfinite(x["settle"]) for x in F)))
                rows.append(rec)
                md.append(f"| {LABEL[c]} | {rec['done']:.0f} % | {rec['rmse']:.1f} | {rec['maxdev']:.1f} | {within[0]:.0f} / {within[1]:.0f} / {within[2]:.0f} % | "
                          f"{rec['att']:.2f} | {rec['sat']:.1f} | {rec['power']:.0f} | {rec['us']:.0f}"
                          + (f" | {rec['settle']:.2f} ({rec['settle_n']}/30 settle) |" if test == 13 else " |"))
            md.append("")
    # overall: rank of each controller in every test-configuration by its median per-flight RMSE, a failed flight counting as worst
    cells = sorted({(r["test"], r["config"]) for r in rows})
    rank = {c: [] for c in CTRLS}
    for cell in cells:
        R = [r for r in rows if (r["test"], r["config"]) == cell]
        key = lambda r: r["score"]
        for k, r in enumerate(sorted(R, key=key), 1):
            rank[r["ctrl"]].append(k)
    md += ["## Overall", "", f"{len(cells)} test-configurations. Rank 1 = lowest median position RMSE over the 30 flights, a failed flight counting as the worst "
           "possible (so a controller that fails more than half the flights ranks below every one that does not).", "",
           "| Controller | Mean rank | Ranked first | Mean completion | Median of median RMSE (cm) |", "|---|---|---|---|---|"]
    for c in sorted((c for c in CTRLS if rank[c]), key=lambda c: np.mean(rank[c])):
        R = [r for r in rows if r["ctrl"] == c]
        md.append(f"| {LABEL[c]} | {np.mean(rank[c]):.2f} | {sum(k == 1 for k in rank[c])} | {np.mean([r['done'] for r in R]):.1f} % | "
                  f"{np.nanmedian([r['rmse'] for r in R]):.1f} |")
    md += ["", "## By robot configuration", "", "| Controller | Unknown parcel: completion | Unknown parcel: median RMSE (cm) | No parcel: completion | "
           "No parcel: median RMSE (cm) |", "|---|---|---|---|---|"]
    for c in sorted((c for c in CTRLS if rank[c]), key=lambda c: np.mean(rank[c])):
        lo = [r for r in rows if r["ctrl"] == c and r["config"] == "loaded"]
        no = [r for r in rows if r["ctrl"] == c and r["config"] != "loaded"]
        md.append(f"| {LABEL[c]} | {np.mean([r['done'] for r in lo]):.1f} % | {np.nanmedian([r['rmse'] for r in lo]):.1f} | "
                  f"{np.mean([r['done'] for r in no]):.1f} % | {np.nanmedian([r['rmse'] for r in no]):.1f} |")
    md += ["", "## Which part helps (unknown parcel)", "", "| Comparison | What it isolates | Completion | Median RMSE (cm) |", "|---|---|---|---|"]
    lo = lambda c: [r for r in rows if r["ctrl"] == c and r["config"] == "loaded"]
    cm = lambda c: (np.mean([r["done"] for r in lo(c)]), np.nanmedian([r["rmse"] for r in lo(c)]))
    for a_, b_, what in (("geo", "geo_payload", "our payload layers (mass estimate, payload-aware gains, arm damping)"),
                         ("geo_payload", "ours", "our wind handling (feed-forward, gust stiffening)")):
        if lo(a_) and lo(b_):
            (ca, ra), (cb, rb) = cm(a_), cm(b_)
            md.append(f"| {LABEL[a_]} -> {LABEL[b_]} | {what} | {ca:.1f} -> {cb:.1f} % | {ra:.1f} -> {rb:.1f} |")
    md += ["", "The payload-aware L1, INDI, PID + I and Neural-Fly rows above compare other disturbance-rejection methods on top of the same "
           "payload layers. Original published versions of those controllers are compared in phase 2 (independent benchmark)."]
    md += ["", "## Notes", "",
           "- The simulator gives every motor a random gain error (about 5 %, `real_sim.py`). Our controller and every baseline built on "
           "the same geometric core have no integral action, so this leaves a steady tilt error of a few degrees and a hover offset of "
           "15-30 cm in calm air. PID + I removes it with its position integral, which is why it has the lowest error without a parcel. "
           "Control check (3 seeds, bare hover): with the motor gains set equal, ours and PID + I both hover within 1 cm.",
           "- Every baseline except the plain geometric controller shares our payload layers (mass estimate, payload-aware gains, arm "
           "damping); they differ only in disturbance rejection. The plain geometric controller shows what those layers are worth.",
           "- 'Ours (deployed)' adds the 0.40 g acceleration cap tuned for parcel delivery; it cannot follow the 2.4 m/s agile circle "
           "(about 0.39 g of path acceleration plus feedback) and fails it every time."]
    (PLOTS / "general_benchmark_mujoco.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    json.dump(rows, open(OUT / "summary.json", "w"), indent=1, default=float)
    print("\n".join(md[-(len(CTRLS) + 4):]))


# ------------------------------------------------------------------ Addendum F: integral action and parcel-only acceleration cap
F_CELLS = ((1, "bare"), (1, "arm"), (8, "bare"), (8, "arm"), (2, "bare"), (2, "arm"), (7, "loaded"), (14, "loaded"), (15, "bare"), (15, "arm"))
F_TRACK = F_CELLS[:6]                                      # no-parcel tracking: hover calm, figure eight calm, hover steady wind
F_LOADED = ((7, "loaded"), (14, "loaded"))
F_AGILE = ((15, "bare"), (15, "arm"))
F_DEV_IDX, F_TEST_IDX = range(1000, 1010), range(2000, 2030)          # seeds 21000-21009 (development), 22000-22029 (test)
F_DEV_MODS = ("", "+task", "+ti0.5+task", "+ti1+task", "+ti2+task", "+ti4+task", "+ki1+task", "+ki4+task")
F_MISSION_SEEDS_DEV, F_MISSION_SEEDS_TEST = range(300, 320), range(1200, 1220)
F_SETTING = PLOTS / "addendum_f_setting.json"


def f_tag(mods):
    return "_F" + (mods.replace("+", "_") if mods else "_v1")


def f_mission_jobs(stage, mods_list):
    cfg = H.load_config()
    seeds = F_MISSION_SEEDS_DEV if stage == "dev" else F_MISSION_SEEDS_TEST
    jobs = []
    for mods in mods_list:
        pert = dict(H.DEPLOYED, **H.variant_pert(mods.split("+")))
        p = H.method_params("ours", cfg)
        for w in (1.0, 2.0):
            for tr in cfg["trajs"]:
                for l in cfg["loads"]:
                    for sd in seeds:
                        jobs.append((f"addf_{stage}", "ours", tr, l, sd, w, p, pert, f_tag(mods)))
    return jobs


def f_mission(stage, mods):
    """Per mission flight: (seed, wind, path, load, delivered) with the paper's rule (never 1 m off, no crash, no floor, no slip)."""
    cfg, out = H.load_config(), []
    seeds = F_MISSION_SEEDS_DEV if stage == "dev" else F_MISSION_SEEDS_TEST
    for w in (1.0, 2.0):
        for tr in cfg["trajs"]:
            for l in cfg["loads"]:
                for sd in seeds:
                    z = np.load(H.OUT / f"addf_{stage}" / f"{H.stem('ours', tr, l, sd, w, f_tag(mods))}.npz", allow_pickle=False)
                    L = z["log"].astype(float)
                    ok = len(L) > 0 and S.delivered(L, float(z["floor_t"]), bool(z["blew_up"]), dist=1.0)
                    out.append((sd, w, tr, l, bool(ok)))
    return out


def f_versions():
    best = json.loads(F_SETTING.read_text())["integral"]
    v = {"V1": "ours_deployed", "V3": "ours_deployed+task"}
    if best:
        v.update(V2=f"ours_deployed+{best}", V4=f"ours_deployed+{best}+task")
    return dict(sorted(v.items()))


def f_cell_metrics(ctrl, cells, idx):
    return [metrics(ctrl, t, c, i) for t, c in cells for i in idx]


def f_score(M):
    return float(np.median([m["rmse"] if m["done"] else np.inf for m in M]))


def addf_dev():
    """Development flights: benchmark cells on seeds 21000-21009 and the delivery mission on seeds 300-319 (all loads, both winds)."""
    run(job_list=[("ours_deployed" + m, t, c, i) for m in F_DEV_MODS for t, c in F_CELLS for i in F_DEV_IDX])
    H.run_jobs(f_mission_jobs("dev", F_DEV_MODS), 22, "addf_dev")


def addf_select():
    """Selection rule fixed in PREREGISTRATION.md (Addendum F) before any development flight."""
    ref = "+task"
    rows = {}
    for m in F_DEV_MODS:
        c = "ours_deployed" + m
        rows[m] = dict(delivered=int(sum(r[-1] for r in f_mission("dev", m))),
                       agile=int(sum(x["done"] for x in f_cell_metrics(c, F_AGILE, F_DEV_IDX))),
                       loaded=int(sum(x["done"] for x in f_cell_metrics(c, F_LOADED, F_DEV_IDX))),
                       track=f_score(f_cell_metrics(c, F_TRACK, F_DEV_IDX)))
    r0 = rows[ref]
    cands = [m for m in F_DEV_MODS if m not in ("", ref)]
    ok = [m for m in cands if rows[m]["delivered"] >= r0["delivered"] - 4 and rows[m]["agile"] >= r0["agile"]
          and rows[m]["loaded"] >= r0["loaded"] - 1]

    def gentle(m):                                         # larger ti / smaller ki = gentler
        x = float(m.split("+")[1][2:])
        return x if m.startswith("+ti") else -x
    best = None
    if ok:
        lo = min(rows[m]["track"] for m in ok)
        best = max((m for m in ok if rows[m]["track"] <= lo + 0.5), key=gentle)
    md = ["# Addendum F development results (seeds 21000-21009 benchmark cells, 300-319 delivery mission)", "",
          "| Variant (on top of the deployed controller) | Delivered (of 400) | Agile circle completed (of 20) | Parcel cells completed (of 20) | "
          "No-parcel tracking, median RMSE (cm) | Eligible |", "|---|---|---|---|---|---|"]
    for m in F_DEV_MODS:
        r = rows[m]
        el = "reference" if m in ("", ref) else ("yes" if m in ok else "no")
        md.append(f"| {m or '(none: V1)'} | {r['delivered']} | {r['agile']} | {r['loaded']} | {r['track']:.1f} | {el}"
                  f"{' **selected**' if m == best else ''} |")
    integral = best.replace("+task", "").lstrip("+") if best else None
    md += ["", f"Selected integral: {integral or 'none (no candidate eligible)'}."]
    (PLOTS / "addendum_f_dev.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    F_SETTING.write_text(json.dumps({"integral": integral, "rows": rows}, indent=1))
    print("\n".join(md))


def addf_test():
    v = f_versions()
    ctrls = list(v.values()) + ["pidi"]
    run(job_list=[(c, t, cf, i) for c in ctrls for t, cf in F_CELLS for i in F_TEST_IDX])
    H.run_jobs(f_mission_jobs("test", [c.replace("ours_deployed", "") for c in v.values()]), 22, "addf_test")


def _holm(p):
    order, out, run_max = sorted(p, key=p.get), {}, 0.0
    for k, h in enumerate(order):
        run_max = max(run_max, min(1.0, p[h] * (len(p) - k)))
        out[h] = run_max
    return out


def addf_report():
    from scipy.stats import binomtest, wilcoxon
    v = f_versions()
    keys = list(v) + ["PIDI"]
    M = {k: {cell: [metrics(c, *cell, i) for i in F_TEST_IDX] for cell in F_CELLS} for k, c in dict(v, PIDI="pidi").items()}
    mis = {k: f_mission("test", c.replace("ours_deployed", "")) for k, c in v.items()}
    allc = lambda k, cells: [x for c in cells for x in M[k][c]]
    md = ["# Addendum F test (fresh seeds 22000-22029 benchmark cells, 1200-1219 delivery mission)", "",
          f"Versions: {', '.join(f'{k} = {c}' for k, c in v.items())}. The integral was chosen on the development seeds "
          "(Plots/benchmark/addendum_f_dev.md) and frozen before these flights.", ""]
    res = {}
    if "V4" in v:
        a = np.array([x["rmse"] if x["done"] else 1e4 for x in allc("V1", F_TRACK)])
        b = np.array([x["rmse"] if x["done"] else 1e4 for x in allc("V4", F_TRACK)])
        p = {"HF1": float(wilcoxon(a, b, alternative="greater").pvalue)}
        a2 = np.array([x["done"] for x in allc("V1", F_AGILE)], bool)
        b2 = np.array([x["done"] for x in allc("V4", F_AGILE)], bool)
        n01, n10 = int(np.sum(~a2 & b2)), int(np.sum(a2 & ~b2))
        p["HF2"] = float(binomtest(n01, n01 + n10, 0.5, alternative="greater").pvalue) if n01 + n10 else 1.0
        holm = _holm(p)
        diff = {sd: [] for sd in F_MISSION_SEEDS_TEST}
        for r1, r4 in zip(mis["V1"], mis["V4"]):
            assert r1[:4] == r4[:4]
            diff[r1[0]].append(float(r4[-1]) - float(r1[-1]))
        per = np.array([np.mean(diff[sd]) for sd in F_MISSION_SEEDS_TEST])
        rng = np.random.default_rng(0)
        boot = np.array([rng.choice(per, len(per)).mean() for _ in range(10000)])
        lb = float(np.quantile(boot, 0.05)) * 100
        d1, d4 = 100 * np.mean([r[-1] for r in mis["V1"]]), 100 * np.mean([r[-1] for r in mis["V4"]])
        md += ["## Hypotheses", "", "| Hypothesis | Result | Test | Holds |", "|---|---|---|---|",
               f"| HF1: V4 tracks more closely than V1 without a parcel (180 paired flights) | median RMSE {f_score(allc('V1', F_TRACK)):.1f} -> "
               f"{f_score(allc('V4', F_TRACK)):.1f} cm | Wilcoxon, Holm p = {holm['HF1']:.2g} | {'yes' if holm['HF1'] < 0.05 else 'no'} |",
               f"| HF2: V4 completes the agile circle more often than V1 (60 paired flights) | {int(a2.sum())} -> {int(b2.sum())} of 60 "
               f"(+{n01} / -{n10}) | exact McNemar, Holm p = {holm['HF2']:.2g} | {'yes' if holm['HF2'] < 0.05 else 'no'} |",
               f"| HF3: V4 delivers at most 5 points fewer parcels than V1 (400 missions each) | {d1:.1f} -> {d4:.1f} % | one-sided 95 % "
               f"lower bound {lb:+.1f} points (seed bootstrap) | {'yes' if lb > -5 else 'no'} |", ""]
        res = dict(p=p, holm=holm, HF3_lower_bound_points=lb, HF2_discordant=[n01, n10])
    md += ["## All versions", "", "| Version | Delivered (mission, of 400) | No-parcel tracking median RMSE (cm) | Agile circle completed (of 60) | "
           "Parcel cells completed (of 60) | Parcel cells median RMSE (cm) |", "|---|---|---|---|---|---|"]
    for k in keys:
        dl = f"{100 * np.mean([r[-1] for r in mis[k]]):.1f} %" if k in mis else "-"
        md.append(f"| {k if k != 'PIDI' else 'PID + I (reference)'} | {dl} | {f_score(allc(k, F_TRACK)):.1f} | "
                  f"{sum(x['done'] for x in allc(k, F_AGILE))} | {sum(x['done'] for x in allc(k, F_LOADED))} | {f_score(allc(k, F_LOADED)):.1f} |")
    md += ["", "## Per cell (completed of 30, median RMSE of completed flights in cm)", "",
           "| Cell | " + " | ".join(k if k != "PIDI" else "PID + I" for k in keys) + " |", "|---|" + "---|" * len(keys)]
    for cell in F_CELLS:
        vals = []
        for k in keys:
            r = [x["rmse"] for x in M[k][cell] if x["done"]]
            vals.append(f"{len(r)}/30, {np.median(r):.1f}" if r else "0/30")
        md.append(f"| {cell[0]}. {TESTS[cell[0]][0]} - {cell[1]} | " + " | ".join(vals) + " |")
    (PLOTS / "addendum_f_test.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    json.dump(res, open(OUT / "addendum_f_test.json", "w"), indent=1)
    print("\n".join(md))


# ------------------------------------------------------------------ Addendum H: torque disturbance observer
H_KS = (5, 10, 20, 40, 0.5, 1, 2)                          # Addendum H, then Addendum H2 (slow observer)
H_V4 = "+ki4+task"
H_MODS = tuple(f"+ki4+task+tdo{k:g}" for k in H_KS)
H_SETTING = PLOTS / "addendum_h_setting.json"
H_TEST_IDX = range(3000, 3030)                             # seeds 23000-23029
H_MISSION_SEEDS_TEST = range(1300, 1320)
AQB_RES = H.OUT.parent / "adaptivequadbench" / "results"


def _seeds_for(stage):
    return F_MISSION_SEEDS_DEV if stage == "dev" else H_MISSION_SEEDS_TEST


def h_mission_jobs(stage, mods_list):
    cfg, jobs = H.load_config(), []
    for mods in mods_list:
        pert = dict(H.DEPLOYED, **H.variant_pert(mods.split("+")))
        p = H.method_params("ours", cfg)
        for w in (1.0, 2.0):
            for tr in cfg["trajs"]:
                for l in cfg["loads"]:
                    for sd in _seeds_for(stage):
                        jobs.append((f"addh_{stage}" if stage != "dev" else "addf_dev", "ours", tr, l, sd, w, p, pert, f_tag(mods)))
    return jobs


def h_mission(stage, mods):
    cfg, out = H.load_config(), []
    folder = "addf_dev" if stage == "dev" else f"addh_{stage}"
    for w in (1.0, 2.0):
        for tr in cfg["trajs"]:
            for l in cfg["loads"]:
                for sd in _seeds_for(stage):
                    z = np.load(H.OUT / folder / f"{H.stem('ours', tr, l, sd, w, f_tag(mods))}.npz", allow_pickle=False)
                    L = z["log"].astype(float)
                    out.append((sd, w, tr, l, bool(len(L) > 0 and S.delivered(L, float(z["floor_t"]), bool(z["blew_up"]), dist=1.0))))
    return out


def addh_dev():
    run(job_list=[("ours_deployed" + m, t, c, i) for m in H_MODS for t, c in F_CELLS for i in F_DEV_IDX])
    H.run_jobs(h_mission_jobs("dev", H_MODS), 22, "addh_dev")


def _aqb_score(ctrl, seed=7):
    vals = []
    for e in ("no", "wind", "uncertainty", "force", "torque", "rotoreff", "payload"):
        for t in ("random", "hover", "circle"):
            X = json.loads((AQB_RES / f"cells_s{seed}" / f"{ctrl}_{e}_{t}.json").read_text())
            vals.append(np.log(np.median([x["rmse"] if x["ok_paper"] else 10.0 for x in X])))
    return float(np.mean(vals))


def addh_select():
    rows = {}
    for m in (H_V4,) + H_MODS:
        c = "ours_deployed" + m
        k = m.split("tdo")[1] if "tdo" in m else None
        rows[m] = dict(delivered=int(sum(r[-1] for r in h_mission("dev", m))),
                       agile=int(sum(x["done"] for x in f_cell_metrics(c, F_AGILE, F_DEV_IDX))),
                       loaded=int(sum(x["done"] for x in f_cell_metrics(c, F_LOADED, F_DEV_IDX))),
                       track=f_score(f_cell_metrics(c, F_TRACK, F_DEV_IDX)),
                       aqb=_aqb_score("ours_v4" if k is None else f"ours_v5k{k}"))
    r0 = rows[H_V4]
    ok = [m for m in H_MODS if rows[m]["delivered"] >= r0["delivered"] - 4 and rows[m]["agile"] >= r0["agile"] and rows[m]["loaded"] >= r0["loaded"] - 1]
    best = None
    if ok:
        lo = min(rows[m]["aqb"] for m in ok)
        tie = [m for m in ok if rows[m]["aqb"] <= lo + np.log(1.02)]
        best = min(tie, key=lambda m: float(m.split("tdo")[1]))
    md = ["# Addendum H development results (MuJoCo seeds 21000-21009 and 300-319; AdaptiveQuadBench seed 7)", "",
          "| Variant | MuJoCo delivered (of 400) | Agile circle (of 20) | Parcel cells (of 20) | MuJoCo no-parcel tracking (cm) | "
          "AdaptiveQuadBench score (mean log median RMSE; lower is better) | Eligible |", "|---|---|---|---|---|---|---|"]
    for m in (H_V4,) + H_MODS:
        r = rows[m]
        md.append(f"| {'V4' if m == H_V4 else 'V4 + torque observer K = ' + m.split('tdo')[1]} | {r['delivered']} | {r['agile']} | {r['loaded']} | "
                  f"{r['track']:.1f} | {r['aqb']:.3f} (median {np.exp(r['aqb']):.3f} m) | "
                  f"{'reference' if m == H_V4 else ('yes' if m in ok else 'no')}{' **selected**' if m == best else ''} |")
    k = float(best.split("tdo")[1]) if best else None
    md += ["", f"Selected: {'K = %g /s' % k if k else 'none (no candidate eligible)'}."]
    (PLOTS / "addendum_h_dev.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    H_SETTING.write_text(json.dumps({"tdo_k": k, "rows": rows}, indent=1))
    print("\n".join(md))


def h_versions():
    k = json.loads(H_SETTING.read_text())["tdo_k"]
    return {"V1": "", "V4": H_V4, "V5": f"{H_V4}+tdo{k:g}"}


def addh_test():
    v = h_versions()
    run(job_list=[("ours_deployed" + m, t, c, i) for m in v.values() for t, c in F_CELLS for i in H_TEST_IDX])
    H.run_jobs(h_mission_jobs("test", list(v.values())), 22, "addh_test")


def addh_report():
    v = h_versions()
    M = {k: {cell: [metrics("ours_deployed" + m, *cell, i) for i in H_TEST_IDX] for cell in F_CELLS} for k, m in v.items()}
    mis = {k: h_mission("test", m) for k, m in v.items()}
    allc = lambda k, cells: [x for c in cells for x in M[k][c]]
    diff = {sd: [] for sd in H_MISSION_SEEDS_TEST}
    for r4, r5 in zip(mis["V4"], mis["V5"]):
        assert r4[:4] == r5[:4]
        diff[r4[0]].append(float(r5[-1]) - float(r4[-1]))
    per = np.array([np.mean(diff[sd]) for sd in H_MISSION_SEEDS_TEST])
    rng = np.random.default_rng(0)
    lb = float(np.quantile([rng.choice(per, len(per)).mean() for _ in range(10000)], 0.05)) * 100
    md = ["# Addendum H, MuJoCo test (fresh seeds 23000-23029 benchmark cells, 1300-1319 delivery mission)", "",
          f"Versions: {', '.join(f'{k} = ours_deployed{m}' for k, m in v.items())}.", "",
          f"**HH3 (non-inferiority):** delivered V4 {100 * np.mean([r[-1] for r in mis['V4']]):.1f} % -> V5 {100 * np.mean([r[-1] for r in mis['V5']]):.1f} %; "
          f"one-sided 95 % lower bound {lb:+.1f} points; {'holds' if lb > -5 else 'fails'} (margin -5).", "",
          "| Version | Delivered (of 400) | No-parcel tracking median RMSE (cm) | Agile circle (of 60) | Parcel cells completed (of 60) | Parcel cells median RMSE (cm) |",
          "|---|---|---|---|---|---|"]
    for k in v:
        md.append(f"| {k} | {100 * np.mean([r[-1] for r in mis[k]]):.1f} % | {f_score(allc(k, F_TRACK)):.1f} | {sum(x['done'] for x in allc(k, F_AGILE))} | "
                  f"{sum(x['done'] for x in allc(k, F_LOADED))} | {f_score(allc(k, F_LOADED)):.1f} |")
    md += ["", "| Cell | " + " | ".join(v) + " |", "|---|" + "---|" * len(v)]
    for cell in F_CELLS:
        vals = []
        for k in v:
            r = [x["rmse"] for x in M[k][cell] if x["done"]]
            vals.append(f"{len(r)}/30, {np.median(r):.1f}" if r else "0/30")
        md.append(f"| {cell[0]}. {TESTS[cell[0]][0]} - {cell[1]} | " + " | ".join(vals) + " |")
    (PLOTS / "addendum_h_mujoco_test.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    {"run": run, "report": report, "addf_dev": addf_dev, "addf_select": addf_select, "addf_test": addf_test,
     "addf_report": addf_report, "addh_dev": addh_dev, "addh_select": addh_select, "addh_test": addh_test,
     "addh_report": addh_report}[sys.argv[1]]()
# Cups_Y1106
