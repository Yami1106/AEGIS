# Where full frozen V4 is genuinely best: operating-envelope report (development data)

> **Correction (Nov 30).** The bracketed bootstrap CIs in this report were computed with the full mission key as the cluster,
> which made them mission-level, not flight-seed clusters as stated. Missions sharing a flight seed share one wind realisation.
> `envelope_m1.md`, `envelope_m2.md` and `medium_payload_consolidated.md` have been regenerated with flight-seed clusters. Their CIs
> supersede the ones quoted here (for example M2 vs NMPC tracking: +25.8 pp [+15.8, +35.8]; vs NMPC + `prior03_w`: +18.3
> [+9.2, +28.3]). Counts, McNemar tests and conclusions are unchanged.

Branch `experimental/v4-medium-envelope`. The protocol (`envelope_protocol.md`) was committed before any envelope flight; amendment 1
was committed before any M2 result was read. Full frozen V4 = `ours` + `config.json` + `V4_PERT` + `prior03_w`. All 440 V4 flights
used here match the canonical manifest (`v4i_manifest.verify`). Development seeds only; no held-out result was read; frozen V4 is
unchanged.

**Disclosure.** The study was prompted by a development observation: 39 of 40 at 0.3 kg in gusts x2, which is also V4's initial
mass assumption. The envelope runs therefore use development seeds 330-334, which played no part in that observation. They cover
0.20-0.40 kg and every wind level, including those where V4 does not win. Light (0.1 kg) and heavy (0.5 kg) results stay in the record.

## Answer in one paragraph

V4's defensible strength is **reliable parcel transport in strong and extreme gusts and under disturbances, for 0.2-0.4 kg
parcels, at much lower tracking error**. It is not a medium-payload niche as such.
- **Calm and moderate gusts:** every competent controller, V4 included, delivers essentially everything. V4 has no delivery advantage
  there, only lower tracking error.
- **Strong and extreme gusts:** V4's advantage grows with gust strength. Pooled over masses, against the strongest competitor:
  calm 0, x1 +0-2, x2 +8-12 (not significant on its own), x3 +36-38 pp.
- **Mass:** the advantage grows with mass, because competitors degrade as the parcel gets heavier and V4 stays flat.
- **Fair-mission-layer check:** the advantage survives when competitors are given V4's own mission layer (`prior03_w`).
- **Outside 0.2-0.4 kg:** V4 also leads at 0.1 and 0.5 kg in the existing results, but delivers less there in absolute terms. 0.2-0.4 kg
  is where V4 is most reliable, not where its relative edge is unique.

## Main numbers

**Stage M1** (mass x wind, centred parcel; 200 missions per configuration):

| Configuration | Delivered | 0.20 / 0.25 / 0.30 / 0.35 / 0.40 kg (of 40) | Line / zigzag (of 100) |
|---|---|---|---|
| **V4** | **169** | 35 / 35 / 34 / 32 / 33 | 91 / 78 |
| NMPC tracking | 141 | 33 / 30 / 28 / 25 / 25 | 74 / 67 |
| L1 | 137 | 30 / 30 / 26 / 28 / 23 | 74 / 63 |
| INDI | 129 | 29 / 28 / 25 / 23 / 24 | 72 / 57 |
| NMPC tracking + `prior03_w` | 147 | 33 / 31 / 28 / 28 / 27 | 77 / 70 |
| L1 + `prior03_w` | 142 | 32 / 30 / 27 / 26 / 27 | 76 / 66 |
| INDI + `prior03_w` | 134 | 31 / 29 / 26 / 26 / 22 | 72 / 62 |

Delivered by gust level (of 50 per level, pooled over masses), with V4 minus the strongest competitor:

| Gusts | V4 | Best competitor (complete system / shared component) | V4 minus strongest [95 % CI] |
|---|---|---|---|
| Calm | 50 | 50 / 50 | 0 |
| x1 | 50 | 49 / 50 | +2 / 0 |
| x2 | 43 | 37 / 39 | +12 [-2, +24] / +8 [-4, +20] |
| x3 | 26 | 7 / 8 | +38 [+24, +52] / +36 [+20, +52] |

- **Criterion (question 1) met for 0.20-0.40 kg.** Pooled over masses and winds, V4 vs NMPC tracking is +14.0 pp (lower bound +8.5,
  Holm p 2e-6); vs NMPC tracking + `prior03_w` +11.0 pp (lower bound +5.5, Holm p 2e-4).
- **Tracking:** V4's median RMSE is the lowest in every gust level (calm 5.1 cm, x2 16.2 cm, against NMPC tracking 16.2 / 38.8 cm).
  Rotor saturation and energy are within a few percent of the others, and higher at x3 (saturation 2.96 %).

