"""
Figures and tables of the paper validation study (PREREGISTRATION.md), from the harness flights. Each part runs only if its flights exist.

    python Code/paper/report.py          # Plots/paper/*.png and Plots/paper/results.md
"""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import experiments as E  # noqa: E402
import harness as H  # noqa: E402
import score as S  # noqa: E402

OUT = H.PLOTS / "paper"
SIX = ["ours", "nmpc", "nf", "l1", "indi", "pidi"]
NAME = {"ours": "Ours", "nmpc": "NMPC + DOB", "nf": "Neural-Fly", "l1": "L1 adaptive", "indi": "INDI", "pidi": "High-integral PID",
        "l1_gust": "L1 + our gust stiffening", "indi_gust": "INDI + our gust stiffening", "nf_steady": "Neural-Fly (steady-wind model)"}
COL = {"ours": "#AB192D", "nmpc": "#2F3C7E", "nf": "#2C6A8C", "l1": "#B7A079", "indi": "#7A6A4F", "pidi": "#4F4A3F",
       "l1_gust": "#E3C98F", "indi_gust": "#B89F74", "nf_steady": "#9EC3D6"}
plt.rcParams.update({"font.family": "serif", "font.size": 11, "axes.spines.top": False, "axes.spines.right": False})
CFG = H.load_config()
RESULTS = {}


def keep(name, rows, n_common=None):
    """Key numbers for the deck (results.json)."""
    RESULTS[name] = dict(n_common=n_common, rows=[{k: (float(v) if isinstance(v, (np.floating, float)) else [float(x) for x in v] if isinstance(v, np.ndarray) else v)
                                                   for k, v in r.items()} for r in rows])


LINES = ["# Paper validation study: results", "", f"Settings frozen in Code/paper/config.json (equal-budget tuning). Primary rule: tilt > 100 deg, > 5 m from the path, or touching the floor.", ""]


def have(exp, methods, keys, tag=""):
    return all((H.OUT / exp / f"{H.stem(m, *k, tag)}.npz").exists() for m in methods for k in keys)


def keys_of(seeds, winds, loads):
    return [(tr, l, s, w) for w in winds for tr in CFG["trajs"] for l in loads for s in seeds]


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=170)
    plt.close(fig)
    print("wrote", name, flush=True)


def bar_ci(ax, rows, title):
    for i, r in enumerate(rows):
        p = 100 * r["fin"] / r["n"]
        ax.bar(i, p, color=COL[r["method"]], yerr=[[p - 100 * r["lo"]], [100 * r["hi"] - p]], capsize=4, error_kw=dict(lw=1.2))
        star = ""
        if "p_fin_holm" in r:
            star = "***" if r["p_fin_holm"] < 0.001 else "**" if r["p_fin_holm"] < 0.01 else "*" if r["p_fin_holm"] < 0.05 else "n.s."
        ax.text(i, 100 * r["hi"] + 2, f"{p:.0f} %\n{star}", ha="center", fontsize=9)
    ax.set_xticks(range(len(rows)), [NAME[r["method"]] for r in rows], rotation=20, ha="right", fontsize=9)
    ax.set_ylim(0, 112); ax.set_ylabel("Flights finished (%)  [95 % CI]"); ax.set_title(title, fontsize=11); ax.grid(axis="y", alpha=0.3)


