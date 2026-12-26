# Armature and payload-aware arm damping

Seeds 200-204, slow line and zigzag, load picked up at 5 s; wind x1 and x2 (gusts up to 6-8 m/s). Arm joints with armature 0.005 kg m^2 in every mode. Settings chosen on development seeds 300-309: {"zeta": 1.0, "l1_a": 5.0, "l1_wc": 12.0, "indi_fc": 3.0, "pidi_ki": 0.5}. Heavy = 0.3-0.5 kg.

## Wind x1

| Mode | Finished, all | Finished, heavy | 0.1 kg | 0.2 kg | 0.3 kg | 0.4 kg | 0.5 kg | Tracking | Tilt RMS | Weighing | Load held out | Gripper over slip limit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Payload-aware flight (no wind handling) | 46 of 50 (92 %) | 26 of 30 (87 %) | 10 | 10 | 10 | 9 | 7 | 23 cm | 8.0 deg | 98.2 % | 24 cm | 1.8 % |
| + L1 adaptive (published, tuned) | 46 of 50 (92 %) | 26 of 30 (87 %) | 10 | 10 | 10 | 10 | 6 | 19 cm | 8.0 deg | 98.3 % | 24 cm | 2.1 % |
| + INDI (published, tuned) | 40 of 50 (80 %) | 20 of 30 (67 %) | 10 | 10 | 10 | 6 | 4 | 25 cm | 9.6 deg | 97.9 % | 24 cm | 4.8 % |
| + high-integral PID (tuned) | 47 of 50 (94 %) | 27 of 30 (90 %) | 10 | 10 | 10 | 9 | 8 | 21 cm | 8.3 deg | 98.2 % | 24 cm | 2.6 % |
| Wind-aware flight | 49 of 50 (98 %) | 29 of 30 (97 %) | 10 | 10 | 10 | 10 | 9 | 16 cm | 7.1 deg | 98.1 % | 23 cm | 0.9 % |
| + payload-aware arm damping only | 49 of 50 (98 %) | 29 of 30 (97 %) | 10 | 10 | 10 | 10 | 9 | 23 cm | 7.4 deg | 97.9 % | 23 cm | 1.9 % |
| Ours, damping sized for the empty gripper | 50 of 50 (100 %) | 30 of 30 (100 %) | 10 | 10 | 10 | 10 | 10 | 16 cm | 6.8 deg | 98.1 % | 23 cm | 1.1 % |
| Ours, damping always sized for 0.5 kg | 50 of 50 (100 %) | 30 of 30 (100 %) | 10 | 10 | 10 | 10 | 10 | 15 cm | 6.6 deg | 97.6 % | 23 cm | 0.9 % |
| Wind-aware + arm damping (ours) | 49 of 50 (98 %) | 29 of 30 (97 %) | 10 | 10 | 10 | 10 | 9 | 15 cm | 6.5 deg | 97.9 % | 23 cm | 0.6 % |
| Ours told the true wind and mass (upper bound) | 49 of 50 (98 %) | 29 of 30 (97 %) | 10 | 10 | 10 | 10 | 9 | 15 cm | 6.0 deg | 97.9 % | 23 cm | 0.8 % |

## Wind x2

| Mode | Finished, all | Finished, heavy | 0.1 kg | 0.2 kg | 0.3 kg | 0.4 kg | 0.5 kg | Tracking | Tilt RMS | Weighing | Load held out | Gripper over slip limit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Payload-aware flight (no wind handling) | 37 of 50 (74 %) | 17 of 30 (57 %) | 10 | 10 | 8 | 6 | 3 | 56 cm | 13.8 deg | 96.8 % | 25 cm | 13.3 % |
| + L1 adaptive (published, tuned) | 36 of 50 (72 %) | 16 of 30 (53 %) | 10 | 10 | 8 | 7 | 1 | 32 cm | 11.7 deg | 98.0 % | 25 cm | 8.0 % |
| + INDI (published, tuned) | 36 of 50 (72 %) | 16 of 30 (53 %) | 10 | 10 | 8 | 4 | 4 | 38 cm | 13.9 deg | 97.4 % | 25 cm | 11.3 % |
| + high-integral PID (tuned) | 34 of 50 (68 %) | 14 of 30 (47 %) | 10 | 10 | 8 | 5 | 1 | 40 cm | 12.1 deg | 97.7 % | 26 cm | 7.4 % |
| Wind-aware flight | 42 of 50 (84 %) | 22 of 30 (73 %) | 10 | 10 | 9 | 10 | 3 | 30 cm | 11.4 deg | 97.5 % | 24 cm | 7.0 % |
| + payload-aware arm damping only | 36 of 50 (72 %) | 16 of 30 (53 %) | 10 | 10 | 7 | 6 | 3 | 44 cm | 11.6 deg | 97.4 % | 25 cm | 7.4 % |
| Ours, damping sized for the empty gripper | 46 of 50 (92 %) | 26 of 30 (87 %) | 10 | 10 | 8 | 10 | 8 | 33 cm | 11.5 deg | 97.3 % | 24 cm | 6.8 % |
| Ours, damping always sized for 0.5 kg | 46 of 50 (92 %) | 26 of 30 (87 %) | 10 | 10 | 8 | 9 | 9 | 32 cm | 11.4 deg | 97.0 % | 24 cm | 6.3 % |
| Wind-aware + arm damping (ours) | 45 of 50 (90 %) | 25 of 30 (83 %) | 10 | 10 | 8 | 10 | 7 | 30 cm | 11.1 deg | 97.5 % | 24 cm | 6.3 % |
| Ours told the true wind and mass (upper bound) | 45 of 50 (90 %) | 25 of 30 (83 %) | 10 | 10 | 9 | 10 | 6 | 26 cm | 10.0 deg | 97.5 % | 24 cm | 4.1 % |

