# Deployable mass estimators (Option A: residual ridge; Option B: physics), same training data

Training flights: 840 nominal + 840 offset (the 793 flown latency flights are not used: with them the residual model's nominal error rose to 27 g). The residual model also sees synthetic actuation-delay copies (6720 in total); the physics calibration uses the real nominal and offset flights (raw values beyond 2 kg excluded; the latency flights produce such outliers). Test: development seeds 3000-3009 (never trained); the offset types were trained (new seeds).

| h | Test set | Missions | Residual ridge MAE (g) | Physics MAE (g) | Paired diff [95 % CI] |
|---|---|---|---|---|---|
| 50 ms | nominal | 880 | 29.4 | 35.9 | -6.5 [-11.6, -0.6] |
| 50 ms | +20 ms actuation latency | 880 | 71.1 | 54.5 | +16.6 [+5.2, +30.0] |
| 50 ms | sensor noise x2 | 880 | 52.7 | 58.3 | -5.6 [-11.4, +0.7] |
| 50 ms | thrust errors +-10 % | 880 | 29.4 | 35.6 | -6.1 [-11.8, -0.2] |
| 50 ms | offset side5 | 440 | 31.7 | 34.8 | -3.1 [-8.0, +1.8] |
| 50 ms | offset outward | 440 | 32.5 | 53.7 | -21.1 [-28.4, -13.1] |
| 50 ms | offset top | 440 | 30.5 | 36.0 | -5.5 [-10.2, -1.3] |
| 100 ms | nominal | 880 | 17.3 | 27.0 | -9.7 [-13.7, -5.6] |
| 100 ms | +20 ms actuation latency | 880 | 47.0 | 38.9 | +8.1 [+2.2, +14.3] |
| 100 ms | sensor noise x2 | 880 | 30.1 | 35.2 | -5.1 [-8.8, -1.5] |
| 100 ms | thrust errors +-10 % | 880 | 17.5 | 29.2 | -11.6 [-14.5, -8.6] |
| 100 ms | offset side5 | 440 | 18.3 | 26.0 | -7.7 [-11.9, -3.6] |
| 100 ms | offset outward | 440 | 19.9 | 43.1 | -23.1 [-30.0, -17.6] |
| 100 ms | offset top | 440 | 18.3 | 26.1 | -7.8 [-12.4, -3.2] |
<!-- Cups_Y1106 -->
