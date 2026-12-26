# Addendum J, amendment J-A1 (user-approved Nov 30 2026; written before any flight on seeds 1600-1639, AdaptiveQuadBench 2026 or grasp 4000-4009)

**Status and history.**
- **Original Addendum J:** registered at 75d167f (Nov 29 2026, 17:50 EST). Its text in `Code/paper/PREREGISTRATION.md` is **not edited**.
  This amendment is appended after it, with its own timestamp.
- **Draft:** `addendum_J_amendment1_DRAFT.md` (34ed5ac), kept for the record. This text supersedes it.
- **Approval:** the user approved items I1-I11 and J6 on Nov 30, subject to the checks recorded below, and asked for cluster-aware
  inference wherever missions are clustered. That request is item I12.
- **No J or K result informed it:** no J seed and no K seed has been flown (`final_preregistration_verification.md`, section 5).
- **Unchanged:** J's hypotheses, comparators, seeds, metrics and missions.
- **Job list unchanged:** 15,600 jobs, SHA-256 `65a8047528ef08022af19a4a616912ed9796d6f4e1dd91502b511dd75665ab05`. J-A1 changes only
  analysis rules and documentation, so no job definition changes.
- **K's results:** they never influence any J configuration, hypothesis or analysis rule.

## Items

**I1. NMPC (B) arm damping: zeta 0.8168** (`nmpc_track_setting.json`: w_pos 10.221, w_acc 0.8455, k_dob 4.5625, zeta 0.81685, inertia-scaled;
SHA-256 `f40800a2...`).
- **Check against development:** the B damping of INDI (0.8), L1 (0.25), Neural-Fly (0.5) and PID + I (0.5) is the damping
  factorial's choice. The factorial chose it on the same controller settings J uses for them.
- **NMPC differs:** the factorial's NMPC choice (0.5) was made on the frozen paper NMPC setting (w_pos 1.92, w_acc 0.89, k_dob 2.22).
  `damping_factorial_dev.md` records that this setting "loses track in most missions". J does not use it.
- **So 0.8168 is used:** it was tuned together with the tracking weights on NMPC's own tuning seeds. Using it leaves the competent
  tracking configuration unchanged.
- **Alternative not used:** substituting 0.5 would graft a value chosen for another setting. It would give job-list hash `e91fc169...`.
- **Affects:** HJ1b and HJ3 (NMPC).

**I2. NMPC (A) arm damping: conventional constant zeta 0.25** (`damping_conv` 0.25; factorial `nmpc_conv`), with the tracking setting's
w_pos, w_acc and k_dob.
- **Role:** NMPC (A) is HJ1's primary comparator, "NMPC as a complete system". It has conventional constant damping and none of V4's
  inertia-scaled damping.
- **Caveat (a stated limitation):**
  - 0.25 was selected in the factorial on the paper NMPC setting, and no conventional value was ever tuned with the tracking weights;
  - HJ1 may therefore understate a fully co-tuned NMPC;
  - HJ1b, which uses the co-tuned damping, is the comparison that does not have this caveat.

**I3. "2 m/s crosswind + gusts" = steady 2 m/s crosswind (0, 2, 0) m/s plus gusts x1** (`experiments.HANDLING_WINDS['cross']`, the
development convention).

**I4. Mass to load configuration.** Every parcel mass is flown with `parcel_mass` = that mass, on the nearest standard load key. This is
the grasp_ml convention, verified in development.
- The load key selects the flight seed's load index and the base payload model, and `parcel_mass` sets the true mass.
- One wind realisation per seed x path x load key.

| Parcel mass (kg) | Load key | Used in |
|---|---|---|
| 0.075 | 0.1 | core, subsets, mass split |
| 0.125 | 0.1 | mass split |
| 0.175 | 0.2 | core, subsets, mass split |
| 0.225 | 0.2 | mass split |
| 0.275 | 0.3 | core, subsets, mass split |
| 0.325 | 0.3 | mass split |
| 0.375 | 0.4 | core, subsets, mass split |
| 0.425 | 0.4 | mass split |
| 0.475 | 0.5 | core, subsets, mass split |
| 0.525 | 0.5 | mass split |

