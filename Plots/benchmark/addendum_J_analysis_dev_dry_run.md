# Addendum J analysis: DEV DRY RUN (development stand-ins; not Addendum J)

**DEV DRY RUN. Development stand-ins, not Addendum J's configurations or seeds. These numbers are not results of J; they only show that the registered analysis runs end to end.** See `addj_analysis.dry_rows` for the stand-ins.

## Primary: HJ1 / HJ1b (Holm over two)

| | Comparator | V4 wins / comparator wins | one-sided sign-flip p (seed clusters) | Holm p | V4 - comparator pp [95 % seed-cluster t CI] | Supported | Meaningful (>= 5 pp) | Suppl.: exact McNemar p |
|---|---|---|---|---|---|---|---|---|
| HJ1 | NMPC tracking (A) [dev stand-in] | +112 / -1 | 0.000977 | 0.00195 | +55.5 [+45.6, +65.4] | yes | yes | 1.1e-32 |
| HJ1b | NMPC tracking (B) [dev stand-in] | +27 / -17 | 0.0508 | 0.0508 | +5.0 [-0.3, +10.3] | no | no | 0.0871 |

## HJ1c: V4 vs each other baseline (A), Holm over four

| Baseline | V4 wins / baseline wins | p | Holm p | pp [95 % CI] | Holds |
|---|---|---|---|---|---|
| INDI (A) [dev stand-in] | +47 / -12 | 0.000977 | 0.00391 | +17.5 [+11.4, +23.6] | yes |
| L1 (A) [dev stand-in] | +35 / -11 | 0.00391 | 0.00391 | +12.0 [+5.4, +18.6] | yes |
| Neural-Fly (A) [dev stand-in] | +59 / -10 | 0.000977 | 0.00391 | +24.5 [+16.3, +32.7] | yes |
| PID + I (A) [dev stand-in] | +63 / -5 | 0.000977 | 0.00391 | +29.0 [+22.1, +35.9] | yes |

## HJ3: shared component (B) vs complete system (A), two-sided, Holm over five

| Baseline | B wins / A wins | p | Holm p | B - A pp [95 % CI] | Significant |
|---|---|---|---|---|---|
| NMPC | +103 / -2 | 0.00195 | 0.00977 | +50.5 [+44.8, +56.2] | yes |
| INDI | +6 / -0 | 0.0625 | 0.25 | +3.0 [+0.5, +5.5] | no |
| L1 | +2 / -0 | 0.5 | 1 | +1.0 [-0.5, +2.5] | no |
| NF | +6 / -1 | 0.125 | 0.375 | +2.5 [-0.0, +5.0] | no |
| PIDI | +3 / -3 | 1 | 1 | +0.0 [-2.4, +2.4] | no |

## HJ4: residual ridge vs physics mass estimate, Holm over two

| Horizon | Missions (seeds) | Ridge MAE (g) | Physics MAE (g) | Ridge - physics (g) [95 % seed-cluster CI] | one-sided p | Holm p | Holds |
|---|---|---|---|---|---|---|---|
| 50ms | 3520 (10) | 30.1 | 101.5 | -71.4 [-75.7, -67.2] | 0.0010 | 0.0020 | yes |
| 100ms | 3520 (10) | 21.7 | 63.9 | -42.2 [-46.0, -38.3] | 0.0010 | 0.0020 | yes |

## Reported only: secondary metrics per configuration

RMSE (cm): over each configuration's own completed missions (selection-biased), failure-inclusive median (a failed mission ranks worst), and up to failure over all missions.

