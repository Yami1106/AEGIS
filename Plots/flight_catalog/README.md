# Flight catalog: what replaced the 75 GB of raw capstone data

On 2026-12-25 the raw simulation files in `../Capstone_local_files/` (next to this repository, never in git) were deleted to free disk space.
This folder records every one of the 291,159 flights and says how to fly any of them again. **If you are an agent, start here.**

You rarely need the raw flights. The results are already in git:

| Question | Read |
|---|---|
| Final results of AEGIS | `Plots/AEGIS/`, `Plots/envelope/addendum_K_analysis.md`, `Plots/benchmark/addendum_J_results.md` |
| General benchmark, AdaptiveQuadBench, mass estimation, handling | `Plots/benchmark/*.md` |
| Internal audit of V4, heading recovery | `Plots/v4_internal/`, `Plots/v4p/`, `Plots/medium_payload/` |
| Early studies (damping, Neural-Fly, proof) | `Plots/*.md`, `Plots/proof/` |
| How the project developed, what was rejected | `VERSION_HISTORY.md` on branch `versions`; `PREVIOUS_WORK.md` here |

## Files here

| File | Content |
|---|---|
| `<folder>.csv.gz` | One row per flight: controller, path, load, seed, wind, settings id, outcome, error, tilt, grip, SHA-256 of the 100 Hz log |
| `configs.json.gz` | The 7,177 distinct settings (`params`, `pert`); the `config` column is an index into it |
| `folders.csv` | One row per folder: number of flights, % finished, % delivered, seeds, winds |
| `LOG_SUMMARY.md`, `run_logs.tar.xz` | One line per run log; the full logs |
| `refly_check.json` | The re-flight test below, flight by flight |
| `small_results/`, `adaptivequadbench_results_and_logs.tar.xz`, `coupled_nmpc_results.tar.xz` | Small result files that existed only on the laptop |
| `PREVIOUS_WORK.md`, `previous_work_src/` | Summary and source of the work before AEGIS |
| `env_*.txt` | Package versions of the two Python environments |

## Flying a flight again

```
python Code/aegis/flight_catalog.py setup                              # once: puts the trained models where the code reads them
python Code/aegis/flight_catalog.py find addk/primary 5                # look flights up
python Code/aegis/flight_catalog.py refly addk/primary --limit 5       # paper/ flights
python Code/aegis/refly_older.py extra_reach_flights --limit 2         # everything else; no argument lists the families
```

Both tools compare each new log with its fingerprint and print `"identical": true` or `false`. One flight takes 5 to 30 s per core. All of
them would take roughly 1,500 core-hours, so fly only what you need. Report scripts that read many raw flights
(`addk_analysis.py`, `figures.py`, ...) need their folders flown first; `folders.csv` gives the counts.

### Which environment

The physics engine version changes the result, so the version matters:

| Flights | Environment |
|---|---|
| Everything except the next row | `aerial-contact`: Python 3.14.6, MuJoCo 3.16.0, numpy 2.5.4 (`env_aerial-contact_py3.14.6.txt`) |
| `paper/v4i/` (exploratory study) | Python 3.10.8, MuJoCo 3.3.5, numpy 2.1.2 (`env_mujoco335_py3.10.8.txt`); on the laptop `~/genesis_env` |

Two settings differ from the obvious ones. `paper/w1_dev/` needs `refly_older.py`, because its code only exists on its own branch.
`paper/benchmark/` runs at commit `bba8a77` or `fb5490d`: **on the current `main`, `benchmark.py` fails for its own paths** (hover, agile
circle, ...), because `harness._restore_globals` now also resets `path_reference`. The published benchmark numbers are not affected.

## What was tested before deleting

- One flight from each of 131 folders was flown again on `main`: 115 were bit-identical.
- Of the other 16, ten in `paper/v4i/` and four in `paper/w1_dev/` became bit-identical with the environment or code named above
  (`repro_old`, `repro_rj` and `sanity` included).
- The last two are in `paper/yaw_fix/`. Their tracking errors agree to every digit in the catalog. A third flight from the same study was
  compared in full and differs only by rounding (4.8e-7 at most).
- Older studies: 1 to 4 flights of every family and of every main benchmark controller were bit-identical with `refly_older.py`.

This is a sample, not a re-flight of all 291,159.

## What cannot be flown again exactly

| Data | Why | What was kept |
|---|---|---|
| `payload_mass_flights`, `payload_tail_flights`, `payload_anchor_flights` (1,184 flights), `extra_reach_flights/lock` (30) | The scripts were never committed, or the settings are not known | Raw files, on the laptop: `D:\Downloads_Recovery\capstone_not_regenerable\` |
| Trained models (Neural-Fly, grasp mass estimator, RL) | Training is not repeatable bit for bit | The models: `Code/paper/models/trained_inputs/`, `previous_work_src/rl_arm_policies/` |
| `paper/v4i/archive_invalid/ours_yaw_damp_torque_osc_w2_zigzag_0.5kg_seed308.npz` | The file was already corrupt | Nothing |
| Timing columns (`ctrl_us`, `ctrl_ms_*`) | They depend on the computer | Averages in the reports |
| AdaptiveQuadBench | Separate simulator | Results and logs here; setup for MPC in the private repository `Yami1106/wsl-genesis-recovery` |

<!-- Cups_Y1106 -->
