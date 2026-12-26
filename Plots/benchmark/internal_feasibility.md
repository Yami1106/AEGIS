# Parcel with a moving internal mass: feasibility before RL (development seeds 310-319)

V4 frozen. 80 missions per method: both paths x parcels 0.3 and 0.5 kg x gusts x1 and x2 x 10 seeds; per mission the contents are drawn: moving share 0.3-0.6 of the parcel, natural frequency 1.5-4.0 Hz, damping ratio 0.03-0.2, walls at +-3 cm. Intact = no wall impact faster than 0.2 m/s.

## Can the contents' motion be inferred from onboard sensors?

Linear estimator on a 0.2 s window of arm encoder errors, encoder speeds, gyro and gripper accelerometer; fitted on training seeds 2000-2019, scored on the development flights (level carrying):

| | x (in-plane) | y (sideways) | x speed | y speed |
|---|---|---|---|---|
| R^2 | 0.41 | 0.21 | 0.26 | 0.29 |
| RMS error / RMS signal | 0.4 / 0.5 cm | 0.3 / 0.3 cm | 2.8 / 3.3 cm/s | 1.8 / 2.1 cm/s |

## Methods

| Method | Delivered | Intact | Delivered and intact | Wall impacts per mission | Fastest impact, median (m/s) | Contents displacement RMS, median (cm) | Time at a wall | Tracking median (cm) |
|---|---|---|---|---|---|---|---|---|
| rigid parcel, same mass (reference: no internal dynamics) | 67 | 80 | **67** of 80 | 0.0 | nan | nan | nan % | 12.3 |
| V4's carrying pose (box tilts with the arm) | 65 | 71 | **59** of 80 | 0.1 | 0.00 | 1.7 | 28 % | 12.1 |
| fixed configuration: box kept level | 65 | 78 | **65** of 80 | 0.0 | 0.00 | 0.3 | 0 % | 12.0 |
| level + ZVD input shaping at 2.45 Hz (conventional) | 66 | 78 | **66** of 80 | 0.0 | 0.00 | 0.3 | 0 % | 12.2 |
| level + active damping told the true contents state, kd 3 (reference) | 67 | 78 | **67** of 80 | 0.0 | 0.00 | 0.3 | 0 % | 11.9 |
| level + active damping told the true contents state, kd 6 (reference) | 66 | 78 | **66** of 80 | 0.0 | 0.00 | 0.3 | 0 % | 11.9 |
| level + active damping told the true contents state, kd 12 (reference) | 65 | 78 | **65** of 80 | 0.0 | 0.00 | 0.3 | 0 % | 11.7 |
| weakly damped contents (0.005-0.03): V4's carrying pose | 59 | 63 | **47** of 80 | 0.2 | 0.00 | 1.7 | 28 % | 12.1 |
| weakly damped: box kept level | 61 | 70 | **54** of 80 | 0.2 | 0.00 | 0.4 | 0 % | 12.0 |
| weakly damped: level + ZVD input shaping | 66 | 71 | **60** of 80 | 0.2 | 0.00 | 0.4 | 0 % | 12.1 |
| weakly damped: level + active damping told the true state | 62 | 72 | **57** of 80 | 0.1 | 0.00 | 0.4 | 0 % | 11.9 |

Delivered and intact by condition:

| Condition | rigid | tilted | level | zvd | or_kd3 | or_kd6 | or_kd12 | tilted_ld | level_ld | zvd_ld | or_kd6_ld |
|---|---|---|---|---|---|---|---|---|---|---|---|
| gusts x1 | 37 | 32 | 37 | 37 | 37 | 37 | 37 | 27 | 31 | 34 | 31 |
| gusts x2 | 30 | 27 | 28 | 29 | 30 | 29 | 28 | 20 | 23 | 26 | 26 |
| line | 38 | 36 | 37 | 36 | 38 | 38 | 38 | 29 | 32 | 31 | 34 |
| zigzag | 29 | 23 | 28 | 30 | 29 | 28 | 27 | 18 | 22 | 29 | 23 |
| 0.3 kg | 38 | 34 | 39 | 39 | 39 | 39 | 38 | 30 | 35 | 38 | 36 |
| 0.5 kg | 29 | 25 | 26 | 27 | 28 | 27 | 27 | 17 | 19 | 22 | 21 |

Level carrying, by contents frequency (delivered and intact / missions):

| Natural frequency | rigid | tilted | level | zvd | or_kd3 | or_kd6 | or_kd12 | tilted_ld | level_ld | zvd_ld | or_kd6_ld |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1.5-2.0 Hz | 11/14 | 6/14 | 11/14 | 11/14 | 11/14 | 11/14 | 10/14 | 0/14 | 6/14 | 7/14 | 7/14 |
| 2.0-2.5 Hz | 14/14 | 10/14 | 11/14 | 14/14 | 11/14 | 11/14 | 11/14 | 10/14 | 8/14 | 12/14 | 9/14 |
| 2.5-3.0 Hz | 13/16 | 14/16 | 12/16 | 13/16 | 13/16 | 13/16 | 13/16 | 12/16 | 11/16 | 13/16 | 12/16 |
| 3.0-4.0 Hz | 29/36 | 29/36 | 31/36 | 28/36 | 32/36 | 31/36 | 31/36 | 25/36 | 29/36 | 28/36 | 29/36 |

## Do learned sequential decisions have room here? (split-half seeds, as in the earlier feasibility studies)

| Regime | Best single method | One fixed method, chosen on the other half | One method per contents frequency, chosen on the other half (the robot does not know the frequency: an upper bound) | Best method per mission in hindsight | Rigid parcel (no internal dynamics) |
|---|---|---|---|---|---|
| Contents damping 0.03-0.2 (chosen before flying) | 67 (active damping told the true state) | 65 | 66 | 71 | 67 |
| Weakly damped 0.005-0.03 (sensitivity, added after) | 60 (ZVD input shaping) | 60 | 55 | 67 | 67 |

## Conclusions

1. **Internal dynamics matter only when the box is tilted, or when the contents are very weakly damped.** With the regime chosen before
   flying, keeping the box level (a fixed configuration) leaves 65 of 80 delivered and intact against 67 for a rigid parcel.
   V4's tilted pose gives 59: the contents rest against a wall 28 % of the time.
2. **More information about the contents does not help with the arm's actions.** Active damping told the true contents state (wrist
   tilt and arm yaw) matches level carrying in the main regime (65-67). In the weakly damped regime it gives 57, below ZVD input
   shaping (60).
3. **The contents' motion is hard to infer from onboard sensors.** A linear estimator on 0.2 s of encoders, gyro and gripper
   accelerometer reaches R^2 0.2-0.4. The motion is small (0.3-0.4 cm RMS) against the sensor noise.
4. **Choosing per condition does not beat one fixed method.** The only gap left is the weakly damped regime. There, conventional
   input shaping closes half of it (54 -> 60, +10/-4, p = 0.18), and the hindsight ceiling of 67 is inflated by luck.
5. **Decision (rule fixed by the user before the study): there is no meaningful opportunity for learned sequential decisions in this
   setting, so no RL policy was trained.** This is reported as a negative result.

**Note on a bug found and fixed.** In the first run, the massless contents placeholder drifted to a wall before the grasp in 75 % of
flights. When the spring switched on at the grasp, the contents snapped across the box, so every failure appeared to happen at the
grasp. The contents now start at rest in the centre, and all flights were re-flown. Only the re-flown results are reported.
<!-- Cups_Y1106 -->
