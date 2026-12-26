# 1. Final AEGIS implementation (methodology)

**Scope.** This file documents the controller exactly as implemented in the frozen code. Every equation below matches the
implementation; the formulation was first written and code-checked for the LaTeX report (`Code/aegis/report/sections/04_controller.tex`,
`05_heading.tex`) and is repeated here with the parameter values from the runtime configuration manifests. Textbook forms that the
code does not use are not given.

## 1.1 Names and the single difference between canonical V4 and AEGIS

| Name | Definition | Manifest (SHA-256, LF) | Evaluated in |
|---|---|---|---|
| **AEGIS** (internal: V4-G, `wh_gov`) | canonical V4 + gradual heading recovery (60° heading-reference governor) | `Plots/benchmark/V4G_manifest.json`, `ed16b669…` | heading first test (dev, failed A1), heading replication (dev, passed), **Addendum K9 (reserved seeds, passed)** |
| **Canonical V4** ("AEGIS without heading governor") | method `ours` + `Code/paper/config.json` `settings.ours` + `experiments.V4_PERT` + handling `prior03_w`; frozen commit `a5c377d` | `Plots/benchmark/addendum_J_v4_manifest.json`, `b3b18fad…` | Addendum K core (F1, S1, C, D, S-x1, S-dist), Addendum J, fair tuned benchmark, battery, envelope |
| **V4 port** | V4 flight core only, ported to RotorPy (no arm, parcel, reach, weighing, damping, prior, wind heading; plain inverse allocation) | config SHA `277a442a…` | AdaptiveQuadBench seeds 42 and 2026 |

The only implementation difference between canonical V4 and AEGIS (`Plots/benchmark/V4G_manifest_diff.md`):

```diff
-  "wind_heading": true
+  "v4i": {"wind_heading_r": {"governor_deg": 60.0}}
```

With the governor disabled the hook (`Code/paper/v4i_hooks.py::_attach_wind_heading`) reproduces V4 bit for bit
(`Plots/envelope/addendum_K9_sanity.json`).

Canonical V4 runtime settings (`experiments.V4_PERT`, `Code/paper/experiments.py:414`):
`{"wind_heading": True, "yaw_ti": 0.5, "acc_cap": 0.40*9.81, "att_wn": 8.8835, "cmd_tau": 0.0, "pos_ki": 4.0, "cap_task": True}`;
tuned settings (`Code/paper/config.json`, `settings.ours`): `k_obs 2.8827`, `wn_gust 8.8835`, `gust_full 0.0324`, `zeta 0.8007`.

## 1.2 Execution order of one control step (Δt = 2 ms, 500 Hz)

Traced from the code (report Algorithm 1; conceptual diagram `figures/fig03_information_flow.pdf`):

1. Read the 10 ms-old state estimate (position, attitude, velocity, body rates, joint angles and rates).
2. Payload mass used by the controller: m̂ ← 0.3 kg for 5.0 ≤ t < 5.6 s, otherwise the joint-torque weighing m̂_w (updated at 10 Hz).
3. Heading: low-passed observer force F̄ (1 s) → wind-aware target ψ_t (or 0) → **governor ψ_t′ (AEGIS only)** → 45°/s rate limit → ψ_cmd.
4. Arm damping D_j and attitude gains K_R, K_Ω from the current composite inertia J_c and the gust level γ.
5. Nominal model with m̂: CoM position/velocity, J_c, r_c; arm reference (q_d, q̇_d) from the reach filter.
6. Commanded acceleration: wind feed-forward −F̂/m, horizontal integral, 0.40 g limit while carrying.
7. Update the momentum observer F̂ and the gust statistic.
8. Thrust f and desired attitude R_d (geometric position loop).
9. Body moment M including planned arm-momentum compensation M_h and the heading integral.
10. Servo torques τ_s = K(q_d − q) + D(q̇_d − q̇) + g(q; m̂) (servo limits).
11. Rotor allocation: roll/pitch first, yaw with the remaining room.

## 1.3 Components

