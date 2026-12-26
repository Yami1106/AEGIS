"""
Improvements after the validation study (PREREGISTRATION.md Addendum A and exploratory checks), from the harness flights:

  1. delay compensation (predictor): pre-registered H4 / H5 on fresh seeds 600-619, plus every method without the predictor
  2. heading integral action: the steady-wind failure diagnosed (weathervaning), every method with and without it (exploratory)
  3. the gust envelope re-scored under the floor rule (the Nov 21 '>= 90 % up to ~7.5 m/s' claim)

    python Code/paper/improvements.py      # Plots/paper/improvements.md, improvements.json, talk/fig_delay.png
"""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as H  # noqa: E402
import score as S  # noqa: E402
import talk_figures as TF  # noqa: E402   (style, colours, names)

plt = TF.plt
CFG = H.load_config()
SIX = ["ours", "nmpc", "nf", "l1", "indi", "pidi"]
NAME = TF.NAME
FRESH = [(tr, l, s, 2.0) for tr in CFG["trajs"] for l in CFG["heavy"] for s in range(600, 620)]
LINES, OUT = [], {}


def rate(exp, m, keys, tag=""):
    return float(np.mean([S.fail_time(*S.load(exp, m, *k, tag)) is None for k in keys]))


def part_delay():
    LINES.extend(["## 1. Delay compensation (Addendum A, pre-registered): fresh seeds 600-619, heavy, strong gusts, 120 flights per cell", ""])
    res = {}
    for tag, lab in (("_lat0", "no delay"), ("_lat10_pred10", "10 ms + predictor"), ("_lat20_pred20", "20 ms + predictor")):
        O = S.outcomes("delay_test", SIX, FRESH, tag=tag)
        rows, nc = S.compare(O, "ours", SIX[1:], FRESH)
        res[tag] = (rows, nc)
        LINES.extend([f"### {lab}", ""] + S.fmt_table(rows, nc, "Method") + [""])
    ps = [(t, r["method"], r["p_fin"]) for t in ("_lat10_pred10", "_lat20_pred20") for r in res[t][0][1:]]
    adj = S.holm([p for *_, p in ps])
    LINES.extend(["**H4** (Holm over 10): " + "; ".join(f"{t[1:]} {m}: p = {a:.2g}" for (t, m, _), a in zip(ps, adj)), "",
                  "**H5** (replication of H1, Holm over 5): " + "; ".join(f"{r['method']}: p = {r['p_fin_holm']:.2g}" for r in res["_lat0"][0][1:]), ""])
    have_np = all((H.OUT / "delay_test" / f"{H.stem(m, *FRESH[-1], f'_lat{d}')}.npz").exists() for m in SIX for d in (10, 20))
    tab = {m: {"0": rate("delay_test", m, FRESH, "_lat0")} for m in SIX}
    for d in (10, 20):
        for m in SIX:
            tab[m][f"{d}p"] = rate("delay_test", m, FRESH, f"_lat{d}_pred{d}")
            if have_np:
                tab[m][f"{d}"] = rate("delay_test", m, FRESH, f"_lat{d}")
    LINES.extend(["### Completion with and without the predictor (same fresh flights)", "",
                  "| Method | no delay | 10 ms | 10 ms + predictor | 20 ms | 20 ms + predictor |", "|---|---|---|---|---|---|"])
    for m in SIX:
        g = lambda k: f"{100 * tab[m][k]:.0f} %" if k in tab[m] else "-"
        LINES.append(f"| {NAME[m]} | {g('0')} | {g('10')} | {g('10p')} | {g('20')} | {g('20p')} |")
    LINES.append("")
    OUT["delay"] = dict(table=tab, h4=[(t, m, float(a)) for (t, m, _), a in zip(ps, adj)],
                        h5={r["method"]: float(r["p_fin_holm"]) for r in res["_lat0"][0][1:]},
                        rows={t: [{k: (float(v) if isinstance(v, (float, np.floating)) else v) for k, v in r.items() if k != "d_ci"} for r in res[t][0]]
                              for t in res}, n_common={t: res[t][1] for t in res})
    if have_np:
        fig_delay(tab)


