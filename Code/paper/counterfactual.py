"""
Before any further RL: why do the remaining missions fail, and could a better short command sequence have saved them?

Setting: ours at its best fixed setting from sup_sweep (tilt stiffness 8.8835, cap 0.40 g, no smoothing), heavy loads, strong gusts,
development seeds 300-319 (120 flights, of which ~31 % fail the mission = finished + delivered + never more than 1 m off the path).

  diagnose   replays every failed flight (the simulation is deterministic, checked against the stored log) and records, around the
             first failure event: the split of the gripper acceleration into base translation / base rotation / arm motion, rotor
             saturation, whether the acceleration cap was active, wind-observer error (simulation truth, for diagnosis only), mass-estimate
             error and tracking error. Each failure gets one primary category (earliest event).
  rescue     counterfactual: replays each failed flight with a bounded residual added to the final horizontal acceleration command for a
             short window just before its first failure event (start 0.4 s or 0.2 s before, end 0.1 s after), 8 directions x 3 sizes,
             then lets the unchanged controller finish the mission. The future wind is the recorded one, so this is an ORACLE upper bound
             on what any online corrector could achieve, not a deployable result. Control: the same search with a negligible size
             (0.005 g) measures how often a flight is "rescued" only because any tiny change re-rolls the chaotic gust interaction.
             A zero residual reproduces the original failure (determinism check).

  harm       the same 0.1 g residuals on the 83 successful flights, at a pseudo event time drawn (fixed per flight) from the failed
             flights' event times: how often would a correction break a mission that currently succeeds?
  snap       the robot's own measurements at each decision time (window start) of all 120 flights, for the learnability check:
             tracking errors, gripper acceleration, tilt, body rates, wind-force estimate, mass estimate, time since the grasp

  learn      learnability check (no simulation): from the robot's own measurements at the decision time, predict which of the 16
             corrections (0.1 g) save the mission. L2 logistic regression on action-relative features (cosine between the correction
             direction and each measured vector), leave-one-flight-out over the 37 failed flights; the chooser takes the correction
             with the highest predicted success. Compared with a random correction and with the oracle. The same chooser (trained on
             all failed flights) is then applied to the 83 successful flights to count missions it would break.

    python Code/paper/counterfactual.py diagnose | rescue | harm | snap | learn
Outputs: Capstone_local_files/paper/counterfactual/{diagnose,rescue,harm,snap}.json
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as H  # noqa: E402
import score as S  # noqa: E402

G = 9.81
WIND, SEEDS, TAG = 2.0, range(300, 320), "_k89_c40_t0"
PERT = {"wind_heading": True, "yaw_ti": 0.5, "acc_cap": 0.40 * G, "att_wn": 8.8835, "cmd_tau": 0.0}   # identical to the sweep flight
OUT = H.OUT / "counterfactual"
WINDOWS = ((-0.4, 0.1), (-0.2, 0.1))                    # residual window relative to the first failure event (s)
SIZES = (0.005, 0.05, 0.10)                             # residual size (g); 0.005 g is the chaos control
DIRS = 8


def events(L, ft, bu):
    """First times of: slip (start of the first 50 ms run above 0.5 g), path deviation > 1 m, failure under the primary rule."""
    t = L[:, 0]
    over = np.nan_to_num(L[:, 9], nan=0.0) > 0.5 * G
    run, t_slip = 0, None
    for i, o in enumerate(over):
        run = run + 1 if o else 0
        if run >= 5:
            t_slip = float(t[i - 4]); break
    d = np.linalg.norm(L[:, 1:4] - L[:, 4:7], axis=1)
    t_dev = float(t[np.argmax(d > 1.0)]) if (d > 1.0).any() else None
    return dict(slip=t_slip, dev=t_dev, fail=S.fail_time(L, ft, bu))


def mission(L, ft, bu):
    return bool(S.fail_time(L, ft, bu, dist=1.0) is None and S.delivered(L, ft, bu))


def failed_flights():
    cfg = H.load_config()
    out = []
    for tr in cfg["trajs"]:
        for l in cfg["heavy"]:
            for sd in SEEDS:
                L, ft, bu = S.load("sup_sweep", "ours", tr, l, sd, WIND, TAG)
                if not mission(L, ft, bu):
                    ev = events(L, ft, bu)
                    cand = {k: v for k, v in ev.items() if v is not None}
                    kind = min(cand, key=cand.get)
                    out.append(dict(traj=tr, load=l, seed=sd, kind=kind, t_ev=cand[kind], **{f"t_{k}": v for k, v in ev.items()}))
    return out


def ok_flights(F):
    """The successful flights, each with a pseudo event time drawn from the failed flights' event times (fixed per flight)."""
    cfg, bad, out = H.load_config(), {(f["traj"], f["load"], f["seed"]) for f in F}, []
    times = sorted(f["t_ev"] for f in F)
    for tr in cfg["trajs"]:
        for l in cfg["heavy"]:
            for sd in SEEDS:
                if (tr, l, sd) not in bad:
                    r = np.random.default_rng(H.flight_seed(tr, l, sd))
                    out.append(dict(traj=tr, load=l, seed=sd, kind="ok", t_ev=float(times[r.integers(len(times))])))
    return out


