"""
Phase 2 independent benchmark (Addendum G): AdaptiveQuadBench (commit d4c2738, RotorPy fork 07e6e2c), unmodified, with our port
(aqb_ours.py) added as two more controllers. Run with the benchmark's environment:
  ../Capstone_local_files/adaptivequadbench/venv/Scripts/python.exe Code/paper/aqb_eval.py {cells|when2fail|delay|report} [--dev]

Scenarios are built by the benchmark's own code (RandomizationConfig and ExperimentRunner._generate_components, seed 42 as its default;
--dev uses seed 7 for development checks) and each trial is flown exactly as in its parallel_data_collection.single_traj_instance
(same Environment, 100 Hz, 5 s, start at rest at the origin, trial i seeded with i). Every controller gets the same true state,
trajectory, vehicle (motor limits) and disturbances. Extra metrics computed here from the same simulation output:
  rmse, heading error   the benchmark's own compute_cost
  max deviation         max over the flight of |x - x_des|
  success               the benchmark code's rule (RMSE < 5 m) and the paper's rule (|x - x_des| <= 5 m at all times); also a
                        strict 1 m rule (never more than 1 m off, as in our own benchmark)
  saturation            share of control steps with a commanded motor speed outside the motor limits
  computation time      median wall time of one controller update (microseconds)
MPC and L1-MPC need the acados solver and are run in WSL (Ubuntu 22.04; see the report's Deviations).
"""
import json
import os
import sys
import time
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):     # one thread per worker process
    os.environ.setdefault(_v, "1")
import numpy as np  # noqa: E402

try:                                                       # xadap's network: one thread per session (default = one per CPU core)
    import onnxruntime as _ort
    _IS = _ort.InferenceSession

    def _one_thread_session(path, sess_options=None, *a, **k):
        so = sess_options or _ort.SessionOptions()
        so.intra_op_num_threads, so.inter_op_num_threads = 1, 1
        return _IS(path, so, *a, **k)
    _ort.InferenceSession = _one_thread_session
except ImportError:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import aqb_original as AO  # noqa: E402  (sets the benchmark path and working directory)

OUT = Path(os.environ.get("AQB_OUT", HERE.parents[2] / "Capstone_local_files" / "adaptivequadbench" / "results"))
PLOTS = HERE.parents[1] / "Plots" / "benchmark"
CTRLS = ("geo", "geo-a", "l1geo", "indi-a", "xadap", "mpc", "l1mpc", "ours_v1", "ours_v4", "ours_v5")
LABEL = {"geo": "Geometric (geo)", "geo-a": "Geometric adaptive (geo-a)", "l1geo": "L1 geometric (l1geo)", "indi-a": "Adaptive INDI (indi-a)",
         "xadap": "Extreme Adaptation, learned (xadap)", "mpc": "MPC (mpc)", "l1mpc": "L1 MPC (l1mpc)", "ours_v1": "Ours V1 (deployed, 0.40 g cap)", "ours_v4": "Ours V4 (integral, no cap)",
         "ours_v5": "Ours V5 (V4 + torque observer)"}
EXPS = ("no", "wind", "uncertainty", "force", "torque", "rotoreff", "payload")
TRAJS = ("random", "hover", "circle")
N_TRIALS = 100
W2F = {"wind": np.arange(0, 10.01, 1.0), "force": np.arange(0, 8.01, 1.0), "torque": np.arange(0, 0.501, 0.05),
       "rotoreff": np.arange(0, 0.601, 0.1), "payload": np.arange(0, 2.001, 0.25), "uncertainty": np.arange(0, 0.901, 0.1)}
W2F_TRIALS = 50


class Timed:
    """Times each controller update; everything else passes through."""

    def __init__(self, c):
        self.c, self.us = c, []

    def update(self, t, state, flat):
        t0 = time.perf_counter()
        out = self.c.update(t, state, flat)
        self.us.append((time.perf_counter() - t0) * 1e6)
        return out

    def update_trajectory(self, traj):
        return self.c.update_trajectory(traj)

    def __getattr__(self, k):
        if k == "c":
            raise AttributeError(k)
        return getattr(self.c, k)


