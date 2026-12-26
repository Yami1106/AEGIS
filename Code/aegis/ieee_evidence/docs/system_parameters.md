# 2. Robot and simulation parameters

Sources: `Code/aegis/report/sections/03_system_model.tex` (written against the code), the model file
`Code/aerial_manipulator_custom_legs.xml`, and the constants in `Code/real_sim.py`, `Code/analytic_load.py`, `Code/am_env.py`,
`Code/load_env.py`, `Code/extra_reach.py`. Values re-checked in the code for this package are marked ✔.

## 2.1 Robot

| Quantity | Value | Source |
|---|---|---|
| Quadrotor body mass | 1.05 kg (±1 % per flight) | report §3.1; `real_sim.RealLoadEnv.reset` ✔ |
| Body inertia (diagonal) | diag(1.797, 1.797, 3.454)×10⁻³ kg·m² | report §3.1 |
| Arm | 4 joints: arm-yaw q1 (body z), shoulder q2 and elbow q3 (body y), wrist q4 with gripper | report §3.1 |
| Link lengths / masses | q1 link 0.05 m / 0.12 kg; q2 0.16 m / 0.15 kg; q3 0.14 m / 0.10 kg; wrist + gripper 0.10 kg (link masses ±5 % per flight) | report §3.1; `real_sim` ✔ |
| Robot mass without parcel | M_r = 1.52 kg | report §3.1 |
| Joint armature | 0.005 kg·m² per joint | report §3.1 |
| Servo torque | 3 N·m stall, falling linearly to 0 at 10 rad/s | report §3.1 |
| Joint friction | dry 0.04 N·m, viscous 0.02 N·m·s/rad | `real_sim.FRICTION_DRY/VISC` ✔ |
| Servo gains | K = (6, 6, 3, 1) N·m/rad; D_0 = (0.15, 0.15, 0.06, 0.01) N·m·s/rad; inertia-scaled damping ζ = 0.8007 | `load_env.LoadEnv.ARM_KP/KD` ✔; `config.json` |
| Rotor positions | (±0.1, ±0.1) m | report §3.1 |
| Rotor thrust range | [0, 10] N each | `real_sim.F_ROTOR_MAX` ✔ |
| Yaw-drag coefficient | c_τ = 0.016 m → max \|M_z\| = 2·10·0.016 = 0.32 N·m | `real_sim.C_TAU` ✔ |
| Rotor lag | first-order, 35 ms nominal (±15 % per rotor per flight) | `real_sim.TAU_MOTOR` ✔ |

## 2.2 Payload

| Quantity | Value |
|---|---|
| Model | rigid point mass attached to the hand at the grasp instant (attached-mass model; no contact, no friction, no separate parcel body) |
| Grasp | instantaneous at t = 5.0 s (`extra_reach.T_GRAB`) ✔; the controller "knows when it closes its gripper" but not the mass |
| Development masses | 0.1, 0.2, 0.3, 0.4, 0.5 kg (`extra_reach.LOADS`) ✔ |
| Addendum K masses | 0.20, 0.25, 0.30, 0.35, 0.40 kg (primary envelope) |
| Addendum J masses | 0.075, 0.175, 0.275, 0.375, 0.475 kg; centred or 5 cm outward parcel |
| Mass-estimation split (J, HJ4) | 0.075–0.525 kg in 0.05 steps (ten masses), four initial priors |
| Off-centre parcels (development) | centred, top, bottom, outward, side 5 cm, side 10 cm, top-side (`grasp_ml_eval_downstream.md`) |

## 2.3 Sensors and estimation

| Signal | Noise (1σ, level 1) | Source |
|---|---|---|
| Attitude (IMU) | 0.5° white + 0.3° constant bias per flight | `analytic_load.NOISE_1X` ✔ |
| Gyro | 0.02 rad/s white + 0.005 rad/s bias | ✔ |
| Accelerometer | 0.3 m/s² white + 0.05 m/s² bias | ✔ |
| Joint encoders | 0.002 rad | ✔ |
| Joint-torque readings | 0.03 N·m white + 0.01 N·m bias; common gain error ~10 % plus 2 % per joint | ✔ / report §3.4 |
| Motion capture position | 1 mm, 100 Hz (every 5 physics steps) | `analytic_load.MOCAP_EVERY` ✔ |
| Estimation | Kalman filter for position/velocity; the controller acts on a **10 ms-old** estimate | `real_sim.DELAY = 0.01` ✔ |

