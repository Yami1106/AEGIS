# Final pre-registration verification: Addendum K (with K9 / V4-G) and Addendum J amendment J-A1

Script `Code/paper/final_verification.py` (reads files only; flies nothing). Every line below is an assertion that passed.

## 1. Interpreter

- C:\Users\Yami\.venvs\aerial-contact\Scripts\python.exe: Python 3.14.6, MuJoCo 3.16.0, numpy 2.5.4, scipy 1.18.1.

## 2. Configuration manifests

- Canonical V4: `addendum_J_v4_manifest.json` SHA-256 (LF) `b3b18fad30e97e09e28d764969399edccd6b934e2bc5b72f8d1140e8a89176cb` (registered value).
- V4-G: `V4G_manifest.json` SHA-256 (LF) `ed16b6697f74845ddf2b50ac774440e9db84983b3e9f40ee29e0a0719ef7d7d1`; its runtime settings equal canonical V4's with exactly `wind_heading` replaced by `v4i: {wind_heading_r: {governor_deg: 60}}`; same commit and `config.json` settings.
- Replica sanity (4 development flights): governor off reproduces two stored canonical-V4 flights, 60 deg governor reproduces two archived replication flights, all bit for bit.
- Logging hook `v4p_log` (J-A1 I7): two development flights re-flown without it are bit-identical to the stored flights flown with it.

## 3. Job lists (SHA-256 of the sorted JSON job encodings)

| Set | Jobs | SHA-256 |
|---|---|---|
| K core (registered) | 14120 | `13f8694fb9eb417d37df395825b823ea671e942b50f1053854589766df601708` |
| K part addk/S-dist | 720 | `8e01b91d4cad8db854e83333468c91e929a17cea48163eccc9abea41b562571f` |
| K part addk/S-x1 | 2200 | `745fc99eaa66ab718cc50911e10c09a9f5fe746d37d27f2d0a22564d5bbfcb73` |
| K part addk/primary | 11200 | `79eb3b87f30a9a747fc4b2c2a685f4252286a464f591d04286d6ace7414abe8b` |
| K9 V4-G (registered separately) | 1600 | `e652f00c6c8a4983acdafb80903d13bc47ccbbaa70036f7394b57e87c4d842cd` |
| J (registered with J-A1; unchanged by J-A1) | 15600 | `65a8047528ef08022af19a4a616912ed9796d6f4e1dd91502b511dd75665ab05` |
| J part core | 8800 | `9b285456f169d9f7221f41921debd00cb5ef42fe6dff8fcd44a9a9be856eb549` |
| J part subsets | 3600 | `680d0bfee564357e169ea84a323d230a2575fdcf7c263f6b48cb03db134606cc` |
| J part grasp | 3200 | `95ca78bef52d4ea60d95fe2c593ab215c3a630fd6c8ba6db6dffca83ccce9f86` |

J-A1 changes no job definition (only analysis rules and documentation), so J's hash is unchanged; the I1 alternative (NMPC (B) zeta 0.5) would give `e91fc169...` and is not used.

## 4. Tuned-settings and data hashes