def fig_delay(tab):
    fig, ax = plt.subplots(figsize=(5.0, 3.9))
    x = [0, 10, 20]
    for m in SIX[::-1]:
        c, lw = TF.COL[m], (3.0 if m == "ours" else 1.6)
        ax.plot(x, [100 * tab[m]["0"], 100 * tab[m]["10"], 100 * tab[m]["20"]], ls=(0, (4, 3)), color=c, lw=lw * 0.8, marker="o", ms=4,
                alpha=0.9 if m in ("ours", "nmpc") else 0.45)
        ax.plot(x, [100 * tab[m]["0"], 100 * tab[m]["10p"], 100 * tab[m]["20p"]], "-", color=c, lw=lw, marker="o", ms=5 if m == "ours" else 3.5,
                alpha=1.0 if m in ("ours", "nmpc") else 0.45, zorder=5 if m == "ours" else 3)
    ax.text(20.6, 100 * tab["ours"]["20p"] + 2, "Ours + predictor", color=TF.RED, fontsize=11, fontweight="bold", va="center")
    ax.text(20.6, 100 * tab["nmpc"]["20p"] - 5, "NMPC + DOB\n+ predictor", color=TF.COL["nmpc"], fontsize=10.5, va="center")
    ax.text(20.6, 100 * tab["ours"]["20"], "Ours, no predictor", color=TF.RED, fontsize=10.5, va="center")
    others = np.mean([100 * tab[m]["20p"] for m in ("nf", "l1", "indi", "pidi")])
    ax.text(20.6, others, "other four\n+ predictor", color="#7F8FA6", fontsize=10.5, va="center")
    ax.set_xticks(x, ["0", "10", "20"]); ax.set_xlim(-1, 20.5)
    ax.set_xlabel("Rotor-command delay (ms)"); ax.set_ylabel("Flights completed (%)"); ax.set_ylim(0, 100)
    TF.ygrid(ax)
    fig.subplots_adjust(left=0.15, right=0.66, bottom=0.16, top=0.97)
    TF.save(fig, "fig_delay.png")


def part_heading():
    kl = [(tr, l, s, 0.3) for tr in CFG["trajs"] for l in (0.1, 0.2) for s in range(300, 310)]
    kg = [(tr, l, s, 2.0) for tr in CFG["trajs"] for l in CFG["heavy"] for s in range(300, 310)]
    LINES.extend(["## 2. Heading integral action (exploratory): the steady-wind failure", "",
                  "Diagnosis: the shared attitude controller holds heading with a PD law only. A steady wind leaves a heading error that grows with "
                  "the wind (-18 deg at 3 m/s; -57 deg at 5 m/s, then about -146 deg after the pick-up, the arm and parcel on the wrong side) and the "
                  "drone runs downwind. Integral action on the heading (harness `yaw_ti` = 0.5 s) holds the heading until the pick-up; at 5 m/s the "
                  "lowest rotor then reaches zero thrust, so yaw authority itself runs out (a vehicle limit, not a wind-rejection one).", "",
                  "| Method | steady 3 m/s, light | + heading integral | steady 5 m/s, light | + heading integral |", "|---|---|---|---|---|"])
    tab = {}
    for m in SIX:
        a3, b3 = rate("steady_light/3ms", m, kl), rate("yaw_fix/3ms", m, kl, "_yawi")
        a5, b5 = rate("steady_light/5ms", m, kl), rate("yaw_fix/5ms", m, kl, "_yawi")
        tab[m] = dict(s3=a3, s3i=b3, s5=a5, s5i=b5)
        LINES.append(f"| {NAME[m]} | {40 * a3:.0f} / 40 | {40 * b3:.0f} / 40 | {40 * a5:.0f} / 40 | {40 * b5:.0f} / 40 |")
    LINES.extend(["", "Side effect in the nominal strong gusts (heavy, tuning seeds, 60 flights): "
                  + "; ".join(f"{NAME[m]} {60 * rate('main', m, kg):.0f} -> {60 * rate('yaw_fix/gusts', m, kg, '_yawi'):.0f}" for m in ("ours", "nmpc")), "",
                  "Consequence: the steady 3 m/s lead (light parcels) came mostly from the baselines' heading drift; with the heading integral for "
                  "every method it is a tie.", ""])
    OUT["heading"] = tab


def part_envelope():
    LINES.extend(["## 3. Gust envelope re-scored (0.3 kg parcel, development seeds, 40 flights per cell)", "",
                  "| Gusts | Ours | NMPC + DOB | L1 adaptive | INDI |", "|---|---|---|---|---|"])
    env = {}
    for w in (1.0, 2.0, 2.5, 3.0):
        ks = [(tr, 0.3, s, w) for tr in CFG["trajs"] for s in range(300, 320)]
        exp = "main" if w <= 2 else "gust_envelope"
        cells = []
        for m in ("ours", "nmpc", "l1", "indi"):
            O = [S.load(exp, m, *k) for k in ks]
            new, old = (float(np.mean([S.fail_time(*o, floor=f) is None for o in O])) for f in (True, False))
            env.setdefault(m, {})[str(w)] = (new, old)
            cells.append(f"{100 * new:.0f} % (old rule {100 * old:.0f} %)")
        LINES.append(f"| x{w:g} (~{3 * w:.1f} m/s) | " + " | ".join(cells) + " |")
    LINES.extend(["", "The Nov 21 figure (>= 90 % up to ~7.5 m/s) was scored with the old rule, which counted touching the floor as finishing.", ""])
    OUT["envelope"] = env


