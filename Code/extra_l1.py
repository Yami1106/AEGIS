"""
EXTRA (beyond this week's result): our analytic load estimate against a published state-of-the-art adaptive controller.

L1-adaptive augmentation of geometric control (Wu, Cheng, Zhao, Hovakimyan et al., "L1Quad: L1 adaptive augmentation of geometric
control for agile quadrotors with performance guarantees", arXiv 2302.07208, 2023; L1 law as in Hanover et al., RA-L 2022). It treats
everything the model misses (the load's weight, wind, thrust errors) as one unknown force sigma and cancels it:
    predictor   v_hat' = -g e3 + (f / m) R e3 + sigma_hat - a (v_hat - v)          v: speed of the centre of mass (estimated)
    adaptation  sigma_hat = -a e^{-aT} / (1 - e^{-aT}) (v_hat - v)                  piecewise constant, every T
    control     the geometric controller is asked for a_d - C(s) sigma_hat          C(s): first-order low-pass, cutoff w_c
The centre of mass moves only under external forces (thrust, gravity, wind, load), whatever the arm does inside the robot, so this
model is exact for it. We use L1's translational channel only: a rotational channel would see our arm-motion feed-forward (which
cancels the arm's reaction) as a disturbance and fight it.

Controllers compared (the same flight controller and simulator as this week's test):
    none          no load estimate, no adaptation
    l1            L1 alone (published method; no load estimate)
    analytic      our analytic load estimate (this week's result)
    analytic_l1   both: the analytic estimate fixes the load (thrust, centre of mass, arm torques), L1 the rest (wind)
    true          told the true load (reference)
Wind gusts 1 and 2 m/s. L1's two settings (a, w_c) were picked on development seeds 300-302 (`tune`), never on the test seeds.

Scores: tracking RMS (cm) and crashes; the dip after a grab (largest distance from the path in the 1.5 s after the load arrives).

Usage (from the repo root):
    python Code/extra_l1.py tune --workers 6       # development seeds only: picks a and w_c
    python Code/extra_l1.py run --workers 6        # test seeds 200-204
    python Code/extra_l1.py report
Outputs: Plots/extra_l1.md, Plots/extra_l1.json, Plots/extra_l1.png; raw logs in ../Capstone_local_files/extra_l1_flights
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
from calib_compare import DURATION, LOADS, PLOTS, ROOT, SCENARIOS, SEEDS, schedule  # noqa: E402
from calibrated_load import CalibLoadEnv  # noqa: E402
from extra_robustness import ScaledNormal  # noqa: E402
from quadrotor_sim import SE3Controller  # noqa: E402
from real_sim import allocate  # noqa: E402

G = 9.81
E3 = np.array([0.0, 0.0, 1.0])
FLIGHTS = Path(os.environ.get("CAPSTONE_EXTRA_L1_FLIGHTS", ROOT.parent / "Capstone_local_files" / "extra_l1_flights"))
METHODS = ("none", "l1", "analytic", "analytic_l1", "true")
NAMES = {"none": "No estimate", "l1": "L1 adaptive (published)", "analytic": "Analytic estimate (ours)",
         "analytic_l1": "Analytic + L1 (ours)", "true": "Told the true load (reference)"}
COLORS = {"none": "#B2B7BB", "l1": "#B7A079", "analytic": "#2C6A8C", "analytic_l1": "#AB192D", "true": "#222222"}
WINDS = (1.0, 2.0)
EVERY = 5                                   # physics steps per L1 update (T = 0.01 s)
TUNE_GRID = [(a, wc) for a in (10.0, 20.0) for wc in (6.0, 12.0, 25.0)]
TUNE_SEEDS = (300, 301, 302)
CHOSEN = PLOTS / "extra_l1_settings.json"
GRAB_WINDOW = 1.5


class L1SE3(SE3Controller):
    """The same geometric controller, asked for the desired acceleration minus L1's filtered estimate of the unknown force."""

    def compute(self, x, v, R, Omega, x_d, v_d, x_dd, b1_d, *a, **k):
        return super().compute(x, v, R, Omega, x_d, v_d, x_dd - self.l1_acc, b1_d, *a, **k)


class L1Force:
    def __init__(self, a, wc, dt):
        self.T = EVERY * dt
        self.a = a
        self.gain = a * np.exp(-a * self.T) / (1.0 - np.exp(-a * self.T))
        self.alpha = 1.0 - np.exp(-wc * self.T)
        self.vhat, self.out, self.k = None, np.zeros(3), 0

    def update(self, v, R, f, m):
        self.k += 1
        if self.k % EVERY:
            return self.out
        if self.vhat is None:
            self.vhat = v.copy()
        vt = self.vhat - v
        sigma = -self.gain * vt
        self.out = self.out + self.alpha * (sigma - self.out)
        self.vhat = self.vhat + self.T * (-G * E3 + (f / m) * R[:, 2] + sigma - self.a * vt)
        return self.out


