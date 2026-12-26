# Operating envelope, Stage M2: disturbances and offsets (development seeds 330-334, gusts x2)

Per configuration 120 missions: line and zigzag x 5 seeds x 0.2 / 0.3 / 0.4 kg x {payload 4 cm off-centre, external force (steady 3 m/s headwind), persistent external torque 0.10 N m, combined}. All 120 V4 files match the canonical V4 manifest; the flights were run by the V4-internal session from this runner (protocol amendment 1).

## offset

| Configuration | 0.2 / 0.3 / 0.4 kg delivered (of 10) | Total (of 30) | Completed | Exceeded | RMSE (cm) | Path end | Sat. (%) | Energy |
|---|---|---|---|---|---|---|---|---|
| V4 | 10 / 9 / 9 | 28 | 29 | 1 | 16.4 | 16 | 0.92 | 800 |
| NMPC tracking | 9 / 5 / 4 | 18 | 21 | 3 | 41.5 | 3 | 0.67 | 785 |
| L1 | 6 / 3 / 3 | 12 | 14 | 2 | 23.6 | 7 | 0.64 | 783 |
| INDI | 6 / 3 / 1 | 10 | 11 | 1 | 23.0 | 5 | 0.91 | 762 |
| NMPC tracking + prior03_w | 10 / 6 / 5 | 21 | 21 | 0 | 39.1 | 4 | 0.61 | 776 |
| L1 + prior03_w | 8 / 6 / 3 | 17 | 17 | 0 | 23.9 | 7 | 0.58 | 774 |
| INDI + prior03_w | 7 / 4 / 3 | 14 | 14 | 0 | 23.9 | 6 | 0.89 | 775 |

#### offset (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 28 of 30 | 29 | 1 | 16.4 | 16 | - | - | - | - |
| NMPC tracking | 18 of 30 | 21 | 3 | 41.5 | 3 | +10 / -0 | 0.00195 | 0.00195 | +33.3 [+16.7, +50.0] |
| L1 | 12 of 30 | 14 | 2 | 23.6 | 7 | +16 / -0 | 3.05e-05 | 6.1e-05 | +53.3 [+36.7, +70.0] |
| INDI | 10 of 30 | 11 | 1 | 23.0 | 5 | +18 / -0 | 7.63e-06 | 2.29e-05 | +60.0 [+43.3, +76.7] |

#### offset (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 28 of 30 | 29 | 1 | 16.4 | 16 | - | - | - | - |
| NMPC tracking + prior03_w | 21 of 30 | 21 | 0 | 39.1 | 4 | +7 / -0 | 0.0156 | 0.0156 | +23.3 [+10.0, +40.0] |
| L1 + prior03_w | 17 of 30 | 17 | 0 | 23.9 | 7 | +11 / -0 | 0.000977 | 0.00195 | +36.7 [+20.0, +53.3] |
| INDI + prior03_w | 14 of 30 | 14 | 0 | 23.9 | 6 | +14 / -0 | 0.000122 | 0.000366 | +46.7 [+30.0, +63.3] |

## force

| Configuration | 0.2 / 0.3 / 0.4 kg delivered (of 10) | Total (of 30) | Completed | Exceeded | RMSE (cm) | Path end | Sat. (%) | Energy |
|---|---|---|---|---|---|---|---|---|
| V4 | 9 / 9 / 5 | 23 | 28 | 5 | 18.0 | 18 | 0.24 | 779 |
| NMPC tracking | 7 / 5 / 2 | 14 | 15 | 1 | 43.7 | 2 | 0.11 | 782 |
| L1 | 7 / 5 / 2 | 14 | 14 | 0 | 29.0 | 3 | 0.02 | 768 |
| INDI | 6 / 4 / 2 | 12 | 13 | 1 | 26.4 | 3 | 0.08 | 784 |
| NMPC tracking + prior03_w | 7 / 4 / 2 | 13 | 14 | 1 | 42.4 | 2 | 0.07 | 764 |
| L1 + prior03_w | 7 / 5 / 2 | 14 | 14 | 0 | 30.6 | 3 | 0.00 | 763 |
| INDI + prior03_w | 7 / 4 / 2 | 13 | 14 | 1 | 26.6 | 2 | 0.00 | 764 |

