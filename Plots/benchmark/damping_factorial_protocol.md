# Damping factorial: protocol, fixed before any tuning flight (Nov 28 2026)

**Question.** What does our inertia-scaled adaptive arm damping add to each controller, compared with properly tuned conventional arm PD damping?

This is a complete-system comparison. The earlier comparisons gave every controller our damping, which isolated the flight controllers. This one isolates the damping.

## Two damping families

Both apply to the shoulder, elbow and wrist servos. The yaw servo is unchanged.

- **Conventional:** constant damping, `D_j = max(D_j0, 2 ζ sqrt(K_j I_j,ref))`.
  - `I_j,ref` is the joint inertia from the controller's model at the payload-aware carrying pose for the design-midpoint load (0.3 kg). It is computed once, before the flight.
  - Because ζ scales every joint together, this is a one-parameter family of constant PD dampers.
  - Code: `harness._conv_damping`, pert `damping_conv`.
- **Inertia-scaled (ours):** `D_j = max(D_j0, 2 ζ sqrt(K_j I_j(q, m̂)))`.
  - `I_j` is recomputed every control step from the current pose and the measured payload mass.
  - Code: `armature_damping.ArmDampEnv`.

## Held identical across both families

- Servo stiffness `K_j`
- Damping floor `D_j0`
- Armature: 0.005 kg m²
- Robot geometry
- Actuator and torque limits
- Sensors
- Disturbances
- Failure rule: the current one, i.e. no crash, no floor contact, never more than 1 m from the path
- Delivery rule: also no 0.5 g gripper load for 50 ms

## Controllers

| Label | Setup |
|---|---|
| V4 | ours, frozen |
| Neural-Fly | baseline |
| L1 | baseline |
| INDI | baseline |
| PID + I | baseline |
| NMPC + DOB | baseline |

- Every controller's own settings stay frozen at `Code/paper/config.json`.
- The baselines get their fair setting from Addenda C and D: wind-aware heading, heading integral, 0.25 g cap.
- V4 keeps its frozen settings.

## Tuning (equal budget)

- **Grid:** each controller × each family, ζ ∈ {0.25, 0.5, 0.8, 1.2, 2.0, 3.0}.
- **Seeds:** 300-309.
- **Mission:** both paths × all five loads (0.1-0.5 kg) × gusts ×1 and ×2. That is 200 missions per setting and 14,400 flights in total.
- **Selection rule, per controller and family:**
  1. Most parcels delivered.
  2. Tie: most flights completed.
  3. Still tied: lowest median tracking RMS over completed flights.
  4. Still tied: the smaller ζ.
- **Output:** the choice is written to `Plots/benchmark/damping_factorial_setting.json`.

## Protocol check

- Seeds 310-319, at the chosen settings, 200 missions per cell.
- Used only to check the pipeline and to size the test. No setting changes after this step.

## Test (to be pre-registered as Addendum I before it is flown)

- Fresh seeds 1400-1439, 800 missions per cell.

## Reported per controller (our damping minus conventional)

- Flight completion
- Tracking: median RMS over completed flights
- Parcel delivery
- Rotor saturation: share of time after the grasp that a rotor is at its limit

## Rules

- Every result is reported, including unfavourable ones.
- Earlier results are kept.
<!-- Cups_Y1106 -->
