# Improvements after the validation study

## 1. Delay compensation (Addendum A, pre-registered): fresh seeds 600-619, heavy, strong gusts, 120 flights per cell

### no delay

| Method | Finished [95 % CI] | Ours only / other only | McNemar p (Holm) | Finish-rate gap, ours minus other [95 % CI, seed bootstrap] | Tracking median, paired (41) | Median paired gap, Wilcoxon p (Holm) | Delivered (slip rule) | Time at thrust limit |
|---|---|---|---|---|---|---|---|---|
| ours | 96 of 120 (80 %) [72-86] | - | - | - | 13.8 cm | - | 61 (51 %) | 5.7 % |
| nmpc | 88 of 120 (73 %) [65-80] | 14 / 6 | 0.058 | +7 [+1, +12] | 100.3 cm | +87.7 cm, 2.3e-12 | 75 (62 %) | 0.7 % |
| nf | 59 of 120 (49 %) [40-58] | 41 / 4 | 9.3e-09 | +31 [+22, +38] | 30.9 cm | +15.7 cm, 2.3e-12 | 12 (10 %) | 3.8 % |
| l1 | 62 of 120 (52 %) [43-60] | 36 / 2 | 8.1e-09 | +28 [+20, +38] | 23.9 cm | +9.2 cm, 2.3e-12 | 22 (18 %) | 5.1 % |
| indi | 53 of 120 (44 %) [36-53] | 44 / 1 | 6.5e-12 | +36 [+27, +44] | 29.0 cm | +14.2 cm, 2.3e-12 | 11 (9 %) | 6.9 % |
| pidi | 56 of 120 (47 %) [38-56] | 42 / 2 | 2.3e-10 | +33 [+25, +42] | 35.9 cm | +20.1 cm, 2.3e-12 | 11 (9 %) | 4.2 % |

### 10 ms + predictor

| Method | Finished [95 % CI] | Ours only / other only | McNemar p (Holm) | Finish-rate gap, ours minus other [95 % CI, seed bootstrap] | Tracking median, paired (42) | Median paired gap, Wilcoxon p (Holm) | Delivered (slip rule) | Time at thrust limit |
|---|---|---|---|---|---|---|---|---|
| ours | 97 of 120 (81 %) [73-87] | - | - | - | 14.6 cm | - | 53 (44 %) | 5.6 % |
| nmpc | 98 of 120 (82 %) [74-88] | 11 / 12 | 0.66 | -1 [-6, +4] | 92.2 cm | +78.0 cm, 1.1e-12 | 82 (68 %) | 1.2 % |
| nf | 63 of 120 (52 %) [44-61] | 39 / 5 | 1.4e-07 | +28 [+20, +36] | 29.9 cm | +15.1 cm, 1.1e-12 | 9 (8 %) | 4.9 % |
| l1 | 60 of 120 (50 %) [41-59] | 39 / 2 | 1.6e-09 | +31 [+24, +38] | 24.7 cm | +9.4 cm, 1.1e-12 | 17 (14 %) | 6.0 % |
| indi | 57 of 120 (48 %) [39-56] | 43 / 3 | 1.2e-09 | +33 [+27, +40] | 27.8 cm | +12.6 cm, 1.1e-12 | 9 (8 %) | 7.1 % |
| pidi | 65 of 120 (54 %) [45-63] | 35 / 3 | 1e-07 | +27 [+21, +34] | 33.8 cm | +18.8 cm, 1.1e-12 | 13 (11 %) | 7.2 % |

### 20 ms + predictor

| Method | Finished [95 % CI] | Ours only / other only | McNemar p (Holm) | Finish-rate gap, ours minus other [95 % CI, seed bootstrap] | Tracking median, paired (37) | Median paired gap, Wilcoxon p (Holm) | Delivered (slip rule) | Time at thrust limit |
|---|---|---|---|---|---|---|---|---|
| ours | 98 of 120 (82 %) [74-88] | - | - | - | 16.6 cm | - | 37 (31 %) | 6.0 % |
| nmpc | 97 of 120 (81 %) [73-87] | 11 / 10 | 0.5 | +1 [-6, +8] | 119.2 cm | +102.0 cm, 3.6e-11 | 79 (66 %) | 0.9 % |
| nf | 55 of 120 (46 %) [37-55] | 44 / 1 | 3.4e-12 | +36 [+25, +46] | 32.2 cm | +15.0 cm, 3.6e-11 | 6 (5 %) | 6.6 % |
| l1 | 56 of 120 (47 %) [38-56] | 42 / 0 | 1.1e-12 | +35 [+25, +47] | 26.9 cm | +9.2 cm, 3.6e-11 | 9 (8 %) | 6.7 % |
| indi | 52 of 120 (43 %) [35-52] | 48 / 2 | 3.4e-12 | +38 [+29, +48] | 29.8 cm | +12.0 cm, 3.6e-11 | 8 (7 %) | 6.6 % |
| pidi | 54 of 120 (45 %) [36-54] | 45 / 1 | 2.7e-12 | +37 [+25, +48] | 35.8 cm | +18.2 cm, 3.6e-11 | 6 (5 %) | 7.2 % |

