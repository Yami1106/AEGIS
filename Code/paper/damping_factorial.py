"""
Damping factorial: conventional constant arm damping vs our inertia-scaled adaptive arm damping, under every controller
(Plots/benchmark/damping_factorial_protocol.md; PREREGISTRATION.md Addendum I for the test).

    python Code/paper/damping_factorial.py select      # tuning seeds 300-309 -> Plots/benchmark/damping_factorial_setting.json
    python Code/paper/damping_factorial.py report dev  # protocol check, seeds 310-319 -> Plots/benchmark/damping_factorial_dev.md
    python Code/paper/damping_factorial.py report test # fresh seeds 1400-1439 -> Plots/benchmark/damping_factorial_test.md
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import experiments as X  # noqa: E402
import harness as H  # noqa: E402
import score as S  # noqa: E402

NAMES = {"v4": "V4 (ours)", "nf": "Neural-Fly", "l1": "L1", "indi": "INDI", "pidi": "PID + I", "nmpc": "NMPC + DOB"}
SETTING = H.ROOT / "Plots" / "benchmark" / "damping_factorial_setting.json"


def metrics(stage, ctrl, fam, z, seeds):
    cfg = H.load_config()
    m = "ours" if ctrl == "v4" else ctrl
    tag = f"_{ctrl}_{fam}{z:g}"
    rows = {}
    for w in cfg["winds"]:
        for tr in cfg["trajs"]:
            for l in cfg["loads"]:
                for sd in seeds:
                    z_ = np.load(H.OUT / "damp_factorial" / stage / f"{H.stem(m, tr, l, sd, w, tag)}.npz", allow_pickle=False)
                    L = z_["log"].astype(float)
                    ft, bu = float(z_["floor_t"]), bool(z_["blew_up"])
                    f = S.fail_time(L, ft, bu, dist=1.0)
                    rows[(w, tr, l, sd)] = dict(c=f is None, d=bool(S.delivered(L, ft, bu, dist=1.0)),
                                                track=S.tracking(L) if f is None else np.nan, sat=S.rotor_sat(L))
    return rows


def summary(R):
    tr = [r["track"] for r in R.values() if r["c"]]
    return dict(n=len(R), c=sum(r["c"] for r in R.values()), d=sum(r["d"] for r in R.values()),
                track=float(np.median(tr)) if tr else np.nan, sat=float(np.nanmean([r["sat"] for r in R.values()])))


def select():
    seeds = list(range(300, 310))
    out = {"note": "Chosen by damping_factorial.py select on seeds 300-309 (rule in damping_factorial_protocol.md).", "zeta": {}, "grid": {}}
    md = ["# Damping factorial: tuning (seeds 300-309, 200 missions per setting)", "",
          "Rule: most delivered; then most completed; then lowest median tracking; then the smaller zeta.", "",
          "| Controller | Family | " + " | ".join(f"zeta {z:g}" for z in X.DAMP_ZETAS) + " | Chosen |", "|---|---|" + "---|" * (len(X.DAMP_ZETAS) + 1)]
    for c in X.DAMP_CTRLS:
        for fam in ("conv", "adapt"):
            sm = {z: summary(metrics("tune", c, fam, z, seeds)) for z in X.DAMP_ZETAS}
            best = max(X.DAMP_ZETAS, key=lambda z: (sm[z]["d"], sm[z]["c"], -sm[z]["track"] if np.isfinite(sm[z]["track"]) else -1e9, -z))
            out["zeta"][f"{c}_{fam}"] = best
            out["grid"][f"{c}_{fam}"] = {f"{z:g}": sm[z] for z in X.DAMP_ZETAS}
            md.append(f"| {NAMES[c]} | {'conventional' if fam == 'conv' else 'inertia-scaled'} | "
                      + " | ".join(f"{sm[z]['d']} / {sm[z]['c']}" for z in X.DAMP_ZETAS) + f" | {best:g} |")
    md += ["", "Cells: delivered / completed of 200."]
    SETTING.write_text(json.dumps(out, indent=1))
    (H.ROOT / "Plots" / "benchmark" / "damping_factorial_tuning.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


def report(stage):
    from scipy.stats import binomtest, wilcoxon
    seeds = list(range(310, 320)) if stage == "dev" else list(range(1400, 1440))
    ch = json.loads(SETTING.read_text())["zeta"]
    md = [f"# Damping factorial: {'protocol check, development seeds 310-319' if stage == 'dev' else 'test, fresh seeds 1400-1439 (Addendum I)'}", "",
          "Each controller flown with tuned conventional constant arm damping and with our inertia-scaled damping (zeta per family from "
          "the tuning seeds). Same robot, armature, limits, sensors, disturbances and failure rule. Delivery mission: both paths, all five "
          "loads, gusts x1 and x2.", "",
          "| Controller | zeta conv / ours | Completed conv -> ours | Delivered conv -> ours | Delivery rescued / lost (McNemar p) | "
          "Tracking median conv -> ours (cm) | Rotor saturation conv -> ours (% of time) |", "|---|---|---|---|---|---|---|"]
    res = {}
    for c in X.DAMP_CTRLS:
        A = metrics(stage, c, "conv", ch[f"{c}_conv"], seeds)
        B = metrics(stage, c, "adapt", ch[f"{c}_adapt"], seeds)
        a, b = summary(A), summary(B)
        w = sum(B[k]["d"] and not A[k]["d"] for k in A)
        lo = sum(A[k]["d"] and not B[k]["d"] for k in A)
        p = binomtest(w, w + lo, 0.5).pvalue if w + lo else 1.0
        res[c] = dict(conv=a, adapt=b, rescued=w, lost=lo, p=p)
        md.append(f"| {NAMES[c]} | {ch[c + '_conv']:g} / {ch[c + '_adapt']:g} | {a['c']} -> {b['c']} of {a['n']} | {a['d']} -> {b['d']} | "
                  f"+{w} / -{lo} ({p:.3f}) | {a['track']:.1f} -> {b['track']:.1f} | {100 * a['sat']:.2f} -> {100 * b['sat']:.2f} |")
    tot_a = sum(r["conv"]["d"] for r in res.values())
    tot_b = sum(r["adapt"]["d"] for r in res.values())
    md += ["", f"All controllers: delivered {tot_a} -> {tot_b} of {6 * res['v4']['conv']['n']}. McNemar p is two-sided and unadjusted here; "
           "the test's hypotheses and corrections are fixed in Addendum I.", "",
           "**NMPC + DOB caveat.** It flies its frozen equal-budget setting from `Code/paper/config.json` (w_pos 1.92, w_acc 0.89, "
           "k_dob 2.22). That setting was chosen in November under the earlier failure rule. Under the corrected rule (floor contact, "
           "more than 1 m from the path) it loses track in most missions, in both damping families and before the grasp too. "
           "Re-flying the original comparison's stored NMPC flights reproduces the same failures bit for bit. That shows the "
           "result is reproducible, not that this NMPC setting is a competitive baseline. A tracking-tuned setting exists "
           "(`nmpc_track_setting.json`, w_pos 10.2), but it is not used here because the protocol fixed the configurations before "
           "tuning. NMPC's damping comparison should be read with that in mind."]
    path = H.ROOT / "Plots" / "benchmark" / f"damping_factorial_{stage}.md"
    path.write_text("\n".join(md) + "\n", encoding="utf-8")
    (H.ROOT / "Plots" / "benchmark" / f"damping_factorial_{stage}.json").write_text(json.dumps(res, indent=1, default=float))
    print("\n".join(md))
    return res


if __name__ == "__main__":
    if sys.argv[1] == "select":
        select()
    else:
        report(sys.argv[2])
# Cups_Y1106
