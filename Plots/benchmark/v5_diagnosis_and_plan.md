# Why V4 ranks 6th of 9, and the plan for V5 (Nov 28 2026)

Evidence files:
- `aqb_diagnosis.md`: every cell, rank gaps and counterfactuals, from the stored seed-42 results. Nothing re-flown; `Code/paper/aqb_diagnosis.py`.
- `aqb_probe_dev.md`: 10 trials per cell on development seed 7, error split in time; `Code/paper/aqb_probe.py`.
- `addendum_h_dev.md` and the paired MuJoCo re-analysis below: what the torque observer did before.

## 1. Diagnosis

**Ranking rule (unchanged).**
- In each of the 21 cells (7 disturbance types × 3 trajectories), controllers are ranked by median RMSE.
- The overall score is the mean rank.

| Place | Controller | Mean rank | Cells 1st / 2nd / last |
|---|---|---|---|
| 1 | INDI | 2.19 | 12 / 0 / 0 |
| 2 | MPC | 3.86 | 0 / 1 / 0 |
| 3 | L1-MPC | 3.86 | 3 / 7 / 0 |
| 4 | L1-geo | 4.19 | 2 / 3 / 0 |
| 5 | xadap | 4.38 | 0 / 6 / 1 |
| **6** | **V4** | **5.19** | 0 / 4 / 0 |
| 7 | V1 | 6.43 | 4 / 0 / 7 |
| 8 | geo-a | 7.10 | 0 / 0 / 7 |
| 9 | geo | 7.81 | 0 / 0 / 6 |

**Where V4 does well.**
- It ranks 2nd in wind and external force on random and hover trajectories (4 cells).
- In those 4 cells, V4 or V1 is ahead of every benchmark controller. Our momentum force observer is a real strength: in development wind-hover, V4's error is 4.3 cm vs INDI 8.9 cm and L1-geo 17 cm.
- It is never last.

**Where V4 does badly.**
- It ranks 7th in 11 cells.
- Torque, rotor efficiency and payload cause 63 % of the rank deficit (42 of 67 rank points above 2nd place).
- No-disturbance and model-uncertainty cause 31 %.
- Wind and force cause 6 %.

| Weak group | V4 vs best (median RMSE) | Cause (measured) |
|---|---|---|
| Torque, rotor efficiency, payload; hover and random | 5–20× INDI (e.g. torque-hover 11.7 vs 0.9 cm) | **No estimate of unknown body torques.** A constant torque leaves a steady attitude error under PD, so the vehicle tilts and drifts; the slow position integral only partly corrects it. In development, adding the torque observer cuts torque-hover from 14.8 to 2.5 cm, payload-hover from 16.1 to 0.9 cm and rotor-efficiency-hover from 19.7 to 2.3 cm. |
| Hover with *no* disturbance, and uncertainty-hover | 2.6 cm vs 0.3 cm (L1-geo) | The same mechanism. The simulator has a small persistent torque even without disturbance: V4 hovers tilted 1.4° (L1-geo 0.2°). With the torque observer: 0.7 cm. |
| Circle (7 cells) | 1.3× INDI | All controllers are dominated by the start from rest (0–1 s RMSE 0.45–0.56 m). After 3 s, V4 lags: 15.6 cm vs INDI 6.1 cm. V4 never saturates its motors (0 % vs INDI 1.4 %), so it is under-using its authority. Soft position gains (2.2 rad/s, chosen for parcels) and no jerk/snap feed-forward in the port. |
| Random, no disturbance and uncertainty | 1.7× INDI | Tracking lag plus the persistent-torque offset. |

**Classification of the causes.**

| Cause | Verdict |
|---|---|
| Disturbance estimation (torque) | **Dominant.** |
| Bandwidth / tuning | **Secondary** (circle, random). |
| Actuator saturation | **Not a cause:** V4 averages 0.23 %. |
| Controller architecture | **Not the barrier by itself.** INDI's advantage comes from measuring angular acceleration, which rejects unknown torques implicitly. A torque observer gives the geometric controller the same capability. |
| Model uncertainty | Same mechanism as the torque gap. |

**What can realistically be fixed before December 4.**
- The torque gap (observer already exists).
- Part of the tracking lag (feed-forward and free-flight gains).
- The circle start-up transient is shared by everyone and costs little rank.

## 2. What is needed to reach the top two

These counterfactuals re-rank all nine controllers with the same rule and change only V4's numbers:

| Scenario | V4 mean rank | Place |
|---|---|---|
| As flown | 5.19 | 6 |
| Every cell 20 % lower RMSE | 3.95 | 3 |
| Every cell 30 % lower | 3.48 | 2 |
| Torque / rotor-efficiency / payload cells matched to INDI | 3.48 | 2 |
| Hover cells only, 90 % lower | 4.14 | 4 |
| Circle cells only matched to INDI | 4.24 | 4 |
| Every cell 1 % better than INDI | 2.00 | 1 |

