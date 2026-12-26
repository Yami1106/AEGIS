"""
Extreme-wind (gusts x3) failure diagnosis of canonical V4 from existing logs (Plots/medium_payload/extreme_wind_failure_diagnosis.md).
Analysis only; no flight.
    python Code/paper/v4i_extreme.py
Instrumented: canonical V4 at gusts x3, 0.4 / 0.5 kg, seeds 300-304 (v4i_ac/m3) and 315-319 (v4i_ac/hdg).
Harness-log only: envelope M1 V4 at gusts x3, 0.20-0.40 kg, seeds 330-334 (busiest-rotor share, tilt, payload acceleration, timing).
"""
import glob
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v4i_common as C  # noqa: E402
import v4i_analyze as A  # noqa: E402
import v4i_m3 as M  # noqa: E402
import real_sim as RS  # noqa: E402

H, G = C.H, 9.81
OUT = H.ROOT / "Plots" / "medium_payload"
YAW_MAX = float(RS.C_TAU * 2 * RS.F_ROTOR_MAX)            # 0.32 N m: the yaw moment the rotors can give at best


def window_metrics(X, t1):
    t = X["t"]
    w = (t >= t1 - 1.0) & (t <= t1)
    yb_room, Mwv, mis = _yaw(X)
    rp = (np.abs(np.column_stack([X["Mfin_x"] - X["Mach_x"], X["Mfin_y"] - X["Mach_y"]])).max(1) > 1e-3) | (np.abs(X["f"] - X["f_ach"]) > 1e-2)
    psi = np.arctan2(2 * (X["qw"] * X["qz"] + X["qx"] * X["qy"]), 1 - 2 * (X["qy"] ** 2 + X["qz"] ** 2))
    he = np.degrees(np.abs(np.angle(np.exp(1j * (psi - X["psi_cmd"])))))
    return dict(rp_infeasible=float(np.mean(rp[w])), yaw_room_med=float(np.median(yb_room[w])),
                wind_yaw_over_room=float(np.mean(np.abs(Mwv[w]) > yb_room[w])), wind_yaw_over_max=float(np.mean(np.abs(Mwv[w]) > YAW_MAX)),
                wind_yaw_p90=float(np.percentile(np.abs(Mwv[w]), 90)), yaw_clip=float(np.mean((np.abs(X["Mfin_z"] - X["Mach_z"]) > 1e-3)[w])),
                heading_err_max=float(np.max(he[w])), cap_active=float(np.mean((X["acc_dem"] > 0.40 * G)[w])),
                misalign_med=float(np.median(mis[w])), Fh_xy_med=float(np.median(np.hypot(X["Fh_x"][w], X["Fh_y"][w]))))


def _yaw(X):
    Minv = np.linalg.inv(RS.MIX)
    f, Mx, My = X["f"], X["Mfin_x"], X["Mfin_y"]
    base = (Minv @ np.vstack([f, Mx, My, np.zeros_like(f)])).T
    lo_s = np.clip(-base.min(1), 0, None); hi_s = np.clip(base.max(1) - RS.F_ROTOR_MAX, 0, None)
    base = np.clip(base + lo_s[:, None] - hi_s[:, None], 0, RS.F_ROTOR_MAX)
    y = Minv[:, 3]
    up = np.where(y > 0, (RS.F_ROTOR_MAX - base) / y, (0 - base) / y).min(1)
    dn = np.where(y > 0, (0 - base) / y, (RS.F_ROTOR_MAX - base) / y).max(1)
    room = np.minimum(up, -dn)
    R = A.quat_R(A.V(X, "qw", "qx", "qy", "qz"))
    rc_w = np.einsum("nij,nj->ni", R, A.V(X, "rc_x", "rc_y", "rc_z"))
    Fh = A.V(X, "Fh_x", "Fh_y", "Fh_z")
    Mwv = np.cross(-rc_w, Fh)[:, 2]
    mis = np.degrees(np.abs(np.angle(np.exp(1j * (np.arctan2(rc_w[:, 1], rc_w[:, 0]) - np.arctan2(-Fh[:, 1], -Fh[:, 0]))))))
    return room, Mwv, mis


def classify(m, mech):
    """authority-limited vs recoverable vs limiter-bound, from the second before the first failure event."""
    if m["rp_infeasible"] > 0.2:
        return "authority: roll / pitch / thrust infeasible"
    if mech == "heading_loss":
        if m["wind_yaw_over_room"] > 0.5:
            return "authority: wind yaw moment above the available yaw room"
        return "recoverable: heading lost with feasible yaw demand"
    if m["cap_active"] > 0.5:
        return "limiter-bound: acceleration cap holding the command (design trade)"
    if mech == "path_end_braking":
        return "mission: path-end reference stop"
    return f"recoverable / unclear: {mech}"


