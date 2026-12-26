"""
EXTRA (beyond this week's result): wind-aware flight. Payload-aware flight finished 93 % of heavy-load flights in normal wind but only
58 % in wind twice as strong. This finds out why and fixes it, using one more thing the analytic weighing makes possible.

Why it failed (development seeds 300-309, wind x2, 0.3-0.5 kg, payload-aware flight):
  - wind x2 means gusts of 6-8 m/s. The controller does not know the wind: it only reacts once it has been blown 2-5 m off the path,
    then pulls back hard (up to 50 deg of tilt), and the heavy load on the soft arm starts to swing (30-70 deg at the shoulder).
  - payload-aware tilt control (rule 3) softens the tilt loop to 6-7 rad/s with a heavy load: right in calm air, too slow in gusts.
  - not the cause: the load estimate (it collapses only during the final tumble), the arm posture (folding the arm does not help:
    extra_rl_arm.py), the position recovery alone (capping it did not help).
  - a stiffer or more damped arm could not be tested: in this servo model (velocity from a filtered encoder, 500 Hz loop) the light
    joints become unstable with higher gains, a limit of the servo model rather than of the physics.

The fix: measure the wind. Once the joints give the load's mass, the momentum balance of the whole robot that our Bayesian estimate
used for the mass (and that wind spoiled) has one unknown left: the external force, i.e. the wind. A momentum disturbance observer
    F_hat = K ( m v - m v0 - integral( thrust + gravity + F_hat ) dt ),   m = robot + load from the joints,  K = 2 /s
gives the wind force with no extra sensor. It is used twice:
  gust-aware tilt control   the tilt loop is softened for the load as before (rule 3), then stiffened back toward 8 rad/s in proportion
                            to the measured gustiness (2 s RMS of the horizontal wind force, full at 10 % of the robot's weight)
  wind feed-forward         the controller leans into the measured wind (a_ff = a_d - F_hat / m) instead of waiting to be blown off

The rule and its constants were chosen on development seeds 300-309 (8 rad/s: 7 and 10 rad/s and a fixed 8 were worse), checked on
seeds 310-319, then run once on the test seeds. The flights are those of extra_payload_aware.py, so 'payload' at wind 1 reproduces it.

Modes (all on the same flights, the same payload-aware arm and the same flight controller underneath):
    payload      payload-aware flight, no wind handling (our previous step)
    l1           + L1 adaptive control (published: Wu et al. 2023, L1Quad), which cancels the unknown force without measuring it;
                 tuned for this task on development seeds 300-309, wind x2 (grid a = 5, 10, 20 x w_c = 6, 12, 25): a = 10, w_c = 12
    indi         + cascaded INDI outer loop (Smeur, de Croon, Chu 2018; Tal & Karaman 2021), the state of the art for gust rejection:
                 the thrust vector is T = T_f + m (a_ref - a_f), with the accelerometer's acceleration and the applied thrust low-passed
                 at the same cutoff; tuned for this task on the same seeds (3, 6, 12, 25 Hz): 3 Hz
    gust         + gust-aware tilt control only
    ff           + wind feed-forward only
    obs_nomass   wind-aware flight without the weighing: the observer and the gust rule use the robot's mass without the load
    wind         wind-aware flight (ours: gust-aware tilt + wind feed-forward, with the mass from the joints)
    oracle       wind-aware flight told the true wind force and the true mass (an upper bound no real robot has)
Realism: this week's paths and speeds; a friction-held parcel slips above 0.5 g at the gripper (fixed before any flight): reported.

Usage (from the repo root):
    python Code/extra_wind_aware.py run --workers 22 [--dev]      # --dev: development seeds 300-319
    python Code/extra_wind_aware.py report [--dev]
Outputs: Plots/extra_wind_aware[_dev].md / .json / .png; raw logs in ../Capstone_local_files/extra_wind_aware_flights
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
from am_env import G  # noqa: E402
from calib_compare import DURATION, PLOTS, ROOT, SEEDS  # noqa: E402
from extra_payload_aware import PayloadAwareEnv  # noqa: E402
from extra_reach import LOADS, T_GRAB, TRAJS  # noqa: E402

FLIGHTS = Path(os.environ.get("CAPSTONE_WIND_AWARE_FLIGHTS", ROOT.parent / "Capstone_local_files" / "extra_wind_aware_flights"))
DEV_SEEDS = tuple(range(300, 320))
WINDS = (1.0, 2.0)
K_OBS = 2.0                      # 1/s: wind observer bandwidth
WN_GUST = 8.0                    # rad/s: tilt-loop bandwidth in full gusts
GUST_FULL = 0.10                 # gustiness (horizontal wind force RMS / weight) at which the tilt loop is fully stiffened
A_SLIP = 0.5 * 9.81              # m/s^2: gripper acceleration at which a friction-held parcel slips
MODES = ("payload", "l1", "indi", "gust", "ff", "obs_nomass", "wind", "oracle")
NAMES = {"payload": "Payload-aware flight", "l1": "+ L1 adaptive (published, tuned)", "indi": "+ INDI (published, tuned)", "gust": "+ gust-aware tilt control", "ff": "+ wind feed-forward",
         "obs_nomass": "Wind-aware, no weighing", "wind": "Wind-aware flight (ours)", "oracle": "Told the true wind and mass (upper bound)"}
COLORS = {"payload": "#B2B7BB", "l1": "#B7A079", "indi": "#7A6A4F", "gust": "#9EC3D6", "ff": "#2C6A8C", "obs_nomass": "#D9A0A8", "wind": "#AB192D", "oracle": "#222222"}
L1_A, L1_WC = 10.0, 12.0         # L1 settings tuned for this task on development seeds 300-309, wind x2
INDI_FC = 3.0                    # Hz: INDI filter cutoff, tuned for this task on the same seeds
E3 = np.array([0.0, 0.0, 1.0])


class Gusts:
    """The flight's random generator with the wind gusts k times stronger (as extra_robustness.ScaledNormal)."""

    def __init__(self, rng, k):
        self.rng, self.k = rng, k

    def normal(self, *a, **kw):
        return self.k * self.rng.normal(*a, **kw)

    def __getattr__(self, name):
        if name.startswith("__") or name == "rng":
            raise AttributeError(name)
        return getattr(self.rng, name)


