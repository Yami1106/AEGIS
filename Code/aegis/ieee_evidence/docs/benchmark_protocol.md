# 6. Benchmark methodology and fairness

Primary sources: `Code/paper/PREREGISTRATION.md` (Addenda J, J-A1, K, K9), `Plots/envelope/addendum_K_final.md`,
`Plots/envelope/addendum_K_design_check.md`, `Plots/envelope/specialised_benchmark_protocol.md`, `Plots/envelope/specialised_tuning.md`,
`Plots/medium_payload/heading_replication_protocol.md`, `Plots/benchmark/final_preregistration_verification.md`,
report §6 (`Code/aegis/report/sections/06_methodology.tex`).

## 6.1 Timeline of registration

| Protocol | Registered | Commit | Seeds | Controller(s) under test |
|---|---|---|---|---|
| Heading replication (development) | Nov 29 2026, before any of its flights | `b6a448a` | 360–399, 1100–1119 (60 dev seeds, never used for this candidate) | wh_gov vs canonical V4 |
| Addendum J | Nov 29 2026 17:50 EST | `75d167f` (on `paper-validation`) | core 1600–1619; mass split 4000–4009; AdaptiveQuadBench 2026 | canonical V4 (and V4 port on AQB) |
| Addendum K (+K9) and amendment J-A1 | Nov 30 2026 09:24 EST, before any flight on 24000–24799 | `84b4b77` | 24000–24799 | canonical V4 (K core); AEGIS = V4-G (K9) |

Validity gates (all passed before analysis): file completeness; manifest conformance of every V4/AEGIS job; identical wind across
configurations in every matched mission; bit-identical re-flights of sampled jobs; seed disjointness from every previously flown seed
(215,094 flight files scanned). The analysis scripts refuse to run unless the gates pass (`Code/paper/addk_analysis.py`).

## 6.2 Development vs reserved seeds

| Use | Seeds |
|---|---|
| Original tuning / development | 300–319 (and 330–354 later) |
| Competitor specialised tuning | 340–349 |
| Specialised benchmark (dev) | 350–354 |
| Neural-Fly training data | 400–415 |
| Mass-estimation training / selection | 2000–2029 / 3000–3009 |
| RL training | 2000–9999 (RL only) |
| Earlier fresh test sets (historical) | 200–204, 500–519, 600–619, 700–759, 800–819, 900–919, 1000–1019, 1200–1219, 22000–22029 |
| **Reserved, registered** | **K: 24000–24799; J: 1600–1619 (1600–1639 reserved), 4000–4009; AQB 2026** |

## 6.3 Envelope selection and its disclosure (K0)

The application (0.20–0.40 kg, gusts ×1.5–×3, horizontal RMS 2.07–4.14 m/s) was chosen **after** development results showed where V4
had an advantage: no advantage in calm air or at ×1, ties at 0.2 kg, losses at the heaviest parcels, 6th of 9 on AdaptiveQuadBench. The
development values disclosed before K (specialised benchmark, seeds 350–354, 200 missions, 30 wind clusters): V4 vs tuned L1
+12.0 pp [+2.5, +22.4] (holds); V4 vs NMPC+DOB+`prior03_w` +7.0 pp [−5.3, +19.3] (**not established**). The envelope was then tested on
reserved seeds never flown (K). The selection is post hoc; the validation is independent.

## 6.4 Configurations and the fair-tuning budget

