# V4-P (frozen V4 + bounded arm posture profile): development result

Branch `experimental/v4-bounded-posture`. Protocol `V4P_protocol.md`, committed before any V4-P flight (7a1e02c). Development seeds 310-314
only. Frozen V4 untouched, no fresh seed used, no merge. "Threshold exceeded" means payload acceleration above 0.5 g for 50 ms. The
simulator has no grasp contact model, so this is not a demonstrated grasp failure.

## Bottom line

- **Phase 1 did not pass.** V4-P delivered 70 of 120, frozen V4 75: paired +2 / -7, exact McNemar p 0.18, -4.2 pp [95 % cluster
  bootstrap -10.8, +1.7].
  - Heavy parcels: 13 vs 15 of 40, so A2 failed.
  - No-harm criteria (A3) held: completion 94 vs 95, path end 39 vs 40, RMSE 16.6 vs 16.8 cm, energy equal.
  - The mechanism criterion (A4) held: lower realized peak, posture not postponed.
- **Per protocol, Phases 2 and 3 were not run, and no fresh-seed pre-registration is drafted.**
- **The W1 finding does not carry over to the full frozen V4.** The W1 comparison used `V4_PERT` without the `prior03_w` handling layer.
  That V4 had 26 of 40 light-parcel exceedances starting at the reach transition (5.5-7 s). Frozen V4, with `prior03_w`, has **2 of 40**
  on the same missions, and delivers 21 light parcels instead of 7.
  - V4's prior rule already neutralizes most of the reach-transition failure. It does so even though V4's reference still commands
    about 1.6 g there: the realized peak is a median of 0.50 g.

## Phase 1 measurements (120 payload + 10 no-payload missions per configuration)

| | V4 (frozen) | V4-P |
|---|---|---|
| Delivered | 75 | 70 |
| 0.1 / 0.3 / 0.5 kg | 21 / 39 / 15 | 18 / 39 / 13 |
| Completed | 95 | 94 |
| Threshold exceeded | 20 | 24 |
| Median tracking RMSE | 16.8 cm | 16.6 cm |
| Rotor saturation | 2.05 % | 2.12 % |
| Energy (N^1.5 s, median) | 794 | 794 |
| Path end reached within 0.15 m | 40 | 39 |
| Mission duration (median) | 19.47 s | 19.46 s |
| No-payload RMSE | 9.6 cm | 9.6 cm |

Per parcel class (bootstrap 95 % CI):

| Parcel | Delivered, V4-P vs V4 | Difference (pp) |
|---|---|---|
| 0.1 kg | 18 vs 21 | -8 [-25, +10] |
| 0.3 kg | 39 vs 39 | 0 |
| 0.5 kg | 13 vs 15 | -5 [-12, 0] |

Reach transition, 5.55-7.0 s:

| Parcel | Commanded peak V4 / V4-P | Realized peak V4 / V4-P (median) | Onsets 5.5-7 s V4 / V4-P | Posture time V4 / V4-P, median [max] |
|---|---|---|---|---|
| 0.1 kg | 1.62 / 0.15 g | 0.50 / 0.37 g | 2 / 4 of 40 | 0.61 [1.33] / 0.87 [1.70] s |
| 0.3 kg | 0.33 / 0.15 g | 0.25 / 0.25 g | 0 / 0 | 0.32 / 0.32 s |
| 0.5 kg | 0.33 / 0.20 g | 0.33 / 0.32 g | 1 / 1 | 0.11 / 0.15 s |

- **Realized acceleration really is lower.** On the 34 light missions completed by both, the realized peak drops from 0.50 g to 0.37 g
  (one-sided Wilcoxon p = 0.001).
- **The transition is not postponed.** Every completed V4-P mission with a goal change reaches its posture before 20 s, with a light-parcel
  median of 0.87 s.
- **The commanded limit translates into realized acceleration only partly.** A 10x cut in commanded peak (1.62 to 0.15 g) gives a 26 %
  cut in realized peak, because realized payload acceleration is mostly flight translation (W1 Phase 2 decomposition).

## Why delivery did not improve (the 9 discordant missions)

- **2 gains.** Both are the reach-transition exceedances that V4 itself has, with onset 5.73 s (zigzag 0.1 kg, seed 311, nominal and
  persistent torque). The profile fixes exactly this mechanism.
- **5 light-parcel losses**, with onsets at 5.93 s (x2), 7.30 s (x2) and 12.6 s. The first four fall during or just after V4-P's slower
  reach move (about 1 s instead of 0.6 s), and they repeat at the same flight seed across conditions. They are systematic, not noise.
  Moving the arm for longer while the drone is manoeuvring trades one peak for later ones.
- **2 heavy losses**, with onsets 8.95 s and 18.9 s, long after any reach move. The profile also shapes the take-off posture move (pi/2
  to the safe pose: about 1.1 s instead of about 0.6 s), so heavy flights differ from t = 0, and near-threshold missions flip.

**Net:** the mechanism is real, but frozen V4 has almost none of it left. The slower arm motion costs about as much as it saves.

## Consequences for the questions in the request

- **Phase 2 (rapid mass estimation): not run** (protocol gate). The question stays open in one specific form. In the Options A/B study,
  the light-parcel exceedances that started at 5.63 s came from the ML estimate changing the arm state before the post-weighing reach.
  Whether a bounded profile fixes *that* integration, where the reach-transition peak is large because the prior rule's protection is
  gone, is untested. Running it would need a protocol amendment and your approval, because Phase 1 failed.
- **Phase 3 (transferability): not run.** Without the prior rule, NMPC, L1 and INDI share the large reach-transition exceedances (29-33
  of 40 in the W1 Stage A). The profile may help them, but that would be a shared-component result for a mechanism V4 already handles
  another way. Not tested.
- **Phase 4:** no fresh-seed pre-registration. Keep frozen V4 as it is.

## Corrections to earlier statements

- `W1_results.md` (W1 branch) now carries a caveat. Its "V4 26 of 40 reach-transition exceedances, light delivered 7" refers to
  `V4_PERT` without `prior03_w`, not to the frozen V4 of Addendum J.

## Files

- **Reports:** protocol `V4P_protocol.md`; isolation check `v4p_isolation.md`; Phase 1 `v4p_phase1.md / .json`.
- **Code:** `Code/paper/v4p_hooks.py`, `Code/paper/v4p_dev.py`, plus default-off `bounded_posture` / `v4p_log` hooks in
  `Code/paper/harness.py`.
- **Raw flights:** `../Capstone_local_files/paper/v4p/phase1` (260 flights).

## Closure (Nov 29)

V4-P is **closed** under its committed protocol:
- Phase 1 failed: A1 overall and A2 heavy parcels not met.
- The Phase 1 gate is not overridden. Phase 2 (ML integration) and Phase 3 (transferability) were not run and will not be run.
- No further posture limits are swept, and no fresh-seed pre-registration is prepared.
- The negative result is preserved and reported (`V4P_results.md`, `v4p_phase1.md`).

<!-- Cups_Y1106 -->
