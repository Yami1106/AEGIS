"""
Medium-payload (0.2-0.4 kg) failure analysis of canonical V4 (Plots/medium_payload/medium_payload_failure_analysis.md). Analysis only.
Instrumented canonical-V4 flights (archive interpreter): M3 Stage 1 V4 arm (seeds 300-304), Stage A (310-314), yaw study (305-309),
heading test V4 arm (315-319, when flown). Harness-log-only sets (battery, envelope M1 / M2) give symptom timing only.
    python Code/paper/v4i_medium.py
"""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v4i_common as C  # noqa: E402
import v4i_analyze as A  # noqa: E402
import v4i_m3 as M  # noqa: E402
import v4i_yaw as Y  # noqa: E402

H, G = C.H, 9.81
OUT = H.ROOT / "Plots" / "medium_payload"
MED = (0.2, 0.3, 0.4)
FIX = {"heading_loss": "heading-reference management (gradual recovery / target hold): under test",
       "path_end_braking": "smooth the reference stop (the mission's zigzag velocity step): mission-layer, or a V4-side command limiter",
       "pickup_transient": "grasp-instant handling (prior already in V4)", "reach_or_mass_transition": "reach / weighing transition (prior already; bounded posture closed)",
       "rotor_saturation": "allocation / thrust margin", "limiter_saturated_translation": "acceleration-cap level or allocation of the cap budget",
       "body_rotation": "attitude loop / damping", "translation_vertical": "vertical / thrust transient", "translation_horizontal": "gust rejection (observer, feedback)",
       "arm_induced": "arm damping / posture", "unresolved": "-"}


def instr_sets():
    hdg = [k for k in M.mission_keys((315, 316, 317, 318, 319))]
    return {"m3_stage1": ("v4i_ac/m3", M.mission_keys((300, 301, 302, 303, 304))),
            "stageA": ("v4i_ac/eval", [(cn, tr, l, sd) for cn in C.PAY_CONDS for tr in C.TRAJS for l in C.LOADS3 for sd in C.SEEDS]),
            "yaw_study": ("v4i_ac/yaw", [(cn, tr, l, sd) for cn in Y.CONDS for tr in C.TRAJS for l in Y.LOADS for sd in Y.SEEDS]),
            "hdg_v4": ("v4i_ac/hdg", hdg)}


def classify(X, r):
    t = X["t"]
    if r["c"]:
        t1, kind = r["onset"], "exceedance"
    else:
        cands = [x for x in (r["fail_t"], r["onset"]) if np.isfinite(x)]
        t1 = min(cands); kind = "exceedance" if np.isfinite(r["onset"]) and r["onset"] <= r["fail_t"] else "crash"
    win = (t >= t1 - 1.0) & (t <= t1)
    w2 = (t >= t1 - 0.3) & (t <= t1 + 0.05)
    psi = np.arctan2(2 * (X["qw"] * X["qz"] + X["qx"] * X["qy"]), 1 - 2 * (X["qy"] ** 2 + X["qz"] ** 2))
    he = np.degrees(np.abs(np.angle(np.exp(1j * (psi - X["psi_cmd"])))))
    yclip = float(np.mean((np.abs(X["Mfin_z"] - X["Mach_z"]) > 1e-3)[win])) if win.any() else np.nan
    rpsat = float(np.mean(((np.abs(np.column_stack([X["Mfin_x"] - X["Mach_x"], X["Mfin_y"] - X["Mach_y"]])).max(1) > 1e-3)
                           | (np.abs(X["f"] - X["f_ach"]) > 1e-2))[win])) if win.any() else np.nan
    cap = float(np.mean((X["acc_dem"] > 0.40 * G)[win])) if win.any() else np.nan
    mh = X["m_hat"]
    i1 = min(max(int(np.searchsorted(t, t1)), 1), len(t) - 1)
    jumps = np.nonzero(np.abs(np.diff(mh)) > 0.03)[0]
    dm = float(t1 - t[jumps[jumps < i1][-1]]) if np.any(jumps < i1) else np.nan
    Ts, a = A._terms(X)
    j = int(np.argmax(np.linalg.norm(a[w2], axis=1))) + int(np.nonzero(w2)[0][0]) if w2.any() else i1
    am = a[j]
    sh = {k: float(v[j] @ am / max(am @ am, 1e-9)) for k, v in Ts.items()}
    vert = float(abs(am[2]) / max(np.linalg.norm(am), 1e-9))
    phase = ("grasp 5.0-5.5 s" if 5.0 <= t1 < 5.5 else "reach / weighing 5.5-7 s" if 5.5 <= t1 < 7 else
             "path end" if (r["traj"] == "zigzag" and 18.45 <= t1 <= 19.0) else "carrying" if t1 >= 7 else "before grasp")
    dom = max(("translation", "body_rotation", "arm_relative"), key=lambda k: sh[k])
    symptom = f"{kind}; peak dominated by {dom}" + (" (vertical)" if dom == "translation" and vert > 0.5 else "") + f"; {phase}"
    if r["traj"] == "zigzag" and 18.45 <= t1 <= 19.0 and kind == "exceedance":
        mech = "path_end_braking"
    elif 5.0 <= t1 < 5.5:
        mech = "pickup_transient"
    elif 5.5 <= t1 < 7.0 and np.isfinite(dm) and dm < 0.4:
        mech = "reach_or_mass_transition"
    elif win.any() and np.max(he[win]) > 60 and yclip > 0.25:
        mech = "heading_loss"
    elif rpsat > 0.2:
        mech = "rotor_saturation"
    elif cap > 0.5 and sh["translation"] > 0.4:
        mech = "limiter_saturated_translation"
    elif sh["body_rotation"] > 0.5:
        mech = "body_rotation"
    elif sh["arm_relative"] > 0.5:
        mech = "arm_induced"
    elif sh["translation"] > 0.5:
        mech = "translation_vertical" if vert > 0.5 else "translation_horizontal"
    else:
        mech = "unresolved"
    return dict(kind=kind, t1=float(t1), symptom=symptom, mechanism=mech, heading_err_max=float(np.max(he[win])) if win.any() else np.nan,
                yaw_clip=yclip, rp_sat=rpsat, cap_active=cap, mass_step_before=dm, shares=sh, vert_share=vert)


