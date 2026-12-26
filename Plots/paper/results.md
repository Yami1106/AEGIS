# Paper validation study: results

Settings frozen in Code/paper/config.json (equal-budget tuning). Primary rule: tilt > 100 deg, > 5 m from the path, or touching the floor.

## H1 / H2: new test seeds 500-519, heavy parcels, wind x2 (120 flights per method, run once after freezing)

| Method | Finished [95 % CI] | Ours only / other only | McNemar p (Holm) | Finish-rate gap, ours minus other [95 % CI, seed bootstrap] | Tracking median, paired (33) | Median paired gap, Wilcoxon p (Holm) | Delivered (slip rule) | Time at thrust limit |
|---|---|---|---|---|---|---|---|---|
| ours | 104 of 120 (87 %) [79-92] | - | - | - | 13.7 cm | - | 66 (55 %) | 6.1 % |
| nmpc | 90 of 120 (75 %) [67-82] | 17 / 3 | 0.0013 | +12 [+4, +19] | 100.7 cm | +86.7 cm, 5.8e-10 | 72 (60 %) | 0.9 % |
| nf | 48 of 120 (40 %) [32-49] | 57 / 1 | 1e-15 | +47 [+37, +57] | 27.8 cm | +14.0 cm, 5.8e-10 | 12 (10 %) | 3.2 % |
| l1 | 62 of 120 (52 %) [43-60] | 42 / 0 | 6.8e-13 | +35 [+28, +43] | 22.5 cm | +8.3 cm, 5.8e-10 | 23 (19 %) | 4.2 % |
| indi | 61 of 120 (51 %) [42-60] | 45 / 2 | 1.6e-11 | +36 [+27, +46] | 26.2 cm | +11.2 cm, 5.8e-10 | 11 (9 %) | 6.5 % |
| pidi | 54 of 120 (45 %) [36-54] | 52 / 2 | 3.3e-13 | +42 [+35, +48] | 32.4 cm | +17.2 cm, 5.8e-10 | 16 (13 %) | 3.7 % |

## New test seeds, heavy parcels, wind x1

| Method | Finished [95 % CI] | Ours only / other only | McNemar p (Holm) | Finish-rate gap, ours minus other [95 % CI, seed bootstrap] | Tracking median, paired (86) | Median paired gap, Wilcoxon p (Holm) | Delivered (slip rule) | Time at thrust limit |
|---|---|---|---|---|---|---|---|---|
| ours | 119 of 120 (99 %) [95-100] | - | - | - | 8.8 cm | - | 110 (92 %) | 1.5 % |
| nmpc | 112 of 120 (93 %) [87-97] | 7 / 0 | 0.0078 | +6 [+2, +10] | 64.7 cm | +56.2 cm, 2e-15 | 110 (92 %) | 0.1 % |
| nf | 96 of 120 (80 %) [72-86] | 23 / 0 | 6e-07 | +19 [+13, +25] | 17.1 cm | +7.7 cm, 2e-15 | 59 (49 %) | 1.5 % |
| l1 | 109 of 120 (91 %) [84-95] | 10 / 0 | 0.002 | +8 [+4, +12] | 13.5 cm | +4.2 cm, 2e-15 | 92 (77 %) | 1.4 % |
| indi | 96 of 120 (80 %) [72-86] | 23 / 0 | 6e-07 | +19 [+14, +24] | 16.8 cm | +7.6 cm, 2e-15 | 63 (52 %) | 3.1 % |
| pidi | 104 of 120 (87 %) [79-92] | 15 / 0 | 9.2e-05 | +12 [+7, +19] | 17.5 cm | +8.2 cm, 2e-15 | 76 (63 %) | 1.1 % |

## Failure-rule and parcel-slip sensitivity, new test seeds, heavy, wind x2