def part_test():
    seeds = E.rng(CFG["seeds"]["test_new"])
    kh = keys_of(seeds, [2.0], CFG["heavy"])
    if not have("test_new", SIX, kh):
        return
    O = S.outcomes("test_new", SIX, kh)
    rows, nc = S.compare(O, "ours", SIX[1:], kh)
    keep("test_heavy_w2", rows, nc)
    LINES.extend(["## H1 / H2: new test seeds 500-519, heavy parcels, wind x2 (120 flights per method, run once after freezing)", ""] + S.fmt_table(rows, nc, "Method") + [""])
    ka = keys_of(seeds, [1.0], CFG["heavy"])
    O1 = S.outcomes("test_new", SIX, ka)
    r1, n1 = S.compare(O1, "ours", SIX[1:], ka)
    keep("test_heavy_w1", r1, n1)
    kall = keys_of(seeds, [2.0], CFG["loads"])
    ra, na = S.compare(S.outcomes("test_new", SIX, kall), "ours", SIX[1:], kall)
    keep("test_all_w2", ra, na)
    LINES.extend(["## New test seeds, heavy parcels, wind x1", ""] + S.fmt_table(r1, n1, "Method") + [""])
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    bar_ci(axes[0], rows, "Heavy parcels, strong wind (gusts ~6 m/s): 120 new test flights each")
    bar_ci(axes[1], r1, "Heavy parcels, normal wind (gusts ~3 m/s): 120 new test flights each")
    fig.text(0.5, 0.005, "McNemar exact test vs ours, one-sided, Holm-corrected: *** p<0.001, ** p<0.01, * p<0.05", ha="center", fontsize=9, color="#555")
    save(fig, "h1_finish_test.png")
    # H2: paired tracking
    common = [k for k in kh if all(O[m][k][0] for m in SIX)]
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    data = [[O[m][k][1] for k in common] for m in SIX]
    bp = ax.boxplot(data, showfliers=False, widths=0.6, patch_artist=True, medianprops=dict(color="k"))
    for b, m in zip(bp["boxes"], SIX):
        b.set_facecolor(COL[m]); b.set_alpha(0.85)
    r = np.random.default_rng(0)
    for i, d in enumerate(data, 1):
        ax.scatter(i + r.uniform(-0.18, 0.18, len(d)), d, s=6, color="k", alpha=0.3, zorder=3)
    for i, row in enumerate(rows):
        if "p_trk_holm" in row:
            ax.text(i + 1, 1.01, f"{row['d_med']:+.1f} cm\np={row['p_trk_holm']:.0e}", ha="center", va="bottom", fontsize=8,
                    transform=ax.get_xaxis_transform())
    ax.set_xticks(range(1, 7), [NAME[m] for m in SIX], rotation=20, ha="right", fontsize=9)
    ax.set_ylabel("Tracking error, RMS (cm)"); ax.grid(axis="y", alpha=0.3)
    ax.set_title(f"Same flights only: the {len(common)} new test flights all six finished (heavy, strong wind)\n"
                 "above each box: median gap to ours, Wilcoxon p (Holm)", fontsize=10, pad=30)
    save(fig, "h2_tracking_test.png")
    # rule sensitivity on the new test seeds
    LINES.extend(["## Failure-rule and parcel-slip sensitivity, new test seeds, heavy, wind x2", ""] + S.rule_sensitivity("test_new", SIX, kh) + [""])
    rules = [("tilt 100°, 5 m\n(primary)", S.PRIMARY), ("tilt 60°", dict(tilt=60, dist=5, floor=True)), ("2 m from\nthe path", dict(tilt=100, dist=2, floor=True)),
             ("1 m from\nthe path", dict(tilt=100, dist=1, floor=True))]
    fig, ax = plt.subplots(figsize=(8.5, 4.4))
    x = np.arange(len(rules))
    for m in SIX:
        v = [100 * np.mean([S.fail_time(*S.load("test_new", m, *k), **rule) is None for k in kh]) for _, rule in rules]
        ax.plot(x, v, "-o", color=COL[m], lw=2.6 if m == "ours" else 1.4, label=NAME[m])
    ax.set_xticks(x, [r[0] for r in rules]); ax.set_ylabel("Flights finished (%)"); ax.set_ylim(0, 100); ax.grid(alpha=0.3)
    ax.legend(fontsize=8, ncol=2); ax.set_title("Stricter failure rules (all also count touching the floor): new test seeds, heavy, strong wind", fontsize=10)
    save(fig, "rules_test.png")


def part_hybrids():
    seeds = E.rng(CFG["seeds"]["dev"])
    kh = keys_of(seeds, [2.0], CFG["heavy"])
    ms = ["ours", "l1_gust", "l1", "indi_gust", "indi", "nmpc"]
    if not have("main", ms, kh):
        return
    O = S.outcomes("main", ms, kh)
    rows, nc = S.compare(O, "ours", ms[1:], kh)
    keep("hybrids", rows, nc)
    LINES.extend(["## Hybrids: a baseline + our gust stiffening (development seeds, heavy, wind x2)", ""] + S.fmt_table(rows, nc, "Method") + [""])
    return rows


