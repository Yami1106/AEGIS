# DRAFT Addendum K: fresh-seed confirmation of frozen V4 for 0.2-0.4 kg transport in strong gusts

**Status: DRAFT. Not registered. Not executed.**
- It becomes binding only when the user approves it and it is copied into `Code/paper/PREREGISTRATION.md` (branch
  `paper-validation`) with a timestamp, before any flight on its seeds.
- No seed named here has been flown. A disk and code search on Nov 30 found no file or reference for seeds 24000-25999.
- Every [DECISION] item is open for the user; a recommendation is given for each.

**Supersedes** `envelope_fresh_seed_prereg_DRAFT.md`. That earlier draft used the competitors' frozen settings; this one uses the
application-tuned settings from the specialised benchmark.

## K0. Disclosure and relation to Addendum J

**Selection disclosure.** The application was chosen *after* seeing development results. That application is parcels of
0.20-0.40 kg, in gusts with horizontal RMS 2.1-4.1 m/s (gust levels x1.5-x3).
- V4 was 6th of 9 on AdaptiveQuadBench. It showed no advantage in calm air or at x1, and tied at 0.2 kg in several development
  comparisons.
- The range was picked where development showed an advantage: the envelope study M1 / M2 / E3 (seeds 330-334) and the specialised
  benchmark (seeds 340-354).
- Development seeds were reused across many selections. Development effects are therefore expected to be optimistic, and the sample
  size below allows for half the development effect.

**Separate from Addendum J.**
- Addendum J (registered on `paper-validation`, commit 75d167f) tests V4 across the full payload range on seeds 1600-1639,
  AdaptiveQuadBench seed 2026 and grasp seeds 4000-4009.
- K shares no seed, mission set, hypothesis or multiplicity family with J.
- Under J6, J's test flights are launched only after K is registered. J's results are never used to tune, select or change anything
  in K.
- If both are run, they are reported separately. Neither result is pooled into the other.

## K1. The controller under test: canonical frozen V4 (identical to Addendum J, section J1)

- **Definition:** `ours` (`harness._ours`, class `ArmDampEnv`) + `config.json` settings['ours'] (k_obs 2.8827, wn_gust 8.8835,
  gust_full 0.0324, arm zeta 0.8007) + `experiments.V4_PERT` + handling `prior03_w`.
- **The `V4_PERT` part:**
  - wind-aware heading (tau 1 s, threshold 6 % of weight, 45 deg/s);
  - heading integral (t_i 0.5 s, |I| <= 0.5 rad s);
  - 0.40 g horizontal acceleration cap, only while carrying;
  - att_wn 8.8835 and cmd_tau 0;
  - position integral (k_i 4, |a_I| <= 0.30 g, e_max 0.5 m).
- **`prior03_w`:** a 0.3 kg prior from 5.0 to 5.6 s, then the joint-torque weighing at 10 Hz. The carrying wrist moves to +0.6 rad
  (a cosine move over 0.35 s from 5.6 s).
- **Arm damping:** zeta 0.8007 on the shoulder, elbow and wrist. The arm-yaw servo keeps D = 0.15.
- **Code:** frozen at commit a5c377de71d827a7b529168e3c6be208de02d012. No V4 change from any experimental branch is part of the
  primary test, including:
  - gradual heading recovery (see K9);
  - the bounded posture profile (closed);
  - momentum or anti-windup variants (closed);
  - the AdaptiveQuadBench allocator.
- **Manifest:** `Plots/benchmark/addendum_J_v4_manifest.json` on `paper-validation` (SHA-256
  b3b18fad30e97e09e28d764969399edccd6b934e2bc5b72f8d1140e8a89176cb). The copy used by the development studies
  (`Plots/v4_internal/v4_manifest.json`) parses to identical JSON; only its line endings differ. Every V4 job is verified against the
  manifest before launch, and every V4 result file again at scoring (`envelope_dev.canonical_ok`).

## K2. Competitors: fixed now from the specialised benchmark, before any fresh seed

**Source.** `Plots/envelope/specialised_tuning.json` (SHA-256 5da6e34df1c7f446bcc290b98a567c4ba5b0b7ca7fb3a2fa33568db66cf60b8f;
branch `experimental/v4-medium-envelope`, commit 715d0ca).
- **Tuning:** the protocol `specialised_benchmark_protocol.md` (commit 9bd6d5d, written before any tuning flight). Each competitor got
  V4's own budget: 40 candidates x 60 missions on seeds 340-349, at gusts x2.5, with 0.2 / 0.3 / 0.4 kg.
