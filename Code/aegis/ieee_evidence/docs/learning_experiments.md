# 4. Learning-based experiments (ML, RL, DL)

**AEGIS uses no learned component.** It uses the fixed 0.3 kg prior followed by physics-based weighing. Every learning attempt below
was either rejected on its pre-committed criterion or kept only as a separate estimation result.

Two groups are kept strictly apart:
- **A. Learning systems that were actually trained** (a policy or regressor was fitted and evaluated).
- **B. Feasibility studies where no learning agent was trained** (an environment or a diagnostic was built, and the evidence said RL was
  not justified, or the work stopped before training).

## A. Trained learning systems

### A1. SAC arm-as-tail correction in turns (first arm-as-tail attempt, Nov 7–11; earlier simulator)

| Field | Value |
|---|---|
| Hypothesis | Swinging the arm against a turn (a "cheetah tail") with a learned correction improves heading and position tracking in fast turns. |
| Algorithm | SAC (stable-baselines3), MLP [256, 256], lr 3e-4, γ 0.97, batch 512, τ 0.005, buffer = steps, learning_starts 3000, log_std_init −2.0, 7 parallel envs; 3 seeds, 150k steps each; checkpoint per seed chosen on 6 validation courses. |
| Observation | noisy 10 ms-late estimate: position/velocity error, attitude, body rates, heading error, heading changes 0.2/0.4/0.6 s ahead, joint angles/speeds, path ahead in body frame, the rule's target, last action |
| Action | correction to the tail rule's joint targets every 0.1 s: ±1.5 rad arm-yaw, ±0.8 rad shoulder/elbow/wrist |
| Reward | 0.6 exp(−(e_pos/10 cm)²) + 0.4 exp(−(e_ψ/15°)²) − 0.02‖Δa‖² − 0.5 (arm touches drone) − 50 on crash |
| Data | random 3-D courses (seeds ≥ 1000), 2–3 m/s, randomized plant errors and wind each episode; NMPC flies the rotors |
| Evaluation | test courses 100–107 (8 courses × 3 speeds; RL averaged over its 3 policies, 24 flights per speed) |
| Results | "on track" (within 10 cm and 15°): RL + tail 80 / 67 / 48 % at 2.0 / 2.5 / 3.0 m/s vs arm held forward 68 / 57 / 41 %, tail rule 68 / 60 / 43 %; **arm folded down (no tool ahead) 79 / 59 / 39 %**. Sharp-turn settle time RL 0.32–0.44 s vs 0.59–1.05 s (arm forward). Crashes RL 1/1/3 of 24 per speed. |
| Significance | none computed |
| Decision | Rejected. Most of the gain at 2 m/s is matched by simply folding the arm down; the redesigned, harder simulator (`arm-as-tail-redesign`) found the tail did not beat the no-arm reference, and the later yaw-tail tests found no heading gain. |
| Artifacts | branch `versions`: `Code/arm-as-tail/_original_root/previous/Code/rl_arm.py`, `…/Plots/Arm_As_Tail/Data/results.md`, `…/Sharp_Turns/README.md` |

### A2. PPO arm posture while carrying (arm-as-tail revisit, `extra_rl_arm.py`, Nov 19)

