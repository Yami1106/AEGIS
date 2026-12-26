# Response to the draft-report feedback: findings (Dec 2026)

**Scope and integrity.** Everything below re-scores the **stored Addendum K flight logs** (reserved seeds 24000–24799, primary set:
0.20–0.40 kg, gusts 2.07–4.14 m/s RMS; AEGIS, L1 and NMPC-DOB + shared on 1600 matched missions, the other eight on a balanced 800).
Nothing was flown for scoring, no controller was retuned, and the registered benchmark and its claims are unchanged: this is a post hoc
sensitivity analysis. Before any sweep, the re-scoring at the registered rule (0.5 g / 50 ms, 1 m, 100°) was checked to reproduce all 12
registered delivered counts exactly (e.g. AEGIS 1201, L1 886, NMPC-DOB + shared 998). Competitors are our **adapted** re-implementations
inside the shared robot stack. Canonical V4 is left out of the figures (internal version) but is in every CSV.

## 1. Is the success metric tilted toward AEGIS's acceleration cap?

**Context the critique needs.** The payload rule measures the *hand's* acceleration (it includes body rotation and arm motion), not the
commanded translation that AEGIS caps. And the cap is not unique to AEGIS: in the equal-budget tuning every competitor except NMPC had its
own carrying acceleration cap as a tuned parameter (selected: INDI 0.30 g, Neural-Fly 0.37 g, L1 0.41 g, PID+I 0.58 g; AEGIS 0.40 g,
frozen). NMPC's position loop is not capped by that hook.

**Payload-acceleration threshold sweep (tilt limit 100°)** — `S1`, `S3`, fig F1:

| Threshold (g) | 0.3 | 0.4 | 0.5 (registered) | 0.6 | 0.7 | 0.8 | 0.9 | 1.0 | none |
|---|---|---|---|---|---|---|---|---|---|
| AEGIS delivered (%) | 20.4 | 44.8 | 75.1 | 86.6 | 89.1 | 89.8 | 90.1 | 90.1 | **90.1** |
| Best competitor (%) | 17.0 (L1 + shared) | 38.6 | 62.4 | 72.5 | 76.9 | 77.6 | 77.9 | 78.0 | **78.1** (NMPC-DOB + shared) |

- AEGIS ranks **first at every threshold and with no payload rule** (also first at all 45 combinations with the tilt limits).
- Paired AEGIS − competitor (matched missions, seed-cluster bootstrap): with **no payload rule**, +11.9 (NMPC-DOB + shared) to +29.8 pp
  (PID+I); at 0.5 g +12.7 to +32.8 pp. **All 140 competitor intervals exclude zero** (`S2`, fig F3).
- **Unfavourable:** the payload rule decides a large share of the outcome. AEGIS's completion is 90.1 % (1441/1600) but delivery is
  75.1 %; at 0.3 g every controller collapses (AEGIS 20.4 %) and the margin over the "+ shared" variants shrinks to +3.9 / +4.1 pp. The
  advantage is therefore largest between 0.5 and 1.0 g; it never reverses.
- Suggested wording: "AEGIS leads at every payload threshold from 0.3 g to 1.0 g and with no payload criterion (90.1 % vs 78.1 %
  completion)."

## 2. Tilt limit: why 100°, and does it matter?

- **Definition (code-verified):** tilt = angle between the body z axis and world z, `degrees(arccos(R[2,2]))`, computed from the true
  simulator state (`Code/load_env.py:275`), logged at 100 Hz; a mission fails if tilt ever exceeds 100° (`Code/paper/score.py::fail_time`,
  `tilt=100.0`; `LoadEnv.CRASH_TILT = 100.0`, `Code/load_env.py:110`).
- **Why 100°:** it was introduced on Oct 31 2026 (commit `c42f8fc`) as a **crash detector, not a flight-envelope limit**: past 90° the
  thrust vector points downward and a quadrotor cannot hold altitude, so 100° (10° past horizontal) marks an unambiguous, unrecoverable
  flip and avoids flagging a brief excursion near 90°. It was carried unchanged into the pre-registration (Nov 25, primary failure rule:
  "tilt past 100 deg"), which also listed 60/80/100° as a reported-only sensitivity. It is not a typo for a 10° band.
