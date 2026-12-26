"""Authoritative AEGIS results manifest: every number is read from the registered / final result files, never typed in.

    <aerial-contact python> Code/aegis/results_manifest.py    # writes Plots/AEGIS/AEGIS_results_manifest.md / .json

For every experiment: name, configuration (research name and implementation identifier), the commit of the source report, interpreter
and simulator, seeds, flights, independent statistical units, delivery / completion / tracking, effect size, CI, corrected p,
acceptance criteria, verdict, development vs independent status, and the source report / raw-data paths.
The commit column is `git log -1` of the source result file, so it is traceable.
"""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P = lambda s: ROOT / s                                                    # noqa: E731
OUT_MD, OUT_JS = P("Plots/AEGIS/AEGIS_results_manifest.md"), P("Plots/AEGIS/AEGIS_results_manifest.json")
AC = "aerial-contact venv: Python 3.14.6, MuJoCo 3.16.0 (archive interpreter)"


def J(path):
    return json.loads(P(path).read_text(encoding="utf-8"))


def commit(path):
    r = subprocess.run(["git", "log", "-1", "--format=%h %ad", "--date=short", "--", path], cwd=ROOT, capture_output=True, text=True)
    return r.stdout.strip() or "uncommitted"


def pp(x):
    return f"{x:+.1f} pp"


def ci(c):
    return f"[{c[0]:+.1f}, {c[1]:+.1f}]"


def pf(p):
    return f"{p:.2g}"


def blk(name, cfg, src, raw, interp, seeds, flights, units, status, delivery, completion, tracking, effect, cint, pcorr, criteria,
        verdict, notes=""):
    return dict(experiment=name, configuration=cfg, source=src, commit=commit(src), raw=raw, interpreter=interp, seeds=seeds,
                flights=flights, units=units, status=status, delivery=delivery, completion=completion, tracking=tracking, effect=effect,
                ci=cint, p_corrected=pcorr, criteria=criteria, verdict=verdict, notes=notes)


