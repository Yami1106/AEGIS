"""
Gusts-x3 failure diagnosis for 0.2-0.4 kg (correction of the extreme-wind analysis, which used 0.4-0.5 kg): re-fly the 50 envelope
Stage M1 V4 missions at gusts x3 (seeds 330-334, masses 0.20-0.40 kg via parcel_mass, the envelope's flight-seed keys) with the
non-intrusive instrumentation in the archive interpreter, check they reproduce the stored envelope logs bit for bit, then classify.
    <aerial-contact python> Code/paper/v4i_x3med.py run [--workers 4]
    python Code/paper/v4i_x3med.py report
"""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v4i_common as C  # noqa: E402
import v4i_analyze as A  # noqa: E402
import v4i_manifest as MF  # noqa: E402

H = C.H
EXP = "v4i_ac/x3med"
SEEDS, MASSES = tuple(range(330, 335)), (0.20, 0.25, 0.30, 0.35, 0.40)
MKEY = {0.20: 0.2, 0.25: 0.2, 0.30: 0.3, 0.35: 0.4, 0.40: 0.4}


def jobs():
    p = H.method_params("ours", H.load_config())
    return [(EXP, "ours", tr, MKEY[ms], sd, 3.0, p, dict(C.V4, parcel_mass=ms, v4i=dict(instr=True)), f"_V4_m{int(round(ms * 1000))}")
            for tr in C.TRAJS for ms in MASSES for sd in SEEDS]


def report():
    import v4i_medium as MD
    import v4i_extreme as X
    recs, repro = [], 0
    for j in jobs():
        _, meth, tr, lk, sd, w, p, pert, tag = j
        ms = pert["parcel_mass"]
        f = H.OUT / EXP / f"{H.stem(meth, tr, lk, sd, w, tag)}.npz"
        g = H.OUT / "envelope/m1" / f"{H.stem(meth, tr, lk, sd, w, tag)}.npz"
        La, Lb = np.load(f)["log"], np.load(g)["log"]
        repro += int(La.shape == Lb.shape and np.array_equal(La, Lb, equal_nan=True))
        r = C.score_file(f, "v4", "x3", tr, lk, sd)
        X_, _ = A.load_instr(f)
        rec = dict(mass=ms, traj=tr, seed=sd, delivered=r["d"], completed=r["c"])
        if not r["d"]:
            c = MD.classify(X_, r)
            m = X.window_metrics(X_, c["t1"])
            rec.update(t1=c["t1"], mechanism=c["mechanism"], symptom=c["symptom"], window=m, verdict=X.classify(m, c["mechanism"]))
        recs.append(rec)
    fails = [x for x in recs if not x["delivered"]]
    groups = Counter()
    for x in fails:
        v = x["verdict"]
        groups["heading lost, yaw feasible" if v.startswith("recoverable: heading") else "acceleration cap" if v.startswith("limiter")
               else "yaw authority exceeded" if "yaw moment above" in v else "roll / pitch / thrust infeasible" if "roll / pitch" in v
               else "mission: path-end stop" if v.startswith("mission") else "unclear"] += 1
    res = dict(n=len(recs), reproduced_bitwise=repro, delivered=sum(x["delivered"] for x in recs),
               per_mass={f"{m:g}": (sum(x["delivered"] for x in recs if x["mass"] == m), sum(1 for x in recs if x["mass"] == m)) for m in MASSES},
               failures=len(fails), groups=dict(groups), verdicts=dict(Counter(x["verdict"] for x in fails)),
               mechanisms=dict(Counter(x["mechanism"] for x in fails)),
               recoverable_share=(groups["heading lost, yaw feasible"] / max(len(fails), 1),
                                  (groups["heading lost, yaw feasible"] + groups["unclear"]) / max(len(fails), 1)),
               records=recs)
    out = H.ROOT / "Plots" / "medium_payload" / "extreme_wind_diagnosis_02_04.json"
    out.write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps({k: v for k, v in res.items() if k != "records"}, indent=1, default=lambda x: round(float(x), 3)))
    for x in fails:
        print(f"{x['mass']:.2f} {x['traj']:6s} {x['seed']} t1={x['t1']:5.2f} {x['mechanism']:30s} -> {x['verdict']}")


if __name__ == "__main__":
    if sys.argv[1] == "report":
        report()
    else:
        if "aerial-contact" not in sys.executable:
            raise SystemExit("archive interpreter only")
        J = jobs()
        MF.verify_jobs(J)
        w = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 4
        H.run_jobs(J, w, "v4i_x3med")
# Cups_Y1106
