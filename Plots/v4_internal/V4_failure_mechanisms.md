# V4 failure mechanisms (Phase 13)

**Data.** Frozen V4 (`V4_PERT` + `prior03_w`) re-flown with instrumentation in `genesis_env` (bitwise equal to plain V4) on the
Stage A missions:
- seeds 310-314, line and zigzag, 0.1 / 0.3 / 0.5 kg;
- nominal, torque_const, torque_osc and combined, at strong gusts (x2).

**Outcome.** 71 of 120 delivered and 94 completed. 49 missions are not delivered (25 heavy, 2 medium, 22 light).

**Method.** For each failed mission, the **first** failure event is the earlier of:
- the payload acceleration threshold exceeded (0.5 g sustained for 50 ms);
- the crash rule (tilt, 1 m from the path, floor).

The second before it was examined in the instrumented log (500 Hz controller internals):
- rotor and yaw saturation (commanded vs allocated moments);
- heading error against the wind-aware command;
- cap activity;
- 3.5-6 rad/s band power;
- mass steps;
- the payload-point acceleration decomposition at the peak (translation, body rotation, arm-relative; it reproduces the scoring
  signal, `V4_internal_audit.md` 3.8).

Categories were assigned by a fixed rule order (`v4i_analyze.classify`), written before the counts were looked at. A category needs
evidence; otherwise the mission is "unresolved". Per-mission records: `phase13_failures.json`. Figure: `fig_failure_categories.png`.

| First failure event | Missions | 0.5 / 0.3 / 0.1 kg | Crash | Evidence (medians in the second before) |
|---|---|---|---|---|
| **Heading demand** | 25 | 20 / 1 / 4 | 8 | Yaw request clipped in 59 % of steps; heading error up to 126 deg from the command; body rotation the largest acceleration share (0.47). Line path 15, all disturbance conditions |
| Path-end reference stop | 9 | 3 / 1 / 5 | 0 | All on the zigzag at 18.5-19.0 s: the mission reference stops from 0.9 m/s in one step (18.53 s); arm-relative and translation shares |
| Translational acceleration | 4 | 0 / 0 / 4 | 1 | Cap active 33 % of the time; translation share 0.65; light parcels in oscillating torque |
| Pickup transient (arm) | 3 | 0 / 0 / 3 | 0 | 5.04-5.05 s, arm-relative share 1.36 against body rotation -0.72 (lift-off of a light parcel on the soft arm) |
| Mass update / reach transition | 2 | 0 / 0 / 2 | 0 | 5.73 s, 0.03 s after the weighing replaces the 0.3 kg prior; arm-relative share 2.45 (the light-parcel reach-out) |
| Arm motion | 2 | 0 / 0 / 2 | 2 | Combined condition (off-centre parcel + motor error); arm-relative share 1.55; cap active 90 % |
| Mass update | 1 | 1 / 0 / 0 | 0 | 6.05 s, 0.35 s after the weighing; yaw clipped 72 % |
| Body rotational acceleration | 1 | 1 / 0 / 0 | 1 | Heading also lost (180 deg) with yaw clip 23 %, just under the heading rule's 25 % |
| Unresolved | 2 | 0 / 0 / 2 | 0 | No single term dominates |

Not observed as a first event:
- roll / pitch rotor saturation (`sat_rp` < 0.2 in every failure);
- a 3.5-6 rad/s oscillation (band share < 0.5 in every failure);
- a vertical pickup transient.

**Replication in the archive interpreter** (canonical V4, 75 / 120, identical to the stored V4-P arm; `phase13_failures_ac.json`):
- heading loss 26 (22 of 25 heavy failures);
- path-end stop 4;
- translational acceleration 3, arm motion 3, mass update / reach transition 2, body rotation 2, pickup 2, mass update 1, unresolved 2.

The ranking below holds in both.

## The dominant mechanism: heading loss with a heavy parcel

- 20 of the 25 heavy-parcel failures start with heading loss; with the body-rotation case, 21.
- **Sequence** (e.g. `fig_heading_loss.png`, 0.5 kg, line, seed 314):
  1. The yaw request is clipped from the grasp on: the yaw-last allocator has at most 0.32 N m, less after roll and pitch.
  2. The heading drifts 90-180 deg from the wind-aware command.
  3. The arm and the parcel (the CoM offset that the wind-aware heading is supposed to point upwind) are carried sideways or downwind.
  4. The tilt demand and the body rotation grow.
  5. The payload exceeds the threshold, or the robot leaves the 1 m tube.
- **Contributing internal factors (CONFIRMED in the logs):**
  - the arm-momentum feed-forward injects attitude-estimate noise into the yaw request (32 % of its variance at 0.5 kg; audit 3.1);
  - the heading integral integrates against the clipped request and sits at its clamp in 56 % of failed-mission steps (19 % delivered).
- **The root constraint is physical:** yaw authority (rotor drag only) is small against the weathervane moment of a 6 cm CoM offset in
  6-8 m/s gusts. The two internal factors make it worse but do not create it. On the diagnostic seeds:
  - removing the noise (M1) halved yaw clipping (18.7 -> 9.5 %) but moved heading error only from 23.5 to 22.2 deg;
  - the anti-windup (M3) cut the integral-at-clamp share from 8.8 to 2.9 %.

## Light parcels

The light-parcel failures are spread over several small mechanisms:
- path end (5) and translational acceleration under oscillating torque (4);
- pickup (3), reach transition (2), arm motion (2) and heading (4);
- unresolved (2).

In this full configuration the reach transition is a minor cause (2 of 22). That agrees with the V4-P study: with the `prior03_w`
handling layer, light reach-transition onsets fell to 2 of 40, against 26 of 40 measured without it (W1).

## Ranking of opportunities

| Opportunity | Recoverable missions (upper bound, first event) | Causal strength | Heavy impact | Effect on wind rejection / tracking | Complexity | Risk |
|---|---|---|---|---|---|---|
| Heading loop (noise M1, anti-windup M3; yaw authority) | up to 26 | Mechanism confirmed. Delivery effect not yet shown (diagnostic +1 / 0) | High (21 of 25 heavy) | Neutral in diagnostics (RMSE 15.9 -> 15.7 / 15.3 cm) | Low (hooks) | Low |
| Path-end reference stop | 9 | Confirmed (mission reference discontinuity) | 3 | n/a | Mission layer, shared by all controllers; not a V4-internal fix | Changes the mission: not done |
| Mass-transition consistency (M2) | 1-3 | Confirmed (thrust overshoot about 2 N), small payload effect (0.15 -> 0.14 g) | Low | Neutral | Low | Low |
| Light-parcel pickup / reach | 5 | Mechanism known (soft arm, reach-out). The bounded posture already failed in full V4 (V4-P) | None | n/a | Already tested | n/a |
| Roll / arm-yaw mode damping | 0 observed | Probe-only mode; no mission effect | None | Allows a higher attitude bandwidth (not used) | Low | Low |
| Arm-yaw joint as a heading actuator (yaw the arm to point the CoM offset upwind instead of the drone) | unknown | Untested idea from this analysis | Possibly high | Unknown | New behaviour (mission posture) | Medium; out of scope here |

## Counterfactual interventions

Each candidate is flown on the same 150 payload missions, failed and successful ones: which failures it recovers and which new
failures it causes.

The results are in `V4_improvement_results.md`.

<!-- Cups_Y1106 -->
