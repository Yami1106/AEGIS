# V4-P: frozen V4 + bounded arm posture profile (development protocol, committed before any V4-P flight)

Branch `experimental/v4-bounded-posture`, cut from `paper-validation` (a5c377d). Frozen V4 is never edited, and the final pre-registered
evaluations keep priority (balanced profile, shared token budget). Development seeds only. Fresh evaluation seeds (AQB 2026; MuJoCo
23000-23029, 1300-1319, 1600-1639, 1400-1439; grasp 4000-4009) are not touched without approval. No merge. W1 torque-observer work is
not reopened. Changes to this protocol only as dated amendments, committed before the flights they affect.

**Origin of the hypothesis.** W1 development (branch `experimental/whole-body-control`, `Plots/w1/W1_results.md`) found that V4's
posture filter (critically damped, 8 rad/s) commands about 1.65 g of hand acceleration at the start of the light-parcel reach
transition. A quintic profile bounded to 0.15 g removed every reach-transition exceedance inside W1. Caveat: W1's V4 reference was
`V4_PERT` *without* the `prior03_w` handling layer. Here V4 is the full frozen configuration.

## Configurations

| Name | Definition |
|---|---|
| **V4 (frozen)** | `ours`, `config.json` settings, `V4_PERT` + `handling = prior03_w` (0.3 kg prior from the grasp until the weighing, carrying wrist 0.6 rad), as in the Addendum J draft |
| **V4-P** | V4 + `bounded_posture = {a_arm: 0.15 g}`. That is all. |