**H4** (Holm over 10): lat10_pred10 nmpc: p = 1; lat10_pred10 nf: p = 2.1e-07; lat10_pred10 l1: p = 2e-09; lat10_pred10 indi: p = 1.4e-09; lat10_pred10 pidi: p = 1.3e-07; lat20_pred20 nmpc: p = 1; lat20_pred20 nf: p = 9.2e-12; lat20_pred20 l1: p = 2.3e-12; lat20_pred20 indi: p = 9.1e-12; lat20_pred20 pidi: p = 6e-12

**H5** (replication of H1, Holm over 5): nmpc: p = 0.058; nf: p = 9.3e-09; l1: p = 8.1e-09; indi: p = 6.5e-12; pidi: p = 2.3e-10

### Completion with and without the predictor (same fresh flights)

| Method | no delay | 10 ms | 10 ms + predictor | 20 ms | 20 ms + predictor |
|---|---|---|---|---|---|
| Ours | 80 % | 34 % | 81 % | 2 % | 82 % |
| NMPC + DOB | 73 % | 78 % | 82 % | 55 % | 81 % |
| Neural-Fly | 49 % | 48 % | 52 % | 32 % | 46 % |
| L1 adaptive | 52 % | 41 % | 50 % | 28 % | 47 % |
| INDI | 44 % | 43 % | 48 % | 25 % | 43 % |
| PID + high integral | 47 % | 52 % | 54 % | 29 % | 45 % |

## 2. Heading integral action (exploratory): the steady-wind failure

Diagnosis: the shared attitude controller holds heading with a PD law only. A steady wind leaves a heading error that grows with the wind (-18 deg at 3 m/s; -57 deg at 5 m/s, then about -146 deg after the pick-up, the arm and parcel on the wrong side) and the drone runs downwind. Integral action on the heading (harness `yaw_ti` = 0.5 s) holds the heading until the pick-up; at 5 m/s the lowest rotor then reaches zero thrust, so yaw authority itself runs out (a vehicle limit, not a wind-rejection one).

| Method | steady 3 m/s, light | + heading integral | steady 5 m/s, light | + heading integral |
|---|---|---|---|---|
| Ours | 40 / 40 | 39 / 40 | 4 / 40 | 14 / 40 |
| NMPC + DOB | 35 / 40 | 34 / 40 | 1 / 40 | 3 / 40 |
| Neural-Fly | 33 / 40 | 39 / 40 | 1 / 40 | 1 / 40 |
| L1 adaptive | 33 / 40 | 40 / 40 | 1 / 40 | 7 / 40 |
| INDI | 36 / 40 | 39 / 40 | 1 / 40 | 2 / 40 |
| PID + high integral | 34 / 40 | 39 / 40 | 1 / 40 | 5 / 40 |

Side effect in the nominal strong gusts (heavy, tuning seeds, 60 flights): Ours 55 -> 57; NMPC + DOB 45 -> 48

Consequence: the steady 3 m/s lead (light parcels) came mostly from the baselines' heading drift; with the heading integral for every method it is a tie.

## 3. Gust envelope re-scored (0.3 kg parcel, development seeds, 40 flights per cell)

| Gusts | Ours | NMPC + DOB | L1 adaptive | INDI |
|---|---|---|---|---|
| x1 (~3.0 m/s) | 100 % (old rule 100 %) | 100 % (old rule 100 %) | 100 % (old rule 100 %) | 100 % (old rule 100 %) |
| x2 (~6.0 m/s) | 98 % (old rule 100 %) | 92 % (old rule 98 %) | 75 % (old rule 98 %) | 82 % (old rule 100 %) |
| x2.5 (~7.5 m/s) | 82 % (old rule 98 %) | 80 % (old rule 90 %) | 60 % (old rule 98 %) | 45 % (old rule 100 %) |
| x3 (~9.0 m/s) | 80 % (old rule 100 %) | 65 % (old rule 80 %) | 40 % (old rule 98 %) | 35 % (old rule 98 %) |

