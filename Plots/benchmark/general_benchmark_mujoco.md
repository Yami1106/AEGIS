# General flight-control benchmark (our MuJoCo simulator)

Phase 1 of the independent-validation plan: 15 general tasks, 3 robot configurations, 30 scenarios each (seeds 20000-20029), identical for every controller; every controller frozen at its paper settings (no tuning on these scenarios; NMPC + DOB is also shown with its best-tracking setting from the paper's tuning seeds). Completed = never more than 1 m from the reference, no crash, no floor contact (the mission rule). Position RMSE, maximum deviation, attitude RMSE, rotor saturation and power are over completed flights (from 2 s); 'within' counts failed flights as not within. Attitude error = angle between the thrust axis and the controller's own commanded thrust axis. Power: momentum-theory rotor induced power (estimate). See `Code/paper/benchmark.py`.

## 1. Hover, calm - bare

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) |
|---|---|---|---|---|---|---|---|---|
| Ours | 100 % | 31.2 | 31.9 | 3 / 83 / 100 % | 8.81 | 0.0 | 95 | 397 |
| Ours (deployed: cap + heading) | 97 % | 31.5 | 33.5 | 3 / 83 / 97 % | 9.20 | 0.0 | 95 | 480 |
| Geometric (plain SE(3)) | 100 % | 30.9 | 31.9 | 3 / 83 / 100 % | 8.72 | 0.0 | 95 | 370 |
| Payload-aware geometric (ours without wind handling) | 100 % | 31.3 | 31.9 | 3 / 83 / 100 % | 8.81 | 0.0 | 95 | 353 |
| PID + I | 100 % | 14.2 | 27.6 | 3 / 87 / 100 % | 8.80 | 0.0 | 95 | 399 |
| INDI | 100 % | 30.9 | 31.9 | 3 / 83 / 100 % | 8.82 | 0.0 | 95 | 400 |
| L1 adaptive | 100 % | 31.2 | 32.1 | 3 / 83 / 100 % | 8.85 | 0.0 | 95 | 393 |
| Neural-Fly | 100 % | 30.7 | 31.6 | 3 / 83 / 100 % | 8.80 | 0.0 | 95 | 395 |
| NMPC + DOB (paper setting) | 3 % | 34.6 | inf | 0 / 3 / 3 % | 1.36 | 0.0 | 93 | 4345 |
| NMPC + DOB (tuned for tracking) | 83 % | 63.7 | 71.9 | 0 / 27 / 83 % | 7.87 | 0.0 | 94 | 4178 |

## 1. Hover, calm - arm

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) |
|---|---|---|---|---|---|---|---|---|
| Ours | 100 % | 13.9 | 17.8 | 27 / 93 / 100 % | 4.39 | 0.0 | 175 | 391 |
| Ours (deployed: cap + heading) | 100 % | 14.3 | 18.4 | 23 / 93 / 100 % | 4.60 | 0.0 | 175 | 476 |
| Geometric (plain SE(3)) | 100 % | 15.8 | 19.7 | 17 / 93 / 100 % | 4.35 | 0.0 | 175 | 368 |
| Payload-aware geometric (ours without wind handling) | 100 % | 16.3 | 19.7 | 17 / 93 / 100 % | 4.38 | 0.0 | 175 | 429 |
| PID + I | 100 % | 8.3 | 14.6 | 33 / 100 / 100 % | 4.39 | 0.0 | 175 | 391 |
| INDI | 100 % | 13.7 | 18.0 | 20 / 93 / 100 % | 4.43 | 0.0 | 175 | 395 |
| L1 adaptive | 100 % | 13.9 | 17.9 | 23 / 93 / 100 % | 4.56 | 0.0 | 175 | 388 |
| Neural-Fly | 100 % | 13.6 | 18.0 | 17 / 93 / 100 % | 4.38 | 0.0 | 175 | 388 |
| NMPC + DOB (paper setting) | 33 % | 55.4 | inf | 0 / 13 / 33 % | 2.21 | 0.0 | 175 | 4663 |
| NMPC + DOB (tuned for tracking) | 93 % | 28.9 | 39.0 | 7 / 60 / 93 % | 4.17 | 0.0 | 175 | 4720 |

## 2. Hover, steady wind 2-6 m/s - bare

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) |
|---|---|---|---|---|---|---|---|---|
| Ours | 100 % | 31.6 | 32.2 | 3 / 83 / 100 % | 8.88 | 0.0 | 96 | 396 |
| Ours (deployed: cap + heading) | 83 % | 34.8 | 40.4 | 3 / 63 / 83 % | 9.63 | 0.0 | 96 | 510 |
| Geometric (plain SE(3)) | 97 % | 43.8 | 45.9 | 7 / 57 / 97 % | 8.64 | 0.0 | 96 | 367 |
| Payload-aware geometric (ours without wind handling) | 97 % | 44.0 | 46.3 | 7 / 57 / 97 % | 8.73 | 0.0 | 96 | 432 |
| PID + I | 100 % | 20.5 | 40.1 | 7 / 63 / 100 % | 8.87 | 0.0 | 96 | 395 |
| INDI | 100 % | 31.6 | 32.7 | 3 / 83 / 100 % | 8.88 | 0.0 | 96 | 395 |
| L1 adaptive | 100 % | 31.8 | 32.7 | 3 / 83 / 100 % | 8.92 | 0.0 | 96 | 391 |
| Neural-Fly | 100 % | 31.7 | 35.4 | 0 / 83 / 100 % | 8.88 | 0.0 | 96 | 392 |
| NMPC + DOB (paper setting) | 3 % | 38.1 | inf | 0 / 3 / 3 % | 1.40 | 0.0 | 94 | 4495 |
| NMPC + DOB (tuned for tracking) | 83 % | 64.7 | 72.7 | 0 / 23 / 83 % | 7.96 | 0.0 | 96 | 4681 |

## 2. Hover, steady wind 2-6 m/s - arm

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) |
|---|---|---|---|---|---|---|---|---|
| Ours | 93 % | 26.1 | 31.8 | 7 / 73 / 93 % | 7.60 | 0.0 | 178 | 392 |
| Ours (deployed: cap + heading) | 100 % | 19.6 | 29.0 | 3 / 87 / 100 % | 6.21 | 0.0 | 176 | 510 |
| Geometric (plain SE(3)) | 87 % | 43.7 | 52.6 | 0 / 43 / 87 % | 6.51 | 0.0 | 178 | 368 |
| Payload-aware geometric (ours without wind handling) | 77 % | 44.5 | 53.0 | 0 / 37 / 77 % | 6.73 | 0.0 | 177 | 415 |
| PID + I | 83 % | 21.2 | 42.6 | 0 / 67 / 83 % | 7.53 | 0.0 | 178 | 391 |
| INDI | 83 % | 25.4 | 31.9 | 3 / 73 / 83 % | 7.53 | 0.0 | 178 | 394 |
| L1 adaptive | 87 % | 26.6 | 32.7 | 7 / 73 / 87 % | 7.65 | 0.0 | 178 | 388 |
| Neural-Fly | 90 % | 25.3 | 32.0 | 0 / 77 / 90 % | 7.62 | 0.0 | 178 | 390 |
| NMPC + DOB (paper setting) | 10 % | 54.8 | inf | 0 / 0 / 10 % | 2.16 | 0.0 | 178 | 4447 |
| NMPC + DOB (tuned for tracking) | 77 % | 47.7 | 70.0 | 0 / 27 / 77 % | 6.72 | 0.0 | 178 | 4680 |

