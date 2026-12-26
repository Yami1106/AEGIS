# Where could RL give our aerial manipulator a new capability? Literature review of four directions (Nov 28 2026)

**Scope.** This is a first web search, not a systematic review; each point cites what was found.

**What our simulator has today.**
- A quadrotor with a soft 4-joint servo arm, with servo armature modelled.
- The parcel is a mass added to the hand body at the grasp time. There is no separate parcel body, no finger contact and no surface other than the floor.
- "Slip" is a rule (gripper acceleration above 0.5 g for 50 ms), not a physical event.

**What we already have that could matter.**
- In-flight weighing from the arm's joint torques.
- An observability map: mass is visible, the in-plane centre of mass is visible with a probe, a sideways offset is never visible.
- Payload-aware flight and payload-aware damping.
- Six baseline controllers.

---

## 1. Payloads with changing internal dynamics (liquid, shifting contents, swinging internal mass)

| | |
|---|---|
| **Existing methods** | Quadrotors carrying liquid are modelled as an equivalent pendulum or spring-mass. LQG estimates the slosh state from position and attitude: ~20 % better tracking, 11 % less energy than PID ([Surrey/Portsmouth LQG](https://researchportal.port.ac.uk/en/publications/linear-quadratic-gaussian-control-for-a-liquid-carrying-quadrotor/); [planar liquid-carrying quadrotor](https://www.mdpi.com/2227-7080/14/1/31)). Fixed-base manipulators plan slosh-free motions with a "virtual quadrotor" reference ([arXiv 2402.05197](https://arxiv.org/html/2402.05197v1)) and spill-free emergency stops with MPC ([arXiv 2604.16667](https://arxiv.org/pdf/2604.16667)). RL has been used for swing-bounded delivery of suspended (slung) cargo, including a liquid payload ([Faust et al., suspended cargo RL](https://www.academia.edu/10302003/Automated_aerial_suspended_cargo_delivery_through_reinforcement_learning)). RL has also learned swing-up for a suspended aerial manipulator ([Das, Vu, Ott](https://www.researchgate.net/publication/392736394_Learning_Swing-up_Maneuvers_for_a_Suspended_Aerial_Manipulation_Platform_in_a_Hierarchical_Control_Framework)). |
| **Remaining gap** | Found no work where the arm of a free-flying aerial manipulator actively counters a container's internal motion. In that setup the arm is a second actuator, like a waiter's wrist, while the drone flies through gusts with an unknown fill level. Liquid-quadrotor work has no arm; slosh-free manipulator work has a fixed base; slung-load RL has a cable, not a jointed arm. |
| **Why RL** | The internal state (slosh angle, fill level) is hidden and seen only through joint torques and body motion. The best arm motion depends on that state and on what is coming in the path: excite or suppress, tilt into a turn. The coupling is nonlinear, with a floating base and gusts. This is a partially observable sequential problem, where a policy with memory fits. |
| **What RL must beat** | Our damping; an input-shaped or slosh-aware acceleration limit; and an LQG / pendulum-model controller driving the wrist. If any of these closes the gap, RL is not needed. |
| **Minimum simulator changes** | Small. Add a pendulum (or slide-joint mass) as a child of the hand, with damping, mass and length randomised per mission to stand for the fill level. Score spill as a pendulum-angle limit, replacing the slip rule for this task. Everything is native MuJoCo, the core flight code is unchanged, and the estimators and controllers keep working. Roughly 1-2 days. |
| **Fit with our work** | Good. It uses joint-torque sensing of the payload, and extends our finding that the centre of mass can be hidden: here it moves. The damping applies directly. |

## 2. Unknown grasp and contact properties (friction, grip quality, object shape)

| | |
|---|---|
| **Existing methods** | Aerial grasping hardware such as RAPTOR's soft gripper reaches 83 % grasp success at 1 m/s on four object shapes, with no slip once grasped ([arXiv 2203.03018](https://arxiv.org/pdf/2203.03018)). Others: soft pneumatic grippers ([arXiv 2311.00390](https://arxiv.org/pdf/2311.00390)) and jamming grippers ([arXiv 2208.10768](https://arxiv.org/pdf/2208.10768)). Slip detection with tactile and visual sensing exists on fixed-base hands ([arXiv 1802.10153](https://arxiv.org/pdf/1802.10153); [calibration-free slip control](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12926654/)). |
| **Remaining gap** | Found no learned slip or friction estimation on an aerial platform, nor flight that adapts its aggressiveness to an estimated grasp quality. |
| **Why RL** | Friction and grip quality are hidden. The trade-off between speed and dropping the parcel is sequential, and the failure is sparse. |
| **Minimum simulator changes** | Large. The parcel becomes its own free body with collision geometry; the fingers become actuated slide joints with force limits; friction contacts with the right condim; a grip-force sensor. Contact parameters must be tuned so small-object grasps are stable at 500 Hz. Our slip rule would be replaced by real contact slip. MuJoCo friction slip is a known sim-to-real weak point. Roughly 1-2 weeks before any RL. |
| **Fit with our work** | Medium. Our 0.5 g slip rule becomes physics, which is good for realism but invalidates comparisons with all earlier delivery numbers. |

## 3. Autonomous recovery and regrasping

| | |
|---|---|
| **Existing methods** | Aerial grasping in the wild reaches ~85 % over 144 attempts, with no retry behaviour ([arXiv 2409.07662](https://arxiv.org/pdf/2409.07662)). Scripted retries exist elsewhere: an underwater robot backs up, offsets and retries ([arXiv 2603.27012](https://arxiv.org/html/2603.27012)). Delivery-drone patents detect payload shift or separation and tighten the grip or change the flight ([US 10948910](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10948910); [US 11086316](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11086316)). Learned regrasping exists for ground robots ([Learning to Regrasp, CoRL](https://proceedings.mlr.press/v164/cheng22a/cheng22a.pdf); [tactile regrasp](https://cdn.aaai.org/ocs/15236/15236-68268-1-PB.pdf)). A force-guided RL retry policy exists for VLA manipulation ([arXiv 2611.27011](https://arxiv.org/pdf/2611.27011)). A review notes that aerial VLAs are only tested on simple pick-and-place ([arXiv 2607.06706](https://arxiv.org/pdf/2607.06706)). |
| **Remaining gap** | Found no aerial manipulator that detects a slipping or lost parcel in flight and chooses between re-securing it, setting it down to regrasp, or re-picking it from the ground. |
| **Why RL** | Genuinely sequential, state-dependent decisions over a long horizon with sparse success. This is the clearest RL case of the four. A strong baseline is a scripted state machine (detect, hover, descend, retry). |
| **Minimum simulator changes** | Largest. Everything in direction 2, plus a parcel that can fall and rest on the ground, approach and grasp skills, and parcel-pose observations (given with noise). Roughly 2-4 weeks. |
| **Fit with our work** | Low to medium. Our slip detection (gripper accelerometer) and weighing would serve as detectors, but most of the work is new. |

## 4. Learning-based aerial interaction with uncertain surfaces

| | |
|---|---|
| **Existing methods** | A crowded field. RL door opening with an aerial manipulator, faster than sampling MPC ([arXiv 2307.15581](https://arxiv.org/pdf/2307.15581)). Learning-based adaptive aerial sliding with a student-teacher setup ([ETH 2022, arXiv 2206.14122](https://arxiv.org/pdf/2206.14122v1)). Model-based deep RL for non-prehensile pushing with unknown mass and friction ([arXiv 2407.00889](https://arxiv.org/abs/2407.00889)). PPO end-effector pose control, robust to forces, aimed at pushing ([arXiv 2512.21085](https://arxiv.org/abs/2512.21085v1)). Tactile aerial interaction ([arXiv 2310.00142](https://arxiv.org/pdf/2310.00142)). Admittance + NMPC contact inspection ([fully actuated inspection](https://www.researchgate.net/publication/347640200_Active_Interaction_Force_Control_for_Contact-Based_Inspection_With_a_Fully_Actuated_Aerial_Vehicle)). An overview: [arXiv 2207.02856](https://arxiv.org/pdf/2207.02856). |
| **Remaining gap** | Narrow. Learning contact tasks on unknown surfaces is already done; what is left is incremental, e.g. an underactuated quadrotor with a soft servo arm. |
| **Why RL** | Contact switching and unknown friction or stiffness suit RL, but published RL already covers this. |
| **Minimum simulator changes** | Moderate. Surfaces (wall, box) with randomised friction and stiffness (`solref`/`solimp`), an end-effector force sensor, and a task reward. Roughly 3-5 days. |
| **Fit with our work** | Low. Our payload weighing and delivery results matter little here. |

---

## Comparison and recommendation

| Direction | Gap found | RL clearly needed? | Simulator work | Fit with our results | Risk before Dec 14 |
|---|---|---|---|---|---|
| 1 Changing internal dynamics | Yes (arm actively countering slosh on a free-flying manipulator) | Plausible; must beat pendulum-model control and input shaping | Small (1-2 days) | Good | Low-medium |
| 2 Unknown grasp properties | Yes | Plausible | Large (1-2 weeks) | Medium | High |
| 3 Recovery and regrasping | Yes, clearest | Yes, but a scripted state machine is strong | Largest (2-4 weeks) | Low-medium | Very high |
| 4 Uncertain surfaces | Narrow, crowded | Already shown by others | Moderate | Low | Medium (novelty risk) |

**Recommendation: direction 1.** Candidate research question: can an aerial manipulator learn to use its arm to suppress the motion of a payload with hidden internal dynamics (unknown fill level, sloshing) while flying through gusts, better than a model-based slosh controller and our damping?

- **Step 1, before any RL** (same discipline as before). On development seeds only:
  - Add the pendulum payload.
  - Test whether our damping, an acceleration limit, input shaping or a pendulum-model wrist controller already keeps the spill rate low.
  - Test whether a single fixed strategy suffices across fill levels and winds.
  - RL is justified only if state-dependent arm motion clearly beats these.
- **What would count against.** A model-based wrist controller (estimated pendulum state plus LQR) matching the oracle. Then the contribution would be the analysis, not RL.
- **Directions 2 and 3** are stronger RL stories but too much simulator work for the time left. They fit a "future work" section, and direction 1's pendulum payload would be the first step towards them.
<!-- Cups_Y1106 -->
