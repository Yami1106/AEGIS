"""
Addendum J (PREREGISTRATION.md, 75d167f): frozen job list and design check. NO FLIGHTS.

    python Code/paper/addj_design.py            # builds every J job, runs the checks, writes Plots/benchmark/addendum_J_design_check.{md,json}

build_jobs() is the single source of J's MuJoCo job list; addj_run.py imports it and refuses to fly unless the SHA-256 of the sorted
list equals the one recorded by this check. Interpretations of under-specified registered text are collected in INTERPRETATIONS
(each one is reported as an open item for a timestamped amendment; none is decided here).
"""
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import harness as H  # noqa: E402
import experiments as X  # noqa: E402

ROOT = H.ROOT
LOCAL = ROOT.parent / "Capstone_local_files"
PLOTS = ROOT / "Plots" / "benchmark"
MANIFEST = "Plots/benchmark/addendum_J_v4_manifest.json"
MANIFEST_SHA = "b3b18fad30e97e09e28d764969399edccd6b934e2bc5b72f8d1140e8a89176cb"     # J1 (git blob as committed in 75d167f)
REPRO = "Plots/benchmark/addendum_J_repro_aerial_contact.json"
REPRO_SHA = "6aad57dcbdee99c3b01ba6a657d1dbc6721c175c4a7fd0734c9b4f74d3c6fae8"
FROZEN = "a5c377de71d827a7b529168e3c6be208de02d012"

# ------------------------------------------------------------------ J3 factors
CORE_SEEDS = tuple(range(1600, 1620))
PATHS = ("abrupt", "smooth")                         # zigzag with its abrupt stop; zigzag with smooth braking (harness 'smooth_end')
MASSES = (0.075, 0.175, 0.275, 0.375, 0.475)
OFFSETS = {"centred": (0.0, 0.0, 0.0), "outward": tuple(X.HANDLING_OFFSETS["outward"])}   # 5 cm outward (experiments.HANDLING_OFFSETS)
WINDS = {"g2": (2.0, None), "cross": tuple(X.HANDLING_WINDS["cross"])}                     # gusts x2; 2 m/s crosswind + gusts (x1)
SUB_SEEDS = tuple(range(1600, 1620))
_FWD, _SIDE = np.array([0.812, 0.0, -0.583]), np.array([0.0, 1.0, 0.0])
SUBSETS = {"torque_const": lambda r: dict(torque_dist=dict(const=0.10)),
           "torque_osc": lambda r: dict(torque_dist=dict(amp=0.10, freq=(0.5, 3.0))),
           "motor10": lambda r: dict(motor_err=0.10),
           "combined": lambda r: dict(torque_dist=dict(const=0.06, amp=0.05, freq=(0.5, 3.0)), motor_err=0.10,
                                      payload_com=list(0.03 * (np.cos(r) * _FWD + np.sin(r) * _SIDE))),
           "noise2": lambda r: dict(noise=2.0),
           "lat20": lambda r: dict(latency_ms=20)}
SUB_CFGS = ("V4", "L1_A", "INDI_A")
GRASP_SEEDS = tuple(range(4000, 4010))
GRASP_PRIORS = ("p03", "p00", "p015", "p045")

# keys that describe the mission (identical across configurations) or are logging only; everything else is a controller setting
MISSION_KEYS = {"parcel_mass", "payload_com", "steady", "smooth_end", "torque_dist", "motor_err", "noise", "latency_ms"}
LOG_KEYS = {"v4p_log", "grasp_log", "stop_at"}

BASELINES = {"NMPC": "nmpc", "INDI": "indi", "L1": "l1", "NF": "nf", "PIDI": "pidi"}
PRIOR03_W = dict(X.TIMING_METHODS["prior03_w"]["handling"])

# NMPC (B) arm damping: J2 says "inertia-scaled arm damping (zeta as in the draft's table)"; the draft's table gives no NMPC zeta
# ("inertia-scaled damping with the same NMPC setting"). The tracking setting file carries its own inertia-scaled zeta 0.8168; the
# damping factorial chose 0.5 for NMPC. OPEN ITEM I1: the provisional value below is the tracking setting's own zeta.
NMPC_B_ZETA = os.environ.get("ADDJ_NMPC_B_ZETA", "setting")          # "setting" (0.8168) or "factorial" (0.5)