The Nov 21 figure (>= 90 % up to ~7.5 m/s) was scored with the old rule, which counted touching the floor as finishing.

## 4. Confirmatory test vs NMPC + DOB (Addendum B, pre-registered): seeds 700-759, heavy, strong gusts, 360 flights each

| Method | Finished [95 % CI] | Ours only / other only | McNemar p (Holm) | Finish-rate gap, ours minus other [95 % CI, seed bootstrap] | Tracking median, paired (271) | Median paired gap, Wilcoxon p (Holm) | Delivered (slip rule) | Time at thrust limit |
|---|---|---|---|---|---|---|---|---|
| ours | 321 of 360 (89 %) [86-92] | - | - | - | 14.6 cm | - | 184 (51 %) | 5.5 % |
| nmpc | 278 of 360 (77 %) [73-81] | 50 / 7 | 2.1e-09 | +12 [+8, +16] | 114.8 cm | +95.7 cm, 1.7e-46 | 227 (63 %) | 0.7 % |

**H6:** ours-only 50 vs NMPC-only 7, exact McNemar one-sided p = 2.1e-09 (confirmed). Completed within 1 m of the path: ours 79 %, NMPC + DOB 2 %.

## 5. Wind-aware heading (fixes the steady-wind failure), given to every method

Diagnosis: the wind acts on the drone body while the centre of mass sits toward the arm and parcel; flying with the arm downwind is an unstable weathervane, which the rotors' yaw authority cannot hold, so the drone turned round and crashed. The planner (harness `wind_heading`) points the centre-of-mass offset into the observer's mean wind force, plus heading integral action.

### Development seeds 300-319 (exploratory): completed, before -> after

| Condition | Ours | NMPC + DOB | Neural-Fly | L1 adaptive | INDI | PID + high integral |
|---|---|---|---|---|---|---|
| steady 3 m/s, light | 100 -> 100 % | 88 -> 100 % | 80 -> 100 % | 81 -> 100 % | 86 -> 100 % | 82 -> 100 % |
| steady 3 m/s, heavy | 48 -> 100 % | 2 -> 100 % | 1 -> 100 % | 1 -> 100 % | 1 -> 100 % | 1 -> 100 % |
| steady 5 m/s, light | 9 -> 100 % | 2 -> 100 % | 2 -> 100 % | 1 -> 100 % | 2 -> 100 % | 2 -> 100 % |
| steady 5 m/s, heavy | 1 -> 100 % | 0 -> 100 % | 0 -> 100 % | 0 -> 100 % | 0 -> 100 % | 0 -> 100 % |
| strong gusts, heavy | 89 -> 94 % | 74 -> 90 % | 50 -> 68 % | 56 -> 77 % | 55 -> 72 % | 52 -> 74 % |

### Addendum C, fresh seeds 800-819: steady 5 m/s, heavy, every method with the planner

| Method | Finished [95 % CI] | Ours only / other only | McNemar p (Holm) | Finish-rate gap, ours minus other [95 % CI, seed bootstrap] | Tracking median, paired (120) | Median paired gap, Wilcoxon p (Holm) | Delivered (slip rule) | Time at thrust limit |
|---|---|---|---|---|---|---|---|---|
| ours | 120 of 120 (100 %) [97-100] | - | - | - | 17.7 cm | - | 120 (100 %) | 0.0 % |
| nmpc | 120 of 120 (100 %) [97-100] | 0 / 0 | 1 | +0 [+0, +0] | 234.2 cm | +216.4 cm, 4.9e-21 | 120 (100 %) | 0.0 % |
| nf | 120 of 120 (100 %) [97-100] | 0 / 0 | 1 | +0 [+0, +0] | 32.4 cm | +14.5 cm, 4.9e-21 | 116 (97 %) | 0.0 % |
| l1 | 120 of 120 (100 %) [97-100] | 0 / 0 | 1 | +0 [+0, +0] | 33.2 cm | +15.5 cm, 4.9e-21 | 120 (100 %) | 0.0 % |
| indi | 120 of 120 (100 %) [97-100] | 0 / 0 | 1 | +0 [+0, +0] | 33.2 cm | +14.8 cm, 4.9e-21 | 120 (100 %) | 0.0 % |
| pidi | 120 of 120 (100 %) [97-100] | 0 / 0 | 1 | +0 [+0, +0] | 30.3 cm | +12.2 cm, 4.9e-21 | 120 (100 %) | 0.0 % |

