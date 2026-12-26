# Ours against Neural-Fly and the re-tuned baselines, every method with the same arm damping

Settings (tuned on development seeds 300-309, wind x2, heavy loads, damping on): {"zeta": 1.0, "l1_a": 5.0, "l1_wc": 25.0, "indi_fc": 3.0, "pidi_ki": 0.5, "nf_q": 100.0, "nf_ks": 0.0}. Ours and the 'deck' rows: Plots/armature_settings.json. Neural-Fly trained on seeds 400-415 (Plots/neural_fly_training.md).

Tracking error = RMS distance from the path from t = 2 s to the end of the flight (cm), the metric papers report. A crash ends a flight early, so the error of finished flights alone flatters methods that crash in the hard flights; the **paired** columns use only the flights that all five damped methods (ours, Neural-Fly, L1, INDI, PID-I) finished, so every method is scored on the same flights.

## Development seeds 300-319, wind x1, all loads 0.1-0.5 kg (200 flights each; 179 finished by all five damped methods)

| Method | Finished | Tracking, own finished flights (mean / median) | Tracking, paired (mean / median) | Paired vs ours (wins of ours, Wilcoxon p) |
|---|---|---|---|---|
| Ours (wind-aware + arm damping) | 197 of 200 (98 %) | 14.0 / 12.1 cm | 12.9 / 11.9 cm |  |
| Neural-Fly + arm damping | 183 of 200 (92 %) | 17.6 / 14.5 cm | 16.4 / 14.2 cm | 149 of 179, p = 1e-23 |
| L1 + arm damping | 194 of 200 (97 %) | 15.6 / 13.1 cm | 13.6 / 12.8 cm | 120 of 179, p = 5e-10 |
| INDI + arm damping | 188 of 200 (94 %) | 17.5 / 14.0 cm | 15.3 / 13.9 cm | 146 of 179, p = 3e-21 |
| PID-I + arm damping | 192 of 200 (96 %) | 18.9 / 16.1 cm | 16.7 / 16.0 cm | 159 of 179, p = 2e-21 |
| L1, no arm damping (deck) | 191 of 200 (96 %) | 16.6 / 13.6 cm | 14.3 / 13.3 cm | 126 of 179, p = 2e-14 |
| INDI, no arm damping (deck) | 175 of 200 (88 %) | 20.5 / 15.3 cm | 22.5 / 15.4 cm | 147 of 179, p = 3e-23 |
| PID-I, no arm damping (deck) | 189 of 200 (94 %) | 20.0 / 16.3 cm | 18.4 / 16.1 cm | 160 of 179, p = 2e-22 |
| Neural-Fly, no arm damping | 164 of 200 (82 %) | 18.0 / 15.3 cm | 25.3 / 16.4 cm | 149 of 179, p = 8e-25 |
| Ours told the true wind and mass (upper bound) | 197 of 200 (98 %) | 14.3 / 12.3 cm | 13.3 / 12.2 cm | 82 of 179, p = 0.5 |

## Development seeds 300-319, wind x1, heavy 0.3-0.5 kg (120 flights each; 99 finished by all five damped methods)

| Method | Finished | Tracking, own finished flights (mean / median) | Tracking, paired (mean / median) | Paired vs ours (wins of ours, Wilcoxon p) |
|---|---|---|---|---|
| Ours (wind-aware + arm damping) | 117 of 120 (98 %) | 14.6 / 12.5 cm | 12.7 / 12.1 cm |  |
| Neural-Fly + arm damping | 103 of 120 (86 %) | 20.8 / 15.8 cm | 18.7 / 15.7 cm | 98 of 99, p = 6e-18 |
| L1 + arm damping | 114 of 120 (95 %) | 17.5 / 13.7 cm | 14.2 / 13.2 cm | 89 of 99, p = 4e-16 |
| INDI + arm damping | 108 of 120 (90 %) | 20.7 / 15.6 cm | 16.8 / 15.1 cm | 98 of 99, p = 6e-18 |
| PID-I + arm damping | 112 of 120 (93 %) | 21.7 / 17.5 cm | 18.1 / 17.0 cm | 97 of 99, p = 8e-18 |
| L1, no arm damping (deck) | 111 of 120 (92 %) | 19.2 / 14.9 cm | 15.5 / 14.3 cm | 95 of 99, p = 1e-17 |
| INDI, no arm damping (deck) | 95 of 120 (79 %) | 26.4 / 18.0 cm | 29.8 / 18.0 cm | 99 of 99, p = 6e-18 |
| PID-I, no arm damping (deck) | 109 of 120 (91 %) | 23.6 / 18.0 cm | 21.2 / 17.7 cm | 98 of 99, p = 6e-18 |
| Neural-Fly, no arm damping | 84 of 120 (70 %) | 22.3 / 19.1 cm | 34.8 / 19.7 cm | 99 of 99, p = 6e-18 |
| Ours told the true wind and mass (upper bound) | 117 of 120 (98 %) | 14.6 / 12.2 cm | 12.9 / 12.0 cm | 36 of 99, p = 0.003 |

