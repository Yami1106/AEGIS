# DEVELOPMENT DRY RUN of the Addendum K analysis: NOT a K result

**This file only demonstrates that `Code/paper/addk_analysis.py` runs end to end.** It uses the specialised benchmark's development flights (seeds 350-354; 200 matched missions per configuration; gust levels x1.5-x3), not K seeds. In that design one wind realisation is shared across gust levels and mass pairs, so the clusters are the development flight seeds (30 clusters), not K's seeds (2 paths). There are no S-x1, S-dist or V4-G flights, and the secondary configurations have all 200 missions (in K: 800 of 1600). No number here is evidence for K's hypotheses.

## (A) and (B): delivery, primary family F1 (Holm over HK-A, HK-B; cluster-aware)

#### Primary set

| Comparison | Matched missions (clusters) | V4 / comparator delivered | V4-only / comparator-only | Clustered McNemar Z, one-sided p | Holm p | V4 - comparator pp [95 % seed-cluster CI] | Claim | Supplementary: exact McNemar p; mission-level CI |
|---|---|---|---|---|---|---|---|---|
| HK-A (complete system) | 200 (30) | 142 / 118 | 35 / 11 | 2.19, 0.0142 | 0.0285 | +12.0 [+2.2, +23.5] | **supported, meaningful** | 0.000268; [+5.5, +18.5] |
| HK-B (shared component) | 200 (30) | 142 / 128 | 33 / 19 | 1.11, 0.134 | 0.134 | +7.0 [-5.3, +19.6] | **not supported** | 0.0352; [+0.0, +14.0] |

#### Secondary family S1 (Holm over eight)

| Comparison | Matched missions (clusters) | V4 / comparator delivered | V4-only / comparator-only | Clustered McNemar Z, one-sided p | Holm p | V4 - comparator pp [95 % seed-cluster CI] | Claim | Supplementary: exact McNemar p; mission-level CI |
|---|---|---|---|---|---|---|---|---|
| NMPC + DOB (tuned) | 200 (30) | 142 / 114 | 43 / 15 | 2.00, 0.0228 | 0.0455 | +14.0 [+1.1, +27.0] | **supported, meaningful** | 0.000153; [+6.5, +21.0] |
| INDI (tuned) | 200 (30) | 142 / 105 | 52 / 15 | 2.75, 0.00298 | 0.00893 | +18.5 [+6.9, +30.7] | **supported, meaningful** | 3.23e-06; [+11.0, +26.0] |
| INDI (tuned) + prior03_w | 200 (30) | 142 / 106 | 50 / 14 | 3.02, 0.00126 | 0.00504 | +18.0 [+8.5, +27.6] | **supported, meaningful** | 3.53e-06; [+11.0, +25.5] |
| L1 (tuned) + prior03_w | 200 (30) | 142 / 126 | 31 / 15 | 1.73, 0.0422 | 0.0455 | +8.0 [-0.5, +17.0] | **not supported** | 0.0129; [+2.0, +14.5] |
| Neural-Fly (tuned) | 200 (30) | 142 / 101 | 53 / 12 | 3.23, 0.000616 | 0.00339 | +20.5 [+10.4, +31.7] | **supported, meaningful** | 1.39e-07; [+13.0, +27.5] |
| Neural-Fly (tuned) + prior03_w | 200 (30) | 142 / 97 | 57 / 12 | 3.26, 0.000565 | 0.00339 | +22.5 [+11.3, +33.8] | **supported, meaningful** | 1.87e-08; [+15.0, +30.0] |
| PID + I (tuned) | 200 (30) | 142 / 87 | 60 / 5 | 3.77, 8.21e-05 | 0.000657 | +27.5 [+16.8, +38.0] | **supported, meaningful** | 2.43e-13; [+20.5, +35.0] |
| PID + I (tuned) + prior03_w | 200 (30) | 142 / 91 | 56 / 5 | 3.65, 0.00013 | 0.00091 | +25.5 [+15.6, +35.2] | **supported, meaningful** | 2.82e-12; [+19.0, +32.5] |

## Per gust level and per mass (descriptive; no trend claim)

#### Per gust level: V4 vs L1 (tuned)

| wind | Matched | V4 / comparator delivered | V4 - comparator pp [95 % seed-cluster CI] |
|---|---|---|---|
| x1.5 (2.1 m/s) | 50 | 48 / 45 | +6.0 [-2.2, +17.3] |
| x2 (2.8 m/s) | 50 | 45 / 37 | +16.0 [+0.0, +33.3] |
| x2.5 (3.4 m/s) | 50 | 30 / 20 | +20.0 [-2.0, +44.0] |
| x3 (4.1 m/s) | 50 | 19 / 16 | +6.0 [-2.0, +16.0] |

