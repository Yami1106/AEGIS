# AEGIS reproducibility package

**Controller identity.** AEGIS = canonical V4 + gradual heading recovery (implementation `wh_gov`, 60 deg). The single runtime difference
is `"wind_heading": true` -> `"v4i": {"wind_heading_r": {"governor_deg": 60.0}}`. Manifests: `Plots/benchmark/V4G_manifest.json`
(AEGIS, SHA-256 LF ed16b669...) and `Plots/benchmark/addendum_J_v4_manifest.json` (canonical V4, b3b18fad...). Name mapping:
`Plots/AEGIS/AEGIS_name_mapping.md`. Internal identifiers are unchanged so that job-list hashes and bit-for-bit reproduction hold.

## Environment
- Flights: Python 3.14.6 + MuJoCo 3.16.0 (`env/aerial_contact_pip_freeze.txt`). Bit-for-bit reproduction needs this build; another
  MuJoCo build flips about 10 of 120 outcomes.
- AdaptiveQuadBench: commit d4c2738, RotorPy 07e6e2c (`env/aqb_pip_freeze.txt`, `env/aqb_requirements_pinned.txt`); MPC and L1-MPC run in
  WSL with acados (`env/aqb_pip_freeze_wsl.txt`).
- Raw flight files (about 215,000 `.npz`) are not included. `Plots/AEGIS/AEGIS_raw_data_index.json` gives each folder's file count and
  digest; the archival package lists every file's SHA-256.

## Reproducing each principal claim
| Claim | Command (repository root, archive interpreter) | Output |
|---|---|---|
| K primary, S1, C, D (canonical V4) | `Code/paper/addk_run.py --launch` then `Code/paper/addk_analysis.py` | `Plots/envelope/addendum_K_analysis.md` |
| K9: AEGIS vs V4 and competitors | `Code/paper/addk_run.py --launch --whgov`, then the analysis above | same file, section K9 |
| Validity gates | `Code/paper/addk_run.py --launch --gates-only` | `Plots/envelope/addendum_K_gates.json` |
| J (HJ1, HJ1b, HJ1c, HJ3, HJ4) | `Code/paper/addj_run.py run --launch`, then `Code/paper/addj_analysis.py test` | `Plots/benchmark/addendum_J_results.md` |
| AdaptiveQuadBench seed 2026 | `Code/paper/aqb_eval.py cells|when2fail|delay|report --seed 2026` (AQB venv) | `Plots/benchmark/independent_benchmark_aqb_seed2026.md` |
| Heading replication (development) | `Code/paper/v4i_hrep.py` | `Plots/medium_payload/heading_replication_results.md` |
| Pre-registration verification | `Code/paper/final_verification.py` | `Plots/benchmark/final_preregistration_verification.md` |
| Results manifest, descriptive data, figures | `Code/aegis/results_manifest.py`, `k_descriptive.py`, `figures.py`, `diagrams.py` | `Plots/AEGIS/` |
| Claims audit | `Code/aegis/claims_audit.py` | `Plots/AEGIS/FINAL_CLAIMS_AUDIT_checks.json` |

The runners refuse to fly without `--launch` and check the interpreter, the job-list hashes (K 13f8694f..., K9 e652f00c..., J 65a80475...)
and the manifests first. Do not re-fly reserved seeds for new experiments: they are consumed by the registered evaluations.
<!-- Cups_Y1106 -->