## 2.4 Wind and disturbances

| Model | Value |
|---|---|
| Wind velocity | Ornstein–Uhlenbeck per axis: w_{k+1} = a w_k + σ√(1−a²) ξ_k, a = e^{−Δt/1.5 s}, σ = (1, 1, 0.3) m/s × gust level L |
| Horizontal RMS | 1.38 m/s per unit level: L = 1, 1.5, 2, 2.5, 3 → 1.38, 2.07, 2.76, 3.45, 4.14 m/s |
| Aerodynamic force | F_w = −m diag(0.3, 0.3, 0.1) v_a − ½ ρ CA ‖v_a‖ v_a, v_a = ẋ_b − w, ρ = 1.2 kg/m³, CA = 0.02 m²; applied at the body only (no drag on arm or parcel) |
| Secondary disturbances | constant 0.10 N·m torque; oscillating 0.10 N·m at 0.5–3 Hz; ±10 % motor errors; off-centre parcel; 2 m/s steady crosswind/headwind; doubled sensor noise; +20 ms actuation latency |

## 2.5 Randomized physical properties (drawn per flight, never told to the controller)

Body mass ±1 %, link masses ±5 %, rotor time constants ±15 % (uniform), motor thrust gains ±5 % (σ, clipped ±10 %), yaw-drag coefficient
±10 % (σ), joint-torque reading gain common ±10 % (clipped ±25 %) plus 2 % per joint, thrust-axis offset dz ∈ [−3, +3] cm, sensor biases
(`real_sim.RealLoadEnv.reset`) ✔.

## 2.6 Timing and missions

| Quantity | Value |
|---|---|
| Physics and controller rate | 500 Hz (Δt = 2 ms), MuJoCo 3.16.0 |
| Weighing | regressors at 100 Hz, controller mass update 10 Hz, 1 s window |
| Log rate (scoring) | 100 Hz (every 5 physics steps, `harness.EVERY`) |
| Mission | 20 s: take-off and approach, grasp at 5.0 s, prior until 5.6 s, wrist move 5.6–5.95 s, transport to 20 s |
| Flight height | 1.5 m (`am_env.Z0`) |
| **Line path** (measured from the code ✔) | straight line along x, 0.25 m/s constant after a 2 s smoothstep ramp, 4.75 m in 20 s, altitude 1.5 m |
| **Zigzag path** (measured ✔) | 10-leg 3-D spline (`load_env.ZIGZAG_LEGS`), 13.65 m, mean 0.74 m/s while moving, peak 1.11 m/s, altitude 1.40–2.01 m, stops at 18.5 s |

**Discrepancy recorded:** the LaTeX report (§3.3) says both paths run "at a mean speed of 0.75 m/s". That is true of the zigzag only;
the line runs at 0.25 m/s. Use the values above.

## 2.7 Delivery criterion and the simulator's limitations

- **Delivered** = completed (tilt ≤ 100°, no floor contact, no numerical blow-up), never more than 1 m from the path, and payload
  (hand) acceleration never above 0.5 g sustained for 50 ms (5 consecutive 100 Hz samples; `Code/paper/score.py::delivered`) ✔.
- **No real gripper contact.** The parcel is a point mass welded to the hand at 5.0 s. There is no grasp force, friction, slip, drop or
  collision model, so the simulator cannot lose a parcel. The 0.5 g / 50 ms threshold is a **surrogate for retention**; its exceedance is
  reported as "payload acceleration threshold exceeded", never as observed slipping or dropping.
- No aerodynamics of the arm or parcel; ideal instant grasp; servo model with armature but no backlash; rotor-drag yaw only;
  simulation only (MuJoCo and RotorPy), no hardware experiment.
- Bit-for-bit reproduction needs the archive interpreter (Python 3.14.6, MuJoCo 3.16.0); a different build flips about 10 of 120
  outcomes (report §12 limitations).

<!-- Cups_Y1106 -->
