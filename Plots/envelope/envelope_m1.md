# Operating envelope, Stage M1: mass x wind (development seeds 330-334, unused by the motivating observation)

Per configuration 200 missions: line and zigzag x 5 seeds x masses 0.20-0.40 kg x winds calm (0) / x1 / x2 / x3; centred parcel. V4 = canonical full frozen V4 (checked per file). Competitors: complete system (their frozen setting with BASE_PERT) and shared component (+ V4's prior03_w mission layer). The 0.25 / 0.35 kg missions reuse the 0.2 / 0.4 kg wind realisations.

## Delivered (of 10 per cell) by mass and wind

### Wind x0

| Configuration | 0.2 kg | 0.25 kg | 0.3 kg | 0.35 kg | 0.4 kg | Total (of 50) | Completed | Exceeded | RMSE (cm) | Path end | Sat. (%) | Energy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| V4 | 10 | 10 | 10 | 10 | 10 | 50 | 50 | 0 | 5.1 | 50 | 0.00 | 784 |
| NMPC tracking | 10 | 10 | 10 | 10 | 10 | 50 | 50 | 0 | 16.2 | 22 | 0.00 | 791 |
| L1 | 10 | 10 | 10 | 10 | 10 | 50 | 50 | 0 | 10.7 | 35 | 0.00 | 792 |
| INDI | 10 | 10 | 10 | 10 | 10 | 50 | 50 | 0 | 12.9 | 31 | 0.01 | 793 |
| NMPC tracking + prior03_w | 10 | 10 | 10 | 10 | 10 | 50 | 50 | 0 | 14.2 | 23 | 0.00 | 784 |
| L1 + prior03_w | 10 | 10 | 10 | 10 | 10 | 50 | 50 | 0 | 9.8 | 37 | 0.00 | 785 |
| INDI + prior03_w | 10 | 10 | 10 | 10 | 9 | 49 | 49 | 0 | 12.1 | 32 | 0.00 | 784 |

### Wind x1

| Configuration | 0.2 kg | 0.25 kg | 0.3 kg | 0.35 kg | 0.4 kg | Total (of 50) | Completed | Exceeded | RMSE (cm) | Path end | Sat. (%) | Energy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| V4 | 10 | 10 | 10 | 10 | 10 | 50 | 50 | 0 | 9.1 | 44 | 0.03 | 790 |
| NMPC tracking | 10 | 10 | 10 | 9 | 10 | 49 | 50 | 1 | 23.9 | 15 | 0.04 | 797 |
| L1 | 10 | 10 | 10 | 10 | 8 | 48 | 50 | 2 | 15.8 | 27 | 0.05 | 798 |
| INDI | 10 | 10 | 10 | 8 | 8 | 46 | 46 | 0 | 17.3 | 28 | 0.09 | 790 |
| NMPC tracking + prior03_w | 10 | 10 | 10 | 10 | 10 | 50 | 50 | 0 | 22.2 | 14 | 0.01 | 790 |
| L1 + prior03_w | 10 | 10 | 10 | 10 | 10 | 50 | 50 | 0 | 14.3 | 27 | 0.06 | 790 |
| INDI + prior03_w | 10 | 10 | 10 | 10 | 8 | 48 | 48 | 0 | 17.0 | 29 | 0.04 | 788 |

### Wind x2

| Configuration | 0.2 kg | 0.25 kg | 0.3 kg | 0.35 kg | 0.4 kg | Total (of 50) | Completed | Exceeded | RMSE (cm) | Path end | Sat. (%) | Energy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| V4 | 9 | 9 | 9 | 8 | 8 | 43 | 47 | 4 | 16.2 | 27 | 0.76 | 794 |
| NMPC tracking | 10 | 9 | 8 | 5 | 5 | 37 | 41 | 4 | 38.8 | 4 | 1.18 | 787 |
| L1 | 7 | 8 | 6 | 7 | 4 | 32 | 35 | 3 | 23.6 | 14 | 0.71 | 789 |
| INDI | 7 | 7 | 5 | 5 | 5 | 29 | 30 | 1 | 25.5 | 11 | 0.43 | 791 |
| NMPC tracking + prior03_w | 10 | 10 | 7 | 6 | 6 | 39 | 43 | 4 | 38.2 | 2 | 1.20 | 783 |
| L1 + prior03_w | 9 | 8 | 6 | 5 | 6 | 34 | 35 | 1 | 22.7 | 13 | 0.54 | 781 |
| INDI + prior03_w | 9 | 8 | 6 | 6 | 5 | 34 | 34 | 0 | 25.6 | 12 | 0.36 | 782 |

### Wind x3

| Configuration | 0.2 kg | 0.25 kg | 0.3 kg | 0.35 kg | 0.4 kg | Total (of 50) | Completed | Exceeded | RMSE (cm) | Path end | Sat. (%) | Energy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| V4 | 6 | 6 | 5 | 4 | 5 | 26 | 32 | 6 | 23.1 | 17 | 2.96 | 809 |
| NMPC tracking | 3 | 1 | 0 | 1 | 0 | 5 | 11 | 6 | 44.0 | 2 | 1.95 | 790 |
| L1 | 3 | 2 | 0 | 1 | 1 | 7 | 7 | 0 | 30.6 | 1 | 1.64 | 777 |
| INDI | 2 | 1 | 0 | 0 | 1 | 4 | 5 | 1 | 29.8 | 4 | 1.44 | 778 |
| NMPC tracking + prior03_w | 3 | 1 | 1 | 2 | 1 | 8 | 13 | 5 | 46.8 | 2 | 1.50 | 784 |
| L1 + prior03_w | 3 | 2 | 1 | 1 | 1 | 8 | 8 | 0 | 32.2 | 2 | 1.08 | 771 |
| INDI + prior03_w | 2 | 1 | 0 | 0 | 0 | 3 | 4 | 1 | 30.1 | 3 | 1.20 | 761 |

## V4 vs each competitor, pooled over masses, per wind level

#### wind x0 (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 50 of 50 | 50 | 0 | 5.1 | 50 | - | - | - | - |
| NMPC tracking | 50 of 50 | 50 | 0 | 16.2 | 22 | +0 / -0 | 1 | 1 | +0.0 [+0.0, +0.0] |
| L1 | 50 of 50 | 50 | 0 | 10.7 | 35 | +0 / -0 | 1 | 1 | +0.0 [+0.0, +0.0] |
| INDI | 50 of 50 | 50 | 0 | 12.9 | 31 | +0 / -0 | 1 | 1 | +0.0 [+0.0, +0.0] |

#### wind x0 (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 50 of 50 | 50 | 0 | 5.1 | 50 | - | - | - | - |
| NMPC tracking + prior03_w | 50 of 50 | 50 | 0 | 14.2 | 23 | +0 / -0 | 1 | 1 | +0.0 [+0.0, +0.0] |
| L1 + prior03_w | 50 of 50 | 50 | 0 | 9.8 | 37 | +0 / -0 | 1 | 1 | +0.0 [+0.0, +0.0] |
| INDI + prior03_w | 49 of 50 | 49 | 0 | 12.1 | 32 | +1 / -0 | 1 | 1 | +2.0 [+0.0, +6.2] |

#### wind x1 (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 50 of 50 | 50 | 0 | 9.1 | 44 | - | - | - | - |
| NMPC tracking | 49 of 50 | 50 | 1 | 23.9 | 15 | +1 / -0 | 1 | 1 | +2.0 [+0.0, +6.2] |
| L1 | 48 of 50 | 50 | 2 | 15.8 | 27 | +2 / -0 | 0.5 | 1 | +4.0 [+0.0, +10.0] |
| INDI | 46 of 50 | 46 | 0 | 17.3 | 28 | +4 / -0 | 0.125 | 0.375 | +8.0 [+0.0, +20.0] |

#### wind x1 (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 50 of 50 | 50 | 0 | 9.1 | 44 | - | - | - | - |
| NMPC tracking + prior03_w | 50 of 50 | 50 | 0 | 22.2 | 14 | +0 / -0 | 1 | 1 | +0.0 [+0.0, +0.0] |
| L1 + prior03_w | 50 of 50 | 50 | 0 | 14.3 | 27 | +0 / -0 | 1 | 1 | +0.0 [+0.0, +0.0] |
| INDI + prior03_w | 48 of 50 | 48 | 0 | 17.0 | 29 | +2 / -0 | 0.5 | 1 | +4.0 [+0.0, +10.0] |

#### wind x2 (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 43 of 50 | 47 | 4 | 16.2 | 27 | - | - | - | - |
| NMPC tracking | 37 of 50 | 41 | 4 | 38.8 | 4 | +9 / -3 | 0.146 | 0.146 | +12.0 [-4.2, +29.2] |
| L1 | 32 of 50 | 35 | 3 | 23.6 | 14 | +12 / -1 | 0.00342 | 0.00684 | +22.0 [+7.8, +38.0] |
| INDI | 29 of 50 | 30 | 1 | 25.5 | 11 | +14 / -0 | 0.000122 | 0.000366 | +28.0 [+13.5, +44.9] |

#### wind x2 (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 43 of 50 | 47 | 4 | 16.2 | 27 | - | - | - | - |
| NMPC tracking + prior03_w | 39 of 50 | 43 | 4 | 38.2 | 2 | +7 / -3 | 0.344 | 0.344 | +8.0 [-7.4, +24.0] |
| L1 + prior03_w | 34 of 50 | 35 | 1 | 22.7 | 13 | +10 / -1 | 0.0117 | 0.0352 | +18.0 [+4.2, +34.0] |
| INDI + prior03_w | 34 of 50 | 34 | 0 | 25.6 | 12 | +10 / -1 | 0.0117 | 0.0352 | +18.0 [+4.2, +34.0] |

#### wind x3 (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 26 of 50 | 32 | 6 | 23.1 | 17 | - | - | - | - |
| NMPC tracking | 5 of 50 | 11 | 6 | 44.0 | 2 | +22 / -1 | 5.72e-06 | 7.63e-06 | +42.0 [+24.0, +60.0] |
| L1 | 7 of 50 | 7 | 0 | 30.6 | 1 | +19 / -0 | 3.81e-06 | 7.63e-06 | +38.0 [+21.6, +55.3] |
| INDI | 4 of 50 | 5 | 1 | 29.8 | 4 | +22 / -0 | 4.77e-07 | 1.43e-06 | +44.0 [+27.3, +60.8] |

#### wind x3 (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 26 of 50 | 32 | 6 | 23.1 | 17 | - | - | - | - |
| NMPC tracking + prior03_w | 8 of 50 | 13 | 5 | 46.8 | 2 | +21 / -3 | 0.000277 | 0.000277 | +36.0 [+14.8, +56.5] |
| L1 + prior03_w | 8 of 50 | 8 | 0 | 32.2 | 2 | +18 / -0 | 7.63e-06 | 1.53e-05 | +36.0 [+19.6, +53.1] |
| INDI + prior03_w | 3 of 50 | 4 | 1 | 30.1 | 3 | +23 / -0 | 2.38e-07 | 7.15e-07 | +46.0 [+28.6, +63.3] |

## V4 vs each competitor, pooled over winds, per mass

#### 0.2 kg (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 35 of 40 | 36 | 1 | 10.3 | 26 | - | - | - | - |
| NMPC tracking | 33 of 40 | 34 | 1 | 29.0 | 8 | +4 / -2 | 0.688 | 0.688 | +5.0 [-7.5, +15.0] |
| L1 | 30 of 40 | 31 | 1 | 16.3 | 16 | +5 / -0 | 0.0625 | 0.125 | +12.5 [+2.5, +22.5] |
| INDI | 29 of 40 | 29 | 0 | 17.0 | 17 | +6 / -0 | 0.0312 | 0.0938 | +15.0 [+5.0, +25.0] |

#### 0.2 kg (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 35 of 40 | 36 | 1 | 10.3 | 26 | - | - | - | - |
| NMPC tracking + prior03_w | 33 of 40 | 35 | 2 | 27.2 | 6 | +4 / -2 | 0.688 | 0.75 | +5.0 [-7.5, +15.0] |
| L1 + prior03_w | 32 of 40 | 32 | 0 | 16.2 | 16 | +4 / -1 | 0.375 | 0.75 | +7.5 [-2.5, +17.5] |
| INDI + prior03_w | 31 of 40 | 31 | 0 | 16.9 | 18 | +5 / -1 | 0.219 | 0.656 | +10.0 [+0.0, +20.0] |

#### 0.25 kg (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 35 of 40 | 36 | 1 | 10.3 | 26 | - | - | - | - |
| NMPC tracking | 30 of 40 | 32 | 2 | 29.4 | 7 | +6 / -1 | 0.125 | 0.125 | +12.5 [+0.0, +25.0] |
| L1 | 30 of 40 | 31 | 1 | 17.5 | 15 | +5 / -0 | 0.0625 | 0.125 | +12.5 [+2.5, +22.5] |
| INDI | 28 of 40 | 28 | 0 | 18.4 | 17 | +7 / -0 | 0.0156 | 0.0469 | +17.5 [+7.5, +27.5] |

#### 0.25 kg (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 35 of 40 | 36 | 1 | 10.3 | 26 | - | - | - | - |
| NMPC tracking + prior03_w | 31 of 40 | 33 | 2 | 27.1 | 6 | +6 / -2 | 0.289 | 0.289 | +10.0 [-2.5, +22.5] |
| L1 + prior03_w | 30 of 40 | 30 | 0 | 16.5 | 15 | +5 / -0 | 0.0625 | 0.125 | +12.5 [+5.0, +20.0] |
| INDI + prior03_w | 29 of 40 | 29 | 0 | 17.7 | 17 | +6 / -0 | 0.0312 | 0.0938 | +15.0 [+7.5, +22.5] |

#### 0.3 kg (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 34 of 40 | 38 | 4 | 12.0 | 29 | - | - | - | - |
| NMPC tracking | 28 of 40 | 29 | 1 | 25.3 | 6 | +6 / -0 | 0.0312 | 0.0312 | +15.0 [+5.0, +25.0] |
| L1 | 26 of 40 | 26 | 0 | 14.6 | 15 | +8 / -0 | 0.00781 | 0.0156 | +20.0 [+7.5, +32.5] |
| INDI | 25 of 40 | 26 | 1 | 17.1 | 13 | +9 / -0 | 0.00391 | 0.0117 | +22.5 [+12.5, +32.5] |

#### 0.3 kg (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 34 of 40 | 38 | 4 | 12.0 | 29 | - | - | - | - |
| NMPC tracking + prior03_w | 28 of 40 | 29 | 1 | 24.0 | 6 | +6 / -0 | 0.0312 | 0.0312 | +15.0 [+7.5, +22.5] |
| L1 + prior03_w | 27 of 40 | 27 | 0 | 14.3 | 17 | +7 / -0 | 0.0156 | 0.0312 | +17.5 [+7.5, +27.5] |
| INDI + prior03_w | 26 of 40 | 26 | 0 | 16.6 | 13 | +8 / -0 | 0.00781 | 0.0234 | +20.0 [+7.5, +32.5] |

#### 0.35 kg (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 32 of 40 | 35 | 3 | 10.8 | 29 | - | - | - | - |
| NMPC tracking | 25 of 40 | 29 | 4 | 23.4 | 11 | +7 / -0 | 0.0156 | 0.0312 | +17.5 [+5.0, +30.0] |
| L1 | 28 of 40 | 29 | 1 | 15.8 | 17 | +5 / -1 | 0.219 | 0.219 | +10.0 [+0.0, +20.0] |
| INDI | 23 of 40 | 24 | 1 | 18.3 | 14 | +9 / -0 | 0.00391 | 0.0117 | +22.5 [+15.0, +30.0] |

#### 0.35 kg (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 32 of 40 | 35 | 3 | 10.8 | 29 | - | - | - | - |
| NMPC tracking + prior03_w | 28 of 40 | 31 | 3 | 24.4 | 12 | +5 / -1 | 0.219 | 0.219 | +10.0 [-2.5, +22.5] |
| L1 + prior03_w | 26 of 40 | 27 | 1 | 13.3 | 15 | +6 / -0 | 0.0312 | 0.0938 | +15.0 [+5.0, +25.0] |
| INDI + prior03_w | 26 of 40 | 27 | 1 | 18.0 | 15 | +6 / -0 | 0.0312 | 0.0938 | +15.0 [+7.5, +22.5] |

#### 0.4 kg (complete system)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 33 of 40 | 34 | 1 | 10.9 | 28 | - | - | - | - |
| NMPC tracking | 25 of 40 | 28 | 3 | 23.4 | 11 | +9 / -1 | 0.0215 | 0.0215 | +20.0 [+7.5, +30.0] |
| L1 | 23 of 40 | 25 | 2 | 13.7 | 14 | +10 / -0 | 0.00195 | 0.00586 | +25.0 [+12.5, +37.5] |
| INDI | 24 of 40 | 24 | 0 | 18.8 | 13 | +9 / -0 | 0.00391 | 0.00781 | +22.5 [+15.0, +30.0] |

#### 0.4 kg (shared component)

| Controller | Delivered | Completed | Exceeded | RMSE (cm) | Path end | V4 wins / competitor wins | McNemar p | Holm p | V4 - competitor pp [95 % CI] |
|---|---|---|---|---|---|---|---|---|---|
| **V4 (full)** | 33 of 40 | 34 | 1 | 10.9 | 28 | - | - | - | - |
| NMPC tracking + prior03_w | 27 of 40 | 28 | 1 | 23.3 | 11 | +7 / -1 | 0.0703 | 0.0703 | +15.0 [+2.5, +27.5] |
| L1 + prior03_w | 27 of 40 | 27 | 0 | 15.1 | 16 | +6 / -0 | 0.0312 | 0.0625 | +15.0 [+7.5, +22.5] |
| INDI + prior03_w | 22 of 40 | 22 | 0 | 18.0 | 13 | +11 / -0 | 0.000977 | 0.00293 | +27.5 [+20.0, +35.0] |

## Maximum tolerable wind (highest level with delivery >= 80 %, i.e. >= 8 of 10; exact binomial 95 % CI of that cell)

| Configuration | 0.2 kg | 0.25 kg | 0.3 kg | 0.35 kg | 0.4 kg |
|---|---|---|---|---|---|
| V4 | x2 (9/10, [0.55, 1.00]) | x2 (9/10, [0.55, 1.00]) | x2 (9/10, [0.55, 1.00]) | x2 (8/10, [0.44, 0.97]) | x2 (8/10, [0.44, 0.97]) |
| NMPC tracking | x2 (10/10, [0.69, 1.00]) | x2 (9/10, [0.55, 1.00]) | x2 (8/10, [0.44, 0.97]) | x1 (9/10, [0.55, 1.00]) | x1 (10/10, [0.69, 1.00]) |
| L1 | x1 (10/10, [0.69, 1.00]) | x2 (8/10, [0.44, 0.97]) | x1 (10/10, [0.69, 1.00]) | x1 (10/10, [0.69, 1.00]) | x1 (8/10, [0.44, 0.97]) |
| INDI | x1 (10/10, [0.69, 1.00]) | x1 (10/10, [0.69, 1.00]) | x1 (10/10, [0.69, 1.00]) | x1 (8/10, [0.44, 0.97]) | x1 (8/10, [0.44, 0.97]) |
| NMPC tracking + prior03_w | x2 (10/10, [0.69, 1.00]) | x2 (10/10, [0.69, 1.00]) | x1 (10/10, [0.69, 1.00]) | x1 (10/10, [0.69, 1.00]) | x1 (10/10, [0.69, 1.00]) |
| L1 + prior03_w | x2 (9/10, [0.55, 1.00]) | x2 (8/10, [0.44, 0.97]) | x1 (10/10, [0.69, 1.00]) | x1 (10/10, [0.69, 1.00]) | x1 (10/10, [0.69, 1.00]) |
| INDI + prior03_w | x2 (9/10, [0.55, 1.00]) | x2 (8/10, [0.44, 0.97]) | x1 (10/10, [0.69, 1.00]) | x1 (10/10, [0.69, 1.00]) | x1 (8/10, [0.44, 0.97]) |

## Does V4's advantage grow with wind? (V4 - best competitor of each family, pooled over masses)

| Wind | vs best complete system | vs best shared component |
|---|---|---|
| x0 | +0 pp [+0, +0] (NMPC tracking) | +0 pp [+0, +0] (NMPC tracking + prior03_w) |
| x1 | +2 pp [+0, +6] (NMPC tracking) | +0 pp [+0, +0] (NMPC tracking + prior03_w) |
| x2 | +12 pp [-4, +29] (NMPC tracking) | +8 pp [-7, +24] (NMPC tracking + prior03_w) |
| x3 | +38 pp [+21, +56] (L1) | +36 pp [+15, +57] (NMPC tracking + prior03_w) |

## Pre-committed criterion (question 1)

**Range met: 0.2-0.4 kg.** Strongest competitors: NMPC tracking: V4 +14.0 pp, lower +6.9, Holm p 1.94e-06; NMPC tracking + prior03_w: V4 +11.0 pp, lower +4.2, Holm p 0.000195. Stage M2 may run.
<!-- Cups_Y1106 -->
