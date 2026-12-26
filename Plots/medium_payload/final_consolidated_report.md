# Final consolidated report: canonical V4 for unknown 0.2-0.4 kg parcels in strong gusts (development evidence, Nov 30 2026)

**Status.**
- Every number in this report comes from **development seeds**. Nothing has been flown on a reserved seed.
- Addendum J is registered (75d167f) but not launched. Addendum K is final but not registered (section 6).
- **Selection disclosure.** The 0.2-0.4 kg strong-gust application was chosen *after* development results were seen.
- **Consolidated on `paper-validation`** (merges 097f80e and d2d09e4) from two branches:
  - `experimental/v4-internal-improvements`: audit, extreme-wind diagnosis, heading replication;
  - `experimental/v4-medium-envelope`: envelope, fair benchmark, Addendum K.
- **Canonical V4 after the merge:** unchanged. Three stored canonical-V4 flights re-fly bit-identically on the merged code.

**Terms.**
- **Delivered:** the mission completes, never goes more than 1 m from the path, and payload acceleration never exceeds 0.5 g for 50 ms.
  The 0.5 g limit is a payload acceleration threshold standing in for retention; the simulator has no grasp contact model.
- **Gust levels:** OU wind with horizontal RMS 1.38 m/s per level unit (x1.5 = 2.1, x2 = 2.8, x2.5 = 3.4, x3 = 4.1 m/s).
- **Brackets:** 95 % CIs from a flight-seed cluster bootstrap unless stated otherwise.

---

## 1. Fair tuned benchmark

**Protocol.** `Plots/envelope/specialised_benchmark_protocol.md` (9bd6d5d), committed before any tuning flight.
- **Competitors:** NMPC + DOB, INDI, L1, Neural-Fly and PID + I, each tuned for this application with V4's own budget:
  - 40 candidates per competitor: candidate 0 is its frozen setting, plus 39 scrambled-Sobol points;
  - each candidate scored on 60 missions (seeds 340-349; line and zigzag; 0.2 / 0.3 / 0.4 kg; gusts x2.5);
  - selection rule: most deliveries, then lower median RMSE, then lower index.
- **V4:** not retuned.
- **Evaluation:** seeds 350-354, 200 matched missions per configuration (line and zigzag x 0.20-0.40 kg x gusts x1.5 / x2 / x2.5 /
  x3).
- **Reports:** `specialised_tuning.md`, `specialised_benchmark.md`, `specialised_rmse.md`.

**Tuning gain** (on the tuning set itself, so optimistic):

| Competitor | Frozen setting | Tuned |
|---|---|---|
| NMPC + DOB | 28 / 60 | 29 / 60 |
| INDI | 18 | 28 |
| L1 | 27 | 33 |
| Neural-Fly | 10 | 22 |
| PID + I | 4 | 21 |

**Delivered of 200, V4 vs the tuned competitors.**
- **Complete system:** the competitor's own mission handling.
- **Shared component:** the competitor with V4's mission layer and the `prior03_w` mass handling.

| Configuration | All | x1.5 | x2 | x2.5 | x3 | Completed | Threshold exceeded |
|---|---|---|---|---|---|---|---|
| **V4** | **142** | 48 | 45 | 30 | 19 | 178 | 36 |
| NMPC + DOB, complete | 114 | 42 | 35 | 29 | 8 | 160 | 46 |
| NMPC + DOB, shared | 128 | 45 | 41 | 29 | 13 | 166 | 38 |
| L1, complete | 118 | 45 | 37 | 20 | 16 | 154 | 36 |
| L1, shared | 126 | 43 | 35 | 28 | 20 | 159 | 33 |
| INDI, complete / shared | 105 / 106 | | | | | 121 / 131 | 16 / 25 |
| Neural-Fly, complete / shared | 101 / 97 | | | | | 137 / 145 | 36 / 48 |
| PID + I, complete / shared | 87 / 91 | | | | | 128 / 137 | 41 / 46 |

**By mass, delivered of 40:**

| Configuration | 0.20 kg | 0.25 kg | 0.30 kg | 0.35 kg | 0.40 kg |
|---|---|---|---|---|---|
| V4 | 31 | 29 | 30 | 27 | 25 |
| NMPC, shared | 33 | 30 | 27 | 21 | 17 |
| L1, shared | 32 | 30 | 24 | 20 | 20 |

**Primary statement (pre-registered: V4 vs the strongest tuned competitor of each family).**