Notation: R attitude (body→world), Ω body rate, x, v CoM position/velocity of body+arm+parcel (nominal model with m̂),
m = M_r + m̂ (M_r = 1.52 kg), J_c and r_c composite inertia and CoM offset in the body frame, e_3 = (0,0,1)ᵀ, wrap(·) to (−π, π],
sat_c(·) clip to [−c, c].

### (a) Geometric SE(3) position and attitude control
- **Purpose:** track the CoM reference with almost-global attitude convergence (Lee, Leok, McClamroch 2010).
- **Position loop:** e_x = x − x_d, e_v = v − v_d, k_x = m ω_x², k_v = 2 ζ_x m ω_x (ω_x = 2.2 rad/s, ζ_x = 0.9);
  A = −k_x e_x − k_v e_v + m g e_3 + m a_cmd, f = A·R e_3, b_3d = A/‖A‖.
- **Desired attitude:** b_1d = (cos ψ_cmd, sin ψ_cmd, 0)ᵀ, b_2d = b_3d × b_1d / ‖·‖, R_d = [b_2d × b_3d, b_2d, b_3d].
- **Attitude law:** e_R = ½(R_dᵀR − RᵀR_d)^∨, e_Ω = Ω (no attitude feed-forward, Ω_d = 0);
  M = −K_R e_R − K_Ω e_Ω + Ω × J_c Ω + r_c × f e_3 + M_h − (k_R,z / t_i) I_ψ e_3.
- **Source:** `Code/quadrotor_sim.py::SE3Controller`; composite-inertia terms in `Code/load_env.py` / `Code/real_sim.py::RealLoadEnv`.

### (b) Momentum-based disturbance (wind) observer
- **Purpose:** estimate the external force (wind and model error) without an accelerometer-based force model (Ruggiero et al. 2014).
- **Formulation:** with the commanded rotor thrusts passed through the nominal 35 ms first-order lag, f̂_r:
  F̂ = k_o ( m v − p_0 − ∫₀ᵗ (R e_3 f̂_r − m g e_3 + F̂) dτ ),  ‖F̂‖ ≤ 0.5 m g, k_o = 2.8827 s⁻¹.
  When m̂ changes, p_0 is shifted by Δm·v so that the estimate stays continuous.
- **Use:** wind feed-forward (−F̂/m inside the acceleration limit), gust level γ, wind-aware heading.
- **Source:** `Code/extra_wind_aware.py::_observe` (class `WindAwareEnv`).

### (c) Gust-adaptive attitude gains
- **Purpose:** stiffen the attitude loop in gusts, soften it for heavy loads otherwise.
- **Gust level:** γ = clip( √ḡ₂ / (0.0324 m g), 0, 1 ), ḡ₂ = ‖F̂_xy‖² low-passed with a 2 s time constant.
- **Gains:** K_R,ii = J_c,ii (s_i ω_a)², K_Ω,ii = 2 ζ_R J_c,ii s_i ω_a, s = (1, 1, 0.3), ζ_R = 0.8.
  Load-softened bandwidth ω_p = clip(10 √((m/J_c,yy)/(m/J_c,yy)_0), 5, 10). Before the grasp ω_a = ω_p + max(ω_g − ω_p, 0) γ;
  after the grasp the roll/pitch gains use ω_a = clip(ω_p + (ω_g − ω_p) γ, 4, 12), ω_g = 8.8835 rad/s (yaw gains unchanged).
- **Source:** `Code/paper/harness.py::_att_stiffness`, `Code/extra_wind_aware.py`.

### (d) Online joint-torque payload mass estimation (weighing)
- **Purpose:** measure the parcel mass with the arm itself (no force sensor).
- **Formulation:** after a bench calibration, the residual r of the shoulder, elbow and wrist torque readings (reading − calibrated arm,
  friction and offset model) is regressed on the load regressor x (calibrated gravity and inertial torque per kg at the end effector,
  from IMU and encoders, 6 Hz filters) over a 1 s window updated at 100 Hz, using only joints moving faster than 0.05 rad/s:
  m̂_w = Σ xᵀr / Σ xᵀx. The controller's m̂ is updated at 10 Hz.
