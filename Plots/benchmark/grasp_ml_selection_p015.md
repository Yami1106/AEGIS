# Rapid mass estimation: model selection (initial prior p015; selection set = seeds 3000-3009)

Training missions 840, selection missions 880. Paired 95 % CI: cluster bootstrap over the 10 test seeds of (error of the estimator - error of the physics estimate), in grams; negative = better than physics.

| h | Estimator | Mean abs. error (g) | Unseen masses (g) | Unseen winds (g) | vs physics: mean [95 % CI] (g) |
|---|---|---|---|---|---|
| 50 ms | prior 0.3 kg | 136.4 | 100.0 | 136.4 | +102.7 [+99.3, +106.0] |
| 50 ms | vertical dynamics (physics) | 33.6 | 33.7 | 33.1 | +0.0 [+0.0, +0.0] |
| 50 ms | ridge | 29.9 | 28.5 | 29.9 | -3.7 [-6.6, -1.2] |
| 50 ms | MLP | 33.9 | 31.2 | 33.2 | +0.3 [-3.3, +3.6] |
| 50 ms | XGBoost | 34.1 | 37.3 | 32.6 | +0.5 [-1.7, +2.6] |
| 50 ms | residual ridge (physics + learned correction) | 28.5 | 27.8 | 28.8 | -5.1 [-8.4, -2.1] |
| 50 ms | residual XGBoost (physics + learned correction) | 30.6 | 32.2 | 29.3 | -3.0 [-5.3, -0.8] |
| 100 ms | prior 0.3 kg | 136.4 | 100.0 | 136.4 | +113.2 [+111.0, +115.5] |
| 100 ms | vertical dynamics (physics) | 23.2 | 22.4 | 22.3 | +0.0 [+0.0, +0.0] |
| 100 ms | ridge | 21.2 | 18.6 | 20.7 | -2.0 [-5.4, +1.6] |
| 100 ms | MLP | 24.7 | 19.9 | 24.5 | +1.5 [-2.3, +5.4] |
| 100 ms | XGBoost | 18.6 | 23.7 | 17.9 | -4.6 [-7.0, -1.5] |
| 100 ms | residual ridge (physics + learned correction) | 17.1 | 15.2 | 16.9 | -6.1 [-8.8, -3.2] |
| 100 ms | residual XGBoost (physics + learned correction) | 17.0 | 18.2 | 16.5 | -6.1 [-7.6, -4.5] |