- **Selection:** most deliveries, then lower median RMSE, then lower index.
- **No further tuning.** Each setting is used exactly as listed:

| Competitor | Tuned setting (complete system) |
|---|---|
| NMPC + DOB | w_pos 12.6187, w_acc 0.5993, k_dob 5.2537, arm zeta 1.2118 (candidate 3) |
| INDI | fc 5.5965 Hz, arm zeta 0.9927, carrying cap 0.3002 g (candidate 4) |
| L1 | a 3.2382, w_c 38.4831, arm zeta 0.7576, carrying cap 0.4148 g (candidate 33) |
| Neural-Fly (trained model unchanged) | q 2.1932, k_s 0.3322, r 0.941, lambda 0.0088, arm zeta 1.016, carrying cap 0.3656 g (candidate 16) |
| PID + I | k_i 0.2209, a_max 3.273, arm zeta 1.2054, carrying cap 0.5834 g (candidate 32) |

Full-precision values are in the JSON.

**Complete system (configuration A).**
- The competitor's tuned setting plus `experiments.BASE_PERT`: wind-aware heading and heading integral 0.5.
- BASE_PERT's 0.25 g cap is replaced by the tuned cap where the cap acts. It does not act on the NMPC's own position loop.

**Shared component (configuration B).**
- The same plus V4's full `prior03_w` handling: the 0.3 kg prior, the weighing and the 0.6 rad carrying wrist.
- Not separately tuned.

**Configurations.** V4 + 5 x A + 5 x B = 11.
- Every controller has the same hardware, sensors, estimated state (no privileged true state), simulator, interpreter and failure rule.
- Geometric control has no transport-mission implementation in the harness and is not included (stated, not hidden).

**Primary comparators.** Fixed now: the strongest tuned competitor of each family on the development benchmark, by deliveries.
- **(A) L1 (tuned):** 118 of 200, vs V4 142.
- **(B) NMPC + DOB (tuned) + `prior03_w`:** 128 of 200, vs V4 142.
- They stay the primary comparators whatever happens on the fresh seeds. The development runner-up of family A, NMPC + DOB (tuned) with
  114 of 200, is in the secondary family.

## K3. Primary hypothesis and primary metric

**Primary metric: delivered.** `score.delivered(L, floor_t, blew_up, dist=1.0)`. A mission is delivered when it:
- completes;
- never goes more than 1 m from the path;
- never has payload acceleration above 0.5 g for 50 ms.

The acceleration threshold stands in for retention, because the simulator has no grasp contact model. A mission that completes but
crosses it is reported as "payload acceleration threshold exceeded".

**Hypotheses:**

| | Hypothesis | Test |
|---|---|---|
| **HK1 (primary)** | Over the primary mission set (K4), V4 delivers more missions than NMPC + DOB (tuned) + `prior03_w` (shared component) | Exact one-sided McNemar on paired missions |
| **HK2 (primary)** | Over the same set, V4 delivers more missions than L1 (tuned) (complete system) | As HK1 |

**Multiplicity.** Holm over HK1 and HK2, family-wise alpha 0.05.

**Claim rule.** Superiority over a comparator is claimed only if **both** of these hold:
- its Holm-adjusted McNemar p < 0.05;
- the cluster-bootstrap 95 % CI of the delivery difference has a lower bound > 0. The cluster is the flight seed (K7), or the mission
  under design K-B.

**Why the cluster CI is required.** McNemar treats missions as independent. In development, missions sharing a flight seed share one
wind realisation, so there were 30 clusters, not 200 units.
- With the cluster CI, the development shared-component comparison was +7.0 pp [-5.3, +19.3], although McNemar gave one-sided
  p 0.035.
- So McNemar alone would overstate the evidence.

**Meaningful.** A supported claim is called meaningful if the point difference is also >= 5 percentage points. Addendum J (HJ1) uses
the same rule.

**Reverse result.** If a comparator's 95 % CI upper bound is < 0, the result is reported as that comparator outperforming V4.

## K4. Missions: payload, wind and disturbance distributions

