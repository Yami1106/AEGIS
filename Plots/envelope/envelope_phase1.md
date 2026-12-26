# Operating envelope, Phase 1: existing development results for full frozen V4 vs competitors

Every V4 flight file below was checked automatically against the canonical V4 (`config.json` settings, `V4_PERT`, `prior03_w`); a file that did not match would have stopped the report. Paired tests: exact McNemar (V4 vs competitor); difference V4 - competitor with a cluster bootstrap (cluster = flight seed); Holm across the competitors of each block. Development seeds only. Disclosure: this study was prompted by the 0.3 kg result in E1. 'Exceeded' = completed but payload acceleration above 0.5 g for 50 ms (no grasp contact model). Geometric control has no transport-mission results (general benchmark cells only): not available.

## E1: W1 Stage A missions (seeds 310-314, gusts x2, nominal / persistent torque / oscillating torque / combined; 40 missions per mass)

#### 0.1 kg (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 21 of 40 | 34 | 13 | 18.7 | 8 | - | - | - | - |
| NMPC tracking | 7 of 40 | 29 | 22 | 32.4 | 0 | +16 / -2 | 0.00131 | 0.00131 | +35.0 [+5.0, +62.5] |
| L1 | 3 of 40 | 25 | 22 | 19.6 | 4 | +18 / -0 | 7.63e-06 | 2.29e-05 | +45.0 [+22.5, +67.5] |
| INDI | 3 of 40 | 23 | 20 | 21.3 | 4 | +18 / -0 | 7.63e-06 | 2.29e-05 | +45.0 [+22.5, +67.5] |

#### 0.3 kg (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 39 of 40 | 39 | 0 | 15.4 | 22 | - | - | - | - |
| NMPC tracking | 29 of 40 | 35 | 6 | 33.1 | 5 | +10 / -0 | 0.00195 | 0.00195 | +25.0 [+7.5, +47.5] |
| L1 | 23 of 40 | 28 | 5 | 24.8 | 8 | +16 / -0 | 3.05e-05 | 6.1e-05 | +40.0 [+20.0, +60.0] |
| INDI | 18 of 40 | 25 | 7 | 27.0 | 3 | +21 / -0 | 9.54e-07 | 2.86e-06 | +52.5 [+32.5, +72.5] |

#### 0.5 kg (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 15 of 40 | 22 | 7 | 15.8 | 10 | - | - | - | - |
| NMPC tracking | 10 of 40 | 12 | 2 | 42.5 | 0 | +7 / -2 | 0.18 | 0.18 | +12.5 [+2.5, +22.5] |
| L1 | 2 of 40 | 4 | 2 | 36.3 | 0 | +14 / -1 | 0.000977 | 0.00293 | +32.5 [+15.0, +50.0] |
| INDI | 4 of 40 | 5 | 1 | 30.4 | 1 | +12 / -1 | 0.00342 | 0.00684 | +27.5 [+7.5, +47.5] |

## E2: handling-evaluation missions (seeds 310-319, 7 payload offsets x gusts x1 / x2 / 2 m/s headwind / 2 m/s crosswind; 560 missions per mass)

Competitors here carry V4's mission layer (`prior03_w`): shared-component comparison. Competitor runs exist only at 0.2 kg (and 0.5 kg).

#### 0.2 kg (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 528 of 560 | 553 | 25 | 10.1 | 464 | - | - | - | - |
| L1 + prior03_w | 455 of 560 | 455 | 0 | 17.6 | 161 | +83 / -10 | 1.85e-15 | 1.85e-15 | +13.0 [+8.2, +18.2] |
| INDI + prior03_w | 448 of 560 | 451 | 3 | 18.2 | 143 | +92 / -12 | 1.95e-16 | 3.91e-16 | +14.3 [+9.5, +20.0] |

#### 0.2 kg, wind g1 (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 139 of 140 | 140 | 1 | 8.7 | 126 | - | - | - | - |
| L1 + prior03_w | 126 of 140 | 126 | 0 | 13.3 | 60 | +13 / -0 | 0.000244 | 0.000488 | +9.3 [+5.0, +14.3] |
| INDI + prior03_w | 127 of 140 | 127 | 0 | 14.3 | 56 | +12 / -0 | 0.000488 | 0.000488 | +8.6 [+4.3, +13.6] |

