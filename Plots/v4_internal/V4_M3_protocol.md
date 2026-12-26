# M3 (heading-integral anti-windup): larger paired development evaluation

Written 2026-11-29 after the user's request (M1 and M2 closed). Committed before any flight described here. Amendments only as dated
additions committed before the flights they affect.

## Configurations

- **Interpreter:** `C:\Users\Yami\.venvs\aerial-contact\Scripts\python.exe` (Python 3.14.6, MuJoCo 3.16.0), the archive interpreter.
- **V4:** canonical frozen V4 (`v4_manifest.json`: `ours` + `config.json` + `V4_PERT` + `prior03_w`), verified by
  `v4i_manifest.verify_jobs` before launch.
- **M3:** V4 with the heading integral replaced by its exact replica (verified bitwise identical with anti-windup off) with conditional
  integration. No integration in a step where the yaw request exceeds the yaw-last allocator's room and integrating would push it
  further out. Same t_i 0.5 s and clamp ±0.5 rad s. Nothing else changes.

## Missions (paired; new to this study)

Development seeds 300-304 and 315-319 (never used for M3 before; 300-309 were V4's original tuning seeds, flown identically by both
arms). Both paths. Masses 0.1, 0.2, 0.3, 0.4, 0.5 kg.

| Condition | Wind | Missions per arm |
|---|---|---|
| nominal | gusts x2 | 100 |
| torque_const 0.10 N m | gusts x2 | 100 |
| torque_osc 0.10 N m, 0.5-3 Hz | gusts x2 | 100 |
| combined (torque, motor +-10 %, 3 cm offset) | gusts x2 | 100 |
| crosswind: steady 2 m/s along +y | + gusts x1 | 100 |
| nominal | gusts x1 | 100 |
| heavy priority: nominal, 0.4 and 0.5 kg only | gusts x3 | 40 |
| no payload | gusts x1 | 20 |

Total: 640 payload + 20 no-payload missions per arm, i.e. 1320 flights.

## Metrics

- **Primary:** delivered (completed and the payload acceleration threshold of 0.5 g for 50 ms never exceeded; score.py, 1 m rule) over
  the 640 payload missions.
- **Key secondary (heavy priority):** delivered 0.4 + 0.5 kg (240 missions).
- **Reported:**
  - light (0.1-0.2), medium (0.3) and heavy (0.4-0.5) delivery;
  - completion; path end reached (within 0.15 m by 20 s); mission duration;
  - payload acceleration threshold exceedances;
  - position RMSE, with failed flights counted as 1 m after the failure, and on missions both arms complete;
  - attitude (tilt) tracking error;
  - rotor saturation (pre-failure part of the flight, plus whole flight for continuity);
  - energy (integral of sum_i T_i^1.5 dt);
  - heading loss (episodes: \|heading error\| > 60 deg for >= 0.5 s; recovered if back below 30 deg within 3 s; time with error > 60 deg);
  - heading (yaw tracking) error RMS;
  - time in yaw saturation (requested yaw moment not delivered);
  - heading integral magnitude;
  - requested vs achievable yaw moment (RMS and deficit).

## Acceptance

**A1 (improvement):** M3 - V4 >= +10 delivered of 640 (+1.6 pp), exact two-sided McNemar p < 0.05, and cluster-bootstrap 95 % lower
bound > 0 (4000 resamples, cluster = seed x path x mass).

**A2 (heavy):** heavy delivered M3 >= V4 - 2 (of 240), and heavy bootstrap lower bound > -2 pp.

**A3 (no harm):**
- completion >= V4 - 5;
- path end >= V4 - 5;
- median RMSE (failed = 1 m) <= 1.05 x V4;
- pre-failure rotor saturation mean <= V4 + 0.5 pp;
- no-payload: median RMSE <= 1.05 x V4 and completion >= V4 - 1;
- median energy (completed in both) <= 1.02 x V4;
- median duration <= V4 + 0.5 s.

**A4 (genuine recovery, not shifted failure timing).** Both of these, with one-sided Wilcoxon on paired missions, p < 0.05:
- (i) heading-integral magnitude lower;
- (ii) time with heading error > 60 deg lower.

Also reported:
- the share of heading-loss episodes recovered within 3 s (pooled, with a two-proportion test);
- for missions both arms fail, the paired difference in failure time (a later failure alone is not counted as a benefit);
- for each mission M3 recovers, whether its V4 failure was a heading-loss event and whether M3 shows a recovered episode there.

**Readings:**
- A1-A4 hold: development-supported candidate. A fresh-seed pre-registration draft is written, not run without the user's approval.
- A2-A4 hold, A1 fails: consistency fix, no delivery evidence.
- A2 or A3 fails: reject.

Pooled with the 120 Stage A missions already flown in this interpreter: descriptive only.

## Stopping and budget

- **Stage 1:** seeds 300-304 (330 missions per arm).
- **Deterministic early rejection after Stage 1:** M3 - V4 <= -8 delivered, or heavy <= -5. Then Stage 2 is not flown and M3 is rejected.
- **Stage 2:** seeds 315-319.
- No re-tuning, no added variants. Balanced profile, shared token budget, `run_jobs` only. Maximum 1320 flights.

<!-- Cups_Y1106 -->
