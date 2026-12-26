# Delay compensation: design check on the tuning seeds (300-309 only)

Ours, heavy parcels (0.3-0.5 kg), strong gusts (wind x2), both paths, 60 flights per row. "Assumed" = the predictor's horizon; the
predictor propagates the estimated attitude through the controller's own last commands over that horizon (Code/paper/harness.py, _latency).

| True delay | Assumed delay | Completed | Median tracking (completed flights) |
|---|---|---|---|
| 0 ms | none | 55 / 60 | 15.7 cm |
| 10 ms | none | 27 / 60 | 37.3 cm |
| 20 ms | none | 2 / 60 | 51.6 cm |
| 10 ms | 10 ms | 55 / 60 | 16.9 cm |
| 20 ms | 20 ms | 52 / 60 | 20.2 cm |
| 0 ms | 10 ms (wrong) | 56 / 60 | 16.8 cm |
| 0 ms | 20 ms (wrong) | 55 / 60 | 20.2 cm |
| 10 ms | 4 ms (too short) | 53 / 60 | 16.8 cm |
| 10 ms | 20 ms (too long) | 54 / 60 | 20.3 cm |
| 20 ms | 10 ms (too short) | 50 / 60 | 18.2 cm |
| 20 ms | 40 ms (too long) | 45 / 60 | 30.9 cm |

Also tried: compensating the state estimate's own ~10 ms delay (propagating through the commands already applied): 56 / 60 with no
added delay, 54 / 60 at 10 ms, 48 / 60 at 20 ms; no gain, not used.

Mechanism (development seeds, robust/latency_10ms): without the predictor, a 10 ms delay triples the flight-to-flight tilt roughness
(62 vs 18 deg/s, median) and drives the busiest rotor to its limit; 62 of 77 failures are ground contacts after the rotors saturate.
