# Addendum K results

Analysis `Code/paper/addk_analysis.py`; gates passed (addendum_K_gates.json).

## (A) and (B): delivery, primary family F1 (Holm over HK-A, HK-B; cluster-aware)

#### Primary set

| Comparison | Matched missions (clusters) | V4 / comparator delivered | V4-only / comparator-only | Clustered McNemar Z, one-sided p | Holm p | V4 - comparator pp [95 % seed-cluster CI] | Claim | Supplementary: exact McNemar p; mission-level CI |
|---|---|---|---|---|---|---|---|---|
| HK-A (complete system) | 1600 (800) | 1104 / 886 | 305 / 87 | 10.39, 1.34e-25 | 2.68e-25 | +13.6 [+11.3, +16.0] | **supported, meaningful** | 8.8e-30; [+11.2, +16.1] |
| HK-B (shared component) | 1600 (800) | 1104 / 998 | 211 / 105 | 5.87, 2.17e-09 | 2.17e-09 | +6.6 [+4.5, +8.8] | **supported, meaningful** | 1.25e-09; [+4.5, +8.9] |

#### Secondary family S1 (Holm over eight)

| Comparison | Matched missions (clusters) | V4 / comparator delivered | V4-only / comparator-only | Clustered McNemar Z, one-sided p | Holm p | V4 - comparator pp [95 % seed-cluster CI] | Claim | Supplementary: exact McNemar p; mission-level CI |
|---|---|---|---|---|---|---|---|---|
| NMPC + DOB (tuned) | 800 (400) | 552 / 452 | 141 / 41 | 7.00, 1.27e-12 | 2.53e-12 | +12.5 [+9.1, +15.6] | **supported, meaningful** | 2.38e-14; [+9.4, +15.5] |
| INDI (tuned) | 800 (400) | 552 / 415 | 172 / 35 | 8.75, 1.04e-18 | 4.17e-18 | +17.1 [+13.6, +20.5] | **supported, meaningful** | 3.2e-23; [+13.9, +20.5] |
| INDI (tuned) + prior03_w | 800 (400) | 552 / 443 | 149 / 40 | 7.65, 1e-14 | 3.01e-14 | +13.6 [+10.4, +16.9] | **supported, meaningful** | 2.84e-16; [+10.5, +16.9] |
| L1 (tuned) + prior03_w | 800 (400) | 552 / 482 | 111 / 41 | 5.50, 1.9e-08 | 1.9e-08 | +8.8 [+5.8, +11.8] | **supported, meaningful** | 6.08e-09; [+5.8, +11.5] |
| Neural-Fly (tuned) | 800 (400) | 552 / 370 | 199 / 17 | 11.42, 1.67e-30 | 1.17e-29 | +22.8 [+19.4, +26.0] | **supported, meaningful** | 7.41e-41; [+19.6, +25.9] |
| Neural-Fly (tuned) + prior03_w | 800 (400) | 552 / 416 | 160 / 24 | 9.57, 5.4e-22 | 2.7e-21 | +17.0 [+14.0, +20.0] | **supported, meaningful** | 3.65e-26; [+13.9, +20.1] |
| PID + I (tuned) | 800 (400) | 552 / 344 | 225 / 17 | 12.01, 1.6e-33 | 1.28e-32 | +26.0 [+22.6, +29.6] | **supported, meaningful** | 8.1e-48; [+22.9, +29.4] |
| PID + I (tuned) + prior03_w | 800 (400) | 552 / 374 | 196 / 18 | 11.40, 2.21e-30 | 1.32e-29 | +22.2 [+19.1, +25.4] | **supported, meaningful** | 2.77e-39; [+19.1, +25.4] |

## Per gust level and per mass (descriptive; no trend claim)

#### Per gust level: V4 vs L1 (tuned)