def quat_R(q):
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def diagnose_one(f):
    cfg = H.load_config()
    H._restore_globals()
    env = H.METHODS["ours"](f["traj"], f["load"], f["seed"], WIND, H.method_params("ours", cfg))
    H.apply_perturbation(env, PERT, H.flight_seed(f["traj"], f["load"], f["seed"]))
    env.CRASH_TILT, env.CRASH_DIST = 1e9, 1e9
    floor = env.model.geom("floor").id
    rec = {k: [] for k in ("t", "hand", "base", "q", "rotor", "demand", "Fh", "Ftrue", "grip", "err", "mhat")}
    n_grip, grip_now = 0, np.nan
    t_end = min(f["t_ev"] + 1.0, H.DURATION)
    while env.data.time < t_end - 1e-9:
        env.physics_step()
        d = env.data
        if env.stats["crashed"] or any(d.contact[i].geom1 == floor or d.contact[i].geom2 == floor for i in range(d.ncon)):
            break
        if env.stats["n"] % H.EVERY:
            continue
        g = getattr(env, "grip", None)
        if g is not None and len(g) > n_grip:
            n_grip, grip_now = len(g), g[-1]
        r = env.log[-1]
        rec["t"].append(d.time); rec["hand"].append(d.xipos[env.hand].copy()); rec["base"].append(d.xpos[env.drone].copy())
        rec["q"].append(d.xquat[env.drone].copy()); rec["rotor"].append(float(np.max(env.f_rotor)) / H.RS.F_ROTOR_MAX)
        rec["demand"].append(float(getattr(env, "_acc_demand", 0.0))); rec["Fh"].append(np.asarray(env.Fh, float)[:3].copy())
        rec["Ftrue"].append(d.xfrc_applied[env.drone, :3].copy()); rec["grip"].append(grip_now if d.time > H.T_GRAB else np.nan)
        rec["err"].append(float(np.linalg.norm(np.asarray(r[1:4]) - np.asarray(r[4:7])))); rec["mhat"].append(float(env.m_hat))
    R = {k: np.asarray(v, float) for k, v in rec.items()}
    L, ft, bu = S.load("sup_sweep", "ours", f["traj"], f["load"], f["seed"], WIND, TAG)
    n = min(len(L), len(R["t"]))
    replay_err = float(np.nanmax(np.abs(np.nan_to_num(L[:n, 9]) - np.nan_to_num(R["grip"][:n])))) if n else np.nan
    # decomposition (as in the earlier study): rigid-point second difference with the hand frozen in the body frame
    dt, Hh, Bb = 0.01, R["hand"], R["base"]
    Rs = [quat_R(q) for q in R["q"]]
    ah = (Hh[2:] - 2 * Hh[1:-1] + Hh[:-2]) / dt ** 2
    ab = (Bb[2:] - 2 * Bb[1:-1] + Bb[:-2]) / dt ** 2
    rig = np.zeros_like(ah)
    for k in range(1, len(Hh) - 1):
        rb = Rs[k].T @ (Hh[k] - Bb[k])
        pts = [Bb[j] + Rs[j] @ rb for j in (k - 1, k, k + 1)]
        rig[k - 1] = (pts[2] - 2 * pts[1] + pts[0]) / dt ** 2
    tt = R["t"][1:-1]
    win = (tt >= f["t_ev"] - 0.05) & (tt <= f["t_ev"] + 0.06)          # the failure moment (the 50 ms slip run, padded)
    pre = (R["t"] >= f["t_ev"] - 0.3) & (R["t"] <= f["t_ev"] + 0.05)
    u = ah[win] / np.maximum(np.linalg.norm(ah[win], axis=1), 1e-9)[:, None]
    proj = [float(np.mean(np.sum(x[win] * u, 1)) / G) if win.any() else np.nan for x in (ab, rig - ab, ah - rig)]
    m_tot = env.m_total
    obs_err = np.linalg.norm((R["Fh"] - R["Ftrue"])[:, :2], axis=1) / (m_tot * G)
    return dict(f, replay_err=replay_err, proj_base=proj[0], proj_rot=proj[1], proj_arm=proj[2],
                rotor_pre=float(R["rotor"][pre].max()) if pre.any() else np.nan,
                cap_active=float(np.mean(R["demand"][pre] > 0.40 * G)) if pre.any() else np.nan,
                demand_pre=float(R["demand"][pre].max() / G) if pre.any() else np.nan,
                obs_err_pre=float(obs_err[pre].mean()) if pre.any() else np.nan, obs_err_flight=float(np.median(obs_err[R["t"] > H.T_GRAB + 1])),
                wind_pre=float(np.linalg.norm(R["Ftrue"][pre, :2], axis=1).max() / (m_tot * G)) if pre.any() else np.nan,
                err_pre=float(R["err"][pre].max()) if pre.any() else np.nan,
                mhat_err=float(abs(R["mhat"][-1] - f["load"])))


