"""
V4 internal-improvement study: paired development evaluation (Plots/v4_internal/V4_improvement_protocol.md, committed before any
candidate flight on these missions). Development seeds 310-314 only. Every flight through harness.run_jobs (shared CPU budget).

    python Code/paper/v4i_eval.py ref    [--workers 12]   # V4 on the moderate-gust missions (the gust-x2 / no-payload V4 arm is v4i/fail)
    python Code/paper/v4i_eval.py single [--workers 12]   # each candidate alone (M1, M2, M3), all evaluation missions
    python Code/paper/v4i_eval.py report                  # -> Plots/v4_internal/V4_improvement_results.md / .json
    python Code/paper/v4i_eval.py combo  [--workers 12]   # only if the protocol's combination rule allows it
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v4i_common as C  # noqa: E402
import v4i_analyze as A  # noqa: E402
import v4i_manifest as MF  # noqa: E402

H = C.H
C.CONDS.setdefault("nominal_g1", (1.0, lambda r: {}))
EVAL_CONDS = C.PAY_CONDS + ("nominal_g1",)                 # 150 payload missions per arm
ALL_CONDS = EVAL_CONDS + ("nopayload",)                     # + 10 no-payload
REF_EXP, EVAL_EXP = "v4i/fail", "v4i/eval"
CANDS = {
    "M1": dict(mc_frame="body"),                                        # body-frame arm-momentum derivative
    "M2": dict(handover_est=True),                                      # observer weight handover at estimate-driven mass steps
    "M3": None,                                                         # filled from the protocol (heading-loop candidate)
}
M3_CHOICE = json.loads((C.PLOTS / "m3_choice.json").read_text()) if (C.PLOTS / "m3_choice.json").exists() else None
if M3_CHOICE:
    CANDS["M3"] = M3_CHOICE["spec"]


# prior03_w decomposition (protocol amendment 1): declared NON-V4 reference arms, each dropping part of the handling layer
DECOMP = {"neither": dict(drop="handling"),                                  # V4_PERT alone: original mass handling, original wrist
          "prior_only": dict(handling=dict(C.PRIOR, wrist=0.0)),             # 0.3 kg prior until the weighing, no carrying wrist
          "wrist_only": dict(handling=dict(C.PRIOR, prior=None))}            # carrying wrist 0.6 rad, no prior (= v4mon_w)


def decomp_jobs():
    out = []
    for k, d in DECOMP.items():
        for j in C.jobs("v4i/decomp", k, EVAL_CONDS, v4i=dict(instr=True)):
            p = dict(j[7])
            if d.get("drop"):
                p.pop(d["drop"])
            else:
                p["handling"] = dict(d["handling"])
                if p["handling"].get("prior") is None:
                    p["handling"].pop("prior", None)
            out.append(j[:7] + (p,) + j[8:])
    return out


# Amendment 2: replication in the archive's interpreter (aerial-contact venv), Stage A missions (120 gust-x2 + 10 no-payload)
AC_EXP = "v4i_ac/eval"
AC_PAY = C.PAY_CONDS


def ac_jobs():
    out = C.jobs(AC_EXP, "v4", AC_PAY + ("nopayload",), v4i=dict(instr=True))
    for k in ("M1", "M2", "M3"):
        out += C.jobs(AC_EXP, k, AC_PAY + ("nopayload",), v4i=dict(CANDS[k], instr=True))
    dec = []
    for k, d in DECOMP.items():
        for j in C.jobs(AC_EXP, k, AC_PAY, v4i=dict(instr=True)):
            p = dict(j[7])
            if d.get("drop"):
                p.pop(d["drop"])
            else:
                p["handling"] = dict(d["handling"])
                if p["handling"].get("prior") is None:
                    p["handling"].pop("prior", None)
            dec.append(j[:7] + (p,) + j[8:])
    return out, dec


def ref_jobs():
    return C.jobs(REF_EXP, "v4", ("nominal_g1",), v4i=dict(instr=True))


def cand_jobs(keys):
    out = []
    for k in keys:
        out += C.jobs(EVAL_EXP, k, ALL_CONDS, v4i=dict(CANDS[k], instr=True))
    return out


def rows(exp, key, conds):
    out = []
    for cn in conds:
        for tr in C.TRAJS:
            for l in (C.LOADS3 if cn != "nopayload" else (0.1,)):
                for sd in C.SEEDS:
                    f = C.path_of(exp, key, cn, tr, l, sd)
                    r = C.score_file(f, key, cn, tr, l, sd) if f.exists() else None
                    if r is not None:
                        try:
                            X, z = A.load_instr(f)
                            r.update(A.mech_metrics(X, l))
                            r["ctrl_us"] = float(np.median(X["ctrl_us"]))
                        except Exception:
                            pass
                    out.append(r)
    return out


def report(keys=("M1", "M2", "M3")):
    from scipy.stats import wilcoxon
    ref = rows(REF_EXP, "v4", EVAL_CONDS)
    ref0 = rows(REF_EXP, "v4", ("nopayload",))
    res, single_p = {}, []
    for k in keys:
        cand = rows(EVAL_EXP, k, EVAL_CONDS)
        cand0 = rows(EVAL_EXP, k, ("nopayload",))
        pairs = [(a, b) for a, b in zip(ref, cand) if a is not None and b is not None]
        if len(pairs) < len(ref):
            print(k, f"incomplete ({len(pairs)} of {len(ref)})")
            continue
        A_, B_ = [p[0] for p in pairs], [p[1] for p in pairs]
        w, lo, p = C.mcnemar(A_, B_)
        d, dl, du = C.cluster_boot(A_, B_)
        per = {str(l): (sum(r["d"] for r in A_ if r["load"] == l), sum(r["d"] for r in B_ if r["load"] == l)) for l in C.LOADS3}
        percond = {cn: (sum(r["d"] for r in A_ if r["cond"] == cn), sum(r["d"] for r in B_ if r["cond"] == cn)) for cn in EVAL_CONDS}
        med = lambda v, f: float(np.nanmedian([x.get(f, np.nan) for x in v]))  # noqa: E731
        mean = lambda v, f: float(np.nanmean([x.get(f, np.nan) for x in v]))  # noqa: E731
        o = dict(n=len(pairs), d_ref=sum(r["d"] for r in A_), d=sum(r["d"] for r in B_), wins=w, losses=lo, p=p, boot=(d, dl, du), per_load=per,
                 per_cond=percond, c_ref=sum(r["c"] for r in A_), c=sum(r["c"] for r in B_),
                 reach_ref=sum(r["reach_end"] for r in A_), reach=sum(r["reach_end"] for r in B_),
                 rmse_all=(med(A_, "rmse_all"), med(B_, "rmse_all")),
                 rmse_both=(float(np.median([a["rmse"] for a, b in pairs if a["c"] and b["c"]])), float(np.median([b["rmse"] for a, b in pairs if a["c"] and b["c"]]))),
                 sat=(mean(A_, "sat"), mean(B_, "sat")), nopay_rmse=(med(ref0, "rmse"), med(cand0, "rmse")),
                 nopay_c=(sum(r["c"] for r in ref0), sum(r["c"] for r in cand0)), ctrl_us=(med(A_, "ctrl_us"), med(B_, "ctrl_us")),
                 peak=(med(A_, "peak"), med(B_, "peak")), sus=(med(A_, "sus"), med(B_, "sus")),
                 over=(sum(r["over"] for r in A_), sum(r["over"] for r in B_)))
        for f in ("yaw_clip", "Mz_hf", "Mx_hf", "thrust_dev_weigh", "hand_az_weigh", "yaw_int_clamp", "head_err_rms", "wz_rms"):
            a = np.array([x.get(f, np.nan) for x in A_]); b = np.array([x.get(f, np.nan) for x in B_])
            ok = np.isfinite(a) & np.isfinite(b)
            pw = float(wilcoxon(b[ok], a[ok], alternative="less").pvalue) if ok.sum() > 10 and np.any(a[ok] != b[ok]) else np.nan
            o[f] = (float(np.median(a[ok])) if ok.any() else np.nan, float(np.median(b[ok])) if ok.any() else np.nan, pw)
        res[k] = o
        single_p.append(p)
    if single_p:
        hp = C.holm(single_p)
        for k, h in zip([k for k in keys if k in res], hp):
            res[k]["p_holm"] = h
    (C.PLOTS / "v4_improvement_results.json").write_text(json.dumps(res, indent=1, default=float))
    for k, o in res.items():
        print(k, json.dumps(o, default=lambda x: round(float(x), 4)))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["ref", "single", "report", "combo", "decomp", "verify", "ac"])
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--keys", default="M1,M2,M3")
    a = ap.parse_args()
    if a.what == "ref":
        J = ref_jobs(); MF.verify_jobs(J)
        H.run_jobs(J, a.workers, "v4i_eval_ref")
    elif a.what == "single":
        J = cand_jobs(a.keys.split(",")); MF.verify_jobs(J)
        H.run_jobs(J, a.workers, "v4i_eval_single")
    elif a.what == "ac":
        import sys as _s
        if "aerial-contact" not in _s.executable:
            raise SystemExit(f"amendment 2 runs only in the aerial-contact interpreter, not {_s.executable}")
        J, Dj = ac_jobs(); MF.verify_jobs(J); MF.verify_jobs(Dj, allow_missing=("handling",))
        H.run_jobs(J + Dj, a.workers, "v4i_ac")
    elif a.what == "decomp":
        J = decomp_jobs(); MF.verify_jobs(J, allow_missing=("handling",))
        H.run_jobs(J, a.workers, "v4i_decomp")
    elif a.what == "verify":                                           # the stored flights' own settings, re-checked from disk
        import glob
        n = 0
        for f in glob.glob(str(H.OUT / "v4i" / "eval" / "*.npz")) + glob.glob(str(H.OUT / "v4i" / "fail" / "*.npz")):
            z = np.load(f, allow_pickle=False)
            MF.verify(json.loads(str(z["pert"])), "ours", json.loads(str(z["params"])), label=f); n += 1
        print(f"stored flights verified against canonical V4: {n}")
    elif a.what == "report":
        report(tuple(a.keys.split(",")))
    else:
        raise SystemExit("combination: see protocol; run only if allowed")


if __name__ == "__main__":
    main()
# Cups_Y1106