**Core offsets:**
- centred (0, 0, 0);
- outward 5 cm along the arm's forward axis, (0.0406, 0, -0.0292) m (`HANDLING_OFFSETS['outward']`).

**I5. Subset grid:**
- 20 seeds (1600-1619) x 2 paths (zigzag with an abrupt stop, zigzag with smooth braking) x 5 masses (0.075-0.475 kg);
- centred payload, gusts x2;
- 200 missions per condition; 6 conditions x 3 configurations (V4, L1 (A), INDI (A)) = 3,600 flights.

**I6. Subset conditions** (exactly the committed development definitions; `addj_design.SUBSETS` = `v4i_common.CONDS`):

| Condition | Parameters |
|---|---|
| torque_const | 0.10 N m persistent torque |
| torque_osc | 0.10 N m amplitude at 0.5-3 Hz |
| motor10 | motor errors ±10 % |
| combined | 0.06 N m constant + 0.05 N m at 0.5-3 Hz, motor ±10 %, payload offset 3 cm at the seeded angle r: 0.03 (cos r · (0.812, 0, -0.583) + sin r · (0, 1, 0)) m, with r from the flight seed + 555 |
| noise2 | sensor noise x2 |
| lat20 | +20 ms latency |

**I7. Energy logging: `v4p_log`.**
- **What it is:** a logging-only hook, applied outermost, on every core and subset job.
- **Verified observational** (`addendum_J_I7_logging_check.json`): two stored canonical-V4 development flights flown **with** the hook were
  re-flown **without** it. The state log, failure time, blow-up flag, rotor-force maximum and handling record are all bit-identical.
- **What that rules out:** any change to the controller, the physics, the random-number consumption, or the 500 Hz simulation timing.
  Every step and its time stamp are in the log.

**I8. Mass-estimation training, frozen** (`addendum_J_I8_training_freeze.json`):

| Item | Frozen as |
|---|---|
| Training data | the four priors' `train30` sets (p03, p00, p015, p045): seeds 2000-2029; masses 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.55 kg; gusts x1 / x2; 3,360 missions |
| Data fingerprint | SHA-256 `d096be02...` |
| Estimator | `grasp_ml_eval._residual_ridge`, pooled over the four priors (keys prefixed by the prior) |
| Physics calibration | linear fit of the transient vertical signal |
| Residual model | ridge on [features, physics estimate] |
| Lambda | chosen from {0.1, 1, 10, 100, 1000} by 5-fold leave-seed-group-out CV |
| Prediction interval | conformal, folds from `default_rng(0)` |
| Output | clipped to [0, 1] kg |
| Horizons | 50 and 100 ms |

**Separation:**
- Training seeds 2000-2029 and the development selection seeds 3000-3009 share no seed with the final split 4000-4009.
- The final split: 10 masses 0.075-0.525 kg, winds g1 / g2 / head / cross, four priors.

**I9. HJ4 test.**
- **Sign convention:** d = |ridge error| - |physics error| per test flight, so negative favours the ridge.
- **H1:** the mean of d is below 0.
- **Test:** an exact one-sided sign-flip randomisation test of the 10 per-seed means of d (all 2^10 sign patterns).
- **Why it is valid:** it is exact under the null that each independent seed's mean difference is symmetric about 0. Seeds are
  independent (design check).
- **CI:** a t interval on the 10 per-seed means.
- **Holds:** iff the Holm-adjusted p < 0.05 **and** the CI upper bound < 0.
- **Replaced:** the draft's "share of uncentred bootstrap differences ≥ 0" is not a valid null p-value and is replaced. The seed-bootstrap
  percentile CI is supplementary.
- **Smallest attainable one-sided p:** 1/1024.

**I10. Hypotheses and families (complete enumeration):**

