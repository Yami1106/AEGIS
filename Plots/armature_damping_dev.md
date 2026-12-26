# Armature and payload-aware arm damping - DEVELOPMENT SEEDS

Seeds 300-319, slow line and zigzag, load picked up at 5 s; wind x1 and x2 (gusts up to 6-8 m/s). Arm joints with armature 0.005 kg m^2 in every mode. Settings chosen on development seeds 300-309: {"zeta": 1.0, "l1_a": 5.0, "l1_wc": 12.0, "indi_fc": 3.0, "pidi_ki": 0.5}. Heavy = 0.3-0.5 kg.

## Wind x1

| Mode | Finished, all | Finished, heavy | 0.1 kg | 0.2 kg | 0.3 kg | 0.4 kg | 0.5 kg | Tracking | Tilt RMS | Weighing | Load held out | Gripper over slip limit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Payload-aware flight (no wind handling) | 188 of 200 (94 %) | 108 of 120 (90 %) | 40 | 40 | 40 | 36 | 32 | 21 cm | 7.4 deg | 98.4 % | 24 cm | 1.4 % |
| + L1 adaptive (published, tuned) | 191 of 200 (96 %) | 111 of 120 (92 %) | 40 | 40 | 40 | 36 | 35 | 17 cm | 7.5 deg | 98.3 % | 23 cm | 1.6 % |
| + INDI (published, tuned) | 175 of 200 (88 %) | 95 of 120 (79 %) | 40 | 40 | 40 | 31 | 24 | 20 cm | 9.3 deg | 98.2 % | 24 cm | 3.9 % |
| + high-integral PID (tuned) | 189 of 200 (94 %) | 109 of 120 (91 %) | 40 | 40 | 40 | 37 | 32 | 20 cm | 7.7 deg | 98.3 % | 24 cm | 1.8 % |
| Wind-aware flight | 194 of 200 (97 %) | 114 of 120 (95 %) | 40 | 40 | 40 | 38 | 36 | 14 cm | 6.7 deg | 98.4 % | 23 cm | 0.6 % |
| + payload-aware arm damping only | 191 of 200 (96 %) | 111 of 120 (92 %) | 40 | 40 | 40 | 36 | 35 | 20 cm | 6.7 deg | 98.2 % | 23 cm | 0.6 % |
| Ours, damping sized for the empty gripper | 194 of 200 (97 %) | 114 of 120 (95 %) | 40 | 40 | 40 | 38 | 36 | 14 cm | 6.5 deg | 98.3 % | 23 cm | 0.5 % |
| Ours, damping always sized for 0.5 kg | 195 of 200 (98 %) | 115 of 120 (96 %) | 40 | 40 | 40 | 40 | 35 | 14 cm | 6.3 deg | 97.8 % | 23 cm | 0.5 % |
| Wind-aware + arm damping (ours) | 197 of 200 (98 %) | 117 of 120 (98 %) | 40 | 40 | 40 | 40 | 37 | 14 cm | 6.4 deg | 98.1 % | 23 cm | 0.6 % |
| Ours told the true wind and mass (upper bound) | 197 of 200 (98 %) | 117 of 120 (98 %) | 40 | 40 | 40 | 40 | 37 | 14 cm | 6.0 deg | 98.1 % | 23 cm | 0.6 % |

## Wind x2

| Mode | Finished, all | Finished, heavy | 0.1 kg | 0.2 kg | 0.3 kg | 0.4 kg | 0.5 kg | Tracking | Tilt RMS | Weighing | Load held out | Gripper over slip limit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Payload-aware flight (no wind handling) | 134 of 200 (67 %) | 57 of 120 (48 %) | 39 | 38 | 30 | 15 | 12 | 42 cm | 12.0 deg | 97.8 % | 25 cm | 8.5 % |
| + L1 adaptive (published, tuned) | 134 of 200 (67 %) | 59 of 120 (49 %) | 39 | 36 | 30 | 16 | 13 | 32 cm | 11.6 deg | 97.9 % | 25 cm | 7.3 % |
| + INDI (published, tuned) | 136 of 200 (68 %) | 61 of 120 (51 %) | 39 | 36 | 32 | 15 | 14 | 33 cm | 12.9 deg | 98.1 % | 25 cm | 10.7 % |
| + high-integral PID (tuned) | 139 of 200 (70 %) | 62 of 120 (52 %) | 39 | 38 | 28 | 15 | 19 | 42 cm | 12.4 deg | 97.8 % | 25 cm | 9.7 % |
| Wind-aware flight | 161 of 200 (80 %) | 83 of 120 (69 %) | 39 | 39 | 35 | 28 | 20 | 26 cm | 10.8 deg | 98.1 % | 24 cm | 5.4 % |
| + payload-aware arm damping only | 147 of 200 (74 %) | 71 of 120 (59 %) | 39 | 37 | 35 | 21 | 15 | 43 cm | 11.8 deg | 97.7 % | 25 cm | 7.6 % |
| Ours, damping sized for the empty gripper | 174 of 200 (87 %) | 96 of 120 (80 %) | 39 | 39 | 37 | 30 | 29 | 31 cm | 11.4 deg | 97.7 % | 24 cm | 6.6 % |
| Ours, damping always sized for 0.5 kg | 174 of 200 (87 %) | 95 of 120 (79 %) | 40 | 39 | 38 | 31 | 26 | 28 cm | 10.8 deg | 97.4 % | 24 cm | 5.2 % |
| Wind-aware + arm damping (ours) | 178 of 200 (89 %) | 101 of 120 (84 %) | 39 | 38 | 38 | 34 | 29 | 30 cm | 11.1 deg | 97.5 % | 24 cm | 5.9 % |
| Ours told the true wind and mass (upper bound) | 178 of 200 (89 %) | 101 of 120 (84 %) | 39 | 38 | 37 | 34 | 30 | 24 cm | 9.5 deg | 97.7 % | 24 cm | 3.1 % |

