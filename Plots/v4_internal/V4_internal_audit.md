# V4 internal audit: architecture, equations, execution order, findings

Branch `experimental/v4-internal-improvements`, cut from frozen V4 `a5c377de71d827a7b529168e3c6be208de02d012` (paper-validation).
Frozen V4 code paths are unchanged. Every change in this study is a default-off hook (`Code/paper/v4i_hooks.py`, enabled only by the
pert keys `v4i_pre` / `v4i`). Development seeds only: diagnostics on 305-309 and calm-hover probes, evaluation on 310-314.

Status labels used below:
- **CONFIRMED**: verified in code and measured in flights.
- **HYPOTHESIS**: not established.
- **EXISTING**: a feature V4 already has (never presented as new).

## 0. Exact reference (Phase 0)

| Item | Value (runtime, `v4_manifest.json`) |
|---|---|
| V4 definition | method `ours` (harness `_ours` -> `ArmDampEnv`, variant `damp`), `config.json` `settings.ours`, `experiments.V4_PERT` + handling `prior03_w` |
| `V4_PERT` | `wind_heading`, `yaw_ti 0.5`, `acc_cap 0.40 g`, `att_wn 8.8835`, `cmd_tau 0`, `pos_ki 4`, `cap_task` |
| `prior03_w` | probe 0, adapt_mass False, adapt_model False, wrist 0.6 rad, prior 0.3 kg |
| Class chain | ArmDampEnv > WindAwareEnv > PayloadAwareEnv > ReachEnv > CalibLoadEnv > RealLoadEnv > LoadEnv > AMEnv |
| Control / physics rate | 500 Hz (dt 2 ms), one controller call per physics step |
| State estimate | 10 ms old (est_buffer of 6) |
| Mocap | 100 Hz |
| Mass estimator | 10 Hz |
| Arm damping ratio zeta | 0.8007 (shoulder / elbow / wrist; the arm-yaw joint is left at D = 0.15) |
| Observer gain k_obs | 2.8827 /s, clipped at 0.5 m g |
| Gust rule | wn_gust 8.8835, gust_full 0.0324; after the grasp `_att_stiffness` moves wn between wn_p and 8.8835 with the gust level, clipped 4-12 rad/s |
| Acceleration cap | 0.40 g on the horizontal total command, only while a parcel is carried (t >= 5 s and m_hat > 0.05 kg) |
| Position integral | k_i 4 /s^3; \|a_I\| <= 0.30 g; frozen while the cap limits or \|e\| >= 0.5 m |
| Heading | wind-aware heading (CoM offset into the 1 s low-passed observer force when it exceeds 6 % of the weight, rate <= 45 deg/s) + heading integral t_i 0.5 s, \|I\| <= 0.5 rad s |
| Mass handover | none in the observer; prior 0.3 kg from the grasp (5.0 s) to 5.6 s, then the joint-torque weighing at 10 Hz |
| Posture filter | `PostureMotion.W = 8.0` rad/s, critically damped; its docstring still says 4 rad/s (stale comment, not a runtime error) |
| Thrust calibration | `kT_hat` (e.g. 1.021) is computed but not used by any control path |
| Feed-forward | Omega_d / Omega_d_dot are never passed to the geometric controller |

**Configurations kept apart** (never assumed equivalent):
- **original V4:** `ours` without `V4_PERT`.
- **`ours_deployed`:** `DEPLOYED` = wind heading, yaw_ti, a cap at all times, att_wn.
- **`ours_deployed+ki4+task`:** `V4_PERT`.
- **V4 with the 300 g prior:** `V4_PERT` + `prior03_w`. This is the frozen submission configuration used here.
- **V4 in the payload-handling wrappers:** `payload_handling.attach`, which wraps the posture (ArmSchedule), set_m_hat, physics_step, the estimator update, and the controller via a monitor-only torque observer.
- **AdaptiveQuadBench port (`aqb_ours.py`):** no arm, no reach/weighing/damping/heading. Its allocation is a plain inverse plus per-motor speed clipping (see section 6).