#### force (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 23 of 30 | 28 | 5 | 18.0 | 18 | - | - | - | - |
| NMPC tracking | 14 of 30 | 15 | 1 | 43.7 | 2 | +10 / -1 | 0.0117 | 0.0234 | +30.0 [+10.0, +50.0] |
| L1 | 14 of 30 | 14 | 0 | 29.0 | 3 | +10 / -1 | 0.0117 | 0.0234 | +30.0 [+10.0, +50.0] |
| INDI | 12 of 30 | 13 | 1 | 26.4 | 3 | +12 / -1 | 0.00342 | 0.0103 | +36.7 [+16.7, +56.7] |

#### force (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 23 of 30 | 28 | 5 | 18.0 | 18 | - | - | - | - |
| NMPC tracking + prior03_w | 13 of 30 | 14 | 1 | 42.4 | 2 | +11 / -1 | 0.00635 | 0.019 | +33.3 [+13.3, +53.3] |
| L1 + prior03_w | 14 of 30 | 14 | 0 | 30.6 | 3 | +10 / -1 | 0.0117 | 0.0234 | +30.0 [+10.0, +50.0] |
| INDI + prior03_w | 13 of 30 | 14 | 1 | 26.6 | 2 | +12 / -2 | 0.0129 | 0.0234 | +33.3 [+10.0, +53.3] |

## torque

| Configuration | 0.2 / 0.3 / 0.4 kg delivered (of 10) | Total (of 30) | Completed | Exceeded | RMSE (cm) | Path end | Sat. (%) | Energy |
|---|---|---|---|---|---|---|---|---|
| V4 | 8 / 8 / 8 | 24 | 28 | 4 | 16.0 | 17 | 1.04 | 795 |
| NMPC tracking | 7 / 6 / 6 | 19 | 20 | 1 | 41.1 | 1 | 0.69 | 797 |
| L1 | 7 / 4 / 4 | 15 | 15 | 0 | 23.6 | 7 | 0.37 | 794 |
| INDI | 6 / 5 / 4 | 15 | 15 | 0 | 25.3 | 5 | 0.93 | 797 |
| NMPC tracking + prior03_w | 9 / 6 / 6 | 21 | 22 | 1 | 40.7 | 1 | 0.36 | 787 |
| L1 + prior03_w | 8 / 6 / 4 | 18 | 18 | 0 | 23.7 | 8 | 0.20 | 786 |
| INDI + prior03_w | 8 / 5 / 4 | 17 | 17 | 0 | 24.8 | 5 | 0.32 | 787 |

#### torque (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 24 of 30 | 28 | 4 | 16.0 | 17 | - | - | - | - |
| NMPC tracking | 19 of 30 | 20 | 1 | 41.1 | 1 | +8 / -3 | 0.227 | 0.227 | +16.7 [-3.3, +36.7] |
| L1 | 15 of 30 | 15 | 0 | 23.6 | 7 | +10 / -1 | 0.0117 | 0.0352 | +30.0 [+10.0, +50.0] |
| INDI | 15 of 30 | 15 | 0 | 25.3 | 5 | +11 / -2 | 0.0225 | 0.0449 | +30.0 [+10.0, +50.0] |

#### torque (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 24 of 30 | 28 | 4 | 16.0 | 17 | - | - | - | - |
| NMPC tracking + prior03_w | 21 of 30 | 22 | 1 | 40.7 | 1 | +5 / -2 | 0.453 | 0.453 | +10.0 [-6.7, +26.7] |
| L1 + prior03_w | 18 of 30 | 18 | 0 | 23.7 | 8 | +8 / -2 | 0.109 | 0.219 | +20.0 [+0.0, +40.0] |
| INDI + prior03_w | 17 of 30 | 17 | 0 | 24.8 | 5 | +9 / -2 | 0.0654 | 0.196 | +23.3 [+3.3, +43.3] |

## combined