**Tuning budget (equal to V4's own):** each competitor received 40 candidates (candidate 0 = its frozen setting, plus 39 scrambled-Sobol
points, seed 1) × 60 development missions (seeds 340–349 × line/zigzag × 0.2/0.3/0.4 kg, gusts ×2.5) = 2,400 flights per competitor,
12,000 in total. Selection: most deliveries, then lower median tracking RMSE, then lower index. V4 and AEGIS were **not** retuned
(V4's own settings came from the original equal-budget tuning: 40 Sobol settings × 60 flights on seeds 300–309).

| Competitor | Search space | Selected setting (`specialised_tuning.md`) | Tuning-set delivered (frozen → selected) |
|---|---|---|---|
| NMPC + DOB | w_pos 1–100 (log), w_acc 0.01–1 (log), k_dob 0.5–8 (log), ζ 0.5–2 (no cap dimension: the cap hook does not act on the NMPC's position loop) | w_pos 12.62, w_acc 0.599, k_dob 5.25, ζ 1.21 | 28 → 29 of 60 |
| INDI | f_c 1.5–30 Hz (log), ζ 0.5–2, carrying cap 0.15–0.60 g | f_c 5.60, ζ 0.993, cap 0.300 g | 18 → 28 |
| L1 | a 2–40 (log), w_c 4–50 rad/s (log), ζ 0.5–2, cap 0.15–0.60 g | a 3.24, w_c 38.5, ζ 0.758, cap 0.415 g | 27 → 33 |
| Neural-Fly (trained model unchanged) | Q 0.3–3000 (log), k_s 0–2, R 0.1–10 (log), λ 0.001–0.1 (log), ζ 0.5–2, cap 0.15–0.60 g | Q 2.19, k_s 0.332, R 0.941, λ 0.0088, ζ 1.016, cap 0.366 g | 10 → 22 |
| PID + I | k_i 0.1–10 (log), a_max 2–10 m/s², ζ 0.5–2, cap 0.15–0.60 g | k_i 0.221, a_max 3.27, ζ 1.205, cap 0.583 g | 4 → 21 |

ζ is the arm-damping ratio: every competitor flies with the same inertia-scaled arm damping, tuned within its own search. Fixed for
every competitor: the mission layer `BASE_PERT` (wind-aware heading + heading integral 0.5 s). Geometric control alone has no transport
implementation in the harness and was not included (stated in the protocol).

**Complete-system vs shared-component comparisons.**
- *Complete system:* the competitor flies with its own mission handling (plus `BASE_PERT` and the damping).
- *Shared component:* the competitor additionally receives our mass handling `prior03_w` (0.3 kg prior, weighing, carrying wrist), not
  separately tuned. This isolates the flight controller from our mission layer.

## 6.5 Matching

Within a matched mission (one seed flown on one path) every configuration flies the identical path, parcel mass and offset,
disturbances, gust level and wind realisation, robot realisation, sensor-noise stream and initial state; only the controller and its
mission layer differ. All random streams are seeded from F = 10000·seed + 500 + 10·path index + load index plus fixed offsets
(robot/wind F; sensors F+1; calibration F+3; second calibration motion F+10; offset F+555; torque F+777; motors F+991). The one residual
link (line's F+10 = zigzag's F) is why the **seed** (both paths) is the bootstrap cluster. K seed assignment: seed = 24000 + 40·cell +
replicate, cell = (gust level, mass), so no wind realisation is shared across cells.

## 6.6 Missions per protocol

| Set | Design | Missions |
|---|---|---|
| K primary | 20 cells (×1.5, ×2, ×2.5, ×3 × 0.20…0.40 kg) × 40 seeds × 2 paths | 1,600 per configuration for V4, AEGIS, L1 (tuned), NMPC+DOB (tuned)+`prior03_w`; balanced 800 (400 clusters) for the other eight |
| K secondary | S-x1 (all configurations at ×1, 200 each); S-dist (disturbances at ×2, 240 each for L1 / NMPC+shared) | 14,120 core flights + 1,600 AEGIS |
| J core | 20 seeds × 2 zigzag paths (abrupt stop, smooth braking) × 5 masses (0.075–0.475 kg) × centred/5 cm outward × 2 winds (gusts ×2; 2 m/s crosswind + gusts ×1) | 800 per configuration (20 clusters) |
| J subsets | torque const, torque osc, motor ±10 %, combined, noise ×2, +20 ms latency | 200 per condition |
| J mass split | seeds 4000–4009, 10 masses × 4 winds × 4 priors | 3,200 grasp flights |
| Heading replication | 2 arms × (1440 medium + 320 gate + 40 no-payload), gusts ×2, four conditions | 3,600 flights |

## 6.7 Exact strict delivery criterion

Delivered = (i) completed: tilt ≤ 100°, no floor contact, no numerical blow-up, over the full mission; (ii) never more than 1 m from the
path; (iii) payload acceleration never above 0.5 g for 50 ms (five consecutive 100 Hz log samples). `Code/paper/score.py::delivered`,
`fail_time(dist=1.0)`. Completed = (i) and (ii). Threshold exceeded = completed and not delivered.

## 6.8 Statistics

| Element | K | J (after J-A1) | Heading replication |
|---|---|---|---|
| Unit | seed cluster (800; 400 for the balanced eight) | seed cluster (20) | flight-seed cluster |
| Primary test | clustered McNemar (Durkalski et al. 2003): Z = Σ_k d_k / √(Σ_k d_k²), d_k = treatment-only − comparator-only in cluster k, one-sided | exact sign-flip randomisation over per-seed paired sums | one-sided 95 % seed-cluster bootstrap (5th percentile > 0) |
| CI | seed-cluster percentile bootstrap, 2,000 resamples | t interval on per-seed sums (bootstrap reported as supplementary) | cluster bootstrap |
| Supplementary | ordinary exact McNemar; mission-level bootstrap | exact McNemar | exact McNemar (reported only) |
| Multiplicity | Holm within each family: F1 (2), S1 (8), K9 F2 (1), F3 (2), F4 (8) | Holm: HJ1 (2), HJ1c (4), HJ3 (5), HJ4 (2) | gates G1–G4 as committed |
| Claim rule | Holm p < 0.05 **and** cluster CI lower bound > 0; "meaningful" ≥ 5 pp; tracking claims add 5 pp non-inferiority on completion and exceedance | same; inconclusive ≠ equivalence | primary + G1 heavy non-inferiority + G2 overall + G3 completion + G4 heading episodes |
| AEGIS rule | K9.5: recommend AEGIS only if HK-G0 supported AND completion lower bound > −5 pp AND exceedance upper bound < +5 pp | — | — |
| Envelope | logistic regression of delivered on horizontal RMS wind; w_p = (logit p − b_0)/b_1; cluster-bootstrap CIs; estimates only, no extrapolation | — | — |

J-A1 changed J's primary test from a mission-level exact McNemar to the cluster-aware sign-flip because the 800 J missions form only 20
wind clusters; it was registered before any J test flight.

## 6.9 Frozen implementation and configuration hashes

| Artefact | Hash |
|---|---|
| Canonical V4 runtime manifest | `b3b18fad…` (`Plots/benchmark/addendum_J_v4_manifest.json`) |
| AEGIS (V4-G) manifest | `ed16b669…` (`Plots/benchmark/V4G_manifest.json`) |
| `Code/paper/config.json` | `5b0b613c…` |
| Damping factorial setting | `e2ea43e4…` |
| K core job list | `13f8694f…` (14,120 jobs) |
| K9 (AEGIS) job list | `e652f00c…` (1,600 jobs) |
| J job lists | total `65a80475…` (15,600); core `9b285456…` (8,800); subsets `680d0bfe…` (3,600); mass split `95ca78be…` (3,200) |
| AQB V4-port config (seed 2026) | `277a442a…`; AdaptiveQuadBench commit `d4c2738`, RotorPy `07e6e2c` |
| Mass-estimation training set | `d096be02…` (3,360 missions) |
| Frozen V4 commit | `a5c377d`; frozen files (`config.json`, `harness.py`, `experiments.py`, `v4i_hooks.py`) pinned by blob hash |

Full hashes are in the JSON files named above; the package's `evidence_manifest.csv` lists SHA-256 values of every included file.

<!-- Cups_Y1106 -->