INTERPRETATIONS = [
    ("I1", "NMPC (B) damping ratio", "J2 / draft table give no value. Provisional: the tracking setting's own inertia-scaled zeta 0.8168 "
     "(`nmpc_track_setting.json`). Alternative: the damping factorial's NMPC choice 0.5. The job-list hash depends on it (both recorded)."),
    ("I2", "NMPC (A) damping", "'NMPC as in the factorial' read as conventional constant damping zeta 0.25 (factorial `nmpc_conv`) with "
     "the tracking setting's w_pos / w_acc / k_dob."),
    ("I3", "Crosswind wind level", "'2 m/s crosswind + gusts' read as the development convention `HANDLING_WINDS['cross']`: steady "
     "[0, 2, 0] m/s plus gusts x1 (the gust level is not stated in J3)."),
    ("I4", "Intermediate masses", "0.075-0.475 kg flown with `parcel_mass` on the nearest standard load key (0.1 / 0.2 / 0.3 / 0.4 / 0.5), "
     "the grasp_ml convention; the key fixes the wind realisation (one per seed x mass)."),
    ("I5", "Disturbance / sensor subsets: mission grid", "J3 does not state the grid. Built as 20 seeds x 2 paths x 5 masses, centred, "
     "gusts x2 (= 200 missions per condition, which matches J7's 3,600 = 3 x 6 x 200)."),
    ("I6", "'combined' subset condition", "Read as the development 'combined' (v4i_common / w1_dev): 0.06 N m + 0.05 N m at 0.5-3 Hz, "
     "motor +-10 %, 3 cm offset at a seeded angle."),
    ("I7", "Energy logging", "J4's energy metric needs the `v4p_log` logging hook (outermost, logging only; used in every envelope "
     "study). It is added to every core and subset job, all configurations."),
    ("I8", "Mass-estimation training set", "'trained pooled over the four priors' read as `grasp_ml_eval._residual_ridge` on the pooled "
     "`train30` sets (seeds 2000-2029) of the four priors (the development source of the draft's 21-23 g); tested on all four priors' "
     "final flights pooled (3,200 missions)."),
    ("I9", "HJ4 p-value", "J5 names a paired seed-cluster bootstrap with Holm over two but no p-value rule. Implemented: one-sided "
     "bootstrap p = share of resampled mean differences (ridge - physics) >= 0, 10,000 resamples of the 10 test seeds."),
    ("I10", "HJ1c / HJ3 'Holm over four / five'", "HJ1c: V4 vs INDI, L1, Neural-Fly, PID + I in (A) (NMPC is HJ1). HJ3: B vs A for the "
     "five baselines, two-sided."),
]


def _local_nmpc():
    return json.loads((H.OUT / "nmpc_track_setting.json").read_text())


def configs():
    """name -> (method, params, controller pert) for the 11 core configurations (J1, J2)."""
    cfg = H.load_config()
    ch = json.loads((PLOTS / "damping_factorial_setting.json").read_text())["zeta"]
    out = {"V4": ("ours", H.method_params("ours", cfg), dict(X.V4_PERT, handling=dict(PRIOR03_W)))}
    nm = _local_nmpc()
    for name, m in BASELINES.items():
        base = dict(X.BASE_PERT, handling=dict(PRIOR03_W))
        if m == "nmpc":
            pA = H.method_params("nmpc", cfg, nm)
            zb = nm["zeta"] if NMPC_B_ZETA == "setting" else ch["nmpc_adapt"]
            pB = H.method_params("nmpc", cfg, dict(nm, zeta=zb))
        else:
            pA = H.method_params(m, cfg)
            pB = H.method_params(m, cfg, {"zeta": ch[f"{m}_adapt"]})
        out[f"{name}_A"] = (m, pA, dict(base, damping_conv=ch[f"{m}_conv"]))
        out[f"{name}_B"] = (m, pB, base)
    return out


def _load_key(m):
    return min(H.load_config()["loads"], key=lambda L: abs(L - m))


def _offset_angle(seed, traj, load):
    return float(np.random.default_rng(H.flight_seed(traj, load, seed) + 555).uniform(0, 2 * np.pi))


def core_missions():
    out = []
    for sd in CORE_SEEDS:
        for pth in PATHS:
            for ms in MASSES:
                for ok, off in OFFSETS.items():
                    for wk, (w, steady) in WINDS.items():
                        mp = dict(parcel_mass=ms, payload_com=list(off))
                        if steady is not None:
                            mp["steady"] = list(steady)
                        if pth == "smooth":
                            mp["smooth_end"] = True
                        out.append(dict(key=(pth, ms, ok, wk, sd), traj="zigzag", load=_load_key(ms), seed=sd, wind=w, mpert=mp,
                                        tag=f"_{pth}_{ok}_{wk}_m{int(round(ms * 1000))}"))
    return out


