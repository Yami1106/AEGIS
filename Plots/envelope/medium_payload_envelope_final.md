# Medium-payload operating envelope of full frozen V4: final development result

**Selection disclosure.** The 0.2-0.4 kg range was chosen *after* seeing development results. Every number here is from development seeds and stays exploratory until the fresh-seed Addendum K.

**Sources:**
- Stage M1 (seeds 330-334): calm / x1 / x2 / x3; competitors in their frozen settings.
- Specialised benchmark (seeds 350-354): x1.5 / x2 / x2.5 / x3; competitors tuned for this application with V4's budget.
- V4 (canonical, manifest-verified) appears in both, so it has six tested levels.

**Wind:** horizontal gust RMS speed (1.38 m/s per gust level, from the logged wind) and drag as % of weight (0.3 kg parcel).

## Delivery by mass and wind (delivered / missions; Wilson 95 % CI in brackets for the pooled row)

### V4

| Mass | 0.0 m/s (0 %) | 1.4 m/s (4 %) | 2.1 m/s (7 %) | 2.8 m/s (9 %) | 3.4 m/s (12 %) | 4.1 m/s (14 %) |
|---|---|---|---|---|---|---|
| 0.2 kg | 10/10 | 10/10 | 10/10 | 19/20 | 6/10 | 11/20 |
| 0.25 kg | 10/10 | 10/10 | 10/10 | 18/20 | 6/10 | 10/20 |
| 0.3 kg | 10/10 | 10/10 | 9/10 | 18/20 | 8/10 | 9/20 |
| 0.35 kg | 10/10 | 10/10 | 10/10 | 17/20 | 5/10 | 7/20 |
| 0.4 kg | 10/10 | 10/10 | 9/10 | 16/20 | 5/10 | 8/20 |
| all 0.2-0.4 kg | 100 % [93, 100] | 100 % [93, 100] | 96 % [87, 99] | 88 % [80, 93] | 60 % [46, 72] | 45 % [36, 55] |

### NMPC + DOB (tuned)

| Mass | 2.1 m/s (7 %) | 2.8 m/s (9 %) | 3.4 m/s (12 %) | 4.1 m/s (14 %) |
|---|---|---|---|---|
| 0.2 kg | 10/10 | 9/10 | 8/10 | 3/10 |
| 0.25 kg | 10/10 | 9/10 | 8/10 | 1/10 |
| 0.3 kg | 9/10 | 8/10 | 5/10 | 2/10 |
| 0.35 kg | 7/10 | 5/10 | 5/10 | 1/10 |
| 0.4 kg | 6/10 | 4/10 | 3/10 | 1/10 |
| all 0.2-0.4 kg | 84 % [71, 92] | 70 % [56, 81] | 58 % [44, 71] | 16 % [8, 29] |

### INDI (tuned)

| Mass | 2.1 m/s (7 %) | 2.8 m/s (9 %) | 3.4 m/s (12 %) | 4.1 m/s (14 %) |
|---|---|---|---|---|
| 0.2 kg | 10/10 | 9/10 | 7/10 | 5/10 |
| 0.25 kg | 10/10 | 8/10 | 7/10 | 4/10 |
| 0.3 kg | 8/10 | 5/10 | 1/10 | 0/10 |
| 0.35 kg | 8/10 | 4/10 | 5/10 | 2/10 |
| 0.4 kg | 6/10 | 3/10 | 2/10 | 1/10 |
| all 0.2-0.4 kg | 84 % [71, 92] | 58 % [44, 71] | 44 % [31, 58] | 24 % [14, 37] |

### L1 (tuned)

| Mass | 2.1 m/s (7 %) | 2.8 m/s (9 %) | 3.4 m/s (12 %) | 4.1 m/s (14 %) |
|---|---|---|---|---|
| 0.2 kg | 10/10 | 9/10 | 6/10 | 5/10 |
| 0.25 kg | 10/10 | 10/10 | 6/10 | 4/10 |
| 0.3 kg | 9/10 | 8/10 | 2/10 | 1/10 |
| 0.35 kg | 8/10 | 6/10 | 3/10 | 3/10 |
| 0.4 kg | 8/10 | 4/10 | 3/10 | 3/10 |
| all 0.2-0.4 kg | 90 % [79, 96] | 74 % [60, 84] | 40 % [28, 54] | 32 % [21, 46] |

### Neural-Fly (tuned)

| Mass | 2.1 m/s (7 %) | 2.8 m/s (9 %) | 3.4 m/s (12 %) | 4.1 m/s (14 %) |
|---|---|---|---|---|
| 0.2 kg | 10/10 | 10/10 | 5/10 | 3/10 |
| 0.25 kg | 10/10 | 10/10 | 4/10 | 2/10 |
| 0.3 kg | 8/10 | 5/10 | 1/10 | 0/10 |
| 0.35 kg | 7/10 | 5/10 | 5/10 | 2/10 |
| 0.4 kg | 6/10 | 4/10 | 3/10 | 1/10 |
| all 0.2-0.4 kg | 82 % [69, 90] | 68 % [54, 79] | 36 % [24, 50] | 16 % [8, 29] |