def harness_only_sets():
    """symptom timing from harness logs (no controller internals)."""
    out = {}
    import v4i_battery as B
    for bk in B.BATTERY:
        pass
    rows = []
    for m in B.missions("v4"):
        bk, w, tr, l, sd = m
        if l not in MED:
            continue
        r = B.score("v4", m)
        rows.append((f"battery_{bk}_w{w:g}", tr, r))
    for sub in ("m1", "m2"):
        import glob
        for f in glob.glob(str(H.OUT / "envelope" / sub / "ours_V4_*.npz")):
            name = Path(f).name
            tr = "zigzag" if "_zigzag_" in name else "line"
            r = C.score_file(f, "v4", sub, tr, 0, 0)
            rows.append((f"envelope_{sub}", tr, r))
    cnt = Counter()
    per = Counter()
    for nm, tr, r in rows:
        grp = nm.split("_w")[0] if nm.startswith("battery") else nm
        per[(grp, "n")] += 1
        if r["d"]:
            continue
        per[(grp, "fail")] += 1
        t1 = min([x for x in (r["onset"], r["fail_t"]) if np.isfinite(x)] or [99])
        ph = ("grasp" if 5.0 <= t1 < 5.5 else "reach/weighing" if 5.5 <= t1 < 7 else "path end" if (tr == "zigzag" and 18.45 <= t1 <= 19.0)
              else "carrying" if t1 >= 7 else "before grasp")
        cnt[(grp, ph, "crash" if not r["c"] else "exceedance")] += 1
    return {f"{k[0]}|{k[1]}|{k[2]}": v for k, v in cnt.items()}, {f"{k[0]}|{k[1]}": v for k, v in per.items()}


def main():
    recs = []
    for nm, (exp, ks) in instr_sets().items():
        for k in ks:
            if k[2] not in MED:
                continue
            f = C.path_of(exp, "v4", *k)
            if not f.exists():
                continue
            r = C.score_file(f, "v4", *k)
            if r["d"]:
                recs.append(dict(source=nm, cond=k[0], traj=k[1], load=k[2], seed=k[3], delivered=True))
                continue
            X, _ = A.load_instr(f)
            recs.append(dict(source=nm, cond=k[0], traj=k[1], load=k[2], seed=k[3], delivered=False, completed=r["c"], **classify(X, r)))
    fails = [x for x in recs if not x["delivered"]]
    mech = Counter(x["mechanism"] for x in fails)
    by_load = {str(l): dict(Counter(x["mechanism"] for x in fails if x["load"] == l)) for l in MED}
    by_cond = {}
    for x in fails:
        by_cond.setdefault(x["cond"], Counter())[x["mechanism"]] += 1
    hc, hn = harness_only_sets()
    res = dict(n_missions=len(recs), n_failed=len(fails), mechanism_counts=dict(mech), by_load=by_load,
               by_condition={k: dict(v) for k, v in by_cond.items()}, fixes={m: FIX[m] for m in mech},
               harness_only_symptoms=hc, harness_only_totals=hn, failures=fails)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "medium_payload_failures.json").write_text(json.dumps(res, indent=1, default=float))
    print(f"instrumented medium-payload missions {len(recs)}, failed {len(fails)}")
    for m, n in mech.most_common():
        print(f"  {m:32s} {n:3d}   fix: {FIX[m]}")
    print("by load", by_load)
    print("by condition", {k: dict(v) for k, v in by_cond.items()})
    print("harness-only totals", hn)
    print("harness-only symptoms", hc)


if __name__ == "__main__":
    main()
# Cups_Y1106