## 3. Hover, strong gusts - bare

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) |
|---|---|---|---|---|---|---|---|---|
| Ours | 100 % | 32.7 | 42.4 | 0 / 67 / 100 % | 9.37 | 0.0 | 95 | 403 |
| Ours (deployed: cap + heading) | 83 % | 35.6 | 55.2 | 0 / 47 / 83 % | 10.50 | 0.0 | 95 | 491 |
| Geometric (plain SE(3)) | 100 % | 35.2 | 52.5 | 0 / 37 / 100 % | 9.03 | 0.0 | 95 | 375 |
| Payload-aware geometric (ours without wind handling) | 100 % | 35.6 | 53.4 | 0 / 33 / 100 % | 9.12 | 0.0 | 95 | 416 |
| PID + I | 100 % | 20.5 | 41.6 | 0 / 80 / 100 % | 9.12 | 0.0 | 95 | 398 |
| INDI | 100 % | 32.0 | 39.3 | 0 / 80 / 100 % | 9.59 | 0.0 | 95 | 400 |
| L1 adaptive | 100 % | 32.3 | 39.0 | 0 / 80 / 100 % | 9.54 | 0.0 | 95 | 393 |
| Neural-Fly | 100 % | 33.9 | 47.7 | 0 / 50 / 100 % | 9.35 | 0.0 | 95 | 396 |
| NMPC + DOB (paper setting) | 3 % | 38.9 | inf | 0 / 0 / 3 % | 2.17 | 0.0 | 94 | 4435 |
| NMPC + DOB (tuned for tracking) | 63 % | 51.8 | 86.7 | 0 / 10 / 63 % | 7.00 | 0.0 | 95 | 4622 |

## 3. Hover, strong gusts - arm

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) |
|---|---|---|---|---|---|---|---|---|
| Ours | 100 % | 21.1 | 39.4 | 0 / 83 / 100 % | 7.11 | 0.0 | 178 | 389 |
| Ours (deployed: cap + heading) | 87 % | 21.7 | 43.1 | 0 / 67 / 87 % | 7.62 | 0.0 | 178 | 481 |
| Geometric (plain SE(3)) | 93 % | 28.7 | 51.6 | 0 / 43 / 93 % | 6.43 | 0.0 | 177 | 366 |
| Payload-aware geometric (ours without wind handling) | 90 % | 29.9 | 56.6 | 0 / 40 / 90 % | 6.87 | 0.0 | 178 | 417 |
| PID + I | 100 % | 26.0 | 48.9 | 0 / 53 / 100 % | 6.96 | 0.0 | 178 | 389 |
| INDI | 97 % | 20.6 | 37.2 | 0 / 80 / 97 % | 7.28 | 0.0 | 178 | 391 |
| L1 adaptive | 97 % | 20.2 | 37.1 | 0 / 83 / 97 % | 7.08 | 0.0 | 178 | 385 |
| Neural-Fly | 100 % | 23.9 | 45.7 | 0 / 73 / 100 % | 7.15 | 0.0 | 178 | 387 |
| NMPC + DOB (paper setting) | 10 % | 55.4 | inf | 0 / 0 / 10 % | 3.77 | 0.0 | 178 | 4434 |
| NMPC + DOB (tuned for tracking) | 83 % | 41.8 | 73.2 | 0 / 20 / 83 % | 6.69 | 0.0 | 178 | 4480 |

## 4. Hover, unknown parcel - loaded

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) |
|---|---|---|---|---|---|---|---|---|
| Ours | 100 % | 7.4 | 19.6 | 10 / 97 / 100 % | 2.87 | 0.0 | 221 | 388 |
| Ours (deployed: cap + heading) | 100 % | 7.4 | 19.8 | 10 / 97 / 100 % | 2.86 | 0.0 | 221 | 472 |
| Geometric (plain SE(3)) | 47 % | 38.0 | inf | 3 / 27 / 47 % | 8.92 | 0.0 | 199 | 366 |
| Payload-aware geometric (ours without wind handling) | 100 % | 9.2 | 22.9 | 10 / 97 / 100 % | 3.25 | 0.0 | 221 | 413 |
| PID + I | 100 % | 6.7 | 21.7 | 13 / 100 / 100 % | 3.43 | 0.0 | 221 | 388 |
| INDI | 100 % | 10.2 | 22.8 | 13 / 97 / 100 % | 4.53 | 0.0 | 221 | 390 |
| L1 adaptive | 100 % | 7.9 | 21.0 | 10 / 97 / 100 % | 4.21 | 0.0 | 221 | 385 |
| Neural-Fly | 100 % | 8.7 | 22.1 | 13 / 97 / 100 % | 3.90 | 0.0 | 221 | 386 |
| NMPC + DOB (paper setting) | 80 % | 49.3 | 69.0 | 0 / 27 / 80 % | 2.62 | 0.0 | 230 | 4466 |
| NMPC + DOB (tuned for tracking) | 97 % | 16.0 | 30.5 | 3 / 90 / 97 % | 2.88 | 0.0 | 223 | 4456 |

## 5. Line, calm - bare

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) |
|---|---|---|---|---|---|---|---|---|
| Ours | 100 % | 38.4 | 39.3 | 3 / 73 / 100 % | 10.93 | 0.0 | 94 | 397 |
| Ours (deployed: cap + heading) | 93 % | 37.4 | 40.9 | 3 / 67 / 93 % | 10.57 | 0.0 | 94 | 477 |
| Geometric (plain SE(3)) | 100 % | 38.6 | 39.7 | 3 / 73 / 100 % | 10.81 | 0.0 | 94 | 370 |
| Payload-aware geometric (ours without wind handling) | 100 % | 39.1 | 39.8 | 3 / 73 / 100 % | 10.92 | 0.0 | 94 | 418 |
| PID + I | 100 % | 17.6 | 33.9 | 3 / 83 / 100 % | 10.92 | 0.0 | 94 | 396 |
| INDI | 100 % | 37.6 | 38.9 | 7 / 70 / 100 % | 10.94 | 0.0 | 94 | 398 |
| L1 adaptive | 100 % | 38.4 | 39.3 | 3 / 73 / 100 % | 10.97 | 0.0 | 94 | 393 |
| Neural-Fly | 100 % | 37.4 | 38.9 | 7 / 73 / 100 % | 10.92 | 0.0 | 94 | 393 |
| NMPC + DOB (paper setting) | 7 % | 70.1 | inf | 0 / 0 / 7 % | 2.63 | 0.0 | 93 | 4411 |
| NMPC + DOB (tuned for tracking) | 53 % | 52.7 | 89.5 | 0 / 27 / 53 % | 6.83 | 0.0 | 94 | 4460 |

## 5. Line, calm - arm

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) |
|---|---|---|---|---|---|---|---|---|
| Ours | 100 % | 14.9 | 18.1 | 27 / 97 / 100 % | 4.42 | 0.0 | 174 | 393 |
| Ours (deployed: cap + heading) | 100 % | 15.9 | 19.6 | 23 / 90 / 100 % | 4.60 | 0.0 | 174 | 474 |
| Geometric (plain SE(3)) | 100 % | 15.8 | 19.2 | 17 / 97 / 100 % | 4.36 | 0.0 | 174 | 371 |
| Payload-aware geometric (ours without wind handling) | 100 % | 16.1 | 19.3 | 17 / 97 / 100 % | 4.40 | 0.0 | 174 | 416 |
| PID + I | 100 % | 8.0 | 14.4 | 30 / 97 / 100 % | 4.42 | 0.0 | 174 | 392 |
| INDI | 100 % | 15.8 | 19.3 | 27 / 93 / 100 % | 4.45 | 0.0 | 174 | 394 |
| L1 adaptive | 100 % | 14.9 | 18.1 | 27 / 97 / 100 % | 4.59 | 0.0 | 174 | 388 |
| Neural-Fly | 100 % | 15.8 | 19.1 | 30 / 93 / 100 % | 4.41 | 0.0 | 174 | 390 |
| NMPC + DOB (paper setting) | 40 % | 47.7 | inf | 0 / 13 / 40 % | 2.00 | 0.0 | 173 | 4366 |
| NMPC + DOB (tuned for tracking) | 90 % | 29.0 | 39.4 | 7 / 63 / 90 % | 4.11 | 0.0 | 174 | 4476 |