def subset_missions():
    out = []
    for cn, fn in SUBSETS.items():
        for sd in SUB_SEEDS:
            for pth in PATHS:
                for ms in MASSES:
                    L = _load_key(ms)
                    mp = dict(parcel_mass=ms, payload_com=[0.0, 0.0, 0.0])
                    mp.update(fn(_offset_angle(sd, "zigzag", L)))
                    if pth == "smooth":
                        mp["smooth_end"] = True
                    out.append(dict(key=(cn, pth, ms, sd), traj="zigzag", load=L, seed=sd, wind=2.0, mpert=mp,
                                    tag=f"_{cn}_{pth}_m{int(round(ms * 1000))}"))
    return out


def build_jobs(part="all"):
    """J's MuJoCo jobs: (exp, method, traj, load, seed, wind, params, pert, tag)."""
    C = configs()
    jobs = []
    if part in ("all", "core"):
        for name, (m, p, cp) in C.items():
            for ms in core_missions():
                jobs.append(("addj/core", m, ms["traj"], ms["load"], ms["seed"], ms["wind"], p, dict(cp, v4p_log=True, **ms["mpert"]),
                             f"_{name}{ms['tag']}"))
    if part in ("all", "subsets"):
        for name in SUB_CFGS:
            m, p, cp = C[name]
            for ms in subset_missions():
                jobs.append(("addj/subsets", m, ms["traj"], ms["load"], ms["seed"], ms["wind"], p, dict(cp, v4p_log=True, **ms["mpert"]),
                             f"_{name}{ms['tag']}"))
    if part in ("all", "grasp"):
        import grasp_ml as GM
        cfg = H.load_config()
        seeds, masses, winds = GM.SPLITS["final"]
        assert tuple(seeds) == GRASP_SEEDS
        for pr in GRASP_PRIORS:
            jobs += GM._jobs(f"addj/grasp_final_{pr}", seeds, masses, winds, cfg, prior=pr)
    return jobs