| Rule | ours | nmpc | nf | l1 | indi | pidi | Ours ranked |
|---|---|---|---|---|---|---|---|
| primary: tilt 100, 5 m, floor | 87 % | 75 % | 40 % | 52 % | 51 % | 45 % | 1 of 6 |
| no floor rule (old) | 98 % | 91 % | 98 % | 100 % | 97 % | 92 % | 2 of 6 |
| tilt 80 | 87 % | 75 % | 40 % | 52 % | 51 % | 45 % | 1 of 6 |
| tilt 60 | 86 % | 75 % | 40 % | 52 % | 50 % | 45 % | 1 of 6 |
| 2 m from path | 83 % | 43 % | 32 % | 45 % | 46 % | 37 % | 1 of 6 |
| 1 m from path | 76 % | 1 % | 25 % | 35 % | 29 % | 24 % | 1 of 6 |
| strict: tilt 60, 1 m, floor | 76 % | 1 % | 25 % | 35 % | 29 % | 24 % | 1 of 6 |

| Delivered (finished + parcel kept) | ours | nmpc | nf | l1 | indi | pidi | Ours ranked |
|---|---|---|---|---|---|---|---|
| slip 0.5 g, 50 ms (pre-registered) | 55 % | 60 % | 10 % | 19 % | 9 % | 13 % | 2 of 6 |
| slip 0.3 g, 50 ms | 2 % | 8 % | 0 % | 1 % | 0 % | 0 % | 2 of 6 |
| slip 0.8 g, 50 ms | 74 % | 74 % | 28 % | 35 % | 25 % | 31 % | 1 of 6 |
| slip 0.5 g, instant | 44 % | 42 % | 2 % | 11 % | 7 % | 8 % | 1 of 6 |
| slip 0.5 g, 200 ms | 65 % | 66 % | 15 % | 21 % | 10 % | 18 % | 2 of 6 |

## Hybrids: a baseline + our gust stiffening (development seeds, heavy, wind x2)

| Method | Finished [95 % CI] | Ours only / other only | McNemar p (Holm) | Finish-rate gap, ours minus other [95 % CI, seed bootstrap] | Tracking median, paired (17) | Median paired gap, Wilcoxon p (Holm) | Delivered (slip rule) | Time at thrust limit |
|---|---|---|---|---|---|---|---|---|
| ours | 107 of 120 (89 %) [82-94] | - | - | - | 13.4 cm | - | 58 (48 %) | 6.0 % |
| l1_gust | 35 of 120 (29 %) [22-38] | 74 / 2 | 1.9e-19 | +60 [+51, +68] | 42.7 cm | +24.3 cm, 3.8e-05 | 4 (3 %) | 10.6 % |
| l1 | 67 of 120 (56 %) [47-64] | 40 / 0 | 2.7e-12 | +33 [+27, +41] | 24.4 cm | +11.1 cm, 3.8e-05 | 22 (18 %) | 5.0 % |
| indi_gust | 97 of 120 (81 %) [73-87] | 11 / 1 | 0.0032 | +8 [+3, +16] | 13.1 cm | -0.4 cm, 0.97 | 58 (48 %) | 5.8 % |
| indi | 66 of 120 (55 %) [46-64] | 41 / 0 | 1.8e-12 | +34 [+26, +42] | 41.4 cm | +25.3 cm, 3.8e-05 | 13 (11 %) | 7.6 % |
| nmpc | 89 of 120 (74 %) [66-81] | 21 / 3 | 0.00028 | +15 [+7, +22] | 105.5 cm | +89.4 cm, 3.8e-05 | 72 (60 %) | 1.2 % |

## Factorial ablation of ours (development seeds, heavy, wind x2, 120 flights each)

| Wind feed-forward | Gust stiffening | Damping | Observer mass | Finished |
|---|---|---|---|---|
| on | on | fixed | measured | 89 % |
| on | on | weighed | measured | 89 % |
| off | on | fixed | robot only | 88 % |
| off | on | fixed | measured | 88 % |
| on | on | fixed | robot only | 88 % |
| on | on | weighed | robot only | 88 % |
| off | on | weighed | robot only | 88 % |
| off | on | weighed | measured | 88 % |
| off | on | none | robot only | 78 % |
| off | on | none | measured | 78 % |
| on | on | none | measured | 75 % |
| on | on | none | robot only | 72 % |
| off | off | weighed | robot only | 51 % |
| off | off | weighed | measured | 51 % |
| off | off | fixed | robot only | 50 % |
| off | off | fixed | measured | 50 % |
| on | off | fixed | robot only | 48 % |
| on | off | weighed | measured | 46 % |
| on | off | none | robot only | 45 % |
| on | off | fixed | measured | 45 % |
| on | off | weighed | robot only | 44 % |
| off | off | none | robot only | 41 % |
| off | off | none | measured | 41 % |
| on | off | none | measured | 37 % |

