# Code guide (AEGIS repository)

Start with the repository [README](../README.md). This file maps the code.

## Entry points

| Task | Command (archive interpreter `aerial-contact`, Python 3.14.6, MuJoCo 3.16.0) |
|---|---|
| Build AEGIS and canonical V4, verify manifests | `python Code/aegis/run_aegis.py --check` |
| Fly one AEGIS / canonical V4 mission (development seed) | `python Code/aegis/run_aegis.py [--controller v4]` |
| Registered Addendum K / K9 (runner, analysis) | `Code/paper/addk_run.py`, `Code/paper/addk_analysis.py` |
| Registered Addendum J | `Code/paper/addj_run.py`, `Code/paper/addj_analysis.py` |
| AdaptiveQuadBench (separate RotorPy environment) | `Code/paper/aqb_eval.py`, port `Code/paper/aqb_ours.py` |
| Pre-registration verification | `Code/paper/final_verification.py` |
| Results manifest, publication figures, K descriptive data | `Code/aegis/results_manifest.py`, `Code/aegis/figures.py`, `Code/aegis/k_descriptive.py` |

## Where each AEGIS component lives

| Component | File / function |
|---|---|
| Robot and arm model | `aerial_manipulator_custom_legs.xml` (1.05 kg body + 4 links, 0.47 kg; rotors at ±0.1 m) |
| Simulator, sensors, rotor lag, servo limits, wind | `real_sim.py` (`RealLoadEnv`, `allocate` = yaw-last rotor allocation), `load_env.py`, `am_env.py` |
| Geometric SE(3) controller | `quadrotor_sim.py` (`SE3Controller`) |
| Momentum wind observer, gust-adaptive gains | `extra_wind_aware.py` (`WindAwareEnv._observe`, `controller`); post-grasp schedule `paper/harness.py::_att_stiffness` |
| Joint-torque payload weighing | `calibrated_load.py` (`CalibratedAnalytic`, bench calibration), `arm_analytic.py` |
| Temporary 0.3 kg prior, carrying wrist | `paper/payload_handling.py` (`attach`, `prior`, `wrist`), handling set `prior03_w` in `paper/experiments.py` |
| Inertia-scaled arm damping | `armature_damping.py` (`ArmDampEnv.controller`, ζ from `paper/config.json`) |
| Planned arm-momentum compensation, thrust-offset moment | `real_sim.py` (`RealLoadEnv.controller`, `_planned`) |
| Payload-aware reach | `extra_reach.py` (`phi_max`, `PostureMotion`) |
| Acceleration cap, position integral | `paper/harness.py::_acc_cap` |
| Wind-aware heading, heading integral | `paper/harness.py::_wind_heading`, `_yaw_integral` |
| **Gradual heading recovery (AEGIS)** | `paper/v4i_hooks.py::_attach_wind_heading(governor=...)`, enabled by pert `v4i: {wind_heading_r: {governor_deg: 60.0}}` |
| Canonical V4 definition and manifest checks | `paper/experiments.py` (`V4_PERT`), `paper/config.json`, `paper/specialised_dev.py::eval_specs`, `paper/v4i_manifest.py` |
| Competitors (tuned settings) | `paper/nmpc_dob.py`, `neural_fly.py`, `extra_l1.py`, INDI / PID + I in `armature_damping.py` (built through `neural_fly.make_env`); settings `Plots/envelope/specialised_tuning.json`, `nmpc_track_setting.json` (local) |
| Rapid mass estimation (residual ridge) | `paper/grasp_ml.py`, `paper/grasp_ml_eval.py` |
| Scoring (delivered / completed) | `paper/score.py` |

Raw flight files are written to and read from `../Capstone_local_files/paper/` (sibling of the repository; `paper/harness.py`, `OUT`).
The raw flight files are not part of this repository: `../Plots/flight_catalog/README.md` lists every flight and says how to fly
any of them again.
Frozen files (`paper/config.json`, `paper/harness.py`, `paper/experiments.py`, `paper/v4i_hooks.py`) are pinned by blob hash in the
registered manifests: do not edit them.

<!-- Cups_Y1106 -->
