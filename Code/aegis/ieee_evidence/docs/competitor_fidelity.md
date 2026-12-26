# 8. Competitor implementation fidelity

**Central caveat.** Every MuJoCo competitor in Addenda J and K is **our own adapted implementation** of a published algorithm, written
for this robot and task. None of them is the authors' official code. They replace the *position/outer loop* of a shared robot stack;
the attitude loop, allocation, arm servo layer and part of the mission layer are ours and identical for all. Results therefore show that
AEGIS beats **our implementations** of these algorithms, embedded in our stack and tuned with an equal budget for our task. They do **not**
show that AEGIS beats the original published systems on their own platforms. AdaptiveQuadBench is the exception: there the competitors
are the benchmark's own implementations, unmodified, and the evaluated controller is the V4 flight-core port, never full AEGIS.

## 8.1 What every MuJoCo competitor shares (by construction)

| Layer | Shared by all configurations | Source |
|---|---|---|
| Plant | full MuJoCo model of body + articulated 4-joint arm (armature, friction, servo torque limits) + attached parcel; identical randomization, wind, sensors per matched mission | `real_sim.py`, `analytic_load.py` |
| Sensors / estimate | same noisy, 10 ms-old estimate; no privileged information | `real_sim.RealLoadEnv` |
| Attitude loop | our geometric SE(3) attitude controller with composite inertia J_c(q, m̂) and payload-aware tilt softening | `quadrotor_sim.SE3Controller`, `extra_wind_aware.WindAwareEnv` |
| Allocation | our yaw-last prioritized allocator | `real_sim.allocate` |
| Arm | weighing chain, payload-aware reach, inertia-scaled damping (ζ tuned per competitor), planned arm-momentum feed-forward | `armature_damping.py`, `extra_reach.py` |
| Mission layer | `BASE_PERT`: our wind-aware heading + heading integral (t_i 0.5 s); a carrying acceleration cap tuned per competitor (not for NMPC) | `experiments.BASE_PERT`, `specialised_dev.py` |
| Shared-component variant (+`prior03_w`) | additionally our 0.3 kg prior and carrying wrist | `experiments.TIMING_METHODS["prior03_w"]` |

