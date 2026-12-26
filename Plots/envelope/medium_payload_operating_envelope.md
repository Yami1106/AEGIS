# Medium-payload operating envelope of full frozen V4 (existing development data)

Same disclosure and configuration as `medium_payload_consolidated.md`. No new flights; every number comes from stored, manifest-checked flights.

## Wind intensity in physical units

The gust model (real_sim) is an Ornstein-Uhlenbeck wind with a 1.5 s correlation time and per-axis standard deviation k x (1, 1, 0.3) m/s, where k is the gust level. Drag on the robot is 0.3 m s^-1 per kg (linear) plus 0.012 v|v|, applied at the body.
From the logged true wind of the M1 V4 flights (medians over 50 flights per level):

| Gust level | Horizontal gust speed RMS (m/s) | 95th-percentile gust speed (m/s) | Equivalent drag force RMS (N) | As % of the robot's weight (0.3 kg parcel) |
|---|---|---|---|---|
| x0 | 0.00 | 0.00 | 0.00 | 0.0 |
| x1 | 1.38 | 2.30 | 0.79 | 4.4 |
| x2 | 2.75 | 4.59 | 1.65 | 9.2 |
| x3 | 4.13 | 6.89 | 2.56 | 14.3 |

Other wind cases in existing data:

- E2 headwind and crosswind: steady 2 m/s plus gusts x1.
- M2 external force: steady 3 m/s headwind plus gusts x2.

## Delivery vs wind intensity (M1, pooled over 0.2-0.4 kg; 50 missions per level; Wilson 95 % CI)

| Configuration | x0 (0.0 m/s) | x1 (1.4 m/s) | x2 (2.8 m/s) | x3 (4.1 m/s) |
|---|---|---|---|---|
| V4 | 100 % [93, 100] | 100 % [93, 100] | 86 % [74, 93] | 52 % [39, 65] |
| NMPC tracking | 100 % [93, 100] | 98 % [90, 100] | 74 % [60, 84] | 10 % [4, 21] |
| L1 | 100 % [93, 100] | 96 % [87, 99] | 64 % [50, 76] | 14 % [7, 26] |
| INDI | 100 % [93, 100] | 92 % [81, 97] | 58 % [44, 71] | 8 % [3, 19] |
| NMPC tracking + prior03_w | 100 % [93, 100] | 100 % [93, 100] | 78 % [65, 87] | 16 % [8, 29] |
| L1 + prior03_w | 100 % [93, 100] | 100 % [93, 100] | 68 % [54, 79] | 16 % [8, 29] |
| INDI + prior03_w | 98 % [90, 100] | 96 % [87, 99] | 68 % [54, 79] | 6 % [2, 16] |

## Reliability thresholds (90 % and 95 % delivery)

Rule:
- The tested levels are calm, x1, x2 and x3; there are no intermediate levels.
- A threshold is **established** at the highest tested level where the Wilson 95 % lower bound is at least the target, *and* every lower level also meets the target as a point estimate.
- If only the point estimate reaches the target, it is reported as **indicated, not established**.
- Between two tested levels the true threshold is unknown and is not extrapolated.
- With 50 missions per level, a 95 % threshold can be established only if all 50 succeed (Wilson lower bound 0.929 for 50/50).

| Configuration | 90 %: established at | 90 %: indicated at | 95 %: established at | 95 %: indicated at | First level below 90 % |
|---|---|---|---|---|---|
| V4 | x1 | x1 | not established in the tested range | x1 | x2 |
| NMPC tracking | x0 | x1 | not established in the tested range | x1 | x2 |
| L1 | x0 | x1 | not established in the tested range | x1 | x2 |
| INDI | x0 | x1 | not established in the tested range | x0 | x2 |
| NMPC tracking + prior03_w | x1 | x1 | not established in the tested range | x1 | x2 |
| L1 + prior03_w | x1 | x1 | not established in the tested range | x1 | x2 |
| INDI + prior03_w | not established in the tested range | x1 | not established in the tested range | x1 | x2 |