## Development seeds 300-319, wind x2, all loads 0.1-0.5 kg (200 flights each; 129 finished by all five damped methods)

| Method | Finished | Tracking, own finished flights (mean / median) | Tracking, paired (mean / median) | Paired vs ours (wins of ours, Wilcoxon p) |
|---|---|---|---|---|
| Ours (wind-aware + arm damping) | 178 of 200 (89 %) | 30.0 / 19.9 cm | 20.2 / 18.6 cm |  |
| Neural-Fly + arm damping | 153 of 200 (76 %) | 35.3 / 22.6 cm | 26.5 / 21.3 cm | 85 of 129, p = 5e-09 |
| L1 + arm damping | 145 of 200 (72 %) | 30.7 / 21.3 cm | 25.8 / 20.4 cm | 70 of 129, p = 0.0007 |
| INDI + arm damping | 147 of 200 (74 %) | 31.1 / 21.9 cm | 25.7 / 21.2 cm | 84 of 129, p = 3e-07 |
| PID-I + arm damping | 148 of 200 (74 %) | 42.2 / 29.8 cm | 36.2 / 29.1 cm | 125 of 129, p = 1e-22 |
| L1, no arm damping (deck) | 134 of 200 (67 %) | 31.6 / 21.5 cm | 30.3 / 21.4 cm | 80 of 129, p = 1e-06 |
| INDI, no arm damping (deck) | 136 of 200 (68 %) | 32.7 / 22.7 cm | 32.7 / 22.1 cm | 86 of 129, p = 2e-09 |
| PID-I, no arm damping (deck) | 139 of 200 (70 %) | 42.0 / 30.1 cm | 40.2 / 29.6 cm | 125 of 129, p = 1e-22 |
| Neural-Fly, no arm damping | 133 of 200 (66 %) | 33.7 / 22.7 cm | 35.5 / 22.4 cm | 89 of 129, p = 4e-11 |
| Ours told the true wind and mass (upper bound) | 178 of 200 (89 %) | 24.1 / 16.6 cm | 17.5 / 15.9 cm | 17 of 129, p = 9e-18 |

## Development seeds 300-319, wind x2, heavy 0.3-0.5 kg (120 flights each; 54 finished by all five damped methods)

| Method | Finished | Tracking, own finished flights (mean / median) | Tracking, paired (mean / median) | Paired vs ours (wins of ours, Wilcoxon p) |
|---|---|---|---|---|
| Ours (wind-aware + arm damping) | 101 of 120 (84 %) | 37.3 / 22.2 cm | 20.8 / 18.9 cm |  |
| Neural-Fly + arm damping | 77 of 120 (64 %) | 48.4 / 37.6 cm | 33.9 / 28.5 cm | 53 of 54, p = 2e-09 |
| L1 + arm damping | 70 of 120 (58 %) | 42.9 / 25.8 cm | 34.9 / 22.5 cm | 49 of 54, p = 2e-09 |
| INDI + arm damping | 72 of 120 (60 %) | 41.8 / 30.8 cm | 32.4 / 25.6 cm | 53 of 54, p = 3e-09 |
| PID-I + arm damping | 70 of 120 (58 %) | 54.1 / 40.2 cm | 46.8 / 34.4 cm | 54 of 54, p = 2e-10 |
| L1, no arm damping (deck) | 59 of 120 (49 %) | 45.5 / 26.7 cm | 43.7 / 25.9 cm | 53 of 54, p = 2e-10 |
| INDI, no arm damping (deck) | 61 of 120 (51 %) | 47.3 / 38.3 cm | 49.3 / 35.0 cm | 53 of 54, p = 1e-09 |
| PID-I, no arm damping (deck) | 62 of 120 (52 %) | 56.2 / 47.4 cm | 56.2 / 38.7 cm | 54 of 54, p = 2e-10 |
| Neural-Fly, no arm damping | 59 of 120 (49 %) | 50.4 / 35.2 cm | 54.7 / 34.1 cm | 54 of 54, p = 2e-10 |
| Ours told the true wind and mass (upper bound) | 101 of 120 (84 %) | 28.1 / 17.1 cm | 16.9 / 15.5 cm | 3 of 54, p = 3e-09 |