- **Top two needs either:** about 30 % lower RMSE across the board, or INDI-level performance in the 9 torque-type cells.
- **First place is not realistic:** it would need beating INDI in nearly every cell.

**Estimated rank of the torque observer alone.** This is an estimate: development-seed ratios (seed 7) applied to the seed-42 table. The competitors have not been flown on seed 7 yet, and V4's per-cell scores differ by 0.77–1.45× between seeds.

| Observer gain K (/s) | 0.5 | 1 | 2 | 5 | 10 | 20 | 40 |
|---|---|---|---|---|---|---|---|
| Estimated V4 + observer mean rank | 4.95 | 4.57 | 4.33 | 3.90 | **3.57** | 3.38 | 3.33 |
| Estimated place | 6 | 6 | 5 | 2 (tie) | **2** | 2 | 2 |

So K ≥ 10 /s is enough for 2nd place, with a margin of about 0.3 rank over L1-MPC (3.90).

**Why the observer was rejected before (Addendum H/H2), re-analysed paired over 400 development missions:**

| K | Delivered (V4 290) | Rescued / lost | p | Net loss at 0.5 kg |
|---|---|---|---|---|
| 0.5 | 281 | +11 / −20 | 0.15 | 1 |
| 5 | 278 | +24 / −36 | 0.16 | 9 |
| 10 | 284 | +27 / −33 | 0.52 | **14** |
| 20 | 261 | +23 / −52 | 0.001 | 12 |
| 40 | 226 | +19 / −83 | <0.001 | 14 |

- **Where the losses are:** at K = 10 the loss is not significant overall (−6), but it is concentrated in the heaviest parcels (−14 at 0.5 kg). K = 10 actually gains at 0.1 kg (+9).
- **Documented mechanism:** a fast observer cancels the swinging arm and parcel's reaction torque (1–3 Hz). This stiffens the body and pushes the motion into the parcel, so more missions exceed the 0.5 g payload-acceleration threshold.
- **Not a physical grasp failure:** the simulator has no grasp contact model, so these are acceleration-threshold violations.
- **What to try next:** the observer should be fast when there is no heavy payload and slower than the payload's swing mode when there is one. Repeating a fixed gain would repeat the failure.

## 3. The three most promising improvements

1. **Payload-aware torque disturbance observer (frequency separation).**
   - Observer bandwidth K = K_free (10–20 /s) with no payload. While carrying, K = c × ω_swing(q, m̂), where ω_swing is the arm/parcel swing frequency.
   - ω_swing comes from the same inertia I(q, m̂) that already sets our arm damping, using the rapid mass estimate m̂.
   - It targets 63 % of the rank deficit and addresses the documented failure directly.
   - The observer itself is standard (momentum-based external-wrench estimation: Ruggiero et al., ICRA 2014; Tomić et al., T-RO 2017). Only the payload-aware scheduling, tied to the arm damping and the mass estimate, could be ours.
2. **Free-flight tracking bandwidth with flatness feed-forward.**
   - Use the reference's jerk and snap for body-rate and angular-acceleration feed-forward (Mellinger & Kumar, ICRA 2011; Faessler et al., RA-L 2018).
   - Free-flight position gains above 2.2 rad/s, with the existing payload-aware gain softening still applied when carrying.
   - It targets the circle and random lag. V4 has unused actuator authority.
3. **Learned rapid payload estimate inside the controller, with its uncertainty.**
   - Residual ridge at 100 ms after the grasp (no prior needed: 18.3 g error with no prior vs 25.8 g physics) sets the thrust feed-forward, the observer schedule and the arm damping.
   - The estimator's 90 % band decides how much to trust it. A wide band keeps the conservative setting.
   - This is the ML component with demonstrated value. A learned torque-residual model is held back unless the observer leaves a measurable systematic residual.

**Rejected or deprioritised.**
- **Switching to INDI underneath:** in MuJoCo it delivers fewer parcels than V4 (122 vs 151 of 200, both with our damping).
- **RL:** no evidence of a sequential decision gap.
- **Deep models:** the MLP was never better than ridge.

## 4. Proposed architecture (V5; V4 kept unchanged as the reference)

| Layer | Component | Origin |
|---|---|---|
| Position | Geometric SE(3) position loop + momentum force (wind) observer + gust rule | V4 (observer standard) |
| | Flatness feed-forward (jerk/snap); free-flight gains, payload-aware softening when carrying | borrowed + V4 |
| Attitude | Geometric attitude PD + **torque disturbance observer with payload-aware bandwidth** | observer borrowed; scheduling new |
| Payload | Rapid learned mass estimate at 100 ms (residual ridge + 90 % band), then arm-joint weighing | ours (ML) + V4 |
| Arm | Inertia-scaled damping D = 2ζ√(K I(q, m̂)); reach / balance pose | V4 (formula standard; application ours) |

## 5. Research question