| Family | Strongest | V4 wins / losses | Nominal one-sided McNemar | Cluster-adjusted difference | Status |
|---|---|---|---|---|---|
| Complete system | L1 (tuned) | +35 / -11 | p 0.00027, Holm 0.0005 | **+12.0 pp [+2.5, +22.4]** | **holds** |
| Shared component | NMPC + DOB (tuned) + `prior03_w` | +33 / -19 | p 0.035, Holm 0.035 | **+7.0 pp [-5.3, +19.3]** | **not established on development data** |

- **The nominal McNemar pass is not robust.** It treats 200 missions as independent, but they form 30 wind-sharing clusters. By the
  cluster-adjusted CI the shared-component advantage is not established.
- **The CIs were corrected on Nov 30.** An earlier version clustered on the mission, which made the CIs too narrow. Counts and McNemar
  results are unchanged.

**Does V4 keep its advantage against the best tuned competitors?**
- Against the deployed competitors (complete system): **yes**, on development data.
- Against NMPC given V4's own mission layer and mass handling (shared component): **not shown.** That part of V4's advantage may come
  from the mission layer that V4 shares with it.
- **The margin shrank after fair tuning:** +25.8 pp over untuned NMPC tracking (Stage M2), but +12 pp over tuned L1 and +7 pp over
  tuned NMPC + `prior03_w`.
- **Where V4 does not lead:**
  - x2.5: ties tuned NMPC (30 vs 29), which is the competitors' tuning level;
  - x3: ties L1 + `prior03_w` (19 vs 20);
  - 0.20-0.25 kg: ties several competitors.

**Tracking (`specialised_rmse.md`).**

| Analysis | V4 | Competitors |
|---|---|---|
| Median RMSE over each controller's own completed missions | 16.2 cm | 21-30 cm |
| Jointly completed missions, paired (competitor - V4) | | +5.2 to +15.3 cm, every CI > 0; L1 +5.7 [+4.2, +7.8]; NMPC + prior +11.3 [+9.8, +13.1] |
| Failure-inclusive median (failures ranked worst) | 16.6 cm | 24.0-38.7 cm |
| RMSE up to the failure time, all missions | 16.6 cm | 23.3-33.1 cm |

- V4 also completes more missions than every competitor (178 vs 121-166).
- V4's threshold exceedances are equal to or lower than L1's and NMPC's (36 vs 36 / 38).

## 2. Final operating envelope

**Report and data.** `Plots/envelope/medium_payload_envelope_final.md`. V4 has six tested levels (calm to x3, from Stage M1 seeds 330-334
plus the benchmark seeds 350-354). The tuned competitors have x1.5-x3 only.

**Method.**
- Logistic regression of delivered (0/1) on horizontal RMS wind speed, per configuration, pooled over 0.20-0.40 kg and per mass.
- w_p = (logit p - b0) / b1, with CIs from a flight-seed cluster bootstrap.
- **No extrapolation:** values outside the tested range are reported only as "below / above the tested range".

**V4's thresholds (wind speed up to which V4 delivers at least 90 % / 95 %):**

| Mass | w90 | w95 |
|---|---|---|
| **0.20-0.40 kg pooled** | **2.61 m/s [2.29, 2.96]** | **2.16 m/s [1.76, 2.57]** |
| 0.20 kg | 2.95 [2.52, 3.46] | 2.55 |
| 0.25 kg | 2.77 [2.25, 3.39] | 2.34 |
| 0.30 kg | 2.69 [1.81, 4.09] | 2.21 |
| 0.35 kg | 2.57 [2.07, 3.05] | 2.18 |
| 0.40 kg | 2.21 [1.48, 2.97] | 1.69 |

The per-mass CIs are wide because each cell has 10-20 missions.

**V4 delivery by level, pooled over 0.20-0.40 kg:** calm and x1 100 %; x1.5 96 %; x2 88 %; x2.5 60 %; x3 45 %. At x3 the benchmark
seeds alone give 38 % and Stage M1 52 %: the seed sets vary this much.

**Competitors.**
- Every tuned competitor's **pooled** w90 lies below the tested range (< 2.1 m/s), except NMPC + `prior03_w` at 2.25 m/s
  [1.43, 2.86].
- **Unfavourable finding: at 0.20-0.25 kg, several tuned competitors' per-mass w90 equal or exceed V4's.**
  - NMPC + `prior03_w`: 3.31 and 3.30 m/s, vs V4 2.95 and 2.77;
  - L1: 3.01 at 0.25 kg;
  - INDI: 2.85 at 0.20 kg.
  - **So V4's envelope advantage lies at 0.30-0.40 kg,** where every competitor falls below the tested range.