#### 0.2 kg, wind g2 (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 112 of 140 | 133 | 21 | 15.6 | 94 | - | - | - | - |
| L1 + prior03_w | 95 of 140 | 95 | 0 | 20.1 | 27 | +27 / -10 | 0.00763 | 0.00763 | +12.1 [-2.2, +25.0] |
| INDI + prior03_w | 90 of 140 | 92 | 2 | 20.7 | 20 | +34 / -12 | 0.00164 | 0.00328 | +15.7 [-0.7, +31.4] |

#### 0.2 kg, wind head (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 140 of 140 | 140 | 0 | 9.0 | 125 | - | - | - | - |
| L1 + prior03_w | 126 of 140 | 126 | 0 | 17.5 | 41 | +14 / -0 | 0.000122 | 0.000122 | +10.0 [+5.7, +15.0] |
| INDI + prior03_w | 123 of 140 | 124 | 1 | 18.0 | 40 | +17 / -0 | 1.53e-05 | 3.05e-05 | +12.1 [+7.1, +17.9] |

#### 0.2 kg, wind cross (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 137 of 140 | 140 | 3 | 10.0 | 119 | - | - | - | - |
| L1 + prior03_w | 108 of 140 | 108 | 0 | 18.7 | 33 | +29 / -0 | 3.73e-09 | 7.45e-09 | +20.7 [+13.6, +28.6] |
| INDI + prior03_w | 108 of 140 | 108 | 0 | 19.6 | 27 | +29 / -0 | 3.73e-09 | 7.45e-09 | +20.7 [+14.3, +27.9] |

#### 0.3 kg (V4 only, no competitor runs)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 529 of 560 | 554 | 25 | 10.4 | 457 | - | - | - | - |

#### 0.4 kg (V4 only, no competitor runs)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 498 of 560 | 543 | 45 | 10.5 | 412 | - | - | - | - |

#### 0.5 kg (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 446 of 560 | 486 | 40 | 11.7 | 398 | - | - | - | - |
| L1 + prior03_w | 270 of 560 | 276 | 6 | 22.0 | 98 | +182 / -6 | 2.98e-46 | 2.98e-46 | +31.4 [+24.8, +38.4] |
| INDI + prior03_w | 219 of 560 | 233 | 14 | 25.9 | 63 | +229 / -2 | 1.55e-65 | 3.11e-65 | +40.5 [+33.6, +48.2] |

#### 0.5 kg, wind g1 (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 114 of 140 | 120 | 6 | 10.8 | 105 | - | - | - | - |
| L1 + prior03_w | 76 of 140 | 77 | 1 | 21.9 | 20 | +39 / -1 | 7.46e-11 | 7.46e-11 | +27.1 [+19.3, +35.7] |
| INDI + prior03_w | 50 of 140 | 53 | 3 | 26.4 | 11 | +64 / -0 | 1.08e-19 | 2.17e-19 | +45.7 [+35.0, +56.4] |

#### 0.5 kg, wind g2 (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 68 of 140 | 97 | 29 | 17.4 | 49 | - | - | - | - |
| L1 + prior03_w | 24 of 140 | 24 | 0 | 26.3 | 8 | +46 / -2 | 8.36e-12 | 8.36e-12 | +31.4 [+17.9, +43.6] |
| INDI + prior03_w | 20 of 140 | 23 | 3 | 32.1 | 2 | +50 / -2 | 6.12e-13 | 1.22e-12 | +34.3 [+20.7, +47.1] |

#### 0.5 kg, wind head (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 138 of 140 | 139 | 1 | 10.6 | 131 | - | - | - | - |
| L1 + prior03_w | 94 of 140 | 95 | 1 | 21.2 | 42 | +44 / -0 | 1.14e-13 | 1.14e-13 | +31.4 [+22.9, +41.4] |
| INDI + prior03_w | 81 of 140 | 86 | 5 | 24.2 | 32 | +57 / -0 | 1.39e-17 | 2.78e-17 | +40.7 [+28.6, +53.6] |