### Addendum C, fresh seeds 800-819: strong gusts, heavy, every method with the planner

| Method | Finished [95 % CI] | Ours only / other only | McNemar p (Holm) | Finish-rate gap, ours minus other [95 % CI, seed bootstrap] | Tracking median, paired (68) | Median paired gap, Wilcoxon p (Holm) | Delivered (slip rule) | Time at thrust limit |
|---|---|---|---|---|---|---|---|---|
| ours | 114 of 120 (95 %) [90-98] | - | - | - | 14.5 cm | - | 69 (58 %) | 6.5 % |
| nmpc | 104 of 120 (87 %) [79-92] | 13 / 3 | 0.011 | +8 [+3, +14] | 108.8 cm | +94.8 cm, 1.9e-12 | 87 (72 %) | 1.4 % |
| nf | 81 of 120 (68 %) [59-75] | 33 / 0 | 5.8e-10 | +28 [+20, +36] | 29.7 cm | +14.8 cm, 1.9e-12 | 28 (23 %) | 1.8 % |
| l1 | 103 of 120 (86 %) [78-91] | 12 / 1 | 0.0034 | +9 [+4, +16] | 21.9 cm | +7.9 cm, 1.9e-12 | 59 (49 %) | 3.4 % |
| indi | 85 of 120 (71 %) [62-78] | 29 / 0 | 7.5e-09 | +24 [+18, +32] | 24.6 cm | +9.8 cm, 1.9e-12 | 37 (31 %) | 5.9 % |
| pidi | 89 of 120 (74 %) [66-81] | 27 / 2 | 2.4e-06 | +21 [+13, +28] | 34.2 cm | +19.2 cm, 1.9e-12 | 37 (31 %) | 3.7 % |

**H7** (steady 5 m/s tracking, Holm): nmpc: p = 4.9e-21; nf: p = 4.9e-21; l1: p = 4.9e-21; indi: p = 4.9e-21; pidi: p = 4.9e-21

**H8** (gust completion, Holm): nmpc: p = 0.011; nf: p = 5.8e-10; l1: p = 0.0034; indi: p = 7.5e-09; pidi: p = 2.4e-06

## 6. Parcel delivery: diagnosis and the acceleration limit

Diagnosis: the parcel slips when the gripper's acceleration stays above 0.5 g for 50 ms. Ours exceeds 0.5 g less often than NMPC + DOB (2-4 % vs 5-8 % of the time) but for longer: its tight gust rejection holds large horizontal accelerations, while NMPC + DOB's re-planned commands give brief spikes. Tried and rejected (tuning seeds): wind feed-forward off or low-passed, a clean mass handover at the grasp, a gust-aware folded carrying posture, an on/off slip guard. A horizontal acceleration cap on the total command (harness `acc_cap`) works.

### Development seeds 300-319, heavy, strong gusts, every method with the wind-aware heading

| Setting | Completed | Delivered | Tracking (median, own completed flights) |
|---|---|---|---|
| Ours, cap none | 94 % | 62 % | 14.8 cm |
| Ours, cap 0.40 g | 98 % | 72 % | 15.3 cm |
| Ours, cap 0.35 g | 98 % | 69 % | 15.9 cm |
| Ours, cap 0.30 g | 98 % | 72 % | 19.0 cm |
| Ours, cap 0.25 g | 99 % | 82 % | 29.8 cm |
| Ours, cap 0.20 g | 92 % | 76 % | 50.7 cm |
| NMPC + DOB, no cap | 90 % | 76 % | 111.2 cm |
| NMPC + DOB, cap 0.25 g | 90 % | 76 % | 111.2 cm |
| Neural-Fly, no cap | 68 % | 23 % | 30.7 cm |
| Neural-Fly, cap 0.25 g | 82 % | 36 % | 72.5 cm |
| L1 adaptive, no cap | 77 % | 42 % | 22.6 cm |
| L1 adaptive, cap 0.25 g | 89 % | 75 % | 36.3 cm |
| INDI, no cap | 72 % | 24 % | 26.4 cm |
| INDI, cap 0.25 g | 88 % | 73 % | 41.5 cm |
| PID + high integral, no cap | 74 % | 28 % | 35.7 cm |
| PID + high integral, cap 0.25 g | 59 % | 36 % | 76.5 cm |