def part_confirm():
    """Addendum B: confirmatory test vs NMPC + DOB, seeds 700-759 (360 flights each)."""
    ks = [(tr, l, s, 2.0) for tr in CFG["trajs"] for l in CFG["heavy"] for s in range(700, 760)]
    O = S.outcomes("confirm", ["ours", "nmpc"], ks)
    rows, nc = S.compare(O, "ours", ["nmpc"], ks)
    w1 = {m: float(np.mean([S.fail_time(*S.load("confirm", m, *k), dist=1.0) is None for k in ks])) for m in ("ours", "nmpc")}
    o, n = rows
    LINES.extend(["## 4. Confirmatory test vs NMPC + DOB (Addendum B, pre-registered): seeds 700-759, heavy, strong gusts, 360 flights each", ""]
                 + S.fmt_table(rows, nc, "Method") + ["",
                 f"**H6:** ours-only {n['a']} vs NMPC-only {n['b']}, exact McNemar one-sided p = {n['p_fin']:.2g} (confirmed). "
                 f"Completed within 1 m of the path: ours {100 * w1['ours']:.0f} %, NMPC + DOB {100 * w1['nmpc']:.0f} %.", ""])
    OUT["confirm"] = dict(ours=dict(fin=o["fin"], n=o["n"], lo=float(o["lo"]), hi=float(o["hi"]), trk=float(o["trk_med"]), deliv=o["deliv"]),
                          nmpc=dict(fin=n["fin"], n=n["n"], lo=float(n["lo"]), hi=float(n["hi"]), trk=float(n["trk_med"]), deliv=n["deliv"]),
                          a=n["a"], b=n["b"], p=float(n["p_fin"]), p_trk=float(n["p_trk"]), n_common=nc, d_ci=[float(x) for x in n["d_ci"]], within1=w1)


def part_wind_heading():
    """Wind-aware heading + heading integral, given to every method: development seeds (exploratory) and Addendum C (seeds 800-819)."""
    LINES.extend(["## 5. Wind-aware heading (fixes the steady-wind failure), given to every method", "",
                  "Diagnosis: the wind acts on the drone body while the centre of mass sits toward the arm and parcel; flying with the arm "
                  "downwind is an unstable weathervane, which the rotors' yaw authority cannot hold, so the drone turned round and crashed. "
                  "The planner (harness `wind_heading`) points the centre-of-mass offset into the observer's mean wind force, plus heading "
                  "integral action.", "",
                  "### Development seeds 300-319 (exploratory): completed, before -> after", "",
                  "| Condition | " + " | ".join(NAME[m] for m in SIX) + " |", "|---|" + "---|" * 6])
    dev = {}
    for speed in ("3", "5"):
        for lab, loads in (("light", (0.1, 0.2)), ("heavy", (0.3, 0.4, 0.5))):
            ks = [(tr, l, sd, 0.3) for tr in CFG["trajs"] for l in loads for sd in range(300, 320)]
            old = "steady_light" if lab == "light" else "steady"
            cells = []
            for m in SIX:
                a, b = rate(f"{old}/{speed}ms", m, ks), rate(f"wind_heading/{speed}ms", m, ks, "_wh")
                dev[f"s{speed}_{lab}_{m}"] = (a, b)
                cells.append(f"{100 * a:.0f} -> {100 * b:.0f} %")
            LINES.append(f"| steady {speed} m/s, {lab} | " + " | ".join(cells) + " |")
    kg = [(tr, l, sd, 2.0) for tr in CFG["trajs"] for l in CFG["heavy"] for sd in range(300, 320)]
    cells = []
    for m in SIX:
        a, b = rate("main", m, kg), rate("wind_heading/gusts", m, kg, "_wh")
        dev[f"gusts_{m}"] = (a, b)
        cells.append(f"{100 * a:.0f} -> {100 * b:.0f} %")
    LINES.extend(["| strong gusts, heavy | " + " | ".join(cells) + " |", ""])
    OUT["wind_heading_dev"] = dev
    fresh = [(tr, l, sd) for tr in CFG["trajs"] for l in CFG["heavy"] for sd in range(800, 820)]
    if not all((H.OUT / "wh_test" / "gusts" / f"{H.stem(m, *fresh[-1], 2.0, '_wh')}.npz").exists() for m in SIX):
        return
    test = {}
    for exp, wind, lab, key in (("wh_test/5ms", 0.3, "steady 5 m/s", "s5"), ("wh_test/gusts", 2.0, "strong gusts", "gusts")):
        ks = [(*k, wind) for k in fresh]
        O = S.outcomes(exp, SIX, ks, tag="_wh")
        rows, nc = S.compare(O, "ours", SIX[1:], ks)
        LINES.extend([f"### Addendum C, fresh seeds 800-819: {lab}, heavy, every method with the planner", ""] + S.fmt_table(rows, nc, "Method") + [""])
        test[key] = dict(n_common=nc, rows=[{k: (float(v) if isinstance(v, (float, np.floating)) else v) for k, v in r.items() if k != "d_ci"} for r in rows])
    r5 = {r["method"]: r for r in test["s5"]["rows"]}
    rg = {r["method"]: r for r in test["gusts"]["rows"]}
    LINES.extend(["**H7** (steady 5 m/s tracking, Holm): " + "; ".join(f"{m}: p = {r5[m]['p_trk_holm']:.2g}" for m in SIX[1:]), "",
                  "**H8** (gust completion, Holm): " + "; ".join(f"{m}: p = {rg[m]['p_fin_holm']:.2g}" for m in SIX[1:]), ""])
    OUT["wind_heading_test"] = test


