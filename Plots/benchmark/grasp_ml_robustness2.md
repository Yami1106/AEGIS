# Mass estimator robustness, part 2: latency and parcel offsets (development data)

Residual ridge and the physics (vertical-dynamics) estimate are fitted on the same training data and receive the same timestamp alignment. Training: seeds 2000-2029 nominal (840 missions) unless stated; latency and offset training sets are seeds 2000-2009. Test: seeds 3000-3009 (never trained).

## Horizon 50 ms

### Latency (+20 ms rotor-command delay on the test flights; the harness latency_ms delays thrust and moments, not sensing)

| Training (both estimators) | Test | Missions | Residual ridge MAE (g) | Physics MAE (g) | Paired diff [95 % CI] |
|---|---|---|---|---|---|
| nominal | nominal test | 880 | 27.5 | 32.9 | -5.4 [-9.6, -1.6] |
| nominal | +20 ms, raw | 880 | 104.2 | 59.5 | +44.7 [+25.3, +64.9] |
| nominal | +20 ms, aligned (measured channels advanced 20 ms) | 880 | 160.0 | 178.2 | -18.2 [-39.0, +4.5] |
| nominal | +20 ms, aligned (rotor commands delayed 20 ms to when they act) | 880 | 134.7 | 207.0 | -72.2 [-80.4, -64.3] |
| nominal + synthetic sensing delays 10/20/30 ms | +20 ms, raw | 880 | 700.0 | 45.4 | +654.6 [+650.6, +658.3] |
| nominal + synthetic sensing delays 10/20/30 ms | nominal test | 880 | 31.3 | 65.2 | -33.8 [-40.9, -24.0] |
| nominal + synthetic actuation delays 10/20/30 ms | +20 ms, raw | 880 | 53.5 | 46.9 | +6.6 [-1.7, +14.4] |
| nominal + synthetic actuation delays 10/20/30 ms | nominal test | 880 | 29.8 | 52.6 | -22.9 [-29.2, -15.8] |
| nominal + flown latency 10/20/30 ms | +20 ms, raw | 880 | 51.0 | 80.6 | -29.5 [-36.8, -21.4] |
| nominal + flown latency 10/20/30 ms | nominal test | 880 | 46.0 | 77.0 | -31.0 [-37.7, -23.8] |

### Parcel offsets (test flights with the parcel off-centre)

| Training (both estimators) | Test | Missions | Residual ridge MAE (g) | Physics MAE (g) | Paired diff [95 % CI] |
|---|---|---|---|---|---|
| nominal (centred only) | offset side5 | 440 | 29.0 | 32.6 | -3.7 [-8.0, +0.2] |
| nominal (centred only) | offset outward | 440 | 39.0 | 59.5 | -20.6 [-24.2, -16.5] |
| nominal (centred only) | offset top | 440 | 28.1 | 36.7 | -8.6 [-12.7, -4.4] |
| nominal + outward, top | offset side5 (type never trained) | 440 | 29.9 | 35.3 | -5.4 [-10.5, -0.5] |
| nominal + side5, top | offset outward (type never trained) | 440 | 34.4 | 58.1 | -23.8 [-27.9, -19.2] |
| nominal + side5, outward | offset top (type never trained) | 440 | 29.9 | 36.0 | -6.1 [-10.6, -1.9] |
| nominal + all three offsets | offset side5 (type trained, new seeds) | 440 | 30.1 | 34.8 | -4.7 [-9.2, -0.4] |
| nominal + all three offsets | offset outward (type trained, new seeds) | 440 | 31.3 | 53.7 | -22.3 [-29.2, -14.8] |
| nominal + all three offsets | offset top (type trained, new seeds) | 440 | 30.1 | 36.0 | -5.9 [-10.5, -1.8] |
| nominal + all three offsets | nominal test | 880 | 28.8 | 35.9 | -7.1 [-12.0, -1.3] |

## Horizon 100 ms

### Latency (+20 ms rotor-command delay on the test flights; the harness latency_ms delays thrust and moments, not sensing)

| Training (both estimators) | Test | Missions | Residual ridge MAE (g) | Physics MAE (g) | Paired diff [95 % CI] |
|---|---|---|---|---|---|
| nominal | nominal test | 880 | 15.6 | 23.9 | -8.3 [-12.0, -4.4] |
| nominal | +20 ms, raw | 880 | 89.2 | 40.2 | +49.0 [+43.8, +54.0] |
| nominal | +20 ms, aligned (measured channels advanced 20 ms) | 880 | 75.5 | 85.5 | -10.1 [-16.0, -4.2] |
| nominal | +20 ms, aligned (rotor commands delayed 20 ms to when they act) | 880 | 85.1 | 94.9 | -9.7 [-15.8, -3.5] |
| nominal + synthetic sensing delays 10/20/30 ms | +20 ms, raw | 880 | 475.6 | 46.0 | +429.7 [+414.7, +446.4] |
| nominal + synthetic sensing delays 10/20/30 ms | nominal test | 880 | 18.5 | 27.1 | -8.6 [-12.2, -4.9] |
| nominal + synthetic actuation delays 10/20/30 ms | +20 ms, raw | 880 | 33.0 | 43.8 | -10.8 [-15.9, -6.5] |
| nominal + synthetic actuation delays 10/20/30 ms | nominal test | 880 | 16.8 | 43.9 | -27.1 [-32.1, -22.4] |
| nominal + flown latency 10/20/30 ms | +20 ms, raw | 880 | 40.5 | 71.1 | -30.6 [-36.0, -25.6] |
| nominal + flown latency 10/20/30 ms | nominal test | 880 | 36.9 | 65.6 | -28.6 [-33.0, -24.6] |

### Parcel offsets (test flights with the parcel off-centre)

| Training (both estimators) | Test | Missions | Residual ridge MAE (g) | Physics MAE (g) | Paired diff [95 % CI] |
|---|---|---|---|---|---|
| nominal (centred only) | offset side5 | 440 | 19.4 | 24.0 | -4.6 [-8.6, -0.5] |
| nominal (centred only) | offset outward | 440 | 92.5 | 48.7 | +43.8 [+36.2, +50.7] |
| nominal (centred only) | offset top | 440 | 17.9 | 26.0 | -8.1 [-13.1, -3.4] |
| nominal + outward, top | offset side5 (type never trained) | 440 | 19.8 | 26.5 | -6.7 [-11.1, -1.9] |
| nominal + side5, top | offset outward (type never trained) | 440 | 34.1 | 47.4 | -13.3 [-18.1, -9.5] |
| nominal + side5, outward | offset top (type never trained) | 440 | 16.0 | 26.2 | -10.2 [-14.8, -5.2] |
| nominal + all three offsets | offset side5 (type trained, new seeds) | 440 | 16.1 | 26.0 | -9.9 [-13.9, -5.9] |
| nominal + all three offsets | offset outward (type trained, new seeds) | 440 | 19.0 | 43.1 | -24.1 [-30.6, -18.5] |
| nominal + all three offsets | offset top (type trained, new seeds) | 440 | 16.1 | 26.1 | -10.1 [-14.7, -5.2] |
| nominal + all three offsets | nominal test | 880 | 15.6 | 27.0 | -11.3 [-15.5, -7.0] |

Training missions dropped because their transient was not finite (diverged flights): 6 over all fits.
<!-- Cups_Y1106 -->
