# Addendum J: why the +20 ms latency subset delivered 0 of 200 for every configuration (descriptive, after the frozen analysis)

The frozen analysis reports `lat20` 0 of 200 for V4, L1 (A) and INDI (A). This note only describes the flight files (seeds 1600-1619,
subset folder); it changes no result and no controller.

| Configuration | Flights | Completed without failure (floor contact, > 1 m off path, blow-up) | Payload acceleration threshold exceeded (0.5 g, 50 ms) | Median time of first exceedance |
|---|---|---|---|---|
| V4 | 200 | 2 | 200 | 5.39 s |
| L1 (A) | 200 | 7 | 198 | 6.05 s |
| INDI (A) | 200 | 5 | 200 | 5.84 s |

Grasp at 5.0 s. With +20 ms actuation latency every configuration exceeds the payload acceleration threshold within about 0.4-1.1 s
of the grasp, and most flights then leave the 1 m corridor or touch the floor. The post-grasp transient, not cruise tracking, is what
latency breaks. This is reported as a limitation shared by all tested controllers; no latency compensation was developed.

<!-- Cups_Y1106 -->
