"""
V5 stage 1, amended execution (Plots/benchmark/v5_observer_amendment_1.md, committed before this runner was started).

Same seeds, conditions and committed criteria as v5_observer_protocol.md. Changes only in what is flown and in which order:
  1. K_free = 20 is not flown in MuJoCo: with the arm attached the gain is min(K_free, c * omega_fixed) and c * omega_fixed <= 5.4 /s
     < 10 in every phase (validation flights), so K_free = 10 and 20 are the same controller there (verified bit-identical on
     representative flights). Their MuJoCo results are reported as identical; on AdaptiveQuadBench (no arm) they stay separate.
  2. Delivery missions are flown interleaved across the three distinct candidates, heaviest parcels first, in batches.
  3. After each batch, deterministic early rejection: a candidate is stopped only when no outcome of its remaining missions could
     satisfy the committed criteria N1-N4 (best case: every remaining mission delivered, completed and without threshold exceedance).
  4. General cells (N5) and the disturbance battery are flown only for candidates not rejected; rejected candidates are marked
     'not evaluated'. The battery is flown for V4, INDI and L1 in any case (with a diagnostic log for scoring the torque estimate).

    python Code/paper/v5_run.py run       # the amended execution (resumable)
    python Code/paper/v5_run.py report    # -> Plots/benchmark/v5_observer_dev.md, v5_observer_setting.json
"""
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import harness as H  # noqa: E402
import v5_dev as V  # noqa: E402

STATE = H.OUT / "v5_curtail_state.json"
BATCH = 280
LIGHT, MEDIUM = (0.1, 0.2), (0.3,)


def distinct():
    return tuple(m for m in V.cand_mods() if "+tds10c" in m)


def twin(mods):
    """The MuJoCo-identical K_free = 10 candidate of a K_free = 20 candidate."""
    return mods.replace("+tds20c", "+tds10c")


def keys(cfg):
    return [(sd, w, tr, l) for sd in V.DELIV_SEEDS for w in cfg["winds"] for tr in cfg["trajs"] for l in cfg["loads"]]


def _file(mods, k):
    sd, w, tr, l = k
    return H.OUT / "addf_dev" / f"{H.stem('ours', tr, l, sd, w, V._tag(mods))}.npz"


def outcomes(mods, cfg, only_done=True):
    out = {}
    for k in keys(cfg):
        if _file(mods, k).exists():
            out[k] = V._load("addf_dev", "ours", k[2], k[3], k[0], k[1], V._tag(mods))
    return out


def _best_case(A, Bp, ks):
    """Fill missing missions with the best possible outcome (delivered, completed, no exceedance)."""
    return {k: (Bp[k] if k in Bp else dict(d=True, c=True, over=False)) for k in ks}


def certain_failure(A, Bp, cfg):
    """Reasons a candidate can no longer pass N1-N4 whatever its remaining missions do (empty list = still possible)."""
    ks = keys(cfg)
    heavy = [k for k in ks if k[3] in V.HEAVY]
    Ad, Ahd = sum(A[k]["d"] for k in ks), sum(A[k]["d"] for k in heavy)
    Aover, Ac = sum(A[k]["over"] for k in ks), sum(A[k]["c"] for k in ks)
    Bb = _best_case(A, Bp, ks)
    why = []
    if sum(Bb[k]["d"] for k in ks) < Ad - 8:
        why.append("N1 count")
    if V._boot_diff(A, Bb, ks)[1] <= -2.5:
        why.append("N1 bound")
    if sum(Bb[k]["d"] for k in heavy) < Ahd - 6:
        why.append("N2 count")
    if V._boot_diff(A, Bb, heavy, seed=1)[1] <= -5.0:
        why.append("N2 bound")
    if sum(Bp[k]["over"] for k in Bp) > Aover + 8:
        why.append("N3")
    if sum(Bb[k]["c"] for k in ks) < Ac - 4:
        why.append("N4")
    return why


def _state():
    return json.loads(STATE.read_text()) if STATE.exists() else {"rejected": {}, "log": []}


