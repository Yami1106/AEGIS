# Addendum J, amendment J-A1 (DRAFT for the user's approval; written Nov 30 2026 before any J flight)

**Status:**
- Not registered.
- No J seed has been flown. The archive scan in `addendum_J_design_check.md` found no flights for seeds 1600-1639, AdaptiveQuadBench
  2026 or grasp 4000-4009.
- If approved, it is appended to `Code/paper/PREREGISTRATION.md` together with Addendum K, before any J or K flight.

**Purpose.**
- Writing J's runner (`addj_design.py`, `addj_run.py`, `addj_analysis.py`) showed that J's registered text does not pin down the items
  below.
- The amendment fixes each one. It uses the reading the job list was built with, unless stated otherwise.
- None of these choices was informed by any J or K result, because none exists.
- J's hypotheses, comparators, seeds, metrics and claim rules are unchanged.

| Item | J text | Fixed as |
|---|---|---|
| **I1** NMPC (B) damping | J2: "inertia-scaled damping (zeta as in the draft's table)"; the table gives no NMPC value, only "the same NMPC setting" | **zeta 0.8168, the tracking setting file's own value**, so the NMPC setting is used unchanged. Alternative: the factorial's 0.5 (job-list hash `e91fc169…`). This choice affects HJ1b. |
| I2 NMPC (A) damping | "as in the factorial" | Conventional zeta 0.25 (factorial `nmpc_conv`), with the tracking setting's weights |
| **I3** "2 m/s crosswind + gusts" | Gust level not stated | Development convention `HANDLING_WINDS['cross']`: steady 2 m/s crosswind plus gusts x1 |
| I4 Intermediate masses | 0.075-0.475 kg | `parcel_mass` on the nearest standard load key (grasp_ml convention): one wind realisation per seed x mass |
| **I5** Subset grid | Not stated in J3 | 20 seeds (1600-1619) x 2 paths x 5 masses, centred, gusts x2: 200 missions per condition, matching J7's 3,600 |
| I6 "combined" subset condition | Not defined | The development definition: 0.06 + 0.05 N m torque at 0.5-3 Hz, motor ±10 %, 3 cm offset at a seeded angle |
| I7 Energy metric | Needs logging | `v4p_log` (logging only, outermost; it does not change the flight) on every core and subset job |
| I8 Mass-estimation training set | Not stated | `grasp_ml_eval._residual_ridge` on the pooled `train30` sets of the four priors; tested on all 3,200 final flights pooled |
| **I9** HJ4 p-value | Only "paired seed-cluster bootstrap, Holm over two" | One-sided bootstrap p = share of resampled mean differences (ridge - physics MAE) >= 0; 10,000 resamples of the 10 seeds |
| I10 Families | HJ1c "each other baseline"; HJ3 "each baseline" | HJ1c: INDI, L1, Neural-Fly, PID + I (A), Holm over four. HJ3: B vs A for the five baselines, two-sided, Holm over five |
| I11 "HJ1 holds" | Partly in J5 | Supported = Holm p < 0.05 **and** seed-cluster CI lower bound > 0. Meaningful = supported **and** point difference >= 5 pp. A superiority claim needs both. |
| Clustering | J5 "seed-cluster bootstrap" | Resample whole flight seeds: 20 clusters in the core and subsets, 10 in the mass split. Each wind realisation lies inside one seed (design check). |
| J6 seed text | "Addendum K, on seeds 24000-24019" | **Seeds 24000-24799**, as approved by the user on Nov 30 for K's independent-mission design. Still disjoint from every J seed. |

**Frozen artefacts.**
- **Job list:** 15,600 MuJoCo jobs (8,800 core, 3,600 subsets, 3,200 mass split). SHA-256 **65a8047528ef08022af19a4a616912ed9796d6f4e1dd91502b511dd75665ab05**
  with I1 = 0.8168.
- **AdaptiveQuadBench seed 2026:** nine controllers with the original `ours_v4` port, config hash `277a442a…`. The commands are in
  `addendum_J_design_check.md`.
- **Code:** `addj_run.py` refuses to launch before K is registered, or without `--launch`, a matching hash and the archive interpreter.
  `addj_analysis.py` implements J4 / J5 with the readings above.
- **Compute:** about 7 h on 12 workers (range 6-9.5 h), including about 1.5 h for AdaptiveQuadBench.
<!-- Cups_Y1106 -->
