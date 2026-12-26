# Morning report: Nov 29, 2026 (overnight run, development seeds only)

Every number here is from development seeds. No fresh evaluation seed was flown:
- AdaptiveQuadBench 2026;
- MuJoCo 23000–23029, 1300–1319 and 1600–1639;
- mass-estimation split 4000–4009.

Evidence files are in `Plots/benchmark/`, figures in `Plots/figures_final/`. All work is committed and pushed. The machine is idle.

## 1. Executive summary

**What succeeded**
- **We know why V4 ranks 6th.** It has no estimate of unknown body torques.
  - On development seed 7, with all nine controllers flown, V4 is again 6th (5.38).
  - A torque observer would make it 2nd on that benchmark (3.57), with trials beyond 1 m falling from 126 to 1.
- **V4 is much more robust than INDI and L1 under disturbances** while carrying a parcel. Under persistent and oscillating torque, motor imbalance, an off-centre parcel, and all combined, it delivers 75–82 of 100 missions per condition; INDI 42–46 and L1 48–58.
- **Physics-informed residual learning estimates the parcel mass faster and more accurately than the conventional physics estimator.** This holds at every horizon from 50 to 300 ms and every initial prior, including none.
  - At 100 ms: 16–18 g vs 23–27 g, with paired 95 % intervals excluding zero.
  - The deployable version, trained on the same flights as physics: 17.3 vs 27.0 g, also better under noise, thrust errors and parcel offsets.
- **Every ML robustness failure was diagnosed, and most were fixed:**
  - outward offsets: offset-aware training, which also generalises to an offset type never trained;
  - a different initial prior: pooled training;
  - actuation latency: delay augmentation, which works alone but not combined with offsets.
- **Arm damping transfers across controllers,** with small gains: 625 → 639 of 1,200 summed over six controllers.

**What failed**
- **V5: the payload-aware torque observer.** All three distinct candidates certainly failed the committed heavy-parcel criterion. Its frequency model also failed validation.
- **Using a rapid mass estimate in the controller does not improve delivery, in any way we tried.**
  - V4's 0.3 kg prior-then-weighing rule delivers 1,963 of 2,240.
  - The best estimate integration delivers 1,749 (residual ridge) and 1,727 (physics).
  - Holding the reach pose fixes light parcels but breaks heavy ones (1,641 / 1,645).
  - The true mass does no better (1,610).

**What changed in how we ran things**
- **MPC:** runs from independent copies, verified identical; about 5 h faster.
- **Early rejection:** deterministic, so most of the observer flights were avoided.
- **Compute budget:**
  - Every worker pool now uses the shared budget.
  - One ML job briefly ran outside it (99 % CPU) and was rerun inside it.
  - Long NMPC flights starved other queues, so that run was paused and resumed with 4 workers.

**Answers to your questions**

| Question | Answer |
|---|---|
| Is V5 justified? | **No.** |
| Does V4 remain the controller? | **Yes, unchanged**, including its mass handling. |
| Does ML improve actual transport? | **Not with the current controller.** Better estimates, even the true mass, do not raise delivery, because V4's mass-dependent arm behaviour around the weighing dominates the outcome. |
| Strongest research contribution | (1) The complete system and its evaluation: highest delivery against six controllers on development data, but with only a 10-mission margin over the competent NMPC configuration (not significant), and far stronger disturbance robustness than INDI and L1. (2) The residual-learning mass estimator as an estimation result. (3) A rigorous negative-result analysis: stiffer disturbance rejection and earlier mass knowledge both trade against payload retention. |

## 2. Controller comparison

**AdaptiveQuadBench, development seed 7, all nine flown (measured).**

| Controller | Mean rank | Trials beyond 1 m (of 2100) | Median of cell median RMSE (m) |
|---|---|---|---|
| INDI | 2.19 | 0 | 0.054 |
| MPC | 3.76 | 1 | 0.069 |
| L1-MPC | 3.81 | 191 | 0.046 |
| xadap | 4.24 | 0 | 0.068 |
| L1-geo | 4.43 | 1 | 0.086 |
| **V4** | **5.38** | 126 | 0.149 |
| V1 | 6.33 | 832 | 0.185 |
| geo-a | 7.05 | 38 | 0.142 |
| geo | 7.81 | 191 | 0.213 |
| *V4 + torque observer K 20 (10th entry; rejected in MuJoCo)* | *3.57* | *1* | *0.051* |