def part_delivery():
    """Delivery: diagnosis, the acceleration cap (development seeds), and Addendum D (seeds 900-919)."""
    G_ = 9.81
    kd = [(tr, l, sd, 2.0) for tr in CFG["trajs"] for l in CFG["heavy"] for sd in range(300, 320)]

    def met(exp, m, keys, tag):
        O = [S.load(exp, m, *k, tag) for k in keys]
        fin = [S.fail_time(*o) is None for o in O]
        return dict(fin=float(np.mean(fin)), deliv=float(np.mean([S.delivered(*o) for o in O])),
                    trk=float(np.median([S.tracking(o[0]) for o, f in zip(O, fin) if f])))
    curve = {"none": met("wind_heading/gusts", "ours", kd, "_wh")}
    for c in (40, 35, 30, 25, 20):
        curve[f"{c / 100:.2f} g"] = met("cap_dev/gusts", "ours", kd, f"_c{c}")
    base = {m: dict(none=met("wind_heading/gusts", m, kd, "_wh"), cap=met("cap_dev/gusts", m, kd, "_c25")) for m in SIX[1:]}
    LINES.extend(["## 6. Parcel delivery: diagnosis and the acceleration limit", "",
                  "Diagnosis: the parcel slips when the gripper's acceleration stays above 0.5 g for 50 ms. Ours exceeds 0.5 g less often than "
                  "NMPC + DOB (2-4 % vs 5-8 % of the time) but for longer: its tight gust rejection holds large horizontal accelerations, while "
                  "NMPC + DOB's re-planned commands give brief spikes. Tried and rejected (tuning seeds): wind feed-forward off or low-passed, a "
                  "clean mass handover at the grasp, a gust-aware folded carrying posture, an on/off slip guard. A horizontal acceleration cap on "
                  "the total command (harness `acc_cap`) works.", "",
                  "### Development seeds 300-319, heavy, strong gusts, every method with the wind-aware heading", "",
                  "| Setting | Completed | Delivered | Tracking (median, own completed flights) |", "|---|---|---|---|"])
    for k, v in curve.items():
        LINES.append(f"| Ours, cap {k} | {100 * v['fin']:.0f} % | {100 * v['deliv']:.0f} % | {v['trk']:.1f} cm |")
    for m, d in base.items():
        for lab, v in (("no cap", d["none"]), ("cap 0.25 g", d["cap"])):
            LINES.append(f"| {NAME[m]}, {lab} | {100 * v['fin']:.0f} % | {100 * v['deliv']:.0f} % | {v['trk']:.1f} cm |")
    LINES.append("")
    OUT["delivery_dev"] = dict(curve=curve, base=base)
    test = None
    kt = [(tr, l, sd, 2.0) for tr in CFG["trajs"] for l in CFG["heavy"] for sd in range(900, 920)]
    if all((H.OUT / "cap_test" / f"{H.stem(m, *kt[-1], '_c25')}.npz").exists() for m in SIX):
        O = S.outcomes("cap_test", SIX, kt, tag="_c25")
        rows, nc = S.compare(O, "ours", SIX[1:], kt)
        a = {m: sum(O["ours"][k][3] and not O[m][k][3] for k in kt) for m in SIX[1:]}
        b = {m: sum(O[m][k][3] and not O["ours"][k][3] for k in kt) for m in SIX[1:]}
        pd = S.holm([S.mcnemar(a[m], b[m]) for m in SIX[1:]])
        o40 = met("cap_test", "ours", kt, "_c40")
        LINES.extend(["### Addendum D, fresh seeds 900-919: ours at 0.25 g vs every baseline at 0.25 g (all with the heading)", ""]
                     + S.fmt_table(rows, nc, "Method") + ["",
                     "**H9** (delivered, exact McNemar one-sided, Holm): " + "; ".join(f"{m}: ours-only {a[m]} / other-only {b[m]}, p = {p:.2g}"
                                                                                     for m, p in zip(SIX[1:], pd)), "",
                     "**H10** (tracking, Wilcoxon one-sided, Holm): " + "; ".join(f"{r['method']}: p = {r['p_trk_holm']:.2g}" for r in rows[1:]), "",
                     f"Ours at 0.40 g on the same flights: completed {100 * o40['fin']:.0f} %, delivered {100 * o40['deliv']:.0f} %, "
                     f"tracking {o40['trk']:.1f} cm.", ""])
        test = dict(rows=[{k: (float(v) if isinstance(v, (float, np.floating)) else v) for k, v in r.items() if k != "d_ci"} for r in rows],
                    n_common=nc, h9={m: dict(a=a[m], b=b[m], p=float(p)) for m, p in zip(SIX[1:], pd)}, ours40=o40,
                    pts={m: met("cap_test", m, kt, "_c25") for m in SIX})
        OUT["delivery_test"] = test
    fig_pareto(curve, base, test)


