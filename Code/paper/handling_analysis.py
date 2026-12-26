"""Analysis of the payload-handling feasibility studies (development seeds): stage 1, carrying configuration."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import experiments as X  # noqa: E402
import harness as H  # noqa: E402
import score as S  # noqa: E402


def outcome(folder, tag, tr, l, sd, w):
    z = np.load(H.OUT / folder / f"{H.stem('ours', tr, l, sd, w, tag)}.npz", allow_pickle=False)
    L = z["log"].astype(float)
    ft, bu = float(z["floor_t"]), bool(z["blew_up"])
    if not len(L):
        return dict(d=False, slip=False, failed=True)
    f = S.fail_time(L, ft, bu, dist=1.0)
    d = S.delivered(L, ft, bu, dist=1.0)
    return dict(d=bool(d), slip=bool(f is None and not d), failed=f is not None)


def stage1():
    cfg = H.load_config()
    seeds = list(range(300, 310))
    res = {}
    for k in X.HANDLING_OFFSETS:
        for name in ["v4"] + [f"or_w{w:+.1f}" for w in X.WRISTS]:
            for l in (0.2, 0.4):
                for w in (1.0, 2.0):
                    out = [outcome("handling_config", f"_{k}_{name}", tr, l, sd, w) for tr in cfg["trajs"] for sd in seeds]
                    res[(k, name, l, w)] = sum(o["d"] for o in out)
    return res


if __name__ == "__main__":
    r = stage1()
    names = ["v4"] + [f"or_w{w:+.1f}" for w in X.WRISTS]
    print("delivered of 20 per cell (2 paths x 10 seeds); columns: V4 told nothing | oracle model with wrist angle -0.6 .. +0.6 rad")
    for k in X.HANDLING_OFFSETS:
        for l in (0.2, 0.4):
            for w in (1.0, 2.0):
                row = [r[(k, n, l, w)] for n in names]
                best = X.WRISTS[int(np.argmax(row[1:]))]
                print(f"{k:9s} m {l} w{w:g}: " + "  ".join(f"{v:2d}" for v in row) + f"   best wrist {best:+.1f}")
        tot = [sum(r[(k, n, l, w)] for l in (0.2, 0.4) for w in (1.0, 2.0)) for n in names]
        print(f"{k:9s} TOTAL /80: " + "  ".join(f"{v:2d}" for v in tot))


def split_half():
    """Is the best carrying angle state-dependent? Choose on seeds 300-304, score on 305-309 (and the reverse): one angle per offset type
    vs one angle per (offset, mass, wind) condition vs one angle for everything."""
    cfg = H.load_config()
    halves = (list(range(300, 305)), list(range(305, 310)))
    conds = [(k, l, w) for k in X.HANDLING_OFFSETS for l in (0.2, 0.4) for w in (1.0, 2.0)]

    def d(k, wr, l, w, seeds):
        return sum(outcome("handling_config", f"_{k}_or_w{wr:+.1f}", tr, l, sd, w)["d"] for tr in cfg["trajs"] for sd in seeds)
    tot = dict(global_=0, per_type=0, per_condition=0, wrist0=0)
    for a, b in ((0, 1), (1, 0)):
        A, B = halves[a], halves[b]
        g = max(X.WRISTS, key=lambda wr: sum(d(k, wr, l, w, A) for k, l, w in conds))
        for k, l, w in conds:
            t = max(X.WRISTS, key=lambda wr: sum(d(k, wr, l2, w2, A) for l2 in (0.2, 0.4) for w2 in (1.0, 2.0)))
            c = max(X.WRISTS, key=lambda wr: d(k, wr, l, w, A))
            tot["global_"] += d(k, g, l, w, B)
            tot["per_type"] += d(k, t, l, w, B)
            tot["per_condition"] += d(k, c, l, w, B)
            tot["wrist0"] += d(k, 0.0, l, w, B)
    return tot


def _load(tag, tr, l, sd, w):
    return np.load(H.OUT / "handling_eval" / f"{H.stem('ours', tr, l, sd, w, tag)}.npz", allow_pickle=False)


def stage2():
    import json
    cfg = H.load_config()
    seeds, masses = list(range(310, 320)), (0.2, 0.5)
    rows = []
    for mk in X.HANDLING_METHODS:
        for k, c in X.HANDLING_OFFSETS.items():
            for wk, (w, _) in X.HANDLING_WINDS.items():
                for l in masses:
                    for tr in cfg["trajs"]:
                        for sd in seeds:
                            tag = f"_{mk}_{k}_{wk}"
                            z = _load(tag, tr, l, sd, w)
                            o = outcome("handling_eval", tag, tr, l, sd, w)
                            L = z["log"].astype(float)
                            st = json.loads(str(z["handling"])) if "handling" in z.files else {}
                            mon = z["hmon"] if "hmon" in z.files else np.zeros((0, 8))
                            r = dict(m=mk, off=k, wind=wk, load=l, tr=tr, seed=sd, **o)
                            t_id = st.get("t_id") or 5.6
                            r["t_id"] = t_id
                            win = (L[:, 0] >= 5.6) & (L[:, 0] < max(t_id, 5.6) + 0.5)
                            if win.any():
                                e = np.linalg.norm(L[win, 1:4] - L[win, 4:7], axis=1)
                                r["probe_track_cm"] = float(np.sqrt(np.mean(e ** 2))) * 100
                                r["probe_grip_g"] = float(np.nanmax(L[win, 9])) / 9.81
                            sel = (mon[:, 0] >= 5.0) & (mon[:, 0] < 9.0) if len(mon) else np.zeros(0, bool)
                            r["energy"] = float(np.sum(np.clip(mon[sel, 4], 0, None) ** 1.5)) * 0.02 if sel.any() else np.nan
                            if st.get("m") is not None and mk.startswith("pia"):
                                ch = np.asarray(st["c"], float)
                                r.update(m_err_g=1000 * (st["m"] - l), c_err_mm=list(1000 * (ch - np.asarray(c))), yaw=st.get("yaw_ratio"),
                                         cy_raw=st.get("cy_raw"))
                            rows.append(r)
    return rows


def report2():
    rows = stage2()
    meth = list(X.HANDLING_METHODS)
    out = ["# Payload handling feasibility, stage 2: the conventional probe - identify - adapt baseline (development seeds 310-319)", "",
           "V4 flies in every row. v4mon = V4 told nothing (monitor only); pia = probe (wrist tilt 0.6 rad), identify mass and centre of mass from "
           "the joint torques and the body's roll moment, give both to the controller's payload model; pia_w = pia + carry with the wrist "
           "at +0.6 rad (stage 1); pia_yaw_w = pia_w + an arm-yaw check of the sideways estimate; oracle_w = told the truth at the grasp "
           "(reference only). 160 missions per offset: masses 0.2 and 0.5 kg x 4 winds x 2 paths x 10 seeds.", "",
           "## Delivered (of 160 per offset)", "", "| Offset | " + " | ".join(meth) + " |", "|---|" + "---|" * len(meth)]
    for k in X.HANDLING_OFFSETS:
        out.append(f"| {k} | " + " | ".join(str(sum(r['d'] for r in rows if r['m'] == m and r['off'] == k)) for m in meth) + " |")
    out.append("| **all (of 1120)** | " + " | ".join(f"**{sum(r['d'] for r in rows if r['m'] == m)}**" for m in meth) + " |")
    out += ["", "## Delivered by wind condition (of 280: 7 offsets x 2 masses x 2 paths x 10 seeds)", "", "| Wind | " + " | ".join(meth) + " |",
            "|---|" + "---|" * len(meth)]
    for wk in X.HANDLING_WINDS:
        out.append(f"| {wk} | " + " | ".join(str(sum(r['d'] for r in rows if r['m'] == m and r['wind'] == wk)) for m in meth) + " |")
    out += ["", "## Delivered by mass (of 560)", "", "| Mass | " + " | ".join(meth) + " |", "|---|" + "---|" * len(meth)]
    for l in (0.2, 0.5):
        out.append(f"| {l} kg | " + " | ".join(str(sum(r['d'] for r in rows if r['m'] == m and r['load'] == l)) for m in meth) + " |")
    out += ["", "## Identification accuracy (pia_yaw_w; median absolute error, [90th percentile])", "",
            "| Offset | Mass (g) | c_x (mm) | c_y sideways (mm) | c_z (mm) |", "|---|---|---|---|---|"]
    for k in X.HANDLING_OFFSETS:
        R = [r for r in rows if r["m"] == "pia_yaw_w" and r["off"] == k and "m_err_g" in r]
        if R:
            me = np.abs([r["m_err_g"] for r in R]); ce = np.abs(np.array([r["c_err_mm"] for r in R]))
            q = lambda v: f"{np.median(v):.0f} [{np.percentile(v, 90):.0f}]"
            out.append(f"| {k} | {q(me)} | {q(ce[:, 0])} | {q(ce[:, 1])} | {q(ce[:, 2])} |")
    out += ["", "## Cost of probing (median over all flights of each method)", "",
            "| Method | Identification done at (s; the grasp is at 5.0) | Tracking during probing (cm RMS) | Peak gripper acceleration during probing (g) | Energy 5-9 s vs v4mon (%) |",
            "|---|---|---|---|---|"]
    base = {(r["off"], r["wind"], r["load"], r["tr"], r["seed"]): r["energy"] for r in rows if r["m"] == "v4mon"}
    for m in meth:
        R = [r for r in rows if r["m"] == m]
        de = [100 * (r["energy"] / base[(r["off"], r["wind"], r["load"], r["tr"], r["seed"])] - 1) for r in R
              if np.isfinite(r.get("energy", np.nan)) and base.get((r["off"], r["wind"], r["load"], r["tr"], r["seed"]))]
        out.append(f"| {m} | {np.median([r['t_id'] for r in R]):.2f} | {np.nanmedian([r.get('probe_track_cm', np.nan) for r in R]):.1f} | "
                   f"{np.nanmedian([r.get('probe_grip_g', np.nan) for r in R]):.2f} | {np.median(de):+.1f} |")
    R = [r for r in rows if r["m"] == "pia_yaw_w" and r.get("yaw") is not None]
    out += ["", "## Sideways check (pia_yaw_w): share of flights whose sideways estimate was kept (yaw ratio >= 0.3)", "",
            "| Offset | Kept | Median roll-only c_y (cm) |", "|---|---|---|"]
    for k in X.HANDLING_OFFSETS:
        S_ = [r for r in R if r["off"] == k and r["yaw"] is not None and np.isfinite(r["yaw"])]
        if S_:
            out.append(f"| {k} | {np.mean([r['yaw'] >= 0.3 for r in S_]) * 100:.0f} % | {100 * np.median([r['cy_raw'] for r in S_]):.1f} |")
    path = H.ROOT / "Plots" / "benchmark" / "payload_handling_stage2.md"
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))


# ------------------------------------------------------------------ stages 3 and 4, and the decision analysis
CELLS = None


def _cells(masses=(0.2, 0.5)):
    cfg = H.load_config()
    return [(k, wk, w, l, tr, sd) for k in X.HANDLING_OFFSETS for wk, (w, _) in X.HANDLING_WINDS.items() for l in masses
            for tr in cfg["trajs"] for sd in range(310, 320)]


def flights(mk, masses=(0.2, 0.5)):
    """Per-flight outcome of one method on the stage-2 cells (or the stage-5 masses): delivered, failure time, slip."""
    res = {}
    for k, wk, w, l, tr, sd in _cells(masses):
        tag = f"_{mk}_{k}_{wk}"
        z = _load(tag, tr, l, sd, w)
        L = z["log"].astype(float)
        f = S.fail_time(L, float(z["floor_t"]), bool(z["blew_up"]), dist=1.0)
        d = S.delivered(L, float(z["floor_t"]), bool(z["blew_up"]), dist=1.0)
        res[(k, wk, l, tr, sd)] = dict(d=bool(d), f=f, slip=bool(f is None and not d))
    return res


def confound():
    import json
    cfg = H.load_config()
    out = {}
    for mk in ("pia_w", "pia_yaw_w"):
        for k in X.CONFOUNDS:
            raw, fin, yr, d = [], [], [], 0
            for w in (1.0, 2.0):
                for l in (0.2, 0.5):
                    for tr in cfg["trajs"]:
                        for sd in range(310, 320):
                            tag = f"_{mk}_{k}"
                            z = np.load(H.OUT / "handling_confound" / f"{H.stem('ours', tr, l, sd, w, tag)}.npz", allow_pickle=False)
                            st = json.loads(str(z["handling"]))
                            d += outcome("handling_confound", tag, tr, l, sd, w)["d"]
                            if st.get("cy_raw") is not None and np.isfinite(st["cy_raw"]):
                                raw.append(st["cy_raw"]); fin.append(st["cy"]); yr.append(st.get("yaw_ratio", np.nan))
            out[(mk, k)] = dict(d=d, raw=np.array(raw), fin=np.array(fin), yaw=np.array(yr, float))
    return out


def decisions(F, acts):
    """Fixed rule vs state-dependent choice among non-privileged handling actions. Fixed = one action for every flight (chosen on one half
    of the seeds, scored on the other); per-condition = one action per (true offset, wind, mass), chosen on one half and scored on the other
    (an upper bound for any rule that reads the conditions); hindsight = best action per flight (an upper bound for any decision-maker,
    including a sequential one, that chooses among these actions)."""
    keys = list(F[acts[0]])
    halves = ([k for k in keys if k[4] < 315], [k for k in keys if k[4] >= 315])
    conds = sorted({k[:3] for k in keys})
    tot = dict(fixed=0, per_condition=0)
    for A_, B_ in ((0, 1), (1, 0)):
        A, B = halves[A_], halves[B_]
        g = max(acts, key=lambda a: sum(F[a][k]["d"] for k in A))
        tot["fixed"] += sum(F[g][k]["d"] for k in B)
        for c in conds:
            Ac, Bc = [k for k in A if k[:3] == c], [k for k in B if k[:3] == c]
            a = max(acts, key=lambda a: (sum(F[a][k]["d"] for k in Ac), a == g))
            tot["per_condition"] += sum(F[a][k]["d"] for k in Bc)
    tot["hindsight"] = sum(any(F[a][k]["d"] for a in acts) for k in keys)
    tot["each"] = {a: sum(F[a][k]["d"] for k in keys) for a in acts}
    return tot


def bins(F):
    b = dict(early=0, mid=0, late=0, slip=0)
    for r in F.values():
        if r["f"] is not None:
            b["early" if r["f"] < 6.7 else "mid" if r["f"] < 8.0 else "late"] += 1
        elif r["slip"]:
            b["slip"] += 1
    return b


NONPRIV = ["v4mon", "pia", "pia_w", "pia_yaw_w", "v4_pause", "pia_w_pause", "v4_pause_late", "pia_w_pause_late"]
REFS = ["oracle_w", "oracle_m", "oracle_c", "oracle_late", "oracle_m_at5.1", "oracle_m_at5.2", "oracle_m_at5.35", "oracle_m_at5.6"]
LABEL = {"v4mon": "V4 told nothing (monitor only)", "pia": "probe - identify - adapt (wrist probe 0.6 rad, carry wrist 0)",
         "pia_w": "pia + carry with wrist +0.6 rad (stage-1 rule)", "pia_yaw_w": "pia_w + arm-yaw check of the sideways estimate",
         "v4_pause": "path stops at the grasp for 1.85 s, nothing identified", "pia_w_pause": "path stops at the grasp, pia_w probes while stopped",
         "v4_pause_late": "path stops after the weighing (5.6 s) for 1.85 s, nothing identified",
         "pia_w_pause_late": "path stops after the weighing, pia_w probes while stopped",
         "oracle_w": "told true mass and centre of mass at the grasp", "oracle_m": "told the true mass only, at the grasp",
         "oracle_c": "told the true centre of mass only, at the grasp (mass weighed as usual)",
         "oracle_late": "told both only when pia finishes (6.65 s)", "oracle_m_at5.1": "true mass told 0.10 s after the grasp",
         "oracle_m_at5.2": "true mass told 0.20 s after the grasp", "oracle_m_at5.35": "true mass told 0.35 s after the grasp",
         "oracle_m_at5.6": "true mass told 0.60 s after the grasp (when V4's weighing window ends)",
         "v4mon_w": "V4 told nothing, carry with wrist +0.6 rad (control for the prior rows)",
         "prior03_w": "fixed rule: assume 0.3 kg (design midpoint) from the grasp until V4's weighing is in (5.6 s), wrist +0.6 rad",
         "prior05_w": "fixed rule: assume 0.5 kg (design maximum) from the grasp until 5.6 s, wrist +0.6 rad"}
PRIOR = ["v4mon_w", "prior03_w", "prior05_w"]
MASS_METHODS = ["v4mon_w", "prior03_w", "oracle_m"]


def reach_slips(F, mk, masses):
    """Slips that start 0.6 - 1.0 s after the grasp (5.6 - 6.0 s): the moment V4's payload-aware reach moves the arm out for the weighed load."""
    n = 0
    for (k, wk, l, tr, sd), r in F.items():
        if not r["slip"]:
            continue
        z = _load(f"_{mk}_{k}_{wk}", tr, l, sd, X.HANDLING_WINDS[wk][0])
        L = z["log"].astype(float)
        over, run = np.nan_to_num(L[:, 9]) > 0.5 * 9.81, 0
        for i, o in enumerate(over):
            run = run + 1 if o else 0
            if run >= 5:
                n += 5.6 <= L[i, 0] < 6.0
                break
    return n