## 6. Circle, calm - bare

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) |
|---|---|---|---|---|---|---|---|---|
| Ours | 100 % | 31.2 | 32.4 | 10 / 77 / 100 % | 8.40 | 0.0 | 95 | 401 |
| Ours (deployed: cap + heading) | 93 % | 32.2 | 36.1 | 10 / 70 / 93 % | 8.64 | 0.0 | 95 | 483 |
| Geometric (plain SE(3)) | 100 % | 31.4 | 34.5 | 7 / 77 / 100 % | 8.31 | 0.0 | 95 | 371 |
| Payload-aware geometric (ours without wind handling) | 100 % | 31.7 | 34.5 | 7 / 77 / 100 % | 8.40 | 0.0 | 95 | 420 |
| PID + I | 100 % | 14.6 | 27.6 | 13 / 87 / 100 % | 8.40 | 0.0 | 95 | 398 |
| INDI | 100 % | 33.1 | 34.5 | 13 / 80 / 100 % | 8.41 | 0.0 | 95 | 401 |
| L1 adaptive | 100 % | 31.2 | 32.4 | 10 / 80 / 100 % | 8.45 | 0.0 | 95 | 395 |
| Neural-Fly | 100 % | 33.1 | 34.6 | 13 / 77 / 100 % | 8.40 | 0.0 | 95 | 396 |
| NMPC + DOB (paper setting) | 17 % | 59.2 | inf | 0 / 3 / 17 % | 2.22 | 0.0 | 94 | 4434 |
| NMPC + DOB (tuned for tracking) | 73 % | 55.8 | 72.6 | 3 / 23 / 73 % | 7.08 | 0.0 | 95 | 4512 |

## 6. Circle, calm - arm

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) |
|---|---|---|---|---|---|---|---|---|
| Ours | 100 % | 12.7 | 17.6 | 13 / 97 / 100 % | 3.61 | 0.0 | 174 | 398 |
| Ours (deployed: cap + heading) | 100 % | 14.0 | 19.4 | 13 / 93 / 100 % | 4.04 | 0.0 | 174 | 482 |
| Geometric (plain SE(3)) | 100 % | 14.5 | 21.0 | 10 / 97 / 100 % | 3.58 | 0.0 | 174 | 373 |
| Payload-aware geometric (ours without wind handling) | 100 % | 14.7 | 21.0 | 10 / 97 / 100 % | 3.60 | 0.0 | 174 | 416 |
| PID + I | 100 % | 8.5 | 16.0 | 23 / 100 / 100 % | 3.61 | 0.0 | 174 | 397 |
| INDI | 100 % | 13.5 | 18.3 | 10 / 97 / 100 % | 3.67 | 0.0 | 174 | 398 |
| L1 adaptive | 100 % | 12.7 | 17.6 | 13 / 97 / 100 % | 3.82 | 0.0 | 174 | 392 |
| Neural-Fly | 100 % | 13.6 | 19.4 | 10 / 97 / 100 % | 3.61 | 0.0 | 174 | 396 |
| NMPC + DOB (paper setting) | 40 % | 55.4 | inf | 0 / 10 / 40 % | 2.36 | 0.0 | 175 | 4419 |
| NMPC + DOB (tuned for tracking) | 93 % | 24.5 | 37.6 | 3 / 67 / 93 % | 3.40 | 0.0 | 174 | 4506 |

## 7. Circle, strong gusts - bare

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) |
|---|---|---|---|---|---|---|---|---|
| Ours | 100 % | 32.7 | 43.2 | 0 / 57 / 100 % | 9.08 | 0.0 | 95 | 401 |
| Ours (deployed: cap + heading) | 70 % | 33.3 | 61.5 | 0 / 40 / 70 % | 9.57 | 0.0 | 95 | 497 |
| Geometric (plain SE(3)) | 97 % | 37.5 | 58.4 | 0 / 27 / 97 % | 8.17 | 0.0 | 95 | 373 |
| Payload-aware geometric (ours without wind handling) | 97 % | 38.0 | 58.6 | 0 / 27 / 97 % | 8.26 | 0.0 | 95 | 423 |
| PID + I | 100 % | 23.4 | 44.3 | 0 / 73 / 100 % | 8.80 | 0.0 | 95 | 401 |
| INDI | 100 % | 33.9 | 39.4 | 0 / 70 / 100 % | 9.29 | 0.0 | 95 | 402 |
| L1 adaptive | 100 % | 32.0 | 37.4 | 0 / 70 / 100 % | 9.24 | 0.0 | 95 | 399 |
| Neural-Fly | 100 % | 35.1 | 48.4 | 0 / 53 / 100 % | 9.06 | 0.0 | 95 | 398 |
| NMPC + DOB (paper setting) | 13 % | 55.9 | inf | 0 / 0 / 13 % | 2.71 | 0.0 | 94 | 4420 |
| NMPC + DOB (tuned for tracking) | 57 % | 53.7 | 83.0 | 0 / 23 / 57 % | 7.17 | 0.0 | 95 | 4499 |

## 7. Circle, strong gusts - arm

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) |
|---|---|---|---|---|---|---|---|---|
| Ours | 100 % | 20.9 | 41.5 | 0 / 67 / 100 % | 6.64 | 0.0 | 178 | 398 |
| Ours (deployed: cap + heading) | 83 % | 19.8 | 47.4 | 0 / 53 / 83 % | 7.02 | 0.0 | 179 | 491 |
| Geometric (plain SE(3)) | 93 % | 28.7 | 58.1 | 0 / 30 / 93 % | 6.08 | 0.0 | 178 | 373 |
| Payload-aware geometric (ours without wind handling) | 93 % | 29.4 | 58.2 | 0 / 20 / 93 % | 6.43 | 0.0 | 178 | 420 |
| PID + I | 100 % | 27.1 | 50.4 | 0 / 47 / 100 % | 6.53 | 0.0 | 178 | 399 |
| INDI | 100 % | 19.6 | 40.3 | 0 / 77 / 100 % | 6.82 | 0.0 | 178 | 397 |
| L1 adaptive | 100 % | 19.7 | 39.6 | 0 / 73 / 100 % | 6.63 | 0.0 | 178 | 392 |
| Neural-Fly | 97 % | 24.4 | 47.3 | 0 / 53 / 97 % | 6.86 | 0.0 | 178 | 396 |
| NMPC + DOB (paper setting) | 3 % | 46.6 | inf | 0 / 0 / 3 % | 3.79 | 0.0 | 175 | 4387 |
| NMPC + DOB (tuned for tracking) | 73 % | 35.8 | 76.8 | 0 / 20 / 73 % | 5.75 | 0.0 | 178 | 4530 |

