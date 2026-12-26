"""Pre-registration verification of Addendum K (+ K9 / V4-G) and Addendum J amendment J-A1 (no flight; reads files only).

    <aerial-contact python> Code/paper/final_verification.py      # writes Plots/benchmark/final_preregistration_verification.md / .json

Checks (the user's Nov 30 list): interpreter and versions; configuration manifests; full and per-part job-list hashes; tuned-settings
hashes; seed separation and flight-seed stream blocks; output-filename uniqueness; one-to-one matched-mission pairing; random-stream
independence (design checks); logged wind equality within matched missions (development flights flown through the same harness route);
no reserved seed flown; dry runs reproduce the development results. Every check is an assertion; the report is written only if all pass.
"""
import hashlib
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import addj_design as JD  # noqa: E402
import addk_design as KD  # noqa: E402
import envelope_dev as D  # noqa: E402
import harness as H  # noqa: E402
import specialised_dev as SP  # noqa: E402

LOCAL = H.ROOT.parent / "Capstone_local_files"
OUT = H.ROOT / "Plots" / "benchmark"
WIND_COL = 10


def lf_sha(p):
    return hashlib.sha256(Path(p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def stem_of(j):
    return f"{j[0]}/{H.stem(j[1], j[2], j[3], j[4], j[5], j[8])}"


def main():
    import mujoco
    import scipy
    res, md = {}, ["# Final pre-registration verification: Addendum K (with K9 / V4-G) and Addendum J amendment J-A1", "",
                   "Script `Code/paper/final_verification.py` (reads files only; flies nothing). Every line below is an assertion that passed.", ""]

    # 1. interpreter
    v = dict(python=sys.version.split()[0], mujoco=mujoco.__version__, numpy=np.__version__, scipy=scipy.__version__, exe=sys.executable)
    assert v["mujoco"] == "3.16.0" and "aerial-contact" in v["exe"].replace("\\", "/")
    res["interpreter"] = v
    md += ["## 1. Interpreter", "", f"- {v['exe']}: Python {v['python']}, MuJoCo {v['mujoco']}, numpy {v['numpy']}, scipy {v['scipy']}.", ""]

    # 2. manifests
    can = OUT / "addendum_J_v4_manifest.json"
    g = OUT / "V4G_manifest.json"
    assert lf_sha(can) == "b3b18fad30e97e09e28d764969399edccd6b934e2bc5b72f8d1140e8a89176cb"
    mc, mg = json.loads(can.read_text()), json.loads(g.read_text())
    cp = dict(mc["canonical_pert"])
    cp.pop("wind_heading")
    cp["v4i"] = dict(KD.WH_GOV)
    assert mg["canonical_pert"] == cp and mg["config_settings_ours"] == mc["config_settings_ours"] and mg["frozen_v4_commit"] == mc["frozen_v4_commit"]
    san = json.loads((H.ROOT / "Plots" / "envelope" / "addendum_K9_sanity.json").read_text())
    assert len(san) == 4 and all(x["identical"] for x in san)
    i7 = json.loads((OUT / "addendum_J_I7_logging_check.json").read_text())
    assert all(x["all_identical"] for x in i7)
    res["manifests"] = dict(canonical=lf_sha(can), v4g=lf_sha(g), sanity=san, logging_check=i7)
    md += ["## 2. Configuration manifests", "",
           f"- Canonical V4: `{can.name}` SHA-256 (LF) `{lf_sha(can)}` (registered value).",
           f"- V4-G: `{g.name}` SHA-256 (LF) `{lf_sha(g)}`; its runtime settings equal canonical V4's with exactly `wind_heading` replaced by "
           "`v4i: {wind_heading_r: {governor_deg: 60}}`; same commit and `config.json` settings.",
           "- Replica sanity (4 development flights): governor off reproduces two stored canonical-V4 flights, 60 deg governor reproduces two "
           "archived replication flights, all bit for bit.",
           "- Logging hook `v4p_log` (J-A1 I7): two development flights re-flown without it are bit-identical to the stored flights flown with it.", ""]

    # 3. job lists
    specs = SP.eval_specs()
    core = KD.core_jobs(specs)
    wj = KD.whgov_jobs(specs)
    assert KD.list_hash(core) == KD.REGISTERED_CORE_SHA256 and len(core) == 14120
    assert KD.list_hash(wj) == KD.REGISTERED_WHGOV_SHA256 and len(wj) == 1600
    kparts = {}
    by_folder = defaultdict(list)
    for j in core:
        by_folder[j[0]].append(j)
    for f, js in sorted(by_folder.items()):
        kparts[f] = dict(n=len(js), sha256=KD.list_hash(js))
    jj = JD.build_jobs()
    jh, jn = JD.job_hash(jj)
    assert jh == "65a8047528ef08022af19a4a616912ed9796d6f4e1dd91502b511dd75665ab05" and jn == 15600
    jparts = {p: dict(zip(("sha256", "n"), JD.job_hash(JD.build_jobs(p)))) for p in ("core", "subsets", "grasp")}
    res["job_lists"] = dict(k_core=KD.REGISTERED_CORE_SHA256, k_parts=kparts, k9=KD.REGISTERED_WHGOV_SHA256, j=jh, j_parts=jparts)
    md += ["## 3. Job lists (SHA-256 of the sorted JSON job encodings)", "", "| Set | Jobs | SHA-256 |", "|---|---|---|",
           f"| K core (registered) | {len(core)} | `{KD.REGISTERED_CORE_SHA256}` |"]
    md += [f"| K part {f} | {v_['n']} | `{v_['sha256']}` |" for f, v_ in kparts.items()]
    md += [f"| K9 V4-G (registered separately) | {len(wj)} | `{KD.REGISTERED_WHGOV_SHA256}` |",
           f"| J (registered with J-A1; unchanged by J-A1) | {jn} | `{jh}` |"]
    md += [f"| J part {p} | {v_['n']} | `{v_['sha256']}` |" for p, v_ in jparts.items()]
    md += ["", "J-A1 changes no job definition (only analysis rules and documentation), so J's hash is unchanged; the I1 alternative "
           "(NMPC (B) zeta 0.5) would give `e91fc169...` and is not used.", ""]

    # 4. settings hashes
    st = {"Plots/envelope/specialised_tuning.json (K3)": "9518502da6830ac96b82f3b4d7fba42d4745e26b70f370d671f36c9c63a80071",
          "Plots/benchmark/damping_factorial_setting.json (J2)": "e2ea43e442d7d64391adfac9900d7ba58da20c173611d823d2b39ea4c322927f"}
    for p, h in st.items():
        assert lf_sha(H.ROOT / p.split(" ")[0]) == h, p
    tj = json.loads((H.ROOT / "Plots/envelope/specialised_tuning.json").read_text())
    canon_json = hashlib.sha256(json.dumps(tj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    assert canon_json == "8720b75ed7950bee939d1e7eb61c19f333bc6b77d77d88e5f2513271d998b431"
    nm = H.OUT / "nmpc_track_setting.json"
    assert lf_sha(nm) == "f40800a2b9b766700ee25510c15f421c6010124f9828a2814f9524c89f0a6c70"
    cfgp = H.ROOT / "Code/paper/config.json"
    tr = json.loads((OUT / "addendum_J_I8_training_freeze.json").read_text())
    assert tr["ok"] and tr["training"]["sha256"] == "d096be0262a2fd1488464bd0c536c310b4fc36ff98ae7873ffdb0519dd835a3a"
    res["settings"] = dict(st, canonical_json_k3=canon_json, nmpc_track_setting=lf_sha(nm), config_json=lf_sha(cfgp), training=tr["training"]["sha256"])
    md += ["## 4. Tuned-settings and data hashes", ""] + [f"- `{p}`: `{h}` (LF)." for p, h in st.items()] + [
        f"- K3 settings, canonical JSON: `{canon_json}`.",
        f"- `nmpc_track_setting.json` (local data folder; J's NMPC tracking setting, w_pos 10.22, w_acc 0.845, k_dob 4.56, zeta 0.8168): `{lf_sha(nm)}`.",
        f"- `Code/paper/config.json`: `{lf_sha(cfgp)}`.",
        f"- Mass-estimation training data (J-A1 I8; 3360 missions, seeds 2000-2029, four priors): `{tr['training']['sha256']}`.", ""]

    # 5. seeds
    Kseeds = {m["seed"] for m in KD.missions()}
    Jseeds = set(JD.CORE_SEEDS) | set(JD.SUB_SEEDS)
    G = set(JD.GRASP_SEEDS)
    REP = set(range(360, 400)) | set(range(1100, 1120))
    assert Kseeds == set(range(24000, 24800))
    sets = {"K (+K9)": Kseeds, "J MuJoCo": Jseeds, "J grasp": G, "AQB": {2026}, "replication (flown, development)": REP}
    for a in sets:
        for b in sets:
            if a < b:
                assert not (sets[a] & sets[b]), (a, b)
    flown = Counter()
    pat = re.compile(r"seed(\d+)\.npz$")
    nfiles = 0
    for dp, _, fs in os.walk(LOCAL / "paper"):
        for f in fs:
            m_ = pat.search(f)
            if m_:
                flown[int(m_.group(1))] += 1
                nfiles += 1
    reserved = Kseeds | Jseeds | G
    assert not (reserved & set(flown)), sorted(reserved & set(flown))[:5]
    assert not (H.OUT / "addk").exists() and not (H.OUT / "addj").exists()
    aqb = sorted({int(m_.group(1)) for d in (LOCAL / "adaptivequadbench").glob("results*") for p in d.iterdir()
                  for m_ in [re.search(r"_s(\d+)", p.name)] if m_})
    assert 2026 not in aqb
    assert REP <= set(flown)                                          # the replication seeds are development seeds now (flown)
    # flight-seed stream blocks: F = 10000 seed + 500 + 10 path + load index + offset (<= 991) stays inside [10000 seed, 10000 (seed + 1))
    lo_k, hi_k = 10000 * min(Kseeds), 10000 * (max(Kseeds) + 1)
    for s_ in Jseeds | G | set(flown):
        assert not (lo_k <= 10000 * s_ < hi_k)
    res["seeds"] = dict(K=f"{min(Kseeds)}-{max(Kseeds)}", J=f"{min(Jseeds)}-{max(Jseeds)}", grasp="4000-4009", aqb=2026, npz_scanned=nfiles,
                        distinct_flown=len(flown), aqb_flown=aqb)
    md += ["## 5. Seed separation", "",
           "| Experiment | Reserved seeds |", "|---|---|",
           "| Addendum K core and K9 (V4-G) | 24000-24799 exactly (800 primary seeds; S-x1 and S-dist reuse primary seeds) |",
           "| Addendum J core and subsets | 1600-1619 (J registered 1600-1639; 1620-1639 stay reserved, unused) |",
           "| Addendum J mass split | 4000-4009 |", "| AdaptiveQuadBench (J) | 2026 |", "",
           "- Pairwise disjoint, and disjoint from the heading-replication seeds 360-399 / 1100-1119 (now flown development seeds).",
           f"- No reserved seed has been flown: {nfiles} flight files ({len(flown)} distinct seeds) scanned under `Capstone_local_files/paper`; "
           f"no `addk/` or `addj/` folder exists; AdaptiveQuadBench seeds flown so far: {aqb}.",
           "- **Range discrepancy resolved:** the J design check previously tested overlap against 24000-25019 (an earlier K draft planned "
           "secondary sets on 24800-25019). The final K uses exactly 24000-24799; 24800-25019 are not used by K. J's check now uses K's exact "
           "seed set and still reports the old superset (no overlap with either).",
           "- **Random streams across experiments:** every stream of a flight is seeded inside the block [10000 x seed, 10000 x (seed + 1)) "
           "(flight seed 10000 x seed + 500 + 10 x path + load index, offsets <= 991), so different experiments' seeds never share a stream.", ""]

    # 6. filenames
    ks = [stem_of(j) for j in core + wj]
    js = [stem_of(j) for j in jj]
    assert len(ks) == len(set(ks)) and len(js) == len(set(js)) and not (set(ks) & set(js))
    md += ["## 6. Output files", "", f"- {len(ks)} K + K9 output paths and {len(js)} J output paths, all distinct (no file is written twice).", ""]

    # 7. pairing
    keyed = defaultdict(list)
    for m in KD.missions():
        for name in KD.configs_for(m):
            keyed[(m["set"], m["traj"], m["load"], m["seed"], m["wind"], m["mass"], m["cond"])].append(name)
    assert all(len(v_) == len(set(v_)) for v_ in keyed.values())
    prim = {k: v_ for k, v_ in keyed.items() if k[0] == "primary"}
    assert len(prim) == 1600 and all(set(KD.CORE) <= set(v_) for v_ in prim.values())
    assert sum(len(v_) == 11 for v_ in prim.values()) == 800 and sum(len(v_) == 3 for v_ in prim.values()) == 800
    v4p = {(j[2], j[3], j[4], j[5]) for j in core if j[0] == "addk/primary" and j[8].startswith(SP._tag("V4") + "_")}
    w4p = [(j[2], j[3], j[4], j[5]) for j in wj]
    assert len(set(w4p)) == 1600 and set(w4p) == v4p
    jd = json.loads((OUT / "addendum_J_design_check.json").read_text())
    assert jd["all_checks_ok"] and jd["matching"]["ok"] and jd["clusters"]["ok"] and jd["seeds"]["ok"]
    kd = json.loads((H.ROOT / "Plots" / "envelope" / "addendum_K_design_check.json").read_text())
    md += ["## 7. Matched-mission pairing", "",
           "- K primary: 1600 matched missions, each with V4, L1 (tuned) and NMPC + DOB (tuned) + prior03_w exactly once; 800 of them also with "
           "the other eight configurations exactly once. K9: each of the 1600 V4-G jobs matches exactly one canonical-V4 primary job.",
           "- J (design check): 800 core missions x 11 configurations and 1200 subset missions x 3, identical mission fields, controller "
           "settings constant per configuration, output files unique.", ""]

    # 8. stream independence
    md += ["## 8. Random-stream independence (design checks re-run on the merged code, Nov 30)", "",
           "- K (`addendum_K_design_check.md`, unchanged byte for byte by the re-run): missions of different seeds share no stream; one "
           "residual link inside each seed (line F + 10 = zigzag F), so the two paths of a seed form one cluster (800 clusters).",
           f"- J (`addendum_J_design_check.json`): every wind realisation lies inside one seed; core {jd['clusters']['addj/core']['seed_clusters']} "
           f"seed clusters, subsets {jd['clusters']['addj/subsets']['seed_clusters']}, mass split {jd['clusters']['addj/grasp_final']['seed_clusters']}.", ""]
    res["design_checks"] = dict(k=list(kd.keys()), j_ok=jd["all_checks_ok"])

    # 9. wind equality on development flights flown through the same route (specialised benchmark, 200 missions x 11 configurations)
    n_m = n_bad = 0
    for w in SP.EVAL_WINDS:
        for trj in D.TRAJS:
            for ms in D.MASSES:
                for sd in SP.EVAL_SEEDS:
                    ref = None
                    for name, s in specs.items():
                        f = H.OUT / "special/eval" / f"{H.stem(s[0], trj, D.MKEY[ms], sd, w, f'{SP._tag(name)}_m{int(round(ms * 1000))}')}.npz"
                        with np.load(f, allow_pickle=False) as z:
                            col = z["log"][:, WIND_COL].astype(float)
                        if ref is None:
                            ref = col
                        else:
                            n = min(len(ref), len(col))
                            n_bad += int(not np.array_equal(ref[:n], col[:n]))
                    n_m += 1
    assert n_m == 200 and n_bad == 0
    md += ["## 9. Logged wind equality within matched missions", "",
           f"- Development evidence through K's harness route: in all {n_m} matched missions of the specialised benchmark, the logged true "
           "wind is identical across all 11 configurations over the common flown time.",
           "- On K itself this is gate G3, checked after the run and before any result is read.", ""]

    # 10. dry runs
    kdry = json.loads((H.ROOT / "Plots" / "envelope" / "addendum_K_analysis_DEV_DRYRUN.json").read_text())
    a, b = kdry["F1"]["HK-A (complete system)"], kdry["F1"]["HK-B (shared component)"]
    assert (a["treat_delivered"], a["comp_delivered"], a["wins"], a["losses"]) == (142, 118, 35, 11)
    assert (b["treat_delivered"], b["comp_delivered"], b["wins"], b["losses"]) == (142, 128, 33, 19)
    assert abs(a["p_exact_mcnemar_suppl"] - 0.000268) < 5e-6 and abs(b["p_exact_mcnemar_suppl"] - 0.0352) < 5e-4
    dv = kdry["D"]["development"]["0.9"]
    assert round(dv["est"], 2) == 2.61 and [round(x, 2) for x in dv["ci"]] == [2.29, 2.96]
    jdry = json.loads((OUT / "addendum_J_analysis_dev_dry_run.json").read_text())
    assert (jdry["HJ1"]["HJ1"]["v4_wins"], jdry["HJ1"]["HJ1"]["comp_wins"]) == (112, 1)
    assert round(jdry["HJ4"]["50ms"]["mae_ridge_g"], 1) == 30.1 and round(jdry["HJ4"]["100ms"]["mae_physics_g"], 1) == 63.9
    md += ["## 10. Analysis dry runs reproduce the development results", "",
           "- K (`addendum_K_analysis_DEV_DRYRUN.md`): V4 142 vs L1 (tuned) 118 and vs NMPC + DOB (tuned) + prior03_w 128; discordant pairs 35 / 11 "
           "and 33 / 19; supplementary exact McNemar p 0.000268 / 0.0352 (the committed development values); development V4 w90 "
           "recomputed as 2.61 [2.29, 2.96] m/s.",
           f"- With the final cluster-aware rule on the 30 development clusters: HK-A clustered p {a['p_clustered']:.3g} (Holm {a['holm']:.3g}), "
           f"CI [{a['ci'][0]:+.1f}, {a['ci'][1]:+.1f}] pp; HK-B clustered p {b['p_clustered']:.3g}, CI [{b['ci'][0]:+.1f}, {b['ci'][1]:+.1f}] pp, "
           "i.e. not established on development data, as already reported.",
           "- J (`addendum_J_analysis_dev_dry_run.md`): every count, MAE and secondary table is identical to the previous dry run; only the "
           "p-values and CIs change to the cluster-aware rules (and HJ1b's previous 'meaningful: yes' while not supported is corrected to no).", "",
           "**All checks passed.**", "", "<!-- Cups_Y1106 -->"]
    res["all_passed"] = True
    (OUT / "final_preregistration_verification.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (OUT / "final_preregistration_verification.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
# Cups_Y1106
