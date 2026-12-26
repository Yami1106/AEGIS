# Specialised tuning of the competitors (development seeds 340-349; protocol `specialised_benchmark_protocol.md`)

40 candidates per competitor (candidate 0 = its frozen setting; 39 scrambled-Sobol points, seed 1) x 60 missions (line and zigzag x 0.2 / 0.3 / 0.4 kg x 10 seeds, gusts x2.5). Rule: most deliveries, then lower median tracking RMSE, then lower index. V4 is not retuned.

## NMPC + DOB

Frozen setting (candidate 0): 28 of 60 delivered, completed 33, median RMSE 40.1 cm.
**Selected: candidate 3**: 29 of 60, median RMSE 33.4 cm. Setting: `{"w_pos": 12.6187, "w_acc": 0.5993, "k_dob": 5.2537, "zeta": 1.2118}`.

| Rank | Candidate | Delivered | Completed | Median RMSE (cm) |
|---|---|---|---|---|
| 1 | 3 | 29 | 43 | 33.4 |
| 2 | 0 | 28 | 33 | 40.1 |
| 3 | 1 | 24 | 32 | 40.6 |
| 4 | 37 | 23 | 39 | 33.3 |
| 5 | 13 | 21 | 37 | 32.9 |

## INDI

Frozen setting (candidate 0): 18 of 60 delivered, completed 22, median RMSE 28.4 cm.
**Selected: candidate 4**: 28 of 60, median RMSE 27.0 cm. Setting: `{"fc": 5.5965, "zeta": 0.9927, "cap_g": 0.3002}`.

| Rank | Candidate | Delivered | Completed | Median RMSE (cm) |
|---|---|---|---|---|
| 1 | 4 | 28 | 31 | 27.0 |
| 2 | 28 | 27 | 43 | 25.7 |
| 3 | 14 | 26 | 29 | 27.5 |
| 4 | 12 | 25 | 39 | 25.8 |
| 5 | 34 | 24 | 40 | 25.3 |

## L1

Frozen setting (candidate 0): 27 of 60 delivered, completed 28, median RMSE 27.0 cm.
**Selected: candidate 33**: 33 of 60, median RMSE 24.7 cm. Setting: `{"a": 3.2382, "wc": 38.4831, "zeta": 0.7576, "cap_g": 0.4148}`.

| Rank | Candidate | Delivered | Completed | Median RMSE (cm) |
|---|---|---|---|---|
| 1 | 33 | 33 | 39 | 24.7 |
| 2 | 9 | 32 | 33 | 24.5 |
| 3 | 27 | 32 | 38 | 26.1 |
| 4 | 7 | 31 | 39 | 27.5 |
| 5 | 15 | 30 | 39 | 28.5 |

## Neural-Fly

Frozen setting (candidate 0): 10 of 60 delivered, completed 10, median RMSE 32.6 cm.
**Selected: candidate 16**: 22 of 60, median RMSE 28.7 cm. Setting: `{"q": 2.1932, "ks": 0.3322, "r": 0.941, "lam": 0.0088, "zeta": 1.016, "cap_g": 0.3656}`.

| Rank | Candidate | Delivered | Completed | Median RMSE (cm) |
|---|---|---|---|---|
| 1 | 16 | 22 | 32 | 28.7 |
| 2 | 34 | 21 | 25 | 29.1 |
| 3 | 32 | 20 | 36 | 27.2 |
| 4 | 7 | 18 | 36 | 25.6 |
| 5 | 25 | 17 | 34 | 27.6 |

## PID + I

Frozen setting (candidate 0): 4 of 60 delivered, completed 4, median RMSE 38.1 cm.
**Selected: candidate 32**: 21 of 60, median RMSE 33.6 cm. Setting: `{"ki": 0.2209, "a_max": 3.273, "zeta": 1.2054, "cap_g": 0.5834}`.

| Rank | Candidate | Delivered | Completed | Median RMSE (cm) |
|---|---|---|---|---|
| 1 | 32 | 21 | 32 | 33.6 |
| 2 | 25 | 20 | 29 | 33.4 |
| 3 | 4 | 19 | 30 | 32.8 |
| 4 | 35 | 19 | 30 | 33.2 |
| 5 | 5 | 19 | 34 | 35.4 |

<!-- Cups_Y1106 -->
