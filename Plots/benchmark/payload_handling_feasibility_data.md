# Payload handling feasibility (before any RL): probe - identify - adapt with V4 unchanged

Development seeds 310-319 (stage 1 used 300-309; no test seed touched). V4 flies every mission unchanged. 1120 missions per method: 7 parcel offsets (centred, 5 cm top / bottom / outward, 5 and 10 cm sideways, top + sideways) x masses 0.2 and 0.5 kg x 4 winds (gusts x1, gusts x2, steady 2 m/s headwind, steady 2 m/s crosswind) x 2 paths x 10 seeds. Delivered = finished (no crash, floor contact or >1 m from the path) and the parcel kept (no 0.5 g gripper load for 50 ms). The controller never reads the true centre of mass; rows marked reference are told the truth and are not achievable methods.

## 1. Methods without privileged information

| Method | Delivered | Failed <6.7 s | Failed 6.7-8 s | Failed later | Slipped |
|---|---|---|---|---|---|
| V4 told nothing (monitor only) | 879 (78.5 %) | 22 | 17 | 80 | 122 |
| probe - identify - adapt (wrist probe 0.6 rad, carry wrist 0) | 858 (76.6 %) | 21 | 16 | 95 | 130 |
| pia + carry with wrist +0.6 rad (stage-1 rule) | 879 (78.5 %) | 21 | 15 | 75 | 130 |
| pia_w + arm-yaw check of the sideways estimate | 860 (76.8 %) | 21 | 21 | 93 | 125 |
| path stops at the grasp for 1.85 s, nothing identified | 696 (62.1 %) | 30 | 17 | 95 | 282 |
| path stops at the grasp, pia_w probes while stopped | 695 (62.1 %) | 28 | 16 | 82 | 299 |
| path stops after the weighing (5.6 s) for 1.85 s, nothing identified | 840 (75.0 %) | 28 | 12 | 76 | 164 |
| path stops after the weighing, pia_w probes while stopped | 845 (75.4 %) | 28 | 13 | 83 | 151 |

## 2. References told the truth (not achievable; they locate where the loss is)

