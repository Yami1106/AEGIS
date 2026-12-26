# Tracked copies of local-only reproducibility inputs

These files are read by the code from `../Capstone_local_files/` (outside git). Copies are kept here so they cannot be lost; the code
still reads the local originals (frozen paths, unchanged).

| File | Original location (read by) | SHA-256 |
|---|---|---|
| `nmpc_track_setting.json` | `Capstone_local_files/paper/nmpc_track_setting.json` (`addj_design.py`, `benchmark.py`; pinned in J / K) | `f40800a2b9b766700ee25510c15f421c6010124f9828a2814f9524c89f0a6c70` |
| `aqb_pip_freeze_windows.txt`, `aqb_requirements_pinned.txt` | `Capstone_local_files/adaptivequadbench/` (AdaptiveQuadBench venv, Windows) | - |
| `aqb_pip_freeze_wsl.txt`, `aqb_wsl_env.sh` | same (MPC / L1-MPC environment in WSL: `~/aqb_wsl`, acados) | - |

To restore a lost original: copy the file back to its original location.

<!-- Cups_Y1106 -->