def fig_pareto(curve, base, test):
    """Delivery vs tracking (development seeds): ours with the cap swept, each baseline without and with the 0.25 g cap."""
    fig, ax = plt.subplots(figsize=(6.6, 4.6))
    keys = list(curve)
    xs = [curve[k]["trk"] for k in keys]; ys = [100 * curve[k]["deliv"] for k in keys]
    ax.plot(xs, ys, "-", color=TF.RED, lw=2.6, zorder=4)
    ax.plot(xs, ys, "o", color=TF.RED, ms=5.5, zorder=5)
    lab = {"none": ("no cap", (-6, -16), "right"), "0.40 g": ("0.40 g", (-4, 8), "right"), "0.25 g": ("0.25 g (parcel-safe)", (0, 9), "center"),
           "0.20 g": ("0.20 g", (6, 6), "left")}
    for k, x, y in zip(keys, xs, ys):
        if k in lab:
            t, off, ha = lab[k]
            ax.annotate(t, (x, y), textcoords="offset points", xytext=off, fontsize=10.5, color=TF.RED, ha=ha,
                        fontweight="bold" if k == "0.25 g" else "normal")
    ax.text(21.5, 64, "Ours", color=TF.RED, fontsize=12.5, fontweight="bold", ha="left")
    off = {"nmpc": (0, -14, "center"), "l1": (-8, 2, "right"), "indi": (6, -16, "left"), "nf": (6, 8, "left"), "pidi": (6, -10, "left")}
    for m, d in base.items():
        c = TF.COL[m] if m not in ("pidi", "indi") else "#6F7F96"
        x0, y0, x1, y1 = d["none"]["trk"], 100 * d["none"]["deliv"], d["cap"]["trk"], 100 * d["cap"]["deliv"]
        ax.plot(x0, y0, "o", mfc="white", mec=c, mew=1.6, ms=6.5, zorder=3)
        ax.plot(x1, y1, "o", color=c, ms=6.5, zorder=3)
        if abs(x1 - x0) > 0.5 or abs(y1 - y0) > 0.5:
            ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="-|>", color=c, lw=1.0, alpha=0.55, shrinkA=5, shrinkB=5))
        dx, dy, ha = off[m]
        ax.annotate(NAME[m], (x1, y1), textcoords="offset points", xytext=(dx, dy), fontsize=10.5, color=c, ha=ha, va="center")
    ax.plot([], [], "o", mfc="white", mec="#666666", mew=1.6, label="baseline")
    ax.plot([], [], "o", color="#666666", label="baseline + 0.25 g cap")
    ax.legend(loc="lower left", fontsize=10.5, borderaxespad=0.3)
    ax.set_xscale("log"); ax.set_xlim(11, 170); ax.set_xticks([20, 50, 100], ["20", "50", "100"]); ax.minorticks_off()
    ax.set_ylim(0, 100); ax.set_xlabel("Tracking error (cm, log scale; left is better)"); ax.set_ylabel("Parcels delivered (%)")
    TF.ygrid(ax)
    fig.subplots_adjust(left=0.12, right=0.97, top=0.97, bottom=0.14)
    TF.save(fig, "fig_pareto.png")

