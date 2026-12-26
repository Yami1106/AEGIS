# Statistics: ours against every compared method

Finished: share of flights, 95 % Wilson interval. McNemar: exact test on the same flights (ours finished / the other crashed vs the reverse). Tracking: paired flights (finished by all five damped methods), Wilcoxon signed-rank test; effect size given as the median paired difference.

## Development seeds 300-319, wind x2, heavy 0.3-0.5 kg (120 flights; 46 paired)

| Method | Finished [95 % CI] | McNemar: ours only / other only, p | Tracking, paired median | Median paired difference vs ours, Wilcoxon p |
|---|---|---|---|---|
| Ours | 73 % [65-80] |  | 18.2 cm |  |
| Neural-Fly | 55 % [46-64] | 26 / 4, p = 6e-05 | 24.8 cm | +6.0 cm, p = 4e-10 |
| L1 | 52 % [44-61] | 30 / 5, p = 2e-05 | 21.6 cm | +3.4 cm, p = 5e-10 |
| INDI | 55 % [46-64] | 27 / 5, p = 0.0001 | 24.2 cm | +5.1 cm, p = 5e-10 |
| PID-I | 50 % [41-59] | 31 / 3, p = 8e-07 | 30.4 cm | +12.9 cm, p = 3e-14 |
| L1 (no damping) | 43 % [35-52] | 38 / 2, p = 1e-09 | - |  |
| INDI (no damping) | 45 % [36-54] | 37 / 3, p = 2e-08 | - |  |
| PID-I (no damping) | 43 % [35-52] | 38 / 2, p = 1e-09 | - |  |
| Ours, true wind+mass | 80 % [72-86] | 4 / 12, p = 0.08 | - |  |

## Development seeds 300-319, wind x2, all loads (200 flights; 120 paired)

| Method | Finished [95 % CI] | McNemar: ours only / other only, p | Tracking, paired median | Median paired difference vs ours, Wilcoxon p |
|---|---|---|---|---|
| Ours | 82 % [77-87] |  | 18.3 cm |  |
| Neural-Fly | 70 % [63-76] | 29 / 4, p = 1e-05 | 20.9 cm | +1.3 cm, p = 4e-07 |
| L1 | 69 % [62-75] | 32 / 5, p = 7e-06 | 19.8 cm | +0.1 cm, p = 0.02 |
| INDI | 70 % [63-76] | 30 / 5, p = 2e-05 | 20.6 cm | +1.1 cm, p = 2e-05 |
| PID-I | 68 % [61-74] | 33 / 3, p = 2e-07 | 29.0 cm | +10.2 cm, p = 4e-21 |
| L1 (no damping) | 63 % [56-69] | 41 / 2, p = 2e-10 | - |  |
| INDI (no damping) | 64 % [58-71] | 39 / 3, p = 6e-09 | - |  |
| PID-I (no damping) | 64 % [57-70] | 39 / 2, p = 8e-10 | - |  |
| Ours, true wind+mass | 86 % [81-91] | 5 / 13, p = 0.1 | - |  |

## Development seeds 300-319, wind x1, all loads (200 flights; 179 paired)

| Method | Finished [95 % CI] | McNemar: ours only / other only, p | Tracking, paired median | Median paired difference vs ours, Wilcoxon p |
|---|---|---|---|---|
| Ours | 98 % [94-99] |  | 11.9 cm |  |
| Neural-Fly | 91 % [86-94] | 14 / 1, p = 0.001 | 14.2 cm | +2.0 cm, p = 1e-23 |
| L1 | 96 % [92-98] | 5 / 2, p = 0.5 | 12.8 cm | +0.5 cm, p = 5e-10 |
| INDI | 94 % [89-96] | 9 / 1, p = 0.02 | 13.9 cm | +1.4 cm, p = 3e-21 |
| PID-I | 95 % [91-97] | 6 / 1, p = 0.1 | 16.0 cm | +3.9 cm, p = 2e-21 |
| L1 (no damping) | 96 % [92-98] | 6 / 2, p = 0.3 | - |  |
| INDI (no damping) | 86 % [80-90] | 24 / 0, p = 1e-07 | - |  |
| PID-I (no damping) | 94 % [90-97] | 8 / 1, p = 0.04 | - |  |
| Ours, true wind+mass | 98 % [95-99] | 1 / 2, p = 1 | - |  |