The only change in V4-P is that the posture generator inside the arm reference (extra_reach.PostureMotion: a critically damped
8 rad/s filter toward the reach goal) is replaced by the W1 bounded profile (`ShapedPosture`, copied unchanged from W1's `w1.py`):
- every goal change starts a quintic from the current reference state to rest at the goal, over
  T = max(0.3 s, sqrt(5.77 x 0.33 m x |dphi| / a_arm)), with a_arm = 0.15 g;
- goal changes below 0.02 rad are ignored;
- the mission's test wiggle is identical.

Unchanged: the goals themselves (payload-aware reach, safe pose, the handling layer's hold and wrist moves), the flight controller,
observers, damping, mass handling, sensors and scoring.

**Isolation check, done before the evaluation flights and reported:**
- in one paired flight, the arm references of V4 and V4-P differ only in the shoulder posture component, -(phi_P - phi_V4); the
  other joints and the wiggle agree to machine precision;
- the hook touches nothing but the posture generator (code review in the report);
- method, settings and perturbation dictionaries are identical apart from the one key.

## Phase 1: isolate the improvement (Stage A missions of the W1 study)

**Missions** (per configuration):
- seeds 310-314 x line and zigzag x 0.1 / 0.3 / 0.5 kg x {nominal, `torque_const` 0.10 N m, `torque_osc` 0.10 N m at 0.5-3 Hz,
  `combined`}, all at gusts x2: 120 payload missions;
- no payload, both paths, gusts x1: 10 missions.

**Measures:**
- delivered, overall and per parcel class (0.1 / 0.3 / 0.5 kg);
- completed;
- payload acceleration threshold exceeded;
- tracking RMSE (median);
- rotor saturation;
- energy (integral of sum_i T_i^1.5 dt);
- path end reached within 0.15 m by 20 s;
- mission duration;
- reach-transition acceleration:
  - realized: peak and RMS payload acceleration over 5.55-7.0 s;
  - commanded: peak of 0.33 m x |phi_ref''| over the same window;
- posture time: from the first goal change after the weighing (t >= 5.6 s, |dphi| >= 0.1 rad) to the first time the realized posture
  stays within 0.05 rad of the final goal for 0.2 s. Realized posture = phi_ref + (q2_ref - q2_true), which removes the wiggle.
  Missions that never reach it are counted as not reached.

**Statistics:**
- exact McNemar on discordant delivery pairs;
- cluster bootstrap of the delivery difference: 4000 resamples, cluster = flight seed (seed x path x load), shared by its conditions;
  95 % CI;
- per-class differences with the same bootstrap;
- one-sided Wilcoxon signed-rank test for the reach-transition peak (light parcels completed in both).

**Acceptance (all must hold):**
- **A1, overall improvement:** V4-P - V4 >= +5 pp of 120 (>= 6 missions), McNemar p < 0.05 and bootstrap 95 % lower bound > 0.
- **A2, heavy parcels preserved:** 0.5 kg delivered by V4-P >= V4 - 1 (of 40), and 0.3 kg >= V4 - 2.
- **A3, no harm:**
  - completion >= V4 - 2;
  - path end reached >= V4 - 2;
  - median tracking RMSE <= 1.05 x V4;
  - rotor saturation <= V4 + 0.5 pp;
  - median energy <= 1.02 x V4;
  - no-payload median RMSE <= 1.05 x V4.
- **A4, mechanism, not postponement:**
  - (i) the light-parcel realized reach-transition peak is lower for V4-P (Wilcoxon one-sided p < 0.05);
  - (ii) among completed V4-P missions with a goal change, >= 95 % reach the posture before 20 s, and the median posture time is
    <= 2.0 s.

If any criterion fails, Phases 2 and 3 are not run. The result is written up as is.

## Phase 2: rapid mass estimation, revisited (only if Phase 1 passes)

**Configurations, on the same 120 payload missions:**
- **V4-P + existing handling:** Phase 1's V4-P.
- **V4-P + fast conventional physics estimator:** `handling = prior03_w + ml = {h: 0.1, kind: physics_eq}` and `grasp_log`.
- **V4-P + residual ridge estimator:** the same with `kind: residual`, model `grasp_deploy_models.pkl`.
- **V4-P + true mass:** `oracle_m` handling (true mass at the grasp, no offset model). **Labelled oracle**, never a candidate.

In each case the estimate replaces the 0.3 kg prior at 100 ms for every mass use, the reach goal included (now shaped). Unlike Options
A/B, there is no reach hold.

**Interaction control:** the same three non-default mass configurations on frozen V4 (V4 + physics, V4 + residual, V4 + true mass),
same missions. This tests whether the bounded profile changes the usefulness of rapid mass estimation, instead of assuming it.

**Tests:**
- in V4-P: physics vs existing and residual vs existing (McNemar, Holm over these two; bootstrap CIs; per class);
- residual vs physics (descriptive, with McNemar and CI);
- interaction: (estimator - existing | V4-P) - (estimator - existing | V4), with a cluster-bootstrap 95 % CI.

**Readings:**
- **Learning-assisted candidate** if V4-P + residual beats V4-P + physics with bootstrap lower bound > 0, and is non-inferior to V4-P
  existing (difference >= -2 pp, lower bound > -5 pp) with 0.5 kg delivery >= V4-P existing - 1.
- Otherwise the estimator stays a separate research result.
- "Rapid estimation becomes useful" only if an estimator beats V4-P existing with bootstrap lower bound > 0 and A2 holds relative to it.

## Phase 3: transferability (only if Phase 1 passes)

NMPC tracking, L1 and INDI, each in its complete-system configuration (`BASE_PERT`; NMPC `nmpc_track_setting.json`), with and without
`bounded_posture`, on the same 130 missions.

- **Shared-component result:** B+P vs B for each baseline (McNemar, CI, per class). A benefit is reported as transferability, not
  withheld.
- **Complete-system comparison:** V4-P vs each B as configured.
- **Shared-component comparison:** V4-P vs each B+P.
- Both are reported, clearly labelled.

## Phase 4: selection

No further campaign.

- If Phase 1 passes, a separate pre-registration draft for a fresh-seed validation of V4-P is written. It covers the hypotheses,
  seeds proposed but not flown, criteria and size, and is **not executed without approval**.
- If Phase 2 yields a learning-assisted candidate, it is listed in that draft as an experimental configuration, never as a
  replacement for V4.

## Budget

| Phase | Flights |
|---|---|
| Phase 1 | 260 (V4 is re-flown with the same logger, so both arms are measured identically) |
| Phase 2 | 6 x 120 = 720 |
| Phase 3 | 6 x 130 = 780 |

All through `run_jobs` with the shared budget; at most about 1800 flights.

## Closure (Nov 29)

V4-P is **closed** under its committed protocol:
- Phase 1 failed: A1 overall and A2 heavy parcels not met.
- The Phase 1 gate is not overridden. Phase 2 (ML integration) and Phase 3 (transferability) were not run and will not be run.
- No further posture limits are swept, and no fresh-seed pre-registration is prepared.
- The negative result is preserved and reported (`V4P_results.md`, `v4p_phase1.md`).

<!-- Cups_Y1106 -->