### PID + I (tuned)

| Mass | 2.1 m/s (7 %) | 2.8 m/s (9 %) | 3.4 m/s (12 %) | 4.1 m/s (14 %) |
|---|---|---|---|---|
| 0.2 kg | 9/10 | 10/10 | 3/10 | 2/10 |
| 0.25 kg | 8/10 | 9/10 | 2/10 | 1/10 |
| 0.3 kg | 8/10 | 6/10 | 2/10 | 0/10 |
| 0.35 kg | 7/10 | 5/10 | 4/10 | 0/10 |
| 0.4 kg | 6/10 | 2/10 | 3/10 | 0/10 |
| all 0.2-0.4 kg | 76 % [63, 86] | 64 % [50, 76] | 28 % [17, 42] | 6 % [2, 16] |

### NMPC + DOB (tuned) + prior03_w

| Mass | 2.1 m/s (7 %) | 2.8 m/s (9 %) | 3.4 m/s (12 %) | 4.1 m/s (14 %) |
|---|---|---|---|---|
| 0.2 kg | 10/10 | 10/10 | 8/10 | 5/10 |
| 0.25 kg | 10/10 | 10/10 | 8/10 | 2/10 |
| 0.3 kg | 9/10 | 9/10 | 6/10 | 3/10 |
| 0.35 kg | 8/10 | 7/10 | 4/10 | 2/10 |
| 0.4 kg | 8/10 | 5/10 | 3/10 | 1/10 |
| all 0.2-0.4 kg | 90 % [79, 96] | 82 % [69, 90] | 58 % [44, 71] | 26 % [16, 40] |

### INDI (tuned) + prior03_w

| Mass | 2.1 m/s (7 %) | 2.8 m/s (9 %) | 3.4 m/s (12 %) | 4.1 m/s (14 %) |
|---|---|---|---|---|
| 0.2 kg | 10/10 | 8/10 | 6/10 | 4/10 |
| 0.25 kg | 10/10 | 7/10 | 7/10 | 3/10 |
| 0.3 kg | 9/10 | 8/10 | 4/10 | 1/10 |
| 0.35 kg | 8/10 | 4/10 | 4/10 | 2/10 |
| 0.4 kg | 7/10 | 3/10 | 1/10 | 0/10 |
| all 0.2-0.4 kg | 88 % [76, 94] | 60 % [46, 72] | 44 % [31, 58] | 20 % [11, 33] |

### L1 (tuned) + prior03_w

| Mass | 2.1 m/s (7 %) | 2.8 m/s (9 %) | 3.4 m/s (12 %) | 4.1 m/s (14 %) |
|---|---|---|---|---|
| 0.2 kg | 10/10 | 9/10 | 7/10 | 6/10 |
| 0.25 kg | 10/10 | 8/10 | 8/10 | 4/10 |
| 0.3 kg | 8/10 | 8/10 | 5/10 | 3/10 |
| 0.35 kg | 7/10 | 6/10 | 4/10 | 3/10 |
| 0.4 kg | 8/10 | 4/10 | 4/10 | 4/10 |
| all 0.2-0.4 kg | 86 % [74, 93] | 70 % [56, 81] | 56 % [42, 69] | 40 % [28, 54] |

### Neural-Fly (tuned) + prior03_w

| Mass | 2.1 m/s (7 %) | 2.8 m/s (9 %) | 3.4 m/s (12 %) | 4.1 m/s (14 %) |
|---|---|---|---|---|
| 0.2 kg | 10/10 | 7/10 | 4/10 | 0/10 |
| 0.25 kg | 10/10 | 7/10 | 6/10 | 0/10 |
| 0.3 kg | 8/10 | 7/10 | 2/10 | 1/10 |
| 0.35 kg | 8/10 | 5/10 | 6/10 | 0/10 |
| 0.4 kg | 8/10 | 4/10 | 4/10 | 0/10 |
| all 0.2-0.4 kg | 88 % [76, 94] | 60 % [46, 72] | 44 % [31, 58] | 2 % [0, 10] |

### PID + I (tuned) + prior03_w

| Mass | 2.1 m/s (7 %) | 2.8 m/s (9 %) | 3.4 m/s (12 %) | 4.1 m/s (14 %) |
|---|---|---|---|---|
| 0.2 kg | 10/10 | 9/10 | 2/10 | 1/10 |
| 0.25 kg | 9/10 | 9/10 | 3/10 | 2/10 |
| 0.3 kg | 8/10 | 7/10 | 4/10 | 1/10 |
| 0.35 kg | 6/10 | 4/10 | 4/10 | 0/10 |
| 0.4 kg | 7/10 | 2/10 | 3/10 | 0/10 |
| all 0.2-0.4 kg | 80 % [67, 89] | 62 % [48, 74] | 32 % [21, 46] | 8 % [3, 19] |