#### Per mass: V4 vs L1 (tuned)

| mass | Matched | V4 / comparator delivered | V4 - comparator pp [95 % seed-cluster CI] |
|---|---|---|---|
| 0.2 kg | 40 | 31 / 30 | +2.5 [-7.5, +12.5] |
| 0.25 kg | 40 | 29 / 30 | -2.5 [-15.0, +10.0] |
| 0.3 kg | 40 | 30 / 20 | +25.0 [+2.5, +47.5] |
| 0.35 kg | 40 | 27 / 20 | +17.5 [+2.5, +35.0] |
| 0.4 kg | 40 | 25 / 18 | +17.5 [+0.0, +35.0] |

#### Per gust level: V4 vs NMPC + DOB (tuned) + prior03_w

| wind | Matched | V4 / comparator delivered | V4 - comparator pp [95 % seed-cluster CI] |
|---|---|---|---|
| x1.5 (2.1 m/s) | 50 | 48 / 45 | +6.0 [-3.8, +17.3] |
| x2 (2.8 m/s) | 50 | 45 / 41 | +8.0 [-8.0, +25.5] |
| x2.5 (3.4 m/s) | 50 | 30 / 29 | +2.0 [-20.8, +25.5] |
| x3 (4.1 m/s) | 50 | 19 / 13 | +12.0 [-6.4, +30.6] |

#### Per mass: V4 vs NMPC + DOB (tuned) + prior03_w

| mass | Matched | V4 / comparator delivered | V4 - comparator pp [95 % seed-cluster CI] |
|---|---|---|---|
| 0.2 kg | 40 | 31 / 33 | -5.0 [-20.0, +12.5] |
| 0.25 kg | 40 | 29 / 30 | -2.5 [-17.5, +12.5] |
| 0.3 kg | 40 | 30 / 27 | +7.5 [-15.0, +32.5] |
| 0.35 kg | 40 | 27 / 21 | +15.0 [-5.0, +35.0] |
| 0.4 kg | 40 | 25 / 17 | +20.0 [-2.5, +42.5] |

### (C) Tracking error without losing completion or payload protection

| Comparator | Jointly completed (clusters) | C1 median RMSE V4 / comp (cm) | C1 median paired diff comp - V4 [95 % CI] | C1 cluster Wilcoxon p | C1 Holm | C2 V4 lower / comp lower (failed = worst) | C2 clustered sign p | C2 Holm | C3 completion V4 - comp [95 % CI] | C3 exceedance V4 - comp [95 % CI] | Up-to-failure median V4 / comp | Claim C | Suppl.: mission-level Wilcoxon p; exact sign p |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L1 (tuned) | 147 (30) | 15.7 / 21.3 | +5.4 [+4.2, +6.9] | 1.86e-09 | 3.73e-09 | 165 / 20 | 5.62e-07 | 5.62e-07 | +12.0 [+4.3, +20.3] | +0.0 [-8.0, +7.1] | 16.6 / 23.4 | **fails (C3 exceedance)** | 3.95e-22; 7.24e-30 |
| NMPC + DOB (tuned) + prior03_w | 156 (29) | 15.5 / 26.8 | +10.9 [+8.7, +13.2] | 1.86e-09 | 3.73e-09 | 178 / 10 | 1.72e-07 | 3.43e-07 | +6.0 [-1.5, +14.4] | -1.0 [-14.2, +10.1] | 16.6 / 28.8 | **fails (C3 exceedance)** | 1.19e-27; 3.22e-41 |
*C2 and the up-to-failure medians account for unsuccessful missions: C1 alone conditions on joint completion and can be biased by which missions each controller completes.*

### (D) Operating envelope: estimation objective (no pass/fail)

Fitted logistic reliability vs horizontal RMS wind; seed-cluster bootstrap 95 % CIs (2000); no extrapolation: an estimate outside the configuration's tested range is reported only as below / above it, and CI bounds beyond it are clipped and flagged. Fitted thresholds are model estimates; the observed per-cell delivery rates below are direct observations.

