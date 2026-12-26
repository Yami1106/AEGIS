# V5 stage 1: payload-aware torque observer, development results (amended execution)

Protocol `v5_observer_protocol.md`, execution amendment `v5_observer_amendment_1.md` (same seeds, conditions and criteria). Delivery set 800 missions (seeds 300-339, both paths, five loads, gusts x1 and x2). 'Threshold exceeded' = completed but the payload acceleration stayed above 0.5 g for 50 ms (the simulator has no grasp contact model; not a demonstrated grasp failure). The observer schedule is **not** based on a validated payload frequency model (both predictors failed validation, `v5_freq_validation.md`). In MuJoCo K_free = 10 and 20 are the same controller (amendment, verified bit-identical); they differ only on AdaptiveQuadBench.

## Delivery set

| Variant | Missions flown | Delivered | Rescued / lost vs V4 (p) | Diff [lower 95 %] (pp) | Heavy delivered | Heavy diff [lower 95 %] | Threshold exceeded | Completed | Status |
|---|---|---|---|---|---|---|---|---|---|
| V4 (frozen) | 800 | 555 (V4 on the same: 555) | +0 / -0 (1.00) | +0.0 [+0.0] | 230 of 320 (V4: 230) | +0.0 [+0.0] | 191 | 746 | reference |
| V4 + tds10c0.1f | 649 | 429 (V4 on the same: 474) | +24 / -69 (0.00) | -6.9 [-9.2] | 192 of 296 (V4: 217) | -8.4 [-12.3] | 160 | 589 | rejected after 649 missions (N2 count, N2 bound, N4): certain failure |
| V4 + tds10c0.2f | 225 | 128 (V4 on the same: 163) | +8 / -43 (0.00) | -15.6 [-19.4] | 128 of 225 (V4: 163) | -15.6 [-19.4] | 48 | 176 | rejected after 225 missions (N2 count, N2 bound): certain failure |
| V4 + tds10c0.4f | 227 | 118 (V4 on the same: 164) | +5 / -51 (0.00) | -20.3 [-24.8] | 118 of 226 (V4: 164) | -20.4 [-24.6] | 57 | 175 | rejected after 227 missions (N2 count, N2 bound): certain failure |

Rejected candidates: counts are over the missions flown before rejection (heaviest first), compared with V4 on the same missions; they are not full-set results.

## By payload class (missions flown; delivered / completed / threshold exceeded; median tracking RMSE of completed missions, cm; rotor saturation, % of time)

| Variant | heavy (0.4-0.5 kg) | medium (0.3 kg) | light (0.1-0.2 kg) |
|---|---|---|---|
| V4 (frozen) | 230 / 282 / 52 of 320; 12.0 cm; 3.46 % | 141 / 158 / 17 of 160; 12.0 cm; 0.43 % | 184 / 306 / 122 of 320; 12.4 cm; 0.04 % |
| V4 + tds10c0.1f | 192 / 244 / 52 of 296; 12.1 cm; 4.94 % | 97 / 111 / 14 of 112; 10.9 cm; 0.41 % | 140 / 234 / 94 of 241; 11.1 cm; 0.04 % |
| V4 + tds10c0.2f | 128 / 176 / 48 of 225; 12.2 cm; 6.96 % | not flown | not flown |
| V4 + tds10c0.4f | 118 / 175 / 57 of 226; 12.3 cm; 8.49 % | not flown | 0 / 0 / 0 of 1; nan cm; 0.00 % |

## Grasp transition (5-7 s; medians over completed missions flown)

| Variant | Peak tracking error (cm) | Peak payload acceleration (g) |
|---|---|---|
| V4 (frozen) | 20.8 | 0.45 |
| V4 + tds10c0.1f | 18.8 | 0.45 |
| V4 + tds10c0.2f | 23.7 | 0.46 |
| V4 + tds10c0.4f | 23.6 | 0.47 |

## Eligibility (committed criteria N1-N6)

| Candidate | AdaptiveQuadBench dev score (median RMSE) | Result |
|---|---|---|
| V4 + tds10c0.1f | -2.633 (0.072 m) | rejected (MuJoCo, certain failure) |
| V4 + tds10c0.2f | -2.633 (0.072 m) | rejected (MuJoCo, certain failure) |
| V4 + tds10c0.4f | -2.633 (0.072 m) | rejected (MuJoCo, certain failure) |
| V4 + tds20c0.1f | -2.724 (0.066 m) | rejected (MuJoCo, certain failure) |
| V4 + tds20c0.2f | -2.724 (0.066 m) | rejected (MuJoCo, certain failure) |
| V4 + tds20c0.4f | -2.724 (0.066 m) | rejected (MuJoCo, certain failure) |

**Selected: none. No candidate passed the committed criteria; V4 is kept (protocol stop rule).**

## Disturbance battery (seeds 300-304; 100 missions per condition)

Cells: delivered / completed, median tracking RMSE of completed missions (cm), threshold exceeded. Torque-estimate error: RMS of (estimate - applied external torque), roll/pitch, N m (upper bound: the observer also sees motor and model errors).

| Variant | torque_const | torque_osc | motor_imbalance | offset_payload | combined | Torque-estimate error (const / osc / combined) |
|---|---|---|---|---|---|---|
| V4 (frozen) | 75 / 89, 12.4, 14 | 76 / 92, 12.0, 16 | 76 / 94, 12.3, 18 | 82 / 94, 13.1, 12 | 80 / 90, 13.2, 10 | - |
| V4 + tds10c0.1f | not evaluated (rejected) | not evaluated (rejected) | not evaluated (rejected) | not evaluated (rejected) | not evaluated (rejected) | not evaluated |
| V4 + tds10c0.2f | not evaluated (rejected) | not evaluated (rejected) | not evaluated (rejected) | not evaluated (rejected) | not evaluated (rejected) | not evaluated |
| V4 + tds10c0.4f | not evaluated (rejected) | not evaluated (rejected) | not evaluated (rejected) | not evaluated (rejected) | not evaluated (rejected) | not evaluated |
| INDI | 46 / 67, 24.7, 21 | 44 / 68, 17.4, 24 | 46 / 71, 17.4, 25 | 45 / 69, 18.6, 24 | 42 / 67, 18.8, 25 | - |
| L1 | 52 / 73, 21.8, 21 | 51 / 76, 16.1, 25 | 48 / 78, 16.3, 30 | 58 / 77, 18.5, 19 | 51 / 76, 18.4, 25 | - |

## Early-rejection log

- 00:03 rejected +ki4+task+tds10c0.2f after 225 of 800 missions: N2 count, N2 bound
- 00:03 rejected +ki4+task+tds10c0.4f after 227 of 800 missions: N2 count, N2 bound
- 00:04 rejected +ki4+task+tds10c0.1f after 649 of 800 missions: N2 count, N2 bound, N4
- 01:16 done; survivors []
<!-- Cups_Y1106 -->
