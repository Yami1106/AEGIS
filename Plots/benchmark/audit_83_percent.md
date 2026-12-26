# Audit of the presentation figure "83 % vs 53 %"

Nov 23 deck, slide 10: heavy parcels (0.3-0.5 kg) in strong wind (x2), test seeds 200-204, 30 flights per method. Source: commit d8db8f2 (Nov 19), `Plots/armature_damping.md`; PID + I added in commit 1521804.

## 1. Are the numbers real?

All 150 presentation test flights (ours, ours told the truth, L1, INDI, PID + I) were flown again from the exact commits (d8db8f2, 1521804) in separate git worktrees into a fresh folder. **Every re-flown log is identical to the stored log (maximum difference 0.0), and every finished / crashed outcome is the same:** 25, 25, 16, 16 and 14 of 30. The slide's numbers were measured, and they reproduce exactly. Script: `Capstone_local_files/audit/refly.py`.

## 2. What each later correction does to them (the same 30 test flights per method)

| Method | Slide rule: no crash (tilt <= 100 deg, <= 5 m) | + no floor contact | + never more than 1 m off | Delivered: finished and parcel kept (0.5 g, 50 ms) |
|---|---|---|---|---|
| Ours (wind-aware + arm damping) | 25/30 (83 %) | 22/30 (73 %) | 19/30 (63 %) | 7/30 (23 %) |
| Ours told the true wind and mass | 25/30 (83 %) | 23/30 (77 %) | 20/30 (67 %) | 14/30 (47 %) |
| L1, no arm damping (as on the slide) | 16/30 (53 %) | 15/30 (50 %) | 10/30 (33 %) | 4/30 (13 %) |
| INDI, no arm damping (as on the slide) | 16/30 (53 %) | 13/30 (43 %) | 8/30 (27 %) | 2/30 (7 %) |
| PID + I, no arm damping (as on the slide) | 14/30 (47 %) | 11/30 (37 %) | 9/30 (30 %) | 3/30 (10 %) |
| L1 + the same arm damping | 18/30 (60 %) | 16/30 (53 %) | 11/30 (37 %) | not recorded |
| INDI + the same arm damping | 13/30 (43 %) | 12/30 (40 %) | 10/30 (33 %) | not recorded |
| PID + I + the same arm damping | 17/30 (57 %) | 15/30 (50 %) | 9/30 (30 %) | not recorded |

Floor contact = centre of mass below 0.2 m at any time (flying height 1.5 m; a robot resting on the floor sits at 0.08-0.14 m). With 0.3 m instead: Ours 22, Ours told the true wind and mass 23, L1 14, INDI 11, PID + I 11, L1 + the same arm damping 16, INDI + the same arm damping 12, PID + I + the same arm damping 15 of 30.

## 3. What changed between the slide and the later studies

| Issue in the slide's comparison | Effect | Fixed in |
|---|---|---|
| The baselines did not get the arm damping; ours did | Part of the 30-point gap is the damping, not the wind handling (same table: our payload-aware flight + damping and no wind handling also scored 53 %) | Proof study (same seeds, damping for all) and the pre-registered study |
| The failure rule did not count floor contact: a robot sitting upright on the floor 1.5 m below the path was 'finished' | Ours loses 3 flights (83 -> 73 %); the baselines lose fewer, because most of their failures were already crashes | Paper primary rule (floor contact counts) |
| 30 flights per method: 95 % intervals about +-15 points | 83 % [66-93] vs 53 % [36-70] | Pre-registered study: 120 flights per method |
| Finishing was reported, not delivering | Parcel slips were not counted | Paper: delivered (slip rule) reported next to finished |
| Baselines limited to L1, INDI, PID + I | The strongest later baseline (NMPC + DOB) was missing | Pre-registered study adds NMPC + DOB and Neural-Fly |
| 'Upper bound' = ours told the true wind and mass | It is the same controller with perfect information, not a bound on what any controller can do | Wording |
| Slide 12 ('better than 40 % stronger motors') and '~2x the wind' used the same baselines without damping | Same caveat as row 1 | Not re-run with damping |

## 4. The same question, answered properly later

| Study | Ours | Others | Note |
|---|---|---|---|
| Slide 10 (30 flights, old rule, baselines without damping) | 83 % | L1 53 %, INDI 53 %, PID + I 47 % | as presented |
| Same flights, floor contact counted | see table above | | |
| Proof study, same test seeds, baselines with the damping, floor rule (Plots/proof/statistics.md) | 73 % | L1 53 %, INDI 40 %, PID + I 50 %, Neural-Fly 43 % | 30 flights |
| Pre-registered study, fresh seeds 500-519, 120 flights per method, equal-budget tuning, all with damping (Plots/paper/results.md, H1) | **87 % finished** | NMPC + DOB 75 %, L1 52 %, INDI 51 %, PID + I 45 %, Neural-Fly 40 % | McNemar p <= 0.0013 against every method |
| Same study, parcels delivered (slip rule) | 55 % | NMPC + DOB 60 %, others 9-19 % | NMPC level or ahead |
| Addendum D, fresh seeds 900-919, every method with the same acceleration cap and heading | finished 100 %, delivered 74 % | finished 84-91 %; delivered NMPC 71 %, L1 70 %, INDI 71 % | delivery difference not significant |
| Independent benchmark (AdaptiveQuadBench, general quadrotor flight, arm features off) | 6th of 9 | INDI, MPC, L1-MPC, L1, Extreme Adaptation ahead | strong on forces, weak on torques |

## 5. Summary

- The slide's numbers are genuine measurements and reproduce exactly from the stored code.
- They overstated the advantage, for two methodological reasons: only ours had the arm damping, and the failure rule ignored floor contact. They also came from a small test (30 flights per method).
- With those fixed and many more flights, ours still finishes clearly more missions in this task (87 % vs 40-75 %), but it does not deliver more parcels than the strongest baselines, and it is not the best general-purpose controller.

