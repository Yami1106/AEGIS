# Gradual heading recovery (wh_gov): independent replication results

**Verdict: replicated.** The primary endpoint and all four gates were met, exactly as pre-registered in
`heading_replication_protocol.md` (commit b6a448a, written before any of these flights).
- Neither the protocol nor its runner (`Code/paper/v4i_hrep.py`) changed between that commit and scoring.
- Scored on 2026-11-30 with `v4i_hrep.py report`.
- No interim look, no extra flights, no re-tuning.

This is a **separate candidate entry**. It **never replaces canonical frozen V4**. The first test (`V4_heading_recovery_protocol.md`,
e284c2d) stays recorded as failing its criterion A1.

## Run

- 3600 flights: 2 arms x (1440 medium + 320 gate + 40 no-payload), all present.
- Archive interpreter (`aerial-contact`, MuJoCo 3.16.0). All jobs passed `v4i_manifest.verify_jobs` before launch.
- Seeds 360-399 and 1100-1119, never used before for this candidate.
- Gusts x2; conditions nominal, constant torque, oscillating torque, combined.
- Balanced profile, shared token budget, `run_jobs`. A restart watcher found nothing left to fly: the first pool had completed all
  3600 flights.
- Results: `heading_replication_results.json`. Figure: `fig_heading_recovery_vs_v4.png/.pdf`.

## Pre-registered criteria

| Criterion | Rule (as committed) | Result | Met |
|---|---|---|---|
| **Primary**: 0.2-0.4 kg delivery, 1440 pairs | one-sided 95 % seed-cluster bootstrap, 5th percentile > 0 | V4 1157, wh_gov 1244: **+6.04 pp**, 5th percentile **+4.44 pp** (two-sided 95 % [+4.10, +8.06]) | yes |
| (reported only) McNemar, medium | not used for the decision | 97 wins / 10 losses, exact p = 4.8e-19 | - |
| **G1** heavy non-inferiority (0.4 kg primary + 0.5 kg gate, 640 pairs) | difference >= -1 pp and two-sided 95 % lower bound > -3 pp | 501 vs 541: **+6.25 pp** [+3.45, +9.26] | yes |
| **G2** overall (all payload missions, 1760 pairs) | difference >= 0 | 1378 vs 1484: **+6.02 pp** [+4.41, +7.66] | yes |
| **G3** completion | >= V4 - 17.6 (1 % of 1760) | 1622 vs **1705** | yes |
| G3 path end | >= V4 - 17.6 | 996 vs **1062** | yes |
| G3 median RMSE (failed = 1 m) | <= 1.05 x V4 (16.71 cm) | 15.92 vs **15.62 cm** | yes |
| G3 pre-failure rotor saturation | <= V4 + 0.5 pp (1.64 %) | 1.14 vs **1.03 %** | yes |
| G3 no-payload median RMSE | <= 1.05 x V4 | 10.93 vs **10.93 cm** | yes |
| G3 no-payload completion | >= V4 - 1 | 40 vs **40** of 40 | yes |
| G3 median energy (both completed) | <= 1.02 x V4 (814.5 J) | 798.5 vs **798.2 J** | yes |
| G3 median duration (both completed) | <= V4 + 0.5 s | 19.56 vs **19.55 s** | yes |
| **G4** time with heading error > 60 deg | one-sided Wilcoxon p < 0.05 | mean 0.74 vs **0.41 s** per mission, p = 2.1e-123 | yes |
| G4 heading-loss episodes | one-sided Wilcoxon p < 0.05 | 1054 vs **538** episodes, p = 1.1e-70 | yes |

## Delivery breakdown (V4 / wh_gov)

| Parcel | Missions per arm | V4 | wh_gov | Difference |
|---|---|---|---|---|
| 0.1 kg (gate) | 160 | 106 (66 %) | 113 (71 %) | +4.4 pp |
| **0.2 kg** | 480 | 391 (81 %) | 422 (88 %) | +6.5 pp |
| **0.3 kg** | 480 | 380 (79 %) | 408 (85 %) | +5.8 pp |
| **0.4 kg** | 480 | 386 (80 %) | 414 (86 %) | +5.8 pp |
| 0.5 kg (gate) | 160 | 115 (72 %) | 127 (79 %) | +7.5 pp |

| Condition (gusts x2, all payloads) | Missions per arm | V4 | wh_gov | Difference |
|---|---|---|---|---|
| nominal | 440 | 358 | 379 | +4.8 pp |
| constant torque 0.10 N m | 440 | 343 | 380 | +8.4 pp |
| oscillating torque | 440 | 341 | 365 | +5.5 pp |
| combined | 440 | 336 | 360 | +5.5 pp |

The gain is positive at every mass and in every condition.

## Mechanism and side effects (all payload missions)

| Quantity | V4 | wh_gov |
|---|---|---|
| Heading-loss episodes (> 60 deg for >= 0.5 s) | 1054 | 538 |
| of which recovered (< 30 deg within 3 s) | 900 (85 %) | 482 (90 %) |
| Mean time with heading error > 60 deg per mission | 0.74 s | 0.41 s |
| Median heading error RMS | 25.0 deg | 23.8 deg |
| Median yaw moment requested / achieved (RMS) | 0.101 / 0.081 N m | 0.099 / 0.080 N m |
| Median yaw deficit (requested - achieved, RMS) | 0.033 N m | 0.031 N m |
| Median yaw-saturation time | 2.41 s | 2.34 s |
| Median tilt error RMS | 6.18 deg | 6.02 deg |
| Payload acceleration threshold exceeded (completed missions) | 244 | 221 |
| Median RMSE, both completed | 15.64 cm | 15.36 cm |
| Missions both arms fail: failure-time shift | 52 missions, median 0.0 s | |

**Reading.**
- wh_gov halves heading-loss episodes and the time spent > 60 deg off heading. It does so without asking for more yaw moment.
- The deficit falls slightly: a lost heading is no longer demanded back at once.
- Every side effect is neutral or slightly better.
- Where both arms fail, the failure time is unchanged. The gain comes from missions that no longer fail, not from failures postponed.

## Limits (stated, not hidden)

- **Gusts.** The replication covers gusts x2 only, under four conditions.
  - The first test's information at x1 (49 vs 50 of 50) and x3 (6 vs 8 of 20, 0.4 / 0.5 kg only) is small and not confirmatory.
  - No test covers x1.5 or x2.5.
- **Effect size.** The replication effect (+6.0 pp) is larger than the first test's (+3.75 pp overall, +2.6 pp medium). Sampling
  variation is the likely reason. Neither estimate is a fresh-seed result.
- **Interpreter.** Flights used the archive interpreter, and scoring used genesis_env. Scoring reads the stored logs, so the scoring
  interpreter does not affect the outcomes.
- **Status.** It stays a development result on development seeds. Any use of fresh seeds needs the user's approval. A draft
  confirmatory entry is in `addendum_K_whgov_candidate_DRAFT.md`.

<!-- Cups_Y1106 -->