## Test seeds 200-204 (run once), wind x2, heavy 0.3-0.5 kg (30 flights; 10 paired)

| Method | Finished [95 % CI] | McNemar: ours only / other only, p | Tracking, paired median | Median paired difference vs ours, Wilcoxon p |
|---|---|---|---|---|
| Ours | 73 % [56-86] |  | 17.0 cm |  |
| Neural-Fly | 43 % [27-61] | 9 / 0, p = 0.004 | 21.6 cm | +6.5 cm, p = 0.002 |
| L1 | 53 % [36-70] | 7 / 1, p = 0.07 | 18.9 cm | +2.7 cm, p = 0.01 |
| INDI | 40 % [25-58] | 10 / 0, p = 0.002 | 21.0 cm | +4.9 cm, p = 0.002 |
| PID-I | 50 % [33-67] | 7 / 0, p = 0.02 | 26.9 cm | +10.3 cm, p = 0.002 |
| L1 (no damping) | 50 % [33-67] | 7 / 0, p = 0.02 | - |  |
| INDI (no damping) | 37 % [22-54] | 11 / 0, p = 0.001 | - |  |
| PID-I (no damping) | 37 % [22-54] | 11 / 0, p = 0.001 | - |  |
| Ours, true wind+mass | 77 % [59-88] | 1 / 2, p = 1 | - |  |

## Test seeds 200-204 (run once), wind x2, all loads (50 flights; 29 paired)

| Method | Finished [95 % CI] | McNemar: ours only / other only, p | Tracking, paired median | Median paired difference vs ours, Wilcoxon p |
|---|---|---|---|---|
| Ours | 84 % [71-92] |  | 20.2 cm |  |
| Neural-Fly | 64 % [50-76] | 10 / 0, p = 0.002 | 23.6 cm | +2.9 cm, p = 0.0007 |
| L1 | 70 % [56-81] | 8 / 1, p = 0.04 | 22.0 cm | +1.0 cm, p = 0.04 |
| INDI | 62 % [48-74] | 11 / 0, p = 0.001 | 23.0 cm | +2.4 cm, p = 0.005 |
| PID-I | 70 % [56-81] | 7 / 0, p = 0.02 | 32.2 cm | +10.1 cm, p = 2e-07 |
| L1 (no damping) | 70 % [56-81] | 7 / 0, p = 0.02 | - |  |
| INDI (no damping) | 60 % [46-72] | 12 / 0, p = 0.0005 | - |  |
| PID-I (no damping) | 62 % [48-74] | 11 / 0, p = 0.001 | - |  |
| Ours, true wind+mass | 86 % [74-93] | 1 / 2, p = 1 | - |  |

## Test seeds 200-204 (run once), wind x1, all loads (50 flights; 44 paired)

| Method | Finished [95 % CI] | McNemar: ours only / other only, p | Tracking, paired median | Median paired difference vs ours, Wilcoxon p |
|---|---|---|---|---|
| Ours | 98 % [90-100] |  | 12.4 cm |  |
| Neural-Fly | 90 % [79-96] | 4 / 0, p = 0.1 | 15.7 cm | +2.1 cm, p = 6e-09 |
| L1 | 96 % [87-99] | 1 / 0, p = 1 | 13.6 cm | +0.8 cm, p = 2e-05 |
| INDI | 92 % [81-97] | 3 / 0, p = 0.2 | 15.1 cm | +1.6 cm, p = 3e-08 |
| PID-I | 96 % [87-99] | 1 / 0, p = 1 | 16.8 cm | +4.1 cm, p = 1e-05 |
| L1 (no damping) | 92 % [81-97] | 3 / 0, p = 0.2 | - |  |
| INDI (no damping) | 78 % [65-87] | 10 / 0, p = 0.002 | - |  |
| PID-I (no damping) | 92 % [81-97] | 4 / 1, p = 0.4 | - |  |
| Ours, true wind+mass | 98 % [90-100] | 0 / 0, p = 1 | - |  |

## Neural-Fly's learned model (held-out seeds 414-415, predicting the next 0.1 s)

Neural-Fly 0.92 N, constant fitted on the same 0.5 s 0.86 N, constant from the last 0.1 s 1.06 N, zero 1.10 N (RMS).

