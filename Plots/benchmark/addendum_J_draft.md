# Addendum J (DRAFT for review, not yet pre-registered): final evaluation protocol

Status: **draft, Nov 29 2026, written after the overnight development results.** **Superseded: registered as Addendum J in
`Code/paper/PREREGISTRATION.md` (Nov 29 2026, 17:50 EST), which resolves every [DECISION] item and governs where it differs.**
- No fresh evaluation seed has been flown.
- It becomes binding only after the user approves it and it is committed to `Code/paper/PREREGISTRATION.md`, before any test flight.
- Choices still open are marked **[DECISION]**.
- **Corrected 2026-11-29** on branch `experimental/v4-internal-improvements` for configuration accuracy (user request). Corrections are
  marked **[CORRECTED]**. Nothing else in the draft was changed. Evidence: `Plots/v4_internal/v4_manifest.json`,
  `V4_comparison_validity.md`.

## 1. Final architecture

**V4, frozen** (Addendum F): the deployed setting + position integral ki 4 + acceleration cap only while carrying. In detail:
- geometric SE(3) control;
- momentum force (wind) observer with feed-forward;
- gust-adaptive attitude stiffness;
- wind-aware heading and heading integral;
- arm-joint weighing;
- payload-aware reach;
- inertia-scaled arm damping, ζ = 0.8007 (`config.json`) on the shoulder, elbow and wrist; the arm-yaw servo is left at D = 0.15
  **[CORRECTED]**;
- the payload-handling rule `prior03_w` **[CORRECTED: both parts]**:
  - a temporary mass prior of **0.3 kg** from the grasp (5.0 s) until the end of the weighing window (5.6 s), then the joint-torque
    weighing at 10 Hz;
  - a carrying wrist of **+0.6 rad**, a cosine move over 0.35 s from 5.6 s.

**Complete runtime configuration [CORRECTED].**
- Canonical V4 = `ours` + `config.json` (k_obs 2.8827, wn_gust 8.8835, gust_full 0.0324, zeta 0.8007) + `V4_PERT` (wind-aware heading
  with tau 1 s, threshold 6 % of weight and 45 deg/s; heading integral t_i 0.5 s, |I| <= 0.5 rad s; acceleration cap 0.40 g on the
  horizontal total command only while carrying; att_wn 8.8835; cmd_tau 0; position integral k_i 4, |a_I| <= 0.30 g, e_max 0.5 m) +
  handling `prior03_w`.
- Fixed values: control 500 Hz, state estimate 10 ms old, posture filter 8 rad/s, payload-aware reach D_LIM 0.06 m, observer clip
  0.5 m g, no observer mass handover.
- The full list, read from a live environment, is in `Plots/v4_internal/v4_manifest.json`. Every job is checked against it
  (`v4i_manifest.verify_jobs`).
- **Interpreter:** `C:\Users\Yami\.venvs\aerial-contact\Scripts\python.exe` (Python 3.14.6, MuJoCo 3.16.0, numpy 2.5.4, scipy 1.18.1). It reproduces the stored development archive bit
  for bit. Another MuJoCo build (3.3.5) changes about 10 of 120 outcomes, so test flights must use this interpreter.
- **Earlier experiments without `prior03_w`:** W1, the torque-observer and V5 studies, the damping factorial, Addendum F. These are
  component-level (`V4_PERT`) results, not evaluations of this frozen V4.

**No V5.** Every payload-aware torque-observer candidate failed the committed heavy-parcel criterion in development (`v5_observer_dev.md`). Its frequency schedule also failed validation.

**Not included:**
- Jerk/snap feed-forward and higher free-flight gains: stage 2 was not reached.
- The rapid mass estimate, whether learned or physics (Option A or B): no integration beat V4's prior rule in development. Reach waits for the weighing: 1749 / 1727 vs 1963. Reach held: 1641 / 1645. The estimator is evaluated separately (HJ4).

