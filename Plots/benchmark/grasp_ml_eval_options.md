# Option A (residual ridge) vs Option B (physics) in the complete system (development seeds 310-319)

Common missions: 2240 (0.1 / 0.2 / 0.4 / 0.5 kg, seven offsets, four winds, both paths). Both estimators trained on the same flights (`grasp_ml_eval_deploy.md`); the estimate replaces the 0.3 kg prior at 100 ms for thrust, damping and every other mass use except the payload-aware reach, which keeps the 0.3 kg pose until V4's weighing at 5.6 s (`grasp_ml_eval_massuse.md`). Delivered = completed, within 1 m, payload acceleration never above 0.5 g for 50 ms (threshold, not a simulated grasp failure).

| Configuration | Delivered | Completed | Threshold exceeded | Median tracking (cm) | vs V4: rescued / lost (p) | vs the matching Option B: rescued / lost (p) | In-flight estimate MAE (g) |
|---|---|---|---|---|---|---|---|
| V4: 0.3 kg prior, then weighing | 1963 | 2117 | 154 | 10.8 | - | +255 / -19 (6.41e-54) | - |
| Option B: physics estimate at 100 ms (reach waits for the weighing) | 1727 | 2121 | 394 | 10.6 | +19 / -255 (6.41e-54) | - | 33.0 |
| Option A: residual ridge at 100 ms (reach waits for the weighing) | 1749 | 2118 | 369 | 10.6 | +22 / -236 (1.91e-46) | +93 / -71 (0.101) | 25.7 |
| Option B': physics estimate, reach kept at the 0.3 kg pose all flight | 1645 | 1925 | 280 | 10.4 | +32 / -350 (9.43e-69) | +238 / -320 (0.000594) | 33.0 |
| Option A': residual ridge, reach kept at the 0.3 kg pose all flight | 1641 | 1922 | 281 | 10.4 | +34 / -356 (8.42e-69) | +13 / -17 (0.585) | 25.7 |

## By parcel mass (delivered of missions)

| Configuration | 0.1 kg | 0.2 kg | 0.4 kg | 0.5 kg |
|---|---|---|---|---|
| V4: 0.3 kg prior, then weighing | 491 of 560 | 528 of 560 | 498 of 560 | 446 of 560 |
| Option B: physics estimate at 100 ms (reach waits for the weighing) | 254 of 560 | 527 of 560 | 498 of 560 | 448 of 560 |
| Option A: residual ridge at 100 ms (reach waits for the weighing) | 278 of 560 | 527 of 560 | 500 of 560 | 444 of 560 |
| Option B': physics estimate, reach kept at the 0.3 kg pose all flight | 462 of 560 | 503 of 560 | 350 of 560 | 330 of 560 |
| Option A': residual ridge, reach kept at the 0.3 kg pose all flight | 460 of 560 | 504 of 560 | 347 of 560 | 330 of 560 |

Inference cost (one estimate, this laptop, Python): physics 0.05 ms; residual ridge 0.15 ms (308 features + the physics value; one dot product). Both run once, 100 ms after the grasp.
<!-- Cups_Y1106 -->