### Addendum D, fresh seeds 900-919: ours at 0.25 g vs every baseline at 0.25 g (all with the heading)

| Method | Finished [95 % CI] | Ours only / other only | McNemar p (Holm) | Finish-rate gap, ours minus other [95 % CI, seed bootstrap] | Tracking median, paired (58) | Median paired gap, Wilcoxon p (Holm) | Delivered (slip rule) | Time at thrust limit |
|---|---|---|---|---|---|---|---|---|
| ours | 120 of 120 (100 %) [97-100] | - | - | - | 20.8 cm | - | 89 (74 %) | 5.4 % |
| nmpc | 101 of 120 (84 %) [77-90] | 19 / 0 | 7.6e-06 | +16 [+10, +22] | 92.0 cm | +69.6 cm, 8.8e-11 | 85 (71 %) | 1.7 % |
| nf | 103 of 120 (86 %) [78-91] | 17 / 0 | 2.3e-05 | +14 [+9, +19] | 52.0 cm | +21.8 cm, 1.2e-09 | 38 (32 %) | 0.9 % |
| l1 | 105 of 120 (88 %) [80-92] | 15 / 0 | 6.1e-05 | +12 [+7, +18] | 25.6 cm | +4.6 cm, 0.0019 | 84 (70 %) | 3.1 % |
| indi | 109 of 120 (91 %) [84-95] | 11 / 0 | 0.00049 | +9 [+4, +14] | 30.2 cm | +8.2 cm, 2.8e-05 | 85 (71 %) | 3.5 % |
| pidi | 67 of 120 (56 %) [47-64] | 53 / 0 | 5.6e-16 | +44 [+37, +52] | 62.2 cm | +39.9 cm, 8.8e-11 | 42 (35 %) | 2.0 % |

**H9** (delivered, exact McNemar one-sided, Holm): nmpc: ours-only 25 / other-only 21, p = 0.66; nf: ours-only 57 / other-only 6, p = 4.1e-11; l1: ours-only 16 / other-only 11, p = 0.66; indi: ours-only 20 / other-only 16, p = 0.66; pidi: ours-only 52 / other-only 5, p = 1.3e-10

**H10** (tracking, Wilcoxon one-sided, Holm): nmpc: p = 8.8e-11; nf: p = 1.2e-09; l1: p = 0.0019; indi: p = 2.8e-05; pidi: p = 8.8e-11

Ours at 0.40 g on the same flights: completed 98 %, delivered 67 %, tracking 14.9 cm.

## 7. Learned arm shock absorber (reinforcement learning on top of ours)

