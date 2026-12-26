# Tracking error in the specialised benchmark, corrected for selection bias (development seeds 350-354)

Benchmark table RMSE = median over each configuration's own completed missions (biased towards controllers that fail the hard missions). Here: (a) missions completed by **both** V4 and the competitor, paired, with a flight-seed cluster bootstrap 95 % CI (clusters span gust levels, so wider than a mission-level bootstrap); (b) median over all 200 missions with failures ranked worst; (c) RMSE over the flown part up to failure, all missions. RMSE in cm, t >= 2 s.

| Configuration | Both completed | V4 / competitor median (a) | Competitor - V4 [95 % CI] | Failure-inclusive median V4 / competitor (b) | Up-to-failure median V4 / competitor (c) |
|---|---|---|---|---|---|
| NMPC + DOB (tuned) | 152 | 15.3 / 27.1 | +11.8 [+10.0, +13.5] | 16.6 / 30.9 | 16.6 / 29.4 |
| NMPC + DOB (tuned) + prior03_w | 156 | 15.5 / 26.8 | +11.3 [+9.8, +13.1] | 16.6 / 29.9 | 16.6 / 28.8 |
| INDI (tuned) | 120 | 15.0 / 23.2 | +8.2 [+6.7, +10.3] | 16.6 / 32.4 | 16.6 / 26.2 |
| INDI (tuned) + prior03_w | 128 | 14.8 / 23.0 | +8.2 [+6.1, +10.3] | 16.6 / 29.6 | 16.6 / 25.6 |
| L1 (tuned) | 147 | 15.7 / 21.3 | +5.7 [+4.2, +7.8] | 16.6 / 24.7 | 16.6 / 23.4 |
| L1 (tuned) + prior03_w | 146 | 15.5 / 20.7 | +5.2 [+4.0, +7.1] | 16.6 / 24.0 | 16.6 / 23.3 |
| Neural-Fly (tuned) | 136 | 15.0 / 23.5 | +8.5 [+7.3, +10.7] | 16.6 / 29.0 | 16.6 / 26.6 |
| Neural-Fly (tuned) + prior03_w | 138 | 15.0 / 21.7 | +6.7 [+5.6, +8.6] | 16.6 / 26.8 | 16.6 / 25.6 |
| PID + I (tuned) | 127 | 14.4 / 28.8 | +14.5 [+12.5, +17.6] | 16.6 / 38.7 | 16.6 / 33.1 |
| PID + I (tuned) + prior03_w | 133 | 14.5 / 29.8 | +15.3 [+12.8, +17.5] | 16.6 / 35.2 | 16.6 / 32.9 |

<!-- Cups_Y1106 -->
