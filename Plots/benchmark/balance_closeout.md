# CoM balancing study: close-out (development seeds 310-319)

Missions: 2 paths x 0.2 / 0.5 kg x 7 parcel offsets x 4 wind conditions x 10 seeds = 1120 per rule. Delivered = completed, never beyond 1 m, payload acceleration never above 0.5 g for 50 ms (threshold; the simulator has no grasp contact model).

## 1. Balancing rules with INDI and L1 underneath (V4 rows: the earlier balancing study, same missions)

| Controller | Reach (V4 rule) | Fixed 4.5 cm | 4.5 cm, fold before the stop (path-aware) | Path-aware vs reach: rescued / lost (p) |
|---|---|---|---|---|
| V4 (ours) | 974 | 905 | 991 of 1120 | +51 / -34 (0.082) |
| INDI | 667 | 653 | 659 of 1120 | +48 / -56 (0.493) |
| L1 | 725 | 736 | 742 of 1120 | +52 / -35 (0.086) |

## 2. Smooth braking at the zigzag's end (V4; zigzag only: 560 missions per rule)

| Rule | Original abrupt stop: delivered | Smooth brake: delivered | Threshold exceeded (abrupt -> smooth) | Smooth vs abrupt: rescued / lost (p) |
|---|---|---|---|---|
| prior03_w | 449 of 560 | 471 | 52 -> 32 | +25 / -3 (0.000) |
| bal045 | 363 of 560 | 483 | 158 -> 42 | +120 / -0 (0.000) |
| bal045_end | 449 of 560 | 484 | 72 -> 40 | +35 / -0 (0.000) |
| bal030 | 197 of 560 | 479 | 320 -> 40 | +282 / -0 (0.000) |
| balfold | 160 of 560 | 432 | 360 -> 90 | +272 / -0 (0.000) |
<!-- Cups_Y1106 -->