#### 0.5 kg, wind cross (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 126 of 140 | 130 | 4 | 10.7 | 113 | - | - | - | - |
| L1 + prior03_w | 76 of 140 | 80 | 4 | 21.2 | 28 | +53 / -3 | 8.14e-13 | 8.14e-13 | +35.7 [+25.0, +47.1] |
| INDI + prior03_w | 68 of 140 | 71 | 3 | 24.1 | 18 | +58 / -0 | 6.94e-18 | 1.39e-17 | +41.4 [+30.0, +52.9] |

## E3: damping-factorial missions (seeds 310-319, nominal, gusts x1 and x2; 40 missions per mass)

Complete system = each competitor with its tuned conventional arm damping (Addendum J configuration A); shared damping = with the inertia-scaled damping (configuration B). Full V4 was flown here for this study (120 flights, `envelope/e3`); the factorial's own V4 rows lacked `prior03_w` and are shown as an incomplete-V4 reference only.

#### 0.2 kg (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 38 of 40 | 40 | 2 | 11.3 | 32 | - | - | - | - |
| L1 | 36 of 40 | 36 | 0 | 15.1 | 18 | +3 / -1 | 0.625 | 1 | +5.0 [-5.0, +15.0] |
| INDI | 36 of 40 | 36 | 0 | 15.1 | 17 | +4 / -2 | 0.688 | 1 | +5.0 [-7.5, +17.5] |
| Neural-Fly | 30 of 40 | 30 | 0 | 16.3 | 13 | +9 / -1 | 0.0215 | 0.0859 | +20.0 [+7.5, +32.5] |
| PID + I | 24 of 40 | 24 | 0 | 17.3 | 10 | +15 / -1 | 0.000519 | 0.00259 | +35.0 [+22.5, +45.0] |
| NMPC frozen | 11 of 40 | 11 | 0 | 45.2 | 1 | +27 / -0 | 1.49e-08 | 8.94e-08 | +67.5 [+55.0, +80.0] |
| NMPC tracking (own zeta) | 40 of 40 | 40 | 0 | 25.6 | 13 | +0 / -2 | 0.5 | 1 | -5.0 [-12.5, +0.0] |

#### 0.2 kg (shared damping component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 38 of 40 | 40 | 2 | 11.3 | 32 | - | - | - | - |
| L1 (inertia-scaled damping) | 36 of 40 | 36 | 0 | 15.1 | 18 | +3 / -1 | 0.625 | 1 | +5.0 [-5.0, +15.0] |
| INDI (inertia-scaled damping) | 36 of 40 | 36 | 0 | 15.1 | 17 | +4 / -2 | 0.688 | 1 | +5.0 [-7.5, +17.5] |
| Neural-Fly (inertia-scaled damping) | 30 of 40 | 30 | 0 | 16.3 | 13 | +9 / -1 | 0.0215 | 0.0645 | +20.0 [+7.5, +32.5] |
| PID + I (inertia-scaled damping) | 23 of 40 | 23 | 0 | 16.7 | 10 | +16 / -1 | 0.000275 | 0.0011 | +37.5 [+25.0, +47.5] |
| NMPC frozen (inertia-scaled damping) | 11 of 40 | 11 | 0 | 45.2 | 1 | +27 / -0 | 1.49e-08 | 7.45e-08 | +67.5 [+55.0, +80.0] |

#### 0.2 kg (reference: incomplete V4)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 38 of 40 | 40 | 2 | 11.3 | 32 | - | - | - | - |
| V4 without prior03_w (incomplete; damping factorial, zeta 0.25 inertia-scaled) | 35 of 40 | 39 | 4 | 11.7 | 31 | +3 / -0 | 0.25 | 0.25 | +7.5 [+0.0, +15.0] |

