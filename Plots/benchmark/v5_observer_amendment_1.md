# V5 stage 1, amendment 1: execution only (Nov 28, 2026, 23:30 EST)

Approved by the user before this amendment was written. It was committed before the revised execution (`Code/paper/v5_run.py`) started.

**State when written:**
- **Completed:** V4's 800-mission delivery set (797 flown, 3 in progress) and 129 flights of the first candidate (K_free 10, c 0.1, heaviest parcels not prioritised).
- **Not yet flown:** any other candidate flight, the general cells and the battery.
- All completed flights are kept and used.

**Unchanged:**
- Candidates, seeds and conditions.
- The non-inferiority criteria N1–N6 and the selection and stop rules of `v5_observer_protocol.md`.

## Changes

1. **K_free = 20 is not flown in MuJoCo.**
   - With the arm attached, the observer gain is min(K_free, c × ω_fixed).
   - Over all 80 validation flights and every phase (0–20 s, before and after the grasp, both paths), max ω_fixed = 13.5 rad/s. So c × ω_fixed ≤ 5.4 /s < 10, and K_free never binds.
   - The K_free = 10 and K_free = 20 versions of each c are the same controller in MuJoCo. This is checked by flying representative pairs bit for bit: 3 missions × c ∈ {0.1, 0.4}, including heavy parcels, the grasp and the zigzag.
   - Their MuJoCo results are reported as identical to the K_free = 10 twin. On AdaptiveQuadBench (no arm) K_free matters, and both stay separate there.
   - If any pair is not bit-identical, the K_free = 20 candidates are flown as committed.
2. **Interleaved, heaviest-first order.** The delivery missions of the three distinct candidates are flown interleaved, heaviest parcels first, in batches of 280 flights.
3. **Deterministic early rejection.**
   - After each batch, a candidate is stopped only when no outcome of its remaining missions could satisfy the committed criteria.
   - Best case assumed for the remaining missions: every one delivered, completed and without threshold exceedance.
   - Checks:
     - N1: count ≥ V4 − 8, and the bootstrap lower bound > −2.5 points. The bound is computed on the best-case completion; it can only rise with more deliveries.
     - N2: the same on heavy parcels (−6; −5 points).
     - N3: exceedances already > V4 + 8.
     - N4: best-case completion < V4 − 4.
   - No probability-based futility rule is used.
4. **Survivors only for cells and battery.** General cells (N5) and the disturbance battery are flown only for candidates not rejected.
   - The battery is always flown for V4, INDI and L1.
   - Rejected candidates are reported as "not evaluated" for the cells and battery, and their delivery counts are shown only over the missions flown before rejection.
5. **Battery diagnostic log.** Battery flights of our controller carry the diagnostic log, which was verified bit-identical. It is used to score the torque estimate against the applied external torque.

## AdaptiveQuadBench MPC / L1-MPC (development seed 7)

- **Problem:** acados 0.6 rebuilds the solver in each trial, and the build lock serialised the workers. The first seed-7 run made no progress in 14 minutes, so it was stopped; no cell had been written.
- **Change:** each WSL worker now runs from its own copy of the benchmark tree (`~/aqb_wsl/w0`–`w3`, code only). Each copy has its own controller folder, so its own acados build folders and lock. The jobs are split between workers with `--shard i/4`.
- **Unchanged:** the controllers' code and settings.
- **Check before the full run:** the first trials of four stored seed-42 cells (MPC and L1-MPC; no-disturbance, torque, model uncertainty and payload) are re-flown from four copies in parallel. Every recorded metric must match the stored results exactly: RMSE, heading, maximum deviation, saturation and the three success flags.
- **If the check fails:** the original serialised setup is used.
<!-- Cups_Y1106 -->