- **Same ranking as the seed-42 evaluation,** where V4 was 6th at 5.19.
- **Measured vs projected:** the observer's 2nd place is now measured on development seed 7. It remains a development result, not a test result.

**Transport mission, MuJoCo, development seeds 310–319.** 200 missions: both paths, five loads, gusts ×1 and ×2.

| Controller | Delivered | Completed | Median tracking |
|---|---|---|---|
| **V4** (inertia-scaled damping) | **151** | 187 | 12.1 cm |
| NMPC + DOB, tracking setting | 141 | 177 | 27.7 cm |
| L1 | 129 | 155 | 16.2 cm |
| INDI | 122 | 156 | 17.9 cm |
| Neural-Fly | 107 | — | — |
| PID + I | 93 | — | — |
| NMPC + DOB, frozen setting (historical) | 37–40 | — | — |

- **V4 vs NMPC tracking:** +27 / −17, p = 0.17, so not significant.
- **V4 vs L1:** +34 / −12, p = 0.002. **V4 vs INDI:** +41 / −12, p < 0.001.

**Figures:** `benchmark_ranks_rmse.png`, `damping_transferability.png`.

## 3. V4 vs V5

V5 = V4 + payload-aware torque observer: **rejected** by the committed stop rule. Results by candidate (`v5_observer_dev.md`):

| Candidate | Heavy delivered (missions flown) | V4 on the same missions | Exceedances (V4) | Rejected after |
|---|---|---|---|---|
| c 0.1 | 192 (296) | 217 | 160 (191 on the full set) | 649 of 800 missions |
| c 0.2 | 128 (225) | 163 | — | 225 of 800 |
| c 0.4 | 118 (226) | 164 | — | 227 of 800 |

**Why it failed:**
- With the arm attached, the observer gain is at most 5.4 /s, so it behaves like the earlier fixed-gain observers, which also lost parcels.
- Stiffer torque rejection makes the body rigid against the payload's reaction, so payload accelerations rise. The attitude integral (Addendum F) showed the same pattern.
- The frequency model meant to separate the two failed: the dominant post-grasp motion is a 4.5–5 rad/s coupled flight–arm mode at every load and damping, not the arm servo mode (`v5_freq_validation.md`).

**Not attempted, as required:** stage 2 (feed-forward and free-flight gains), and any expansion of the observer grid.

**Disturbance battery** (100 missions per condition):

| Disturbance | V4 | INDI | L1 |
|---|---|---|---|
| Constant torque | 75 | 46 | 52 |
| Oscillating torque | 76 | 44 | 51 |
| Motor imbalance | 76 | 46 | 48 |
| Off-centre parcel | 82 | 45 | 58 |
| Combined | 80 | 42 | 51 |

V4 also has lower tracking error in every condition (12–13 cm vs 16–25 cm).

## 4. Machine learning results

**Accuracy vs latency** (`grasp_ml_eval_accuracy.md`; figures `mass_error_vs_latency.png`, `physics_vs_residual.png`). Residual ridge vs physics at 100 ms:

| Prior | Residual ridge | Physics |
|---|---|---|
| None | 18.3 g | 25.8 g |
| 0.15 kg | 17.1 g | 23.2 g |
| 0.3 kg | 15.6 g | 23.9 g |
| 0.45 kg | 16.9 g | 27.1 g |

- **At 50 ms:** 27–30 g vs 33–37 g.
- **Residual vs direct ridge:** residual beats direct ridge at 50–100 ms, by 2–4 g with intervals excluding zero; from 200 ms the two are equal.
- **MLP and XGBoost:** never better.

**Robustness** (`grasp_ml_eval_robust.md`, `grasp_ml_robustness2.md`, `grasp_ml_eval_deploy.md`; figure `ml_robustness.png`). The physics estimate is trained on the same flights in every case.

| Condition | Residual ridge at 100 ms | Physics at 100 ms | Note |
|---|---|---|---|
| ±10 % thrust errors | 17.5 g | 29.2 g | |
| Sensor noise ×2 | 30.1 g | 35.2 g | |
| Outward offset, trained centred only | 93 g | 49 g | fails |
| Outward offset, other offset types trained | 34 g | 47 g | |
| Outward offset, all offset types trained | 19.9 g | 43.1 g | |
| Side and up offsets | 18 g | 26 g | |
| +20 ms actuation latency, centred-only model | 89 g | 40 g | The latency changes the closed-loop transient, so timestamp alignment does not help. |
| +20 ms latency, synthetic actuation-delay augmentation | 33 g | 44 g | Combined with offset training this drops back to 47 vs 39 g. Training on flown latency flights mixes regimes and hurts both estimators. |
| Different prior, pooled training | 21–23 g | — | |