def fly_trial(vehicle, controller, wind, traj, ext_force, ext_torque, toggles, seed):
    """parallel_data_collection.single_traj_instance with the extra metrics."""
    from rotorpy.environments import Environment
    from utils.parallel_data_collection import compute_cost
    np.random.seed(seed)
    tc = Timed(controller)
    tc.update_trajectory(traj)
    sim = Environment(vehicle=vehicle, controller=tc, wind_profile=wind, trajectory=traj, sim_rate=100,
                      ext_force=ext_force, ext_torque=ext_torque, disturbance_toggle_times=toggles)
    sim.vehicle.initial_state = {"x": np.array([0, 0, 0]), "v": np.zeros(3), "q": np.array([0, 0, 0, 1]), "w": np.zeros(3),
                                 "wind": np.array([0, 0, 0]), "rotor_speeds": np.array([0, 0, 0, 0])}
    try:
        r = sim.run(t_final=5, use_mocap=False, terminate=False, plot=False, plot_mocap=False, plot_estimator=False, plot_imu=False,
                    animate_bool=False, animate_wind=False, verbose=False)
        rmse, head = compute_cost(r)
        x, xd = r["state"]["x"], r["flat"]["x"]
        e = np.linalg.norm(x - xd, axis=1)
        w = np.asarray(r["control"]["cmd_motor_speeds"], float)
        sat = float(np.mean(np.any((w >= vehicle.rotor_speed_max) | (w <= vehicle.rotor_speed_min), axis=1)))
        ok = bool(np.all(np.isfinite(e))) and len(e) >= 490
        maxdev = float(np.max(e)) if ok else np.inf
        rmse = float(rmse) if ok and np.isfinite(rmse) else np.inf
    except Exception as ex:                                # recorded as a failure, never dropped
        rmse, head, maxdev, sat, ok = np.inf, np.nan, np.inf, np.nan, False
        print("trial error", seed, str(ex)[:200], flush=True)
    return dict(seed=seed, rmse=rmse, heading=float(head) if np.isfinite(head) else np.nan, maxdev=maxdev, sat=sat,
                ok_code=bool(rmse < 5), ok_paper=bool(maxdev <= 5), ok_1m=bool(maxdev <= 1), us=float(np.median(tc.us)) if tc.us else np.nan)


def components(exp, traj, n, seed, intensity=None):
    from config.randomization_config import RandomizationConfig
    from experiments.experiment_runner import ExperimentRunner
    from quad_param.quadrotor import quad_params
    from rotorpy.vehicles.multirotor import Multirotor
    rc = RandomizationConfig.from_experiment_type(exp, n, quad_params, seed, trajectory_type=traj)
    if intensity is None:
        return ExperimentRunner._generate_components(ExperimentRunner.__new__(ExperimentRunner), rc)
    base = rc.create_base_components()                     # as ExperimentRunner._run_when2fail
    rc.scale_ranges_with_intensity(float(intensity))
    var = rc.create_varied_components()
    vp = var.get("vehicle_params") or base["vehicle_params"]
    veh = [Multirotor(p) for p in vp]
    if var["payload_masses"] is not None:
        for v, m, pos in zip(veh, var["payload_masses"], var["payload_positions"]):
            v.update_payload(m, pos)
    return dict(trajectories=base["trajectories"], wind_profiles=var["wind_profiles"], ext_force=var["ext_force"], ext_torque=var["ext_torque"],
                disturbance_toggle_times=var.get("disturbance_toggle_times"), vehicles=veh,
                controller_params=var.get("controller_params") or base["controller_params"])


def run_set(ctrl, comp, n):
    out = []
    pick = lambda key, i: None if comp.get(key) is None else comp[key][i % len(comp[key])]
    for i in range(n):
        c = AO.switch_controller(ctrl, comp["controller_params"][i % len(comp["controller_params"])])
        out.append(fly_trial(comp["vehicles"][i % len(comp["vehicles"])], c, pick("wind_profiles", i), comp["trajectories"][i % len(comp["trajectories"])],
                             pick("ext_force", i), pick("ext_torque", i), pick("disturbance_toggle_times", i), i))
    return out


