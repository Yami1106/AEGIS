# Why V4 ranks sixth on AdaptiveQuadBench: diagnosis (seed 42, stored results, nothing re-flown)

Ranking rule unchanged (pre-registered, Addendum G): per cell, controllers ranked by median per-trial RMSE (trial beyond 5 m = worst); overall = mean rank over the 21 cells.

## 1. Overall

| Place | Controller | Mean rank | Cells ranked 1st / 2nd / last |
|---|---|---|---|
| 1 | INDI | 2.19 | 12 / 0 / 0 |
| 2 | MPC | 3.86 | 0 / 1 / 0 |
| 3 | L1-MPC | 3.86 | 3 / 7 / 0 |
| 4 | L1-geo | 4.19 | 2 / 3 / 0 |
| 5 | xadap | 4.38 | 0 / 6 / 1 |
| 6 | V4 | 5.19 | 0 / 4 / 0 |
| 7 | V1 | 6.43 | 4 / 0 / 7 |
| 8 | geo-a | 7.10 | 0 / 0 / 7 |
| 9 | geo | 7.81 | 0 / 0 / 6 |

## 2. Every cell: V4's rank and the gap to the leaders

Ratio = V4 median RMSE / that controller's. 'Needed for 2nd' = the factor V4's median RMSE must be multiplied by to rank 2nd in that cell (everyone else unchanged).

| Cell | V4 rank | V4 (m) | Best (m) | 2nd (m) | V4 / INDI | V4 / MPC | V4 / L1-MPC | Needed for 2nd | V4 trials beyond 1 m |
|---|---|---|---|---|---|---|---|---|---|
| no - random | 5 | 0.046 | 0.028 (INDI) | 0.035 (L1-MPC) | 1.7 | 1.2 | 1.3 | 0.61 | 0 |
| no - hover | 7 | 0.025 | 0.003 (L1-geo) | 0.003 (L1-MPC) | 2.7 | 6.7 | 7.4 | 0.13 | 0 |
| no - circle | 4 | 0.282 | 0.213 (INDI) | 0.237 (xadap) | 1.3 | 1.2 | 0.9 | 0.76 | 0 |
| wind - random | 2 | 0.060 | 0.056 (V1) | 0.065 (L1-MPC) | 0.9 | 0.8 | 0.9 | 1.00 | 0 |
| wind - hover | 2 | 0.044 | 0.042 (V1) | 0.050 (L1-MPC) | 0.7 | 0.7 | 0.9 | 1.00 | 0 |
| wind - circle | 4 | 0.288 | 0.221 (INDI) | 0.245 (xadap) | 1.3 | 1.2 | 0.7 | 0.77 | 0 |
| uncertainty - random | 7 | 0.049 | 0.028 (INDI) | 0.035 (L1-MPC) | 1.7 | 1.0 | 1.4 | 0.58 | 0 |
| uncertainty - hover | 6 | 0.031 | 0.003 (L1-geo) | 0.003 (L1-MPC) | 3.2 | 1.1 | 9.2 | 0.11 | 0 |
| uncertainty - circle | 4 | 0.284 | 0.213 (INDI) | 0.237 (xadap) | 1.3 | 1.1 | 0.4 | 0.75 | 0 |
| force - random | 2 | 0.070 | 0.065 (V1) | 0.073 (L1-MPC) | 0.8 | 0.9 | 1.0 | 1.00 | 0 |
| force - hover | 2 | 0.051 | 0.046 (V1) | 0.055 (L1-MPC) | 0.7 | 0.9 | 0.9 | 1.00 | 0 |
| force - circle | 4 | 0.288 | 0.225 (INDI) | 0.248 (MPC) | 1.3 | 1.2 | 0.9 | 0.78 | 0 |
| torque - random | 7 | 0.153 | 0.028 (INDI) | 0.034 (L1-MPC) | 5.4 | 3.4 | 4.5 | 0.19 | 6 |
| torque - hover | 7 | 0.117 | 0.003 (L1-MPC) | 0.004 (L1-geo) | 12.4 | 5.9 | 34.1 | 0.03 | 1 |
| torque - circle | 5 | 0.303 | 0.213 (INDI) | 0.241 (xadap) | 1.4 | 1.2 | 0.9 | 0.70 | 0 |
| rotoreff - random | 7 | 0.220 | 0.028 (INDI) | 0.035 (L1-MPC) | 7.8 | 2.5 | 6.2 | 0.13 | 18 |
| rotoreff - hover | 7 | 0.200 | 0.004 (L1-MPC) | 0.007 (L1-geo) | 20.4 | 2.5 | 56.3 | 0.02 | 8 |
| rotoreff - circle | 6 | 0.527 | 0.214 (INDI) | 0.237 (xadap) | 2.5 | 2.0 | 0.6 | 0.41 | 38 |
| payload - random | 7 | 0.147 | 0.027 (INDI) | 0.034 (L1-MPC) | 5.5 | 2.2 | 4.3 | 0.18 | 19 |
| payload - hover | 7 | 0.192 | 0.004 (L1-MPC) | 0.005 (L1-geo) | 18.5 | 3.3 | 51.4 | 0.02 | 16 |
| payload - circle | 7 | 0.391 | 0.212 (INDI) | 0.235 (xadap) | 1.8 | 1.6 | 1.1 | 0.54 | 26 |

## 3. Where the rank is lost

