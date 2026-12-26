"""Addendum K: build the job list and verify the matched-mission design. NO FLIGHT is run.

    python Code/paper/addk_design.py            # writes Plots/envelope/addendum_K_design_check.md / .json

Checks (every one is an assertion; the script stops on the first failure):
  1. seeds: every K seed lies in 24000-24799, and none is in a reserved range or in any seed flown so far (all flight files on disk
     under Capstone_local_files are scanned) or planned elsewhere;
  2. pairing: within a matched mission every configuration gets the identical path, load key, seed, gust level, parcel mass and
     disturbance / offset settings; only the controller's own parameters and mission layer differ;
  3. stream independence: every random stream of a flight is seeded from its flight seed F = harness.flight_seed(path, load key, seed)
     plus a fixed offset (0 robot + wind, +1 sensors, +3 bench calibration, +555 offset angle, +777 torque disturbance, +991 motor
     errors); one stream (the random arm motion of LoadEnv) is seeded from the raw seed. The script lists the streams of every primary
     mission and asserts that no two matched missions share a stream seed;
  4. instrumented construction (no stepping): for sampled missions of every configuration the environment is built and perturbed with
     numpy.random.default_rng wrapped, recording every stream seed actually requested. It asserts that the requested seeds are exactly
     the expected ones, identical across configurations of one mission, that the raw-seed arm motion is replaced before the flight
     (so it never acts), and that the velocity-noise stream with the constant seed 0 is inactive (noise 0).
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import envelope_dev as D  # noqa: E402
import harness as H  # noqa: E402
import specialised_dev as SP  # noqa: E402

LEVELS = (1.5, 2.0, 2.5, 3.0)                    # primary gust levels
MASSES = D.MASSES                                # 0.20 ... 0.40 kg
REPS = 40                                        # replicates per (level, mass) cell, primary
SEED0, SEED_END = 24000, 24799
CORE = ("V4", "L1 (tuned)", "NMPC + DOB (tuned) + prior03_w")
OFFSETS = {"robot+wind": 0, "sensors": 1, "calibration": 3, "calibration arm motion 2": 10, "offset angle": 555, "torque disturbance": 777,
           "motor errors": 991}
RESERVED = {"Addendum J MuJoCo": range(1600, 1640), "AdaptiveQuadBench": [2026], "MuJoCo held-out 23000-23029": range(23000, 23030),
            "MuJoCo held-out 1300-1319": range(1300, 1320), "MuJoCo held-out 1400-1439": range(1400, 1440),
            "grasp 4000-4009": range(4000, 4010), "heading replication (planned) 360-399": range(360, 400),
            "heading replication (planned) 1100-1119": range(1100, 1120)}
OUT_MD = D.PLOTS / "addendum_K_design_check.md"


def cell(li, mi):
    return li * len(MASSES) + mi


def seed_primary(li, mi, rep):
    return SEED0 + REPS * cell(li, mi) + rep


def missions():
    """Matched missions per set: dict(set, key, traj, load, seed, wind, mass, cond)."""
    out = []
    for li, w in enumerate(LEVELS):
        for mi, ms in enumerate(MASSES):
            for rep in range(REPS):
                for tr in D.TRAJS:
                    out.append(dict(set="primary", traj=tr, load=D.MKEY[ms], seed=seed_primary(li, mi, rep), wind=w, mass=ms, cond="none",
                                    secondary_configs=rep < REPS // 2))
    for mi, ms in enumerate(MASSES):                         # S-x1: the x1.5 cell's replicates 0-19 at gust level x1
        for rep in range(20):
            for tr in D.TRAJS:
                out.append(dict(set="S-x1", traj=tr, load=D.MKEY[ms], seed=seed_primary(0, mi, rep), wind=1.0, mass=ms, cond="none"))
    for ms in (0.2, 0.3, 0.4):                               # S-dist: the x2 cell's 40 seeds, 10 per condition
        mi = MASSES.index(ms)
        for ci, cn in enumerate(D.M2_CONDS):
            for rep in range(10):
                for tr in D.TRAJS:
                    out.append(dict(set="S-dist", traj=tr, load=ms, seed=seed_primary(1, mi, 10 * ci + rep), wind=2.0, mass=ms, cond=cn))
    return out


def configs_for(m):
    specs = SP.eval_specs()
    if m["set"] == "primary":
        return list(specs) if m["secondary_configs"] else list(CORE)
    if m["set"] == "S-x1":
        return list(specs)
    return list(CORE)


def job(name, m, specs):
    meth, p, base = specs[name]
    pert = dict(base, v4p_log=True)
    if m["cond"] == "none":
        pert["parcel_mass"] = m["mass"]
    else:
        pert.update(D.M2_CONDS[m["cond"]](D._angle(m["seed"], m["traj"], m["load"])))
    tag = f"{SP._tag(name)}_{m['set'].replace('-', '')}_{m['cond']}_m{int(round(m['mass'] * 1000))}"
    return ("addk/" + m["set"], meth, m["traj"], m["load"], m["seed"], m["wind"], p, pert, tag)


MISSION_FIELDS = ("parcel_mass", "payload_com", "steady", "torque_dist", "motor_err")
REGISTERED_CORE_SHA256 = "13f8694fb9eb417d37df395825b823ea671e942b50f1053854589766df601708"   # K2 / K10 (core, 14,120 jobs)
REGISTERED_WHGOV_SHA256 = "e652f00c6c8a4983acdafb80903d13bc47ccbbaa70036f7394b57e87c4d842cd"  # K9 optional set (1600 jobs)
WH_GOV = dict(wind_heading_r=dict(governor_deg=60.0))          # K9: replica wind-aware heading + 60 deg governor (v4i_hooks), frozen


def core_jobs(specs=None):
    """The registered core job list (14,120 jobs)."""
    specs = specs or SP.eval_specs()
    return [job(name, m, specs) for m in missions() for name in configs_for(m)]


def whgov_jobs(specs=None):
    """K9 optional set (separate hash, not in the core): V4 + wh_gov on the 1600 primary matched missions. The canonical V4 job of
    each mission with harness 'wind_heading' replaced by the replica hook 'wind_heading_r' with the 60 deg governor."""
    specs = specs or SP.eval_specs()
    out = []
    for m in missions():
        if m["set"] != "primary":
            continue
        j = list(job("V4", m, specs))
        pert = dict(j[7])
        pert.pop("wind_heading")
        pert["v4i"] = dict(WH_GOV)
        j[7], j[8] = pert, j[8].replace(SP._tag("V4"), "_V4whgov", 1)
        out.append(tuple(j))
    return out


def list_hash(jobs):
    import hashlib
    canon = sorted(json.dumps(list(j), sort_keys=True, default=float) for j in jobs)
    return hashlib.sha256("\n".join(canon).encode()).hexdigest()


def verify_whgov(j):
    """The manifest difference of K9.2: v4i_manifest.verify accepts exactly canonical V4 with wind_heading replaced by the replica."""
    import v4i_manifest as MF
    pert = {k: v for k, v in j[7].items() if k != "v4p_log"}      # logging key (default-off hook), not a controller setting
    assert pert["v4i"] == WH_GOV and "wind_heading" not in pert
    MF.verify(pert, j[1], j[6], label="K9 wh_gov")


def disk_seeds():
    pat = re.compile(r"seed(\d+)\.npz$")
    seen = set()
    for f in H.OUT.rglob("*.npz"):
        mm = pat.search(f.name)
        if mm:
            seen.add(int(mm.group(1)))
    return seen


def streams(m):
    F = H.flight_seed(m["traj"], m["load"], m["seed"])
    return {k: F + o for k, o in OFFSETS.items()}, F


def instrumented(name, m, specs):
    """Build and perturb one environment (no physics step) and record every default_rng seed requested."""
    rec = []
    orig = np.random.default_rng

    def wrapped(seed=None, *a, **k):
        rec.append(None if seed is None else int(seed))
        return orig(seed, *a, **k)

    j = job(name, m, specs)
    np.random.default_rng = wrapped
    try:
        H._restore_globals()
        env = H.METHODS[j[1]](j[2], j[3], j[4], j[5], j[6])
        H.apply_perturbation(env, j[7], H.flight_seed(j[2], j[3], j[4]))
    finally:
        np.random.default_rng = orig
    arm = type(getattr(env, "arm_motion", None)).__name__
    inner = getattr(getattr(env, "arm_motion", None), "inner", None)      # ArmSchedule (prior03_w) wraps the reach posture
    return rec, arm, float(getattr(env, "noise", 0.0)), type(inner).__name__ if inner is not None else None


def main():
    specs = SP.eval_specs()
    ms = missions()
    md = ["# Addendum K design check (no flight run)", "", f"Script `Code/paper/addk_design.py`; all assertions passed when this file was written.", ""]
    res = {}

    # 1. seeds
    ks = sorted({m["seed"] for m in ms})
    assert ks[0] >= SEED0 and ks[-1] <= SEED_END, (ks[0], ks[-1])
    prim = sorted({m["seed"] for m in ms if m["set"] == "primary"})
    assert len(prim) == 800 and prim == list(range(SEED0, SEED_END + 1))
    for lab, rg in RESERVED.items():
        assert not set(rg) & set(ks), lab
    used = disk_seeds()
    clash = sorted(set(ks) & used)
    assert not clash, clash[:5]
    dev = sorted(s for s in used if s < 20000)
    res["seeds"] = dict(k_range=[ks[0], ks[-1]], n_primary=len(prim), disk_seeds=len(used), disk_max=max(used), clash=clash)
    md += ["## 1. Seeds", "",
           f"- K uses seeds {ks[0]}-{ks[-1]} only: the 800 primary seeds are each used by exactly one (gust level x mass) cell "
           f"(seed = 24000 + 40 x cell + replicate); S-x1 and S-dist reuse primary seeds (see 3).",
           f"- No overlap with any reserved or planned range: " + "; ".join(RESERVED) + ".",
           f"- No overlap with any seed flown so far: {len(used)} distinct seeds appear in flight-file names under "
           f"`Capstone_local_files/paper` (development seeds {dev[0]}-{dev[-1]} and others, maximum {max(used)}); none is in 24000-24799.", ""]

    # 2. pairing
    by = defaultdict(list)
    for m in ms:
        for name in configs_for(m):
            j = job(name, m, specs)
            if name == "V4":
                assert D.canonical_ok(j[6], j[7]), ("V4 job is not the canonical V4", m)
            mk = (m["set"], m["traj"], m["load"], m["seed"], m["wind"], m["cond"])
            by[mk].append((name, j))
    n_jobs = sum(len(v) for v in by.values())
    for mk, lst in by.items():
        ref = None
        for name, j in lst:
            sig = (j[2], j[3], j[4], j[5], json.dumps({k: j[7].get(k) for k in MISSION_FIELDS}, sort_keys=True, default=float))
            ref = ref or sig
            assert sig == ref, (mk, name)
        if mk[0] == "primary":
            assert {n for n, _ in lst} >= set(CORE)
    job_hash = list_hash([j for v in by.values() for _, j in v])
    assert job_hash == list_hash(core_jobs(specs)) == REGISTERED_CORE_SHA256, job_hash
    res["job_list_sha256"] = job_hash
    wj = whgov_jobs(specs)
    v4_by = {(j[2], j[3], j[4], j[5]): j for v in by.values() for n, j in v if n == "V4" and j[0] == "addk/primary"}
    assert len(wj) == 1600 == len(v4_by)
    for j in wj:
        verify_whgov(j)
        r = v4_by[(j[2], j[3], j[4], j[5])]
        assert {k: j[7].get(k) for k in MISSION_FIELDS} == {k: r[7].get(k) for k in MISSION_FIELDS} and j[6] == r[6]
    assert len({j[8] + f"_{j[2]}_{j[3]}_{j[4]}_{j[5]}" for j in wj}) == 1600
    wh_hash = list_hash(wj)
    assert wh_hash == REGISTERED_WHGOV_SHA256, wh_hash
    res["whgov_job_list_sha256"] = wh_hash
    tags = [j[8] + f"_{j[2]}_{j[3]}_{j[4]}_{j[5]}" for v in by.values() for _, j in v]
    assert len(tags) == len(set(tags)), "two jobs would write the same file"
    per_set = defaultdict(int)
    for mk, lst in by.items():
        per_set[mk[0]] += len(lst)
    res["jobs"] = dict(total=n_jobs, **per_set)
    md += ["## 2. Matched missions", "",
           "- Within every matched mission all configurations have the identical path, load key, seed, gust level, parcel mass and "
           "disturbance / offset settings (`" + "`, `".join(MISSION_FIELDS) + "`); only controller parameters and mission layer differ.",
           "- Every V4 job passes `envelope_dev.canonical_ok` (the canonical V4 of Addendum J, J1) with only mission keys added.",
           f"- Jobs: {n_jobs} in total: primary {per_set['primary']}, S-x1 {per_set['S-x1']}, S-dist {per_set['S-dist']}. "
           "Every job writes a distinct file.",
           f"- SHA-256 of the sorted job list (each job as JSON: output folder, method, path, load key, seed, gust level, controller "
           f"parameters, perturbation, tag): `{job_hash}` (equal to the registered core hash). The registered K is executed with exactly "
           "this list.",
           f"- **Optional set K9 (separate hash, not in the core):** V4 + wh_gov on the 1600 primary matched missions, 1600 jobs, SHA-256 "
           f"`{wh_hash}`. Each job is the canonical V4 job of its mission with harness `wind_heading` replaced by the replica hook "
           "`v4i: wind_heading_r (governor 60 deg)`; identical mission fields and controller parameters; every job passes "
           "`v4i_manifest.verify` (the K9.2 difference).", ""]

    # 3. stream independence
    owner = {}
    links = defaultdict(int)
    within = defaultdict(int)
    for m in ms:
        st, F = streams(m)
        mk = (m["set"], m["traj"], m["load"], m["seed"], m["wind"], m["cond"])
        for k, s in st.items():
            o = owner.get(s)
            if o is None:
                owner[s] = (mk, k)
            elif o[0] != mk:
                if o[1] != k:          # the only allowed reuse across purposes: line's calibration arm motion 2 = zigzag's robot + wind
                    pair = {o[1], k}
                    assert pair == {"robot+wind", "calibration arm motion 2"}, ("stream reused for another purpose", o, mk, k)
                    a, b = o[0], mk
                    assert a[2:4] == b[2:4] and {a[1], b[1]} == set(D.TRAJS), ("cross-purpose reuse outside a seed", a, b)
                    if a[0] == b[0] and a[4:] == b[4:]:
                        within[a[0]] += 1
                    else:
                        links[(a[0] + " (other path)", b[0])] += 1
                    continue
                assert o[0][0] != mk[0], ("two missions of one set share a stream", o[0], mk)
                links[(o[0][0], mk[0])] += 1
    prim_streams = [s for s, (mk, _) in owner.items() if mk[0] == "primary"]
    assert len(prim_streams) == len(set(prim_streams)) == 7 * 1600 - within["primary"]
    assert within["primary"] == 800, within
    raw = defaultdict(set)
    for m in ms:
        if m["set"] == "primary":
            raw[m["seed"]].add((m["traj"]))
    res["streams"] = dict(primary_missions=1600, primary_stream_seeds=len(prim_streams), within_seed_shared=dict(within),
                          cross_set_links={f"{a}->{b}": n for (a, b), n in links.items()})
    md += ["## 3. Random streams", "",
           "| Stream | Seed | Draws |", "|---|---|---|",
           "| robot + wind | F | body and link masses, motor time constants and gains, mixer, torque constant, CoM offset, then the OU gust "
           "sequence (scaled by the gust level) |",
           "| sensors | F + 1 | measurement noise and biases |", "| bench calibration | F + 3 | calibration reading noise and the first bench arm motion |",
           "| bench calibration, second arm motion | F + 10 | random arm poses of the calibration-weight phase (`calibrated_load.bench_calibrate`, seed + 7 x phase) |",
           "| offset angle | F + 555 | direction of the payload offset (S-dist offset / combined) |",
           "| torque disturbance | F + 777 | axes and frequency (S-dist torque / combined) |",
           "| motor errors | F + 991 | extra motor gain errors (S-dist combined) |",
           "| random arm motion | raw seed | replaced by the deterministic reach posture before the flight (checked in 4) |",
           "| velocity noise | constant 0 | inactive: noise level 0 (checked in 4) |", "",
           "F = 10000 x seed + 500 + 10 x path index + load-key index. Distinct seeds differ by >= 10000 - 14 in F and the largest offset "
           "is 991, so missions of different seeds share no stream. The two paths of one seed differ by 10 in F, which equals exactly one "
           "difference of offsets (10 - 0). Hence:",
           f"- the 1600 primary missions use {len(prim_streams)} distinct stream seeds; missions of different seeds share no stream;",
           "- **one residual link inside each seed:** the line mission's second bench-calibration arm motion (F_line + 10) draws from the "
           "same stream as the zigzag mission's robot + wind stream (F_zigzag = F_line + 10), for all 800 seeds. The draws serve "
           "different purposes (random calibration poses vs robot parameters and gusts), so the dependence is expected to be negligible, "
           "but it is real and cannot be removed without editing a core file. **The two paths of one seed are therefore treated as one "
           "cluster of two matched missions** (800 clusters) in every bootstrap; the analysis unit stays the matched mission (seed x path);",
           "- each S-x1 mission is the x1.5 primary mission of the same seed and path flown at gust level x1 (same robot, same gust "
           "shape, smaller amplitude); each S-dist mission is the x2 primary mission of the same seed and path with its disturbance "
           f"added. Cross-set links: {dict(res['streams']['cross_set_links'])}. They create no dependence inside any set; the envelope "
           "fits that pool S-x1 with the primary set cluster on the seed.", ""]

    # 4. instrumented construction
    sample = [m for m in ms if m["set"] == "primary" and m["seed"] in (SEED0, SEED0 + 40 * 13 + 7)]
    sample += [m for m in ms if m["set"] == "S-dist" and m["cond"] == "combined" and m["traj"] == "zigzag"][:1]
    rows4 = []
    for m in sample:
        st, F = streams(m)
        seen = None
        for name in configs_for(m):
            rec, arm, noise, inner = instrumented(name, m, specs)
            assert arm != "RandomArmMotion" and inner != "RandomArmMotion", (name, arm, inner)
            assert noise == 0.0, (name, noise)
            got = sorted(set(rec))
            allowed = set(st.values()) | {m["seed"], 0}
            assert set(got) <= allowed, (name, sorted(set(got) - allowed))
            assert F in got, (name, "robot + wind stream missing")
            seen = seen or got
            assert got == seen, (name, got, seen)
            rows4.append((m["set"], m["traj"], m["seed"], m["wind"], m["cond"], name, got, arm + (f" ({inner})" if inner else "")))
    res["instrumented"] = [dict(set=a, traj=b, seed=c, wind=d, cond=e, config=f, seeds=g, arm=h) for a, b, c, d, e, f, g, h in rows4]
    md += ["## 4. Instrumented construction (no physics step)", "",
           "Every `numpy.random.default_rng` seed requested while building and perturbing the environment:", "",
           "| Set | Path | Seed | Gust | Condition | Configurations | Stream seeds requested | Arm reference (wrapped) |", "|---|---|---|---|---|---|---|---|"]
    grp = defaultdict(list)
    for a, b, c, d, e, f, g, h in rows4:
        grp[(a, b, c, d, e, tuple(g), h)].append(f)
    for (a, b, c, d, e, g, h), names in grp.items():
        md.append(f"| {a} | {b} | {c} | x{d:g} | {e} | {len(names)} ({', '.join(names)}) | {', '.join(map(str, g))} | {h} |")
    md += ["", "Result: identical stream seeds for every configuration of a matched mission; only the expected seeds appear (F and its "
           "offsets, the raw seed for the discarded random arm motion, and 0 for the inactive velocity noise); the random arm motion is "
           "never the arm reference at take-off.", "", "<!-- Cups_Y1106 -->"]
    OUT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")
    OUT_MD.with_suffix(".json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
# Cups_Y1106