## Reliability thresholds (logistic reliability curve over RMS wind speed, cluster-bootstrap 95 % CI; no extrapolation)

| Configuration | Tested range (m/s) | w90 pooled 0.2-0.4 kg | w95 pooled | w90 at 0.2 kg | w90 at 0.25 kg | w90 at 0.3 kg | w90 at 0.35 kg | w90 at 0.4 kg |
|---|---|---|---|---|---|---|---|---|
| V4 | 0.0-4.1 | 2.61 m/s [2.29, 2.96] | 2.16 m/s [1.76, 2.57] | 2.95 m/s [2.52, 3.46] | 2.77 m/s [2.25, 3.39] | 2.69 m/s [1.81, 4.09] | 2.57 m/s [2.07, 3.05] | 2.21 m/s [1.48, 2.97] |
| NMPC + DOB (tuned) | 2.1-4.1 | below the tested range (< 2.1 m/s) | below the tested range (< 2.1 m/s) | 3.01 m/s [2.36, 4.10] | 3.05 m/s [2.49, 4.08] | 2.22 m/s [0.79, 3.10] | below the tested range (< 2.1 m/s) | below the tested range (< 2.1 m/s) |
| INDI (tuned) | 2.1-4.1 | below the tested range (< 2.1 m/s) | below the tested range (< 2.1 m/s) | 2.85 m/s [2.27, 3.49] | 2.61 m/s [2.08, 3.29] | below the tested range (< 2.1 m/s) | below the tested range (< 2.1 m/s) | below the tested range (< 2.1 m/s) |
| L1 (tuned) | 2.1-4.1 | below the tested range (< 2.1 m/s) | below the tested range (< 2.1 m/s) | 2.72 m/s [1.89, 3.30] | 3.01 m/s [2.69, 3.49] | 2.23 m/s [1.57, 2.76] | below the tested range (< 2.1 m/s) | below the tested range (< 2.1 m/s) |
| Neural-Fly (tuned) | 2.1-4.1 | below the tested range (< 2.1 m/s) | below the tested range (< 2.1 m/s) | 2.92 m/s [2.61, 3.43] | 2.87 m/s [2.56, 3.42] | below the tested range (< 2.1 m/s) | below the tested range (< 2.1 m/s) | below the tested range (< 2.1 m/s) |
| PID + I (tuned) | 2.1-4.1 | below the tested range (< 2.1 m/s) | below the tested range (< 2.1 m/s) | 2.49 m/s [1.83, 3.13] | 2.10 m/s [0.93, 3.05] | below the tested range (< 2.1 m/s) | below the tested range (< 2.1 m/s) | below the tested range (< 2.1 m/s) |
| NMPC + DOB (tuned) + prior03_w | 2.1-4.1 | 2.25 m/s [1.43, 2.86] | below the tested range (< 2.1 m/s) | 3.31 m/s [2.97, 4.11] | 3.30 m/s [3.02, 4.09] | 2.42 m/s [0.42, 3.49] | below the tested range (< 2.1 m/s) | below the tested range (< 2.1 m/s) |
| INDI (tuned) + prior03_w | 2.1-4.1 | below the tested range (< 2.1 m/s) | below the tested range (< 2.1 m/s) | 2.51 m/s [1.47, 3.26] | 2.42 m/s [1.50, 3.14] | 2.27 m/s [1.64, 2.95] | below the tested range (< 2.1 m/s) | below the tested range (< 2.1 m/s) |
| L1 (tuned) + prior03_w | 2.1-4.1 | below the tested range (< 2.1 m/s) | below the tested range (< 2.1 m/s) | 2.84 m/s [1.76, 3.48] | 2.72 m/s [1.77, 3.31] | below the tested range (< 2.1 m/s) | below the tested range (< 2.1 m/s) | below the tested range (< 2.1 m/s) |
| Neural-Fly (tuned) + prior03_w | 2.1-4.1 | below the tested range (< 2.1 m/s) | below the tested range (< 2.1 m/s) | 2.50 m/s [2.23, 3.02] | 2.56 m/s [2.10, 3.36] | below the tested range (< 2.1 m/s) | below the tested range (< 2.1 m/s) | below the tested range (< 2.1 m/s) |
| PID + I (tuned) + prior03_w | 2.1-4.1 | below the tested range (< 2.1 m/s) | below the tested range (< 2.1 m/s) | 2.66 m/s [2.26, 3.40] | 2.31 m/s [0.29, 3.40] | below the tested range (< 2.1 m/s) | below the tested range (< 2.1 m/s) | below the tested range (< 2.1 m/s) |

Per-mass w95 values are in `medium_payload_envelope_final.json`.
Reading rule: a threshold marked 'below the tested range' means the controller is already below the target at its lowest tested level. For the tuned competitors, the lowest tested level is x1.5 (2.1 m/s), because calm and x1 were flown only with their frozen settings.

<!-- Cups_Y1106 -->