| Configuration | 0.2 / 0.3 / 0.4 kg delivered (of 10) | Total (of 30) | Completed | Exceeded | RMSE (cm) | Path end | Sat. (%) | Energy |
|---|---|---|---|---|---|---|---|---|
| V4 | 7 / 7 / 8 | 22 | 27 | 5 | 16.6 | 15 | 1.83 | 798 |
| NMPC tracking | 6 / 5 / 4 | 15 | 19 | 4 | 41.1 | 1 | 0.99 | 793 |
| L1 | 6 / 4 / 3 | 13 | 16 | 3 | 26.1 | 5 | 0.37 | 796 |
| INDI | 4 / 4 / 1 | 9 | 10 | 1 | 26.3 | 6 | 0.87 | 794 |
| NMPC tracking + prior03_w | 8 / 7 / 5 | 20 | 22 | 2 | 41.0 | 1 | 0.32 | 785 |
| L1 + prior03_w | 9 / 5 / 4 | 18 | 19 | 1 | 28.0 | 6 | 0.34 | 784 |
| INDI + prior03_w | 6 / 3 / 4 | 13 | 14 | 1 | 26.8 | 6 | 0.69 | 791 |

#### combined (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 22 of 30 | 27 | 5 | 16.6 | 15 | - | - | - | - |
| NMPC tracking | 15 of 30 | 19 | 4 | 41.1 | 1 | +9 / -2 | 0.0654 | 0.0654 | +23.3 [+3.3, +43.3] |
| L1 | 13 of 30 | 16 | 3 | 26.1 | 5 | +10 / -1 | 0.0117 | 0.0234 | +30.0 [+13.3, +50.0] |
| INDI | 9 of 30 | 10 | 1 | 26.3 | 6 | +14 / -1 | 0.000977 | 0.00293 | +43.3 [+23.3, +63.3] |

#### combined (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 22 of 30 | 27 | 5 | 16.6 | 15 | - | - | - | - |
| NMPC tracking + prior03_w | 20 of 30 | 22 | 2 | 41.0 | 1 | +3 / -1 | 0.625 | 0.625 | +6.7 [-6.7, +20.0] |
| L1 + prior03_w | 18 of 30 | 19 | 1 | 28.0 | 6 | +6 / -2 | 0.289 | 0.578 | +13.3 [-3.3, +30.0] |
| INDI + prior03_w | 13 of 30 | 14 | 1 | 26.8 | 6 | +11 / -2 | 0.0225 | 0.0674 | +30.0 [+10.0, +50.0] |

## Pooled over the four conditions

#### all M2 conditions, 0.2-0.4 kg (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 97 of 120 | 112 | 15 | 16.5 | 66 | - | - | - | - |
| NMPC tracking | 66 of 120 | 75 | 9 | 41.3 | 7 | +37 / -6 | 1.64e-06 | 1.64e-06 | +25.8 [+15.8, +35.8] |
| L1 | 54 of 120 | 59 | 5 | 24.2 | 22 | +46 / -3 | 6.98e-11 | 1.4e-10 | +35.8 [+25.0, +46.7] |
| INDI | 46 of 120 | 49 | 3 | 25.3 | 19 | +55 / -4 | 1.7e-12 | 5.09e-12 | +42.5 [+30.8, +54.2] |

#### all M2 conditions, 0.2-0.4 kg (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 97 of 120 | 112 | 15 | 16.5 | 66 | - | - | - | - |
| NMPC tracking + prior03_w | 75 of 120 | 79 | 4 | 40.4 | 8 | +26 / -4 | 5.95e-05 | 5.95e-05 | +18.3 [+9.2, +28.3] |
| L1 + prior03_w | 67 of 120 | 68 | 1 | 25.7 | 24 | +35 / -5 | 1.38e-06 | 2.77e-06 | +25.0 [+14.2, +35.8] |
| INDI + prior03_w | 57 of 120 | 59 | 2 | 25.9 | 19 | +46 / -6 | 1.03e-08 | 3.1e-08 | +33.3 [+21.7, +45.0] |

## Per mass, pooled over conditions

#### 0.2 kg (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 34 of 40 | 39 | 5 | 16.7 | 19 | - | - | - | - |
| NMPC tracking | 29 of 40 | 32 | 3 | 40.1 | 2 | +7 / -2 | 0.18 | 0.18 | +12.5 [+0.0, +22.5] |
| L1 | 26 of 40 | 27 | 1 | 22.1 | 12 | +9 / -1 | 0.0215 | 0.043 | +20.0 [+7.5, +35.0] |
| INDI | 22 of 40 | 22 | 0 | 22.5 | 9 | +14 / -2 | 0.00418 | 0.0125 | +30.0 [+10.0, +47.5] |

