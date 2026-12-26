# Addendum J analysis: J test (seeds 1600-1619, 4000-4009)

## Primary: HJ1 / HJ1b (Holm over two)

| | Comparator | V4 wins / comparator wins | one-sided sign-flip p (seed clusters) | Holm p | V4 - comparator pp [95 % seed-cluster t CI] | Supported | Meaningful (>= 5 pp) | Suppl.: exact McNemar p |
|---|---|---|---|---|---|---|---|---|
| HJ1 | NMPC tracking (A) | +120 / -55 | 0.00193 | 0.00386 | +8.1 [+2.8, +13.4] | yes | yes | 4.98e-07 |
| HJ1b | NMPC tracking (B) | +71 / -76 | 0.615 | 0.615 | -0.6 [-5.9, +4.6] | no | no | 0.69 |

## HJ1c: V4 vs each other baseline (A), Holm over four

| Baseline | V4 wins / baseline wins | p | Holm p | pp [95 % CI] | Holds |
|---|---|---|---|---|---|
| INDI (A) | +205 / -46 | 5.72e-06 | 1.14e-05 | +19.9 [+13.3, +26.4] | yes |
| L1 (A) | +196 / -41 | 9.54e-07 | 3.81e-06 | +19.4 [+15.0, +23.8] | yes |
| Neural-Fly (A) | +198 / -47 | 1.62e-05 | 1.62e-05 | +18.9 [+12.1, +25.6] | yes |
| PID + I (A) | +326 / -25 | 9.54e-07 | 3.81e-06 | +37.6 [+31.2, +44.1] | yes |

## HJ3: shared component (B) vs complete system (A), two-sided, Holm over five

| Baseline | B wins / A wins | p | Holm p | B - A pp [95 % CI] | Significant |
|---|---|---|---|---|---|
| NMPC | +74 / -4 | 3.05e-05 | 0.000153 | +8.8 [+5.5, +12.0] | yes |
| INDI | +35 / -2 | 0.00293 | 0.0117 | +4.1 [+1.5, +6.8] | yes |
| L1 | +2 / -3 | 1 | 1 | -0.1 [-0.9, +0.7] | no |
| NF | +0 / -6 | 0.25 | 0.5 | -0.8 [-1.6, +0.1] | no |
| PIDI | +25 / -9 | 0.0391 | 0.117 | +2.0 [+0.2, +3.8] | no |

## HJ4: residual ridge vs physics mass estimate, Holm over two

| Horizon | Missions (seeds) | Ridge MAE (g) | Physics MAE (g) | Ridge - physics (g) [95 % seed-cluster CI] | one-sided p | Holm p | Holds |
|---|---|---|---|---|---|---|---|
| 50ms | 3200 (10) | 30.3 | 95.4 | -65.2 [-70.9, -59.5] | 0.0010 | 0.0020 | yes |
| 100ms | 3200 (10) | 22.3 | 63.3 | -41.0 [-44.8, -37.1] | 0.0010 | 0.0020 | yes |

## Reported only: secondary metrics per configuration

RMSE (cm): over each configuration's own completed missions (selection-biased), failure-inclusive median (a failed mission ranks worst), and up to failure over all missions.

