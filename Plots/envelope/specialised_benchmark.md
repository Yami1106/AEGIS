# Fair specialised benchmark: full frozen V4 vs application-tuned competitors (development seeds 350-354)

Competitors tuned for 0.2-0.4 kg transport in strong gusts with V4's own tuning budget (`specialised_tuning.md`); V4 not retuned. 200 missions per configuration: line and zigzag x 0.20-0.40 kg x gust levels x1.5 / x2 / x2.5 / x3 (horizontal gust RMS about 2.1 / 2.8 / 3.4 / 4.1 m/s). Disclosure: the application was chosen after seeing development results.

| Configuration | Delivered (of 200) | x1.5 | x2 | x2.5 | x3 | 0.2 kg | 0.25 kg | 0.3 kg | 0.35 kg | 0.4 kg | Completed | Exceeded | RMSE (cm) | Path end | Sat. (%) | Energy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| V4 | 142 | 48 | 45 | 30 | 19 | 31 | 29 | 30 | 27 | 25 | 178 | 36 | 16.2 | 81 | 1.49 | 802 |
| NMPC + DOB (tuned) | 114 | 42 | 35 | 29 | 8 | 30 | 28 | 24 | 18 | 14 | 160 | 46 | 27.3 | 36 | 1.01 | 800 |
| NMPC + DOB (tuned) + prior03_w | 128 | 45 | 41 | 29 | 13 | 33 | 30 | 27 | 21 | 17 | 166 | 38 | 27.1 | 36 | 0.62 | 794 |
| INDI (tuned) | 105 | 42 | 29 | 22 | 12 | 31 | 29 | 14 | 19 | 12 | 121 | 16 | 23.0 | 34 | 0.91 | 793 |
| INDI (tuned) + prior03_w | 106 | 44 | 30 | 22 | 10 | 28 | 27 | 22 | 18 | 11 | 131 | 25 | 23.2 | 39 | 0.61 | 782 |
| L1 (tuned) | 118 | 45 | 37 | 20 | 16 | 30 | 30 | 20 | 20 | 18 | 154 | 36 | 21.5 | 52 | 0.88 | 797 |
| L1 (tuned) + prior03_w | 126 | 43 | 35 | 28 | 20 | 32 | 30 | 24 | 20 | 20 | 159 | 33 | 21.5 | 57 | 0.69 | 791 |
| Neural-Fly (tuned) | 101 | 41 | 34 | 18 | 8 | 28 | 26 | 14 | 19 | 14 | 137 | 36 | 23.5 | 34 | 1.09 | 794 |
| Neural-Fly (tuned) + prior03_w | 97 | 44 | 30 | 22 | 1 | 21 | 23 | 18 | 19 | 16 | 145 | 48 | 22.0 | 38 | 0.75 | 787 |
| PID + I (tuned) | 87 | 38 | 32 | 14 | 3 | 24 | 20 | 16 | 16 | 11 | 128 | 41 | 28.9 | 24 | 1.47 | 796 |
| PID + I (tuned) + prior03_w | 91 | 40 | 31 | 16 | 4 | 22 | 23 | 20 | 14 | 12 | 137 | 46 | 30.3 | 26 | 1.07 | 790 |

## Paired comparisons (pooled)

#### all missions (complete system, tuned)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 142 of 200 | 178 | 36 | 16.2 | 81 | - | - | - | - |
| NMPC + DOB (tuned) | 114 of 200 | 160 | 46 | 27.3 | 36 | +43 / -15 | 0.000307 | 0.000614 | +14.0 [+1.1, +26.9] |
| INDI (tuned) | 105 of 200 | 121 | 16 | 23.0 | 34 | +52 / -15 | 6.46e-06 | 1.94e-05 | +18.5 [+6.7, +31.0] |
| L1 (tuned) | 118 of 200 | 154 | 36 | 21.5 | 52 | +35 / -11 | 0.000536 | 0.000614 | +12.0 [+2.5, +22.4] |
| Neural-Fly (tuned) | 101 of 200 | 137 | 36 | 23.5 | 34 | +53 / -12 | 2.79e-07 | 1.11e-06 | +20.5 [+10.8, +31.0] |
| PID + I (tuned) | 87 of 200 | 128 | 41 | 28.9 | 24 | +60 / -5 | 4.87e-13 | 2.43e-12 | +27.5 [+17.0, +37.8] |