## Robustness (H3): development seeds, heavy parcels, wind x2, 120 flights per method and perturbation

| Perturbation | Ours | NMPC + DOB | Neural-Fly | L1 adaptive | INDI | High-integral PID | Ours minus best other [95 % CI] |
|---|---|---|---|---|---|---|---|
| nominal (main) | 89 % | 74 % | 50 % | 56 % | 55 % | 52 % | +15 [+7, +22] vs NMPC + DOB |
| gust_tau_0.5 | 82 % | 75 % | 42 % | 56 % | 47 % | 44 % | +8 [-2, +17] vs NMPC + DOB |
| gust_tau_5 | 86 % | 77 % | 53 % | 60 % | 54 % | 59 % | +9 [+4, +16] vs NMPC + DOB |
| steady_3 | 18 % | 1 % | 1 % | 1 % | 1 % | 1 % | +17 [+9, +23] vs NMPC + DOB |
| steady_5 | 0 % | 0 % | 0 % | 0 % | 0 % | 0 % | +0 [+0, +0] vs NMPC + DOB |
| drag_x0.5 | 98 % | 91 % | 60 % | 88 % | 78 % | 73 % | +7 [+2, +11] vs NMPC + DOB |
| drag_x1.5 | 70 % | 62 % | 38 % | 33 % | 35 % | 39 % | +8 [+2, +14] vs NMPC + DOB |
| noise_x2 | 86 % | 63 % | 38 % | 41 % | 41 % | 42 % | +22 [+18, +28] vs NMPC + DOB |
| latency_10ms | 36 % | 79 % | 48 % | 42 % | 43 % | 50 % | -43 [-56, -31] vs NMPC + DOB |
| latency_20ms | 2 % | 63 % | 26 % | 20 % | 16 % | 25 % | -61 [-69, -53] vs NMPC + DOB |
| armature_0.0025 | 73 % | 60 % | 22 % | 10 % | 52 % | 29 % | +13 [+1, +25] vs NMPC + DOB |
| armature_0.01 | 88 % | 81 % | 52 % | 56 % | 56 % | 50 % | +7 [-2, +16] vs NMPC + DOB |
| mass_+15% | 76 % | 62 % | 36 % | 43 % | 28 % | 41 % | +14 [+8, +21] vs NMPC + DOB |
| fmax_8N | 28 % | 30 % | 8 % | 8 % | 7 % | 10 % | -2 [-11, +5] vs NMPC + DOB |
| fmax_12N | 93 % | 83 % | 60 % | 69 % | 62 % | 64 % | +10 [+4, +16] vs NMPC + DOB |

## Neural-Fly's home turf: steady wind + light turbulence (development seeds, heavy parcels, 120 flights each)

### Steady 3 m/s

| Method | Finished [95 % CI] | Ours only / other only | McNemar p (Holm) | Finish-rate gap, ours minus other [95 % CI, seed bootstrap] | Tracking median, paired (1) | Median paired gap, Wilcoxon p (Holm) | Delivered (slip rule) | Time at thrust limit |
|---|---|---|---|---|---|---|---|---|
| ours | 57 of 120 (48 %) [39-56] | - | - | - | 8.6 cm | - | 28 (23 %) | 9.0 % |
| nmpc | 2 of 120 (2 %) [0-6] | 55 / 0 | 8.3e-17 | +46 [+39, +53] | 102.7 cm | +94.1 cm, 1 | 2 (2 %) | 1.3 % |
| nf_steady | 1 of 120 (1 %) [0-5] | 56 / 0 | 8.3e-17 | +47 [+40, +54] | 18.0 cm | +9.4 cm, 1 | 1 (1 %) | 5.1 % |
| nf | 1 of 120 (1 %) [0-5] | 56 / 0 | 8.3e-17 | +47 [+40, +54] | 17.4 cm | +8.8 cm, 1 | 1 (1 %) | 5.3 % |
| l1 | 1 of 120 (1 %) [0-5] | 56 / 0 | 8.3e-17 | +47 [+40, +54] | 15.7 cm | +7.1 cm, 1 | 1 (1 %) | 4.2 % |
| indi | 1 of 120 (1 %) [0-5] | 56 / 0 | 8.3e-17 | +47 [+40, +54] | 16.1 cm | +7.5 cm, 1 | 1 (1 %) | 6.0 % |
| pidi | 1 of 120 (1 %) [0-5] | 56 / 0 | 8.3e-17 | +47 [+40, +54] | 16.1 cm | +7.5 cm, 1 | 1 (1 %) | 5.4 % |

