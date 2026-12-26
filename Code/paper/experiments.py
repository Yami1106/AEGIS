"""
Every experiment of the paper validation study, by name (see PREREGISTRATION.md). Flights go through harness.run_jobs and land in
../Capstone_local_files/paper/<experiment>/; score.py turns them into tables and figures.

    python Code/paper/experiments.py main_v0          # all five damped methods, settings before tuning, dev + old test seeds (re-check of earlier results)
    python Code/paper/experiments.py <name> [--workers 22]
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as H  # noqa: E402

FIVE = ("ours", "nf", "l1", "indi", "pidi")


def rng(a):
    return list(range(a[0], a[1] + 1))


def grid(exp, methods, seeds, winds, loads, cfg, pert=None, tag="", overrides=None):
    jobs = []
    for m in methods:
        p = H.method_params(m, cfg, (overrides or {}).get(m))
        for w in winds:
            for tr in cfg["trajs"]:
                for l in loads:
                    for s in seeds:
                        jobs.append((exp, m, tr, l, s, w, p, pert or {}, tag))
    return jobs


def main_v0(cfg):
    return grid("main_v0", FIVE, rng(cfg["seeds"]["dev"]) + rng(cfg["seeds"]["test_old"]), cfg["winds"], cfg["loads"], cfg)


SIX = FIVE + ("nmpc",)
PERTURBATIONS = {
    "gust_tau_0.5": {"wind_tau": 0.5}, "gust_tau_5": {"wind_tau": 5.0},
    "steady_3": {"steady": [3.0, 0.0, 0.0]}, "steady_5": {"steady": [5.0, 0.0, 0.0]},
    "drag_x0.5": {"drag": 0.5}, "drag_x1.5": {"drag": 1.5}, "noise_x2": {"noise": 2.0},
    "latency_10ms": {"latency_ms": 10}, "latency_20ms": {"latency_ms": 20},
    "armature_0.0025": {"armature": 0.0025}, "armature_0.01": {"armature": 0.01},
    "mass_+15%": {"mass": 1.15}, "fmax_8N": {"fmax": 8.0}, "fmax_12N": {"fmax": 12.0},
}


def main(cfg):
    """The frozen settings on dev + old test seeds, all loads, both winds (the reference set for every figure)."""
    return grid("main", SIX + ("l1_gust", "indi_gust"), rng(cfg["seeds"]["dev"]) + rng(cfg["seeds"]["test_old"]), cfg["winds"], cfg["loads"], cfg)


def test_new(cfg):
    """H1/H2: the new test seeds 500-519, run once after the settings are frozen (heavy and light parcels, both winds)."""
    return grid("test_new", SIX, rng(cfg["seeds"]["test_new"]), cfg["winds"], cfg["loads"], cfg)


def robustness(cfg):
    """H3: every perturbation, development seeds 300-319, heavy parcels, wind x2."""
    jobs = []
    for name, pert in PERTURBATIONS.items():
        jobs += grid(f"robust/{name}", SIX, rng(cfg["seeds"]["dev"]), [2.0], cfg["heavy"], cfg, pert=pert)
    return jobs


def ablation(cfg):
    """Factorial ablation of ours: development seeds 300-319, heavy parcels, wind x2 (24 variants)."""
    ms = [m for m in __import__("harness").METHODS if m.startswith("abl_")]
    return grid("ablation", ms, rng(cfg["seeds"]["dev"]), [2.0], cfg["heavy"], cfg)


def armature_check(cfg):
    """Exploratory (added after the pre-registration): checks stability.py's prediction in the full simulator. Ours with servo armature
    0 / 0.0025 / 0.005 kg m^2 x damping ratio 0.25 / 0.5 / 1, tuning seeds 300-309, heavy parcels, wind x1."""
    jobs = []
    for arm in (0.0, 0.0025, 0.005):
        for z in (0.25, 0.5, 1.0):
            jobs += grid("armature_check", ("ours",), rng(cfg["seeds"]["tune"]), [1.0], cfg["heavy"], cfg, pert={"armature": arm},
                         tag=f"_arm{arm:g}_z{z:g}", overrides={"ours": {"zeta": z}})
    return jobs


def nmpc_track(cfg):
    """Exploratory (added after seeing H1): NMPC + DOB with its best-tracking tuning setting (lowest median tracking error among the
    settings within 5 flights of its best finisher on the tuning seeds: #20), on the new test seeds, heavy, both winds."""
    import json
    p = json.loads((H.OUT / "nmpc_track_setting.json").read_text())
    return grid("test_new", ("nmpc",), rng(cfg["seeds"]["test_new"]), cfg["winds"], cfg["heavy"], cfg, tag="_track", overrides={"nmpc": p})


def steady_light(cfg):
    """Exploratory (added after seeing the steady-wind result): with heavy parcels in steady 3 m/s wind the rotors sit at 90-98 % of
    their limit after the pick-up, so every method sinks to the floor and the test measures thrust margin, not adaptation. Same test
    (steady 3 / 5 m/s along +x, light turbulence x0.3, development seeds) with the light parcels 0.1 / 0.2 kg."""
    jobs = []
    for speed in (3.0, 5.0):
        for m in ("ours", "nf", "nf_steady", "l1", "indi", "pidi", "nmpc"):
            p = H.method_params("nf" if m == "nf_steady" else m, cfg)
            for tr in cfg["trajs"]:
                for l in (0.1, 0.2):
                    for s in rng(cfg["seeds"]["dev"]):
                        jobs.append((f"steady_light/{speed:g}ms", m, tr, l, s, 0.3, p, {"steady": [speed, 0.0, 0.0]}, ""))
    return jobs


def latency_diag(cfg):
    """Exploratory (added after seeing H3): which part of ours fails with 10 ms rotor-command latency. Ours with one part removed at a
    time (gust stiffening, wind feed-forward, arm damping), development seeds, heavy, wind x2."""
    ms = ("abl_ff1_g0_weighed_m1", "abl_ff0_g1_weighed_m1", "abl_ff1_g1_none_m1")
    return grid("latency_diag", ms, rng(cfg["seeds"]["dev"]), [2.0], cfg["heavy"], cfg, pert={"latency_ms": 10})


def delay_comp_tune(cfg):
    """Exploratory improvement (after the validation study): ours with a delay predictor (harness._latency, predict_ms), tuning seeds
    300-309 only, heavy, wind x2, rotor-command delay 10 / 20 ms, predictor horizon = the delay."""
    jobs = []
    for lat in (10, 20):
        jobs += grid("delay_comp_tune", ("ours",), rng(cfg["seeds"]["tune"]), [2.0], cfg["heavy"], cfg,
                     pert={"latency_ms": lat, "predict_ms": lat}, tag=f"_lat{lat}_pred{lat}")
    # the estimate's own 10 ms delay compensated too (sense_ms), and a wrong assumed delay
    for lat, pred, sense in ((0, 0, 10), (10, 10, 10), (20, 20, 10), (20, 10, 0), (10, 20, 0), (0, 10, 0), (0, 20, 0), (10, 4, 0), (20, 40, 0)):
        jobs += grid("delay_comp_tune", ("ours",), rng(cfg["seeds"]["tune"]), [2.0], cfg["heavy"], cfg,
                     pert={"latency_ms": lat, "predict_ms": pred, "sense_ms": sense}, tag=f"_lat{lat}_pred{pred}_sense{sense}")
    return jobs


def delay_test(cfg):
    """PREREGISTRATION.md Addendum A: fresh seeds 600-619, heavy, wind x2; every method with no delay, and with 10 / 20 ms delay plus the
    predictor for the true delay (same for all methods; frozen settings, nothing re-tuned)."""
    seeds = list(range(600, 620))
    jobs = grid("delay_test", SIX, seeds, [2.0], cfg["heavy"], cfg, tag="_lat0")
    for lat in (10, 20):
        jobs += grid("delay_test", SIX, seeds, [2.0], cfg["heavy"], cfg, pert={"latency_ms": lat, "predict_ms": lat}, tag=f"_lat{lat}_pred{lat}")
    return jobs


def delay_nopred(cfg):
    """Addendum A, 'reported, not tested': the same fresh flights with the delay but without the predictor, every method."""
    jobs = []
    for lat in (10, 20):
        jobs += grid("delay_test", SIX, list(range(600, 620)), [2.0], cfg["heavy"], cfg, pert={"latency_ms": lat}, tag=f"_lat{lat}")
    return jobs


def yaw_fix_tune(cfg):
    """Exploratory (after diagnosing the steady-wind failure): every method with heading integral action (yaw_ti 0.5 s), steady 5 m/s
    + light turbulence, light parcels, tuning seeds 300-309 (the check on 310-319 follows separately)."""
    jobs = []
    for m in ("ours", "nf", "l1", "indi", "pidi", "nmpc"):
        p = H.method_params(m, cfg)
        for tr in cfg["trajs"]:
            for l in (0.1, 0.2):
                for s in rng(cfg["seeds"]["tune"]):
                    jobs.append(("yaw_fix/5ms", m, tr, l, s, 0.3, p, {"steady": [5.0, 0.0, 0.0], "yaw_ti": 0.5}, "_yawi"))
                    jobs.append(("yaw_fix/3ms", m, tr, l, s, 0.3, p, {"steady": [3.0, 0.0, 0.0], "yaw_ti": 0.5}, "_yawi"))
    # side effects in the nominal gusts (heavy, wind x2)
    jobs += grid("yaw_fix/gusts", ("ours", "nmpc"), rng(cfg["seeds"]["tune"]), [2.0], cfg["heavy"], cfg, pert={"yaw_ti": 0.5}, tag="_yawi")
    return jobs


def gust_envelope(cfg):
    """Re-check of the Nov 21 envelope claim (ours >= 90 % with 0.3 kg up to gusts of ~7.5 m/s, scored before the floor rule): ours,
    NMPC + DOB, L1 at gust levels x2.5 (~7.5 m/s) and x3 (~9 m/s), 0.3 kg, development seeds, primary rule (with the floor)."""
    return grid("gust_envelope", ("ours", "nmpc", "l1", "indi"), rng(cfg["seeds"]["dev"]), [2.5, 3.0], [0.3], cfg)


def confirm_nmpc(cfg):
    """PREREGISTRATION.md Addendum B: confirmatory test, ours vs NMPC + DOB, new seeds 700-759, heavy, wind x2, no delay."""
    return grid("confirm", ("ours", "nmpc"), list(range(700, 760)), [2.0], cfg["heavy"], cfg)


def _wind_heading_jobs(cfg, methods):
    """Wind-aware heading + heading integral (harness wind_heading, yaw_ti 0.5) for `methods`: steady 3 / 5 m/s + light turbulence,
    all five parcels, development seeds; and the nominal strong gusts (heavy) to check for side effects."""
    jobs, pert = [], {"wind_heading": True, "yaw_ti": 0.5}
    for m in methods:
        p = H.method_params(m, cfg)
        for speed in (3.0, 5.0):
            for tr in cfg["trajs"]:
                for l in cfg["loads"]:
                    for s in rng(cfg["seeds"]["dev"]):
                        jobs.append((f"wind_heading/{speed:g}ms", m, tr, l, s, 0.3, p, dict(pert, steady=[speed, 0.0, 0.0]), "_wh"))
    jobs += grid("wind_heading/gusts", methods, rng(cfg["seeds"]["dev"]), [2.0], cfg["heavy"], cfg, pert=pert, tag="_wh")
    return jobs


def wh_ours(cfg):
    return _wind_heading_jobs(cfg, ("ours",))


def wh_all(cfg):
    return _wind_heading_jobs(cfg, ("nmpc", "nf", "l1", "indi", "pidi"))


def wh_test(cfg):
    """PREREGISTRATION.md Addendum C: fresh seeds 800-819, heavy, every method with the wind-aware heading + heading integral:
    steady 5 m/s + light turbulence, and strong gusts."""
    jobs, pert, seeds = [], {"wind_heading": True, "yaw_ti": 0.5}, list(range(800, 820))
    for m in SIX:
        p = H.method_params(m, cfg)
        for tr in cfg["trajs"]:
            for l in cfg["heavy"]:
                for s in seeds:
                    jobs.append(("wh_test/5ms", m, tr, l, s, 0.3, p, dict(pert, steady=[5.0, 0.0, 0.0]), "_wh"))
    jobs += grid("wh_test/gusts", SIX, seeds, [2.0], cfg["heavy"], cfg, pert=pert, tag="_wh")
    return jobs


def fold_tune(cfg):
    """Exploratory: gust-aware carrying posture on top of the wind-aware heading, tuning seeds 300-309, heavy, strong gusts."""
    return grid("fold_tune", ("ours", "nmpc"), rng(cfg["seeds"]["tune"]), [2.0], cfg["heavy"], cfg,
                pert={"wind_heading": True, "yaw_ti": 0.5, "gust_fold": True}, tag="_whf")


def ff_tune(cfg):
    """Exploratory (delivery fix): ours with the wind-aware heading and the feed-forward low-passed (tau 0 = off, 0.5, 1, 2 s), tuning
    seeds 300-309, heavy: strong gusts and steady 5 m/s + light turbulence."""
    jobs, p = [], H.method_params("ours", cfg)
    for tau in (0.0, 0.5, 1.0, 2.0):
        pert = {"wind_heading": True, "yaw_ti": 0.5, "ff_tau": tau}
        jobs += grid("ff_tune/gusts", ("ours",), rng(cfg["seeds"]["tune"]), [2.0], cfg["heavy"], cfg, pert=pert, tag=f"_wh_ff{tau:g}")
        for tr in cfg["trajs"]:
            for l in cfg["heavy"]:
                for sd in rng(cfg["seeds"]["tune"]):
                    jobs.append(("ff_tune/5ms", "ours", tr, l, sd, 0.3, p, dict(pert, steady=[5.0, 0.0, 0.0]), f"_wh_ff{tau:g}"))
    return jobs


def deliver_tune(cfg):
    """Exploratory (delivery fix): ours with the wind-aware heading + mass handover, without / with a horizontal acceleration cap
    (0.35 g, 0.30 g); tuning seeds 300-309, heavy: strong gusts and steady 5 m/s."""
    jobs, p = [], H.method_params("ours", cfg)
    for tag, extra in (("_whh", {}), ("_whh_c35", {"acc_cap": 0.35 * 9.81}), ("_whh_c30", {"acc_cap": 0.30 * 9.81}), ("_wh_c35", None),
                       ("_wh_c25", "c25"), ("_wh_c20", "c20")):
        if isinstance(extra, str):
            g_ = int(extra[1:]) / 100
            pert = {"wind_heading": True, "yaw_ti": 0.5, "acc_cap": g_ * 9.81}
            jobs += grid("deliver_tune/gusts", ("ours",), rng(cfg["seeds"]["tune"]), [2.0], cfg["heavy"], cfg, pert=pert, tag=tag)
            continue
        pert = {"wind_heading": True, "yaw_ti": 0.5, "handover": True, **(extra or {})}
        if extra is None:
            pert = {"wind_heading": True, "yaw_ti": 0.5, "acc_cap": 0.35 * 9.81}
        jobs += grid("deliver_tune/gusts", ("ours",), rng(cfg["seeds"]["tune"]), [2.0], cfg["heavy"], cfg, pert=pert, tag=tag)
        for tr in cfg["trajs"]:
            for l in cfg["heavy"]:
                for sd in rng(cfg["seeds"]["tune"]):
                    jobs.append(("deliver_tune/5ms", "ours", tr, l, sd, 0.3, p, dict(pert, steady=[5.0, 0.0, 0.0]), tag))
    return jobs


def guard_tune(cfg):
    """Exploratory (delivery fix): ours with the wind-aware heading and a slip guard (gripper accelerometer): normally no cap (or a
    loose one), cap a_low for `hold` s after the gripper passes g_on. Tuning seeds 300-309, heavy, strong gusts."""
    G_ = 9.81
    variants = {"_g35_20_03": dict(slip_guard=(0.35 * G_, 0.20 * G_, 0.3)),
                "_g30_20_03": dict(slip_guard=(0.30 * G_, 0.20 * G_, 0.3)),
                "_g35_20_05": dict(slip_guard=(0.35 * G_, 0.20 * G_, 0.5)),
                "_g30_15_05": dict(slip_guard=(0.30 * G_, 0.15 * G_, 0.5)),
                "_c40_g30_20_05": dict(acc_cap=0.40 * G_, slip_guard=(0.30 * G_, 0.20 * G_, 0.5))}
    jobs = []
    for tag, extra in variants.items():
        jobs += grid("guard_tune/gusts", ("ours",), rng(cfg["seeds"]["tune"]), [2.0], cfg["heavy"], cfg,
                     pert={"wind_heading": True, "yaw_ti": 0.5, **extra}, tag=tag)
    return jobs


def cap_dev(cfg):
    """Exploratory (delivery fix): development seeds 300-319, heavy, strong gusts, wind-aware heading for all. Ours with a horizontal
    acceleration cap of 0.40 / 0.35 / 0.30 / 0.25 / 0.20 g (and 0.40 g + slip guard); every baseline with the 0.25 g cap."""
    G_, jobs = 9.81, []
    base = {"wind_heading": True, "yaw_ti": 0.5}
    for c in (40, 35, 30, 25, 20):
        jobs += grid("cap_dev/gusts", ("ours",), rng(cfg["seeds"]["dev"]), [2.0], cfg["heavy"], cfg, pert=dict(base, acc_cap=c / 100 * G_), tag=f"_c{c}")
    jobs += grid("cap_dev/gusts", ("ours",), rng(cfg["seeds"]["dev"]), [2.0], cfg["heavy"], cfg,
                 pert=dict(base, acc_cap=0.40 * G_, slip_guard=(0.30 * G_, 0.20 * G_, 0.5)), tag="_c40g")
    jobs += grid("cap_dev/gusts", ("nmpc", "nf", "l1", "indi", "pidi"), rng(cfg["seeds"]["dev"]), [2.0], cfg["heavy"], cfg,
                 pert=dict(base, acc_cap=0.25 * G_), tag="_c25")
    return jobs


def cap_test(cfg):
    """PREREGISTRATION.md Addendum D: seeds 900-919, heavy, strong gusts, everyone with the wind-aware heading; ours at 0.25 g and
    0.40 g, the baselines at 0.25 g."""
    G_, seeds, base = 9.81, list(range(900, 920)), {"wind_heading": True, "yaw_ti": 0.5}
    jobs = grid("cap_test", ("ours",), seeds, [2.0], cfg["heavy"], cfg, pert=dict(base, acc_cap=0.40 * G_), tag="_c40")
    jobs += grid("cap_test", SIX, seeds, [2.0], cfg["heavy"], cfg, pert=dict(base, acc_cap=0.25 * G_), tag="_c25")
    return jobs


def rl_dev(cfg):
    """Exploratory (learned arm absorber, rl_absorber.py): development seeds 300-319, heavy, strong gusts, ours + the trained policy
    (checkpoint from env RL_POLICY) at caps RL_CAPS (default 0.25 g and 0.40 g); compared with cap_dev's ours on the same flights."""
    import os
    G_, pol = 9.81, os.environ["RL_POLICY"]                # e.g. policy_799920.npz (arm only) or armcap/policy_999900.npz (arm + cap)
    k = ("ac" if pol.startswith("armcap/") else "") + Path(pol).stem.replace("policy_", "")
    base = {"wind_heading": True, "yaw_ti": 0.5, "rl_arm": pol}
    jobs = []
    for c in [int(x) for x in os.environ.get("RL_CAPS", "25,40").split(",")]:   # armcap: the cap until the grasp (then learned)
        jobs += grid("cap_dev/gusts", ("ours",), rng(cfg["seeds"]["dev"]), [2.0], cfg["heavy"], cfg, pert=dict(base, acc_cap=c / 100 * G_),
                     tag=f"_c{c}_rl{k}")
    return jobs


def rl_test(cfg):
    """PREREGISTRATION.md Addendum E: seeds 1000-1019, heavy, strong gusts, everyone with the wind-aware heading and heading integral.
    Ours + learned arm absorber (frozen policy RL_POLICY, cap RL_CAP g); ours without it at the same cap; ours at 0.25 g; the five
    baselines at 0.25 g."""
    import os
    G_, seeds, base = 9.81, list(range(1000, 1020)), {"wind_heading": True, "yaw_ti": 0.5}
    pol, cap = os.environ["RL_POLICY"], float(os.environ["RL_CAP"])
    c = int(round(100 * cap))
    jobs = grid("rl_test", ("ours",), seeds, [2.0], cfg["heavy"], cfg, pert=dict(base, acc_cap=cap * G_, rl_arm=pol), tag=f"_c{c}_rl")
    fc = os.environ.get("RL_FIXED_CAP")                    # control: ours at a fixed cap = the policy's mean learned cap (development seeds)
    if fc:
        jobs += grid("rl_test", ("ours",), seeds, [2.0], cfg["heavy"], cfg, pert=dict(base, acc_cap=float(fc) * G_), tag=f"_c{int(round(100 * float(fc)))}")
    if c != 25:                                            # at 0.25 g, ours without the absorber is already in the SIX grid below
        jobs += grid("rl_test", ("ours",), seeds, [2.0], cfg["heavy"], cfg, pert=dict(base, acc_cap=cap * G_), tag=f"_c{c}")
    jobs += grid("rl_test", SIX, seeds, [2.0], cfg["heavy"], cfg, pert=dict(base, acc_cap=0.25 * G_), tag="_c25")
    return jobs


SUP_WN = (6.0, 7.0, 8.0, 8.8835, 10.0)
SUP_CAP = (20, 25, 30, 35, 40)
SUP_TAU = (0, 50, 100, 150)


def sup_tag(wn, c, tau):
    return f"_k{int(round(10 * wn))}_c{c}_t{tau}"


def sup_sweep(cfg):
    """Exploratory (before a learned flight supervisor; development seeds 300-319 only): ours with the tilt stiffness in gusts
    (att_wn), the horizontal acceleration cap and the command smoothing (cmd_tau) on a grid. Heavy loads; strong gusts on the full
    5 x 5 x 4 grid, moderate gusts on a 4 x 4 x 3 sub-grid. Answers whether the best setting depends on the flight condition."""
    G_, jobs, base, seeds = 9.81, [], {"wind_heading": True, "yaw_ti": 0.5}, rng(cfg["seeds"]["dev"])
    for w, wns, caps, taus in ((2.0, SUP_WN, SUP_CAP, SUP_TAU), (1.0, (6.0, 7.0, 8.8835, 10.0), (20, 25, 30, 40), (0, 50, 150))):
        for wn in wns:
            for c in caps:
                for tau in taus:
                    jobs += grid("sup_sweep", ("ours",), seeds, [w], cfg["heavy"], cfg,
                                 pert=dict(base, acc_cap=c / 100 * G_, att_wn=wn, cmd_tau=tau / 1000), tag=sup_tag(wn, c, tau))
    return jobs


PICKUP = {"r20": dict(ramp=0.2), "p25": dict(prior=0.25), "p30": dict(prior=0.30), "p40": dict(prior=0.40), "p50": dict(prior=0.50),
          "p25r10": dict(prior=0.25, ramp=0.1), "p40r10": dict(prior=0.40, ramp=0.1)}


def pickup_dev(cfg):
    """Exploratory (after the failure analysis; development seeds 300-319 only): physics-based pickup handover variants on top of
    ours at its best fixed setting (sup_sweep k89_c40_t0), heavy loads, strong gusts. See harness._pickup."""
    base = {"wind_heading": True, "yaw_ti": 0.5, "acc_cap": 0.40 * 9.81, "att_wn": 8.8835, "cmd_tau": 0.0}
    jobs = []
    for name, p in PICKUP.items():
        jobs += grid("pickup_dev", ("ours",), rng(cfg["seeds"]["dev"]), [2.0], cfg["heavy"], cfg, pert=dict(base, pickup=p), tag="_" + name)
    return jobs


def pickup_light(cfg):
    """Side-effect check of the pickup prior (development seeds 300-319): light loads (0.1, 0.2 kg) in moderate and strong gusts and
    heavy loads in moderate gusts, ours at the best fixed setting without and with the prior."""
    base = {"wind_heading": True, "yaw_ti": 0.5, "acc_cap": 0.40 * 9.81, "att_wn": 8.8835, "cmd_tau": 0.0}
    light = [l for l in cfg["loads"] if l not in cfg["heavy"]]
    jobs = grid("pickup_light", ("ours",), rng(cfg["seeds"]["dev"]), [1.0, 2.0], light, cfg, pert=base, tag="_base")
    for name in ("p25", "p30", "p40", "p50"):
        jobs += grid("pickup_light", ("ours",), rng(cfg["seeds"]["dev"]), [1.0, 2.0], light, cfg, pert=dict(base, pickup=PICKUP[name]), tag="_" + name)
        jobs += grid("pickup_light", ("ours",), rng(cfg["seeds"]["dev"]), [1.0], cfg["heavy"], cfg, pert=dict(base, pickup=PICKUP[name]), tag="_" + name)
    return jobs


def pickup_more(cfg):
    """Follow-up to pickup_light (development seeds 300-319): (1) the prior with a 0.1 s ramp on light loads and on heavy loads in
    moderate gusts; (2) 'inst': the controller knows the true parcel mass the instant the gripper closes (as with a wrist load cell),
    all loads, both gust levels: the upper bound of removing the estimator's ~0.2 s delay."""
    base = {"wind_heading": True, "yaw_ti": 0.5, "acc_cap": 0.40 * 9.81, "att_wn": 8.8835, "cmd_tau": 0.0}
    light = [l for l in cfg["loads"] if l not in cfg["heavy"]]
    seeds = rng(cfg["seeds"]["dev"])
    jobs = grid("pickup_light", ("ours",), seeds, [1.0, 2.0], light, cfg, pert=dict(base, pickup=PICKUP["p25r10"]), tag="_p25r10")
    jobs += grid("pickup_light", ("ours",), seeds, [1.0], cfg["heavy"], cfg, pert=dict(base, pickup=PICKUP["p25r10"]), tag="_p25r10")
    for l in cfg["loads"]:
        jobs += grid("pickup_light", ("ours",), seeds, [1.0, 2.0], [l], cfg, pert=dict(base, pickup=dict(prior=float(l))), tag="_inst")
    return jobs


def pickup_arm(cfg):
    """Follow-up (development seeds 300-319): with a 0.1 kg parcel most failures are a jolt at 5.64 s, when the arm reaches out
    0.6 s after the grasp. A slower reach-out (arm_w), alone and with the pickup prior; all loads, both gust levels."""
    base = {"wind_heading": True, "yaw_ti": 0.5, "acc_cap": 0.40 * 9.81, "att_wn": 8.8835, "cmd_tau": 0.0}
    jobs = []
    for name, pk in (("w4", dict(arm_w=4.0)), ("w4p25", dict(arm_w=4.0, prior=0.25)), ("w4p40", dict(arm_w=4.0, prior=0.40))):
        jobs += grid("pickup_light", ("ours",), rng(cfg["seeds"]["dev"]), [1.0, 2.0], cfg["loads"], cfg, pert=dict(base, pickup=pk), tag="_" + name)
    return jobs


COM_OFFSETS = {"c0": (0.0, 0.0, 0.0), "xp5": (0.05, 0.0, 0.0), "xm5": (-0.05, 0.0, 0.0), "yp5": (0.0, 0.05, 0.0), "zp5": (0.0, 0.0, 0.05),
               "zm5": (0.0, 0.0, -0.05), "yp10": (0.0, 0.10, 0.0)}


def payload_offset_dev(cfg):
    """Feasibility (development seeds 300-319, heavy, winds 1 and 2): does an off-centre parcel hurt V4 (deployed + position integral +
    parcel-only cap)? If not, identifying the offset cannot help."""
    v4 = {"wind_heading": True, "yaw_ti": 0.5, "acc_cap": 0.40 * 9.81, "att_wn": 8.8835, "cmd_tau": 0.0, "pos_ki": 4.0, "cap_task": True}
    return [j for k, c in COM_OFFSETS.items()
            for j in grid("payload_offset", ("ours",), rng(cfg["seeds"]["dev"]), [1.0, 2.0], cfg["heavy"], cfg, pert=dict(v4, payload_com=list(c)), tag="_" + k)]


_UP, _FWD = (0.583, 0.0, 0.812), (0.812, 0.0, -0.583)       # gripper-frame up / forward at the 0.4 kg carrying pose (phi 0.62 rad)
HANDLING_OFFSETS = {"centred": (0.0, 0.0, 0.0), "top": tuple(0.05 * v for v in _UP), "bottom": tuple(-0.05 * v for v in _UP),
                    "outward": tuple(0.05 * v for v in _FWD), "side5": (0.0, 0.05, 0.0), "side10": (0.0, 0.10, 0.0),
                    "top_side": tuple(0.05 * u + d for u, d in zip(_UP, (0.0, 0.05, 0.0)))}
WRISTS = (-0.6, -0.3, 0.0, 0.3, 0.6)
V4_PERT = {"wind_heading": True, "yaw_ti": 0.5, "acc_cap": 0.40 * 9.81, "att_wn": 8.8835, "cmd_tau": 0.0, "pos_ki": 4.0, "cap_task": True}


def handling_config_dev(cfg):
    """Payload handling feasibility, stage 1 (development seeds 300-309): which carrying wrist angle is best for each offset, and does it
    depend on mass and wind? Reference study: the controller's model is told the true mass and offset at the grasp (labelled oracle, never
    the baseline). Plain V4 (told nothing) for comparison."""
    jobs, seeds = [], rng(cfg["seeds"]["dev"])[:10]
    for k, c in HANDLING_OFFSETS.items():
        jobs += grid("handling_config", ("ours",), seeds, [1.0, 2.0], [0.2, 0.4], cfg, pert=dict(V4_PERT, payload_com=list(c)), tag=f"_{k}_v4")
        for wr in WRISTS:
            jobs += grid("handling_config", ("ours",), seeds, [1.0, 2.0], [0.2, 0.4], cfg,
                         pert=dict(V4_PERT, payload_com=list(c), handling=dict(oracle=True, probe=0.0, wrist=wr)), tag=f"_{k}_or_w{wr:+.1f}")
    return jobs


HANDLING_METHODS = {"v4mon": dict(probe=0.0, adapt_mass=False, adapt_model=False),
                    "pia": dict(probe=0.6, adapt_mass=True, adapt_model=True, wrist=0.0),
                    "pia_w": dict(probe=0.6, adapt_mass=True, adapt_model=True, wrist=0.6),
                    "pia_yaw_w": dict(probe=0.6, yaw_probe=0.5, adapt_mass=True, adapt_model=True, wrist=0.6),
                    "oracle_w": dict(oracle=True, probe=0.0, wrist=0.6)}
HANDLING_WINDS = {"g1": (1.0, None), "g2": (2.0, None), "head": (1.0, [-2.0, 0.0, 0.0]), "cross": (1.0, [0.0, 2.0, 0.0])}


def handling_eval_dev(cfg):
    """Payload handling feasibility, stage 2 (development seeds 310-319, unused in stage 1): the conventional probe - identify - adapt
    baseline (no simulator truth) against V4 and the labelled oracle; carrying wrist +0.6 rad from stage 1; masses 0.2 and 0.5 kg;
    gusts x1, x2, steady 2 m/s headwind and crosswind (+ gusts x1)."""
    jobs, seeds = [], list(range(310, 320))
    for mk, h in HANDLING_METHODS.items():
        for k, c in HANDLING_OFFSETS.items():
            for wk, (w, steady) in HANDLING_WINDS.items():
                pert = dict(V4_PERT, payload_com=list(c), handling=dict(h))
                if steady is not None:
                    pert["steady"] = steady
                jobs += grid("handling_eval", ("ours",), seeds, [w], [0.2, 0.5], cfg, pert=pert, tag=f"_{mk}_{k}_{wk}")
    return jobs


CONFOUNDS = {"side5": dict(payload_com=[0.0, 0.05, 0.0]),
             "torque": dict(payload_com=[0.0, 0.0, 0.0], ext_torque=[0.15, 0.0, 0.0]),
             "motor": dict(payload_com=[0.0, 0.0, 0.0], motor_gain=[0.9, 1.0, 1.0, 1.0]),
             "side5_motor": dict(payload_com=[0.0, 0.05, 0.0], motor_gain=[0.9, 1.0, 1.0, 1.0])}


def handling_confound_dev(cfg):
    """Payload handling feasibility, stage 3 (development seeds 310-319): can the sideways estimate tell a payload offset from a body-fixed
    external torque (from the grasp on) and from a motor imbalance (one motor 10 % weak)? Roll-only estimate vs the arm-yaw check."""
    jobs, seeds = [], list(range(310, 320))
    for mk in ("pia_w", "pia_yaw_w"):
        for k, extra in CONFOUNDS.items():
            for w in (1.0, 2.0):
                jobs += grid("handling_confound", ("ours",), seeds, [w], [0.2, 0.5], cfg,
                             pert=dict(V4_PERT, **extra, handling=dict(HANDLING_METHODS[mk])), tag=f"_{mk}_{k}")
    return jobs


T_PIA = 6.65                                                # when pia / pia_w finish identifying (probe 5.6 -> 6.65 s)
TIMING_METHODS = {"oracle_late": dict(handling=dict(oracle=True, oracle_at=T_PIA, probe=0.0, wrist=0.6)),
                  "v4_pause": dict(pause=[5.0, 6.85], handling=dict(probe=0.0, adapt_mass=False, adapt_model=False, t0=6.85)),
                  "pia_w_pause": dict(pause=[5.0, 6.85], handling=dict(probe=0.6, adapt_mass=True, adapt_model=True, wrist=0.6, t0=5.8)),
                  # the pause above starts slowing at the grasp itself and adds to the lift-off jolt (slips at 5-6 s triple); these start
                  # slowing after the grasp transient and the weighing (5.6 s), stop at 6.4 s, probe while stopped, set off at 7.45 s
                  "v4_pause_late": dict(pause=[5.6, 7.45], handling=dict(probe=0.0, adapt_mass=False, adapt_model=False, t0=7.45)),
                  "pia_w_pause_late": dict(pause=[5.6, 7.45], handling=dict(probe=0.6, adapt_mass=True, adapt_model=True, wrist=0.6, t0=6.4)),
                  # which part of the oracle's knowledge matters at the grasp (reference only): the true mass alone, the true centre of mass alone
                  "oracle_m": dict(handling=dict(oracle=True, probe=0.0, wrist=0.6, adapt_model=False)),
                  "oracle_c": dict(handling=dict(oracle=True, probe=0.0, wrist=0.6, adapt_mass=False)),
                  # how soon after the grasp must the mass be known (reference only; the arm holds its pose until then, as an estimator would)
                  **{f"oracle_m_at{t:g}": dict(handling=dict(oracle=True, oracle_at=t, probe=0.0, wrist=0.6, adapt_model=False))
                     for t in (5.1, 5.2, 5.35, 5.6)},
                  # fixed rule, no privileged information: assume a prior mass at the grasp until V4's weighing window ends (5.6 s);
                  # 0.3 kg = middle of the design range 0.1-0.5 kg, 0.5 kg = design maximum; v4mon_w = control with the same wrist rule
                  "v4mon_w": dict(handling=dict(probe=0.0, adapt_mass=False, adapt_model=False, wrist=0.6)),
                  "prior03_w": dict(handling=dict(probe=0.0, adapt_mass=False, adapt_model=False, wrist=0.6, prior=0.3)),
                  "prior05_w": dict(handling=dict(probe=0.0, adapt_mass=False, adapt_model=False, wrist=0.6, prior=0.5))}


def handling_timing_dev(cfg):
    """Payload handling feasibility, stage 4 (development seeds 310-319, same cells as stage 2): is the oracle's lead information or timing?
    oracle_late = told the truth only when pia finishes (6.65 s); v4_pause = the path stops at the grasp for 1.85 s, nothing identified;
    pia_w_pause = the path stops at the grasp, the probe runs while stopped (5.8 - 6.85 s), then sets off with the identified model."""
    jobs, seeds = [], list(range(310, 320))
    for mk, extra in TIMING_METHODS.items():
        for k, c in HANDLING_OFFSETS.items():
            for wk, (w, steady) in HANDLING_WINDS.items():
                pert = dict(V4_PERT, payload_com=list(c), **{a: (dict(b) if isinstance(b, dict) else list(b)) for a, b in extra.items()})
                if steady is not None:
                    pert["steady"] = steady
                jobs += grid("handling_eval", ("ours",), seeds, [w], [0.2, 0.5], cfg, pert=pert, tag=f"_{mk}_{k}_{wk}")
    return jobs


BALANCE_METHODS = {"bal045": dict(handling=dict(TIMING_METHODS["prior03_w"]["handling"], carry=0.045)),
                   "bal030": dict(handling=dict(TIMING_METHODS["prior03_w"]["handling"], carry=0.03)),
                   "balfold": dict(handling=dict(TIMING_METHODS["prior03_w"]["handling"], carry="fold")),
                   "balgust": dict(gust_fold=True, handling=dict(TIMING_METHODS["prior03_w"]["handling"])),
                   # added after the first balancing run (dev seeds): a folded parcel slips at the zigzag path's sudden stop, so the
                   # balancing pose is held only until 1.5 s before the robot's own planned path stops, then V4's reach returns
                   "bal045_end": dict(handling=dict(TIMING_METHODS["prior03_w"]["handling"], carry=0.045, carry_lead=1.5)),
                   "bal030_end": dict(handling=dict(TIMING_METHODS["prior03_w"]["handling"], carry=0.03, carry_lead=1.5)),
                   "balfold_end": dict(handling=dict(TIMING_METHODS["prior03_w"]["handling"], carry="fold", carry_lead=1.5))}


def handling_balance_dev(cfg):
    """Centre-of-mass balancing feasibility (development seeds 310-319, same cells as stage 2): on top of the prior-mass rule, after the
    weighing the arm holds the robot's centre of mass 4.5 cm, 3 cm or as close as the landing legs allow (folded) to the rotor centre,
    instead of V4's 6 cm reach; balgust = the existing gust-aware rule (reach when calm, fold in gusts), a state-dependent hand rule."""
    jobs, seeds = [], list(range(310, 320))
    for mk, extra in BALANCE_METHODS.items():
        for k, c in HANDLING_OFFSETS.items():
            for wk, (w, steady) in HANDLING_WINDS.items():
                pert = dict(V4_PERT, payload_com=list(c), **{a: (dict(b) if isinstance(b, dict) else b) for a, b in extra.items()})
                if steady is not None:
                    pert["steady"] = steady
                jobs += grid("handling_eval", ("ours",), seeds, [w], [0.2, 0.5], cfg, pert=pert, tag=f"_{mk}_{k}_{wk}")
    return jobs


# ------------------------------------------------------------------ damping factorial (conventional vs inertia-scaled arm damping)
DAMP_CTRLS = ("v4", "nf", "l1", "indi", "pidi", "nmpc")
DAMP_ZETAS = (0.25, 0.5, 0.8, 1.2, 2.0, 3.0)
BASE_PERT = {"wind_heading": True, "yaw_ti": 0.5, "acc_cap": 0.25 * 9.81}   # the baselines' fair setting (Addenda C and D)


def _damp_jobs(exp, seeds, cfg, choice=None, extra_pert=None):
    """Every controller x both damping families. choice: {(ctrl, family): zeta} (one setting each) or None (the whole zeta grid).
    v4 = ours with V4's settings; baselines with the wind-aware heading, heading integral and 0.25 g cap. Delivery mission: both paths,
    all five loads, gusts x1 and x2."""
    jobs = []
    for c in DAMP_CTRLS:
        m, pert0 = ("ours", V4_PERT) if c == "v4" else (c, BASE_PERT)
        for fam in ("conv", "adapt"):
            zs = DAMP_ZETAS if choice is None else (choice[f"{c}_{fam}"],)
            for z in zs:
                pert = dict(pert0, **(extra_pert or {}))
                if fam == "conv":
                    pert["damping_conv"] = z
                    ov = None
                else:
                    ov = {m: {"zeta": z}}
                jobs += grid(exp, (m,), seeds, cfg["winds"], cfg["loads"], cfg, pert=pert, tag=f"_{c}_{fam}{z:g}", overrides=ov)
    return jobs


def damp_tune(cfg):
    """Damping factorial, tuning (seeds 300-309): each controller with conventional constant arm damping and with the inertia-scaled
    damping, each family's zeta over the same 6-value grid (equal tuning budget); all other settings frozen."""
    return _damp_jobs("damp_factorial/tune", list(range(300, 310)), cfg)


def _damp_choice():
    import json
    return json.loads((H.ROOT / "Plots" / "benchmark" / "damping_factorial_setting.json").read_text())["zeta"]


def damp_dev(cfg):
    """Damping factorial, protocol check (seeds 310-319) at the tuned settings."""
    return _damp_jobs("damp_factorial/dev", list(range(310, 320)), cfg, _damp_choice())


def damp_test(cfg):
    """Damping factorial, pre-registered test (PREREGISTRATION.md Addendum I): fresh seeds 1400-1439 at the frozen settings."""
    return _damp_jobs("damp_factorial/test", list(range(1400, 1440)), cfg, _damp_choice())


BAL_CLOSE = ("prior03_w", "bal045", "bal045_end")


def balance_close_dev(cfg):
    """Closing the CoM balancing study (development seeds 310-319, stage-2 cells): (1) V4's reach, fixed 4.5 cm balancing and the
    path-aware rule with INDI and L1 underneath (their fair setting); (2) every balancing rule with V4 on a smooth-braking zigzag
    (original-path results kept)."""
    jobs, seeds = [], list(range(310, 320))
    rules = dict(BALANCE_METHODS, prior03_w=dict(handling=dict(TIMING_METHODS["prior03_w"]["handling"])))
    for c in ("indi", "l1"):
        for mk in BAL_CLOSE:
            for k, off in HANDLING_OFFSETS.items():
                for wk, (w, steady) in HANDLING_WINDS.items():
                    pert = dict(BASE_PERT, payload_com=list(off), handling=dict(rules[mk]["handling"]))
                    if steady is not None:
                        pert["steady"] = steady
                    jobs += grid("handling_eval", (c,), seeds, [w], [0.2, 0.5], cfg, pert=pert, tag=f"_{c}_{mk}_{k}_{wk}")
    cfg_z = dict(cfg, trajs=["zigzag"])
    for mk in ("prior03_w", "bal045", "bal030", "balfold", "bal045_end"):
        for k, off in HANDLING_OFFSETS.items():
            for wk, (w, steady) in HANDLING_WINDS.items():
                pert = dict(V4_PERT, payload_com=list(off), smooth_end=True,
                            **{a: (dict(b) if isinstance(b, dict) else b) for a, b in rules[mk].items()})
                if steady is not None:
                    pert["steady"] = steady
                jobs += grid("handling_eval", ("ours",), seeds, [w], [0.2, 0.5], cfg_z, pert=pert, tag=f"_{mk}_{k}_{wk}_smooth")
    return jobs


# ------------------------------------------------------------------ parcel with a moving internal mass (internal_payload.py)
EST_PATH = str(H.OUT / "internal" / "estimator.npz")
INTERNAL_METHODS = {"rigid": None, "tilted": dict(level=False), "level": dict(level=True), "zvd": dict(level=True, shaper=2.45),
                    "or_kd3": dict(level=True, comp=dict(est="oracle", kp=0.0, kd=3.0)),
                    "or_kd6": dict(level=True, comp=dict(est="oracle", kp=0.0, kd=6.0)),
                    "or_kd12": dict(level=True, comp=dict(est="oracle", kp=0.0, kd=12.0)),
                    "mb_kd6": dict(level=True, comp=dict(est=EST_PATH, kp=0.0, kd=6.0)),
                    # sensitivity (added after the first result): weakly damped contents, like liquid slosh (damping ratio 0.005-0.03)
                    "tilted_ld": dict(level=False, zeta_range=[0.005, 0.03]), "level_ld": dict(level=True, zeta_range=[0.005, 0.03]),
                    "zvd_ld": dict(level=True, shaper=2.45, zeta_range=[0.005, 0.03]),
                    "or_kd6_ld": dict(level=True, comp=dict(est="oracle", kp=0.0, kd=6.0), zeta_range=[0.005, 0.03])}


def _internal_jobs(exp, methods, seeds, cfg):
    jobs = []
    for mk in methods:
        ip = INTERNAL_METHODS[mk]
        pert = dict(V4_PERT) if ip is None else dict(V4_PERT, internal=dict(ip))
        jobs += grid(exp, ("ours",), seeds, [1.0, 2.0], [0.3, 0.5], cfg, pert=pert, tag=f"_{mk}")
    return jobs


def internal_train(cfg):
    """Moving internal mass: level-carry flights on training seeds 2000-2019 (onboard features + hidden state) to fit the estimator."""
    return _internal_jobs("internal/train", ["level"], list(range(2000, 2020)), cfg)


def internal_dev(cfg):
    """Moving internal mass, feasibility (development seeds 310-319): rigid parcel, V4's tilted pose, level carrying, level + ZVD input
    shaping, level + compensation told the true contents state (reference) and with the onboard estimator (model-based)."""
    import os
    ms = os.environ.get("INTERNAL_METHODS", "rigid,tilted,level,zvd,or_kd3,or_kd6,or_kd12").split(",")
    return _internal_jobs("internal/dev", ms, list(range(310, 320)), cfg)


def internal_bug_archive(cfg):
    """ARCHIVE ONLY, excluded from every analysis: re-creates the first (invalid) moving-internal-mass run, in which the contents started
    pressed against a wall at the grasp in 75 % of flights (initialisation bug, fixed by center_at_grasp). Same jobs as internal_train
    and internal_dev's first seven methods, with center_at_grasp=False, into internal_bug_archive/."""
    jobs = []
    for exp, ms, seeds in (("internal_bug_archive/train", ["level"], list(range(2000, 2020))),
                           ("internal_bug_archive/dev", ["rigid", "tilted", "level", "zvd", "or_kd3", "or_kd6", "or_kd12"], list(range(310, 320)))):
        for mk in ms:
            ip = INTERNAL_METHODS[mk]
            pert = dict(V4_PERT) if ip is None else dict(V4_PERT, internal=dict(ip, center_at_grasp=False))
            jobs += grid(exp, ("ours",), seeds, [1.0, 2.0], [0.3, 0.5], cfg, pert=pert, tag=f"_{mk}")
    return jobs


ML_METHODS = {"ml_ridge100": dict(handling=dict(TIMING_METHODS["prior03_w"]["handling"], ml=dict(h=0.1, kind="ridge")), grasp_log=True),
              "ml_vert100": dict(handling=dict(TIMING_METHODS["prior03_w"]["handling"], ml=dict(h=0.1, kind="vertical")), grasp_log=True)}


def handling_ml_dev(cfg):
    """Downstream test of rapid mass estimation (development seeds 310-319; stage-2 cells at 0.2 and 0.5 kg and stage-5 cells at 0.1 and
    0.4 kg): the 0.3 kg prior from the grasp, replaced at 100 ms by the learned (ridge) or the conventional vertical-dynamics estimate,
    then V4's weighing from 5.6 s. Compared with prior03_w, oracle_m and v4mon_w on the same missions (already flown)."""
    jobs, seeds = [], list(range(310, 320))
    for mk, extra in ML_METHODS.items():
        for k, c in HANDLING_OFFSETS.items():
            for wk, (w, steady) in HANDLING_WINDS.items():
                pert = dict(V4_PERT, payload_com=list(c), **{a: (dict(b) if isinstance(b, dict) else b) for a, b in extra.items()})
                if steady is not None:
                    pert["steady"] = steady
                jobs += grid("handling_eval", ("ours",), seeds, [w], [0.1, 0.2, 0.4, 0.5], cfg, pert=pert, tag=f"_{mk}_{k}_{wk}")
    return jobs


def grasp_priors(cfg):
    """Rapid mass estimation without / with other initial priors: no compensation (p00), 0.15 kg, 0.45 kg; training seeds 2000-2029 and
    test seeds 3000-3009 as for the 0.3 kg set (grasp_<prior>_train / grasp_<prior>_test)."""
    import grasp_ml as GM
    jobs = []
    for pk in ("p00", "p015", "p045"):
        jobs += GM._jobs(f"grasp_{pk}_train", GM.TRAIN_SEEDS[:30], GM.TRAIN_MASSES, GM.TRAIN_WINDS, cfg, prior=pk)
        jobs += GM._jobs(f"grasp_{pk}_test", GM.TEST_SEEDS, GM.TEST_MASSES, GM.TEST_WINDS, cfg, prior=pk)
    return jobs


def grasp_robust(cfg):
    """Rapid mass estimation robustness (models trained on the nominal simulator): the 0.3 kg test set re-flown with doubled sensor
    noise, 20 ms extra latency, and +-10 % motor thrust errors (grasp_robust_<case>)."""
    import grasp_ml as GM
    jobs = []
    for rk, extra in GM.ROBUST.items():
        jobs += GM._jobs(f"grasp_robust_{rk}", GM.TEST_SEEDS, GM.TEST_MASSES, GM.TEST_WINDS, cfg, extra=extra)
    return jobs


def grasp_train(cfg):
    """Rapid mass estimation dataset (grasp_ml.py): short flights (to 1.2 s after the grasp), training seeds 2000-2049, masses
    0.05-0.55 kg (7 values), gusts x1 and x2, both paths; V4 + prior rule, onboard signals at 500 Hz around the grasp."""
    import grasp_ml as GM
    return GM._jobs("grasp_train", GM.TRAIN_SEEDS, GM.TRAIN_MASSES, GM.TRAIN_WINDS, cfg)


def grasp_test(cfg):
    """Rapid mass estimation test set: seeds 3000-3009, masses 0.05-0.55 kg in 0.05 steps (0.15/0.25/0.35/0.45 unseen), gusts x1, x2
    and steady 2 m/s head- and crosswind (unseen wind types), both paths."""
    import grasp_ml as GM
    return GM._jobs("grasp_test", GM.TEST_SEEDS, GM.TEST_MASSES, GM.TEST_WINDS, cfg)


def handling_mass_dev(cfg):
    """Payload handling feasibility, stage 5 (development seeds 310-319): does the prior-mass rule hold for masses it was not chosen on
    (0.1, 0.3, 0.4 kg; stage 4 used 0.2 and 0.5)? Control v4mon_w and reference oracle_m on the same flights."""
    jobs, seeds = [], list(range(310, 320))
    for mk in ("v4mon_w", "prior03_w", "oracle_m"):
        for k, c in HANDLING_OFFSETS.items():
            for wk, (w, steady) in HANDLING_WINDS.items():
                pert = dict(V4_PERT, payload_com=list(c), handling=dict(TIMING_METHODS[mk]["handling"]))
                if steady is not None:
                    pert["steady"] = steady
                jobs += grid("handling_eval", ("ours",), seeds, [w], [0.1, 0.3, 0.4], cfg, pert=pert, tag=f"_{mk}_{k}_{wk}")
    return jobs


EXPERIMENTS = {"handling_mass_dev": handling_mass_dev, "handling_timing_dev": handling_timing_dev, "handling_confound_dev": handling_confound_dev, "handling_eval_dev": handling_eval_dev, "handling_config_dev": handling_config_dev, "payload_offset_dev": payload_offset_dev, "pickup_arm": pickup_arm, "pickup_more": pickup_more, "pickup_light": pickup_light, "pickup_dev": pickup_dev, "sup_sweep": sup_sweep, "rl_test": rl_test, "rl_dev": rl_dev, "cap_test": cap_test, "cap_dev": cap_dev, "guard_tune": guard_tune, "deliver_tune": deliver_tune, "ff_tune": ff_tune, "fold_tune": fold_tune, "wh_test": wh_test, "wh_ours": wh_ours, "wh_all": wh_all, "confirm_nmpc": confirm_nmpc, "delay_nopred": delay_nopred, "gust_envelope": gust_envelope, "yaw_fix_tune": yaw_fix_tune, "delay_test": delay_test, "delay_comp_tune": delay_comp_tune, "steady_light": steady_light, "latency_diag": latency_diag, "nmpc_track": nmpc_track, "main_v0": main_v0, "main": main, "test_new": test_new, "robustness": robustness, "ablation": ablation,
               "armature_check": armature_check, "handling_balance_dev": handling_balance_dev,
               "damp_tune": damp_tune, "damp_dev": damp_dev, "damp_test": damp_test, "balance_close_dev": balance_close_dev,
               "internal_train": internal_train, "internal_dev": internal_dev,
               "grasp_train": grasp_train, "grasp_test": grasp_test,
               "internal_bug_archive": internal_bug_archive, "handling_ml_dev": handling_ml_dev,
               "grasp_priors": grasp_priors, "grasp_robust": grasp_robust}

def v5_freq_dev(cfg):
    """V5 stage 1: arm natural-frequency validation flights (v5_dev.freq_jobs)."""
    import v5_dev
    return v5_dev.freq_jobs(cfg)


def v5_obs_dev(cfg):
    """V5 stage 1: payload-aware torque observer candidates, delivery set and disturbance battery (v5_dev.obs_jobs)."""
    import v5_dev
    return v5_dev.obs_jobs(cfg)


def grasp_offsets(cfg):
    """Rapid mass estimation with previously unseen payload offsets (all training data were centred): the 0.3 kg-prior selection set
    (seeds 3000-3009, all eleven masses, gusts x1 and x2) with the parcel 5 cm to the side, 5 cm outward, or 5 cm up in the gripper
    (grasp_off_<offset>). Development data only; models are applied frozen."""
    import grasp_ml as GM
    jobs = []
    for ok in ("side5", "outward", "top"):
        jobs += GM._jobs(f"grasp_off_{ok}", GM.TEST_SEEDS, GM.TEST_MASSES, ("g1", "g2"), cfg, extra=dict(payload_com=list(HANDLING_OFFSETS[ok])))
    return jobs


def nmpc_track_dev(cfg):
    """Baseline check (development seeds 310-319, the damping-factorial protocol-check missions): NMPC + DOB with its tracking setting
    (nmpc_track_setting.json, chosen earlier on its tuning seeds, incl. its own inertia-scaled damping zeta 0.82), same base perturbation
    as the other baselines. The frozen setting's runs stay as they are (historical)."""
    import json
    p = json.loads((H.OUT / "nmpc_track_setting.json").read_text())
    return grid("damp_factorial/dev", ("nmpc",), list(range(310, 320)), cfg["winds"], cfg["loads"], cfg, pert=dict(BASE_PERT),
                tag="_nmpctrack_own", overrides={"nmpc": p})


def mass_use_dev(cfg):
    """Which use of the payload mass hurts light parcels (development seeds 310-319, 0.1 kg, the handling_eval missions): the oracle
    (true mass at the grasp) with the arm damping sized for 0.3 kg, with the reach pose computed for 0.3 kg, and with both; compared
    with oracle_m and prior03_w already flown."""
    jobs, seeds = [], list(range(310, 320))
    variants = {"dfix": dict(damp_mfix=0.3), "rfix": dict(reach_mass=0.3), "drfix": dict(damp_mfix=0.3, reach_mass=0.3)}
    for vk, extra in variants.items():
        for k, c in HANDLING_OFFSETS.items():
            for wk, (w, steady) in HANDLING_WINDS.items():
                pert = dict(V4_PERT, payload_com=list(c), handling=dict(TIMING_METHODS["oracle_m"]["handling"]), **extra)
                if steady is not None:
                    pert["steady"] = steady
                jobs += grid("handling_eval", ("ours",), seeds, [w], [0.1], cfg, pert=pert, tag=f"_oracle_m_{vk}_{k}_{wk}")
    return jobs


def grasp_aug(cfg):
    """Small development training sets for the mass-estimator robustness study (training seeds 2000-2009, 0.3 kg prior, the seven
    training masses, gusts x1/x2): measurement latency 10 / 20 / 30 ms (grasp_aug_lat<ms>) and parcel offsets side 5 cm / outward
    5 cm / up 5 cm (grasp_aug_off_<offset>). The test sets stay seeds 3000-3009."""
    import grasp_ml as GM
    jobs, seeds = [], GM.TRAIN_SEEDS[:10]
    for ms in (10, 20, 30):
        jobs += GM._jobs(f"grasp_aug_lat{ms}", seeds, GM.TRAIN_MASSES, GM.TRAIN_WINDS, cfg, extra=dict(latency_ms=ms))
    for ok in ("side5", "outward", "top"):
        jobs += GM._jobs(f"grasp_aug_off_{ok}", seeds, GM.TRAIN_MASSES, GM.TRAIN_WINDS, cfg, extra=dict(payload_com=list(HANDLING_OFFSETS[ok])))
    return jobs


def ml_options_dev(cfg):
    """Option A (residual ridge) vs Option B (physics), both trained on the same flights (grasp_ml_eval.deploy), estimate at 100 ms
    after the grasp replaces the 0.3 kg prior for every mass use EXCEPT the payload-aware reach, which keeps the 0.3 kg pose until
    V4's weighing at 5.6 s (the mass-use study showed the early reach change causes the light-parcel threshold exceedances). Same
    missions as handling_ml_dev (development seeds 310-319); compared with prior03_w (V4) already flown."""
    jobs, seeds = [], list(range(310, 320))
    for mk, kind in (("optA_res100", "residual"), ("optB_phy100", "physics_eq")):
        for k, c in HANDLING_OFFSETS.items():
            for wk, (w, steady) in HANDLING_WINDS.items():
                pert = dict(V4_PERT, payload_com=list(c), grasp_log=True, reach_mass=0.3, fix_until=5.6,
                            handling=dict(TIMING_METHODS["prior03_w"]["handling"], ml=dict(h=0.1, kind=kind)))
                if steady is not None:
                    pert["steady"] = steady
                jobs += grid("handling_eval", ("ours",), seeds, [w], [0.1, 0.2, 0.4, 0.5], cfg, pert=pert, tag=f"_{mk}_{k}_{wk}")
    return jobs


def ml_options2_dev(cfg):
    """As ml_options_dev, but the payload-aware reach keeps the 0.3 kg pose for the whole flight (not only until the weighing): the
    first options run showed every light-parcel threshold exceedance starts at 5.63 s, when the reach moves to the light-parcel pose
    after the weighing. So the estimate feeds thrust, damping and the other mass uses only."""
    jobs, seeds = [], list(range(310, 320))
    for mk, kind in (("optA2_res100", "residual"), ("optB2_phy100", "physics_eq")):
        for k, c in HANDLING_OFFSETS.items():
            for wk, (w, steady) in HANDLING_WINDS.items():
                pert = dict(V4_PERT, payload_com=list(c), grasp_log=True, reach_mass=0.3,
                            handling=dict(TIMING_METHODS["prior03_w"]["handling"], ml=dict(h=0.1, kind=kind)))
                if steady is not None:
                    pert["steady"] = steady
                jobs += grid("handling_eval", ("ours",), seeds, [w], [0.1, 0.2, 0.4, 0.5], cfg, pert=pert, tag=f"_{mk}_{k}_{wk}")
    return jobs


EXPERIMENTS.update(grasp_aug=grasp_aug, ml_options_dev=ml_options_dev, ml_options2_dev=ml_options2_dev)
EXPERIMENTS.update(v5_freq_dev=v5_freq_dev, v5_obs_dev=v5_obs_dev, grasp_offsets=grasp_offsets, nmpc_track_dev=nmpc_track_dev,
                   mass_use_dev=mass_use_dev)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("name", choices=sorted(EXPERIMENTS))
    a.add_argument("--workers", type=int, default=22)
    p = a.parse_args()
    cfg = H.load_config()
    H.run_jobs(EXPERIMENTS[p.name](cfg), p.workers, p.name)
# Cups_Y1106
