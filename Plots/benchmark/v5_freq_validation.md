# V5 stage 1: arm natural-frequency validation (development seeds 300-303, wind x1, frozen V4 with a diagnostic log)

Predicted: lowest arm natural frequency from the controller's model with the measured load, fixed-base (Maa^-1 K) and floating-base ((Maa - Mab Mbb^-1 Mba)^-1 K), averaged over 5.3-6.5 s. Measured: damped-sinusoid fit (frequency, decay rate, R^2) of the shoulder and elbow tracking error and of the body pitch rate over 5.05-7.5 s after the grasp. zeta 0.1 = light arm damping (diagnostic only; damped frequency = natural x sqrt(1 - 0.01)); zeta 1 = as flown. Medians over 4 seeds.

| Damping | Load (kg) | Path | Predicted fixed (rad/s) | Predicted floating (rad/s) | Measured shoulder (rad/s; decay /s; R^2) | Measured elbow (rad/s) | Measured body pitch rate (rad/s) |
|---|---|---|---|---|---|---|---|
| 0.1 | 0.1 | line | 11.3 | 14.0 | 4.3; 0.6; 0.52 | 3.6 | 11.2 |
| 0.1 | 0.1 | zigzag | 11.3 | 14.0 | 5.0; 0.4; 0.51 | 4.0 | 7.5 |
| 0.1 | 0.2 | line | 9.7 | 14.0 | 4.8; 1.2; 0.90 | 4.3 | 5.3 |
| 0.1 | 0.2 | zigzag | 9.8 | 14.0 | 4.9; 0.7; 0.87 | 4.9 | 5.1 |
| 0.1 | 0.3 | line | 8.7 | 14.0 | 5.1; 0.8; 0.96 | 5.0 | 5.3 |
| 0.1 | 0.3 | zigzag | 8.7 | 14.0 | 5.0; 0.4; 0.93 | 5.0 | 4.8 |
| 0.1 | 0.4 | line | 7.9 | 14.0 | 4.8; 0.6; 0.96 | 4.8 | 4.6 |
| 0.1 | 0.4 | zigzag | 7.9 | 14.0 | 4.9; 0.6; 0.96 | 4.9 | 4.7 |
| 0.1 | 0.5 | line | 7.3 | 14.0 | 4.9; 0.8; 0.82 | 4.8 | 5.1 |
| 0.1 | 0.5 | zigzag | 7.3 | 14.0 | 4.9; 0.8; 0.90 | 4.8 | 4.4 |
| 1 (as flown) | 0.1 | line | 11.3 | 14.0 | 3.9; 0.6; 0.79 | 3.6 | 6.6 |
| 1 (as flown) | 0.1 | zigzag | 11.3 | 14.0 | 4.5; 0.1; 0.71 | 3.9 | 4.8 |
| 1 (as flown) | 0.2 | line | 9.7 | 14.0 | 4.2; 1.5; 0.95 | 3.6 | 5.3 |
| 1 (as flown) | 0.2 | zigzag | 9.8 | 14.0 | 4.7; 1.1; 0.92 | 4.3 | 5.5 |
| 1 (as flown) | 0.3 | line | 8.7 | 14.0 | 4.4; 1.2; 0.97 | 4.2 | 5.8 |
| 1 (as flown) | 0.3 | zigzag | 8.7 | 14.0 | 4.7; 0.6; 0.95 | 4.7 | 4.8 |
| 1 (as flown) | 0.4 | line | 7.9 | 14.0 | 4.3; 1.0; 0.98 | 4.2 | 4.6 |
| 1 (as flown) | 0.4 | zigzag | 7.9 | 14.0 | 4.5; 1.0; 0.98 | 4.4 | 4.7 |
| 1 (as flown) | 0.5 | line | 7.3 | 14.0 | 4.1; 1.2; 0.97 | 3.8 | 5.7 |
| 1 (as flown) | 0.5 | zigzag | 7.3 | 14.0 | 4.4; 0.8; 0.98 | 4.4 | 4.5 |

Median relative error vs the measured shoulder mode (zeta 0.1, 40 flights): fixed-base 72 %, floating-base 183 %. Rule (protocol): the predictor with the lower median error is used: **fixed-base**.

**Result: not validated.** Neither predictor is within the protocol's 30 % median error. The measured post-grasp oscillation is about 4.5-5 rad/s (about 0.75 Hz) at every load and with the arm damping as flown (zeta 1) as well as light (zeta 0.1): it is not the arm servo mode the predictors describe, but a slower coupled flight-arm motion. As the protocol fixes, stage 1 runs with the better predictor and the schedule is reported as unvalidated. This also corrects the Addendum H interpretation (a 1-3 Hz swing): the dominant reaction is near 0.75 Hz.
<!-- Cups_Y1106 -->