**[DECISION] V4's arm damping ratio.**
- (a) ζ = **0.8007** as frozen in V4: the runtime value in every V4 flight (`config.json`, from the equal-budget tuning), and the
  controller that was benchmarked. **[CORRECTED: the draft said ζ = 1.0, which no V4 flight used.]**
- (b) ζ = 0.25, chosen for V4 in the damping factorial's tuning.
- Under (a), the factorial's V4 rows are reported as a separate, shared-component experiment.

## 2. Baselines and configurations

| Baseline | Complete-system configuration (A) | Shared-component configuration (B) |
|---|---|---|
| INDI | Its paper setting; its own disturbance handling; tuned conventional constant arm damping (factorial: ζ 0.5) | Inertia-scaled arm damping (factorial: ζ 0.8) |
| L1 | Paper setting; conventional damping ζ 0.25 | Inertia-scaled ζ 0.25 |
| Neural-Fly | Paper setting; conventional ζ 0.5 | Inertia-scaled ζ 0.5 |
| PID + I | Paper setting; conventional ζ 0.25 | Inertia-scaled ζ 0.5 |
| NMPC + DOB | **Tracking setting** (`nmpc_track_setting.json`, chosen earlier on its own tuning seeds; development 141 / 200 delivered vs frozen 37–40; every solve converged). **[DECISION]** confirm. The frozen setting is reported as historical | Inertia-scaled damping with the same NMPC setting |

- **Shared arm and estimation features:** every baseline has the same base features as in the damping factorial (wind-aware heading, heading integral, 0.25 g cap), the same sensors and estimated state, and the same failure rule.
- **No shared learned mass estimate,** because development showed it harms delivery.
- **Shared mass prior:** every baseline receives the same `prior03_w` handling: the 0.3 kg prior-then-weighing payload mass and the
  0.6 rad carrying wrist **[CORRECTED: the wrist is part of the rule]**.

## 3. Scenarios and fresh seeds

**Specialized transport benchmark (MuJoCo, fresh seeds 1600–1639).**

| Factor | Levels |
|---|---|
| Paths | line; zigzag with its abrupt stop; zigzag with smooth braking |
| Parcel mass | 0.075, 0.175, 0.275, 0.375, 0.475 kg (none of the standard five) |
| Offsets | centred; 5 cm side; 5 cm outward |
| Wind | gusts ×2; 2 m/s crosswind + gusts |
| Disturbance subset (seeds 1600–1619) | 0.10 N m persistent torque; 0.10 N m at 0.5–3 Hz; motor ±10 %; combined |
| Sensor subset (seeds 1600–1619) | noise ×2; +20 ms latency |

**AdaptiveQuadBench, seed 2026** (pre-registered in Addendum H, still unused):
- All 21 cells × 100 trials, plus the disturbance tolerance and delay margin.
- Controllers: geo, geo-a, l1geo, indi-a, xadap, mpc, l1mpc, ours V1, ours V4.

**Mass estimation, final split** (seeds 4000–4009, masses 0.075–0.525 kg; flights ready to define):
- **Estimator:** residual ridge trained pooled over the four priors (development: 21–23 g at 100 ms).
- **Compared with:** the physics estimate under the same training.
- **Horizons:** 50 and 100 ms.

## 4. Metrics

- **Primary:** delivered (completed; never beyond 1 m; no floor contact; payload acceleration never above 0.5 g for 50 ms). The 0.5 g limit is an acceleration threshold, not a simulated grasp failure.
- **Secondary:**
  - completion;
  - threshold exceedances;
  - tracking RMSE of completed missions;
  - rotor saturation;
  - energy (momentum-theory power proxy);
  - completion time;
  - peak tracking error and payload acceleration during the grasp transition.
- **AdaptiveQuadBench:** mean rank (unchanged rule), median RMSE per cell, and trials beyond 1 m and beyond 5 m.

## 5. Hypotheses and statistics

