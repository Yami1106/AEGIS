# V4 internal study: final recommendation

## Recommendation: keep frozen V4. Adopt no modification as an improvement.

None of the three pre-registered candidates improved delivery (A1) on the 150 paired development missions:
- **M1:** +4, p 0.22;
- **M2:** -1;
- **M3:** +2, p 0.69.

M1 failed the pre-committed no-harm rule on rotor saturation (an artefact of post-failure tumbling, but binding as written), so the
pre-specified bundle was not flown.

The replication in the archive interpreter (120 missions, V4 = 75, identical to the stored archive):
- **M1:** 70 (-5, heavy 11 vs 15): it reverses and fails heavy non-inferiority.
- **M2:** 75.
- **M3:** 78 (+3, heavy 19 vs 15, p 0.58).

Frozen V4, its code paths and its pending pre-registered evaluations were not touched. Nothing was merged.

## Verified limitations and defects of V4 (development evidence)

1. **The arm-momentum feed-forward differentiates a noisy attitude estimate** (bug; `V4_internal_audit.md` 3.1).
   - 80-95 % of its roll / yaw output is noise: 0.07 N m RMS in yaw at 0.5 kg, a fifth of the yaw authority.
   - The body-frame form (M1) removes it in both interpreters: yaw clipping 17 -> 9 % and 21 -> 15 %.
   - But delivery is +4 in one interpreter and -5 in the other (heavy -4). Report the defect; do not adopt the correction without a
     larger test.
2. **The heading loop is V4's dominant failure mechanism with heavy parcels** (`V4_failure_mechanisms.md`).
   - It is the first failure event in 20 of 25 heavy failures.
   - The root constraint is physical: 0.32 N m of rotor-drag yaw authority against the weathervane moment of a 6 cm CoM offset in
     6-8 m/s gusts.
   - Internal aggravators, both fixed by M1 / M3 without delivery evidence: feed-forward noise in the yaw request, and integrator windup
     against clipped yaw (the integral sits at its clamp in 56 % of failed-mission steps).
3. **The weight is counted twice when the weighing replaces the 0.3 kg prior** (inconsistency; 3.4).
   - It produces a 2 N thrust overshoot. The handover fix (M2) removes it with no delivery change.
   - The decomposition suggests this inconsistency is part of how the prior protects light parcels, so "fixing" it is not free.
4. **The prior is what makes complete V4 work** (decomposition, replicated in two interpreters). The 0.3 kg prior gives +16.7 / +14.6 pp;
   the 0.6 rad wrist gives +1.3 / +5.4 pp: small and interpreter-dependent.
   - **Light parcels:** it moves and partly cancels the reach-out transient (33 -> 3 failures in the reach window).
   - **Medium / heavy parcels:** it compensates the parcel at the grasp instant.
5. **The reported 0.75 Hz (4.5-5 rad/s) "coupled closed-loop mode" is not a lightly damped mode of V4** (3.3).
   - In hover, pitch responses with a parcel are overdamped.
   - The mission band is largely the forced response to the mission's own 0.5-0.7 Hz arm wiggle (35-62 % of band variance), plus
     broadband gust response.
   - A different lightly damped roll / body-yaw / arm-yaw mode exists (18-42 rad/s, zeta 0.13-0.29). Damping it has no mission effect,
     but it limits any increase of attitude bandwidth.
6. **Planned momentum compensation is right; the realised-motion alternatives are not better.**
   - Off: -4 light parcels.
   - Servo-response prediction: no better.
   - Filtered measured motion: unstable with delay compensation.
7. **The missing attitude feed-forward is not a meaningful error source on these paths.** Its implementation from the final desired
   attitude was harmful (estimate noise).
8. **Thrust calibration (`kT_hat`) is unused.** Its expected value is small, and it overlaps with the observer.
9. **Execution order:** five one-step-stale quantities, all negligible. No fix needed.
10. **AQB port:** it lacks V4's yaw-last allocator, which is relevant to the torque-type cells. Port correction proposed, not run.
11. **Configuration validity** (`V4_comparison_validity.md`):
    - Several earlier comparisons, and the pending pre-registered Addendum H / I tests, use V4 without `prior03_w`.
    - The V5 disturbance battery gave INDI / L1 no mission-layer components.
    - The Addendum J draft omits the 0.6 rad wrist and states zeta 1.0, while the runtime value is 0.8007.
12. **Reproducibility:** results depend on the interpreter.
    - Only the `aerial-contact` venv reproduces the archive bit for bit.
    - Another MuJoCo build flips about 10 of 120 outcomes.
    - Single-mission differences of a few deliveries are inside that floor.

## What could be adopted, and with which label

| Change | Class (Phase 17) | Status |
|---|---|---|
| M1 body-frame momentum derivative | **bug fix** (correct implementation of V4's existing formulation) | **Not adopted.** Mechanism verified in both interpreters. Delivery +4 (genesis_env) / -5 with heavy -4 (archive interpreter); failed A3 (genesis_env) and A2 (archive) |
| M2 observer handover at estimate steps | **parameter / state consistency** | Not recommended: no delivery value, and it removes a side effect the prior relies on |
| M3 heading anti-windup (conditional integration) | **standard technique applied properly** (not novel) | **Most promising, not established.** The same sign in both interpreters: +2 / +3 overall, heavy +1 / +4, all n.s.; A2-A4 met in both. Only candidate worth a larger development test |
| Arm-yaw damping | parameter consistency (existing rule extended to the 4th joint) | Not needed (no mission effect) |

**Novelty:** none of these is a new method. Body-frame momentum differentiation, observer handover, conditional-integration
anti-windup and inertia-scaled damping are standard. The decomposition and the configuration audit are analysis results, not methods.

## Held-out validation needed before any claim

- Any adoption (realistically only M3) needs, first, a larger development test. The pooled development evidence is +5 of 270 paired
  missions over two interpreters, which needs roughly 4x the missions to resolve. Then a fresh-seed pre-registration the user approves,
  flown in the `aerial-contact` interpreter, with the saturation metric restricted to the flight before failure. Not drafted as a claim,
  because the development evidence does not support improvement.
- **User decisions surfaced:**
  - which V4 the pending Addendum H / I / J tests evaluate (`V4_PERT` vs `V4_PERT` + `prior03_w`);
  - correcting the Addendum J text (wrist, zeta);
  - restating the V5 battery comparison.

## Supported claims

- Complete V4's mass prior is the mechanism behind its light-parcel delivery: +27.5 to +30 pp light, removing about 90 % of the
  reach / weighing-window failures. Shown by a paired 2 x 2 decomposition, replicated in two interpreters.
- V4's heavy-parcel failures are dominated by loss of heading under limited yaw authority, not by arm-mode oscillation or the reach
  transition.
- V4's arm-momentum feed-forward contains a verified implementation defect whose correction does not change delivery measurably.

## Follow-ups (not done)

1. Arm-yaw joint as a heading actuator: point the CoM offset upwind with q1 instead of yawing the drone. This targets the dominant
   heavy-parcel mechanism, but it is new behaviour and needs its own protocol.
2. The AQB port with V4's yaw-last allocator (seed 7 only).
3. Re-running the affected earlier comparisons with complete V4 (user decision).

<!-- Cups_Y1106 -->