**Reproduction.** Stored V4 flights (V4-P study `v4p/phase1`, `handling_eval prior03_w`) do **not** reproduce bit for bit in the
only interpreter on this machine that has MuJoCo + scipy (`genesis_env`: Python 3.10.8, numpy 2.1.2, MuJoCo 3.3.5).
- The logs differ by about 1e-5 from the first logged step, and the difference grows chaotically.
- The interpreter that produced the stored files is not recorded.
- Within `genesis_env` flights are deterministic: in-process == `run_jobs` worker.
- This study's instrumentation and its heading-integral replica are bitwise identical to plain V4 (`v4_repro.json`, sanity flights).
- Outcome level: V4 re-flown here delivers 71 of 120 Stage A payload missions vs 75 stored (3 / 7 discordant, McNemar p 0.34).

Consequence: about 10 of 120 missions flip on floating-point differences alone. Every paired comparison below re-flies its V4 arm
in the same environment (`v4i/fail` = instrumented V4, bitwise equal to plain V4).

**Update (amendment 2).** The archive interpreter is `C:\Users\Yami\.venvs\aerial-contact\Scripts\python.exe` (Python 3.14.6, MuJoCo
3.16.0, identified by the W1 session).
- From this branch, with and without instrumentation, it reproduces stored complete V4 (`v4p/phase1`) and W1's `V4_PERT` arm **bit
  for bit** (9 / 9 flights, `v4_repro_aerial_contact.json`).
- It also reproduces all 120 stored complete-V4 Stage A outcomes (75 / 120).

Phase 0 bit-for-bit reproduction is therefore satisfied in the canonical interpreter. The genesis_env results are a second, internally
paired replication.

## 1. Execution order of one control step (Phase 1, from the code, not the comments)

```
fly loop -> env.physics_step  [instance wrappers, outermost first]
  handling.physics_step (payload_handling.attach): prior enforcement in [5.0, 5.6); at t >= t_id = 5.6: hold released, wrist +0.6 rad
                                                   (cosine, 0.35 s)
  WindAwareEnv.physics_step -> PayloadAwareEnv -> ReachEnv -> RealLoadEnv.physics_step:
    1  schedule -> m_true; _apply_load (plant)
    2  st = est_buffer[0]                    (estimated state, 10 ms old: KF position / velocity, IMU attitude, gyro, filtered encoders)
    3  env.controller(st, t)                 [instance chain, outermost first]
         TorqueMonitor (handling; monitor only) -> yaw_ti (heading integral on the UNCLIPPED Mz)
         -> wind_heading.controller (psi_cmd from the observer force of the PREVIOUS step)
         -> ArmDampEnv.controller (servo KD from M_full of the PREVIOUS step) -> WindAwareEnv.controller (WN_ATT from ctrl.J of the
            PREVIOUS step and the current m_total) -> PayloadAwareEnv.controller (inactive: gains False) -> RealLoadEnv.controller:
              x, v   = CoM and CoM velocity of the nominal model (m_hat in the hand) at st
              M_full = nominal mass matrix at st; q_d, qd_d = arm_reference(t) (PostureMotion integrated to t; ArmSchedule adds wrist / yaw)
              r_c, J_c (about the CoM, body frame); k_x, k_v (m wn_x^2, 2 zeta_x m wn_x); k_R, k_Om (diag J_c wn^2, 2 zeta_R diag J_c wn)
              ctrl.compute chain: wind_heading (b1d) -> att_stiffness (k_R, k_Om rescaled) -> acc_cap (Fh of the PREVIOUS step; cap;
                position integral) -> WindAware.compute (_observe: updates Fh with f_hat_rotor, v, R) -> _se3_record -> SE3Controller
              M += r_c x (0, 0, f)
              J_plan, H_arm = _planned(st, q_d, qd_d);  M += (J_plan - J_prev)/dt Omega + R^T (H_arm - H_prev)/dt
              tau = K (q_d - q_s) + D (qd_d - qd_s) + arm_weight      (servo reading: current encoder, 20 Hz filtered speed)
    4  allocate(f, M): roll / pitch first (collective shifted if needed), yaw with the remaining room; rotor lag (true tau_m, gains)
    5  servo torque limit (3 N m falling to 0 at 10 rad/s); wind gusts and drag; mj_step
    6  sensors; _estimate: KF, encoder filter, servo reading, weighing update (handling identifier); est_buffer push;
       every 50 steps: Bayesian estimates, kT fit, set_m_hat(weighing)  -> J_prev = H_prev = None if m_hat changed
  ReachEnv: arm goal = phi_max(M_DESIGN) in [5.0, 5.6) else phi_max(m_hat) (ArmSchedule holds phi_max(0.5) until 5.6 s)
  PayloadAwareEnv: safe grasp goal before 5.0 s;  WindAwareEnv: gripper acceleration (second difference over 10 ms) every 5 steps
```