def candidates(f):
    """(label, size_g, window) residuals for one failed flight; a zero residual first (determinism check)."""
    out = [("zero", 0.0, WINDOWS[0], 0.0)]
    for w in WINDOWS:
        for s in SIZES:
            for k in range(DIRS):
                out.append((f"{s:g}g_{w[0]:g}s_{45 * k}deg", s, w, 2 * np.pi * k / DIRS))
    return out


def harm_candidates(f):
    return [c for c in candidates(f) if c[1] == 0.10]


def snap_one(f):
    """The robot's own measurements at the two decision times (window starts) of one flight."""
    cfg = H.load_config()
    H._restore_globals()
    env = H.METHODS["ours"](f["traj"], f["load"], f["seed"], WIND, H.method_params("ours", cfg))
    H.apply_perturbation(env, PERT, H.flight_seed(f["traj"], f["load"], f["seed"]))
    env.CRASH_TILT, env.CRASH_DIST = 1e9, 1e9
    todo = sorted(f["t_ev"] + w[0] for w in WINDOWS)
    hand, xd, out = [], [], {}
    while todo and env.data.time < H.DURATION - 1e-9:
        env.physics_step()
        d = env.data
        hand.append(d.xipos[env.hand].copy()); xd.append(np.asarray(env.log[-1][4:7], float))
        hand, xd = hand[-11:], xd[-11:]
        if d.time >= todo[0] - 1e-9 and len(hand) == 11:
            R = d.xmat[env.drone].reshape(3, 3)
            dt5 = 5 * env.dt
            a_hand = (hand[-1] - 2 * hand[-6] + hand[-11]) / dt5 ** 2      # gripper accelerometer (10 ms second difference)
            v = d.qvel[0:3]; vd = (xd[-1] - xd[-6]) / dt5
            w_world = R @ d.qvel[3:6]
            r = d.xipos[env.hand] - d.xpos[env.drone]
            x = np.asarray(env.log[-1][1:4], float)
            out[round(todo[0] - f["t_ev"], 3)] = dict(
                ep=(x - xd[-1])[:2].tolist(), ev=(v - vd)[:2].tolist(), vd=vd[:2].tolist(), a_hand=a_hand[:2].tolist(),
                tilt=R[:2, 2].tolist(), rotv=np.cross(w_world, r)[:2].tolist(), r=r[:2].tolist(), Fh=np.asarray(env.Fh, float)[:2].tolist(),
                w=float(np.linalg.norm(w_world[:2])), a_hand_n=float(np.linalg.norm(a_hand)), mhat=float(env.m_hat),
                since=float(d.time - H.T_GRAB), gust=float(np.sqrt(getattr(env, "g2", 0.0)) / (0.0324 * env.m_total * G)),
                demand=float(getattr(env, "_acc_demand", 0.0)))
            todo.pop(0)
    return dict(key=[f["traj"], f["load"], f["seed"]], kind=f["kind"], t_ev=f["t_ev"], snap=out)