class L1LoadEnv(CalibLoadEnv):
    VERSION = 1       # the tested version. 2 (thrust after the rotor limits + no kick on mass updates) was tried on development seeds
                      # only: it cut the analytic+L1 crashes from 21 to 10-14 of 24 but did not remove them (rotor saturation)

    def reset(self, traj, duration, seed, sched, method, flight_seed, l1=None, **kw):
        base = {"l1": "none", "analytic_l1": "analytic"}.get(method, method)
        super().reset(traj, duration, seed, sched, base, flight_seed, **kw)
        self.l1 = L1Force(l1[0], l1[1], self.dt) if (l1 is not None and method in ("l1", "analytic_l1")) else None
        if self.l1 is not None:
            self.ctrl.__class__ = L1SE3
            self.ctrl.l1_acc = np.zeros(3)
            self.l1_mhat = self.m_hat

    def controller(self, st, t):
        f, M, tau, x_d = super().controller(st, t)
        if self.l1 is not None:
            _, v = self._nominal_at(st)                              # the centre of mass's speed, as the controller sees it
            f_l1 = f
            if self.VERSION >= 2:
                f_l1 = float(allocate(f, M).sum())                   # the thrust the rotors can actually give (anti-windup)
                if abs(self.m_hat - self.l1_mhat) > 1e-9:            # the mass estimate changed: the modelled centre of mass moved,
                    self.l1.vhat = None                              # so restart the predictor there instead of reading a kick
                    self.l1_mhat = self.m_hat
            self.ctrl.l1_acc = self.l1.update(v, st["R"], f_l1, self.m_total)
        return f, M, tau, x_d


def stem(method, wind, scen, load, seed, tag=""):
    return f"{tag}{method}_w{wind:g}_{scen}_{load:g}kg_seed{seed}"


def fly(job):
    from moving_arm import ARM_SEG
    method, wind, scen, load, seed, l1, tag, out = job
    traj, kind = SCENARIOS[scen]
    flight_seed = 10_000 * seed + 100 * list(SCENARIOS).index(scen) + LOADS.index(load)
    env = L1LoadEnv()
    env.reset(traj, DURATION, seed, schedule(kind, load), method, flight_seed, l1=l1, arm="random", arm_seg=ARM_SEG["normal"])
    env.rrng = ScaledNormal(env.rrng, wind)
    L, E = env.run()
    np.savez_compressed(Path(out) / f"{stem(method, wind, scen, load, seed, tag)}.npz", log=L, est=E, crashed=env.stats["crashed"])
    return stem(method, wind, scen, load, seed, tag), bool(env.stats["crashed"])


def scores(L, kind):
    t = L[:, 0]
    e = np.linalg.norm(L[:, 1:4] - L[:, 4:7], axis=1) * 100
    arrive = 3.0 if kind == "carry" else 5.0
    w = (t >= arrive) & (t < arrive + GRAB_WINDOW)
    return dict(tracking_cm=float(np.sqrt(np.mean(e[t >= 2.0] ** 2))), dip_cm=float(e[w].max()) if w.any() else np.nan)


def pool_run(jobs, workers):
    todo = [j for j in jobs if not (Path(j[7]) / f"{stem(j[0], j[1], j[2], j[3], j[4], j[6])}.npz").exists()]
    print(f"{len(todo)} flights", flush=True)
    with Pool(min(workers, max(len(todo), 1))) as pool:
        for i, (name, crashed) in enumerate(pool.imap_unordered(fly, todo), 1):
            if crashed or i % 50 == 0:
                print(f"{i}/{len(todo)} {name}{'  CRASHED' if crashed else ''}", flush=True)


def tune(workers):
    """Development seeds only: for each L1 setting, L1 alone on grab flights in 1 and 2 m/s wind. Fewest crashes, then lowest tracking."""
    out = FLIGHTS / "tune"
    out.mkdir(parents=True, exist_ok=True)
    scen_t = ("line_grab", "zigzag_grab")
    jobs = [("l1", w, s, l, seed, g, f"a{g[0]:g}_wc{g[1]:g}_", str(out)) for g in TUNE_GRID for w in WINDS for s in scen_t for l in LOADS for seed in TUNE_SEEDS]
    pool_run(jobs, workers)
    best = None
    for g in TUNE_GRID:
        crashes, track = 0, []
        for w in WINDS:
            for s in scen_t:
                for l in LOADS:
                    for seed in TUNE_SEEDS:
                        z = np.load(out / f"{stem('l1', w, s, l, seed, f'a{g[0]:g}_wc{g[1]:g}_')}.npz")
                        crashes += int(z["crashed"])
                        if not z["crashed"]:
                            track.append(scores(z["log"], "grab")["tracking_cm"])
        score = (crashes, float(np.mean(track)))
        print(f"a = {g[0]:g}, w_c = {g[1]:g} rad/s: {crashes} crashes, tracking {score[1]:.1f} cm", flush=True)
        if best is None or score < best[1]:
            best = (g, score)
    PLOTS.mkdir(parents=True, exist_ok=True)
    CHOSEN.write_text(json.dumps(dict(a=best[0][0], w_c=best[0][1], dev_crashes=best[1][0], dev_tracking_cm=best[1][1],
                                      note="chosen on development seeds 300-302 (L1 alone, grab flights, wind 1 and 2 m/s)"), indent=1))
    print("chosen", best)