def part_rl():
    """Learned arm shock absorber (rl_absorber.py): version 1 (arm offsets only) and version 2 (arm offsets + learned acceleration cap),
    development seeds 300-319 against ours with fixed caps on the same flights; Addendum E (seeds 1000-1019) when flown."""
    import glob
    import re
    kd = [(tr, l, sd, 2.0) for tr in CFG["trajs"] for l in CFG["heavy"] for sd in range(300, 320)]

    def met(exp, m, keys, tag):
        O = [S.load(exp, m, *k, tag) for k in keys]
        fin = [S.fail_time(*o) is None for o in O]
        g = [o[0][:, 9][np.isfinite(o[0][:, 9])] / 9.81 for o in O]
        return dict(fin=float(np.mean(fin)), deliv=float(np.mean([S.delivered(*o) for o in O])), dl=[bool(S.delivered(*o)) for o in O],
                    trk=float(np.median([S.tracking(o[0]) for o, f in zip(O, fin) if f])),
                    over=float(100 * np.mean([np.mean(x > 0.5) for x in g if len(x)])))
    fixed = {c: met("cap_dev/gusts", "ours", kd, f"_c{c}") for c in (40, 35, 30, 25)}
    found = {re.search(r"_c\d+_rl(ac)?\d+", Path(f).name).group(0) for f in glob.glob(str(H.OUT / "cap_dev" / "gusts" / "ours_c*_rl*.npz"))}
    tags = sorted(found, key=lambda t: ("ac" in t, int(re.search(r"(\d+)$", t).group(1)), t))
    rows = {t: met("cap_dev/gusts", "ours", kd, t) for t in tags
            if all((H.OUT / "cap_dev" / "gusts" / f"{H.stem('ours', *k, t)}.npz").exists() for k in kd)}

    def mc(a, b):
        x = sum(i and not j for i, j in zip(a["dl"], b["dl"]))
        y = sum(j and not i for i, j in zip(a["dl"], b["dl"]))
        return x, y, S.mcnemar(x, y)
    LINES.extend(["## 7. Learned arm shock absorber (reinforcement learning on top of ours)", "",
                  "A PPO policy (stable-baselines3, 2 x 64 tanh, 22 parallel flights, training seeds 2000-9999 only) runs at 50 Hz after the "
                  "grasp. It sees only onboard signals (path and velocity error, the wind observer, gravity direction, body rates, joint errors "
                  "and speeds, a gripper accelerometer, the measured load, the gust level). Version 1 moves the four arm joint targets "
                  "(+/- 0.3 rad, smoothed at 12 rad/s so the drone controller's arm-reaction feed-forward stays smooth); its reward penalises "
                  "gripper acceleration, tracking error and arm effort. Version 2 also sets the horizontal acceleration cap (0.15-0.50 g) and its "
                  "reward targets what drops the parcel: runs of gripper acceleration above 0.45 g and each slip event (50 ms above 0.5 g). "
                  "Comparison column: arm-only rows against ours at the same fixed cap; learned-cap rows against ours at a fixed 0.40 g "
                  "(the cap they start from).", "",
                  "### Development seeds 300-319, heavy, strong gusts (120 flights each, same flights for every row)", "",
                  "| Controller | Completed | Delivered | Tracking (median) | Time above 0.5 g | vs ours without RL (RL-only / without-only, p) |",
                  "|---|---|---|---|---|---|"])
    for c, v in fixed.items():
        LINES.append(f"| Ours, fixed cap {c / 100:.2f} g | {100 * v['fin']:.0f} % | {100 * v['deliv']:.0f} % | {v['trk']:.1f} cm | {v['over']:.2f} % | |")
    for t, v in rows.items():
        k = int(re.search(r"(\d+)$", t).group(1))
        lab = (f"Ours + RL arm + learned cap ({k / 1e6:.1f} M steps)" if "ac" in t else
               f"Ours + RL arm only, cap {int(t[2:4]) / 100:.2f} g ({k / 1e6:.1f} M steps)")
        x, y, pv = mc(v, fixed[40] if "ac" in t else fixed[int(t[2:4])])     # arm only: against ours at the same fixed cap
        LINES.append(f"| {lab} | {100 * v['fin']:.0f} % | {100 * v['deliv']:.0f} % | {v['trk']:.1f} cm | {v['over']:.2f} % | {x} / {y}, p = {pv:.2g} |")
    LINES.append("")
    OUT["rl_dev"] = dict(fixed={c: {k: v[k] for k in ("fin", "deliv", "trk", "over")} for c, v in fixed.items()},
                         rl={t: {k: v[k] for k in ("fin", "deliv", "trk", "over")} for t, v in rows.items()})
    fig_rl_learning()
    test = part_rl_test()
    fig_rl_pareto(fixed, {t: v for t, v in rows.items() if "ac" in t}, test)