| wind | Matched | V4 / comparator delivered | V4 - comparator pp [95 % seed-cluster CI] |
|---|---|---|---|
| x1.5 (2.1 m/s) | 400 | 387 / 341 | +11.5 [+8.2, +14.8] |
| x2 (2.8 m/s) | 400 | 330 / 270 | +15.0 [+10.0, +19.8] |
| x2.5 (3.4 m/s) | 400 | 248 / 185 | +15.8 [+10.2, +21.0] |
| x3 (4.1 m/s) | 400 | 139 / 90 | +12.2 [+7.0, +17.2] |

#### Per mass: V4 vs L1 (tuned)

| mass | Matched | V4 / comparator delivered | V4 - comparator pp [95 % seed-cluster CI] |
|---|---|---|---|
| 0.2 kg | 320 | 226 / 227 | -0.3 [-5.6, +5.0] |
| 0.25 kg | 320 | 237 / 214 | +7.2 [+2.8, +11.2] |
| 0.3 kg | 320 | 220 / 175 | +14.1 [+8.4, +19.4] |
| 0.35 kg | 320 | 216 / 148 | +21.2 [+16.2, +26.9] |
| 0.4 kg | 320 | 205 / 122 | +25.9 [+20.6, +31.2] |

#### Per gust level: V4 vs NMPC + DOB (tuned) + prior03_w

| wind | Matched | V4 / comparator delivered | V4 - comparator pp [95 % seed-cluster CI] |
|---|---|---|---|
| x1.5 (2.1 m/s) | 400 | 387 / 372 | +3.8 [+1.2, +6.2] |
| x2 (2.8 m/s) | 400 | 330 / 316 | +3.5 [-0.8, +7.5] |
| x2.5 (3.4 m/s) | 400 | 248 / 211 | +9.2 [+4.0, +14.5] |
| x3 (4.1 m/s) | 400 | 139 / 99 | +10.0 [+5.2, +14.8] |

#### Per mass: V4 vs NMPC + DOB (tuned) + prior03_w

| mass | Matched | V4 / comparator delivered | V4 - comparator pp [95 % seed-cluster CI] |
|---|---|---|---|
| 0.2 kg | 320 | 226 / 224 | +0.6 [-4.1, +5.0] |
| 0.25 kg | 320 | 237 / 230 | +2.2 [-1.9, +5.9] |
| 0.3 kg | 320 | 220 / 202 | +5.6 [+0.9, +10.6] |
| 0.35 kg | 320 | 216 / 186 | +9.4 [+4.4, +14.1] |
| 0.4 kg | 320 | 205 / 156 | +15.3 [+10.3, +20.6] |

### (C) Tracking error without losing completion or payload protection

| Comparator | Jointly completed (clusters) | C1 median RMSE V4 / comp (cm) | C1 median paired diff comp - V4 [95 % CI] | C1 cluster Wilcoxon p | C1 Holm | C2 V4 lower / comp lower (failed = worst) | C2 clustered sign p | C2 Holm | C3 completion V4 - comp [95 % CI] | C3 exceedance V4 - comp [95 % CI] | Up-to-failure median V4 / comp | Claim C | Suppl.: mission-level Wilcoxon p; exact sign p |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L1 (tuned) | 1102 (676) | 15.0 / 20.6 | +4.9 [+4.6, +5.2] | 3.36e-104 | 3.36e-104 | 1263 / 139 | 1.22e-120 | 1.22e-120 | +12.6 [+10.6, +14.8] | -1.0 [-3.2, +1.2] | 17.1 / 23.9 | **holds** | 9.33e-163; 2.23e-227 |
| NMPC + DOB (tuned) + prior03_w | 1180 (697) | 15.2 / 26.8 | +10.8 [+10.3, +11.2] | 4.42e-116 | 8.85e-116 | 1346 / 77 | 3.09e-142 | 6.17e-142 | +6.4 [+4.5, +8.4] | -0.2 [-2.2, +1.9] | 17.1 / 29.7 | **holds** | 1.02e-194; 2.43e-300 |
*C2 and the up-to-failure medians account for unsuccessful missions: C1 alone conditions on joint completion and can be biased by which missions each controller completes.*