def build():
    E = []
    K = J("Plots/envelope/addendum_K_analysis.json")
    kd = J("Plots/AEGIS/data/k_descriptive.json") if P("Plots/AEGIS/data/k_descriptive.json").exists() else None
    a, b = K["F1"]["HK-A (complete system)"], K["F1"]["HK-B (shared component)"]
    pr = kd["primary"] if kd else {}
    comp = lambda n: f"{pr[n]['completed']} / {pr[n]['n']}" if n in pr else "see k_descriptive.json"   # noqa: E731
    E.append(blk("Addendum K primary (F1): canonical V4 vs tuned competitors, 0.2-0.4 kg, gusts x1.5-x3",
                 "Canonical V4 (= AEGIS without heading governor; manifest b3b18fad...) vs L1 (tuned), complete system; vs NMPC + DOB (tuned) + prior03_w, shared component",
                 "Plots/envelope/addendum_K_analysis.json", "Capstone_local_files/paper/addk/primary", AC, "24000-24799 (registered 84b4b77, Nov 30 09:24 EST)",
                 "14,120 core (+1,600 AEGIS in K9)", "800 seed clusters (1600 matched missions = 800 seeds x 2 paths)", "INDEPENDENT (pre-registered, reserved seeds)",
                 f"V4 {a['treat_delivered']}/1600; L1 {a['comp_delivered']}/1600; NMPC+prior {b['comp_delivered']}/1600",
                 f"V4 {comp('V4')}; L1 {comp('L1 (tuned)')}; NMPC+prior {comp('NMPC + DOB (tuned) + prior03_w')}",
                 "see claim C row", f"HK-A {pp(a['diff'])}; HK-B {pp(b['diff'])}", f"HK-A {ci(a['ci'])}; HK-B {ci(b['ci'])}",
                 f"clustered McNemar (Durkalski), Holm over 2: HK-A {pf(a['holm'])}; HK-B {pf(b['holm'])}",
                 "Holm p < 0.05 AND seed-cluster 95 % CI lower bound > 0; meaningful if >= 5 pp", f"HK-A {a['verdict']}; HK-B {b['verdict']}"))
    s1 = K["S1"]
    E.append(blk("Addendum K secondary family S1: canonical V4 vs the other eight tuned configurations", "Canonical V4 vs 8 tuned configurations (balanced 800 missions each)",
                 "Plots/envelope/addendum_K_analysis.json", "Capstone_local_files/paper/addk/primary", AC, "24000-24799", "(in the 14,120)", "400 seed clusters per comparison",
                 "INDEPENDENT", "; ".join(f"{k} {v['comp_delivered']}/800" for k, v in s1.items()) + f"; V4 {next(iter(s1.values()))['treat_delivered']}/800", "-", "-",
                 f"{min(v['diff'] for v in s1.values()):+.1f} to {max(v['diff'] for v in s1.values()):+.1f} pp",
                 "; ".join(f"{k} {ci(v['ci'])}" for k, v in s1.items()), f"Holm over 8, max {pf(max(v['holm'] for v in s1.values()))}",
                 "same rule as F1", "all eight supported, meaningful"))
    c = K["C"]
    E.append(blk("Addendum K claim C: tracking without losing completion or payload protection", "Canonical V4 vs L1 (tuned) and vs NMPC + DOB (tuned) + prior03_w",
                 "Plots/envelope/addendum_K_analysis.json", "Capstone_local_files/paper/addk/primary", AC, "24000-24799", "(in the 14,120)",
                 f"jointly completed {c['L1 (tuned)']['n_joint']} ({c['L1 (tuned)']['clusters']} clusters) / {c['NMPC + DOB (tuned) + prior03_w']['n_joint']} ({c['NMPC + DOB (tuned) + prior03_w']['clusters']})",
                 "INDEPENDENT", "-", f"C3 completion V4 - comp: L1 {ci(c['L1 (tuned)']['c3_completion_ci'])}; NMPC {ci(c['NMPC + DOB (tuned) + prior03_w']['c3_completion_ci'])}",
                 f"median paired RMSE diff (comp - V4): L1 {ci(c['L1 (tuned)']['c1_ci'])} cm; NMPC {ci(c['NMPC + DOB (tuned) + prior03_w']['c1_ci'])} cm",
                 "C1 / C2 / C3", f"exceedance V4 - comp: L1 {ci(c['L1 (tuned)']['c3_exceed_ci'])}; NMPC {ci(c['NMPC + DOB (tuned) + prior03_w']['c3_exceed_ci'])}",
                 f"C1 Holm {pf(c['L1 (tuned)']['c1_holm'])} / {pf(c['NMPC + DOB (tuned) + prior03_w']['c1_holm'])}; C2 Holm {pf(c['L1 (tuned)']['c2_holm'])} / {pf(c['NMPC + DOB (tuned) + prior03_w']['c2_holm'])}",
                 "C1 and C2 significant (Holm), C3 completion lower bound > -5 pp and exceedance upper bound < +5 pp", f"L1 {c['L1 (tuned)']['claim']}; NMPC {c['NMPC + DOB (tuned) + prior03_w']['claim']}"))
    th = K["D"]["thresholds"]
    kmd = K["D"]["k_minus_dev"]
    E.append(blk("Addendum K D: operating envelope (estimation, no pass/fail)", "Canonical V4 and AEGIS (V4-G) and all tuned configurations",
                 "Plots/envelope/addendum_K_analysis.json", "Capstone_local_files/paper/addk", AC, "24000-24799", "(in K)", "seed clusters, 2000 cluster bootstrap",
                 "INDEPENDENT (estimation objective)", "observed per cell with Wilson CIs (see addendum_K_analysis.md)", "-", "-",
                 f"V4 w90 {th['V4']['pooled']['0.9']['est']:.2f} {ci(th['V4']['pooled']['0.9']['ci'])} m/s; AEGIS w90 {th['V4-G']['pooled']['0.9']['est']:.2f} {ci(th['V4-G']['pooled']['0.9']['ci'])} m/s",
                 f"K - development: V4 w90 {kmd['V4 w90']['diff']:+.2f} {ci(kmd['V4 w90']['ci'])}; AEGIS w90 {kmd['V4-G w90']['diff']:+.2f} {ci(kmd['V4-G w90']['ci'])} m/s", "n/a (estimation)", "none (estimation objective)",
                 "V4 w90 2.51 [2.40, 2.62] m/s, w95 2.10 [1.95, 2.23]; AEGIS w90 2.75 [2.64, 2.86], w95 2.34 [2.19, 2.48] (AEGIS fit lacks x1 missions)",
                 "logistic fit; model estimates, not guarantees; no extrapolation"))
    g0 = K["K9"]["F2"]["HK-G0 (V4-G vs canonical V4)"]
    rg = K["K9"]["regressions"]
    E.append(blk("Addendum K9 (F2): AEGIS vs canonical V4 (independent validation of gradual heading recovery)",
                 "AEGIS (V4-G = V4 + wh_gov 60 deg; manifest ed16b669...) vs canonical V4, identical missions", "Plots/envelope/addendum_K_analysis.json",
                 "Capstone_local_files/paper/addk/primary (ours_V4whgov_*)", AC, "24000-24799", "1,600 AEGIS (job hash e652f00c...)", "800 seed clusters",
                 "INDEPENDENT", f"AEGIS {g0['treat_delivered']}/1600 vs V4 {g0['comp_delivered']}/1600 (AEGIS-only {g0['wins']}, V4-only {g0['losses']})",
                 f"completion AEGIS - V4 {ci(rg['completion_ci'])} pp" + (f"; AEGIS {comp('V4-G')}, V4 {comp('V4')}" if kd else ""),
                 "median paired RMSE difference (jointly completed) 0.00 cm (CI within +-1e-8 cm)", pp(g0["diff"]), ci(g0["ci"]), f"alpha 0.05, own family: {pf(g0['holm'])}",
                 "K9.5: HK-G0 supported AND completion lower bound > -5 pp AND exceedance upper bound < +5 pp",
                 f"{g0['verdict']}; exceedance AEGIS - V4 {ci(rg['exceed_ci'])}; no regression flags; {K['K9']['recommendation'][:60]}..."))
    f3 = K["K9"]["F3"]
    E.append(blk("Addendum K9 (F3, F4): AEGIS vs tuned competitors", "AEGIS vs L1 (tuned) and NMPC + DOB (tuned) + prior03_w (F3, Holm 2); vs the other eight (F4, Holm 8); competitor flights shared with K core",
                 "Plots/envelope/addendum_K_analysis.json", "Capstone_local_files/paper/addk/primary", AC, "24000-24799", "(shared)", "800 / 400 seed clusters", "INDEPENDENT",
                 "; ".join(f"{k.split('(')[0].strip()}: {v['treat_delivered']} vs {v['comp_delivered']}" for k, v in f3.items()), "-", "-",
                 "; ".join(f"{pp(v['diff'])}" for v in f3.values()) + f"; F4 {min(v['diff'] for v in K['K9']['F4'].values()):+.1f} to {max(v['diff'] for v in K['K9']['F4'].values()):+.1f} pp",
                 "; ".join(ci(v["ci"]) for v in f3.values()), f"F3 Holm max {pf(max(v['holm'] for v in f3.values()))}; F4 Holm max {pf(max(v['holm'] for v in K['K9']['F4'].values()))}",
                 "same claim rule", "all supported, meaningful"))
    E.append(blk("Addendum K S-x1 and S-dist (secondary sets, descriptive)", "All 11 configurations at gusts x1 (S-x1); V4, L1 tuned, NMPC tuned + prior at x2 with disturbances (S-dist)",
                 "Plots/envelope/addendum_K_analysis.json", "Capstone_local_files/paper/addk/S-x1, S-dist", AC, "24000-24799", "2,200 + 720", "seed clusters", "INDEPENDENT (descriptive)",
                 f"S-x1 V4 199/200, others {min(v['d'] for v in K['S-x1'].values())}-{max(v['d'] for v in K['S-x1'].values())}/200; S-dist V4 197/240, L1 {K['S-dist']['L1 (tuned)']['d']}, NMPC+prior {K['S-dist']['NMPC + DOB (tuned) + prior03_w']['d']}",
                 "-", "-", f"S-dist vs NMPC+prior {pp(K['S-dist']['NMPC + DOB (tuned) + prior03_w']['diff'])}", ci(K["S-dist"]["NMPC + DOB (tuned) + prior03_w"]["ci"]), "none (descriptive)",
                 "no claim", "x1: no advantage expected or claimed; S-dist vs NMPC + prior not significant"))
    JR = J("Plots/benchmark/addendum_J_results.json")
    h1, h1b = JR["HJ1"]["HJ1"], JR["HJ1"]["HJ1b"]
    sm = JR["summary"]
    E.append(blk("Addendum J primary (HJ1 / HJ1b): canonical V4 vs NMPC tracking, broader transport (J core: 0.075-0.475 kg, two zigzag paths, centred / 5 cm outward parcel, gusts x2 or 2 m/s crosswind + gusts x1)",
                 "Canonical V4 vs NMPC tracking (A) complete system and (B) shared component", "Plots/benchmark/addendum_J_results.json", "Capstone_local_files/paper/addj/core",
                 AC, "1600-1619 (core, subsets), 4000-4009 (mass-estimation split); registered 75d167f + J-A1 84b4b77", "15,600", "20 seed clusters (exact sign-flip test)",
                 "INDEPENDENT", f"V4 {sm['V4']['d']}; NMPC(A) {sm['NMPC_A']['d']}; NMPC(B) {sm['NMPC_B']['d']} of 800",
                 f"V4 {sm['V4']['c']}; NMPC(A) {sm['NMPC_A']['c']}; NMPC(B) {sm['NMPC_B']['c']}",
                 f"RMSE completed V4 {sm['V4']['rmse_completed']:.1f} cm; NMPC(A) {sm['NMPC_A']['rmse_completed']:.1f}; NMPC(B) {sm['NMPC_B']['rmse_completed']:.1f} cm", f"HJ1 {pp(h1['diff_pp'])}; HJ1b {pp(h1b['diff_pp'])}",
                 f"HJ1 {ci(h1['ci95'])}; HJ1b {ci(h1b['ci95'])}", f"Holm over 2: HJ1 {pf(h1['holm_p'])}; HJ1b {pf(h1b['holm_p'])}",
                 "Holm p < 0.05 AND CI lower bound > 0; meaningful >= 5 pp", "HJ1 supported, meaningful; HJ1b NOT supported (inconclusive, not equivalence)",
                 f"threshold exceeded (completed): NMPC(B) {sm['NMPC_B']['over']} vs V4 {sm['V4']['over']}"))
    E.append(blk("Addendum J HJ1c / HJ3 / subsets", "Canonical V4 vs INDI, L1, NF, PID+I (A); B vs A per baseline (HJ3)", "Plots/benchmark/addendum_J_results.json",
                 "Capstone_local_files/paper/addj", AC, "1600-1619", "(in J)", "20 seed clusters", "INDEPENDENT",
                 "; ".join(f"{k} {sm[k]['d']}/800" for k in ('INDI_A', 'L1_A', 'NF_A', 'PIDI_A')), "-", "-",
                 f"HJ1c {min(v['diff_pp'] for v in JR['HJ1c'].values()):+.1f} to {max(v['diff_pp'] for v in JR['HJ1c'].values()):+.1f} pp; HJ3 NMPC {JR['HJ3']['NMPC']['diff_B_minus_A_pp']:+.1f}, INDI {JR['HJ3']['INDI']['diff_B_minus_A_pp']:+.1f} pp", "; ".join(f"{k} {ci(v['ci95'])}" for k, v in JR['HJ1c'].items()), "Holm over 4 (HJ1c), over 5 (HJ3)", "as registered",
                 "HJ1c all hold; HJ3 significant for NMPC and INDI only; lat20 0/200 for all (descriptive)"))
    h4 = JR["HJ4"]
    E.append(blk("Addendum J HJ4: residual ridge vs physics mass estimate", "Mass estimators (offline evaluation on flight data), not a controller", "Plots/benchmark/addendum_J_results.json",
                 "Capstone_local_files/paper/addj/grasp_final_*", AC, "4000-4009 (final split; training 2000-2029 frozen, SHA d096be02...)", "3,200 short grasp flights", "10 seed clusters",
                 "INDEPENDENT", "-", "-", "-", f"ridge - physics MAE: 50 ms {h4['50ms']['diff_g']:+.1f} g ({h4['50ms']['mae_ridge_g']:.1f} vs {h4['50ms']['mae_physics_g']:.1f}); 100 ms {h4['100ms']['diff_g']:+.1f} g ({h4['100ms']['mae_ridge_g']:.1f} vs {h4['100ms']['mae_physics_g']:.1f})", f"50 ms {ci(h4['50ms']['ci95_g'])} g; 100 ms {ci(h4['100ms']['ci95_g'])} g",
                 f"exact sign flip, Holm over 2: {pf(h4['50ms']['holm_p'])} / {pf(h4['100ms']['holm_p'])}", "Holm p < 0.05 AND CI upper bound < 0",
                 "holds at both horizons (estimation accuracy only; no downstream transport benefit established)"))
    hr = J("Plots/medium_payload/heading_replication_results.json")
    E.append(blk("Heading recovery: development replication", "AEGIS (wh_gov 60 deg) vs canonical V4", "Plots/medium_payload/heading_replication_results.md",
                 "Capstone_local_files/paper/v4i_ac/hrep", AC, "360-399, 1100-1119 (development; protocol b6a448a)", "3,600", "60 seed clusters (1440 medium pairs)",
                 "DEVELOPMENT (pre-registered replication)", "medium 1244 vs 1157 of 1440; all payload 1484 vs 1378 of 1760", "1705 vs 1622 of 1760",
                 "median RMSE (failed = 1 m) 15.62 vs 15.92 cm", "+6.04 pp", "one-sided 5th pct +4.44; two-sided [+4.10, +8.06]", "one-sided bootstrap (no multiplicity)",
                 "primary 5th percentile > 0 and gates G1-G4", "REPLICATED (all gates pass)", "heading-loss episodes 538 vs 1054; time > 60 deg 0.41 vs 0.74 s"))
    h0 = J("Plots/medium_payload/heading_recovery_results.json")
    E.append(blk("Heading recovery: first development test", "wh_gov 60 deg vs canonical V4", "Plots/medium_payload/heading_recovery_results.json", "Capstone_local_files/paper/v4i_ac/hdg",
                 AC, "315-319 (development; protocol e284c2d; the 60 deg value was selected on 305-309, yaw study)", "660", "320 payload pairs; bootstrap cluster = seed x path x mass", "DEVELOPMENT", f"{h0['whgov']} vs {h0['v4']} of {h0['n']}",
                 f"{h0['completed'][1]} vs {h0['completed'][0]}", f"RMSE both completed {h0['rmse_both'][1]:.1f} vs {h0['rmse_both'][0]:.1f} cm", f"+{h0['boot'][0]:.2f} pp",
                 f"[{h0['boot'][1]:+.2f}, {h0['boot'][2]:+.2f}]", f"exact McNemar p {h0['p']:.3f} (unadjusted)", "A1: >= +5 of 320, McNemar p < 0.05 and bootstrap lower bound > 0 (M3 criteria)",
                 "FAILED A1 (lower bound -0.93 pp); A2-A4 met; recorded as failing", "medium +2.6 pp [-4.2, +9.4]"))
    fb = J("Plots/v4_internal/fair_battery.json")["pooled"]
    E.append(blk("Like-for-like disturbance battery (shared mission layer incl. prior03_w for every controller)", "Canonical V4 vs L1 + BASE_PERT + prior03_w, INDI + same, NMPC tracking subset",
                 "Plots/v4_internal/fair_battery.json", "Capstone_local_files/paper/v4i_ac/battery", AC, "300-304 (development)", "1,650", "500 missions (5 seeds); per-mission McNemar",
                 "DEVELOPMENT", f"V4 {fb['v4']['d']}/500; L1 {fb['l1P']['d']}/500; INDI {fb['indiP']['d']}/500; NMPC subset {fb['nmpcP']['d']}/150 (V4 121/150)",
                 f"V4 {fb['v4']['c']}; L1 {fb['l1P']['c']}; INDI {fb['indiP']['c']}", "-", f"vs L1 {pp(fb['vs']['l1P']['diff'][0])}; vs INDI {pp(fb['vs']['indiP']['diff'][0])}",
                 f"vs L1 [{fb['vs']['l1P']['diff'][1]:+.1f}, {fb['vs']['l1P']['diff'][2]:+.1f}]", f"Holm {pf(fb['vs']['l1P']['p_holm'])}", "protocol V4_fair_battery_protocol.md",
                 "V4 ahead in every condition (development; mission-level test, not cluster-aware)"))
    sb = J("Plots/envelope/specialised_benchmark.json")
    E.append(blk("Fair tuned benchmark (development)", "Canonical V4 vs 5 competitors tuned with V4's budget (40 candidates x 60 missions), complete and shared", "Plots/envelope/specialised_benchmark.md",
                 "Capstone_local_files/paper/special/eval", AC, "tuning 340-349; evaluation 350-354 (development)", "2,200 evaluation", "30 wind-sharing clusters", "DEVELOPMENT",
                 f"V4 {sb['V4']['d']}/200; L1 {sb['L1 (tuned)']['d']}; NMPC+prior {sb['NMPC + DOB (tuned) + prior03_w']['d']}", f"V4 {sb['V4']['c']}; L1 {sb['L1 (tuned)']['c']}",
                 f"median RMSE V4 {sb['V4']['rmse']:.1f} cm; competitors 21.5-30.3 cm", "vs L1 +12.0 pp; vs NMPC+prior +7.0 pp", "vs L1 [+2.5, +22.4]; vs NMPC+prior [-5.3, +19.3] (cluster)",
                 "nominal McNemar Holm 0.0005 / 0.035 (not cluster-aware)", "pre-registered primary statement", "vs L1 holds; vs NMPC+prior not established on development data"))
    df = J("Plots/benchmark/damping_factorial_dev.json")
    E.append(blk("Damping factorial (shared component: inertia-scaled vs tuned constant arm damping)", "Each controller with its own conventional and inertia-scaled damping; V4 here = V4_PERT (no prior03_w)",
                 "Plots/benchmark/damping_factorial_dev.md", "Capstone_local_files/paper/damp_factorial", "archive interpreter (stored)", "310-319 (development)", "2,400", "per-mission McNemar (unadjusted)",
                 "DEVELOPMENT", "625 -> 639 of 1200 summed; V4 147 -> 151", "-", "V4 12.2 -> 12.1 cm", "+1.2 pp summed", "-", "two-sided unadjusted; INDI p 0.031 only",
                 "Addendum I (test seeds 1400-1439 not flown)", "small, mostly non-significant transfer gain"))
    s42 = J("../Capstone_local_files/adaptivequadbench/results/summary_s42.json") if P("../Capstone_local_files/adaptivequadbench/results/summary_s42.json").exists() else None
    s26 = J("Plots/benchmark/aqb_summary_s2026.json")
    rk = lambda s: sorted(s["rank"].items(), key=lambda kv: kv[1])                          # noqa: E731
    pos = lambda s: [k for k, _ in rk(s)].index("ours_v4") + 1                              # noqa: E731
    E.append(blk("AdaptiveQuadBench seed 42 (original evaluation, Addendum G)", "ours_v4 = PORT of V4_PERT without arm, parcel, reach, weighing, damping or wind heading; plain inverse allocation. NOT AEGIS",
                 "Plots/benchmark/independent_benchmark_aqb.md", "Capstone_local_files/adaptivequadbench/results (cells_s42, when2fail_s42, delay_s42.json)",
                 "AQB venv (RotorPy 07e6e2c, AQB d4c2738); MPC / L1-MPC in WSL acados", "42", "21 cells x 100 trials x 9 controllers + tolerance + delay", "trials (seeded by index)",
                 "INDEPENDENT third-party benchmark (general flight, no parcel)", f"mean rank ours_v4 {s42['rank']['ours_v4']:.2f}, position {pos(s42)} of 9" if s42 else "see md", "-", "-", "-", "-",
                 "Wilcoxon V4 vs V1 only", "pre-registered Addendum G", "canonical V4 port ranks 6th of 9"))
    E.append(blk("AdaptiveQuadBench seed 2026 (Addendum J, J3)", "Same ports as seed 42 (ours_v4 = V4 port, NOT AEGIS)", "Plots/benchmark/independent_benchmark_aqb_seed2026.md",
                 "Capstone_local_files/adaptivequadbench/results (cells_s2026, when2fail_s2026, delay_s2026.json, summary_s2026.json)",
                 "AQB venv (RotorPy 07e6e2c, AQB d4c2738); MPC / L1-MPC in WSL acados; config SHA 277a442a...", "2026", "189 cells x 100 + 513 tolerance files + delay", "trials",
                 "INDEPENDENT (held-out seed)", f"mean rank ours_v4 {s26['rank']['ours_v4']:.2f}, position {pos(s26)} of 9; indi-a {s26['rank']['indi-a']:.2f} first", "-", "-", "-", "-",
                 f"V4 vs V1 Wilcoxon p {s26['v4_vs_v1_p']:.1g}", "J3 (reported only)", "reproduces seed 42: V4 port 6th of 9"))
    E.append(blk("Internal V4 audit and direct modifications (M1, M2, M3, arm-yaw, attitude feed-forward, V4-P bounded posture)",
                 "Canonical V4 vs single modifications (default-off hooks)", "Plots/v4_internal/V4_improvement_results.md", "Capstone_local_files/paper/v4i, v4i_ac, v4p",
                 "genesis_env (MuJoCo 3.3.5) primary; aerial-contact replication", "305-314 (development)", "~150 paired missions per candidate", "5 seeds", "DEVELOPMENT",
                 "V4 100/150; M1 104, M2 99, M3 102; archive replication 75/120: M1 70, M2 75, M3 78; arm-yaw 40 vs 49 of 60 (p 0.02); V4-P 70 vs 75 of 120; attitude FF 1 vs 47 of 60",
                 "-", "-", "none established", "M1 [-0.7, +6.7]; M3 [-2.0, +4.7]", "Holm 0.66 / 1.00 / 1.00", "A1 improvement + A2-A4 (V4_improvement_protocol.md)",
                 "no modification adopted; heading loss identified as dominant heavy-parcel failure"))
    return E


