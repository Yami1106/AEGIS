# Extra checks

## Touching the floor counted as a crash

Flights that finished under the original rule (tilt > 100 deg or > 5 m from the path) but touched the floor, now counted as crashes:

| Method | Wind x1 | Wind x2 |
|---|---|---|
| Ours | 2 | 16 |
| Neural-Fly | 1 | 16 |
| L1 | 2 | 10 |
| INDI | 3 | 9 |
| PID-I | 3 | 15 |
| L1 (no damping) | 0 | 9 |
| INDI (no damping) | 5 | 13 |
| PID-I (no damping) | 2 | 14 |
| Ours, true wind+mass | 1 | 7 |

## Flights counted as crashes, flown on to 20 s with the crash rule off (heavy parcels, wind x2, dev + test)

Recovered = upright (tilt < 45 deg) and within 1 m of the path at 20 s. Floor = touched the floor before 20 s.

| Method | Counted as crashes | Hit the floor | Airborne but lost (> 1 m off or tilted) | Recovered | Finished if recoveries count |
|---|---|---|---|---|---|
| Ours | 40 | 40 | 0 | 0 | 110 of 150 (73 %) |
| Neural-Fly | 71 | 70 | 1 | 0 | 79 of 150 (53 %) |
| L1 | 71 | 71 | 0 | 0 | 79 of 150 (53 %) |
| INDI | 72 | 72 | 0 | 0 | 78 of 150 (52 %) |
| PID-I | 75 | 75 | 0 | 0 | 75 of 150 (50 %) |

## Tracking error vs wind level (development seeds 300-309, all loads, 100 flights per level)

Mean +- std and maximum of the RMS tracking error on the flights all five methods finished; finished share of all 100.

| Wind | Paired flights | Ours | Neural-Fly | L1 | INDI | PID-I |
|---|---|---|---|---|---|---|
| x0 | 99 | 10.1 +- 5.0 cm (max 32); 100 % finished | 12.2 +- 4.9 cm (max 34); 99 % finished | 10.8 +- 5.1 cm (max 32); 99 % finished | 12.1 +- 4.9 cm (max 33); 99 % finished | 8.3 +- 2.6 cm (max 18); 100 % finished |
| x0.5 | 98 | 11.0 +- 4.6 cm (max 33); 100 % finished | 13.3 +- 4.9 cm (max 34); 99 % finished | 11.6 +- 4.8 cm (max 33); 99 % finished | 12.9 +- 4.8 cm (max 34); 98 % finished | 10.9 +- 2.4 cm (max 20); 99 % finished |
| x1 | 88 | 13.5 +- 4.7 cm (max 34); 98 % finished | 17.2 +- 9.5 cm (max 69); 91 % finished | 14.3 +- 5.2 cm (max 34); 96 % finished | 15.8 +- 6.6 cm (max 53); 94 % finished | 16.5 +- 3.4 cm (max 27); 96 % finished |
| x1.5 | 72 | 16.2 +- 4.8 cm (max 36); 93 % finished | 21.9 +- 17.7 cm (max 124); 78 % finished | 18.4 +- 9.9 cm (max 83); 87 % finished | 21.3 +- 17.4 cm (max 130); 80 % finished | 23.5 +- 8.5 cm (max 79); 82 % finished |
| x2 | 57 | 19.1 +- 5.0 cm (max 38); 82 % finished | 22.8 +- 9.1 cm (max 53); 69 % finished | 22.8 +- 13.8 cm (max 83); 67 % finished | 22.5 +- 9.8 cm (max 66); 67 % finished | 31.4 +- 16.1 cm (max 126); 65 % finished |
| x2.5 | 43 | 25.5 +- 9.0 cm (max 51); 74 % finished | 29.4 +- 16.7 cm (max 111); 56 % finished | 27.0 +- 12.3 cm (max 78); 58 % finished | 28.1 +- 12.7 cm (max 75); 48 % finished | 38.2 +- 11.5 cm (max 81); 56 % finished |

## External force estimate vs the true wind + drag force (test seed 202, zigzag, 0.4 kg, wind x2)

Horizontal RMS error after the pick-up (t >= 6 s): Ours 0.84 N, Neural-Fly 0.98 N, L1 0.72 N. INDI and PID-I form no explicit force estimate. Neural-Fly's and L1's estimates also absorb the arm's reaction forces, so part of their difference from the aerodynamic force is by design.

