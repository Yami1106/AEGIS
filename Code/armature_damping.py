"""
Realistic servo armature, and payload-aware arm damping, on top of wind-aware flight.

Why. On branch arm-as-tail, wind-aware flight finished 70 % of heavy-load (0.3-0.5 kg) flights in gusts of 6-8 m/s; even told the true
wind and mass it reached only ~72 % on development seeds. What was left: the parcel swinging 30-70 deg on the soft arm. Damping the arm
was impossible there, because every stiffer or more damped servo made the light joints vibrate: the model gave the joints no
armature (the motor-and-gearbox inertia a geared servo adds at its joint). Real geared servos have a lot of it.

1. Armature (this branch's model). Every arm joint gets armature = 0.005 kg m^2: a typical 3-4 N m servo (gear ratio ~350, rotor
   inertia ~4e-8 kg m^2) reflects J_rotor N^2 ~ 0.005 kg m^2 to its joint. Fixed before any flight, from the servo class, not tuned. The
   controller's model contains it (a motor spec is known); the analytic weighing does not need it (it stays ~98 %).
2. Payload-aware arm damping (new). The arm stays as soft as before (same stiffness), but each servo gets the damping that gives a
   chosen damping ratio zeta for the joint's actual inertia, which includes the armature and the load measured by the joints:
       D_j = max(D_j0, 2 zeta sqrt(K_j I_j(m_hat)))       I_j: joint inertia from the controller's model (with the measured load)
   so a heavy parcel cannot swing freely in a gust. zeta is chosen on development seeds.

Modes (the same flights in every mode; this branch's simulator, with armature, for all of them):
    payload      payload-aware flight, no wind handling
    l1           + L1 adaptive control (Wu et al. 2023), settings tuned for this task here
    indi         + INDI outer loop (Smeur et al. 2018; Tal & Karaman 2021), filter tuned for this task here
    pidi         + an integral on the position error: a well-tuned high-integral PID (a common strong baseline for wind and
                   payload disturbances); gain tuned for this task here; correction clipped to 5 m/s^2 (anti-windup)
    wind         wind-aware flight (arm-as-tail branch): gust-aware tilt + wind feed-forward from the momentum wind observer
    damp_only    payload-aware flight + payload-aware arm damping, no wind handling (ablation)
    damp_m0      ours, but the damping sized for the empty gripper (no weighing for the damping; ablation)
    damp_m05     ours, but the damping always sized for the heaviest parcel, 0.5 kg ("just over-damp"; ablation)
                 For a fixed load m: I_j(m) = I_j(m_hat) + (m - m_hat) |a_j x (p_hand - o_j)|^2, exact for the point mass the load adds
    damp         wind-aware flight + payload-aware arm damping (ours)
    oracle       ours, told the true wind and the true mass (upper bound)

Usage (from the repo root):
    python Code/armature_damping.py tune --workers 22          # development seeds 300-309, wind x2: zeta, L1 (a, w_c), INDI cutoff, PID ki
    python Code/armature_damping.py run --workers 22 --dev     # development seeds 300-319, the chosen settings
    python Code/armature_damping.py run --workers 22           # test seeds 200-204, once
    python Code/armature_damping.py report [--dev]
Outputs: Plots/armature_tuning.md, Plots/armature_settings.json, Plots/armature_damping[_dev].md / .json / .png;
raw logs in ../Capstone_local_files/armature_damping_flights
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
import extra_wind_aware as WA  # noqa: E402
from calib_compare import DURATION, PLOTS, ROOT, SEEDS  # noqa: E402
from extra_reach import LOADS, T_GRAB, TRAJS  # noqa: E402

FLIGHTS = Path(os.environ.get("CAPSTONE_ARMATURE_FLIGHTS", ROOT.parent / "Capstone_local_files" / "armature_damping_flights"))
SETTINGS = PLOTS / "armature_settings.json"
TUNE_SEEDS, DEV_SEEDS = tuple(range(300, 310)), tuple(range(300, 320))
HEAVY = (0.3, 0.4, 0.5)
WINDS = (1.0, 2.0)
ZETAS = (0.5, 0.7, 1.0, 1.5, 2.0)
L1_GRID = [(a, wc) for a in (5.0, 10.0, 20.0) for wc in (6.0, 12.0, 25.0)]
INDI_GRID = (3.0, 6.0, 12.0, 25.0)
KI_GRID = (0.5, 1.0, 2.0, 4.0, 8.0)
PIDI_A_MAX = 5.0
MODES = ("payload", "l1", "indi", "pidi", "wind", "damp_only", "damp_m0", "damp_m05", "damp", "oracle")
NAMES = {"payload": "Payload-aware flight (no wind handling)", "l1": "+ L1 adaptive (published, tuned)", "indi": "+ INDI (published, tuned)",
         "pidi": "+ high-integral PID (tuned)", "wind": "Wind-aware flight", "damp_only": "+ payload-aware arm damping only",
         "damp_m0": "Ours, damping sized for the empty gripper", "damp_m05": "Ours, damping always sized for 0.5 kg",
         "damp": "Wind-aware + arm damping (ours)", "oracle": "Ours told the true wind and mass (upper bound)"}
COLORS = {"payload": "#B2B7BB", "l1": "#B7A079", "indi": "#7A6A4F", "pidi": "#4F4A3F", "wind": "#9EC3D6", "damp_only": "#D9A0A8",
          "damp_m0": "#E8B4BC", "damp_m05": "#C76473", "damp": "#AB192D", "oracle": "#222222"}
A_SLIP = WA.A_SLIP


class ArmDampEnv(WA.WindAwareEnv):
    zeta = None
    m_fix = None        # ablation: size the damping for this fixed load instead of the measured one

    def use_integral(self, ki):
        """The high-integral PID baseline: the commanded acceleration gets -ki * integral of the position error."""
        self.Ie = np.zeros(3)
        c, env = self.ctrl, self
        orig = c.compute

        def compute(x, v, R, Om, xd, vd, ad, b1d, *a, **kw):
            env.Ie += (x - xd) * env.dt
            corr = ki * env.Ie
            n = np.linalg.norm(corr)
            if n > PIDI_A_MAX:                       # anti-windup: stop integrating past the limit
                env.Ie *= PIDI_A_MAX / n
                corr *= PIDI_A_MAX / n
            return orig(x, v, R, Om, xd, vd, ad - corr, b1d, *a, **kw)
        c.compute = compute

    def controller(self, st, t):
        if self.zeta is not None and getattr(self, "M_full", None) is not None:
            I = np.array([self.M_full[i, i] for i in self.dofs])      # joint inertia: link + armature + measured load
            if self.m_fix is not None:                                 # the same at a fixed load: move the point mass the load adds
                nd, p = self.nd, self.nd.xipos[self.hand]
                for k, d in enumerate(self.dofs):
                    j = int(self.model.dof_jntid[d])
                    r = np.cross(nd.xaxis[j], p - nd.xanchor[j])
                    I[k] = max(I[k] + (self.m_fix - self.m_hat) * float(r @ r), 1e-6)
            KD = type(self).ARM_KD.copy()
            KD[1:] = np.maximum(KD[1:], 2 * self.zeta * np.sqrt(self.ARM_KP[1:] * I[1:]))   # shoulder, elbow, wrist; yaw unchanged
            self.ARM_KD = KD
        return super().controller(st, t)


def configure(variant, settings):
    """variant -> (WindAwareEnv mode, zeta); sets the published methods' settings for this process."""
    p = dict(kv.split("=") for kv in variant.split(",")[1:])
    base = variant.split(",")[0]
    WA.L1_A, WA.L1_WC = float(p.get("a", settings.get("l1_a", 10.0))), float(p.get("wc", settings.get("l1_wc", 12.0)))
    WA.INDI_FC = float(p.get("fc", settings.get("indi_fc", 3.0)))
    zeta = float(p.get("zeta", settings.get("zeta", 1.0)))
    return {"damp_only": ("payload", zeta), "damp": ("wind", zeta), "damp_m0": ("wind", zeta), "damp_m05": ("wind", zeta),
            "oracle": ("oracle", zeta), "pidi": ("payload", None)}.get(base, (base, None))