def run():
    import compute_profile as CP
    cfg = H.load_config()
    p = H.method_params("ours", cfg)
    st = _state()
    A = outcomes(V.V4_MODS, cfg)
    todoA = [k for k in keys(cfg) if k not in A]
    if todoA:                                              # V4's own delivery set first (needed as the reference)
        H.run_jobs([("addf_dev", "ours", k[2], k[3], k[0], k[1], p, V._pert(V.V4_MODS), V._tag(V.V4_MODS)) for k in todoA], 22, "v5_ref")
        A = outcomes(V.V4_MODS, cfg)
    order = sorted(keys(cfg), key=lambda k: (-k[3], k[0], k[1], k[2]))     # heaviest first
    while True:
        alive = [m for m in distinct() if m not in st["rejected"]]
        for m in alive:
            Bp = outcomes(m, cfg)
            why = certain_failure(A, Bp, cfg)
            if why:
                st["rejected"][m] = dict(why=why, after=len(Bp), t=time.strftime("%Y-%m-%d %H:%M"))
                st["log"].append(f"{time.strftime('%H:%M')} rejected {m} after {len(Bp)} of 800 missions: {', '.join(why)}")
                print(st["log"][-1], flush=True)
        STATE.write_text(json.dumps(st, indent=1))
        alive = [m for m in distinct() if m not in st["rejected"]]
        todo = [("addf_dev", "ours", k[2], k[3], k[0], k[1], p, V._pert(m), V._tag(m)) for k in order for m in alive if not _file(m, k).exists()]
        if not todo:
            break
        st["log"].append(f"{time.strftime('%H:%M')} batch: {min(BATCH, len(todo))} of {len(todo)} remaining delivery flights, alive {alive}")
        print(st["log"][-1], flush=True)
        H.run_jobs(todo[:BATCH], 22, "v5_delivery")
    alive = [m for m in distinct() if m not in st["rejected"]]
    if alive:                                              # N5: general cells for survivors
        import benchmark as B
        B.run(22, [("ours_deployed" + m, t, c, i) for m in alive for t, c in B.F_CELLS for i in B.F_DEV_IDX])
    bat = []                                               # battery: V4, INDI, L1 and the survivors (diagnostic log on ours)
    for bk, fn in V.BATTERY.items():
        for meth, mods in [("ours", V.V4_MODS)] + [("ours", m) for m in alive] + [("indi", None), ("l1", None)]:
            pm = H.method_params(meth, cfg)
            for w in cfg["winds"]:
                for tr in cfg["trajs"]:
                    for l in cfg["loads"]:
                        for sd in V.BATT_SEEDS:
                            extra = fn(V._offset_angle(sd, tr, l))
                            base = dict(V._pert(mods), diag_log=True) if mods else {}
                            bat.append((f"v5_battery/{bk}", meth, tr, l, sd, w, pm, dict(base, **extra), V._tag(mods) if mods else ""))
    H.run_jobs(bat, 22, "v5_battery")
    st["log"].append(f"{time.strftime('%H:%M')} done; survivors {alive}")
    STATE.write_text(json.dumps(st, indent=1))
    print(st["log"][-1], flush=True)


# ------------------------------------------------------------------ report
def _summ(R, ks):
    rm = [R[k]["rmse"] for k in ks if k in R and np.isfinite(R[k]["rmse"])]
    sat = [R[k]["sat"] for k in ks if k in R and np.isfinite(R[k]["sat"])]
    return dict(n=sum(k in R for k in ks), d=sum(R[k]["d"] for k in ks if k in R), c=sum(R[k]["c"] for k in ks if k in R),
                over=sum(R[k]["over"] for k in ks if k in R), rmse=float(np.median(rm)) if rm else np.nan,
                sat=100 * float(np.mean(sat)) if sat else np.nan)