**Reading:**
- Every configuration keeps 90 % (point estimate) through x1, about 1.4 m/s gust RMS.
- At x2 (about 2.8 m/s), V4 delivers 86 % and the best competitor (NMPC tracking + `prior03_w`) 78 %, so nobody holds 90 % at x2.
- The 90 % and 95 % thresholds therefore lie between x1 and x2 for every configuration. The tested grid cannot separate them; that needs intermediate levels (for example x1.5, x2.5).
- What the data do establish is how fast delivery falls beyond x1:
  - V4: 86 % at x2 and 52 % at x3;
  - competitors: 58-78 % at x2 and 6-16 % at x3.

## Per mass (M1): delivered of 10 per cell

**V4**

| Mass | x0 | x1 | x2 | x3 |
|---|---|---|---|---|
| 0.2 kg | 10 | 10 | 9 | 6 |
| 0.25 kg | 10 | 10 | 9 | 6 |
| 0.3 kg | 10 | 10 | 9 | 5 |
| 0.35 kg | 10 | 10 | 8 | 4 |
| 0.4 kg | 10 | 10 | 8 | 5 |

**NMPC tracking**

| Mass | x0 | x1 | x2 | x3 |
|---|---|---|---|---|
| 0.2 kg | 10 | 10 | 10 | 3 |
| 0.25 kg | 10 | 10 | 9 | 1 |
| 0.3 kg | 10 | 10 | 8 | 0 |
| 0.35 kg | 10 | 9 | 5 | 1 |
| 0.4 kg | 10 | 10 | 5 | 0 |

**L1**

| Mass | x0 | x1 | x2 | x3 |
|---|---|---|---|---|
| 0.2 kg | 10 | 10 | 7 | 3 |
| 0.25 kg | 10 | 10 | 8 | 2 |
| 0.3 kg | 10 | 10 | 6 | 0 |
| 0.35 kg | 10 | 10 | 7 | 1 |
| 0.4 kg | 10 | 8 | 4 | 1 |

**INDI**

| Mass | x0 | x1 | x2 | x3 |
|---|---|---|---|---|
| 0.2 kg | 10 | 10 | 7 | 2 |
| 0.25 kg | 10 | 10 | 7 | 1 |
| 0.3 kg | 10 | 10 | 5 | 0 |
| 0.35 kg | 10 | 8 | 5 | 0 |
| 0.4 kg | 10 | 8 | 5 | 1 |

**NMPC tracking + prior03_w**

| Mass | x0 | x1 | x2 | x3 |
|---|---|---|---|---|
| 0.2 kg | 10 | 10 | 10 | 3 |
| 0.25 kg | 10 | 10 | 10 | 1 |
| 0.3 kg | 10 | 10 | 7 | 1 |
| 0.35 kg | 10 | 10 | 6 | 2 |
| 0.4 kg | 10 | 10 | 6 | 1 |

**L1 + prior03_w**

| Mass | x0 | x1 | x2 | x3 |
|---|---|---|---|---|
| 0.2 kg | 10 | 10 | 9 | 3 |
| 0.25 kg | 10 | 10 | 8 | 2 |
| 0.3 kg | 10 | 10 | 6 | 1 |
| 0.35 kg | 10 | 10 | 5 | 1 |
| 0.4 kg | 10 | 10 | 6 | 1 |

**INDI + prior03_w**

| Mass | x0 | x1 | x2 | x3 |
|---|---|---|---|---|
| 0.2 kg | 10 | 10 | 9 | 2 |
| 0.25 kg | 10 | 10 | 8 | 1 |
| 0.3 kg | 10 | 10 | 6 | 0 |
| 0.35 kg | 10 | 10 | 6 | 0 |
| 0.4 kg | 9 | 8 | 5 | 0 |

## Tracking error vs disturbance intensity (M1, median RMSE of completed missions, cm)

