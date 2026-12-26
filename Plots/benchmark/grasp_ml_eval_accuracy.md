# Rapid mass estimation: accuracy by horizon and initial prior (equal training: 840 missions, seeds 2000-2029)

Mean absolute error (g) on the selection set (seeds 3000-3009, 880 missions: eleven masses incl. four never trained, gusts x1/x2 and two unseen steady winds). 'No prior' = no initial payload compensation. CI: paired cluster bootstrap over the 10 test seeds; negative = lower error than the physics estimate. The 0.3 kg rows are retrained here on the same 840 missions (the earlier table used 1400).

## Prior p03 (0.3 kg)

| h (ms) | physics | ridge (direct) | MLP (direct) | XGBoost (direct) | residual ridge | residual XGBoost | residual ridge vs physics [95 % CI] | residual vs direct ridge [95 % CI] | residual ridge: unseen masses / unseen winds |
|---|---|---|---|---|---|---|---|---|---|
| 50 | 32.9 | 29.6 | 34.1 | 33.3 | 27.5 | 28.5 | -5.4 [-9.6, -1.6] | -2.1 [-3.2, -0.8] | 26.9 / 27.5 |
| 100 | 23.9 | 19.1 | 24.4 | 18.6 | 15.6 | 17.4 | -8.3 [-12.0, -4.4] | -3.6 [-5.7, -1.1] | 14.2 / 15.6 |
| 150 | 20.0 | 15.5 | 25.5 | 18.1 | 14.8 | 14.8 | -5.3 [-8.1, -2.5] | -0.8 [-2.6, +1.0] | 15.1 / 14.3 |
| 200 | 17.8 | 12.1 | 24.8 | 20.0 | 12.4 | 13.0 | -5.5 [-8.3, -2.6] | +0.3 [-1.5, +2.0] | 13.3 / 11.9 |
| 300 | 16.0 | 10.6 | 26.2 | 19.6 | 11.5 | 11.5 | -4.5 [-6.9, -2.0] | +1.0 [-0.6, +2.4] | 11.8 / 11.2 |

## Prior p00 (no compensation)

| h (ms) | physics | ridge (direct) | MLP (direct) | XGBoost (direct) | residual ridge | residual XGBoost | residual ridge vs physics [95 % CI] | residual vs direct ridge [95 % CI] | residual ridge: unseen masses / unseen winds |
|---|---|---|---|---|---|---|---|---|---|
| 50 | 37.1 | 30.8 | 32.9 | 33.6 | 29.5 | 33.8 | -7.5 [-10.1, -5.1] | -1.3 [-2.8, +0.2] | 28.9 / 29.9 |
| 100 | 25.8 | 22.0 | 26.3 | 18.6 | 18.3 | 18.3 | -7.5 [-9.7, -5.0] | -3.7 [-6.0, -1.0] | 16.3 / 17.9 |
| 150 | 20.4 | 19.3 | 27.9 | 16.6 | 15.8 | 13.9 | -4.5 [-6.4, -2.7] | -3.5 [-6.3, -0.7] | 15.1 / 15.3 |
| 200 | 17.0 | 15.1 | 25.1 | 17.0 | 13.8 | 12.6 | -3.2 [-5.1, -1.5] | -1.2 [-2.9, +0.5] | 13.7 / 13.5 |
| 300 | 21.0 | 10.7 | 28.9 | 18.0 | 11.4 | 10.8 | -9.7 [-12.1, -7.4] | +0.7 [-0.8, +2.1] | 11.3 / 10.8 |

## Prior p015 (0.15 kg)

| h (ms) | physics | ridge (direct) | MLP (direct) | XGBoost (direct) | residual ridge | residual XGBoost | residual ridge vs physics [95 % CI] | residual vs direct ridge [95 % CI] | residual ridge: unseen masses / unseen winds |
|---|---|---|---|---|---|---|---|---|---|
| 50 | 33.6 | 29.9 | 33.9 | 34.1 | 28.5 | 30.6 | -5.1 [-8.4, -2.1] | -1.4 [-2.6, -0.1] | 27.8 / 28.8 |
| 100 | 23.2 | 21.2 | 24.7 | 18.6 | 17.1 | 17.0 | -6.1 [-8.8, -3.2] | -4.1 [-6.2, -1.5] | 15.2 / 16.9 |
| 150 | 18.8 | 16.7 | 25.3 | 17.7 | 15.9 | 14.2 | -2.9 [-5.2, -0.5] | -0.8 [-2.4, +0.6] | 15.9 / 15.6 |
| 200 | 16.3 | 13.3 | 25.4 | 18.9 | 14.1 | 13.0 | -2.3 [-4.5, +0.1] | +0.8 [-0.9, +2.3] | 14.7 / 13.9 |
| 300 | 14.6 | 11.1 | 28.0 | 19.4 | 11.0 | 11.3 | -3.6 [-5.4, -2.0] | -0.1 [-2.2, +1.9] | 11.3 / 10.6 |

## Prior p045 (0.45 kg)

| h (ms) | physics | ridge (direct) | MLP (direct) | XGBoost (direct) | residual ridge | residual XGBoost | residual ridge vs physics [95 % CI] | residual vs direct ridge [95 % CI] | residual ridge: unseen masses / unseen winds |
|---|---|---|---|---|---|---|---|---|---|
| 50 | 34.4 | 29.4 | 34.1 | 33.0 | 26.8 | 28.5 | -7.6 [-11.9, -3.7] | -2.6 [-3.6, -1.5] | 26.2 / 26.3 |
| 100 | 27.1 | 19.6 | 25.2 | 18.9 | 16.9 | 18.2 | -10.2 [-14.9, -5.5] | -2.7 [-3.8, -1.6] | 16.0 / 16.4 |
| 150 | 23.6 | 15.7 | 24.6 | 17.6 | 14.3 | 15.4 | -9.3 [-12.5, -6.4] | -1.5 [-3.0, +0.0] | 14.4 / 13.9 |
| 200 | 21.4 | 11.7 | 24.0 | 18.7 | 11.8 | 13.9 | -9.6 [-13.1, -6.6] | +0.1 [-1.6, +1.9] | 12.6 / 11.4 |
| 300 | 18.4 | 10.8 | 27.4 | 17.9 | 11.4 | 11.8 | -7.0 [-9.5, -4.7] | +0.6 [-1.4, +2.6] | 11.3 / 10.9 |

<!-- Cups_Y1106 -->
