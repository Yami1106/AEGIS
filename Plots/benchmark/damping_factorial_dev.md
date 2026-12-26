# Damping factorial: protocol check, development seeds 310-319

Each controller flown with tuned conventional constant arm damping and with our inertia-scaled damping (zeta per family from the tuning seeds). Same robot, armature, limits, sensors, disturbances and failure rule. Delivery mission: both paths, all five loads, gusts x1 and x2.

| Controller | zeta conv / ours | Completed conv -> ours | Delivered conv -> ours | Delivery rescued / lost (McNemar p) | Tracking median conv -> ours (cm) | Rotor saturation conv -> ours (% of time) |
|---|---|---|---|---|---|---|
| V4 (ours) | 0.25 / 0.25 | 185 -> 187 of 200 | 147 -> 151 | +6 / -2 (0.289) | 12.2 -> 12.1 | 3.41 -> 3.28 |
| Neural-Fly | 0.5 / 0.5 | 128 -> 128 of 200 | 102 -> 107 | +6 / -1 (0.125) | 19.0 -> 18.9 | 1.58 -> 1.58 |
| L1 | 0.25 / 0.25 | 155 -> 155 of 200 | 127 -> 129 | +2 / -0 (0.500) | 16.2 -> 16.2 | 1.49 -> 1.44 |
| INDI | 0.5 / 0.8 | 149 -> 156 of 200 | 116 -> 122 | +6 / -0 (0.031) | 18.7 -> 17.9 | 1.59 -> 1.58 |
| PID + I | 0.25 / 0.5 | 112 -> 111 of 200 | 93 -> 93 | +3 / -3 (1.000) | 18.3 -> 18.1 | 1.73 -> 1.67 |
| NMPC + DOB | 0.25 / 0.5 | 47 -> 46 of 200 | 40 -> 37 | +0 / -3 (0.250) | 48.1 -> 48.0 | 1.14 -> 1.15 |

All controllers: delivered 625 -> 639 of 1200. McNemar p is two-sided and unadjusted here; the test's hypotheses and corrections are fixed in Addendum I.

**NMPC + DOB caveat.** It flies its frozen equal-budget setting from `Code/paper/config.json` (w_pos 1.92, w_acc 0.89, k_dob 2.22). That setting was chosen in November under the earlier failure rule. Under the corrected rule (floor contact, more than 1 m from the path) it loses track in most missions, in both damping families and before the grasp too. Re-flying the original comparison's stored NMPC flights reproduces the same failures bit for bit. That shows the result is reproducible, not that this NMPC setting is a competitive baseline. A tracking-tuned setting exists (`nmpc_track_setting.json`, w_pos 10.2), but it is not used here because the protocol fixed the configurations before tuning. NMPC's damping comparison should be read with that in mind.