def part_ablation():
    seeds = E.rng(CFG["seeds"]["dev"])
    kh = keys_of(seeds, [2.0], CFG["heavy"])
    ms = [m for m in H.METHODS if m.startswith("abl_")]
    if not have("ablation", ms, kh):
        return None
    fin = {m: 100 * np.mean([S.fail_time(*S.load("ablation", m, *k)) is None for k in kh]) for m in ms}
    RESULTS["ablation"] = {m: float(v) for m, v in fin.items()}
    LINES.extend(["## Factorial ablation of ours (development seeds, heavy, wind x2, 120 flights each)", "",
                  "| Wind feed-forward | Gust stiffening | Damping | Observer mass | Finished |", "|---|---|---|---|---|"])
    for m in sorted(ms, key=lambda m: -fin[m]):
        _, ff, g, dm, om = m.split("_")
        LINES.append(f"| {'on' if ff[-1] == '1' else 'off'} | {'on' if g[-1] == '1' else 'off'} | {dm} | {'measured' if om[-1] == '1' else 'robot only'} | {fin[m]:.0f} % |")
    LINES.append("")
    fig, axes = plt.subplots(1, 2, figsize=(12, 3.8), sharey=True)
    cols = [("ff0", "g0"), ("ff1", "g0"), ("ff0", "g1"), ("ff1", "g1")]
    clab = ["neither", "feed-" + chr(10) + "forward", "gust" + chr(10) + "stiffening", "both"]
    for ax, om, ttl in zip(axes, ("m1", "m0"), ("Observer uses the measured parcel mass", "Observer uses the robot's mass only")):
        M = np.array([[fin[f"abl_{ff}_{g}_{dm}_{om}"] for ff, g in cols] for dm in ("none", "fixed", "weighed")])
        im = ax.imshow(M, cmap="RdYlGn", vmin=30, vmax=95, aspect="auto")
        for i in range(3):
            for j in range(4):
                ax.text(j, i, f"{M[i, j]:.0f}", ha="center", va="center", fontsize=11, fontweight="bold" if (i == 2 and j == 3 and om == "m1") else None)
        ax.set_xticks(range(4), clab, fontsize=9); ax.set_yticks(range(3), ["no arm damping", "damping for 0.5 kg", "damping for the measured parcel"], fontsize=9)
        ax.set_title(ttl, fontsize=10)
    fig.colorbar(im, ax=axes, label="Finished (%)", shrink=0.9)
    fig.suptitle("Which part does the work: all 24 combinations, 120 flights each (heavy, strong wind)", fontsize=11)
    fig.savefig(OUT / "ablation_factorial.png", dpi=170, bbox_inches="tight"); plt.close(fig)
    print("wrote ablation_factorial.png")
    return fin


def part_robust():
    seeds = E.rng(CFG["seeds"]["dev"])
    kh = keys_of(seeds, [2.0], CFG["heavy"])
    done = [p for p in E.PERTURBATIONS if have(f"robust/{p}", SIX, kh)]
    if not done:
        return
    LINES.extend(["## Robustness (H3): development seeds, heavy parcels, wind x2, 120 flights per method and perturbation", "",
                  "| Perturbation | " + " | ".join(NAME[m] for m in SIX) + " | Ours minus best other [95 % CI] |", "|---|" + "---|" * (len(SIX) + 1)])
    res = []
    base_rows = None
    if have("main", SIX, kh):
        base_rows = ("nominal (main)", "main")
    items = ([base_rows] if base_rows else []) + [(p, f"robust/{p}") for p in done]
    for name, exp in items:
        F = {m: np.array([S.fail_time(*S.load(exp, m, *k)) is None for k in kh]) for m in SIX}
        rates = {m: 100 * F[m].mean() for m in SIX}
        best = max(SIX[1:], key=lambda m: rates[m])
        seedv = np.array([k[2] for k in kh])

        def gap(sample):
            idx = np.concatenate([np.where(seedv == s)[0] for s in sample])
            b = max(100 * F[m][idx].mean() for m in SIX[1:])
            return 100 * F["ours"][idx].mean() - b
        ci = S.cluster_bootstrap(list(seedv), gap, n=1000)
        res.append((name, rates["ours"], rates[best], best, ci))
        RESULTS.setdefault("robust", []).append(dict(name=name, ours=rates["ours"], best=rates[best], best_method=best, lo=float(ci[0]), hi=float(ci[1]),
                                                       rates={m: float(v) for m, v in rates.items()}))
        LINES.append(f"| {name} | " + " | ".join(f"{rates[m]:.0f} %" for m in SIX) + f" | {rates['ours'] - rates[best]:+.0f} [{ci[0]:+.0f}, {ci[1]:+.0f}] vs {NAME[best]} |")
    LINES.append("")
    fig, ax = plt.subplots(figsize=(9, 0.42 * len(res) + 1.4))
    y = np.arange(len(res))[::-1]
    for yi, (name, o, b, bm, ci) in zip(y, res):
        g = o - b
        ax.errorbar(g, yi, xerr=[[g - ci[0]], [ci[1] - g]], fmt="o", color="#AB192D" if ci[0] > 0 else "#888", capsize=3)
        ax.text(ci[1] + 1.5, yi, f"ours {o:.0f} %, best other {b:.0f} % ({NAME[bm]})", va="center", fontsize=8)
    ax.axvline(0, color="k", lw=1)
    ax.set_yticks(y, [r[0] for r in res], fontsize=9)
    ax.set_xlabel("Flights finished: ours minus the best other method (points, 95 % seed-bootstrap CI)")
    ax.set_xlim(min(-10, min(r[4][0] for r in res) - 3), max(r[4][1] for r in res) + 45)
    ax.set_title("Robustness: the gap under every simulator perturbation (heavy, strong wind, 120 flights each)", fontsize=10)
    ax.grid(axis="x", alpha=0.3)
    save(fig, "robustness_forest.png")