def make_env(variant, traj, load, seed, wind, settings):
    """The environment for one flight of one variant, ready to run (also used by the video)."""
    mode, zeta = configure(variant, settings)
    base, p = variant.split(",")[0], dict(kv.split("=") for kv in variant.split(",")[1:])
    env = ArmDampEnv()
    env.start(traj, mode, load, seed, 10_000 * seed + 500 + 10 * TRAJS.index(traj) + LOADS.index(load), wind)
    env.zeta = zeta
    env.m_fix = {"damp_m0": 0.0, "damp_m05": 0.5}.get(base)
    if base == "pidi":
        env.use_integral(float(p.get("ki", settings.get("pidi_ki", 1.0))))
    return env


def stem(variant, traj, load, seed, wind):
    return f"{variant.replace(',', '_').replace('=', '')}_w{wind:g}_{traj}_{load:g}kg_seed{seed}"


def fly(job):
    variant, traj, load, seed, wind, settings = job
    env = make_env(variant, traj, load, seed, wind, settings)
    L, E = env.run()
    np.savez_compressed(FLIGHTS / f"{stem(variant, traj, load, seed, wind)}.npz", log=L, est=E, reach=np.asarray(env.reach_log),
                        crashed=env.stats["crashed"], grip=np.asarray(env.grip), wlog=np.asarray(env.wlog))
    return stem(variant, traj, load, seed, wind), bool(env.stats["crashed"])


