# Pre-registration: validation study for the paper

Written on 2026-11-25, before any flight on the new test seeds (500-519) and before the equal-budget tuning. Committed to git before
those flights are flown, so the commit time shows that the hypotheses, metrics, tests and settings rules were fixed in advance.

## Question

With every controller given the same payload-aware arm damping, does our controller (wind feed-forward from a mass-informed momentum
observer + gust-aware tilt stiffening + arm damping made possible by the servo armature) finish more heavy-parcel flights in strong
wind, and track the path more closely, than Neural-Fly, L1 adaptive control, INDI, a high-integral PID and an NMPC with a disturbance
observer, each tuned with the same budget?

## Methods compared

| Label | Method |
|---|---|
| ours | wind-aware flight + payload-aware arm damping |
| nf | Neural-Fly (DAIML-trained residual force, composite adaptation) + the same arm damping |
| l1 | L1 adaptive (L1Quad-style force estimate) + the same arm damping |
| indi | INDI outer loop + the same arm damping |
| pidi | high-integral PID (anti-windup) + the same arm damping |
| nmpc | translational NMPC (thrust and tilt limits) with a momentum disturbance observer + the same arm damping |

## Failure rule (primary) and metrics

- **Failure (primary rule):** tilt past 100 deg, or more than 5 m from the path, or any part of the robot touching the floor, before 20 s.
- **Primary metric:** share of flights finished, heavy parcels (0.3, 0.4, 0.5 kg), wind x2 (gusts to ~6 m/s), both paths.
- **Secondary metrics:**
  1. tracking error = RMS distance of the centre of mass from the path, t = 2 s to 20 s, on flights all compared methods finish (paired);
  2. delivery = finished and the parcel never sustained a gripper acceleration above 0.5 g for 50 ms or more (friction-held parcel);
  3. time with the busiest rotor at its thrust limit;
  4. the same metrics at wind x1 and for all loads.
- **Sensitivity (reported, not used for decisions):** tilt limit 60 / 80 / 100 deg; distance limit 1 / 2 / 5 m; floor rule on / off;
  slip threshold 0.3 / 0.5 / 0.8 g and sustain time 0 / 50 / 200 ms.

## Hypotheses and tests

- **H1 (primary):** on the new test seeds 500-519 (2 paths x 3 heavy loads x 20 seeds = 120 flights per method, wind x2), ours finishes
  more flights than each other method. Test: McNemar exact test on paired flights, one-sided, Holm-corrected over the five comparisons,
  family-wise alpha = 0.05. Effect size: difference in finish rate with a 95 % bootstrap interval (resampling seeds).
- **H2:** on the same flights, ours has a lower paired tracking error than each other method. Test: Wilcoxon signed-rank, one-sided,
  Holm-corrected over five comparisons. Effect size: median paired difference with a 95 % bootstrap interval.
- **H3 (robustness):** under each simulator perturbation below, ours still finishes more heavy strong-wind flights than the best other
  method (development seeds 300-319, 120 flights each). Reported per perturbation with intervals; no claim of significance in every cell.
- Results that go against ours are reported in the same way as results in its favour.

## Equal-budget tuning

- Every method, ours included, gets **40 settings** drawn from a scrambled Sobol sequence (seed 0) over the ranges below (log-uniform
  where marked), flown on tuning seeds 300-309, wind x2, heavy parcels (60 flights per setting).
- Selection: most flights finished (primary rule); ties broken by lower paired tracking error, then by the earlier Sobol index.
- The arm damping ratio is part of every method's search (same range), so no method is handicapped by our choice of damping.

| Method | Ranges |
|---|---|
| ours | k_obs 0.5-8 /s (log), wn_gust 6-12 rad/s, gust_full 0.03-0.3 (log), zeta 0.5-2 |
| nf | Q 0.3-3000 (log), k_s 0-2, R 0.1-10 (log), lambda 0.001-0.1 (log), zeta 0.5-2 |
| l1 | a 2-40 (log), w_c 4-50 rad/s (log), zeta 0.5-2 |
| indi | filter cutoff 1.5-30 Hz (log), zeta 0.5-2 |
| pidi | k_i 0.1-10 (log), anti-windup limit 2-10 m/s^2, zeta 0.5-2 |
| nmpc | position weight 1-100 (log), acceleration weight 0.01-1 (log), observer gain 0.5-8 /s (log), zeta 0.5-2 |

After tuning, the chosen settings are written to `Code/paper/config.json` and committed **before** the test flights.

## Robustness perturbations (H3)

Wind gust time constant 0.5 s and 5 s (instead of 1.5 s); steady wind 3 m/s and 5 m/s plus gusts; aerodynamic drag x0.5 and x1.5; sensor
noise x2; control latency 10 ms and 20 ms; servo armature 0.0025 and 0.01 kg m^2 (controller told the true value); robot 15 % heavier than
the controller's model; rotor thrust limit 8 N and 12 N.

## Other experiments

- **Factorial ablation** of ours on development seeds 300-319: wind feed-forward on/off x gust stiffening on/off x damping none / fixed
  (0.5 kg) / weighed x observer mass measured / robot-only (24 variants, 120 flights each).
- **Hybrids:** L1 and INDI with our gust stiffening added, to isolate where the gain comes from.
- **Neural-Fly in steady wind:** steady winds of 2-6 m/s in fixed directions, Neural-Fly retrained on steady-wind data; all methods compared.

## What would count against the claim

H1 failing for any method after correction; the ranking flipping under the sensitivity rules; the gain vanishing under most robustness
perturbations; a hybrid (baseline + our gust stiffening) matching ours, which would mean the gain is the stiffening alone.

## Addendum A (Nov 26 2026, written before any flight on seeds 600-619): delay compensation

**Why.** The validation study (H3) found one clear failure: with 10 or 20 ms of rotor-command delay ours completes 36 % / 2 % of the
heavy, strong-wind development flights against 79 % / 63 % for NMPC + DOB, and the exploratory diagnosis showed the gust stiffening is
what a delay breaks (attitude oscillation that saturates the rotors).

**Change.** A predictor for a known actuation delay (`harness._latency`, `predict_ms`): the attitude and body rate handed to the controller
are the estimate propagated through the controller's own last commands for the assumed delay (rigid body, J dw/dt = M - w x J w).
With no delay it does nothing, so the nominal method and every earlier result are unchanged. Designed and checked on the tuning seeds
300-309 only (Plots/paper/delay_compensation.md); compensating the estimator's own 10 ms delay as well gave no gain and is not used.

**Fairness.** The same predictor, with the same assumed delay, is given to every baseline. No setting of any method is re-tuned.

**Test.** New seeds 600-619 (never flown before), heavy parcels, strong gusts (wind x2), both paths: 120 flights per method and
condition. Conditions: no delay; 10 ms delay; 20 ms delay; the predictor's assumed delay equals the true delay.

- **H4 (primary):** under 10 ms and under 20 ms of delay, ours with the predictor completes more flights than each baseline with the
  predictor (exact McNemar, one-sided, Holm over 5 baselines x 2 delays = 10 tests, alpha 0.05).
- **H5 (replication of H1):** with no delay, ours completes more flights than each baseline on this second, fresh test set (exact McNemar,
  one-sided, Holm over 5).
- Reported, not tested: tracking error on shared flights (Wilcoxon), each method's change with vs without the predictor.

**What would count against.** Any H4 comparison failing after correction; a baseline gaining more from the predictor than ours and
overtaking it; H5 failing (the main result not replicating on fresh seeds).

## Addendum B (Nov 26 2026, written before any flight on seeds 700-759): confirmatory test against NMPC + DOB

**Why.** Ours completed more heavy, strong-gust flights than NMPC + DOB on both test sets so far, but the difference was significant on
the first (seeds 500-519: 17 vs 3 flights only one method completed, Holm p = 0.0013) and not on the second (seeds 600-619: 14 vs 6,
Holm p = 0.058). Pooling them after seeing the second result would be a post-hoc analysis, so a larger confirmatory test is run instead.

**Design.** New seeds 700-759 (never flown), heavy parcels (0.3 / 0.4 / 0.5 kg), strong gusts (wind x2), both paths, no delay: 360 flights
each for ours and NMPC + DOB, frozen settings from config.json, nothing changed. Power (from the two earlier sets: ~17 % of flights
discordant, ~75 % of those in favour of ours): > 99 % at alpha 0.05.

- **H6 (primary, single test):** ours completes more flights than NMPC + DOB (exact McNemar, one-sided, alpha 0.05).
- Reported, not tested: completion within 1 m of the path, tracking error on shared flights (Wilcoxon), delivery.

**What would count against.** H6 failing; a discordance ratio below 60 : 40.

## Addendum C (Nov 26 2026, written before any flight on seeds 800-819): wind-aware heading

**Why.** Every method failed in steady wind (0-2 % at 5 m/s with heavy parcels). Diagnosis: the wind acts on the drone body while the
centre of mass sits toward the arm and parcel; flying with the arm downwind is an unstable weathervane that the rotors' yaw authority
cannot hold, so the drone turns round and crashes (shared low-level controller, all methods).

**Change.** Wind-aware heading (`harness._wind_heading`, `wind_heading`): the heading is commanded so that the centre-of-mass offset points
into the observer's mean wind force (stable weathervane), plus heading integral action (`yaw_ti` 0.5 s). Every method runs the same
momentum observer in this simulator, so the same planner is given to all six. Checked on development seeds 300-319 only
(Plots/paper/improvements.md): steady 3 and 5 m/s, all parcels, 100 % for every method (from 0-100 %); strong gusts ours 89 -> 94 %,
NMPC + DOB 74 -> 90 %, others 50-56 -> 68-77 %.

**Test.** New seeds 800-819, both paths, heavy parcels, 120 flights per method and condition, every method with the planner:
(i) steady 5 m/s + light turbulence, (ii) strong gusts (wind x2).

- **H7:** in steady 5 m/s, ours tracks the path more closely than each baseline (paired Wilcoxon on shared completed flights,
  one-sided, Holm over 5).
- **H8:** in strong gusts, ours completes more flights than each baseline (exact McNemar, one-sided, Holm over 5).
- Reported: completion in steady wind, tracking in gusts, delivery.

**What would count against.** Any H7 comparison failing; H8 failing against the learned / adaptive baselines. (Against NMPC + DOB,
H8 may fail: on the development seeds the gap was 94 vs 90 %, p = 0.13.)

## Addendum D (Nov 26 2026, written before any flight on seeds 900-919): parcel-safe acceleration limit

**Why.** With the wind-aware heading, NMPC + DOB delivered more parcels than ours in strong gusts (72 % vs 58 % on seeds 800-819).
Diagnosis (development and tuning seeds, Plots/paper/improvements.md): ours rejects gusts tightly and holds horizontal accelerations
above the slip limit for longer than 50 ms; NMPC + DOB's exceedances are brief. Turning the wind feed-forward off or low-passing it, a
clean mass handover, a gust-aware folded posture and an on/off slip guard were tried and did not close the gap.

**Change.** A horizontal acceleration cap on the total commanded acceleration (path + feedback + wind feed-forward; `harness._acc_cap`,
`acc_cap`). Two settings chosen on the tuning seeds and checked on the development seeds: **0.40 g** (default: delivery 62 -> 72 %,
tracking 14.8 -> 15.3 cm) and **0.25 g** (parcel-safe: delivery 82 %, tracking 29.8 cm).

**Fairness.** Every baseline gets the wind-aware heading and the same 0.25 g cap (on the development seeds it raised L1 to 75 % and
INDI to 73 % delivered; it does not act on NMPC + DOB, whose MPC plans its own accelerations under a tilt constraint).

**Test.** New seeds 900-919, both paths, heavy parcels, strong gusts, 120 flights per method: ours at 0.25 g and at 0.40 g; the five
baselines at 0.25 g; all with the wind-aware heading and heading integral.

- **H9 (primary):** ours at 0.25 g delivers more parcels than each baseline (exact McNemar on delivered, one-sided, Holm over 5).
- **H10:** ours at 0.25 g tracks the path more closely than each baseline (paired Wilcoxon on shared completed flights, one-sided,
  Holm over 5).