**Primary mission set** (the specialised benchmark's grid, a full factorial):

| Factor | Levels |
|---|---|
| Seeds | **24000-24039** under design K-A, or 24000-24799 under design K-B (one seed per path-free cell and replicate) [DECISION; see K6] |
| Paths | line; zigzag |
| Parcel mass (centred) | 0.20, 0.25, 0.30, 0.35, 0.40 kg |
| Gusts | x1.5, x2, x2.5, x3 |

- **Gust model:** OU wind, tau 1.5 s, per-axis SD k(1, 1, 0.3) m/s.
- **Gust levels in physical units:**

| Gust level | Horizontal RMS (logged wind) | Drag on a 0.3 kg system (% of weight) |
|---|---|---|
| x1.5 | 2.1 m/s | 7 % |
| x2 | 2.8 m/s | 9 % |
| x2.5 | 3.4 m/s | 12 % |
| x3 | 4.1 m/s | 14 % |

- **Wind realisations per mass:** the flight seed uses the load keys 0.2 / 0.2 / 0.3 / 0.4 / 0.4 kg for the five masses. So 0.25 kg
  shares its wind realisation with 0.2 kg, and 0.35 kg with 0.4 kg (as in development; disclosed).
- **Size:** 40 x 2 x 5 x 4 = **1600 missions per configuration**.

**Secondary sets** (reported in full; not part of the primary family):
- **S-x1 (lower end of the envelope).** Gusts x1 (1.4 m/s, 4 %) on the same paths and masses. Seeds 24000-24019 under K-A, or
  24800-24999 under K-B (seed = 24800 + 40 x mass index + replicate, replicates 0-19). 200 missions per configuration, all 11
  configurations. No V4 advantage is expected here, and the claim does not cover x1.
- **S-dist (disturbances, as development Stage M2).** Gusts x2. Seeds 24000-24019 under K-A, or 25000-25019 under K-B. 2 paths x
  0.2 / 0.3 / 0.4 kg, under four conditions:
  - payload 4 cm off-centre;
  - steady 3 m/s headwind (external force);
  - persistent external torque 0.10 N m;
  - all combined.

  That is 480 missions per configuration, for V4 and the two primary comparators.

## K5. Comparisons: complete system vs shared component

They are kept apart in every table and test.
- **Complete system (A).** Each controller with its own mission layer. Tests whether V4, as a whole method, beats the competitor as
  it would be deployed.
- **Shared component (B).** Each competitor given V4's mass-handling layer `prior03_w`. Tests whether V4's advantage remains when the
  competitor has the same mass handling. Development showed this is the harder comparison (+7.0 pp vs +12.0 pp).
- **Reading.** A win in A alone, without B, means the advantage may come from `prior03_w` rather than V4's control law. It is
  reported that way.

## K6. Sample size and power

**Method (design K-A).** Power was estimated by resampling the development benchmark's paired outcomes (seeds 350-354).
- Clusters are flight seeds: 30 in development; 120 for 20 fresh seeds, 240 for 40.
- Each resample applied the K3 claim rule: McNemar one-sided p < 0.025 (the first, strictest Holm step) **and** a cluster-bootstrap
  95 % lower bound > 0 (1000 inner resamples).
- 1000 resamples per cell.
- To allow for optimism, the development effect was also halved: half of V4's net extra wins were converted to ties.
- McNemar-only power is in brackets.

| Comparator (development V4 wins / losses of 200) | 20 seeds, dev effect | 20 seeds, half effect | 40 seeds, dev effect | 40 seeds, half effect |
|---|---|---|---|---|
| HK1 NMPC + DOB (tuned) + prior03_w (+33 / -19, +7.0 pp) | 0.59 (0.83) | 0.16 (0.51) | **0.90** (0.98) | 0.37 (0.83) |
| HK2 L1 (tuned) (+35 / -11, +12.0 pp) | 1.00 (1.00) | 0.92 (0.99) | 1.00 (1.00) | 1.00 (1.00) |
| (secondary) L1 (tuned) + prior03_w (+31 / -15) | 0.96 (0.99) | 0.57 (0.76) | 1.00 (1.00) | 0.94 (0.99) |
| (secondary) NMPC + DOB (tuned) (+43 / -15) | 0.99 (1.00) | 0.82 (0.98) | 1.00 (1.00) | 1.00 (1.00) |

**Design K-A (the development structure).** Each flight seed's wind realisation is shared by the four gust levels and by mass pairs.
- HK1 drives the sample size.
- **With 40 seeds (24000-24039):** HK1 has power 0.90 if the development effect holds, but only 0.37 at half of it.
- **With 20 seeds:** 0.59 / 0.16. That is under-powered, and if used it is stated as such.
- **The eight secondary configurations** use seeds 24000-24019, a subset of the same missions, so they stay paired with V4.

**Design K-B (recommended): an independent wind realisation per mission.**
- **Assignment:** each of the 20 (gust level x mass) cells gets its own 40 seeds, as seed = 24000 + 40 x cell + replicate, giving
  seeds 24000-24799.
- **Missions:** both paths fly each seed. That is still 1600 missions per configuration, and still fully paired across
  configurations.
- **Same distribution:** the masses, gust levels and paths are those of K-A. Only the sharing of realisations is removed, which brings
  the cluster size down to the two paths of one seed.
- **Statistics:** McNemar's independence assumption then nearly holds.
- **Approximate power at one-sided alpha 0.025.** Development discordance rate 26 %, ratio 33 : 19:
  - HK1 about 1.0 at the development effect;
  - HK1 about 0.8 at half the effect;
  - HK2 1.0 in both cases.
  This is analytic, with clusters of two paths treated as near-independent; the registered version will carry a simulation.
- **Seeds checked:** no file on disk and no reference in code for seeds 24000-24799. `harness.flight_seed` maps distinct seeds to
  distinct realisations.
- **Change from the earlier draft:** this is a change from that draft's 20 seeds. The flight cost is the same as K-A with 40 seeds.

**[DECISION]** K-B with 1600 missions per configuration for V4 and the two primary comparators (recommended), or K-A with 40 seeds,
or K-A with 20 seeds (under-powered for HK1).

**Under every option:**
- the eight secondary configurations fly the first 800 missions (half the replicates of every cell);
- the "meaningful" criterion (>= 5 pp) cannot be met if the true effect is only half the development effect (3.5 pp). This is
  stated, not hidden.

**Flight count (recommended design):**

| Set | Flights |
|---|---|
| Core: 3 configurations x 1600 | 4800 |
| Other 8 configurations x 800 | 6400 |
| S-x1: 11 x 200 | 2200 |
| S-dist: 3 x 480 | 1440 |
| **Total** | **14840** |

- **Time:** about 5-7 h on 12 workers, extrapolated from the development benchmark's speed (2200 flights in about 50 min, with NMPC
  the slowest).