#### 0.2 kg (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 34 of 40 | 39 | 5 | 16.7 | 19 | - | - | - | - |
| NMPC tracking + prior03_w | 34 of 40 | 35 | 1 | 39.1 | 2 | +2 / -2 | 1 | 1 | +0.0 [-10.0, +10.0] |
| L1 + prior03_w | 32 of 40 | 32 | 0 | 23.7 | 12 | +5 / -3 | 0.727 | 1 | +5.0 [-10.0, +20.0] |
| INDI + prior03_w | 28 of 40 | 28 | 0 | 23.5 | 10 | +9 / -3 | 0.146 | 0.438 | +15.0 [+0.0, +30.0] |

#### 0.3 kg (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 33 of 40 | 39 | 6 | 16.9 | 27 | - | - | - | - |
| NMPC tracking | 21 of 40 | 23 | 2 | 39.8 | 2 | +14 / -2 | 0.00418 | 0.00418 | +30.0 [+12.5, +45.0] |
| L1 | 16 of 40 | 19 | 3 | 24.7 | 7 | +18 / -1 | 7.63e-05 | 0.000229 | +42.5 [+20.0, +60.0] |
| INDI | 16 of 40 | 16 | 0 | 27.1 | 7 | +18 / -1 | 7.63e-05 | 0.000229 | +42.5 [+20.0, +62.5] |

#### 0.3 kg (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 33 of 40 | 39 | 6 | 16.9 | 27 | - | - | - | - |
| NMPC tracking + prior03_w | 23 of 40 | 23 | 0 | 39.3 | 3 | +11 / -1 | 0.00635 | 0.00684 | +25.0 [+5.0, +45.0] |
| L1 + prior03_w | 22 of 40 | 22 | 0 | 26.2 | 8 | +12 / -1 | 0.00342 | 0.00684 | +27.5 [+10.0, +42.5] |
| INDI + prior03_w | 16 of 40 | 16 | 0 | 23.7 | 5 | +18 / -1 | 7.63e-05 | 0.000229 | +42.5 [+22.4, +62.5] |

#### 0.4 kg (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 30 of 40 | 34 | 4 | 15.6 | 20 | - | - | - | - |
| NMPC tracking | 16 of 40 | 20 | 4 | 44.1 | 3 | +16 / -2 | 0.00131 | 0.00131 | +35.0 [+15.0, +55.0] |
| L1 | 12 of 40 | 13 | 1 | 29.5 | 3 | +19 / -1 | 4.01e-05 | 8.01e-05 | +45.0 [+30.0, +62.5] |
| INDI | 8 of 40 | 11 | 3 | 32.2 | 3 | +23 / -1 | 2.98e-06 | 8.94e-06 | +55.0 [+37.5, +70.0] |

#### 0.4 kg (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 30 of 40 | 34 | 4 | 15.6 | 20 | - | - | - | - |
| NMPC tracking + prior03_w | 18 of 40 | 21 | 3 | 42.5 | 3 | +13 / -1 | 0.00183 | 0.00183 | +30.0 [+17.5, +40.0] |
| L1 + prior03_w | 13 of 40 | 14 | 1 | 30.2 | 4 | +18 / -1 | 7.63e-05 | 0.000229 | +42.5 [+27.5, +60.0] |
| INDI + prior03_w | 13 of 40 | 15 | 2 | 35.0 | 4 | +19 / -2 | 0.000221 | 0.000443 | +42.5 [+22.5, +60.0] |

## Amendment-1 test: does M2 contradict M1?

- complete system: strongest NMPC tracking, V4 +25.8 pp [+15.8, +35.8], conditions with V4 behind: none -> does not contradict
- shared component: strongest NMPC tracking + prior03_w, V4 +18.3 pp [+9.2, +28.3], conditions with V4 behind: none -> does not contradict

**M2 does not contradict the M1 range.** A fresh-seed pre-registration draft may be prepared (not executed without approval).
<!-- Cups_Y1106 -->
