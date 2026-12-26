"""Addendum K frozen runner (section K10). It flies NOTHING without the explicit --launch flag.

    <aerial-contact python> Code/paper/addk_run.py                       # checks only: interpreter, profile, job-list hash, manifests
    <aerial-contact python> Code/paper/addk_run.py --launch [--workers 12]          # registered core (14,120 jobs), then the K5 gates
    <aerial-contact python> Code/paper/addk_run.py --launch --whgov                 # K9 optional set (1600 jobs; separate approval)
    <aerial-contact python> Code/paper/addk_run.py --launch --gates-only            # re-run the K5 gates on a finished run
    <aerial-contact python> Code/paper/addk_run.py --launch --whgov-sanity          # K9.2: four replica sanity flights (2 governor off, 2 governor on), DEVELOPMENT seeds

Before anything flies, it aborts unless:
- the interpreter is the archive venv (MuJoCo 3.16.0);
- the compute profile is 'balanced';
- the rebuilt job list hashes to the registered SHA-256 (core, or the K9 set);
- every V4 job is the canonical V4 (envelope_dev.canonical_ok), and every K9 job passes v4i_manifest.verify.

Flights run only through harness.run_jobs (shared token budget, below-normal priority). After the run, the K5 validity gates are
checked and written to Plots/envelope/addendum_K_gates.json; addk_analysis.py refuses to read results unless every gate passed:
  G1 every job file exists and is readable;
  G2 every V4 file is the canonical V4, every K9 file carries the frozen wh_gov hook;
  G3 within every matched mission the logged true wind is identical for all configurations (over the common flown time);
  G4 two flights, drawn with a fixed generator, re-fly bit-identically (into a scratch folder; the archive is not touched).
"""
import argparse
import json
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import addk_design as KD  # noqa: E402
import envelope_dev as D  # noqa: E402
import harness as H  # noqa: E402
import specialised_dev as SP  # noqa: E402

GATES = H.ROOT / "Plots" / "envelope" / "addendum_K_gates.json"
WIND_COL = 10                                     # harness log column: horizontal true-wind magnitude
G4_SEED = 20261204                                # fixed generator for the two re-fly checks


def path_of(j):
    return H.OUT / j[0] / f"{H.stem(j[1], j[2], j[3], j[4], j[5], j[8])}.npz"


def preflight(whgov):
    import mujoco
    import compute_profile as CP
    problems = []
    if mujoco.__version__ != "3.16.0":
        problems.append(f"MuJoCo {mujoco.__version__} (K10 requires 3.16.0)")
    if "aerial-contact" not in sys.executable.replace("\\", "/"):
        problems.append(f"interpreter {sys.executable} is not the aerial-contact venv")
    if CP.profile() != "balanced":
        problems.append(f"compute profile {CP.profile()} (K10 requires balanced)")
    specs = SP.eval_specs()
    if whgov:
        jobs = KD.whgov_jobs(specs)
        h, want = KD.list_hash(jobs), KD.REGISTERED_WHGOV_SHA256
        for j in jobs:
            KD.verify_whgov(j)
    else:
        jobs = KD.core_jobs(specs)
        h, want = KD.list_hash(jobs), KD.REGISTERED_CORE_SHA256
        for j in jobs:
            if j[8].startswith(SP._tag("V4") + "_"):
                assert D.canonical_ok(j[6], j[7]), j
    if h != want:
        problems.append(f"job-list SHA-256 {h} != registered {want}")
    if problems:
        sys.exit("ABORT, nothing flown:\n- " + "\n- ".join(problems))
    return jobs, h


def mission_key(j):
    return (j[0], j[2], j[3], j[4], j[5], json.dumps({k: j[7].get(k) for k in KD.MISSION_FIELDS}, sort_keys=True, default=float))


def gates(jobs, label):
    out = dict(label=label, n_jobs=len(jobs))
    missing = [str(path_of(j)) for j in jobs if not path_of(j).exists()]
    logs, bad = {}, []                                # keyed by job index (jobs hold dicts, so they are not hashable)
    for i, j in enumerate(jobs):
        f = path_of(j)
        if not f.exists():
            continue
        try:
            with np.load(f, allow_pickle=False) as z:
                logs[i] = z["log"].astype(float)
                pert = json.loads(str(z["pert"]))
                par = json.loads(str(z["params"]))
        except Exception as e:  # noqa: BLE001
            bad.append(f"{f}: {e}")
            continue
        if j[8].startswith(SP._tag("V4") + "_") and not D.canonical_ok(par, pert):
            bad.append(f"{f}: not the canonical V4")
        if "_V4whgov_" in j[8] and pert.get("v4i") != KD.WH_GOV:
            bad.append(f"{f}: wh_gov hook differs")
    out["G1_files"] = dict(missing=len(missing), unreadable=len([b for b in bad if "canonical" not in b and "hook" not in b]), examples=missing[:5])
    out["G2_manifest"] = dict(problems=[b for b in bad if "canonical" in b or "hook" in b][:20])
    by = defaultdict(list)
    for i, j in enumerate(jobs):
        if i in logs:
            by[mission_key(j)].append(i)
    wind_bad = []
    for mk, ix in by.items():
        ref = logs[ix[0]]
        for i in ix[1:]:
            L = logs[i]
            n = min(len(ref), len(L))
            if n and not np.array_equal(ref[:n, WIND_COL], L[:n, WIND_COL]):
                wind_bad.append(f"{mk[:5]} {jobs[ix[0]][8]} vs {jobs[i][8]}")
    for i, j in enumerate(jobs):                      # K9 set: also against the canonical-V4 core flight of the same mission
        if "_V4whgov_" in j[8] and i in logs:
            v = path_of(j[:8] + (j[8].replace("_V4whgov_", "_V4_", 1),))
            if v.exists():
                with np.load(v, allow_pickle=False) as z:
                    R = z["log"].astype(float)
                n = min(len(R), len(logs[i]))
                if n and not np.array_equal(R[:n, WIND_COL], logs[i][:n, WIND_COL]):
                    wind_bad.append(f"{j[8]} vs canonical V4 {v.name}")
            else:
                wind_bad.append(f"{j[8]}: canonical V4 core flight missing")
    out["G3_wind"] = dict(missions=len(by), mismatches=len(wind_bad), examples=wind_bad[:5])
    if not missing and not bad:
        rg = np.random.default_rng(G4_SEED)
        res = []
        for i in rg.choice(len(jobs), 2, replace=False):
            j = jobs[int(i)]
            r = H.fly(j[1], j[2], j[3], j[4], j[5], j[6], j[7])
            res.append(dict(job=j[8], seed=j[4], traj=j[2], identical=bool(np.array_equal(np.asarray(r["log"], float), logs[int(i)], equal_nan=True))))
        out["G4_refly"] = res
    else:
        out["G4_refly"] = "not run (G1 / G2 failed)"
    out["all_passed"] = bool(not missing and not bad and not wind_bad and isinstance(out["G4_refly"], list)
                             and all(r["identical"] for r in out["G4_refly"]))
    return out


