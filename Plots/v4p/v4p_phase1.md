# V4-P Phase 1: frozen V4 vs V4-P (development seeds 310-314; the W1 Stage A missions)

120 payload missions per configuration (line and zigzag x 0.1 / 0.3 / 0.5 kg x nominal, persistent torque, oscillating torque, combined; gusts x2) + 10 no-payload missions (gusts x1). V4 = frozen V4 with the `prior03_w` handling (Addendum J); V4-P = the same + the bounded posture profile only (`v4p_isolation.md`). 'Exceeded' = completed but payload acceleration above 0.5 g for 50 ms (no grasp contact model: not a demonstrated grasp failure).

| Configuration | Delivered | 0.1 / 0.3 / 0.5 kg | Completed | Exceeded | Median RMSE (cm) | Rotor sat. (%) | Energy (N^1.5 s) | Path end | Duration (s) | No payload: RMSE (cm) |
|---|---|---|---|---|---|---|---|---|---|---|
| v4 | 75 | 21 / 39 / 15 | 95 | 20 | 16.8 | 2.05 | 794 | 40 | 19.47 | 9.6 |
| v4p | 70 | 18 / 39 / 13 | 94 | 24 | 16.6 | 2.12 | 794 | 39 | 19.46 | 9.6 |

## Paired delivery

V4-P vs V4: +2 / -7, exact McNemar p = 0.18; difference -4.2 pp [95 % cluster bootstrap -10.8, +1.7].

| Parcel | V4-P vs V4 delivered (difference pp [95 % CI]) |
|---|---|
| 0.1 kg | 18 vs 21 (-8 [-25, +10]) |
| 0.3 kg | 39 vs 39 (+0 [+0, +0]) |
| 0.5 kg | 13 vs 15 (-5 [-12, +0]) |

## Reach transition (5.55-7.0 s)

| Parcel | Configuration | Commanded hand acc. peak (g), median | Realized payload acc. peak (g), median | Realized RMS (g), median | Exceedance onsets 5.5-7 s | Missions with a goal change | Posture reached before 20 s | Posture time (s), median [max] |
|---|---|---|---|---|---|---|---|---|
| 0.1 kg | v4 | 1.62 | 0.50 | 0.19 | 2 of 40 | 34 | 34 of 34 | 0.61 [1.33] |
| 0.1 kg | v4p | 0.15 | 0.37 | 0.21 | 4 of 40 | 34 | 34 of 34 | 0.87 [1.70] |
| 0.3 kg | v4 | 0.33 | 0.25 | 0.14 | 0 of 40 | 39 | 39 of 39 | 0.32 [0.81] |
| 0.3 kg | v4p | 0.15 | 0.25 | 0.14 | 0 of 40 | 39 | 39 of 39 | 0.32 [0.78] |
| 0.5 kg | v4 | 0.33 | 0.33 | 0.20 | 1 of 40 | 22 | 22 of 22 | 0.11 [0.32] |
| 0.5 kg | v4p | 0.20 | 0.32 | 0.20 | 1 of 40 | 21 | 21 of 21 | 0.15 [0.37] |

Light parcels completed by both: 34; realized peak V4 median 0.50 g vs V4-P 0.37 g, one-sided Wilcoxon p = 0.00124.

## Acceptance (protocol)

- A1 overall (+5 pp, McNemar p < 0.05, bootstrap lower bound > 0): **not met** (-4.2 pp, p 0.18, lower -10.8).
- A2 heavy preserved (0.5 kg >= V4 - 1; 0.3 kg >= V4 - 2): **not met** (0.5 kg 13 vs 15; 0.3 kg 39 vs 39).
- A3 no harm (completion, path end, RMSE, saturation, energy, no-payload RMSE): **met** (completed 94 vs 95; path end 39 vs 40; RMSE 16.6 vs 16.8; sat 2.12 vs 2.05; energy 794 vs 794; no-payload RMSE 9.6 vs 9.6).
- A4 mechanism, not postponement (light peak lower, Wilcoxon p < 0.05; >= 95 % reach the posture; median posture time <= 2 s): **met** (p 0.00124; reached 100 %; median 0.34 s).
- **Phase 1 NOT passed: Phases 2 and 3 are not run.**
<!-- Cups_Y1106 -->