| Configuration | x0 | x1 | x2 | x3 |
|---|---|---|---|---|
| V4 | 5.1 | 9.1 | 16.2 | 23.1 |
| NMPC tracking | 16.2 | 23.9 | 38.8 | 44.0 |
| L1 | 10.7 | 15.8 | 23.6 | 30.6 |
| INDI | 12.9 | 17.3 | 25.5 | 29.8 |
| NMPC tracking + prior03_w | 14.2 | 22.2 | 38.2 | 46.8 |
| L1 + prior03_w | 9.8 | 14.3 | 22.7 | 32.2 |
| INDI + prior03_w | 12.1 | 17.0 | 25.6 | 30.1 |

## Trajectories, wind direction, payload offset, external force and torque

| Factor | Source | V4 | Competitors |
|---|---|---|---|
| Path: line | M1 (100 missions) | 91 | NMPC tracking 74, L1 74, INDI 72, NMPC tracking + prior03_w 77, L1 + prior03_w 76, INDI + prior03_w 72 |
| Path: zigzag | M1 (100 missions) | 78 | NMPC tracking 67, L1 63, INDI 57, NMPC tracking + prior03_w 70, L1 + prior03_w 66, INDI + prior03_w 62 |
| Wind 2 m/s headwind + gusts x1 | E2, 7 offsets, 0.2-0.4 kg (420 missions; competitors 0.2 kg only, 140) | 419 of 420 | L1 + prior03_w 126 of 140 (V4 at 0.2 kg: 140), INDI + prior03_w 123 of 140 (V4 at 0.2 kg: 140) |
| Wind 2 m/s crosswind + gusts x1 | E2, 7 offsets, 0.2-0.4 kg (420 missions; competitors 0.2 kg only, 140) | 391 of 420 | L1 + prior03_w 108 of 140 (V4 at 0.2 kg: 137), INDI + prior03_w 108 of 140 (V4 at 0.2 kg: 137) |
| Wind gusts x1 | E2, 7 offsets, 0.2-0.4 kg (420 missions; competitors 0.2 kg only, 140) | 408 of 420 | L1 + prior03_w 126 of 140 (V4 at 0.2 kg: 139), INDI + prior03_w 127 of 140 (V4 at 0.2 kg: 139) |
| Wind gusts x2 | E2, 7 offsets, 0.2-0.4 kg (420 missions; competitors 0.2 kg only, 140) | 337 of 420 | L1 + prior03_w 95 of 140 (V4 at 0.2 kg: 112), INDI + prior03_w 90 of 140 (V4 at 0.2 kg: 112) |
| Payload offset (V4 only, E2, 0.2-0.4 kg, of 240 each) | E2 | centred 232, top 229, bottom 229, outward 223, side5 225, side10 202, top_side 215 | competitors: 0.2 kg only (see consolidated) |
| offset (gusts x2) | M2 (30 missions) | 28 | NMPC tracking 18, L1 12, INDI 10, NMPC tracking + prior03_w 21, L1 + prior03_w 17, INDI + prior03_w 14 |
| force (gusts x2) | M2 (30 missions) | 23 | NMPC tracking 14, L1 14, INDI 12, NMPC tracking + prior03_w 13, L1 + prior03_w 14, INDI + prior03_w 13 |
| torque (gusts x2) | M2 (30 missions) | 24 | NMPC tracking 19, L1 15, INDI 15, NMPC tracking + prior03_w 21, L1 + prior03_w 18, INDI + prior03_w 17 |
| combined (gusts x2) | M2 (30 missions) | 22 | NMPC tracking 15, L1 13, INDI 9, NMPC tracking + prior03_w 20, L1 + prior03_w 18, INDI + prior03_w 13 |

Figures:
- `envelope_delivery_vs_wind.png`;
- `envelope_delivery_vs_mass.png`;
- `envelope_heatmap_v4_nmpc.png`;
- `envelope_tracking_vs_wind.png`;
- `envelope_reliability.png`.

<!-- Cups_Y1106 -->