## 2. Control equations (frames, signs, units)

World frame z-up; body frame b; R maps body to world; Omega in body frame (MuJoCo free joint).

**Position loop (CoM):** A = -k_x e_x - k_v e_v + m g e3 + m a_cmd.
- k_x = m wn_x^2, k_v = 2 zeta_x m wn_x, with wn_x 2.2 rad/s, zeta_x 0.9, m = m_robot + m_hat.
- Thrust f = A . R e3 (N); b3_d = A/|A|.
- b1_d = (cos psi_cmd, sin psi_cmd, 0) from the wind-aware heading.

**Command chain** (`acc_cap`), per unit mass:
- tot = a_d - Fh/m - (k_x e_x + k_v e_v)/m - k_i I_xy;
- if |tot_xy| > a_lim then tot_xy <- a_lim tot_xy/|tot_xy|;
- a_cmd = tot + (k_x e_x + k_v e_v)/m.
- The cap therefore limits path + feed-forward + feedback + integral, horizontally, on the final command. Nothing later undoes it
  (CONFIRMED: `att_stiffness` and `wind_heading` sit outside it and change only gains / b1_d).

**Momentum (wind) observer:**
- Fh = k_obs (m v - p0 - integral(R e3 f_hat_rotor - m g e3 + Fh) dt).
- f_hat_rotor: the commanded rotor thrusts through the nominal 35 ms lag (never measured).
- \|Fh\| <= 0.5 m g. p0 is shifted on a mass step so p - p0 is continuous.

**Attitude:**
- e_R = 1/2 vee(R_d^T R - R^T R_d), e_Om = Omega (Omega_d = 0).
- M = -k_R e_R - k_Om e_Om + Omega x J_c Omega.
- k_R = diag(J_c) wn^2, k_Om = 2 zeta_R diag(J_c) wn, wn = WN_ATT (1, 1, 0.3), zeta_R 0.8.
- The gains use the current composite inertia about the CoM (EXISTING; CONFIRMED current, diagonal only).

**Gust schedule:**
- wn_p = clip(10 sqrt((m/J_yy)/(m/J_yy)_0), 5, 10).
- gust = clip(sqrt(g2)/(0.0324 m g), 0, 1), with g2 the 2 s mean of \|Fh_xy\|^2.
- After the grasp: wn = clip(wn_p + (8.8835 - wn_p) gust, 4, 12).

**Thrust offset:** M += r_c x (0, 0, f), with r_c = R^T (x_CoM - x_body) at st (body frame).

**Arm momentum feed-forward (EXISTING):** M += (J_plan,k - J_plan,k-1)/dt Omega + R_k^T (H_k - H_k-1)/dt.
- H = arm angular momentum about the CoM (world, `subtree_angmom`), with the base velocity zeroed, at the PLANNED q_d, qd_d and the
  estimated attitude R_k.
- J_plan = inertia about the CoM at q_d (body frame).
- Reset (no feed-forward for one step) whenever m_hat changes.

**Heading integral:** M_z -= (k_R,z / t_i) I, with I = clip(I + e_psi dt, ±0.5) and e_psi = psi - psi_cmd. It sees the unclipped request.

**Allocation (`real_sim.allocate`):**
- Rotor thrusts for (f, M_x, M_y) first; if any rotor leaves [0, 10] N, all are shifted, then clipped.
- Yaw then gets the remaining room: \|M_z\| <= 0.32 N m at best.

**Servo:**
- tau_j = K_j (q_d - q_s) + D_j (qd_d - qd_s) + g_j(q; m_hat), with K = (6, 6, 3, 1) N m/rad.
- D_j = max(D_j0, 2 zeta sqrt(K_j I_j(m_hat))) for the shoulder, elbow and wrist (EXISTING payload-aware damping); arm yaw D = 0.15.
- Plant: dry friction 0.04 N m, viscous 0.02, torque-speed limit, armature 0.005 kg m^2.

