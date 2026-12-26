# Rapid mass estimation: generalisation, robustness and prediction intervals (models frozen, development data)

Residual ridge and the physics estimate, each fitted once on the named training set and applied unchanged. MAE in g; coverage = share of missions whose true mass lies in the split-conformal 90 % interval (target 90 %).

## Horizon 50 ms

| Trained on | Tested on | Missions | Residual ridge MAE | Physics MAE | Paired diff [95 % CI] | 90 % interval half-width (g) | Coverage |
|---|---|---|---|---|---|---|---|
| p03 | p03 | 880 | 27.5 | 32.9 | -5.4 [-9.6, -1.6] | 76 | 99 % |
| p03 | p00 | 880 | 179.8 | 254.1 | -74.3 [-77.4, -70.8] | 76 | 9 % |
| p03 | p015 | 880 | 87.8 | 140.4 | -52.6 [-55.0, -49.9] | 76 | 41 % |
| p03 | p045 | 880 | 77.1 | 151.4 | -74.4 [-80.1, -69.4] | 76 | 51 % |
| p03 | noise x2 (p03) | 880 | 49.6 | 55.2 | -5.7 [-10.5, +0.6] | 76 | 79 % |
| p03 | latency +20 ms | 880 | 104.2 | 59.5 | +44.7 [+25.3, +64.9] | 76 | 38 % |
| p03 | thrust errors +-10 % | 880 | 27.2 | 32.8 | -5.6 [-9.6, -1.8] | 76 | 99 % |
| p03 | unseen offset side5 | 440 | 29.0 | 32.6 | -3.7 [-8.0, +0.2] | 76 | 98 % |
| p03 | unseen offset outward | 440 | 39.0 | 59.5 | -20.6 [-24.2, -16.5] | 76 | 86 % |
| p03 | unseen offset top | 440 | 28.1 | 36.7 | -8.6 [-12.7, -4.4] | 76 | 98 % |
| all four priors (pooled) | p03 | 880 | 29.2 | 81.6 | -52.4 [-57.2, -47.9] | 75 | 97 % |
| all four priors (pooled) | p00 | 880 | 31.4 | 124.5 | -93.1 [-96.6, -89.1] | 75 | 93 % |
| all four priors (pooled) | p015 | 880 | 28.8 | 81.4 | -52.7 [-56.7, -48.7] | 75 | 96 % |
| all four priors (pooled) | p045 | 880 | 30.9 | 118.6 | -87.6 [-92.5, -82.3] | 75 | 97 % |

## Horizon 100 ms

| Trained on | Tested on | Missions | Residual ridge MAE | Physics MAE | Paired diff [95 % CI] | 90 % interval half-width (g) | Coverage |
|---|---|---|---|---|---|---|---|
| p03 | p03 | 880 | 15.6 | 23.9 | -8.3 [-12.0, -4.4] | 49 | 98 % |
| p03 | p00 | 880 | 158.7 | 130.2 | +28.5 [+26.2, +31.1] | 49 | 0 % |
| p03 | p015 | 880 | 82.1 | 63.4 | +18.8 [+15.9, +22.0] | 49 | 4 % |
| p03 | p045 | 880 | 80.2 | 73.3 | +6.9 [+1.1, +12.7] | 49 | 15 % |
| p03 | noise x2 (p03) | 880 | 25.6 | 32.4 | -6.7 [-10.2, -2.8] | 49 | 85 % |
| p03 | latency +20 ms | 880 | 89.2 | 40.2 | +49.0 [+43.8, +54.0] | 49 | 14 % |
| p03 | thrust errors +-10 % | 880 | 15.8 | 26.2 | -10.4 [-12.4, -8.2] | 49 | 99 % |
| p03 | unseen offset side5 | 440 | 19.4 | 24.0 | -4.6 [-8.6, -0.5] | 49 | 95 % |
| p03 | unseen offset outward | 440 | 92.5 | 48.7 | +43.8 [+36.2, +50.7] | 49 | 22 % |
| p03 | unseen offset top | 440 | 17.9 | 26.0 | -8.1 [-13.1, -3.4] | 49 | 95 % |
| all four priors (pooled) | p03 | 880 | 21.0 | 41.6 | -20.6 [-24.7, -16.6] | 52 | 94 % |
| all four priors (pooled) | p00 | 880 | 21.7 | 86.1 | -64.4 [-68.6, -60.2] | 52 | 96 % |
| all four priors (pooled) | p015 | 880 | 21.3 | 36.2 | -14.9 [-19.5, -11.1] | 52 | 96 % |
| all four priors (pooled) | p045 | 880 | 23.0 | 91.7 | -68.7 [-74.8, -62.1] | 52 | 91 % |

<!-- Cups_Y1106 -->