#### all missions (shared component, tuned + prior03_w)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 142 of 200 | 178 | 36 | 16.2 | 81 | - | - | - | - |
| NMPC + DOB (tuned) + prior03_w | 128 of 200 | 166 | 38 | 27.1 | 36 | +33 / -19 | 0.0704 | 0.0704 | +7.0 [-5.3, +19.3] |
| INDI (tuned) + prior03_w | 106 of 200 | 131 | 25 | 23.2 | 39 | +50 / -14 | 7.07e-06 | 2.12e-05 | +18.0 [+8.5, +27.8] |
| L1 (tuned) + prior03_w | 126 of 200 | 159 | 33 | 21.5 | 57 | +31 / -15 | 0.0259 | 0.0518 | +8.0 [-0.5, +17.0] |
| Neural-Fly (tuned) + prior03_w | 97 of 200 | 145 | 48 | 22.0 | 38 | +57 / -12 | 3.74e-08 | 1.5e-07 | +22.5 [+12.1, +33.5] |
| PID + I (tuned) + prior03_w | 91 of 200 | 137 | 46 | 30.3 | 26 | +56 / -5 | 5.65e-12 | 2.82e-11 | +25.5 [+15.7, +35.6] |

## Primary statement (pre-registered)

V4 delivers more than the strongest tuned competitor of each family (one-sided McNemar, Holm over the two families).

- complete system, tuned: strongest **L1 (tuned)**; V4 +35 / -11; one-sided p 0.000268, Holm 0.000536; difference +12.0 pp [+2.5, +22.4] -> **supported**.
- shared component, tuned + prior03_w: strongest **NMPC + DOB (tuned) + prior03_w**; V4 +33 / -19; one-sided p 0.0352, Holm 0.0352; difference +7.0 pp [-5.3, +19.3] -> **supported**.

**Clustering caveat (added Nov 30, after the result; the pre-registered test is unchanged).** McNemar treats the 200 missions as independent, but missions sharing a flight seed (path x load key x seed) share one wind realisation across the four gust levels and the masses 0.2 / 0.25 and 0.35 / 0.4 kg: 30 clusters, not 200 units. The bracketed CIs in this report are flight-seed cluster bootstraps (an earlier version clustered on the full mission key, i.e. mission level, and was narrower). By that CI the complete-system advantage holds (lower bound > 0) but the shared-component advantage over NMPC + DOB (tuned) + prior03_w does not: its CI includes 0, so the nominal McNemar support is not robust on development data.

## Per gust level (paired, V4 vs each tuned competitor)

#### x1.5 (complete system, tuned)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 48 of 50 | 50 | 2 | 11.2 | 36 | - | - | - | - |
| NMPC + DOB (tuned) | 42 of 50 | 49 | 7 | 20.8 | 13 | +7 / -1 | 0.0703 | 0.211 | +12.0 [+0.0, +25.5] |
| INDI (tuned) | 42 of 50 | 44 | 2 | 18.5 | 16 | +7 / -1 | 0.0703 | 0.211 | +12.0 [+1.9, +25.0] |
| L1 (tuned) | 45 of 50 | 48 | 3 | 16.7 | 20 | +4 / -1 | 0.375 | 0.375 | +6.0 [-3.8, +17.0] |
| Neural-Fly (tuned) | 41 of 50 | 47 | 6 | 18.2 | 16 | +8 / -1 | 0.0391 | 0.156 | +14.0 [+2.0, +28.0] |
| PID + I (tuned) | 38 of 50 | 47 | 9 | 23.6 | 11 | +11 / -1 | 0.00635 | 0.0317 | +20.0 [+6.1, +34.7] |

#### x1.5 (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 48 of 50 | 50 | 2 | 11.2 | 36 | - | - | - | - |
| NMPC + DOB (tuned) + prior03_w | 45 of 50 | 48 | 3 | 20.2 | 13 | +4 / -1 | 0.375 | 0.656 | +6.0 [-3.9, +17.4] |
| INDI (tuned) + prior03_w | 44 of 50 | 46 | 2 | 18.2 | 21 | +5 / -1 | 0.219 | 0.656 | +8.0 [-2.1, +21.6] |
| L1 (tuned) + prior03_w | 43 of 50 | 48 | 5 | 16.2 | 23 | +6 / -1 | 0.125 | 0.5 | +10.0 [+0.0, +22.0] |
| Neural-Fly (tuned) + prior03_w | 44 of 50 | 49 | 5 | 17.4 | 18 | +5 / -1 | 0.219 | 0.656 | +8.0 [-2.0, +19.6] |
| PID + I (tuned) + prior03_w | 40 of 50 | 50 | 10 | 23.6 | 14 | +9 / -1 | 0.0215 | 0.107 | +16.0 [+4.0, +30.0] |

