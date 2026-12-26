# Addendum K design check (no flight run)

Script `Code/paper/addk_design.py`; all assertions passed when this file was written.

## 1. Seeds

- K uses seeds 24000-24799 only: the 800 primary seeds are each used by exactly one (gust level x mass) cell (seed = 24000 + 40 x cell + replicate); S-x1 and S-dist reuse primary seeds (see 3).
- No overlap with any reserved or planned range: Addendum J MuJoCo; AdaptiveQuadBench; MuJoCo held-out 23000-23029; MuJoCo held-out 1300-1319; MuJoCo held-out 1400-1439; grasp 4000-4009; heading replication (planned) 360-399; heading replication (planned) 1100-1119.
- No overlap with any seed flown so far: 360 distinct seeds appear in flight-file names under `Capstone_local_files/paper` (development seeds 200-3009 and others, maximum 3009); none is in 24000-24799.

## 2. Matched missions

- Within every matched mission all configurations have the identical path, load key, seed, gust level, parcel mass and disturbance / offset settings (`parcel_mass`, `payload_com`, `steady`, `torque_dist`, `motor_err`); only controller parameters and mission layer differ.
- Every V4 job passes `envelope_dev.canonical_ok` (the canonical V4 of Addendum J, J1) with only mission keys added.
- Jobs: 14120 in total: primary 11200, S-x1 2200, S-dist 720. Every job writes a distinct file.
- SHA-256 of the sorted job list (each job as JSON: output folder, method, path, load key, seed, gust level, controller parameters, perturbation, tag): `13f8694fb9eb417d37df395825b823ea671e942b50f1053854589766df601708` (equal to the registered core hash). The registered K is executed with exactly this list.
- **Optional set K9 (separate hash, not in the core):** V4 + wh_gov on the 1600 primary matched missions, 1600 jobs, SHA-256 `e652f00c6c8a4983acdafb80903d13bc47ccbbaa70036f7394b57e87c4d842cd`. Each job is the canonical V4 job of its mission with harness `wind_heading` replaced by the replica hook `v4i: wind_heading_r (governor 60 deg)`; identical mission fields and controller parameters; every job passes `v4i_manifest.verify` (the K9.2 difference).

## 3. Random streams

| Stream | Seed | Draws |
|---|---|---|
| robot + wind | F | body and link masses, motor time constants and gains, mixer, torque constant, CoM offset, then the OU gust sequence (scaled by the gust level) |
| sensors | F + 1 | measurement noise and biases |
| bench calibration | F + 3 | calibration reading noise and the first bench arm motion |
| bench calibration, second arm motion | F + 10 | random arm poses of the calibration-weight phase (`calibrated_load.bench_calibrate`, seed + 7 x phase) |
| offset angle | F + 555 | direction of the payload offset (S-dist offset / combined) |
| torque disturbance | F + 777 | axes and frequency (S-dist torque / combined) |
| motor errors | F + 991 | extra motor gain errors (S-dist combined) |
| random arm motion | raw seed | replaced by the deterministic reach posture before the flight (checked in 4) |
| velocity noise | constant 0 | inactive: noise level 0 (checked in 4) |

F = 10000 x seed + 500 + 10 x path index + load-key index. Distinct seeds differ by >= 10000 - 14 in F and the largest offset is 991, so missions of different seeds share no stream. The two paths of one seed differ by 10 in F, which equals exactly one difference of offsets (10 - 0). Hence:
- the 1600 primary missions use 10400 distinct stream seeds; missions of different seeds share no stream;
- **one residual link inside each seed:** the line mission's second bench-calibration arm motion (F_line + 10) draws from the same stream as the zigzag mission's robot + wind stream (F_zigzag = F_line + 10), for all 800 seeds. The draws serve different purposes (random calibration poses vs robot parameters and gusts), so the dependence is expected to be negligible, but it is real and cannot be removed without editing a core file. **The two paths of one seed are therefore treated as one cluster of two matched missions** (800 clusters) in every bootstrap; the analysis unit stays the matched mission (seed x path);
- each S-x1 mission is the x1.5 primary mission of the same seed and path flown at gust level x1 (same robot, same gust shape, smaller amplitude); each S-dist mission is the x2 primary mission of the same seed and path with its disturbance added. Cross-set links: {'primary->S-x1': 1300, 'primary (other path)->S-x1': 100, 'primary->S-dist': 1560, 'primary (other path)->S-dist': 120}. They create no dependence inside any set; the envelope fits that pool S-x1 with the primary set cluster on the seed.