## 7. Circle, strong gusts - loaded

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) |
|---|---|---|---|---|---|---|---|---|
| Ours | 80 % | 14.5 | 41.1 | 0 / 70 / 80 % | 6.42 | 0.0 | 217 | 399 |
| Ours (deployed: cap + heading) | 80 % | 15.3 | 42.4 | 0 / 63 / 80 % | 5.41 | 0.0 | 217 | 493 |
| Geometric (plain SE(3)) | 33 % | 35.7 | inf | 0 / 3 / 33 % | 7.59 | 0.0 | 190 | 376 |
| Payload-aware geometric (ours without wind handling) | 53 % | 32.9 | 94.4 | 0 / 10 / 53 % | 7.73 | 0.0 | 202 | 423 |
| PID + I | 53 % | 28.2 | 90.2 | 0 / 13 / 53 % | 7.78 | 0.0 | 202 | 398 |
| INDI | 50 % | 19.9 | inf | 0 / 33 / 50 % | 7.67 | 0.0 | 202 | 404 |
| L1 adaptive | 50 % | 19.0 | inf | 0 / 33 / 50 % | 7.47 | 0.0 | 202 | 395 |
| Neural-Fly | 50 % | 24.4 | inf | 0 / 20 / 50 % | 7.83 | 0.0 | 202 | 397 |
| NMPC + DOB (paper setting) | 3 % | 45.8 | inf | 0 / 0 / 3 % | 4.92 | 0.0 | 215 | 4473 |
| NMPC + DOB (tuned for tracking) | 50 % | 32.9 | inf | 0 / 10 / 50 % | 7.11 | 0.0 | 206 | 4556 |

## 8. Figure eight, calm - bare

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) |
|---|---|---|---|---|---|---|---|---|
| Ours | 100 % | 36.8 | 38.0 | 10 / 73 / 100 % | 10.35 | 0.0 | 95 | 400 |
| Ours (deployed: cap + heading) | 90 % | 32.5 | 43.0 | 10 / 63 / 90 % | 9.14 | 0.0 | 94 | 485 |
| Geometric (plain SE(3)) | 100 % | 36.8 | 39.5 | 7 / 73 / 100 % | 10.24 | 0.0 | 95 | 376 |
| Payload-aware geometric (ours without wind handling) | 100 % | 37.3 | 39.6 | 7 / 73 / 100 % | 10.34 | 0.0 | 95 | 425 |
| PID + I | 100 % | 16.8 | 32.8 | 13 / 83 / 100 % | 10.34 | 0.0 | 95 | 401 |
| INDI | 100 % | 35.8 | 37.4 | 10 / 73 / 100 % | 10.36 | 0.0 | 95 | 403 |
| L1 adaptive | 100 % | 36.8 | 38.0 | 10 / 73 / 100 % | 10.39 | 0.0 | 95 | 395 |
| Neural-Fly | 100 % | 35.7 | 37.3 | 10 / 73 / 100 % | 10.34 | 0.0 | 95 | 397 |
| NMPC + DOB (paper setting) | 13 % | 48.7 | inf | 0 / 7 / 13 % | 1.89 | 0.0 | 94 | 4454 |
| NMPC + DOB (tuned for tracking) | 70 % | 61.6 | 86.0 | 3 / 27 / 70 % | 7.08 | 0.0 | 95 | 4467 |

## 8. Figure eight, calm - arm

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) |
|---|---|---|---|---|---|---|---|---|
| Ours | 100 % | 14.3 | 18.8 | 13 / 93 / 100 % | 4.29 | 0.0 | 174 | 404 |
| Ours (deployed: cap + heading) | 100 % | 15.8 | 21.1 | 7 / 90 / 100 % | 4.79 | 0.0 | 174 | 487 |
| Geometric (plain SE(3)) | 100 % | 15.0 | 21.0 | 3 / 93 / 100 % | 4.24 | 0.0 | 174 | 378 |
| Payload-aware geometric (ours without wind handling) | 100 % | 15.5 | 21.1 | 3 / 93 / 100 % | 4.28 | 0.0 | 174 | 423 |
| PID + I | 100 % | 8.3 | 14.4 | 20 / 100 / 100 % | 4.28 | 0.0 | 174 | 402 |
| INDI | 100 % | 14.8 | 19.1 | 13 / 93 / 100 % | 4.32 | 0.0 | 174 | 407 |
| L1 adaptive | 100 % | 14.3 | 18.9 | 13 / 93 / 100 % | 4.46 | 0.0 | 174 | 401 |
| Neural-Fly | 100 % | 14.9 | 20.3 | 7 / 93 / 100 % | 4.28 | 0.0 | 174 | 402 |
| NMPC + DOB (paper setting) | 30 % | 58.7 | inf | 0 / 7 / 30 % | 2.35 | 0.0 | 173 | 4417 |
| NMPC + DOB (tuned for tracking) | 93 % | 29.3 | 41.0 | 0 / 63 / 93 % | 4.08 | 0.0 | 173 | 4494 |

## 9. Figure eight, strong gusts - bare

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) |
|---|---|---|---|---|---|---|---|---|
| Ours | 100 % | 37.9 | 47.1 | 0 / 57 / 100 % | 10.81 | 0.0 | 96 | 409 |
| Ours (deployed: cap + heading) | 67 % | 34.2 | 68.2 | 0 / 37 / 67 % | 9.80 | 0.0 | 96 | 507 |
| Geometric (plain SE(3)) | 97 % | 36.0 | 57.0 | 0 / 33 / 97 % | 10.41 | 0.0 | 95 | 382 |
| Payload-aware geometric (ours without wind handling) | 97 % | 36.4 | 57.2 | 0 / 33 / 97 % | 10.52 | 0.0 | 95 | 431 |
| PID + I | 100 % | 22.4 | 43.6 | 0 / 70 / 100 % | 10.64 | 0.0 | 96 | 409 |
| INDI | 100 % | 36.7 | 43.7 | 0 / 67 / 100 % | 10.96 | 0.0 | 96 | 410 |
| L1 adaptive | 100 % | 37.5 | 43.8 | 0 / 67 / 100 % | 10.93 | 0.0 | 96 | 406 |
| Neural-Fly | 100 % | 37.3 | 50.0 | 0 / 50 / 100 % | 10.76 | 0.0 | 96 | 407 |
| NMPC + DOB (paper setting) | 10 % | 46.4 | inf | 0 / 0 / 10 % | 2.35 | 0.0 | 96 | 4495 |
| NMPC + DOB (tuned for tracking) | 53 % | 49.1 | 96.7 | 0 / 20 / 53 % | 6.39 | 0.0 | 95 | 4480 |

## 9. Figure eight, strong gusts - arm

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) |
|---|---|---|---|---|---|---|---|---|
| Ours | 97 % | 19.8 | 38.9 | 0 / 67 / 97 % | 6.49 | 0.0 | 177 | 406 |
| Ours (deployed: cap + heading) | 70 % | 18.8 | 52.2 | 0 / 47 / 70 % | 6.80 | 0.0 | 177 | 505 |
| Geometric (plain SE(3)) | 90 % | 28.0 | 58.7 | 0 / 37 / 90 % | 5.67 | 0.0 | 177 | 382 |
| Payload-aware geometric (ours without wind handling) | 90 % | 29.2 | 59.8 | 0 / 30 / 90 % | 5.93 | 0.0 | 177 | 426 |
| PID + I | 97 % | 26.9 | 52.8 | 0 / 40 / 97 % | 6.20 | 0.0 | 177 | 406 |
| INDI | 97 % | 18.7 | 38.1 | 0 / 70 / 97 % | 6.59 | 0.0 | 177 | 407 |
| L1 adaptive | 97 % | 18.7 | 37.2 | 0 / 70 / 97 % | 6.46 | 0.0 | 177 | 400 |
| Neural-Fly | 97 % | 22.8 | 45.6 | 0 / 57 / 97 % | 6.63 | 0.0 | 177 | 401 |
| NMPC + DOB (paper setting) | 3 % | 58.2 | inf | 0 / 0 / 3 % | 3.38 | 0.0 | 177 | 4468 |
| NMPC + DOB (tuned for tracking) | 77 % | 35.6 | 74.5 | 0 / 23 / 77 % | 5.80 | 0.0 | 177 | 4480 |