def part_steady(exp="steady", loads=None, label="heavy parcels", png="steady_wind.png", key="steady", note=""):
    seeds = E.rng(CFG["seeds"]["dev"])
    ms = ["ours", "nmpc", "nf_steady", "nf", "l1", "indi", "pidi"]
    kh = [(tr, l, s, 0.3) for tr in CFG["trajs"] for l in (loads or CFG["heavy"]) for s in seeds]
    sp = [v for v in ("3", "5") if have(f"{exp}/{v}ms", ms, kh)]
    if not sp:
        return
    LINES.extend([f"## Neural-Fly's home turf: steady wind + light turbulence (development seeds, {label}, {len(kh)} flights each){note}", ""])
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.4))
    for v in sp:
        O = S.outcomes(f"{exp}/{v}ms", ms, kh)
        rows, nc = S.compare(O, "ours", ms[1:], kh)
        keep(f"{key}_{v}", rows, nc)
        LINES.extend([f"### Steady {v} m/s", ""] + S.fmt_table(rows, nc, "Method") + [""])
        common = [k for k in kh if all(O[m][k][0] for m in ms)]
        for i, m in enumerate(ms):
            off = (i - 3) * 0.11
            xi = sp.index(v)
            axes[0].bar(xi + off, 100 * np.mean([O[m][k][0] for k in kh]), 0.11, color=COL[m], label=NAME[m] if xi == 0 else None)
            axes[1].bar(xi + off, np.median([O[m][k][1] for k in common]) if common else np.nan, 0.11, color=COL[m])
    for ax, t, yl in ((axes[0], "Flights finished", "%"), (axes[1], "Tracking error, median on shared flights", "cm")):
        ax.set_xticks(range(len(sp)), [f"steady {v} m/s" for v in sp]); ax.set_title(t, fontsize=10); ax.set_ylabel(yl); ax.grid(axis="y", alpha=0.3)
    axes[0].legend(fontsize=8, ncol=2, loc="lower left")
    fig.suptitle(f"Steady wind (Neural-Fly's setting), {label}: Neural-Fly retrained on steady wind included", fontsize=11)
    save(fig, png)


def part_armature():
    rows = []
    for arm in (0.0, 0.0025, 0.005):
        for z in (0.25, 0.5, 1.0):
            ks = [(tr, l, s, 1.0) for tr in CFG["trajs"] for l in CFG["heavy"] for s in range(300, 310)]
            if not have("armature_check", ["ours"], ks, f"_arm{arm:g}_z{z:g}"):
                return
            fin = sum(S.fail_time(*S.load("armature_check", "ours", *k, f"_arm{arm:g}_z{z:g}")) is None for k in ks)
            rows.append((arm, z, fin))
    RESULTS["armature"] = [list(r) for r in rows]
    LINES.extend(["## Armature check (exploratory, added after the pre-registration): ours, wind x1, heavy, seeds 300-309, 60 flights each", "",
                  "| Armature (kg m^2) | zeta 0.25 | zeta 0.5 | zeta 1 |", "|---|---|---|---|"])
    for arm in (0.0, 0.0025, 0.005):
        LINES.append(f"| {arm:g} | " + " | ".join(f"{f} of 60" for a, z, f in rows if a == arm) + " |")
    LINES.append("")


