# Literature check and novelty matrix (Nov 28–29, 2026)

**How the papers were checked:** web searches, the arXiv abstract and HTML pages, and publisher or repository metadata.
- **Abstract-level check:** this means the title, authors, venue and claimed contribution were checked, but the method details were not read in full. It applies to every paper below unless "full text read" is stated.
- **Earlier reviews:** the damping and Routh–Hurwitz review is in `damping_novelty_review.md`; the review of RL directions is in `rl_direction_review.md`.

## Papers verified

| # | Paper | Verified | What it already does |
|---|---|---|---|
| 1 | Ruggiero, Cacace, Sadeghian, Lippiello, "Impedance control of VToL UAVs with a momentum-based external generalized forces estimator", ICRA 2014, pp. 2093–2099. Journal extension: RAS 72 (2015) 139–151 | metadata + abstract | Momentum-based estimator of external forces **and torques** on a multirotor, without acceleration measurements; impedance and passivity control. **This is the observer behind our wind observer and our torque observer.** |
| 2 | Tomić, Ott, Haddadin, "External Wrench Estimation, Collision Detection, and Reflex Reaction for Flying Robots", IEEE T-RO 33(6) 2017, 1467–1482 | metadata + abstract | Model-based external wrench estimation from proprioception and the dynamics model; separates contact from wind. |
| 3 | Ye, Fan, Fan, Deng, Chen, Chen, Lyu, "FlyAware: Inertia-Aware Aerial Manipulation via Vision-Based Estimation and Post-Grasp Adaptation", arXiv 2601.22686, RA-L 2026 | abstract + HTML summary | **Closest to our mass-estimation work.** Before the grasp, it estimates object inertia from vision; after the grasp, it updates mass and inertia from onboard force sensing; it schedules gains on inertia and checks robustness with frequency-domain identification. |
| 4 | Online payload parameter estimation for a hexacopter with a 2-DOF arm, arXiv 1601.02204 | abstract | Online estimator from a parametrisation of the aerial-manipulator dynamics, with a passivity-based controller using the estimated mass. |
| 5 | Cooperative aerial manipulators, payload with arbitrary CoM (Sensors 2021, PMC8512681) | abstract | Sliding-mode momentum observer estimates payload mass and CoM from the external wrench. |
| 6 | Learned INDI for quadrotors with and without slung payloads, arXiv 2503.09441 | search summary | Neural models trained on flight data replace specialised sensors inside INDI. |
| 7 | Neural predictor for flight control with payload, arXiv 2410.15946 | search summary | Learns payload force and torque dynamics instead of the mass. |
| 8 | Physics-informed and residual inertial identification (KIT, Franka arm; arXiv 2606.09640, structure-preserving residuals for payload changes) | abstract | Joint inertial-parameter and residual-network identification on fixed-base arms. |
| 9 | Variable-bandwidth extended state observer for quadrotor attitude (IEEE TIE 2026, CSU Ohio repository) | abstract | Observer bandwidth that varies to trade noise against disturbance tracking. Not payload-driven. |
| 10 | Zhang, Tao, Cheng, Hovakimyan, Mueller, AdaptiveQuadBench, arXiv 2510.03471 | **full repository used** | The independent benchmark (reproduced). |
| 11 | Mellinger & Kumar, ICRA 2011; Faessler, Franchi, Scaramuzza, RA-L 2018; Smeur, Chu, de Croon, JGCD 2016; O'Connell et al. (Neural-Fly), Science Robotics 2022 | standard references, known | Flatness feed-forward; adaptive INDI; learned wind adaptation. |

## Novelty matrix