**Measured, estimated, commanded, plant-only:**
- **Measured:** IMU attitude (0.5 deg white + 0.3 deg bias), gyro, accelerometer, encoders, mocap (100 Hz), joint-torque reading.
- **Estimated:** CoM position / velocity (KF), m_hat (calibrated joint-torque weighing), Fh (observer), kT_hat (unused).
- **Commanded / modelled:** f_hat_rotor, q_d, qd_d, H_plan.
- **Plant-only (never read by the controller):** rotor gains and lags, yaw-drag error, link masses, friction, wind, true mass.

**Previous-cycle values used** (CONFIRMED by tracing; all one step = 2 ms old):
- ArmDampEnv: M_full.
- WindAwareEnv: ctrl.J for the gust ratio. It is overwritten after the grasp by `_att_stiffness`, which uses the current J.
- acc_cap: Fh.
- wind_heading: Fh.
- WindAwareEnv: g2.

## 3. Findings

### 3.1 CONFIRMED defect: the momentum feed-forward differentiates a noisy attitude estimate (Phase 2)

R_k^T (H_k - H_k-1)/dt with H = R_k h computed at each step's estimated attitude equals (h_k - h_k-1)/dt + (I - R_k^T R_k-1) h_k-1/dt.
- The second term is the transport term Omega x h. Here it is evaluated with the attitude-estimate difference, whose 0.5 deg white noise
  per sample gives an equivalent "rate" of about 6 rad/s RMS per axis, instead of the gyro (0.02 rad/s).
- Measured on Stage A V4 flights, 0.5 kg, nominal (\|h\| about 0.011 N m s):

| Axis | Applied | Smooth ideal |
|---|---|---|
| Roll | 0.070 N m RMS | 0.015 |
| Pitch | 0.037 | 0.037 |
| Yaw | 0.069 | 0.0035 |

- So 80-95 % of the roll / yaw feed-forward is noise. The yaw noise is 32 % of the yaw-request variance, against a yaw authority of 0.32 N m.
- Fix: the same physics in the body frame, (h_k - h_k-1)/dt + Omega_gyro x h_k (`v4i_hooks._attach_body_frame`, candidate M1).
- Diagnostic effect (seeds 305-309, 60 paired missions):
  - yaw clipping 18.7 -> 9.5 % of steps;
  - yaw-command high-frequency noise 0.053 -> 0.003 N m;
  - roll 0.061 -> 0.029 N m;
  - heading-integral-at-clamp 9.7 -> 6.3 %;
  - heading error 23.5 -> 22.2 deg RMS;
  - delivered 47 -> 46.
- Class: bug fix (implementation of an existing formulation).

### 3.2 Planned vs realised arm momentum (Phase 2): the planned source is the right one; keep it

From seeds 305-309, instrumented: planned / estimated / true arm momentum, carrying phase and the 5.55-7 s reach transition.

**Arm tracking:**
- Shoulder lags the plan by 10-27 ms (gain 0.99-1.03).
- Elbow lags by 43-62 ms (gain 0.88-0.97).
- Wrist (K 1 N m/rad) lags by 117-119 ms at gain 0.60-0.63.

**Momentum, pitch axis:** the realised momentum varies much more than planned (planned / true std 0.74, 0.54, 0.39 for 0.1, 0.3,
0.5 kg). The excess is uncommanded swing driven by the body, which a feed-forward cannot and should not anticipate.

**Reach transition (0.1 kg):** the planned feed-forward delivers 65 % of the true reaction peak, about 18 ms early. It halves the
pitch reaction error (0.106 vs 0.20 N m RMS with the term off). Carrying phase: 0.038 vs 0.042.

**Causal comparison** (60 paired missions, body-frame derivative for all sources so they compare on equal terms):

| Source | Delivered (V4 47) | Light parcels |
|---|---|---|
| Body-frame planned (M1) | 46 | 14 / 15 |
| Off | 43 | 11 / 15 (all four losses light) |
| Servo-response prediction | 45 | 13 / 15 |
| Filtered estimate + first-order lead (66 ms) | unstable: every flight crashed (archived, invalid) | |
| Filtered estimate, no lead | see results | |

