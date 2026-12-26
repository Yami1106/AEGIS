# AEGIS — Evidence Package for the Final IEEE Research Report (master summary)

**AEGIS** (Adaptive Estimation and Gust-resilient Integrated Stabilization): payload-aware flight control for a 1.52 kg quadrotor with a
4-joint arm that picks up a parcel of unknown mass (0.1–0.5 kg) at t = 5 s and carries it through strong, variable gusts.
RBE 594 capstone, Ashish Sukumar and Sahil Gajera. **All results are from simulation** (MuJoCo 3.16; RotorPy for AdaptiveQuadBench).
No controller was developed, retuned or flown for this package; it only collects and audits existing evidence.

## How to read this package

| File | Answers |
|---|---|
| `methodology.md` | What AEGIS is, every component's equation, parameters, execution order, source file; canonical V4 vs AEGIS |
| `system_parameters.md` | Robot, payload, sensors, wind, randomization, timing, trajectories, delivery rule, simulator limits |
| `development_history.md` | How V4 and AEGIS evolved; the original 83 % vs 53 % result and its audit |
| `learning_experiments.md` | Every RL / ML attempt (trained vs feasibility only), results, why rejected; why better mass estimation did not help |
| `failed_approaches.md` | Unsuccessful conventional modifications with evidence grades |
| `benchmark_protocol.md` | Addenda J and K, heading replication: seeds, tuning budget, matching, statistics, hashes, envelope selection |
| `competitor_fidelity.md` | What each baseline really is (our adaptations vs official code); AdaptiveQuadBench scope |
| `results_summary.md` | All final numbers with denominators, CIs and adjusted p; reconciliation of discrepancies |
| `novelty_and_claims_audit.md` | Each claim: evidence, status, defensible wording; mis-scoped claims found in decks/reports |
| `limitations_and_future_work.md` | Limitations with evidence; research directions |
| `reproducibility.md` | Repository, commits, environment, commands, stored data, known limits |
| `references.bib` | Bibliography (verification status in `note` fields) |
| `tables/` | 17 generated CSV tables (T01–T17) + 4 curated tables (C01–C04) |
| `figures/` | vector PDF + PNG figures with `FIGURE_INDEX.csv` (caption, source data, evidence class) |
| `source_code/` | frozen controller, simulator, harness, analyses, manifests, configurations, environment pins |
| `evidence_manifest.csv` | SHA-256 of every file, its repository source and last commit |

## The project in one page

**Problem.** A grasp changes mass, CoM and inertia at once; gusts act on the body while the CoM sits toward the arm, so wind also twists
the vehicle about its weakest axis (rotor-drag yaw ≤ 0.32 N·m, ≈0.10–0.12 N·m typically left after roll/pitch). Transport is judged by
**delivery**: completed, within 1 m of the path, and payload acceleration never above 0.5 g for 50 ms (a retention surrogate; the
simulator has no grasp contact).

**What we built (canonical V4, frozen `a5c377d`).** Established components integrated for this task: geometric SE(3) control on the
composite CoM; momentum-based wind observer with feed-forward; gust-adaptive attitude gains; joint-torque weighing (96.4 % accuracy);
a temporary 0.3 kg mass prior across the grasp; configuration-dependent inertia; payload-aware reach (CoM offset ≤ 6 cm);
inertia-scaled arm damping; planned arm-momentum compensation; a 0.40 g horizontal limit while carrying; wind-aware heading (CoM offset
upwind); heading integral; yaw-last allocation.

**What makes AEGIS.** One change: a 60° **heading-reference governor** (gradual heading recovery). A failure audit showed heading loss was
the most frequent first failure (26/45; 37/58 medium-payload failures); a strict heading reference demands the whole lost angle back,
saturates yaw and winds up the integral. The governor bounds the target relative to the current heading; it changes the reference, not
the yaw authority.

**Why it works (mechanisms, development evidence).** The prior compensates a medium parcel at the grasp and delays the light-parcel
reach-out (1963 vs 1576 of 2240 delivered without it); reach and the carrying limit protect the parcel; the observer measures the wind;
the wind-aware heading turns the CoM offset so wind restores heading; the governor halves heading-loss episodes (1054 → 538) without
asking for more yaw moment. Stiffer rejection (observers, attitude integral) and more actuation (arm yaw, tail, RL) all lost parcels.

**How we tested it.** Equal tuning budget for five competitor families (40 settings × 60 missions each), each complete-system and with our
shared mass handling (10 configurations); pre-registered Addendum K on 800 reserved seed clusters (1,600 matched missions), clustered
McNemar, cluster-bootstrap CIs, Holm per family; Addendum J for broader transport; AdaptiveQuadBench for general flight (V4 port).

**Headline results (independent, Addendum K, 0.2–0.4 kg, gusts 2.07–4.14 m/s RMS).**
- AEGIS delivered **1201/1600 (75.1 %)**; vs tuned L1 **+19.7 pp [+17.3, +22.1]**; vs NMPC+DOB with our mass handling **+12.7 pp
  [+10.4, +15.1]**; vs each of the other eight +15.5 to +32.8 pp (all Holm-supported).
- AEGIS vs canonical V4 (governor only): **+6.1 pp [+4.8, +7.4]**, 109 vs 12 discordant, completion +5.5 pp, exceedance −0.6 [−1.8, +0.8].
- Estimated 90 % delivery up to **2.75 m/s RMS** [2.64, 2.86]; 40–48 % at 4.14 m/s.

**Where it does not lead.** No advantage at 0.2 kg or in weak wind (all ≥ 93.5 % at ×1); in J's broader conditions canonical V4 was not
ahead of NMPC with shared mass handling (−0.6 pp [−5.9, +4.6], inconclusive); the V4 flight core is 6th of 9 on AdaptiveQuadBench (AEGIS
not evaluated there); every controller failed with +20 ms actuation latency; the competitors are **our implementations** of published
algorithms inside our stack; the envelope was chosen after development (then validated on reserved seeds).

**Learning.** Five trained learning systems (SAC/PPO arm policies, PPO learned cap, ridge/MLP mass estimators) and four RL feasibility
studies without a trained agent. No RL policy beat the analytic rules (Addendum E H11 p = 0.41). The residual ridge estimated mass better
than a pooled-calibration physics estimator (registered, −65 g at 50 ms) but integrating early mass estimates **reduced** delivery,
because the payload-aware reach must not react during the grasp transient.

**History.** The often-quoted 83 % vs 53 % (Nov 19, 30 flights, old no-crash rule, baselines without arm damping) reproduces exactly but
shrinks to 22/30 with the floor rule and 7/30 delivered; it is a historical milestone, not an AEGIS result.

## Integrity notes
- AEGIS results come only from experiments that flew AEGIS (heading tests, K9). J, AQB, the fair benchmark, battery and envelope study
  are canonical-V4 (or V4-port) results.
- Descriptive quantities are labelled; registered claims follow the claim rule (Holm p < 0.05 and cluster CI > 0).
- Values that do not exist are marked unavailable (heading in K, AEGIS on AQB/J, XGBoost, embedded timings).
- Discrepancies found while building this package are listed in `results_summary.md` §7.6 and `tables/C03_discrepancy_reconciliation.csv`
  (notably: the line path is 0.25 m/s, not 0.75 m/s; mass-specific V4 strata were attributed to AEGIS in one deck).

<!-- Cups_Y1106 -->
