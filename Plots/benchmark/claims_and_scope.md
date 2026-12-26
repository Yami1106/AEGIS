# What we can claim, and what each number means

Every number below says what was flown, where, and against what. If a number is quoted without its scope, it is not defensible.

## Claims we can defend

| # | Claim | Number | Scope (say this with the number) | Source |
|---|---|---|---|---|
| 1 | With heavy parcels in strong gusts, ours finishes more missions than every other method we tested | **87 %** vs NMPC + DOB 75 %, L1 52 %, INDI 51 %, PID + I 45 %, Neural-Fly 40 % | Our MuJoCo simulator, our pick-up-and-carry task, 0.3-0.5 kg parcels, wind x2. 120 flights per method on fresh seeds 500-519, flown once after freezing all settings. Pre-registered (H1). McNemar p <= 0.0013 against every method. "Finished" = no crash, never more than 5 m from the path, no floor contact | Plots/paper/results.md, PREREGISTRATION.md |
| 2 | In normal wind the gap is smaller but still there | **99 %** vs 80-93 % | Same task, heavy parcels, wind x1, same seeds | Plots/paper/results.md |
| 3 | Ours tracks the path more closely in that task | 13.7 cm vs 22.5-100.7 cm (median) | Paired flights that both methods finished; Wilcoxon p = 6e-10 | Plots/paper/results.md |
| 4 | Across 15 general tasks with an unknown parcel in our simulator, ours completes the most flights | **84 %** vs 66-73 % (L1 73 %) | Our simulator, 7 parcel task-configurations x 30 scenarios, 1 m rule. Not pre-registered as a hypothesis (benchmark report) | Plots/benchmark/general_benchmark_mujoco.md |
| 5 | Both parts of our method matter | Plain geometric 35 % -> + our payload layers 69 % -> + our wind handling 84 % | Same benchmark, unknown parcel | same |
| 6 | The general-flight fixes work without costing deliveries | No-parcel tracking 22.4 -> 3.8 cm; agile circle 0 -> 57 of 60; delivery 71.8 -> 70.2 % (within the 5-point margin) | Fresh seeds 22000-22029 and 1200-1219, pre-registered (Addendum F) | Plots/benchmark/addendum_f_test.md |
| 7 | Our force (wind) rejection carries over to an independent simulator | Lowest error under wind and external force on random and hover paths, against all 7 published controllers including MPC and L1-MPC; holds 1 m under 4 N of push (next best 3 N); largest delay margin with plain geometric (0.06 s; MPC, L1-MPC and Extreme Adaptation 0) | AdaptiveQuadBench (third-party, RotorPy quadrotor), arm features off, no tuning | Plots/benchmark/independent_benchmark_aqb.md |

## Results that limit the claims (say these before you are asked)

| Limitation | Number | Source |
|---|---|---|
| On parcels actually delivered (finished and not slipped), we are level with the best baselines, not ahead | Seeds 500-519: 55 % ours vs 60 % NMPC. Addendum D (fresh seeds 900-919, every method given the same 0.25 g cap and heading): delivered 74 % ours vs 71 % NMPC, 70 % L1, 71 % INDI, pre-registered H9 **not significant** for these three (p = 0.66); finished 100 % vs 84-91 % (significant) | Plots/paper/results.md, Plots/paper/improvements.md |
| The gap in claim 1 depends on the failure rule: without the floor rule, the baselines finish 92-100 % | 98 % ours vs 91-100 % | Plots/paper/results.md |
| Every baseline in our simulator is our own implementation, and the stronger ones share our payload layers | - | general_benchmark_mujoco.md, notes |
| Without a parcel, in our simulator, PID + I tracked better than the original controller (fixed in V4) | 18 vs 29 cm | general_benchmark_mujoco.md |
| On the independent benchmark, ours is 6th of 9 overall (with MPC and L1-MPC added) | Mean rank 5.2 (INDI 2.2, MPC 3.9, L1-MPC 3.9, L1 4.2, Extreme Adaptation 4.4; geometric adaptive 7.1, geometric 7.8) | independent_benchmark_aqb.md |
| Ours is weak against torque disturbances (uneven motors, off-centre payload, external torque) and wrong model parameters | Beyond 1 m in 6-38 of 100 trials per cell, vs 0-1 for INDI, MPC, L1, Extreme Adaptation | independent_benchmark_aqb.md |
| A torque disturbance observer (V5) fixed most of the torque weakness on the independent benchmark but cost parcel deliveries in our task at every setting tried, so it was not adopted (negative result) | Development seeds: independent-benchmark median error 0.129 -> 0.062-0.119 m; deliveries 290 -> 226-284 of 400 | Plots/benchmark/addendum_h_dev.md, PREREGISTRATION.md (Addenda H, H2) |
| Everything is in simulation | - | - |

## Older numbers to retire (do not quote)

| Number | Why not | Use instead |
|---|---|---|
| "Heavy parcels in strong wind: 83 % vs tuned L1 and INDI 53 %" (Plots/armature_damping.md, commit d8db8f2) | Only 30 test flights per method (95 % intervals about 65-94 % vs 34-72 %); the baselines did not get the arm damping that ours had, so it is not like-for-like; in the same table ours with damping sized for the empty gripper scored 87 %, so the "payload-aware" sizing was not what helped | Claim 1: the pre-registered study, 120 flights per method, every baseline with the same arm damping, fresh seeds: 87 % vs 40-75 %. Full audit (numbers reproduced bit for bit; effect of each correction): Plots/benchmark/audit_83_percent.md |
| "73 % vs 50-55 %" (Proof_Against_State_of_the_Art.pptx) | 120 development flights (seeds used while tuning); the same deck's test figure, 73 % [56-86] vs 40-53 %, has a small test set with wide intervals | Claim 1 (larger, pre-registered, later version of the same comparison) |

## Sentences to avoid

- "Ours beats the state of the art by 20 %." Say instead: "In our pick-up-and-carry task with heavy parcels in strong gusts, ours finished 87 % of missions against 40-75 % for five published methods we re-implemented and tuned with the same budget (pre-registered, fresh seeds)."
- "Ours is better than the state of the art." Say instead: "Ours is the strongest of the methods we tested on unknown-payload aerial manipulation; as a general quadrotor controller it ranks 6th of 9 on an independent benchmark, strong against forces and weak against torques."