- Caveat on the comparison: the competitors' pooled thresholds use four levels and V4's six. K's S-x1 set adds x1 for every
  configuration, so the comparison becomes like for like.

**What the envelope supports.**
- V4 delivers 0.2-0.4 kg parcels at or above 90 % (point estimate) up to about 2.6 m/s RMS horizontal gusts, i.e. gust level about x1.9.
- The reliable range shrinks as mass increases.
- **Not supported:** that V4's advantage keeps increasing with wind. The tuned benchmark ties at x2.5 and x3 rule that out.

**Figures** (`Plots/envelope/fig_envelope_1-6`, `Plots/medium_payload/fig_failure_mechanisms`, `fig_heading_recovery_vs_v4`):
1. reliability vs RMS wind;
2. reliability vs mass;
3. heatmaps;
4. V4's advantage vs each competitor by gust level;
5. tracking vs wind;
6. envelope boundaries;
7. failure-mechanism distribution;
8. heading recovery vs V4.

## 3. Gradual heading recovery: replication protocol and results

**Protocol.** `Plots/medium_payload/heading_replication_protocol.md` (b6a448a), committed before any of its flights.
- **Candidate:** wh_gov, frozen at 60 deg.
- **Seeds:** 360-399 and 1100-1119, new.
- **Primary endpoint:** 0.2-0.4 kg delivery at gusts x2, 1440 paired missions.
- **Test:** one-sided 95 % seed-cluster bootstrap, pass if the 5th percentile > 0.
- **Gates:** G1 heavy non-inferiority, G2 overall, G3 no harm, G4 mechanism.
- **Power:** sample size from a seed-resampling power simulation; power 0.85 at the first-test effect.
- **Rule:** if not replicated, closed permanently.

**Scoring.**
- The protocol and its runner are unchanged since b6a448a (verified).
- All 3600 flights were present; no interim look, no extra flights.
- Commit 21e994b; report `heading_replication_results.md`.

**Verdict: REPLICATED.** The primary endpoint and every gate pass:

| Criterion | V4 | wh_gov | Result |
|---|---|---|---|
| Primary, 0.2-0.4 kg (1440 pairs) | 1157 | 1244 | **+6.04 pp**, 5th percentile **+4.44 pp** (two-sided [+4.10, +8.06]); McNemar 97 / 10 (reported only) |
| G1 heavy, 0.4 + 0.5 kg | 501 | 541 | +6.25 pp [+3.45, +9.26] |
| G2 overall | 1378 | 1484 | +6.02 pp [+4.41, +7.66] |
| G3 completion / path end | 1622 / 996 | 1705 / 1062 | pass |
| G3 RMSE, saturation, no-payload, energy, duration | | | all pass (e.g. RMSE 15.92 vs 15.62 cm) |
| G4 time > 60 deg off heading | 0.74 s | 0.41 s per mission | p 2e-123 |
| G4 heading-loss episodes | 1054 | 538 | p 1e-70 |

**Mechanism.** wh_gov halves heading-loss episodes without demanding more yaw moment. Every side effect is neutral or slightly better.

**Limits.**
- The replication covers gusts x2 only (four disturbance conditions).
- It was not tested at x1.5 or x2.5, or at 0.25 / 0.35 kg. At x3 the evidence is 6 vs 8 of 20.
- The first test (e284c2d) **stays recorded as failing** its criterion A1 (lower bound -0.9 pp).
- The replication effect (+6.0 pp) is larger than the first test's (+2.6 pp medium). It is still a development result.

**Consequence, as pre-specified.**
- wh_gov becomes a **separate candidate entry**. It **never replaces canonical V4.**
- A confirmatory section (K9) is prepared for Addendum K: its own family, 1600 extra flights. It needs the user's approval.

## 4. Extreme-wind diagnosis (0.2-0.4 kg, gusts x3; no modification)

**Data.** The 50 Stage M1 V4 missions at x3 were re-flown with instrumentation only; all 50 are bitwise identical to the stored flights
(99468e6, `extreme_wind_failure_diagnosis.md`). V4 delivered 26 of 50.

| Verdict, 24 failures | Failures | Share |
|---|---|---|
| Heading lost while the yaw demand was feasible (control-preventable) | 9 | 38 % |
| Unclear (pickup 2, translation 1, body rotation 1, unresolved 1) | 5 | 21 % |
| Bounded by V4's own 0.40 g acceleration cap (deliberate payload-protection trade) | 7 | 29 % |
| Wind's yaw moment exceeded the available yaw room (authority-limited; lower bound) | 3 | 12.5 % |
| Roll, pitch or thrust infeasible | 0 | 0 % |