| | Hypothesis | Test |
|---|---|---|
| HJ1 (primary) | V4 delivers more than the strongest complete-system baseline. "Strongest" is fixed now, as the baseline with the most development deliveries: **NMPC + DOB with its tracking setting, 141 / 200 vs V4 151** (L1 129, INDI 122). The development difference is not significant (+27 / −17, p = 0.17), so HJ1 is a genuine test, not a formality. **[CORRECTED] These development numbers come from configurations WITHOUT `prior03_w`** (`damp_factorial/dev`: V4 = `V4_PERT`; baselines without the shared prior). They are not the configurations this test flies. **[DECISION]** Fix "strongest" from a matched development comparison. The medium-payload envelope study (`experimental/v4-medium-envelope`, canonical V4 vs baselines with and without `prior03_w`) shows NMPC tracking (+ `prior03_w`) as the strongest competitor at 0.2-0.4 kg, which keeps NMPC; confirm on the full mass range before registration | Exact one-sided McNemar on paired missions, and the seed-cluster bootstrap 95 % CI of the delivery difference. A meaningful win needs a lower bound > 0 **and** a point difference ≥ 5 points. |
| HJ2 | Inertia-scaled vs tuned conventional damping, per controller (the Addendum I factorial test, seeds 1400–1439) | Two-sided McNemar, Holm over six |
| HJ3 | Shared-component (B) vs complete-system (A) for each baseline: does our damping improve other controllers? | As HJ2 |
| HJ4 | Mass estimation: residual ridge MAE < physics MAE at 50 and 100 ms | Paired seed-cluster bootstrap, Holm over two |
| Reported, no hypothesis | AdaptiveQuadBench mean rank and RMSE; disturbance and sensor subsets | — |

**Claims:** V4 superiority is claimed only where HJ1 holds. No top-two claim on AdaptiveQuadBench: development shows V4 at 6th, and no V5.

## 6. Ablation experiments (development data already exist; no new test flights)

- Reported from `consolidated_ablation.md`.
- No further ablation is flown on test seeds.

## 7. Computation

| Item | Flights | Note |
|---|---|---|
| Specialized benchmark, core | 3 paths × 5 masses × 3 offsets × 2 winds × 40 seeds = 3600 per configuration; V4 + 5 baselines × 2 = 11 configurations ≈ 39,600 | **Too large for Dec 2. [DECISION]** reduce to 20 seeds: ≈ 19,800, of which NMPC's 3,600 flights at ~3.5 min each ≈ 15 h on 14 slots, so NMPC needs fewer seeds or a smaller grid |
| Recommended reduced core | 2 paths (zigzag-abrupt, zigzag-smooth) × 5 masses × 2 offsets × 2 winds × 20 seeds = 800 per configuration × 11 ≈ 8,800; NMPC ≈ 1,600 × 3.5 min / 14 ≈ 6.7 h | Fits Dec 1 night to Dec 2 |
| Disturbance and sensor subsets | 6 conditions × 200 for V4, L1, INDI (A) ≈ 3,600 | |
| AdaptiveQuadBench 2026 | 9 controllers; MPC from parallel copies ≈ 1.5 h | |
| Mass-estimation final split | 10 seeds × 10 masses × 4 winds × 2 paths × 4 priors = 3,200 short flights ≈ 1.2 h | |

- **Reproducibility:** balanced profile, shared CPU budget, pinned seeds, every flight saved; the `aerial-contact` interpreter above
  **[CORRECTED]**.
- Re-flown benchmark flights are bit-identical, as checked for the compute profiles and the MPC copies.

## 8. Known limitations

- **No grasp contact model:** the payload acceleration threshold stands in for retention.
- **Simulation only:** the sensors and motors are realistic models, not hardware.
- **Validated observer schedule:** none.
- **Development seeds reused across several selections:** this may make development numbers optimistic. Test seeds decide.
- **NMPC configuration choice:** must be fixed before the test **[DECISION]**.
- **Mass estimation:** the learned estimator generalises poorly to latency and outward offsets.
<!-- Cups_Y1106 -->