What competitors do **not** get (complete system): our momentum-observer wind feed-forward, gust-adaptive attitude gains, V4's position
integral (except PID+I's own integral), and (unless +`prior03_w`) the 0.3 kg prior. Consequence: the comparison isolates the outer loop and
the parts of our mission layer that are not shared; it also means the competitors are **stronger than their published forms** in some
respects (they inherit our arm handling, heading logic and allocator) and **weaker** in others (no own attitude/rotational channel).

## 8.2 Per-competitor record

### L1 adaptive (complete system / + shared)
| Field | Value |
|---|---|
| Published algorithm | L1Quad: Wu, Cheng, Zhao, Gahlawat, Ackerman, Lakshmanan, Yang, Yu, Hovakimyan, IEEE T-CST 33(2):597–612, 2025, arXiv [2302.07208](https://arxiv.org/abs/2302.07208) (journal DOI not verified here); L1 law as in Hanover et al., RA-L 7(2):690–697, 2022, DOI [10.1109/LRA.2021.3131690](https://doi.org/10.1109/LRA.2021.3131690); theory: Hovakimyan & Cao, SIAM 2010, DOI 10.1137/1.9780898719376 |
| Code | independent reproduction (`Code/extra_l1.py`, `extra_wind_aware.py` mode `l1`) |
| Implemented law | predictor v̂′ = −g e_3 + (f/m) R e_3 + σ̂ − a(v̂ − v); piecewise-constant adaptation σ̂ = −a e^{−aT}/(1 − e^{−aT}) (v̂ − v); controller asked for a_d − C(s)σ̂, C(s) first-order low-pass (w_c) |
| Differences from publication | **translational channel only** (a rotational channel would fight our arm-momentum feed-forward); runs on our geometric attitude loop and allocator; uses the weighed mass in m |
| Arm dynamics | plant: yes; controller: CoM model (exact for the CoM) plus the shared composite-inertia attitude loop |
| Payload handling | weighing, reach, damping, wind-aware heading (shared); +`prior03_w` variant adds the prior |
| Tuning | a 2–40, w_c 4–50, ζ 0.5–2, cap 0.15–0.60 g → a 3.24, w_c 38.5, ζ 0.758, cap 0.415 g |
| Compute | median 0.44 ms per call (p99 0.76 ms), Python |
| Limitations | no rotational L1; no official-code validation |

### INDI (complete / + shared)
| Field | Value |
|---|---|
| Published algorithm | Smeur, de Croon, Chu, "Cascaded incremental nonlinear dynamic inversion for MAV disturbance rejection", Control Eng. Practice 73:79–90, 2018, DOI [10.1016/j.conengprac.2018.01.003](https://doi.org/10.1016/j.conengprac.2018.01.003); Tal & Karaman, IEEE T-CST 29(3), 2021, DOI 10.1109/TCST.2020.3001117; (attitude INDI: Smeur, Chu, de Croon, JGCD 39(3), 2016, DOI 10.2514/1.G001490) |
| Code | independent reproduction (`extra_wind_aware.py` mode `indi`) |
| Implemented law | outer-loop INDI: T = T_f + m(a_ref − a_f), with the accelerometer acceleration and the applied thrust low-passed by the same 2nd-order filter at f_c |
| Differences | **outer (translational) INDI only**; attitude by our geometric loop, not INDI; no rotor-speed feedback (thrust from the rotor-lag model) |
| Tuning | f_c 1.5–30 Hz, ζ, cap → f_c 5.60 Hz, ζ 0.993, cap 0.300 g |
| Compute | 0.44 ms median (p99 0.76 ms) |
| Limitations | the published cascaded INDI also uses incremental attitude control and measured angular acceleration; not reproduced |

### NMPC + DOB (complete / + shared; tracking setting in J)
| Field | Value |
|---|---|
| Published algorithm | design reference: Cheung et al., "Aerial Grasping with Soft Aerial Vehicle Using Disturbance Observer-Based Model Predictive Control", arXiv [2409.14115](https://arxiv.org/abs/2409.14115) (EKF disturbance observer); NMPC for MAVs: Kamel, Burri, Siegwart, IFAC-PapersOnLine 50(1):3463–3469, 2017, DOI [10.1016/j.ifacol.2017.08.849](https://doi.org/10.1016/j.ifacol.2017.08.849) |
| Code | independent adapted implementation (`Code/paper/nmpc_dob.py`, CasADi + IPOPT) |
| Implemented law | CoM model p″ = u − g e_3 + d̂/m (d̂ from **our momentum observer**, not an EKF); horizon 15 × 0.05 s (0.75 s), multiple shooting; cost w_pos‖p − p_ref‖² + w_vel‖v − v_ref‖² + w_acc‖u − u_ff‖², w_vel = 2√w_pos, terminal 5×; limits ‖u‖ ≤ 0.95·4F_max/m, tilt ≤ 50°, u_z ≥ 0; re-solved at 50 Hz, warm-started; first u handed to our attitude loop |
| Differences | translational NMPC only (not full-state/attitude NMPC); momentum observer instead of EKF; no soft-vehicle model; no own cap (cap hook does not act) |
| Diagnostics | every solve converged (~5 iterations, none at the cap); the frozen setting under-tracked under the 1 m rule (3/16 delivered) vs tracking setting 11/16 → J used a "tracking" setting; K used the specialised tuning (`Plots/benchmark/nmpc_diagnostic.md`) |
| Tuning | w_pos 1–100, w_acc 0.01–1, k_dob 0.5–8, ζ → w_pos 12.62, w_acc 0.599, k_dob 5.25, ζ 1.21 |
| Compute | 0.82–0.89 ms median, **p99 ≈ 5 ms** (exceeds the 2 ms step at the tail; solved every 20 ms) |
| Limitations | strongest competitor; in J's broader conditions with shared mass handling it was not beaten (−0.6 pp [−5.9, +4.6]) |

### Neural-Fly (complete / + shared)
| Field | Value |
|---|---|
| Published algorithm | O'Connell, Shi, Shi, Azizzadenesheli, Anandkumar, Yue, Chung, "Neural-Fly enables rapid learning for agile flight in strong winds", Science Robotics 7(66):eabm6597, 2022, DOI [10.1126/scirobotics.abm6597](https://doi.org/10.1126/scirobotics.abm6597) |
| Code | independent reproduction (`Code/neural_fly.py`), not the authors' code |
| Implemented method | residual force f ≈ φ(x)ᵀa; φ learned offline by DAIML (adversarial meta-learning, 0.5 s windows = wind conditions, α 0.1, ‖a*‖ ≤ γ = 10), spectrally normalised MLP n→50→60→50→3 (+constant, h = 4), Adam 5e-4, batch 16; online composite adaptation with Kalman-like gain (Q, R, λ, k_s); y = m(R f_acc) − T R e_3, inputs low-passed at 5 Hz |
| Differences | inputs extended beyond the paper's 11 (velocity, quaternion, 4 thrusts) with 4 arm joint angles and speeds, measured load and body rates; trained in **our** simulator and wind model (in-distribution: an advantage) on seeds 400–415, 5 wind domains (×0.5–×2.5), 0.1–0.5 kg; adaptation acts at the same place as L1 and our observer; our attitude loop |
| Tuning | Q, k_s, R, λ, ζ, cap → Q 2.19, k_s 0.332, R 0.941, λ 0.0088, ζ 1.016, cap 0.366 g |
| Compute | 0.46 ms median (p99 0.81 ms) |
| Limitations | published hyperparameters and training scale not re-verified against the paper; no real-flight data |

### PID with integral action (PID + I)
| Field | Value |
|---|---|
| Published reference | a "well-tuned high-integral PID" motivated by a 2026 benchmark cited in our code as arXiv 2607.21626 — **citation not verified** |
| Implemented law | −k_i∫e_pos added to the commanded acceleration, anti-windup clip a_max; payload-aware flight base |
| Tuning | k_i 0.1–10, a_max 2–10 m/s², ζ, cap → k_i 0.221, a_max 3.27, ζ 1.205, cap 0.583 g |
| Compute | 0.44 ms median |

## 8.3 AdaptiveQuadBench (third-party benchmark)

| Field | Value |
|---|---|
| Benchmark | Zhang, Tao, Cheng, Hovakimyan, Mueller, "A Simulation Evaluation Suite for Robust Adaptive Quadcopter Control", arXiv [2510.03471](https://arxiv.org/abs/2510.03471); RotorPy (Folk, Paulos, Kumar, arXiv 2306.04485) |
| Code | official repository, commit `d4c2738`, RotorPy fork `07e6e2c`, **unmodified**; MPC and L1-MPC run in WSL with acados v0.6.1 (a file lock serialises solver builds; computations unchanged) |
| Competitors (benchmark's own implementations) | geometric (geo), geometric adaptive (geo-a), L1 geometric (l1geo), adaptive INDI (indi-a), Extreme Adaptation (xadap; Zhang et al., ICRA 2023, arXiv [2209.09232](https://arxiv.org/abs/2209.09232); IEEE DOI not verified), MPC, L1-MPC (Hanover et al. RA-L 2022) |
| Reproduction check | Table II of the paper reproduced: l1geo, indi-a, xadap, MPC, L1-MPC match in position; geo/geo-a ~1 σ better (repository quadrotor 0.826 vs 0.75 kg) |
| Our entry | `ours_v4` = **canonical V4 flight core only** (SE(3) control, momentum observer, gust-adaptive gains, heading integral, position integral), ported to RotorPy's 0.826 kg quadrotor at 100 Hz, **no arm, no parcel, no reach, no weighing, no damping, no prior, no wind-aware heading, plain inverse allocation** (`Code/paper/aqb_ours.py`), no tuning |
| AEGIS | **not evaluated.** The heading governor acts on the wind-aware heading target, which does not exist in the port; AEGIS on AQB would be identical to the V4 port. |
| Result | 6th of 9 on both seeds (mean rank 5.19 seed 42; 5.29 seed 2026) |

<!-- Cups_Y1106 -->