## 9. Figure eight, strong gusts - loaded

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) |
|---|---|---|---|---|---|---|---|---|
| Ours | 83 % | 15.2 | 33.9 | 0 / 70 / 83 % | 6.16 | 0.0 | 227 | 404 |
| Ours (deployed: cap + heading) | 83 % | 14.7 | 35.2 | 0 / 77 / 83 % | 5.69 | 0.0 | 227 | 498 |
| Geometric (plain SE(3)) | 23 % | 31.2 | inf | 0 / 3 / 23 % | 7.52 | 0.0 | 182 | 380 |
| Payload-aware geometric (ours without wind handling) | 47 % | 30.5 | inf | 0 / 17 / 47 % | 7.70 | 0.0 | 207 | 426 |
| PID + I | 47 % | 28.4 | inf | 0 / 20 / 47 % | 7.66 | 0.0 | 204 | 401 |
| INDI | 53 % | 22.1 | 88.8 | 0 / 33 / 53 % | 8.06 | 0.0 | 207 | 404 |
| L1 adaptive | 60 % | 21.1 | 85.3 | 0 / 33 / 60 % | 8.94 | 0.0 | 210 | 401 |
| Neural-Fly | 43 % | 22.7 | inf | 0 / 27 / 43 % | 7.17 | 0.0 | 204 | 400 |
| NMPC + DOB (paper setting) | 0 % | nan | nan | 0 / 0 / 0 % | nan | nan | nan | 4454 |
| NMPC + DOB (tuned for tracking) | 57 % | 35.9 | 95.8 | 0 / 13 / 57 % | 7.11 | 0.0 | 215 | 4516 |

## 10. 3D helix, moderate gusts - bare

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) |
|---|---|---|---|---|---|---|---|---|
| Ours | 100 % | 32.0 | 36.4 | 3 / 67 / 100 % | 8.71 | 0.0 | 95 | 411 |
| Ours (deployed: cap + heading) | 77 % | 32.6 | 44.1 | 3 / 60 / 77 % | 9.63 | 0.0 | 95 | 496 |
| Geometric (plain SE(3)) | 100 % | 34.4 | 42.0 | 0 / 63 / 100 % | 8.56 | 0.0 | 95 | 384 |
| Payload-aware geometric (ours without wind handling) | 100 % | 34.8 | 42.1 | 0 / 63 / 100 % | 8.65 | 0.0 | 95 | 431 |
| PID + I | 100 % | 17.5 | 31.5 | 0 / 87 / 100 % | 8.65 | 0.0 | 95 | 411 |
| INDI | 100 % | 32.5 | 34.9 | 3 / 70 / 100 % | 8.75 | 0.0 | 95 | 411 |
| L1 adaptive | 100 % | 32.0 | 34.9 | 3 / 67 / 100 % | 8.77 | 0.0 | 95 | 404 |
| Neural-Fly | 100 % | 32.2 | 37.1 | 0 / 67 / 100 % | 8.68 | 0.0 | 95 | 406 |
| NMPC + DOB (paper setting) | 3 % | 26.1 | inf | 0 / 3 / 3 % | 1.22 | 0.0 | 95 | 4528 |
| NMPC + DOB (tuned for tracking) | 67 % | 57.5 | 78.2 | 0 / 17 / 67 % | 7.43 | 0.0 | 95 | 4495 |

## 10. 3D helix, moderate gusts - arm

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) |
|---|---|---|---|---|---|---|---|---|
| Ours | 100 % | 13.1 | 24.9 | 0 / 90 / 100 % | 4.10 | 0.0 | 175 | 406 |
| Ours (deployed: cap + heading) | 93 % | 14.7 | 31.0 | 0 / 87 / 93 % | 5.00 | 0.0 | 175 | 496 |
| Geometric (plain SE(3)) | 97 % | 16.9 | 32.3 | 0 / 83 / 97 % | 3.79 | 0.0 | 175 | 384 |
| Payload-aware geometric (ours without wind handling) | 97 % | 17.6 | 32.8 | 0 / 83 / 97 % | 3.88 | 0.0 | 175 | 427 |
| PID + I | 100 % | 13.9 | 27.6 | 0 / 97 / 100 % | 4.03 | 0.0 | 175 | 408 |
| INDI | 100 % | 13.5 | 23.8 | 3 / 93 / 100 % | 4.19 | 0.0 | 175 | 410 |
| L1 adaptive | 100 % | 12.9 | 22.8 | 3 / 93 / 100 % | 4.25 | 0.0 | 175 | 404 |
| Neural-Fly | 100 % | 14.8 | 28.6 | 0 / 87 / 100 % | 4.09 | 0.0 | 175 | 402 |
| NMPC + DOB (paper setting) | 37 % | 45.0 | inf | 0 / 7 / 37 % | 2.57 | 0.0 | 175 | 4436 |
| NMPC + DOB (tuned for tracking) | 90 % | 24.2 | 45.0 | 0 / 60 / 90 % | 3.81 | 0.0 | 175 | 4476 |

## 10. 3D helix, moderate gusts - loaded

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) |
|---|---|---|---|---|---|---|---|---|
| Ours | 100 % | 9.2 | 22.1 | 0 / 100 / 100 % | 3.49 | 0.0 | 225 | 408 |
| Ours (deployed: cap + heading) | 100 % | 9.5 | 23.6 | 0 / 100 / 100 % | 3.55 | 0.0 | 226 | 492 |
| Geometric (plain SE(3)) | 47 % | 33.8 | inf | 0 / 20 / 47 % | 8.09 | 0.0 | 198 | 383 |
| Payload-aware geometric (ours without wind handling) | 90 % | 18.9 | 38.5 | 0 / 83 / 90 % | 5.25 | 0.0 | 220 | 425 |
| PID + I | 83 % | 16.6 | 34.2 | 0 / 83 / 83 % | 5.02 | 0.0 | 216 | 406 |
| INDI | 80 % | 14.5 | 30.6 | 0 / 77 / 80 % | 5.32 | 0.0 | 215 | 409 |
| L1 adaptive | 90 % | 12.8 | 28.6 | 0 / 83 / 90 % | 5.38 | 0.0 | 220 | 403 |
| Neural-Fly | 73 % | 14.8 | 32.2 | 0 / 70 / 73 % | 4.86 | 0.0 | 213 | 404 |
| NMPC + DOB (paper setting) | 37 % | 44.8 | inf | 0 / 0 / 37 % | 2.85 | 0.0 | 219 | 4470 |
| NMPC + DOB (tuned for tracking) | 97 % | 26.5 | 48.9 | 0 / 53 / 97 % | 4.94 | 0.0 | 221 | 4498 |