| Configuration | Missions | Tested range (m/s) | w90 pooled | w95 pooled | w90 0.2 kg | w90 0.25 kg | w90 0.3 kg | w90 0.35 kg | w90 0.4 kg |
|---|---|---|---|---|---|---|---|---|---|
| V4 | 200 | 2.07-4.14 | 2.61 [2.18, 3.05] | 2.20 [2.07, 2.73] (CI clipped to the tested range) | 2.99 [2.61, 3.51] | 2.75 [2.19, 3.49] | 2.57 [2.07, 4.11] (CI clipped to the tested range) | 2.69 [2.23, 3.33] | 2.12 [2.07, 2.99] (CI clipped to the tested range) |
| NMPC + DOB (tuned) | 200 | 2.07-4.14 | below the tested range (< 2.07 m/s) | below the tested range (< 2.07 m/s) | 3.01 [2.35, 4.10] | 3.05 [2.48, 4.08] | 2.22 [2.07, 3.10] (CI clipped to the tested range) | below the tested range (< 2.07 m/s) | below the tested range (< 2.07 m/s) |
| NMPC + DOB (tuned) + prior03_w | 200 | 2.07-4.14 | 2.25 [2.07, 2.87] (CI clipped to the tested range) | below the tested range (< 2.07 m/s) | 3.31 [2.96, 4.11] | 3.30 [3.02, 4.09] | 2.42 [2.07, 3.49] (CI clipped to the tested range) | below the tested range (< 2.07 m/s) | below the tested range (< 2.07 m/s) |
| INDI (tuned) | 200 | 2.07-4.14 | below the tested range (< 2.07 m/s) | below the tested range (< 2.07 m/s) | 2.85 [2.27, 3.51] | 2.61 [2.07, 3.30] (CI clipped to the tested range) | below the tested range (< 2.07 m/s) | below the tested range (< 2.07 m/s) | below the tested range (< 2.07 m/s) |
| INDI (tuned) + prior03_w | 200 | 2.07-4.14 | below the tested range (< 2.07 m/s) | below the tested range (< 2.07 m/s) | 2.51 [2.07, 3.29] (CI clipped to the tested range) | 2.42 [2.07, 3.15] (CI clipped to the tested range) | 2.27 [2.07, 2.96] (CI clipped to the tested range) | below the tested range (< 2.07 m/s) | below the tested range (< 2.07 m/s) |
| L1 (tuned) | 200 | 2.07-4.14 | below the tested range (< 2.07 m/s) | below the tested range (< 2.07 m/s) | 2.72 [2.07, 3.31] (CI clipped to the tested range) | 3.01 [2.69, 3.49] | 2.23 [2.07, 2.78] (CI clipped to the tested range) | below the tested range (< 2.07 m/s) | below the tested range (< 2.07 m/s) |
| L1 (tuned) + prior03_w | 200 | 2.07-4.14 | below the tested range (< 2.07 m/s) | below the tested range (< 2.07 m/s) | 2.84 [2.07, 3.51] (CI clipped to the tested range) | 2.72 [2.07, 3.46] (CI clipped to the tested range) | below the tested range (< 2.07 m/s) | below the tested range (< 2.07 m/s) | below the tested range (< 2.07 m/s) |
| Neural-Fly (tuned) | 200 | 2.07-4.14 | below the tested range (< 2.07 m/s) | below the tested range (< 2.07 m/s) | 2.92 [2.61, 3.42] | 2.87 [2.61, 3.42] | below the tested range (< 2.07 m/s) | below the tested range (< 2.07 m/s) | below the tested range (< 2.07 m/s) |
| Neural-Fly (tuned) + prior03_w | 200 | 2.07-4.14 | below the tested range (< 2.07 m/s) | below the tested range (< 2.07 m/s) | 2.50 [2.18, 3.40] | 2.56 [2.10, 3.41] | below the tested range (< 2.07 m/s) | below the tested range (< 2.07 m/s) | below the tested range (< 2.07 m/s) |
| PID + I (tuned) | 200 | 2.07-4.14 | below the tested range (< 2.07 m/s) | below the tested range (< 2.07 m/s) | 2.49 [2.07, 3.20] (CI clipped to the tested range) | 2.10 [2.07, 3.05] (CI clipped to the tested range) | below the tested range (< 2.07 m/s) | below the tested range (< 2.07 m/s) | below the tested range (< 2.07 m/s) |
| PID + I (tuned) + prior03_w | 200 | 2.07-4.14 | below the tested range (< 2.07 m/s) | below the tested range (< 2.07 m/s) | 2.66 [2.31, 3.40] | 2.31 [2.07, 3.40] (CI clipped to the tested range) | below the tested range (< 2.07 m/s) | below the tested range (< 2.07 m/s) | below the tested range (< 2.07 m/s) |

#### Independent estimate minus development estimate (V4; development fit from `envelope_final.assemble`)

