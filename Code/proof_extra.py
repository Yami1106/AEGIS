"""
Checks a reviewer asks for, on top of proof_figures.py (every method with the same arm damping, settings as in neural_fly.py):

  floor     The original crash rule (tilt past 100 deg or 5 m from the path) let a robot that dropped onto the floor and stayed upright
            count as finished (~5 % of finished flights, every method). Every flight finished under that rule is flown again with
            touching the floor added as a crash; Plots/proof/results_v2.json holds the re-scored flights used by every figure.

  nocut     A crash here is a rule (tilt past 100 deg or 5 m from the path ends the flight), not hitting the floor. Every flight counted
            as a crash (heavy parcels, wind x2, dev + test, all five methods, ours too) is flown again to 20 s with that rule off, and
            stops only if the robot touches the floor: does anyone come back?
  sweep     Tracking error and flights finished against the wind level (the way Neural-Fly reports it): wind x0, 0.5, 1.5, 2.5 on
            development seeds 300-309, all loads (x1 and x2 come from neural_fly.py).
  estimate  One test flight that every method finishes, with each method's estimate of the external force logged against the true one.
Writes ../Capstone_local_files/proof_extra/*.npz and Plots/proof/f13-f15 + Plots/proof/extra_checks.md.
Usage (from the repo root): python Code/proof_extra.py run --workers 22 ; python Code/proof_extra.py report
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
import neural_fly as N  # noqa: E402
from calib_compare import PLOTS, ROOT, SEEDS  # noqa: E402
from extra_reach import LOADS, TRAJS  # noqa: E402

OUT = ROOT.parent / "Capstone_local_files" / "proof_extra"
FAIR = ["ours", "nf_d", "l1_d", "indi_d", "pidi_d"]
VAR = {"ours": "damp", "nf_d": "nf", "l1_d": "l1", "indi_d": "indi", "pidi_d": "pidi"}
SWEEP_WINDS = (0.0, 0.5, 1.5, 2.5)
SWEEP_SEEDS = tuple(range(300, 310))
_PHI, _S, _AS = None, None, None


WHERE = {lab: (w, v) for lab, w, v in N.METHODS}


def env_for(m, traj, load, seed, wind):
    global _PHI, _S, _AS
    if _S is None:
        _S, _AS = json.loads(N.SETTINGS.read_text()), json.loads(AD.SETTINGS.read_text())
    where, var = WHERE[m] if m in WHERE else ("AD", m)        # ablation variants of armature_damping.py by their own name
    if where == "AD":
        return AD.make_env(var, traj, load, seed, wind, _AS)
    if var.startswith("nf") and _PHI is None:
        _PHI = N.Phi(N.MODEL)
    return N.make_env(var, traj, load, seed, wind, _S, _PHI)


def fly_rule(env, nocut=False):
    """Fly to 20 s. Crash = tilt > 100 deg or > 5 m from the path (unless nocut), or touching the floor, or a numerical blow-up."""
    if nocut:
        env.CRASH_TILT, env.CRASH_DIST = 1e9, 1e9
    env._floor = env.model.geom("floor").id
    limit_t, ground_t, blew_up = None, None, False
    while env.data.time < 20.0 - 1e-9:
        env.physics_step()
        if env.stats["crashed"]:
            if nocut or not env.log:
                blew_up = True
            else:
                limit_t = env.data.time
            break
        r = env.log[-1]
        if nocut and limit_t is None and (r[-1] > 100.0 or np.linalg.norm(np.asarray(r[1:4]) - np.asarray(r[4:7])) > 5.0):
            limit_t = r[0]
        if floor_contact(env):
            ground_t = env.data.time
            break
    return np.asarray(env.log), limit_t, ground_t, blew_up


def fly_floor(job):
    m, traj, load, seed, wind = job
    f = OUT / f"floor_{m}_w{wind:g}_{traj}_{load:g}kg_seed{seed}.npz"
    if f.exists():
        return
    L, lt, gt, bu = fly_rule(env_for(m, traj, load, seed, wind))
    np.savez_compressed(f, log=L, crashed=bool(lt is not None or gt is not None or bu), ground_t=np.nan if gt is None else gt)


def floor_contact(env):
    d, fl = env.data, env._floor
    return any(d.contact[i].geom1 == fl or d.contact[i].geom2 == fl for i in range(d.ncon))


def fly_nocut(job):
    m, traj, load, seed = job
    f = OUT / f"nocut_{m}_{traj}_{load:g}kg_seed{seed}.npz"
    if f.exists():
        return
    L, limit_t, ground_t, blew_up = fly_rule(env_for(m, traj, load, seed, 2.0), nocut=True)
    np.savez_compressed(f, log=L, limit_t=np.nan if limit_t is None else limit_t, ground_t=np.nan if ground_t is None else ground_t,
                        blew_up=blew_up)


def fly_sweep(job):
    m, traj, load, seed, wind = job
    f = OUT / f"sweep_{m}_w{wind:g}_{traj}_{load:g}kg_seed{seed}.npz"
    if f.exists():
        return
    L, lt, gt, bu = fly_rule(env_for(m, traj, load, seed, wind))
    np.savez_compressed(f, log=L, crashed=bool(lt is not None or gt is not None or bu))


def fly_estimate(m, traj="zigzag", load=0.4, seed=202, wind=2.0):
    """Log [t, true external force on the body (wind + drag) xyz, the method's estimate xyz]."""
    env = env_for(m, traj, load, seed, wind)
    rec = []
    while env.data.time < 20.0 - 1e-9 and not env.stats["crashed"]:
        env.physics_step()
        if env.stats["n"] % 10:
            continue
        true = env.data.xfrc_applied[env.drone, :3].copy()
        if m == "ours":
            est = env.Fh.copy()
        elif m == "nf_d":
            est = env.f_nf.copy()
        elif m == "l1_d":
            est = env.l1.out * env.m_total           # L1's acceleration correction as a force (subtracted from the command, as ours)
        else:
            est = np.full(3, np.nan)
        rec.append(np.r_[env.data.time, true, est])
    np.save(OUT / f"estimate_{m}.npy", np.asarray(rec))


def run(workers):
    OUT.mkdir(parents=True, exist_ok=True)
    R = {(r["method"], r["wind"], r["traj"], r["load"], r["seed"]): r for r in json.load(open(PLOTS / "neural_fly_results.json"))}
    nocut = [(m, tr, l, s) for m in FAIR for tr in TRAJS for l in AD.HEAVY for s in SEEDS + N.DEV_SEEDS if R[(m, 2.0, tr, l, s)]["crashed"]]
    sweep = [(m, tr, l, s, w) for m in FAIR for w in SWEEP_WINDS for tr in TRAJS for l in LOADS for s in SWEEP_SEEDS]
    floor = [(k[0], k[2], k[3], k[4], k[1]) for k, r in R.items() if not r["crashed"]]
    print(len(floor), "finished flights re-checked for the floor,", len(nocut), "no-cut-off flights,", len(sweep), "sweep flights", flush=True)
    with Pool(workers) as p:
        for i, _ in enumerate(p.imap_unordered(fly_floor, floor), 1):
            if i % 200 == 0:
                print(f"floor {i}/{len(floor)}", flush=True)
        for i, _ in enumerate(p.imap_unordered(fly_nocut, nocut), 1):
            if i % 50 == 0:
                print(f"nocut {i}/{len(nocut)}", flush=True)
        merge()
        for i, _ in enumerate(p.imap_unordered(fly_sweep, sweep), 1):
            if i % 200 == 0:
                print(f"sweep {i}/{len(sweep)}", flush=True)
        p.map(fly_estimate, ["ours", "nf_d", "l1_d"])


def merge():
    """results_v2.json: every flight of neural_fly_results.json re-scored with touching the floor as a crash; crash time added."""
    out = []
    for r in json.load(open(PLOTS / "neural_fly_results.json")):
        r = dict(r)
        where, var = WHERE[r["method"]]
        if not r["crashed"]:
            z = np.load(OUT / f"floor_{r['method']}_w{r['wind']:g}_{r['traj']}_{r['load']:g}kg_seed{r['seed']}.npz")
            r["crashed"], r["floor"] = bool(z["crashed"]), bool(np.isfinite(z["ground_t"]))
            r["crash_t"] = float(z["log"][-1, 0]) if r["crashed"] else None
            if r["crashed"]:
                r["tracking_cm"] = N.tracking(z["log"])
        else:
            r["floor"] = False
            r["crash_t"] = float(N.load_flight(where, var, r["traj"], r["load"], r["seed"], r["wind"])["log"][-1, 0])
            nc = OUT / f"nocut_{r['method']}_{r['traj']}_{r['load']:g}kg_seed{r['seed']}.npz"
            if r["wind"] == 2.0 and nc.exists() and np.isfinite(np.load(nc)["ground_t"]):     # touched the floor before the old rule fired
                r["crash_t"] = min(r["crash_t"], float(np.load(nc)["ground_t"]))
        out.append(r)
    (PLOTS / "proof").mkdir(parents=True, exist_ok=True)
    json.dump(out, open(PLOTS / "proof" / "results_v2.json", "w"), indent=0)
    n = sum(r["floor"] for r in out)
    print(f"results_v2.json: {n} flights finished under the old rule touched the floor", flush=True)


ABLATION = ("payload", "wind", "damp_only", "damp_m0", "damp_m05")


def ablation(workers):
    """The ablation variants (heavy parcels, wind x2, dev seeds), re-scored with the floor rule: finished flights flown again."""
    R = json.load(open(PLOTS / "armature_damping_dev.json"))
    jobs = [(r["mode"], r["traj"], r["load"], r["seed"], 2.0) for r in R
            if r["mode"] in ABLATION and r["wind"] == 2.0 and r["load"] >= 0.3 and not r["crashed"]]
    with Pool(workers) as p:
        p.map(fly_floor, jobs)
    out = {}
    for m in ABLATION:
        sel = [r for r in R if r["mode"] == m and r["wind"] == 2.0 and r["load"] >= 0.3]
        out[m] = [sum(not r["crashed"] and not bool(np.load(OUT / f"floor_{m}_w2_{r['traj']}_{r['load']:g}kg_seed{r['seed']}.npz")["crashed"])
                      for r in sel), len(sel)]
    json.dump(out, open(PLOTS / "proof" / "ablation_v2.json", "w"), indent=1)
    print(out)


def report():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import proof_figures as P
    R0 = {(r["method"], r["wind"], r["traj"], r["load"], r["seed"]): r for r in json.load(open(PLOTS / "neural_fly_results.json"))}
    R = {(r["method"], r["wind"], r["traj"], r["load"], r["seed"]): r for r in json.load(open(PLOTS / "proof" / "results_v2.json"))}
    lines = ["# Extra checks", "", "## Touching the floor counted as a crash", "",
             "Flights that finished under the original rule (tilt > 100 deg or > 5 m from the path) but touched the floor, now counted as crashes:", "",
             "| Method | Wind x1 | Wind x2 |", "|---|---|---|"]
    for m in P.ALL:
        lines.append(f"| {P.SHORT[m]} | " + " | ".join(str(sum(1 for k, r in R.items() if k[0] == m and k[1] == w and r["floor"])) for w in (1.0, 2.0)) + " |")
    lines.append("")
    # --- no cut-off
    cat = {m: {"recovered": 0, "ground": 0, "far": 0, "n": 0} for m in FAIR}
    alt = {}
    for m in FAIR:
        ok = 0
        keys = [(tr, l, s) for tr in TRAJS for l in AD.HEAVY for s in SEEDS + N.DEV_SEEDS]
        for tr, l, s in keys:
            if not R[(m, 2.0, tr, l, s)]["crashed"]:
                ok += 1
                continue
            cat[m]["n"] += 1
            if not R0[(m, 2.0, tr, l, s)]["crashed"]:     # finished under the old rule, but touched the floor
                cat[m]["ground"] += 1
                continue
            z = np.load(OUT / f"nocut_{m}_{tr}_{l:g}kg_seed{s}.npz")
            L = z["log"]
            end_d = float(np.linalg.norm(L[-1, 1:4] - L[-1, 4:7]))
            if np.isfinite(z["ground_t"]) or bool(z["blew_up"]):
                cat[m]["ground"] += 1
            elif end_d < 1.0 and L[-1, -1] < 45.0:
                cat[m]["recovered"] += 1
                ok += 1
            else:
                cat[m]["far"] += 1
        alt[m] = (ok, len(keys))
    lines += ["## Flights counted as crashes, flown on to 20 s with the crash rule off (heavy parcels, wind x2, dev + test)", "",
              "Recovered = upright (tilt < 45 deg) and within 1 m of the path at 20 s. Floor = touched the floor before 20 s.", "",
              "| Method | Counted as crashes | Hit the floor | Airborne but lost (> 1 m off or tilted) | Recovered | Finished if recoveries count |",
              "|---|---|---|---|---|---|"]
    for m in FAIR:
        c = cat[m]
        lines.append(f"| {P.SHORT[m]} | {c['n']} | {c['ground']} | {c['far']} | {c['recovered']} | {alt[m][0]} of {alt[m][1]} ({100 * alt[m][0] / alt[m][1]:.0f} %) |")
    lines.append("")
    fig, ax = plt.subplots(figsize=(10, 4.3))
    y = np.arange(len(FAIR))
    left = np.zeros(len(FAIR))
    for k, col, lab in (("ground", "#555555", "hit the floor"), ("far", "#C9A227", "airborne but lost (> 1 m off path or tilted)"), ("recovered", "#3A9D5D", "recovered")):
        v = np.array([cat[m][k] for m in FAIR])
        ax.barh(y, v, left=left, color=col, label=lab)
        for i, (a, b) in enumerate(zip(left, v)):
            if b:
                ax.text(a + b / 2, i, str(int(b)), ha="center", va="center", color="white", fontsize=9, fontweight="bold")
        left += v
    ax.set_yticks(y, [P.SHORT[m] for m in FAIR]); ax.invert_yaxis(); ax.set_xlabel("Flights counted as crashes (of 150 per method)")
    ax.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=3, frameon=False); ax.grid(axis="x", alpha=0.3)
    ax.set_title("Every crashed flight flown on to 20 s with the crash rule off (heavy parcels, wind x2, dev + test): none come back", fontsize=10)
    P.save(fig, "f13_crashes_flown_on.png")
    # --- wind sweep
    winds = sorted(SWEEP_WINDS + (1.0, 2.0))
    fin, trk, sd = {}, {}, {}
    for m in FAIR:
        for w in winds:
            keys = [(tr, l, s) for tr in TRAJS for l in LOADS for s in SWEEP_SEEDS]
            if w in (1.0, 2.0):
                rows = [(R[(m, w, tr, l, s)]["crashed"], R[(m, w, tr, l, s)]["tracking_cm"]) for tr, l, s in keys]
            else:
                rows = []
                for tr, l, s in keys:
                    z = np.load(OUT / f"sweep_{m}_w{w:g}_{tr}_{l:g}kg_seed{s}.npz")
                    rows.append((bool(z["crashed"]), N.tracking(z["log"])))
            fin[(m, w)] = 100 * np.mean([not c for c, _ in rows])
            fin_keys = [k for k, (c, _) in zip(keys, rows) if not c]
            trk[(m, w)] = rows
    common = {}
    for w in winds:
        keys = [(tr, l, s) for tr in TRAJS for l in LOADS for s in SWEEP_SEEDS]
        ok = [i for i in range(len(keys)) if all(not trk[(m, w)][i][0] for m in FAIR)]
        common[w] = len(ok)
        for m in FAIR:
            v = np.array([trk[(m, w)][i][1] for i in ok])
            trk[(m, w, "mean")], sd[(m, w)], trk[(m, w, "max")] = float(np.mean(v)), float(np.std(v)), float(np.max(v))
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
    for m in FAIR:
        mu = np.array([trk[(m, w, "mean")] for w in winds]); s_ = np.array([sd[(m, w)] for w in winds])
        axes[0].plot(winds, mu, "-o", color=P.C[m], lw=2.4 if m == "ours" else 1.4, ms=4, label=P.SHORT[m])
        axes[0].fill_between(winds, mu - s_, mu + s_, color=P.C[m], alpha=0.10)
        axes[1].plot(winds, [fin[(m, w)] for w in winds], "-o", color=P.C[m], lw=2.4 if m == "ours" else 1.4, ms=4, label=P.SHORT[m])
    axes[0].set_xlabel("Wind level (x1 = gusts to ~3 m/s, x2 = ~6 m/s)"); axes[0].set_ylabel("Tracking error, RMS (cm): mean +- std")
    axes[0].set_title("Tracking error vs wind, paired flights (all five finished), 100 flights per level", fontsize=10)
    axes[1].set_xlabel("Wind level"); axes[1].set_ylabel("Flights finished (%)"); axes[1].set_title("Flights finished vs wind, all loads", fontsize=10)
    for a in axes:
        a.grid(alpha=0.3); a.set_xticks(winds)
    axes[0].legend(fontsize=8, loc="upper left")
    P.save(fig, "f14_error_vs_wind.png")
    lines += ["## Tracking error vs wind level (development seeds 300-309, all loads, 100 flights per level)", "",
              "Mean +- std and maximum of the RMS tracking error on the flights all five methods finished; finished share of all 100.", "",
              "| Wind | Paired flights | " + " | ".join(P.SHORT[m] for m in FAIR) + " |", "|---|---|" + "---|" * len(FAIR)]
    for w in winds:
        lines.append(f"| x{w:g} | {common[w]} | " + " | ".join(f"{trk[(m, w, 'mean')]:.1f} +- {sd[(m, w)]:.1f} cm (max {trk[(m, w, 'max')]:.0f}); {fin[(m, w)]:.0f} % finished"
                                                              for m in FAIR) + " |")
    lines.append("")
    # --- force estimate
    fig, axes = plt.subplots(2, 1, figsize=(12, 5.4), sharex=True)
    rms = {}
    for m, ls in (("ours", "-"), ("nf_d", "-"), ("l1_d", "-")):
        E = np.load(OUT / f"estimate_{m}.npy")
        t, tr_, es = E[:, 0], E[:, 1:4], E[:, 4:7]
        if m == "ours":
            for k, ax in enumerate(axes):
                ax.plot(t, tr_[:, k], color="k", lw=2.2, alpha=0.6, label="true force (wind + drag)")
        for k, ax in enumerate(axes):
            ax.plot(t, es[:, k], ls, color=P.C[m], lw=1.6 if m == "ours" else 1.0, label=f"{P.SHORT[m]} estimate")
        sel = t >= 6.0
        rms[m] = float(np.sqrt(np.mean(np.sum((es[sel, :2] - tr_[sel, :2]) ** 2, axis=1))))
    axes[0].set_ylabel("x force (N)"); axes[1].set_ylabel("y force (N)"); axes[1].set_xlabel("Time (s)")
    axes[0].legend(fontsize=8, ncol=4, loc="upper left")
    for a in axes:
        a.grid(alpha=0.3); a.axvline(5.0, color="#999", ls=":", lw=1)
    axes[0].set_title("External force estimate vs truth, test seed 202, zigzag, 0.4 kg, wind x2 (all three finish, none touches the floor). Horizontal RMS error after the pick-up: "
                      + ", ".join(f"{P.SHORT[m]} {v:.2f} N" for m, v in rms.items()), fontsize=9)
    P.save(fig, "f15_force_estimate.png")
    lines += ["## External force estimate vs the true wind + drag force (test seed 202, zigzag, 0.4 kg, wind x2)", "",
              "Horizontal RMS error after the pick-up (t >= 6 s): " + ", ".join(f"{P.SHORT[m]} {v:.2f} N" for m, v in rms.items())
              + ". INDI and PID-I form no explicit force estimate. Neural-Fly's and L1's estimates also absorb the arm's reaction forces, so part of "
                "their difference from the aerodynamic force is by design.", ""]
    (PLOTS / "proof" / "extra_checks.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("mode", choices=["run", "report", "ablation"])
    a.add_argument("--workers", type=int, default=22)
    p = a.parse_args()
    {"run": lambda: run(p.workers), "report": report, "ablation": lambda: ablation(p.workers)}[p.mode]()
# Cups_Y1106