def rescue_one(job):
    f, (label, s, w, ang) = job
    cfg = H.load_config()
    pert = dict(PERT, res_acc=[f["t_ev"] + w[0], f["t_ev"] + w[1], s * G * np.cos(ang), s * G * np.sin(ang)])
    try:
        r = H.fly("ours", f["traj"], f["load"], f["seed"], WIND, H.method_params("ours", cfg), pert)
    except Exception as e:  # recorded, never dropped
        return dict(key=[f["traj"], f["load"], f["seed"]], label=label, size=s, win=w[0], error=str(e)[:200])
    L, ft, bu = r["log"].astype(float), float(r["floor_t"]), bool(r["blew_up"])
    ev = events(L, ft, bu)
    first_gone = (ev["slip"] is None or ev["slip"] > f["t_ev"] + 0.3) if f["kind"] == "slip" else None
    return dict(key=[f["traj"], f["load"], f["seed"]], label=label, size=s, win=w[0], mission=mission(L, ft, bu),
                finished=S.fail_time(L, ft, bu) is None, delivered=S.delivered(L, ft, bu), first_gone=first_gone,
                t_slip=ev["slip"], trk=S.tracking(L) if S.fail_time(L, ft, bu) is None else None)


VECS = ("ep", "ev", "vd", "a_hand", "tilt", "rotv", "r", "Fh")


def features(snap, win, ang):
    """Action-relative features of one correction: cosine with each measured horizontal vector, and the same gated by the pickup
    phase (decision within 1 s of the grasp), plus the window and the phase themselves."""
    u, sn = np.array([np.cos(ang), np.sin(ang)]), snap[win]
    cos = [float(u @ np.asarray(sn[k]) / max(np.linalg.norm(sn[k]), 1e-9)) for k in VECS]
    pick = float(sn["since"] < 1.0)
    return np.array(cos + [c * pick for c in cos] + [float(win == -0.4), pick, 1.0])


def fit_logistic(X, y, lam=1.0):
    from scipy.optimize import minimize
    def f(w):
        z = X @ w
        return np.sum(np.logaddexp(0, z) - y * z) + 0.5 * lam * np.sum(w[:-1] ** 2), X.T @ (1 / (1 + np.exp(-z)) - y) + lam * np.r_[w[:-1], 0]
    return minimize(f, np.zeros(X.shape[1]), jac=True, method="L-BFGS-B").x