- **Scheduling:** it shares the balanced compute budget with Addendum J, so they run one after the other, never in parallel beyond the
  budget.
- **Fallback (20 seeds everywhere):** about 11600 flights.

## K7. Tests, confidence intervals and multiplicity

- **Paired unit.** A mission: seed x path x mass x gust level. Each configuration flies the identical mission with the identical
  wind realisation.
- **Verified before analysis:** for every pair, the true-wind logs are identical and the mission key matches.
- **Primary.** Exact one-sided McNemar (binomial test on the discordant pairs), Holm over HK1 and HK2.
- **Confidence intervals.** 95 % cluster bootstrap (2000 resamples) for every delivery difference.
  - **Cluster:** the flight seed (path x load key x seed) with all the missions that share its wind realisation. Under K-A that means
    all gust levels and the paired masses; under K-B it is the single mission.
  - **Correction disclosed:** before Nov 30 the development M1, M2 and specialised-benchmark reports clustered on the full mission
    key, which made their CIs mission-level. They have been regenerated with flight-seed clusters (commit of this draft). Every
    McNemar count is unchanged.
- **Secondary family S1.** V4 vs each of the other eight configurations (A: NMPC, INDI, Neural-Fly, PID + I; B: INDI, L1, Neural-Fly,
  PID + I), on seeds 24000-24019 and the primary grid. One-sided McNemar, Holm over the eight.
- **Reported without a family-wise claim:**
  - per gust level and per mass (V4 vs the two primary comparators);
  - S-x1;
  - S-dist (per condition and pooled);
  - completion;
  - threshold exceedances;
  - path end;
  - rotor saturation;
  - energy;
  - duration.
- **Tracking RMSE, with selection bias handled as in `specialised_rmse.md`:**
  - (a) the paired median difference on missions completed by both, with a cluster bootstrap CI;
  - (b) a failure-inclusive median, with failures ranked worst;
  - (c) RMSE up to failure over all missions.
  The median over each configuration's own completed missions is shown only with that label.