### Steady 5 m/s

| Method | Finished [95 % CI] | Ours only / other only | McNemar p (Holm) | Finish-rate gap, ours minus other [95 % CI, seed bootstrap] | Tracking median, paired (0) | Median paired gap, Wilcoxon p (Holm) | Delivered (slip rule) | Time at thrust limit |
|---|---|---|---|---|---|---|---|---|
| ours | 1 of 120 (1 %) [0-5] | - | - | - | nan cm | - | 0 (0 %) | 12.6 % |
| nmpc | 0 of 120 (0 %) [-0-3] | 1 / 0 | 1 | +1 [+0, +2] | nan cm | +nan cm, 1 | 0 (0 %) | 3.2 % |
| nf_steady | 0 of 120 (0 %) [-0-3] | 1 / 0 | 1 | +1 [+0, +2] | nan cm | +nan cm, 1 | 0 (0 %) | 5.1 % |
| nf | 0 of 120 (0 %) [-0-3] | 1 / 0 | 1 | +1 [+0, +2] | nan cm | +nan cm, 1 | 0 (0 %) | 5.1 % |
| l1 | 0 of 120 (0 %) [-0-3] | 1 / 0 | 1 | +1 [+0, +2] | nan cm | +nan cm, 1 | 0 (0 %) | 5.1 % |
| indi | 0 of 120 (0 %) [-0-3] | 1 / 0 | 1 | +1 [+0, +2] | nan cm | +nan cm, 1 | 0 (0 %) | 5.9 % |
| pidi | 0 of 120 (0 %) [-0-3] | 1 / 0 | 1 | +1 [+0, +2] | nan cm | +nan cm, 1 | 0 (0 %) | 5.7 % |

## Neural-Fly's home turf: steady wind + light turbulence (development seeds, light parcels 0.1 / 0.2 kg, 80 flights each) - exploratory: with heavy parcels the rotors sit at 90-98 % of their limit after the pick-up

### Steady 3 m/s

| Method | Finished [95 % CI] | Ours only / other only | McNemar p (Holm) | Finish-rate gap, ours minus other [95 % CI, seed bootstrap] | Tracking median, paired (63) | Median paired gap, Wilcoxon p (Holm) | Delivered (slip rule) | Time at thrust limit |
|---|---|---|---|---|---|---|---|---|
| ours | 80 of 80 (100 %) [95-100] | - | - | - | 11.9 cm | - | 53 (66 %) | 0.0 % |
| nmpc | 70 of 80 (88 %) [78-93] | 10 / 0 | 0.00098 | +12 [+6, +19] | 120.8 cm | +107.1 cm, 1.6e-11 | 29 (36 %) | 0.0 % |
| nf_steady | 66 of 80 (82 %) [73-89] | 14 / 0 | 0.00024 | +18 [+11, +24] | 18.8 cm | +5.2 cm, 1.6e-11 | 13 (16 %) | 0.8 % |
| nf | 64 of 80 (80 %) [70-87] | 16 / 0 | 9.2e-05 | +20 [+14, +26] | 18.7 cm | +4.9 cm, 1.6e-11 | 13 (16 %) | 1.0 % |
| l1 | 65 of 80 (81 %) [71-88] | 15 / 0 | 0.00015 | +19 [+12, +25] | 18.5 cm | +4.4 cm, 1.6e-11 | 16 (20 %) | 0.6 % |
| indi | 69 of 80 (86 %) [77-92] | 11 / 0 | 0.00098 | +14 [+9, +19] | 18.7 cm | +4.7 cm, 1.6e-11 | 21 (26 %) | 0.8 % |
| pidi | 66 of 80 (82 %) [73-89] | 14 / 0 | 0.00024 | +18 [+11, +25] | 17.9 cm | +5.2 cm, 8.8e-10 | 13 (16 %) | 0.9 % |