#### x2 (complete system, tuned)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 45 of 50 | 48 | 3 | 15.1 | 22 | - | - | - | - |
| NMPC + DOB (tuned) | 35 of 50 | 45 | 10 | 26.5 | 6 | +11 / -1 | 0.00635 | 0.019 | +20.0 [+5.7, +36.7] |
| INDI (tuned) | 29 of 50 | 35 | 6 | 22.3 | 8 | +20 / -4 | 0.00154 | 0.00618 | +32.0 [+9.6, +53.7] |
| L1 (tuned) | 37 of 50 | 42 | 5 | 20.3 | 13 | +11 / -3 | 0.0574 | 0.0574 | +16.0 [+0.0, +33.3] |
| Neural-Fly (tuned) | 34 of 50 | 41 | 7 | 22.7 | 10 | +14 / -3 | 0.0127 | 0.0255 | +22.0 [+3.9, +40.8] |
| PID + I (tuned) | 32 of 50 | 40 | 8 | 29.3 | 7 | +14 / -1 | 0.000977 | 0.00488 | +26.0 [+11.5, +41.5] |

#### x2 (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 45 of 50 | 48 | 3 | 15.1 | 22 | - | - | - | - |
| NMPC + DOB (tuned) + prior03_w | 41 of 50 | 46 | 5 | 25.9 | 7 | +8 / -4 | 0.388 | 0.388 | +8.0 [-8.2, +25.0] |
| INDI (tuned) + prior03_w | 30 of 50 | 38 | 8 | 22.1 | 9 | +19 / -4 | 0.0026 | 0.0078 | +30.0 [+9.6, +50.0] |
| L1 (tuned) + prior03_w | 35 of 50 | 41 | 6 | 19.9 | 14 | +12 / -2 | 0.0129 | 0.0259 | +20.0 [+4.0, +38.0] |
| Neural-Fly (tuned) + prior03_w | 30 of 50 | 39 | 9 | 20.9 | 12 | +18 / -3 | 0.00149 | 0.00596 | +30.0 [+11.4, +49.0] |
| PID + I (tuned) + prior03_w | 31 of 50 | 41 | 10 | 29.7 | 7 | +15 / -1 | 0.000519 | 0.00259 | +28.0 [+12.0, +45.3] |

#### x2.5 (complete system, tuned)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 30 of 50 | 47 | 17 | 19.6 | 19 | - | - | - | - |
| NMPC + DOB (tuned) | 29 of 50 | 39 | 10 | 31.6 | 10 | +10 / -9 | 1 | 1 | +2.0 [-20.8, +24.5] |
| INDI (tuned) | 22 of 50 | 27 | 5 | 29.8 | 8 | +14 / -6 | 0.115 | 0.231 | +16.0 [-3.8, +36.4] |
| L1 (tuned) | 20 of 50 | 37 | 17 | 25.9 | 10 | +16 / -6 | 0.0525 | 0.157 | +20.0 [-2.0, +42.6] |
| Neural-Fly (tuned) | 18 of 50 | 33 | 15 | 28.4 | 5 | +18 / -6 | 0.0227 | 0.0906 | +24.0 [+1.9, +46.2] |
| PID + I (tuned) | 14 of 50 | 29 | 15 | 35.6 | 4 | +19 / -3 | 0.000855 | 0.00428 | +32.0 [+10.9, +52.2] |

#### x2.5 (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 30 of 50 | 47 | 17 | 19.6 | 19 | - | - | - | - |
| NMPC + DOB (tuned) + prior03_w | 29 of 50 | 41 | 12 | 31.7 | 8 | +10 / -9 | 1 | 1 | +2.0 [-21.2, +25.0] |
| INDI (tuned) + prior03_w | 22 of 50 | 29 | 7 | 27.9 | 6 | +12 / -4 | 0.0768 | 0.307 | +16.0 [+0.0, +33.3] |
| L1 (tuned) + prior03_w | 28 of 50 | 39 | 11 | 25.2 | 10 | +11 / -9 | 0.824 | 1 | +4.0 [-17.6, +26.0] |
| Neural-Fly (tuned) + prior03_w | 22 of 50 | 37 | 15 | 27.5 | 4 | +16 / -8 | 0.152 | 0.455 | +16.0 [-7.3, +40.0] |
| PID + I (tuned) + prior03_w | 16 of 50 | 32 | 16 | 36.0 | 3 | +17 / -3 | 0.00258 | 0.0129 | +28.0 [+7.8, +48.0] |

#### x3 (complete system, tuned)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 19 of 50 | 33 | 14 | 24.0 | 4 | - | - | - | - |
| NMPC + DOB (tuned) | 8 of 50 | 27 | 19 | 36.6 | 7 | +15 / -4 | 0.0192 | 0.0576 | +22.0 [+1.9, +42.9] |
| INDI (tuned) | 12 of 50 | 15 | 3 | 31.4 | 2 | +11 / -4 | 0.118 | 0.237 | +14.0 [-4.5, +32.7] |
| L1 (tuned) | 16 of 50 | 27 | 11 | 29.8 | 9 | +4 / -1 | 0.375 | 0.375 | +6.0 [-2.0, +15.6] |
| Neural-Fly (tuned) | 8 of 50 | 16 | 8 | 32.0 | 3 | +13 / -2 | 0.00739 | 0.0295 | +22.0 [+4.1, +39.6] |
| PID + I (tuned) | 3 of 50 | 12 | 9 | 40.8 | 2 | +16 / -0 | 3.05e-05 | 0.000153 | +32.0 [+16.4, +49.0] |

