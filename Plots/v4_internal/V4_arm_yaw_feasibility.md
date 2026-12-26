# Arm-yaw joint as a heading aid: derivation and feasibility (Priority 4)

## Geometry and statics (simulator model)

**Wind model.**
- The simulator applies the wind drag F (horizontal, along the wind) only at the drone body (`real_sim.py:259`, `xfrc_applied` on the
  drone).
- There is no aerodynamic force on the arm or the parcel. In a real vehicle their drag would add a moment; it is not modelled here.

**Yaw moment about the system CoM.** Let r be the horizontal offset of the system CoM from the drone body (arm + parcel; the
payload-aware reach keeps \|r\| ≈ 6 cm). The drag acts at the body, so

    M_z = [(p_body - p_CoM) x F]_z = -(r x F)_z = |r| |F| sin(theta_r - theta_F).

**Equilibria.** M_z = 0 when r is parallel to F.
- With the CoM **upwind** (theta_r = theta_F + pi + delta): M_z = |r||F| sin(pi + delta) = -|r||F| sin(delta) ≈ -|r||F| delta, which
  is restoring. The drone is a weathervane with the body as its tail. (Check in coordinates: F = |F| (1, 0),
  r = L (-cos delta, -sin delta) gives (-r x F)_z = -L |F| sin delta.)
- The downwind equilibrium is unstable.

**Size.** With \|r\| = 0.06 m and \|F\| = 0.6 kg/s x 6-8 m/s ≈ 4 N, the moment reaches 0.24 N m for a 90 deg misalignment.
- Measured (canonical V4, Stage A): 0.06 N m RMS, 90th percentile 0.10-0.11 N m.
- The rotor yaw room left after roll / pitch is a median of 0.10-0.12 N m.

**What V4 does now.** V4's wind-aware heading (Addendum C) turns the **body** so that r points upwind (target heading
= upwind - alpha). Turning the body uses rotor yaw, the scarce resource. The reference moves at up to 45 deg/s following a 1 s low-pass
of the observer force, and in strong wind the CoM ends up 37-62 deg off upwind.

**Arm-yaw alternative.**
- The arm-yaw joint q1 (vertical axis, no range limit in the model, servo 3 N m falling to 0 at 10 rad/s, K = 6 N m/rad, D = 0.15)
  rotates r in the body frame: r(q1) = R_z(q1) r_0.
- Choosing q1* = theta_upwind - psi - alpha_0 points r upwind at any body heading psi, so M_z = 0 without rotor yaw.
- The wind-aware heading is left unchanged. With r already upwind, its target equals the current heading, so it stops demanding body
  yaw.
- This is a geometric reconfiguration that removes the lever arm. It does **not** create a continuous torque: internal motion cannot
  cancel an external torque in steady state, and q1 holds no momentum once it stops.

## Dynamics and limits

- **Reaction on the drone.**
  - Accelerating the arm about q1 needs tau_1 ≈ I_a (q1'' + psi''), with I_a ≈ (m_arm,eff + m) d^2 ≈ (0.15 + 0.5) x 0.25^2 ≈ 0.04 kg m^2
    at 0.5 kg.
  - The body receives -tau_1. With q1'' <= 1 rad/s^2 that is about 0.04 N m, a transient demand on the same rotor yaw.
  - V4's planned momentum feed-forward includes q1 (it uses the full planned arm reference), so the reaction is fed forward. Its size
    is why the profile is rate- and acceleration-limited (0.5 rad/s, 1 rad/s^2).
- **Servo load from translation.** A horizontal body acceleration a acting on the arm and parcel at lever d gives a torque
  (m_a + m) d a ≈ 0.65 x 0.25 x 3 ≈ 0.5 N m about q1 at 0.3 g. That is within 3 N m, but the soft servo (K = 6) deflects about 0.08 rad.
  V4 already has this (1.4 deg RMS q1 error).
- **CoM.** \|r\| is unchanged (same reach). Only its direction in the body frame changes. The rotors are symmetric (+-0.1 m square),
  so roll / pitch capacity is unchanged.
- **Payload acceleration from q1 motion.** Tangential d q1'' ≈ 0.25 m/s^2 (0.03 g); centripetal d q1'^2 ≈ 0.06 m/s^2.
- **Actuator speed.** 0.5 rad/s, far below the 10 rad/s torque-speed limit.
- **Limit used.** \|q1\| <= 90 deg (keeps the arm out of the backward sector; feasibility setting).
- **Arm-yaw servo mode.** It is lightly damped (18-42 rad/s, zeta 0.13-0.29, hover probes), hence the `arm_yaw_d` variant with
  inertia-scaled damping on q1.

## Feasibility experiment

Protocol: `V4_yaw_study_protocol.md` (stop rules fixed before the flights). Results: `yaw_study.json`, summarised below.

<!-- Cups_Y1106 -->

## Result (seeds 305-309, 60 paired missions; `yaw_study.json`): **not feasible, closed by its stop rules**

| | V4 | arm_yaw | arm_yaw + q1 damping |
|---|---|---|---|
| Delivered (light 0.1 / heavy 0.4-0.5) | 49 (16 / 33) | **40 (9 / 31)**, +2 / -11, p 0.02 | 41 (10 / 31) |
| q1 range used | 0 | 61 deg | 62 deg |
| Wind yaw moment about the CoM, RMS | 0.043 N m | 0.042 (p 0.001, tiny) | 0.042 |
| Requested yaw moment, RMS | 0.093 | **0.120** | 0.119 |
| Arm reaction in the yaw feed-forward, RMS | 0.063 | **0.080** | 0.080 |
| Time with the yaw request saturated (median) | 1.9 s | **3.5 s** | 3.2 s |
| Heading error RMS | 19.2 deg | 21.6 | 21.8 |
| Payload acceleration peak (median) | 0.46 g | 0.50 g | 0.50 g |

**Stop rules triggered:**
- light delivery -7;
- the servo flag: in at least one flight q1 tracking error exceeded 20 deg or the servo reached its limit.

**Where the limitation lies.** It is not the servo's static authority: median peak torque was 0.33 of 3 N m. Two things limit it:
- **Control demand.** Moving the arm sideways makes a reaction moment on the drone. The planned feed-forward cancels it with rotor yaw,
  the scarce resource, so the requested yaw rises by 30 % and saturation time almost doubles, while the wind moment barely falls.
- **Geometry.** The CoM offset only reaches upwind after the arm has turned. By then the 1 s low-passed wind has changed again.

The light-parcel losses come from the swinging arm: payload acceleration +0.04 g. Aerodynamic torque on the arm cannot be the issue: the
model has none.

Not taken further.
