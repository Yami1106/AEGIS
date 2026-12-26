# V4 internal improvements: results

**Protocol.** `V4_improvement_protocol.md` (committed `69f96ac` before any candidate flight; amendments 1 and 2 dated and committed
before the flights they describe).

**Reference.** Canonical V4 (`v4_manifest.json`, every job checked by `v4i_manifest.verify`).

**Missions.** Development seeds 310-314 only:
- 120 strong-gust payload missions (nominal, torque_const, torque_osc, combined);
- 30 moderate-gust payload missions;
- 10 no-payload missions.

**Interpreters.** The primary evaluation ran in `genesis_env` (MuJoCo 3.3.5) with V4 re-flown there. The replication ran in the archive
interpreter `aerial-contact` (MuJoCo 3.16), which reproduces stored complete V4 bit for bit (amendment 2).

## 1. Single candidates (primary evaluation, 150 paired payload missions)

| | M1 body-frame momentum derivative | M2 observer handover at the weighing | M3 heading anti-windup |
|---|---|---|---|
| Delivered (V4 100) | **104** (+5 / -1) | 99 (+0 / -1) | **102** (+4 / -2) |
| McNemar p (Holm) | 0.22 (0.66) | 1.00 (1.00) | 0.69 (1.00) |
| Difference, 95 % cluster bootstrap | +2.7 pp [-0.7, +6.7] | -0.7 [-2.0, 0.0] | +1.3 [-2.0, +4.7] |
| 0.1 / 0.3 / 0.5 kg (V4 28 / 48 / 24) | 30 / 49 / 25 | 27 / 48 / 24 | 29 / 48 / 25 |
| Completed (V4 124) | 125 | 124 | 125 |
| Path end reached (V4 64) | 62 | 65 | 66 |
| Threshold exceeded, completed (V4 24) | 21 | 25 | 23 |
| RMSE, failed = 1 m (V4 16.17 cm) | 16.48 | 16.21 | 16.19 |
| RMSE, both completed (V4 15.26 cm) | 15.33 | 15.20 | 15.21 |
| Peak / 50 ms payload acc., median (V4 0.517 / 0.467 g) | 0.510 / 0.461 | 0.536 / 0.491 | 0.512 / 0.467 |
| Rotor saturation, mean (V4 1.88 %) | **2.65** (+0.77 pp) | 1.85 | 1.51 |
| No-payload RMSE (V4 9.58 cm), completed 10 / 10 | 9.59 | 9.75 | 9.57 |
| Controller time, median (V4 1288 us) | 1325 | 1270 | 1323 |
| **Mechanism metric (A4)** | yaw-command HF noise 0.053 -> **0.003** N m, yaw clipping 17.4 -> **9.2 %** (p < 1e-20) | thrust deviation at the weighing 1.88 -> **0.86** N (p < 1e-20) | integral at clamp 8.1 -> **3.3 %**, heading error 25.8 -> 24.3 deg, yaw rate 0.99 -> 0.92 rad/s (p < 1e-4) |
| A1 improvement | not met | not met | not met |
| A2 heavy | met | met | met |
| A3 no harm | **not met** (saturation +0.77 pp > 0.5) | met | met |
| A4 mechanism | met | met | met |
| **Reading** | **reject (as pre-committed)** | consistency fix, no delivery evidence | consistency fix, no delivery evidence |

**Note on M1's A3 failure.** The excess saturation comes from heavy missions that fail in both arms. The metric is the share of the whole
logged flight with a rotor at its limit, so post-failure tumbling dominates it (e.g. 17.6 vs 45.2 % in one mission both arms lose). On
missions both arms complete the excess is +0.39 pp. The rule was fixed in advance, so the verdict stands. The reason is reported, and it
is a weakness of the metric choice, not evidence of harm in flight.

**Counterfactuals (Phase 13).** Recovered failures and new failures, paired by mission; categories from `phase13_failures.json`:

**M1:**
- 5 recovered: heading loss x3 (nominal line 0.1 kg s313, nominal line 0.5 kg s312, combined line 0.1 kg s313), path-end stop x1
  (torque_osc zigzag 0.3 kg s311), moderate-gust zigzag 0.5 kg s313.
- 1 new failure: nominal zigzag 0.5 kg s314.

**M2:** 0 recovered; 1 new failure (moderate-gust zigzag 0.1 kg s311).