- With the lead, the feed-forward of measured arm motion closes a loop through the arm-body reaction.
- Conclusion: the planned compensation is accurate enough and helpful. Compensating too early is not the issue (18 ms lead vs a
  35 ms rotor lag); the size is under 1 because of uncommanded swing. Hypothesis closed except for the frame defect (3.1).
- Transport term: present (correctly) only through the noisy attitude difference, fixed by 3.1. The geometric controller's gyroscopic
  term Omega x J Omega covers the rigid body only. The arm's Omega x h is the term in 3.1. Reference point: both H and J are about
  the nominal CoM (consistent).

**Mass-update resets:** the feed-forward is dropped for one step at each m_hat change, 6.8-8.3 times per second (the 10 Hz
estimator). The effect is negligible (2 ms each).

### 3.3 The "coupled 4.5-5 rad/s oscillation" is mainly forced, not a lightly damped V4 mode (Phase 3)

**Hover pulse probes** (calm, carrying pose, deterministic no-pulse twin subtracted; `phase3_probe.json`):
- Pitch with a parcel: the response is overdamped. Prony finds no oscillatory mode in 0.05-2.5 s.
- Pitch empty: 6.7 rad/s, zeta 0.78. No pitch mode near 4.5-5 rad/s at any load.

**Missions** (seeds 305-309):
- The three mission wiggle tones (0.5 / 0.6 / 0.7 Hz = 3.14 / 3.77 / 4.40 rad/s) explain 35-47 % of the 3.5-6 rad/s pitch-rate band
  variance and 55-62 % of the roll-rate band.
- The high-resolution spectral peaks scatter over 3-7 rad/s.
- The default Welch bins (1.53 rad/s) cannot separate 4.40 from 4.6. The reported 4.5-5 rad/s band is the forced response to the
  mission's own arm wiggle, plus broadband gust response through the attitude command.
- This is consistent with W1's "locked to V4's own attitude moment command": the command is what reacts to those inputs.

**New finding (CONFIRMED):** a lightly damped roll / body-yaw / arm-yaw mode.
- 18 rad/s (empty) to 27-42 rad/s (parcel), zeta 0.13-0.29.
- Carried by the arm-yaw joint, at the same frequency in q1, roll rate and yaw rate.
- The payload-aware damping excludes that joint by design ("yaw unchanged").
- Raising the attitude bandwidth x1.4 drives it to zeta ≈ 0.01 (near instability). It limits attitude bandwidth.

**Interventions** (one at a time):
- Momentum feed-forward off / prediction / body frame: no change in hover pulse damping.
- Undelayed estimate: pitch 5.8 rad/s, zeta 0.55 (light).
- Arm stiffness x4: roll mode zeta 0.17.
- No wind feed-forward, no position integral: unchanged.
- wn x0.7: slower.
- Faster rotors: the x0.03 run is invalid (explicit-Euler rotor lag unstable at dt/tau 1.9; archived); re-flown at x0.1.

### 3.4 CONFIRMED inconsistency: weight counted twice at the weighing step (Phase 9)

- From the grasp (5.0 s) the controller assumes 0.3 kg, and the observer absorbs (m_true - 0.3) g as an external force: Fh_z ≈ -2.4 N
  (0.5 kg) or +1.6 N (0.1 kg) at 5.6 s.
- When the weighing replaces the prior (about 5.7 s), the thrust model changes by dm g while the observer still holds it. The thrust
  overshoots by about 2 N and decays over about 0.5-1 s (vertical hand transient 0.10-0.18 g).
- `harness._mass_handover` exists but is not in V4. It was rejected before the prior rule existed, and it would also hand over the
  grasp-instant prior step, which would cancel the prior.
- Candidate M2 hands over only estimate-driven steps, not the grasp instant. Diagnostic (60 missions): thrust deviation at the weighing
  2.04 -> 0.94 N; hand vertical acceleration 0.151 -> 0.141 g; delivered 47 -> 46.
- Class: consistency fix of an existing component.

### 3.5 Heading (Phase 11)