- **Source:** `Code/calibrated_load.py::CalibratedAnalytic` (analytic regressors: `Code/analytic_load.py`).

### (e) Temporary 0.3 kg mass prior (`prior03_w`)
- **Purpose:** compensate most of a medium parcel at the grasp instant and delay the light-parcel reach-out.
- **Rule:** m̂ = 0.3 kg from the grasp (5.0 s) until 5.6 s, then m̂ = m̂_w. At 5.6 s the wrist moves +0.6 rad (cosine profile, 0.35 s).
- **Source:** `Code/paper/payload_handling.py` (handling `prior03_w`), applied through `harness.apply_perturbation`.

### (f) Configuration-dependent CoM and inertia
- **Purpose:** use the composite inertia and CoM offset of body + arm + estimated parcel at the current pose in the control law.
- **Formulation:** J_c(q, m̂) and r_c(q, m̂) from the controller's nominal MuJoCo model (`self.nom`) evaluated at the measured pose and m̂;
  enters the attitude law (Ω × J_c Ω, r_c × f e_3) and the gain schedule (K_R, K_Ω ∝ J_c).
- **Source:** `Code/load_env.py::LoadEnv` (nominal model), `Code/real_sim.py::RealLoadEnv`.

### (g) Payload-aware arm positioning (reach)
- **Purpose:** keep the horizontal CoM offset below D_lim = 6 cm.
- **Formulation:** φ_max(m) = clip( arcsin min(1, D_lim (M_r + m) / (S_arm + m s_e)), φ_min, π/2 ), S_arm = 0.0675 kg·m,
  s_e = 0.325 m, φ_min = 0.3 rad. Goal φ_max(0.5) during the weighing window, φ_max(m̂) afterwards, reached through a critically damped
  2nd-order filter (8 rad/s) that produces (q_d, q̇_d, q̈_d).
- **Source:** `Code/extra_reach.py::phi_max`, `PostureMotion`.

### (h) Inertia-scaled arm damping
- **Purpose:** critically damp each joint for the inertia it carries now.
- **Formulation:** τ_j = K_j(q_d,j − q_j) + D_j(q̇_d,j − q̇_j) + g_j(q; m̂), K = (6, 6, 3, 1) N·m/rad,
  D_j = max(D_j,0, 2ζ √(K_j I_j(q, m̂))) for j ∈ {shoulder, elbow, wrist}, ζ = 0.8007, I_j the joint's diagonal entry of the current mass
  matrix (links, armature, estimated parcel), D_0 = (0.15, 0.15, 0.06, 0.01) N·m·s/rad; arm-yaw keeps D_1 = 0.15.
- **Source:** `Code/armature_damping.py::ArmDampEnv.controller`.

### (i) Planned arm-momentum compensation
- **Purpose:** cancel the reaction of planned arm motion on the body.
- **Formulation:** M_h = ((J_plan,k − J_plan,k−1)/Δt) Ω + R_kᵀ (H_k − H_k−1)/Δt, with J_plan and H (arm angular momentum about the CoM,
  world frame, base velocity zeroed) from the arm reference (q_d, q̇_d) at the estimated attitude; skipped for one step when m̂ changes.
- **Source:** `Code/load_env.py` (planned angular momentum, "from the planned joint speeds alone").

### (j) Horizontal acceleration limiting (parcel protection)
- **Formulation (per unit mass):** p = (k_x e_x + k_v e_v)/m, τ = a_d − F̂/m − p − k_i I,
  τ_xy ← τ_xy min(1, a_lim/‖τ_xy‖), a_cmd = τ + p. a_lim = 0.40 g (3.924 m/s²) while a parcel is carried (t ≥ 5 s and m̂ > 0.05 kg,
  `cap_task`), otherwise unlimited. The limit acts on the total horizontal command; nothing downstream undoes it.
