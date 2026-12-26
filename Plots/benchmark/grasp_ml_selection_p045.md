# Rapid mass estimation: model selection (initial prior p045; selection set = seeds 3000-3009)

Training missions 840, selection missions 880. Paired 95 % CI: cluster bootstrap over the 10 test seeds of (error of the estimator - error of the physics estimate), in grams; negative = better than physics.

| h | Estimator | Mean abs. error (g) | Unseen masses (g) | Unseen winds (g) | vs physics: mean [95 % CI] (g) |
|---|---|---|---|---|---|
| 50 ms | prior 0.3 kg | 136.4 | 100.0 | 136.4 | +102.0 [+98.0, +105.3] |
| 50 ms | vertical dynamics (physics) | 34.4 | 36.0 | 34.3 | +0.0 [+0.0, +0.0] |
| 50 ms | ridge | 29.4 | 28.0 | 29.0 | -4.9 [-9.0, -1.1] |
| 50 ms | MLP | 34.1 | 31.5 | 33.8 | -0.2 [-5.6, +4.9] |
| 50 ms | XGBoost | 33.0 | 37.3 | 31.4 | -1.4 [-3.9, +1.6] |
| 50 ms | residual ridge (physics + learned correction) | 26.8 | 26.2 | 26.3 | -7.6 [-11.9, -3.7] |
| 50 ms | residual XGBoost (physics + learned correction) | 28.5 | 31.2 | 27.3 | -5.8 [-8.7, -3.2] |
| 100 ms | prior 0.3 kg | 136.4 | 100.0 | 136.4 | +109.3 [+105.6, +112.8] |
| 100 ms | vertical dynamics (physics) | 27.1 | 28.0 | 26.3 | +0.0 [+0.0, +0.0] |
| 100 ms | ridge | 19.6 | 18.1 | 19.5 | -7.4 [-12.7, -2.1] |
| 100 ms | MLP | 25.2 | 21.7 | 25.1 | -1.8 [-7.3, +3.7] |
| 100 ms | XGBoost | 18.9 | 23.7 | 18.3 | -8.2 [-11.2, -5.0] |
| 100 ms | residual ridge (physics + learned correction) | 16.9 | 16.0 | 16.4 | -10.2 [-14.9, -5.5] |
| 100 ms | residual XGBoost (physics + learned correction) | 18.2 | 20.3 | 17.7 | -8.9 [-12.0, -5.9] |
