# main_v0: the five damped methods through the paper harness (settings before the equal-budget tuning)

Check: the harness reproduces the earlier floor-rule outcome on 2500 of 2500 flights.

## Development seeds 300-319, wind x2, heavy (120 flights per method)

| Method | Finished [95 % CI] | Ours only / other only | McNemar p (Holm) | Finish-rate gap, ours minus other [95 % CI, seed bootstrap] | Tracking median, paired (46) | Median paired gap, Wilcoxon p (Holm) | Delivered (slip rule) | Time at thrust limit |
|---|---|---|---|---|---|---|---|---|
| ours | 88 of 120 (73 %) [65-80] | - | - | - | 18.2 cm | - | 36 (30 %) | 6.6 % |
| nf | 66 of 120 (55 %) [46-64] | 26 / 4 | 5.9e-05 | +18 [+12, +23] | 24.8 cm | +6.0 cm, 6.3e-10 | 15 (12 %) | 6.9 % |
| l1 | 63 of 120 (52 %) [44-61] | 30 / 5 | 3.4e-05 | +21 [+13, +28] | 21.6 cm | +3.4 cm, 6.3e-10 | 19 (16 %) | 6.0 % |
| indi | 66 of 120 (55 %) [46-64] | 27 / 5 | 5.9e-05 | +18 [+12, +24] | 24.2 cm | +5.1 cm, 6.3e-10 | 17 (14 %) | 6.9 % |
| pidi | 60 of 120 (50 %) [41-59] | 31 / 3 | 1.5e-06 | +23 [+17, +30] | 30.4 cm | +12.9 cm, 5.7e-14 | 18 (15 %) | 7.4 % |

## Development seeds 300-319, wind x1, heavy (120 flights per method)

| Method | Finished [95 % CI] | Ours only / other only | McNemar p (Holm) | Finish-rate gap, ours minus other [95 % CI, seed bootstrap] | Tracking median, paired (99) | Median paired gap, Wilcoxon p (Holm) | Delivered (slip rule) | Time at thrust limit |
|---|---|---|---|---|---|---|---|---|
| ours | 115 of 120 (96 %) [91-98] | - | - | - | 12.1 cm | - | 102 (85 %) | 1.1 % |
| nf | 102 of 120 (85 %) [78-90] | 14 / 1 | 0.002 | +11 [+5, +17] | 15.7 cm | +3.5 cm, 1.2e-17 | 77 (64 %) | 2.8 % |
| l1 | 112 of 120 (93 %) [87-97] | 5 / 2 | 0.23 | +2 [-1, +6] | 13.2 cm | +1.3 cm, 2e-16 | 91 (76 %) | 1.4 % |
| indi | 107 of 120 (89 %) [82-94] | 9 / 1 | 0.032 | +7 [+1, +12] | 15.1 cm | +2.9 cm, 1.2e-17 | 84 (70 %) | 2.2 % |
| pidi | 110 of 120 (92 %) [85-95] | 6 / 1 | 0.12 | +4 [+1, +8] | 17.0 cm | +4.7 cm, 1.2e-17 | 96 (80 %) | 1.5 % |

## Development seeds 300-319, wind x2, all loads (200 flights per method)

| Method | Finished [95 % CI] | Ours only / other only | McNemar p (Holm) | Finish-rate gap, ours minus other [95 % CI, seed bootstrap] | Tracking median, paired (120) | Median paired gap, Wilcoxon p (Holm) | Delivered (slip rule) | Time at thrust limit |
|---|---|---|---|---|---|---|---|---|
| ours | 165 of 200 (82 %) [77-87] | - | - | - | 18.3 cm | - | 70 (35 %) | 4.1 % |
| nf | 140 of 200 (70 %) [63-76] | 29 / 4 | 1.1e-05 | +12 [+9, +16] | 20.9 cm | +1.3 cm, 6.7e-07 | 42 (21 %) | 4.4 % |
| l1 | 138 of 200 (69 %) [62-75] | 32 / 5 | 1.1e-05 | +14 [+8, +18] | 19.8 cm | +0.1 cm, 0.011 | 52 (26 %) | 3.8 % |
| indi | 140 of 200 (70 %) [63-76] | 30 / 5 | 1.1e-05 | +12 [+8, +17] | 20.6 cm | +1.1 cm, 2.3e-05 | 43 (22 %) | 4.3 % |
| pidi | 135 of 200 (68 %) [61-74] | 33 / 3 | 4.5e-07 | +15 [+10, +19] | 29.0 cm | +10.2 cm, 7.4e-21 | 48 (24 %) | 4.7 % |

## Old test seeds 200-204, wind x2, heavy (30 flights per method)

| Method | Finished [95 % CI] | Ours only / other only | McNemar p (Holm) | Finish-rate gap, ours minus other [95 % CI, seed bootstrap] | Tracking median, paired (10) | Median paired gap, Wilcoxon p (Holm) | Delivered (slip rule) | Time at thrust limit |
|---|---|---|---|---|---|---|---|---|
| ours | 22 of 30 (73 %) [56-86] | - | - | - | 17.0 cm | - | 7 (23 %) | 6.4 % |
| nf | 13 of 30 (43 %) [27-61] | 9 / 0 | 0.0059 | +30 [+13, +47] | 21.6 cm | +6.5 cm, 0.0039 | 5 (17 %) | 5.8 % |
| l1 | 16 of 30 (53 %) [36-70] | 7 / 1 | 0.035 | +20 [+17, +27] | 18.9 cm | +2.7 cm, 0.0049 | 5 (17 %) | 4.8 % |
| indi | 12 of 30 (40 %) [25-58] | 10 / 0 | 0.0039 | +33 [+20, +53] | 21.0 cm | +4.9 cm, 0.0039 | 5 (17 %) | 4.6 % |
| pidi | 15 of 30 (50 %) [33-67] | 7 / 0 | 0.016 | +23 [+10, +33] | 26.9 cm | +10.3 cm, 0.0039 | 5 (17 %) | 4.1 % |

