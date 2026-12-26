# Compute profiles and GPU acceleration (Nov 28 2026)

## How to switch

    python Code/paper/compute_profile.py status      # current profile, budget, flights running, free RAM, ML device
    python Code/paper/compute_profile.py low         # ~35 %: 8 of 24 logical CPUs, while you work
    python Code/paper/compute_profile.py balanced    # ~60 %: 14 of 24 (default)
    python Code/paper/compute_profile.py max         # 100 %: 24 of 24, only when asked

The choice is saved in `../Capstone_local_files/compute_profile.txt`. Running experiments pick it up at their next flight; there is no
restart, and no flight is lost. A pipeline started with a larger `--workers` is capped at the budget. To queue experiments, use
`python Code/paper/run_queue.py name1 name2 ...`.

## Audit (before the change)

- **What used the CPU.** Every MuJoCo flight is one single-threaded Python process; nothing else was heavy. Up to four pipelines ran
  at once, each sizing its own pool (10 + 8 + 4 workers, with 10 more queued). Together they kept 22+ of the 24 logical CPUs busy:
  99 % sustained.
- **Thread oversubscription: none.** The harness already sets OMP/OpenBLAS/MKL threads to 1 before NumPy loads; checked inside a
  spawned flight worker (OpenBLAS 1 thread). The new profile also sets NUMEXPR and VECLIB to 1, and runs workers at below-normal priority.
- **GPU access.** The RTX 5060 Laptop GPU (8 GB, driver 592) is visible in Windows (PyTorch 2.14.1+cu130, CUDA available) and in WSL
  Ubuntu-22.04 (`nvidia-smi`).
- **Must stay on the CPU: the flight simulation itself.**
  - Each control step runs Python controllers, state estimators and the analytic weighing, which call MuJoCo on separate nominal models.
  - The plant model is changed during a flight (parcel mass at the grasp, internal-mass springs, applied forces).
  - **MJX** needs JAX (not installed), runs in float32 by default, uses its own solver, and needs every controller rewritten as JAX code.
  - **MuJoCo Warp** has the same porting cost.
  - Neither gains anything without thousands of parallel, fully GPU-resident environments. Numerical equivalence with our float64
    flights could not be shown without that port, so the simulation was not migrated, as instructed.
- **Moved to the GPU:** the neural-network (MLP) and XGBoost training in `grasp_ml.py`. Both detect CUDA automatically and fall back
  to the CPU with limited threads. Ridge regression and the residual model are tiny numpy computations; transfer overhead would make
  them slower on the GPU, so they stay on the CPU. Any future RL training (stable-baselines3 PPO) should use the same `gpu()` check.
- **Memory.** A flight does not start while free RAM is below 3 GB. During every run below, free RAM stayed above 14 GB, so there was no paging.

## Sustained load after the change

Two pipelines (the ML delivery test and the damping protocol check) running together under balanced:
- CPU 62.8 % mean, 90th percentile 64.4 %;
- exactly 14 flights at a time (the shared budget);
- free RAM 14.8 GB.
Before the change, the same work ran at 99 %.

**Correctness.** No experiment was restarted from scratch.
- The four running pipelines were stopped and resumed from their saved flights, and the 1150 most recent result files were checked:
  none was corrupt.
- Seeds, controller parameters, time steps, sensor models, scoring and protocols are unchanged; V4 is untouched.
- Re-flown flights are bit-identical to the originals (below).

## Simulation (28 full flights already on disk; idle machine)

| Setting | Pool | Wall time (s) | Flights / min | CPU mean (%) | CPU 90th pct (%) | Free RAM min (GB) | Logs identical to the stored originals |
|---|---|---|---|---|---|---|---|
| previous (22 workers, normal priority, no budget) | 22 | 36 | 47.1 | 67 | 96 | 15.2 | 28 of 28 |
| balanced profile | 14 | 38 | 44.3 | 60 | 65 | 15.9 | 28 of 28 |
| low profile | 8 | 59 | 28.7 | 33 | 38 | 16.4 | 28 of 28 |

## ML training (rapid mass estimation data, 100 ms features: 1400 x 308 training, 880 test)

| Model | Device | Train time (s) | Test MAE (g) | Max prediction difference vs CPU (g) | GPU util mean (%) | GPU memory max (MiB) | CPU mean (%) |
|---|---|---|---|---|---|---|---|
| MLP (5-net ensemble, 400 epochs) | cpu | 4.1 | 20.6 | 0.0 | 0 | 1084 | 18 |
| MLP (5-net ensemble, 400 epochs) | cuda | 2.4 | 20.8 | 4.1 | 15 | 1194 | 9 |
| XGBoost (CV over depth 3/6 + final fit) | cpu | 45.4 | 18.0 | 0.0 | 16 | 1221 | 7 |
| XGBoost (CV over depth 3/6 + final fit) | cuda | 12.6 | 18.1 | 30.7 | 60 | 1375 | 9 |
<!-- Cups_Y1106 -->
