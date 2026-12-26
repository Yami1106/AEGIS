# Addendum F test (fresh seeds 22000-22029 benchmark cells, 1200-1219 delivery mission)

Versions: V1 = ours_deployed, V2 = ours_deployed+ki4, V3 = ours_deployed+task, V4 = ours_deployed+ki4+task. The integral was chosen on the development seeds (Plots/benchmark/addendum_f_dev.md) and frozen before these flights.

## Hypotheses

| Hypothesis | Result | Test | Holds |
|---|---|---|---|
| HF1: V4 tracks more closely than V1 without a parcel (180 paired flights) | median RMSE 22.4 -> 3.8 cm | Wilcoxon, Holm p = 2.6e-30 | yes |
| HF2: V4 completes the agile circle more often than V1 (60 paired flights) | 0 -> 57 of 60 (+57 / -0) | exact McNemar, Holm p = 6.9e-18 | yes |
| HF3: V4 delivers at most 5 points fewer parcels than V1 (400 missions each) | 71.8 -> 70.2 % | one-sided 95 % lower bound -3.2 points (seed bootstrap) | yes |

## All versions

| Version | Delivered (mission, of 400) | No-parcel tracking median RMSE (cm) | Agile circle completed (of 60) | Parcel cells completed (of 60) | Parcel cells median RMSE (cm) |
|---|---|---|---|---|---|
| V1 | 71.8 % | 22.4 | 0 | 52 | 16.1 |
| V2 | 69.5 % | 3.8 | 0 | 52 | 16.1 |
| V3 | 72.5 % | 22.4 | 52 | 56 | 16.0 |
| V4 | 70.2 % | 3.8 | 57 | 55 | 16.1 |
| PID + I (reference) | - | 14.2 | 60 | 29 | inf |

## Per cell (completed of 30, median RMSE of completed flights in cm)

| Cell | V1 | V2 | V3 | V4 | PID + I |
|---|---|---|---|---|---|
| 1. Hover, calm - bare | 29/30, 29.0 | 29/30, 2.5 | 30/30, 29.9 | 30/30, 2.5 | 30/30, 13.1 |
| 1. Hover, calm - arm | 30/30, 13.5 | 30/30, 2.5 | 30/30, 13.5 | 30/30, 2.5 | 30/30, 7.5 |
| 8. Figure eight, calm - bare | 29/30, 36.5 | 29/30, 3.6 | 30/30, 37.8 | 30/30, 3.7 | 30/30, 15.5 |
| 8. Figure eight, calm - arm | 30/30, 16.7 | 30/30, 3.7 | 30/30, 16.7 | 30/30, 3.7 | 30/30, 8.9 |
| 2. Hover, steady wind 2-6 m/s - bare | 27/30, 31.9 | 27/30, 7.2 | 29/30, 33.0 | 29/30, 8.1 | 30/30, 21.3 |
| 2. Hover, steady wind 2-6 m/s - arm | 30/30, 20.0 | 30/30, 5.0 | 30/30, 19.8 | 30/30, 5.0 | 28/30, 22.1 |
| 7. Circle, strong gusts - loaded | 25/30, 14.6 | 25/30, 16.3 | 27/30, 15.4 | 27/30, 16.4 | 15/30, 30.1 |
| 14. Figure eight, unseen turbulence model - loaded | 27/30, 17.8 | 27/30, 14.2 | 29/30, 17.8 | 28/30, 14.3 | 14/30, 25.0 |
| 15. Agile circle 2.4 m/s, calm - bare | 0/30 | 0/30 | 22/30, 37.3 | 27/30, 31.1 | 30/30, 17.8 |
| 15. Agile circle 2.4 m/s, calm - arm | 0/30 | 0/30 | 30/30, 17.7 | 30/30, 17.7 | 30/30, 8.7 |
