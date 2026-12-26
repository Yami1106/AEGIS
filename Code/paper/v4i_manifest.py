"""
Phase 0 of the V4 internal-improvement study: the effective runtime configuration of frozen V4, read from a live environment built
exactly as harness.fly builds it (method "ours", config.json, V4_PERT + handling prior03_w), plus the wrapper order. Writes
Plots/v4_internal/v4_manifest.json.   python Code/paper/v4i_manifest.py
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v4i_common as C  # noqa: E402

H = C.H


CANON_EXTRA_OK = {"v4i", "v4i_pre", "stop_at"}            # study hooks (default off) and diagnostic short flights
CONDITION_KEYS = {"torque_dist", "motor_err", "payload_com", "parcel_mass", "steady"}   # mission conditions, not controller settings
SCORING = dict(rule="score.delivered(L, floor_t, blew_up, dist=1.0): completed (tilt <= 100 deg, <= 1 m from the path, no floor contact, "
                    "no blow-up, to 20 s) and the payload acceleration threshold 0.5 g never exceeded for 50 ms (100 Hz log, second "
                    "difference of the hand centre of mass over 10 ms)", duration_s=20.0, tracking="RMS distance CoM - path from 2 s",
               initial="CoM on the path start, arm straight forward (ARM_POSE), rotors at the commanded hover thrust, empty gripper; "
                       "parcel attached at 5.0 s at the end effector (payload_com offsets in 'combined')")


def canonical_pert():
    """The canonical V4 perturbation dict (controller and mission-layer settings, no mission condition)."""
    return dict(C.V4)


def verify(pert, method="ours", params=None, allow_missing=(), label=""):
    """Raise if a flight's settings are not the canonical V4 (+ only declared hooks / mission conditions). allow_missing: canonical
    keys a pre-declared NON-V4 reference arm may drop (decomposition arms); 'yaw_ti' may be absent only when the replica 'yaw_int'
    hook replaces it."""
    cfg = H.load_config()
    problems = []
    if method != "ours":
        problems.append(f"method {method} != ours")
    if params is not None and dict(params) != H.method_params("ours", cfg):
        problems.append(f"params {params} != config.json ours")
    can = canonical_pert()
    for k, v in can.items():
        if k in allow_missing:
            continue
        if k == "wind_heading" and "wind_heading_r" in pert.get("v4i", {}):
            continue                                           # replica (verified bitwise identical with default options)
        if k == "yaw_ti" and "yaw_int" in pert.get("v4i", {}):
            if float(pert["v4i"]["yaw_int"]["ti"]) != float(v):
                problems.append("yaw_int ti differs from yaw_ti")
            continue
        if k not in pert:
            problems.append(f"missing {k}")
        elif k == "handling":
            if dict(pert[k]) != dict(v) and "handling" not in allow_missing:
                problems.append(f"handling {pert[k]} != {v}")
        elif pert[k] != v:
            problems.append(f"{k}: {pert[k]} != {v}")
    for k in pert:
        if k not in can and k not in CANON_EXTRA_OK and k not in CONDITION_KEYS:
            problems.append(f"undeclared key {k}")
    if problems:
        raise ValueError(f"V4 manifest check failed {label}: " + "; ".join(problems))
    return True


def verify_jobs(jobs, allow_missing=()):
    for j in jobs:
        verify(j[7], j[1], j[6], allow_missing, label=f"{j[0]} {j[8]}")
    print(f"manifest check: {len(jobs)} jobs match canonical V4 (+ declared hooks / conditions)"
          + (f"; declared non-V4 reference drops: {list(allow_missing)}" if allow_missing else ""), flush=True)


def main():
    import extra_reach as ER
    import extra_wind_aware as WA
    import real_sim as RS
    import am_env as AE
    H._restore_globals()
    cfg = H.load_config()
    p = H.method_params("ours", cfg)
    env = H.METHODS["ours"]("line", 0.3, 310, 2.0, p)
    pert = C.v4_pert("nominal", "line", 0.3, 310)
    H.apply_perturbation(env, pert, H.flight_seed("line", 0.3, 310))
    am = env.arm_motion
    inner = getattr(am, "inner", am)
    for _ in range(int(5.7 / env.dt)):                      # step past the grasp and the weighing to read live values
        env.physics_step()
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=str(H.ROOT)).stdout.strip()
    m = dict(
        frozen_v4_commit="a5c377de71d827a7b529168e3c6be208de02d012", study_head=commit,
        interpreter=sys.executable, python=sys.version.split()[0], numpy=np.__version__, mujoco=__import__("mujoco").__version__,
        definition="method 'ours' (harness._ours: ArmDampEnv 'damp' variant), config.json settings['ours'], experiments.V4_PERT + handling prior03_w",
        config_settings_ours=p, pert=json.loads(json.dumps({k: v for k, v in pert.items()}, default=str)),
        class_mro=[c.__name__ for c in type(env).__mro__],
        runtime=dict(
            dt=env.dt, control_rate_hz=1 / env.dt, est_delay_s=0.01, est_buffer_len=int(round(0.01 / env.dt)) + 1,
            mass_update_rate_hz=10.0, mocap_hz=100.0,
            WN_X=AE.WN_X, ZETA_X=AE.ZETA_X, ZETA_R=AE.ZETA_R, WN_ATT_class=type(env).WN_ATT, YAW_SCALE=type(env).YAW_SCALE,
            WN_ATT_now=float(env.WN_ATT), wn_now=float(getattr(env, "wn_now", np.nan)),
            arm_zeta=float(env.zeta), ARM_KP=type(env).ARM_KP.tolist(), ARM_KD_base=type(env).ARM_KD.tolist(), ARM_KD_now=np.asarray(env.ARM_KD).tolist(),
            K_OBS=WA.K_OBS, observer_clip_N=float(0.5 * env.m_total * 9.81), WN_GUST=WA.WN_GUST, GUST_FULL=WA.GUST_FULL,
            acc_cap_mps2=pert["acc_cap"], cap_task=pert["cap_task"], pos_ki=pert["pos_ki"], pos_i_max=0.30 * 9.81, pos_e_max=0.5,
            yaw_ti=pert["yaw_ti"], yaw_i_max_rad_s=0.5, wind_heading=dict(tau=1.0, thr_weight_frac=0.06, rate_deg_s=45.0),
            att_wn_target=pert["att_wn"], att_wn_clip=[4.0, 12.0], use_ff_flag_after_cap=bool(env.use_ff),
            posture_class=type(inner).__name__, posture_W_rad_s=float(inner.W), posture_docstring_says="4 rad/s (stale)",
            T_GRAB=ER.T_GRAB, T_MEASURE=ER.T_MEASURE, D_LIM=ER.D_LIM, PHI_MIN=ER.PHI_MIN, M_DESIGN=ER.M_DESIGN,
            phi_max={str(mm): float(ER.phi_max(mm)) for mm in (0.0, 0.1, 0.3, 0.5)},
            prior_kg=0.3, prior_window=[ER.T_GRAB, ER.T_GRAB + ER.T_MEASURE], wrist_carry_rad=0.6, wrist_ramp_s=0.35,
            mass_handover_in_observer=False, m_hat_at_5p7=float(env.m_hat),
            F_ROTOR_MAX=RS.F_ROTOR_MAX, TAU_MOTOR=RS.TAU_MOTOR, C_TAU=RS.C_TAU, yaw_moment_max_Nm=float(RS.C_TAU * 2 * RS.F_ROTOR_MAX),
            SERVO_TAU=RS.SERVO_TAU, SERVO_SPEED=RS.SERVO_SPEED, armature=float(env.model.dof_armature[env.dofs[1]]),
            kT_hat=float(env.kT_hat) if np.isfinite(env.kT_hat) else None, kT_hat_used_in_control=False,
            omega_d_passed_to_SE3=False),
        scoring=SCORING, canonical_pert=canonical_pert(),
        verifier="v4i_manifest.verify / verify_jobs: every candidate job must contain the canonical V4 dict unchanged")
    C.PLOTS.mkdir(parents=True, exist_ok=True)
    (C.PLOTS / "v4_manifest.json").write_text(json.dumps(m, indent=1, default=float))
    print(json.dumps(m["runtime"], indent=1, default=float))


if __name__ == "__main__":
    main()
# Cups_Y1106