- Reported: ours at 0.40 g on all metrics; completion.

**What would count against.** H9 failing for any baseline (in particular NMPC + DOB); H10 failing for L1 or INDI.

## Addendum E (Nov 26 2026, written before any flight on seeds 1000-1019): learned arm shock absorber (reinforcement learning)

**Why.** The project's aim includes learning. After Addendum D, ours delivers the parcel as often as the best baselines only at the
0.25 g acceleration cap, which doubles its tracking error (development seeds: 82 % / 29.8 cm at 0.25 g, 72 % / 15.3 cm at 0.40 g).
A fixed cap cannot be gentle only when the parcel is at risk.

**Change.** `rl_absorber.py`: a PPO policy on top of ours, 50 Hz after the grasp, onboard signals only. Version 1 (arm joint-target
offsets only) was trained to 1.2 M steps and did not change delivery on the development seeds (82 -> 82 % at 0.25 g, 72 -> 70 % at
0.40 g); it is reported as a negative result and not tested. Version 2 (`--mode armcap`: arm offsets + the horizontal acceleration
cap, 0.15-0.50 g, reward aimed at runs above the slip limit) is the tested method. Training seeds 2000-9999 only; 2 M steps.
Development seeds 300-319 (heavy, strong gusts): 76 % delivered / 16.4-16.9 cm at 0.4 M and 0.8 M steps.

**Checkpoint selection (fixed now, development seeds only).** Among the version 2 checkpoints at 1.2 M, 1.6 M and 2.0 M steps, the one
with the most parcels delivered on the development seeds; ties broken by lower median tracking error. Frozen before the test.

**Test.** New seeds 1000-1019, both paths, heavy parcels, strong gusts, 120 flights per controller, every controller with the
wind-aware heading and heading integral: ours + RL (cap 0.40 g until the grasp, then learned); ours at a fixed 0.40 g; ours at a fixed
0.25 g; the five baselines at 0.25 g (`experiments.py rl_test`, RL_CAP=0.40).

- **H11 (primary):** ours + RL delivers more parcels than ours at a fixed 0.40 g (exact McNemar on delivered, one-sided).
- **H12:** ours + RL tracks the path more closely than ours at a fixed 0.25 g (paired Wilcoxon on shared completed flights,
  one-sided). Its delivery against the fixed 0.25 g is reported (no claim of superiority).
- **H13 (secondary):** ours + RL against each baseline at 0.25 g: delivered (exact McNemar, one-sided, Holm over 5) and tracking
  (paired Wilcoxon, one-sided, Holm over 5).
- Reported: completion for all.
- Reported control (added before any flight of ours + RL or of this control on seeds 1000-1019; the fixed-cap baseline flights had
  started): ours at a fixed cap equal to the selected policy's mean learned cap over its 120 development flights, rounded to 0.01 g
  (`RL_FIXED_CAP`). On development flights the learned cap averaged ~0.33 g and moved between ~0.28 and ~0.36 g, so this control
  separates "a better fixed cap" from "a cap that adapts".

**What would count against.** H11 failing (the learning adds nothing over the fixed cap); H12 failing (the learned cap is just the
0.25 g cap in disguise); ours + RL no better than the fixed mean-cap control (the learning only found a constant).

**Frozen (before any flight of ours + RL or of the control on seeds 1000-1019).** Development seeds: delivered 93 / 94 / 95 of 120 at
1.2 / 1.6 / 2.0 M steps, so the **2.0 M checkpoint** (`armcap/policy_1999800.npz`, copied to `Code/paper/models/rl_armcap_policy_2M.npz`)
is the tested policy. Its mean learned cap over the 120 development flights is 0.3235 g, so the control is ours at a **fixed 0.32 g**.

## Addendum F (Nov 27 2026, written before any test flight and before the development runs; only smoke flights on development seeds 21000 and 300 came first): integral action and a parcel-only acceleration cap

**Why.** The general benchmark (`Plots/benchmark/general_benchmark_mujoco.md`, seeds 20000-20029) showed two weaknesses of ours
outside its own task:
- Without a parcel it tracks less precisely than PID + I (median 29 vs 18 cm). Every motor in the simulator has a random gain error
  (`real_sim.py`), so the rotors produce a steady roll/pitch moment. The PD attitude law balances it only with a steady tilt error
  (4-13 deg), which leaves a 15-45 cm hover offset in calm air. With equal motor gains, ours hovers within 1 cm (3 seeds).
- The deployed 0.40 g acceleration cap protects the parcel but also applies with no parcel, so the deployed controller fails the
  2.4 m/s agile circle every time.

**Changes** (both default off; every earlier flight reproduces):
- *Integral action*, two candidate forms:
  - **attitude integral** `att_ti` = ti s: M_xy -= (k_R / ti) * integral of the tilt error. It is the same form as the existing
    heading integral and acts on the cause (a moment). It estimates a moment while the momentum observer estimates a force, so the
    two do not double-count. Anti-windup: |integral| <= 0.5 rad s, and no integration while the tilt error exceeds 0.35 rad.
  - **horizontal position integral** `pos_ki` = ki: a_I = ki * integral of the position error, inside the acceleration cap.
    Anti-windup: |a_I| <= 0.30 g, and no integration while the cap is limiting or the position error exceeds 0.5 m.
- *Parcel-only cap* `cap_task`: the 0.40 g cap applies only while a parcel is carried (after the grasp, mass estimate above
  0.05 kg). Otherwise only the robot's own thrust and tilt limits apply.

**Versions.**
- V1 = deployed controller (frozen setting: wind-aware heading, heading integral, 0.40 g cap), unchanged.
- V2 = V1 + selected integral.
- V3 = V1 + parcel-only cap.
- V4 = V1 + both.
- V1 stays the reference; nothing is replaced silently.

**Development (selection only).**
- Benchmark cells, development seeds 21000-21009 (10 per cell):
  - hover calm, figure eight calm and hover in steady wind, each with bare and empty-arm configurations ("no-parcel tracking");
  - gusty circle and unseen turbulence, each with an unknown parcel ("parcel cells");
  - agile circle, bare and empty arm.
- Delivery mission, development seeds 300-319: both paths, all five loads, winds x1 and x2, 400 missions.
- Flown for V1, V3 and six V4 candidates: ti in {0.5, 1, 2, 4} s and ki in {1, 4}.

**Selection rule (fixed now).** A candidate is eligible if, on the development seeds, all three hold:
- it delivers at least V3's count minus 4 (1 %);
- it completes at least as many agile circles as V3;
- it completes at least V3's count minus 1 on the parcel cells.

Among eligible candidates, choose the one with the lowest median per-flight RMSE on the no-parcel tracking cells (60 flights; a
failed flight counts as worst). Candidates within 0.5 cm of the best tie, and the gentlest of them wins (largest ti, then smallest
ki). If no candidate is eligible, no integral is adopted, and V2/V4 are not tested. Implemented in `benchmark.py addf_select`; the
choice is written to `Plots/benchmark/addendum_f_setting.json` and committed before the test.

**Test.** Fresh seeds:
- benchmark cells on seeds 22000-22029 (30 per cell; 300 flights per version);
- delivery mission on seeds 1200-1219 (400 missions per version);
- all for V1-V4, with PID + I on the benchmark cells as a reference.

Run with `benchmark.py addf_test`, analysed with `addf_report`.

**Hypotheses.** HF1 and HF2 use Holm over two:
- **HF1 (primary):** V4 tracks more closely than V1 on the no-parcel tracking cells: paired per-flight RMSE (failed flight = worst),
  180 pairs, one-sided Wilcoxon signed-rank.
- **HF2:** V4 completes the agile circle more often than V1: 60 pairs, exact one-sided McNemar.
- **HF3 (non-inferiority):** V4 delivers no more than 5 points fewer parcels than V1. The lower bound of the one-sided 95 %
  seed-bootstrap interval of the difference (resampling the 20 seeds) must be above -5 points.
- **Reported:**
  - V2 and V3 against V1 (which change does what);
  - the parcel cells;
  - V4 against PID + I on the no-parcel cells (no claim).

**What would count against.**
- HF1 failing (the integral does not fix the tracking weakness on fresh seeds).
- HF3 failing (fixing general flight costs parcel delivery).
- V4 clearly behind PID + I without a parcel.

**Also added (phase 1 benchmark, no tuning).** A "payload-aware geometric" controller (`geo_payload` =
`abl_ff0_g0_weighed_m1`: our mass estimate, payload-aware gains and weighed arm damping, no wind feed-forward or gust stiffening) is
flown on the phase 1 scenarios. This separates the value of the payload layers (plain geometric vs payload-aware geometric) from the
value of the wind handling (payload-aware geometric vs ours).

**Frozen (before any flight on seeds 22000-22029 or 1200-1219).** The selection rule chose the **horizontal position integral,
ki = 4** (`Plots/benchmark/addendum_f_dev.md`). On the development seeds it delivered 290 of 400 (V3: 289) with no-parcel tracking
4.0 cm (V3: 28.1 cm). Every attitude-integral candidate was ineligible: deliveries fell to 185-279. So V2 = V1 + `pos_ki` 4, and
V4 = V1 + `pos_ki` 4 + parcel-only cap.

**Result (seeds 22000-22029 and 1200-1219, `Plots/benchmark/addendum_f_test.md`).**
- **HF1 holds:** no-parcel tracking median 22.4 -> 3.8 cm (Holm p = 3e-30).
- **HF2 holds:** agile circle completed 0 -> 57 of 60 (Holm p = 7e-18).
- **HF3 holds:** delivery 71.8 -> 70.2 %; lower bound -3.2 points, above the -5 point margin.
- Which change does what:
  - the integral fixes the tracking (V2: 3.8 cm);
  - the parcel-only cap fixes the agile circle (V3: 52 of 60);
  - neither changes the parcel cells (52-56 of 60, 16 cm).
- Against PID + I (reference, no claim): V4 tracks more closely without a parcel (3.8 vs 14.2 cm) and completes more parcel-cell flights
  (55 vs 29 of 60). PID + I is still more precise on the agile circle (17.8 vs 31.1 cm bare, 8.7 vs 17.7 cm arm).

## Addendum G (Nov 27 2026, written before any flight of our controller on the benchmark's evaluation seed): independent benchmark, AdaptiveQuadBench

**What.** AdaptiveQuadBench (Zhang, Tao, Cheng, Hovakimyan, Mueller, arXiv 2510.03471; github.com/Dz298/AdaptiveQuadBench, MIT licence).
- Pinned versions: commit `d4c273861aa0ce6750818af0b1b63a2a40408e52`, with its RotorPy fork at `07e6e2c57d55fc563ac55f9c44153c2769f0ae73`.
- Installed unmodified in `../Capstone_local_files/adaptivequadbench`, with its own Python 3.12.9 environment; versions are recorded in
  `pip_freeze.txt` there.

**Step 1, reproduction (before our controller is added).** The paper's Table II (no disturbance) is its only numeric result. It is
reproduced with the benchmark's own pipeline (`Code/paper/aqb_original.py`, identical to its `run_eval.py` apart from lazy controller
imports), 100 trials, for geo, geo-a, l1geo, indi-a and xadap.

**Our controller.** Ported in `Code/paper/aqb_ours.py` as V1 (deployed, 0.40 g cap) and V4 (Addendum F: position integral ki 4, parcel-only
cap, so no cap here).
- Only features that need the manipulator or a parcel are off: arm-joint weighing, arm damping, payload-aware gain softening, wind-aware
  heading, and arm compensation.
- Gains are our natural frequencies times this robot's own mass and inertia. They were not tuned on this platform: a development check
  (seed 7, 10 trials, four cells) showed stable flight.
- If tuning were ever needed, it would use seed 7 only.