A PPO policy (stable-baselines3, 2 x 64 tanh, 22 parallel flights, training seeds 2000-9999 only) runs at 50 Hz after the grasp. It sees only onboard signals (path and velocity error, the wind observer, gravity direction, body rates, joint errors and speeds, a gripper accelerometer, the measured load, the gust level). Version 1 moves the four arm joint targets (+/- 0.3 rad, smoothed at 12 rad/s so the drone controller's arm-reaction feed-forward stays smooth); its reward penalises gripper acceleration, tracking error and arm effort. Version 2 also sets the horizontal acceleration cap (0.15-0.50 g) and its reward targets what drops the parcel: runs of gripper acceleration above 0.45 g and each slip event (50 ms above 0.5 g). Comparison column: arm-only rows against ours at the same fixed cap; learned-cap rows against ours at a fixed 0.40 g (the cap they start from).

### Development seeds 300-319, heavy, strong gusts (120 flights each, same flights for every row)

| Controller | Completed | Delivered | Tracking (median) | Time above 0.5 g | vs ours without RL (RL-only / without-only, p) |
|---|---|---|---|---|---|
| Ours, fixed cap 0.40 g | 98 % | 72 % | 15.3 cm | 1.97 % | |
| Ours, fixed cap 0.35 g | 98 % | 69 % | 15.9 cm | 1.43 % | |
| Ours, fixed cap 0.30 g | 98 % | 72 % | 19.0 cm | 1.00 % | |
| Ours, fixed cap 0.25 g | 99 % | 82 % | 29.8 cm | 0.41 % | |
| Ours + RL arm only, cap 0.25 g (0.2 M steps) | 98 % | 84 % | 29.4 cm | 0.39 % | 7 / 4, p = 0.27 |
| Ours + RL arm only, cap 0.40 g (0.2 M steps) | 98 % | 68 % | 15.1 cm | 2.28 % | 3 / 8, p = 0.97 |
| Ours + RL arm only, cap 0.25 g (0.8 M steps) | 98 % | 83 % | 29.1 cm | 0.51 % | 5 / 3, p = 0.36 |
| Ours + RL arm only, cap 0.40 g (0.8 M steps) | 97 % | 75 % | 15.0 cm | 2.24 % | 8 / 4, p = 0.19 |
| Ours + RL arm only, cap 0.25 g (1.2 M steps) | 98 % | 82 % | 30.7 cm | 0.50 % | 5 / 4, p = 0.5 |
| Ours + RL arm only, cap 0.40 g (1.2 M steps) | 96 % | 70 % | 15.2 cm | 2.73 % | 5 / 7, p = 0.81 |
| Ours + RL arm + learned cap (0.4 M steps) | 98 % | 76 % | 16.9 cm | 0.90 % | 9 / 4, p = 0.13 |
| Ours + RL arm + learned cap (0.8 M steps) | 97 % | 76 % | 16.4 cm | 1.12 % | 10 / 5, p = 0.15 |
| Ours + RL arm + learned cap (1.2 M steps) | 98 % | 78 % | 16.9 cm | 1.05 % | 14 / 7, p = 0.095 |
| Ours + RL arm + learned cap (1.6 M steps) | 97 % | 78 % | 16.5 cm | 1.55 % | 18 / 10, p = 0.092 |
| Ours + RL arm + learned cap (2.0 M steps) | 98 % | 79 % | 16.8 cm | 1.28 % | 17 / 8, p = 0.054 |

### Addendum E, fresh seeds 1000-1019 (120 flights per controller, heavy, strong gusts, all with the wind-aware heading)

| Controller | Completed | Delivered [95 % CI] | Tracking (median, own completed flights) |
|---|---|---|---|
| Ours + RL (arm + learned cap) | 97 % | 64 % [55-72] | 17.4 cm |
| Ours, fixed 0.40 g | 95 % | 62 % [54-71] | 15.3 cm |
| Ours, fixed 0.32 g (policy's mean cap) | 95 % | 67 % [58-74] | 18.0 cm |
| Ours, fixed 0.25 g | 96 % | 73 % [65-80] | 35.2 cm |
| NMPC + DOB, 0.25 g | 88 % | 76 % [67-83] | 112.4 cm |
| Neural-Fly, 0.25 g | 77 % | 36 % [28-45] | 67.0 cm |
| L1 adaptive, 0.25 g | 92 % | 78 % [70-85] | 36.5 cm |
| INDI, 0.25 g | 91 % | 77 % [68-83] | 45.2 cm |
| PID + high integral, 0.25 g | 62 % | 40 % [32-49] | 82.7 cm |

**H11** (primary, delivered, ours + RL vs ours at fixed 0.40 g, exact McNemar one-sided): RL-only 11 / fixed-only 9, p = 0.41.

**H12** (tracking, ours + RL vs ours at fixed 0.25 g, paired Wilcoxon one-sided on 114 shared completed flights): p = 2.3e-14. Delivered against fixed 0.25 g: RL-only 8 / fixed-only 19.

**H13** (secondary, vs each baseline at 0.25 g, Holm over 5): delivered NMPC + DOB: 10 / 24, p = 1; Neural-Fly: 43 / 9, p = 5.1e-06; L1 adaptive: 9 / 26, p = 1; INDI: 12 / 27, p = 1; PID + high integral: 37 / 8, p = 3.1e-05. Tracking: NMPC + DOB: p = 1.5e-18; Neural-Fly: p = 6.5e-16; L1 adaptive: p = 2.4e-15; INDI: p = 2.3e-16; PID + high integral: p = 8e-14.

Reported control, Ours, fixed 0.32 g (policy's mean cap): delivered RL-only 9 / control-only 12 (exact McNemar one-sided p = 0.81); tracking, paired Wilcoxon one-sided on 114 shared completed flights, p = 0.2.