### (D) Operating envelope: estimation objective (no pass/fail)

Fitted logistic reliability vs horizontal RMS wind; seed-cluster bootstrap 95 % CIs (2000); no extrapolation: an estimate outside the configuration's tested range is reported only as below / above it, and CI bounds beyond it are clipped and flagged. Fitted thresholds are model estimates; the observed per-cell delivery rates below are direct observations.

| Configuration | Missions | Tested range (m/s) | w90 pooled | w95 pooled | w90 0.2 kg | w90 0.25 kg | w90 0.3 kg | w90 0.35 kg | w90 0.4 kg |
|---|---|---|---|---|---|---|---|---|---|
| V4 | 1800 | 1.38-4.14 | 2.51 [2.40, 2.62] | 2.10 [1.95, 2.23] | 2.57 [2.33, 2.80] | 2.85 [2.66, 3.05] | 2.56 [2.34, 2.80] | 2.37 [2.12, 2.62] | 2.27 [1.95, 2.53] |
| NMPC + DOB (tuned) | 1000 | 1.38-4.14 | 2.01 [1.82, 2.18] | 1.56 [1.38, 1.78] (CI clipped to the tested range) | 2.57 [2.21, 2.93] | 2.30 [1.93, 2.65] | 2.26 [1.97, 2.53] | 1.42 [1.38, 1.82] (CI clipped to the tested range) | 1.88 [1.40, 2.29] |
| NMPC + DOB (tuned) + prior03_w | 1800 | 1.38-4.14 | 2.29 [2.17, 2.41] | 1.88 [1.72, 2.03] | 2.58 [2.35, 2.81] | 2.76 [2.54, 2.97] | 2.43 [2.19, 2.67] | 2.04 [1.74, 2.31] | 1.95 [1.66, 2.20] |
| INDI (tuned) | 1000 | 1.38-4.14 | 1.73 [1.49, 1.94] | below the tested range (< 1.38 m/s) | 2.36 [2.03, 2.66] | 2.00 [1.54, 2.41] | 1.77 [1.38, 2.17] (CI clipped to the tested range) | 1.75 [1.38, 2.05] (CI clipped to the tested range) | below the tested range (< 1.38 m/s) |
| INDI (tuned) + prior03_w | 1000 | 1.38-4.14 | 1.90 [1.72, 2.08] | 1.43 [1.38, 1.66] (CI clipped to the tested range) | 2.31 [1.88, 2.67] | 2.23 [1.92, 2.51] | 1.86 [1.38, 2.30] (CI clipped to the tested range) | 1.83 [1.42, 2.17] | 1.63 [1.38, 1.99] (CI clipped to the tested range) |
| L1 (tuned) | 1800 | 1.38-4.14 | 1.80 [1.65, 1.94] | below the tested range (< 1.38 m/s) | 2.40 [2.03, 2.74] | 2.41 [2.14, 2.67] | 1.96 [1.68, 2.20] | 1.50 [1.38, 1.80] (CI clipped to the tested range) | 1.38 [1.38, 1.69] (CI clipped to the tested range) |
| L1 (tuned) + prior03_w | 1000 | 1.38-4.14 | 2.00 [1.79, 2.18] | 1.50 [1.38, 1.72] (CI clipped to the tested range) | 2.15 [1.56, 2.65] | 2.51 [2.19, 2.83] | 2.23 [1.85, 2.58] | 1.73 [1.38, 2.15] (CI clipped to the tested range) | 1.68 [1.38, 2.09] (CI clipped to the tested range) |
| Neural-Fly (tuned) | 1000 | 1.38-4.14 | 1.69 [1.52, 1.87] | below the tested range (< 1.38 m/s) | 2.21 [1.87, 2.55] | 2.19 [1.90, 2.49] | 1.70 [1.38, 2.06] (CI clipped to the tested range) | 1.39 [1.38, 1.67] (CI clipped to the tested range) | 1.44 [1.38, 1.82] (CI clipped to the tested range) |
| Neural-Fly (tuned) + prior03_w | 1000 | 1.38-4.14 | 1.95 [1.79, 2.10] | 1.53 [1.38, 1.72] (CI clipped to the tested range) | 2.26 [1.97, 2.56] | 2.24 [1.93, 2.56] | 2.16 [1.84, 2.48] | 1.74 [1.38, 2.08] (CI clipped to the tested range) | 1.65 [1.38, 2.01] (CI clipped to the tested range) |
| PID + I (tuned) | 1000 | 1.38-4.14 | 1.75 [1.59, 1.91] | below the tested range (< 1.38 m/s) | 2.15 [1.83, 2.48] | 2.14 [1.86, 2.43] | 2.06 [1.80, 2.31] | 1.40 [1.38, 1.74] (CI clipped to the tested range) | 1.52 [1.38, 1.85] (CI clipped to the tested range) |
| PID + I (tuned) + prior03_w | 1000 | 1.38-4.14 | 1.88 [1.72, 2.02] | 1.50 [1.38, 1.68] (CI clipped to the tested range) | 2.12 [1.82, 2.44] | 2.20 [1.95, 2.46] | 2.17 [1.93, 2.41] | 1.53 [1.38, 1.90] (CI clipped to the tested range) | 1.68 [1.38, 2.08] (CI clipped to the tested range) |
| V4-G | 1600 | 2.07-4.14 | 2.75 [2.64, 2.86] | 2.34 [2.19, 2.48] | 2.63 [2.37, 2.88] | 3.01 [2.82, 3.23] | 2.84 [2.58, 3.08] | 2.69 [2.46, 2.91] | 2.62 [2.32, 2.88] |