- **Recoverable share:** 38-58 % of failures. Recovering all of them would lift x3 delivery from 52 % to at most 70-80 %.
- **Physical limits:** the rotors' absolute 0.32 N m yaw limit was never exceeded. Only about 0.1 N m is usable after roll and pitch,
  which is why heading is the binding constraint.
- **Overall:** the hardware is not the main limit at x3. Heading management and the cap are.
- **Caveat:** 0.25 / 0.35 kg reuse the wind of 0.2 / 0.4 kg, so the failures are not fully independent.
- **Secondary result (0.4-0.5 kg, 31 failures):** 14 recoverable heading losses, 5 unclear, 10 cap-bound, 2 authority-limited,
  0 infeasible.
- **Across all medium failures** (58 of 440, `medium_payload_failure_analysis.md`): heading 37, path end 9, cap 6, body rotation 6.

## 5. Final controller recommendation

See `medium_payload_final_recommendation.md`. In short:
- **Submit canonical frozen V4** (J1 / K1, a5c377d, manifest b3b18fad…) as the controller under test, unchanged.
- **Report wh_gov** as a replicated development candidate, with an optional, separately approved confirmatory entry (K9) that never
  replaces V4.
- **Keep the residual ridge mass estimator** as a separate estimation result (HJ4).
- **No further controller development.**

## 6. Addendum K: final protocol, ready for review (not registered)

**File.** `Plots/envelope/addendum_K_final.md` (fdf48ef); design check `addendum_K_design_check.md`; power `addendum_K_power.md`.

**Approved by the user and built in:**
- seeds 24000-24799, one independent wind realisation per matched mission;
- the shared-component development claim reported as "not established on development data".

