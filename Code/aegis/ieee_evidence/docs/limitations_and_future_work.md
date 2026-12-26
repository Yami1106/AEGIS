# 10. Limitations and future research directions

## 10.1 Limitations (each with its evidence)

| Limitation | Consequence for claims | Evidence |
|---|---|---|
| **Simulation only** (MuJoCo 3.16 and RotorPy); no hardware experiment | no deployment or hardware claim | all results |
| **Attached-mass parcel, no grasp contact** | delivery uses a 0.5 g / 50 ms acceleration surrogate; exceedance is not an observed slip or drop | `system_parameters.md` §2.7 |
| **Envelope selected after development** (0.2–0.4 kg, ×1.5–×3) | claims are specific to it; validated on reserved seeds | PREREGISTRATION K0 |
| **No advantage for light parcels** (0.2 kg: V4 vs L1 −0.3 pp; J 0.075 kg NMPC-B ahead 132 vs 108) and in weak wind (×1: all 93.5–99.5 %) | no general advantage | `T05`, `T10`, `T13` |
| **Not ahead of NMPC with shared mass handling in broader conditions** (J HJ1b −0.6 pp [−5.9, +4.6]) | specificity of the advantage | `T12` |
| **General-purpose control**: V4 port 6th of 9 on AdaptiveQuadBench; weak to rotor-efficiency loss, torque disturbances, model uncertainty | not a general controller; AEGIS not evaluated there | `T16`, `independent_benchmark_aqb_seed2026.md` |
| **Competitors are our adapted implementations** in our stack | "beats our implementations", not the published systems | `competitor_fidelity.md` |
| **Yaw authority** (rotor drag, ≤ 0.32 N·m) | the governor cannot overcome a wind moment above the available yaw room; strongest gusts still fail (AEGIS 40–48 % at 4.14 m/s) | `T07`, `T08`, extreme-wind diagnosis |
| **Latency**: +20 ms actuation latency → 0/200 for every controller | robustness to delay not shown for transport (distinct from AQB's 0.06 s delay margin) | `T14`, `addendum_J_lat20_note.md` |
| **Mechanism evidence is development data** (heading not logged in K) | the governor's mechanism is inferred from development; the delivery gain is independent | `T17` |
| **Learned mass estimation**: registered gain relies on a pooled-calibration baseline; in-loop use reduced delivery | no claim that learning improves transport | `T15`, `learning_experiments.md` |
| **Thresholds are model estimates**; AEGIS fit has no ×1 missions | not guarantees | `T07` |
| **Interpreter dependence**: another MuJoCo build flips ≈10 of 120 outcomes | bit-for-bit reproduction needs the archive interpreter | `reproducibility.md` |
| **Computation**: Python wall-clock on a loaded laptop; NMPC p99 ≈ 5 ms | no embedded-timing claim | `T01` |
| **Reference trajectories**: one line (0.25 m/s) and one zigzag (0.74 m/s mean); all controllers worse on the zigzag (AEGIS 64 % vs 86 %) | path generality limited | `T09` |
| **No aerodynamics of arm/parcel; ideal grasp; servo model without backlash** | hardware transfer untested | `system_parameters.md` |

## 10.2 Future research directions
1. **Hardware validation** on a manipulator-equipped quadrotor, starting with the grasp transient and heading in a wind tunnel.
2. **Grasp and contact modelling** (separate parcel body, finger friction, grip force) so retention is simulated, not thresholded; then
   the RL directions that need it (grasp-quality adaptation, recovery/regrasp; `rl_direction_review.md`).
3. **Yaw-authority management**: allocation and vehicle design (tilted rotors, arm placement) that enlarge the usable yaw room; an
   analytic design of the governor limit δ (60° was fixed, not optimized).
4. **Actuator-aware payload-acceleration constraints** that account for body rotation and arm motion, not only translational commands
   (the rotation term dominates the gripper acceleration at jolts; `rl_supervisor.py` analysis).
5. **Rate-limited, uncertainty-aware adaptation to payload estimates**, so that faster mass identification helps rather than harms
   (hypothesis from the mass-use study).
6. **Latency robustness during the grasp transient** (all controllers failed at +20 ms).
7. **Wider envelopes and trajectories**: light (≤ 0.2 kg) and heaviest (≥ 0.5 kg) parcels, more path types, smooth braking at path ends.
8. **Official-code baselines** (where available) on a common platform, to separate algorithm from implementation.

<!-- Cups_Y1106 -->
