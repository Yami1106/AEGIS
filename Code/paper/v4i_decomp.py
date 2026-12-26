"""
prior03_w decomposition (protocol amendments 1-2): 2 x 2 factorial (prior: none / 0.3 kg; wrist: 0 / 0.6 rad) on paired missions.
    python Code/paper/v4i_decomp.py genesis|ac      -> Plots/v4_internal/decomp_<env>.json (+ printed tables)
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v4i_common as C  # noqa: E402
import v4i_analyze as A  # noqa: E402
import v4i_eval as E  # noqa: E402

ARMS = {"genesis": {"neither": ("v4i/decomp", "neither"), "prior_only": ("v4i/decomp", "prior_only"), "wrist_only": ("v4i/decomp", "wrist_only"),
                    "both": None},
        "ac": {k: ("v4i_ac/eval", k) for k in ("neither", "prior_only", "wrist_only")} | {"both": ("v4i_ac/eval", "v4")}}


def mech(X):
    t = X["t"]
    out = {}
    hand = A.score_kernel(A.ddt(A.ddt(A.V(X, "hx", "hy", "hz"))))
    mag = np.linalg.norm(hand, axis=1) / 9.81
    for nm, (a, b) in {"grasp": (5.0, 5.55), "transition": (5.55, 7.0), "carry": (7.0, min(t[-1], 18.4))}.items():
        w = (t >= a) & (t < b)
        if w.sum() < 50:
            continue
        out[f"{nm}_acc_peak"] = float(mag[w].max())
        out[f"{nm}_acc_rms"] = float(np.sqrt(np.mean(mag[w] ** 2)))
        out[f"{nm}_wy_rms"] = float(np.std(X["wy"][w]))
        out[f"{nm}_wx_rms"] = float(np.std(X["wx"][w]))
        out[f"{nm}_Mh_y_peak"] = float(np.max(np.abs(A.lp(X["Mh_y"], 10.0)[w])))
        out[f"{nm}_q2_dev"] = float(np.max(np.abs(X["q2"][w] - X["qr2"][w])))
        out[f"{nm}_reach_cm"] = float(100 * np.median(np.hypot(X["rbx"][w], X["rby"][w])))
    m = A.mech_metrics(X, 0.0)
    out.update({k: m.get(k, np.nan) for k in ("thrust_dev_weigh", "hand_az_weigh", "yaw_clip", "head_err_rms")})
    return out


def rows(exp, key, conds):
    R = []
    for cn in conds:
        for tr in C.TRAJS:
            for l in C.LOADS3:
                for sd in C.SEEDS:
                    if exp is None:                                   # genesis 'both' = V4 reference (fail + eval ref)
                        f = C.path_of("v4i/fail", "v4", cn, tr, l, sd)
                    else:
                        f = C.path_of(exp, key, cn, tr, l, sd)
                    r = C.score_file(f, key, cn, tr, l, sd)
                    try:
                        X, _ = A.load_instr(f)
                        r.update(mech(X))
                    except Exception:
                        pass
                    R.append(r)
    return R


def main(env):
    conds = E.EVAL_CONDS if env == "genesis" else C.PAY_CONDS
    T = {k: rows(*(v if v else (None, "v4")), conds) for k, v in ARMS[env].items()}
    res = dict(env=env, n=len(T["both"]), delivered={}, effects={}, mech={})
    for k, R in T.items():
        res["delivered"][k] = dict(all=sum(r["d"] for r in R), completed=sum(r["c"] for r in R),
                                   **{f"{l:g}": sum(r["d"] for r in R if r["load"] == l) for l in C.LOADS3})
    # paired 2x2 effects per mission: prior main effect, wrist main effect, interaction
    def eff(sel):
        d = {k: np.array([float(r["d"]) for r in T[k] if sel(r)]) for k in T}
        prior = 0.5 * ((d["prior_only"] - d["neither"]) + (d["both"] - d["wrist_only"]))
        wrist = 0.5 * ((d["wrist_only"] - d["neither"]) + (d["both"] - d["prior_only"]))
        inter = (d["both"] - d["wrist_only"]) - (d["prior_only"] - d["neither"])
        keys = [(r["seed"], r["traj"], r["load"]) for r in T["both"] if sel(r)]
        uk = sorted(set(keys)); ix = np.array([uk.index(k) for k in keys])
        rng = np.random.default_rng(0)
        out = {}
        for nm, v in (("prior", prior), ("wrist", wrist), ("interaction", inter), ("both_vs_neither", d["both"] - d["neither"])):
            bs = []
            for _ in range(4000):
                pick = rng.choice(len(uk), len(uk))
                m = np.concatenate([np.nonzero(ix == p)[0] for p in pick])
                bs.append(100 * v[m].mean())
            out[nm] = (float(100 * v.mean()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5)))
        return out
    res["effects"]["all"] = eff(lambda r: True)
    for l in C.LOADS3:
        res["effects"][f"{l:g}"] = eff(lambda r, l=l: r["load"] == l)
    keys = [k for k in T["both"][0] if k.startswith(("grasp_", "transition_", "carry_")) or k in ("thrust_dev_weigh", "hand_az_weigh", "yaw_clip", "head_err_rms")]
    for l in C.LOADS3:
        res["mech"][f"{l:g}"] = {k: {a: float(np.nanmedian([r.get(k, np.nan) for r in T[a] if r["load"] == l])) for a in T} for k in keys}
    (C.PLOTS / f"decomp_{env}.json").write_text(json.dumps(res, indent=1))
    print(f"== {env}: {res['n']} paired missions per arm")
    for k, v in res["delivered"].items():
        print(f"  {k:11s} {v}")
    for g, e in res["effects"].items():
        print(f"  effects ({g}): " + "  ".join(f"{nm} {m:+.1f} pp [{lo:+.1f}, {hi:+.1f}]" for nm, (m, lo, hi) in e.items()))
    for l in C.LOADS3:
        print(f"  mechanism medians, {l:g} kg (neither / prior / wrist / both):")
        for k, v in res["mech"][f"{l:g}"].items():
            print(f"     {k:24s} " + " / ".join(f"{v[a]:.3f}" for a in ("neither", "prior_only", "wrist_only", "both")))


if __name__ == "__main__":
    main(sys.argv[1])
# Cups_Y1106
