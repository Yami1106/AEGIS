"""Build AEGIS_IEEE_Report_Evidence.zip: documents, machine-readable tables, figures, frozen source code and an evidence manifest.

    <aerial-contact python> Code/aegis/ieee_evidence/build_package.py [--skip-traj]

Nothing is flown. Tables are generated from the registered / final result files (never typed in), except the curated tables marked
"curated" whose every row names its source report. The per-trajectory table is computed descriptively from the stored Addendum K flight
files through the frozen loader (`addk_analysis.load_k`, ~2 min); --skip-traj reuses the cached copy.
Output: Plots/AEGIS/AEGIS_IEEE_Report_Evidence.zip (staging folder in ../Capstone_local_files/ieee_evidence_staging).
"""
import csv
import hashlib
import json
import math
import shutil
import subprocess
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
DOCS = HERE / "docs"
STAGE_ROOT = ROOT.parent / "Capstone_local_files" / "ieee_evidence_staging"
PKG = STAGE_ROOT / "AEGIS_IEEE_Report_Evidence"
ZIP = ROOT / "Plots" / "AEGIS" / "AEGIS_IEEE_Report_Evidence.zip"
TRAJ_CACHE = HERE / "k_by_trajectory_cache.json"

K = json.loads((ROOT / "Plots/envelope/addendum_K_analysis.json").read_text(encoding="utf-8"))
KD = json.loads((ROOT / "Plots/AEGIS/data/k_descriptive.json").read_text(encoding="utf-8"))
J = json.loads((ROOT / "Plots/benchmark/addendum_J_results.json").read_text(encoding="utf-8"))
AQB = json.loads((ROOT / "Plots/benchmark/aqb_summary_s2026.json").read_text(encoding="utf-8"))
HREP = json.loads((ROOT / "Plots/medium_payload/heading_replication_results.json").read_text(encoding="utf-8"))

NAME = {"V4-G": "AEGIS", "V4": "Canonical V4 (AEGIS without heading governor)"}
KSRC, KDSRC = "Plots/envelope/addendum_K_analysis.json", "Plots/AEGIS/data/k_descriptive.json"
JSRC = "Plots/benchmark/addendum_J_results.json"


def nm(c):
    return NAME.get(c, c)


def r(x, n=3):
    if x is None:
        return ""
    if isinstance(x, float):
        if math.isinf(x) or math.isnan(x):
            return str(x)
        if x != 0.0 and abs(x) < 10 ** -n:              # p-values and other tiny numbers: keep 4 significant digits
            return f"{x:.4g}"
        return round(x, n)
    return x


def wilson(k, n, z=1.959964):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return 100 * (c - h), 100 * (c + h)


def write(name, header, rows):
    p = PKG / "tables" / name
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        for row in rows:
            w.writerow([r(v) for v in row])


def comp_rows(fam, block, evidence="INDEPENDENT (Addendum K, reserved seeds 24000-24799)"):
    out = []
    for key, v in block.items():
        out.append([fam, nm(v["treatment"]), nm(v["comparator"]), v["n"], v["clusters"], v["treat_delivered"], v["comp_delivered"],
                    100 * v["treat_delivered"] / v["n"], 100 * v["comp_delivered"] / v["n"], v["wins"], v["losses"], v["diff"],
                    v["ci"][0], v["ci"][1], v["z"], v["p_clustered"], v["holm"], v.get("p_exact_mcnemar_suppl"), v["verdict"], evidence, KSRC])
    return out


CMP_HDR = ["family", "treatment", "comparator", "n_missions", "seed_clusters", "treatment_delivered", "comparator_delivered",
           "treatment_pct", "comparator_pct", "treatment_only", "comparator_only", "diff_pp", "ci95_lo_pp", "ci95_hi_pp", "z_clustered",
           "p_clustered_one_sided", "p_holm", "p_exact_mcnemar_supplementary", "verdict", "evidence", "source"]