def whgov_sanity():
    """K9.2: the replica hook at default options must reproduce two stored canonical-V4 DEVELOPMENT flights bit for bit
    (specialised benchmark, seed 350; no K seed)."""
    specs = SP.eval_specs()
    m4, p4, base = specs["V4"]
    res = []
    for tr, w, ms in (("line", 2.0, 0.3), ("zigzag", 3.0, 0.4)):
        f = H.OUT / "special/eval" / f"{H.stem(m4, tr, D.MKEY[ms], 350, w, f'{SP._tag("V4")}_m{int(round(ms * 1000))}')}.npz"
        with np.load(f, allow_pickle=False) as z:
            ref = z["log"].astype(float)
        pert = dict(base, parcel_mass=ms, v4p_log=True)
        pert.pop("wind_heading")
        pert["v4i"] = dict(wind_heading_r={})                    # replica at default options (no governor)
        r = H.fly(m4, tr, D.MKEY[ms], 350, w, p4, pert)
        res.append(dict(check="disabled (replica, no governor) vs stored canonical V4", flight=f.name,
                        identical=bool(np.array_equal(np.asarray(r["log"], float), ref, equal_nan=True))))
    # Enabled behaviour (added Nov 30 on the user's instruction): the frozen hook WITH the 60 deg governor must reproduce two archived
    # wh_gov flights of the development replication (v4i_ac/hrep; development seeds 360 / 361, gusts x2, nominal; flown with the
    # logging-only instrumentation, which does not change the flight). Re-flown without instrumentation, exactly as in K9.
    import v4i_common as VC
    for tr, l, sd in (("line", 0.3, 360), ("zigzag", 0.4, 361)):
        f = VC.path_of("v4i_ac/hrep", "whgov", "nominal", tr, l, sd)
        with np.load(f, allow_pickle=False) as z:
            ref = z["log"].astype(float)
        r = VC.fly_env("nominal", tr, l, sd, v4i=dict(KD.WH_GOV))
        res.append(dict(check="enabled (60 deg governor) vs archived replication wh_gov", flight=f.name,
                        identical=bool(np.array_equal(np.asarray(r["log"], float), ref, equal_nan=True))))
    return res


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--launch", action="store_true", help="required for anything that flies")
    a.add_argument("--workers", type=int, default=12)
    a.add_argument("--whgov", action="store_true", help="the K9 optional set instead of the core (separate approval)")
    a.add_argument("--gates-only", action="store_true")
    a.add_argument("--whgov-sanity", action="store_true", help="K9.2 replica sanity flights on development seeds")
    o = a.parse_args()
    jobs, h = preflight(o.whgov)
    have = sum(path_of(j).exists() for j in jobs)
    label = "addk_whgov" if o.whgov else "addk_core"
    print(f"{label}: {len(jobs)} jobs, SHA-256 {h} (registered), {have} already flown; checks passed")
    if not o.launch:
        print("Refusing to fly: pass --launch (only after K is registered and the user has approved the launch).")
        return
    if o.whgov_sanity:
        import compute_profile as CP
        CP.limit_threads()
        with CP.token():                              # one shared CPU token for the four sequential sanity flights
            r = whgov_sanity()
        print(json.dumps(r, indent=1))
        (H.ROOT / "Plots" / "envelope" / "addendum_K9_sanity.json").write_text(json.dumps(r, indent=1), encoding="utf-8")
        sys.exit(0 if all(x["identical"] for x in r) else "replica sanity FAILED")
    if not o.gates_only:
        H.run_jobs(jobs, o.workers, label)
    g = gates(jobs, label)
    g["job_list_sha256"] = h
    old = json.loads(GATES.read_text()) if GATES.exists() else {}
    old[label] = g
    old["all_passed"] = bool(old.get("addk_core", {}).get("all_passed")) and all(v.get("all_passed") for k, v in old.items() if isinstance(v, dict))
    GATES.write_text(json.dumps(old, indent=1, default=str), encoding="utf-8")
    print(json.dumps(g, indent=1, default=str))


if __name__ == "__main__":
    main()
# Cups_Y1106