| Item | Content |
|---|---|
| Controller | Canonical V4, identical to J1 (same manifest hash). |
| Competitors | Frozen tuned settings (`specialised_tuning.json`). |
| Primary comparators | (A) L1 tuned, complete system; (B) NMPC + DOB tuned + `prior03_w`, shared component. Fixed before any fresh seed. |
| Primary set | 20 cells (x1.5-x3 x 0.20-0.40 kg) x 40 seeds x 2 paths = 1600 matched missions for V4 and both primary comparators. The 8 other configurations fly a balanced 800. |
| S-x1 | All 11 configurations at x1 (lower envelope). |
| S-dist | V4 and both primary comparators: off-centre parcel, headwind, torque, combined. |
| Total | **14,120 flights**, within the approved ~14,800; about 5-7 h on 12 workers. |
| Analysis unit | The matched mission (seed x path). Exact McNemar; seed-cluster paired bootstrap (800 clusters of 2, for one residual RNG link between a seed's two paths); mission-level bootstrap as a sensitivity check. |
| Claims (separate, never combined) | **A:** HK-A, V4 > L1. **B:** HK-B, V4 > NMPC + prior. One-sided McNemar, Holm over the two; claimed only if Holm p < 0.05 **and** cluster CI lower bound > 0. **C:** tracking: paired RMSE on jointly completed missions; a failure-ranked sign test; completion and exceedance non-inferiority (5 pp margin). **D:** envelope: logistic w90 / w95 with cluster CIs, per mass. The development w90 is validated if 2.61 m/s lies inside K's CI; otherwise it is labelled optimistic or conservative. |
| Power | Discordance from the cluster-corrected development data. HK-B (p10 16.5 %, p01 9.5 %): power 1.00 at the development effect, 0.83 at half, at one-sided alpha 0.025 (Holm worst case). HK-A: 1.00 / 1.00. Analytic and simulated (with clustering) agree. 80 % at half the effect needs about 1500 missions; 1600 are chosen. 90 % would need about 2000, not reached. |
| Fixed | No sample-size increase, hypothesis change or early stopping after results are seen. |

**Verification done here.**
- I independently reproduced the K job-list hash 13f8694f… (14,120 jobs, seeds 24000-24799, every V4 job canonical).
- J and K use the same V4 manifest (b3b18fad…).
- The seed ranges are disjoint from J (1600-1639), AQB 2026, 23000-23029, 1300-1319, 1400-1439, grasp 4000-4009, the replication
  seeds and every flown seed.
- J and K score with the same `score.delivered` rule.

**Code freeze (done Nov 30, merged on `paper-validation` at 5ce2d67; nothing flown):**
- **K:**
  - The runner `addk_run.py` and the analysis `addk_analysis.py` are in place. Run without `--launch`, the runner checks and stops:
    core 14,120 jobs, hash 13f8694f…, matches.
  - The analysis dry run on development flights reproduces the committed benchmark exactly (V4 142 vs 118 / 128; p 0.000268 /
    0.0352). That cross-check caught and fixed a pairing bug that affected only the development layout.
  - **K9:** now carries the replicated wh_gov text, with its own job hash (e652f00c…, 1,600 jobs).
  - **Hashes:** tuning-file hashes are now line-ending independent (LF content 9518502d…, canonical JSON 8720b75e…).
- **J:**
  - `addj_design.py`, `addj_run.py` and `addj_analysis.py` are in place: 15,600 jobs, hash 65a80475….
  - The runner refuses to launch until K is registered (J6) and the launch is approved (J7).
  - J's registered text leaves eleven implementation details open (I1-I11), and J6 still names K's old seed range. These are fixed in
    the draft amendment `Plots/benchmark/addendum_J_amendment1_DRAFT.md` (J-A1). It needs the user's approval before any J flight.

## 7. Supported claims and limitations

**Specialised claim (to be tested in K, never stated before K's results):** "Canonical V4 provides superior transportation
reliability for unknown 0.2-0.4 kg payloads under strong gusts compared with competently tuned conventional and state-of-the-art
controllers."

**On development data, the current status is:**

| Claim | Status |
|---|---|
| A. Complete-system advantage over the strongest tuned deployed competitor (L1) | +12 pp [+2.5, +22.4]: supported on development data; awaiting K |
| B. Advantage when the competitor has V4's mission layer and mass handling (NMPC + prior) | +7 pp [-5.3, +19.3]: **not established**; the nominal McNemar p 0.035 is not robust to clustering |
| C. Lower tracking error without losing completion or payload protection | Supported on development data: 16 vs 21-30 cm, jointly completed and failure-inclusive; completion higher; exceedances equal or lower |
| D. Reliable envelope | w90 2.61 m/s [2.29, 2.96], w95 2.16 m/s [1.76, 2.57] pooled; per-mass values with wide CIs; to be validated by K |

**Unfavourable findings that stay in every report:**
- **Selection:** the medium range was chosen post hoc, and development seeds were reused across many selections.
- **Mass range:** light (0.1 kg) and heavy (0.5 kg) limits; ties at 0.20-0.25 kg; at those masses some competitors' per-mass w90 is
  above V4's.
- **Wind:** no calm-air or x1 advantage; ties at x2.5 (NMPC) and x3 (L1 + prior). No "growing advantage with wind" claim.
- **General benchmark:** V4 is 6th of 9 on AdaptiveQuadBench, with no top-two claim.
- **Physics:** limited yaw authority (about 0.1 N m usable); heading loss is the dominant failure.
- **Failed modifications:** W1; the V5 torque observers; M1 / M2 / M3; arm-yaw assist; bounded posture; the first wh_gov test (A1).
- **ML:** negative in flight control. No integration of the rapid mass estimate beat V4's prior rule (1749 / 1727 vs 1963). The
  residual ridge is a separate estimation result.
- **Simulation:** no grasp contact model (the threshold is a surrogate), simulation only, no hardware.
- **Tuning margin:** the advantage shrank from +25.8 pp to +12 / +7 pp after fair tuning.

**No universal-superiority claim is made, and none will be.**

## 8. Remaining evaluation schedule (deadline Dec 4; report and presentation Dec 3)

| When (EST) | Step | Who |
|---|---|---|
| Nov 30, done | J and K runners, analysis scripts and design checks, dry-run on development data; K9 harmonised; hash format fixed | experimental sessions |
| Nov 30, on approval | User's final review of K (with or without K9), J-A1 and the replication verdict; approve the two wh_gov replica sanity flights (development seed 350) if K9 is kept | user |
| Immediately after | Register K and J-A1 in `PREREGISTRATION.md` on `paper-validation`, timestamped; the run and analysis code is already at that commit. J6's condition is then met | main session |
| Then | K core: 14,120 flights, about 5-7 h; K9 (if approved): 2 sanity flights, then 1,600 flights, about 40 min | `run_jobs`, balanced profile |
| Then (overnight) | J: 15,600 MuJoCo flights plus AQB 2026, about 7 h (6-9.5 h) | `run_jobs`, balanced profile |
| Dec 1-2 | Validity gates, then the pre-registered analyses (K first, then J); figures regenerated on test data | main session |
| Dec 2 | Buffer for one bit-identical re-run of any harness exception; no other re-runs | |
| Dec 3 | Final report and presentation; every unfavourable finding kept | |
| Dec 4 | Submission | |

If approval comes later on Nov 30, K and J still finish by Dec 2 morning at the estimated speed.
<!-- Cups_Y1106 -->