**Stage M2** (gusts x2, 0.2 / 0.3 / 0.4 kg; 120 missions per configuration). Delivered of 30:

| Configuration | Offset 4 cm | External force | External torque | Combined | Total (of 120) |
|---|---|---|---|---|---|
| **V4** | **28** | **23** | **24** | **22** | **97** |
| NMPC tracking | 18 | 14 | 19 | 15 | 66 (V4 +25.8 pp [+15.8, +35.0]) |
| NMPC tracking + `prior03_w` | 21 | 13 | 21 | 20 | 75 (V4 +18.3 pp [+10.0, +26.7]) |
| L1 / L1 + `prior03_w` | 12 / 17 | 14 / 14 | 15 / 18 | 13 / 18 | 54 / 67 |
| INDI / INDI + `prior03_w` | 10 / 14 | 12 / 13 | 15 / 17 | 9 / 13 | 46 / 57 |

- **V4 is ahead in every condition, against both competitor families.** Amendment-1 test: M2 does not contradict M1.
- **Weakest spot:** at 0.2 kg, NMPC tracking + `prior03_w` ties V4 (34 vs 34 of 40).
- **Under the persistent-torque and combined conditions,** V4's lead over the shared-component competitors is not significant on its
  own (+10 [-7, +27] and +7 [-7, +20] pp vs NMPC + `prior03_w`).

**Phase 1** (existing results, `envelope_phase1.md`):
- E1 (gusts x2 with disturbances): V4 39 of 40 at 0.3 kg against NMPC 29, L1 23, INDI 18, and V4 also leads at 0.1 and 0.5 kg.
- E3 (nominal gusts): NMPC tracking ties V4 at 0.2-0.3 kg (40 vs 38, 38 vs 39) and trails at 0.4 kg (32 vs 38).
  Neural-Fly and PID+I trail at every mass.
- E2 (offsets x winds, competitors with `prior03_w`): V4 leads by 13-14 pp at 0.2 kg and by 31-40 pp at 0.5 kg.

## The six questions

1. **Mass range of consistent superiority: 0.20-0.40 kg**, pooled over winds, against both competitor families. Inside it, the margin
   is smallest at 0.2 kg (vs NMPC tracking: M1 +5 [-7.5, +17.5]; M2 shared component a tie) and largest at 0.35-0.40 kg.
2. **Maximum tolerable wind** (highest level with at least 8 of 10 delivered):
   - V4: x2 at every mass.
   - NMPC tracking: x2 up to 0.3 kg, x1 above.
   - L1 and INDI: mostly x1. With `prior03_w` they reach x2 at 0.20-0.25 kg.
   - Nobody reaches 80 % at x3; V4 is best there with 4-6 of 10 per mass, against 0-3 for the others.
3. **Does the advantage grow with wind?** Yes, monotonically: 0, about +1, about +10, about +37 pp.
4. **Mass different from the 0.3 kg assumption.** V4 stays flat (32-35 of 40 at every mass). It is not tuned to 0.3 kg; the competitors
   decline with mass instead.
5. **Equivalent mission layer.** The advantage remains: M1 +11 pp, M2 +18 pp against the strongest shared-component competitor. Giving
   competitors `prior03_w` helps them slightly (+5 to +13 missions), which is reported as transferability of that layer.
6. **Paths and offsets.** V4 leads on both paths. The zigzag, with its abrupt stop, is harder for everyone (V4 78 vs 91 on the line). A
   4 cm off-centre parcel is V4's strongest M2 condition (28 of 30).

## Caveats

- **Development seeds; small cells.** 10 missions per mass x wind cell, so per-cell CIs are wide. The pooled tests carry the
  conclusions.
- **Equal tuning not repeated.** Competitors keep the settings they were tuned to earlier: `config.json`, the NMPC tracking setting
  (its own tuning seeds), and the damping-factorial zeta. Nobody was retuned for this study.
- **Floating-point sensitivity.** Outcomes near the threshold can flip on floating-point differences: about 10 of 120 flipped between
  MuJoCo 3.16 and 3.3.5 in the audit session's check. All flights here are from one interpreter and reproduce exactly. Paired tests
  are valid; a fresh-seed confirmation is still needed.
- **Path scope.** Only line and zigzag paths: the harness's flight-seed scheme does not cover random paths. Extreme gusts are x3.
- **Geometric control** has no transport-mission results.

## Recommendation

- **The defensible claim, for confirmation on fresh seeds:** "for 0.2-0.4 kg parcels, full V4 delivers more parcels than NMPC
  tracking, L1 and INDI in strong and extreme gusts, with or without V4's mission layer given to the competitors."
- **Draft pre-registration:** `envelope_fresh_seed_prereg_DRAFT.md`. **Not executed**; it needs your approval and must not compete
  with the final evaluation for CPU.

<!-- Cups_Y1106 -->