## Test seeds 200-204 (run once), wind x1, all loads 0.1-0.5 kg (50 flights each; 45 finished by all five damped methods)

| Method | Finished | Tracking, own finished flights (mean / median) | Tracking, paired (mean / median) | Paired vs ours (wins of ours, Wilcoxon p) |
|---|---|---|---|---|
| Ours (wind-aware + arm damping) | 49 of 50 (98 %) | 14.8 / 12.6 cm | 13.9 / 12.4 cm |  |
| Neural-Fly + arm damping | 45 of 50 (90 %) | 21.6 / 15.8 cm | 21.6 / 15.8 cm | 38 of 45, p = 3e-09 |
| L1 + arm damping | 48 of 50 (96 %) | 16.4 / 13.8 cm | 15.4 / 13.7 cm | 33 of 45, p = 1e-05 |
| INDI + arm damping | 48 of 50 (96 %) | 21.6 / 15.7 cm | 18.1 / 15.3 cm | 38 of 45, p = 2e-08 |
| PID-I + arm damping | 49 of 50 (98 %) | 19.5 / 17.3 cm | 17.2 / 17.1 cm | 39 of 45, p = 7e-06 |
| L1, no arm damping (deck) | 46 of 50 (92 %) | 18.8 / 14.8 cm | 17.8 / 14.8 cm | 33 of 45, p = 6e-07 |
| INDI, no arm damping (deck) | 40 of 50 (80 %) | 25.2 / 15.9 cm | 33.9 / 16.9 cm | 38 of 45, p = 4e-09 |
| PID-I, no arm damping (deck) | 47 of 50 (94 %) | 20.7 / 17.6 cm | 22.1 / 17.4 cm | 39 of 45, p = 2e-06 |
| Neural-Fly, no arm damping | 39 of 50 (78 %) | 24.4 / 16.1 cm | 35.3 / 17.2 cm | 38 of 45, p = 2e-09 |
| Ours told the true wind and mass (upper bound) | 49 of 50 (98 %) | 15.3 / 12.9 cm | 13.8 / 12.6 cm | 19 of 45, p = 0.5 |

## Test seeds 200-204 (run once), wind x1, heavy 0.3-0.5 kg (30 flights each; 25 finished by all five damped methods)

| Method | Finished | Tracking, own finished flights (mean / median) | Tracking, paired (mean / median) | Paired vs ours (wins of ours, Wilcoxon p) |
|---|---|---|---|---|
| Ours (wind-aware + arm damping) | 29 of 30 (97 %) | 13.9 / 12.4 cm | 12.1 / 12.1 cm |  |
| Neural-Fly + arm damping | 25 of 30 (83 %) | 25.4 / 16.3 cm | 25.4 / 16.3 cm | 25 of 25, p = 6e-08 |
| L1 + arm damping | 28 of 30 (93 %) | 16.4 / 13.8 cm | 14.7 / 13.5 cm | 23 of 25, p = 6e-07 |
| INDI + arm damping | 28 of 30 (93 %) | 25.1 / 16.4 cm | 19.3 / 15.4 cm | 25 of 25, p = 6e-08 |
| PID-I + arm damping | 29 of 30 (97 %) | 21.1 / 18.1 cm | 17.3 / 17.2 cm | 25 of 25, p = 6e-08 |
| L1, no arm damping (deck) | 26 of 30 (87 %) | 20.7 / 14.4 cm | 18.9 / 13.8 cm | 24 of 25, p = 1e-07 |
| INDI, no arm damping (deck) | 20 of 30 (67 %) | 33.6 / 17.2 cm | 47.5 / 18.7 cm | 25 of 25, p = 6e-08 |
| PID-I, no arm damping (deck) | 27 of 30 (90 %) | 23.4 / 19.2 cm | 26.1 / 18.3 cm | 25 of 25, p = 6e-08 |
| Neural-Fly, no arm damping | 19 of 30 (63 %) | 32.3 / 17.2 cm | 49.9 / 20.2 cm | 25 of 25, p = 6e-08 |
| Ours told the true wind and mass (upper bound) | 29 of 30 (97 %) | 14.5 / 12.3 cm | 11.7 / 11.4 cm | 9 of 25, p = 0.3 |