| Field | Value |
|---|---|
| Hypothesis | A policy moving all four arm joints beats the closed-form payload-aware posture rules (reach vs safety trade). |
| Algorithm | PPO (stable-baselines3); two variants: `rl` (sees the analytic model's quantities: measured load, pitch/yaw inertia, CoM offset, safe reach) and `rl_blind` (zeros there); 1 M steps per policy, 11 envs. Action 0 = exactly the rules; every pose checked against the analytic CoM limit. |
| Evaluation | development seeds 300–309, line and zigzag, 0.1–0.5 kg, wind 1 and 2 m/s, 20 flights per load/mode/wind |
| Results | wind 2: finished, heavy (0.3–0.5 kg): rules 35/60, RL with analytic inputs 31/60, RL blind 33/60; wind 1: 56 vs 56 vs 57 of 60. In turning flights the policy stayed at the rules (≈2 % better reward). |
| Decision | Rejected; "RL converged to the closed-form posture"; not run on test seeds. |
| Artifacts | `versions:Plots/arm-as-tail/extra_rl_arm_dev.md`; policies in `Capstone_local_files/extra_rl_arm/` (`rl_policy.zip`, `rl_blind_policy.zip`, monitors, failed v1–v3) |

### A3. PPO arm shock absorber, version 1 (arm only) — Addendum E

| Field | Value |
|---|---|
| Hypothesis | Arm joint-target offsets after the grasp can absorb the drone's jolts and keep the gripper below the 0.5 g threshold. |
| Algorithm | PPO (SB3): n_steps 512, batch 1408, 8 epochs, γ 0.98, GAE λ 0.95, lr 3e-4, clip 0.2, ent 0, vf 0.5, max_grad_norm 0.5, MLP pi/vf [64, 64] tanh, log_std_init −1.6, VecNormalize (obs and reward, clip 10), 22 parallel flights, seed 0 (`Code/paper/rl_absorber.py:285–288`) |
| Observation (38) | path and velocity error, observer wind force, gravity direction, body rates (heading frame), joint errors and speeds, current offset, gripper accelerometer now and 10 ms earlier, measured load, gust level |
| Action (4) | offsets ±0.3 rad on the four joint targets at 50 Hz after t = 5 s, smoothed by a critically damped 12 rad/s filter (so the arm-reaction feed-forward stays smooth) |
| Reward | 1 − 0.5 min((a_grip/0.5 g)², 4) − 3·[a_grip > 0.45 g, per 0.05 g, ≤ 1] − 0.3 min(e/0.3 m, 2) − offset size − offset rate; −50 and stop on failure |
| Training data | seeds 2000–9999 only; heavy and light loads; gusts ×2 (sometimes ×1); cap drawn from {0.25, 0.40} g; 1.2 M steps |
| Evaluation | development seeds 300–319, heavy, strong gusts, 120 flights per row (same flights) |
| Results | delivered at 0.25 g cap: 82 → 82–84 %; at 0.40 g: 72 → 68–75 % (0.2 M / 0.8 M / 1.2 M steps); paired exact McNemar p = 0.19–0.97 |
| Decision | Rejected on development data; not tested. Reported as a negative result. |

### A4. PPO arm + learned acceleration cap (combined policy), version 2 — Addendum E (pre-registered test)

| Field | Value |
|---|---|
| Hypothesis | H11: ours + RL (arm offsets + horizontal cap 0.15–0.50 g) delivers more than ours at a fixed 0.40 g. H12: it tracks better than ours at a fixed 0.25 g. |
| Algorithm | as A3 (`--mode armcap`), 41 observations (+ current cap, uncapped acceleration demand, slip-run counter), 5 actions; reward aimed at runs above 0.45 g and each 50 ms event above 0.5 g; 2 M steps |
| Checkpoint selection | fixed before the test: most deliveries on dev seeds among 1.2/1.6/2.0 M → **2.0 M** (93/94/95 of 120); frozen as `Code/paper/models/rl_armcap_policy_2M.npz`. Mean learned cap 0.3235 g → control "fixed 0.32 g" added before the test. |
| Evaluation | fresh seeds 1000–1019, both paths, heavy parcels, strong gusts, 120 flights per controller, all with wind-aware heading |
| Results | delivered: RL 64 % [55–72]; fixed 0.40 g 62 % [54–71]; fixed 0.32 g 67 % [58–74]; fixed 0.25 g 73 % [65–80]. Tracking (median): RL 17.4 cm, 0.40 g 15.3, 0.32 g 18.0, 0.25 g 35.2. |
| Significance | **H11 failed:** RL-only 11 / fixed-only 9, exact McNemar one-sided p = 0.41. H12 held: Wilcoxon p = 2.3e-14 (but RL delivered less than fixed 0.25 g: 8 vs 19). Control: vs fixed 0.32 g, delivered 9 / 12 (p = 0.81), tracking p = 0.2. |
| Decision | Rejected. The learning found approximately a constant cap; it did not beat a better fixed cap. |
| Artifacts | `Plots/paper/improvements.md` §7; `Code/paper/PREREGISTRATION.md` Addendum E; commits `7bba318`, `64c036f`, `0b62cee`; training data in `Capstone_local_files/rl_absorber/` |

### A5. Rapid payload mass estimation (supervised regression)

| Field | Value |
|---|---|
| Hypothesis | A learned correction estimates the parcel mass within 50–100 ms of the grasp more accurately than a physics estimator. (RQ6; estimation only.) |
| Physics baseline | vertical momentum balance across the grasp: m̃ = (ΔF − M_r Δa_z)/(g + a_z), batch least squares over the window, linear calibration on training missions |
| Learned models | (i) direct ridge on onboard features; (ii) **residual ridge**: ridge on [features, physics estimate] predicting m − m̂_phys, clipped to [0, 1] kg; (iii) small MLP 2×64, 5-net bootstrap ensemble. **XGBoost was never run** ("not installed in this environment; installing it needs approval", `grasp_ml.md`). |
| Inputs | 28 onboard signals (joint angles, rates, torque readings and references; gyro; velocity; gravity direction; thrust and body moments), referenced to their 0.1 s pre-grasp mean, 10 ms bins up to horizon h, plus the pre-grasp baseline: 308 features at h = 100 ms. No true mass, wind or hidden state. |
| Hyperparameters | ridge λ ∈ {0.1, 1, 10, 100, 1000} by 5-fold leave-seed-group-out CV |
| Data | initial study: 1400 missions, seeds 2000–2049 (`grasp_ml.md`). **Final frozen training set: 3,360 missions, seeds 2000–2029, 7 masses 0.05–0.55 kg, gusts ×1/×2, four initial priors (840 each)**, SHA-256 `d096be02…` (`Plots/benchmark/addendum_J_I8_training_freeze.json`). Model selection: seeds 3000–3009. Independent split (Addendum J, HJ4): seeds 4000–4009, 3,200 short grasp flights, 10 masses 0.075–0.525 kg, 4 winds, 4 priors. |
| Results (development, `grasp_ml.md`, 880 missions, seeds 3000–3009) | MAE at 50 / 100 ms: ridge 28 / 17 g; MLP 32 / 21 g; physics (vertical dynamics) 33 / 24 g; prior 0.3 kg 136 g; existing weighing at h 300 / 290 g. MLP never better than ridge; its 90 % interval coverage 54–86 % vs ridge 91–96 %. |
| Results (independent, registered HJ4) | residual ridge vs physics, pooled calibration: **50 ms 30.3 vs 95.4 g (−65.2 g [−70.9, −59.5]); 100 ms 22.3 vs 63.3 g (−41.0 g [−44.8, −37.1])**; exact sign-flip over 10 seeds, Holm p = 0.002 for both |
| Caveat | The registered pooled calibration penalizes the physics estimate (its transient depends on the initial prior). With per-prior calibration (development selection set) the physics error is 33–37 g at 50 ms and the residual ridge gains only 5–8 g. Robustness (development): fails with +20 ms latency (47 vs 39 g) and needs pooled training across priors (single-prior model 80–160 g under another prior). Cost ≈ 0.15 ms per estimate (physics 0.05 ms). |
| Decision | Kept as a **separate estimation result**. Not used in AEGIS. |

### A6. Rapid estimate in the control loop (downstream integration)

| Integration | Delivered of 2240 (dev seeds 310–319) | Note |
|---|---|---|
| 0.3 kg prior, weighing from 5.6 s (V4 rule) | **1963** | reference |
| physics estimate at 100 ms → weighing | 1672 | `grasp_ml_eval_downstream.md` |
| direct ridge at 100 ms → weighing (all mass uses) | 1517 | 0.1 kg: 45 vs 491 of 560 |
| oracle true mass at the grasp | 1610 | reference only |
| weighing only, no prior | 1576 | |
| Option A (residual ridge) / B (physics), reach waits for the weighing | 1749 / 1727 | `grasp_ml_eval_options.md` |
| Option A′ / B′, reach held at the 0.3 kg pose | 1641 / 1645 | light recovered (0.1 kg 460), heavy lost (0.4 kg 347 vs 500) |

Learned vs prior: −19.9 pp [−21.1, −18.7]; learned vs physics: −6.9 pp [−11.7, −2.9] (seed bootstrap). In-flight error at 100 ms: direct
ridge 55 g vs physics 31 g (offline 17 g).

### A7. Other trained models (context, not our method)
- **Neural-Fly residual network** (DAIML, our implementation) was trained as a *competitor*, on seeds 400–415, 5 wind domains (see
  `competitor_fidelity.md`).
- **Phase 1 side studies** (Q-learning model correction, SAC correction on a wall-pressing task; tags `archive/reading-quality-rl`,
  `archive/Other-learning`, branch `aerial-manipulator-control`): trained, outcomes recorded only in those branches' outputs; **details
  unverified** (`VERSION_HISTORY.md` marks them uncertain). Not part of the AEGIS line.

## B. Feasibility studies — no learning agent trained

| Study | What was built | Evidence | Why RL was not trained | Artifacts |
|---|---|---|---|---|
| B1. RL flight supervisor (`rl_supervisor.py`, modes k / kc / kct: tilt-stiffness offset, cap 0.15–0.50 g, command smoothing 0–200 ms; PPO config written: n_steps 1024, batch 2816, γ 0.995) | environment, hooks (default off, bit-identical) | `sup_sweep`: 17,760 dev flights; the best fixed setting is the frozen one (8.8835, 0.40 g, no smoothing); per-condition selection does not transfer to held-out dev seeds (75.0 vs 79.2 %) | no state-dependent setting beat the fixed one | commit `30f9059` (message records the numbers; no separate report file) |
| B2. Event-triggered pickup residual RL (`rl_pickup.py`, ±0.1 g residual for 2 s after the grasp at 25 Hz; PPO config written) | environment; `counterfactual.py` | of 37 failed missions at the best fixed setting, 13 were post-grasp jolts; oracle 0.1 g residuals (future wind known) rescued 13 of 37 vs 2 of 37 for 0.005 g controls (p = 0.001); the module docstring says 8 of the 13 jolts were saved | the deterministic 0.3 kg prior rule addressed the grasp transient (1963 vs 1576 of 2240); the env was never trained | commits `6ee2938`, `30f9059`; `Code/paper/rl_pickup.py`, `counterfactual.py` |
| B3. Internal-mass parcel ("Direction 1") | parcel with a 2-axis spring-mass inside a box (plant-only), hidden state logged for scoring | level carrying 65/80 vs rigid 67; ZVD 66; true-state active damping 65–67; onboard inference R² 0.2–0.4; per-condition choice no better than one fixed method | "no meaningful room for learned sequential decisions" | `Plots/benchmark/internal_feasibility.md`, commit `c717c6e` |
| B4. Dynamic CoM balancing | fold, 4.5 cm pose, gust fold, path-aware rule | path-aware +51/−34 (991 vs 974, p = 0.08); per-condition 985; hindsight bound 1045; most losses from the zigzag's abrupt stop (smooth braking: 471–484 of 560 for all rules) | gains small, RL "not yet justified" | `Plots/benchmark/balance_closeout.md`, `payload_balance_feasibility.md`, commit `20538d6` |
| B5. RL direction review | literature review of four RL directions | recommended Direction 1 (tested as B3, negative) | — | `Plots/benchmark/rl_direction_review.md` |

**Unverified:** a development figure "pickup physics fix 72 → 88 %" appears in project notes but in no committed report or commit message;
do not use it.

## C. Why better payload estimation did not improve delivery

1. **The payload-aware reach must not react to an early estimate.** The mass-use study (`grasp_ml_eval_massuse.md`, 0.1 kg, 560 missions)
   isolated the consumer: true mass used everywhere → 126 delivered; true mass but reach held at the 0.3 kg pose → 474; damping held at
   0.3 kg → 91; prior rule → 491. An accurate light mass makes the arm reach out early, during the grasp transient, and the resulting
   payload acceleration exceeds the threshold (5–7 s).
2. **The prior is protective, not just a guess.** It compensates most of a medium parcel at the grasp instant and delays the reach-out
   until the weighing has settled. Even the oracle (true mass at the grasp) delivered fewer missions than the prior rule (1610 vs 1963).
3. **In-flight generalization is worse than offline accuracy.** The direct ridge's in-flight error was 55 g vs 31 g for physics (offline
   17 g), and it degraded with outward offsets and actuation latency.
4. Conclusion (development evidence): accurate early mass is not the bottleneck for transport in this system; the timing and rate of the
   controller's mass-dependent adaptation is. Rate-limited, uncertainty-aware adaptation is a future-work hypothesis, not a result.

<!-- Cups_Y1106 -->