def learn():
    snap = {tuple(r["key"]): {float(k): v for k, v in r["snap"].items()} for r in json.load(open(OUT / "snap.json"))}
    def rows(path):
        by = {}
        for r in json.load(open(OUT / path)):
            if "error" in r or r["size"] != 0.10:
                continue
            k = tuple(r["key"]); ang = np.radians(float(r["label"].split("_")[2][:-3]))
            by.setdefault(k, []).append((features(snap[k], float(r["win"]), ang), float(r["mission"])))
        return by
    bad, ok = rows("rescue.json"), rows("harm.json")
    keys = sorted(bad)
    rng, out = np.random.default_rng(0), {}
    for lam in (0.3, 1.0, 3.0, 10.0):
        pick, rand, orac = [], [], []
        for k in keys:                                          # leave one failed flight out
            X = np.array([x for kk in keys if kk != k for x, _ in bad[kk]]); y = np.array([v for kk in keys if kk != k for _, v in bad[kk]])
            w = fit_logistic(X, y, lam)
            Xk = np.array([x for x, _ in bad[k]]); yk = np.array([v for _, v in bad[k]])
            pick.append(yk[np.argmax(Xk @ w)]); rand.append(yk.mean()); orac.append(yk.max())
        sims = np.array([[rng.random() < p for p in rand] for _ in range(20000)]).sum(1)
        out[lam] = dict(chooser=int(sum(pick)), random=float(sum(rand)), oracle=int(sum(orac)), p=float(np.mean(sims >= sum(pick))))
        print(f"lambda {lam:g}: chooser rescues {int(sum(pick))} of {len(keys)} | random correction {sum(rand):.1f} | oracle {int(sum(orac))} "
              f"| P(random >= chooser) = {out[lam]['p']:.3f}", flush=True)
    lam = 1.0
    w = fit_logistic(np.array([x for k in keys for x, _ in bad[k]]), np.array([v for k in keys for _, v in bad[k]]), lam)
    brk = [1 - np.array([v for _, v in ok[k]])[np.argmax(np.array([x for x, _ in ok[k]]) @ w)] for k in sorted(ok)]
    rbrk = [1 - np.mean([v for _, v in ok[k]]) for k in sorted(ok)]
    out["harm"] = dict(n=len(ok), chooser_breaks=int(sum(brk)), random_breaks=float(sum(rbrk)),
                       any_break=int(sum(min(v for _, v in ok[k]) == 0 for k in ok)))
    print(f"successful flights: {len(ok)} | chooser (lambda 1) breaks {int(sum(brk))} | a random correction breaks {sum(rbrk):.1f} on average"
          f" | flights broken by at least one of the 16: {out['harm']['any_break']}")
    names = [f"cos {v}" for v in VECS] + [f"cos {v} x pickup" for v in VECS] + ["window -0.4 s", "pickup", "bias"]
    print("weights (lambda 1):", ", ".join(f"{n} {x:+.2f}" for n, x in sorted(zip(names, w), key=lambda t: -abs(t[1]))[:8]))
    json.dump(out, open(OUT / "learn.json", "w"), indent=1, default=float)


def _pool(fn, jobs):
    from multiprocessing import Pool
    with Pool(22) as pool:
        out = []
        for i, r in enumerate(pool.imap_unordered(fn, jobs, chunksize=1), 1):
            out.append(r)
            if i % 100 == 0 or i == len(jobs):
                print(f"{fn.__name__}: {i}/{len(jobs)}", flush=True)
    return out


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    F = failed_flights()
    print(f"{len(F)} failed missions of {2 * 3 * len(SEEDS)}", flush=True)
    if sys.argv[1] == "diagnose":
        json.dump(_pool(diagnose_one, F), open(OUT / "diagnose.json", "w"), indent=1, default=float)
    elif sys.argv[1] == "rescue":
        jobs = [(f, c) for f in F for c in candidates(f)]
        json.dump(_pool(rescue_one, jobs), open(OUT / "rescue.json", "w"), indent=1, default=float)
    elif sys.argv[1] == "harm":
        jobs = [(f, c) for f in ok_flights(F) for c in harm_candidates(f)]
        json.dump(_pool(rescue_one, jobs), open(OUT / "harm.json", "w"), indent=1, default=float)
    elif sys.argv[1] == "learn":
        learn()
    elif sys.argv[1] == "snap":
        json.dump(_pool(snap_one, F + ok_flights(F)), open(OUT / "snap.json", "w"), indent=1, default=float)
# Cups_Y1106