class LowPass2:
    """Second-order critically damped low-pass at fc Hz (the INDI filter, the same on acceleration and thrust)."""

    def __init__(self, fc, dt):
        self.w, self.dt, self.x, self.v = 2 * np.pi * fc, dt, None, None

    def __call__(self, u):
        u = np.asarray(u, float)
        if self.x is None:
            self.x, self.v = u.copy(), np.zeros_like(u)
        self.v = self.v + self.dt * (self.w ** 2 * (u - self.x) - 2 * self.w * self.v)
        self.x = self.x + self.dt * self.v
        return self.x


class WindAwareEnv(PayloadAwareEnv):
    def start(self, traj, mode, load, seed, flight_seed, wind):
        self.reset(traj, "full", load, seed, flight_seed)
        self.rrng = Gusts(self.rrng, wind)
        self.wmode = mode
        if mode == "oracle":
            self.method = "true"                     # the controller is told the true load
        self.use_gust = mode in ("gust", "wind", "obs_nomass", "oracle")
        self.use_ff = mode in ("ff", "wind", "obs_nomass", "oracle")
        self.l1 = None
        if mode == "l1":
            from extra_l1 import L1Force
            self.l1 = L1Force(L1_A, L1_WC, self.dt)
        self.indi = None
        if mode == "indi":
            self.indi = (LowPass2(INDI_FC, self.dt), LowPass2(INDI_FC, self.dt))
            self.a_f, self.T_f, self.indi_on = np.zeros(3), np.zeros(3), False
        if self.use_gust:
            self.gains = False                       # the tilt gain is set below (rule 3 + gusts)
        self.I, self.p0, self.m_prev, self.Fh, self.g2 = None, None, None, np.zeros(3), 0.0
        self.hand_p, self.grip, self.wlog = [], [], []
        orig, env = self.ctrl.compute, self

        def compute(x, v, R, Om, xd, vd, ad, b1d, Omega_d=None, Omega_d_dot=None):
            env._observe(v, R)
            if env.use_ff:
                ad = ad - env.Fh / env.m_total       # lean into the measured wind
            if env.l1 is not None:
                ad = ad - env.l1.update(v, R, float(env.f_hat_rotor.sum()), env.m_total)
            if env.indi is not None and env.indi_on:              # INDI: T = T_f + m (a_ref - a_f), handed to the same controller
                c, m = env.ctrl, env.m_total
                pd = c.k_x * (x - xd) + c.k_v * (v - vd)
                T_des = env.T_f + m * (ad - pd / m - env.a_f)
                ad = (T_des + pd) / m - G * E3
            return orig(x, v, R, Om, xd, vd, ad, b1d, Omega_d, Omega_d_dot)
        self.ctrl.compute = compute

    def _estimate(self, s, f):
        super()._estimate(s, f)
        if self.indi is not None:                    # the accelerometer (world) and the thrust the rotors give, both filtered
            self.a_f = self.indi[0](s.R @ s.acc - G * E3)
            self.T_f = self.indi[1](s.R @ E3 * float(self.f_hat_rotor.sum()))
            self.indi_on = True

    def _observe(self, v, R):
        """Momentum disturbance observer with the mass from the joints: what force is left over is the wind."""
        if self.wmode == "oracle":                    # the upper bound: the true external force (wind and drag) and the true mass
            self.Fh = self.data.xfrc_applied[self.drone, :3].copy()
            self.g2 += self.dt / 2.0 * (float(self.Fh[0] ** 2 + self.Fh[1] ** 2) - self.g2)
            return
        m = self.m if self.wmode == "obs_nomass" else self.m_total      # obs_nomass: the robot's mass without the load
        p = m * v
        if self.I is None:
            self.I, self.p0, self.m_prev = np.zeros(3), p.copy(), m
        if abs(m - self.m_prev) > 1e-6:              # the measured mass changed (grasp): keep the estimate continuous
            self.p0 = self.p0 + (m - self.m_prev) * v
            self.m_prev = m
        self.I += (R @ E3 * float(self.f_hat_rotor.sum()) - m * G * E3 + self.Fh) * self.dt
        self.Fh = K_OBS * (p - self.p0 - self.I)
        n, lim = np.linalg.norm(self.Fh), 0.5 * m * G
        if n > lim:
            self.Fh *= lim / n
        self.g2 += self.dt / 2.0 * (float(self.Fh[0] ** 2 + self.Fh[1] ** 2) - self.g2)

    def controller(self, st, t):
        if self.use_gust:
            J = getattr(self.ctrl, "J", None)
            if J is not None and np.ndim(J) == 2:
                ratio = (self.m_total_true() if self.wmode == "oracle" else self.m_total) / J[1, 1]
                if self.ratio0 is None:
                    self.ratio0 = ratio
                wn_p = float(np.clip(10.0 * np.sqrt(ratio / self.ratio0), 5.0, 10.0))           # rule 3: soften for the load
                gust = float(np.clip(np.sqrt(self.g2) / (GUST_FULL * self.m_total * G), 0.0, 1.0))
                self.WN_ATT = wn_p + max(WN_GUST - wn_p, 0.0) * gust                          # stiffen back with the gusts
        return super().controller(st, t)

    def physics_step(self, f_hat=0.0, tau_hat=0.0):
        super().physics_step(f_hat, tau_hat)
        if self.stats["crashed"]:
            return
        if self.stats["n"] % 5 == 0:                 # gripper acceleration, second difference over 0.01 s
            self.hand_p.append(self.data.xipos[self.hand].copy())
            if len(self.hand_p) >= 3:
                p0, p1, p2 = self.hand_p[-3:]
                if self.data.time > T_GRAB:
                    self.grip.append(float(np.linalg.norm(p2 - 2 * p1 + p0)) / (5 * self.dt) ** 2)
                self.hand_p = self.hand_p[-2:]
        if self.stats["n"] % 50 == 0:
            self.wlog.append([self.data.time, self.WN_ATT, float(np.hypot(*self.Fh[:2])), float(np.hypot(*self.wind_x[:2]))])


