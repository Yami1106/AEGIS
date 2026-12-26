# Addendum J: frozen job list and design check (no flights)

**Scope.** Addendum J as registered in `Code/paper/PREREGISTRATION.md` (75d167f), sections J1-J7. Checked 2026-11-30 at d2d09e4 + this
commit.
- Nothing was flown. No J seed, no AdaptiveQuadBench seed 2026, no tuning, no controller change.
- One construction-only check: each of the 82 distinct J job shapes was built and had its perturbation applied on development
  seed 310, without a single simulation step.

**Code.**
- `Code/paper/addj_design.py`: the single job builder, the checks and this record (`addendum_J_design_check.json`).
- `Code/paper/addj_run.py`: the runner.
- `Code/paper/addj_analysis.py`: the analysis.

## 1. Job list and hash

| Part | Folder | Jobs | SHA-256 (sorted canonical JSON) |
|---|---|---|---|
| Core: 11 configurations x 800 | `addj/core` | 8800 | `9b285456f169d9f7221f41921debd00cb5ef42fe6dff8fcd44a9a9be856eb549` |
| Disturbance and sensor subsets: 3 x 6 x 200 | `addj/subsets` | 3600 | `680d0bfee564357e169ea84a323d230a2575fdcf7c263f6b48cb03db134606cc` |
| Mass split: 4 priors x 800 | `addj/grasp_final_<prior>` | 3200 | `95ca78bef52d4ea60d95fe2c593ab215c3a630fd6c8ba6db6dffca83ccce9f86` |
| **All J MuJoCo jobs** | | **15600** | **`65a8047528ef08022af19a4a616912ed9796d6f4e1dd91502b511dd75665ab05`** |

- The hash is identical under the archive interpreter and genesis_env (pure Python).
- With the other reading of open item I1 (NMPC (B) zeta 0.5), the list hashes to
  `e91fc16998a5db2b622d8079eeb534b417eb57f535179e366ba2a9d05c67e6f7`.
- `addj_run.py` holds the recorded hashes and refuses any other list.

**Core (J3).** Every combination of:

| Factor | Levels |
|---|---|
| Seeds | 1600-1619 |
| Paths | zigzag with its abrupt stop; zigzag with smooth braking (`smooth_end`) |
| Parcel mass | 0.075 / 0.175 / 0.275 / 0.375 / 0.475 kg (`parcel_mass`) |
| Offsets | centred; 5 cm outward (`HANDLING_OFFSETS['outward']`) |
| Wind | gusts x2; 2 m/s crosswind + gusts (`HANDLING_WINDS['cross']`) |

That is 800 missions per configuration.

**Configurations (J1, J2).** Every configuration includes `prior03_w` (0.3 kg prior, weighing, 0.6 rad carrying wrist).

| Configuration | Method and settings | Arm damping |
|---|---|---|
| V4 | `ours` + config.json + `V4_PERT` + `prior03_w` | inertia-scaled zeta 0.8007 |
| NMPC (A) | NMPC + DOB tracking setting (`nmpc_track_setting.json`: w_pos 10.22, w_acc 0.845, k_dob 4.56) + `BASE_PERT` + `prior03_w` | conventional 0.25 |
| NMPC (B) | same | inertia-scaled **0.8168 (provisional, I1)** |
| INDI (A) / (B) | paper setting + `BASE_PERT` + `prior03_w` | conventional 0.5 / inertia-scaled 0.8 |
| L1 (A) / (B) | same | 0.25 / 0.25 |
| Neural-Fly (A) / (B) | same (trained model unchanged) | 0.5 / 0.5 |
| PID + I (A) / (B) | same | 0.25 / 0.5 |

The (A) and (B) zetas are `damping_factorial_setting.json` (`<ctrl>_conv`, `<ctrl>_adapt`), which matches J2 and the draft's table.

**Subsets (J3).**
- Configurations: V4, L1 (A) and INDI (A).
- Conditions:
  - 0.10 N m persistent torque;
  - 0.10 N m at 0.5-3 Hz;
  - motor ±10 %;
  - combined;
  - noise x2;
  - +20 ms latency.
- Missions: 20 seeds x 2 paths x 5 masses, centred, gusts x2 (I5).

**Mass split (J3).**
- `grasp_ml.SPLITS['final']`: seeds 4000-4009 x 10 masses (0.075-0.525 kg) x 4 winds (gusts x1, x2, 2 m/s head- and crosswind) x
  2 paths.
- Flown with each of the four priors (0.3 kg, none, 0.15 kg, 0.45 kg), as short flights to 6.2 s.

## 2. Checks (all pass)