## 11. Random waypoints, unknown parcel - loaded

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) |
|---|---|---|---|---|---|---|---|---|
| Ours | 100 % | 7.5 | 18.6 | 0 / 100 / 100 % | 4.01 | 0.0 | 227 | 451 |
| Ours (deployed: cap + heading) | 97 % | 7.8 | 19.8 | 0 / 93 / 97 % | 4.29 | 0.0 | 223 | 538 |
| Geometric (plain SE(3)) | 43 % | 32.2 | inf | 0 / 30 / 43 % | 8.99 | 0.0 | 202 | 425 |
| Payload-aware geometric (ours without wind handling) | 97 % | 11.8 | 24.7 | 0 / 97 / 97 % | 5.32 | 0.0 | 222 | 464 |
| PID + I | 87 % | 8.6 | 23.0 | 3 / 87 / 87 % | 5.25 | 0.0 | 219 | 450 |
| INDI | 87 % | 14.0 | 31.1 | 0 / 87 / 87 % | 6.22 | 0.0 | 220 | 453 |
| L1 adaptive | 97 % | 11.1 | 26.3 | 0 / 97 / 97 % | 6.08 | 0.0 | 223 | 448 |
| Neural-Fly | 83 % | 13.1 | 28.0 | 0 / 80 / 83 % | 5.53 | 0.0 | 219 | 448 |
| NMPC + DOB (paper setting) | 73 % | 41.2 | 72.1 | 0 / 13 / 73 % | 3.87 | 0.0 | 236 | 4819 |
| NMPC + DOB (tuned for tracking) | 100 % | 17.0 | 34.9 | 0 / 83 / 100 % | 4.88 | 0.0 | 227 | 4894 |

## 12. Random waypoints, combined disturbances - bare

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) |
|---|---|---|---|---|---|---|---|---|
| Ours | 93 % | 32.3 | 49.2 | 0 / 53 / 93 % | 9.69 | 0.0 | 95 | 457 |
| Ours (deployed: cap + heading) | 53 % | 29.8 | 93.7 | 0 / 30 / 53 % | 9.37 | 0.0 | 93 | 564 |
| Geometric (plain SE(3)) | 93 % | 41.8 | 67.5 | 0 / 23 / 93 % | 9.35 | 0.0 | 94 | 431 |
| Payload-aware geometric (ours without wind handling) | 93 % | 42.1 | 67.6 | 0 / 23 / 93 % | 9.44 | 0.0 | 94 | 475 |
| PID + I | 100 % | 26.2 | 44.1 | 0 / 60 / 100 % | 10.17 | 0.0 | 95 | 456 |
| INDI | 100 % | 32.4 | 45.9 | 0 / 63 / 100 % | 10.70 | 0.0 | 96 | 461 |
| L1 adaptive | 100 % | 32.9 | 44.7 | 0 / 67 / 100 % | 10.76 | 0.0 | 96 | 454 |
| Neural-Fly | 93 % | 33.2 | 50.8 | 0 / 47 / 93 % | 9.66 | 0.0 | 94 | 455 |
| NMPC + DOB (paper setting) | 7 % | 36.7 | inf | 0 / 0 / 7 % | 3.49 | 0.0 | 97 | 4781 |
| NMPC + DOB (tuned for tracking) | 60 % | 50.3 | 94.4 | 0 / 23 / 60 % | 7.51 | 0.0 | 93 | 4879 |

## 12. Random waypoints, combined disturbances - arm

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) |
|---|---|---|---|---|---|---|---|---|
| Ours | 93 % | 23.8 | 49.4 | 0 / 50 / 93 % | 8.43 | 0.0 | 181 | 452 |
| Ours (deployed: cap + heading) | 53 % | 20.3 | 85.0 | 0 / 23 / 53 % | 7.54 | 0.0 | 177 | 560 |
| Geometric (plain SE(3)) | 87 % | 36.2 | 73.1 | 0 / 13 / 87 % | 7.65 | 0.0 | 181 | 431 |
| Payload-aware geometric (ours without wind handling) | 83 % | 35.9 | 74.0 | 0 / 10 / 83 % | 7.65 | 0.0 | 179 | 471 |
| PID + I | 90 % | 28.2 | 58.7 | 0 / 23 / 90 % | 8.18 | 0.0 | 181 | 453 |
| INDI | 93 % | 22.9 | 46.6 | 0 / 50 / 93 % | 8.55 | 0.0 | 181 | 455 |
| L1 adaptive | 93 % | 23.4 | 46.1 | 0 / 57 / 93 % | 8.68 | 0.0 | 181 | 447 |
| Neural-Fly | 93 % | 24.8 | 54.4 | 0 / 43 / 93 % | 8.31 | 0.0 | 180 | 453 |
| NMPC + DOB (paper setting) | 0 % | nan | nan | 0 / 0 / 0 % | nan | nan | nan | 4816 |
| NMPC + DOB (tuned for tracking) | 60 % | 33.1 | 87.9 | 0 / 10 / 60 % | 6.49 | 0.0 | 178 | 4842 |

## 12. Random waypoints, combined disturbances - loaded

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) |
|---|---|---|---|---|---|---|---|---|
| Ours | 33 % | 27.9 | inf | 0 / 10 / 33 % | 10.89 | 0.0 | 211 | 456 |
| Ours (deployed: cap + heading) | 20 % | 28.6 | inf | 0 / 3 / 20 % | 9.67 | 0.0 | 211 | 569 |
| Geometric (plain SE(3)) | 20 % | 38.1 | inf | 0 / 7 / 20 % | 9.04 | 0.0 | 192 | 434 |
| Payload-aware geometric (ours without wind handling) | 23 % | 33.7 | inf | 0 / 3 / 23 % | 9.20 | 0.0 | 210 | 471 |
| PID + I | 37 % | 32.5 | inf | 0 / 10 / 37 % | 10.54 | 0.0 | 217 | 453 |
| INDI | 37 % | 30.0 | inf | 0 / 13 / 37 % | 11.16 | 0.0 | 212 | 457 |
| L1 adaptive | 33 % | 28.0 | inf | 0 / 17 / 33 % | 10.22 | 0.0 | 211 | 450 |
| Neural-Fly | 40 % | 32.6 | inf | 0 / 7 / 40 % | 11.72 | 0.0 | 215 | 453 |
| NMPC + DOB (paper setting) | 0 % | nan | nan | 0 / 0 / 0 % | nan | nan | nan | 4839 |
| NMPC + DOB (tuned for tracking) | 17 % | 47.9 | inf | 0 / 3 / 17 % | 8.27 | 0.0 | 210 | 4821 |

## 13. Hover, push of one robot weight for 0.1 s - bare

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) | Settling (s) |
|---|---|---|---|---|---|---|---|---|---|
| Ours | 100 % | 31.5 | 44.6 | 0 / 60 / 100 % | 9.39 | 0.0 | 95 | 401 | 1.69 (1/30 settle) |
| Ours (deployed: cap + heading) | 83 % | 33.4 | 54.1 | 0 / 37 / 83 % | 9.12 | 0.0 | 94 | 485 | nan (0/30 settle) |
| Geometric (plain SE(3)) | 100 % | 30.9 | 43.5 | 0 / 63 / 100 % | 9.00 | 0.0 | 95 | 376 | nan (0/30 settle) |
| Payload-aware geometric (ours without wind handling) | 100 % | 31.4 | 43.6 | 0 / 63 / 100 % | 9.08 | 0.0 | 95 | 425 | nan (0/30 settle) |
| PID + I | 100 % | 14.7 | 34.1 | 0 / 87 / 100 % | 9.08 | 0.0 | 95 | 401 | 7.68 (23/30 settle) |
| INDI | 100 % | 31.2 | 42.7 | 0 / 70 / 100 % | 9.81 | 0.0 | 95 | 403 | nan (0/30 settle) |
| L1 adaptive | 100 % | 31.5 | 40.5 | 0 / 77 / 100 % | 9.79 | 0.0 | 95 | 397 | 3.11 (1/30 settle) |
| Neural-Fly | 100 % | 31.1 | 45.0 | 0 / 67 / 100 % | 9.33 | 0.0 | 95 | 397 | nan (0/30 settle) |
| NMPC + DOB (paper setting) | 3 % | 35.3 | inf | 0 / 0 / 3 % | 2.22 | 0.0 | 93 | 4405 | nan (0/30 settle) |
| NMPC + DOB (tuned for tracking) | 67 % | 51.9 | 82.8 | 0 / 13 / 67 % | 7.25 | 0.0 | 94 | 4393 | nan (0/30 settle) |

