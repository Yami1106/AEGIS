# Disturbance battery, like-for-like (shared-component) comparison: protocol

Written 2026-11-29 and committed before any flight described here. Development seeds only.

## Why

The earlier V5 disturbance battery (`v5_battery/*`, seeds 300-304) compared V4 (`DEPLOYED + ki4 + task` = `V4_PERT`, without
`prior03_w`) against INDI and L1 flown with an **empty perturbation dict**: no wind-aware heading, no heading integral, no acceleration
cap, no handling. Its result (V4 75-82 vs INDI 42-46, L1 48-58 of 100 per condition) is kept and labelled a **complete-system**
comparison. It does **not** isolate flight-controller superiority.

## Configurations (archive interpreter; all V4 jobs checked against the canonical manifest)

- **V4:** canonical frozen V4 (`V4_PERT` + `prior03_w`).
- **L1, INDI:** their frozen settings (`config.json`) with the competent baseline mission layer used everywhere else (`BASE_PERT`:
  wind-aware heading, heading integral, 0.25 g cap) **plus V4's `prior03_w`** (0.3 kg prior until the weighing, 0.6 rad carrying wrist).
  This is the same shared-component arm as the envelope study.
- **NMPC tracking** (`nmpc_track_setting.json`) + `BASE_PERT` + `prior03_w`, on a pre-declared subset because of its cost (about 3.5 min
  per flight): gusts x2, 0.3 / 0.4 / 0.5 kg, both paths, seeds 300-304, all five conditions = 150 missions.

## Missions (identical to the earlier battery)

Seeds 300-304 x line and zigzag x 0.1-0.5 kg x gusts x1 and x2, for each condition:
- torque_const 0.10 N m;
- torque_osc 0.10 N m at 0.5-3 Hz;
- motor imbalance ±10 %;
- payload 4 cm off-centre;
- combined.

100 missions per condition. Flights: V4, L1 and INDI 500 each; NMPC 150. Total 1650.

## Statistics and readings

- Per condition and pooled:
  - delivered, completed, exceedances, RMSE (failed = 1 m), rotor saturation;
  - V4 vs each competitor: exact McNemar, cluster-bootstrap 95 % CI (cluster = seed x path x mass), Holm across competitors.
- The NMPC comparison is on its subset only, against V4 on the same 150 missions.
- **Like-for-like claim**, allowed only if pooled over the five conditions V4 - (best shared-component competitor) > 0, with bootstrap
  lower bound > 0 and Holm p < 0.05. Otherwise the battery shows no flight-controller superiority, and that is reported.
- The old complete-system numbers are shown alongside, labelled.

<!-- Cups_Y1106 -->