| Check | Result |
|---|---|
| **J1 manifest** | Git blob of `addendum_J_v4_manifest.json` = `b3b18fad…176cb` = registered SHA-256. All 2000 V4 evaluation jobs carry `canonical_pert` unchanged, plus only mission / logging keys, and `config.json` ours matches the manifest. The 3200 mass-split flights equal it except `handling.prior` (the four registered priors). 0 failures. |
| Working-tree copy of the manifest | Its file hash differs (eb4a8d3b…) because of `core.autocrlf` line endings. The parsed JSON is identical. The check uses the committed blob. |
| `addendum_J_repro_aerial_contact.json` | blob SHA-256 = registered `6aad57dc…` |
| **Matched missions** | Core: 800 missions x 11 configurations, 0 mismatches in (path, load key, seed, wind, every mission key). Subsets: 1200 x 3, 0 mismatches. Controller settings are constant within each configuration. All 15600 output file names are distinct. |
| **Seed overlap** | J seeds 1600-1619 and 4000-4009 do not overlap K (24000-25019, the K-B primary set plus its secondary sets), the replication (360-399, 1100-1119), or any flown seed (scan of `Capstone_local_files/paper`: 215,094 flight files, 360 distinct seeds). No `addj/` folder exists. AdaptiveQuadBench results exist only for seeds 7 and 42, none for 2026. |
| Pinned inputs | Git blob SHA-256: `config.json` `5b0b613c…`, `damping_factorial_setting.json` `e2ea43e4…`, `harness.py` `ca7a7f20…`, `experiments.py` `f5053219…`, `grasp_ml.py` `e68c8fe7…`. File SHA-256: `nmpc_track_setting.json` (local, not in git) `f40800a2…`. |

## 3. Clustering structure (for J5's seed-cluster bootstrap)

**Shared seeding.** `harness.flight_seed(traj, load key, seed)` seeds the gusts, the sensor noise, the torque phases and the offset
angle.
- The gust level only scales that realisation.
- A steady crosswind is added to the same stream.

**Which missions share a realisation:**

| Set | Missions per configuration | Wind realisations | Missions per realisation | Shared by | Seed clusters |
|---|---|---|---|---|---|
| Core | 800 | 100 (seed x mass) | 8 | 2 paths (both zigzag) x 2 offsets x 2 winds | 20 |
| Subsets | 1200 | 100 | 12 | 2 paths x 6 conditions | 20 |
| Mass split | 3200 | 100 (seed x path x mass key) | 32 | 4 priors x 4 winds x 2 masses per key | 10 |

**Requirement.**
- Every realisation lies within one flight seed. The seed-cluster bootstrap must therefore resample whole seeds: 20 clusters of 40
  missions in the core, 10 in the mass split.
- A mission-level or realisation-level bootstrap would understate the uncertainty.
- `addj_analysis.py` clusters on the flight seed only, and asserts that rows are paired by mission key.

## 4. AdaptiveQuadBench seed 2026 (J3; configured, not run)

**Configuration.**
- Nine controllers: geo, geo-a, l1geo, indi-a, xadap, mpc, l1mpc, ours_v1, ours_v4.
- `ours_v4` is the **original port**. `aqb_ours.py`'s blob is unchanged since the frozen commit a5c377d, and `switch_controller` routes
  `ours_v4` to it, not to `ours_v4alloc`.
- 7 experiments x 3 trajectories = 21 cells x 100 trials, plus disturbance tolerance (`when2fail`, 50 trials per level) and delay
  margin.
- Code pins: AdaptiveQuadBench d4c2738, RotorPy 07e6e2c.
- **Config SHA-256** (seed, controllers, cells, the runner's constants, the commits and the blobs of `aqb_eval.py` / `aqb_ours.py` /
  `aqb_original.py`): `277a442a8694cc7a5d0e5c3cbec0d971223c973840749bde69d082919054601c`.

