"""
EXTRA (beyond this week's result): payload-aware flight. The drone weighs its load with its own joints (the analytic estimate)
and uses that one number three ways:

  1. Safe grasp posture. It cannot know the weight before it lifts, so it grasps with the arm at the reach that is safe for the
     heaviest load it is designed for (0.5 kg): phi_max(0.5) = 32 deg from hanging down, 17 cm in front.
  2. Payload-aware reach (extra_reach.py). Once weighed (about 0.15 s, plus 0.6 s held), it reaches as far as that load allows:
         phi_max(m) = asin( D (M + m) / (S_arm + m s_e) ),   D = 0.06 m
  3. Payload-aware tilt control (new). A load held out on the arm makes the robot much harder to turn (its pitch inertia J grows
     2.5 to 3.5 times) while the rotors' moment can only grow with the weight (the rotors can hold the centre of mass at most
     0.10 m from their centre: moment <= 0.10 m x weight). The tilt controller asks for J x wn^2 per radian of tilt error, so with the
     same wn a heavy load uses up the rotors' spare moment, they saturate, and the load starts to swing. We keep the demand per
     radian the same share of the rotors' moment:
         J wn^2 / (m g) = constant   ->   wn(m) = wn_0 sqrt( (m / J) / (m_0 / J_0) ),   clipped to 5..10 rad/s
     with m and J from the controller's model, which contains the measured load (m_0, J_0: the empty robot at take-off).

Why. On the development seeds (300-319, never the test seeds) heavy loads crashed even when the controller was told the true mass,
with no wind and no arm wiggle: the arm with the load swings at about 1.6 Hz, close to the 10 rad/s tilt loop, the front rotors sit
at 9-10 N and the rear ones at 0-1 N, and the swing never dies out. Grasping at full reach starts it: for a moment the centre of
mass is 11 cm out, past what the rotors can hold. Rules 1 and 3 remove the two causes. They were fixed on seeds 300-309, checked on
seeds 310-319, then run once on the test seeds below.

Modes (every mode flies the same flights: same robot errors, sensor noise, wind; the controller uses the analytic estimate):
    fixed           the arm stays fully forward (baseline)
    fixed_gains     the same + payload-aware tilt control
    folded          the arm folded close to hanging down (reference: safe for the rotors, but almost no reach)
    folded_gains    the same + payload-aware tilt control
    reach           payload-aware reach alone (extra_reach.py; grasps at full reach, then pulls in)
    reach_gains     payload-aware reach + payload-aware tilt control
    full            all three: safe grasp posture + payload-aware reach + payload-aware tilt control (ours)

Usage (from the repo root):
    python Code/extra_payload_aware.py run --workers 20 [--dev]   # --dev: development seeds 300-319
    python Code/extra_payload_aware.py report [--dev]
Outputs: Plots/extra_payload_aware.md / .json / .png; raw logs in ../Capstone_local_files/extra_payload_aware_flights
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
from calib_compare import DURATION, PLOTS, ROOT, SEEDS  # noqa: E402
from extra_reach import LOADS, M_DESIGN, T_GRAB, TRAJS, ReachEnv, phi_max  # noqa: E402

FLIGHTS = Path(os.environ.get("CAPSTONE_PAYLOAD_AWARE_FLIGHTS", ROOT.parent / "Capstone_local_files" / "extra_payload_aware_flights"))
DEV_SEEDS = tuple(range(300, 320))
WN_MIN, WN_MAX = 5.0, 10.0
MODES = ("fixed", "fixed_gains", "folded", "folded_gains", "reach", "reach_gains", "full")
BASE = {"fixed": "fixed", "fixed_gains": "fixed", "folded": "folded", "folded_gains": "folded",
        "reach": "adaptive", "reach_gains": "adaptive", "full": "adaptive"}
NAMES = {"fixed": "Arm fixed fully forward", "fixed_gains": "Fixed + payload-aware tilt", "folded": "Arm folded",
         "folded_gains": "Folded + payload-aware tilt", "reach": "Payload-aware reach (last week)",
         "reach_gains": "Reach + payload-aware tilt", "full": "Payload-aware flight (ours: all three)"}
COLORS = {"fixed": "#B2B7BB", "fixed_gains": "#8A9096", "folded": "#9EC3D6", "folded_gains": "#2C6A8C",
          "reach": "#E3A6AE", "reach_gains": "#C9606D", "full": "#AB192D"}


class PayloadAwareEnv(ReachEnv):
    def reset(self, traj, mode, load, seed, flight_seed):
        super().reset(traj, BASE[mode], load, seed, flight_seed)
        self.variant = mode
        self.gains = mode.endswith("gains") or mode == "full"
        self.safe_grasp = mode == "full"
        self.ratio0 = None
        self.wn_log = []
        if self.safe_grasp:
            self.arm_motion.set_goal(phi_max(M_DESIGN))

    def controller(self, st, t):
        J = getattr(self.ctrl, "J", None)
        if self.gains and J is not None and np.ndim(J) == 2:
            ratio = self.m_total / J[1, 1]                      # mass / pitch inertia of the controller's model (with the measured load)
            if self.ratio0 is None:
                self.ratio0 = ratio                             # the empty robot at take-off
            self.WN_ATT = float(np.clip(WN_MAX * np.sqrt(ratio / self.ratio0), WN_MIN, WN_MAX))
        return super().controller(st, t)

    def physics_step(self, f_hat=0.0, tau_hat=0.0):
        super().physics_step(f_hat, tau_hat)
        if self.stats["crashed"]:
            return
        if self.safe_grasp and self.data.time < T_GRAB:
            self.arm_motion.set_goal(phi_max(M_DESIGN))         # before the grasp: a posture safe for any load up to 0.5 kg
        if self.stats["n"] % 50 == 0:
            self.wn_log.append([self.data.time, self.WN_ATT])


def stem(mode, traj, load, seed):
    return f"{mode}_{traj}_{load:g}kg_seed{seed}"


def fly(job):
    mode, traj, load, seed = job
    flight_seed = 10_000 * seed + 500 + 10 * TRAJS.index(traj) + LOADS.index(load)      # the same flights as extra_reach.py
    env = PayloadAwareEnv()
    env.reset(traj, mode, load, seed, flight_seed)
    L, E = env.run()
    np.savez_compressed(FLIGHTS / f"{stem(*job)}.npz", log=L, est=E, reach=np.asarray(env.reach_log), crashed=env.stats["crashed"],
                        sat=env.sat / max(env.stats["n"], 1), wn=np.asarray(env.wn_log))
    return stem(*job), bool(env.stats["crashed"])


def jobs(dev):
    return [(m, tr, l, s) for m in MODES for tr in TRAJS for l in LOADS for s in (DEV_SEEDS if dev else SEEDS)]


def run(workers, dev):
    FLIGHTS.mkdir(parents=True, exist_ok=True)
    todo = [j for j in jobs(dev) if not (FLIGHTS / f"{stem(*j)}.npz").exists()]
    print(f"{len(todo)} flights", flush=True)
    with Pool(min(workers, max(len(todo), 1))) as pool:
        for i, (name, crashed) in enumerate(pool.imap_unordered(fly, todo), 1):
            if i % 50 == 0:
                print(f"{i}/{len(todo)}", flush=True)


def report(dev):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rows = []
    for j in jobs(dev):
        z = np.load(FLIGHTS / f"{stem(*j)}.npz")
        L, E, Rr = z["log"], z["est"], z["reach"]
        r = dict(mode=j[0], traj=j[1], load=j[2], seed=j[3], crashed=bool(z["crashed"]), sat_pct=100 * float(z["sat"]), t_end=float(L[-1, 0]))
        if not r["crashed"]:
            e = np.linalg.norm(L[:, 1:4] - L[:, 4:7], axis=1) * 100
            r["tracking_cm"] = float(np.sqrt(np.mean(e[L[:, 0] >= 2.0] ** 2)))
            r["reach_cm"] = 100 * float(np.mean(Rr[Rr[:, 0] >= DURATION - 3.0, 1]))
            held = E[:, 0] >= T_GRAB + 2.0
            r["est_acc"] = 100 * (1 - float(np.mean(np.abs(E[held, 2] - E[held, 1]))) / j[2])
            after = L[:, 0] >= T_GRAB + 1.0
            r["tilt_rms_deg"] = float(np.sqrt(np.mean(L[after, -1] ** 2)))
        rows.append(r)
    tag = "_dev" if dev else ""
    PLOTS.mkdir(parents=True, exist_ok=True)
    (PLOTS / f"extra_payload_aware{tag}.json").write_text(json.dumps(rows, indent=1))
    mean = lambda v: float(np.mean(v)) if len(v) else float("nan")
    seeds = DEV_SEEDS if dev else SEEDS
    n = len(TRAJS) * len(seeds)
    S = {}
    for m in MODES:
        for l in LOADS:
            sel = [r for r in rows if r["mode"] == m and r["load"] == l]
            fin = [r for r in sel if not r["crashed"]]
            S[(m, l)] = dict(fin=len(fin), n=len(sel), reach=mean([r["reach_cm"] for r in fin]), track=mean([r["tracking_cm"] for r in fin]),
                             acc=mean([r["est_acc"] for r in fin]), tilt=mean([r["tilt_rms_deg"] for r in fin]))
    out = [f"# EXTRA: payload-aware flight (beyond this week's result){' - DEVELOPMENT SEEDS' if dev else ''}", "",
           f"Seeds {seeds[0]}-{seeds[-1]}, {len(TRAJS)} paths ({', '.join(TRAJS)}), wind 1 m/s, load grabbed at {T_GRAB:g} s and carried "
           f"to {DURATION:g} s. {n} flights per mode and load. Finished = no crash.", "",
           "## Flights finished (of %d per load)" % n, "",
           "| Mode | " + " | ".join(f"{l:g} kg" for l in LOADS) + " |", "|---|" + "---|" * len(LOADS)]
    for m in MODES:
        out.append(f"| {NAMES[m]} | " + " | ".join(f"{S[(m, l)]['fin']}" for l in LOADS) + " |")
    for key, title, fmt in (("reach", "How far in front of the drone the load is held at the end (cm, finished flights)", "{:.0f}"),
                            ("acc", "Load estimate accuracy while held (%, finished flights)", "{:.1f}"),
                            ("tilt", "Tilt RMS after the grasp (deg, finished flights)", "{:.1f}"),
                            ("track", "Tracking RMS (cm, finished flights)", "{:.0f}")):
        out += ["", f"## {title}", "", "| Mode | " + " | ".join(f"{l:g} kg" for l in LOADS) + " |", "|---|" + "---|" * len(LOADS)]
        for m in MODES:
            out.append(f"| {NAMES[m]} | " + " | ".join(fmt.format(S[(m, l)][key]) if S[(m, l)]["fin"] else "-" for l in LOADS) + " |")
    (PLOTS / f"extra_payload_aware{tag}.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))

    show = ("fixed", "folded_gains", "reach", "full")
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.6))
    x = np.arange(len(LOADS)); w = 0.8 / len(show)
    for i, m in enumerate(show):
        off = (i - (len(show) - 1) / 2) * w
        b = axes[0].bar(x + off, [S[(m, l)]["fin"] for l in LOADS], w, color=COLORS[m], label=NAMES[m]); axes[0].bar_label(b, fontsize=7)
        b = axes[1].bar(x + off, [S[(m, l)]["reach"] if S[(m, l)]["fin"] else 0 for l in LOADS], w, color=COLORS[m]); axes[1].bar_label(b, fmt="%.0f", fontsize=7)
        b = axes[2].bar(x + off, [S[(m, l)]["acc"] if S[(m, l)]["fin"] else 0 for l in LOADS], w, color=COLORS[m]); axes[2].bar_label(b, fmt="%.0f", fontsize=7)
    axes[0].set_title(f"Flights finished (of {n} per load)"); axes[1].set_title("Load held in front of the drone (cm)")
    axes[2].set_title("Load estimate accuracy (%)"); axes[2].set_ylim(50, 102)
    for ax in axes:
        ax.set_xticks(x, [f"{l:g} kg" for l in LOADS]); ax.grid(axis="y", alpha=0.3)
    h, lab = axes[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", ncol=4, fontsize=9, frameon=False)
    fig.suptitle("EXTRA: payload-aware flight: weigh the load with the joints, grasp safe, reach as far as it allows, retune the tilt control")
    fig.tight_layout(rect=(0, 0.08, 1, 1)); fig.savefig(PLOTS / f"extra_payload_aware{tag}.png", dpi=130); plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["run", "report"])
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--dev", action="store_true")
    a = p.parse_args()
    run(a.workers, a.dev) if a.mode == "run" else report(a.dev)