#### Independent estimate minus development estimate (V4; development fit from `envelope_final.assemble`)

Development (recomputed): w90 2.61 [2.29, 2.96], w95 2.16 [1.76, 2.57]; tested range 0.00-4.14 m/s (calm to x3; K tests x1-x3, so the two fits use different wind supports).

| Configuration | Threshold | K estimate [95 % CI] | Development estimate [95 % CI] | K - development (m/s) [95 % CI, independent bootstraps] |
|---|---|---|---|---|
| V4 | w90 | 2.51 [2.40, 2.62] | 2.61 [2.29, 2.96] | -0.10 [-0.46, +0.26] |
| V4 | w95 | 2.10 [1.95, 2.23] | 2.16 [1.76, 2.57] | -0.07 [-0.49, +0.37] |
| V4-G | w90 | 2.75 [2.64, 2.86] | 2.61 [2.29, 2.96] | +0.14 [-0.23, +0.50] |
| V4-G | w95 | 2.34 [2.19, 2.48] | 2.16 [1.76, 2.57] | +0.18 [-0.27, +0.62] |

#### Observed delivery rate per cell (directly observed, not fitted; Wilson 95 % CI)

**V4**

| Mass | x1 (1.4 m/s) | x1.5 (2.1 m/s) | x2 (2.8 m/s) | x2.5 (3.4 m/s) | x3 (4.1 m/s) |
|---|---|---|---|---|---|
| 0.2 kg | 40/40 [91-100 %] | 78/80 [91-99 %] | 66/80 [73-89 %] | 52/80 [54-75 %] | 30/80 [28-48 %] |
| 0.25 kg | 40/40 [91-100 %] | 80/80 [95-100 %] | 71/80 [80-94 %] | 56/80 [59-79 %] | 30/80 [28-48 %] |
| 0.3 kg | 40/40 [91-100 %] | 78/80 [91-99 %] | 68/80 [76-91 %] | 46/80 [47-68 %] | 28/80 [25-46 %] |
| 0.35 kg | 39/40 [87-100 %] | 76/80 [88-98 %] | 66/80 [73-89 %] | 46/80 [47-68 %] | 28/80 [25-46 %] |
| 0.4 kg | 40/40 [91-100 %] | 75/80 [86-97 %] | 59/80 [63-82 %] | 48/80 [49-70 %] | 23/80 [20-39 %] |

**V4-G**