def report_feasibility():
    import pickle
    F = {a: flights(a) for a in NONPRIV + REFS}
    (H.OUT / "handling_flights.pkl").write_bytes(pickle.dumps(F))
    n = len(F["v4mon"])
    tot = {a: sum(r["d"] for r in F[a].values()) for a in F}
    out = ["# Payload handling feasibility (before any RL): probe - identify - adapt with V4 unchanged", "",
           f"Development seeds 310-319 (stage 1 used 300-309; no test seed touched). V4 flies every mission unchanged. {n} missions per method: "
           "7 parcel offsets (centred, 5 cm top / bottom / outward, 5 and 10 cm sideways, top + sideways) x masses 0.2 and 0.5 kg x 4 winds "
           "(gusts x1, gusts x2, steady 2 m/s headwind, steady 2 m/s crosswind) x 2 paths x 10 seeds. Delivered = finished (no crash, floor "
           "contact or >1 m from the path) and the parcel kept (no 0.5 g gripper load for 50 ms). The controller never reads the true centre of "
           "mass; rows marked reference are told the truth and are not achievable methods.", "",
           "## 1. Methods without privileged information", "", "| Method | Delivered | Failed <6.7 s | Failed 6.7-8 s | Failed later | Slipped |",
           "|---|---|---|---|---|---|"]
    for a in NONPRIV:
        b = bins(F[a])
        out.append(f"| {LABEL[a]} | {tot[a]} ({100 * tot[a] / n:.1f} %) | {b['early']} | {b['mid']} | {b['late']} | {b['slip']} |")
    out += ["", "## 2. References told the truth (not achievable; they locate where the loss is)", "",
            "| Reference | Delivered | Failed <6.7 s | Failed 6.7-8 s | Failed later | Slipped |", "|---|---|---|---|---|---|"]
    for a in REFS:
        b = bins(F[a])
        out.append(f"| {LABEL[a]} | {tot[a]} ({100 * tot[a] / n:.1f} %) | {b['early']} | {b['mid']} | {b['late']} | {b['slip']} |")
    out += ["", "## 2b. A fixed prior-mass rule (no identification, nothing privileged)", "",
            "The references show the loss is in the first 0.1 - 0.2 s after the grasp, before any weighing can finish (joint torques are "
            "actuator commands that build up over ~0.3 s as the arm sags; a 0.1 s analytic weighing returned ~0 kg in a diagnostic run). "
            "So the rule below gives V4 a fixed mass from the moment the gripper closes until its own weighing is in.", "",
            "| Method | Delivered | Failed <6.7 s | Failed 6.7-8 s | Failed later | Slipped |", "|---|---|---|---|---|---|"]
    for a in PRIOR:
        F[a] = flights(a)
        b = bins(F[a])
        tot[a] = sum(r["d"] for r in F[a].values())
        out.append(f"| {LABEL[a]} | {tot[a]} ({100 * tot[a] / n:.1f} %) | {b['early']} | {b['mid']} | {b['late']} | {b['slip']} |")
    D = decisions(F, NONPRIV)
    D2 = decisions(F, NONPRIV + PRIOR)
    out += ["", "## 3. Do fixed rules suffice, or are state-dependent decisions needed?", "",
            "Choosing among the eight non-privileged handling options above (probe or not, yaw check or not, pause or not, carrying wrist):", "",
            "| Decision rule | Delivered (held-out halves of the seeds) |", "|---|---|",
            f"| One fixed option for every mission, chosen on the other half of the seeds | {D['fixed']} |",
            f"| One option per true condition (offset x wind x mass), chosen on the other half (upper bound for any rule reading the conditions) | {D['per_condition']} |",
            f"| Best option per mission in hindsight (upper bound for any decision-maker choosing among these options, sequential or not) | {D['hindsight']} |",
            f"| Reference: true mass at the grasp | {tot['oracle_m']} |", "",
            "Same, with the three prior-rule options added (11 options):", "", "| Decision rule | Delivered |", "|---|---|",
            f"| One fixed option, chosen on the other half | {D2['fixed']} |", f"| One option per true condition, chosen on the other half | {D2['per_condition']} |",
            f"| Best option per mission in hindsight | {D2['hindsight']} |", ""]
    out.append("Per offset (delivered of 160):")
    out += ["", "| Offset | " + " | ".join(["v4mon", "pia_w", "pia_yaw_w", "pia_w_pause_late", "oracle_m", "oracle_w"]) + " |", "|---|" + "---|" * 6]
    for k in X.HANDLING_OFFSETS:
        out.append(f"| {k} | " + " | ".join(str(sum(r['d'] for kk, r in F[a].items() if kk[0] == k)) for a in
                                             ["v4mon", "pia_w", "pia_yaw_w", "pia_w_pause_late", "oracle_m", "oracle_w"]) + " |")
    C = confound()
    out += ["", "## 4. Can a sideways offset be told from a motor imbalance or an external torque? (stage 3, 80 missions per row)", "",
            "| Case | Roll-only sideways estimate, median [10-90 %] (cm) | Arm-yaw check keeps it | After the check: estimate > 2.5 cm | Delivered, roll-only / with check |",
            "|---|---|---|---|---|"]
    names = {"side5": "true 5 cm sideways offset", "torque": "no offset, 0.15 N m body torque from the grasp on",
             "motor": "no offset, one motor 10 % weak", "side5_motor": "5 cm sideways + weak motor"}
    for k in X.CONFOUNDS:
        r, y = C[("pia_w", k)], C[("pia_yaw_w", k)]
        ok = np.isfinite(y["yaw"])
        out.append(f"| {names[k]} | {100 * np.median(r['raw']):.1f} [{100 * np.percentile(r['raw'], 10):.1f} to {100 * np.percentile(r['raw'], 90):.1f}] | "
                   f"{100 * np.mean(y['yaw'][ok] >= 0.3):.0f} % | {100 * np.mean(np.abs(y['fin']) > 0.025):.0f} % | {r['d']} / {y['d']} |")
    M = {a: flights(a, (0.1, 0.3, 0.4)) for a in MASS_METHODS}
    allm = (0.1, 0.2, 0.3, 0.4, 0.5)
    by = {a: {l: sum(r["d"] for kk, r in (F[a] if l in (0.2, 0.5) else M[a]).items() if kk[2] == l) for l in allm} for a in MASS_METHODS}
    out += ["", "## 5. Does the prior rule hold at masses it was not chosen on? (stage 5: 0.1, 0.3, 0.4 kg; same offsets, winds, paths, seeds)", "",
            "Delivered of 560 per mass (7 offsets x 4 winds x 2 paths x 10 seeds); 0.2 and 0.5 kg are from the tables above.", "",
            "| Mass | " + " | ".join(LABEL[a].split(",")[0].split(":")[0] if a != "oracle_m" else "reference: true mass at the grasp" for a in MASS_METHODS) + " |",
            "|---|" + "---|" * len(MASS_METHODS)]
    for l in allm:
        out.append(f"| {l} kg | " + " | ".join(str(by[a][l]) for a in MASS_METHODS) + " |")
    for a in MASS_METHODS:
        by[a]["sum"] = sum(by[a][l] for l in (0.2, 0.3, 0.4, 0.5))
    out.append("| 0.2 - 0.5 kg (of 2240) | " + " | ".join(str(by[a]["sum"]) for a in MASS_METHODS) + " |")
    rs = {a: reach_slips({k: v for k, v in M[a].items() if k[2] == 0.1}, a, (0.1,)) for a in MASS_METHODS}
    ns = {a: sum(r["slip"] for k, r in M[a].items() if k[2] == 0.1) for a in MASS_METHODS}
    out += ["", "At 0.1 kg the reference does worst. Slips at 0.1 kg that start 5.6 - 6.0 s, when V4's payload-aware reach moves the arm out "
            "for a light load: " + "; ".join(f"{a} {rs[a]} of {ns[a]} slips" for a in MASS_METHODS) + ". The reach-out itself exceeds the "
            "0.5 g grip limit. Under the prior rule the reach starts ~0.1 s later and peaks lower (one inspected flight: 0.46 g against 0.64 - "
            "0.70 g); that is a timing side effect, not information, so 0.1 kg is not evidence for the rule (and the fixed 0.5 g limit is conservative for light parcels, whose grip "
            "holds more acceleration)."]
    path = H.ROOT / "Plots" / "benchmark" / "payload_handling_feasibility_data.md"
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))
    return F, D, C


