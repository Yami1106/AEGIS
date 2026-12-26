"""
EXTRA (beyond this week's result): payload-aware reach. The drone weighs its load with its own joints (the analytic estimate) and
then moves the arm to the farthest pose it can safely hold with that load.

Why there is a limit. Hovering, the rotors must cancel the moment of the robot's weight about its rotor centre. Four rotors at
+-0.1 m, each 0 to 10 N, can cancel at most (weight) x 0.10 m: the robot's centre of mass may sit at most 0.10 m (horizontally)
from the rotor centre, whatever it weighs. Held forward, the arm and its load push the centre of mass out:
    d(phi) = sin(phi) (S_arm + m s_e) / (M + m)
    phi: the straight arm's angle from hanging down (90 deg = fully forward); S_arm = sum of link mass x distance from the shoulder
    (the arm's own first moment, 0.0675 kg m); s_e = 0.325 m shoulder to end effector; M = 1.52 kg the robot without load
With the arm fully forward, d = 7.7 cm at 0.2 kg, 9.1 cm at 0.3 kg and 10.3 cm at 0.4 kg: above 0.10 m the rotors cannot hold it.
Keeping 40 % of the rotors' moment for control (fixed before any flight, not tuned), the largest safe angle is
    phi_max(m) = asin( min(1, D_LIM (M + m) / (S_arm + m s_e)) ),      D_LIM = 0.06 m
which the drone evaluates live with its measured load m_hat.

Flights (realistic simulator of this week's test, wind 1 m/s): slow line or zigzag; the tool is held fully forward; the load (0.1 to
0.5 kg) is grabbed at 5 s at the end effector and carried to the end. The arm makes a small +-0.08 rad wiggle on shoulder, elbow and
wrist so that its joints keep moving (a still joint's dry friction is unknown, which would freeze the analytic estimate).
    fixed       the arm stays fully forward (the controller uses the analytic estimate)
    adaptive    measure, then reach (ours): on the grasp the arm pulls in to the pose that is safe for the heaviest design
                load (0.5 kg) while the analytic estimate (with change detection) reads the mass; after 0.6 s it moves to
                phi_max(m_hat), the farthest pose that load allows
    folded      the arm is folded close to hanging down the whole flight (reference: safe, but almost no reach)
Scores: crashes; tracking RMS; how far forward the load is held at the end (horizontal reach of the end effector); load estimate
accuracy; rotor saturation (share of time a rotor is at 0 or 10 N).

Usage (from the repo root):
    python Code/extra_reach.py run --workers 6 [--dev]     # --dev: development seeds 300-302
    python Code/extra_reach.py report [--dev]
Outputs: Plots/extra_reach.md, Plots/extra_reach.json, Plots/extra_reach.png; raw logs in ../Capstone_local_files/extra_reach_flights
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
from arm_analytic import ArmModel  # noqa: E402
from calib_compare import DURATION, PLOTS, ROOT, SEEDS  # noqa: E402
from calibrated_load import EVERY, MASS_JOINTS, MIN_SPEED, CalibLoadEnv, CalibratedAnalytic  # noqa: E402
from real_sim import F_ROTOR_MAX  # noqa: E402

FLIGHTS_BASE = Path(os.environ.get("CAPSTONE_EXTRA_REACH_FLIGHTS", ROOT.parent / "Capstone_local_files" / "extra_reach_flights"))
D_LIM = float(os.environ.get("CAPSTONE_D_LIM", 0.06))   # m: centre-of-mass offset allowed (0.06 = 60 % of the rotors' 0.10 m)
VARIANT = "" if D_LIM == 0.06 else f"D{D_LIM:g}"
FLIGHTS = FLIGHTS_BASE / VARIANT if VARIANT else FLIGHTS_BASE   # only the payload-aware flights depend on these
TAG = f"_{VARIANT}" if VARIANT else ""
PHI_MIN = 0.3                 # rad: the arm may not fold closer than this to hanging down (landing legs)
T_GRAB = 5.0
LOADS = (0.1, 0.2, 0.3, 0.4, 0.5)
MODES = ("fixed", "adaptive", "folded")
TRAJS = ("line", "zigzag")
DEV_SEEDS = (300, 301, 302)
WIGGLE = 0.08                 # rad
M_DESIGN = 0.5                # kg: the heaviest load the robot is designed for (the reach it pulls in to while it measures)
T_MEASURE = 0.6               # s after the grasp: hold the safe pose, then reach as far as the measured load allows
SHORT, JUMP, CONFIRM = 10, 0.04, 5   # change detection: 0.1 s window, 40 g disagreement, 5 updates in a row
NAMES = {"fixed": "Arm fixed fully forward", "adaptive": "Payload-aware reach (ours)", "folded": "Arm folded (reference: no reach)"}
COLORS = {"fixed": "#B2B7BB", "adaptive": "#AB192D", "folded": "#2C6A8C"}


def arm_constants():
    """S_arm (kg m), s_e (m) and M (kg) from the robot description, via the analytic model at q = 0 (arm hanging down)."""
    arm = ArmModel()
    Ts, _ = arm.frames(np.zeros(4))
    z_sh = arm.p[1][2]                                              # shoulder axis height in {b}
    s = [z_sh - T[:3, 3][2] for T in Ts]                            # distance below the shoulder of each link's centre of mass
    S_arm = sum(m * max(si, 0.0) for m, si in zip(arm.mass, s))     # link 1 sits above the shoulder: no horizontal shift
    M = 1.05 + sum(arm.mass)
    return S_arm, s[-1], M


S_ARM, S_E, M_ROBOT = arm_constants()


def phi_max(m):
    return float(np.clip(np.arcsin(min(1.0, D_LIM * (M_ROBOT + m) / (S_ARM + m * S_E))), PHI_MIN, np.pi / 2))


def com_offset(phi, m):
    return np.sin(phi) * (S_ARM + m * S_E) / (M_ROBOT + m)


class PostureMotion:
    """Arm reference: a straight arm at angle phi (q2 = -phi), moved smoothly (critically damped, 4 rad/s) toward a goal angle,
    plus a small wiggle on shoulder, elbow and wrist. Returns (q, q', q'') like the random arm motion of the test."""

    W = 8.0

    def __init__(self, phi0):
        self.phi, self.phid, self.phidd, self.goal, self.t = phi0, 0.0, 0.0, phi0, 0.0

    def set_goal(self, phi):
        self.goal = phi

    def __call__(self, t):
        while self.t < t - 1e-12:
            h = min(0.002, t - self.t)
            self.phidd = self.W**2 * (self.goal - self.phi) - 2 * self.W * self.phid
            self.phid += h * self.phidd
            self.phi += h * self.phid
            self.t += h
        f = np.array([0.0, 0.5, 0.6, 0.7]) * 2 * np.pi
        ph = np.array([0.0, 0.0, 1.0, 2.0])
        amp = np.array([0.0, WIGGLE, WIGGLE, WIGGLE]) * min(1.0, t / 1.0)
        q = np.array([0.0, -self.phi, 0.0, 0.0]) + amp * np.sin(f * t + ph)
        qd = np.array([0.0, -self.phid, 0.0, 0.0]) + amp * f * np.cos(f * t + ph)
        qdd = np.array([0.0, -self.phidd, 0.0, 0.0]) - amp * f**2 * np.sin(f * t + ph)
        return q, qd, qdd


class FastAnalytic(CalibratedAnalytic):
    """The calibrated analytic estimate with change detection: when the last 0.1 s disagrees with the 1 s window by more than
    40 g for 5 updates in a row (a grab or a release), the window restarts from the change, so the new mass is read in ~0.15 s."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.n_jump = 0

    @staticmethod
    def _fit(buf):
        X = np.concatenate([b[0] for b in buf]); Y = np.concatenate([b[1] for b in buf])
        den = float(X @ X)
        return float(X @ Y / den) if den > 1e-4 else None

    def update(self, s):
        before = len(self.buf), self.k
        super().update(s)
        if self.k % EVERY or len(self.buf) <= SHORT:
            return
        short, long_ = self._fit(self.buf[-SHORT:]), self._fit(self.buf)
        if short is not None and long_ is not None and abs(short - long_) > JUMP:
            self.n_jump += 1
            if self.n_jump >= CONFIRM:
                self.buf = self.buf[-SHORT:]
                self.n_jump = 0
        else:
            self.n_jump = 0


class ReachEnv(CalibLoadEnv):
    def reset(self, traj, mode, load, seed, flight_seed):
        super().reset(traj, DURATION, seed, [(0.0, 0.0), (T_GRAB, load)], "analytic", flight_seed, arm="random", arm_seg=(1.0, 2.5))
        self.mode = mode
        self.cal_est = FastAnalytic(self.dt, self.calib, self.arm_model)
        self.arm_motion = PostureMotion(np.pi / 2)                      # every flight starts with the tool fully forward
        if mode == "folded":
            self.arm_motion.set_goal(PHI_MIN)                           # folds during the first second
        self.sat, self.reach_log = 0, []

    def physics_step(self, f_hat=0.0, tau_hat=0.0):
        super().physics_step(f_hat, tau_hat)
        if self.stats["crashed"]:
            return
        if self.mode == "adaptive":
            t = self.data.time
            if T_GRAB <= t < T_GRAB + T_MEASURE:                        # just grasped (the robot knows when it closes its gripper):
                self.arm_motion.set_goal(phi_max(M_DESIGN))             # pull in to a pose safe for any design load while it measures
            else:
                self.arm_motion.set_goal(phi_max(self.m_hat))           # then reach as far as the measured load allows
        self.sat += int(np.any(self.f_rotor <= 1e-3) or np.any(self.f_rotor >= F_ROTOR_MAX - 1e-3))
        if self.stats["n"] % 50 == 0:
            d = self.data
            R = d.xmat[self.drone].reshape(3, 3)
            ee = R.T @ (d.xipos[self.hand] - d.xpos[self.drone])
            self.reach_log.append([d.time, float(np.hypot(ee[0], ee[1])), self.arm_motion.phi, self.m_hat, self.m_true])


def stem(mode, traj, load, seed):
    return f"{mode}_{traj}_{load:g}kg_seed{seed}"


def fly(job):
    mode, traj, load, seed = job
    flight_seed = 10_000 * seed + 500 + 10 * TRAJS.index(traj) + LOADS.index(load)
    env = ReachEnv()
    env.reset(traj, mode, load, seed, flight_seed)
    L, E = env.run()
    np.savez_compressed(FLIGHTS / f"{stem(*job)}.npz", log=L, est=E, reach=np.asarray(env.reach_log), crashed=env.stats["crashed"],
                        sat=env.sat / max(env.stats["n"], 1))
    return stem(*job), bool(env.stats["crashed"])


def jobs(dev, modes=None):
    modes = modes or (("adaptive",) if VARIANT else MODES)
    return [(m, tr, l, s) for m in modes for tr in TRAJS for l in LOADS for s in (DEV_SEEDS if dev else SEEDS)]


def run(workers, dev):
    FLIGHTS.mkdir(parents=True, exist_ok=True)
    todo = [j for j in jobs(dev) if not (FLIGHTS / f"{stem(*j)}.npz").exists()]
    print(f"{len(todo)} flights", flush=True)
    with Pool(min(workers, max(len(todo), 1))) as pool:
        for i, (name, crashed) in enumerate(pool.imap_unordered(fly, todo), 1):
            if crashed or i % 25 == 0:
                print(f"{i}/{len(todo)} {name}{'  CRASHED' if crashed else ''}", flush=True)


def report(dev):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rows = []
    for j in jobs(dev, MODES):
        z = np.load((FLIGHTS if j[0] == "adaptive" else FLIGHTS_BASE) / f"{stem(*j)}.npz")
        L, E, Rr = z["log"], z["est"], z["reach"]
        r = dict(mode=j[0], traj=j[1], load=j[2], seed=j[3], crashed=bool(z["crashed"]), sat_pct=100 * float(z["sat"]),
                 t_end=float(L[-1, 0]))
        if not r["crashed"]:
            e = np.linalg.norm(L[:, 1:4] - L[:, 4:7], axis=1) * 100
            r["tracking_cm"] = float(np.sqrt(np.mean(e[L[:, 0] >= 2.0] ** 2)))
            r["reach_cm"] = 100 * float(np.mean(Rr[Rr[:, 0] >= DURATION - 3.0, 1]))
            held = E[:, 0] >= T_GRAB + 2.0
            r["est_acc"] = 100 * (1 - float(np.mean(np.abs(E[held, 2] - E[held, 1]))) / j[2])
        rows.append(r)
    tag = ("_dev" if dev else "") + TAG
    PLOTS.mkdir(parents=True, exist_ok=True)
    (PLOTS / f"extra_reach{tag}.json").write_text(json.dumps(rows, indent=1))
    mean = lambda v: float(np.mean(v)) if len(v) else float("nan")
    seeds = DEV_SEEDS if dev else SEEDS
    L = [f"# EXTRA: payload-aware reach (beyond this week's result){' - DEVELOPMENT SEEDS' if dev else ''}", "",
         f"Closed form: phi_max(m) = asin(D (M + m) / (S_arm + m s_e)), D = {D_LIM} m, M = {M_ROBOT:.2f} kg, S_arm = {S_ARM:.4f} kg m, "
         f"s_e = {S_E:.3f} m. Seeds {seeds[0]}-{seeds[-1]}, {len(TRAJS)} paths, load grabbed at {T_GRAB:g} s at full reach, wind 1 m/s.", "",
         "| Load | Closed-form safe reach | " + " | ".join(f"{NAMES[m]}: crashes / reach held / tracking" for m in MODES) + " |",
         "|---|---|" + "---|" * len(MODES)]
    summ = {}
    for l in LOADS:
        cells = []
        for m in MODES:
            sel = [r for r in rows if r["mode"] == m and r["load"] == l]
            fin = [r for r in sel if not r["crashed"]]
            summ[(m, l)] = (sum(r["crashed"] for r in sel), len(sel), mean([r["reach_cm"] for r in fin]), mean([r["tracking_cm"] for r in fin]),
                            mean([r["est_acc"] for r in fin]))
            cells.append(f"{summ[(m, l)][0]} of {len(sel)} / {summ[(m, l)][2]:.0f} cm / {summ[(m, l)][3]:.0f} cm")
        L.append(f"| {l:g} kg | {100 * S_E * np.sin(phi_max(l)):.0f} cm (phi {np.degrees(phi_max(l)):.0f} deg) | " + " | ".join(cells) + " |")
    L += ["", "Load estimate accuracy while held (payload-aware flights that finished): "
          + ", ".join(f"{l:g} kg {summ[('adaptive', l)][4]:.1f} %" for l in LOADS) + "."]
    (PLOTS / f"extra_reach{tag}.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))

    fig, axes = plt.subplots(1, 3, figsize=(16, 4.6))
    mm = np.linspace(0, 0.6, 61)
    axes[0].plot(mm, [100 * S_E * np.sin(phi_max(x)) for x in mm], color=COLORS["adaptive"], lw=2.5, label="safe reach, closed form")
    axes[0].plot(mm, [100 * com_offset(np.pi / 2, x) for x in mm], color=COLORS["fixed"], lw=2, ls="--", label="CoM offset, arm fully forward (cm)")
    axes[0].axhline(10, color="k", ls=":", lw=1); axes[0].text(0.01, 10.5, "rotor limit 10 cm", fontsize=8)
    axes[0].set_xlabel("load (kg)"); axes[0].set_ylabel("cm"); axes[0].set_title("How far forward it may hold the load"); axes[0].legend(fontsize=8); axes[0].grid(alpha=0.3)
    x = np.arange(len(LOADS)); w = 0.8 / len(MODES)
    for i, m in enumerate(MODES):
        off = (i - (len(MODES) - 1) / 2) * w
        b = axes[1].bar(x + off, [summ[(m, l)][0] for l in LOADS], w, color=COLORS[m], label=NAMES[m]); axes[1].bar_label(b, fontsize=7)
        b = axes[2].bar(x + off, [summ[(m, l)][2] for l in LOADS], w, color=COLORS[m]); axes[2].bar_label(b, fmt="%.0f", fontsize=7)
    n = len(TRAJS) * len(seeds)
    axes[1].set_title(f"Crashes (of {n} flights per load)"); axes[2].set_title("How far forward the load is held (cm, finished flights)")
    for ax in axes[1:]:
        ax.set_xticks(x, [f"{l:g} kg" for l in LOADS]); ax.grid(axis="y", alpha=0.3)
    h, lab = axes[1].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", ncol=3, fontsize=9, frameon=False)
    fig.suptitle("EXTRA: payload-aware reach: the drone weighs its load with its joints and pulls the arm in just enough")
    fig.tight_layout(rect=(0, 0.08, 1, 1)); fig.savefig(PLOTS / f"extra_reach{tag}.png", dpi=130); plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["run", "report"])
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--dev", action="store_true")
    a = p.parse_args()
    run(a.workers, a.dev) if a.mode == "run" else report(a.dev)
