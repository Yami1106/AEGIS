# 11. Reproducibility

## 11.1 Repository and commits
| Item | Value |
|---|---|
| Repository | https://github.com/Yami1106/Capstone_Ashish_Sahil (branches: `main`, `versions`; 23 `archive/*` tags) |
| Frozen canonical V4 | commit `a5c377d`; frozen files pinned by blob hash (`config.json`, `harness.py`, `experiments.py`, `v4i_hooks.py`) |
| Addendum J registration | `75d167f`; J-A1 and Addendum K registration `84b4b77` (Nov 30 2026 09:24 EST) |
| K results | `7408efb` (analysis), K9 sanity and manifests in `Plots/benchmark/V4G_manifest.json` |
| J results | `c29ab4e` (AQB line updated in `b2578dc`) |
| Heading replication protocol / results | `b6a448a` / `Plots/medium_payload/heading_replication_results.md` |
| Validated simulator/controller commit | `b2578dc` (every frozen file byte-identical in `main`) |
| Documentation | `772c601` (stage 5), merged into `main` (`8327c55`) |
| This evidence package | built by `Code/aegis/ieee_evidence/build_package.py` on `main`; commit recorded in the repository history |
| History archive | branch `versions` (`VERSION_HISTORY.md`, `ARCHIVE_MANIFEST.json`, `restore_version.py`) |

## 11.2 Environment
- **Flights (archive interpreter):** Python 3.14.6, MuJoCo 3.16.0, numpy 2.5.4, scipy 1.18.1, casadi 3.8.2 (IPOPT), torch 2.14.1, stable-baselines3
  2.9.0, gymnasium 1.4.0, matplotlib 3.11.2 — full list `source_code/Plots/AEGIS/env/aerial_contact_pip_freeze.txt`,
  `source_code/Code/requirements_aerial_contact.txt`.
- **AdaptiveQuadBench:** commit `d4c2738`, RotorPy fork `07e6e2c` (`aqb_pip_freeze.txt`, `aqb_requirements_pinned.txt`); MPC and L1-MPC in WSL
  Ubuntu 22.04, Python 3.10, acados v0.6.1-11 (commit 7432ad4), CasADi 3.6.7 (`aqb_pip_freeze_wsl.txt` in the repository).
- **Controller configurations:** `source_code/Code/paper/config.json`, `experiments.V4_PERT` (in `source_code/Code/paper/experiments.py`),
  `source_code/Plots/benchmark/V4G_manifest.json` (AEGIS), `addendum_J_v4_manifest.json` (V4), `specialised_tuning.json` (competitors),
  `nmpc_track_setting.json` (J's NMPC tracking setting).

## 11.3 Commands (repository root, archive interpreter)
| Purpose | Command | Output |
|---|---|---|
| Check AEGIS / V4 build (no flight) | `python Code/aegis/run_aegis.py --check` | manifest check; refuses reserved seeds |
| K primary (V4) | `python Code/paper/addk_run.py --launch` | `Capstone_local_files/paper/addk/` |
| K9 (AEGIS) | `python Code/paper/addk_run.py --launch --whgov` | same |
| Validity gates | `python Code/paper/addk_run.py --launch --gates-only` | `Plots/envelope/addendum_K_gates.json` |
| K analysis | `python Code/paper/addk_analysis.py` | `Plots/envelope/addendum_K_analysis.{md,json}` |
| J flights / analysis | `python Code/paper/addj_run.py run --launch`; `python Code/paper/addj_analysis.py test` | `Plots/benchmark/addendum_J_results.{md,json}` |
| AdaptiveQuadBench | `python Code/paper/aqb_eval.py {cells,when2fail,delay,report} --seed 2026` (AQB venv) | `independent_benchmark_aqb_seed2026.md` |
| Heading replication | `python Code/paper/v4i_hrep.py` | `heading_replication_results.md` |
| Descriptive data, figures | `python Code/aegis/k_descriptive.py`; `figures.py`; `diagrams.py` | `Plots/AEGIS/` |
| This package | `python Code/aegis/ieee_evidence/build_package.py [--skip-traj]` | `Plots/AEGIS/AEGIS_IEEE_Report_Evidence.zip` |

The runners refuse to fly without `--launch` and verify the interpreter, job-list hashes (K `13f8694f…`, K9 `e652f00c…`, J `65a80475…`)
and manifests first. **Do not re-fly reserved seeds for new experiments.**

## 11.4 Stored results and seed manifests
- Raw flight files (~215,000 `.npz`) are outside the repository in `../Capstone_local_files/paper/` (`harness.OUT`); folder counts and
  digests in `Plots/AEGIS/AEGIS_raw_data_index.json`; per-file SHA-256 in the archival package
  (`Capstone_local_files/AEGIS_Reproducibility_Archive.zip`) and the backup manifest.
- Registered job lists are generated deterministically by `addk_design.py` / `addj_design.py` and hash to the values above; seed rules in
  `benchmark_protocol.md` §6.5 and `PREREGISTRATION.md` K2, J3.
- Seed allocation summary: `benchmark_protocol.md` §6.2.

## 11.5 Known reproducibility limitations
- Bit-for-bit reproduction requires MuJoCo 3.16.0 (archive interpreter); MuJoCo 3.3.5 flips ≈10 of 120 outcomes (the V4 internal study
  ran in both and reports both).
- Raw data are local (not in the repository); without them the analyses cannot be recomputed, only the reported JSON re-checked.
- The K core needs ~14,120 flights (+1,600 AEGIS); J 15,600; on 12 workers this took hours.
- AdaptiveQuadBench MPC/L1-MPC need WSL + acados; acados solver naming required a build lock (no change to computations).
- The LaTeX report has not been compiled locally (Overleaf route); `Code/aegis/latex_lint.py` passes.
- Neural-Fly and RL training are stochastic (seeded); retraining reproduces the procedure, not necessarily identical weights unless the
  same library versions and seeds are used. The frozen RL policy used in Addendum E is `Code/paper/models/rl_armcap_policy_2M.npz`.

<!-- Cups_Y1106 -->