# ------------------------------------------------------------------ centre-of-mass balancing feasibility
BAL = ["prior03_w", "bal045", "bal030", "balfold", "balgust", "bal045_end", "bal030_end", "balfold_end"]
BAL_LABEL = {"prior03_w": "V4's payload-aware reach (centre of mass 6 cm off the rotor centre) + prior rule",
             "bal045": "balance: hold the centre of mass 4.5 cm off", "bal030": "balance: hold it 3 cm off",
             "balfold": "balance: fold as far as the landing legs allow (1.8 - 3.4 cm off)",
             "balgust": "state-dependent rule: reach when calm, fold in gusts (existing gust-aware posture)",
             "bal045_end": "path-aware: 4.5 cm while cruising, V4's reach from 1.5 s before the planned stop",
             "bal030_end": "path-aware: 3 cm while cruising, V4's reach from 1.5 s before the planned stop",
             "balfold_end": "path-aware: folded while cruising, V4's reach from 1.5 s before the planned stop"}


def balance_metrics(mk):
    """Per flight: delivered / slip / failure (flights()), share of time a rotor is saturated and mean busiest-rotor load after the grasp
    (up to the failure), energy proxy 5-9 s (sum of thrust^1.5, as stage 2)."""
    F = flights(mk)
    for (k, wk, l, tr, sd), r in F.items():
        z = _load(f"_{mk}_{k}_{wk}", tr, l, sd, X.HANDLING_WINDS[wk][0])
        L = z["log"].astype(float)
        end = r["f"] if r["f"] is not None else L[-1, 0]
        sel = (L[:, 0] > 5.0) & (L[:, 0] <= end)
        r["sat"] = float(np.mean(L[sel, 8] >= 0.99)) if sel.any() else np.nan
        r["busy"] = float(np.mean(L[sel, 8])) if sel.any() else np.nan
        mon = z["hmon"] if "hmon" in z.files else np.zeros((0, 8))
        e = (mon[:, 0] >= 5.0) & (mon[:, 0] < 9.0) if len(mon) else np.zeros(0, bool)
        r["energy"] = float(np.sum(np.clip(mon[e, 4], 0, None) ** 1.5)) * 0.02 if e.any() else np.nan
    return F