| Family | Hypotheses | Sidedness | Correction |
|---|---|---|---|
| F-J1 (primary) | HJ1: V4 > NMPC tracking (A); HJ1b: V4 > NMPC tracking (B); core, 800 matched missions | one-sided | Holm over 2 |
| F-J1c (secondary) | HJ1c-INDI, HJ1c-L1, HJ1c-Neural-Fly, HJ1c-PID + I: V4 > each (A) | one-sided | Holm over 4 |
| F-J3 | HJ3-NMPC, -INDI, -L1, -Neural-Fly, -PID + I: B vs A for each | two-sided | Holm over 5 |
| F-J4 | HJ4-50 ms, HJ4-100 ms: ridge MAE < physics MAE | one-sided | Holm over 2 |
| Reported only | AdaptiveQuadBench seed 2026 (mean rank, median RMSE per cell, trials beyond 1 m and 5 m); disturbance and sensor subsets; per-mass results; secondary metrics (completion, exceedances, saturation, energy, duration, grasp-transition peaks); tracking RMSE (completed and failure-inclusive) | - | none |

**I11. HJ1 success (exact definition).**
- **HJ1:** H0: P(V4 delivers) ≤ P(NMPC tracking (A) delivers) over the 800 core matched missions; H1: P(V4 delivers) > P(NMPC (A)
  delivers). HJ1b is the same with NMPC tracking (B).
- **Metric:** `score.delivered` (1 m rule; payload acceleration ≤ 0.5 g for 50 ms).
- **Effect:** V4 minus comparator delivery rate, in percentage points.
- **Supported:** Holm-adjusted (over HJ1 and HJ1b) one-sided cluster p < 0.05 **and** the 95 % seed-cluster CI lower bound > 0.
- **Meaningful:** supported **and** point difference ≥ 5 pp.
- **Superiority claim** over NMPC tracking: requires supported **and** meaningful.
- **Contradicted:** if the CI upper bound < 0.

**I12. Cluster-aware primary inference (new; the user's Nov 30 requirement).**
- **Why:** J's missions are clustered. Every shared wind realisation lies inside one flight seed: 20 seed clusters in the core and
  subsets, 10 in the mass split.
- **Test, for F-J1, F-J1c and F-J3:** the exact sign-flip randomisation test of the per-seed paired sums. This is the clustered-McNemar
  statistic of Durkalski et al. (2003), with all 2^20 sign patterns enumerated.
- **CI:** a t interval (df 19) on the per-seed mean paired differences. Cluster sizes are equal (40 core missions per seed). With 20
  clusters a percentile bootstrap undercovers.
- **Supplementary only:** the ordinary exact McNemar p and the seed-bootstrap percentile CI.
- **Rules:** HJ1c holds iff Holm p < 0.05 and CI lower > 0. HJ3 is significant iff Holm p < 0.05 and the CI excludes 0.
- **Implemented in** `addj_analysis.py`. The dev dry run reproduces every development count and MAE.

**J6. K reserved seeds: 24000-24799**, as approved on Nov 30.
- The final K uses exactly these seeds. An earlier K draft planned secondary sets on 24800-25019; the final K does not use them.
- J's seed check now uses K's exact seed set.
- No overlap with J's seeds: 1600-1639 (1620-1639 reserved, unused), AdaptiveQuadBench 2026, grasp 4000-4009.

## Frozen artefacts and execution

**Job lists:**

| Set | Jobs | SHA-256 |
|---|---|---|
| J total | 15,600 | `65a80475...` |
| core | 8,800 | `9b285456...` |
| subsets | 3,600 | `680d0bfe...` |
| mass split | 3,200 | `95ca78be...` |

**AdaptiveQuadBench seed 2026:**
- nine controllers with the original `ours_v4` port; config hash `277a442a...`;
- AdaptiveQuadBench commit d4c2738, rotorpy commit 07e6e2c.

**Settings hashes:**
- `damping_factorial_setting.json` `e2ea43e4...`;
- `config.json` `5b0b613c...`;
- canonical V4 manifest `b3b18fad...`.

**Runner:** `addj_run.py` refuses to start before K is registered, and without `--launch`, a matching hash and the archive interpreter.

**Order (approved):**
1. Addendum K core + K9.
2. K's validity gates and frozen analyses.
3. J, as soon as the shared compute budget permits.
4. AdaptiveQuadBench seed 2026 and the mass split, which are part of J.

**Compute:** about 7 h on 12 workers under the balanced profile. If time threatens Dec 4, the registered primary evaluations run first
and the status of the remaining secondary evaluations is reported. No condition is dropped based on results.

<!-- Cups_Y1106 -->