| Mass | x1.5 (2.1 m/s) | x2 (2.8 m/s) | x2.5 (3.4 m/s) | x3 (4.1 m/s) |
|---|---|---|---|---|
| 0.2 kg | 78/80 [91-99 %] | 68/80 [76-91 %] | 56/80 [59-79 %] | 34/80 [32-53 %] |
| 0.25 kg | 80/80 [95-100 %] | 75/80 [86-97 %] | 59/80 [63-82 %] | 38/80 [37-58 %] |
| 0.3 kg | 80/80 [95-100 %] | 72/80 [81-95 %] | 55/80 [58-78 %] | 38/80 [37-58 %] |
| 0.35 kg | 79/80 [93-100 %] | 71/80 [80-94 %] | 50/80 [52-72 %] | 34/80 [32-53 %] |
| 0.4 kg | 77/80 [90-99 %] | 69/80 [77-92 %] | 56/80 [59-79 %] | 32/80 [30-51 %] |

**L1 (tuned)**

| Mass | x1 (1.4 m/s) | x1.5 (2.1 m/s) | x2 (2.8 m/s) | x2.5 (3.4 m/s) | x3 (4.1 m/s) |
|---|---|---|---|---|---|
| 0.2 kg | 39/40 [87-100 %] | 74/80 [85-97 %] | 67/80 [74-90 %] | 56/80 [59-79 %] | 30/80 [28-48 %] |
| 0.25 kg | 40/40 [91-100 %] | 74/80 [85-97 %] | 66/80 [73-89 %] | 50/80 [52-72 %] | 24/80 [21-41 %] |
| 0.3 kg | 40/40 [91-100 %] | 70/80 [78-93 %] | 54/80 [57-77 %] | 34/80 [32-53 %] | 17/80 [14-31 %] |
| 0.35 kg | 37/40 [80-97 %] | 65/80 [71-88 %] | 43/80 [43-64 %] | 27/80 [24-45 %] | 13/80 [10-26 %] |
| 0.4 kg | 36/40 [77-96 %] | 58/80 [62-81 %] | 40/80 [39-61 %] | 18/80 [15-33 %] | 6/80 [3-15 %] |

**NMPC + DOB (tuned) + prior03_w**

| Mass | x1 (1.4 m/s) | x1.5 (2.1 m/s) | x2 (2.8 m/s) | x2.5 (3.4 m/s) | x3 (4.1 m/s) |
|---|---|---|---|---|---|
| 0.2 kg | 40/40 [91-100 %] | 77/80 [90-99 %] | 67/80 [74-90 %] | 53/80 [55-76 %] | 27/80 [24-45 %] |
| 0.25 kg | 40/40 [91-100 %] | 77/80 [90-99 %] | 73/80 [83-96 %] | 54/80 [57-77 %] | 26/80 [23-43 %] |
| 0.3 kg | 40/40 [91-100 %] | 74/80 [85-97 %] | 67/80 [74-90 %] | 44/80 [44-65 %] | 17/80 [14-31 %] |
| 0.35 kg | 38/40 [83-99 %] | 74/80 [85-97 %] | 58/80 [62-81 %] | 34/80 [32-53 %] | 20/80 [17-35 %] |
| 0.4 kg | 39/40 [87-100 %] | 70/80 [78-93 %] | 51/80 [53-73 %] | 26/80 [23-43 %] | 9/80 [6-20 %] |

No claim is made that V4's advantage grows with wind; see the per-level tables.

### S-x1: gust level x1 (no advantage expected or claimed)