def report_balance():
    import sys
    sys.path.insert(0, str(H.ROOT / "Code"))
    import payload_handling as PH
    F = {a: balance_metrics(a) for a in BAL}
    n = len(F["prior03_w"])
    keys = list(F["prior03_w"])
    out = ["# Can the arm balance the drone? Centre-of-mass balancing feasibility (before any RL)", "",
           f"Development seeds 310-319, the stage-2 cells ({n} missions per method: 7 parcel offsets x masses 0.2 and 0.5 kg x 4 winds x "
           "2 paths x 10 seeds). V4 unchanged; every row uses the prior-mass rule (assume 0.3 kg until V4's weighing is in at 5.6 s). After "
           "the weighing the arm's reach is set from the controller's own mass estimate so that the robot's centre of mass sits a chosen "
           "distance from the rotor centre. Nothing privileged.", "",
           "## Geometry (no flight needed)", "",
           "- The rotors can cancel a centre-of-mass offset of at most 10 cm (4 rotors at +-0.1 m, 0-10 N each). V4's payload-aware reach "
           "holds it at 6 cm, so 60 % of that capacity is used just to hold the parcel out; 40 % is left for control.",
           "- The arm cannot put the centre of mass on the rotor centre: the landing legs stop it 0.3 rad from hanging, leaving 1.8 cm "
           "(0.1 kg) to 3.4 cm (0.5 kg).",
           "- Turning the arm about its yaw joint (a vertical axis through the rotor centre) changes only the direction of the offset, never "
           "its size; the other three joints pitch in the arm's own plane. So a sideways parcel offset cannot be cancelled by this arm at "
           "all (10 cm sideways adds 0.6 cm (0.1 kg) to 2.5 cm (0.5 kg)). Only folding (less reach) reduces the offset.",
           "- Cost: reach. Nominal horizontal reach of the gripper at 0.2 / 0.5 kg: "
           + "; ".join(f"{BAL_LABEL[a].split(':')[0] if a != 'prior03_w' else 'V4 reach'} "
                       + " / ".join(f"{100 * ER_reach(a, m):.0f}" for m in (0.2, 0.5)) + " cm" for a in BAL[:4]) + ".", "",
           "## Results", "",
           "| Carrying rule | Delivered | Slipped | Failed | Missions with a rotor saturated | Time saturated, mean | Busiest rotor, mean load | Energy 5-9 s vs V4 reach |",
           "|---|---|---|---|---|---|---|---|"]
    base_e = {k: F["prior03_w"][k]["energy"] for k in keys}
    for a in BAL:
        R = F[a]
        d = sum(r["d"] for r in R.values())
        de = [100 * (R[k]["energy"] / base_e[k] - 1) for k in keys if np.isfinite(R[k]["energy"]) and base_e[k]]
        out.append(f"| {BAL_LABEL[a]} | {d} ({100 * d / n:.1f} %) | {sum(r['slip'] for r in R.values())} | "
                   f"{sum(r['f'] is not None for r in R.values())} | {100 * np.mean([r['sat'] > 0 for r in R.values()]):.0f} % | "
                   f"{100 * np.nanmean([r['sat'] for r in R.values()]):.1f} % | {100 * np.nanmean([r['busy'] for r in R.values()]):.0f} % | "
                   f"{np.median(de):+.1f} % |")
    from scipy.stats import binomtest
    out += ["", "Paired against V4's reach on the same missions (exact McNemar, two-sided; development seeds, exploratory):", "",
            "| Carrying rule | Rescued / lost | p | Change, seeds 310-314 / 315-319 |", "|---|---|---|---|"]
    a0 = F["prior03_w"]
    for a in BAL[1:]:
        w = sum(F[a][k]["d"] and not a0[k]["d"] for k in keys)
        lo = sum(a0[k]["d"] and not F[a][k]["d"] for k in keys)
        h = [sum(F[a][k]["d"] - a0[k]["d"] for k in keys if lo_ <= k[4] < hi) for lo_, hi in ((310, 315), (315, 320))]
        out.append(f"| {a} | +{w} / -{lo} | {binomtest(w, w + lo, 0.5).pvalue:.3f} | {h[0]:+d} / {h[1]:+d} |")
    for title, idx, vals in (("path", 3, ["line", "zigzag"]), ("wind", 1, list(X.HANDLING_WINDS)), ("mass (kg)", 2, [0.2, 0.5]),
                             ("offset", 0, list(X.HANDLING_OFFSETS))):
        out += ["", f"Delivered by {title}:", "", f"| {title} | " + " | ".join(BAL) + " |", "|---|" + "---|" * len(BAL)]
        for v in vals:
            out.append(f"| {v} | " + " | ".join(str(sum(r["d"] for kk, r in F[a].items() if kk[idx] == v)) for a in BAL) + " |")
    D = decisions(F, BAL)
    out += ["", "## Is the best carrying configuration different under different conditions?", "",
            "| Decision rule (choosing among the five carrying rules above) | Delivered (held-out halves of the seeds) |", "|---|---|",
            f"| One fixed rule for every mission, chosen on the other half | {D['fixed']} |",
            f"| One rule per true condition (offset x wind x mass), chosen on the other half | {D['per_condition']} |",
            f"| Best rule per mission in hindsight (optimistic bound for any decision-maker, sequential or not) | {D['hindsight']} |"]
    out += ["", "Why the folded rows slip: the zigzag path ends in a sudden stop (its reference speed drops from 0.9 m/s to 0 at 18.53 s; "
            "the line path slows smoothly to 20 s). The drone pitches hard to brake, and a folded parcel hangs lower below the drone, so the "
            "same pitch swings it harder (one inspected flight: 0.52 - 0.59 g folded against 0.28 - 0.31 g with V4's reach). Balancing "
            "frees rotor headroom (fewer saturations, fewer crashes) but makes the parcel more sensitive to the drone's own pitching. The "
            "path-aware rows return to V4's reach before the planned stop."]
    path = H.ROOT / "Plots" / "benchmark" / "payload_balance_feasibility_data.md"
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))
    return F, D


def ER_reach(a, m):
    import extra_reach as ER
    import payload_handling as PH
    phi = {"prior03_w": ER.phi_max(m), "bal045": PH.phi_for_offset(0.045, m), "bal030": PH.phi_for_offset(0.03, m),
           "balfold": ER.PHI_MIN}[a.removesuffix("_end")]
    return ER.S_E * np.sin(phi)
# Cups_Y1106