| Configuration | Delivered | Completed | Threshold exceeded | Path end | RMSE completed | RMSE failure-incl. | RMSE to failure | Rotor sat. (%) | Energy | Duration (s) | Grasp peak error (cm) | Grasp peak acc. (g) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| V4 (canonical) | 609 of 800 | 719 | 110 | 565 | 12.7 | 13.4 | 13.4 | 1.77 | 780 | 19.31 | 17.5 | 11.29 |
| NMPC tracking (A) | 544 of 800 | 650 | 106 | 83 | 32.1 | 34.4 | 33.8 | 0.94 | 771 | 19.20 | 34.3 | 11.24 |
| NMPC tracking (B) | 614 of 800 | 654 | 40 | 89 | 32.1 | 34.4 | 33.7 | 0.73 | 771 | 19.22 | 34.2 | 11.21 |
| INDI (A) | 450 of 800 | 472 | 22 | 166 | 24.1 | 32.1 | 27.8 | 0.66 | 765 | 19.49 | 25.6 | 11.25 |
| INDI (B) | 483 of 800 | 492 | 9 | 168 | 23.8 | 30.6 | 27.3 | 0.64 | 769 | 19.49 | 25.4 | 11.25 |
| L1 (A) | 454 of 800 | 483 | 29 | 204 | 22.3 | 28.7 | 26.3 | 0.62 | 769 | 19.47 | 25.0 | 11.30 |
| L1 (B) | 453 of 800 | 483 | 30 | 202 | 22.1 | 28.7 | 26.3 | 0.61 | 769 | 19.47 | 25.0 | 11.32 |
| Neural-Fly (A) | 458 of 800 | 473 | 15 | 169 | 25.1 | 34.2 | 29.5 | 0.71 | 766 | 19.40 | 27.4 | 11.22 |
| Neural-Fly (B) | 452 of 800 | 471 | 19 | 167 | 25.0 | 34.1 | 29.5 | 0.69 | 765 | 19.40 | 27.4 | 11.22 |
| PID + I (A) | 308 of 800 | 334 | 26 | 137 | 26.8 | failed | 33.8 | 0.93 | 770 | 19.46 | 35.0 | 11.22 |
| PID + I (B) | 324 of 800 | 340 | 16 | 144 | 26.5 | failed | 33.8 | 0.99 | 770 | 19.44 | 35.0 | 11.22 |

Paired RMSE on missions both completed (median of comparator - V4, cm): NMPC tracking (A) +19.4 (n 638); NMPC tracking (B) +19.2 (n 638); INDI (A) +12.4 (n 470); INDI (B) +11.9 (n 490); L1 (A) +10.8 (n 483); L1 (B) +10.8 (n 483); Neural-Fly (A) +13.5 (n 471); Neural-Fly (B) +13.5 (n 469); PID + I (A) +16.5 (n 334); PID + I (B) +15.9 (n 339)

## Reported only: delivered per parcel mass

| Mass (kg) | n | V4 (canonical) | NMPC tracking (A) | NMPC tracking (B) | INDI (A) | INDI (B) | L1 (A) | L1 (B) | Neural-Fly (A) | Neural-Fly (B) | PID + I (A) | PID + I (B) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.075 | 160 | 108 | 100 | 132 | 92 | 92 | 83 | 82 | 90 | 88 | 55 | 64 |
| 0.175 | 160 | 134 | 144 | 150 | 131 | 138 | 126 | 126 | 126 | 126 | 81 | 80 |
| 0.275 | 160 | 125 | 120 | 134 | 107 | 116 | 115 | 115 | 111 | 111 | 89 | 87 |
| 0.375 | 160 | 130 | 100 | 114 | 80 | 89 | 84 | 84 | 86 | 86 | 45 | 54 |
| 0.475 | 160 | 112 | 80 | 84 | 40 | 48 | 46 | 46 | 45 | 41 | 38 | 39 |

## Reported only: disturbance and sensor subsets (delivered of n)

| Condition | V4 (canonical) | L1 (A) | INDI (A) |
|---|---|---|---|
| torque_const | 127 of 200 | 56 of 200 | 52 of 200 |
| torque_osc | 110 of 200 | 64 of 200 | 62 of 200 |
| motor10 | 130 of 200 | 86 of 200 | 80 of 200 |
| combined | 116 of 200 | 67 of 200 | 62 of 200 |
| noise2 | 121 of 200 | 75 of 200 | 66 of 200 |
| lat20 | 0 of 200 | 0 of 200 | 0 of 200 |

AdaptiveQuadBench seed 2026: see summary_s2026.json

<!-- Cups_Y1106 -->
