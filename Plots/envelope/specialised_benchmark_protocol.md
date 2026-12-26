# Fair specialised benchmark for 0.2-0.4 kg transport in strong gusts (pre-registered before any tuning flight)

Branch `experimental/v4-medium-envelope`. Development seeds only. Frozen V4 is not retuned. Fresh seeds 24000-24019 stay reserved
for the later confirmatory draft and are never flown here. The V4-internal session's heading test has compute priority:
- this study runs with at most 6 workers inside the shared token budget;
- it is the first to wait when tokens are short.

**Selection disclosure.** The application (0.2-0.4 kg, strong gusts) was chosen after seeing development results. It is now V4's
declared primary application. This benchmark gives the competitors a tuning opportunity *for that application*, so that V4 is
compared with competitors configured for the task.

## Competitors

| Competitor | Tuned parameters (ranges as declared in `tune.py`, the original equal-budget tuning) | Extra tuned dimension |
|---|---|---|
| NMPC + DOB (tracking setting as candidate 0) | w_pos 1-100 (log), w_acc 0.01-1 (log), k_dob 0.5-8 (log), zeta 0.5-2 | none: the acceleration-cap hook does not act on the NMPC's own position loop |
| INDI | fc 1.5-30 Hz (log), zeta 0.5-2 | carrying acceleration cap 0.15-0.60 g |
| L1 | a 2-40 (log), w_c 4-50 (log), zeta 0.5-2 | cap 0.15-0.60 g |
| Neural-Fly (its trained model unchanged) | q 0.3-3000 (log), k_s 0-2, r 0.1-10 (log), lambda 0.001-0.1 (log), zeta 0.5-2 | cap 0.15-0.60 g |
| PID + I | k_i 0.1-10 (log), a_max 2-10, zeta 0.5-2 | cap 0.15-0.60 g |

- **Geometric control:** it has no transport-mission implementation in the harness, so it is not included (stated, not hidden).
- **Fixed for every competitor:** the mission layer of its complete-system configuration (`BASE_PERT`: wind-aware heading, heading
  integral 0.5). The cap was 0.25 g in `BASE_PERT`; it is now tuned where it acts.

## Tuning budget (equal to V4's own tuning budget)

V4's settings came from the equal-budget tuning: 40 scrambled-Sobol settings x 60 flights per method. Each competitor gets the same:
- **40 candidates:** candidate 0 = its current frozen setting (the cap at 0.25 g), plus 39 scrambled-Sobol points (seed 1) over the
  ranges above;
- **60 tuning missions each:** development seeds 340-349 (never used before) x line and zigzag x 0.2 / 0.3 / 0.4 kg (centred parcel),
  at gust level x2.5 (horizontal gust RMS about 3.4 m/s), the centre of the strong-to-extreme application band;
- **in total:** 2400 flights per competitor, 12000 in all.

V4 receives no new tuning, which favours the competitors: they get an application-specific round V4 never had.

## Selection rule (per competitor)

The candidate with the most deliveries wins. Delivered = completed, never more than 1 m from the path, and payload acceleration never
above 0.5 g for 50 ms. Ties are broken by:
1. lower median tracking RMSE among the tied candidates;
2. the lower candidate index, so the current setting wins remaining ties.

Each competitor's selected setting is frozen before any evaluation flight.

## Evaluation: the specialised benchmark (development seeds 350-354, never used before)

**Missions:** 5 seeds x line and zigzag x 0.20 / 0.25 / 0.30 / 0.35 / 0.40 kg x gust levels x1.5, x2, x2.5, x3 = 200 per configuration.
The intermediate levels locate the 90 % / 95 % thresholds, which the M1 grid could not.

**Configurations:**
- V4 (frozen, manifest-verified);
- each tuned competitor, complete system;
- each tuned competitor + `prior03_w` (shared component, not separately tuned).

11 configurations, 2200 flights.

**Report:**
- delivered, overall and per mass and level;
- completion, threshold exceedances, tracking RMSE, path end, rotor saturation, energy;
- paired wins and losses, exact McNemar, cluster-bootstrap 95 % CIs (cluster = flight seed);
- Holm across competitors within each family;
- the gain of each tuned competitor over its untuned self on the matching M1 cells (x2, x3; descriptive);
- 90 % / 95 % thresholds by the envelope report's rule, on physical gust intensity.

**Primary statement tested:** V4 delivers more than the strongest *tuned* competitor in each family, pooled over the benchmark
(one-sided McNemar, Holm over the two families, alpha 0.05). Reported whatever the outcome.

## Safeguards

- No result is dropped. Unfavourable cells (calm, x1, 0.2 kg ties) and the 0.1 / 0.5 kg and AdaptiveQuadBench results remain in the
  record.
- Invalid runs are archived, never deleted.

<!-- Cups_Y1106 -->