Rank points above 2nd place = sum over cells of (V4 rank - 2). Total V4 rank points: 109 (mean 5.19); the current 2nd place has mean 3.86.

| Group | Cells | V4 mean rank | Rank points above 2nd | Share of the deficit |
|---|---|---|---|---|
| trajectory = random | 7 | 5.29 | 23 | 34 % |
| trajectory = hover | 7 | 5.43 | 24 | 36 % |
| trajectory = circle | 7 | 4.86 | 20 | 30 % |
| experiment = no | 3 | 5.33 | 10 | 15 % |
| experiment = wind | 3 | 2.67 | 2 | 3 % |
| experiment = uncertainty | 3 | 5.67 | 11 | 16 % |
| experiment = force | 3 | 2.67 | 2 | 3 % |
| experiment = torque | 3 | 6.33 | 13 | 19 % |
| experiment = rotoreff | 3 | 6.67 | 14 | 21 % |
| experiment = payload | 3 | 7.00 | 15 | 22 % |

## 4. What would it take to reach the top two (everyone else unchanged)

Each row scales V4's per-trial RMSE in the named cells by a factor and re-ranks all nine controllers with the same rule. Trials beyond 5 m stay failures unless stated.

| Scenario | V4 mean rank | V4 place | 2nd place mean rank |
|---|---|---|---|
| as flown | 5.19 | 6 | 3.86 |
| all cells x 0.8 | 3.95 | 3 | 3.90 |
| all cells x 0.7 | 3.48 | 2 | 3.48 |
| all cells x 0.6 | 3.14 | 2 | 3.14 |
| all cells x 0.5 | 2.90 | 2 | 2.90 |
| all cells x 0.4 | 2.71 | 2 | 2.71 |
| all cells x 0.3 | 2.33 | 1 | 2.71 |
| random cells only x 0.5 | 4.48 | 6 | 3.95 |
| random cells only x 0.2 | 3.95 | 2 | 3.95 |
| random cells only x 0.1 | 3.76 | 2 | 3.76 |
| hover cells only x 0.5 | 4.76 | 6 | 3.86 |
| hover cells only x 0.2 | 4.52 | 6 | 3.86 |
| hover cells only x 0.1 | 4.14 | 4 | 3.95 |
| circle cells only x 0.5 | 4.05 | 3 | 3.90 |
| circle cells only x 0.2 | 3.90 | 2 | 3.90 |
| circle cells only x 0.1 | 3.90 | 2 | 3.90 |
| torque / rotor-efficiency / payload cells matched to INDI | 3.48 | 2 | 3.48 |
| hover cells matched to INDI | 4.81 | 6 | 3.76 |
| circle cells matched to INDI | 4.24 | 4 | 3.90 |
| hover + torque-type matched to INDI | 3.52 | 2 | 3.52 |
| every cell matched to INDI | 3.00 | 2 | 3.00 |
| every cell 1 % better than INDI | 2.00 | 1 | 3.00 |
| every cell = the better of V4 and 0.99 x the 2nd-best competitor | 2.00 | 1 | 2.43 |

**Cheapest path to 2nd place** (greedy: each step moves V4 up one place in the cell needing the smallest relative RMSE reduction): 26 single-place moves, ending at mean rank 3.95 (2nd place 3.95).

| Step | Cell | RMSE factor needed |
|---|---|---|
| 1 | torque - circle | 0.98 |
| 2 | uncertainty - random | 0.97 |
| 3 | uncertainty - random | 0.98 |
| 4 | uncertainty - random | 0.99 |
| 5 | uncertainty - random | 0.98 |
| 6 | payload - random | 0.95 |
| 7 | uncertainty - hover | 0.95 |
| 8 | wind - hover | 0.94 |
| 9 | no - hover | 0.93 |
| 10 | payload - circle | 0.93 |
| 11 | payload - circle | 0.94 |
| 12 | force - random | 0.92 |
| 13 | wind - random | 0.92 |
| 14 | uncertainty - hover | 0.92 |
| 15 | no - random | 0.90 |
| 16 | no - random | 0.94 |
| 17 | force - hover | 0.90 |
| 18 | force - circle | 0.88 |
| 19 | force - circle | 0.97 |
| 20 | force - circle | 0.91 |
| 21 | no - random | 0.88 |
| 22 | payload - circle | 0.86 |
| 23 | uncertainty - circle | 0.86 |
| 24 | uncertainty - circle | 0.96 |
| 25 | uncertainty - circle | 0.90 |
| 26 | wind - circle | 0.85 |

## 5. Reliability and actuator use

| Controller | Trials beyond 1 m (of 2100) | beyond 5 m | Mean saturation (%) | Median heading error (deg) |
|---|---|---|---|---|
| INDI | 1 | 0 | 0.65 | 0.24 |
| MPC | 1 | 0 | 0.19 | 2.23 |
| L1-MPC | 196 | 58 | 14.13 | 0.25 |
| L1-geo | 2 | 1 | 0.34 | 0.23 |
| xadap | 0 | 0 | 0.00 | 13.31 |
| V4 | 132 | 4 | 0.23 | 1.31 |
| V1 | 844 | 123 | 0.22 | 1.14 |
| geo-a | 39 | 24 | 1.39 | 0.58 |
| geo | 199 | 25 | 1.03 | 1.63 |
<!-- Cups_Y1106 -->