- **It never binds** (`S6`, fig F2): across all 12,800 primary missions of the 12 configurations, **no mission's peak tilt exceeded 90°**.
  Delivered missions peaked at ≤ 34° (95th percentile 23–26°); completed missions at ≤ 42°. Delivery is **identical for limits of 45°, 60°,
  90° and 100°**; a 30° limit removes 5 AEGIS deliveries (75.1 → 74.8 %), 5 for canonical V4, 2 for NMPC-DOB + shared, 0 for all others.
  Ranking unchanged.
- Suggested wording: "Tilt > 100° is a flip detector; no mission exceeded 90°, and any limit from 45° to 100° gives identical results."

## 3. How failures are distributed across controllers (`S4`, `S5`, fig F4)

**Classification rule.** Each registered rule is evaluated over the whole logged flight (flights continue after a failure; logging stops at
ground contact or numerical blow-up): payload acceleration > 0.5 g sustained 50 ms (onset = first sample of the first qualifying run),
leaving the 1 m corridor, tilt > 100°, ground contact, numerical instability. **Primary label = the earliest violation in time**
(mutually exclusive); "delivered" if none. Overlaps are reported separately as all violations per mission.

| | Delivered | Payload rule first | Corridor first | Tilt > 100° | Ground contact first | Numerical | Missions with ≥ 2 violations |
|---|---|---|---|---|---|---|---|
| AEGIS (1600) | 1201 (75.1 %) | 295 (18.4 %) | 104 (6.5 %) | 0 | 0 | 0 | 108 |
| Competitors (range) | 43–62 % | 17–39 % | 11–28 % | 0 | 0 | 0 | — |

- The two real failure modes for every controller are the **payload rule** and the **corridor**. No mission flipped or blew up.
- **Ground contact** occurs (AEGIS 1, NMPC-DOB + shared 115, NMPC-DOB 69, PID+I 18–20), but **never first**: always after a corridor exit.
- Overlap: most corridor exits also violate the payload rule (AEGIS 108 of 159; L1 387 of 449). INDI is the exception, failing mainly by
  corridor exits (corridor-only 14–15 % of missions).

## 4. Motion figure (fig F7) and slow-motion video

- **Mission (fixed rule):** AEGIS, zigzag, hardest cell (0.40 kg, 4.14 m/s RMS gusts), lowest reserved seed delivered: **seed 24760**
  (11 of the 40 zigzag missions in that cell were delivered). **Corner (fixed rule):** sharpest reference-heading change, **152° within 1 s at t = 10.02 s**.
  In this mission AEGIS peaked at 0.43 g sustained payload acceleration, 21° tilt, 0.59 m from the path.
- **Replay:** built exactly as the registered job (frozen configuration, seed, perturbation, flight seed); **bit-identical** to the stored
  log at storage precision (0 difference over 1251 samples to t = 12.5 s). Rendering only.
- **Snapshots:** 12 frames, t = 8.37–11.67 s every 0.30 s, one fixed world camera (azimuth 168°, elevation −52°, 2.6 m), framing the whole
  manoeuvre; orange = 1.5 s parcel trail (payload motion), green = reference path, rotor discs coloured by thrust, blue streaks = wind.
- **Video:** `aegis_zigzag_corner_0.25x_slowmo.mp4`, the same corner and camera, t = 8.02–12.02 s at 0.25× speed (16 s, 30 fps, 1280×720).

## Files
- `figures/`: F1 delivery vs acceleration threshold; F2 tilt-limit sensitivity and peak-tilt distribution; F3 paired difference heat map;
  F4 failure modes (first event and overlaps); F7 12-snapshot grid (PDF and 600 dpi PNG) + individual frames; slow-motion MP4.
- `csv/`: S1 full grid (accel × tilt, all 12 configurations); S2 paired differences with CIs; S3 AEGIS rank per setting; S4 first-event
  failure modes; S5 all violations and pairwise overlaps; S6 peak-tilt evidence; snapshot_mission.json.
- Code: `Code/aegis/feedback_analysis.py`, `feedback_snapshots.py`, `feedback_figures.py`.

<!-- Cups_Y1106 -->