## 4. Instrumented construction (no physics step)

Every `numpy.random.default_rng` seed requested while building and perturbing the environment:

| Set | Path | Seed | Gust | Condition | Configurations | Stream seeds requested | Arm reference (wrapped) |
|---|---|---|---|---|---|---|---|
| primary | line | 24000 | x1.5 | none | 6 (V4, NMPC + DOB (tuned) + prior03_w, INDI (tuned) + prior03_w, L1 (tuned) + prior03_w, Neural-Fly (tuned) + prior03_w, PID + I (tuned) + prior03_w) | 0, 24000, 240000501, 240000502, 240000504, 240000511 | ArmSchedule (PostureMotion) |
| primary | line | 24000 | x1.5 | none | 5 (NMPC + DOB (tuned), INDI (tuned), L1 (tuned), Neural-Fly (tuned), PID + I (tuned)) | 0, 24000, 240000501, 240000502, 240000504, 240000511 | PostureMotion |
| primary | zigzag | 24000 | x1.5 | none | 6 (V4, NMPC + DOB (tuned) + prior03_w, INDI (tuned) + prior03_w, L1 (tuned) + prior03_w, Neural-Fly (tuned) + prior03_w, PID + I (tuned) + prior03_w) | 0, 24000, 240000511, 240000512, 240000514, 240000521 | ArmSchedule (PostureMotion) |
| primary | zigzag | 24000 | x1.5 | none | 5 (NMPC + DOB (tuned), INDI (tuned), L1 (tuned), Neural-Fly (tuned), PID + I (tuned)) | 0, 24000, 240000511, 240000512, 240000514, 240000521 | PostureMotion |
| primary | line | 24527 | x2.5 | none | 6 (V4, NMPC + DOB (tuned) + prior03_w, INDI (tuned) + prior03_w, L1 (tuned) + prior03_w, Neural-Fly (tuned) + prior03_w, PID + I (tuned) + prior03_w) | 0, 24527, 245270503, 245270504, 245270506, 245270513 | ArmSchedule (PostureMotion) |
| primary | line | 24527 | x2.5 | none | 5 (NMPC + DOB (tuned), INDI (tuned), L1 (tuned), Neural-Fly (tuned), PID + I (tuned)) | 0, 24527, 245270503, 245270504, 245270506, 245270513 | PostureMotion |
| primary | zigzag | 24527 | x2.5 | none | 6 (V4, NMPC + DOB (tuned) + prior03_w, INDI (tuned) + prior03_w, L1 (tuned) + prior03_w, Neural-Fly (tuned) + prior03_w, PID + I (tuned) + prior03_w) | 0, 24527, 245270513, 245270514, 245270516, 245270523 | ArmSchedule (PostureMotion) |
| primary | zigzag | 24527 | x2.5 | none | 5 (NMPC + DOB (tuned), INDI (tuned), L1 (tuned), Neural-Fly (tuned), PID + I (tuned)) | 0, 24527, 245270513, 245270514, 245270516, 245270523 | PostureMotion |
| S-dist | zigzag | 24230 | x2 | combined | 2 (V4, NMPC + DOB (tuned) + prior03_w) | 0, 24230, 242300511, 242300512, 242300514, 242300521, 242301288, 242301502 | ArmSchedule (PostureMotion) |
| S-dist | zigzag | 24230 | x2 | combined | 1 (L1 (tuned)) | 0, 24230, 242300511, 242300512, 242300514, 242300521, 242301288, 242301502 | PostureMotion |

Result: identical stream seeds for every configuration of a matched mission; only the expected seeds appear (F and its offsets, the raw seed for the discarded random arm motion, and 0 for the inactive velocity noise); the random arm motion is never the arm reference at take-off.

<!-- Cups_Y1106 -->
