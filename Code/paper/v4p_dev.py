"""
V4-P development runs (Plots/v4p/V4P_protocol.md). Every flight goes through harness.run_jobs (shared CPU-token budget); development
seeds 310-314 only (the W1 Stage A missions).

    python Code/paper/v4p_dev.py isolation               # paired isolation check (one mission) -> Plots/v4p/v4p_isolation.md
    python Code/paper/v4p_dev.py phase1 [--workers 12]   # V4 vs V4-P, 130 missions each
    python Code/paper/v4p_dev.py phase1_report           # -> Plots/v4p/v4p_phase1.md / .json (acceptance A1-A4)
    python Code/paper/v4p_dev.py phase2 / phase2_report  # only if Phase 1 passed
    python Code/paper/v4p_dev.py phase3 / phase3_report  # only if Phase 1 passed
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import harness as H  # noqa: E402
import score as S  # noqa: E402
import experiments as E  # noqa: E402

PLOTS = H.ROOT / "Plots" / "v4p"
G = 9.81
LEVER = 0.33
SEEDS, TRAJS, LOADS3 = tuple(range(310, 315)), ("line", "zigzag"), (0.1, 0.3, 0.5)
_FWD, _SIDE = np.array([0.812, 0.0, -0.583]), np.array([0.0, 1.0, 0.0])
CONDS = {
    "nominal": (2.0, lambda r: {}),
    "torque_const": (2.0, lambda r: dict(torque_dist=dict(const=0.10))),
    "torque_osc": (2.0, lambda r: dict(torque_dist=dict(amp=0.10, freq=(0.5, 3.0)))),
    "combined": (2.0, lambda r: dict(torque_dist=dict(const=0.06, amp=0.05, freq=(0.5, 3.0)), motor_err=0.10,
                                     payload_com=list(0.03 * (np.cos(r) * _FWD + np.sin(r) * _SIDE)))),
    "nopayload": (1.0, lambda r: dict(parcel_mass=0.0)),
}
PAY_CONDS = ("nominal", "torque_const", "torque_osc", "combined")
BP = {"bounded_posture": {"a_arm": 0.15 * G}}
PRIOR = dict(E.TIMING_METHODS["prior03_w"]["handling"])
ORACLE = dict(E.TIMING_METHODS["oracle_m"]["handling"])


def _ml(kind):
    return {"handling": dict(PRIOR, ml=dict(h=0.1, kind=kind)), "grasp_log": True}


def ctrl_spec(key, cfg):
    """key -> (method, params, pert without the mission condition)."""
    v4 = dict(E.V4_PERT, handling=dict(PRIOR))
    specs = {
        "v4": ("ours", H.method_params("ours", cfg), v4),
        "v4p": ("ours", H.method_params("ours", cfg), dict(v4, **BP)),
        "v4_phy": ("ours", H.method_params("ours", cfg), dict(E.V4_PERT, **_ml("physics_eq"))),
        "v4_res": ("ours", H.method_params("ours", cfg), dict(E.V4_PERT, **_ml("residual"))),
        "v4_orc": ("ours", H.method_params("ours", cfg), dict(E.V4_PERT, handling=dict(ORACLE))),
        "v4p_phy": ("ours", H.method_params("ours", cfg), dict(E.V4_PERT, **_ml("physics_eq"), **BP)),
        "v4p_res": ("ours", H.method_params("ours", cfg), dict(E.V4_PERT, **_ml("residual"), **BP)),
        "v4p_orc": ("ours", H.method_params("ours", cfg), dict(E.V4_PERT, handling=dict(ORACLE), **BP)),
    }
    nm = json.loads((H.OUT / "nmpc_track_setting.json").read_text())
    for b, (m, p) in {"nmpc_track": ("nmpc", nm), "l1": ("l1", H.method_params("l1", cfg)), "indi": ("indi", H.method_params("indi", cfg))}.items():
        specs[b] = (m, p, dict(E.BASE_PERT))
        specs[b + "_p"] = (m, p, dict(E.BASE_PERT, **BP))
    return specs[key]


def method_of(key):
    return {"nmpc_track": "nmpc", "nmpc_track_p": "nmpc", "l1": "l1", "l1_p": "l1", "indi": "indi", "indi_p": "indi"}.get(key, "ours")


def _offset_angle(seed, traj, load):
    return float(np.random.default_rng(H.flight_seed(traj, load, seed) + 555).uniform(0, 2 * np.pi))


def jobs_for(exp, keys, conds, loads=LOADS3, cfg=None):
    cfg = cfg or H.load_config()
    out = []
    for k in keys:
        meth, p, base = ctrl_spec(k, cfg)
        for cn in conds:
            w, fn = CONDS[cn]
            for tr in TRAJS:
                for l in loads:
                    for sd in SEEDS:
                        out.append((exp, meth, tr, l, sd, w, p, dict(base, v4p_log=True, **fn(_offset_angle(sd, tr, l))), f"_{k}_{cn}"))
    return out


def mission_jobs(exp, keys):
    return jobs_for(exp, keys, PAY_CONDS) + jobs_for(exp, keys, ("nopayload",), loads=(0.1,))


# ------------------------------------------------------------------ scoring
def _posture_metrics(P):
    """Posture log rows [t, phi_ref, goal, phi_ref'', q2_ref, q2_true] -> (commanded peak (g), goal-change time, posture time)."""
    t = P[:, 0]
    w = (t >= 5.55) & (t <= 7.0)
    cmd_peak = float(np.max(LEVER * np.abs(P[w, 3]))) / G if w.any() else np.nan
    g0 = P[np.searchsorted(t, 5.55), 2] if t[-1] > 5.55 else np.nan
    after = np.nonzero((t >= 5.6) & (np.abs(P[:, 2] - g0) >= 0.1))[0]
    if not len(after):
        return cmd_peak, np.nan, np.nan, False
    i0 = after[0]
    goal = P[-1, 2]
    real = P[:, 1] + (P[:, 4] - P[:, 5])
    ok = np.abs(real - goal) < 0.05
    run = 0
    for i in range(i0, len(t)):
        run = run + 1 if ok[i] else 0
        if run >= 20:
            return cmd_peak, float(t[i0]), float(t[i - 19] - t[i0]), True
    return cmd_peak, float(t[i0]), np.nan, True


def load_one(exp, key, cn, tr, l, sd):
    w = CONDS[cn][0]
    f = H.OUT / exp / f"{H.stem(method_of(key), tr, l, sd, w, f'_{key}_{cn}')}.npz"
    with np.load(f, allow_pickle=False) as z:
        L = z["log"].astype(float)
        ft, bu = float(z["floor_t"]), bool(z["blew_up"])
        E_ = float(z["energy"]) if "energy" in z else np.nan
        cm = float(z["ctrl_ms_mean"]) if "ctrl_ms_mean" in z else np.nan
        P = z["posture"].astype(float) if "posture" in z else np.zeros((0, 6))
    r = dict(key=key, cond=cn, traj=tr, load=l, seed=sd, energy=E_, ctrl_ms=cm)
    if not len(L):
        return dict(r, d=False, c=False, over=False, rmse=np.nan, sat=np.nan, dur=np.nan, reach_end=False, onset=np.nan, peak=np.nan,
                    rms=np.nan, cmd_peak=np.nan, t_goal=np.nan, t_post=np.nan, has_change=False)
    fail = S.fail_time(L, ft, bu, dist=1.0)
    d = bool(S.delivered(L, ft, bu, dist=1.0))
    e = np.linalg.norm(L[:, 1:4] - L[:, 4:7], axis=1)
    sel = L[:, 0] >= 2.0
    de = np.linalg.norm(L[:, 1:4] - L[-1, 4:7], axis=1)
    out_ = np.nonzero(de > 0.15)[0]
    dur = float(L[out_[-1] + 1, 0]) if len(out_) and out_[-1] + 1 < len(L) else (np.nan if len(out_) else float(L[0, 0]))
    g = L[:, 9] / G
    over = np.nan_to_num(g) > 0.5
    onset, run = np.nan, 0
    for i, o in enumerate(over):
        run = run + 1 if o else 0
        if run >= 5:
            onset = float(L[i - 4, 0])
            break
    wv = (L[:, 0] >= 5.55) & (L[:, 0] <= 7.0) & np.isfinite(g)
    cmd_peak, t_goal, t_post, has = _posture_metrics(P) if len(P) else (np.nan, np.nan, np.nan, False)
    return dict(r, d=d, c=fail is None, over=bool(fail is None and not d), rmse=float(np.sqrt(np.mean(e[sel] ** 2))) * 100 if fail is None else np.nan,
                sat=float(np.mean(L[:, 8] > 0.999)) * 100, dur=dur, reach_end=bool(fail is None and np.isfinite(dur)), onset=onset,
                peak=float(g[wv].max()) if wv.any() else np.nan, rms=float(np.sqrt(np.mean(g[wv] ** 2))) if wv.any() else np.nan,
                cmd_peak=cmd_peak, t_goal=t_goal, t_post=t_post, has_change=has)


def table(exp, keys, conds=PAY_CONDS, loads=LOADS3):
    return {k: [load_one(exp, k, cn, tr, l, sd) for cn in conds for tr in TRAJS for l in loads for sd in SEEDS] for k in keys}


def summarize(rows):
    fin = lambda v: [x for x in v if np.isfinite(x)]
    med = lambda v: float(np.median(fin(v))) if fin(v) else np.nan
    return dict(n=len(rows), d=sum(r["d"] for r in rows), c=sum(r["c"] for r in rows), over=sum(r["over"] for r in rows),
                rmse=med([r["rmse"] for r in rows]), sat=float(np.mean(fin([r["sat"] for r in rows]))) if fin([r["sat"] for r in rows]) else np.nan,
                energy=med([r["energy"] for r in rows if r["c"]]), ctrl=med([r["ctrl_ms"] for r in rows]), dur=med([r["dur"] for r in rows if r["c"]]),
                reach=sum(r["reach_end"] for r in rows))


def mcnemar(A, B):
    from scipy.stats import binomtest
    w = sum(b["d"] and not a["d"] for a, b in zip(A, B))
    lo = sum(a["d"] and not b["d"] for a, b in zip(A, B))
    return w, lo, (binomtest(w, w + lo).pvalue if w + lo else 1.0)


def cluster_boot(A, B, n=4000, seed=0, A2=None, B2=None):
    """Delivery difference B - A (pp), cluster = flight seed (seed, path, load); with A2/B2 the interaction (B - A) - (B2 - A2).
    Returns (estimate, lower 2.5 %, upper 97.5 %)."""
    keys = sorted({(r["seed"], r["traj"], r["load"]) for r in A})
    ix = {k: i for i, k in enumerate(keys)}
    ds, cs = np.zeros(len(keys)), np.zeros(len(keys))
    for j, (a, b) in enumerate(zip(A, B)):
        i = ix[(a["seed"], a["traj"], a["load"])]
        v = int(b["d"]) - int(a["d"])
        if A2 is not None:
            v -= int(B2[j]["d"]) - int(A2[j]["d"])
        ds[i] += v
        cs[i] += 1
    r = np.random.default_rng(seed)
    bs = [100 * ds[p].sum() / cs[p].sum() for p in (r.choice(len(keys), len(keys)) for _ in range(n))]
    return 100 * ds.sum() / cs.sum(), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def holm(ps):
    idx, m, out, run = np.argsort(ps), len(ps), [0.0] * len(ps), 0.0
    for i, j in enumerate(idx):
        run = max(run, min(1.0, (m - i) * ps[j]))
        out[j] = run
    return out


def _cmp_rows(T, a, b, label=None):
    w, lo, p = mcnemar(T[a], T[b])
    d, l_, u = cluster_boot(T[a], T[b])
    per = []
    for L_ in LOADS3:
        A_ = [r for r in T[a] if r["load"] == L_]
        B_ = [r for r in T[b] if r["load"] == L_]
        dd, ll, uu = cluster_boot(A_, B_, seed=int(L_ * 10))
        per.append(f"{sum(r['d'] for r in B_)} vs {sum(r['d'] for r in A_)} ({dd:+.0f} [{ll:+.0f}, {uu:+.0f}])")
    return dict(w=w, lo=lo, p=p, d=d, l=l_, u=u, per=per, label=label or f"{b} vs {a}")


# ------------------------------------------------------------------ isolation check
def isolation():
    cfg = H.load_config()
    recs = {}
    for k in ("v4", "v4p"):
        meth, p, base = ctrl_spec(k, cfg)
        pert = dict(base)
        env = H.METHODS[meth]("zigzag", 0.1, 310, 2.0, p)
        H.apply_perturbation(env, pert, H.flight_seed("zigzag", 0.1, 310))
        rows, orig = [], env.arm_reference

        def ref(t, orig=orig, rows=rows):
            q, qd, qdd = orig(t)
            am = env.arm_motion
            rows.append(np.r_[t, q, float(am.phi)])
            return q, qd, qdd
        env.arm_reference = ref
        while env.data.time < 8.0:
            env.physics_step()
        recs[k] = (np.array(rows), type(env.arm_motion).__name__, type(getattr(env.arm_motion, "inner", env.arm_motion)).__name__,
                   json.dumps({kk: vv for kk, vv in pert.items() if kk != "handling"}, default=str))
    A, B = recs["v4"][0], recs["v4p"][0]
    n = min(len(A), len(B))
    A, B = A[:n], B[:n]
    dq = B[:, 1:5] - A[:, 1:5]
    dphi = B[:, 5] - A[:, 5]
    md = ["# V4-P isolation check (one paired development mission: zigzag, 0.1 kg, seed 310, gusts x2, 0-8 s)", "",
          f"Arm reference recorded at every controller call ({n} calls each). The arm posture objects are: V4 {recs['v4'][1]} wrapping "
          f"{recs['v4'][2]}; V4-P {recs['v4p'][1]} wrapping {recs['v4p'][2]}.", "",
          "| Joint | max abs difference V4-P - V4 (rad) |", "|---|---|"]
    for j, nm in enumerate(("arm yaw", "shoulder", "elbow", "wrist")):
        md.append(f"| {nm} | {np.abs(dq[:, j]).max():.3e} |")
    md += ["", f"Shoulder difference minus -(phi_P - phi_V4): max abs {np.abs(dq[:, 1] + dphi).max():.3e} rad, so the shoulder differs "
           "only by the posture term; the wiggle and the handling layer's wrist schedule are identical.", "",
           f"Perturbation dictionaries (handling identical, `prior03_w`): V4 `{recs['v4'][3]}`; V4-P `{recs['v4p'][3]}`.", "",
           "Code: `v4p_hooks.attach_bounded` replaces only `env.arm_motion` (a PostureMotion) by `ShapedPosture` before the handling layer "
           "wraps it; `attach_log` only records. No W1 controller, allocation, observer, cap or integral code is imported."]
    PLOTS.mkdir(parents=True, exist_ok=True)
    (PLOTS / "v4p_isolation.md").write_text("\n".join(md) + "\n<!-- Cups_Y1106 -->\n", encoding="utf-8")
    print("\n".join(md))


# ------------------------------------------------------------------ Phase 1
P1_KEYS = ("v4", "v4p")


def phase1_report():
    from scipy.stats import wilcoxon
    T = table("v4p/phase1", P1_KEYS)
    T0 = table("v4p/phase1", P1_KEYS, ("nopayload",), (0.1,))
    sA, sB = summarize(T["v4"]), summarize(T["v4p"])
    c = _cmp_rows(T, "v4", "v4p")
    md = ["# V4-P Phase 1: frozen V4 vs V4-P (development seeds 310-314; the W1 Stage A missions)", "",
          "120 payload missions per configuration (line and zigzag x 0.1 / 0.3 / 0.5 kg x nominal, persistent torque, oscillating torque, "
          "combined; gusts x2) + 10 no-payload missions (gusts x1). V4 = frozen V4 with the `prior03_w` handling (Addendum J); V4-P = the same "
          "+ the bounded posture profile only (`v4p_isolation.md`). 'Exceeded' = completed but payload acceleration above 0.5 g for 50 ms "
          "(no grasp contact model: not a demonstrated grasp failure).", "",
          "| Configuration | Delivered | 0.1 / 0.3 / 0.5 kg | Completed | Exceeded | Median RMSE (cm) | Rotor sat. (%) | Energy (N^1.5 s) | Path end | Duration (s) | No payload: RMSE (cm) |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, s in (("v4", sA), ("v4p", sB)):
        per = " / ".join(str(sum(r["d"] for r in T[k] if r["load"] == L_)) for L_ in LOADS3)
        md.append(f"| {k} | {s['d']} | {per} | {s['c']} | {s['over']} | {s['rmse']:.1f} | {s['sat']:.2f} | {s['energy']:.0f} | {s['reach']} | "
                  f"{s['dur']:.2f} | {summarize(T0[k])['rmse']:.1f} |")
    md += ["", "## Paired delivery", "", f"V4-P vs V4: +{c['w']} / -{c['lo']}, exact McNemar p = {c['p']:.3g}; difference {c['d']:+.1f} pp "
           f"[95 % cluster bootstrap {c['l']:+.1f}, {c['u']:+.1f}].", "", "| Parcel | V4-P vs V4 delivered (difference pp [95 % CI]) |", "|---|---|"]
    for L_, txt in zip(LOADS3, c["per"]):
        md.append(f"| {L_:g} kg | {txt} |")
    # mechanism
    light = [(a, b) for a, b in zip(T["v4"], T["v4p"]) if a["load"] == 0.1 and a["c"] and b["c"] and np.isfinite(a["peak"]) and np.isfinite(b["peak"])]
    pa, pb = np.array([a["peak"] for a, _ in light]), np.array([b["peak"] for _, b in light])
    wp = float(wilcoxon(pa, pb, alternative="greater").pvalue) if len(light) >= 5 else np.nan
    md += ["", "## Reach transition (5.55-7.0 s)", "",
           "| Parcel | Configuration | Commanded hand acc. peak (g), median | Realized payload acc. peak (g), median | Realized RMS (g), median | "
           "Exceedance onsets 5.5-7 s | Missions with a goal change | Posture reached before 20 s | Posture time (s), median [max] |",
           "|---|---|---|---|---|---|---|---|---|"]
    for L_ in LOADS3:
        for k in P1_KEYS:
            R = [r for r in T[k] if r["load"] == L_]
            Rc = [r for r in R if r["c"]]
            ch = [r for r in Rc if r["has_change"]]
            tp = [r["t_post"] for r in ch if np.isfinite(r["t_post"])]
            on = sum(1 for r in R if np.isfinite(r["onset"]) and 5.5 <= r["onset"] <= 7.0)
            f = lambda key: np.nanmedian([r[key] for r in Rc]) if Rc else np.nan
            md.append(f"| {L_:g} kg | {k} | {f('cmd_peak'):.2f} | {f('peak'):.2f} | {f('rms'):.2f} | {on} of {len(R)} | {len(ch)} | "
                      f"{len(tp)} of {len(ch)} | {np.median(tp) if tp else np.nan:.2f} [{max(tp) if tp else np.nan:.2f}] |")
    ch = [r for r in T["v4p"] if r["c"] and r["has_change"]]
    tp = [r["t_post"] for r in ch if np.isfinite(r["t_post"])]
    reached = len(tp) / len(ch) if ch else np.nan
    md += ["", f"Light parcels completed by both: {len(light)}; realized peak V4 median {np.median(pa):.2f} g vs V4-P {np.median(pb):.2f} g, "
           f"one-sided Wilcoxon p = {wp:.3g}."]
    per = {L_: (sum(r["d"] for r in T["v4p"] if r["load"] == L_), sum(r["d"] for r in T["v4"] if r["load"] == L_)) for L_ in LOADS3}
    a1 = c["d"] >= 5.0 and c["p"] < 0.05 and c["l"] > 0
    a2 = per[0.5][0] >= per[0.5][1] - 1 and per[0.3][0] >= per[0.3][1] - 2
    s0A, s0B = summarize(T0["v4"]), summarize(T0["v4p"])
    a3 = (sB["c"] >= sA["c"] - 2 and sB["reach"] >= sA["reach"] - 2 and sB["rmse"] <= 1.05 * sA["rmse"] and sB["sat"] <= sA["sat"] + 0.5
          and sB["energy"] <= 1.02 * sA["energy"] and s0B["rmse"] <= 1.05 * s0A["rmse"])
    a4 = (np.isfinite(wp) and wp < 0.05) and reached >= 0.95 and (np.median(tp) <= 2.0 if tp else False)
    ok = a1 and a2 and a3 and a4
    md += ["", "## Acceptance (protocol)", "",
           f"- A1 overall (+5 pp, McNemar p < 0.05, bootstrap lower bound > 0): **{'met' if a1 else 'not met'}** ({c['d']:+.1f} pp, p {c['p']:.3g}, lower {c['l']:+.1f}).",
           f"- A2 heavy preserved (0.5 kg >= V4 - 1; 0.3 kg >= V4 - 2): **{'met' if a2 else 'not met'}** (0.5 kg {per[0.5][0]} vs {per[0.5][1]}; 0.3 kg {per[0.3][0]} vs {per[0.3][1]}).",
           f"- A3 no harm (completion, path end, RMSE, saturation, energy, no-payload RMSE): **{'met' if a3 else 'not met'}** (completed {sB['c']} vs {sA['c']}; "
           f"path end {sB['reach']} vs {sA['reach']}; RMSE {sB['rmse']:.1f} vs {sA['rmse']:.1f}; sat {sB['sat']:.2f} vs {sA['sat']:.2f}; energy {sB['energy']:.0f} vs {sA['energy']:.0f}; "
           f"no-payload RMSE {s0B['rmse']:.1f} vs {s0A['rmse']:.1f}).",
           f"- A4 mechanism, not postponement (light peak lower, Wilcoxon p < 0.05; >= 95 % reach the posture; median posture time <= 2 s): "
           f"**{'met' if a4 else 'not met'}** (p {wp:.3g}; reached {100 * reached:.0f} %; median {np.median(tp) if tp else np.nan:.2f} s).",
           f"- **Phase 1 {'PASSED: Phases 2 and 3 may run' if ok else 'NOT passed: Phases 2 and 3 are not run'}.**"]
    (PLOTS / "v4p_phase1.md").write_text("\n".join(md) + "\n<!-- Cups_Y1106 -->\n", encoding="utf-8")
    json.dump(dict(passed=ok, A1=a1, A2=a2, A3=a3, A4=a4, cmp={k: v for k, v in c.items()}, v4=sA, v4p=sB), open(PLOTS / "v4p_phase1.json", "w"),
              indent=1, default=float)
    print("\n".join(md))


def _passed():
    f = PLOTS / "v4p_phase1.json"
    return f.exists() and json.loads(f.read_text())["passed"]


# ------------------------------------------------------------------ Phase 2 and 3
P2_KEYS = ("v4", "v4p", "v4p_phy", "v4p_res", "v4p_orc", "v4_phy", "v4_res", "v4_orc")
P3_KEYS = ("nmpc_track", "nmpc_track_p", "l1", "l1_p", "indi", "indi_p")


def phase2_report():
    T = table("v4p/phase1", ("v4", "v4p"))
    T.update(table("v4p/phase2", P2_KEYS[2:]))
    md = ["# V4-P Phase 2: rapid mass estimation revisited (development seeds 310-314, 120 payload missions per configuration)", "",
          "Estimates replace the 0.3 kg prior at 100 ms after the grasp for every mass use including the reach goal (no reach hold). "
          "'true mass' = labelled oracle (simulator truth at the grasp), never a candidate.", "",
          "| Configuration | Delivered | 0.1 / 0.3 / 0.5 kg | Completed | Exceeded | Median RMSE (cm) | Light onsets 5.5-7 s |", "|---|---|---|---|---|---|---|"]
    names = {"v4": "V4 existing handling", "v4p": "V4-P existing handling", "v4p_phy": "V4-P + physics estimator", "v4p_res": "V4-P + residual ridge",
             "v4p_orc": "V4-P + true mass (oracle)", "v4_phy": "V4 + physics estimator", "v4_res": "V4 + residual ridge", "v4_orc": "V4 + true mass (oracle)"}
    for k in P2_KEYS:
        s = summarize(T[k])
        per = " / ".join(str(sum(r["d"] for r in T[k] if r["load"] == L_)) for L_ in LOADS3)
        on = sum(1 for r in T[k] if r["load"] == 0.1 and np.isfinite(r["onset"]) and 5.5 <= r["onset"] <= 7.0)
        md.append(f"| {names[k]} | {s['d']} | {per} | {s['c']} | {s['over']} | {s['rmse']:.1f} | {on} of 40 |")
    md += ["", "## Paired comparisons", "", "| Comparison | +/- | McNemar p | Holm p | Difference pp [95 % CI] | 0.1 / 0.3 / 0.5 kg: delivered (pp [CI]) |",
           "|---|---|---|---|---|---|"]
    prim = [_cmp_rows(T, "v4p", "v4p_phy", "V4-P + physics vs V4-P existing"), _cmp_rows(T, "v4p", "v4p_res", "V4-P + residual vs V4-P existing")]
    hp = holm([x["p"] for x in prim])
    rest = [_cmp_rows(T, "v4p_phy", "v4p_res", "V4-P + residual vs V4-P + physics"), _cmp_rows(T, "v4p", "v4p_orc", "V4-P + oracle vs V4-P existing (labelled)"),
            _cmp_rows(T, "v4", "v4_phy", "V4 + physics vs V4"), _cmp_rows(T, "v4", "v4_res", "V4 + residual vs V4"),
            _cmp_rows(T, "v4", "v4_orc", "V4 + oracle vs V4 (labelled)")]
    for x, h in list(zip(prim, hp)) + [(x, None) for x in rest]:
        md.append(f"| {x['label']} | +{x['w']} / -{x['lo']} | {x['p']:.3g} | {'-' if h is None else f'{h:.3g}'} | {x['d']:+.1f} [{x['l']:+.1f}, {x['u']:+.1f}] | "
                  + "; ".join(x["per"]) + " |")
    md += ["", "## Interaction: does the bounded profile change the usefulness of rapid mass estimation?", "",
           "(estimator - existing | V4-P) - (estimator - existing | V4), percentage points, cluster bootstrap 95 % CI.", "", "| Estimator | Interaction pp [95 % CI] |", "|---|---|"]
    inter = {}
    for est, lab in (("phy", "physics"), ("res", "residual ridge"), ("orc", "true mass (oracle)")):
        d, l_, u = cluster_boot(T["v4p"], T[f"v4p_{est}"], A2=T["v4"], B2=T[f"v4_{est}"])
        inter[est] = (d, l_, u)
        md.append(f"| {lab} | {d:+.1f} [{l_:+.1f}, {u:+.1f}] |")
    rp, ex = rest[0], prim[1]
    heavy = lambda k: sum(r["d"] for r in T[k] if r["load"] == 0.5)
    learn = rp["l"] > 0 and ex["d"] >= -2 and ex["l"] > -5 and heavy("v4p_res") >= heavy("v4p") - 1
    useful = [x["label"] for x, k in zip(prim, ("v4p_phy", "v4p_res")) if x["l"] > 0 and heavy(k) >= heavy("v4p") - 1]
    md += ["", "## Readings (protocol)", "",
           f"- Learning-assisted candidate (residual beats physics with lower bound > 0, non-inferior to existing, heavy preserved): **{'yes' if learn else 'no'}**.",
           f"- Rapid estimation useful in V4-P (beats existing with lower bound > 0, heavy preserved): **{', '.join(useful) if useful else 'no'}**."]
    (PLOTS / "v4p_phase2.md").write_text("\n".join(md) + "\n<!-- Cups_Y1106 -->\n", encoding="utf-8")
    json.dump(dict(learn=learn, useful=useful, interaction=inter), open(PLOTS / "v4p_phase2.json", "w"), indent=1, default=float)
    print("\n".join(md))


def phase3_report():
    T = table("v4p/phase1", ("v4", "v4p"))
    T.update(table("v4p/phase3", P3_KEYS))
    T0 = table("v4p/phase1", ("v4", "v4p"), ("nopayload",), (0.1,))
    T0.update(table("v4p/phase3", P3_KEYS, ("nopayload",), (0.1,)))
    md = ["# V4-P Phase 3: transferability of the bounded posture profile (development seeds 310-314)", "",
          "Each baseline in its complete-system configuration (BASE_PERT; NMPC tracking setting) with and without the same bounded posture "
          "profile, on the same 120 payload + 10 no-payload missions.", "",
          "| Configuration | Delivered | 0.1 / 0.3 / 0.5 kg | Completed | Exceeded | Median RMSE (cm) | Path end | Light onsets 5.5-7 s | No payload RMSE |",
          "|---|---|---|---|---|---|---|---|---|"]
    for k in ("v4", "v4p") + P3_KEYS:
        s = summarize(T[k])
        per = " / ".join(str(sum(r["d"] for r in T[k] if r["load"] == L_)) for L_ in LOADS3)
        on = sum(1 for r in T[k] if r["load"] == 0.1 and np.isfinite(r["onset"]) and 5.5 <= r["onset"] <= 7.0)
        md.append(f"| {k} | {s['d']} | {per} | {s['c']} | {s['over']} | {s['rmse']:.1f} | {s['reach']} | {on} of 40 | {summarize(T0[k])['rmse']:.1f} |")
    md += ["", "## Shared-component result (same controller, with vs without the profile)", "",
           "| Comparison | +/- | McNemar p | Holm p | Difference pp [95 % CI] | per parcel |", "|---|---|---|---|---|---|"]
    sc = [_cmp_rows(T, b, b + "_p", f"{b} + profile vs {b}") for b in ("nmpc_track", "l1", "indi")]
    for x, h in zip(sc, holm([x["p"] for x in sc])):
        md.append(f"| {x['label']} | +{x['w']} / -{x['lo']} | {x['p']:.3g} | {h:.3g} | {x['d']:+.1f} [{x['l']:+.1f}, {x['u']:+.1f}] | " + "; ".join(x["per"]) + " |")
    md += ["", "## Complete-system comparison (V4-P vs each baseline as configured)", "", "| Comparison | +/- | McNemar p | Holm p | Difference pp [95 % CI] |", "|---|---|---|---|---|"]
    cs = [_cmp_rows(T, b, "v4p", f"V4-P vs {b}") for b in ("nmpc_track", "l1", "indi")]
    for x, h in zip(cs, holm([x["p"] for x in cs])):
        md.append(f"| {x['label']} | +{x['w']} / -{x['lo']} | {x['p']:.3g} | {h:.3g} | {x['d']:+.1f} [{x['l']:+.1f}, {x['u']:+.1f}] |")
    md += ["", "## Shared-component comparison (V4-P vs each baseline + profile)", "", "| Comparison | +/- | McNemar p | Holm p | Difference pp [95 % CI] |", "|---|---|---|---|---|"]
    ss = [_cmp_rows(T, b + "_p", "v4p", f"V4-P vs {b} + profile") for b in ("nmpc_track", "l1", "indi")]
    for x, h in zip(ss, holm([x["p"] for x in ss])):
        md.append(f"| {x['label']} | +{x['w']} / -{x['lo']} | {x['p']:.3g} | {h:.3g} | {x['d']:+.1f} [{x['l']:+.1f}, {x['u']:+.1f}] |")
    (PLOTS / "v4p_phase3.md").write_text("\n".join(md) + "\n<!-- Cups_Y1106 -->\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    import argparse
    a = argparse.ArgumentParser()
    a.add_argument("mode", choices=["isolation", "phase1", "phase1_report", "phase2", "phase2_report", "phase3", "phase3_report"])
    a.add_argument("--workers", type=int, default=12)
    o = a.parse_args()
    if o.mode == "phase1":
        H.run_jobs(mission_jobs("v4p/phase1", P1_KEYS), o.workers, "v4p_phase1")
    elif o.mode in ("phase2", "phase3"):
        if not _passed():
            sys.exit("Phase 1 did not pass (or has not been reported): Phases 2 and 3 are not run (protocol).")
        H.run_jobs(jobs_for("v4p/phase2", P2_KEYS[2:], PAY_CONDS) if o.mode == "phase2" else mission_jobs("v4p/phase3", P3_KEYS), o.workers, f"v4p_{o.mode}")
    else:
        {"isolation": isolation, "phase1_report": phase1_report, "phase2_report": phase2_report, "phase3_report": phase3_report}[o.mode]()
# Cups_Y1106