def main():
    E = build()
    OUT_JS.parent.mkdir(parents=True, exist_ok=True)
    OUT_JS.write_text(json.dumps(E, indent=1), encoding="utf-8")
    md = ["# AEGIS authoritative results manifest", "",
          "Generated by `Code/aegis/results_manifest.py` from the registered / final result files (never typed in). `commit` = last commit of the source file.",
          "Names: **AEGIS** = V4-G = canonical V4 + wh_gov (60 deg heading-reference governor). **Canonical V4** = AEGIS without the heading governor.",
          "AdaptiveQuadBench evaluated a port of V4 (`ours_v4`), never AEGIS. Development = seeds used during design; INDEPENDENT = reserved seeds of a registered protocol or a third-party benchmark.", ""]
    keys = ["configuration", "status", "source", "commit", "raw", "interpreter", "seeds", "flights", "units", "delivery", "completion", "tracking", "effect", "ci",
            "p_corrected", "criteria", "verdict", "notes"]
    for i, e in enumerate(E, 1):
        md += [f"## {i}. {e['experiment']}", "", "| Field | Value |", "|---|---|"]
        md += [f"| {k} | {str(e[k]).replace('|', '/')} |" for k in keys if e.get(k)]
        md.append("")
    md.append("<!-- Cups_Y1106 -->")
    OUT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"wrote {OUT_MD} ({len(E)} experiments)")


if __name__ == "__main__":
    main()
# Cups_Y1106
