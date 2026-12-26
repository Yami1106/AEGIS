# Payload handling feasibility: summary (Step 1, before any RL)

Everything here uses development seeds only: stage 1 used 300-309, stages 2-5 used 310-319. No fresh test seed was touched. V4 flies every mission and was not changed. No method reads the true centre of mass. Rows labelled "reference" are told the truth and are not achievable; they only show where the losses come from. Full tables: [payload_handling_feasibility_data.md](payload_handling_feasibility_data.md), [payload_handling_stage2.md](payload_handling_stage2.md), [payload_observability.md](payload_observability.md).

Test grid: 7 parcel offsets (centred; 5 cm top, bottom or outward; 5 and 10 cm sideways; top + sideways) x 4 winds (gusts x1, gusts x2, steady 2 m/s headwind, steady 2 m/s crosswind) x 2 paths x 10 seeds. Masses: 0.2 and 0.5 kg (1120 missions per method), plus 0.1, 0.3 and 0.4 kg for the generalisation check.

## What the arm can sense (analytic, no flight needed)

- **Mass:** visible from one arm pose. Static limit ±2.6 g.
- **In-plane centre of mass:** needs two hand angles (a wrist probe). Static limit ~1 mm.
- **Sideways offset:** never visible to this arm's joints at any pose. The arm has one yaw joint and three parallel pitch joints. A sideways offset shows up only as a roll moment on the drone body.
- **In flight:** the probe-identify-adapt baseline reaches a median error of 13-17 g on mass and 5-10 mm on the centre of mass. Flight motion, not the sensors, sets the precision.

## Questions asked, and answers

1. **Does the conventional probe-identify-adapt baseline help?**
   No. It delivers 879 of 1120, the same as V4 told nothing (879). Identification finishes 1.65 s after the grasp. Most of the damage is done before then.

2. **What would help, according to the references?**
   - Knowing the **mass** within 0.1 s of the grasp: 959-972 delivered.
   - Knowing it 0.2 s or more after the grasp: 896-906.
   - Knowing only the **centre of mass**: 853, no better than nothing.
   - The centre of mass matters only for the 10 cm sideways offset (114 delivered knowing the mass, 124 knowing both).

3. **Can the mass be measured that fast?**
   No. At the grasp, the joint torques are motor commands, and they build up over ~0.3 s as the arm sags. A 0.1 s weighing returned ~0 kg in a diagnostic run. This is physics, so tuning the estimator cannot fix it.

4. **Do probing and reorienting cost anything?**
   - Probing adds no energy (<0.5 %) and keeps peak gripper acceleration at 0.37 g.
   - Its cost is time: the answer arrives at 6.65 s (7.70 s with the yaw check).
   - Stopping the path to probe while hovering is worse: 695-845 delivered, more slips, +1.85 s per mission.

5. **Can a sideways offset be told apart from a weak motor or an outside torque?**
   - **Weak motor:** yes, passively. Comparing the roll moment just before and just after the grasp cancels it (0.8 cm residual).
   - **Outside torque that starts at the grasp:** not passively. It looks like a 4.9 cm offset.
   - **With an active arm-yaw check:** the outside torque is rejected in ~90 % of flights and a true offset is kept in 80 %. The check costs deliveries (52 vs 59 of 80).

6. **Are different carrying configurations best under different conditions?**
   No useful difference was found:
   - **Carrying wrist angle:** one fixed angle chosen on stage 1 was as good as choosing per condition.
   - **Choosing among all 11 options per mission:**

     | How the option is chosen | Delivered |
     |---|---|
     | One fixed option | 974 |
     | One option per true condition, even with the true offset, wind and mass given | 953 |
     | Hindsight: the best option for each mission after seeing the outcome | 1042 |

     The hindsight figure is an optimistic bound. Picking the best of 11 noisy outcomes after the fact always looks better.

7. **Does a fixed rule solve it?**
   On these seeds, mostly yes. The rule: from the moment the gripper closes, tell V4 to assume 0.3 kg (the middle of the design range) until its own weighing is in at 5.6 s.

   | Method | Delivered of 1120 |
   |---|---|
   | Fixed rule | 974 |
   | Reference told the true mass | 972 |
   | V4 told nothing (same wrist) | 899 |

   **Masses the rule was not chosen on** (0.2-0.5 kg, of 2240):

   | Method | Delivered of 2240 |
   |---|---|
   | Fixed rule | 2001 |
   | Reference told the true mass | 2013 |
   | V4 told nothing | 1838 |

   At 0.4 kg the reference is 14 ahead (512 vs 498).

   **0.1 kg does not count as evidence.** Most failures at 0.1 kg (every method) happen when V4's payload-aware reach moves the arm out for a light parcel. That arm motion alone exceeds the 0.5 g grip limit. The rule happens to shift that motion in time. It is a side effect, not information.

## Conclusions

- **The bottleneck is getting mass information in the first 0.1-0.2 s after contact.** Handling after the grasp (probing, reorienting, pausing, choosing a carrying pose) is not the bottleneck. A non-privileged fixed rule closes almost all of the gap to the told-the-truth reference.
- **No evidence that RL or other state-dependent sequential decisions are needed for post-grasp payload handling** in this setup. Any RL proposal for handling would first have to beat the fixed prior rule, not V4 alone.
- **Sideways offsets** are the one property the arm cannot see. Telling them apart from an outside torque needs an active yaw probe, and that probe costs deliveries.
- **Caveats:**
  - The prior rule is a development-seed finding. Before it is reported on fresh test seeds (MuJoCo 23000-23029, 1300-1319, 1100-1119), it must be pre-registered.
  - It acts through V4's mass input, the same input the weighing uses. No gains change. Whether it counts as a "flight controller change" is for the team to decide.
  - The 0.1 kg failures expose a separate weakness: V4's reach-out motion is too abrupt for light parcels. Per the instructions, it was not tuned.
<!-- Cups_Y1106 -->
