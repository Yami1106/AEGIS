"""
Audit of the presentation figure "heavy parcels in strong wind: ours 83 %, L1 53 %, INDI 53 %, PID 47 %" (Nov 23 deck, slide 10;
commit d8db8f2, Plots/armature_damping.md). Re-scores the stored raw flights of that test (seeds 200-204, 0.3-0.5 kg, wind x2, 30 per
method) under each later correction, one at a time, and writes Plots/benchmark/audit_83_percent.md.

Inputs (raw logs, not in git): ../Capstone_local_files/armature_damping_flights (presentation flights; reproduced bit for bit from
commits d8db8f2 and 1521804, see the audit report) and ../Capstone_local_files/baseline_damp_flights (the same test flights with the arm
damping given to the baselines). Log columns: t, CoM (3), path point (3), m_hat, m_true, tilt; grip = gripper acceleration every 10 ms
after the grasp.
"""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT.parent / "Capstone_local_files"
TR, HEAVY, SEEDS = ("line", "zigzag"), (0.3, 0.4, 0.5), range(200, 205)
SLIP, SUSTAIN = 0.5 * 9.81, 5                               # 0.5 g held for 50 ms (5 samples): the pre-registered slip rule
FLOOR_Z = 0.2                                               # CoM below 0.2 m = on the floor (flying height 1.5 m; resting ~0.08-0.14 m)


def flights(folder, mode):
    for tr in TR:
        for l in HEAVY:
            for s in SEEDS:
                yield np.load(LOCAL / folder / f"{mode}_w2_{tr}_{l:g}kg_seed{s}.npz")


def score(z, floor_z=FLOOR_Z):
    L, crashed = z["log"].astype(float), bool(z["crashed"])
    e = np.linalg.norm(L[:, 1:4] - L[:, 4:7], axis=1)
    old = not crashed                                       # presentation rule: tilt <= 100 deg and <= 5 m from the path
    floor = old and float(L[:, 3].min()) >= floor_z         # + no floor contact (the paper's primary rule)
    strict = floor and float(e.max()) <= 1.0                # + never more than 1 m from the path
    if "grip" not in z.files:                               # these flights did not store the gripper acceleration
        return dict(old=old, floor=floor, strict=strict, delivered=None)
    g = np.asarray(z["grip"], float)
    run, slipped = 0, False
    for x in g:
        run = run + 1 if x > SLIP else 0
        if run >= SUSTAIN:
            slipped = True
            break
    delivered = floor and not slipped                       # finished (paper rule) and the parcel kept
    return dict(old=old, floor=floor, strict=strict, delivered=delivered)


def table(folder, mode, floor_z=FLOOR_Z):
    S = [score(z, floor_z) for z in flights(folder, mode)]
    return {k: (None if any(s[k] is None for s in S) else sum(s[k] for s in S)) for k in ("old", "floor", "strict", "delivered")}, len(S)


