# NMPC + DOB diagnostic (development seeds 310-311; 16 delivery missions per setting)

Solver: IPOPT via CasADi, warm-started, max 40 iterations, every 20 ms. 'Leaves 1 m' = first time the vehicle is more than 1 m from the path (or floor contact).

| Setting | Delivered | Completed | Median time it leaves 1 m (s) | Median RMSE 2-5 s, before the grasp (cm) | Median max deviation before the grasp (cm) | Solves | Mean iterations | Solves at the 40-iteration cap | Return statuses |
|---|---|---|---|---|---|---|---|---|---|
| frozen (config.json) | 3 of 16 | 3 | 8.4 | 33.5 | 51.5 | 16000 | 5.1 | 0 | {'Solve_Succeeded': 16000} |
| tracking (nmpc_track_setting.json) | 11 of 16 | 11 | 11.5 | 15.1 | 24.4 | 15280 | 5.0 | 0 | {'Solve_Succeeded': 15280} |

## NMPC tracking setting on the damping-factorial development missions (seeds 310-319, 200 missions, both paths, five loads, gusts x1/x2)

| Configuration | Delivered | Completed | Median tracking (cm) | Rotor saturation (%) | vs V4: rescued / lost (p) |
|---|---|---|---|---|---|
| NMPC + DOB, tracking setting (own zeta 0.82) | 141 | 177 | 27.7 | 1.33 | +17 / -27 (0.174) |
| NMPC + DOB, frozen, conventional damping | 40 | 47 | 48.1 | 1.14 | +1 / -112 (2.2e-32) |
| NMPC + DOB, frozen, inertia-scaled damping | 37 | 46 | 48.0 | 1.15 | +1 / -115 (2.82e-33) |
| L1, inertia-scaled damping | 129 | 155 | 16.2 | 1.44 | +12 / -34 (0.00164) |
| INDI, inertia-scaled damping | 122 | 156 | 17.9 | 1.58 | +12 / -41 (8.17e-05) |
| V4, inertia-scaled damping (zeta 0.25) | 151 | 187 | 12.1 | 3.28 | - |

The tracking setting was chosen earlier on NMPC's own tuning seeds (lowest median tracking error among settings within 5 flights of its best finisher), so NMPC had a tuning opportunity like every other controller; the frozen setting is kept and reported as historical. The tracking setting is the most competent NMPC configuration found on development data.
<!-- Cups_Y1106 -->
