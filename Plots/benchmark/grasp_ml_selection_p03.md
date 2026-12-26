# Rapid mass estimation: model selection (initial prior p03; selection set = seeds 3000-3009)

Training missions 1400, selection missions 880. Paired 95 % CI: cluster bootstrap over the 10 test seeds of (error of the estimator - error of the physics estimate), in grams; negative = better than physics.

| h | Estimator | Mean abs. error (g) | Unseen masses (g) | Unseen winds (g) | vs physics: mean [95 % CI] (g) |
|---|---|---|---|---|---|
| 50 ms | prior 0.3 kg | 136.4 | 100.0 | 136.4 | +103.7 [+100.1, +106.8] |
| 50 ms | vertical dynamics (physics) | 32.7 | 33.9 | 32.0 | +0.0 [+0.0, +0.0] |
| 50 ms | ridge | 27.9 | 26.8 | 27.4 | -4.8 [-8.1, -1.8] |
| 50 ms | MLP | 31.7 | 30.2 | 31.0 | -1.0 [-4.5, +2.1] |
| 50 ms | XGBoost | 30.2 | 34.0 | 29.1 | -2.5 [-6.0, +0.4] |
| 50 ms | residual ridge (physics + learned correction) | 27.1 | 26.7 | 26.8 | -5.6 [-9.4, -2.2] |
| 50 ms | residual XGBoost (physics + learned correction) | 26.5 | 29.9 | 25.1 | -6.2 [-8.6, -3.7] |
| 100 ms | prior 0.3 kg | 136.4 | 100.0 | 136.4 | +112.9 [+110.1, +115.7] |
| 100 ms | vertical dynamics (physics) | 23.5 | 23.4 | 22.6 | +0.0 [+0.0, +0.0] |
| 100 ms | ridge | 17.0 | 15.5 | 16.9 | -6.5 [-10.7, -2.2] |
| 100 ms | MLP | 20.8 | 18.4 | 20.7 | -2.7 [-7.6, +2.8] |
| 100 ms | XGBoost | 18.0 | 25.0 | 17.5 | -5.5 [-8.0, -2.9] |
| 100 ms | residual ridge (physics + learned correction) | 15.8 | 14.5 | 15.7 | -7.7 [-11.7, -3.3] |
| 100 ms | residual XGBoost (physics + learned correction) | 16.8 | 18.4 | 16.0 | -6.7 [-9.2, -4.2] |
