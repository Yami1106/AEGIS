# Medium-payload (0.2-0.4 kg) failure analysis of canonical V4

**Data.** Canonical frozen V4 flown in the archive interpreter (`aerial-contact`) with the non-intrusive instrumentation: controller
internals at 500 Hz, bitwise-neutral.

| Source | Seeds | Medium missions |
|---|---|---|
| M3 Stage 1 V4 arm | 300-304 | 190 |
| Stage A | 310-314 | 40 at 0.3 kg |
| Yaw study | 305-309 | 20 at 0.4 kg |
| Heading test V4 arm | 315-319 | 190 |
| **Total** | | **440** missions, **58** not delivered |

Conditions: nominal, constant / oscillating torque, combined (gusts x2), crosswind, gusts x1 and x3.

Harness-log-only sets (no controller internals) give symptom timing, not causes:
- the like-for-like battery (300 medium missions, 25 failures);
- envelope M1 (200, 31 failures);
- envelope M2 (120, 23 failures).

**Method.** The first observed event (symptom) is the earlier of:
- the payload acceleration threshold exceeded (0.5 g for 50 ms);
- a crash rule.

Its phase, and the dominant payload-acceleration component at the peak (translation, body rotation, arm-relative; the decomposition
reproduces the scoring signal), are recorded separately from the **mechanism**. A mechanism is assigned only from evidence in the
preceding second, by a fixed rule order (`v4i_medium.classify`):

1. path-end reference stop (zigzag, 18.45-19.0 s);
2. pickup (5.0-5.5 s);
3. reach / mass transition (a mass-estimate step < 0.4 s before, 5.5-7 s);
4. heading loss (heading error > 60 deg with the yaw request clipped > 25 % of the time);
5. roll / pitch rotor saturation > 20 %;
6. acceleration cap active > 50 % with translation dominant;
7. body-rotation-dominant;
8. arm-dominant;
9. translation-dominant (horizontal / vertical);
10. otherwise unresolved.

Per-mission records: `medium_payload_failures.json`.

## Counts (instrumented, 58 failures)

| Mechanism | All | 0.2 kg | 0.3 kg | 0.4 kg | Typical symptom (first event) | Minimal V4 change that could recover it |
|---|---|---|---|---|---|---|
| **Heading loss** with yaw saturation | **37 (64 %)** | 4 | 13 | 20 | crash or exceedance in the carrying phase, body-rotation-dominant peak | Heading-reference management (gradual recovery): **tested**, recovers some (below) |
| Path-end reference stop | 9 (16 %) | 1 | 5 | 3 | exceedance at 18.5-19 s; translation / arm peak | Smooth the zigzag's velocity step: a mission-reference change, not a V4 change |
| Translation with the acceleration cap saturated | 6 (10 %) | 0 | 0 | 6 | exceedance / crash in strong gusts; 4 of 6 at gusts x3 | A higher cap trades against the threshold it protects; mostly outside the stated x2 range |
| Body rotation without heading loss | 6 (10 %) | 0 | 1 | 5 | exceedance, body-rotation-dominant | No specific verified cause |
| Pickup / reach / mass transition | 0 | | | | | Already handled by V4's 0.3 kg prior (decomposition: 26-33 -> 3 failures) |
| Roll / pitch rotor saturation as first cause | 0 | | | | | |
| Unresolved | 0 | | | | | |

**By condition.**
- Heading loss appears in every disturbance condition: nominal 8, constant torque 6, oscillating torque 8, combined 8, gusts x3 7.
- Path-end failures cluster in the crosswind condition (4 of 9).

**Not assessable from the logs:**
- Wind-observer error: the true wind force is not logged, only its speed.
- "Unknown offset" as a cause: offsets are part of the combined condition and act through heading and rotation, so they appear under
  those mechanisms.

**Harness-only sets (symptoms only).**
- Battery (25 failures of 300): 23 are carrying-phase crashes or exceedances, 1 at reach / weighing, 1 at path end.
- Envelope M1: 27 of 31 in the carrying phase, mostly crashes at gusts x3.
- Envelope M2: 15 of 23 in the carrying phase, 6 at path end.

The pattern matches the instrumented sets: carrying-phase loss of control dominates.

## Why heading loss dominates (yaw study, `V4_internal_audit.md`, `yaw_study.json`)

**Symptoms:** heading error > 60 deg, the yaw request clipped, body rotation.

**Causes:**
- Usable yaw is about 0.1 N m after roll / pitch.
- The wind drag acts at the body about a CoM held about 6 cm out by the arm and parcel. That moment exceeds the yaw room at times
  (persistent infeasibility about 3 % of the time on the diagnostic set, 18 % of failed-heavy time).
- The wind-aware heading demands large corrections whenever the heading is far off.

Aerodynamic torque on the arm and parcel is not a cause in this model, which applies none.

## Ranking of fixes by recoverable medium-payload missions

1. **Heading-reference management:** up to 37 / 58.
   - Gradual recovery (paired test, seeds 315-319): +5 medium (171 vs 166; 10 recovered / 5 new), +9 heavy, 19 more flights completed,
     heading-loss episodes 163 -> 101.
   - It passed A2-A4 and failed A1 narrowly (bootstrap lower bound -0.9 pp). Under its committed reading it is not adopted
     (`heading_recovery_results.json`).
2. **Path-end stop:** 9. This is the mission's own reference discontinuity; fixing it changes the mission.
3. **Cap saturation:** 6, mostly gusts x3.
4. **Body rotation:** 6, no verified cause.

The reach / pickup transitions that dominated earlier analyses of an incomplete V4 do not occur at 0.2-0.4 kg in complete V4. Its prior
removes them.

<!-- Cups_Y1106 -->