| Configuration | Missions | Delivered | V4 - configuration pp [95 % seed-cluster CI] |
|---|---|---|---|
| V4 | 200 | 199 | - |
| NMPC + DOB (tuned) | 200 | 195 | +2.0 [+0.5, +4.0] |
| NMPC + DOB (tuned) + prior03_w | 200 | 197 | +1.0 [+0.0, +2.5] |
| INDI (tuned) | 200 | 187 | +6.0 [+2.5, +10.0] |
| INDI (tuned) + prior03_w | 200 | 191 | +4.0 [+1.5, +7.0] |
| L1 (tuned) | 200 | 192 | +3.5 [+1.0, +6.0] |
| L1 (tuned) + prior03_w | 200 | 193 | +3.0 [+1.0, +5.5] |
| Neural-Fly (tuned) | 200 | 193 | +3.0 [+1.0, +5.5] |
| Neural-Fly (tuned) + prior03_w | 200 | 194 | +2.5 [+0.5, +5.0] |
| PID + I (tuned) | 200 | 191 | +4.0 [+1.5, +7.0] |
| PID + I (tuned) + prior03_w | 200 | 192 | +3.5 [+1.0, +6.0] |

### S-dist: disturbances at x2

| Configuration | Missions | Delivered | V4 - configuration pp [95 % seed-cluster CI] |
|---|---|---|---|
| V4 | 240 | 197 | - |
| L1 (tuned) | 240 | 158 | +16.2 [+9.6, +22.9] |
| NMPC + DOB (tuned) + prior03_w | 240 | 185 | +5.0 [-0.8, +10.8] |

## K9: V4-G (V4 + gradual heading recovery, wh_gov 60 deg): separate candidate, never replaces canonical V4

#### Family F2: HK-G0, own family, alpha 0.05

| Comparison | Matched missions (clusters) | V4-G / comparator delivered | V4-G-only / comparator-only | Clustered McNemar Z, one-sided p | Holm p | V4-G - comparator pp [95 % seed-cluster CI] | Claim | Supplementary: exact McNemar p; mission-level CI |
|---|---|---|---|---|---|---|---|---|
| HK-G0 (V4-G vs canonical V4) | 1600 (800) | 1201 / 1104 | 109 / 12 | 8.68, 2.05e-18 | 2.05e-18 | +6.1 [+4.8, +7.4] | **supported, meaningful** | 4.93e-21; [+4.8, +7.4] |

#### Regression report, V4-G minus canonical V4 (K9.5; every row reported whatever HK-G0 shows)

| Outcome | V4-G - V4 [95 % seed-cluster CI] |
|---|---|
| Completion (pp) | +5.5 [+4.3, +6.8] |
| Threshold exceedances (pp, all missions) | -0.6 [-1.8, +0.8] |
| Tracking RMSE, jointly completed (cm, median paired) | -0.00 [-0.00, -0.00] |
| Path end reached (pp) | +2.4 |

**Regression flags:** none.

#### Per gust level (descriptive): V4-G vs V4

| wind | Matched | V4-G / comparator delivered | V4-G - comparator pp [95 % seed-cluster CI] |
|---|---|---|---|
| x1.5 (2.1 m/s) | 400 | 394 / 387 | +1.8 [+0.5, +3.2] |
| x2 (2.8 m/s) | 400 | 355 / 330 | +6.2 [+3.5, +9.0] |
| x2.5 (3.4 m/s) | 400 | 276 / 248 | +7.0 [+4.5, +9.8] |
| x3 (4.1 m/s) | 400 | 176 / 139 | +9.2 [+6.2, +12.2] |

#### Per mass (descriptive): V4-G vs V4

| mass | Matched | V4-G / comparator delivered | V4-G - comparator pp [95 % seed-cluster CI] |
|---|---|---|---|
| 0.2 kg | 320 | 236 / 226 | +3.1 [+0.6, +5.9] |
| 0.25 kg | 320 | 252 / 237 | +4.7 [+2.5, +7.2] |
| 0.3 kg | 320 | 245 / 220 | +7.8 [+5.0, +10.6] |
| 0.35 kg | 320 | 234 / 216 | +5.6 [+2.8, +8.4] |
| 0.4 kg | 320 | 234 / 205 | +9.1 [+5.9, +12.5] |

#### Family F3: V4-G vs the two primary comparators (Holm over two)

