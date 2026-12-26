# FINAL CLAIMS AUDIT: AEGIS report, presentation and summaries

**Audited (Dec 1 2026):**
- `Code/aegis/report/` (LaTeX report);
- `AEGIS_Final_Presentation.pptx` (slide text, chart data and speaker notes);
- `AEGIS_Executive_Summary.md`;
- `AEGIS_Defense_Preparation.md`;
- `AEGIS_Final_Recommendation_and_Limitations.md`;
- `AEGIS_claims_vs_evidence.md`;
- `README.md`.

**Sources of truth:**
- the registered analyses: `Plots/envelope/addendum_K_analysis.json`, `Plots/benchmark/addendum_J_results.json` and `aqb_summary_s2026.json`;
- the development reports listed in `AEGIS_results_manifest.md`.

## 1. Automated number checks: 30 / 30 pass

**Method** (`Code/aegis/claims_audit.py`): every expected string is computed from the registered JSON and searched for in each document
that states it. Raw output: `FINAL_CLAIMS_AUDIT_checks.json`.

| Claim | Expected (from JSON) | Documents checked | Result |
|---|---|---|---|
| AEGIS / canonical V4 / L1 / NMPC+shared delivered (K) | 1201 / 1104 / 886 / 998 of 1600 | report, slides, summary, claims table | pass |
| AEGIS vs L1 | +19.7 pp [+17.3, +22.1] | report, slides, summary, claims table | pass |
| AEGIS vs NMPC+shared | +12.7 pp [+10.4, +15.1] | same | pass |
| AEGIS vs canonical V4 | +6.1 pp [+4.8, +7.4]; 109 vs 12 discordant | report, slides, summary, recommendation, claims table, defense | pass |
| Completion / exceedance regressions | [+4.3, +6.8] / [−1.8, +0.8] | report, slides, recommendation, claims table | pass |
| V4 vs L1 (HK-A); V4 vs NMPC+shared (HK-B) | +13.6 pp; +6.6 pp [+4.5, +8.8] | report, claims table, slides, defense | pass (HK-A was added to the report during this audit) |
| Thresholds | AEGIS w90 2.75 [2.64, 2.86], w95 2.34; V4 w90 2.51 | report, slides, summary, claims table | pass |
| AEGIS completed (descriptive) | 1441 | report, defense | pass |
| J HJ1b | −0.6 pp [−5.9, +4.6]; 609 vs 614 | report, slides, summary, recommendation, claims table, defense | pass |
| J HJ1 | +8.1 pp | report, claims table | pass |
| HJ4 | ridge 30.3 g, physics 95.4 g at 50 ms | report, claims table | pass |
| AdaptiveQuadBench V4 port mean rank (seed 2026) | 5.29 | report, slides | pass |
| Latency subset | 0 of 200 | report, slides, defense, recommendation | pass |

## 2. Wording rules

| Rule | Result |
|---|---|
| "slip" only in negated form ("never slipping") | pass: no unnegated occurrence |
| AdaptiveQuadBench never attributed to AEGIS | pass. One flagged hit is the B8 slide footer, which contains the project name "AEGIS". Every AQB sentence says "V4 port" or "evaluated canonical V4 / never AEGIS". |
| No unnegated hardware, deployment or universal-superiority claim | pass. Flagged hits checked by hand: "hardware-limited" (a failure cause), "Control versus hardware limits" (heading), "Hardware transfer" (a limitation), "Hardware validation" (future work). |

## 3. Manual checklist

