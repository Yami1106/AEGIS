# Rapid payload mass estimation from the grasp transient (supervised ML; V4 frozen)

Training: 1400 short missions (seeds 2000-2049; masses 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.55 kg; gusts x1 and x2; both paths). Test: 880 missions on unseen seeds 3000-3009, masses 0.05-0.55 kg in 0.05 steps (0.15, 0.25, 0.35, 0.45 never seen in training) and steady 2 m/s head- and crosswind (wind types never seen in training). Split by whole missions. Inputs: onboard signals from the grasp to h only (arm encoders and speeds, servo torque commands, arm reference, gyro, velocity estimate, gravity direction, thrust and moment commands), minus their mean over the 0.1 s before the grasp. No true mass, true wind or hidden state. The robot runs V4 with the 0.3 kg prior during collection (the deployed rule).

| h after grasp | Estimator | Mean abs. error (g) | 90th pct (g) | Unseen masses (g) | Unseen wind types (g) | 90 % interval coverage |
|---|---|---|---|---|---|---|
| 50 ms | prior 0.3 kg (fixed assumption) | 136 | 250 | 100 | 136 |  |
| 50 ms | analytic weighing (existing), its value at h | 300 | 500 | 300 | 300 |  |
| 50 ms | conventional transient estimate (shoulder torque step, calibrated) | 120 | 234 | 93 | 120 |  |
| 50 ms | conventional vertical dynamics (thrust vs vertical acceleration, batch LS, calibrated) | 33 | 64 | 34 | 32 |  |
| 50 ms | ridge regression | 28 | 58 | 27 | 27 | 91 % |
| 50 ms | small MLP (2 x 64, 5-net bootstrap ensemble) | 32 | 61 | 30 | 31 | 54 % |
| 100 ms | prior 0.3 kg (fixed assumption) | 136 | 250 | 100 | 136 |  |
| 100 ms | analytic weighing (existing), its value at h | 290 | 493 | 292 | 290 |  |
| 100 ms | conventional transient estimate (shoulder torque step, calibrated) | 91 | 190 | 82 | 92 |  |
| 100 ms | conventional vertical dynamics (thrust vs vertical acceleration, batch LS, calibrated) | 24 | 50 | 23 | 23 |  |
| 100 ms | ridge regression | 17 | 36 | 15 | 17 | 95 % |
| 100 ms | small MLP (2 x 64, 5-net bootstrap ensemble) | 21 | 46 | 18 | 21 | 66 % |
| 150 ms | prior 0.3 kg (fixed assumption) | 136 | 250 | 100 | 136 |  |
| 150 ms | analytic weighing (existing), its value at h | 290 | 493 | 292 | 290 |  |
| 150 ms | conventional transient estimate (shoulder torque step, calibrated) | 76 | 160 | 70 | 77 |  |
| 150 ms | conventional vertical dynamics (thrust vs vertical acceleration, batch LS, calibrated) | 20 | 42 | 21 | 19 |  |
| 150 ms | ridge regression | 14 | 27 | 14 | 13 | 95 % |
| 150 ms | small MLP (2 x 64, 5-net bootstrap ensemble) | 19 | 44 | 17 | 18 | 75 % |
| 200 ms | prior 0.3 kg (fixed assumption) | 136 | 250 | 100 | 136 |  |
| 200 ms | analytic weighing (existing), its value at h | 66 | 114 | 62 | 65 |  |
| 200 ms | conventional transient estimate (shoulder torque step, calibrated) | 58 | 122 | 54 | 58 |  |
| 200 ms | conventional vertical dynamics (thrust vs vertical acceleration, batch LS, calibrated) | 18 | 37 | 19 | 16 |  |
| 200 ms | ridge regression | 11 | 22 | 11 | 11 | 96 % |
| 200 ms | small MLP (2 x 64, 5-net bootstrap ensemble) | 18 | 37 | 15 | 17 | 80 % |
| 300 ms | prior 0.3 kg (fixed assumption) | 136 | 250 | 100 | 136 |  |
| 300 ms | analytic weighing (existing), its value at h | 66 | 114 | 62 | 65 |  |
| 300 ms | conventional transient estimate (shoulder torque step, calibrated) | 47 | 97 | 45 | 47 |  |
| 300 ms | conventional vertical dynamics (thrust vs vertical acceleration, batch LS, calibrated) | 16 | 33 | 17 | 15 |  |
| 300 ms | ridge regression | 9 | 19 | 9 | 8 | 95 % |
| 300 ms | small MLP (2 x 64, 5-net bootstrap ensemble) | 19 | 40 | 16 | 18 | 86 % |

Reference: the true-mass oracle has zero error by definition. XGBoost is not installed in this environment (installing it needs approval); ridge and the MLP cover the linear and non-linear cases.