def part_steady_light():
    part_steady("steady_light", (0.1, 0.2), "light parcels 0.1 / 0.2 kg", "steady_wind_light.png", "steady_light",
                " - exploratory: with heavy parcels the rotors sit at 90-98 % of their limit after the pick-up")


def part_latency():
    """Exploratory: ours with one part removed, 10 ms rotor-command latency (vs the full method in the robustness run)."""
    seeds = E.rng(CFG["seeds"]["dev"])
    kh = [(tr, l, s, 2.0) for tr in CFG["trajs"] for l in CFG["heavy"] for s in seeds]
    parts = {"abl_ff1_g0_weighed_m1": "without gust stiffening", "abl_ff0_g1_weighed_m1": "without wind feed-forward",
             "abl_ff1_g1_none_m1": "without arm damping"}
    if not have("latency_diag", list(parts), kh):
        return
    rob = H.OUT / "robust"
    rows = []
    full = [S.fail_time(*S.load("robust/latency_10ms", "ours", *k)) is None for k in kh] if (rob / "latency_10ms").exists() else None
    LINES.extend(["## Latency diagnosis (exploratory): ours with one part removed, 10 ms rotor-command latency, development seeds, heavy, wind x2", "",
                  "| Variant | Finished, no latency | Finished, 10 ms latency |", "|---|---|---|"])
    if full is not None:
        f0 = [S.fail_time(*S.load("main", "ours", *k)) is None for k in kh]
        LINES.append(f"| ours (all parts) | {100 * np.mean(f0):.0f} % | {100 * np.mean(full):.0f} % |")
        rows.append(["ours", float(np.mean(f0)), float(np.mean(full))])
    for m, lab in parts.items():
        a = np.mean([S.fail_time(*S.load("ablation", m, *k)) is None for k in kh])
        b = np.mean([S.fail_time(*S.load("latency_diag", m, *k)) is None for k in kh])
        LINES.append(f"| ours {lab} | {100 * a:.0f} % | {100 * b:.0f} % |")
        rows.append([lab, float(a), float(b)])
    RESULTS["latency_diag"] = rows
    LINES.append("")


def part_nmpc_track():
    """Exploratory: NMPC + DOB with its best-tracking tuning setting, new test seeds, heavy."""
    ks2 = [(tr, l, s, 2.0) for tr in CFG["trajs"] for l in CFG["heavy"] for s in E.rng(CFG["seeds"]["test_new"])]
    if not have("test_new", ["nmpc"], ks2, "_track"):
        return
    LINES.extend(["## NMPC + DOB tuned for tracking (exploratory, added after H1): new test seeds, heavy parcels", "",
                  "| Wind | Setting | Finished | Within 1 m of the path | Tracking median (own finished flights) | Ours: finished / within 1 m / tracking |",
                  "|---|---|---|---|---|---|"])
    out = {}
    for w in CFG["winds"]:
        ks = [(tr, l, s, w) for tr in CFG["trajs"] for l in CFG["heavy"] for s in E.rng(CFG["seeds"]["test_new"])]
        def stats(m, tag=""):
            Ls = [S.load("test_new", m, *k, tag) for k in ks]
            fin = [S.fail_time(*L) is None for L in Ls]
            near = [S.fail_time(*L, dist=1.0) is None for L in Ls]
            tr_ = [S.tracking(L[0]) for L, f in zip(Ls, fin) if f]
            return float(np.mean(fin)), float(np.mean(near)), float(np.median(tr_)) if tr_ else float("nan")
        o, a, b = stats("ours"), stats("nmpc"), stats("nmpc", "_track")
        for lab, r in (("frozen (most finished)", a), ("best-tracking (#20)", b)):
            LINES.append(f"| x{w:g} | {lab} | {100 * r[0]:.0f} % | {100 * r[1]:.0f} % | {r[2]:.1f} cm | {100 * o[0]:.0f} % / {100 * o[1]:.0f} % / {o[2]:.1f} cm |")
        out[f"w{w:g}"] = dict(ours=o, nmpc=a, nmpc_track=b)
    RESULTS["nmpc_track"] = out
    LINES.append("")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for f in (part_test, part_hybrids, part_ablation, part_robust, part_steady, part_steady_light, part_latency, part_nmpc_track, part_armature):
        f()
    (OUT / "results.md").write_text("\n".join(LINES) + "\n", encoding="utf-8")
    (OUT / "results.json").write_text(json.dumps(RESULTS, indent=1, default=str), encoding="utf-8")
    print("wrote results.md, results.json")
# Cups_Y1106
