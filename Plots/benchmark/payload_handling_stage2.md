# Payload handling feasibility, stage 2: the conventional probe - identify - adapt baseline (development seeds 310-319)

V4 flies in every row. v4mon = V4 told nothing (monitor only); pia = probe (wrist tilt 0.6 rad), identify mass and centre of mass from the joint torques and the body's roll moment, give both to the controller's payload model; pia_w = pia + carry with the wrist at +0.6 rad (stage 1); pia_yaw_w = pia_w + an arm-yaw check of the sideways estimate; oracle_w = told the truth at the grasp (reference only). 160 missions per offset: masses 0.2 and 0.5 kg x 4 winds x 2 paths x 10 seeds.

## Delivered (of 160 per offset)

| Offset | v4mon | pia | pia_w | pia_yaw_w | oracle_w |
|---|---|---|---|---|---|
| centred | 142 | 137 | 142 | 140 | 149 |
| top | 129 | 131 | 125 | 126 | 143 |
| bottom | 134 | 130 | 140 | 141 | 145 |
| outward | 114 | 106 | 112 | 109 | 133 |
| side5 | 133 | 128 | 133 | 127 | 144 |
| side10 | 95 | 93 | 96 | 94 | 124 |
| top_side | 132 | 133 | 131 | 123 | 135 |
| **all (of 1120)** | **879** | **858** | **879** | **860** | **973** |

## Delivered by wind condition (of 280: 7 offsets x 2 masses x 2 paths x 10 seeds)

| Wind | v4mon | pia | pia_w | pia_yaw_w | oracle_w |
|---|---|---|---|---|---|
| g1 | 236 | 228 | 236 | 236 | 250 |
| g2 | 135 | 136 | 139 | 125 | 180 |
| head | 272 | 265 | 272 | 272 | 278 |
| cross | 236 | 229 | 232 | 227 | 265 |

## Delivered by mass (of 560)

| Mass | v4mon | pia | pia_w | pia_yaw_w | oracle_w |
|---|---|---|---|---|---|
| 0.2 kg | 500 | 494 | 500 | 490 | 532 |
| 0.5 kg | 379 | 364 | 379 | 370 | 441 |

## Identification accuracy (pia_yaw_w; median absolute error, [90th percentile])

| Offset | Mass (g) | c_x (mm) | c_y sideways (mm) | c_z (mm) |
|---|---|---|---|---|
| centred | 13 [27] | 5 [11] | 1 [9] | 4 [19] |
| top | 13 [30] | 7 [14] | 2 [12] | 5 [17] |
| bottom | 17 [29] | 5 [12] | 0 [8] | 8 [24] |
| outward | 14 [40] | 6 [16] | 0 [10] | 7 [18] |
| side5 | 14 [34] | 6 [12] | 8 [50] | 6 [20] |
| side10 | 16 [34] | 7 [13] | 10 [34] | 10 [25] |
| top_side | 14 [38] | 8 [13] | 8 [20] | 5 [16] |

## Cost of probing (median over all flights of each method)

| Method | Identification done at (s; the grasp is at 5.0) | Tracking during probing (cm RMS) | Peak gripper acceleration during probing (g) | Energy 5-9 s vs v4mon (%) |
|---|---|---|---|---|
| v4mon | 5.60 | 20.2 | 0.29 | +0.0 |
| pia | 6.65 | 16.4 | 0.37 | +0.0 |
| pia_w | 6.65 | 16.4 | 0.36 | +0.0 |
| pia_yaw_w | 7.70 | 14.8 | 0.37 | -0.0 |
| oracle_w | 5.02 | 10.1 | 0.24 | -0.2 |

## Sideways check (pia_yaw_w): share of flights whose sideways estimate was kept (yaw ratio >= 0.3)

| Offset | Kept | Median roll-only c_y (cm) |
|---|---|---|
| centred | 53 % | 0.2 |
| top | 59 % | 0.3 |
| bottom | 41 % | 0.2 |
| outward | 44 % | 0.3 |
| side5 | 81 % | 5.5 |
| side10 | 90 % | 10.9 |
| top_side | 96 % | 5.6 |