def main():
    rows = {
        "Ours (wind-aware + arm damping)": ("armature_damping_flights", "damp"),
        "Ours told the true wind and mass": ("armature_damping_flights", "oracle"),
        "L1, no arm damping (as on the slide)": ("armature_damping_flights", "l1"),
        "INDI, no arm damping (as on the slide)": ("armature_damping_flights", "indi"),
        "PID + I, no arm damping (as on the slide)": ("armature_damping_flights", "pidi"),
        "L1 + the same arm damping": ("baseline_damp_flights", "l1_damp"),
        "INDI + the same arm damping": ("baseline_damp_flights", "indi_damp"),
        "PID + I + the same arm damping": ("baseline_damp_flights", "pidi_damp"),
    }
    res = {name: table(*src) for name, src in rows.items()}
    sens = {name: table(*src, floor_z=0.3)[0]["floor"] for name, src in rows.items()}
    pct = lambda k, n: "not recorded" if k is None else f"{k}/{n} ({100 * k / n:.0f} %)"
    md = ["# Audit of the presentation figure \"83 % vs 53 %\"", "",
          "Nov 23 deck, slide 10: heavy parcels (0.3-0.5 kg) in strong wind (x2), test seeds 200-204, 30 flights per method. Source: commit "
          "d8db8f2 (Nov 19), `Plots/armature_damping.md`; PID + I added in commit 1521804.", "",
          "## 1. Are the numbers real?", "",
          "All 150 presentation test flights (ours, ours told the truth, L1, INDI, PID + I) were flown again from the exact commits "
          "(d8db8f2, 1521804) in separate git worktrees into a fresh folder. **Every re-flown log is identical to the stored log (maximum "
          "difference 0.0), and every finished / crashed outcome is the same:** 25, 25, 16, 16 and 14 of 30. The slide's numbers were "
          "measured, and they reproduce exactly. Script: `Capstone_local_files/audit/refly.py`.", "",
          "## 2. What each later correction does to them (the same 30 test flights per method)", "",
          "| Method | Slide rule: no crash (tilt <= 100 deg, <= 5 m) | + no floor contact | + never more than 1 m off | Delivered: finished and parcel kept (0.5 g, 50 ms) |",
          "|---|---|---|---|---|"]
    for name, (r, n) in res.items():
        md.append(f"| {name} | {pct(r['old'], n)} | {pct(r['floor'], n)} | {pct(r['strict'], n)} | {pct(r['delivered'], n)} |")
    md += ["", f"Floor contact = centre of mass below {FLOOR_Z} m at any time (flying height 1.5 m; a robot resting on the floor sits at "
           "0.08-0.14 m). With 0.3 m instead: " + ", ".join(f"{k.split(' (')[0].split(',')[0]} {v}" for k, v in sens.items()) + " of 30.", "",
           "## 3. What changed between the slide and the later studies", "",
           "| Issue in the slide's comparison | Effect | Fixed in |",
           "|---|---|---|",
           "| The baselines did not get the arm damping; ours did | Part of the 30-point gap is the damping, not the wind handling (same table: our payload-aware flight + damping and no wind handling also scored 53 %) | Proof study (same seeds, damping for all) and the pre-registered study |",
           "| The failure rule did not count floor contact: a robot sitting upright on the floor 1.5 m below the path was 'finished' | Ours loses 3 flights (83 -> 73 %); the baselines lose fewer, because most of their failures were already crashes | Paper primary rule (floor contact counts) |",
           "| 30 flights per method: 95 % intervals about +-15 points | 83 % [66-93] vs 53 % [36-70] | Pre-registered study: 120 flights per method |",
           "| Finishing was reported, not delivering | Parcel slips were not counted | Paper: delivered (slip rule) reported next to finished |",
           "| Baselines limited to L1, INDI, PID + I | The strongest later baseline (NMPC + DOB) was missing | Pre-registered study adds NMPC + DOB and Neural-Fly |",
           "| 'Upper bound' = ours told the true wind and mass | It is the same controller with perfect information, not a bound on what any controller can do | Wording |",
           "| Slide 12 ('better than 40 % stronger motors') and '~2x the wind' used the same baselines without damping | Same caveat as row 1 | Not re-run with damping |", "",
           "## 4. The same question, answered properly later", "",
           "| Study | Ours | Others | Note |", "|---|---|---|---|",
           "| Slide 10 (30 flights, old rule, baselines without damping) | 83 % | L1 53 %, INDI 53 %, PID + I 47 % | as presented |",
           "| Same flights, floor contact counted | see table above | | |",
           "| Proof study, same test seeds, baselines with the damping, floor rule (Plots/proof/statistics.md) | 73 % | L1 53 %, INDI 40 %, PID + I 50 %, Neural-Fly 43 % | 30 flights |",
           "| Pre-registered study, fresh seeds 500-519, 120 flights per method, equal-budget tuning, all with damping (Plots/paper/results.md, H1) | **87 % finished** | NMPC + DOB 75 %, L1 52 %, INDI 51 %, PID + I 45 %, Neural-Fly 40 % | McNemar p <= 0.0013 against every method |",
           "| Same study, parcels delivered (slip rule) | 55 % | NMPC + DOB 60 %, others 9-19 % | NMPC level or ahead |",
           "| Addendum D, fresh seeds 900-919, every method with the same acceleration cap and heading | finished 100 %, delivered 74 % | finished 84-91 %; delivered NMPC 71 %, L1 70 %, INDI 71 % | delivery difference not significant |",
           "| Independent benchmark (AdaptiveQuadBench, general quadrotor flight, arm features off) | 6th of 9 | INDI, MPC, L1-MPC, L1, Extreme Adaptation ahead | strong on forces, weak on torques |", "",
           "## 5. Summary", "",
           "- The slide's numbers are genuine measurements and reproduce exactly from the stored code.",
           "- They overstated the advantage, for two methodological reasons: only ours had the arm damping, and the failure rule ignored floor contact. They also came from a small test (30 flights per method).",
           "- With those fixed and many more flights, ours still finishes clearly more missions in this task (87 % vs 40-75 %), but it does not deliver more parcels than the strongest baselines, and it is not the best general-purpose controller.", ""]
    out = ROOT / "Plots" / "benchmark" / "audit_83_percent.md"
    out.write_text("\n".join(md) + "\n", encoding="utf-8")
    (LOCAL / "audit" / "audit_83.json").write_text(json.dumps({k: v[0] for k, v in res.items()}, indent=1))
    print("\n".join(md[10:22]))


if __name__ == "__main__":
    main()
# Cups_Y1106