def pool_run(jobs, workers):
    FLIGHTS.mkdir(parents=True, exist_ok=True)
    todo = [j for j in jobs if not (FLIGHTS / f"{stem(*j[:5])}.npz").exists()]
    print(f"{len(todo)} flights", flush=True)
    with Pool(min(workers, max(len(todo), 1))) as pool:
        for i, _ in enumerate(pool.imap_unordered(fly, todo), 1):
            if i % 100 == 0:
                print(f"{i}/{len(todo)}", flush=True)


def finished(variant, seeds, winds, loads):
    out = []
    for w in winds:
        for tr in TRAJS:
            for l in loads:
                for s in seeds:
                    out.append(not bool(np.load(FLIGHTS / f"{stem(variant, tr, l, s, w)}.npz")["crashed"]))
    return int(sum(out)), len(out)


def tune(workers):
    """Every method tuned the same way: development seeds 300-309, wind x2, heavy loads; the setting that finishes most flights wins."""
    groups = {"zeta": [f"damp,zeta={z:g}" for z in ZETAS], "l1": [f"l1,a={a:g},wc={wc:g}" for a, wc in L1_GRID],
              "indi": [f"indi,fc={fc:g}" for fc in INDI_GRID], "pidi": [f"pidi,ki={k:g}" for k in KI_GRID]}
    jobs = [(v, tr, l, s, 2.0, {}) for g in groups.values() for v in g for tr in TRAJS for l in HEAVY for s in TUNE_SEEDS]
    pool_run(jobs, workers)
    lines = ["# Tuning on development seeds 300-309 (wind x2, 0.3-0.5 kg, 60 flights per setting)", "",
             "Every method is tuned the same way: the setting that finishes the most flights is kept (ties: the first listed).", ""]
    chosen = {}
    for g, vs in groups.items():
        lines += [f"## {g}", "", "| Setting | Finished |", "|---|---|"]
        best = None
        for v in vs:
            k, n = finished(v, TUNE_SEEDS, (2.0,), HEAVY)
            lines.append(f"| {v} | {k} of {n} ({100 * k / n:.0f} %) |")
            if best is None or k > best[1]:
                best = (v, k)
        p = dict(kv.split("=") for kv in best[0].split(",")[1:])
        if g == "zeta":
            chosen["zeta"] = float(p["zeta"])
        elif g == "l1":
            chosen["l1_a"], chosen["l1_wc"] = float(p["a"]), float(p["wc"])
        elif g == "indi":
            chosen["indi_fc"] = float(p["fc"])
        else:
            chosen["pidi_ki"] = float(p["ki"])
        lines += ["", f"Chosen: **{best[0]}** ({best[1]} of 60).", ""]
    PLOTS.mkdir(parents=True, exist_ok=True)
    SETTINGS.write_text(json.dumps(chosen, indent=1))
    (PLOTS / "armature_tuning.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def jobs_for(dev, settings):
    return [(m, tr, l, s, w, settings) for m in MODES for w in WINDS for tr in TRAJS for l in LOADS for s in (DEV_SEEDS if dev else SEEDS)]


def run(workers, dev):
    settings = json.loads(SETTINGS.read_text())
    pool_run(jobs_for(dev, settings), workers)


def report(dev):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    settings = json.loads(SETTINGS.read_text())
    rows = []
    for m, tr, l, s, w, _ in jobs_for(dev, settings):
        z = np.load(FLIGHTS / f"{stem(m, tr, l, s, w)}.npz")
        L, E, Rr = z["log"], z["est"], z["reach"]
        r = dict(mode=m, traj=tr, load=l, seed=s, wind=w, crashed=bool(z["crashed"]))
        if not r["crashed"]:
            e = np.linalg.norm(L[:, 1:4] - L[:, 4:7], axis=1) * 100
            r["tracking_cm"] = float(np.sqrt(np.mean(e[L[:, 0] >= 2.0] ** 2)))
            r["reach_cm"] = 100 * float(np.mean(Rr[Rr[:, 0] >= DURATION - 3.0, 1]))
            held = E[:, 0] >= T_GRAB + 2.0
            r["est_acc"] = 100 * (1 - float(np.mean(np.abs(E[held, 2] - E[held, 1]))) / l)
            after = L[:, 0] >= T_GRAB + 1.0
            r["tilt_rms_deg"] = float(np.sqrt(np.mean(L[after, -1] ** 2)))
            g = z["grip"]
            r["slip_pct"] = 100 * float(np.mean(g > A_SLIP)) if len(g) else 0.0
        rows.append(r)
    tag = "_dev" if dev else ""
    (PLOTS / f"armature_damping{tag}.json").write_text(json.dumps(rows, indent=1))
    mean = lambda v: float(np.mean(v)) if len(v) else float("nan")
    seeds = DEV_SEEDS if dev else SEEDS
    out = [f"# Armature and payload-aware arm damping{' - DEVELOPMENT SEEDS' if dev else ''}", "",
           f"Seeds {seeds[0]}-{seeds[-1]}, slow line and zigzag, load picked up at {T_GRAB:g} s; wind x1 and x2 (gusts up to 6-8 m/s). Arm joints with "
           f"armature 0.005 kg m^2 in every mode. Settings chosen on development seeds 300-309: {json.dumps(settings)}. Heavy = 0.3-0.5 kg.", ""]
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
    (PLOTS / f"armature_damping{tag}.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))
    fig, axes = plt.subplots(1, 3, figsize=(17, 4.8))
    x = np.arange(len(WINDS)); wd = 0.84 / len(MODES)
    for i, m in enumerate(MODES):
        off = (i - (len(MODES) - 1) / 2) * wd
        for ax, f in ((axes[0], lambda s: 100 * s["hfin"] / s["hn"]), (axes[1], lambda s: s["track"]), (axes[2], lambda s: s["slip"])):
            b = ax.bar(x + off, [f(S[(m, w)]) for w in WINDS], wd, color=COLORS[m], label=NAMES[m])
            ax.bar_label(b, fmt="%.0f", fontsize=7)
    axes[0].set_title("Heavy loads (0.3-0.5 kg): flights finished (%)"); axes[1].set_title("Distance from the path (cm RMS)")
    axes[2].set_title("Time the parcel would slip (%)")
    for ax in axes:
        ax.set_xticks(x, [f"wind x{w:g}" for w in WINDS]); ax.grid(axis="y", alpha=0.3)
    h, lab = axes[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", ncol=5, fontsize=8, frameon=False)
    fig.suptitle("Realistic servo armature + payload-aware arm damping, on top of wind-aware flight")
    fig.tight_layout(rect=(0, 0.12, 1, 1)); fig.savefig(PLOTS / f"armature_damping{tag}.png", dpi=130); plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["tune", "run", "report"])
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--dev", action="store_true")
    a = p.parse_args()
    {"tune": lambda: tune(a.workers), "run": lambda: run(a.workers, a.dev), "report": lambda: report(a.dev)}[a.mode]()
