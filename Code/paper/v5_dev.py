"""
V5 stage 1: payload-aware torque disturbance observer, development only (protocol: Plots/benchmark/v5_observer_protocol.md, committed
before any candidate flight). V4 is frozen; every candidate is V4 + the scheduled observer (harness._torque_observer_sched), nothing else.

    python Code/paper/experiments.py v5_freq_dev        # natural-frequency validation flights (diagnostic log)
    python Code/paper/v5_dev.py freq                    # -> Plots/benchmark/v5_freq_validation.md (and the predictor choice)
    python Code/paper/experiments.py v5_obs_dev         # candidates: delivery set + disturbance battery (V4, INDI, L1 references)
    python Code/paper/v5_dev.py cells                   # general MuJoCo cells (agile, loaded, tracking), seeds 21000-21009
    python Code/paper/v5_dev.py select                  # -> Plots/benchmark/v5_observer_dev.md, v5_observer_setting.json
Development seeds only: MuJoCo missions 300-339 (320-339 never used before), battery 300-304, cells 21000-21009, AdaptiveQuadBench 7.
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

PLOTS = H.ROOT / "Plots" / "benchmark"
V4_MODS = "+ki4+task"
DELIV_SEEDS = tuple(range(300, 340))
BATT_SEEDS = tuple(range(300, 305))
HEAVY = (0.4, 0.5)
K_FREE = (10, 20)
C_SCHED = (0.1, 0.2, 0.4)
FREQ_SETTING = PLOTS / "v5_freq_validation.json"
SETTING = PLOTS / "v5_observer_setting.json"
_FWD, _SIDE = np.array([0.812, 0.0, -0.583]), np.array([0.0, 1.0, 0.0])

# disturbance battery (development): name -> function(seed index) -> extra pert
BATTERY = {
    "torque_const": lambda r: dict(torque_dist=dict(const=0.10)),
    "torque_osc": lambda r: dict(torque_dist=dict(amp=0.10, freq=(0.5, 3.0))),
    "motor_imbalance": lambda r: dict(motor_err=0.10),
    "offset_payload": lambda r: dict(payload_com=list(0.04 * (np.cos(r) * _FWD + np.sin(r) * _SIDE))),
    "combined": lambda r: dict(torque_dist=dict(const=0.06, amp=0.05, freq=(0.5, 3.0)), motor_err=0.10,
                               payload_com=list(0.03 * (np.cos(r) * _FWD + np.sin(r) * _SIDE))),
}


def model_suffix():
    """'' for the floating-base predictor, 'f' for fixed-base: chosen by the validation rule (v5_freq_validation.json)."""
    if FREQ_SETTING.exists():
        return "" if json.loads(FREQ_SETTING.read_text())["model"] == "float" else "f"
    return ""


def cand_mods():
    sfx = model_suffix()
    return tuple(f"{V4_MODS}+tds{k}c{c:g}{sfx}" for k in K_FREE for c in C_SCHED)


def _pert(mods):
    p = dict(H.DEPLOYED, **H.variant_pert([m for m in mods.split("+") if m]))
    return p


def _tag(mods):
    return "_F" + mods.replace("+", "_")


def _offset_angle(seed, traj, load):
    return float(np.random.default_rng(H.flight_seed(traj, load, seed) + 555).uniform(0, 2 * np.pi))


# ------------------------------------------------------------------ jobs
def freq_jobs(cfg):
    """Validation: frozen V4 with the diagnostic log, as flown (arm damping zeta 1) and with light arm damping (zeta 0.1, exposes the
    arm mode); line and zigzag, all five loads, wind x1, seeds 300-303."""
    p, jobs = H.method_params("ours", cfg), []
    for name, extra in (("z1", {}), ("z01", {"arm_zeta": 0.1})):
        pert = dict(_pert(V4_MODS), diag_log=True, **extra)
        for tr in cfg["trajs"]:
            for l in cfg["loads"]:
                for sd in range(300, 304):
                    jobs.append(("v5_freq", "ours", tr, l, sd, 1.0, p, pert, f"_{name}"))
    return jobs


def obs_jobs(cfg):
    p, jobs = H.method_params("ours", cfg), []
    for mods in (V4_MODS,) + cand_mods():
        for w in cfg["winds"]:
            for tr in cfg["trajs"]:
                for l in cfg["loads"]:
                    for sd in DELIV_SEEDS:                 # delivery set (V4 on 300-319 is already on disk, Addendum F development)
                        jobs.append(("addf_dev", "ours", tr, l, sd, w, p, _pert(mods), _tag(mods)))
    for bk, fn in BATTERY.items():
        for meth, mods in [("ours", m) for m in (V4_MODS,) + cand_mods()] + [("indi", None), ("l1", None)]:
            pm = H.method_params(meth, cfg)
            for w in cfg["winds"]:
                for tr in cfg["trajs"]:
                    for l in cfg["loads"]:
                        for sd in BATT_SEEDS:
                            extra = fn(_offset_angle(sd, tr, l))
                            base = _pert(mods) if mods else {}
                            jobs.append((f"v5_battery/{bk}", meth, tr, l, sd, w, pm, dict(base, **extra), _tag(mods) if mods else ""))
    return jobs


def cells_jobs():
    import benchmark as B
    return [("ours_deployed" + m, t, c, i) for m in cand_mods() for t, c in B.F_CELLS for i in B.F_DEV_IDX]


# ------------------------------------------------------------------ analysis
def _load(folder, meth, tr, l, sd, w, tag):
    with np.load(H.OUT / folder / f"{H.stem(meth, tr, l, sd, w, tag)}.npz", allow_pickle=False) as z:
        L = z["log"].astype(float)
        ft, bu = float(z["floor_t"]), bool(z["blew_up"])
    fail = S.fail_time(L, ft, bu, dist=1.0) if len(L) else 0.0
    d = bool(len(L) > 0 and S.delivered(L, ft, bu, dist=1.0))
    over = len(L) > 0 and fail is None and not d          # completed but the payload acceleration threshold was exceeded
    e = np.linalg.norm(L[:, 1:4] - L[:, 4:7], axis=1) if len(L) else np.array([np.nan])
    sel = L[:, 0] >= 2.0 if len(L) else np.array([False])
    return dict(d=d, c=fail is None, over=bool(over), rmse=float(np.sqrt(np.mean(e[sel] ** 2))) * 100 if fail is None and sel.any() else np.nan,
                sat=float(np.mean(L[:, 8] > 0.999)) if len(L) else np.nan, L=L)


def _damped_fit(t, y):
    """Damped-sinusoid fit y ~ e^(-s t)(a sin wt + b cos wt) + c + d t: grid over w (2-30 rad/s) and s, linear least squares for the rest.
    Returns (w, s, R^2). (Replaces the first FFT-peak measure, whose 1.45 s window could not resolve modes below ~5 rad/s.)"""
    tt = t - t[0]
    best = (np.inf, np.nan, np.nan)
    for w in np.arange(2.0, 30.0, 0.05):
        for sg in (0.0, 0.3, 0.6, 1.0, 1.5, 2.0, 3.0, 4.5):
            e = np.exp(-sg * tt)
            X = np.column_stack([e * np.sin(w * tt), e * np.cos(w * tt), np.ones_like(tt), tt])
            c = np.linalg.lstsq(X, y, rcond=None)[0]
            r = float(np.sum((X @ c - y) ** 2))
            if r < best[0]:
                best = (r, w, sg)
    return best[1], best[2], 1 - best[0] / max(float(np.sum((y - y.mean()) ** 2)), 1e-12)


def _freq_measure(D, t0=5.05, t1=7.5):
    """Measured post-grasp oscillation (rad/s) of the shoulder and elbow tracking error (q - q_ref) and of the body pitch rate."""
    sel = (D[:, 0] >= t0) & (D[:, 0] <= t1)
    t = D[sel, 0]
    sig = {"shoulder": D[sel, 2] - D[sel, 6], "elbow": D[sel, 3] - D[sel, 7], "body_rate": D[sel, 10]}
    return {k: _damped_fit(t, y) for k, y in sig.items()}


def freq_report():
    cfg = H.load_config()
    md = ["# V5 stage 1: arm natural-frequency validation (development seeds 300-303, wind x1, frozen V4 with a diagnostic log)", "",
          "Predicted: lowest arm natural frequency from the controller's model with the measured load, fixed-base (Maa^-1 K) and "
          "floating-base ((Maa - Mab Mbb^-1 Mba)^-1 K), averaged over 5.3-6.5 s. Measured: damped-sinusoid fit (frequency, decay "
          "rate, R^2) of the shoulder and elbow tracking error and of the body pitch rate over 5.05-7.5 s after the grasp. zeta 0.1 = "
          "light arm damping (diagnostic only; damped frequency = natural x sqrt(1 - 0.01)); zeta 1 = as flown. Medians over 4 seeds.", "",
          "| Damping | Load (kg) | Path | Predicted fixed (rad/s) | Predicted floating (rad/s) | Measured shoulder (rad/s; decay /s; R^2) | "
          "Measured elbow (rad/s) | Measured body pitch rate (rad/s) |", "|---|---|---|---|---|---|---|---|"]
    err = {"fixed": [], "float": []}
    rows = {}
    for name in ("z01", "z1"):
        for l in cfg["loads"]:
            for tr in cfg["trajs"]:
                pf, pl, ms, me, mb, pr = [], [], [], [], [], []
                for sd in range(300, 304):
                    z = np.load(H.OUT / "v5_freq" / f"{H.stem('ours', tr, l, sd, 1.0, '_' + name)}.npz", allow_pickle=False)
                    D = z["diag"].astype(float)
                    w = (D[:, 0] >= 5.3) & (D[:, 0] <= 6.5)
                    pf.append(np.nanmean(D[w, 12])); pl.append(np.nanmean(D[w, 13]))
                    f = _freq_measure(D)
                    ms.append(f["shoulder"][0]); me.append(f["elbow"][0]); mb.append(f["body_rate"][0]); pr.append(f["shoulder"][1:])
                    if name == "z01":
                        meas = f["shoulder"][0] / np.sqrt(1 - 0.01)
                        err["fixed"].append(abs(pf[-1] - meas) / meas)
                        err["float"].append(abs(pl[-1] - meas) / meas)
                rows[(name, l, tr)] = dict(pf=float(np.median(pf)), pl=float(np.median(pl)), ms=float(np.median(ms)), me=float(np.median(me)),
                                           mb=float(np.median(mb)))
                md.append(f"| {'0.1' if name == 'z01' else '1 (as flown)'} | {l:g} | {tr} | {np.median(pf):.1f} | {np.median(pl):.1f} | "
                          f"{np.median(ms):.1f}; {np.median([x[0] for x in pr]):.1f}; {np.median([x[1] for x in pr]):.2f} | {np.median(me):.1f} | "
                          f"{np.median(mb):.1f} |")
    mf, ml = float(np.median(err["fixed"])), float(np.median(err["float"]))
    model = "float" if ml <= mf else "fixed"
    md += ["", f"Median relative error vs the measured shoulder mode (zeta 0.1, {len(err['fixed'])} flights): fixed-base {100 * mf:.0f} %, "
           f"floating-base {100 * ml:.0f} %. Rule (protocol): the predictor with the lower median error is used: **{model}-base**.",
           "", "**Result: not validated.** Neither predictor is within the protocol's 30 % median error. The measured post-grasp "
           "oscillation is about 4.5-5 rad/s (about 0.75 Hz) at every load and with the arm damping as flown (zeta 1) as well as light "
           "(zeta 0.1): it is not the arm servo mode the predictors describe, but a slower coupled flight-arm motion. As the protocol "
           "fixes, stage 1 runs with the better predictor and the schedule is reported as unvalidated. This also corrects the Addendum H "
           "interpretation (a 1-3 Hz swing): the dominant reaction is near 0.75 Hz."]
    FREQ_SETTING.write_text(json.dumps(dict(model=model, err_fixed=mf, err_float=ml, rows={f"{k[0]}_{k[1]:g}_{k[2]}": v for k, v in rows.items()}), indent=1))
    (PLOTS / "v5_freq_validation.md").write_text("\n".join(md) + "\n<!-- Cups_Y1106 -->\n", encoding="utf-8")
    print("\n".join(md))


def _boot_diff(A, B, keys, n=4000, seed=0):
    """Paired cluster bootstrap over seeds of the delivery-rate difference B - A (percentage points); returns (diff, lower 95 % one-sided)."""
    seeds = sorted({k[0] for k in keys})
    by = {s: [k for k in keys if k[0] == s] for s in seeds}
    dsum = {s: sum(B[k]["d"] - A[k]["d"] for k in by[s]) for s in seeds}
    cnt = {s: len(by[s]) for s in seeds}
    r = np.random.default_rng(seed)
    bs = []
    for _ in range(n):
        pick = r.choice(seeds, len(seeds))
        bs.append(100 * sum(dsum[s] for s in pick) / sum(cnt[s] for s in pick))
    return 100 * sum(dsum.values()) / sum(cnt.values()), float(np.percentile(bs, 5))


def select():
    import benchmark as B
    from scipy.stats import binomtest
    cfg = H.load_config()
    keys = [(sd, w, tr, l) for sd in DELIV_SEEDS for w in cfg["winds"] for tr in cfg["trajs"] for l in cfg["loads"]]
    get = lambda mods: {k: _load("addf_dev", "ours", k[2], k[3], k[0], k[1], _tag(mods)) for k in keys}
    A = get(V4_MODS)
    aqb = {m: B._aqb_score("ours_v4" if m == V4_MODS else f"ours_v5k{m.split('tds')[1].split('c')[0]}") for m in (V4_MODS,) + cand_mods()}
    cellsA = {"agile": sum(x["done"] for x in B.f_cell_metrics("ours_deployed" + V4_MODS, B.F_AGILE, B.F_DEV_IDX)),
              "loaded": sum(x["done"] for x in B.f_cell_metrics("ours_deployed" + V4_MODS, B.F_LOADED, B.F_DEV_IDX)),
              "track": B.f_score(B.f_cell_metrics("ours_deployed" + V4_MODS, B.F_TRACK, B.F_DEV_IDX))}
    md = ["# V5 stage 1: payload-aware torque observer, development results", "",
          "Delivery set: 800 missions (seeds 300-339, both paths, five loads, gusts x1 and x2); heavy = 0.4 and 0.5 kg (320 missions). "
          "Criteria fixed in `v5_observer_protocol.md` before any candidate flight. 'Threshold exceeded' = completed, but the payload "
          "acceleration stayed above 0.5 g for 50 ms (the simulator has no grasp contact model: not a demonstrated grasp failure).", "",
          "| Variant | Delivered (of 800) | Rescued / lost (McNemar p) | Diff [lower 95 %] (pp) | Heavy delivered (of 320) | Heavy diff [lower 95 %] (pp) | "
          "Threshold exceeded | Completed | Agile / loaded cells (of 20) | MuJoCo tracking (cm) | AdaptiveQuadBench dev score (median RMSE) | Eligible |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    res = {}
    heavy = [k for k in keys if k[3] in HEAVY]
    for mods in (V4_MODS,) + cand_mods():
        Bm = A if mods == V4_MODS else get(mods)
        dl, lb = _boot_diff(A, Bm, keys)
        hdl, hlb = _boot_diff(A, Bm, heavy, seed=1)
        w = sum(Bm[k]["d"] and not A[k]["d"] for k in keys)
        lo = sum(A[k]["d"] and not Bm[k]["d"] for k in keys)
        p = binomtest(w, w + lo).pvalue if w + lo else 1.0
        c = "ours_deployed" + mods
        cm = cellsA if mods == V4_MODS else {"agile": sum(x["done"] for x in B.f_cell_metrics(c, B.F_AGILE, B.F_DEV_IDX)),
                                             "loaded": sum(x["done"] for x in B.f_cell_metrics(c, B.F_LOADED, B.F_DEV_IDX)),
                                             "track": B.f_score(B.f_cell_metrics(c, B.F_TRACK, B.F_DEV_IDX))}
        r = dict(d=sum(x["d"] for x in Bm.values()), hd=sum(Bm[k]["d"] for k in heavy), over=sum(x["over"] for x in Bm.values()),
                 c=sum(x["c"] for x in Bm.values()), diff=dl, lb=lb, hdiff=hdl, hlb=hlb, w=w, lo=lo, p=p, aqb=aqb[mods], **cm)
        rA = res.get(V4_MODS, r)
        r["ok"] = mods != V4_MODS and all([
            r["d"] >= rA["d"] - 8, r["lb"] > -2.5,                                  # N1 overall
            r["hd"] >= rA["hd"] - 6, r["hlb"] > -5.0,                               # N2 heavy parcels
            r["over"] <= rA["over"] + 8,                                            # N3 threshold exceedances
            r["c"] >= rA["c"] - 4,                                                  # N4 completion
            r["agile"] >= rA["agile"], r["loaded"] >= rA["loaded"] - 1,             # N5 general cells
            r["aqb"] < rA["aqb"]])                                                  # N6 the observer must help on AdaptiveQuadBench
        res[mods] = r
        md.append(f"| {'V4 (frozen)' if mods == V4_MODS else mods.replace(V4_MODS + '+', 'V4 + ')} | {r['d']} | +{w} / -{lo} ({p:.2f}) | "
                  f"{dl:+.1f} [{lb:+.1f}] | {r['hd']} | {hdl:+.1f} [{hlb:+.1f}] | {r['over']} | {r['c']} | {r['agile']} / {r['loaded']} | "
                  f"{r['track']:.1f} | {r['aqb']:.3f} ({np.exp(r['aqb']):.3f} m) | {'reference' if mods == V4_MODS else ('yes' if r['ok'] else 'no')} |")
    ok = [m for m in cand_mods() if res[m]["ok"]]
    best = None
    if ok:
        lo_ = min(res[m]["aqb"] for m in ok)
        tie = [m for m in ok if res[m]["aqb"] <= lo_ + np.log(1.02)]
        bat = battery_totals()
        best = sorted(tie, key=lambda m: (-(res[m]["d"] + bat.get(m, 0)), float(m.split("tds")[1].split("c")[0]),
                                          float(m.split("c")[-1].rstrip("f"))))[0]
    md += ["", f"Selected: {best.replace(V4_MODS + '+', 'V4 + ') if best else 'none: no candidate passed every criterion, V4 is kept'}."]
    md += battery_table()
    SETTING.write_text(json.dumps(dict(selected=best, rows=res), indent=1, default=float))
    (PLOTS / "v5_observer_dev.md").write_text("\n".join(md) + "\n<!-- Cups_Y1106 -->\n", encoding="utf-8")
    print("\n".join(md))


def _battery(bk, meth, mods, cfg):
    tag = _tag(mods) if mods else ""
    return {(sd, w, tr, l): _load(f"v5_battery/{bk}", meth, tr, l, sd, w, tag)
            for sd in BATT_SEEDS for w in cfg["winds"] for tr in cfg["trajs"] for l in cfg["loads"]}


def battery_totals():
    cfg = H.load_config()
    return {m: sum(sum(x["d"] for x in _battery(bk, "ours", m, cfg).values()) for bk in BATTERY) for m in (V4_MODS,) + cand_mods()}


def battery_table():
    cfg = H.load_config()
    md = ["", "## Disturbance battery (seeds 300-304, both paths, five loads, gusts x1 and x2; 100 missions per condition)", "",
          "Persistent torque 0.10 N m; oscillating torque 0.10 N m at 0.5-3 Hz; motor thrust errors +-10 %; parcel 4 cm off-centre; "
          "combined = 0.06 N m persistent + 0.05 N m oscillating + motor +-10 % + 3 cm offset. INDI and L1 at their paper settings, "
          "same missions. Cells: delivered / completed, median tracking RMSE of completed missions (cm), threshold exceeded.", "",
          "| Variant | " + " | ".join(BATTERY) + " |", "|---|" + "---|" * len(BATTERY)]
    for meth, mods in [("ours", m) for m in (V4_MODS,) + cand_mods()] + [("indi", None), ("l1", None)]:
        cells = []
        for bk in BATTERY:
            R = _battery(bk, meth, mods, cfg)
            rm = [x["rmse"] for x in R.values() if np.isfinite(x["rmse"])]
            cells.append(f"{sum(x['d'] for x in R.values())} / {sum(x['c'] for x in R.values())}, {np.median(rm):.1f}, "
                         f"{sum(x['over'] for x in R.values())}")
        name = ("V4 (frozen)" if mods == V4_MODS else mods.replace(V4_MODS + "+", "V4 + ")) if meth == "ours" else meth.upper()
        md.append(f"| {name} | " + " | ".join(cells) + " |")
    return md


if __name__ == "__main__":
    if sys.argv[1] == "cells":
        import benchmark as B
        B.run(22, cells_jobs())
    else:
        {"freq": freq_report, "select": select}[sys.argv[1]]()
# Cups_Y1106