- Heading is V4's weakest internal loop with a parcel.
  - In failed 0.5 kg missions the heading drifts 90-180 deg.
  - Yaw rates reach ±3 rad/s; the yaw request is clipped in 31 % of steps (10 % in delivered missions, 5.8-8 s).
  - The heading integral sits at its clamp in 56 % of steps (19 % when delivered).
- The integral (at most k_R,z = 0.10 N m, a third of the yaw authority) integrates while the allocator cannot deliver the yaw moment
  (CONFIRMED: the hook sees the unclipped request, as W1 noted). The wind-heading threshold logic itself showed no chatter in the
  inspected flights (psi_cmd ramps at its rate limit).
- Candidate M3a: conditional integration (no integration toward a clipped request).
- Candidate M3b: the existing inertia-scaled damping applied to the arm-yaw joint.

### 3.6 Execution order and state consistency (Phase 7): verified, no fix needed

| # | Concern | Verdict |
|---|---|---|
| 1 | ArmDampEnv uses the previous M_full | CONFIRMED, one step; inertia changes slowly; negligible |
| 2 | WindAware ratio uses the old J | CONFIRMED for one step at a mass change; after the grasp `_att_stiffness` recomputes with the current J; no effect |
| 3 | acc_cap reads the previous Fh | CONFIRMED, 2 ms with k_obs 2.9 /s: 0.6 % of a step change; negligible |
| 4 | `_latency` predicted attitude | not active in V4 (no latency key) |
| 5 | set_m_hat resets J_prev / H_prev | CONFIRMED: one dropped feed-forward step per change, about 8 /s; negligible (a continuity hook exists, `hold_m`, not needed) |
| 6 | Nominal thrust vs momentum-balance attitude | the observer uses the same estimated R and f_hat_rotor as the command; consistent |
| 7 | Stateful reference generators | PostureMotion integrates to t once per controller call; `arm_reference` is called once per step (verified: no extra calls in the V4 chain; `_diag_log` would call it again but is not in V4) |

### 3.7 Thrust calibration (Phase 8)

- `kT_hat` (calibrated real/commanded thrust ratio over the empty first 3 s) feeds only the Bayesian estimate. No control path uses it.
- A common thrust gain error acts like a mass error. V4's observer absorbs it as a steady vertical force (Fh_z -0.8 to +0.2 N before the
  grasp in the logs).
- Using kT_hat in f_hat_rotor would remove that offset, but it must then be used in the observer and the thrust model together, or it
  double-counts. A scalar cannot fix per-rotor imbalance.
- Expected value: small (the mean gain error is about 2.5 %). Not pursued (no verified failure mechanism).

### 3.8 Acceleration budget (Phase 6)