- **Horizontal integral:** k_i = 4 s⁻³, integrates e_x,xy only while ‖τ_xy‖ ≤ a_lim and ‖e_x,xy‖ < 0.5 m, ‖k_i I‖ ≤ 0.3 g.
- **Source:** `Code/paper/harness.py::_acc_cap` (`cap_task`, `pos_ki`).

### (k) Wind-aware heading selection
- **Purpose:** place the horizontal CoM offset upwind (stable weathervane equilibrium).
- **Formulation:** F̄ = F̂ low-passed (1 s). If ‖F̄‖ > 0.06 m g: ψ_t = wrap(atan2(−F̄_y, −F̄_x) − α), α = wrap(atan2(r_w,y, r_w,x) − ψ),
  r_w the horizontal CoM offset in world axes (α = 0 if ‖r_w‖ ≤ 1 cm); otherwise ψ_t = 0.
- **Source:** `Code/paper/harness.py::_wind_heading`.

### (l) Gradual heading recovery (AEGIS only)
- **Purpose:** never ask the scarce yaw channel to recover an unrecoverable angle at once.
- **Formulation:** ψ_t′ = wrap(ψ + sat_δ(wrap(ψ_t − ψ))), δ = 60°, ψ the current (estimated) heading; then the unchanged rate limit
  ψ_cmd,k = wrap(ψ_cmd,k−1 + sat_{ω_ψΔt}(wrap(ψ_t′ − ψ_cmd,k−1))), ω_ψ = 45°/s. Canonical V4 uses ψ_t in place of ψ_t′.
- **Property:** changes the reference only; physical yaw authority (≤ 0.32 N·m) is unchanged. Memoryless member of the reference-governor
  family (Garone et al. 2017).
- **Source:** `Code/paper/v4i_hooks.py::_attach_wind_heading(governor=60.0)`, pert key `v4i.wind_heading_r.governor_deg`.

### (m) Heading integral control
- **Formulation:** I_ψ = sat_0.5(I_ψ + e_ψ Δt), e_ψ = wrap(ψ − ψ_cmd), term −(k_R,z / t_i) I_ψ e_3 in M, t_i = 0.5 s.
- **Source:** `Code/paper/harness.py::_yaw_integral` (`yaw_ti`).

### (n) Prioritized rotor allocation
- **Formulation:** mixing matrix Γ (rows: total thrust, y_i, −x_i, c_τ s_i; rotors at (±0.1, ±0.1) m, c_τ = 0.016 m).
  u_0 = Γ⁻¹(f, M_x, M_y, 0)ᵀ; if a rotor leaves [0, 10] N all are shifted and clipped, preserving roll and pitch. M_z is clipped to the
  interval for which u_0 + M_z Γ⁻¹e_4 ∈ [0, 10]⁴; u = u_0 + M_z Γ⁻¹e_4. Yaw-last priority is why heading saturates first.
- **Source:** `Code/real_sim.py::allocate` (lines 36–54).

### (o) State estimation and sensor models
- Kalman filter for position and velocity from motion capture (100 Hz) — `Code/real_sim.py` (`SpeedKF`);
  IMU attitude, gyro, accelerometer, filtered encoders and joint-torque readings from `Code/analytic_load.py::Sensors`
  (noise values in `system_parameters.md`). The controller acts on an estimate that is **10 ms old** (`real_sim.DELAY = 0.01`).
  It never receives the true mass, wind, rotor errors or other plant randomization.

## 1.4 What is established and what is application-specific

Established (not claimed as inventions): geometric SE(3) control, momentum observers, gain scheduling, critically damped servo gains,
acceleration limiting, prioritized allocation, reference governors. Application-specific integration: the temporary mass prior across
the grasp transient, the CoM-limited reach, the acceleration limit applied only while carrying, the wind-aware heading that turns the
CoM offset upwind, and the heading governor applied to a manipulator-carrying quadrotor. See `novelty_and_claims_audit.md`.

<!-- Cups_Y1106 -->