def job_cell(job):
    ctrl, exp, traj, seed = job
    f = OUT / f"cells_s{seed}" / f"{ctrl}_{exp}_{traj}.json"
    if f.exists():
        return str(f)
    res = run_set(ctrl, components(exp, traj, N_TRIALS, seed), N_TRIALS)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(res))
    return str(f)


def job_w2f(job):
    ctrl, exp, lvl, seed = job
    f = OUT / f"when2fail_s{seed}" / f"{ctrl}_{exp}_{lvl:.3f}.json"
    if f.exists():
        return str(f)
    res = run_set(ctrl, components(exp, "random", W2F_TRIALS, seed, lvl), W2F_TRIALS)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(res))
    return str(f)


def _budgeted(arg):
    """One shared CPU token per job (compute_profile.py). In WSL the tokens are held for the whole run by the Windows side
    (compute_profile.py run N -- ...), so CAPSTONE_NO_TOKENS=1 skips them there."""
    fn, job = arg
    if os.environ.get("CAPSTONE_NO_TOKENS") == "1":
        return fn(job)
    import compute_profile as CP
    with CP.token():
        return fn(job)


def _init():
    if os.environ.get("CAPSTONE_NO_TOKENS") != "1":
        import compute_profile as CP
        CP.worker_init()


def pool_run(fn, jobs, workers=20):
    from multiprocessing import get_context
    jobs.sort(key=lambda j: j[0] != "xadap")               # the slowest first
    if os.environ.get("CAPSTONE_NO_TOKENS") != "1":
        import compute_profile as CP
        workers = min(workers, CP.budget())
    with get_context("spawn").Pool(workers, initializer=_init) as p:
        for k, _ in enumerate(p.imap_unordered(_budgeted, [(fn, j) for j in jobs], chunksize=1), 1):
            if k % 10 == 0 or k == len(jobs):
                print(f"{fn.__name__}: {k}/{len(jobs)}", flush=True)


def delay(seed, ctrls=None):
    """The benchmark's delay-margin test (utils.delay_analysis.compute_delay_margin: 5 trajectories, 0-0.5 s in 0.01 s, 1 m threshold,
    5 s), with the random trajectories seeded (the benchmark leaves them unseeded)."""
    from quad_param.quadrotor import quad_params
    from utils.delay_analysis import compute_delay_margin, generate_random_trajectories
    np.random.seed(seed)
    trajs, names = generate_random_trajectories(5)
    f = OUT / f"delay_s{seed}.json"
    out = json.loads(f.read_text()) if f.exists() else {}      # merged: controllers not run now keep their stored margins
    for c in (ctrls or CTRLS):
        out[c] = {}
        for tr, nm in zip(trajs, names):
            m, _ = compute_delay_margin(AO.switch_controller, c, quad_params, tr, 0.0, 0.5, 0.01, 5.0, 1.0)
            out[c][nm if nm not in out[c] else f"{nm}_{len(out[c])}"] = float(m)
        print(c, out[c], flush=True)
    f.write_text(json.dumps(out, indent=1))


def _load(sub, name):
    f = OUT / sub / name
    return json.loads(f.read_text()) if f.exists() else None