def stem(mode, traj, load, seed, wind):
    return f"{mode}_w{wind:g}_{traj}_{load:g}kg_seed{seed}"


def fly(job):
    mode, traj, load, seed, wind = job
    env = WindAwareEnv()
    env.start(traj, mode, load, seed, 10_000 * seed + 500 + 10 * TRAJS.index(traj) + LOADS.index(load), wind)   # extra_payload_aware's flights
    L, E = env.run()
    np.savez_compressed(FLIGHTS / f"{stem(*job)}.npz", log=L, est=E, reach=np.asarray(env.reach_log), crashed=env.stats["crashed"],
                        grip=np.asarray(env.grip), wlog=np.asarray(env.wlog))
    return stem(*job), bool(env.stats["crashed"])


def jobs(dev):
    return [(m, tr, l, s, w) for m in MODES for w in WINDS for tr in TRAJS for l in LOADS for s in (DEV_SEEDS if dev else SEEDS)]


def run(workers, dev):
    FLIGHTS.mkdir(parents=True, exist_ok=True)
    todo = [j for j in jobs(dev) if not (FLIGHTS / f"{stem(*j)}.npz").exists()]
    print(f"{len(todo)} flights", flush=True)
    with Pool(min(workers, max(len(todo), 1))) as pool:
        for i, _ in enumerate(pool.imap_unordered(fly, todo), 1):
            if i % 100 == 0:
                print(f"{i}/{len(todo)}", flush=True)