- `Plots/envelope/specialised_tuning.json (K3)`: `9518502da6830ac96b82f3b4d7fba42d4745e26b70f370d671f36c9c63a80071` (LF).
- `Plots/benchmark/damping_factorial_setting.json (J2)`: `e2ea43e442d7d64391adfac9900d7ba58da20c173611d823d2b39ea4c322927f` (LF).
- K3 settings, canonical JSON: `8720b75ed7950bee939d1e7eb61c19f333bc6b77d77d88e5f2513271d998b431`.
- `nmpc_track_setting.json` (local data folder; J's NMPC tracking setting, w_pos 10.22, w_acc 0.845, k_dob 4.56, zeta 0.8168): `f40800a2b9b766700ee25510c15f421c6010124f9828a2814f9524c89f0a6c70`.
- `Code/paper/config.json`: `5b0b613c865454db7dc4bf31a569cd81b49584193d7e4ed5122425cda6dc7560`.
- Mass-estimation training data (J-A1 I8; 3360 missions, seeds 2000-2029, four priors): `d096be0262a2fd1488464bd0c536c310b4fc36ff98ae7873ffdb0519dd835a3a`.

## 5. Seed separation

| Experiment | Reserved seeds |
|---|---|
| Addendum K core and K9 (V4-G) | 24000-24799 exactly (800 primary seeds; S-x1 and S-dist reuse primary seeds) |
| Addendum J core and subsets | 1600-1619 (J registered 1600-1639; 1620-1639 stay reserved, unused) |
| Addendum J mass split | 4000-4009 |
| AdaptiveQuadBench (J) | 2026 |

- Pairwise disjoint, and disjoint from the heading-replication seeds 360-399 / 1100-1119 (now flown development seeds).
- No reserved seed has been flown: 215094 flight files (360 distinct seeds) scanned under `Capstone_local_files/paper`; no `addk/` or `addj/` folder exists; AdaptiveQuadBench seeds flown so far: [7, 42].
- **Range discrepancy resolved:** the J design check previously tested overlap against 24000-25019 (an earlier K draft planned secondary sets on 24800-25019). The final K uses exactly 24000-24799; 24800-25019 are not used by K. J's check now uses K's exact seed set and still reports the old superset (no overlap with either).
- **Random streams across experiments:** every stream of a flight is seeded inside the block [10000 x seed, 10000 x (seed + 1)) (flight seed 10000 x seed + 500 + 10 x path + load index, offsets <= 991), so different experiments' seeds never share a stream.

## 6. Output files

- 15720 K + K9 output paths and 15600 J output paths, all distinct (no file is written twice).

## 7. Matched-mission pairing

- K primary: 1600 matched missions, each with V4, L1 (tuned) and NMPC + DOB (tuned) + prior03_w exactly once; 800 of them also with the other eight configurations exactly once. K9: each of the 1600 V4-G jobs matches exactly one canonical-V4 primary job.
- J (design check): 800 core missions x 11 configurations and 1200 subset missions x 3, identical mission fields, controller settings constant per configuration, output files unique.

## 8. Random-stream independence (design checks re-run on the merged code, Nov 30)

- K (`addendum_K_design_check.md`, unchanged byte for byte by the re-run): missions of different seeds share no stream; one residual link inside each seed (line F + 10 = zigzag F), so the two paths of a seed form one cluster (800 clusters).
- J (`addendum_J_design_check.json`): every wind realisation lies inside one seed; core 20 seed clusters, subsets 20, mass split 10.

## 9. Logged wind equality within matched missions

- Development evidence through K's harness route: in all 200 matched missions of the specialised benchmark, the logged true wind is identical across all 11 configurations over the common flown time.
- On K itself this is gate G3, checked after the run and before any result is read.

## 10. Analysis dry runs reproduce the development results

- K (`addendum_K_analysis_DEV_DRYRUN.md`): V4 142 vs L1 (tuned) 118 and vs NMPC + DOB (tuned) + prior03_w 128; discordant pairs 35 / 11 and 33 / 19; supplementary exact McNemar p 0.000268 / 0.0352 (the committed development values); development V4 w90 recomputed as 2.61 [2.29, 2.96] m/s.
- With the final cluster-aware rule on the 30 development clusters: HK-A clustered p 0.0142 (Holm 0.0285), CI [+2.2, +23.5] pp; HK-B clustered p 0.134, CI [-5.3, +19.6] pp, i.e. not established on development data, as already reported.
- J (`addendum_J_analysis_dev_dry_run.md`): every count, MAE and secondary table is identical to the previous dry run; only the p-values and CIs change to the cluster-aware rules (and HJ1b's previous 'meaningful: yes' while not supported is corrected to no).

**All checks passed.**

<!-- Cups_Y1106 -->
