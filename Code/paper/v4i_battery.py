"""
Like-for-like disturbance battery (Plots/v4_internal/V4_fair_battery_protocol.md). Archive interpreter only.
    <aerial-contact python> Code/paper/v4i_battery.py run [--workers 8]
    python Code/paper/v4i_battery.py report
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v4i_common as C  # noqa: E402
import v4i_manifest as MF  # noqa: E402

H, E = C.H, C.E
EXP = "v4i_ac/battery"
SEEDS, LOADS5, WINDS = (300, 301, 302, 303, 304), (0.1, 0.2, 0.3, 0.4, 0.5), (1.0, 2.0)
_FWD, _SIDE = np.array([0.812, 0.0, -0.583]), np.array([0.0, 1.0, 0.0])
BATTERY = {                                                     # identical to v5_dev.BATTERY
    "torque_const": lambda r: dict(torque_dist=dict(const=0.10)),
    "torque_osc": lambda r: dict(torque_dist=dict(amp=0.10, freq=(0.5, 3.0))),
    "motor_imbalance": lambda r: dict(motor_err=0.10),
    "offset_payload": lambda r: dict(payload_com=list(0.04 * (np.cos(r) * _FWD + np.sin(r) * _SIDE))),
    "combined": lambda r: dict(torque_dist=dict(const=0.06, amp=0.05, freq=(0.5, 3.0)), motor_err=0.10,
                               payload_com=list(0.03 * (np.cos(r) * _FWD + np.sin(r) * _SIDE))),
}


def specs():
    cfg = H.load_config()
    nm = json.loads((H.OUT / "nmpc_track_setting.json").read_text())
    shared = dict(E.BASE_PERT, handling=dict(C.PRIOR))
    return {"v4": ("ours", H.method_params("ours", cfg), dict(C.V4)),
            "l1P": ("l1", H.method_params("l1", cfg), shared), "indiP": ("indi", H.method_params("indi", cfg), shared),
            "nmpcP": ("nmpc", nm, shared)}


def missions(key):
    out = []
    for bk in BATTERY:
        for w in WINDS:
            for tr in C.TRAJS:
                for l in LOADS5:
                    for sd in SEEDS:
                        if key == "nmpcP" and not (w == 2.0 and l >= 0.3):
                            continue
                        out.append((bk, w, tr, l, sd))
    return out


def jobs():
    S, J = specs(), {}
    for k, (meth, p, base) in S.items():
        J[k] = [(EXP, meth, tr, l, sd, w, p, dict(base, **BATTERY[bk](C.offset_angle(sd, tr, l))), f"_{k}_{bk}") for bk, w, tr, l, sd in missions(k)]
    return J


def score(k, m):
    bk, w, tr, l, sd = m
    meth = specs()[k][0]
    f = H.OUT / EXP / f"{H.stem(meth, tr, l, sd, w, f'_{k}_{bk}')}.npz"
    r = C.score_file(f, k, bk, tr, l, sd)
    r["wind"] = w
    return r


def report():
    T = {k: {m: score(k, m) for m in missions(k)} for k in specs()}
    out = {}
    for bk in list(BATTERY) + ["pooled"]:
        o = {}
        for k in specs():
            ms = [m for m in T[k] if bk == "pooled" or m[0] == bk]
            o[k] = dict(n=len(ms), d=sum(T[k][m]["d"] for m in ms), c=sum(T[k][m]["c"] for m in ms))
        comps = {}
        for k in ("l1P", "indiP", "nmpcP"):
            ms = [m for m in T[k] if bk == "pooled" or m[0] == bk]
            A_ = [T["v4"][m] for m in ms]; B_ = [T[k][m] for m in ms]
            w_, lo, p = C.mcnemar(B_, A_)                       # wins for V4
            d, dl, du = C.cluster_boot(B_, A_)
            comps[k] = dict(n=len(ms), v4=sum(r["d"] for r in A_), comp=sum(r["d"] for r in B_), v4_wins=w_, v4_losses=lo, p=p, diff=(d, dl, du))
        hp = C.holm([comps[k]["p"] for k in comps])
        for k, h in zip(comps, hp):
            comps[k]["p_holm"] = h
        o["vs"] = comps
        out[bk] = o
    best = max(("l1P", "indiP"), key=lambda k: out["pooled"]["vs"][k]["comp"])
    c = out["pooled"]["vs"][best]
    out["like_for_like_claim"] = dict(best_shared=best, allowed=bool(c["diff"][0] > 0 and c["diff"][1] > 0 and c["p_holm"] < 0.05))
    (C.PLOTS / "fair_battery.json").write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(out, indent=1, default=lambda x: round(float(x), 3)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["run", "report"])
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    if a.what == "report":
        report()
        return
    if "aerial-contact" not in sys.executable:
        raise SystemExit("archive interpreter only")
    J = jobs()
    MF.verify_jobs(J["v4"])
    H.run_jobs(J["v4"] + J["l1P"] + J["indiP"] + J["nmpcP"], a.workers, "v4i_battery")


if __name__ == "__main__":
    main()
# Cups_Y1106