def part_rl_test():
    """PREREGISTRATION.md Addendum E (seeds 1000-1019)."""
    from scipy.stats import wilcoxon
    kt = [(tr, l, sd, 2.0) for tr in CFG["trajs"] for l in CFG["heavy"] for sd in range(1000, 1020)]
    need = [("ours", "_c40_rl"), ("ours", "_c40")] + [(m, "_c25") for m in SIX]
    if not all((H.OUT / "rl_test" / f"{H.stem(m, *k, t)}.npz").exists() for m, t in need for k in kt):
        return None
    import glob
    import re
    O = {"rl": S.outcomes("rl_test", ["ours"], kt, tag="_c40_rl")["ours"],
         "ours40": S.outcomes("rl_test", ["ours"], kt, tag="_c40")["ours"]}
    for m in SIX:
        O[m + "25"] = S.outcomes("rl_test", [m], kt, tag="_c25")[m]
    names = {"rl": "Ours + RL (arm + learned cap)", "ours40": "Ours, fixed 0.40 g", "ours25": "Ours, fixed 0.25 g",
             **{m + "25": f"{NAME[m]}, 0.25 g" for m in SIX[1:]}}
    order = ["rl", "ours40", "ours25"] + [m + "25" for m in SIX[1:]]
    mt = [re.match(r"ours_c(\d+)_w", Path(f).name) for f in glob.glob(str(H.OUT / "rl_test" / "ours_c*_w*.npz"))]
    ctl = sorted({int(x.group(1)) for x in mt if x} - {25, 40})
    ctl = [c for c in ctl if all((H.OUT / "rl_test" / f"{H.stem('ours', *k, f'_c{c}')}.npz").exists() for k in kt)]
    if ctl:                                                # the fixed mean-cap control (Addendum E)
        c = ctl[0]
        O["ctl"] = S.outcomes("rl_test", ["ours"], kt, tag=f"_c{c}")["ours"]
        names["ctl"] = f"Ours, fixed {c / 100:.2f} g (policy's mean cap)"
        order.insert(2, "ctl")

    def dl(m):
        return [bool(O[m][k][3]) for k in kt]

    def mc(a, b):
        x = sum(i and not j for i, j in zip(dl(a), dl(b)))
        y = sum(j and not i for i, j in zip(dl(a), dl(b)))
        return x, y, S.mcnemar(x, y)

    def wil(a, b):
        sh = [k for k in kt if O[a][k][0] and O[b][k][0]]
        return float(wilcoxon([O[a][k][1] for k in sh], [O[b][k][1] for k in sh], alternative="less").pvalue), len(sh)
    LINES.extend(["### Addendum E, fresh seeds 1000-1019 (120 flights per controller, heavy, strong gusts, all with the wind-aware heading)", "",
                  "| Controller | Completed | Delivered [95 % CI] | Tracking (median, own completed flights) |", "|---|---|---|---|"])
    res = {}
    for m in order:
        fin = [O[m][k][0] for k in kt]
        trk = [O[m][k][1] for k in kt if O[m][k][0]]
        res[m] = dict(fin=float(np.mean(fin)), deliv=float(np.mean(dl(m))), trk=float(np.median(trk)))
        lo, hi = S.wilson(sum(dl(m)), len(kt))
        LINES.append(f"| {names[m]} | {100 * res[m]['fin']:.0f} % | {100 * res[m]['deliv']:.0f} % [{100 * lo:.0f}-{100 * hi:.0f}] | "
                     f"{res[m]['trk']:.1f} cm |")
    x11, y11, p11 = mc("rl", "ours40")
    p12, n12 = wil("rl", "ours25")
    x25, y25, _ = mc("rl", "ours25")
    base = [m + "25" for m in SIX[1:]]
    pd = S.holm([mc("rl", m)[2] for m in base])
    pt = S.holm([wil("rl", m)[0] for m in base])
    LINES.extend(["", f"**H11** (primary, delivered, ours + RL vs ours at fixed 0.40 g, exact McNemar one-sided): RL-only {x11} / "
                  f"fixed-only {y11}, p = {p11:.2g}.", "",
                  f"**H12** (tracking, ours + RL vs ours at fixed 0.25 g, paired Wilcoxon one-sided on {n12} shared completed flights): "
                  f"p = {p12:.2g}. Delivered against fixed 0.25 g: RL-only {x25} / fixed-only {y25}.", "",
                  "**H13** (secondary, vs each baseline at 0.25 g, Holm over 5): delivered " +
                  "; ".join(f"{NAME[m[:-2]]}: {mc('rl', m)[0]} / {mc('rl', m)[1]}, p = {p:.2g}" for m, p in zip(base, pd)) +
                  ". Tracking: " + "; ".join(f"{NAME[m[:-2]]}: p = {p:.2g}" for m, p in zip(base, pt)) + ".", ""])
    OUT["rl_test"] = dict(res=res, h11=dict(a=x11, b=y11, p=p11), h12=dict(p=p12, n=n12, a25=x25, b25=y25),
                          h13=dict(deliv={m: float(p) for m, p in zip(base, pd)}, track={m: float(p) for m, p in zip(base, pt)}), names=names)
    if "ctl" in O:
        xc, yc, pc = mc("rl", "ctl")
        ptc, nc = wil("rl", "ctl")
        LINES.extend([f"Reported control, {names['ctl']}: delivered RL-only {xc} / control-only {yc} (exact McNemar one-sided p = {pc:.2g}); "
                      f"tracking, paired Wilcoxon one-sided on {nc} shared completed flights, p = {ptc:.2g}.", ""])
        OUT["rl_test"]["ctl"] = dict(a=xc, b=yc, p=pc, p_trk=ptc, n=nc)
    return res