def _grasp_metrics(R, ks):
    """Grasp transition (5.0-7.0 s): peak tracking error and peak payload acceleration (g), medians over completed missions."""
    pe, pa = [], []
    for k in ks:
        if k not in R or not R[k]["c"]:
            continue
        L = R[k]["L"]
        s = (L[:, 0] >= 5.0) & (L[:, 0] <= 7.0)
        pe.append(100 * float(np.max(np.linalg.norm(L[s, 1:4] - L[s, 4:7], axis=1))))
        pa.append(float(np.nanmax(L[s, 9])) / 9.81 if np.isfinite(L[s, 9]).any() else np.nan)
    return float(np.median(pe)) if pe else np.nan, float(np.nanmedian(pa)) if pa else np.nan


def _torque_est_error(bk, mods, cfg):
    """Torque-estimate error where the applied external torque is known (battery torque conditions, diagnostic log): RMS of
    (tau_hat_body - applied_body) over 2-20 s, roll/pitch, N m. The observer also sees unmodelled torques (motor gain errors, model
    mismatch), so this is an upper bound on its error for the external part."""
    errs = []
    for sd in V.BATT_SEEDS:
        for w in cfg["winds"]:
            for tr in cfg["trajs"]:
                for l in cfg["loads"]:
                    f = H.OUT / f"v5_battery/{bk}" / f"{H.stem('ours', tr, l, sd, w, V._tag(mods))}.npz"
                    if not f.exists():
                        continue
                    z = np.load(f, allow_pickle=False)
                    if "diag" not in z.files or "torque_dist" not in z.files:
                        continue
                    D = z["diag"].astype(float)
                    td = json.loads(str(z["torque_dist"]))
                    t = D[:, 0]
                    app = np.outer(np.ones_like(t), td["const"]) + np.outer(np.sin(2 * np.pi * td["f"] * (t - 1.0)), td["amp"])
                    app[t < 1.0] = 0.0
                    s = t >= 2.0
                    errs.append(float(np.sqrt(np.mean(np.sum((D[s, 15:17] - app[s, :2]) ** 2, axis=1)))))
    return float(np.median(errs)) if errs else np.nan


