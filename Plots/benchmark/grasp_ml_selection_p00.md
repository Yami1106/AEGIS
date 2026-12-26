# Rapid mass estimation: model selection (initial prior p00; selection set = seeds 3000-3009)

Training missions 840, selection missions 880. Paired 95 % CI: cluster bootstrap over the 10 test seeds of (error of the estimator - error of the physics estimate), in grams; negative = better than physics.

| h | Estimator | Mean abs. error (g) | Unseen masses (g) | Unseen winds (g) | vs physics: mean [95 % CI] (g) |
|---|---|---|---|---|---|
| 50 ms | prior 0.3 kg | 136.4 | 100.0 | 136.4 | +99.3 [+96.6, +102.2] |
| 50 ms | vertical dynamics (physics) | 37.1 | 36.3 | 36.5 | +0.0 [+0.0, +0.0] |
| 50 ms | ridge | 30.8 | 29.6 | 30.8 | -6.3 [-8.6, -4.1] |
| 50 ms | MLP | 32.9 | 30.9 | 32.5 | -4.1 [-7.1, -1.0] |
| 50 ms | XGBoost | 33.6 | 35.8 | 32.4 | -3.4 [-6.5, -0.5] |
| 50 ms | residual ridge (physics + learned correction) | 29.5 | 28.9 | 29.9 | -7.5 [-10.1, -5.1] |
| 50 ms | residual XGBoost (physics + learned correction) | 33.8 | 35.3 | 32.4 | -3.3 [-5.6, -1.1] |
| 100 ms | prior 0.3 kg | 136.4 | 100.0 | 136.4 | +110.6 [+108.7, +112.7] |
| 100 ms | vertical dynamics (physics) | 25.8 | 24.6 | 24.9 | +0.0 [+0.0, +0.0] |
| 100 ms | ridge | 22.0 | 19.6 | 21.6 | -3.8 [-6.6, -0.9] |
| 100 ms | MLP | 26.3 | 20.8 | 25.8 | +0.5 [-2.4, +3.3] |
| 100 ms | XGBoost | 18.6 | 22.3 | 17.7 | -7.1 [-9.1, -4.9] |
| 100 ms | residual ridge (physics + learned correction) | 18.3 | 16.3 | 17.9 | -7.5 [-9.7, -5.0] |
| 100 ms | residual XGBoost (physics + learned correction) | 18.3 | 19.2 | 17.8 | -7.5 [-8.8, -5.8] |