| Configuration | Delivered | Completed | Threshold exceeded | Path end | RMSE completed | RMSE failure-incl. | RMSE to failure | Rotor sat. (%) | Energy | Duration (s) | Grasp peak error (cm) | Grasp peak acc. (g) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| V4 (canonical) [dev stand-in] | 151 of 200 | 187 | 36 | 139 | 12.1 | 12.6 | 12.6 | 3.28 | nan | 19.45 | 20.9 | 0.44 |
| NMPC tracking (A) [dev stand-in] | 40 of 200 | 47 | 7 | 2 | 48.1 | failed | 55.1 | 1.14 | nan | 19.19 | 67.0 | 0.38 |
| NMPC tracking (B) [dev stand-in] | 141 of 200 | 177 | 36 | 41 | 27.7 | 30.0 | 29.6 | 1.33 | nan | 19.58 | 33.7 | 0.42 |
| INDI (A) [dev stand-in] | 116 of 200 | 149 | 33 | 68 | 18.7 | 22.4 | 21.9 | 1.59 | nan | 19.51 | 24.4 | 0.41 |
| INDI (B) [dev stand-in] | 122 of 200 | 156 | 34 | 70 | 17.9 | 21.6 | 21.1 | 1.58 | nan | 19.53 | 24.4 | 0.42 |
| L1 (A) [dev stand-in] | 127 of 200 | 155 | 28 | 78 | 16.2 | 19.5 | 19.4 | 1.49 | nan | 19.55 | 24.4 | 0.43 |
| L1 (B) [dev stand-in] | 129 of 200 | 155 | 26 | 78 | 16.2 | 19.5 | 19.5 | 1.44 | nan | 19.55 | 24.3 | 0.44 |
| Neural-Fly (A) [dev stand-in] | 102 of 200 | 128 | 26 | 53 | 19.0 | 25.8 | 25.3 | 1.58 | nan | 19.62 | 29.2 | 0.42 |
| Neural-Fly (B) [dev stand-in] | 107 of 200 | 128 | 21 | 54 | 18.9 | 25.6 | 25.3 | 1.58 | nan | 19.62 | 28.9 | 0.42 |
| PID + I (A) [dev stand-in] | 93 of 200 | 112 | 19 | 38 | 18.3 | 30.8 | 28.0 | 1.73 | nan | 19.63 | 31.7 | 0.42 |
| PID + I (B) [dev stand-in] | 93 of 200 | 111 | 18 | 40 | 18.1 | 30.1 | 28.0 | 1.67 | nan | 19.62 | 31.7 | 0.42 |

Paired RMSE on missions both completed (median of comparator - V4, cm): NMPC tracking (A) [dev stand-in] +38.0 (n 46); NMPC tracking (B) [dev stand-in] +14.6 (n 173); INDI (A) [dev stand-in] +7.1 (n 147); INDI (B) [dev stand-in] +6.4 (n 154); L1 (A) [dev stand-in] +5.1 (n 153); L1 (B) [dev stand-in] +5.0 (n 153); Neural-Fly (A) [dev stand-in] +8.0 (n 128); Neural-Fly (B) [dev stand-in] +8.0 (n 128); PID + I (A) [dev stand-in] +9.2 (n 111); PID + I (B) [dev stand-in] +9.1 (n 111)

## Reported only: delivered per parcel mass

| Mass (kg) | n | V4 (canonical) [dev stand-in] | NMPC tracking (A) [dev stand-in] | NMPC tracking (B) [dev stand-in] | INDI (A) [dev stand-in] | INDI (B) [dev stand-in] | L1 (A) [dev stand-in] | L1 (B) [dev stand-in] | Neural-Fly (A) [dev stand-in] | Neural-Fly (B) [dev stand-in] | PID + I (A) [dev stand-in] | PID + I (B) [dev stand-in] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.1 | 40 | 25 | 6 | 7 | 4 | 5 | 13 | 14 | 4 | 9 | 11 | 11 |
| 0.2 | 40 | 35 | 11 | 40 | 36 | 36 | 36 | 36 | 30 | 30 | 24 | 23 |
| 0.3 | 40 | 34 | 8 | 38 | 33 | 33 | 34 | 34 | 27 | 27 | 22 | 22 |
| 0.4 | 40 | 31 | 8 | 32 | 27 | 29 | 25 | 26 | 25 | 25 | 22 | 23 |
| 0.5 | 40 | 26 | 7 | 24 | 16 | 19 | 19 | 19 | 16 | 16 | 14 | 14 |

## Reported only: disturbance and sensor subsets (delivered of n)

| Condition | V4 (canonical) [dev stand-in] | L1 (A) [dev stand-in] | INDI (A) [dev stand-in] |
|---|---|---|---|
| offset | 28 of 30 | 12 of 30 | 10 of 30 |
| force | 23 of 30 | 14 of 30 | 12 of 30 |
| torque | 24 of 30 | 15 of 30 | 15 of 30 |
| combined | 22 of 30 | 13 of 30 | 9 of 30 |

AdaptiveQuadBench seed 2026: not run (reported from aqb_eval.py report --seed 2026)

<!-- Cups_Y1106 -->