| Item | Check | Status |
|---|---|---|
| Abstract numbers | Each traced to K9 F2 / F3, K D, J HJ1b, HJ4 or AQB | verified |
| Denominators | K: 1600 (AEGIS, V4, L1, NMPC+shared), 800 (others); J: 800; HJ4: 3200; replication: 1440 / 1760 | verified |
| Confidence intervals | K: seed-cluster bootstrap (2000); J: t interval over 20 seeds; replication: seed-cluster bootstrap | verified, labelled |
| Significance claims | Only Holm p < 0.05 AND CI > 0 is called "supported"; HJ1b is "inconclusive, not equivalence" | verified |
| Equations | Section 4 checked line by line against `quadrotor_sim.SE3Controller`, `extra_wind_aware._observe`, `harness._acc_cap`, `_att_stiffness`, `_yaw_integral`, `_wind_heading`, `v4i_hooks._attach_wind_heading`, `real_sim.allocate`, `armature_damping.ArmDampEnv`, `extra_reach.phi_max`, `calibrated_load.CalibratedAnalytic` and `payload_handling` | verified (one sign corrected, see section 4) |
| Citations | All 21 bibliography entries checked against the publisher or arXiv record | verified (one co-author list corrected; two unverified DOIs removed) |
| Figure labels | Every data figure tagged INDEPENDENT / DEVELOPMENT / DESCRIPTIVE; diagrams tagged CONCEPTUAL; representative flights chosen by stated fixed rules | verified |
| Controller configurations | AEGIS = V4 + `wh_gov` 60 deg (manifest ed16b669…); canonical V4 manifest b3b18fad… | verified |
| Seed ranges | K 24000–24799; J 1600–1619 / 4000–4009; replication 360–399, 1100–1119; first test 315–319; tuning 340–349; benchmark 350–354; battery 300–304 | verified |
| Development vs independent | Every number marked by source; development results never presented as independent | verified |
| AEGIS vs canonical V4 | AEGIS results only from K9 and the heading tests; J, AQB, benchmark, battery and envelope results attributed to canonical V4 or the V4 port | verified |
| Complete system vs shared component | Labelled in every table, figure and slide | verified |
| Envelope selection disclosure | "chosen after development" appears in the report, slides, summary and defense | verified |
| Simulation-only disclosure | Abstract, limitations, conclusion, every summary | verified |

## 4. Corrections made during preparation and audit

1. **Rotational dynamics sign** (report eq. 2): the thrust acting at the body produces −r_c × f e3 about the CoM, which the controller cancels with +r_c × f e3.
2. **J core description** (claims table, manifest): masses 0.075–0.475 kg (not 0.525); two zigzag paths; centred or 5 cm outward parcel; gusts ×2 or a 2 m/s crosswind with gusts ×1.
3. **Governor illustration:** the error can exceed 60° while the body turns faster than the 45°/s command rate. The earlier wording ("bounded near 60°") was wrong.
4. **Wüest et al. (ICRA 2019) co-authors:** Kumar and Loianno, not Floreano.
5. **Bibliography:** the DOIs for Kamel 2017 and Mellinger 2011 were removed because they could not be verified.
6. **HJ4 caveat:** the registered physics baseline uses one calibration pooled over four priors, which inflates its error. Against per-prior calibration (development) the gain is 5–8 g. Stated wherever HJ4 is quoted.
7. **HK-A:** the canonical V4 vs L1 result (+13.6 pp) was missing from the report and has been added.
8. **Slide 13:** the "−0.6 pp" exceedance stat was replaced with the completion gain, to avoid confusion with J's −0.6 pp HJ1b.
9. **Figure 8:** fitted curves include the S-x1 missions wherever the registered fit used them, so the registered w90 ticks match the curves.
10. **Seed-2026 AQB report:** kept separate from the seed-42 report (`independent_benchmark_aqb_seed2026.md` vs `independent_benchmark_aqb.md`), with the generator's hard-coded "seed 42" label corrected.

## 5. Residual risks

**LaTeX not compiled locally.**
- There is no TeX engine on this machine, and Overleaf was the chosen route.
- `Code/aegis/latex_lint.py` passes: braces, environments, references and labels, citation keys, figures, unescaped %, non-ASCII.
- Remaining risk: compile-time issues the lint cannot see. Compile on Overleaf and inspect the PDF.

**Secondary numbers typed into text.**
- These come from the manifest and the claims table and were spot-checked.
- Only the 30 headline numbers above are verified automatically.

**Descriptive statistics** (completion, exceedances, tracking medians, energy, controller time):
- they come from the frozen loader on the registered flights, but are not registered claims;
- they are labelled descriptive everywhere.

**Verdict.** No failed hypothesis is reported as supported. No preliminary result is presented as final. No simulation result is
presented as physical validation. No AEGIS performance is inferred from canonical-V4-only experiments. No negative finding is omitted.

<!-- Cups_Y1106 -->