### Steady 5 m/s

| Method | Finished [95 % CI] | Ours only / other only | McNemar p (Holm) | Finish-rate gap, ours minus other [95 % CI, seed bootstrap] | Tracking median, paired (1) | Median paired gap, Wilcoxon p (Holm) | Delivered (slip rule) | Time at thrust limit |
|---|---|---|---|---|---|---|---|---|
| ours | 7 of 80 (9 %) [4-17] | - | - | - | 7.1 cm | - | 2 (2 %) | 3.5 % |
| nmpc | 2 of 80 (2 %) [1-9] | 5 / 0 | 0.16 | +6 [+1, +11] | 59.7 cm | +52.6 cm, 1 | 0 (0 %) | 0.1 % |
| nf_steady | 2 of 80 (2 %) [1-9] | 5 / 0 | 0.16 | +6 [+1, +11] | 9.5 cm | +2.4 cm, 1 | 0 (0 %) | 1.4 % |
| nf | 2 of 80 (2 %) [1-9] | 5 / 0 | 0.16 | +6 [+1, +11] | 8.9 cm | +1.8 cm, 1 | 0 (0 %) | 1.3 % |
| l1 | 1 of 80 (1 %) [0-7] | 6 / 0 | 0.094 | +8 [+2, +12] | 9.1 cm | +2.1 cm, 1 | 0 (0 %) | 1.1 % |
| indi | 2 of 80 (2 %) [1-9] | 5 / 0 | 0.16 | +6 [+1, +11] | 7.0 cm | -0.1 cm, 1 | 0 (0 %) | 1.6 % |
| pidi | 2 of 80 (2 %) [1-9] | 5 / 0 | 0.16 | +6 [+1, +11] | 19.4 cm | +12.3 cm, 1 | 0 (0 %) | 1.2 % |

## Latency diagnosis (exploratory): ours with one part removed, 10 ms rotor-command latency, development seeds, heavy, wind x2

| Variant | Finished, no latency | Finished, 10 ms latency |
|---|---|---|
| ours (all parts) | 89 % | 36 % |
| ours without gust stiffening | 46 % | 45 % |
| ours without wind feed-forward | 88 % | 43 % |
| ours without arm damping | 75 % | 0 % |

## NMPC + DOB tuned for tracking (exploratory, added after H1): new test seeds, heavy parcels

| Wind | Setting | Finished | Within 1 m of the path | Tracking median (own finished flights) | Ours: finished / within 1 m / tracking |
|---|---|---|---|---|---|
| x1 | frozen (most finished) | 93 % | 35 % | 71.0 cm | 99 % / 98 % / 9.4 cm |
| x1 | best-tracking (#20) | 98 % | 95 % | 24.3 cm | 99 % / 98 % / 9.4 cm |
| x2 | frozen (most finished) | 75 % | 1 % | 110.4 cm | 87 % / 76 % / 15.1 cm |
| x2 | best-tracking (#20) | 72 % | 43 % | 40.7 cm | 87 % / 76 % / 15.1 cm |

## Armature check (exploratory, added after the pre-registration): ours, wind x1, heavy, seeds 300-309, 60 flights each

| Armature (kg m^2) | zeta 0.25 | zeta 0.5 | zeta 1 |
|---|---|---|---|
| 0 | 56 of 60 | 0 of 60 | 0 of 60 |
| 0.0025 | 58 of 60 | 58 of 60 | 45 of 60 |
| 0.005 | 58 of 60 | 59 of 60 | 58 of 60 |