*Can one aerial-manipulator controller that schedules its disturbance-rejection bandwidth on a rapid learned payload estimate (fast rejection of persistent torques, but slower than the payload's own swing mode) match the strongest general-purpose controllers on an independent quadrotor benchmark, while delivering more payloads than they do in gusty transport with unknown payloads?*

- **What existing methods do:** INDI, L1 and MPC reject disturbances at one fixed bandwidth, and V4 is compliant but tracks poorly.
- **What we test:** whether the payload estimate lets one controller do both.

## 6. Experimental plan and compute

All development uses seeds already designated for development. Test seeds stay fresh until pre-registration:
- AdaptiveQuadBench 2026
- MuJoCo 23000-23029 and 1300-1319, plus a new delivery set 1600-1639
- Mass-estimation final split 4000-4009

| When | Step | Size (balanced profile) |
|---|---|---|
| Nov 29 AM | Fly the 7 benchmark controllers on AdaptiveQuadBench development seed 7, so selection never uses seed 42 | ~15 min Windows + MPC/L1-MPC in WSL (~1–2 h, background) |
| Nov 29 | Observer candidates: K_free ∈ {10, 20} × carry rule ∈ {fixed 0.5 /s, frozen, c·ω_swing with c ∈ {0.1, 0.2}} (≤ 8): AdaptiveQuadBench seed 7 + MuJoCo delivery 300-319 (400 missions) + general cells 21000-21009 | ~8 × (2.6 + 8 + 3) min ≈ 2 h |
| Nov 30 | Best observer × free-flight gain {2.2, 3, 4 rad/s} × feed-forward on/off (≤ 6) | ≈ 1.5 h |
| Dec 1 | ML integration: residual ridge 100 ms, no prior, uncertainty gating; downstream delivery on 310-319; shared-component runs (INDI, L1, NF with our ML estimate and our damping) | ~6,500 flights ≈ 2.5 h |
| Dec 1 PM | NMPC: select its tracking-competent setting on development seeds only (the frozen setting is kept and reported). **Pre-register Addendum J**: V5 frozen, baselines, metrics, scenarios, hypotheses, Holm corrections | — |
| Dec 2 | Test: AdaptiveQuadBench seed 2026, all 9 + V5, cells + tolerance + delay | ~40 min + MPC in WSL ~2 h |
| Dec 2 | Test: specialized MuJoCo benchmark on fresh seeds, complete-system and shared-component comparisons | ~10,000 flights ≈ 3.5 h |
| Dec 2 | Test: mass-estimation final split | ~1,700 short flights ≈ 40 min |
| Dec 3 | Analysis, figures, report, presentation | — |

- **Total:** about 25,000 flights, of which about 12,000 are the final tests. Development stays small, and a candidate is dropped as soon as it fails on development.
- **ML training:** under 15 minutes on the GPU in total.

**Specialized benchmark (to be pre-registered).**
- **Scenarios:**
  - Unseen parcel masses (0.075–0.525 kg) and unknown centre-of-mass offsets.
  - Gusts ×1 / ×2 plus head and cross wind.
  - Payload-acquisition transient.
  - Original zigzag with an abrupt stop, and the smooth-braking version.
  - Sensor noise ×2, +20 ms latency, ±10 % thrust error.
- **Primary metric:** delivered = finished, no floor contact, never more than 1 m off the path, and payload acceleration never above the 0.5 g threshold for 50 ms.
- **Secondary metrics:** tracking, threshold violations, rotor saturation, energy, completion time.
- **Statistics:** paired McNemar and seed-bootstrap confidence intervals.
- **What counts as a win:** a meaningful margin over the strongest competitor (currently L1), not PID or V4.

**Baselines.**
- **Complete systems:** each baseline with its own control and estimation, and properly tuned conventional arm damping.
- **Shared components:** each baseline with our ML mass estimate and inertia-scaled damping.
- **NMPC:** reported both with its frozen setting and with its development-chosen tracking setting.

**Gaps to close on our side.**
- The MuJoCo harness has no external-torque disturbance yet. Combined force + torque disturbances need a default-off harness hook.
- Earlier reports call these acceleration-threshold violations "slips". The final reports will use "payload acceleration threshold exceeded".

## 7. Which objective is more achievable

**Objective B (specialized superiority) is the more achievable one, and is partly supported already.**
- On the delivery mission (development seeds 310-319), V4 delivers 151 of 200, against L1 129, INDI 122, Neural-Fly 107, PID + I 93 and NMPC 37 (all with our damping).
- That is +22 over the best competitor.
- **To finish:** a pre-registered fresh-seed test with competent baselines (NMPC tracking setting included) and the shared-component arm, so we can say where the gain comes from.

**Objective A (top two overall) is plausible but not assured.**
- The torque observer alone is estimated at 2nd (mean rank 3.57 vs 3.90). The margin is small, and the estimate uses seed-42 competitor scores.
- It depends on keeping parcel delivery while the observer is active (improvement 1).
- First place (INDI 2.19) is out of reach.

**Recommendation.** Develop one V5 that targets both objectives, with B as the committed result and A as the stretch target. If V5 cannot keep V4's delivery rate on development seeds, report the trade-off honestly and do not claim A.
<!-- Cups_Y1106 -->