def report(dev):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rows = []
    for j in jobs(dev):
        z = np.load(FLIGHTS / f"{stem(*j)}.npz")
        L, E, Rr = z["log"], z["est"], z["reach"]
        r = dict(mode=j[0], traj=j[1], load=j[2], seed=j[3], wind=j[4], crashed=bool(z["crashed"]))
        if not r["crashed"]:
            e = np.linalg.norm(L[:, 1:4] - L[:, 4:7], axis=1) * 100
            r["tracking_cm"] = float(np.sqrt(np.mean(e[L[:, 0] >= 2.0] ** 2)))
            r["reach_cm"] = 100 * float(np.mean(Rr[Rr[:, 0] >= DURATION - 3.0, 1]))
            held = E[:, 0] >= T_GRAB + 2.0
            r["est_acc"] = 100 * (1 - float(np.mean(np.abs(E[held, 2] - E[held, 1]))) / j[2])
            after = L[:, 0] >= T_GRAB + 1.0
            r["tilt_rms_deg"] = float(np.sqrt(np.mean(L[after, -1] ** 2)))
            g = z["grip"]
            r["slip_pct"] = 100 * float(np.mean(g > A_SLIP)) if len(g) else 0.0
        rows.append(r)
    tag = "_dev" if dev else ""
    PLOTS.mkdir(parents=True, exist_ok=True)
    (PLOTS / f"extra_wind_aware{tag}.json").write_text(json.dumps(rows, indent=1))
    mean = lambda v: float(np.mean(v)) if len(v) else float("nan")
    seeds = DEV_SEEDS if dev else SEEDS
    n = len(TRAJS) * len(seeds)
    out = [f"# EXTRA: wind-aware flight (beyond this week's result){' - DEVELOPMENT SEEDS' if dev else ''}", "",
           f"Seeds {seeds[0]}-{seeds[-1]}, slow line and zigzag, load picked up at {T_GRAB:g} s and carried to {DURATION:g} s; wind x1 (gusts ~1 m/s "
           f"standard deviation) and x2 (gusts up to 6-8 m/s). {n} flights per mode, load and wind. Heavy = 0.3-0.5 kg.", ""]
    S = {}
    for w in WINDS:
        out += [f"## Wind x{w:g}", "", "| Mode | Finished, all | Finished, heavy | " + " | ".join(f"{l:g} kg" for l in LOADS)
                + " | Tracking | Tilt RMS | Weighing | Load held out | Gripper over slip limit |", "|---|---|---|" + "---|" * len(LOADS) + "---|---|---|---|---|"]
        for m in MODES:
            sel = [r for r in rows if r["mode"] == m and r["wind"] == w]
            fin = [r for r in sel if not r["crashed"]]
            heavy = [r for r in sel if r["load"] >= 0.3]
            S[(m, w)] = s = dict(fin=len(fin), n=len(sel), hfin=sum(not r["crashed"] for r in heavy), hn=len(heavy),
                                 per=[sum(1 for r in sel if r["load"] == l and not r["crashed"]) for l in LOADS],
                                 track=mean([r["tracking_cm"] for r in fin]), tilt=mean([r["tilt_rms_deg"] for r in fin]), acc=mean([r["est_acc"] for r in fin]),
                                 reach=mean([r["reach_cm"] for r in fin]), slip=mean([r["slip_pct"] for r in fin]))
            out.append(f"| {NAMES[m]} | {s['fin']} of {s['n']} ({100 * s['fin'] / s['n']:.0f} %) | {s['hfin']} of {s['hn']} ({100 * s['hfin'] / s['hn']:.0f} %) | "
                       + " | ".join(str(x) for x in s["per"]) + f" | {s['track']:.0f} cm | {s['tilt']:.1f} deg | {s['acc']:.1f} % | {s['reach']:.0f} cm | {s['slip']:.1f} % |")
        out.append("")
    (PLOTS / f"extra_wind_aware{tag}.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.6))
    x = np.arange(len(WINDS)); wd = 0.8 / len(MODES)
    for i, m in enumerate(MODES):
        off = (i - (len(MODES) - 1) / 2) * wd
        for ax, f, fmt in ((axes[0], lambda s: 100 * s["hfin"] / s["hn"], "%.0f"), (axes[1], lambda s: s["track"], "%.0f"), (axes[2], lambda s: s["slip"], "%.0f")):
            b = ax.bar(x + off, [f(S[(m, w)]) for w in WINDS], wd, color=COLORS[m], label=NAMES[m])
            ax.bar_label(b, fmt=fmt, fontsize=7)
    axes[0].set_title("Heavy loads (0.3-0.5 kg): flights finished (%)"); axes[1].set_title("Distance from the path (cm RMS, lower is better)")
    axes[2].set_title("Time the parcel would slip (%, lower is better)")
    for ax in axes:
        ax.set_xticks(x, [f"wind x{w:g}" for w in WINDS]); ax.grid(axis="y", alpha=0.3)
    h, lab = axes[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", ncol=4, fontsize=9, frameon=False)
    fig.suptitle("EXTRA: wind-aware flight: with the mass from the joints, the momentum balance measures the wind")
    fig.tight_layout(rect=(0, 0.08, 1, 1)); fig.savefig(PLOTS / f"extra_wind_aware{tag}.png", dpi=130); plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["run", "report"])
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--dev", action="store_true")
    a = p.parse_args()
    run(a.workers, a.dev) if a.mode == "run" else report(a.dev)