def main():
    import v4i_medium as MD
    recs = []
    for exp, seeds in (("v4i_ac/m3", (300, 301, 302, 303, 304)), ("v4i_ac/hdg", (315, 316, 317, 318, 319))):
        for tr in C.TRAJS:
            for l in (0.4, 0.5):
                for sd in seeds:
                    f = C.path_of(exp, "v4", "nominal_g3", tr, l, sd)
                    r = C.score_file(f, "v4", "nominal_g3", tr, l, sd)
                    X, _ = A.load_instr(f)
                    rec = dict(source=exp, traj=tr, load=l, seed=sd, delivered=r["d"], completed=r["c"])
                    t_end = min(X["t"][-1], r["fail_t"] if np.isfinite(r["fail_t"]) else 19.5)
                    rec["whole"] = window_metrics(X, t_end) if X["t"][-1] > 6 else {}
                    w_all = (X["t"] > 5.2) & (X["t"] < t_end)
                    room, Mwv, mis = _yaw(X)
                    rec["flight_wind_yaw_over_room"] = float(np.mean(np.abs(Mwv[w_all]) > room[w_all]))
                    rec["flight_wind_yaw_over_max"] = float(np.mean(np.abs(Mwv[w_all]) > YAW_MAX))
                    if not r["d"]:
                        c = MD.classify(X, r)
                        m = window_metrics(X, c["t1"])
                        rec.update(t1=c["t1"], symptom=c["symptom"], mechanism=c["mechanism"], window=m, verdict=classify(m, c["mechanism"]))
                    recs.append(rec)
    fails = [x for x in recs if not x["delivered"]]
    verdicts = Counter(x["verdict"] for x in fails)
    med = [x for x in recs if x["load"] == 0.4]
    # harness-only envelope M1 x3 (0.20-0.40 kg)
    env = []
    for f in glob.glob(str(H.OUT / "envelope" / "m1" / "ours_V4_*_w3_*.npz")):
        name = Path(f).name
        tr = "zigzag" if "_zigzag_" in name else "line"
        r = C.score_file(f, "v4", "m1x3", tr, 0, 0)
        L = np.load(f)["log"].astype(float)
        mass = float(name.split("_m")[1].split("_")[0]) / 1000
        t1 = min([x for x in (r["onset"], r["fail_t"]) if np.isfinite(x)] or [np.nan])
        w = (L[:, 0] >= t1 - 1.0) & (L[:, 0] <= t1) if np.isfinite(t1) else (L[:, 0] > 5.2)
        env.append(dict(mass=mass, traj=tr, delivered=r["d"], completed=r["c"], t1=t1, rotor_at_limit=float(np.mean(L[w, 8] > 0.999)),
                        tilt_max=float(np.nanmax(L[w, 7])), wind_med=float(np.nanmedian(L[w, 10]))))
    env_f = [e for e in env if not e["delivered"]]
    res = dict(instrumented=dict(n=len(recs), delivered=sum(x["delivered"] for x in recs), medium_04=(sum(x["delivered"] for x in med), len(med)),
                                 failures=len(fails), verdicts=dict(verdicts), mechanisms=dict(Counter(x["mechanism"] for x in fails)),
                                 window_medians={k: float(np.median([x["window"][k] for x in fails])) for k in fails[0]["window"]} if fails else {},
                                 delivered_flight_wind_yaw_over_room=float(np.median([x["flight_wind_yaw_over_room"] for x in recs if x["delivered"]])),
                                 failed_flight_wind_yaw_over_room=float(np.median([x["flight_wind_yaw_over_room"] for x in fails])) if fails else np.nan),
               envelope_m1_x3=dict(n=len(env), delivered=sum(e["delivered"] for e in env),
                                   per_mass={f"{m:g}": (sum(e["delivered"] for e in env if abs(e["mass"] - m) < 1e-9), sum(1 for e in env if abs(e["mass"] - m) < 1e-9))
                                             for m in (0.2, 0.25, 0.3, 0.35, 0.4)},
                                   failures=len(env_f), crashes=sum(not e["completed"] for e in env_f),
                                   rotor_at_limit_med_failed=float(np.median([e["rotor_at_limit"] for e in env_f])) if env_f else np.nan,
                                   rotor_at_limit_share_over_20pct=float(np.mean([e["rotor_at_limit"] > 0.2 for e in env_f])) if env_f else np.nan,
                                   tilt_max_med_failed=float(np.median([e["tilt_max"] for e in env_f])) if env_f else np.nan,
                                   t1_med=float(np.median([e["t1"] for e in env_f])) if env_f else np.nan),
               records=recs)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "extreme_wind_diagnosis.json").write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps({k: v for k, v in res["instrumented"].items()}, indent=1, default=lambda x: round(float(x), 3)))
    print(json.dumps(res["envelope_m1_x3"], indent=1, default=lambda x: round(float(x), 3)))
    for x in fails:
        print(f"{x['source'][7:]:4s} {x['traj']:6s} {x['load']} {x['seed']} t1={x['t1']:5.2f} {x['mechanism']:30s} -> {x['verdict']}  "
              f"rp_inf={x['window']['rp_infeasible']:.2f} wind>room={x['window']['wind_yaw_over_room']:.2f} wind>0.32={x['window']['wind_yaw_over_max']:.2f} "
              f"room={x['window']['yaw_room_med']:.3f} windp90={x['window']['wind_yaw_p90']:.3f} cap={x['window']['cap_active']:.2f} hdg={x['window']['heading_err_max']:.0f}")


if __name__ == "__main__":
    main()
# Cups_Y1106