| Our component | Existing work | What ours does | What is actually different | What remains unproven | Appropriate claim |
|---|---|---|---|---|---|
| Momentum force (wind) observer + feed-forward | [1], [2], standard | Estimates and cancels wind force on an aerial manipulator | Nothing methodological | — | "We use a momentum-based force observer [1]." **Not novel.** |
| Torque disturbance observer (V5 candidate) | [1], [2] | Same estimator for torques, with gain min(K_free, c·ω_arm) | Scheduling the observer gain on a predicted arm mode, with the measured load | **The frequency model failed validation.** Delivery benefit not shown (stage 1 running). | No claim unless stage 1 passes, and even then only "an application of [1] with a load-dependent bandwidth". The schedule must not be called validated. |
| Inertia-scaled arm damping D = 2ζ√(K I(q, m̂)) | Textbook critical damping; standard stability analysis | Joint damping recomputed from the current pose and the weighed load | Application to an aerial manipulator's servos, and its transferability across six flight controllers | Factorial: small gains on development seeds (625 → 639 of 1200); test not run | "An application of standard critical damping; its benefit transfers across controllers (development)." **Formula not novel.** |
| Analytical weighing from arm-joint torques | Payload identification from joint torques is standard for fixed arms; [4], [5] for aerial | Weighing at 5.6 s from the encoders and torques | Little | — | Engineering contribution only. |
| **Rapid learned mass estimate from the grasp transient** (residual ridge, 50–100 ms) | [3] uses vision + force sensing after the grasp; [4], [5] use online observers; [6], [7] learn payload *forces*; [8] residual identification on fixed arms | A physics batch-LS estimate plus a ridge correction from 50–100 ms of onboard signals: 16–18 g vs 23–27 g (physics) offline at 100 ms; no prior needed; no force sensor | Speed (≤ 100 ms) and the physics-plus-learned-residual structure for an aerial manipulator's mass, with paired comparison to the conventional estimator | **The downstream benefit is negative.** Correct early mass knowledge (even the oracle) lowers delivery in V4. In-flight generalisation to offset parcels is poor (55 g in flight vs 17 g offline). | Provisional: "physics-informed residual learning estimates payload mass faster and more accurately than the conventional batch estimator in simulation." **Must not claim** that it improves delivery. |
| Payload-aware reach and CoM balancing | Standard CoM compensation in aerial manipulation | Arm pose chosen from the weighed mass; 4.5 cm balancing; path-aware fold | Application | Balancing gains are small and not significant; the zigzag's abrupt stop caused most losses | Report as a negative or neutral result, with the smooth-braking finding. |
| Payload-dependent acceleration limit | Standard rate / acceleration limiting | 0.40 g cap while carrying | Application | — | Not novel. |
| Complete-system result | Benchmarks [10]; aerial-manipulation systems [3]–[5] | V4 delivers 151 of 200 development missions vs L1 129 and INDI 122 (with our damping) | **The integration and its evaluation:** one controller tested on an independent quadrotor benchmark and on a pre-registered transport benchmark against six controllers, with complete-system and shared-component comparisons | Fresh-seed test not run; NMPC baseline being checked | The defensible capstone claim, if the test confirms it. |

## Claims for the capstone and for a future publication

**Supported (development data, honest scope):**
1. V4 delivers more parcels than five other controllers on our transport task, each with the same arm damping. To be confirmed on fresh seeds.
2. On an independent quadrotor benchmark, V4 is 6th of 9. The torque gap is diagnosed: no body-torque estimate.
3. On offline development data, physics-informed residual learning cuts rapid mass-estimation error against the conventional estimator at 50–300 ms, with or without a prior.

**Provisional:**
- Damping transferability: small gains, test not run.
- Smooth braking: removes most balancing losses (development).

**Must not be claimed:**
- Novelty of the momentum observer, the damping formula, the Routh–Hurwitz analysis, or flatness feed-forward.
- That better mass estimation improves delivery: development shows the opposite with V4's current mass-dependent handling.
- A validated payload-frequency model.
- Physical grasp slip: the simulator measures an acceleration threshold.
- Any top-two benchmark ranking unless measured on the test seed.

**Future publication angle, if the data support it:**
- How estimate timing and controller adaptation interact. A faster or more accurate payload estimate can harm transport when the controller's mass-dependent behaviour changes abruptly during the grasp transient.
- The fix would be rate-limited, uncertainty-aware adaptation. This is a concrete, testable question that the existing literature ([3]–[5]) does not appear to address. This is from abstract-level reading, so it needs a full-text check.

## Sources
- [Ruggiero et al. ICRA 2014 (researchr)](https://researchr.org/publication/RuggieroCSL14)
- [Ruggiero et al. RAS 2015 (TUM portal)](https://portal.fis.tum.de/en/publications/passivity-based-control-of-vtol-uavs-with-a-momentum-based-estima/)
- [Tomić, Ott, Haddadin T-RO 2017](https://sami-haddadin-et-al.github.io/webpage/project_manuscripts/tomicoh17/)
- [FlyAware, arXiv 2601.22686](https://arxiv.org/abs/2601.22686)
- [Aerial manipulator online parameter estimator, arXiv 1601.02204](https://arxiv.org/pdf/1601.02204)
- [Cooperative aerial manipulators, arbitrary CoM (PMC)](https://pmc.ncbi.nlm.nih.gov/articles/PMC8512681/)
- [Learned INDI with slung payloads, arXiv 2503.09441](https://arxiv.org/pdf/2503.09441)
- [Neural predictor for flight control with payload, arXiv 2410.15946](https://arxiv.org/abs/2410.15946v1)
- [Joint residual and inertial identification (KIT)](https://publikationen.bibliothek.kit.edu/1000147885/148937391)
- [Structure-preserving residuals for payload changes, arXiv 2606.09640](https://arxiv.org/pdf/2606.09640)
- [Variable-bandwidth ESO for quadrotor attitude (CSU)](https://engagedscholarship.csuohio.edu/encs_facpub/16)
<!-- Cups_Y1106 -->