#### 0.2 kg, gusts x1 (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 20 of 20 | 20 | 0 | 8.5 | 18 | - | - | - | - |
| L1 | 20 of 20 | 20 | 0 | 11.3 | 12 | +0 / -0 | 1 | 1 | +0.0 [+0.0, +0.0] |
| INDI | 20 of 20 | 20 | 0 | 12.2 | 13 | +0 / -0 | 1 | 1 | +0.0 [+0.0, +0.0] |
| Neural-Fly | 20 of 20 | 20 | 0 | 13.9 | 13 | +0 / -0 | 1 | 1 | +0.0 [+0.0, +0.0] |
| PID + I | 19 of 20 | 19 | 0 | 16.2 | 9 | +1 / -0 | 1 | 1 | +5.0 [+0.0, +15.0] |
| NMPC frozen | 11 of 20 | 11 | 0 | 45.2 | 1 | +9 / -0 | 0.00391 | 0.0234 | +45.0 [+25.0, +65.0] |
| NMPC tracking (own zeta) | 20 of 20 | 20 | 0 | 19.7 | 9 | +0 / -0 | 1 | 1 | +0.0 [+0.0, +0.0] |

#### 0.2 kg, gusts x2 (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 18 of 20 | 20 | 2 | 15.1 | 14 | - | - | - | - |
| L1 | 16 of 20 | 16 | 0 | 18.6 | 6 | +3 / -1 | 0.625 | 1 | +10.0 [-10.0, +30.0] |
| INDI | 16 of 20 | 16 | 0 | 19.5 | 4 | +4 / -2 | 0.688 | 1 | +10.0 [-15.0, +35.0] |
| Neural-Fly | 10 of 20 | 10 | 0 | 25.7 | 0 | +9 / -1 | 0.0215 | 0.0859 | +40.0 [+15.0, +65.0] |
| PID + I | 5 of 20 | 5 | 0 | 27.4 | 1 | +14 / -1 | 0.000977 | 0.00488 | +65.0 [+40.0, +85.0] |
| NMPC frozen | 0 of 20 | 0 | 0 | nan | 0 | +18 / -0 | 7.63e-06 | 4.58e-05 | +90.0 [+75.0, +100.0] |
| NMPC tracking (own zeta) | 20 of 20 | 20 | 0 | 32.1 | 4 | +0 / -2 | 0.5 | 1 | -10.0 [-25.0, +0.0] |

#### 0.3 kg (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 39 of 40 | 39 | 0 | 11.6 | 31 | - | - | - | - |
| L1 | 34 of 40 | 36 | 2 | 18.4 | 18 | +5 / -0 | 0.0625 | 0.125 | +12.5 [+5.0, +22.5] |
| INDI | 33 of 40 | 35 | 2 | 22.0 | 13 | +6 / -0 | 0.0312 | 0.0938 | +15.0 [+5.0, +25.0] |
| Neural-Fly | 27 of 40 | 27 | 0 | 19.5 | 11 | +12 / -0 | 0.000488 | 0.00195 | +30.0 [+20.0, +40.0] |
| PID + I | 22 of 40 | 23 | 1 | 19.7 | 8 | +17 / -0 | 1.53e-05 | 7.63e-05 | +42.5 [+34.9, +50.0] |
| NMPC frozen | 8 of 40 | 8 | 0 | 53.0 | 1 | +31 / -0 | 9.31e-10 | 5.59e-09 | +77.5 [+65.0, +90.0] |
| NMPC tracking (own zeta) | 38 of 40 | 39 | 1 | 27.8 | 11 | +1 / -0 | 1 | 1 | +2.5 [+0.0, +7.5] |

#### 0.3 kg (shared damping component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 39 of 40 | 39 | 0 | 11.6 | 31 | - | - | - | - |
| L1 (inertia-scaled damping) | 34 of 40 | 36 | 2 | 18.4 | 18 | +5 / -0 | 0.0625 | 0.0625 | +12.5 [+5.0, +22.5] |
| INDI (inertia-scaled damping) | 33 of 40 | 36 | 3 | 20.8 | 14 | +6 / -0 | 0.0312 | 0.0625 | +15.0 [+5.0, +25.0] |
| Neural-Fly (inertia-scaled damping) | 27 of 40 | 27 | 0 | 19.5 | 11 | +12 / -0 | 0.000488 | 0.00146 | +30.0 [+20.0, +40.0] |
| PID + I (inertia-scaled damping) | 22 of 40 | 23 | 1 | 19.3 | 8 | +17 / -0 | 1.53e-05 | 6.1e-05 | +42.5 [+34.9, +50.0] |
| NMPC frozen (inertia-scaled damping) | 7 of 40 | 7 | 0 | 51.8 | 1 | +32 / -0 | 4.66e-10 | 2.33e-09 | +80.0 [+67.5, +92.5] |

