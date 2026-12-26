# V5 stage 1 protocol: payload-aware torque disturbance observer (development)

Written and committed on Nov 28–29, 2026, **before any candidate flight**. Before this, only two smoke flights on development seed 301 were flown, to test the code.

## What is tested

The only change from V4 is a payload-aware torque disturbance observer. Tracking gains, feed-forward and ML integration are later stages. They are attempted only if this stage passes.

- **V4 is frozen.** V4 = the Addendum F controller: the deployed setting plus `ki4` and `task`.
- **Every candidate is V4 + the observer** (`harness._torque_observer_sched`).
- **The observer itself is the standard momentum-based external-torque estimator.** References: Ruggiero et al., ICRA 2014; Tomić et al., T-RO 2017. It is the Addendum H observer.
- **Bandwidth:** k_target = min(K_free, c × ω_arm).
  - ω_arm is the predicted lowest natural frequency of the arm servos (shoulder, elbow, wrist; stiffness ARM_KP).
  - It comes from the controller's own model with the measured load (`harness.arm_mode_freq`).
  - It falls as the payload gets heavier, so the observer slows down while carrying.
- **Smooth transitions:** k follows k_target through a first-order filter (0.5 s). A gain change is bumpless: the estimated torque stays continuous.
- **Inputs:** only estimated quantities, namely the estimated state, the controller's model with the measured load, and the controller's own rotor commands. No simulator truth.
- **AdaptiveQuadBench:** there is no arm, so k = K_free. The candidate there is identical to the stored `ours_v5k<K_free>` runs on development seed 7.

**Candidates (6):** K_free ∈ {10, 20} /s × c ∈ {0.1, 0.2, 0.4}.

## Step 1: natural-frequency validation (before the candidates)

- **Flights:** frozen V4 with a diagnostic log; seeds 300–303, both paths, five loads, wind ×1.
  - Arm damping as flown (ζ = 1).
  - Light damping, ζ = 0.1, diagnostic only. It exposes the arm mode.
- **Measured:** the dominant frequency of the shoulder and elbow tracking error and of the body pitch rate, 5.05–6.5 s after the grasp.
- **Predictor rule (fixed now):** the predictor (fixed-base or floating-base) with the lower median relative error against the measured shoulder mode at ζ = 0.1 is the one the candidates use.
- **If prediction fails:** if neither predictor is within 30 % median error, the schedule is reported as unvalidated, and the stage still runs with the better one.

## Step 2: development flights

| Set | Seeds | What |
|---|---|---|
| **Delivery set** | 300–339 (320–339 never used before) | Both paths × five loads × gusts ×1 and ×2 = 800 missions. V4 on 300–319 reuses its stored Addendum F flights; V4 is also flown on 320–339. |
| **Heavy subset** | same | 0.4 and 0.5 kg = 320 missions, evaluated separately. |
| **Disturbance battery** | 300–304 | Both paths × five loads × both gusts = 100 missions per condition, for V4, every candidate, INDI and L1 (paper settings). |
| **General MuJoCo cells** | 21000–21009 | Addendum F cells (agile circle, parcel cells, no-parcel tracking). |
| **AdaptiveQuadBench** | 7 | All nine benchmark controllers flown on seed 7 before selection, so selection never uses seeds 42 or 2026. |

**Disturbance battery conditions:**
- Persistent torque: 0.10 N m about a random roll/pitch axis, from 1 s.
- Oscillating torque: 0.10 N m, 0.5–3 Hz.
- Motor thrust imbalance: ±10 % per motor.
- Off-centre parcel: 4 cm.
- Combined: 0.06 N m persistent + 0.05 N m oscillating + motor ±10 % + 3 cm offset.

## Non-inferiority criteria (all must hold; paired against V4 on identical missions)

| | Criterion |
|---|---|
| N1 overall | delivered ≥ V4 − 8 (of 800) **and** the one-sided 95 % lower bound of the paired seed-bootstrap delivery difference > −2.5 points |
| N2 heavy parcels | heavy delivered ≥ V4 − 6 (of 320) **and** lower bound > −5 points |
| N3 safety | missions with the payload acceleration threshold exceeded ≤ V4 + 8 |
| N4 completion | completed ≥ V4 − 4 |
| N5 general cells | agile circles ≥ V4; parcel cells ≥ V4 − 1 |
| N6 benefit | AdaptiveQuadBench development score lower than V4's. Score = mean over the 21 cells of log median RMSE, with a failed trial (5 m rule) counting as 10 m; same as Addendum H. |

**Wording:** "threshold exceeded" means the payload acceleration stayed above 0.5 g for 50 ms. The simulator has no grasp contact model, so this is not a demonstrated grasp failure.

## Selection

- **Among eligible candidates:** the lowest AdaptiveQuadBench development score.
- **Ties** (within 2 %) are broken by:
  1. the most deliveries on the delivery set plus battery;
  2. then the smaller K_free;
  3. then the smaller c.

**If no candidate is eligible:**
- V4 is kept, and the observer is reported as a trade-off with these numbers.
- Stage 2 (feed-forward and free-flight gains) is not started.
- No further observer variants are tried.

**Reported for every variant:**
- Actual tracking errors and delivery counts (overall, heavy, per battery condition).
- Payload threshold exceedances, rotor saturation, and AdaptiveQuadBench median RMSE.
- The AdaptiveQuadBench mean rank among all nine controllers on seed 7. This is a hypothesis check, not a test result.

## What stays untouched

- **Fresh test seeds:** AdaptiveQuadBench 2026; MuJoCo 23000–23029, 1300–1319 and 1600–1639; mass-estimation split 4000–4009.
- The final architecture, selection results and test protocol are committed before any of these seeds is flown.

**Compute:** balanced profile with the shared CPU budget. About 10,000 development flights.
<!-- Cups_Y1106 -->