- The payload-point decomposition a = a_body + R(alpha x r + omega x (omega x r) + 2 omega x r' + r'') reproduces the scoring signal
  within 0.24-0.47 m/s^2 RMS of a 1.7-2.3 m/s^2 signal (finite-difference error).
- The body rotational term and the arm-relative term are each 2-4 m/s^2 RMS but largely cancel: the soft arm is a partial isolator.
- At moments above 0.4 g the body's own translation is the largest share (39-49 %), then arm-relative motion (11-37 %) and
  alpha x r (10-25 %); vertical share 17-38 %.
- The cap limits the commanded horizontal acceleration only. It is inactive before the grasp and active from 5.0 s with the 0.3 kg prior.
  It includes the wind feed-forward and acts on the final command.
- A payload-point budget would have to cover rotation and arm motion it cannot command. Given 3.3 and the cancellation, not pursued.

### 3.9 Attitude feed-forward (Phase 4)

- Omega_d = 0 in V4 and in the AQB port.
- Implemented from the final desired attitude (inside the geometric controller, after wind feed-forward, cap, integral and heading),
  second-order SO(3) filter at 5 Hz, bounded at 1.5 rad/s and 10 rad/s^2 (`_attach_ff`).
- **Harmful as implemented: 1 of 60 delivered vs V4 47** (seeds 305-309).
  - The final desired attitude's filtered rate is 0.45-0.77 rad/s RMS: estimate noise in A and cap / heading switching.
  - The reference alone implies about 0.07 rad/s: jerk about 0.7 m/s^3 on these paths, so theta' ≈ j/g.
  - So the missing feed-forward costs about 2 zeta_R / wn x 0.07 ≈ 0.7 deg of lag, an order below V4's 5.7 deg RMS tilt error.
- Missing feed-forward is not a significant error source in these missions. It may matter for the agile AQB circles (untested). A
  reference-derived (jerk / snap) feed-forward would avoid the noise but ignores the disturbance compensation the brief asked to include.
- A sign or frame error in the implementation is not fully excluded: the SO(3) conventions were checked by derivation, not by an
  isolated unit test.

### 3.10 prior03_w decomposition (requirement 3; `V4_improvement_results.md` section 2)

- **The 0.3 kg prior carries the protection** (+16.7 pp: light +30, medium +12, heavy +8). The 0.6 rad wrist adds nothing to delivery
  (+1.3 pp), with a small negative interaction.
- **Light parcels:** the prior removes 30 of 33 reach / weighing-window failures. Mechanism: the large reach step starts 0.1 s later,
  at the weighing, and the weight-model step partly cancels the vertical reach-out acceleration. The commanded posture profile is almost
  unchanged, which is why V4-P's bounded profile could not help in complete V4.
- **Medium / heavy parcels:** the prior is grasp-instant mass compensation; body pitch rate at the grasp falls from 0.59 to 0.14 rad/s
  at 0.5 kg.

### 3.11 Attitude gain scheduling (Phase 10)

- The gains use the current composite inertia (CONFIRMED, diagonal only).
- Off-diagonal terms of J_c (product of inertia between roll and yaw with the arm forward) are ignored in the gains, but kept in the
  gyroscopic term.
- Gain changes are continuous (they follow m_hat and the 2 s gust measure), except at m_hat steps. Those are one-step changes in
  k_R ~ J, with no integrator state, so there is no bump beyond the step in the model itself.
- The gust measure uses only the observer's horizontal force (CoM momentum of the nominal model), so internal arm motion does not feed
  it. Thrust-gain errors appear only vertically.
- Pitch is well damped in hover. Roll is limited by the arm-yaw mode (3.3): wn x1.4 drives it to zeta ≈ 0.01. The free-flight
  bandwidth (10 rad/s) therefore cannot be raised without first damping that joint, and arm-yaw damping showed no mission benefit.
- No gain adjustment is supported by the evidence.

## 4. Existing features (not new)

- Payload-aware arm damping (inertia-scaled).
- J-scaled attitude gains and the gust schedule.
- Momentum wind observer and feed-forward.
- Acceleration cap.
- Position and heading integrals.
- Wind-aware heading.
- Planned arm-momentum feed-forward.
- Thrust-offset compensation.
- Yaw-last allocation.
- 0.3 kg prior rule.

## 5. Unused capabilities

- Omega_d / Omega_d_dot in `SE3Controller` (never passed).
- `kT_hat`.
- `harness._mass_handover`, which is not consistent with the prior rule as written.

## 6. AdaptiveQuadBench port (Phase 12)

- Conventions verified:
  - RotorPy quaternion scalar-last into scipy `from_quat`;
  - gains as in MuJoCo;
  - the gust rule, observer and integral match the harness;
  - no cap without a parcel, matching `cap_task`.
- Observer thrust: the port feeds the observer from the clipped speeds `w_lim` and returns `w_cmd`. The benchmark clips commanded
  speeds itself (`rotorpy/vehicles/multirotor.py:195`), so the observer uses what is applied. Not a bug.
- **Inconsistency with V4:** the port allocates with a matrix inverse and per-motor speed clipping, not V4's yaw-last allocator (roll /
  pitch kept, collective shifted). Under saturation (the torque-type cells) the port therefore distorts roll / pitch, where V4 would
  sacrifice yaw.
- Porting `real_sim.allocate` with the benchmark's thrust limits would be a scientifically justified port correction, not tuning. Not run
  here (AdaptiveQuadBench runs in a separate environment). Listed as a follow-up for development seed 7 only.
- Missing feed-forward (cmd_w = 0) as in MuJoCo.
- Minor: after 5 s in MuJoCo, `_att_stiffness` softens no-parcel flight toward 8.88 rad/s in gusts; the port never softens.

<!-- Cups_Y1106 -->