- **Operating envelope (estimated, no hypothesis test).**
  - Per configuration and per mass: logistic reliability curves over RMS wind, giving the 90 % and 95 % thresholds with cluster-bootstrap
    CIs (`envelope_final.py` rule).
  - No extrapolation: a threshold outside 2.1-4.1 m/s (1.4-4.1 m/s with S-x1) is reported as below or above the tested range.

## K8. Failure criteria and stopping

**When a hypothesis is rejected.**
- HK1 or HK2 is **not supported** if its Holm-adjusted p >= 0.05. That outcome is reported as the primary result.
- It is **contradicted** if the competitor's cluster-bootstrap 95 % upper bound of V4 - competitor is < 0.

**Wording if only one of the two holds:**
- **HK2 only:** "V4 beats the deployed tuned L1, but not NMPC with V4's mass handling." The advantage would then be attributed to the
  mission layer, not the control law.
- **HK1 only:** reported symmetrically.

**Run conduct.**
- **No early stopping or adding seeds.** Every flight is run and reported. A flight that crashes the harness (an exception, not a
  failed mission) is re-run once, bit-identically. If it fails again it is archived and reported, and the mission counts as not
  delivered for that configuration.
- **Validity gates before any result is read.** Any failure stops the analysis until it is explained in a timestamped amendment:
  - all V4 files pass the manifest;
  - all 11 configurations have all their files;
  - paired wind logs are identical;
  - two randomly chosen flights re-fly bit-identically.
- **Archive.** Nothing is deleted. Invalid runs are archived and listed.

**What K cannot claim.**
- Anything outside 0.20-0.40 kg or outside x1.5-x3 gusts.
- Superiority in calm air or at x1.
- Superiority on AdaptiveQuadBench.
- Retention under real grasp contact.
- Anything about hardware.

## K9. Optional, separate entry: gradual heading recovery (only if it passes its V4-internal replication)

**Eligibility.** This entry exists only if gradual heading recovery (`wh_gov`, 60 deg) passes its independent replication under
`Plots/medium_payload/heading_replication_protocol.md`. That protocol is on branch `experimental/v4-internal-improvements`, commit
b6a448a, written before any of its flights, on seeds 360-399 + 1100-1119.
- Its first paired test did not meet its A1 criterion: 271 vs 259, p 0.017, bootstrap lower bound -0.9 pp.
- **If the replication fails, or is unfinished when K is registered, this entry is deleted before registration.**

**If eligible:**
- **HK-opt:** V4 + gradual heading recovery delivers more than frozen V4 on K's primary mission set. Seeds 24000-24039 (or the chosen
  seed set); one-sided McNemar and the cluster bootstrap.
- **Separate family:** alpha 0.05 on its own. It is not part of the HK1 / HK2 Holm family.
- **It never replaces frozen V4.** HK1, HK2 and every secondary comparison use frozen V4 (K1) whatever the HK-opt result. A positive
  HK-opt is reported as "a candidate revision for future work".
- **Cost:** 1600 additional flights (about 40 min).

## K10. Hardware, simulator and execution

**Simulator and interpreter.** MuJoCo 3.16.0 under `C:\Users\Yami\.venvs\aerial-contact\Scripts\python.exe`.
- Versions: Python 3.14.6, numpy 2.5.4, scipy 1.18.1, casadi 3.8.2.
- It reproduces stored development flights bit for bit (`addendum_J_repro_aerial_contact.json`).
- Every K flight, of every controller, uses it. MuJoCo 3.3.5 (genesis_env) changes about 10 of 120 outcomes and is not used.

**Vehicle.** The same simulated aerial manipulator, sensors, estimation delay, control rate (500 Hz) and failure rule for every
controller. Only the simulator is used, no physical hardware.

**Code.**
- The runner is the specialised benchmark's evaluation (`specialised_dev.py`), with only the seed list and gust levels changed, plus
  the Stage M2 disturbance jobs (`envelope_dev.py`).
- It is committed before launch on `experimental/v4-medium-envelope`, and K is executed at that commit.
- Flights go to `Capstone_local_files/paper/addk/`.

**Compute.** Balanced profile, shared CPU token budget (`compute_profile.py`), `run_jobs` only. Run after K is registered; J runs
afterwards (J6).

**Approval.** Launched only on the user's explicit approval of the registered text.

<!-- Cups_Y1106 -->