**Uncertainty:** split-conformal 90 % intervals cover 98 % in distribution, but only 14–22 % under latency or outward-offset shift.

**Compute:** 0.15 ms per estimate (physics 0.04 ms), once per grasp.

**Mass use in the complete system** (`grasp_ml_eval_downstream.md`, `grasp_ml_eval_massuse.md`, `grasp_ml_eval_options.md`; figures `downstream_delivery.png`, `ml_options_delivery.png`):
- **Light-parcel losses happen at the reach transition.** At 0.1 kg, every payload-acceleration threshold exceedance with an early or true mass starts about 5.63 s, just after the weighing, when the payload-aware reach moves the arm to its light-parcel pose.
- **Holding the reach at the 0.3 kg pose removes most of them,** in both tests where it was tried:
  - true mass, 0.1 kg: 126 → 474 delivered;
  - Options A′/B′: 0.1 kg 460 vs 278.
- **The arm damping is not the cause:** holding it at 0.3 kg gives 91.
- **But the 0.3 kg pose is too far out for heavy parcels:** 0.4 kg 347 vs 500, 0.5 kg 330 vs 444.
- **V4's own prior rule also moves to the light pose after the weighing,** yet does not suffer. The arm state at the transition differs: −0.72 vs −0.63 rad at 5.5 s, plausibly because V4's gravity compensation assumes the 0.3 kg prior until then.
- **So the mechanism is only partly explained.** The reach-transition timing is established; the exact reason V4's prior protects it is not.

**Option A (residual ridge) vs Option B (physics), the review question.**

| | Option A: residual ridge | Option B: physics | V4 (no early estimate) |
|---|---|---|---|
| Accuracy at 100 ms, same training | 17.3 g | 27.0 g | — |
| Robustness | better under noise, thrust errors, offsets; worse under latency | better under latency | — |
| Compute per estimate | 0.15 ms | 0.04 ms | — |
| Delivery, reach waits for the weighing | 1,749 | 1,727 | **1,963** |
| Delivery, reach held at 0.3 kg | 1,641 | 1,645 | **1,963** |
| A vs B delivery | +93 / −71 (p 0.10); +13 / −17 | | |

**Recommendation: keep V4's mass handling and adopt neither option in the controller.** If an estimator is reported or used for monitoring, prefer Option A (more accurate and more robust, at negligible extra cost). Its benefit is to estimation, not to delivery, and the report should say exactly that.

## 5. Arm damping and CoM balancing

**Damping** (`damping_factorial_dev.md`; figure `damping_transferability.png`). Tuned conventional constant damping vs inertia-scaled damping, delivered of 200:

| Controller | Conventional → inertia-scaled |
|---|---|
| V4 | 147 → 151 |
| Neural-Fly | 102 → 107 |
| L1 | 127 → 129 |
| INDI | 116 → 122 (p 0.03, unadjusted) |
| PID + I | 93 → 93 |
| NMPC frozen | 40 → 37 |

- **Tracking and saturation are unchanged.**
- **Damping matters a lot against none** (historical factorial).
- **Inertia-scaled vs tuned constant is a small, consistent gain.**
- **What is ours:** the formula is standard; the application and its transferability are the contribution.
- **Test seeds 1400–1439** are not flown yet (Addendum I needs pre-registration).

**Balancing** (`balance_closeout.md`):
- **The controller underneath matters far more than the balancing rule:** V4 974–991, L1 725–742, INDI 653–667 of 1,120.
- **The path-aware rule's gain is not significant** (p 0.08 / 0.09 / 0.49).
- **The zigzag's abrupt stop caused most balancing losses.** With smooth braking, every rule delivers 471–484 of 560, except folding (432).

**Consolidated ablation** (existing experiments only, rules kept separate): `consolidated_ablation.md`. **Unsuccessful approaches, with demonstrated reasons:** `unsuccessful_approaches.md`.

## 6. Research novelty (`novelty_matrix.md`, verified sources)

**Supported (development):**
- V4's transport delivery lead over L1, INDI, Neural-Fly and PID + I. Equal with NMPC tracking within noise.
- Disturbance robustness against INDI and L1.
- The diagnosis of the benchmark gap.
- Residual learning's estimation gain over the conventional physics estimator.

**Provisional:**
- damping transferability (small, test not run);
- smooth-braking effect;
- the reach-transition mechanism (partly explained).