def report(seed=42):
    import csv
    from scipy.stats import wilcoxon
    PLOTS.mkdir(parents=True, exist_ok=True)
    fmt = lambda v, d=3: "fail" if not np.isfinite(v) else f"{v:.{d}f}"
    md = ["# Independent benchmark: AdaptiveQuadBench (phase 2)", "",
          "AdaptiveQuadBench (Zhang, Tao, Cheng, Hovakimyan, Mueller, arXiv 2510.03471), commit d4c2738, RotorPy fork 07e6e2c, unmodified. "
          "RotorPy quadrotor of the repository (0.826 kg), 100 Hz, 5 s flights from rest at the origin. Our controller ported without the "
          "manipulator features and without tuning (`Code/paper/aqb_ours.py`); pre-registered as Addendum G. Evaluation seed 42 (the benchmark's "
          "default). MPC and L1-MPC were run in an isolated WSL (Ubuntu 22.04) environment with acados (see Deviations); every other "
          "controller on Windows, and geo gives identical results in both.", ""]
    # reproduction
    st = AO.AQB / "data" / "controller_stats.csv"
    paper = {"geo": (0.074, 0.016, 0.523), "geo-a": (0.065, 0.016, 0.565), "l1geo": (0.048, 0.015, 0.223), "indi-a": (0.030, 0.007, 0.254),
             "xadap": (0.046, 0.009, 14.044), "mpc": (0.040, 0.012, 0.890), "l1mpc": (0.035, 0.012, 0.224)}
    if st.exists():
        rows = {r["controller"]: r for r in csv.DictReader(open(st)) if r["experiment"] == "no"}
        wsl = OUT.parent / "logs" / "controller_stats_wsl.csv"     # MPC and L1-MPC: the same pipeline run in WSL (acados)
        if wsl.exists():
            rows.update({r["controller"]: r for r in csv.DictReader(open(wsl)) if r["experiment"] == "no" and r["controller"] not in rows})
        md += ["## 1. Reproduction of the paper's Table II (benchmark's own pipeline, no disturbance, random trajectories, 100 trials)", "",
               "| Controller | Paper RMSE (m) | Reproduced RMSE (m) | Paper heading (deg) | Reproduced heading (deg) | Paper / reproduced success |",
               "|---|---|---|---|---|---|"]
        for c, (m, s, h) in paper.items():
            if c in rows:
                r = rows[c]
                md.append(f"| {c} | {m:.3f} ± {s:.3f} | {float(r['avg_position_error']):.3f} ± {float(r['std_position_error']):.3f} | {h:.3f} | "
                          f"{float(r['avg_heading_error']):.3f} | 100 % / {float(r['success_rate']):.0f} % |")
        md += ["", "l1geo, indi-a, xadap, MPC and L1-MPC match the paper in position (MPC's heading error is lower than published); geo and geo-a track about one standard deviation better than published (the "
               "repository's quadrotor differs from the paper's Table I: 0.826 vs 0.75 kg, motor time constant 0.005 vs 0.01 s). The paper "
               "gives no other numeric results.", ""]
    # cells
    R = {(c, e, t): _load(f"cells_s{seed}", f"{c}_{e}_{t}.json") for c in CTRLS for e in EXPS for t in TRAJS}
    ctrls = [c for c in CTRLS if all(R[(c, e, t)] is not None for e in EXPS for t in TRAJS)]
    score = lambda X: float(np.median([x["rmse"] if x["ok_paper"] else np.inf for x in X]))
    rank = {c: [] for c in ctrls}
    md += ["## 2. Every experiment and trajectory (100 trials each)", "",
           "Success: benchmark paper's rule (never more than 5 m off) / strict 1 m rule. RMSE: median over trials (a failed trial counts as "
           "worst), and mean ± sd over successful trials (the benchmark's own summary). Saturation: share of control steps with a motor "
           "command outside the motor limits. Time: median controller update.", ""]
    for e in EXPS:
        for t in TRAJS:
            md += [f"### {e} - {t}", "", "| Controller | Success 5 m / 1 m | Median RMSE (m) | Mean ± sd RMSE (m) | Median max dev. (m) | "
                   "Heading (deg) | Saturation (%) | Time (us) |", "|---|---|---|---|---|---|---|---|"]
            sc = {c: score(R[(c, e, t)]) for c in ctrls}
            for k, c in enumerate(sorted(ctrls, key=lambda c: sc[c]), 1):
                rank[c].append(k)
            for c in ctrls:
                X = R[(c, e, t)]
                ok = [x["rmse"] for x in X if x["ok_paper"] and np.isfinite(x["rmse"])]
                md.append(f"| {LABEL[c]} | {sum(x['ok_paper'] for x in X)} / {sum(x['ok_1m'] for x in X)} | {fmt(sc[c])} | "
                          f"{(f'{np.mean(ok):.3f} ± {np.std(ok, ddof=1):.3f}' if len(ok) > 1 else '-')} | "
                          f"{fmt(float(np.median([x['maxdev'] for x in X])))} | {np.nanmedian([x['heading'] for x in X]):.2f} | "
                          f"{100 * np.nanmean([x['sat'] for x in X]):.2f} | {np.nanmedian([x['us'] for x in X]):.0f} |")
            md.append("")
    md += ["## 3. Summary over the 21 experiment-trajectory cells (pre-registered)", "",
           "| Controller | Mean rank (1 = best) | Ranked first | Cells all 100 trials within 1 m | Trials failed (5 m rule) | Trials beyond 1 m |",
           "|---|---|---|---|---|---|"]
    for c in sorted(ctrls, key=lambda c: np.mean(rank[c])):
        allx = [x for e in EXPS for t in TRAJS for x in R[(c, e, t)]]
        md.append(f"| {LABEL[c]} | {np.mean(rank[c]):.2f} | {sum(k == 1 for k in rank[c])} | "
                  f"{sum(all(x['ok_1m'] for x in R[(c, e, t)]) for e in EXPS for t in TRAJS)} of 21 | {sum(not x['ok_paper'] for x in allx)} | "
                  f"{sum(not x['ok_1m'] for x in allx)} |")
    res = {"rank": {c: float(np.mean(rank[c])) for c in ctrls}}
    if "ours_v1" in ctrls and "ours_v4" in ctrls:
        a = np.array([min(x["rmse"], 1e3) for e in EXPS for t in TRAJS for x in R[("ours_v1", e, t)]])
        b = np.array([min(x["rmse"], 1e3) for e in EXPS for t in TRAJS for x in R[("ours_v4", e, t)]])
        p = float(wilcoxon(a, b).pvalue)
        md += ["", f"Ours V4 vs V1 (2100 paired trials, two-sided): median RMSE {np.median(a):.3f} -> {np.median(b):.3f} m, V4 lower in "
               f"{int(np.sum(b < a))} trials, higher in {int(np.sum(b > a))}; Wilcoxon two-sided p = {p:.2g}."]
        res["v4_vs_v1_p"] = p
    if "ours_v5" in ctrls and "ours_v4" in ctrls:             # Addendum H hypotheses
        from scipy.stats import binomtest
        vec = lambda c, ex=EXPS: np.array([min(x["rmse"], 1e3) if x["ok_paper"] else 1e3 for e in ex for t in TRAJS for x in R[(c, e, t)]])
        p1 = float(wilcoxon(vec("ours_v4"), vec("ours_v5"), alternative="greater").pvalue)
        tq = ("torque", "rotoreff", "payload")
        a4 = np.array([x["ok_1m"] for e in tq for t in TRAJS for x in R[("ours_v4", e, t)]])
        a5 = np.array([x["ok_1m"] for e in tq for t in TRAJS for x in R[("ours_v5", e, t)]])
        n01, n10 = int(np.sum(~a4 & a5)), int(np.sum(a4 & ~a5))
        p2 = float(binomtest(n01, n01 + n10, 0.5, alternative="greater").pvalue) if n01 + n10 else 1.0
        hh = {"HH1": p1, "HH2": p2}
        order = sorted(hh, key=hh.get); holm, mx = {}, 0.0
        for k, h in enumerate(order):
            mx = max(mx, min(1.0, hh[h] * (2 - k))); holm[h] = mx
        md += ["", "### Addendum H hypotheses (this seed)", "", "| Hypothesis | Result | Holm p | Holds |", "|---|---|---|---|",
               f"| HH1: V5 lower per-trial RMSE than V4, all 21 cells (2100 pairs) | median {np.median(vec('ours_v4')):.3f} -> {np.median(vec('ours_v5')):.3f} m | "
               f"{holm['HH1']:.2g} | {'yes' if holm['HH1'] < 0.05 else 'no'} |",
               f"| HH2: V5 fewer trials beyond 1 m than V4 on torque-type cells (900 pairs) | {int((~a4).sum())} -> {int((~a5).sum())} (+{n01} / -{n10}) | "
               f"{holm['HH2']:.2g} | {'yes' if holm['HH2'] < 0.05 else 'no'} |", "",
               "**HH4: V5 against each benchmark controller** (2100 paired trials, per-trial RMSE, failed = worst, one-sided Wilcoxon each way, "
               "Holm over five per direction)", "", "| Controller | Median RMSE (m) | V5 median (m) | V5 lower in trials | p (V5 better, Holm) | "
               "p (other better, Holm) | Verdict |", "|---|---|---|---|---|---|---|"]
        others = [c for c in ("geo", "geo-a", "l1geo", "indi-a", "xadap") if c in ctrls]
        pb = {c: float(wilcoxon(vec(c), vec("ours_v5"), alternative="greater").pvalue) for c in others}
        pw = {c: float(wilcoxon(vec("ours_v5"), vec(c), alternative="greater").pvalue) for c in others}
        def holmn(p):
            o, out, mx = sorted(p, key=p.get), {}, 0.0
            for k, h in enumerate(o):
                mx = max(mx, min(1.0, p[h] * (len(p) - k))); out[h] = mx
            return out
        hb, hw = holmn(pb), holmn(pw)
        for c in others:
            verdict = "V5 better" if hb[c] < 0.05 else ("other better" if hw[c] < 0.05 else "no significant difference")
            md.append(f"| {LABEL[c]} | {np.median(vec(c)):.3f} | {np.median(vec('ours_v5')):.3f} | {int(np.sum(vec('ours_v5') < vec(c)))} of 2100 | "
                      f"{hb[c]:.2g} | {hw[c]:.2g} | {verdict} |")
        res.update(HH=holm, HH4_v5_better=hb, HH4_other_better=hw)
    md.append("")
    # when2fail
    W = {}
    for c in ctrls:
        for e, lv in W2F.items():
            for l in lv:
                X = _load(f"when2fail_s{seed}", f"{c}_{e}_{float(l):.3f}.json")
                if X is not None:
                    W[(c, e, float(l))] = X
    if W:
        md += ["## 4. Disturbance tolerance (random trajectories, 50 trials per level)", "",
               "Highest intensity at which the controller keeps at least 90 % success (all lower levels too), 5 m rule / 1 m rule. "
               "'>' = never fell below 90 % on the grid.", "",
               "| Controller | " + " | ".join(f"{e} (max {W2F[e][-1]:g})" for e in W2F) + " |", "|---|" + "---|" * len(W2F)]
        tol = {}
        for c in ctrls:
            cells = []
            for e, lv in W2F.items():
                out = []
                for key in ("ok_paper", "ok_1m"):
                    best, broke = None, False
                    for l in lv:
                        X = W.get((c, e, float(l)))
                        if X is None or np.mean([x[key] for x in X]) < 0.9:
                            broke = True
                            break
                        best = float(l)
                    out.append(("none" if best is None else (f">{best:g}" if not broke else f"{best:g}")))
                    tol[(c, e, key)] = best
                cells.append(" / ".join(out))
            md.append(f"| {LABEL[c]} | " + " | ".join(cells) + " |")
        md += ["", "Units: wind m/s (mean wind speed), force N, torque N m, rotor efficiency +-fraction, payload x vehicle mass, model "
               "uncertainty scale c_max.", ""]
        md += ["### Success (1 m rule) at each level", ""]
        for e, lv in W2F.items():
            md += [f"**{e}**", "", "| Controller | " + " | ".join(f"{l:g}" for l in lv) + " |", "|---|" + "---|" * len(lv)]
            for c in ctrls:
                md.append(f"| {LABEL[c]} | " + " | ".join(
                    (f"{100 * np.mean([x['ok_1m'] for x in W[(c, e, float(l))]]):.0f}" if (c, e, float(l)) in W else "-") for l in lv) + " |")
            md.append("")
    D = _load("", f"delay_s{seed}.json")
    if D:
        names = list(next(iter(D.values())).keys())
        md += ["## 5. Delay margin (benchmark's test: 0-0.5 s in 0.01 s, 1 m threshold, 5 s)", "",
               "| Controller | " + " | ".join(names) + " | Mean |", "|---|" + "---|" * (len(names) + 1)]
        for c in [c for c in CTRLS if c in D]:
            md.append(f"| {LABEL[c]} | " + " | ".join(f"{D[c][n]:.2f}" for n in names) + f" | {np.mean(list(D[c].values())):.3f} |")
        md += ["", "Paper (geo, circle): stable at 0.06 s, unstable at 0.07 s.", ""]
    md += ["## 6. Deviations from the benchmark protocol", "",
           "- Python 3.12.9 virtual environment instead of the conda Python 3.11 environment; pinned package versions as in its "
           "environment.yaml, numpy 2.2.3 (not pinned upstream). `pip_freeze.txt` in the local folder.",
           "- Trials run serially in each worker (its multiprocessing pool hangs on Windows); every trial is seeded with its index exactly as "
           "upstream, so scenarios are identical.",
           "- Its run_eval.py imports the MPC controllers at the top; our entry point imports each controller only when used.",
           "- xadap constructs an MPC object and calls only its update_trajectory (an acados solver build it never uses); without acados a "
           "no-op stand-in is used. xadap's commands are unchanged (its own embedded geometric controller and network).",
           "- MPC and L1-MPC: run in WSL Ubuntu 22.04 (Python 3.10) with acados v0.6.1-11 (commit 7432ad4), tera renderer 0.0.34 and CasADi "
           "3.6.7 (acados warns that it prefers CasADi >= 3.7; the solver builds and runs). acados 0.6 names each generated solver by a hash, "
           "so the benchmark's check for an existing solver never matches and parallel workers would build into the same folder at once: a "
           "file lock serialises the builds (Code/paper/aqb_original.py, _serialize_mpc_builds); the controllers' computations are unchanged. "
           "Under model uncertainty each trial builds its own solver, as upstream. Both fail the delay test at its first step (0.01 s): the "
           "benchmark's delay test was run unchanged.",
           "- Random trajectories of the delay test are seeded (unseeded upstream). Extra metrics (max deviation, 1 m rule, saturation, "
           "computation time) are computed from the same simulation output; the benchmark's own RMSE and heading error are unchanged.",
           "- Disturbance-tolerance grids and 50 trials per level are ours (the paper gives only wind 0-5 m/s and payload 0-2 examples).",
           "- The repository's quadrotor parameters differ from the paper's Table I; the repository was used as published.", "",
           "## 7. Our port", "",
           "- Kept: geometric controller with our natural-frequency gains (position 2.2 rad/s, attitude 10 rad/s), momentum wind observer and "
           "feed-forward, gust rule (inactive without a parcel), heading integral; V1 0.40 g cap always on; V4 position integral, no cap.",
           "- Off (manipulator or parcel only): arm-joint weighing, arm damping, payload-aware gain softening, wind-aware heading, arm "
           "compensation. The benchmark's payload experiment is therefore flown without our weighing: our observer sees the payload as an "
           "external force.",
           "- Uses position, velocity and acceleration of the reference (not jerk and snap, which geo uses for angular-rate feed-forward).", ""]
    (PLOTS / "independent_benchmark_aqb.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (OUT / f"summary_s{seed}.json").write_text(json.dumps(res, indent=1))
    print("\n".join(md[:8]))


if __name__ == "__main__":
    import argparse
    a = argparse.ArgumentParser()
    a.add_argument("what", choices=["cells", "when2fail", "delay", "report"])
    a.add_argument("--dev", action="store_true")
    a.add_argument("--seed", type=int, default=None)
    a.add_argument("--ctrls", nargs="+", default=list(CTRLS))
    a.add_argument("--workers", type=int, default=20)
    a.add_argument("--shard", default=None, help="i/n: fly only every n-th job starting at i (independent benchmark copies, MPC in WSL)")
    p = a.parse_args()
    seed = p.seed if p.seed is not None else (7 if p.dev else 42)
    OUT.mkdir(parents=True, exist_ok=True)
    if p.what == "cells":
        jl = [(c, e, t, seed) for c in p.ctrls for e in EXPS for t in TRAJS]
        if p.shard:
            i, n = (int(v) for v in p.shard.split("/"))
            jl = jl[i::n]
        pool_run(job_cell, jl, p.workers)
    elif p.what == "when2fail":
        pool_run(job_w2f, [(c, e, float(l), seed) for c in p.ctrls for e, lv in W2F.items() for l in lv], p.workers)
    elif p.what == "delay":
        delay(seed, p.ctrls)
    else:
        report(seed)
# Cups_Y1106
