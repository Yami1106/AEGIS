# Gradual heading recovery (wh_gov): independent pre-registered development replication

Written 2026-11-29 and committed before any flight described here. The user's approval (relayed): one additional, independently
pre-registered development replication; preserve that result; do not retrospectively declare the candidate successful; freeze the
configuration, including the 60-degree limit; no additional heading limits.

The earlier test (`V4_heading_recovery_protocol.md`, e284c2d) **stays recorded as failing A1**. Nothing here changes it.

## Configurations (frozen; archive interpreter `aerial-contact`; every job passes `v4i_manifest.verify_jobs`)

- **V4:** canonical frozen V4.
- **wh_gov:** exactly as tested before: the wind-aware heading replica (bit-identical at defaults) with the target kept within ±60 deg
  of the current heading. No other change, no other limit.

## Seeds (never used to select or test this candidate)

360-399 and 1100-1119: 60 development seeds. Checked: no stored flight and no code reference in this repository's branches or in
`../Capstone_local_files`.

Avoided:
- 300-339;
- 340-354 (envelope tuning and benchmark);
- 400-435 (Neural-Fly training);
- every reserved seed: 1300-1319, 1400-1439, 1600-1639, 4000-4009, 23000-23029, 24000-24019, AQB 2026.

## Endpoints

**Primary (application level).** Delivery of 0.2 / 0.3 / 0.4 kg parcels in strong gusts (x2), under nominal, constant torque
(0.10 N m), oscillating torque (0.10 N m, 0.5-3 Hz) and combined disturbance (torque + motor ±10 % + 3 cm offset). Both paths, all 60
seeds: 1440 paired missions per arm.

The application is restricted to gusts x2 because:
- it is the stated use case;
- in the previous test all of the effect came from the x2 conditions (crosswind 46 vs 46, gusts x1 49 vs 50).

This is fixed now.

**Safety and generalisation gates** (the original full-range requirements, as before):
- 0.1 and 0.5 kg parcels under the same four conditions, on seeds 360-379: 320 missions per arm;
- no payload at gusts x1, seeds 360-379: 40 missions per arm.

**Total flights:** 2 x (1440 + 320 + 40) = **3600**.

## Sample-size justification (fixed before any flight; never increased)

Method (`replication_power*.json`):
- Monte Carlo power from the previous test's paired outcomes on the primary set: medium, gusts x2, seeds 315-319, 120 pairs, +9 / -5,
  effect +3.3 pp.
- Whole flight seeds are resampled (each seed = 2 paths x 3 masses x 4 conditions), so within-seed correlation is kept. The observed
  design effect is 2.6: outcomes in a seed-path-mass cluster are strongly correlated across conditions.
- The planned test is applied to each simulated replication (300 replications per size).

| Seeds | Medium missions per arm | Power: McNemar p < 0.05 and two-sided bootstrap lower bound > 0 | Power: **one-sided cluster-bootstrap test (chosen)** |
|---|---|---|---|
| 30 | 720 | 0.31 | 0.52 |
| 40 | 960 | 0.45 | 0.71 |
| 50 | 1200 | 0.60 | 0.79 |
| **60** | **1440** | 0.71 | **0.85** |
| 70 | 1680 | - | 0.92 |

- **Chosen: 60 seeds, 1440 paired medium missions per arm, power 0.85** for the previously observed effect.
- **Caveat:** the observed effect is itself a noisy estimate, and selection makes it optimistic. Power for a true effect half as large
  is much lower: **0.24** at 60 seeds (same simulation, with two observed wins turned into ties; `replication_power_x2_onesided.json`). A null result therefore rules out effects of about +3 pp or more with high
  probability, but not small ones.
- **Deadline:** 3600 flights fit before the evening of Nov 30 at the balanced profile, sharing the budget with the envelope benchmark,
  which has priority.

## Primary test, CI method, multiplicity

**Primary.** Difference in medium delivery (wh_gov - V4) over the 1440 paired missions.
- One-sided 95 % cluster bootstrap (10,000 resamples of flight seeds; percentile method).
- **Pass if the 5th percentile is > 0.**
- One-sided, because this is a replication with a pre-specified direction.
- The exact McNemar p and the two-sided 95 % interval are **reported, not used** for the decision. McNemar ignores the clustering.

**Gates (all must hold; intersection-union, so no alpha adjustment):**
- **G1 heavy non-inferiority** (0.4 kg from the primary set + 0.5 kg from the gate set): difference >= -1 pp point estimate, and
  two-sided 95 % seed-cluster lower bound > -3 pp.
- **G2 overall** (all payload missions): difference >= 0 point estimate.
- **G3 no harm** (all payload missions unless stated):
  - completion >= V4 - 1 % of missions;
  - path end >= V4 - 1 %;
  - median RMSE (failed = 1 m) <= 1.05 x V4;
  - pre-failure rotor saturation mean <= V4 + 0.5 pp;
  - no-payload median RMSE <= 1.05 x V4 and completion >= V4 - 1;
  - median energy (both completed) <= 1.02 x V4;
  - median duration <= V4 + 0.5 s.
- **G4 mechanism:** heading-loss episodes per mission lower, and time with heading error > 60 deg lower (one-sided Wilcoxon on paired
  missions, both p < 0.05).

**Verdict:**
- **Replicated** = primary pass and G1-G4 hold. It is then a separate candidate entry for the final report, never a substitute for frozen
  V4. Any fresh-seed use needs the user's approval.
- **Otherwise: not replicated, and the candidate is closed permanently for this submission.**

## Reported

- delivery overall, medium, heavy, per mass, per condition (gusts x2; the x1 / x3 information is from the earlier test);
- heading loss and recovery (episodes > 60 deg for >= 0.5 s, recovered < 30 deg within 3 s, time > 60 deg, heading error RMS);
- requested vs achieved yaw moment and the yaw room;
- yaw-saturation time;
- rotor saturation, tracking RMSE (failed = 1 m; and both completed), tilt error;
- threshold exceedances, path end, energy, duration;
- for missions both arms fail, the failure-time shift.

## Execution

- One run, no interim analysis, no extension, no re-tuning.
- Instrumented every 2nd control step (analysis only).
- Balanced profile, shared token budget, `run_jobs` only.

<!-- Cups_Y1106 -->
