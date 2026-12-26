# AEGIS: final claim-versus-evidence table

Every number is traceable to `AEGIS_results_manifest.md` (generated from the registered result files) or to the source named in the row.
Classification: **Supported** / **Partially supported** / **Inconclusive** / **Refuted** / **Exploratory**.
Evidence: **IND** = independent (reserved seeds of a registered protocol, or a third-party benchmark); **DEV** = development seeds.
Names: AEGIS = V4-G (V4 + wh_gov 60 deg). Canonical V4 = AEGIS without the heading governor. Delivered = completed, never > 1 m from the
path, payload acceleration never above 0.5 g for 50 ms (an acceleration threshold, not observed slipping). Simulation only.

## A. Transportation reliability (research questions 1-3)

| # | Exact claim | Experiment | Configuration | Distribution | n | Effect | 95 % CI | Test | Corrected p | Evidence | Limitations | Class | Approved wording |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A1 | AEGIS delivers more 0.2-0.4 kg parcels than complete-system tuned L1 in strong gusts | K9 F3 HK-G1 | AEGIS vs L1 (tuned) | 0.20-0.40 kg, gusts x1.5-x3 (2.1-4.1 m/s RMS), line + zigzag | 1600 matched (800 clusters) | 1201 vs 886, **+19.7 pp** | [+17.3, +22.1] | clustered McNemar | Holm(2) 1.2e-41 | IND | simulation; this mass and wind range only | Supported | "On 1,600 independent matched missions (0.2-0.4 kg, gust RMS 2.1-4.1 m/s), AEGIS delivered 1201 parcels against 886 for tuned L1 (+19.7 pp [+17.3, +22.1])." |
| A2 | AEGIS delivers more than tuned NMPC + DOB given the same mission layer and mass handling | K9 F3 HK-G2 | AEGIS vs NMPC + DOB (tuned) + prior03_w | same as A1 | 1600 (800) | 1201 vs 998, **+12.7 pp** | [+10.4, +15.1] | clustered McNemar | Holm(2) 4.1e-24 | IND | same; J does not show this for canonical V4 in a broader setting (A7) | Supported | "...and 998 for tuned NMPC with our shared mass handling (+12.7 pp [+10.4, +15.1])." |
| A3 | AEGIS delivers more than each of the other eight tuned configurations | K9 F4 | AEGIS vs 8 | same | 800 (400) each | +15.5 to +32.8 pp | each lower bound >= +12.2 | clustered McNemar | Holm(8) max 4.3e-17 | IND | same | Supported | "AEGIS exceeded all ten tuned configurations tested (+12.7 to +32.8 pp)." |
| A4 | Canonical V4 beats complete-system tuned L1 | K F1 HK-A | canonical V4 vs L1 (tuned) | same | 1600 (800) | 1104 vs 886, +13.6 pp | [+11.3, +16.0] | clustered McNemar | Holm(2) 2.7e-25 | IND | canonical V4 result, not AEGIS | Supported | "Even without the heading governor (canonical V4): +13.6 pp [+11.3, +16.0] over tuned L1." |
| A5 | Canonical V4 beats shared-component tuned NMPC in this envelope | K F1 HK-B | canonical V4 vs NMPC + DOB (tuned) + prior03_w | same | 1600 (800) | 1104 vs 998, +6.6 pp | [+4.5, +8.8] | clustered McNemar | Holm(2) 2.2e-9 | IND | development estimate was not established (+7.0 [-5.3, +19.3], 30 clusters); J broader setting inconclusive (A7) | Supported (in K's envelope) | "In the registered envelope, canonical V4 also beat shared-component NMPC (+6.6 pp [+4.5, +8.8])." |
| A6 | Canonical V4 beats the other eight tuned configurations | K S1 | canonical V4 vs 8 | same | 800 (400) | +8.8 to +26.0 pp | lower bounds >= +5.8 | clustered McNemar | Holm(8) max 1.9e-8 | IND | canonical V4 | Supported | as stated |
| A7 | Canonical V4 beats NMPC tracking with shared mass handling in broader transport (J core) | J HJ1b | canonical V4 vs NMPC tracking (B) | 5 masses 0.075-0.475 kg; two zigzag paths (abrupt stop, smooth braking); centred or 5 cm outward parcel; gusts x2 or 2 m/s crosswind + gusts x1 | 800 (20 clusters) | 609 vs 614, **-0.6 pp** | [-5.9, +4.6] | exact sign-flip over 20 seeds | Holm(2) 0.62 | IND | 20 clusters; NMPC (B) exceeds the payload threshold far less (40 vs 110) while tracking worse (32.1 vs 12.7 cm) | **Inconclusive** (not supported; not proof of equivalence) | "Addendum J does not establish superiority over NMPC with shared mass handling in broader transport conditions (-0.6 pp [-5.9, +4.6])." |
| A8 | Canonical V4 beats complete-system NMPC tracking in broader transport | J HJ1 | canonical V4 vs NMPC tracking (A) | as A7 | 800 (20) | 609 vs 544, +8.1 pp | [+2.8, +13.4] | exact sign flip | Holm(2) 0.0039 | IND | canonical V4 | Supported | as stated |
| A9 | Canonical V4 beats complete-system INDI, L1, Neural-Fly, PID + I in broader transport | J HJ1c | canonical V4 vs 4 (A) | as A7 | 800 (20) | +18.9 to +37.6 pp | lower bounds >= +12.1 | exact sign flip | Holm(4) max 1.6e-5 | IND | canonical V4 | Supported | as stated |
| A10 | Shared mass handling helps NMPC and INDI | J HJ3 | B vs A per baseline | as A7 | 800 (20) | NMPC +8.8, INDI +4.1 pp; L1 -0.1, NF -0.8, PID+I +2.0 (n.s.) | NMPC [+5.5, +12.0], INDI [+1.5, +6.8] | exact sign flip, two-sided | Holm(5) 1.5e-4, 0.012 | IND | mission layer, not flight controller | Supported for NMPC, INDI only | "Our shared mass handling improved NMPC (+8.8 pp) and INDI (+4.1 pp), not L1, Neural-Fly or PID + I." |
| A11 | V4's advantage holds under torque, motor and offset disturbances with the same mission layer for all | Like-for-like battery | canonical V4 vs L1 / INDI + BASE_PERT + prior03_w | x1/x2, 0.1-0.5 kg, 5 conditions | 500 each | 448 vs 356 (L1), 329 (INDI) | vs L1 [+13.2, +24.2] | per-mission McNemar | Holm 1.3e-23 | DEV | development seeds; not cluster-aware | Exploratory (development) | "On development seeds, with the same mission layer for every controller, canonical V4 delivered 448 of 500 against 356 (L1) and 329 (INDI)." |
| A12 | Under disturbances at x2, V4 beats L1; vs shared NMPC not established | K S-dist | canonical V4 vs L1, NMPC + prior | x2, 4 disturbance conditions | 240 | +16.2 pp (L1); +5.0 pp (NMPC) | NMPC [-0.8, +10.8] | descriptive | none | IND (descriptive) | not a registered claim | Partially supported (descriptive) | "Descriptively, under disturbances at x2 canonical V4 led L1 by 16 pp; the lead over shared NMPC (+5.0 pp) was not significant." |
| A13 | No advantage at the lowest wind | K S-x1 | all | x1 (1.4 m/s) | 200 | V4 199/200; others 187-197 | - | descriptive | none | IND | ceiling effect | Supported as a limitation | "At gust level x1 every configuration delivers 93.5-99.5 %; AEGIS's advantage is a strong-gust advantage." |
| A14 | V4's advantage over L1 grows with mass | K strata | canonical V4 vs L1 | per mass | 320 per mass | 0.2 kg -0.3 [-5.6, +5.0] to 0.4 kg +25.9 [+20.6, +31.2] | per stratum | descriptive | none | IND | stratified, descriptive | Supported (descriptive); **no advantage at 0.2 kg** | "No advantage over L1 at 0.2 kg; the advantage rises to +25.9 pp at 0.4 kg." |
| A15 | V4's advantage grows with wind | K strata | canonical V4 vs L1 / NMPC | per gust level | 400 per level | vs L1 +11.5, +15.0, +15.8, +12.2 | - | descriptive | none | IND | - | **Not supported** (no monotone trend) | "No claim that the advantage grows with wind." |

## B. Gradual heading recovery (research question 4)

| # | Exact claim | Experiment | Configuration | Distribution | n | Effect | 95 % CI | Test | Corrected p | Evidence | Limitations | Class | Approved wording |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B1 | Gradual heading recovery increases delivery over canonical V4 | K9 F2 HK-G0 | AEGIS vs canonical V4 | 0.2-0.4 kg, x1.5-x3 | 1600 (800) | 1201 vs 1104, **+6.1 pp** (109 vs 12 discordant) | [+4.8, +7.4] | clustered McNemar | own family, 2.1e-18 | IND | simulation | Supported | "Gradual heading recovery raised delivery from 1104 to 1201 of 1600 independent missions (+6.1 pp [+4.8, +7.4])." |
| B2 | It does so without harming completion, payload protection or tracking | K9.5 regressions | AEGIS vs V4 | same | 1600 | completion +5.5 pp; exceedance -0.6 pp; tracking 0.00 cm | [+4.3, +6.8]; [-1.8, +0.8] | cluster bootstrap NI (5 pp) | - | IND | - | Supported | "Completion rose (+5.5 pp [+4.3, +6.8]); threshold exceedances did not increase (-0.6 pp [-1.8, +0.8]); tracking was unchanged." |
| B3 | The gain appears at every tested mass and gust level | K9 strata | AEGIS vs V4 | per stratum | 320 / 400 | +3.1 to +9.1 pp (mass); +1.8 to +9.2 pp (wind) | all lower bounds > 0 | descriptive | none | IND | descriptive | Supported (descriptive) | as stated |
| B4 | The mechanism is fewer heading-loss episodes, without extra yaw moment | Replication G4 | AEGIS vs V4 | x2, 4 conditions, 0.1-0.5 kg | 1760 payload | episodes 538 vs 1054; time > 60 deg 0.41 vs 0.74 s; yaw request 0.099 vs 0.101 N m RMS | - | one-sided Wilcoxon | p 1e-70, 2e-123 | DEV | heading not logged in K | Supported (development) | "In development the governor halved heading-loss episodes (1054 to 538) while requesting no more yaw moment (0.099 vs 0.101 N m RMS)." |
| B5 | The first heading test showed improvement | First test (e284c2d) | wh_gov vs V4 | x1-x3 | 320 pairs | +3.75 pp | [-0.93, +8.31] | M3 criteria A1 | - | DEV | - | **Refuted as registered** (failed A1; kept on record) | "The first test failed its improvement criterion; a larger pre-registered replication then passed." |
| B6 | The governor increases physical yaw authority | - | - | - | - | - | - | - | - | - | - | **Refuted by construction** | "The governor changes only the heading reference; rotor yaw authority (0.32 N m) is unchanged." |

## C. Operating envelope (research question 5)

| # | Exact claim | Experiment | Configuration | Distribution | n | Effect | 95 % CI | Test | Corrected p | Evidence | Limitations | Class | Approved wording |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C1 | AEGIS keeps >= 90 % delivery up to about 2.75 m/s RMS gust | K D | AEGIS | 0.2-0.4 kg, x1.5-x3 | 1600 | w90 2.75 m/s; w95 2.34 | [2.64, 2.86]; [2.19, 2.48] | logistic fit, cluster bootstrap | n/a | IND (estimation) | fit has no x1 missions (support 2.07-4.14 m/s); model estimate, not a guarantee | Supported (as an estimate) | "Estimated 90 % delivery threshold: 2.75 m/s [2.64, 2.86] RMS gust (model estimate within the tested range)." |
| C2 | Canonical V4's development envelope was reproduced | K D | canonical V4 | 0.2-0.4 kg, x1-x3 | 1800 | K w90 2.51 vs dev 2.61; diff -0.10 m/s | [-0.46, +0.26] | independent bootstraps | n/a | IND | different wind supports (dev calm-x3) | Supported | "The independent estimate (2.51 [2.40, 2.62] m/s) is consistent with development (2.61)." |
| C3 | AEGIS's envelope exceeds canonical V4's | K D | AEGIS vs V4 | - | - | 2.75 vs 2.51 | overlapping intervals; different supports | none | - | IND | not a registered comparison | **Inconclusive** as an envelope claim (the delivery claim B1 is the test) | "AEGIS's estimated threshold is higher (2.75 vs 2.51 m/s), but the fits use different wind supports; the registered test of the improvement is B1." |
| C4 | Reliability falls with wind at every mass; at x3 delivery is 40-48 % | K observed | AEGIS | per cell | 80 per cell | x3: 32-38 of 80 | Wilson per cell | observed | - | IND | - | Supported (observed) | "At the strongest gusts (4.1 m/s) AEGIS delivers 40-48 % per mass." |
| C5 | Competitors' 90 % thresholds lie below AEGIS's | K D | all | - | 1000-1800 | pooled w90: competitors 1.69-2.29 m/s or below range | per configuration | logistic | - | IND | estimates | Supported (estimates) | as stated, with intervals |

## D. Learning-assisted mass estimation (research question 6)

| # | Exact claim | Experiment | Configuration | Distribution | n | Effect | 95 % CI | Test | Corrected p | Evidence | Limitations | Class | Approved wording |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D1 | The residual ridge estimates parcel mass more accurately than the physics estimate 50 ms after the grasp | J HJ4 | estimators on flight data | 4000-4009, 4 priors, masses 0.075-0.525 | 3200 (10 seeds) | MAE 30.3 vs 95.4 g (-65.2 g) | [-70.9, -59.5] | exact sign flip | Holm(2) 0.0020 | IND | training frozen (seeds 2000-2029); latency / offset sensitivity (development); **the physics baseline uses one calibration pooled over the four mass priors (as registered), which inflates its error: with a per-prior calibration on development data the physics error is 33-37 g at 50 ms and the residual ridge gains only 5-8 g** | Supported (with the baseline caveat) | "50 ms after the grasp, the residual ridge estimate had 30 g mean error against 95 g for the pooled physics estimate; against a per-prior physics calibration (development) the gain is 5-8 g." |
| D2 | Same at 100 ms | J HJ4 | as D1 | as D1 | 3200 | 22.3 vs 63.3 g (-41.0 g) | [-44.8, -37.1] | exact sign flip | Holm(2) 0.0020 | IND | as D1 | Supported | as stated |
| D3 | Using the rapid estimate in the controller improves delivery | Options A/B | V4 with ridge / physics estimate vs prior rule | dev 310-319 | 2240 | 1749 / 1727 vs 1963 | - | McNemar (dev) | - | DEV | - | **Refuted** (development) | "No integration of the rapid estimate beat the fixed 0.3 kg prior (1749 / 1727 vs 1963 of 2240)." |
| D4 | AEGIS is ML- or RL-controlled | - | - | - | - | - | - | - | - | - | - | **Refuted** | "AEGIS is a physics-based controller; learning is used only in the separate mass-estimation study." |

## E. General-purpose benchmark (scope)

| # | Exact claim | Experiment | Configuration | Distribution | n | Effect | 95 % CI | Test | Corrected p | Evidence | Limitations | Class | Approved wording |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| E1 | The V4 port is mid-table as a general quadrotor controller | AQB seeds 42 and 2026 | V4 port (not AEGIS, no arm or parcel features) | 21 cells x 100 trials, 9 controllers | 2100 trials per controller per seed | mean rank 5.19 (s42), 5.29 (s2026): 6th of 9 | - | rank | - | IND | port lacks yaw-last allocator | Supported (negative) | "As a general quadrotor controller on AdaptiveQuadBench, the V4 port ranks 6th of 9 on both seeds." |
| E2 | Strong under force disturbances and largest delay margin | AQB tolerance / delay | V4 port | random trajectories | 50 trials per level | force > 8 N (5 m rule) / 4 N (1 m rule); delay 0.06 s, tied best with geometric | - | - | - | IND | AQB delay margin is not the transport latency condition | Supported | as stated |
| E3 | Weak under rotor-efficiency, torque and model-uncertainty disturbances | AQB | V4 port | - | - | rotor-efficiency 0.4 / 0.2; torque 0.1; uncertainty none | - | - | - | IND | - | Supported (limitation) | as stated |
| E4 | AEGIS is the best quadrotor controller | - | - | - | - | - | - | - | - | - | - | **Refuted / never claimed** | "AEGIS is not a universally superior controller." |

## F. Ablations and design evidence (contribution 1)

| # | Exact claim | Experiment | n | Effect | Evidence | Class | Approved wording |
|---|---|---|---|---|---|---|---|
| F1 | The 0.3 kg temporary prior carries most of the complete system's light-parcel protection | 2x2 decomposition | 120 missions, two interpreters | +16.7 / +14.6 pp; light +27.5 to +30 pp | DEV | Supported (development) | "Removing the temporary prior costs 15-17 pp of delivery on development missions." |
| F2 | Gust-adaptive attitude stiffness is the largest single effect | historical factorial (old finish rule) | 120 per cell | 88-89 % vs 45-51 % | DEV, old rule | Exploratory | "In the historical factorial (earlier finish rule), disabling gust-adaptive stiffness reduced finishing from 88-89 % to 45-51 %." |
| F3 | Inertia-scaled damping vs tuned constant damping is a small gain | damping factorial | 1200 | 625 -> 639 summed | DEV | Inconclusive (small; only INDI p 0.03 unadjusted) | as stated |
| F4 | Payload-aware reach beats a fixed balancing pose | balancing close-out | 1120 | 974 vs 905 | DEV | Supported (development) | as stated |
| F5 | None of M1 / M2 / M3 / arm-yaw / attitude feed-forward / bounded posture / W1 / torque observers improved delivery | internal audit and addenda | 60-400 each | arm-yaw 40 vs 49 (p 0.02); FF 1 vs 47; V4-P 70 vs 75; torque observer 226-284 vs 290 | DEV | Refuted (each) | "Every direct modification except gradual heading recovery failed its development criteria." |
| F6 | RL / learned supervisors improved the controller | Addendum E and RL review | - | no improvement over analytic rules | DEV | Refuted | as stated |

## Wording rules applied everywhere

- Say "payload acceleration threshold exceeded", never "slipped"; the simulator has no grasp contact model.
- Say "in simulation"; no physical deployment or hardware validation is claimed.
- The 0.2-0.4 kg strong-gust envelope was **chosen after development results** and then tested on reserved seeds (K).
- Addendum J (canonical V4) does not establish superiority over NMPC with shared mass handling in its broader setting; this is
  inconclusive, not equivalence.
- AdaptiveQuadBench results are V4-port results, not AEGIS results.

<!-- Cups_Y1106 -->