| Reference | Delivered | Failed <6.7 s | Failed 6.7-8 s | Failed later | Slipped |
|---|---|---|---|---|---|
| told true mass and centre of mass at the grasp | 973 (86.9 %) | 0 | 5 | 69 | 73 |
| told the true mass only, at the grasp | 972 (86.8 %) | 2 | 10 | 67 | 69 |
| told the true centre of mass only, at the grasp (mass weighed as usual) | 853 (76.2 %) | 18 | 12 | 80 | 157 |
| told both only when pia finishes (6.65 s) | 892 (79.6 %) | 22 | 15 | 73 | 118 |
| true mass told 0.10 s after the grasp | 959 (85.6 %) | 11 | 8 | 66 | 76 |
| true mass told 0.20 s after the grasp | 896 (80.0 %) | 23 | 12 | 72 | 117 |
| true mass told 0.35 s after the grasp | 902 (80.5 %) | 19 | 12 | 77 | 110 |
| true mass told 0.60 s after the grasp (when V4's weighing window ends) | 906 (80.9 %) | 21 | 14 | 74 | 105 |

## 2b. A fixed prior-mass rule (no identification, nothing privileged)

The references show the loss is in the first 0.1 - 0.2 s after the grasp, before any weighing can finish (joint torques are actuator commands that build up over ~0.3 s as the arm sags; a 0.1 s analytic weighing returned ~0 kg in a diagnostic run). So the rule below gives V4 a fixed mass from the moment the gripper closes until its own weighing is in.

| Method | Delivered | Failed <6.7 s | Failed 6.7-8 s | Failed later | Slipped |
|---|---|---|---|---|---|
| V4 told nothing, carry with wrist +0.6 rad (control for the prior rows) | 899 (80.3 %) | 22 | 13 | 76 | 110 |
| fixed rule: assume 0.3 kg (design midpoint) from the grasp until V4's weighing is in (5.6 s), wrist +0.6 rad | 974 (87.0 %) | 4 | 11 | 66 | 65 |
| fixed rule: assume 0.5 kg (design maximum) from the grasp until 5.6 s, wrist +0.6 rad | 959 (85.6 %) | 1 | 12 | 67 | 81 |

## 3. Do fixed rules suffice, or are state-dependent decisions needed?

Choosing among the eight non-privileged handling options above (probe or not, yaw check or not, pause or not, carrying wrist):

| Decision rule | Delivered (held-out halves of the seeds) |
|---|---|
| One fixed option for every mission, chosen on the other half of the seeds | 871 |
| One option per true condition (offset x wind x mass), chosen on the other half (upper bound for any rule reading the conditions) | 857 |
| Best option per mission in hindsight (upper bound for any decision-maker choosing among these options, sequential or not) | 957 |
| Reference: true mass at the grasp | 972 |

Same, with the three prior-rule options added (11 options):

| Decision rule | Delivered |
|---|---|
| One fixed option, chosen on the other half | 974 |
| One option per true condition, chosen on the other half | 953 |
| Best option per mission in hindsight | 1042 |

Per offset (delivered of 160):

| Offset | v4mon | pia_w | pia_yaw_w | pia_w_pause_late | oracle_m | oracle_w |
|---|---|---|---|---|---|---|
| centred | 142 | 142 | 140 | 137 | 149 | 149 |
| top | 129 | 125 | 126 | 129 | 144 | 143 |
| bottom | 134 | 140 | 141 | 136 | 146 | 145 |
| outward | 114 | 112 | 109 | 109 | 139 | 133 |
| side5 | 133 | 133 | 127 | 126 | 142 | 144 |
| side10 | 95 | 96 | 94 | 86 | 114 | 124 |
| top_side | 132 | 131 | 123 | 122 | 138 | 135 |

## 4. Can a sideways offset be told from a motor imbalance or an external torque? (stage 3, 80 missions per row)

| Case | Roll-only sideways estimate, median [10-90 %] (cm) | Arm-yaw check keeps it | After the check: estimate > 2.5 cm | Delivered, roll-only / with check |
|---|---|---|---|---|
| true 5 cm sideways offset | 5.5 [4.6 to 6.3] | 80 % | 80 % | 59 / 52 |
| no offset, 0.15 N m body torque from the grasp on | -4.9 [-8.5 to -2.3] | 11 % | 10 % | 67 / 63 |
| no offset, one motor 10 % weak | 0.8 [-0.1 to 1.8] | 48 % | 2 % | 56 / 53 |
| 5 cm sideways + weak motor | 6.4 [5.2 to 7.5] | 67 % | 67 % | 39 / 33 |

## 5. Does the prior rule hold at masses it was not chosen on? (stage 5: 0.1, 0.3, 0.4 kg; same offsets, winds, paths, seeds)

Delivered of 560 per mass (7 offsets x 4 winds x 2 paths x 10 seeds); 0.2 and 0.5 kg are from the tables above.

| Mass | V4 told nothing | fixed rule | reference: true mass at the grasp |
|---|---|---|---|
| 0.1 kg | 242 | 491 | 126 |
| 0.2 kg | 507 | 528 | 526 |
| 0.3 kg | 504 | 529 | 529 |
| 0.4 kg | 435 | 498 | 512 |
| 0.5 kg | 392 | 446 | 446 |
| 0.2 - 0.5 kg (of 2240) | 1838 | 2001 | 2013 |

At 0.1 kg the reference does worst. Slips at 0.1 kg that start 5.6 - 6.0 s, when V4's payload-aware reach moves the arm out for a light load: v4mon_w 258 of 291 slips; prior03_w 3 of 44 slips; oracle_m 396 of 408 slips. The reach-out itself exceeds the 0.5 g grip limit. Under the prior rule the reach starts ~0.1 s later and peaks lower (one inspected flight: 0.46 g against 0.64 - 0.70 g); that is a timing side effect, not information, so 0.1 kg is not evidence for the rule (and the fixed 0.5 g limit is conservative for light parcels, whose grip holds more acceleration).