**M3:**
- 4 recovered: heading loss x2 (the same two nominal-line cases as M1), path-end stop x2 (nominal zigzag 0.1 kg s310, torque_const
  zigzag 0.5 kg s312).
- 2 new failures: nominal line 0.5 kg s310, combined zigzag 0.1 kg s313.

M1 and M3 both act on the heading mechanism: they recover 3 and 2 of the 25 heading-loss failures. The other 22-23 heading-loss failures
remain: the mechanism metrics move, but most outcomes do not.

**Combination (Phase 16).** The protocol allowed the bundle only if no single candidate was rejected on A2 / A3. M1 was rejected on A3,
so **the bundle was not flown**, and no baseline flights were made.

## 2. prior03_w decomposition (amendment 1; descriptive)

Primary evaluation interpreter, 150 paired payload missions per arm (`decomp_genesis.json`, `fig_decomp_genesis.png`):

| Arm | Delivered | 0.1 / 0.3 / 0.5 kg | Completed |
|---|---|---|---|
| neither (`V4_PERT` alone) | 73 | 11 / 42 / 20 | 119 |
| wrist 0.6 rad only | 79 | 15 / 42 / 22 | 124 |
| 0.3 kg prior only | **102** | 28 / 48 / 26 | 123 |
| both (canonical V4) | 100 | 28 / 48 / 24 | 124 |

Paired 2 x 2 effects (cluster bootstrap 95 % CI):

| | Prior | Wrist | Interaction |
|---|---|---|---|
| All | **+16.7 pp [+7.0, +27.3]** | +1.3 [-4.3, +6.7] | **-5.3 [-10.0, -2.0]** |
| 0.1 kg | +30 [+11, +51] | +4 [-3, +11] | -8 [-16, 0] |
| 0.3 kg | +12 [0, +34] | 0 | 0 |
| 0.5 kg | +8 [-3, +19] | 0 [-16, +14] | -8 [-16, 0] |

**Where the protection comes from.**

**Light parcels: the reach / weighing window.**
- Without the prior, 33 of 50 light missions fail in 5.5-7.0 s. With the prior, 3 do; with the wrist alone, 25.
- The commanded posture acceleration barely changes (1.61 -> 1.51 g median). The prior mainly delays the large reach step by 0.1 s, to
  the weighing update at about 5.7 s.
- The realised transition peak falls from 0.67 to 0.46 g, and the vertical hand acceleration at the weighing from 0.50 to 0.38 g.
- At that moment the prior's observer-held weight error is released: the thrust deviation at the weighing is 1.9 N with the prior vs
  0.5 N without, coinciding with the reach-out.
- Best-supported mechanism: the later start of the reach-out, plus vertical cancellation between the reach-out and the weight-model
  step. It is not the commanded posture profile, which is why the bounded profile did not help in complete V4.
- Partly identified: M2, which removes the double count, cost 1 light parcel (28 -> 27). That is consistent with this mechanism but not
  significant.

**Medium and heavy parcels: mass compensation at the grasp instant.**
- Body pitch rate in 5.0-5.55 s falls from 0.34 to 0.20 rad/s (0.3 kg) and from 0.59 to 0.14 rad/s (0.5 kg).
- The payload acceleration RMS halves (0.26 -> 0.13 g; 0.34 -> 0.16 g).
- The prior removes the 0.15-0.2 s in which the controller flies a parcel it does not yet model.

**The wrist.**
- No delivery effect.
- It reduces heavy-parcel yaw clipping (0.48 -> 0.36) and heading error (55 -> 48 deg RMS) by pulling the parcel about 1.5 cm in.
- Its negative interaction with the prior (prior only 102 vs both 100) is small and not significant per load.

**Conclusion.** The mass prior, not the wrist, is what protects complete V4. It works through two different routes:
- grasp-instant mass compensation for medium and heavy parcels;
- timing and vertical cancellation at the light-parcel reach-out.

Comparisons made without it (`V4_comparison_validity.md`) understate V4's light-parcel delivery by about 30 points.

## 3. Diagnostics that were not candidates (seeds 305-309, 60 paired missions; V4 47 delivered)