Development (recomputed): w90 2.61 [2.29, 2.96], w95 2.16 [1.76, 2.57]; tested range 0.00-4.14 m/s (calm to x3; K tests x1-x3, so the two fits use different wind supports).

| Configuration | Threshold | K estimate [95 % CI] | Development estimate [95 % CI] | K - development (m/s) [95 % CI, independent bootstraps] |
|---|---|---|---|---|
| V4 | w90 | 2.61 [2.18, 3.05] | 2.61 [2.29, 2.96] | -0.01 [-0.54, +0.54] |
| V4 | w95 | 2.20 [2.07, 2.73] (CI clipped to the tested range) | 2.16 [1.76, 2.57] | +0.04 [-0.61, +0.71] |
*(Dev dry run: the 'K' estimate here is fitted on part of the development data itself; it only shows that the code runs.)*

#### Observed delivery rate per cell (directly observed, not fitted; Wilson 95 % CI)

**V4**

| Mass | x1.5 (2.1 m/s) | x2 (2.8 m/s) | x2.5 (3.4 m/s) | x3 (4.1 m/s) |
|---|---|---|---|---|
| 0.2 kg | 10/10 [72-100 %] | 10/10 [72-100 %] | 6/10 [31-83 %] | 5/10 [24-76 %] |
| 0.25 kg | 10/10 [72-100 %] | 9/10 [60-98 %] | 6/10 [31-83 %] | 4/10 [17-69 %] |
| 0.3 kg | 9/10 [60-98 %] | 9/10 [60-98 %] | 8/10 [49-94 %] | 4/10 [17-69 %] |
| 0.35 kg | 10/10 [72-100 %] | 9/10 [60-98 %] | 5/10 [24-76 %] | 3/10 [11-60 %] |
| 0.4 kg | 9/10 [60-98 %] | 8/10 [49-94 %] | 5/10 [24-76 %] | 3/10 [11-60 %] |

**L1 (tuned)**

| Mass | x1.5 (2.1 m/s) | x2 (2.8 m/s) | x2.5 (3.4 m/s) | x3 (4.1 m/s) |
|---|---|---|---|---|
| 0.2 kg | 10/10 [72-100 %] | 9/10 [60-98 %] | 6/10 [31-83 %] | 5/10 [24-76 %] |
| 0.25 kg | 10/10 [72-100 %] | 10/10 [72-100 %] | 6/10 [31-83 %] | 4/10 [17-69 %] |
| 0.3 kg | 9/10 [60-98 %] | 8/10 [49-94 %] | 2/10 [6-51 %] | 1/10 [2-40 %] |
| 0.35 kg | 8/10 [49-94 %] | 6/10 [31-83 %] | 3/10 [11-60 %] | 3/10 [11-60 %] |
| 0.4 kg | 8/10 [49-94 %] | 4/10 [17-69 %] | 3/10 [11-60 %] | 3/10 [11-60 %] |

**NMPC + DOB (tuned) + prior03_w**

| Mass | x1.5 (2.1 m/s) | x2 (2.8 m/s) | x2.5 (3.4 m/s) | x3 (4.1 m/s) |
|---|---|---|---|---|
| 0.2 kg | 10/10 [72-100 %] | 10/10 [72-100 %] | 8/10 [49-94 %] | 5/10 [24-76 %] |
| 0.25 kg | 10/10 [72-100 %] | 10/10 [72-100 %] | 8/10 [49-94 %] | 2/10 [6-51 %] |
| 0.3 kg | 9/10 [60-98 %] | 9/10 [60-98 %] | 6/10 [31-83 %] | 3/10 [11-60 %] |
| 0.35 kg | 8/10 [49-94 %] | 7/10 [40-89 %] | 4/10 [17-69 %] | 2/10 [6-51 %] |
| 0.4 kg | 8/10 [49-94 %] | 5/10 [24-76 %] | 3/10 [11-60 %] | 1/10 [2-40 %] |

No claim is made that V4's advantage grows with wind; see the per-level tables.

### S-x1: gust level x1 (no advantage expected or claimed)

| Configuration | Missions | Delivered | V4 - configuration pp [95 % seed-cluster CI] |
|---|---|---|---|

*No flights of this set in this run.*

### S-dist: disturbances at x2

| Configuration | Missions | Delivered | V4 - configuration pp [95 % seed-cluster CI] |
|---|---|---|---|

*No flights of this set in this run.*

## K9: V4-G (V4 + gradual heading recovery, wh_gov 60 deg) — separate candidate; never replaces canonical V4

*No V4-G flights in this run.*

<!-- Cups_Y1106 -->