**Commands**, from a checkout at the J commit (Addendum H's `run_h_test.cmd` without `ours_v5`, at 12 workers):

```
V=../Capstone_local_files/adaptivequadbench/venv/Scripts/python.exe
$V Code/paper/aqb_eval.py cells     --seed 2026 --workers 12 --ctrls geo geo-a l1geo indi-a xadap ours_v1 ours_v4
$V Code/paper/aqb_eval.py when2fail --seed 2026 --workers 12 --ctrls geo geo-a l1geo indi-a xadap ours_v1 ours_v4
$V Code/paper/aqb_eval.py delay     --seed 2026 --ctrls geo geo-a l1geo indi-a xadap ours_v1 ours_v4
# WSL (acados), wsl_env.sh, AQB_ROOT=~/aqb_wsl/AdaptiveQuadBench, AQB_OUT=<local>/adaptivequadbench/results:
python Code/paper/aqb_eval.py cells     --seed 2026 --workers 12 --ctrls mpc l1mpc
python Code/paper/aqb_eval.py when2fail --seed 2026 --workers 12 --ctrls mpc l1mpc
python Code/paper/aqb_eval.py delay     --seed 2026 --ctrls mpc l1mpc
$V Code/paper/aqb_eval.py report --seed 2026
```

**Notes.**
- `report()` keeps only controllers with all 21 cell files, so `ours_v5` drops out automatically.
- The stored WSL scripts point at the main checkout's `aqb_eval.py`.
- `pool_run` caps workers at the shared budget. Trials are seeded by index, so the worker count does not change results.

## 5. Compute estimate (12 workers, balanced profile)

**Flights:**

| Item | Flights |
|---|---|
| Core | 8800 (NMPC 1600) |
| Subsets | 3600 |
| Mass split | 3200 (short) |
| **MuJoCo total** | **15600** |
| AdaptiveQuadBench | separate |

**Time: about 7 h in total (range 6-9.5 h):**
- MuJoCo about 5.6 h;
- AdaptiveQuadBench about 1.5 h (J7).

**Basis.**
- Envelope Stage M1 ran 1400 flights in 1.13 h on 6 workers: 17.5 s per flight-worker.
- NMPC tracking is about 20 % slower.
- Grasp flights are about a third of a full flight.
- 12 workers are available only when nothing else holds the shared budget (14 tokens).

**Against J7.** J7's "about 6.7 h for NMPC" used the frozen NMPC setting's 3.5 min per flight. The tracking setting flies at about 21 s,
so the total is lower than J7 implies. The flight counts match J7: 8,800 core and 3,600 subset flights; the mass split's 3,200 flights
are the draft's count, which J7 states only as time.

## 6. Items J's registered text does not determine (need a timestamped, user-approved amendment; not decided here)

The job list above implements the provisional readings. Each one is listed so that the amendment can confirm or change it before
launch; a change alters the hash.

| # | Item | Provisional reading in the job list / analysis |
|---|---|---|
| **I1** | **NMPC (B) damping ratio.** J2 says "zeta as in the draft's table", but the table gives no NMPC value. | The tracking setting's own inertia-scaled zeta 0.8168. Alternative: the factorial's NMPC choice 0.5 (hash `e91fc169…`). |
| I2 | NMPC (A) "as in the factorial" | Conventional 0.25 (factorial `nmpc_conv`), with the tracking setting's weights |
| **I3** | **Gust level of "2 m/s crosswind + gusts"** | Development convention `HANDLING_WINDS['cross']`: steady 2 m/s plus gusts x1 |
| I4 | Intermediate masses and wind realisation | `parcel_mass` on the nearest standard load key (grasp_ml convention), so one realisation per seed x mass |
| **I5** | **Subset mission grid** (not stated in J3) | 20 seeds x 2 paths x 5 masses, centred, gusts x2. This matches J7's 3 x 6 x 200 = 3,600. |
| I6 | "combined" subset condition | The development definition: 0.06 + 0.05 N m at 0.5-3 Hz, motor ±10 %, 3 cm offset at a seeded angle |
| I7 | Energy (J4) needs logging | `v4p_log` (outermost, logging only) on every core and subset job |
| I8 | Mass-estimation training set | `grasp_ml_eval._residual_ridge` on the pooled `train30` sets of the four priors; tested on all 3200 final flights pooled |
| **I9** | **HJ4 p-value rule** (J5 names only "paired seed-cluster bootstrap, Holm over two") | One-sided bootstrap p = share of resampled mean differences >= 0 (10,000 resamples of 10 seeds) |
| I10 | HJ1c / HJ3 families | HJ1c: INDI, L1, Neural-Fly, PID + I (A); HJ3: B vs A for the five baselines, two-sided |
| I11 | HJ1 "holds" | Reported separately as supported (Holm p < 0.05), CI lower > 0, and meaningful (CI lower > 0 and >= 5 pp). A superiority claim needs all three. |

**Other observations:**
- **Seed range in J6.** J6 says K uses seeds 24000-24019. The current K protocol uses 24000-24799 (K-B). Neither overlaps J.
- **Launch gate.** J6 forbids launching J before K is registered. `addj_run.py` enforces this: it refuses while
  `PREREGISTRATION.md` has no `## Addendum K` section, which is the case now.

## 7. Runner and analysis

**`addj_run.py check | run --launch [--part ...]`.** It refuses to fly unless all of these hold:
- `--launch` is given;
- the interpreter is the archive interpreter;
- the full and part hashes match;
- the manifest and matched-mission checks pass;
- no J seed has been flown (unless resuming its own folder);
- Addendum K is registered.

Today `check` reports one refusal (K not registered), and `run` without `--launch` exits.

**`addj_analysis.py test | dry`.** It implements J4 / J5:
- HJ1 / HJ1b: exact one-sided McNemar, seed-cluster CI, Holm over two, the meaningful rule;
- HJ1c: Holm over four;
- HJ3: two-sided, Holm over five;
- HJ4: Holm over two;
- reported-only: per mass, subsets, secondary metrics, RMSE over completed missions, failure-inclusive and up to failure, paired
  RMSE, and the AdaptiveQuadBench summary.

**Dev dry run** (`addendum_J_analysis_dev_dry_run.md`, clearly labelled).
- It runs end to end on stand-ins: damping-factorial development flights, envelope Stage M2 and the development grasp test sets.
- Its HJ1b counts (+27 / -17) reproduce the development NMPC-tracking comparison quoted in the J draft, which cross-checks the
  pairing.

<!-- Cups_Y1106 -->