def _canon(o):
    if isinstance(o, dict):
        return {str(k): _canon(v) for k, v in sorted(o.items())}
    if isinstance(o, (list, tuple)):
        return [_canon(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    return o


def job_hash(jobs):
    lines = sorted(json.dumps(_canon(list(j)), sort_keys=True, separators=(",", ":")) for j in jobs)
    return hashlib.sha256("\n".join(lines).encode()).hexdigest(), len(lines)


def _git(*a):
    return subprocess.check_output(["git", "-C", str(ROOT), *a])


def _sha_blob(path, rev="HEAD"):
    return hashlib.sha256(_git("show", f"{rev}:{path}")).hexdigest()


def _sha_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ------------------------------------------------------------------ checks
def check_manifest(jobs):
    sha = _sha_blob(MANIFEST)
    man = json.loads(_git("show", f"HEAD:{MANIFEST}"))
    can = man["canonical_pert"]
    cfg = H.load_config()
    bad = []
    n = 0
    for j in jobs:
        if j[1] != "ours":
            continue
        n += 1
        ctrl = {k: v for k, v in j[7].items() if k not in MISSION_KEYS | LOG_KEYS}
        if j[0].startswith("addj/grasp_final_"):          # estimator data flights: only the prior differs between the four priors
            pr = j[0].rsplit("_", 1)[1]
            exp_h = dict(can["handling"])
            if pr == "p00":
                exp_h.pop("prior")
            else:
                exp_h["prior"] = {"p03": 0.3, "p015": 0.15, "p045": 0.45}[pr]
            ref = dict(can, handling=exp_h)
        else:
            ref = can
        if _canon(ctrl) != _canon(ref) or _canon(dict(j[6])) != _canon(H.method_params("ours", cfg)):
            bad.append(j[8])
    v4_core = sum(1 for j in jobs if j[1] == "ours" and not j[0].startswith("addj/grasp_final_"))
    return dict(manifest_blob_sha256=sha, registered_sha256=MANIFEST_SHA, sha_ok=sha == MANIFEST_SHA,
                params_match_manifest=_canon(dict(H.method_params("ours", cfg))) == _canon(man["config_settings_ours"]) or
                all(abs(H.method_params("ours", cfg)[k] - v) < 1e-12 for k, v in man["config_settings_ours"].items()),
                v4_jobs_checked=n, v4_eval_jobs=v4_core, failures=bad[:10], n_fail=len(bad), ok=not bad and sha == MANIFEST_SHA)


def check_matching(jobs):
    """Matched missions: every configuration flies the identical mission (traj, load key, seed, wind, mission keys); controller settings
    are constant within a configuration."""
    by_exp = defaultdict(lambda: defaultdict(dict))
    ctrl_of = defaultdict(set)
    for j in jobs:
        if j[0].startswith("addj/grasp_final_"):
            continue
        name, mtag = j[8][1:].split("_", 2)[0:2], j[8]
        cname = "_".join(name) if name[0] != "V4" else "V4"
        mkey = j[8][len("_" + cname):]
        mission = (j[2], j[3], j[4], j[5], json.dumps(_canon({k: v for k, v in j[7].items() if k in MISSION_KEYS}), sort_keys=True))
        by_exp[j[0]][(mkey, j[4])][cname] = mission
        ctrl_of[(j[0], cname)].add(json.dumps(_canon([j[1], dict(j[6]), {k: v for k, v in j[7].items() if k not in MISSION_KEYS | LOG_KEYS}]),
                                              sort_keys=True))
    res = {}
    for exp, M in by_exp.items():
        cfgs = sorted({c for d in M.values() for c in d})
        mism = [k for k, d in M.items() if len(set(d.values())) != 1 or set(d) != set(cfgs)]
        res[exp] = dict(missions=len(M), configurations=cfgs, mismatched=len(mism),
                        controller_constant=all(len(ctrl_of[(exp, c)]) == 1 for c in cfgs))
    stems = [str(H.OUT / j[0] / H.stem(j[1], j[2], j[3], j[4], j[5], j[8])) for j in jobs]
    res["output_files_unique"] = len(set(stems)) == len(stems)
    res["ok"] = all(v["mismatched"] == 0 and v["controller_constant"] for k, v in res.items() if isinstance(v, dict)) and res["output_files_unique"]
    return res


def j_seeds():
    return set(CORE_SEEDS) | set(SUB_SEEDS) | set(GRASP_SEEDS)


def check_seeds():
    import addk_design as KD                              # exact K seeds from K's frozen design (J-A1, J6 / seed-range check)
    K = {m["seed"] for m in KD.missions()}
    assert K == set(range(24000, 24800)), "K seeds are not exactly 24000-24799"
    K_OLD = set(range(24000, 25020))                      # superseded draft range (secondary sets once planned on 24800-25019)
    REP = set(range(360, 400)) | set(range(1100, 1120))
    flown, nfiles = Counter(), 0
    pat = re.compile(r"seed(\d+)\.npz$")
    for dp, _, fs in os.walk(LOCAL / "paper"):
        for f in fs:
            m = pat.search(f)
            if m:
                flown[int(m.group(1))] += 1
                nfiles += 1
    aqb = sorted({int(m.group(1)) for d in (LOCAL / "adaptivequadbench").glob("results*") for p in d.iterdir()
                  for m in [re.search(r"_s(\d+)", p.name)] if m})
    J = j_seeds()
    addj_exists = (H.OUT / "addj").exists()
    return dict(j_seeds=f"{min(CORE_SEEDS)}-{max(CORE_SEEDS)}, {min(GRASP_SEEDS)}-{max(GRASP_SEEDS)}", overlap_K=sorted(J & K), overlap_K_old_superset=sorted(J & K_OLD), k_seed_range=f"{min(K)}-{max(K)} ({len(K)} seeds)",
                overlap_replication=sorted(J & REP), overlap_flown=sorted(J & set(flown)), npz_scanned=nfiles,
                distinct_flown_seeds=len(flown), aqb_seeds_flown=aqb, aqb_2026_flown=2026 in aqb, addj_folder_exists=addj_exists,
                ok=not (J & K_OLD) and not (J & REP) and not (J & set(flown)) and 2026 not in aqb and not addj_exists)


def check_clusters(jobs):
    """Which missions share a wind realisation (harness.flight_seed(traj, load key, seed) seeds the gusts, sensor noise and torque
    phases; the gust level only scales the same realisation; a steady crosswind is added to the same stream)."""
    out = {}
    for exp in ("addj/core", "addj/subsets"):
        J = [j for j in jobs if j[0] == exp and j[1] == "ours"]
        real = defaultdict(list)
        for j in J:
            real[H.flight_seed(j[2], j[3], j[4])].append(j)
        seeds_per_real = {k: {j[4] for j in v} for k, v in real.items()}
        out[exp] = dict(missions_per_config=len(J), realisations=len(real), missions_per_realisation=sorted(Counter(len(v) for v in real.values()).items()),
                        realisation_within_one_seed=all(len(s) == 1 for s in seeds_per_real.values()),
                        seed_clusters=len({j[4] for j in J}))
    G = [j for j in jobs if j[0].startswith("addj/grasp_final_")]
    real = defaultdict(set)
    for j in G:
        real[H.flight_seed(j[2], j[3], j[4])].add(j[4])
    out["addj/grasp_final"] = dict(missions=len(G), realisations=len(real), realisation_within_one_seed=all(len(s) == 1 for s in real.values()),
                                   seed_clusters=len({j[4] for j in G}))
    out["ok"] = all(v["realisation_within_one_seed"] for v in out.values() if isinstance(v, dict))
    return out


def check_files():
    return {"config.json": _sha_blob("Code/paper/config.json"), "damping_factorial_setting.json": _sha_blob("Plots/benchmark/damping_factorial_setting.json"),
            "nmpc_track_setting.json (local, H.OUT)": _sha_file(H.OUT / "nmpc_track_setting.json"),
            "addendum_J_repro_aerial_contact.json": _sha_blob(REPRO), "repro_registered": REPRO_SHA,
            "repro_ok": _sha_blob(REPRO) == REPRO_SHA,
            "harness.py": _sha_blob("Code/paper/harness.py"), "experiments.py": _sha_blob("Code/paper/experiments.py"),
            "grasp_ml.py": _sha_blob("Code/paper/grasp_ml.py"), "head": _git("rev-parse", "HEAD").decode().strip()}


# ------------------------------------------------------------------ AdaptiveQuadBench seed 2026 (J3; not run here)
AQB_CTRLS = ("geo", "geo-a", "l1geo", "indi-a", "xadap", "mpc", "l1mpc", "ours_v1", "ours_v4")


def aqb_config():
    import importlib.util
    spec = importlib.util.spec_from_file_location("_aqb_consts", HERE / "aqb_eval.py")
    src = (HERE / "aqb_eval.py").read_text()
    consts = {}
    for name in ("EXPS", "TRAJS", "N_TRIALS", "W2F_TRIALS"):
        m = re.search(rf"^{name} = (.+)$", src, re.M)
        consts[name] = m.group(1).strip()
    m = re.search(r"^W2F = (\{.*?\})\n", src, re.M | re.S)
    consts["W2F"] = " ".join(m.group(1).split())
    aqb_dir = LOCAL / "adaptivequadbench" / "AdaptiveQuadBench"
    commits = {}
    for k, d in (("AdaptiveQuadBench", aqb_dir), ("rotorpy", aqb_dir / "rotorpy")):
        try:
            commits[k] = subprocess.check_output(["git", "-C", str(d), "rev-parse", "HEAD"]).decode().strip()
        except Exception as e:                            # noqa: BLE001
            commits[k] = f"unavailable ({e.__class__.__name__})"
    files = {f: _sha_blob(f"Code/paper/{f}") for f in ("aqb_eval.py", "aqb_ours.py", "aqb_original.py")}
    ours_frozen = _sha_blob("Code/paper/aqb_ours.py") == _sha_blob("Code/paper/aqb_ours.py", FROZEN)
    v = "../Capstone_local_files/adaptivequadbench/venv/Scripts/python.exe"
    win = [c for c in AQB_CTRLS if c not in ("mpc", "l1mpc")]
    cmds = [f"{v} Code/paper/aqb_eval.py cells --seed 2026 --workers 12 --ctrls {' '.join(win)}",
            f"{v} Code/paper/aqb_eval.py when2fail --seed 2026 --workers 12 --ctrls {' '.join(win)}",
            f"{v} Code/paper/aqb_eval.py delay --seed 2026 --ctrls {' '.join(win)}",
            "WSL (wsl_env.sh, AQB_ROOT=~/aqb_wsl/AdaptiveQuadBench, AQB_OUT=<local>/adaptivequadbench/results): "
            "python Code/paper/aqb_eval.py cells --seed 2026 --workers 12 --ctrls mpc l1mpc",
            "WSL: python Code/paper/aqb_eval.py when2fail --seed 2026 --workers 12 --ctrls mpc l1mpc",
            "WSL: python Code/paper/aqb_eval.py delay --seed 2026 --ctrls mpc l1mpc",
            f"{v} Code/paper/aqb_eval.py report --seed 2026"]
    conf = dict(seed=2026, controllers=list(AQB_CTRLS), cells=21, consts=consts, commits=commits, files=files)
    h = hashlib.sha256(json.dumps(conf, sort_keys=True).encode()).hexdigest()
    rep_src = src[src.index("def report("):src.index("def report(") + 3000]
    issues = []
    if "all(R[(c, e, t)] is not None" in rep_src:
        issues.append("aqb_eval.report() keeps only controllers with all 21 cell files, so ours_v5 (not flown in J) drops out of the "
                      "seed-2026 tables automatically.")
    issues.append("The stored WSL scripts call /mnt/c/Users/Yami/Downloads/Capstone/Code/paper/aqb_eval.py (the main checkout): J must be "
                  "launched from a checkout at the J commit.")
    issues.append("The original Addendum H run used --workers 16; under the balanced profile pool_run caps workers at the shared budget "
                  "(14), and 12 is used here. Trials are seeded by index, so the worker count does not change results.")
    return dict(config=conf, config_sha256=h, ours_aqb_port_unchanged_since_frozen=ours_frozen, commands=cmds, cells_s2026_exists=(
        LOCAL / "adaptivequadbench" / "results" / "cells_s2026").exists(), notes=issues)


# ------------------------------------------------------------------ compute estimate
SEC_PER_FLIGHT = {"default": 17.5, "nmpc": 21.0, "grasp": 6.0}      # per worker, from envelope/m1 (1400 flights, 6 workers, 1.13 h)


def compute_estimate(jobs, workers=12):
    t = 0.0
    n = Counter()
    for j in jobs:
        k = "grasp" if j[0].startswith("addj/grasp_final_") else ("nmpc" if j[1] == "nmpc" else "default")
        t += SEC_PER_FLIGHT[k]
        n[k] += 1
    h = t / workers / 3600
    return dict(flights=dict(n), total_flights=sum(n.values()), mujoco_hours_on_workers=round(h, 2), workers=workers,
                aqb_hours=1.5, total_hours=round(h + 1.5, 1), range_hours=(round(0.8 * h + 1.5, 1), round(1.4 * h + 1.5, 1)),
                basis="envelope/m1: 1400 flights in 1.13 h on 6 workers = 17.5 s per flight-worker; NMPC tracking blocks about 20 % "
                      "slower; grasp flights stop at 6.2 s (about one third). Range x0.8-x1.4 for contention at 12 workers.")


def main():
    jobs = build_jobs()
    hsh, n = job_hash(jobs)
    parts = {p: job_hash(build_jobs(p)) for p in ("core", "subsets", "grasp")}
    global NMPC_B_ZETA
    keep = NMPC_B_ZETA
    NMPC_B_ZETA = "factorial" if keep == "setting" else "setting"
    alt_hash = job_hash(build_jobs())[0]
    NMPC_B_ZETA = keep
    res = dict(job_list_sha256=hsh, n_jobs=n, nmpc_b_zeta=NMPC_B_ZETA, alt_job_list_sha256_other_nmpc_b_zeta=alt_hash,
               parts={k: dict(sha256=v[0], n=v[1]) for k, v in parts.items()},
               counts=dict(Counter(j[0] for j in jobs)), configs={k: dict(method=m, params=_canon(p), pert=_canon(cp)) for k, (m, p, cp) in configs().items()},
               manifest=check_manifest(jobs), matching=check_matching(jobs), seeds=check_seeds(), clusters=check_clusters(jobs),
               files=check_files(), aqb=aqb_config(), compute=compute_estimate(jobs),
               interpretations=[dict(id=a, item=b, text=c) for a, b, c in INTERPRETATIONS])
    res["all_checks_ok"] = all(res[k]["ok"] for k in ("manifest", "matching", "seeds", "clusters")) and res["files"]["repro_ok"]
    PLOTS.mkdir(parents=True, exist_ok=True)
    (PLOTS / "addendum_J_design_check.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: res[k] for k in ("job_list_sha256", "n_jobs", "counts", "all_checks_ok")}, indent=1))
    for k in ("manifest", "matching", "seeds", "clusters"):
        print(k, json.dumps(res[k], default=str)[:600])
    return res


if __name__ == "__main__":
    main()
# Cups_Y1106