## Test seeds 200-204 (run once), wind x2, all loads 0.1-0.5 kg (50 flights each; 29 finished by all five damped methods)

| Method | Finished | Tracking, own finished flights (mean / median) | Tracking, paired (mean / median) | Paired vs ours (wins of ours, Wilcoxon p) |
|---|---|---|---|---|
| Ours (wind-aware + arm damping) | 45 of 50 (90 %) | 30.4 / 20.8 cm | 22.2 / 20.2 cm |  |
| Neural-Fly + arm damping | 35 of 50 (70 %) | 36.7 / 25.5 cm | 25.9 / 23.6 cm | 19 of 29, p = 0.0007 |
| L1 + arm damping | 38 of 50 (76 %) | 34.6 / 25.1 cm | 24.8 / 22.0 cm | 18 of 29, p = 0.04 |
| INDI + arm damping | 33 of 50 (66 %) | 31.2 / 24.3 cm | 25.0 / 23.0 cm | 18 of 29, p = 0.005 |
| PID-I + arm damping | 37 of 50 (74 %) | 41.0 / 34.5 cm | 33.2 / 32.2 cm | 26 of 29, p = 2e-07 |
| L1, no arm damping (deck) | 36 of 50 (72 %) | 31.8 / 24.0 cm | 25.1 / 23.1 cm | 18 of 29, p = 0.007 |
| INDI, no arm damping (deck) | 36 of 50 (72 %) | 38.2 / 28.9 cm | 29.1 / 24.9 cm | 20 of 29, p = 0.001 |
| PID-I, no arm damping (deck) | 34 of 50 (68 %) | 40.3 / 33.4 cm | 37.4 / 33.2 cm | 26 of 29, p = 3e-07 |
| Neural-Fly, no arm damping | 30 of 50 (60 %) | 33.3 / 26.0 cm | 33.3 / 24.9 cm | 20 of 29, p = 0.0003 |
| Ours told the true wind and mass (upper bound) | 45 of 50 (90 %) | 26.1 / 18.4 cm | 20.1 / 17.1 cm | 5 of 29, p = 1e-05 |

## Test seeds 200-204 (run once), wind x2, heavy 0.3-0.5 kg (30 flights each; 10 finished by all five damped methods)

| Method | Finished | Tracking, own finished flights (mean / median) | Tracking, paired (mean / median) | Paired vs ours (wins of ours, Wilcoxon p) |
|---|---|---|---|---|
| Ours (wind-aware + arm damping) | 25 of 30 (83 %) | 34.6 / 19.9 cm | 17.0 / 17.0 cm |  |
| Neural-Fly + arm damping | 16 of 30 (53 %) | 48.7 / 30.4 cm | 24.5 / 21.6 cm | 10 of 10, p = 0.002 |
| L1 + arm damping | 18 of 30 (60 %) | 41.9 / 32.5 cm | 23.5 / 18.9 cm | 9 of 10, p = 0.01 |
| INDI + arm damping | 13 of 30 (43 %) | 36.8 / 21.6 cm | 23.1 / 21.0 cm | 10 of 10, p = 0.002 |
| PID-I + arm damping | 17 of 30 (57 %) | 48.9 / 32.5 cm | 33.4 / 26.9 cm | 10 of 10, p = 0.002 |
| L1, no arm damping (deck) | 16 of 30 (53 %) | 37.4 / 23.1 cm | 23.7 / 19.6 cm | 9 of 10, p = 0.004 |
| INDI, no arm damping (deck) | 16 of 30 (53 %) | 50.8 / 45.9 cm | 33.7 / 24.0 cm | 10 of 10, p = 0.002 |
| PID-I, no arm damping (deck) | 14 of 30 (47 %) | 44.2 / 30.3 cm | 39.1 / 27.0 cm | 10 of 10, p = 0.002 |
| Neural-Fly, no arm damping | 10 of 30 (33 %) | 39.2 / 28.2 cm | 44.3 / 28.2 cm | 10 of 10, p = 0.002 |
| Ours told the true wind and mass (upper bound) | 25 of 30 (83 %) | 28.3 / 16.9 cm | 14.4 / 14.4 cm | 1 of 10, p = 0.01 |

