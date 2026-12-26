# Can the arm balance the drone? Centre-of-mass balancing feasibility (before any RL)

Development seeds 310-319, the stage-2 cells (1120 missions per method: 7 parcel offsets x masses 0.2 and 0.5 kg x 4 winds x 2 paths x 10 seeds). V4 unchanged; every row uses the prior-mass rule (assume 0.3 kg until V4's weighing is in at 5.6 s). After the weighing the arm's reach is set from the controller's own mass estimate so that the robot's centre of mass sits a chosen distance from the rotor centre. Nothing privileged.

## Geometry (no flight needed)

- The rotors can cancel a centre-of-mass offset of at most 10 cm (4 rotors at +-0.1 m, 0-10 N each). V4's payload-aware reach holds it at 6 cm, so 60 % of that capacity is used just to hold the parcel out; 40 % is left for control.
- The arm cannot put the centre of mass on the rotor centre: the landing legs stop it 0.3 rad from hanging, leaving 1.8 cm (0.1 kg) to 3.4 cm (0.5 kg).
- Turning the arm about its yaw joint (a vertical axis through the rotor centre) changes only the direction of the offset, never its size; the other three joints pitch in the arm's own plane. So a sideways parcel offset cannot be cancelled by this arm at all (10 cm sideways adds 0.6 cm (0.1 kg) to 2.5 cm (0.5 kg)). Only folding (less reach) reduces the offset.
- Cost: reach. Nominal horizontal reach of the gripper at 0.2 / 0.5 kg: V4 reach 25 / 17 cm; balance 19 / 13 cm; balance 13 / 10 cm; balance 10 / 10 cm.

## Results

| Carrying rule | Delivered | Slipped | Failed | Missions with a rotor saturated | Time saturated, mean | Busiest rotor, mean load | Energy 5-9 s vs V4 reach |
|---|---|---|---|---|---|---|---|
| V4's payload-aware reach (centre of mass 6 cm off the rotor centre) + prior rule | 974 (87.0 %) | 65 | 81 | 29 % | 3.4 % | 79 % | +0.0 % |
| balance: hold the centre of mass 4.5 cm off | 905 (80.8 %) | 166 | 49 | 18 % | 1.0 % | 71 % | -0.1 % |
| balance: hold it 3 cm off | 735 (65.6 %) | 333 | 52 | 14 % | 0.5 % | 65 % | -0.1 % |
| balance: fold as far as the landing legs allow (1.8 - 3.4 cm off) | 671 (59.9 %) | 400 | 49 | 15 % | 0.5 % | 63 % | -0.3 % |
| state-dependent rule: reach when calm, fold in gusts (existing gust-aware posture) | 690 (61.6 %) | 381 | 49 | 15 % | 0.6 % | 64 % | -0.2 % |
| path-aware: 4.5 cm while cruising, V4's reach from 1.5 s before the planned stop | 991 (88.5 %) | 80 | 49 | 22 % | 1.3 % | 72 % | -0.1 % |
| path-aware: 3 cm while cruising, V4's reach from 1.5 s before the planned stop | 957 (85.4 %) | 107 | 56 | 21 % | 0.9 % | 67 % | -0.1 % |
| path-aware: folded while cruising, V4's reach from 1.5 s before the planned stop | 764 (68.2 %) | 303 | 53 | 21 % | 0.9 % | 65 % | -0.3 % |

Paired against V4's reach on the same missions (exact McNemar, two-sided; development seeds, exploratory):

| Carrying rule | Rescued / lost | p | Change, seeds 310-314 / 315-319 |
|---|---|---|---|
| bal045 | +43 / -112 | 0.000 | -21 / -48 |
| bal030 | +35 / -274 | 0.000 | -106 / -133 |
| balfold | +25 / -328 | 0.000 | -139 / -164 |
| balgust | +31 / -315 | 0.000 | -128 / -156 |
| bal045_end | +51 / -34 | 0.082 | +14 / +3 |
| bal030_end | +48 / -65 | 0.132 | +0 / -17 |
| balfold_end | +39 / -249 | 0.000 | -87 / -123 |

Delivered by path:

| path | prior03_w | bal045 | bal030 | balfold | balgust | bal045_end | bal030_end | balfold_end |
|---|---|---|---|---|---|---|---|---|
| line | 525 | 542 | 538 | 511 | 517 | 542 | 528 | 455 |
| zigzag | 449 | 363 | 197 | 160 | 173 | 449 | 429 | 309 |

Delivered by wind:

| wind | prior03_w | bal045 | bal030 | balfold | balgust | bal045_end | bal030_end | balfold_end |
|---|---|---|---|---|---|---|---|---|
| g1 | 253 | 245 | 191 | 182 | 192 | 262 | 259 | 230 |
| g2 | 180 | 169 | 141 | 104 | 109 | 191 | 176 | 114 |
| head | 278 | 254 | 198 | 193 | 194 | 277 | 270 | 215 |
| cross | 263 | 237 | 205 | 192 | 195 | 261 | 252 | 205 |

Delivered by mass (kg):

| mass (kg) | prior03_w | bal045 | bal030 | balfold | balgust | bal045_end | bal030_end | balfold_end |
|---|---|---|---|---|---|---|---|---|
| 0.2 | 528 | 466 | 331 | 287 | 296 | 526 | 502 | 347 |
| 0.5 | 446 | 439 | 404 | 384 | 394 | 465 | 455 | 417 |

Delivered by offset:

| offset | prior03_w | bal045 | bal030 | balfold | balgust | bal045_end | bal030_end | balfold_end |
|---|---|---|---|---|---|---|---|---|
| centred | 148 | 146 | 119 | 111 | 112 | 152 | 149 | 134 |
| top | 145 | 123 | 98 | 87 | 91 | 143 | 137 | 99 |
| bottom | 147 | 145 | 133 | 113 | 115 | 147 | 134 | 70 |
| outward | 143 | 128 | 103 | 99 | 101 | 141 | 135 | 125 |
| side5 | 141 | 136 | 102 | 101 | 105 | 142 | 145 | 134 |
| side10 | 116 | 118 | 89 | 86 | 88 | 131 | 126 | 111 |
| top_side | 134 | 109 | 91 | 74 | 78 | 135 | 131 | 91 |

## Is the best carrying configuration different under different conditions?

| Decision rule (choosing among the five carrying rules above) | Delivered (held-out halves of the seeds) |
|---|---|
| One fixed rule for every mission, chosen on the other half | 991 |
| One rule per true condition (offset x wind x mass), chosen on the other half | 985 |
| Best rule per mission in hindsight (optimistic bound for any decision-maker, sequential or not) | 1045 |

Why the folded rows slip: the zigzag path ends in a sudden stop (its reference speed drops from 0.9 m/s to 0 at 18.53 s; the line path slows smoothly to 20 s). The drone pitches hard to brake, and a folded parcel hangs lower below the drone, so the same pitch swings it harder (one inspected flight: 0.52 - 0.59 g folded against 0.28 - 0.31 g with V4's reach). Balancing frees rotor headroom (fewer saturations, fewer crashes) but makes the parcel more sensitive to the drone's own pitching. The path-aware rows return to V4's reach before the planned stop.
