# Medium-payload (0.2-0.4 kg, strong gusts) targeted modifications: selection protocol

Written 2026-11-29. The selection is committed before any candidate flight it selects. Framing (user, relayed): the primary application
is 0.2-0.4 kg parcels in strong gusts. Improve V4 within that range, not universally. Frozen V4 is protected. No new architecture, W2,
torque observer or RL / ML policy. No rejected mechanism is reopened without genuinely new evidence. At most two modifications.

## Selection rule (fixed here)

A modification is selected only if it meets all of these:
- it addresses a mechanism verified as the first-failure cause in the medium-payload failure analysis
  (`medium_payload_failure_analysis.md`);
- the mechanism accounts for >= 10 % of the medium-payload failures;
- there is observational evidence linking the specific cause to those failures, not only an intermediate metric improving in an
  intervention;
- it keeps V4's architecture and needs minimal code;
- it keeps the mission requirements and wind rejection;
- it is switchable and reversible;
- it has not been closed by an earlier protocol.

Each selected modification gets a paired development test with M3's criteria structure (A1-A4, scaled) before any adoption.

## Candidates against the rule

| Mechanism (medium failures) | Count (of 38, instrumented canonical V4) | Candidate | Rule outcome |
|---|---|---|---|
| Heading loss with yaw saturation | 27 (71 %) | **Gradual heading recovery (wh_gov)** | Selected earlier by the yaw study's committed rule. Its committed paired test is running (`V4_heading_recovery_protocol.md`). It counts as modification 1 **only if it passes** |
| Heading loss: the reference parked at / returning to heading 0 | (same 27) | target hold (wh_hold) | **Not selected.** The cause is not over-represented before failures: parked at 0 for 25 % of the 3 s before failure vs 33 % in delivered missions; return-toward-0 motion in 41 % vs 65 %. Its +4 in the yaw study rests on intermediate metrics only |
| Heading loss: momentum-feed-forward noise | (same) | M1 | Closed (M1 protocol; not robust across interpreters) |
| Heading loss: integrator windup | (same) | M3 | Closed (early rejection) |
| Heading loss: yaw authority (physics) | (same) | arm-yaw assist | Closed (stop rules: yaw demand +30 %, light parcels -7) |
| Translation with the acceleration cap saturated | 4 (11 %) | cap level / cap budget | **Not selected.** 3 of 4 are at gusts x3, outside the stated strong-gust (x2) range. Raising the cap trades against the payload threshold the cap protects. There is no verified within-range mechanism |
| Body rotation without heading loss | 4 (11 %) | - | Not selected: no specific verified cause (mixed timing and conditions) |
| Path-end reference stop | 3 (8 %) | reference stop smoothing | Not selected: a mission-reference artefact, below 10 %, and smoothing it changes the mission's reference |

**Result: no second modification is selected.** The only candidate is wh_gov, under its own committed protocol. If wh_gov fails, no
modification is selected for the medium-payload range, and V4 stays as frozen.

<!-- Cups_Y1106 -->

## Results (2026-11-29)

**Gradual heading recovery (wh_gov)**, paired test on seeds 315-319, 320 payload missions per arm (`heading_recovery_results.json`).

| | V4 | wh_gov |
|---|---|---|
| Delivered | 259 | **271** (+17 / -5, McNemar p 0.017), bootstrap +3.8 pp **[-0.9, +8.3]** |
| per mass 0.1 / 0.2 / 0.3 / 0.4 / 0.5 kg | 41 / 58 / 52 / 56 / 52 | 44 / 55 / 55 / 61 / 56 |
| Medium (0.2-0.4) | 166 | 171 (+10 / -5, p 0.30), +2.6 pp [-4.2, +9.4] |
| Heavy (0.4-0.5) | 108 | **117**, +6.4 pp [+1.4, +13.6] |
| Completed / path end | 281 / 204 | **300** / 207 |
| Threshold exceeded, completed flights | 22 | 29 (crashes turned into completed flights, some of them exceeding) |
| RMSE, failed = 1 m / both completed (cm) | 15.0 / 13.9 | 14.4 / 13.7 |
| Rotor saturation, pre-failure (%) | 2.03 | 1.82 |
| Energy / duration (both completed) | 799 / 19.44 s | 799 / 19.43 s |
| Heading-loss episodes (recovered within 3 s) | 163 (131) | **101** (84) |
| Mean time > 60 deg per mission | 0.61 s | 0.39 s |
| Heading error RMS | 22.3 deg | 22.0 deg |
| Yaw saturation time | 2.01 s | 1.98 s |
| Yaw request vs achieved RMS | 0.096 vs 0.076 N m | 0.096 vs 0.076 N m |
| Integral magnitude | 0.198 | 0.192 |
| No-payload RMSE / completed | 10.20 cm / 10 | 10.20 cm / 10 |
| Failure-time shift, missions both arms fail | | 0.0 s (19 missions) |

**Criteria.**
- **A1 not met:** the bootstrap lower bound is -0.9 pp. The point estimate (+12) and the McNemar test pass.
- **A2, A3 and A4 met.** Time > 60 deg p 7e-14; episodes p 7e-9.

**Committed reading: "consistency fix, no delivery evidence". Not adopted. Frozen V4 is unchanged.**

**Notes (no change to the verdict):**
- 4 of the 5 new failures are one seed-path-mass cluster (0.2 kg, zigzag, seed 319, four conditions).
- The yaw-study result (53 vs 49, seeds 305-309) points the same way.
- The heavy-parcel gain is significant on its own interval.
- Evidence beyond this would need a new, separately registered test approved by the user.

**Second modification:** none selected (rule above).

**Refresh with seeds 315-319:** 58 failures of 440 medium missions (heading loss 37, path end 9, cap saturation 6, body rotation 6).
- Path end now exceeds 10 %, but it is a mission-reference artefact: smoothing it changes the mission, which the rule excludes.
- Cap saturation and body rotation stay at or below the threshold, with no verified within-range cause.
