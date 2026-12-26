# Comparison-validity matrix: which V4 each earlier comparison actually used

**Canonical V4** (`v4_manifest.json`, checked automatically by `v4i_manifest.verify`):
- method `ours`, `config.json` (arm zeta 0.8007);
- `V4_PERT` (wind heading, heading integral t_i 0.5, cap 0.40 g while carrying, att_wn 8.8835, pos_ki 4);
- handling `prior03_w`: 0.3 kg prior from the grasp to 5.6 s, carrying wrist +0.6 rad.

**Reading the matrix:**
- **Matched**: both arms have the same configuration apart from the factor under test.
- **Incomplete V4**: the comparison is internally matched but its V4 lacks `prior03_w`. The conclusion holds for `V4_PERT` and is
  untested for complete V4.
- **Mismatched**: the arms differ in more than the factor under test.

Traced from the code that built each job (`experiments.py`, `benchmark.py`, `v5_dev.py`, W1 / V4-P runners). Nothing was re-run for
this table.

| Study (data) | V4 used | Comparator(s) used | Validity | Conclusions affected |
|---|---|---|---|---|
| W1 Stage A (`w1_dev/stageA`, seeds 310-314) | `V4_PERT` only (W1's own caveat) | W1; NMPC / L1 / INDI with `BASE_PERT` (no handling) | **Incomplete V4** (matched among the four, none with handling) | "W1 58 vs V4 51". "V4 26/40 light reach-transition exceedances, bounded profile removes all": true for `V4_PERT`; complete V4 has 2/40 (V4-P) |
| V4-P Phase 1 (`v4p/phase1`) | complete V4 | V4 + bounded posture | **Matched** | V4-P failed its criteria (70 vs 75). Valid, closed |
| Torque observer, Addendum H / H2 (MuJoCo delivery, seeds 300-319; AQB seed 7) | `DEPLOYED+ki4+task` = `V4_PERT` | the same + torque observer | **Incomplete V4** (matched pairs) | "Observer costs 6-64 deliveries" holds for `V4_PERT`; with the prior and wrist, untested. AQB part unaffected (no parcel) |
| V5 stage 1 (`addf_dev` delivery, `v5_battery`) | `V4_PERT` | candidates on `V4_PERT` (matched); **INDI and L1 in the battery with an empty pert** (no wind heading, no heading integral, no cap, no handling; `v5_dev.obs_jobs`) | Candidates: incomplete V4. **Battery V4 vs INDI / L1: mismatched mission layer** | "Disturbance battery V4 75-82 vs INDI 42-46, L1 48-58 of 100" compares V4 with its shared mission-layer components against baselines without them. It is not the matched comparison used elsewhere (`BASE_PERT`). Needs re-statement or re-flight before it is reported as a controller comparison |
| ML integration (`handling_ml_dev`, `ml_options*`, Options A/B 2240 missions, `mass_use_dev`) | complete V4 (`prior03_w` base; estimators replace the prior) | same base + estimator | **Matched** | "No rapid-estimate integration beats V4's prior rule (1963 vs 1749 / 1727)" stands |
| CoM balancing (`handling_balance_dev`, `balance_close*`) | complete V4 | `prior03_w` + balancing rule; baselines with `BASE_PERT` + the same handling rule | **Matched** | Stands |
| Handling feasibility stages 1-5 (`handling_*`) | complete V4 vs v4mon / v4mon_w / oracle | same | **Matched** (decomposition arms) | Stands. These flights contain the stored 2-of-4 decomposition (see `V4_improvement_results.md` section 2) |
| Arm damping factorial (`damp_factorial` dev 310-319 / test 1400-1439; "625 -> 639 of 1200") | `V4_PERT` (zeta grid) | baselines with `BASE_PERT` (no handling) | **Incomplete V4** (matched shared-component experiment) | The transfer result stands as a shared-component result. Its "V4" rows are not complete V4 |
| Specialized transport benchmark, development (`damp_factorial/dev`, seeds 310-319: V4 151, NMPC-track 141, L1 129, INDI 122 of 200) | `V4_PERT` (no prior, no wrist) | `BASE_PERT` (no prior) | **Incomplete V4**, and **not the configuration planned for the test**: Addendum J gives every controller the 0.3 kg prior | The choice of the "strongest baseline" for HJ1 (NMPC, from 141 vs 151) was made on prior-less configurations. The ranking with the prior is untested in development |
| Addendum F / G delivery mission (`addf_dev` 300-319, `addf_test` 1200-1219) | `V4_PERT` | V1 / V3 variants | **Incomplete V4** (matched) | The position-integral selection stands for `V4_PERT` |
| AdaptiveQuadBench (seed 7; seed 2026 pending) | port of `V4_PERT` without arm / parcel layers | other controllers | **Matched in scope** (no parcel). The port lacks V4's yaw-last allocator (`V4_internal_audit.md` 6) | V4's 6th place: partly a port difference under saturation (untested) |
| Pending pre-registered MuJoCo tests: Addendum H (23000-23029, 1300-1319), Addendum I (1400-1439) | `V4_PERT` (h_mission_jobs, `_damp_jobs`) | as pre-registered | Defined on **incomplete V4** | If "frozen V4" means `V4_PERT` + `prior03_w`, these tests evaluate a different V4. **User decision** (not touched here) |
| Addendum J draft (1600-1639) | text: `V4_PERT` + 0.3 kg prior. **It omits the 0.6 rad carrying wrist**, which `prior03_w` contains. Says "arm zeta 1.0 as frozen" | baselines with the same 0.3 kg prior | Draft inconsistent with the runtime V4 | Runtime V4 zeta is **0.8007** (`config.json`, read live). The wrist must be stated. **User decision** |

**Cross-cutting caveat (Phase 0).** Stored flights do not reproduce bit for bit in the only interpreter found here with MuJoCo + scipy
(`genesis_env`): about 10 of 120 outcomes flip on floating point. Comparisons between stored arms of one study (same interpreter) are
paired. Stored arms must not be paired with new flights.

**Summary.**
- **Valid matched comparisons with complete V4:** V4-P; the ML integration and Options A/B; CoM balancing; the handling feasibility
  stages.
- **Comparisons whose "V4" lacks `prior03_w`:** W1; the torque observer and V5; the damping factorial and its 200-mission transport
  set; Addenda F, H and I.
- **Mission layer mismatched:** the V5 disturbance battery against INDI / L1.

**No re-runs here.** The prior / wrist decomposition (amendment 1) measures how large the configuration difference is on the evaluation
missions. Re-running the affected comparisons with complete V4 is listed as a follow-up for the user to decide.

<!-- Cups_Y1106 -->
