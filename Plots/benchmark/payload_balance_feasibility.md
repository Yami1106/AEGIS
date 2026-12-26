# Can the arm balance the drone? Summary (feasibility, before any RL)

Everything here ran on development seeds 310-319; no fresh test seed was used. V4 is frozen. Every rule uses the 300 g assumption at the grasp. Each rule flew the same 1120 missions: 7 parcel offsets, 0.2 and 0.5 kg, 4 winds, 2 paths, 10 seeds. Full tables: [payload_balance_feasibility_data.md](payload_balance_feasibility_data.md).

## What the arm can physically do

- **The arm takes up most of the rotors' moment capacity.**
  - The rotors can hold the robot's centre of mass (CoM) at most 10 cm from the rotor centre.
  - V4's payload-aware reach already holds it at 6 cm, which uses 60 % of that capacity.
  - V4 therefore already manages its CoM analytically: it reaches out only as far as the 6 cm limit allows.
- **Folding is the only way to reduce the offset.**
  - The landing legs stop the arm 0.3 rad from hanging, so 1.8 cm (0.1 kg) to 3.4 cm (0.5 kg) of offset always remains.
  - Turning the arm about its yaw joint changes only the direction of the offset, never its size.
  - A sideways offset inside the parcel cannot be cancelled at all, because the other three joints bend in the arm's own plane.
- **Balancing costs reach.** At 0.2 kg the gripper reaches 25 cm with V4's reach, but only 10 cm folded.

## What happened in flight

| Carrying rule | Delivered of 1120 | Slipped | Failed | Missions with a rotor saturated |
|---|---|---|---|---|
| V4's reach (CoM 6 cm off) | 974 | 65 | 81 | 29 % |
| Balance at 4.5 cm | 905 | 166 | 49 | 18 % |
| Fold fully | 671 | 400 | 49 | 15 % |
| Fold in gusts, reach when calm | 690 | 381 | 49 | 15 % |
| **Path-aware: 4.5 cm while cruising, V4's reach 1.5 s before the planned stop** | **991** | 80 | 49 | 22 % |

- **Balancing does what it promises for the rotors.** Saturation halves, and crashes and other failures drop from 81 to 49.
- **Balancing also makes the parcel slip more.** A folded parcel hangs lower below the drone. When the drone pitches to brake, the same pitch swings the parcel harder: 0.52-0.59 g folded against 0.28-0.31 g with V4's reach. Most of these slips happen at the zigzag path's sudden stop at 18.5 s, where the path's speed drops from 0.9 m/s to zero.
- **The best pose changes during the mission.** The pattern is: balance while cruising, reach back out before braking.
  - A simple planned rule based on the robot's own path gives 991 vs 974 (+51 / −34 missions).
  - That gain is not yet significant: p = 0.08, +14 and +3 on the two halves of the seeds.
- **Choosing a pose per condition (wind, mass, offset) does not help.** It delivers 985 against 991 for the best single rule.
  - Picking the best rule for each mission in hindsight reaches 1045.
  - That is an optimistic ceiling for any decision-maker, RL included, and it is inflated by luck.

## Literature (first search)

- Analytical CoM compensation for aerial manipulators is established. Methods include a moving battery or shifting-mass plate, a sliding joint, and using the arm's spare joints or null-space inverse kinematics.
- I found no paper that uses RL to choose the balancing arm pose. One search is not proof.
- Sources:
  - [HAL 02318714](https://hal.archives-ouvertes.fr/hal-02318714)
  - [arXiv 2404.01110](https://arxiv.org/html/2404.01110v2)
  - [Robotics 12(31)](https://www.research.unipd.it/retrieve/8ddd3681-8dd5-4be5-8244-c21ae0b45811/robotics-12-00031-v3%20%28COMPRESSO%29.pdf)
  - [JSME 2021](https://doaj.org/article/b804f9fd3ec34b1f8f3d3496b8f55b3d)
  - [arXiv 2606.16621](https://arxiv.org/html/2606.16621)

## Conclusions

1. **Balancing is a real physical lever, but it trades one failure for another.** It frees rotor headroom, so there are fewer crashes. It also makes the parcel more sensitive to the drone's own pitching, so there are more slips. Folding fully is clearly worse than V4's existing reach.
2. **When to balance matters, and the robot's own plan already tells it when.** A planned path-aware rule captures a small gain (+17 missions, not yet significant). The remaining room for any smarter decision-maker is at most about 54 missions, and probably far fewer.
3. **RL is not yet justified here.** The evidence points to a planned rule, not a learned policy. A learned policy would have to beat the path-aware rule, not V4's reach.
4. **Caveats.**
   - The zigzag's sudden stop is a quirk of the existing path, and it shapes these results.
   - All of this is on development seeds.
   - Running the same rules with INDI or L1 underneath (plan step 8) has not been done.
<!-- Cups_Y1106 -->