def tables(skip_traj):
    # T01 primary, every configuration
    rows = []
    for c, s in KD["primary"].items():
        lo, hi = wilson(s["delivered"], s["n"])
        cm = KD["ctrl_ms"].get(c, {})
        rows.append([nm(c), s["n"], s["delivered"], 100 * s["delivered"] / s["n"], lo, hi, s["completed"], 100 * s["completed"] / s["n"],
                     s["exceeded"], 100 * s["exceeded"] / s["n"], s["path_end"], s["rmse_completed_median_cm"], s["rmse_failure_inclusive_median_cm"],
                     s["rmse_to_failure_median_cm"], s["energy_median_completed"], s["rotor_sat_mean_pct"], s["duration_median_completed_s"],
                     cm.get("median_of_means"), cm.get("median_p99"), "INDEPENDENT; delivered registered, other columns descriptive", KDSRC])
    write("T01_K_primary_all_configurations.csv",
          ["configuration", "n_missions", "delivered", "delivered_pct", "wilson95_lo_pct", "wilson95_hi_pct", "completed", "completed_pct",
           "threshold_exceeded", "threshold_exceeded_pct", "path_end_reached", "rmse_completed_median_cm", "rmse_failure_inclusive_median_cm",
           "rmse_to_failure_median_cm", "energy_proxy_median_completed_N1.5s", "rotor_saturation_mean_pct", "duration_median_completed_s",
           "controller_ms_median", "controller_ms_p99", "evidence", "source"], rows)
    # T02 AEGIS vs everything, T03 V4 vs everything
    k9 = K["K9"]
    write("T02_K9_AEGIS_vs_V4_and_all_competitors.csv", CMP_HDR,
          comp_rows("K9 F2 (own family)", k9["F2"]) + comp_rows("K9 F3 (Holm 2)", k9["F3"]) + comp_rows("K9 F4 (Holm 8)", k9["F4"]))
    write("T03_K_canonicalV4_vs_all_competitors.csv", CMP_HDR, comp_rows("K F1 (Holm 2)", K["F1"]) + comp_rows("K S1 (Holm 8)", K["S1"]))
    # T04 AEGIS - V4 by stratum, plus non-inferiority
    rows = [["gust level", w, v["n"], v["diff"], v["ci"][0], v["ci"][1]] for w, v in k9["per_wind"].items()]
    rows += [["mass_kg", m, v["n"], v["diff"], v["ci"][0], v["ci"][1]] for m, v in k9["per_mass"].items()]
    reg = k9["regressions"]
    rows += [["completion (AEGIS - V4)", "all", 1600, "", reg["completion_ci"][0], reg["completion_ci"][1]],
             ["threshold exceedance (AEGIS - V4)", "all", 1600, "", reg["exceed_ci"][0], reg["exceed_ci"][1]],
             ["paired RMSE jointly completed, cm", "all", "", 0.0, reg["rmse_ci"][0], reg["rmse_ci"][1]]]
    write("T04_K9_AEGIS_minus_V4_by_stratum.csv", ["stratum", "level", "n_missions", "diff_pp", "ci95_lo", "ci95_hi"], rows)
    # T05 V4 strata vs L1 / NMPC+shared
    rows = []
    for comp, s in K["strata"].items():
        for kind in ("wind", "mass"):
            for lv, v in s[kind].items():
                rows.append([nm("V4"), comp, kind, lv, v["n"], v["diff"], v["ci"][0], v["ci"][1], "INDEPENDENT (descriptive strata)", KSRC])
    write("T05_K_V4_minus_competitor_by_mass_and_gust.csv",
          ["treatment", "comparator", "stratum", "level", "n_missions", "diff_pp", "ci95_lo", "ci95_hi", "evidence", "source"], rows)
    # T06 claim C
    rows = []
    for comp, c in K["C"].items():
        rows.append([comp, c["n_joint"], c["clusters"], c["c1_ci"][0], c["c1_ci"][1], c["c1_p"], c["c1_holm"], c["c2"][0], c["c2"][1],
                     c["c2_p"], c["c2_holm"], c["c3_completion_ci"][0], c["c3_completion_ci"][1], c["c3_exceed_ci"][0], c["c3_exceed_ci"][1],
                     c["to_failure"][0], c["to_failure"][1], c["claim"]])
    write("T06_K_claimC_tracking_V4_vs_L1_NMPC.csv",
          ["comparator", "n_jointly_completed", "clusters", "C1_median_rmse_diff_comp_minus_V4_ci_lo_cm", "C1_ci_hi_cm", "C1_p", "C1_holm",
           "C2_failure_ranked_V4_better", "C2_comp_better", "C2_p", "C2_holm", "C3_completion_V4_minus_comp_ci_lo_pp", "C3_ci_hi",
           "C3_exceedance_V4_minus_comp_ci_lo_pp", "C3_ci_hi", "rmse_to_failure_median_V4_cm", "rmse_to_failure_median_comp_cm", "claim"], rows)
    # T07 envelope thresholds
    rows = []
    for c, t in K["D"]["thresholds"].items():
        for p in ("0.9", "0.95"):
            pv = t["pooled"][p]
            rows.append([nm(c), "pooled 0.2-0.4", p, pv["est"], (pv.get("ci") or ["", ""])[0], (pv.get("ci") or ["", ""])[1], pv["status"],
                         f"{t['range'][0]}-{t['range'][1]}"])
            for m, pm in t.get("per_mass", {}).items():
                q = pm[p]
                rows.append([nm(c), m, p, q["est"], (q.get("ci") or ["", ""])[0], (q.get("ci") or ["", ""])[1], q["status"],
                             f"{t['range'][0]}-{t['range'][1]}"])
    for k_, v in K["D"]["k_minus_dev"].items():
        rows.append([f"K minus development: {k_}", "pooled", "", v["diff"], v["ci"][0], v["ci"][1], "", ""])
    write("T07_K_envelope_thresholds.csv", ["configuration", "mass_kg", "reliability", "wind_rms_threshold_m_s", "ci95_lo", "ci95_hi",
                                            "status", "fitted_wind_range_m_s"], rows)
    # T08 observed per cell
    rows = []
    for key, (d, n) in K["D"]["observed"].items():
        c, m, w = key.split("|")
        lo, hi = wilson(d, n)
        rows.append([nm(c), m, w, round(1.38 * float(w), 2), d, n, 100 * d / n, lo, hi])
    write("T08_K_observed_delivery_by_cell.csv", ["configuration", "mass_kg", "gust_level", "gust_rms_m_s", "delivered", "n", "delivered_pct",
                                                  "wilson95_lo", "wilson95_hi"], rows)
    # T09 by trajectory (descriptive, computed from stored flights)
    if not skip_traj or not TRAJ_CACHE.exists():
        sys.path.insert(0, str(ROOT / "Code" / "paper"))
        import addk_analysis as KA
        rows_k = KA.load_k()
        agg = defaultdict(lambda: dict(n=0, d=0, c=0, over=0, rm=[]))
        for cfg, R in rows_k.items():
            for x in R:
                if x["set"] != "primary":
                    continue
                a = agg[(cfg, x["traj"])]
                a["n"] += 1; a["d"] += int(x["d"]); a["c"] += int(x["c"]); a["over"] += int(x["over"])
                if x["c"] and x["rmse"] is not None:
                    a["rm"].append(float(x["rmse"]))
        cache = {f"{k[0]}|{k[1]}": dict(n=v["n"], d=v["d"], c=v["c"], over=v["over"],
                                         rmse_med=(sorted(v["rm"])[len(v["rm"]) // 2] if v["rm"] else None)) for k, v in agg.items()}
        TRAJ_CACHE.write_text(json.dumps(cache, indent=1), encoding="utf-8")
    cache = json.loads(TRAJ_CACHE.read_text(encoding="utf-8"))
    rows = []
    for key, v in sorted(cache.items()):
        c, tr = key.split("|")
        rows.append([nm(c), tr, v["n"], v["d"], 100 * v["d"] / v["n"], v["c"], v["over"], v["rmse_med"]])
    write("T09_K_by_trajectory_descriptive.csv", ["configuration", "trajectory", "n_missions", "delivered", "delivered_pct", "completed",
                                                  "threshold_exceeded", "rmse_completed_median_cm"], rows)
    # T10 secondary sets
    rows = []
    for c, v in K["S-x1"].items():
        rows.append(["S-x1 (gusts x1, 1.38 m/s)", nm("V4"), c, v["n"], v["d"], v["diff"], v["ci"][0], v["ci"][1]])
    for c, v in K["S-dist"].items():
        rows.append(["S-dist (disturbances, gusts x2)", nm("V4"), c, v["n"], v["d"], v["diff"], v["ci"][0], v["ci"][1]])
    for c, s in KD["sx1"].items():
        rows.append(["S-x1 descriptive", nm(c), "", s["n"], s["delivered"], "", "", ""])
    write("T10_K_secondary_sets.csv", ["set", "treatment", "comparator", "n_missions", "comparator_delivered_or_own", "diff_V4_minus_comp_pp",
                                       "ci95_lo", "ci95_hi"], rows)
    # T11-T15 Addendum J
    lab = {"V4": nm("V4"), "NMPC_A": "NMPC tracking (A, complete)", "NMPC_B": "NMPC tracking (B, + shared mass handling)",
           "INDI_A": "INDI (A)", "INDI_B": "INDI (B)", "L1_A": "L1 (A)", "L1_B": "L1 (B)", "NF_A": "Neural-Fly (A)", "NF_B": "Neural-Fly (B)",
           "PIDI_A": "PID+I (A)", "PIDI_B": "PID+I (B)"}
    rows = []
    for c, s in J["summary"].items():
        lo, hi = wilson(s["d"], s["n"])
        rows.append([lab[c], s["n"], s["d"], 100 * s["d"] / s["n"], lo, hi, s["c"], s["over"], s["rmse_completed"], s["rmse_fail_inclusive"],
                     s["sat"], s["energy"], "INDEPENDENT (Addendum J core, seeds 1600-1619, 20 clusters); canonical V4, not AEGIS", JSRC])
    write("T11_J_core_summary.csv", ["configuration", "n", "delivered", "delivered_pct", "wilson95_lo", "wilson95_hi", "completed",
                                     "threshold_exceeded", "rmse_completed_median_cm", "rmse_failure_inclusive_cm", "rotor_sat_pct",
                                     "energy_proxy", "evidence", "source"], rows)
    rows = []
    for h, v in J["HJ1"].items():
        rows.append([h, lab[v["comparator"]], v["v4_wins"], v["comp_wins"], v["diff_pp"], v["ci95"][0], v["ci95"][1], v["p"], v["holm_p"],
                     v["p_exact_mcnemar_suppl"], "supported" if v["supported"] else "not supported (inconclusive)"])
    for c, v in J["HJ1c"].items():
        rows.append(["HJ1c", lab[c], v["v4_wins"], v["comp_wins"], v["diff_pp"], v["ci95"][0], v["ci95"][1], v["p"], v["holm_p"],
                     v["p_exact_mcnemar_suppl"], "supported" if v["holds"] else "not supported"])
    for c, v in J["HJ3"].items():
        rows.append(["HJ3 (B minus A)", c, v["B_wins"], v["A_wins"], v["diff_B_minus_A_pp"], v["ci95"][0], v["ci95"][1], v["p"], v["holm_p"],
                     v["p_exact_mcnemar_suppl"], v["direction"] + ("; significant" if v["significant"] else "; not significant")])
    write("T12_J_hypotheses.csv", ["hypothesis", "comparator", "treatment_only", "comparator_only", "diff_pp", "ci95_lo", "ci95_hi",
                                   "p_sign_flip", "p_holm", "p_exact_mcnemar_supplementary", "verdict"], rows)
    rows = []
    for m, v in J["per_mass"].items():
        for c in lab:
            if c in v:
                rows.append([m, lab[c], v[c], v["n"], 100 * v[c] / v["n"]])
    write("T13_J_delivery_by_mass_descriptive.csv", ["mass_kg", "configuration", "delivered", "n", "delivered_pct"], rows)
    rows = []
    for cond, block in J["subsets"].items():
        for c, s in block.items():
            rows.append([cond, lab.get(c, c), s["n"], s["d"], s["c"], s["over"], s["rmse_completed"], s["sat"]])
    write("T14_J_subsets_incl_latency.csv", ["condition", "configuration", "n", "delivered", "completed", "threshold_exceeded",
                                             "rmse_completed_median_cm", "rotor_sat_pct"], rows)
    rows = []
    for h, v in J["HJ4"].items():
        rows.append([h, v["n"], v["seeds"], v["mae_ridge_g"], v["mae_physics_g"], v["diff_g"], v["ci95_g"][0], v["ci95_g"][1], v["p_one_sided"],
                     v["holm_p"], v["interval90_halfwidth_g"], "holds" if v["holds"] else "fails",
                     "pooled calibration over four priors (registered); per-prior physics error 33-37 g at 50 ms (development)"])
    write("T15_J_HJ4_mass_estimation.csv", ["horizon", "n_flights", "seed_clusters", "mae_residual_ridge_g", "mae_physics_g", "diff_g",
                                            "ci95_lo_g", "ci95_hi_g", "p_sign_flip", "p_holm", "interval90_halfwidth_g", "verdict", "caveat"], rows)
    # T16 AdaptiveQuadBench
    rows = sorted(([c, v] for c, v in AQB["rank"].items()), key=lambda x: x[1])
    write("T16_AQB_mean_rank_seed2026.csv", ["controller", "mean_rank_over_21_cells"],
          [[("V4 port (canonical V4 flight core; NOT AEGIS)" if c == "ours_v4" else ("V1 port (earlier controller)" if c == "ours_v1" else c)), v]
           for c, v in rows])
    # T17 heading replication (development)
    h = HREP
    write("T17_heading_replication_development.csv", ["metric", "canonical_V4", "AEGIS_wh_gov", "note"], [
        ["0.2-0.4 kg delivered (1440 pairs)", h["medium"][0], h["medium"][1], f"+{h['primary']['diff_pp']:.2f} pp, 95% CI {h['primary']['ci95']}"],
        ["McNemar (V4-G only / V4 only, p)", h["mcnemar_medium"][1], h["mcnemar_medium"][0], f"p = {h['mcnemar_medium'][2]:.2e} (reported only)"],
        ["heavy 0.4+0.5 kg delivered (640)", h["heavy"][0], h["heavy"][1], f"diff {h['heavy_diff']}"],
        ["all payload missions delivered (1760)", h["overall"][0], h["overall"][1], f"diff {h['overall_diff']}"],
        ["completed (1760)", h["completed"][0], h["completed"][1], ""],
        ["heading-loss episodes (>60 deg for >=0.5 s)", h["episodes"]["v4"][0], h["episodes"]["whgov"][0], "G4: p = 1.1e-70 (heading_replication_results.md)"],
        ["mean time >60 deg off heading per episode-mission (s)", h["t_over60_mean"][0], h["t_over60_mean"][1], ""],
        ["yaw moment requested (N m)", h["yaw_req"][0], h["yaw_req"][1], "governor does not demand more yaw"],
        ["heading error RMS (deg)", h["head_err"][0], h["head_err"][1], ""],
        ["rmse all completed (cm)", h["rmse_all"][0], h["rmse_all"][1], ""],
    ])
    for f in sorted((HERE / "curated").glob("*.csv")):
        shutil.copy2(f, PKG / "tables" / f.name)


def timeline_figure():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7.2, 2.9))
    segs = [(0, 5.0, "#b2b7bb", "take-off and approach", "#272626"), (5.0, 0.6, "#d9737f", "", "white"),
            (5.6, 0.35, "#c78a3d", "", "white"), (5.95, 14.05, "#1b4f91", "transport (line or zigzag)\nmass = weighed estimate, 0.40 g horizontal cap", "white")]
    for x0, w, c, t, tc in segs:
        ax.barh(1, w, left=x0, height=0.42, color=c, edgecolor="white")
        if t:
            ax.text(x0 + w / 2, 1, t, ha="center", va="center", fontsize=7.5, color=tc)
    ax.annotate("5.0-5.6 s: mass = 0.3 kg prior;\narm held in the pose safe for 0.5 kg\nwhile the weighing measures",
                xy=(5.3, 1.21), xytext=(1.0, 1.72), fontsize=7, arrowprops=dict(arrowstyle="-", lw=0.6, color="#d9737f"))
    ax.annotate("5.6 s: switch to the weighed mass,\nreach out for it, wrist +0.6 rad (0.35 s)",
                xy=(5.78, 1.21), xytext=(8.2, 1.72), fontsize=7, arrowprops=dict(arrowstyle="-", lw=0.6, color="#c78a3d"))
    ax.barh(0.3, 15.0, left=5.0, height=0.2, color="#5e7361")
    ax.text(12.5, 0.3, "joint-torque weighing: sliding 1 s window at 100 Hz, controller mass update 10 Hz", ha="center", va="center",
            fontsize=7, color="white")
    for t, lab in ((5.0, "grasp"), (20.0, "end")):
        ax.axvline(t, color="#272626", lw=0.8, ls=":")
        ax.text(t, 0.02, lab, ha="center", fontsize=7)
    ax.set_xlim(0, 20.5); ax.set_ylim(-0.05, 2.15); ax.set_yticks([]); ax.set_xlabel("time (s)")
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.set_title("AEGIS mission timeline and temporary payload prior (conceptual, from implementation constants)", fontsize=8.5)
    fig.tight_layout()
    out = PKG / "figures"
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / "fig25_mission_timeline.pdf")
    fig.savefig(out / "fig25_mission_timeline.png", dpi=220)
    plt.close(fig)


FIGS = json.loads((HERE / "figure_index.json").read_text(encoding="utf-8"))


def figures():
    out = PKG / "figures"
    out.mkdir(parents=True, exist_ok=True)
    for f in FIGS:
        if f["file"].startswith("fig25"):
            continue
        for ext in ("pdf", "png"):
            src = ROOT / f["source_dir"] / f"{f['file']}.{ext}"
            if src.exists():
                shutil.copy2(src, out / src.name)
    timeline_figure()
    with (out / "FIGURE_INDEX.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["file", "requested_item", "evidence_class", "caption", "source_data", "generator"])
        for f in FIGS:
            w.writerow([f["file"], f["item"], f["evidence"], f["caption"], f["data"], f["generator"]])


SOURCE_EXTRA = ["Code/paper/config.json", "Code/paper/PREREGISTRATION.md", "Code/aerial_manipulator_custom_legs.xml",
                "Code/requirements_aerial_contact.txt", "Plots/benchmark/V4G_manifest.json", "Plots/benchmark/V4G_manifest_diff.md",
                "Plots/benchmark/addendum_J_v4_manifest.json", "Plots/envelope/specialised_tuning.json", "Plots/envelope/addendum_K9_sanity.json",
                "Plots/benchmark/addendum_J_I8_training_freeze.json", "Plots/AEGIS/configs/nmpc_track_setting.json",
                "Plots/AEGIS/env/aerial_contact_pip_freeze.txt", "Plots/AEGIS/env/aqb_pip_freeze.txt", "Plots/AEGIS/env/aqb_requirements_pinned.txt"]
ENTRY = ["Code/aegis/run_aegis.py", "Code/paper/addk_analysis.py", "Code/paper/addk_run.py", "Code/paper/addk_design.py",
         "Code/paper/addj_run.py", "Code/paper/addj_analysis.py", "Code/paper/specialised_dev.py", "Code/paper/v4i_hrep.py",
         "Code/paper/aqb_ours.py", "Code/paper/aqb_eval.py", "Code/paper/grasp_ml_eval.py", "Code/paper/rl_absorber.py",
         "Code/paper/rl_pickup.py", "Code/paper/rl_supervisor.py", "Code/paper/nmpc_dob.py", "Code/neural_fly.py", "Code/extra_l1.py",
         "Code/aegis/render_place_videos.py"]


def _local_imports(path):
    """Project modules imported by a file (static AST scan, including imports inside functions)."""
    import ast
    names = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.add(node.module.split(".")[0])
    found = []
    for n in names:
        for d in (ROOT / "Code", ROOT / "Code" / "paper", ROOT / "Code" / "aegis"):
            if (d / f"{n}.py").exists():
                found.append(d / f"{n}.py")
                break
    return found


def source_code():
    out = PKG / "source_code"
    files, todo = set(), [ROOT / e for e in ENTRY]
    while todo:                                      # transitive closure of project imports
        p = todo.pop()
        rel = p.resolve().relative_to(ROOT).as_posix()
        if rel in files:
            continue
        files.add(rel)
        todo.extend(_local_imports(p))
    for rel in sorted(files) + SOURCE_EXTRA:
        src = ROOT / rel
        if src.exists():
            dst = out / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    return sorted(files) + SOURCE_EXTRA


def git_commit(rel):
    try:
        return subprocess.run(["git", "log", "-1", "--format=%h", "--", rel], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    except Exception:
        return ""


def manifest():
    rows = []
    for p in sorted(PKG.rglob("*")):
        if p.is_file() and p.name != "evidence_manifest.csv":
            rel = p.relative_to(PKG).as_posix()
            h = hashlib.sha256(p.read_bytes()).hexdigest()
            cat = rel.split("/")[0] if "/" in rel else "document"
            src = ""
            if cat == "source_code":
                src = rel[len("source_code/"):]
            elif cat == "figures":
                f = next((x for x in FIGS if rel.split("/")[-1].startswith(x["file"])), None)
                src = f"{f['source_dir']}/{p.name}" if f and not f["file"].startswith("fig25") else ("generated by build_package.py" if f else "")
            elif cat == "document":
                src = f"Code/aegis/ieee_evidence/docs/{p.name}" if (DOCS / p.name).exists() else "generated"
            elif cat == "tables":
                src = f"Code/aegis/ieee_evidence/curated/{p.name}" if (HERE / "curated" / p.name).exists() else "generated from registered JSON"
            rows.append([rel, cat, p.stat().st_size, h, src, git_commit(src) if src and (ROOT / src).exists() else ""])
    with (PKG / "evidence_manifest.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["package_path", "category", "bytes", "sha256", "repository_source", "source_last_commit"])
        w.writerows(rows)


def main():
    skip = "--skip-traj" in sys.argv
    if PKG.exists():
        shutil.rmtree(PKG)
    PKG.mkdir(parents=True)
    for d in sorted(DOCS.glob("*")):
        shutil.copy2(d, PKG / d.name)
    tables(skip)
    figures()
    source_code()
    manifest()
    ZIP.parent.mkdir(parents=True, exist_ok=True)
    if ZIP.exists():
        ZIP.unlink()
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(PKG.rglob("*")):
            if p.is_file():
                z.write(p, Path("AEGIS_IEEE_Report_Evidence") / p.relative_to(PKG))
    n = sum(1 for p in PKG.rglob("*") if p.is_file())
    print(f"{n} files; {ZIP} {ZIP.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
# Cups_Y1106