#### 0.3 kg (reference: incomplete V4)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 39 of 40 | 39 | 0 | 11.6 | 31 | - | - | - | - |
| V4 without prior03_w (incomplete; damping factorial, zeta 0.25 inertia-scaled) | 34 of 40 | 39 | 5 | 12.3 | 32 | +5 / -0 | 0.0625 | 0.0625 | +12.5 [+2.5, +25.0] |

#### 0.3 kg, gusts x1 (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 20 of 20 | 20 | 0 | 8.3 | 18 | - | - | - | - |
| L1 | 20 of 20 | 20 | 0 | 14.9 | 12 | +0 / -0 | 1 | 1 | +0.0 [+0.0, +0.0] |
| INDI | 19 of 20 | 19 | 0 | 16.5 | 10 | +1 / -0 | 1 | 1 | +5.0 [+0.0, +15.0] |
| Neural-Fly | 20 of 20 | 20 | 0 | 17.5 | 9 | +0 / -0 | 1 | 1 | +0.0 [+0.0, +0.0] |
| PID + I | 20 of 20 | 20 | 0 | 18.8 | 7 | +0 / -0 | 1 | 1 | +0.0 [+0.0, +0.0] |
| NMPC frozen | 7 of 20 | 7 | 0 | 52.1 | 1 | +13 / -0 | 0.000244 | 0.00146 | +65.0 [+45.0, +85.0] |
| NMPC tracking (own zeta) | 20 of 20 | 20 | 0 | 23.3 | 9 | +0 / -0 | 1 | 1 | +0.0 [+0.0, +0.0] |

#### 0.3 kg, gusts x2 (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 19 of 20 | 19 | 0 | 14.7 | 13 | - | - | - | - |
| L1 | 14 of 20 | 16 | 2 | 23.2 | 6 | +5 / -0 | 0.0625 | 0.188 | +25.0 [+10.0, +45.0] |
| INDI | 14 of 20 | 16 | 2 | 27.1 | 3 | +5 / -0 | 0.0625 | 0.188 | +25.0 [+10.0, +45.0] |
| Neural-Fly | 7 of 20 | 7 | 0 | 31.3 | 2 | +12 / -0 | 0.000488 | 0.00195 | +60.0 [+40.0, +80.0] |
| PID + I | 2 of 20 | 3 | 1 | 30.3 | 1 | +17 / -0 | 1.53e-05 | 7.63e-05 | +85.0 [+69.9, +100.0] |
| NMPC frozen | 1 of 20 | 1 | 0 | 53.9 | 0 | +18 / -0 | 7.63e-06 | 4.58e-05 | +90.0 [+75.0, +100.0] |
| NMPC tracking (own zeta) | 18 of 20 | 19 | 1 | 32.7 | 2 | +1 / -0 | 1 | 1 | +5.0 [+0.0, +15.0] |

#### 0.4 kg (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 38 of 40 | 39 | 1 | 11.9 | 26 | - | - | - | - |
| L1 | 25 of 40 | 27 | 2 | 15.7 | 12 | +13 / -0 | 0.000244 | 0.000977 | +32.5 [+20.0, +45.0] |
| INDI | 27 of 40 | 27 | 0 | 20.2 | 12 | +11 / -0 | 0.000977 | 0.00293 | +27.5 [+17.5, +37.5] |
| Neural-Fly | 25 of 40 | 26 | 1 | 18.7 | 5 | +14 / -1 | 0.000977 | 0.00293 | +32.5 [+17.5, +47.5] |
| PID + I | 22 of 40 | 22 | 0 | 18.5 | 7 | +16 / -0 | 3.05e-05 | 0.000153 | +40.0 [+27.5, +50.0] |
| NMPC frozen | 8 of 40 | 8 | 0 | 47.4 | 0 | +30 / -0 | 1.86e-09 | 1.12e-08 | +75.0 [+60.0, +87.5] |
| NMPC tracking (own zeta) | 32 of 40 | 35 | 3 | 30.8 | 5 | +7 / -1 | 0.0703 | 0.0703 | +15.0 [+2.5, +27.5] |