## 13. Hover, push of one robot weight for 0.1 s - arm

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) | Settling (s) |
|---|---|---|---|---|---|---|---|---|---|
| Ours | 100 % | 14.9 | 31.8 | 0 / 80 / 100 % | 6.24 | 0.0 | 176 | 400 | 1.77 (4/30 settle) |
| Ours (deployed: cap + heading) | 93 % | 17.9 | 40.6 | 0 / 67 / 93 % | 5.94 | 0.0 | 176 | 487 | 3.39 (4/30 settle) |
| Geometric (plain SE(3)) | 100 % | 17.5 | 36.3 | 0 / 73 / 100 % | 5.61 | 0.0 | 176 | 378 | 1.51 (2/30 settle) |
| Payload-aware geometric (ours without wind handling) | 100 % | 17.9 | 37.0 | 0 / 73 / 100 % | 5.63 | 0.0 | 176 | 422 | 1.45 (2/30 settle) |
| PID + I | 100 % | 10.8 | 36.5 | 0 / 77 / 100 % | 5.61 | 0.0 | 176 | 400 | 6.67 (20/30 settle) |
| INDI | 100 % | 15.4 | 27.8 | 0 / 80 / 100 % | 6.69 | 0.0 | 176 | 404 | 1.71 (4/30 settle) |
| L1 adaptive | 100 % | 14.5 | 28.1 | 0 / 80 / 100 % | 6.43 | 0.0 | 176 | 396 | 1.75 (4/30 settle) |
| Neural-Fly | 100 % | 15.9 | 36.2 | 0 / 73 / 100 % | 5.74 | 0.0 | 176 | 400 | 3.22 (4/30 settle) |
| NMPC + DOB (paper setting) | 30 % | 50.2 | inf | 0 / 7 / 30 % | 3.29 | 0.0 | 176 | 4382 | nan (0/30 settle) |
| NMPC + DOB (tuned for tracking) | 93 % | 30.4 | 50.0 | 0 / 50 / 93 % | 5.64 | 0.0 | 176 | 4415 | 2.40 (1/30 settle) |

## 14. Figure eight, unseen turbulence model - bare

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) |
|---|---|---|---|---|---|---|---|---|
| Ours | 100 % | 37.9 | 47.6 | 0 / 67 / 100 % | 10.63 | 0.0 | 95 | 412 |
| Ours (deployed: cap + heading) | 63 % | 33.6 | 58.0 | 0 / 47 / 63 % | 9.54 | 0.0 | 95 | 507 |
| Geometric (plain SE(3)) | 97 % | 38.9 | 59.2 | 0 / 40 / 97 % | 10.27 | 0.0 | 95 | 383 |
| Payload-aware geometric (ours without wind handling) | 97 % | 39.5 | 60.2 | 0 / 40 / 97 % | 10.38 | 0.0 | 95 | 428 |
| PID + I | 100 % | 22.9 | 39.6 | 0 / 67 / 100 % | 10.53 | 0.0 | 95 | 409 |
| INDI | 100 % | 36.7 | 44.4 | 3 / 67 / 100 % | 10.68 | 0.0 | 95 | 413 |
| L1 adaptive | 100 % | 37.9 | 44.0 | 0 / 70 / 100 % | 10.67 | 0.0 | 95 | 407 |
| Neural-Fly | 100 % | 37.8 | 50.9 | 0 / 47 / 100 % | 10.60 | 0.0 | 95 | 407 |
| NMPC + DOB (paper setting) | 10 % | 46.5 | inf | 0 / 0 / 10 % | 2.03 | 0.0 | 95 | 4476 |
| NMPC + DOB (tuned for tracking) | 57 % | 49.6 | 98.2 | 0 / 20 / 57 % | 6.28 | 0.0 | 95 | 4445 |

## 14. Figure eight, unseen turbulence model - arm

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) |
|---|---|---|---|---|---|---|---|---|
| Ours | 100 % | 16.6 | 33.7 | 0 / 70 / 100 % | 5.68 | 0.0 | 176 | 406 |
| Ours (deployed: cap + heading) | 80 % | 18.1 | 42.3 | 0 / 57 / 80 % | 5.99 | 0.0 | 176 | 501 |
| Geometric (plain SE(3)) | 100 % | 27.4 | 47.9 | 0 / 57 / 100 % | 5.30 | 0.0 | 176 | 382 |
| Payload-aware geometric (ours without wind handling) | 100 % | 28.3 | 48.7 | 0 / 57 / 100 % | 5.64 | 0.0 | 176 | 426 |
| PID + I | 100 % | 23.4 | 43.7 | 0 / 63 / 100 % | 5.66 | 0.0 | 176 | 406 |
| INDI | 100 % | 16.5 | 28.5 | 0 / 80 / 100 % | 5.61 | 0.0 | 176 | 408 |
| L1 adaptive | 100 % | 15.8 | 29.3 | 0 / 80 / 100 % | 5.60 | 0.0 | 176 | 402 |
| Neural-Fly | 100 % | 20.0 | 40.4 | 0 / 70 / 100 % | 5.69 | 0.0 | 176 | 403 |
| NMPC + DOB (paper setting) | 7 % | 62.0 | inf | 0 / 0 / 7 % | 3.80 | 0.0 | 177 | 4581 |
| NMPC + DOB (tuned for tracking) | 73 % | 29.9 | 56.8 | 0 / 33 / 73 % | 4.82 | 0.0 | 176 | 4430 |

## 14. Figure eight, unseen turbulence model - loaded

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) |
|---|---|---|---|---|---|---|---|---|
| Ours | 93 % | 13.1 | 27.9 | 0 / 80 / 93 % | 5.15 | 0.0 | 219 | 403 |
| Ours (deployed: cap + heading) | 90 % | 13.1 | 26.4 | 0 / 80 / 90 % | 4.44 | 0.0 | 229 | 502 |
| Geometric (plain SE(3)) | 33 % | 28.6 | inf | 0 / 20 / 33 % | 7.51 | 0.0 | 188 | 383 |
| Payload-aware geometric (ours without wind handling) | 73 % | 30.5 | 63.8 | 0 / 23 / 73 % | 8.07 | 0.0 | 212 | 426 |
| PID + I | 70 % | 26.4 | 56.9 | 0 / 33 / 70 % | 7.83 | 0.0 | 211 | 404 |
| INDI | 70 % | 18.8 | 47.7 | 0 / 53 / 70 % | 7.51 | 0.0 | 212 | 407 |
| L1 adaptive | 80 % | 18.6 | 43.9 | 0 / 57 / 80 % | 8.23 | 0.0 | 213 | 401 |
| Neural-Fly | 73 % | 22.1 | 59.8 | 0 / 40 / 73 % | 7.77 | 0.0 | 212 | 399 |
| NMPC + DOB (paper setting) | 3 % | 33.1 | inf | 0 / 0 / 3 % | 3.24 | 0.0 | 192 | 4541 |
| NMPC + DOB (tuned for tracking) | 70 % | 30.3 | 63.1 | 0 / 17 / 70 % | 6.44 | 0.0 | 218 | 4456 |