| Comparison | Matched missions (clusters) | V4-G / comparator delivered | V4-G-only / comparator-only | Clustered McNemar Z, one-sided p | Holm p | V4-G - comparator pp [95 % seed-cluster CI] | Claim | Supplementary: exact McNemar p; mission-level CI |
|---|---|---|---|---|---|---|---|---|
| HK-G1 (V4-G vs complete-system L1) | 1600 (800) | 1201 / 886 | 387 / 72 | 13.52, 6.13e-42 | 1.23e-41 | +19.7 [+17.3, +22.1] | **supported, meaningful** | 1.68e-53; [+17.3, +22.2] |
| HK-G2 (V4-G vs shared-component NMPC) | 1600 (800) | 1201 / 998 | 287 / 84 | 10.06, 4.05e-24 | 4.05e-24 | +12.7 [+10.4, +15.1] | **supported, meaningful** | 2.22e-27; [+10.5, +15.1] |

#### Family F4: V4-G vs the other eight configurations (Holm over eight; 800 matched missions)

| Comparison | Matched missions (clusters) | V4-G / comparator delivered | V4-G-only / comparator-only | Clustered McNemar Z, one-sided p | Holm p | V4-G - comparator pp [95 % seed-cluster CI] | Claim | Supplementary: exact McNemar p; mission-level CI |
|---|---|---|---|---|---|---|---|---|
| V4-G vs NMPC + DOB (tuned) | 800 (400) | 606 / 452 | 191 / 37 | 9.37, 3.55e-21 | 7.11e-21 | +19.2 [+15.8, +22.8] | **supported, meaningful** | 1.66e-26; [+15.9, +22.6] |
| V4-G vs INDI (tuned) | 800 (400) | 606 / 415 | 217 / 26 | 11.08, 7.59e-29 | 3.04e-28 | +23.9 [+20.4, +27.4] | **supported, meaningful** | 5.28e-39; [+20.4, +27.4] |
| V4-G vs INDI (tuned) + prior03_w | 800 (400) | 606 / 443 | 194 / 31 | 10.09, 3.08e-24 | 9.23e-24 | +20.4 [+17.0, +23.8] | **supported, meaningful** | 2.54e-30; [+17.0, +23.8] |
| V4-G vs L1 (tuned) + prior03_w | 800 (400) | 606 / 482 | 158 / 34 | 8.32, 4.31e-17 | 4.31e-17 | +15.5 [+12.2, +18.9] | **supported, meaningful** | 1.31e-20; [+12.2, +18.8] |
| V4-G vs Neural-Fly (tuned) | 800 (400) | 606 / 370 | 253 / 17 | 12.80, 8.31e-38 | 5.82e-37 | +29.5 [+26.0, +32.9] | **supported, meaningful** | 2.04e-55; [+26.0, +33.0] |
| V4-G vs Neural-Fly (tuned) + prior03_w | 800 (400) | 606 / 416 | 207 / 17 | 11.61, 1.92e-31 | 9.59e-31 | +23.8 [+20.6, +27.0] | **supported, meaningful** | 5.48e-43; [+20.4, +26.9] |
| V4-G vs PID + I (tuned) | 800 (400) | 606 / 344 | 276 / 14 | 13.30, 1.14e-40 | 9.13e-40 | +32.8 [+29.4, +36.4] | **supported, meaningful** | 1.31e-64; [+29.2, +36.1] |
| V4-G vs PID + I (tuned) + prior03_w | 800 (400) | 606 / 374 | 248 / 16 | 12.69, 3.17e-37 | 1.9e-36 | +29.0 [+25.6, +32.4] | **supported, meaningful** | 6.03e-55; [+25.6, +32.5] |

**K9.5 recommendation rule:** V4-G PASSES independent validation: recommend it as the improved V4 configuration for medium-payload transport. (Rule: HK-G0 supported AND both non-inferiority gates vs canonical V4 hold; tracking and stratum regressions are reported, not gating.)
Heading-loss episodes and time beyond 60 deg are not in the frozen K logs; they remain development evidence (`heading_replication_results.md`).

<!-- Cups_Y1106 -->