def report():
    import benchmark as B
    from scipy.stats import binomtest
    cfg = H.load_config()
    st = _state()
    ks = keys(cfg)
    groups = {"heavy (0.4-0.5 kg)": [k for k in ks if k[3] in V.HEAVY], "medium (0.3 kg)": [k for k in ks if k[3] in MEDIUM],
              "light (0.1-0.2 kg)": [k for k in ks if k[3] in LIGHT]}
    A = outcomes(V.V4_MODS, cfg)
    aqb = lambda m: B._aqb_score("ours_v4" if m == V.V4_MODS else f"ours_v5k{m.split('tds')[1].split('c')[0]}")
    md = ["# V5 stage 1: payload-aware torque observer, development results (amended execution)", "",
          "Protocol `v5_observer_protocol.md`, execution amendment `v5_observer_amendment_1.md` (same seeds, conditions and criteria). "
          "Delivery set 800 missions (seeds 300-339, both paths, five loads, gusts x1 and x2). 'Threshold exceeded' = completed but the "
          "payload acceleration stayed above 0.5 g for 50 ms (the simulator has no grasp contact model; not a demonstrated grasp "
          "failure). The observer schedule is **not** based on a validated payload frequency model (both predictors failed "
          "validation, `v5_freq_validation.md`). In MuJoCo K_free = 10 and 20 are the same controller (amendment, verified "
          "bit-identical); they differ only on AdaptiveQuadBench.", "",
          "## Delivery set", "",
          "| Variant | Missions flown | Delivered | Rescued / lost vs V4 (p) | Diff [lower 95 %] (pp) | Heavy delivered | Heavy diff [lower 95 %] | "
          "Threshold exceeded | Completed | Status |", "|---|---|---|---|---|---|---|---|---|---|"]
    res = {}
    heavy = groups["heavy (0.4-0.5 kg)"]
    for m in (V.V4_MODS,) + distinct():
        Bp = A if m == V.V4_MODS else outcomes(m, cfg)
        common = [k for k in ks if k in Bp]
        dl, lb = V._boot_diff(A, Bp, common) if m != V.V4_MODS else (0.0, 0.0)
        hc = [k for k in heavy if k in Bp]
        hdl, hlb = V._boot_diff(A, Bp, hc, seed=1) if (m != V.V4_MODS and hc) else (0.0, 0.0)
        w = sum(Bp[k]["d"] and not A[k]["d"] for k in common)
        lo = sum(A[k]["d"] and not Bp[k]["d"] for k in common)
        p = binomtest(w, w + lo).pvalue if w + lo else 1.0
        s = _summ(Bp, ks)
        rej = st["rejected"].get(m)
        status = "reference" if m == V.V4_MODS else (f"rejected after {rej['after']} missions ({', '.join(rej['why'])}): certain failure"
                                                       if rej else "complete")
        res[m] = dict(s, diff=dl, lb=lb, hdiff=hdl, hlb=hlb, w=w, lo=lo, p=p, rejected=bool(rej), hd=sum(Bp[k]["d"] for k in hc),
                      hn=len(hc), A_on_common=sum(A[k]["d"] for k in common), Ahd_on_common=sum(A[k]["d"] for k in hc))
        nm = "V4 (frozen)" if m == V.V4_MODS else m.replace(V.V4_MODS + "+", "V4 + ")
        md.append(f"| {nm} | {s['n']} | {s['d']} (V4 on the same: {res[m]['A_on_common']}) | +{w} / -{lo} ({p:.2f}) | {dl:+.1f} [{lb:+.1f}] | "
                  f"{res[m]['hd']} of {len(hc)} (V4: {res[m]['Ahd_on_common']}) | {hdl:+.1f} [{hlb:+.1f}] | {s['over']} | {s['c']} | {status} |")
    md += ["", "Rejected candidates: counts are over the missions flown before rejection (heaviest first), compared with V4 on the same "
           "missions; they are not full-set results.", "", "## By payload class (missions flown; delivered / completed / threshold exceeded; "
           "median tracking RMSE of completed missions, cm; rotor saturation, % of time)", "",
           "| Variant | " + " | ".join(groups) + " |", "|---|" + "---|" * len(groups)]
    for m in (V.V4_MODS,) + distinct():
        Bp = A if m == V.V4_MODS else outcomes(m, cfg)
        cells = []
        for g, gk in groups.items():
            s = _summ(Bp, gk)
            cells.append("not flown" if not s["n"] else f"{s['d']} / {s['c']} / {s['over']} of {s['n']}; {s['rmse']:.1f} cm; {s['sat']:.2f} %")
        md.append(f"| {'V4 (frozen)' if m == V.V4_MODS else m.replace(V.V4_MODS + '+', 'V4 + ')} | " + " | ".join(cells) + " |")
    md += ["", "## Grasp transition (5-7 s; medians over completed missions flown)", "", "| Variant | Peak tracking error (cm) | Peak payload acceleration (g) |",
           "|---|---|---|"]
    for m in (V.V4_MODS,) + distinct():
        Bp = A if m == V.V4_MODS else outcomes(m, cfg)
        pe, pa = _grasp_metrics(Bp, [k for k in ks if k in Bp])
        md.append(f"| {'V4 (frozen)' if m == V.V4_MODS else m.replace(V.V4_MODS + '+', 'V4 + ')} | {pe:.1f} | {pa:.2f} |")
    # eligibility and selection (committed rule; K_free 20 shares its twin's MuJoCo results)
    alive = [m for m in distinct() if not res[m]["rejected"]]
    elig = {}
    for m in V.cand_mods():
        tw = twin(m)
        if res[tw]["rejected"]:
            elig[m] = "rejected (MuJoCo, certain failure)"
            continue
        r, rA = res[tw], res[V.V4_MODS]
        c = "ours_deployed" + tw
        try:
            ag = sum(x["done"] for x in B.f_cell_metrics(c, B.F_AGILE, B.F_DEV_IDX))
            ld = sum(x["done"] for x in B.f_cell_metrics(c, B.F_LOADED, B.F_DEV_IDX))
        except Exception:
            ag = ld = None
        agA = sum(x["done"] for x in B.f_cell_metrics("ours_deployed" + V.V4_MODS, B.F_AGILE, B.F_DEV_IDX))
        ldA = sum(x["done"] for x in B.f_cell_metrics("ours_deployed" + V.V4_MODS, B.F_LOADED, B.F_DEV_IDX))
        ok = all([r["d"] >= rA["d"] - 8, r["lb"] > -2.5, r["hd"] >= rA["hd"] - 6, r["hlb"] > -5.0, r["over"] <= rA["over"] + 8,
                  r["c"] >= rA["c"] - 4, ag is not None and ag >= agA, ld is not None and ld >= ldA - 1, aqb(m) < aqb(V.V4_MODS)])
        elig[m] = "eligible" if ok else "not eligible"
    md += ["", "## Eligibility (committed criteria N1-N6)", "", "| Candidate | AdaptiveQuadBench dev score (median RMSE) | Result |", "|---|---|---|"]
    for m in V.cand_mods():
        md.append(f"| {m.replace(V.V4_MODS + '+', 'V4 + ')} | {aqb(m):.3f} ({np.exp(aqb(m)):.3f} m) | {elig[m]} |")
    ok = [m for m in V.cand_mods() if elig[m] == "eligible"]
    best = None
    if ok:
        lo_ = min(aqb(m) for m in ok)
        tie = [m for m in ok if aqb(m) <= lo_ + np.log(1.02)]
        best = sorted(tie, key=lambda m: (-res[twin(m)]["d"], float(m.split("tds")[1].split("c")[0]), float(m.split("c")[-1].rstrip("f"))))[0]
    md += ["", f"**Selected: {best.replace(V.V4_MODS + '+', 'V4 + ') if best else 'none. No candidate passed the committed criteria; V4 is kept (protocol stop rule).'}**"]
    # battery
    md += ["", "## Disturbance battery (seeds 300-304; 100 missions per condition)", "",
           "Cells: delivered / completed, median tracking RMSE of completed missions (cm), threshold exceeded. Torque-estimate error: "
           "RMS of (estimate - applied external torque), roll/pitch, N m (upper bound: the observer also sees motor and model errors).", "",
           "| Variant | " + " | ".join(V.BATTERY) + " | Torque-estimate error (const / osc / combined) |", "|---|" + "---|" * (len(V.BATTERY) + 1)]
    for meth, mods in [("ours", V.V4_MODS)] + [("ours", m) for m in distinct()] + [("indi", None), ("l1", None)]:
        name = ("V4 (frozen)" if mods == V.V4_MODS else mods.replace(V.V4_MODS + "+", "V4 + ")) if meth == "ours" else meth.upper()
        if meth == "ours" and mods != V.V4_MODS and res[mods]["rejected"]:
            md.append(f"| {name} | " + " | ".join("not evaluated (rejected)" for _ in V.BATTERY) + " | not evaluated |")
            continue
        cells = []
        for bk in V.BATTERY:
            try:
                R = V._battery(bk, meth, mods, cfg)
            except FileNotFoundError:
                cells.append("missing")
                continue
            rm = [x["rmse"] for x in R.values() if np.isfinite(x["rmse"])]
            cells.append(f"{sum(x['d'] for x in R.values())} / {sum(x['c'] for x in R.values())}, {np.median(rm) if rm else np.nan:.1f}, "
                         f"{sum(x['over'] for x in R.values())}")
        te = "-" if meth != "ours" or mods == V.V4_MODS else " / ".join(f"{_torque_est_error(bk, mods, cfg):.3f}" for bk in ("torque_const", "torque_osc", "combined"))
        md.append(f"| {name} | " + " | ".join(cells) + f" | {te} |")
    md += ["", "## Early-rejection log", ""] + [f"- {x}" for x in st["log"] if "rejected" in x or "done" in x]
    V.SETTING.write_text(json.dumps(dict(selected=best, eligibility=elig, rows={k: {q: v for q, v in r.items()} for k, r in res.items()}),
                                    indent=1, default=float))
    (V.PLOTS / "v5_observer_dev.md").write_text("\n".join(md) + "\n<!-- Cups_Y1106 -->\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    {"run": run, "report": report}[sys.argv[1]]()
# Cups_Y1106