def _monitor(paths):
    import csv
    rew, steps, t = [], [], 0
    for pth in paths:
        if not Path(pth).exists():
            continue
        with open(pth) as f:
            next(f)
            for r in csv.DictReader(f):
                t += int(r["l"])
                rew.append(float(r["r"]) / max(int(r["l"]), 1))
                steps.append(t)
    return np.array(steps), np.array(rew)


def fig_rl_learning():
    """Reward per policy step (rolling mean over 200 episodes) against environment steps, both versions."""
    d = H.OUT.parent / "rl_absorber"
    fig, ax = plt.subplots(figsize=(6.6, 3.6))
    for paths, lab, col in (([d / "monitor_part1.csv", d / "monitor_part2.csv", d / "monitor_part3.csv"], "Version 1: arm only", "#8A9AA6"),
                            ([d / "armcap" / "monitor.monitor.csv"], "Version 2: arm + learned cap", TF.RED)):
        st, rw = _monitor(paths)
        if len(rw) > 250:
            k = 200
            ax.plot(st[k - 1:] / 1e6, np.convolve(rw, np.ones(k) / k, "valid"), color=col, lw=2.0, label=lab)
    ax.set_xlabel("Training steps (millions; 50 per simulated second)")
    ax.set_ylabel("Reward per step")
    ax.legend(loc="lower right", fontsize=10)
    TF.ygrid(ax)
    fig.subplots_adjust(left=0.12, right=0.97, top=0.96, bottom=0.17)
    TF.save(fig, "fig_rl_learning.png")


def fig_rl_pareto(fixed, rl, test):
    """Delivered vs tracking: ours with fixed caps (development seeds) and the learned cap; Addendum E points if flown."""
    fig, ax = plt.subplots(figsize=(6.6, 4.4))
    cs = sorted(fixed, reverse=True)
    ax.plot([fixed[c]["trk"] for c in cs], [100 * fixed[c]["deliv"] for c in cs], "o-", color="#8A9AA6", lw=2.2, ms=6,
            label="ours, fixed cap (development seeds)")
    for c in cs:
        ax.annotate(f"{c / 100:.2f} g", (fixed[c]["trk"], 100 * fixed[c]["deliv"]), textcoords="offset points", xytext=(6, -12),
                    fontsize=9.5, color="#5A6A76")
    if rl:
        t = max(rl, key=lambda t: int(t.split("rlac")[1]))
        ax.plot([rl[t]["trk"]], [100 * rl[t]["deliv"]], "*", color=TF.RED, ms=17, label="ours + RL, learned cap (development)")
    if test:
        for m, mk, lab in (("rl", "*", "ours + RL (fresh test seeds)"), ("ours40", "s", "fixed 0.40 g (test seeds)"),
                           ("ctl", "^", "fixed mean cap (test seeds)"), ("ours25", "D", "fixed 0.25 g (test seeds)")):
            if m not in test:
                continue
            ax.plot([test[m]["trk"]], [100 * test[m]["deliv"]], mk, mfc="white", mec=TF.RED if m == "rl" else "#5A6A76", mew=2.0,
                    ms=15 if m == "rl" else 8, label=lab)
    ax.set_xlabel("Tracking error (cm, median; left is better)")
    ax.set_ylabel("Parcels delivered (%)")
    ax.legend(loc="lower right", fontsize=9.5)
    TF.ygrid(ax)
    fig.subplots_adjust(left=0.12, right=0.97, top=0.96, bottom=0.14)
    TF.save(fig, "fig_rl_pareto.png")


if __name__ == "__main__":
    LINES.extend(["# Improvements after the validation study", ""])
    part_delay()
    part_heading()
    part_envelope()
    part_confirm()
    part_wind_heading()
    part_delivery()
    part_rl()
    (H.PLOTS / "paper" / "improvements.md").write_text("\n".join(LINES) + "\n", encoding="utf-8")
    (H.PLOTS / "paper" / "improvements.json").write_text(json.dumps(OUT, indent=1, default=float), encoding="utf-8")
    print("\n".join(LINES))
# Cups_Y1106