**Must not be claimed:**
- novelty of the momentum observer, the damping formula, Routh–Hurwitz analysis or flatness feed-forward;
- that better mass estimation improves delivery (development shows the opposite with V4);
- a validated payload-frequency model;
- physical grasp slip (it is an acceleration threshold);
- a top-two AdaptiveQuadBench rank for V4;
- superiority over NMPC with its tracking setting (not shown).

**Closest prior work:** FlyAware (RA-L 2026; vision plus post-grasp force sensing). Ours uses no force sensor, works within 100 ms, and combines physics with a learned residual.

## 7. Experiment accounting

**Flights completed overnight:**
- **MuJoCo:** 16,927. Main items:
  - observer delivery set, 1,507;
  - disturbance battery, 1,500;
  - frequency validation, 80;
  - mass-use study, 1,680;
  - Options A/B, 8,960;
  - NMPC tracking, 200, and NMPC diagnostic, 32;
  - offset test set, 1,320, and latency/offset training sets, 1,680 (short flights).
- **AdaptiveQuadBench, development seed 7:** 168 cells × 100 trials (6 controllers on Windows, MPC and L1-MPC in WSL), plus 12 MPC equivalence trials.

**Flights avoided:**
- K_free 20 duplicates: 2,400 delivery + 1,500 battery flights;
- early rejection: about 1,300 delivery flights, plus general cells and battery for three candidates (about 1,800);
- MPC sharding: about 5 h of wall time.

**Failed or interrupted runs:**
- the serialised MPC run (stopped, nothing written);
- the original stage-1 chain (stopped for the amendment);
- the first NMPC tracking run (paused, then completed);
- an unbudgeted ML job (stopped, rerun inside the budget);
- three analysis-script bugs, fixed and rerun: missing constant, newline literals, outlier calibration.

**Corrupt or invalidated results:** none found. Six diverged training transients were dropped and documented.

**Remaining (all need your approval first):**
- Addendum I damping test;
- Addendum J final tests;
- mass-estimation final split.

Sizes are in the Addendum J draft.

## 8. Recommended plan, Nov 29 – Dec 4

1. **Nov 29 (today):** review and approve Addendum J and the decisions below. I then pre-register Addendum I and J, commit them, and prepare the test runners.
2. **Nov 29 night – Dec 1:** run the frozen tests on fresh seeds, all inside the budget:
   - (a) the specialised transport benchmark, recommended reduced core: about 8,800 flights, NMPC about 6.7 h with 4 workers;
   - (b) the damping test, seeds 1400–1439;
   - (c) AdaptiveQuadBench seed 2026, nine controllers, MPC from parallel copies (about 1.5 h);
   - (d) the mass-estimation final split (about 3,200 short flights).
3. **Dec 2:** analysis, final figures on test data, statistics (Holm-corrected).
4. **Dec 3:** report and presentation only.

**Stop:**
- V5 / torque observer;
- CoM balancing;
- internal-mass parcel;
- RL;
- further ML integration attempts;
- any V4 retuning.

**In the report:**
- the complete-system comparison (complete-system and shared-component);
- disturbance robustness;
- the benchmark diagnosis;
- the ML estimator with its honest downstream result;
- damping transferability;
- the unsuccessful-approaches table.

## 9. Decisions requiring your approval

1. **V4's arm damping in the final evaluation:**
   - ζ = 1.0 as frozen (recommended), or
   - ζ = 0.25 from the damping-factorial tuning.
2. **NMPC baseline:** use the tracking setting as the competent configuration (recommended; frozen reported as historical).
3. **ML in the final architecture:** recommended **none**, keep V4's prior rule; report the estimator separately (Option A preferred as an estimator).
4. **Specialised benchmark size:** the recommended reduced core (about 8,800 flights) or the larger grid.
5. **Primary hypothesis HJ1:** against NMPC tracking (the strongest development baseline). Development difference +10 missions, p = 0.17, so the test may not show superiority.
6. **AdaptiveQuadBench seed 2026:**
   - nine controllers only (recommended), or
   - also V4 + torque observer as a clearly labelled exploratory entry.
7. **Pre-register and run the Addendum I damping test** (seeds 1400–1439)?
8. **Report wording:** "payload acceleration threshold exceeded", never "slip" or "grasp failure".
9. **Whether to investigate the reach-transition mechanism** (why V4's prior rule protects light parcels) as future work only. Recommended: future work; no V4 change before Dec 4.
<!-- Cups_Y1106 -->