def test_jobs():
    c = json.loads(CHOSEN.read_text())
    l1 = (c["a"], c["w_c"])
    return [(m, w, s, l, seed, l1, "", str(FLIGHTS / "test")) for m in METHODS for w in WINDS for s in SCENARIOS for l in LOADS for seed in SEEDS]


def run(workers):
    (FLIGHTS / "test").mkdir(parents=True, exist_ok=True)
    pool_run(test_jobs(), workers)


def report():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    c = json.loads(CHOSEN.read_text())
    rows = []
    for m, w, s, l, seed, *_ in test_jobs():
        z = np.load(FLIGHTS / "test" / f"{stem(m, w, s, l, seed)}.npz")
        r = dict(method=m, wind=w, scenario=s, load=l, seed=seed, crashed=bool(z["crashed"]))
        if not r["crashed"]:
            r.update(scores(z["log"], SCENARIOS[s][1]))
        rows.append(r)
    (PLOTS / "extra_l1.json").write_text(json.dumps(rows, indent=1))
    mean = lambda v: float(np.mean(v)) if len(v) else float("nan")
    # like-for-like: only cases (wind, scenario, load, seed) that every method finished
    key = lambda r: (r["wind"], r["scenario"], r["load"], r["seed"])
    done = {}
    for r in rows:
        done.setdefault(key(r), set())
        if not r["crashed"]:
            done[key(r)].add(r["method"])
    common = {k for k, v in done.items() if len(v) == len(METHODS)}
    L = ["# EXTRA: analytic load estimate vs L1 adaptive control (beyond this week's result)", "",
         f"L1 settings chosen on development seeds 300-302: a = {c['a']:g}, w_c = {c['w_c']:g} rad/s, update every {EVERY * 2} ms. "
         f"Test seeds 200-204, {len(SCENARIOS)} flight types x {len(LOADS)} loads, each controller in its own flights.", ""]
    summ = {}
    for w in WINDS:
        L += [f"## Wind gusts {w:g} m/s", "", "| Controller | Crashes | Tracking RMS (all finished flights) | Tracking RMS (cases every controller finished) | Dip after the grab (same cases) |",
              "|---|---|---|---|---|"]
        for m in METHODS:
            sel = [r for r in rows if r["method"] == m and r["wind"] == w]
            fin = [r for r in sel if not r["crashed"]]
            com = [r for r in fin if key(r) in common]
            summ[(m, w)] = (sum(r["crashed"] for r in sel), mean([r["tracking_cm"] for r in com]), mean([r["dip_cm"] for r in com]))
            L.append(f"| {NAMES[m]} | {summ[(m, w)][0]} of {len(sel)} | {mean([r['tracking_cm'] for r in fin]):.1f} cm | {summ[(m, w)][1]:.1f} cm ({len(com)} flights) | {summ[(m, w)][2]:.1f} cm |")
        L.append("")
    (PLOTS / "extra_l1.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))

    fig, axes = plt.subplots(1, 3, figsize=(16, 4.6))
    x = np.arange(len(WINDS))
    wdt = 0.8 / len(METHODS)
    for i, m in enumerate(METHODS):
        off = (i - (len(METHODS) - 1) / 2) * wdt
        for ax, j, lab in ((axes[0], 1, "tracking RMS (cm)"), (axes[1], 2, "largest dip after the grab (cm)"), (axes[2], 0, "crashed flights (of 60)")):
            vals = [summ[(m, w)][j] for w in WINDS]
            b = ax.bar(x + off, vals, wdt, color=COLORS[m], label=NAMES[m])
            ax.bar_label(b, fmt="%.0f", fontsize=7)
            ax.set_ylabel(lab)
    titles = ("How closely it follows the path", "How far it dips when the load arrives", "Crashes")
    for ax, ttl in zip(axes, titles):
        ax.set_xticks(x, [f"wind {w:g} m/s" for w in WINDS]); ax.set_title(ttl); ax.grid(axis="y", alpha=0.3)
    h, lab = axes[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", ncol=5, fontsize=9, frameon=False)
    fig.suptitle("EXTRA: analytic load estimate vs published L1 adaptive control (lower is better; tracking and dip over cases every controller finished)")
    fig.tight_layout(rect=(0, 0.08, 1, 1)); fig.savefig(PLOTS / "extra_l1.png", dpi=130); plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["tune", "run", "report"])
    p.add_argument("--workers", type=int, default=6)
    a = p.parse_args()
    {"tune": tune, "run": run, "report": report}[a.mode](a.workers) if a.mode != "report" else report()