**Evaluation (seed 42, the benchmark's default).**
- (a) Every experiment (no disturbance, wind, model uncertainty, external force, external torque, rotor efficiency, payload) x every
  trajectory (random, hover, circle), 100 trials each, for geo, geo-a, l1geo, indi-a, xadap, ours V1 and ours V4.
- (b) Disturbance tolerance ("when2fail"): random trajectories, 50 trials per level, rising intensity, with these grids:
  - wind 0-10 m/s;
  - force 0-8 N;
  - torque 0-0.5 N m;
  - rotor efficiency 0-0.6;
  - payload 0-2 x mass;
  - model uncertainty 0-0.9.
- (c) The benchmark's delay-margin test.
- MPC and L1-MPC need acados and are omitted from the first run. Including them in the final evaluation will be attempted.

**Metrics.** Per cell:
- position RMSE (median, with the benchmark's mean ± sd as well);
- maximum deviation;
- success under the benchmark code's rule (RMSE < 5 m), the paper's rule (never more than 5 m off) and a strict 1 m rule;
- motor saturation;
- computation time.

Disturbance tolerance = the highest intensity at which a controller keeps at least 90 % success (paper's rule) and at least 90 % under
the 1 m rule.

**Summary (fixed now).** In each cell, controllers are ranked by median RMSE, with a failed trial (paper's rule) counting as worst. The
mean rank over the 21 cells is reported. V4 vs V1: paired per-trial RMSE over all cells (Wilcoxon, two-sided), reported. No other
significance claims are made; every cell is shown, favourable or not.

**What would count against.**
- V4 ranking below the plain geometric controller (geo) overall.
- V4 failing more trials than every adaptive controller.
- V4 with a lower disturbance tolerance than geo in most disturbance types.

**Deviations from the benchmark protocol (known now).**
- Run serially: its parallel pool hangs on Windows. Trials are seeded identically, so the scenarios are the same.
- Python 3.12 instead of 3.11, numpy 2.2.3 (unpinned upstream); no conda.
- Random trajectories in the delay test are seeded (unseeded upstream).
- The repository's quadrotor (0.826 kg, motor time constant 0.005 s) differs from the paper's Table I (0.75 kg, 0.01 s). The repository
  is used as published.

**Result (seed 42, `Plots/benchmark/independent_benchmark_aqb.md`).**
- **Reproduction:** Table II reproduced for geo, geo-a, l1geo, indi-a and xadap; geo and geo-a are about 1 sd better than published. geo's
  delay margin on the circle is 0.06 s, as in the paper.
- **Mean rank over 21 cells:** indi-a 1.62, l1geo 3.00, xadap 3.24, ours V4 3.86, ours V1 4.86, geo-a 5.38, geo 6.05.
- **V4 vs V1:** median RMSE 0.203 -> 0.144 m (p = 5e-158).
- **Where V4 does well:** best or near-best under wind and external force; force tolerance > 8 N (5 m rule) / 4 N (1 m rule); delay
  margin 0.06 s, equal to geo.
- **Where it does badly:** torque-type disturbances (external torque, rotor efficiency, payload with a centre-of-mass offset). There it
  leaves 1 m in 6-38 of 100 trials per cell, while indi-a, l1geo and xadap stay within 1 m (one trial for indi-a).
- **Model uncertainty:** V4 holds 90 % success at no level (like geo and geo-a).
- **V1:** its 0.40 g cap fails every circle trial under the 1 m rule.
- **Against-criteria:**
  - V4 does not rank below geo (3.86 vs 6.05).
  - V4 does not fail more trials than every adaptive controller under the paper's 5 m rule (4 vs geo-a 24). Under the strict 1 m rule it
    does (132 vs 0-39).
  - V4's tolerance is not lower than geo's in any disturbance type.

## Addendum H (Nov 27 2026, written before any development or test run of the full grid; only a 4-cell check on AdaptiveQuadBench seed 7 and two missions on development seed 301 came first): torque disturbance observer

**Why.** The independent benchmark (Addendum G) showed that ours rejects forces well but not torques. External torque, rotor efficiency
and an off-centre payload leave 6-38 % of trials beyond 1 m, while INDI, L1 and Extreme Adaptation stay within 1 m. Ours estimates
unknown forces (momentum observer) but has no estimate of unknown torques.

**Change (conventional control, before any RL).** A torque disturbance observer, the angular-momentum counterpart of the wind observer:
- tau_hat = K (L - L0 - integral(M_applied - w x L + tau_hat) dt), and M_cmd = M - tau_hat.
- L = J w on the plain quadrotor. In MuJoCo, L = J_c w + R^T H_arm, using the same terms as the arm feed-forward.
- M_applied = the moment of the controller's own rotor commands about the centre of mass.
- Clipped at 0.5 N m roll/pitch (yaw 0.15).
- Code: `aqb_ours.py` (`ours_v5k<K>`) and `harness._torque_observer` (`tdo_k`).
- **V5 = V4 + torque observer.** V1 and V4 are kept unchanged. Candidates: K in {5, 10, 20, 40} /s.

**Development (selection only).**
- AdaptiveQuadBench, development seed 7: all 21 cells, 100 trials, V4 and the four candidates.
- MuJoCo: the Addendum F benchmark cells on seeds 21000-21009 and the delivery mission on seeds 300-319 (400 missions), for the four
  candidates; the V4 runs from Addendum F development are reused.

**Selection rule (fixed now).** A candidate is eligible if, in MuJoCo development, all three hold:
- it delivers at least V4's count minus 4;
- it completes at least as many agile circles as V4;
- it completes at least V4's count minus 1 on the parcel cells.

Among eligible candidates, choose the lowest AdaptiveQuadBench development score. Score = mean over the 21 cells of log(median RMSE),
with a failed trial (5 m rule) counting as 10 m. Candidates within 2 % of the best tie; the smallest K wins. If none is eligible, V5
is not tested. Implemented in `benchmark.py addh_select`; the choice is committed before any test flight.

**Test (fresh seeds, never flown).**
- AdaptiveQuadBench seed **2026**: all 21 cells x 100 trials, disturbance tolerance and delay margin, for **every** benchmark controller
  (geo, geo-a, l1geo, indi-a, xadap) and ours V1, V4 and V5. V5 is also reported on seed 42 (already seen; secondary).
- MuJoCo: Addendum F benchmark cells on seeds **23000-23029** and the delivery mission on seeds **1300-1319** (400 missions), for V4
  and V5 (V1 for reference).

**Hypotheses.**
- **HH1 (primary):** on seed 2026, V5 has a lower per-trial RMSE than V4 over all 21 cells (2100 paired trials, failed = worst,
  one-sided Wilcoxon).
- **HH2:** on the torque-type cells (torque, rotor efficiency, payload x 3 paths; 900 pairs), V5 leaves 1 m in fewer trials than V4
  (exact one-sided McNemar).
- HH1 and HH2 use Holm over two.
- **HH3 (non-inferiority, MuJoCo):** V5 delivers no more than 5 points fewer parcels than V4. The lower bound of the one-sided 95 % seed
  bootstrap must be above -5.
- **HH4 (claims against other methods):** on seed 2026, for each of geo, geo-a, l1geo, indi-a and xadap, one-sided paired Wilcoxon over
  the 2100 trials of per-trial RMSE (failed = worst), V5 lower; Holm over five. "V5 tracks better than X on this benchmark" is claimed
  only where this holds. The reverse direction (X lower than V5) is tested and reported the same way.
- **Reported:**
  - mean rank of every controller over the 21 cells;
  - disturbance tolerance and delay margin;
  - MuJoCo no-parcel tracking and parcel cells.

**What would count against.**
- HH1 failing.
- HH3 failing (the observer costs parcels, as the attitude integral did).
- V5 still beyond 1 m in more torque-type trials than INDI, L1 and Extreme Adaptation.

**Development result (`Plots/benchmark/addendum_h_dev.md`): no candidate eligible, so V5 is not tested.**
- The torque observer did what it was meant to on AdaptiveQuadBench: development score median 0.129 m (V4) -> 0.082 / 0.072 / 0.066 /
  0.062 m for K = 5 / 10 / 20 / 40.
- It also improved MuJoCo no-parcel tracking: 4.0 -> 1.8-2.1 cm.
- But it lost MuJoCo deliveries: 290 (V4) -> 278 / 284 / 261 / 226 of 400.
- The extra losses are mostly mid-carry parcel slips with heavy parcels, and they grow with K: slips 6-10 s after the start go 1 -> 7 /
  13 / 38 for K = 10 / 20 / 40.
- Interpretation: a fast observer cancels the oscillating reaction torque of the swinging arm and parcel (about 1-3 Hz). That holds
  the body rigid and passes the motion into the parcel.

## Addendum H2 (Nov 27 2026, written after the Addendum H development result and before any H2 flight): slow torque observer

**Why.** The torques the observer should cancel are persistent: motor gain mismatch, a payload's offset weight, and the benchmark's
constant torques. The parcel's swing is oscillatory. An observer slower than the swing (K well below 2 pi x 1 Hz) should estimate the
persistent part and leave the swing to the arm damping.

**Change.** The same observer, with candidates K in {0.5, 1, 2} /s. Nothing else changes.

**Development, selection rule, test seeds and hypotheses.**
- Identical to Addendum H, with the same rule and the same V4 reference: AdaptiveQuadBench seed 7; MuJoCo seeds 21000-21009 and
  300-319.
- Test seeds stay fresh: AdaptiveQuadBench 2026, MuJoCo 23000-23029 and 1300-1319.
- The development seeds are now used for a second selection, which may make the development numbers slightly optimistic. The test
  seeds are what decide.
- If no H2 candidate is eligible either, the torque observer is reported as a negative result for parcel delivery, and no further
  variant is tried before the test.

**H2 development result (`Plots/benchmark/addendum_h_dev.md`): no candidate eligible.**
- Deliveries: 281 / 274 / 275 of 400 for K = 0.5 / 1 / 2 (V4: 290).
- All seven torque-observer settings (K 0.5-40) deliver fewer parcels than V4, by 6 to 64 flights.
- They do improve general flight: AdaptiveQuadBench development median 0.129 m -> 0.062-0.119 m; MuJoCo no-parcel tracking 4.0 ->
  1.8-3.4 cm.
- As fixed in H2, the torque observer is reported as a trade-off: better general flight, 2-4 % fewer parcels delivered at the gentlest
  settings. It is not tested on the fresh seeds, and V4 remains our controller. The test seeds (AdaptiveQuadBench 2026, MuJoCo
  23000-23029 and 1300-1319) are still unused.

## Addendum J (Nov 29 2026, 17:50 EST, written before any flight on seeds 1600-1639, AdaptiveQuadBench seed 2026 or grasp seeds 4000-4009): final full-range evaluation of canonical frozen V4

**Source.** The draft `Plots/benchmark/addendum_J_draft.md`, as corrected for configuration accuracy on branch
`experimental/v4-internal-improvements` (commit f1ca611). Every correction is marked [CORRECTED] there. The open [DECISION] items are
resolved below, using the options the draft and `Plots/morning_report.md` recommended. Where this addendum and the draft differ, this
addendum governs.

**Disclosure.** It was written after every development result reported up to now. That includes the medium-payload envelope study
(`experimental/v4-medium-envelope`), which was selected after development results were seen. No seed named here has been flown. The
archive was checked: no flights exist for seeds 1600-1639, `damp_factorial/test`, `addh_test` or AdaptiveQuadBench seed 2026.

### J1. The controller under test: canonical frozen V4

- **Definition:** `ours` (`harness._ours`, class `ArmDampEnv`) + `config.json` settings['ours'] (k_obs 2.8827, wn_gust 8.8835,
  gust_full 0.0324, arm zeta 0.8007) + `experiments.V4_PERT` + handling `prior03_w`. The `V4_PERT` part is:
  - wind-aware heading (tau 1 s, threshold 6 % of weight, 45 deg/s);
  - heading integral (t_i 0.5 s, |I| <= 0.5 rad s);
  - 0.40 g horizontal acceleration cap, only while carrying;
  - att_wn 8.8835 and cmd_tau 0;
  - position integral (k_i 4, |a_I| <= 0.30 g, e_max 0.5 m).
- **`prior03_w`:** a 0.3 kg prior from 5.0 to 5.6 s, then the joint-torque weighing at 10 Hz. The carrying wrist moves to +0.6 rad
  (a cosine move over 0.35 s from 5.6 s).
- **Arm damping:** zeta = **0.8007** on the shoulder, elbow and wrist. Option (a) of the draft; it is the runtime value in every V4
  flight. The arm-yaw servo keeps D = 0.15.
- **Code:** frozen at commit a5c377de71d827a7b529168e3c6be208de02d012. No V4 code change from any experimental branch is part of
  this test. That includes the gradual-recovery heading reference, the bounded arm profile and the AdaptiveQuadBench allocation fix.
- **Runtime manifest:** `Plots/benchmark/addendum_J_v4_manifest.json` (SHA-256
  b3b18fad30e97e09e28d764969399edccd6b934e2bc5b72f8d1140e8a89176cb). Every V4 job must contain its `canonical_pert` dict unchanged.
  The manifest was read under another interpreter. The configuration values do not depend on the interpreter.
- **Interpreter:** `C:\Users\Yami\.venvs\aerial-contact\Scripts\python.exe` (Python 3.14.6, MuJoCo 3.16.0, numpy 2.5.4,
  scipy 1.18.1). It reproduces stored development flights bit for bit (`Plots/benchmark/addendum_J_repro_aerial_contact.json`,
  SHA-256 6aad57dcbdee99c3b01ba6a657d1dbc6721c175c4a7fd0734c9b4f74d3c6fae8). Every test flight, of every controller, uses it.
  MuJoCo 3.3.5 changes about 10 of 120 outcomes.

### J2. Baselines

- **Controllers:** INDI, L1, Neural-Fly, PID + I, and NMPC + DOB in its **tracking setting** (`nmpc_track_setting.json`, chosen on
  its own tuning seeds). The paper setting of NMPC is reported only as historical.
- **Configuration (A), complete system:** the controller's own disturbance handling and its tuned conventional constant arm damping
  (INDI 0.5, L1 0.25, Neural-Fly 0.5, PID + I 0.25, NMPC as in the factorial).
- **Configuration (B), shared component:** the same, with inertia-scaled arm damping (zeta as in the draft's table).
- **Shared by every baseline in both A and B:**
  - the base mission features (wind-aware heading, heading integral, 0.25 g cap);
  - the same sensors and estimated state;
  - the full `prior03_w` rule (0.3 kg prior, then weighing, plus the 0.6 rad carrying wrist);
  - the same failure rule.
- **Not shared:** no learned mass estimate is given to any controller.

### J3. Scenarios and seeds

**Specialized transport core.** The reduced core recommended in the draft:

| Factor | Levels |
|---|---|
| Seeds | 1600-1619 |
| Paths | zigzag with its abrupt stop; zigzag with smooth braking |
| Parcel mass | 0.075, 0.175, 0.275, 0.375, 0.475 kg |
| Offsets | centred; 5 cm outward |
| Wind | gusts x2; 2 m/s crosswind + gusts |

- This gives 800 missions per configuration, for 11 configurations (V4, plus five baselines x (A, B)).

**Disturbance and sensor subsets (seeds 1600-1619).** For V4, L1 (A) and INDI (A):
- 0.10 N m persistent torque;
- 0.10 N m at 0.5-3 Hz;
- motor +-10 %;
- combined;
- noise x2;
- +20 ms latency.

NMPC is not flown in these subsets for compute reasons. That is a stated limitation.

**AdaptiveQuadBench seed 2026, as registered in Addendum H.**
- All 21 cells x 100 trials, plus the disturbance tolerance and delay margin.
- The nine controllers: geo, geo-a, l1geo, indi-a, xadap, mpc, l1mpc, ours V1, ours V4.
- "ours V4" is the **original port** (`aqb_ours.py` at the frozen commit). The yaw-last allocation port is not flown, and no observer
  entry is added.
- On development seed 7 the allocation fix left the score unchanged (0.1294 vs 0.1293). It is reported as a known port-fidelity
  limitation.

**Mass estimation, final split (seeds 4000-4009).**
- As in the draft: the residual ridge, trained pooled over the four priors, against the physics estimate under the same training.
- Horizons 50 and 100 ms.

### J4. Metrics

- **Primary metric:** as in the draft, `score.delivered` with the 1 m rule and the 0.5 g / 50 ms payload-acceleration threshold.
  The threshold stands in for retention; the simulator has no grasp contact model.
- **Secondary metrics:** as in the draft.
- **Tracking RMSE:** reported over all completed missions, and also with failed missions included. Selection bias is stated.

### J5. Hypotheses and statistics

| | Hypothesis | Test |
|---|---|---|
| HJ1 (primary) | V4 delivers more than NMPC tracking (A) on the core | Exact one-sided McNemar, and the seed-cluster bootstrap 95 % CI of the delivery difference. A meaningful win needs a lower bound > 0 **and** a point difference >= 5 percentage points. |
| HJ1b | V4 delivers more than NMPC tracking (B) on the core | As HJ1. Holm over HJ1 and HJ1b. |
| HJ1c (secondary) | V4 delivers more than each other baseline (A) | One-sided McNemar, Holm over four |
| HJ3 | For each baseline, B vs A: does our damping help other controllers? | Two-sided McNemar, Holm over five |
| HJ4 | Residual ridge MAE < physics MAE at 50 and 100 ms | Paired seed-cluster bootstrap, Holm over two |
| Reported only | AdaptiveQuadBench mean rank, median RMSE per cell, trials beyond 1 m and 5 m; the disturbance and sensor subsets; results per parcel mass | none |

- **Why NMPC tracking is the comparator.** It is fixed now, before any test flight, and does not depend on test results. The matched
  development comparisons with canonical V4 and the shared `prior03_w` (`experimental/v4-medium-envelope`, 0.2-0.4 kg) found it the
  strongest competitor in both A and B.
- **Superiority claims:** superiority over NMPC tracking is claimed only where HJ1 or HJ1b holds. Superiority over any other baseline
  is claimed only where HJ1c holds.
- **No universal or top-two claim.** Development puts V4 6th of 9 on AdaptiveQuadBench, and this addendum makes no top-two claim
  there.
- **HJ2 of the draft:** the Addendum I damping factorial is **not** part of this addendum. If it is registered separately, it is a
  component-level (`V4_PERT`) study.

### J6. Relation to the medium-payload validation (Addendum K, to be registered separately)

- **Purpose of K:** the primary research question is now medium-payload (0.2-0.4 kg) transport in strong gusts. That claim will be
  tested in a separate Addendum K, on seeds 24000-24019, which are distinct from every seed above.
- **What K may include:** if a development-validated V4 modification passes its committed protocol, K may also test that V4
  revision against frozen V4.
- **Leakage safeguard:** Addendum J's test flights are **not launched until Addendum K is registered**. This keeps J's fresh results
  at 0.175 / 0.275 / 0.375 kg from influencing K's envelope, its controller configuration or its criteria.
- **Use of J's results:** they are never used to tune or select anything.

### J7. Execution

- **Approval:** the test is launched only on the user's explicit approval, and after J6's condition is met.
- **Compute:** balanced profile and shared CPU budget. Every flight is saved, and re-flights must be bit-identical.
- **Estimated cost:** about 8,800 core flights (NMPC about 1,600 flights, about 6.7 h on 14 slots), 3,600 subset flights, about
  1.5 h for AdaptiveQuadBench and about 1.2 h for the mass split.
- **Limitations:** as in section 8 of the draft. In addition, the development seeds were reused across many selections, and the
  medium-payload range was selected post hoc (it is tested in K, not here).

## Addendum K (Nov 30 2026, 09:24 EST, registered before any flight on seeds 24000-24799): fresh-seed confirmation of frozen V4 and of V4-G for 0.2-0.4 kg transport in strong gusts

**Registration record.**
- **Registered text:** `Plots/envelope/addendum_K_final.md`, revision R2, at commit 1a5a41e (SHA-256 of its LF content
  4a904e39c0e0ed7545f641d400473a0a8ba5c8bbadf89b29838a24f5c35d107d). It is reproduced in full below; only the heading levels are lowered
  by one.
- **Approval:** the user approved the decisions it records on Nov 30.
- **Frozen artefacts:**

  | Artefact | SHA-256 |
  |---|---|
  | Core job list (14,120 jobs) | 13f8694fb9eb417d37df395825b823ea671e942b50f1053854589766df601708 |
  | K9 V4-G job list (1,600 jobs), registered separately from the core | e652f00c6c8a4983acdafb80903d13bc47ccbbaa70036f7394b57e87c4d842cd |
  | Canonical V4 manifest | b3b18fad30e97e09e28d764969399edccd6b934e2bc5b72f8d1140e8a89176cb |
  | V4-G manifest | ed16b6697f74845ddf2b50ac774440e9db84983b3e9f40ee29e0a0719ef7d7d1 |
  | Tuned settings | 9518502da6830ac96b82f3b4d7fba42d4745e26b70f370d671f36c9c63a80071 (LF) / 8720b75e... (canonical JSON) |

- **Frozen code:** runner `addk_run.py` and analysis `addk_analysis.py` at commit 1a5a41e.
- **Verification:** `Plots/benchmark/final_preregistration_verification.md`; all checks passed.
- **Flights so far:** no K seed has been flown. The only flights since the user's approval are the four approved K9 sanity flights and
  the two J-A1 I7 logging re-flies. All six are on development seeds and all were bit-identical.


**Status.** This is the final protocol text, revision R2 of Nov 30 2026. It is registered by appending it to `Code/paper/PREREGISTRATION.md`
with a timestamp, before any K flight. No seed in 24000-24799 has been flown (section K2).

**Approved by the user on Nov 30:**
- the reserved range 24000-24799, with one independent wind realisation per matched mission;
- the 14,120-flight core and the 240-mission disturbance subset;
- treating the two paths of a seed as one statistical cluster;
- the 5 pp non-inferiority margins, with their engineering justification documented (K6 C3);
- the 1,600 V4-G flights (K9), with a job-list hash kept separate from the core hash;
- separate claim families for the canonical comparisons and the heading candidate;
- the two development sanity flights, which have passed (K9.2);
- reporting the development shared-component claim as "not established on development data".

**What R2 changes relative to R1** (`52af71d`; made before any K result, at the user's request):
- **Inference:** every primary decision is cluster-aware (K5, K6). The ordinary exact McNemar test is supplementary.
- **Power:** recomputed for the final claim rules (K7).
- **Envelope (D):** an estimation objective, not a pass/fail claim.
- **V4-G:** compared directly with the competitors (K9, families F3 / F4), with a regression report and a recommendation rule (K9.5).
- **Unchanged:** missions, seeds, configurations, the job lists and their hashes.

**Supersedes:** `addendum_K_draft.md` and revision R1 (both kept in git history).
- **Files:** written on `experimental/v4-medium-envelope`.
  - The design check is `addendum_K_design_check.md` (script `Code/paper/addk_design.py`).
  - The power analysis is `addendum_K_power.md` (script `Code/paper/addk_power.py`).
  - The frozen runner is `Code/paper/addk_run.py`, and the analysis is `Code/paper/addk_analysis.py` (K10).
  - None of these has flown a K seed.

### K0. Disclosure (development results, cluster-corrected)

**Post-hoc choice of range.** The application, 0.20-0.40 kg parcels in gusts of horizontal RMS 2.1-4.1 m/s (x1.5-x3), was chosen
*after* development results were seen. It is where development showed an advantage.
- V4 is 6th of 9 on AdaptiveQuadBench.
- V4 showed no advantage in calm air or at x1.
- It tied at 0.2 kg in several comparisons.
- The development seeds (330-354 and earlier) were reused across many selections, so development effects are expected to be
  optimistic.

**Development values.** From the specialised benchmark: seeds 350-354, 200 matched missions per configuration, flight-seed cluster
bootstrap 95 % CIs; commits 715d0ca and 787b555.

| Comparison | V4 - competitor, delivered | Status |
|---|---|---|
| Complete system: V4 142 vs L1 (tuned) 118 | **+12.0 pp [+2.5, +22.4]** | holds on development data |
| Shared component: V4 142 vs NMPC + DOB (tuned) + `prior03_w` 128 | **+7.0 pp [-5.3, +19.3]** | **not robust, not established on development data** |

- **About the shared-component row:** its nominal exact McNemar result, one-sided p 0.035 (Holm 0.035), treats the 200 missions as
  independent. They formed 30 wind-sharing clusters. So the nominal result is not robust and does not establish superiority.
- **Tracking RMSE on jointly completed missions:** V4 14-16 cm vs 21-30 cm for the tuned competitors. The paired difference is
  5-15 cm in V4's favour, and every CI excludes 0. V4's own median over all its completed missions is 16.2 cm.
- **Unfavourable development results, which stay in the record:**
  - V4 tied tuned NMPC at x2.5 (30 vs 29 of 50), the competitors' tuning level;
  - V4 tied L1 (tuned) + `prior03_w` at x3 (19 vs 20 of 50);
  - ties at 0.20-0.25 kg;
  - the 0.1 / 0.5 kg results, AdaptiveQuadBench, and the full original payload-range benchmark (Addendum J).
- **Clustering correction (Nov 30).** Before this date the development bootstraps clustered on the full mission key. They were
  regenerated on flight-seed clusters. Counts, McNemar results and conclusions are unchanged.

**Relation to Addendum J.** Addendum J is registered on `paper-validation` at 75d167f and covers seeds 1600-1639, AdaptiveQuadBench
2026 and grasp 4000-4009. K is separate from it:
- K shares no seed, mission, hypothesis or multiplicity family with J.
- J's test flights are launched only after K is registered (J6).
- J's results are never used to tune, select or change anything in K.
- The two are reported separately, and their results are never pooled.

### K1. Controller under test: canonical frozen V4 (identical to Addendum J, J1)

- **Definition:** `ours` (`harness._ours`, `ArmDampEnv`) + `config.json` settings['ours'] (k_obs 2.8827, wn_gust 8.8835, gust_full
  0.0324, arm zeta 0.8007) + `experiments.V4_PERT` + handling `prior03_w`.
- **The `V4_PERT` part:**
  - wind-aware heading;
  - heading integral 0.5;
  - 0.40 g carrying cap;
  - att_wn 8.8835 and cmd_tau 0;
  - position integral k_i 4.
- **`prior03_w`:** a 0.3 kg prior, then the 10 Hz weighing, plus the 0.6 rad carrying wrist.
- **Code:** frozen at a5c377de71d827a7b529168e3c6be208de02d012.
- **Manifest:** `Plots/benchmark/addendum_J_v4_manifest.json` (SHA-256 b3b18fad30e97e09e28d764969399edccd6b934e2bc5b72f8d1140e8a89176cb
  of the committed file content with LF line endings, i.e. the git blob as `git show` prints it).
  The development copy parses to identical JSON.
- **Checked:** every V4 job passes `envelope_dev.canonical_ok` (design check, section 2), and every V4 result file is checked again
  at scoring.
- **Excluded:** no experimental V4 change is part of K's hypotheses (A-D). V4-G (K9) is tested in its own families and never replaces
  canonical V4.

### K2. Matched missions, independence and seeds

**Matched mission.** One seed flown on one path; it is the **analysis unit**. Within a matched mission every configuration flies
identical:
- path and mission requirements;
- parcel mass and offset;
- disturbances;
- gust level and wind realisation;
- robot realisation (masses, motor constants, sensor biases);
- sensor-noise stream and initial state.

Only the controller's parameters and mission layer differ. The design check verifies this for all 14,120 jobs.

**Seed assignment (design K-B).** Seed = 24000 + 40 x cell + replicate. The cell is (gust level, mass), in level-major order over
x1.5, x2, x2.5, x3 and 0.20, 0.25, 0.30, 0.35, 0.40 kg; the replicate runs 0-39. Each seed is flown on line and zigzag.
- So each of the 800 seeds belongs to exactly one cell: no wind realisation is shared across gust levels or masses within the primary
  set.

**Random streams.** Design check sections 3-4. Every stream is seeded from the flight seed F = 10000 x seed + 500 + 10 x path index +
load-key index, plus a fixed offset:

| Stream | Seed |
|---|---|
| robot and wind | F |
| sensors | F + 1 |
| bench calibration | F + 3 |
| second calibration arm motion | F + 10 |
| offset angle | F + 555 |
| torque disturbance | F + 777 |
| motor errors | F + 991 |

Two further RNG calls do not act on the flight:
- **raw seed:** a random arm motion, replaced by the deterministic reach posture before take-off, which was checked;
- **constant 0:** the velocity-noise stream, inactive at noise level 0, which was checked.

An instrumented construction of sampled missions in all 11 configurations recorded exactly these seeds, identical across
configurations.

**Independence result.**
- Missions of different seeds share no stream.
- **One residual link:** within each seed, the line mission's second calibration arm motion (F_line + 10) uses the same stream as the
  zigzag mission's robot-and-wind stream (F_zigzag = F_line + 10). The two uses draw for different purposes, so the dependence is
  expected to be negligible. It cannot be removed without editing a core file.
- **Therefore the two paths of a seed form one bootstrap cluster:** 800 clusters of 2 matched missions in the primary set. No other
  clustering remains.

**Final reserved range.** K, including K9, uses exactly seeds 24000-24799.
- An earlier K draft planned secondary sets on 24800-25019. The final design reuses primary seeds instead, so 24800-25019 are not used.
- Addendum J's seed check now uses this exact set, and also confirms no overlap with the old superset
  (`final_preregistration_verification.md`, section 5).
- Every random stream of a K flight is seeded inside [10000 x seed, 10000 x (seed + 1)), so no stream is shared with any other
  experiment's seeds.

**No overlap with any other seed.** Seeds 24000-24799 overlap none of the following:
- Addendum J 1600-1639;
- AdaptiveQuadBench 2026;
- 23000-23029, 1300-1319 and 1400-1439;
- grasp 4000-4009;
- the planned heading-replication seeds 360-399 and 1100-1119;
- any seed flown so far. Every flight-file name under `Capstone_local_files/paper` was scanned, including all development seeds.

The secondary sets reuse primary seeds by design (K4). This links each secondary mission to one primary mission, never two missions
within one set.

**Job list.** It is frozen: 14,120 jobs, SHA-256 of the sorted job list
`13f8694fb9eb417d37df395825b823ea671e942b50f1053854589766df601708` (`addk_design.py`). K is executed with exactly this list.

The K9 (V4-G) set has its own job list and hash, kept out of the core hash: 1600 jobs, SHA-256
`e652f00c6c8a4983acdafb80903d13bc47ccbbaa70036f7394b57e87c4d842cd`.

**Hash definition.** Each job is encoded as JSON (sorted keys, Python's default separators): output folder, method, path, load key,
seed, gust level, controller parameters, perturbation and tag. The encodings are sorted and joined with "\n", and the SHA-256 is taken
over the UTF-8 bytes. This is independent of line endings and of the platform.

### K3. Configurations: frozen now from the specialised benchmark

**Settings.** `Plots/envelope/specialised_tuning.json`. Two line-ending-independent hashes are recorded:
- SHA-256 of the file content with LF line endings: `9518502da6830ac96b82f3b4d7fba42d4745e26b70f370d671f36c9c63a80071`. This equals
  the committed git blob.
- SHA-256 of the canonical JSON (`json.dumps(obj, sort_keys=True, separators=(",", ":"))`):
  `8720b75ed7950bee939d1e7eb61c19f333bc6b77d77d88e5f2513271d998b431`.
- The value 5da6e34... given in earlier text was the Windows CRLF working-tree copy, the same content. It is superseded.
- They come from equal-budget tuning (40 candidates x 60 missions, seeds 340-349, x2.5; protocol 9bd6d5d, written before any tuning
  flight).
- They are used exactly as listed, with no further tuning:

| Competitor | Setting (complete system) |
|---|---|
| NMPC + DOB | w_pos 12.6187, w_acc 0.5993, k_dob 5.2537, arm zeta 1.2118 |
| INDI | fc 5.5965 Hz, arm zeta 0.9927, carrying cap 0.3002 g |
| L1 | a 3.2382, w_c 38.4831, arm zeta 0.7576, carrying cap 0.4148 g |
| Neural-Fly (trained model unchanged) | q 2.1932, k_s 0.3322, r 0.941, lambda 0.0088, arm zeta 1.016, carrying cap 0.3656 g |
| PID + I | k_i 0.2209, a_max 3.273, arm zeta 1.2054, carrying cap 0.5834 g |

Full-precision values are in the JSON.

**Complete system (A).** The setting plus `BASE_PERT` (wind-aware heading, heading integral 0.5), with the tuned cap where the cap
acts.

**Shared component (B).** The same plus V4's full `prior03_w` handling, not separately tuned.

**All configurations.** Same hardware model, sensors, estimated state (no privileged truth), simulator, interpreter and failure rule.
Geometric control has no transport implementation and is not included.

**Primary comparators.** Fixed now, before any fresh seed. They are never replaced by another competitor after results are seen.
- **(A) L1 (tuned):** the strongest deployed competitor on development.
- **(B) NMPC + DOB (tuned) + `prior03_w`:** the strongest shared-component competitor on development.

### K4. Missions

**Primary set** (all four claims):
- 20 cells (gust levels x1.5, x2, x2.5, x3 x masses 0.20, 0.25, 0.30, 0.35, 0.40 kg, centred parcel) x 40 seeds x 2 paths = **1600
  matched missions**.
- V4 and the two primary comparators fly all 1600.
- The other eight configurations fly replicates 0-19 of every cell: 800 matched missions, a balanced half of the grid, paired with
  V4.

**Gust model and physical units.** OU wind, tau 1.5 s, per-axis SD k(1, 1, 0.3) m/s, measured horizontal RMS 1.38 m/s per level unit:

| Gust level | Horizontal RMS | Drag (% of weight, 0.3 kg system) |
|---|---|---|
| x1.5 | 2.1 m/s | 7 % |
| x2 | 2.8 m/s | 9 % |
| x2.5 | 3.4 m/s | 12 % |
| x3 | 4.1 m/s | 14 % |

**S-x1 (lower end of the envelope; all 11 configurations).**
- Gust level x1 (1.4 m/s, 4 %), all five masses, both paths.
- The seeds are those of the x1.5 cell's replicates 0-19: each S-x1 mission is the matching x1.5 primary mission flown at x1.
- 200 missions per configuration.
- No advantage is expected at x1, and none is claimed.

**S-dist (disturbances, as development Stage M2; V4 and the two primary comparators).**
- Gust level x2, 0.2 / 0.3 / 0.4 kg, both paths, under four conditions:
  - payload 4 cm off-centre;
  - steady 3 m/s headwind;
  - persistent 0.10 N m torque;
  - combined.
- Each condition uses its own 10 seeds of that mass's x2 cell (10 x condition index + replicate). So each S-dist mission is the
  matching x2 primary mission with the disturbance added.
- 240 missions per configuration.

**Budget.**

| Set | Flights |
|---|---|
| Primary: 3 x 1600 + 8 x 800 | 11200 |
| S-x1: 11 x 200 | 2200 |
| S-dist: 3 x 240 | 720 |
| **Total** | **14120** |

- It is within the approved budget of about 14,800.
- The time is about 5-7 h on 12 workers, extrapolated from the development benchmark's speed.

### K5. Metrics and analysis unit

**Analysis unit.** The matched mission (seed x path).
- **Cluster:** the seed, i.e. its two paths. The primary set has 800 clusters of 2 matched missions. S-x1 and S-dist missions join the
  cluster of the primary seed they reuse.

**Cluster-aware inference (R2).** Every primary decision respects the clusters:
- **Paired binary outcomes** (delivery; C2's better / worse): the clustered McNemar test of Durkalski, Palesch, Lipsitz & Rust (2003,
  *Stat Med* 22:2417).
  - d_k = (first-only - second-only) count in cluster k;
  - Z = sum_k d_k / sqrt(sum_k d_k^2);
  - one-sided normal p. With 800 clusters the normal approximation is accurate.
- **Every CI:** a percentile bootstrap that resamples whole seed clusters, 2000 resamples.
- **Tracking (C1):** a Wilcoxon signed-rank test on the per-cluster mean paired RMSE differences. Clusters are independent, so this
  test is valid.
- **Supplementary only:** the ordinary exact McNemar p, the mission-level Wilcoxon and sign tests, and the mission-level bootstrap CI.
  They are never the primary evidence.
- **Scope of HK-A, HK-B, S1, C and the K9 families:** the **primary set only**. S-x1 and S-dist are reported separately.

**Frozen code.** `addk_analysis.py` implements these rules, and its development dry run reproduces the committed counts (K10).

**Delivered.** `score.delivered(L, floor_t, blew_up, dist=1.0)`. A mission is delivered when it:
- completes;
- never goes more than 1 m from the path;
- never has payload acceleration above 0.5 g for 50 ms.

This is a surrogate for retention, because there is no grasp contact model.

**Other definitions:**
- **Completed:** no failure under `score.fail_time` (dist 1 m).
- **Threshold exceeded:** completed but not delivered.
- **Tracking RMSE:** position error for t >= 2 s, in cm.

**Validity gates before any result is read.** If any gate fails, the analysis stops until a timestamped amendment explains it. The
gates:
- every job file exists;
- every V4 file passes the manifest;
- paired true-wind logs are identical within every matched mission;
- two randomly chosen flights re-fly bit-identically.

### K6. Claims: four separate hypotheses, never combined into one superiority claim

#### (A) Complete system and (B) shared component (primary family)

- **HK-A:** over the 1600 primary missions, V4 delivers more than L1 (tuned).
- **HK-B:** over the same missions, V4 delivers more than NMPC + DOB (tuned) + `prior03_w`.

**Test (family F1).** One-sided clustered McNemar (K5), with Holm over HK-A and HK-B at family-wise alpha 0.05.

**Claim rule.** A claim is made only if **both** hold:
- the Holm-adjusted clustered p < 0.05;
- the seed-cluster bootstrap 95 % CI of V4 - competitor has a lower bound > 0. Because of this requirement, each claim is in effect
  made at one-sided level 0.025 or below.

**Supplementary:** the exact McNemar p and the mission-level CI are reported next to each result.

**Wording:**
- **Meaningful:** a supported claim whose point difference is also >= 5 pp.
- **Reverse:** if a CI upper bound is < 0, the result is reported as the competitor outperforming V4.
- **HK-A without HK-B:** reported as "V4 beats deployed L1, but its advantage over NMPC is not shown once NMPC has V4's mass
  handling". That would attribute the advantage to the mission layer.

**Secondary family S1.** V4 vs each of the other eight configurations, on the 800 matched missions they fly (400 clusters).
One-sided clustered McNemar plus the cluster CI, under the same claim rule, with Holm over the eight. The eight are:
- complete system: NMPC + DOB, INDI, Neural-Fly, PID + I;
- shared component: INDI, L1, Neural-Fly, PID + I.

**Reported without a family-wise claim:**
- V4 vs the two primary comparators per gust level and per mass;
- S-x1;
- S-dist (per condition and pooled);
- path end, rotor saturation, energy and duration.

#### (C) Tracking: lower error without losing completion or payload protection

Compared against each primary comparator, on the 1600 primary missions. Holm over the two comparators within each test.

- **C1 (primary for C):** RMSE on jointly completed missions, paired.
  - Test: one-sided Wilcoxon signed-rank on the per-cluster mean paired differences (competitor - V4), for V4 lower.
  - Estimate: the median paired difference over missions, with a seed-cluster bootstrap 95 % CI.
  - The mission-level Wilcoxon is supplementary.
- **C2 (accounts for unsuccessful missions and selection bias):** a rank-based paired comparison over all missions.
  - A mission that does not complete gets RMSE = +inf, i.e. it is ranked worst. If both fail, the pair is a tie (0).
  - Test: one-sided clustered sign test (the K5 statistic on the better / worse indicators): does V4 have the lower RMSE in more
    matched missions? The exact sign test is supplementary.
  - Also reported (descriptive): RMSE up to the failure time over all missions, and failure-inclusive medians. These use the methods
    of `specialised_rmse.md`.
  - **Why C2 is needed:** C1 alone conditions on joint completion. It can be biased by which missions each controller completes, and
    V4 completes more.
- **C3 (non-inferiority, margin 5 pp):**
  - completion: the lower 95 % bound of V4 - competitor completion rate is > -5 pp;
  - payload protection: the upper 95 % bound of V4 - competitor threshold-exceedance rate (over all missions) is < +5 pp.
  - Both use seed-cluster bootstrap CIs.
  - **Engineering justification of the 5 pp margin:**
    1. It equals K's own threshold for a *meaningful* delivery difference. A completion or exceedance loss smaller than the smallest
       difference we would call meaningful is, by the protocol's own standard, not a practical sacrifice.
    2. It is less than half of V4's development advantage over the complete-system comparator (+12 pp). A loss within the margin
       could therefore not erase the transport advantage that C is meant to accompany.
    3. It is one extra non-completed or threshold-exceeding mission in 20. That is small next to the observed spread between tuned
       controllers on development (completion 154-178 of 200, exceedances 36-38).
    4. It is testable: at 800 clusters the standard error of a completion or exceedance difference is about 1-2 pp (K7), so a true
       difference of 0 passes the gate with high probability. A smaller margin would make C3 a coin toss at zero difference.
  - The margin was fixed before any K flight, and it does not change.
- **Claim (C) per comparator:** "V4 achieves lower tracking error without losing completion or payload protection" holds only if C1
  is supported (Holm-adjusted cluster Wilcoxon p < 0.05 and CI lower bound > 0), C2's Holm-adjusted clustered sign p < 0.05, and both
  C3 checks pass.
- **Development reference.**

  | Comparator | Completion, V4 vs competitor (of 200) | Exceedances, V4 vs competitor |
  |---|---|---|
  | L1 (tuned) | 178 vs 154 | 36 vs 36 |
  | NMPC + DOB (tuned) + `prior03_w` | 178 vs 166 | 36 vs 38 |

#### (D) Operating envelope

**Data.** For each configuration: the primary set plus S-x1. The tested range is therefore x1 to x3, i.e. 1.38-4.14 m/s horizontal
RMS. For the eight secondary configurations it is their 800 missions plus S-x1.

**Model.** The `envelope_final.py` rule:
- a logistic regression of delivered (0/1) on horizontal RMS wind speed (m/s), fitted per configuration pooled over 0.20-0.40 kg, and
  per mass;
- thresholds w_p = (logit(p) - b0) / b1 for p = 0.90 and 0.95;
- 95 % CIs from a seed-cluster bootstrap with 2000 resamples. Clustering on the seed also covers S-x1's link to the x1.5 missions.

**No extrapolation.** An estimate outside 1.38-4.14 m/s is reported only as "below the tested range" or "above the tested range". A
CI bound beyond the range is reported as that range limit and flagged.

**Per-mass uncertainty.** Thresholds and CIs are reported per mass (320 primary + 40 S-x1 missions per mass for V4).

**Estimation objective (R2), not a pass/fail claim.**
- **Why:** the user asked that the development threshold falling inside K's CI not count as proof of replication. No practically
  justified agreement margin was defined, so D is characterised, not tested.
- **K's own estimates:** w90 and w95, pooled and per mass, each with a seed-cluster 95 % CI.
- **Development values** (V4 pooled 0.20-0.40 kg, `envelope_final.assemble`): w90 = 2.61 m/s [2.29, 2.96], w95 = 2.16 m/s [1.76, 2.57].
  The analysis recomputes them (dry run: identical).
- **The difference K - development**, with a 95 % CI from independent bootstraps of the two data sets.
  - It is stated that the two fits use different wind supports: development covers calm to x3, K covers x1 to x3.
  - It is not computed where either estimate lies outside its tested range.
- **Observed delivery rates** per (gust level x mass) cell, with Wilson 95 % CIs, for V4, V4-G and the two primary comparators. They are
  labelled as direct observations, distinct from the fitted thresholds.
- **No word "replicated"** is used for D. The report states the estimates and their difference.

**No trend claim.** No claim is made that V4's advantage grows with wind. Development had ties at x2.5 (NMPC) and x3 (L1 +
`prior03_w`). V4 - competitor is reported per gust level with its CI, and nothing more.

### K7. Power and sample size, revision R2: the final cluster-aware claim rules (`addendum_K_power.md`, `Code/paper/addk_power.py`)

**Inputs:**
- the paired development outcomes of the specialised benchmark (seeds 350-354; 200 matched missions per configuration, the K grid);
- the heading-replication counts, for K9.

**Simulation (every rule exactly as registered):**
- each simulated K seed cluster (line + zigzag) is one development seed cluster, drawn with replacement **jointly for all
  configurations**. This keeps the within-seed dependence, the paired discordance of each comparison, and the correlation between
  comparisons that share V4;
- test: clustered McNemar; Holm over the family; claim also requires the seed-cluster bootstrap 95 % lower bound > 0;
- 2000 simulated studies x 1000 bootstrap resamples (S1: 1000 x 1000; C: 400 x 400);
- **half effect:** each V4-only win becomes a tie with probability (p10 - p01) / (2 p10), separately per comparison.

**Assumed paired discordance (development):**

| Comparison | p10 | p01 | Effect | Half effect |
|---|---|---|---|---|
| HK-A: V4 vs L1 (tuned) | 17.5 % | 5.5 % | +12.0 pp | +6.0 pp |
| HK-B: V4 vs NMPC + DOB (tuned) + `prior03_w` | 16.5 % | 9.5 % | +7.0 pp | +3.5 pp |

**Power of the complete claim rules:**

| Family / claim | Clusters | Development effect | Half the development effect |
|---|---|---|---|
| F1: HK-A claimed (Holm over 2, CI rule) | 800 | 1.00 | 1.00 |
| F1: HK-B claimed | 800 | 1.00 | **0.87** |
| F1: both claimed | 800 | 1.00 | 0.87 |
| S1: all eight claimed (Holm over 8) | 400 each | 1.00 | 0.80 (weakest: L1 + `prior03_w`, 0.80) |
| Claim C vs L1 / vs NMPC + `prior03_w` (C1 + C2 + both C3 gates) | 800 | 0.99 / 1.00 | not defined for RMSE |
| C3 gates if the true difference is exactly 0 (completion / exceedance; SE about 1.0-1.2 pp) | 800 | vs L1 1.00 / 0.99; vs NMPC 1.00 / 0.98 | - |
| F2: HK-G0 (V4-G vs V4), replication effect +6.0 pp | 800 | 1.00 (paths independent) / 1.00 (fully dependent) | 1.00 / 0.99 |
| F2: HK-G0 at the much weaker first-test effect (+3.3 pp) | 800 | 0.97 / 0.79 | 0.56 / 0.28 |
| K9.5 gates vs V4 at a true difference of 0 (completion / exceedance) | 800 | 1.00 / 0.98 (independent); 0.96 / 0.83 (fully dependent) | - |
| F3: V4-G vs L1 / vs NMPC, under no added benefit (= F1) | 800 | 1.00 / 1.00 | 1.00 / 0.87 |

**Required vs chosen sample size:**
- HK-B drives it. The cluster-aware rule keeps 80 % power at half the development effect (0.87).
- **90 % power at half the HK-B effect is not reached** within the approved budget. This is stated, not compensated.
- **Meaningful (>= 5 pp)** cannot be reached for HK-B if its true effect is only half (3.5 pp).
- For F3, power under *no added benefit* is the conservative reference. No additive gain from heading recovery is assumed.
- HK-G0 is not powered if the true effect is as weak as half the first test's.

**Supplementary:** the ordinary exact-McNemar power (R1 values, independent missions) is listed in `addendum_K_power.md`. It agrees
with the cluster-aware values at the development effect (1.00) and is 0.83 at half for HK-B.

**Remaining clustering:** only the 2-path seed cluster (K2). It is modelled in every simulation above.

**Fixed now:**
- The sample size is never increased, and no seed is added.
- No hypothesis, comparator, margin or criterion is changed after any evaluation result is seen.
- There is no early stopping.

### K8. Failure criteria and reporting

**Not supported or contradicted:**
- HK-A or HK-B is **not supported** if its Holm-adjusted p >= 0.05 or its CI lower bound is <= 0.
- It is **contradicted** if the CI upper bound is < 0.

**Claim C** fails if any of its conditions fails. The failing condition is named.

**D** is an estimation objective (K6 D). It has no pass / fail verdict; the estimates, their CIs and the K - development difference
are reported.

**Reporting.**
- Every flight is reported.
- A harness exception (not a failed mission) is re-run once, bit-identically. If it fails again, it is archived and counted as not
  delivered.
- Nothing is deleted.
- **Always kept in the K report:**
  - the unfavourable conditions (S-x1, ties per level or mass, the development ties at x2.5 and x3, 0.20-0.25 kg);
  - AdaptiveQuadBench (6th of 9);
  - the full original payload-range benchmark, Addendum J, reported separately.

**What K cannot claim:**
- anything outside 0.20-0.40 kg or outside x1-x3 gusts;
- superiority in calm air or at x1;
- a growing advantage with wind;
- retention under real grasp contact;
- anything about hardware.

### K9. V4-G: canonical V4 with gradual heading recovery (implementation wh_gov, 60 deg), the one approved candidate

**Name.** In reports this configuration is called **V4-G**, meaning V4 with gradual heading recovery.
- The implementation keeps its name, `wh_gov`, and its code is unchanged.
- It is a separate, independently reproducible configuration and is **never merged into canonical V4**.
- HK-A, HK-B, C, D and S1 always use canonical frozen V4 (K1), whatever K9 shows.

**Eligibility.** The independent development replication passed every pre-registered criterion
(`Plots/medium_payload/heading_replication_results.md`; protocol b6a448a; seeds 360-399 + 1100-1119; scored Nov 30):
- primary (0.2-0.4 kg, gusts x2): +6.04 pp, one-sided 95 % bound +4.44 pp;
- G1 (heavy parcels): +6.25 pp [+3.45, +9.26];
- G2 (overall): +6.02 pp;
- G3 (no harm) and G4 (mechanism) held.

**The first heading-recovery test stays recorded as failing:** 271 vs 259, bootstrap lower bound -0.9 pp, criterion A1 not met. Its
verdict is not changed retrospectively.

**Never tested in development:** x1.5 and x2.5 gusts, and 0.25 / 0.35 kg parcels. K determines whether the benefit generalises.

#### K9.1 Frozen definition

V4-G is canonical V4 with one change, to the wind-aware heading reference (`harness._wind_heading`).

**Unchanged from V4:**
- the 1 s low-pass of the observer's horizontal force;
- the 6 %-of-weight threshold;
- the CoM-offset correction;
- the 45 deg/s rate limit;
- the return to heading 0 below the threshold.

**One addition.** After the wind-aware target is computed, it is clipped to within ±60 deg of the current estimated heading:
`target = wrap(psi + clip(wrap(target - psi), -60 deg, +60 deg))`. The rate limit then applies as before.
- **Inputs:** the controller's own estimated attitude and observer force only.
- **Code:** `v4i_hooks._attach_wind_heading(..., governor=radians(60))`, an exact replica of `harness._wind_heading` with the governor
  option. It is selected by the default-off pert key `v4i: {wind_heading_r: {governor_deg: 60.0}}`, which replaces `wind_heading`.
- **Frozen:** governor 60 deg, tau 1.0 s, threshold 0.06, rate 45 deg/s, hold off, hysteresis 1.0.
- **Not allowed:** tuning the limit, or adding any other heading mechanism.

#### K9.2 Manifest, exact difference and sanity check (passed)

**Manifests:**
- V4-G: `Plots/benchmark/V4G_manifest.json` (SHA-256, LF, recorded in `V4G_manifest_diff.md` and in
  `final_preregistration_verification.md`; written by `Code/paper/v4g_manifest.py`);
- canonical V4: `addendum_J_v4_manifest.json` (b3b18fad…).

**Difference of the runtime settings:**

```diff
-  "wind_heading": true
+  "v4i": {"wind_heading_r": {"governor_deg": 60.0}}
   every other setting, the commit (a5c377d), config.json settings['ours'] and the interpreter: unchanged
```

**Job checks:** every one of the 1600 K9 jobs passes `v4i_manifest.verify` (after the logging-only key `v4p_log` is set aside). Each
differs from its canonical-V4 core job **only** by these two lines.

**Sanity flights (approved and flown Nov 30, development seeds only; `Plots/envelope/addendum_K9_sanity.json`). All four are
bit-identical:**
1. Governor off vs the stored canonical-V4 flight, seed 350, line x2 0.3 kg: identical.
2. Governor off vs the stored canonical-V4 flight, seed 350, zigzag x3 0.4 kg: identical.
3. 60 deg governor vs the archived replication flight `ours_whgov_nominal_w2_line_0.3kg_seed360`: identical.
4. 60 deg governor vs the archived replication flight `ours_whgov_nominal_w2_zigzag_0.4kg_seed361`: identical.

Checks 3-4 confirm that the ported hook reproduces the candidate exactly as validated in development. The committed criterion was met,
so K9 is not withdrawn.

#### K9.3 Hypotheses and families (each family separate from F1, S1, C and D)

**Pairing.** Every V4-G job is the canonical-V4 primary job of the same matched mission with only the K9.2 difference. Runner gate G3
requires the logged wind to be identical. V4-G is compared with the competitors on **their existing K flights**, so no competitor
flight is added. The test, CI and claim rule are those of K5 and K6 (clustered McNemar, seed-cluster CI, CI lower bound > 0 required).

| Family | Hypotheses (V4-G minus comparator, delivery, primary set) | Matched missions | Correction | Claim |
|---|---|---|---|---|
| **F2** | **HK-G0:** V4-G delivers more than canonical V4 | 1600 (800 clusters) | own family, alpha 0.05 | p < 0.05 and CI lower > 0 |
| **F3** | **HK-G1:** V4-G > L1 (tuned) (complete system); **HK-G2:** V4-G > NMPC + DOB (tuned) + `prior03_w` (shared component) | 1600 each | Holm over 2, alpha 0.05 | Holm p < 0.05 and CI lower > 0 |
| **F4** | V4-G > each of the other eight configurations (as in S1) | 800 each (400 clusters) | Holm over 8, alpha 0.05 | Holm p < 0.05 and CI lower > 0 |

- **No additivity is assumed.** F3 and F4 measure V4-G's own paired advantage. Nothing infers it from "V4's advantage + the
  heading gain".
- **"Meaningful" (>= 5 pp):** reported, not required.
- **Reported descriptively:** V4-G vs canonical V4 per gust level and per mass, and V4-G's tracking against the two primary
  comparators.

**Wording:**
- HK-G0 supported: "V4-G improves canonical V4 on fresh seeds".
- HK-G0 not supported: "the development improvement was not confirmed".
- The development-vs-independent discrepancy is reported either way.

#### K9.4 Regression report (always reported in full, whatever HK-G0 shows)

V4-G minus canonical V4, on the 1600 primary missions, with seed-cluster 95 % CIs:

| Outcome | Flagged as a regression if |
|---|---|
| Completion (pp) | the CI upper bound is < 0 (significant loss), **or** the lower bound is <= -5 pp (non-inferiority not shown) |
| Threshold exceedances (pp, all missions) | the CI lower bound is > 0 (significant increase), **or** the upper bound is >= +5 pp (non-inferiority not shown) |
| Tracking RMSE, jointly completed (median paired, cm) | the CI lower bound is > 0 |
| Delivery per gust level and per mass | the CI upper bound is < 0 (descriptive, unadjusted) |

- Path end, energy and duration are reported too.
- Heading-loss episodes and time beyond 60 deg are **not** measurable in K: the frozen core logs do not carry the heading instrumentation.
  They remain development evidence (`heading_replication_results.md`) and are labelled so. They are not inferred.

#### K9.5 Recommendation rule (fixed now)

**V4-G passes independent validation** iff:
- HK-G0 is supported; **and**
- both non-inferiority gates against canonical V4 hold: completion lower bound > -5 pp, and exceedance upper bound < +5 pp.

**Then:** V4-G is recommended as the improved V4 configuration for medium-payload transport. Any flagged tracking or stratum regression
is reported next to the recommendation.

**Otherwise:** canonical V4 is retained, and the development-vs-independent discrepancy is reported.

**In both cases:** neither controller is modified in response to K results.

#### K9.6 Power (`addendum_K_power.md`, R2)

The power of F2 and F3 under the final claim rule is in K7.

#### K9.7 Extra flight cost (approved separately from the 14,120-flight core)

| Item | Flights |
|---|---|
| V4-G on the K-B primary set (job list SHA-256 `e652f00c...`, `addk_run.py --launch --whgov`) | **1600** |
| Replica sanity flights (development; done) | 4 (2 committed + 2 enabled-behaviour re-flies) |

- **Time:** about 40 min at 12 workers.
- **Not flown for V4-G:** S-x1, S-dist and the competitor sets, which are reused.
- **Scheduling:** after the core, through `run_jobs` under the balanced profile. Its gates (G1-G4) are checked separately.

### K10. Simulator, hardware and execution

**Simulator.** MuJoCo 3.16.0 under `C:\Users\Yami\.venvs\aerial-contact\Scripts\python.exe`, with Python 3.14.6, numpy 2.5.4,
scipy 1.18.1 and casadi 3.8.2.
- It reproduces stored development flights bit for bit.
- It is used for every K flight of every controller. MuJoCo 3.3.5 is not used.

**Vehicle.** Simulated only, no physical hardware. Every controller has the same aerial manipulator model, sensors, estimation delay,
500 Hz control and failure rule.

**Execution: frozen code** (committed before registration; executed at the registration commit).

**Runner: `Code/paper/addk_run.py`.** It flies nothing without `--launch`. Before any flight it aborts unless all of these hold:
- the interpreter is the aerial-contact venv with MuJoCo 3.16.0;
- the compute profile is `balanced`;
- the rebuilt job list hashes to the registered SHA-256 (core 13f8694f..., or K9 e652f00c...);
- every V4 job passes `canonical_ok`, and every K9 job passes `v4i_manifest.verify`.

Flights go only through `harness.run_jobs`, into `Capstone_local_files/paper/addk/`.

**Validity gates (K5).** After the run, the runner checks them and writes `Plots/envelope/addendum_K_gates.json`:
- **G1:** every file exists and is readable;
- **G2:** every V4 file is canonical, and every K9 file carries the frozen hook;
- **G3:** the logged true wind is identical across the configurations of every matched mission, and K9 vs canonical V4;
- **G4:** two flights, drawn with a fixed generator (seed 20261204), re-fly bit-identically into memory, without touching the archive.

A harness exception is re-run by calling the runner again: `run_jobs` flies only missing files.

**Analysis: `Code/paper/addk_analysis.py`.**
- It implements K5-K9 (R2): F1 (HK-A / HK-B) with the clustered test, Holm and the claim rule; S1; C1 / C2 / C3; D as estimation
  (thresholds, K - development difference, observed cell rates); per-level and per-mass tables; S-x1; S-dist; K9 families F2 / F3 /
  F4, the regression report and the K9.5 rule. Supplementary statistics (exact McNemar, mission-level CIs) are printed next to each
  result.
- It refuses to read K results unless every gate passed.
- **Development dry run:** `--dev-dry-run`, run on the specialised benchmark's development flights (seeds 350-354), output
  `Plots/envelope/addendum_K_analysis_DEV_DRYRUN.md`. It reproduces the committed development benchmark's counts and tests. It is
  labelled as not a K result.

**Compute.** Balanced profile, shared CPU budget, `run_jobs` only. J runs after K is registered, one after the other.

**Approval.** K is launched only on the user's explicit approval of the registered text.

## Addendum J amendment J-A1 (Nov 30 2026, 09:24 EST, registered before any flight on seeds 1600-1639, AdaptiveQuadBench 2026 or grasp 4000-4009)

**Registration record.**
- **Registered text:** `Plots/benchmark/addendum_J_amendment1.md` at commit 1a5a41e (SHA-256 of its LF content
  915ebf6513b6d07f31429deefd2acc69d9a68b47972ec5fcb5b565990d5f3cf0). It is reproduced in full below; only the heading levels are lowered
  by one.
- **Original Addendum J:** the registered text above (75d167f) is unchanged. This amendment governs where they differ.
- **Job list:** unchanged, 65a8047528ef08022af19a4a616912ed9796d6f4e1dd91502b511dd75665ab05.
- **Ordering:** registered after Addendum K, as J6 requires.


**Status and history.**
- **Original Addendum J:** registered at 75d167f (Nov 29 2026, 17:50 EST). Its text in `Code/paper/PREREGISTRATION.md` is **not edited**.
  This amendment is appended after it, with its own timestamp.
- **Draft:** `addendum_J_amendment1_DRAFT.md` (34ed5ac), kept for the record. This text supersedes it.
- **Approval:** the user approved items I1-I11 and J6 on Nov 30, subject to the checks recorded below, and asked for cluster-aware
  inference wherever missions are clustered. That request is item I12.
- **No J or K result informed it:** no J seed and no K seed has been flown (`final_preregistration_verification.md`, section 5).
- **Unchanged:** J's hypotheses, comparators, seeds, metrics and missions.
- **Job list unchanged:** 15,600 jobs, SHA-256 `65a8047528ef08022af19a4a616912ed9796d6f4e1dd91502b511dd75665ab05`. J-A1 changes only
  analysis rules and documentation, so no job definition changes.
- **K's results:** they never influence any J configuration, hypothesis or analysis rule.

### Items

**I1. NMPC (B) arm damping: zeta 0.8168** (`nmpc_track_setting.json`: w_pos 10.221, w_acc 0.8455, k_dob 4.5625, zeta 0.81685, inertia-scaled;
SHA-256 `f40800a2...`).
- **Check against development:** the B damping of INDI (0.8), L1 (0.25), Neural-Fly (0.5) and PID + I (0.5) is the damping
  factorial's choice. The factorial chose it on the same controller settings J uses for them.
- **NMPC differs:** the factorial's NMPC choice (0.5) was made on the frozen paper NMPC setting (w_pos 1.92, w_acc 0.89, k_dob 2.22).
  `damping_factorial_dev.md` records that this setting "loses track in most missions". J does not use it.
- **So 0.8168 is used:** it was tuned together with the tracking weights on NMPC's own tuning seeds. Using it leaves the competent
  tracking configuration unchanged.
- **Alternative not used:** substituting 0.5 would graft a value chosen for another setting. It would give job-list hash `e91fc169...`.
- **Affects:** HJ1b and HJ3 (NMPC).

**I2. NMPC (A) arm damping: conventional constant zeta 0.25** (`damping_conv` 0.25; factorial `nmpc_conv`), with the tracking setting's
w_pos, w_acc and k_dob.
- **Role:** NMPC (A) is HJ1's primary comparator, "NMPC as a complete system". It has conventional constant damping and none of V4's
  inertia-scaled damping.
- **Caveat (a stated limitation):**
  - 0.25 was selected in the factorial on the paper NMPC setting, and no conventional value was ever tuned with the tracking weights;
  - HJ1 may therefore understate a fully co-tuned NMPC;
  - HJ1b, which uses the co-tuned damping, is the comparison that does not have this caveat.

**I3. "2 m/s crosswind + gusts" = steady 2 m/s crosswind (0, 2, 0) m/s plus gusts x1** (`experiments.HANDLING_WINDS['cross']`, the
development convention).

**I4. Mass to load configuration.** Every parcel mass is flown with `parcel_mass` = that mass, on the nearest standard load key. This is
the grasp_ml convention, verified in development.
- The load key selects the flight seed's load index and the base payload model, and `parcel_mass` sets the true mass.
- One wind realisation per seed x path x load key.

| Parcel mass (kg) | Load key | Used in |
|---|---|---|
| 0.075 | 0.1 | core, subsets, mass split |
| 0.125 | 0.1 | mass split |
| 0.175 | 0.2 | core, subsets, mass split |
| 0.225 | 0.2 | mass split |
| 0.275 | 0.3 | core, subsets, mass split |
| 0.325 | 0.3 | mass split |
| 0.375 | 0.4 | core, subsets, mass split |
| 0.425 | 0.4 | mass split |
| 0.475 | 0.5 | core, subsets, mass split |
| 0.525 | 0.5 | mass split |

**Core offsets:**
- centred (0, 0, 0);
- outward 5 cm along the arm's forward axis, (0.0406, 0, -0.0292) m (`HANDLING_OFFSETS['outward']`).

**I5. Subset grid:**
- 20 seeds (1600-1619) x 2 paths (zigzag with an abrupt stop, zigzag with smooth braking) x 5 masses (0.075-0.475 kg);
- centred payload, gusts x2;
- 200 missions per condition; 6 conditions x 3 configurations (V4, L1 (A), INDI (A)) = 3,600 flights.

**I6. Subset conditions** (exactly the committed development definitions; `addj_design.SUBSETS` = `v4i_common.CONDS`):

| Condition | Parameters |
|---|---|
| torque_const | 0.10 N m persistent torque |
| torque_osc | 0.10 N m amplitude at 0.5-3 Hz |
| motor10 | motor errors ±10 % |
| combined | 0.06 N m constant + 0.05 N m at 0.5-3 Hz, motor ±10 %, payload offset 3 cm at the seeded angle r: 0.03 (cos r · (0.812, 0, -0.583) + sin r · (0, 1, 0)) m, with r from the flight seed + 555 |
| noise2 | sensor noise x2 |
| lat20 | +20 ms latency |

**I7. Energy logging: `v4p_log`.**
- **What it is:** a logging-only hook, applied outermost, on every core and subset job.
- **Verified observational** (`addendum_J_I7_logging_check.json`): two stored canonical-V4 development flights flown **with** the hook were
  re-flown **without** it. The state log, failure time, blow-up flag, rotor-force maximum and handling record are all bit-identical.
- **What that rules out:** any change to the controller, the physics, the random-number consumption, or the 500 Hz simulation timing.
  Every step and its time stamp are in the log.

**I8. Mass-estimation training, frozen** (`addendum_J_I8_training_freeze.json`):

| Item | Frozen as |
|---|---|
| Training data | the four priors' `train30` sets (p03, p00, p015, p045): seeds 2000-2029; masses 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.55 kg; gusts x1 / x2; 3,360 missions |
| Data fingerprint | SHA-256 `d096be02...` |
| Estimator | `grasp_ml_eval._residual_ridge`, pooled over the four priors (keys prefixed by the prior) |
| Physics calibration | linear fit of the transient vertical signal |
| Residual model | ridge on [features, physics estimate] |
| Lambda | chosen from {0.1, 1, 10, 100, 1000} by 5-fold leave-seed-group-out CV |
| Prediction interval | conformal, folds from `default_rng(0)` |
| Output | clipped to [0, 1] kg |
| Horizons | 50 and 100 ms |

**Separation:**
- Training seeds 2000-2029 and the development selection seeds 3000-3009 share no seed with the final split 4000-4009.
- The final split: 10 masses 0.075-0.525 kg, winds g1 / g2 / head / cross, four priors.

**I9. HJ4 test.**
- **Sign convention:** d = |ridge error| - |physics error| per test flight, so negative favours the ridge.
- **H1:** the mean of d is below 0.
- **Test:** an exact one-sided sign-flip randomisation test of the 10 per-seed means of d (all 2^10 sign patterns).
- **Why it is valid:** it is exact under the null that each independent seed's mean difference is symmetric about 0. Seeds are
  independent (design check).
- **CI:** a t interval on the 10 per-seed means.
- **Holds:** iff the Holm-adjusted p < 0.05 **and** the CI upper bound < 0.
- **Replaced:** the draft's "share of uncentred bootstrap differences ≥ 0" is not a valid null p-value and is replaced. The seed-bootstrap
  percentile CI is supplementary.
- **Smallest attainable one-sided p:** 1/1024.

**I10. Hypotheses and families (complete enumeration):**

| Family | Hypotheses | Sidedness | Correction |
|---|---|---|---|
| F-J1 (primary) | HJ1: V4 > NMPC tracking (A); HJ1b: V4 > NMPC tracking (B); core, 800 matched missions | one-sided | Holm over 2 |
| F-J1c (secondary) | HJ1c-INDI, HJ1c-L1, HJ1c-Neural-Fly, HJ1c-PID + I: V4 > each (A) | one-sided | Holm over 4 |
| F-J3 | HJ3-NMPC, -INDI, -L1, -Neural-Fly, -PID + I: B vs A for each | two-sided | Holm over 5 |
| F-J4 | HJ4-50 ms, HJ4-100 ms: ridge MAE < physics MAE | one-sided | Holm over 2 |
| Reported only | AdaptiveQuadBench seed 2026 (mean rank, median RMSE per cell, trials beyond 1 m and 5 m); disturbance and sensor subsets; per-mass results; secondary metrics (completion, exceedances, saturation, energy, duration, grasp-transition peaks); tracking RMSE (completed and failure-inclusive) | - | none |

**I11. HJ1 success (exact definition).**
- **HJ1:** H0: P(V4 delivers) ≤ P(NMPC tracking (A) delivers) over the 800 core matched missions; H1: P(V4 delivers) > P(NMPC (A)
  delivers). HJ1b is the same with NMPC tracking (B).
- **Metric:** `score.delivered` (1 m rule; payload acceleration ≤ 0.5 g for 50 ms).
- **Effect:** V4 minus comparator delivery rate, in percentage points.
- **Supported:** Holm-adjusted (over HJ1 and HJ1b) one-sided cluster p < 0.05 **and** the 95 % seed-cluster CI lower bound > 0.
- **Meaningful:** supported **and** point difference ≥ 5 pp.
- **Superiority claim** over NMPC tracking: requires supported **and** meaningful.
- **Contradicted:** if the CI upper bound < 0.

**I12. Cluster-aware primary inference (new; the user's Nov 30 requirement).**
- **Why:** J's missions are clustered. Every shared wind realisation lies inside one flight seed: 20 seed clusters in the core and
  subsets, 10 in the mass split.
- **Test, for F-J1, F-J1c and F-J3:** the exact sign-flip randomisation test of the per-seed paired sums. This is the clustered-McNemar
  statistic of Durkalski et al. (2003), with all 2^20 sign patterns enumerated.
- **CI:** a t interval (df 19) on the per-seed mean paired differences. Cluster sizes are equal (40 core missions per seed). With 20
  clusters a percentile bootstrap undercovers.
- **Supplementary only:** the ordinary exact McNemar p and the seed-bootstrap percentile CI.
- **Rules:** HJ1c holds iff Holm p < 0.05 and CI lower > 0. HJ3 is significant iff Holm p < 0.05 and the CI excludes 0.
- **Implemented in** `addj_analysis.py`. The dev dry run reproduces every development count and MAE.

**J6. K reserved seeds: 24000-24799**, as approved on Nov 30.
- The final K uses exactly these seeds. An earlier K draft planned secondary sets on 24800-25019; the final K does not use them.
- J's seed check now uses K's exact seed set.
- No overlap with J's seeds: 1600-1639 (1620-1639 reserved, unused), AdaptiveQuadBench 2026, grasp 4000-4009.

### Frozen artefacts and execution

**Job lists:**

| Set | Jobs | SHA-256 |
|---|---|---|
| J total | 15,600 | `65a80475...` |
| core | 8,800 | `9b285456...` |
| subsets | 3,600 | `680d0bfe...` |
| mass split | 3,200 | `95ca78be...` |

**AdaptiveQuadBench seed 2026:**
- nine controllers with the original `ours_v4` port; config hash `277a442a...`;
- AdaptiveQuadBench commit d4c2738, rotorpy commit 07e6e2c.

**Settings hashes:**
- `damping_factorial_setting.json` `e2ea43e4...`;
- `config.json` `5b0b613c...`;
- canonical V4 manifest `b3b18fad...`.

**Runner:** `addj_run.py` refuses to start before K is registered, and without `--launch`, a matching hash and the archive interpreter.

**Order (approved):**
1. Addendum K core + K9.
2. K's validity gates and frozen analyses.
3. J, as soon as the shared compute budget permits.
4. AdaptiveQuadBench seed 2026 and the mass split, which are part of J.

**Compute:** about 7 h on 12 workers under the balanced profile. If time threatens Dec 4, the registered primary evaluations run first
and the status of the remaining secondary evaluations is reported. No condition is dropped based on results.

<!-- Cups_Y1106 -->