#### x3 (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 19 of 50 | 33 | 14 | 24.0 | 4 | - | - | - | - |
| NMPC + DOB (tuned) + prior03_w | 13 of 50 | 31 | 18 | 35.6 | 8 | +11 / -5 | 0.21 | 0.42 | +12.0 [-6.4, +31.2] |
| INDI (tuned) + prior03_w | 10 of 50 | 18 | 8 | 30.0 | 3 | +14 / -5 | 0.0636 | 0.191 | +18.0 [-4.0, +39.2] |
| L1 (tuned) + prior03_w | 20 of 50 | 31 | 11 | 26.8 | 10 | +2 / -3 | 1 | 1 | -2.0 [-10.4, +6.5] |
| Neural-Fly (tuned) + prior03_w | 1 of 50 | 20 | 19 | 29.7 | 4 | +18 / -0 | 7.63e-06 | 3.81e-05 | +36.0 [+18.8, +54.0] |
| PID + I (tuned) + prior03_w | 4 of 50 | 14 | 10 | 41.1 | 2 | +15 / -0 | 6.1e-05 | 0.000244 | +30.0 [+14.5, +46.2] |

## Reliability (delivery with Wilson 95 % CI, pooled over 0.2-0.4 kg; 50 missions per level)

| Configuration | x1.5 (2.1 m/s) | x2 (2.8 m/s) | x2.5 (3.4 m/s) | x3 (4.1 m/s) | Highest level >= 90 % (point / CI-established) | >= 95 % |
|---|---|---|---|---|---|---|
| V4 | 96 % [87, 99] | 90 % [79, 96] | 60 % [46, 72] | 38 % [26, 52] | x2 / not established | x1.5 / not established |
| NMPC + DOB (tuned) | 84 % [71, 92] | 70 % [56, 81] | 58 % [44, 71] | 16 % [8, 29] | below x1.5 / not established | below x1.5 / not established |
| NMPC + DOB (tuned) + prior03_w | 90 % [79, 96] | 82 % [69, 90] | 58 % [44, 71] | 26 % [16, 40] | x1.5 / not established | below x1.5 / not established |
| INDI (tuned) | 84 % [71, 92] | 58 % [44, 71] | 44 % [31, 58] | 24 % [14, 37] | below x1.5 / not established | below x1.5 / not established |
| INDI (tuned) + prior03_w | 88 % [76, 94] | 60 % [46, 72] | 44 % [31, 58] | 20 % [11, 33] | below x1.5 / not established | below x1.5 / not established |
| L1 (tuned) | 90 % [79, 96] | 74 % [60, 84] | 40 % [28, 54] | 32 % [21, 46] | x1.5 / not established | below x1.5 / not established |
| L1 (tuned) + prior03_w | 86 % [74, 93] | 70 % [56, 81] | 56 % [42, 69] | 40 % [28, 54] | below x1.5 / not established | below x1.5 / not established |
| Neural-Fly (tuned) | 82 % [69, 90] | 68 % [54, 79] | 36 % [24, 50] | 16 % [8, 29] | below x1.5 / not established | below x1.5 / not established |
| Neural-Fly (tuned) + prior03_w | 88 % [76, 94] | 60 % [46, 72] | 44 % [31, 58] | 2 % [0, 10] | below x1.5 / not established | below x1.5 / not established |
| PID + I (tuned) | 76 % [63, 86] | 64 % [50, 76] | 28 % [17, 42] | 6 % [2, 16] | below x1.5 / not established | below x1.5 / not established |
| PID + I (tuned) + prior03_w | 80 % [67, 89] | 62 % [48, 74] | 32 % [21, 46] | 8 % [3, 19] | below x1.5 / not established | below x1.5 / not established |

## Tuning gain on the tuning set (seeds 340-349, x2.5; paired; optimistic because selected on these missions)

| Competitor | Frozen setting delivered (of 60) | Tuned delivered | Frozen / tuned median RMSE (cm) |
|---|---|---|---|
| NMPC + DOB | 28 | 29 | 40.1 / 33.4 |
| INDI | 18 | 28 | 28.4 / 27.0 |
| L1 | 27 | 33 | 27.0 / 24.7 |
| Neural-Fly | 10 | 22 | 32.6 / 28.7 |
| PID + I | 4 | 21 | 38.1 / 33.6 |
<!-- Cups_Y1106 -->
