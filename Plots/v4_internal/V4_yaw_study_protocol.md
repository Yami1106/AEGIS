# Yaw-authority study and arm-yaw feasibility (Priorities 3-4): protocol

Written 2026-11-29 and committed before any flight described here (the only earlier flights: 2 replica sanity flights and 2 arm-yaw
smoke flights, `v4i_ac/sanity`). Diagnostic. No variant here is adopted from this study alone; a candidate would need its own
pre-registered paired evaluation like M3's.

## What existing logs established (`yaw_budget_v4_ac.json`; canonical V4, Stage A, archive interpreter)

- **Usable yaw moment:** after roll / pitch, the yaw-last allocator leaves a median of 0.10-0.12 N m (10th percentile 0.06 at 0.5 kg),
  not the nominal 0.32.
- **Wind yaw moment about the CoM:** body drag acts at the drone body while the CoM sits about 6 cm out on the arm. It is 0.06-0.065 N m
  RMS for heavy parcels and exceeds the room in 18 % of failed-heavy flight time (11 % delivered).
- **Model note:** the simulator applies drag only at the drone body. There is no aerodynamic force on the arm or the parcel, so the yaw
  disturbance is this lever effect alone.
- **Planned-momentum feed-forward noise in the yaw request:** 0.05-0.07 N m RMS, as large as the wind moment.
- **Heading integral:** at its clamp in 56 % of failed-heavy steps.
- **Wind-heading reference:** at its 45 deg/s rate limit 54-73 % of the time; back at heading 0 (wind below threshold) 21-33 % of the
  time. The CoM offset is 37-62 deg away from upwind in strong wind. The heading objective is not being met.

## Variants (one change each, against canonical V4; all in the archive interpreter, all jobs pass the manifest check)

| Key | Change | Distinguishes |
|---|---|---|
| v4 | canonical V4 | reference |
| m1 | body-frame momentum derivative (noise removed) | feed-forward noise |
| m3 | heading-integral anti-windup | windup |
| wh_slow | wind-heading low-pass 3 s, rate 20 deg/s | reference rate / feasibility |
| wh_hold | keep the last heading target below the threshold; hysteresis (off below 0.5 x threshold) | reference returns to 0 |
| wh_gov | gradual recovery: target kept within ±60 deg of the current heading | demand of infeasible large corrections |
| wh_off | no wind-aware heading (heading 0, as before Addendum C): a declared NON-V4 diagnostic arm | does the heading objective matter at all |
| arm_yaw | arm-yaw assist: q1 points the CoM offset upwind (rate 0.5 rad/s, acceleration 1 rad/s^2, \|q1\| <= 90 deg); body heading logic unchanged | Priority 4 |
| arm_yaw_d | arm_yaw + inertia-scaled damping on the arm-yaw servo | arm-yaw servo mode |

## Missions

Seeds 305-309 (diagnostic seeds), line and zigzag, 0.1 / 0.4 / 0.5 kg, {nominal at gusts x2, crosswind 2 m/s + gusts x1}: 60 missions
per variant, 540 flights.

## Reported

- delivered (light / heavy), completion, payload threshold exceedances;
- heading metrics:
  - episodes > 60 deg and their recovery;
  - time > 60 deg;
  - heading error RMS;
  - yaw-saturation time;
  - integral magnitude;
  - requested vs achieved yaw RMS;
- the yaw budget:
  - wind yaw moment RMS;
  - infeasible share;
  - CoM-upwind misalignment;
- tilt error, RMSE (failed = 1 m), rotor saturation before failure, energy;
- arm-yaw only:
  - q1 range and its tracking error;
  - servo torque;
  - reaction (planned yaw feed-forward) RMS;
  - CoM offset direction;
  - payload acceleration peak.

## Stop rules (arm-yaw feasibility), fixed now

Arm yaw is declared infeasible here, and not taken further, if any of these holds against V4 on the 60 missions:
- heavy (0.4 + 0.5 kg) delivered lower by >= 3;
- light (0.1 kg) delivered lower by >= 3;
- the wind yaw moment RMS is not lower (paired median);
- the median payload acceleration peak is higher by > 0.05 g;
- any flight shows servo torque at the 3 N m limit, or \|q1\| tracking error > 20 deg.

Otherwise it is "feasible", and a separate pre-registered paired evaluation may follow, time permitting.

## Selection rule for a heading-logic candidate (fixed now)

A heading-logic variant (wh_slow, wh_hold, wh_gov) may be proposed for a pre-registered paired evaluation only if, on these missions,
all of the following hold:
- it lowers time > 60 deg (paired Wilcoxon one-sided p < 0.05);
- it does not lower heavy delivery;
- it does not lower light delivery by >= 3.

Ties: the one with more heavy deliveries. Only one is carried forward.

<!-- Cups_Y1106 -->
