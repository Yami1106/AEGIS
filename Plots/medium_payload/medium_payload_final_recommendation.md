# Final controller recommendation for the Dec 4 submission (Nov 30 2026, development evidence only)

## Recommendation

**Controller under test: canonical frozen V4, unchanged.**
- **Definition:** `ours` + `config.json` (zeta 0.8007) + `V4_PERT` + `prior03_w`.
- **Code:** commit a5c377d.
- **Manifest:** `Plots/benchmark/addendum_J_v4_manifest.json`, SHA-256 b3b18fad….
- **Interpreter:** the `aerial-contact` interpreter (MuJoCo 3.16.0).
- **Scope:** it is the only controller in Addendum J and in claims A-D of Addendum K.

## Why V4, and why unchanged

**Evidence for V4 on the application (0.2-0.4 kg, strong gusts):**
- **Delivery:** the most deliveries against every application-tuned competitor (142 of 200 vs 87-128).
- **Complete system:** +12 pp [+2.5, +22.4] over tuned L1.
- **Tracking:** the lowest error, 16 vs 21-30 cm, both on jointly completed missions and failure-inclusive.
- **Completion:** the highest completion.

**Every proposed modification failed its committed development criterion, except one:**
- the failures: W1; the V5 torque observers; M1 / M2 / M3; arm-yaw assist; bounded posture; ML mass integration;
- the exception, wh_gov, is handled below.

**Freezing protects the test.** Freezing V4 before any reserved seed keeps J and K confirmatory.

## Gradual heading recovery (wh_gov, 60 deg)

**Replication:** passed every pre-registered criterion (`heading_replication_results.md`).
- Primary: +6.04 pp, one-sided 5th percentile +4.44 pp.
- Heavy: +6.25 pp. Overall: +6.02 pp.
- No harm; heading-loss episodes halved.

**Status:** a **separate candidate entry**, never a substitute for canonical V4.
- If the user approves K9 (1600 extra flights, about 40 min), it is tested as HK-opt against canonical V4 on K's primary missions:
  - its own family, alpha 0.05;
  - reported only as "a candidate revision of V4".
- K9 also needs the two replica sanity flights on development seeds, which require approval.
- If K9 is not approved, wh_gov is reported as a replicated development result only.

**Its known limits:** tested at gusts x2 only, and its first test failed (A1).

## Other components

**Residual ridge mass estimator:** a separate estimation result, HJ4 in J.
- It is not used in flight control.
- Development showed every integration lowers delivery.

**Arm damping, the mass prior and the payload-aware reach:** unchanged as in V4.
- The ablation evidence is in `Plots/benchmark/consolidated_ablation.md` (development, non-additive).

## Closed for this submission

No further controller development, tuning sweeps, RL or ML in flight control, and no work on the AdaptiveQuadBench rank.
<!-- Cups_Y1106 -->
