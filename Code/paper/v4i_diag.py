"""
V4 internal-improvement study: diagnostic flights (mechanism finding; never used for candidate acceptance). Development seeds 305-309
(missions) and calm hover probes. Every flight goes through harness.run_jobs (shared CPU-token budget).

    python Code/paper/v4i_diag.py instr   [--workers 12]   # instrumented V4, seeds 305-309, nominal + torque_osc, 3 loads, 2 paths (60)
    python Code/paper/v4i_diag.py mc      [--workers 12]   # momentum-compensation sources off / est / pred on the same missions (180)
    python Code/paper/v4i_diag.py probe   [--workers 12]   # calm hover, pitch / roll torque pulses, one intervention at a time
    python Code/paper/v4i_diag.py fail    [--workers 12]   # instrumented re-flights of the stored V4 Stage A missions (seeds 310-314)
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v4i_common as C  # noqa: E402

H = C.H
DIAG_SEEDS = tuple(range(305, 310))
C.CONDS.setdefault("calm", (0.0, lambda r: {}))
C.CONDS.setdefault("calm_nopay", (0.0, lambda r: dict(parcel_mass=0.0)))

# hover probe interventions (one at a time; DIAGNOSTIC: some change the plant, none is a candidate)
PROBE_VARIANTS = {
    "base": (None, None, None),
    "mc_off": (None, dict(mc="off"), None),
    "mc_pred": (None, dict(mc="pred"), None),
    "mc_body": (None, dict(mc="plan", mc_frame="body"), None),
    "rotor_fast": (dict(motor_tau=0.03), None, None),             # INVALID (explicit Euler rotor lag unstable at dt/tau 1.9), archived
    "rotor_fast10": (dict(motor_tau=0.1), None, None),
    "yaw_damp": (None, dict(yaw_damp=True), None),
    "delay0": (dict(delay0=True), None, None),
    "arm_stiff4": (dict(servo_kp=4.0), None, None),
    "no_ff": (dict(no_ff=True), None, None),
    "no_ki": (None, None, dict(pos_ki=0.0)),
    "wn_x0.7": (None, dict(wn_scale=0.7), None),
    "wn_x1.4": (None, dict(wn_scale=1.4), None),
}
# momentum-compensation sources (Phase 2); "_b" = derivative in the body frame with the gyro transport term (v4i_hooks._attach_body_frame)
MC_VARIANTS = {"mc_body": dict(mc="plan", mc_frame="body"), "mc_off": dict(mc="off"), "mc_est_b": dict(mc="est", mc_frame="body"),
               "mc_pred_b": dict(mc="pred", mc_frame="body")}
CAND_VARIANTS = {"handover": dict(handover_est=True), "yaw_aw": dict(yaw_int=dict(ti=0.5, aw=True)),
                 "ff": dict(ff=dict(fc=5.0, wmax=1.5, amax=10.0))}
CAND2 = {"yaw_damp": dict(yaw_damp=True), "mc_est_b0": dict(mc="est", mc_lead=0.0, mc_frame="body")}
PROBES = {"pitch": dict(t=9.0, dur=0.05, axis=[0, 1, 0], amp=0.4), "roll": dict(t=9.0, dur=0.05, axis=[1, 0, 0], amp=0.4),
          "none": dict(t=9.0, dur=0.05, axis=[1, 0, 0], amp=0.0)}          # no-pulse twin: the response is probe - twin (deterministic)


def probe_jobs():
    cfg = H.load_config()
    p = H.method_params("ours", cfg)
    out = []
    for vk, (pre, v4i, over) in PROBE_VARIANTS.items():
        for pk, pr in PROBES.items():
            for cn, loads in (("calm", (0.1, 0.3, 0.5)), ("calm_nopay", (0.1,))):
                for l in loads:
                    pert = C.v4_pert(cn, "line", l, 305, dict(pre or {}, hover=True), dict(v4i or {}, probe=pr, instr=True))
                    pert.update(over or {})
                    pert["stop_at"] = 12.0
                    out.append(("v4i/probe", "ours", "line", l, 305, 0.0, p, pert, f"_{vk}_{pk}_{cn}"))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["instr", "mc", "probe", "fail", "cand", "cand2"])
    ap.add_argument("--workers", type=int, default=12)
    a = ap.parse_args()
    if a.what == "instr":
        jobs = C.jobs("v4i/diag", "v4", ("nominal", "torque_osc"), seeds=DIAG_SEEDS, v4i=dict(instr=True))
    elif a.what == "mc":
        jobs = []
        for key, spec in MC_VARIANTS.items():
            jobs += C.jobs("v4i/diag", key, ("nominal", "torque_osc"), seeds=DIAG_SEEDS, v4i=dict(spec, instr=True))
    elif a.what == "cand":                                            # other candidate mechanisms, diagnostic seeds only
        jobs = []
        for key, spec in CAND_VARIANTS.items():
            jobs += C.jobs("v4i/diag", key, ("nominal", "torque_osc"), seeds=DIAG_SEEDS, v4i=dict(spec, instr=True))
        jobs += C.jobs("v4i/diag", "v4", ("nopayload",), seeds=DIAG_SEEDS, v4i=dict(instr=True))
        jobs += C.jobs("v4i/diag", "ff", ("nopayload",), seeds=DIAG_SEEDS, v4i=dict(CAND_VARIANTS["ff"], instr=True))
    elif a.what == "cand2":                                           # added after the probes / the lead-induced instability
        jobs = []
        for key, spec in CAND2.items():
            jobs += C.jobs("v4i/diag", key, ("nominal", "torque_osc"), seeds=DIAG_SEEDS, v4i=dict(spec, instr=True))
        jobs += [j for j in probe_jobs() if any(f"_{v}_" in j[8] for v in ("yaw_damp", "rotor_fast10"))]
    elif a.what == "probe":
        jobs = probe_jobs()
    else:
        jobs = C.jobs("v4i/fail", "v4", C.PAY_CONDS + ("nopayload",), v4i=dict(instr=True, every=1))
    H.run_jobs(jobs, a.workers, f"v4i_{a.what}")


if __name__ == "__main__":
    main()
# Cups_Y1106
