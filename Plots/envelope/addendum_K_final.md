# Addendum K (final protocol, revision R2): fresh-seed confirmation of frozen V4 and of V4-G for 0.2-0.4 kg transport in strong gusts

**Status.** This is the final protocol text, revision R2 of Nov 30 2026. It is registered by appending it to `Code/paper/PREREGISTRATION.md`
with a timestamp, before any K flight. No seed in 24000-24799 has been flown (section K2).

**Approved by the user on Nov 30:**
- the reserved range 24000-24799, with one independent wind realisation per matched mission;
- the 14,120-flight core and the 240-mission disturbance subset;
- treating the two paths of a seed as one statistical cluster;
- the 5 pp non-inferiority margins, with their engineering justification documented (K6 C3);
- the 1,600 V4-G flights (K9), with a job-list hash kept separate from the core hash;
- separate claim families for the canonical comparisons and the heading candidate;
- the two development sanity flights, which have passed (K9.2);
- reporting the development shared-component claim as "not established on development data".

**What R2 changes relative to R1** (`52af71d`; made before any K result, at the user's request):
- **Inference:** every primary decision is cluster-aware (K5, K6). The ordinary exact McNemar test is supplementary.
- **Power:** recomputed for the final claim rules (K7).
- **Envelope (D):** an estimation objective, not a pass/fail claim.
- **V4-G:** compared directly with the competitors (K9, families F3 / F4), with a regression report and a recommendation rule (K9.5).
- **Unchanged:** missions, seeds, configurations, the job lists and their hashes.

**Supersedes:** `addendum_K_draft.md` and revision R1 (both kept in git history).
- **Files:** written on `experimental/v4-medium-envelope`.
  - The design check is `addendum_K_design_check.md` (script `Code/paper/addk_design.py`).
  - The power analysis is `addendum_K_power.md` (script `Code/paper/addk_power.py`).
  - The frozen runner is `Code/paper/addk_run.py`, and the analysis is `Code/paper/addk_analysis.py` (K10).
  - None of these has flown a K seed.

## K0. Disclosure (development results, cluster-corrected)

**Post-hoc choice of range.** The application, 0.20-0.40 kg parcels in gusts of horizontal RMS 2.1-4.1 m/s (x1.5-x3), was chosen
*after* development results were seen. It is where development showed an advantage.
- V4 is 6th of 9 on AdaptiveQuadBench.
- V4 showed no advantage in calm air or at x1.
- It tied at 0.2 kg in several comparisons.
- The development seeds (330-354 and earlier) were reused across many selections, so development effects are expected to be
  optimistic.

**Development values.** From the specialised benchmark: seeds 350-354, 200 matched missions per configuration, flight-seed cluster
bootstrap 95 % CIs; commits 715d0ca and 787b555.

| Comparison | V4 - competitor, delivered | Status |
|---|---|---|
| Complete system: V4 142 vs L1 (tuned) 118 | **+12.0 pp [+2.5, +22.4]** | holds on development data |
| Shared component: V4 142 vs NMPC + DOB (tuned) + `prior03_w` 128 | **+7.0 pp [-5.3, +19.3]** | **not robust, not established on development data** |

- **About the shared-component row:** its nominal exact McNemar result, one-sided p 0.035 (Holm 0.035), treats the 200 missions as
  independent. They formed 30 wind-sharing clusters. So the nominal result is not robust and does not establish superiority.
- **Tracking RMSE on jointly completed missions:** V4 14-16 cm vs 21-30 cm for the tuned competitors. The paired difference is
  5-15 cm in V4's favour, and every CI excludes 0. V4's own median over all its completed missions is 16.2 cm.
- **Unfavourable development results, which stay in the record:**
  - V4 tied tuned NMPC at x2.5 (30 vs 29 of 50), the competitors' tuning level;
  - V4 tied L1 (tuned) + `prior03_w` at x3 (19 vs 20 of 50);
  - ties at 0.20-0.25 kg;
  - the 0.1 / 0.5 kg results, AdaptiveQuadBench, and the full original payload-range benchmark (Addendum J).
- **Clustering correction (Nov 30).** Before this date the development bootstraps clustered on the full mission key. They were
  regenerated on flight-seed clusters. Counts, McNemar results and conclusions are unchanged.

**Relation to Addendum J.** Addendum J is registered on `paper-validation` at 75d167f and covers seeds 1600-1639, AdaptiveQuadBench
2026 and grasp 4000-4009. K is separate from it:
- K shares no seed, mission, hypothesis or multiplicity family with J.
- J's test flights are launched only after K is registered (J6).
- J's results are never used to tune, select or change anything in K.
- The two are reported separately, and their results are never pooled.

## K1. Controller under test: canonical frozen V4 (identical to Addendum J, J1)

- **Definition:** `ours` (`harness._ours`, `ArmDampEnv`) + `config.json` settings['ours'] (k_obs 2.8827, wn_gust 8.8835, gust_full
  0.0324, arm zeta 0.8007) + `experiments.V4_PERT` + handling `prior03_w`.
- **The `V4_PERT` part:**
  - wind-aware heading;
  - heading integral 0.5;
  - 0.40 g carrying cap;
  - att_wn 8.8835 and cmd_tau 0;
  - position integral k_i 4.
- **`prior03_w`:** a 0.3 kg prior, then the 10 Hz weighing, plus the 0.6 rad carrying wrist.
- **Code:** frozen at a5c377de71d827a7b529168e3c6be208de02d012.
- **Manifest:** `Plots/benchmark/addendum_J_v4_manifest.json` (SHA-256 b3b18fad30e97e09e28d764969399edccd6b934e2bc5b72f8d1140e8a89176cb
  of the committed file content with LF line endings, i.e. the git blob as `git show` prints it).
  The development copy parses to identical JSON.
- **Checked:** every V4 job passes `envelope_dev.canonical_ok` (design check, section 2), and every V4 result file is checked again
  at scoring.
- **Excluded:** no experimental V4 change is part of K's hypotheses (A-D). V4-G (K9) is tested in its own families and never replaces
  canonical V4.

## K2. Matched missions, independence and seeds

**Matched mission.** One seed flown on one path; it is the **analysis unit**. Within a matched mission every configuration flies
identical:
- path and mission requirements;
- parcel mass and offset;
- disturbances;
- gust level and wind realisation;
- robot realisation (masses, motor constants, sensor biases);
- sensor-noise stream and initial state.

Only the controller's parameters and mission layer differ. The design check verifies this for all 14,120 jobs.

**Seed assignment (design K-B).** Seed = 24000 + 40 x cell + replicate. The cell is (gust level, mass), in level-major order over
x1.5, x2, x2.5, x3 and 0.20, 0.25, 0.30, 0.35, 0.40 kg; the replicate runs 0-39. Each seed is flown on line and zigzag.
- So each of the 800 seeds belongs to exactly one cell: no wind realisation is shared across gust levels or masses within the primary
  set.

**Random streams.** Design check sections 3-4. Every stream is seeded from the flight seed F = 10000 x seed + 500 + 10 x path index +
load-key index, plus a fixed offset:

| Stream | Seed |
|---|---|
| robot and wind | F |
| sensors | F + 1 |
| bench calibration | F + 3 |
| second calibration arm motion | F + 10 |
| offset angle | F + 555 |
| torque disturbance | F + 777 |
| motor errors | F + 991 |

Two further RNG calls do not act on the flight:
- **raw seed:** a random arm motion, replaced by the deterministic reach posture before take-off, which was checked;
- **constant 0:** the velocity-noise stream, inactive at noise level 0, which was checked.

An instrumented construction of sampled missions in all 11 configurations recorded exactly these seeds, identical across
configurations.

**Independence result.**
- Missions of different seeds share no stream.
- **One residual link:** within each seed, the line mission's second calibration arm motion (F_line + 10) uses the same stream as the
  zigzag mission's robot-and-wind stream (F_zigzag = F_line + 10). The two uses draw for different purposes, so the dependence is
  expected to be negligible. It cannot be removed without editing a core file.
- **Therefore the two paths of a seed form one bootstrap cluster:** 800 clusters of 2 matched missions in the primary set. No other
  clustering remains.

**Final reserved range.** K, including K9, uses exactly seeds 24000-24799.
- An earlier K draft planned secondary sets on 24800-25019. The final design reuses primary seeds instead, so 24800-25019 are not used.
- Addendum J's seed check now uses this exact set, and also confirms no overlap with the old superset
  (`final_preregistration_verification.md`, section 5).
- Every random stream of a K flight is seeded inside [10000 x seed, 10000 x (seed + 1)), so no stream is shared with any other
  experiment's seeds.

**No overlap with any other seed.** Seeds 24000-24799 overlap none of the following:
- Addendum J 1600-1639;
- AdaptiveQuadBench 2026;
- 23000-23029, 1300-1319 and 1400-1439;
- grasp 4000-4009;
- the planned heading-replication seeds 360-399 and 1100-1119;
- any seed flown so far. Every flight-file name under `Capstone_local_files/paper` was scanned, including all development seeds.

The secondary sets reuse primary seeds by design (K4). This links each secondary mission to one primary mission, never two missions
within one set.

**Job list.** It is frozen: 14,120 jobs, SHA-256 of the sorted job list
`13f8694fb9eb417d37df395825b823ea671e942b50f1053854589766df601708` (`addk_design.py`). K is executed with exactly this list.

The K9 (V4-G) set has its own job list and hash, kept out of the core hash: 1600 jobs, SHA-256
`e652f00c6c8a4983acdafb80903d13bc47ccbbaa70036f7394b57e87c4d842cd`.

**Hash definition.** Each job is encoded as JSON (sorted keys, Python's default separators): output folder, method, path, load key,
seed, gust level, controller parameters, perturbation and tag. The encodings are sorted and joined with "\n", and the SHA-256 is taken
over the UTF-8 bytes. This is independent of line endings and of the platform.

## K3. Configurations: frozen now from the specialised benchmark

**Settings.** `Plots/envelope/specialised_tuning.json`. Two line-ending-independent hashes are recorded:
- SHA-256 of the file content with LF line endings: `9518502da6830ac96b82f3b4d7fba42d4745e26b70f370d671f36c9c63a80071`. This equals
  the committed git blob.
- SHA-256 of the canonical JSON (`json.dumps(obj, sort_keys=True, separators=(",", ":"))`):
  `8720b75ed7950bee939d1e7eb61c19f333bc6b77d77d88e5f2513271d998b431`.
- The value 5da6e34... given in earlier text was the Windows CRLF working-tree copy, the same content. It is superseded.
- They come from equal-budget tuning (40 candidates x 60 missions, seeds 340-349, x2.5; protocol 9bd6d5d, written before any tuning
  flight).
- They are used exactly as listed, with no further tuning:

| Competitor | Setting (complete system) |
|---|---|
| NMPC + DOB | w_pos 12.6187, w_acc 0.5993, k_dob 5.2537, arm zeta 1.2118 |
| INDI | fc 5.5965 Hz, arm zeta 0.9927, carrying cap 0.3002 g |
| L1 | a 3.2382, w_c 38.4831, arm zeta 0.7576, carrying cap 0.4148 g |
| Neural-Fly (trained model unchanged) | q 2.1932, k_s 0.3322, r 0.941, lambda 0.0088, arm zeta 1.016, carrying cap 0.3656 g |
| PID + I | k_i 0.2209, a_max 3.273, arm zeta 1.2054, carrying cap 0.5834 g |

Full-precision values are in the JSON.

**Complete system (A).** The setting plus `BASE_PERT` (wind-aware heading, heading integral 0.5), with the tuned cap where the cap
acts.

**Shared component (B).** The same plus V4's full `prior03_w` handling, not separately tuned.

**All configurations.** Same hardware model, sensors, estimated state (no privileged truth), simulator, interpreter and failure rule.
Geometric control has no transport implementation and is not included.

**Primary comparators.** Fixed now, before any fresh seed. They are never replaced by another competitor after results are seen.
- **(A) L1 (tuned):** the strongest deployed competitor on development.
- **(B) NMPC + DOB (tuned) + `prior03_w`:** the strongest shared-component competitor on development.

## K4. Missions

**Primary set** (all four claims):
- 20 cells (gust levels x1.5, x2, x2.5, x3 x masses 0.20, 0.25, 0.30, 0.35, 0.40 kg, centred parcel) x 40 seeds x 2 paths = **1600
  matched missions**.
- V4 and the two primary comparators fly all 1600.
- The other eight configurations fly replicates 0-19 of every cell: 800 matched missions, a balanced half of the grid, paired with
  V4.

**Gust model and physical units.** OU wind, tau 1.5 s, per-axis SD k(1, 1, 0.3) m/s, measured horizontal RMS 1.38 m/s per level unit:

| Gust level | Horizontal RMS | Drag (% of weight, 0.3 kg system) |
|---|---|---|
| x1.5 | 2.1 m/s | 7 % |
| x2 | 2.8 m/s | 9 % |
| x2.5 | 3.4 m/s | 12 % |
| x3 | 4.1 m/s | 14 % |

**S-x1 (lower end of the envelope; all 11 configurations).**
- Gust level x1 (1.4 m/s, 4 %), all five masses, both paths.
- The seeds are those of the x1.5 cell's replicates 0-19: each S-x1 mission is the matching x1.5 primary mission flown at x1.
- 200 missions per configuration.
- No advantage is expected at x1, and none is claimed.

**S-dist (disturbances, as development Stage M2; V4 and the two primary comparators).**
- Gust level x2, 0.2 / 0.3 / 0.4 kg, both paths, under four conditions:
  - payload 4 cm off-centre;
  - steady 3 m/s headwind;
  - persistent 0.10 N m torque;
  - combined.
- Each condition uses its own 10 seeds of that mass's x2 cell (10 x condition index + replicate). So each S-dist mission is the
  matching x2 primary mission with the disturbance added.
- 240 missions per configuration.

**Budget.**

| Set | Flights |
|---|---|
| Primary: 3 x 1600 + 8 x 800 | 11200 |
| S-x1: 11 x 200 | 2200 |
| S-dist: 3 x 240 | 720 |
| **Total** | **14120** |

- It is within the approved budget of about 14,800.
- The time is about 5-7 h on 12 workers, extrapolated from the development benchmark's speed.

## K5. Metrics and analysis unit

**Analysis unit.** The matched mission (seed x path).
- **Cluster:** the seed, i.e. its two paths. The primary set has 800 clusters of 2 matched missions. S-x1 and S-dist missions join the
  cluster of the primary seed they reuse.

**Cluster-aware inference (R2).** Every primary decision respects the clusters:
- **Paired binary outcomes** (delivery; C2's better / worse): the clustered McNemar test of Durkalski, Palesch, Lipsitz & Rust (2003,
  *Stat Med* 22:2417).
  - d_k = (first-only - second-only) count in cluster k;
  - Z = sum_k d_k / sqrt(sum_k d_k^2);
  - one-sided normal p. With 800 clusters the normal approximation is accurate.
- **Every CI:** a percentile bootstrap that resamples whole seed clusters, 2000 resamples.
- **Tracking (C1):** a Wilcoxon signed-rank test on the per-cluster mean paired RMSE differences. Clusters are independent, so this
  test is valid.
- **Supplementary only:** the ordinary exact McNemar p, the mission-level Wilcoxon and sign tests, and the mission-level bootstrap CI.
  They are never the primary evidence.
- **Scope of HK-A, HK-B, S1, C and the K9 families:** the **primary set only**. S-x1 and S-dist are reported separately.

**Frozen code.** `addk_analysis.py` implements these rules, and its development dry run reproduces the committed counts (K10).

**Delivered.** `score.delivered(L, floor_t, blew_up, dist=1.0)`. A mission is delivered when it:
- completes;
- never goes more than 1 m from the path;
- never has payload acceleration above 0.5 g for 50 ms.

This is a surrogate for retention, because there is no grasp contact model.

**Other definitions:**
- **Completed:** no failure under `score.fail_time` (dist 1 m).
- **Threshold exceeded:** completed but not delivered.
- **Tracking RMSE:** position error for t >= 2 s, in cm.

**Validity gates before any result is read.** If any gate fails, the analysis stops until a timestamped amendment explains it. The
gates:
- every job file exists;
- every V4 file passes the manifest;
- paired true-wind logs are identical within every matched mission;
- two randomly chosen flights re-fly bit-identically.

## K6. Claims: four separate hypotheses, never combined into one superiority claim

### (A) Complete system and (B) shared component (primary family)

- **HK-A:** over the 1600 primary missions, V4 delivers more than L1 (tuned).
- **HK-B:** over the same missions, V4 delivers more than NMPC + DOB (tuned) + `prior03_w`.

**Test (family F1).** One-sided clustered McNemar (K5), with Holm over HK-A and HK-B at family-wise alpha 0.05.

**Claim rule.** A claim is made only if **both** hold:
- the Holm-adjusted clustered p < 0.05;
- the seed-cluster bootstrap 95 % CI of V4 - competitor has a lower bound > 0. Because of this requirement, each claim is in effect
  made at one-sided level 0.025 or below.

**Supplementary:** the exact McNemar p and the mission-level CI are reported next to each result.

**Wording:**
- **Meaningful:** a supported claim whose point difference is also >= 5 pp.
- **Reverse:** if a CI upper bound is < 0, the result is reported as the competitor outperforming V4.
- **HK-A without HK-B:** reported as "V4 beats deployed L1, but its advantage over NMPC is not shown once NMPC has V4's mass
  handling". That would attribute the advantage to the mission layer.

**Secondary family S1.** V4 vs each of the other eight configurations, on the 800 matched missions they fly (400 clusters).
One-sided clustered McNemar plus the cluster CI, under the same claim rule, with Holm over the eight. The eight are:
- complete system: NMPC + DOB, INDI, Neural-Fly, PID + I;
- shared component: INDI, L1, Neural-Fly, PID + I.

**Reported without a family-wise claim:**
- V4 vs the two primary comparators per gust level and per mass;
- S-x1;
- S-dist (per condition and pooled);
- path end, rotor saturation, energy and duration.

### (C) Tracking: lower error without losing completion or payload protection

Compared against each primary comparator, on the 1600 primary missions. Holm over the two comparators within each test.

- **C1 (primary for C):** RMSE on jointly completed missions, paired.
  - Test: one-sided Wilcoxon signed-rank on the per-cluster mean paired differences (competitor - V4), for V4 lower.
  - Estimate: the median paired difference over missions, with a seed-cluster bootstrap 95 % CI.
  - The mission-level Wilcoxon is supplementary.
- **C2 (accounts for unsuccessful missions and selection bias):** a rank-based paired comparison over all missions.
  - A mission that does not complete gets RMSE = +inf, i.e. it is ranked worst. If both fail, the pair is a tie (0).
  - Test: one-sided clustered sign test (the K5 statistic on the better / worse indicators): does V4 have the lower RMSE in more
    matched missions? The exact sign test is supplementary.
  - Also reported (descriptive): RMSE up to the failure time over all missions, and failure-inclusive medians. These use the methods
    of `specialised_rmse.md`.
  - **Why C2 is needed:** C1 alone conditions on joint completion. It can be biased by which missions each controller completes, and
    V4 completes more.
- **C3 (non-inferiority, margin 5 pp):**
  - completion: the lower 95 % bound of V4 - competitor completion rate is > -5 pp;
  - payload protection: the upper 95 % bound of V4 - competitor threshold-exceedance rate (over all missions) is < +5 pp.
  - Both use seed-cluster bootstrap CIs.
  - **Engineering justification of the 5 pp margin:**
    1. It equals K's own threshold for a *meaningful* delivery difference. A completion or exceedance loss smaller than the smallest
       difference we would call meaningful is, by the protocol's own standard, not a practical sacrifice.
    2. It is less than half of V4's development advantage over the complete-system comparator (+12 pp). A loss within the margin
       could therefore not erase the transport advantage that C is meant to accompany.
    3. It is one extra non-completed or threshold-exceeding mission in 20. That is small next to the observed spread between tuned
       controllers on development (completion 154-178 of 200, exceedances 36-38).
    4. It is testable: at 800 clusters the standard error of a completion or exceedance difference is about 1-2 pp (K7), so a true
       difference of 0 passes the gate with high probability. A smaller margin would make C3 a coin toss at zero difference.
  - The margin was fixed before any K flight, and it does not change.
- **Claim (C) per comparator:** "V4 achieves lower tracking error without losing completion or payload protection" holds only if C1
  is supported (Holm-adjusted cluster Wilcoxon p < 0.05 and CI lower bound > 0), C2's Holm-adjusted clustered sign p < 0.05, and both
  C3 checks pass.
- **Development reference.**

  | Comparator | Completion, V4 vs competitor (of 200) | Exceedances, V4 vs competitor |
  |---|---|---|
  | L1 (tuned) | 178 vs 154 | 36 vs 36 |
  | NMPC + DOB (tuned) + `prior03_w` | 178 vs 166 | 36 vs 38 |

### (D) Operating envelope

**Data.** For each configuration: the primary set plus S-x1. The tested range is therefore x1 to x3, i.e. 1.38-4.14 m/s horizontal
RMS. For the eight secondary configurations it is their 800 missions plus S-x1.

**Model.** The `envelope_final.py` rule:
- a logistic regression of delivered (0/1) on horizontal RMS wind speed (m/s), fitted per configuration pooled over 0.20-0.40 kg, and
  per mass;
- thresholds w_p = (logit(p) - b0) / b1 for p = 0.90 and 0.95;
- 95 % CIs from a seed-cluster bootstrap with 2000 resamples. Clustering on the seed also covers S-x1's link to the x1.5 missions.

**No extrapolation.** An estimate outside 1.38-4.14 m/s is reported only as "below the tested range" or "above the tested range". A
CI bound beyond the range is reported as that range limit and flagged.

**Per-mass uncertainty.** Thresholds and CIs are reported per mass (320 primary + 40 S-x1 missions per mass for V4).

**Estimation objective (R2), not a pass/fail claim.**
- **Why:** the user asked that the development threshold falling inside K's CI not count as proof of replication. No practically
  justified agreement margin was defined, so D is characterised, not tested.
- **K's own estimates:** w90 and w95, pooled and per mass, each with a seed-cluster 95 % CI.
- **Development values** (V4 pooled 0.20-0.40 kg, `envelope_final.assemble`): w90 = 2.61 m/s [2.29, 2.96], w95 = 2.16 m/s [1.76, 2.57].
  The analysis recomputes them (dry run: identical).
- **The difference K - development**, with a 95 % CI from independent bootstraps of the two data sets.
  - It is stated that the two fits use different wind supports: development covers calm to x3, K covers x1 to x3.
  - It is not computed where either estimate lies outside its tested range.
- **Observed delivery rates** per (gust level x mass) cell, with Wilson 95 % CIs, for V4, V4-G and the two primary comparators. They are
  labelled as direct observations, distinct from the fitted thresholds.
- **No word "replicated"** is used for D. The report states the estimates and their difference.

**No trend claim.** No claim is made that V4's advantage grows with wind. Development had ties at x2.5 (NMPC) and x3 (L1 +
`prior03_w`). V4 - competitor is reported per gust level with its CI, and nothing more.

## K7. Power and sample size, revision R2: the final cluster-aware claim rules (`addendum_K_power.md`, `Code/paper/addk_power.py`)

**Inputs:**
- the paired development outcomes of the specialised benchmark (seeds 350-354; 200 matched missions per configuration, the K grid);
- the heading-replication counts, for K9.

**Simulation (every rule exactly as registered):**
- each simulated K seed cluster (line + zigzag) is one development seed cluster, drawn with replacement **jointly for all
  configurations**. This keeps the within-seed dependence, the paired discordance of each comparison, and the correlation between
  comparisons that share V4;
- test: clustered McNemar; Holm over the family; claim also requires the seed-cluster bootstrap 95 % lower bound > 0;
- 2000 simulated studies x 1000 bootstrap resamples (S1: 1000 x 1000; C: 400 x 400);
- **half effect:** each V4-only win becomes a tie with probability (p10 - p01) / (2 p10), separately per comparison.

**Assumed paired discordance (development):**

| Comparison | p10 | p01 | Effect | Half effect |
|---|---|---|---|---|
| HK-A: V4 vs L1 (tuned) | 17.5 % | 5.5 % | +12.0 pp | +6.0 pp |
| HK-B: V4 vs NMPC + DOB (tuned) + `prior03_w` | 16.5 % | 9.5 % | +7.0 pp | +3.5 pp |

**Power of the complete claim rules:**

| Family / claim | Clusters | Development effect | Half the development effect |
|---|---|---|---|
| F1: HK-A claimed (Holm over 2, CI rule) | 800 | 1.00 | 1.00 |
| F1: HK-B claimed | 800 | 1.00 | **0.87** |
| F1: both claimed | 800 | 1.00 | 0.87 |
| S1: all eight claimed (Holm over 8) | 400 each | 1.00 | 0.80 (weakest: L1 + `prior03_w`, 0.80) |
| Claim C vs L1 / vs NMPC + `prior03_w` (C1 + C2 + both C3 gates) | 800 | 0.99 / 1.00 | not defined for RMSE |
| C3 gates if the true difference is exactly 0 (completion / exceedance; SE about 1.0-1.2 pp) | 800 | vs L1 1.00 / 0.99; vs NMPC 1.00 / 0.98 | - |
| F2: HK-G0 (V4-G vs V4), replication effect +6.0 pp | 800 | 1.00 (paths independent) / 1.00 (fully dependent) | 1.00 / 0.99 |
| F2: HK-G0 at the much weaker first-test effect (+3.3 pp) | 800 | 0.97 / 0.79 | 0.56 / 0.28 |
| K9.5 gates vs V4 at a true difference of 0 (completion / exceedance) | 800 | 1.00 / 0.98 (independent); 0.96 / 0.83 (fully dependent) | - |
| F3: V4-G vs L1 / vs NMPC, under no added benefit (= F1) | 800 | 1.00 / 1.00 | 1.00 / 0.87 |

**Required vs chosen sample size:**
- HK-B drives it. The cluster-aware rule keeps 80 % power at half the development effect (0.87).
- **90 % power at half the HK-B effect is not reached** within the approved budget. This is stated, not compensated.
- **Meaningful (>= 5 pp)** cannot be reached for HK-B if its true effect is only half (3.5 pp).
- For F3, power under *no added benefit* is the conservative reference. No additive gain from heading recovery is assumed.
- HK-G0 is not powered if the true effect is as weak as half the first test's.

**Supplementary:** the ordinary exact-McNemar power (R1 values, independent missions) is listed in `addendum_K_power.md`. It agrees
with the cluster-aware values at the development effect (1.00) and is 0.83 at half for HK-B.

**Remaining clustering:** only the 2-path seed cluster (K2). It is modelled in every simulation above.

**Fixed now:**
- The sample size is never increased, and no seed is added.
- No hypothesis, comparator, margin or criterion is changed after any evaluation result is seen.
- There is no early stopping.

## K8. Failure criteria and reporting

**Not supported or contradicted:**
- HK-A or HK-B is **not supported** if its Holm-adjusted p >= 0.05 or its CI lower bound is <= 0.
- It is **contradicted** if the CI upper bound is < 0.

**Claim C** fails if any of its conditions fails. The failing condition is named.

**D** is an estimation objective (K6 D). It has no pass / fail verdict; the estimates, their CIs and the K - development difference
are reported.

**Reporting.**
- Every flight is reported.
- A harness exception (not a failed mission) is re-run once, bit-identically. If it fails again, it is archived and counted as not
  delivered.
- Nothing is deleted.
- **Always kept in the K report:**
  - the unfavourable conditions (S-x1, ties per level or mass, the development ties at x2.5 and x3, 0.20-0.25 kg);
  - AdaptiveQuadBench (6th of 9);
  - the full original payload-range benchmark, Addendum J, reported separately.

**What K cannot claim:**
- anything outside 0.20-0.40 kg or outside x1-x3 gusts;
- superiority in calm air or at x1;
- a growing advantage with wind;
- retention under real grasp contact;
- anything about hardware.

## K9. V4-G: canonical V4 with gradual heading recovery (implementation wh_gov, 60 deg), the one approved candidate

**Name.** In reports this configuration is called **V4-G**, meaning V4 with gradual heading recovery.
- The implementation keeps its name, `wh_gov`, and its code is unchanged.
- It is a separate, independently reproducible configuration and is **never merged into canonical V4**.
- HK-A, HK-B, C, D and S1 always use canonical frozen V4 (K1), whatever K9 shows.

**Eligibility.** The independent development replication passed every pre-registered criterion
(`Plots/medium_payload/heading_replication_results.md`; protocol b6a448a; seeds 360-399 + 1100-1119; scored Nov 30):
- primary (0.2-0.4 kg, gusts x2): +6.04 pp, one-sided 95 % bound +4.44 pp;
- G1 (heavy parcels): +6.25 pp [+3.45, +9.26];
- G2 (overall): +6.02 pp;
- G3 (no harm) and G4 (mechanism) held.

**The first heading-recovery test stays recorded as failing:** 271 vs 259, bootstrap lower bound -0.9 pp, criterion A1 not met. Its
verdict is not changed retrospectively.

**Never tested in development:** x1.5 and x2.5 gusts, and 0.25 / 0.35 kg parcels. K determines whether the benefit generalises.

### K9.1 Frozen definition

V4-G is canonical V4 with one change, to the wind-aware heading reference (`harness._wind_heading`).

**Unchanged from V4:**
- the 1 s low-pass of the observer's horizontal force;
- the 6 %-of-weight threshold;
- the CoM-offset correction;
- the 45 deg/s rate limit;
- the return to heading 0 below the threshold.

**One addition.** After the wind-aware target is computed, it is clipped to within ±60 deg of the current estimated heading:
`target = wrap(psi + clip(wrap(target - psi), -60 deg, +60 deg))`. The rate limit then applies as before.
- **Inputs:** the controller's own estimated attitude and observer force only.
- **Code:** `v4i_hooks._attach_wind_heading(..., governor=radians(60))`, an exact replica of `harness._wind_heading` with the governor
  option. It is selected by the default-off pert key `v4i: {wind_heading_r: {governor_deg: 60.0}}`, which replaces `wind_heading`.
- **Frozen:** governor 60 deg, tau 1.0 s, threshold 0.06, rate 45 deg/s, hold off, hysteresis 1.0.
- **Not allowed:** tuning the limit, or adding any other heading mechanism.

### K9.2 Manifest, exact difference and sanity check (passed)

**Manifests:**
- V4-G: `Plots/benchmark/V4G_manifest.json` (SHA-256, LF, recorded in `V4G_manifest_diff.md` and in
  `final_preregistration_verification.md`; written by `Code/paper/v4g_manifest.py`);
- canonical V4: `addendum_J_v4_manifest.json` (b3b18fad…).

**Difference of the runtime settings:**

```diff
-  "wind_heading": true
+  "v4i": {"wind_heading_r": {"governor_deg": 60.0}}
   every other setting, the commit (a5c377d), config.json settings['ours'] and the interpreter: unchanged
```

**Job checks:** every one of the 1600 K9 jobs passes `v4i_manifest.verify` (after the logging-only key `v4p_log` is set aside). Each
differs from its canonical-V4 core job **only** by these two lines.

**Sanity flights (approved and flown Nov 30, development seeds only; `Plots/envelope/addendum_K9_sanity.json`). All four are
bit-identical:**
1. Governor off vs the stored canonical-V4 flight, seed 350, line x2 0.3 kg: identical.
2. Governor off vs the stored canonical-V4 flight, seed 350, zigzag x3 0.4 kg: identical.
3. 60 deg governor vs the archived replication flight `ours_whgov_nominal_w2_line_0.3kg_seed360`: identical.
4. 60 deg governor vs the archived replication flight `ours_whgov_nominal_w2_zigzag_0.4kg_seed361`: identical.

Checks 3-4 confirm that the ported hook reproduces the candidate exactly as validated in development. The committed criterion was met,
so K9 is not withdrawn.

### K9.3 Hypotheses and families (each family separate from F1, S1, C and D)

**Pairing.** Every V4-G job is the canonical-V4 primary job of the same matched mission with only the K9.2 difference. Runner gate G3
requires the logged wind to be identical. V4-G is compared with the competitors on **their existing K flights**, so no competitor
flight is added. The test, CI and claim rule are those of K5 and K6 (clustered McNemar, seed-cluster CI, CI lower bound > 0 required).

| Family | Hypotheses (V4-G minus comparator, delivery, primary set) | Matched missions | Correction | Claim |
|---|---|---|---|---|
| **F2** | **HK-G0:** V4-G delivers more than canonical V4 | 1600 (800 clusters) | own family, alpha 0.05 | p < 0.05 and CI lower > 0 |
| **F3** | **HK-G1:** V4-G > L1 (tuned) (complete system); **HK-G2:** V4-G > NMPC + DOB (tuned) + `prior03_w` (shared component) | 1600 each | Holm over 2, alpha 0.05 | Holm p < 0.05 and CI lower > 0 |
| **F4** | V4-G > each of the other eight configurations (as in S1) | 800 each (400 clusters) | Holm over 8, alpha 0.05 | Holm p < 0.05 and CI lower > 0 |

- **No additivity is assumed.** F3 and F4 measure V4-G's own paired advantage. Nothing infers it from "V4's advantage + the
  heading gain".
- **"Meaningful" (>= 5 pp):** reported, not required.
- **Reported descriptively:** V4-G vs canonical V4 per gust level and per mass, and V4-G's tracking against the two primary
  comparators.

**Wording:**
- HK-G0 supported: "V4-G improves canonical V4 on fresh seeds".
- HK-G0 not supported: "the development improvement was not confirmed".
- The development-vs-independent discrepancy is reported either way.

### K9.4 Regression report (always reported in full, whatever HK-G0 shows)

V4-G minus canonical V4, on the 1600 primary missions, with seed-cluster 95 % CIs:

| Outcome | Flagged as a regression if |
|---|---|
| Completion (pp) | the CI upper bound is < 0 (significant loss), **or** the lower bound is <= -5 pp (non-inferiority not shown) |
| Threshold exceedances (pp, all missions) | the CI lower bound is > 0 (significant increase), **or** the upper bound is >= +5 pp (non-inferiority not shown) |
| Tracking RMSE, jointly completed (median paired, cm) | the CI lower bound is > 0 |
| Delivery per gust level and per mass | the CI upper bound is < 0 (descriptive, unadjusted) |

- Path end, energy and duration are reported too.
- Heading-loss episodes and time beyond 60 deg are **not** measurable in K: the frozen core logs do not carry the heading instrumentation.
  They remain development evidence (`heading_replication_results.md`) and are labelled so. They are not inferred.

### K9.5 Recommendation rule (fixed now)

**V4-G passes independent validation** iff:
- HK-G0 is supported; **and**
- both non-inferiority gates against canonical V4 hold: completion lower bound > -5 pp, and exceedance upper bound < +5 pp.

**Then:** V4-G is recommended as the improved V4 configuration for medium-payload transport. Any flagged tracking or stratum regression
is reported next to the recommendation.

**Otherwise:** canonical V4 is retained, and the development-vs-independent discrepancy is reported.

**In both cases:** neither controller is modified in response to K results.

### K9.6 Power (`addendum_K_power.md`, R2)

The power of F2 and F3 under the final claim rule is in K7.

### K9.7 Extra flight cost (approved separately from the 14,120-flight core)

| Item | Flights |
|---|---|
| V4-G on the K-B primary set (job list SHA-256 `e652f00c...`, `addk_run.py --launch --whgov`) | **1600** |
| Replica sanity flights (development; done) | 4 (2 committed + 2 enabled-behaviour re-flies) |

- **Time:** about 40 min at 12 workers.
- **Not flown for V4-G:** S-x1, S-dist and the competitor sets, which are reused.
- **Scheduling:** after the core, through `run_jobs` under the balanced profile. Its gates (G1-G4) are checked separately.

## K10. Simulator, hardware and execution

**Simulator.** MuJoCo 3.16.0 under `C:\Users\Yami\.venvs\aerial-contact\Scripts\python.exe`, with Python 3.14.6, numpy 2.5.4,
scipy 1.18.1 and casadi 3.8.2.
- It reproduces stored development flights bit for bit.
- It is used for every K flight of every controller. MuJoCo 3.3.5 is not used.

**Vehicle.** Simulated only, no physical hardware. Every controller has the same aerial manipulator model, sensors, estimation delay,
500 Hz control and failure rule.

**Execution: frozen code** (committed before registration; executed at the registration commit).

**Runner: `Code/paper/addk_run.py`.** It flies nothing without `--launch`. Before any flight it aborts unless all of these hold:
- the interpreter is the aerial-contact venv with MuJoCo 3.16.0;
- the compute profile is `balanced`;
- the rebuilt job list hashes to the registered SHA-256 (core 13f8694f..., or K9 e652f00c...);
- every V4 job passes `canonical_ok`, and every K9 job passes `v4i_manifest.verify`.

Flights go only through `harness.run_jobs`, into `Capstone_local_files/paper/addk/`.

**Validity gates (K5).** After the run, the runner checks them and writes `Plots/envelope/addendum_K_gates.json`:
- **G1:** every file exists and is readable;
- **G2:** every V4 file is canonical, and every K9 file carries the frozen hook;
- **G3:** the logged true wind is identical across the configurations of every matched mission, and K9 vs canonical V4;
- **G4:** two flights, drawn with a fixed generator (seed 20261204), re-fly bit-identically into memory, without touching the archive.

A harness exception is re-run by calling the runner again: `run_jobs` flies only missing files.

**Analysis: `Code/paper/addk_analysis.py`.**
- It implements K5-K9 (R2): F1 (HK-A / HK-B) with the clustered test, Holm and the claim rule; S1; C1 / C2 / C3; D as estimation
  (thresholds, K - development difference, observed cell rates); per-level and per-mass tables; S-x1; S-dist; K9 families F2 / F3 /
  F4, the regression report and the K9.5 rule. Supplementary statistics (exact McNemar, mission-level CIs) are printed next to each
  result.
- It refuses to read K results unless every gate passed.
- **Development dry run:** `--dev-dry-run`, run on the specialised benchmark's development flights (seeds 350-354), output
  `Plots/envelope/addendum_K_analysis_DEV_DRYRUN.md`. It reproduces the committed development benchmark's counts and tests. It is
  labelled as not a K result.

**Compute.** Balanced profile, shared CPU budget, `run_jobs` only. J runs after K is registered, one after the other.

**Approval.** K is launched only on the user's explicit approval of the registered text.

<!-- Cups_Y1106 -->