## 15. Agile circle 2.4 m/s, calm - bare

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) |
|---|---|---|---|---|---|---|---|---|
| Ours | 90 % | 39.0 | 55.0 | 0 / 40 / 90 % | 10.36 | 0.0 | 108 | 407 |
| Ours (deployed: cap + heading) | 0 % | nan | nan | 0 / 0 / 0 % | nan | nan | nan | 495 |
| Geometric (plain SE(3)) | 93 % | 35.0 | 44.2 | 0 / 60 / 93 % | 10.17 | 0.0 | 106 | 381 |
| Payload-aware geometric (ours without wind handling) | 93 % | 35.4 | 44.3 | 0 / 60 / 93 % | 10.27 | 0.0 | 106 | 427 |
| PID + I | 93 % | 18.6 | 37.9 | 0 / 67 / 93 % | 10.28 | 0.0 | 106 | 408 |
| INDI | 90 % | 42.0 | 59.9 | 0 / 40 / 90 % | 10.42 | 0.0 | 108 | 410 |
| L1 adaptive | 90 % | 40.0 | 58.2 | 0 / 40 / 90 % | 10.43 | 0.0 | 108 | 402 |
| Neural-Fly | 90 % | 39.8 | 57.2 | 0 / 40 / 90 % | 10.37 | 0.0 | 108 | 404 |
| NMPC + DOB (paper setting) | 7 % | 46.5 | inf | 0 / 3 / 7 % | 5.63 | 0.0 | 107 | 4473 |
| NMPC + DOB (tuned for tracking) | 50 % | 54.9 | inf | 0 / 10 / 50 % | 8.41 | 0.0 | 108 | 4530 |

## 15. Agile circle 2.4 m/s, calm - arm

| Controller | Completed | Pos. RMSE (cm) | Max dev. (cm) | Within 10 / 50 / 100 cm | Att. RMSE (deg) | Rotor sat. (%) | Power (W) | Ctrl time (us) |
|---|---|---|---|---|---|---|---|---|
| Ours | 100 % | 15.8 | 22.7 | 0 / 90 / 100 % | 5.21 | 0.0 | 199 | 401 |
| Ours (deployed: cap + heading) | 0 % | nan | nan | 0 / 0 / 0 % | nan | nan | nan | 488 |
| Geometric (plain SE(3)) | 100 % | 12.0 | 19.3 | 10 / 90 / 100 % | 4.88 | 0.0 | 196 | 379 |
| Payload-aware geometric (ours without wind handling) | 100 % | 12.3 | 19.5 | 0 / 90 / 100 % | 5.04 | 0.0 | 196 | 386 |
| PID + I | 100 % | 7.8 | 16.3 | 0 / 97 / 100 % | 5.04 | 0.0 | 196 | 403 |
| INDI | 100 % | 16.7 | 25.1 | 0 / 90 / 100 % | 5.37 | 0.0 | 200 | 407 |
| L1 adaptive | 100 % | 16.9 | 23.5 | 0 / 90 / 100 % | 5.39 | 0.0 | 200 | 399 |
| Neural-Fly | 100 % | 15.3 | 25.2 | 0 / 90 / 100 % | 5.34 | 0.0 | 199 | 401 |
| NMPC + DOB (paper setting) | 43 % | 36.5 | inf | 0 / 20 / 43 % | 3.90 | 0.0 | 196 | 4432 |
| NMPC + DOB (tuned for tracking) | 90 % | 26.6 | 39.2 | 0 / 73 / 90 % | 4.92 | 0.0 | 199 | 4078 |

## Overall

33 test-configurations. Rank 1 = lowest median position RMSE over the 30 flights, a failed flight counting as the worst possible (so a controller that fails more than half the flights ranks below every one that does not).

| Controller | Mean rank | Ranked first | Mean completion | Median of median RMSE (cm) |
|---|---|---|---|---|
| PID + I | 2.58 | 20 | 92.1 % | 18.6 |
| Ours | 3.15 | 4 | 95.7 % | 21.1 |
| L1 adaptive | 3.79 | 3 | 93.1 % | 21.1 |
| INDI | 3.94 | 3 | 92.0 % | 22.1 |
| Neural-Fly | 4.61 | 0 | 91.6 % | 24.4 |
| Ours (deployed: cap + heading) | 5.76 | 3 | 78.3 % | 19.8 |
| Geometric (plain SE(3)) | 5.91 | 0 | 83.8 % | 32.2 |
| Payload-aware geometric (ours without wind handling) | 6.61 | 0 | 90.5 % | 31.3 |
| NMPC + DOB (tuned for tracking) | 8.82 | 0 | 73.0 % | 35.9 |
| NMPC + DOB (paper setting) | 9.85 | 0 | 17.7 % | 46.6 |

## By robot configuration

| Controller | Unknown parcel: completion | Unknown parcel: median RMSE (cm) | No parcel: completion | No parcel: median RMSE (cm) |
|---|---|---|---|---|
| PID + I | 68.1 % | 26.4 | 98.6 % | 18.1 |
| Ours | 84.3 % | 13.1 | 98.7 % | 28.6 |
| L1 adaptive | 72.9 % | 18.6 | 98.6 % | 28.9 |
| INDI | 68.1 % | 18.8 | 98.5 % | 28.2 |
| Neural-Fly | 66.2 % | 22.1 | 98.5 % | 28.0 |
| Ours (deployed: cap + heading) | 81.4 % | 13.1 | 77.4 % | 25.8 |
| Geometric (plain SE(3)) | 35.2 % | 33.8 | 96.9 % | 31.2 |
| Payload-aware geometric (ours without wind handling) | 69.0 % | 30.5 | 96.3 % | 31.5 |
| NMPC + DOB (tuned for tracking) | 69.5 % | 30.3 | 74.0 % | 48.4 |
| NMPC + DOB (paper setting) | 28.1 % | 44.8 | 14.9 % | 47.7 |

## Which part helps (unknown parcel)

| Comparison | What it isolates | Completion | Median RMSE (cm) |
|---|---|---|---|
| Geometric (plain SE(3)) -> Payload-aware geometric (ours without wind handling) | our payload layers (mass estimate, payload-aware gains, arm damping) | 35.2 -> 69.0 % | 33.8 -> 30.5 |
| Payload-aware geometric (ours without wind handling) -> Ours | our wind handling (feed-forward, gust stiffening) | 69.0 -> 84.3 % | 30.5 -> 13.1 |

The payload-aware L1, INDI, PID + I and Neural-Fly rows above compare other disturbance-rejection methods on top of the same payload layers. Original published versions of those controllers are compared in phase 2 (independent benchmark).

## Notes

- The simulator gives every motor a random gain error (about 5 %, `real_sim.py`). Our controller and every baseline built on the same geometric core have no integral action, so this leaves a steady tilt error of a few degrees and a hover offset of 15-30 cm in calm air. PID + I removes it with its position integral, which is why it has the lowest error without a parcel. Control check (3 seeds, bare hover): with the motor gains set equal, ours and PID + I both hover within 1 cm.
- Every baseline except the plain geometric controller shares our payload layers (mass estimate, payload-aware gains, arm damping); they differ only in disturbance rejection. The plain geometric controller shows what those layers are worth.
- 'Ours (deployed)' adds the 0.40 g acceleration cap tuned for parcel delivery; it cannot follow the 2.4 m/s agile circle (about 0.39 g of path acceleration plus feedback) and fails it every time.