#### 0.4 kg (shared damping component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 38 of 40 | 39 | 1 | 11.9 | 26 | - | - | - | - |
| L1 (inertia-scaled damping) | 26 of 40 | 27 | 1 | 15.7 | 12 | +12 / -0 | 0.000488 | 0.00146 | +30.0 [+17.5, +42.5] |
| INDI (inertia-scaled damping) | 29 of 40 | 29 | 0 | 19.1 | 12 | +9 / -0 | 0.00391 | 0.00391 | +22.5 [+12.5, +32.5] |
| Neural-Fly (inertia-scaled damping) | 25 of 40 | 26 | 1 | 18.6 | 6 | +14 / -1 | 0.000977 | 0.00195 | +32.5 [+17.5, +47.5] |
| PID + I (inertia-scaled damping) | 23 of 40 | 23 | 0 | 18.5 | 7 | +16 / -1 | 0.000275 | 0.0011 | +37.5 [+22.5, +50.0] |
| NMPC frozen (inertia-scaled damping) | 8 of 40 | 8 | 0 | 47.5 | 0 | +30 / -0 | 1.86e-09 | 9.31e-09 | +75.0 [+60.0, +87.5] |

#### 0.4 kg (reference: incomplete V4)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 38 of 40 | 39 | 1 | 11.9 | 26 | - | - | - | - |
| V4 without prior03_w (incomplete; damping factorial, zeta 0.25 inertia-scaled) | 31 of 40 | 40 | 9 | 12.2 | 26 | +7 / -0 | 0.0156 | 0.0156 | +17.5 [+7.5, +30.0] |

#### 0.4 kg, gusts x1 (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 20 of 20 | 20 | 0 | 8.1 | 17 | - | - | - | - |
| L1 | 19 of 20 | 20 | 1 | 15.4 | 10 | +1 / -0 | 1 | 1 | +5.0 [+0.0, +15.0] |
| INDI | 19 of 20 | 19 | 0 | 16.8 | 9 | +1 / -0 | 1 | 1 | +5.0 [+0.0, +15.0] |
| Neural-Fly | 18 of 20 | 19 | 1 | 16.2 | 5 | +2 / -0 | 0.5 | 1 | +10.0 [+0.0, +25.0] |
| PID + I | 19 of 20 | 19 | 0 | 18.2 | 5 | +1 / -0 | 1 | 1 | +5.0 [+0.0, +15.0] |
| NMPC frozen | 8 of 20 | 8 | 0 | 47.4 | 0 | +12 / -0 | 0.000488 | 0.00293 | +60.0 [+40.0, +80.0] |
| NMPC tracking (own zeta) | 20 of 20 | 20 | 0 | 22.8 | 4 | +0 / -0 | 1 | 1 | +0.0 [+0.0, +0.0] |

#### 0.4 kg, gusts x2 (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 18 of 20 | 19 | 1 | 15.3 | 9 | - | - | - | - |
| L1 | 6 of 20 | 7 | 1 | 21.8 | 2 | +12 / -0 | 0.000488 | 0.00195 | +60.0 [+40.0, +80.0] |
| INDI | 8 of 20 | 8 | 0 | 29.6 | 3 | +10 / -0 | 0.00195 | 0.00586 | +50.0 [+30.0, +70.0] |
| Neural-Fly | 7 of 20 | 7 | 0 | 28.2 | 0 | +12 / -1 | 0.00342 | 0.00684 | +55.0 [+30.0, +80.0] |
| PID + I | 3 of 20 | 3 | 0 | 38.0 | 2 | +15 / -0 | 6.1e-05 | 0.000305 | +75.0 [+55.0, +90.0] |
| NMPC frozen | 0 of 20 | 0 | 0 | nan | 0 | +18 / -0 | 7.63e-06 | 4.58e-05 | +90.0 [+75.0, +100.0] |
| NMPC tracking (own zeta) | 12 of 20 | 15 | 3 | 37.3 | 1 | +7 / -1 | 0.0703 | 0.0703 | +30.0 [+5.0, +55.0] |

<!-- Cups_Y1106 -->