| Change | Delivered | Finding |
|---|---|---|
| Momentum feed-forward off | 43 (all 4 losses light) | The planned compensation helps at the reach transition |
| Servo-response prediction source | 45 | No better than planned |
| Filtered estimated source + first-order lead | all crashed (archived, invalid) | The lead destabilises the arm-body reaction loop |
| Filtered estimated source, no lead (short check, 12 flights) | stable, same pattern as V4 | Not flown on the full set (pipeline paused for the evaluation) |
| Attitude feed-forward from the final desired attitude (SO(3) filter, 5 Hz, bounded) | **1 of 60** | Harmful as implemented: desired-rate RMS 0.45-0.77 rad/s (estimate noise, cap switching) vs about 0.07 rad/s from the reference. Tilt error 5.7 -> 16.1 deg. The reference-implied lag of the missing feed-forward is about 0.7 deg, an order below V4's 5.7 deg tilt error, so missing feed-forward is not a significant error source on these paths. A sign / frame error cannot be fully excluded. |
| Arm-yaw servo damping (inertia-scaled) | 44 vs 44 (56 pairs) | Damps the hover roll / arm-yaw mode; no mission effect |
| Observer handover (= M2) / heading anti-windup (= M3) | 46 / 45 vs 47 | as in section 1 |

Hover probes (one intervention at a time) and spectra: `V4_internal_audit.md` 3.3.

## 4. Replication in the archive interpreter (amendment 2)

`aerial-contact` venv (MuJoCo 3.16), Stage A missions: 120 strong-gust payload + 10 no-payload.
- The instrumented V4 re-flight reproduces the stored V4-P V4 arm outcome for outcome: 75 / 120, all 120 identical.
- The decomposition's `neither` arm (51 / 120) equals W1's reported V4 (51), as the bitwise reproduction implies.
- Files: `v4_improvement_results_ac.json`, `decomp_ac.json`, `phase13_failures_ac.json`, `fig_candidate_delivery.png`.

| | M1 | M2 | M3 |
|---|---|---|---|
| Delivered (V4 75) | **70** (+0 / -5), p 0.06 | 75 (+1 / -1) | **78** (+8 / -5), p 0.58 |
| Bootstrap | -4.2 pp [-10.0, 0.0] | 0.0 [-2.5, +2.5] | +2.5 [-4.2, +10.0] |
| 0.1 / 0.3 / 0.5 kg (V4 21 / 39 / 15) | 20 / 39 / **11** | 21 / 39 / 15 | 20 / 39 / **19** |
| Completed (V4 95) | 94 | 96 | 95 |
| Rotor saturation (V4 2.05 %) | 2.74 | 2.24 | 1.78 |
| Mechanism | yaw noise 0.053 -> 0.003 N m, yaw clipping 20.6 -> 14.5 % | thrust deviation 1.88 -> 0.84 N | integral at clamp 10.6 -> 4.0 %, heading error 27.6 -> 25.5 deg |
| No-payload (6 / 10 delivered each) | RMSE 9.62 -> 9.65 cm | 9.79 | 9.61 |
| **Replication reading** | **Not robust across interpreters**: the direction reverses (+4 -> -5) and A2 fails (0.5 kg 11 vs 15) | Neutral in both | Same direction in both (+2, +3), heavy +1 / +4, still not significant |

**prior03_w decomposition**, 120 paired missions per arm:

| Arm | Delivered | 0.1 / 0.3 / 0.5 kg |
|---|---|---|
| neither | 51 | 7 / 31 / 13 |
| wrist only | 57 | 9 / 34 / 14 |
| prior only | 68 | 17 / 36 / 15 |
| both (V4) | 75 | 21 / 39 / 15 |

| | All | 0.1 kg | 0.3 kg | 0.5 kg |
|---|---|---|---|---|
| Prior effect | **+14.6 pp [+3.3, +26.7]** | +27.5 | +12.5 | +3.8 |
| Wrist effect | **+5.4 [+0.4, +11.7]** | | | |
| Interaction | +0.8 [-2.5, +4.2] | | | |

- Light reach / weighing-window failures: neither 26, wrist only 22, prior only 3, both 3.

**Across both interpreters:**
- The prior's dominant effect, and its light-parcel mechanism, replicate.
- The wrist's effect is small, between 0 and +5 pp, and depends on the interpreter.
- The interaction is not robust.

**Failure accounting, canonical V4 (75 / 120):** heading loss is the first event in 26 failures, including 22 of the 25 heavy failures.
Path-end stop 4. The light-parcel mechanisms are spread as in the primary evaluation. The Phase 13 conclusion replicates.

<!-- Cups_Y1106 -->