## Old test seeds 200-204, wind x1, heavy (30 flights per method)

| Method | Finished [95 % CI] | Ours only / other only | McNemar p (Holm) | Finish-rate gap, ours minus other [95 % CI, seed bootstrap] | Tracking median, paired (24) | Median paired gap, Wilcoxon p (Holm) | Delivered (slip rule) | Time at thrust limit |
|---|---|---|---|---|---|---|---|---|
| ours | 29 of 30 (97 %) [83-99] | - | - | - | 11.8 cm | - | 27 (90 %) | 0.8 % |
| nf | 25 of 30 (83 %) [66-93] | 4 / 0 | 0.25 | +13 [+3, +23] | 16.0 cm | +3.8 cm, 2.4e-07 | 15 (50 %) | 2.7 % |
| l1 | 28 of 30 (93 %) [79-98] | 1 / 0 | 1 | +3 [+0, +10] | 13.3 cm | +1.2 cm, 6e-07 | 20 (67 %) | 0.6 % |
| indi | 26 of 30 (87 %) [70-95] | 3 / 0 | 0.38 | +10 [+3, +17] | 15.2 cm | +3.2 cm, 2.4e-07 | 18 (60 %) | 1.4 % |
| pidi | 28 of 30 (93 %) [79-98] | 1 / 0 | 1 | +3 [+0, +10] | 16.2 cm | +4.8 cm, 2.4e-07 | 21 (70 %) | 0.9 % |

## Old test seeds 200-204, wind x2, all loads (50 flights per method)

| Method | Finished [95 % CI] | Ours only / other only | McNemar p (Holm) | Finish-rate gap, ours minus other [95 % CI, seed bootstrap] | Tracking median, paired (29) | Median paired gap, Wilcoxon p (Holm) | Delivered (slip rule) | Time at thrust limit |
|---|---|---|---|---|---|---|---|---|
| ours | 42 of 50 (84 %) [71-92] | - | - | - | 20.2 cm | - | 14 (28 %) | 3.9 % |
| nf | 32 of 50 (64 %) [50-76] | 10 / 0 | 0.0029 | +20 [+8, +32] | 23.6 cm | +2.9 cm, 0.0012 | 9 (18 %) | 3.9 % |
| l1 | 35 of 50 (70 %) [56-81] | 8 / 1 | 0.02 | +14 [+10, +22] | 22.0 cm | +1.0 cm, 0.019 | 12 (24 %) | 3.2 % |
| indi | 31 of 50 (62 %) [48-74] | 11 / 0 | 0.002 | +22 [+12, +34] | 22.9 cm | +2.4 cm, 0.0052 | 10 (20 %) | 3.2 % |
| pidi | 35 of 50 (70 %) [56-81] | 7 / 0 | 0.016 | +14 [+6, +20] | 32.2 cm | +10.1 cm, 3.2e-07 | 11 (22 %) | 2.8 % |

## Failure-rule and parcel-slip sensitivity: heavy parcels, wind x2, dev + old test (150 flights per method)

| Rule | ours | nf | l1 | indi | pidi | Ours ranked |
|---|---|---|---|---|---|---|
| primary: tilt 100, 5 m, floor | 73 % | 53 % | 53 % | 52 % | 50 % | 1 of 5 |
| no floor rule (old) | 98 % | 97 % | 97 % | 99 % | 97 % | 2 of 5 |
| tilt 80 | 73 % | 53 % | 53 % | 52 % | 50 % | 1 of 5 |
| tilt 60 | 72 % | 52 % | 52 % | 51 % | 49 % | 1 of 5 |
| 2 m from path | 65 % | 44 % | 45 % | 47 % | 43 % | 1 of 5 |
| 1 m from path | 60 % | 28 % | 35 % | 32 % | 31 % | 1 of 5 |
| strict: tilt 60, 1 m, floor | 60 % | 28 % | 35 % | 32 % | 31 % | 1 of 5 |

| Delivered (finished + parcel kept) | ours | nf | l1 | indi | pidi | Ours ranked |
|---|---|---|---|---|---|---|
| slip 0.5 g, 50 ms (pre-registered) | 29 % | 13 % | 16 % | 15 % | 15 % | 1 of 5 |
| slip 0.3 g, 50 ms | 1 % | 1 % | 2 % | 1 % | 1 % | 2 of 5 |
| slip 0.8 g, 50 ms | 54 % | 29 % | 34 % | 33 % | 33 % | 1 of 5 |
| slip 0.5 g, instant | 21 % | 11 % | 13 % | 12 % | 13 % | 1 of 5 |
| slip 0.5 g, 200 ms | 36 % | 15 % | 20 % | 16 % | 18 % | 1 of 5 |

