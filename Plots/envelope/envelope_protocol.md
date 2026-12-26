# Medium-payload operating envelope of full frozen V4 (development protocol, committed before any envelope flight)

Branch `experimental/v4-medium-envelope`. Exploratory, development seeds only. Frozen V4 is not modified, the final pre-registered
evaluations keep priority (balanced profile, shared token budget), held-out results are not read, and the full payload-range benchmark
and its unfavourable light and heavy results are kept as they are.

**Disclosure.** This study was motivated by a development observation (V4-P study, seeds 310-314, gusts x2): full V4 delivered
39 of 40 parcels at 0.3 kg, against 21 of 40 at 0.1 kg and 15 of 40 at 0.5 kg. 0.3 kg is also V4's own initial mass assumption
(`prior03_w`). So Phase 2 uses development seeds that were not part of that observation (330-334). It covers masses on both sides
of 0.3 kg, and all wind levels are reported, not only the best condition.

## Canonical V4 (verified automatically)

V4 = method `ours`, `config.json` settings, with:
- params {k_obs 2.8827, wn_gust 8.8835, gust_full 0.0324, zeta 0.8007};
- pert = `V4_PERT` {wind_heading, yaw_ti 0.5, acc_cap 0.40 g, att_wn 8.8835, cmd_tau 0, pos_ki 4, cap_task};
- `handling = prior03_w` {probe 0, adapt_mass False, adapt_model False, wrist 0.6, prior 0.3}.

**Check before use or flight.** Every V4 flight file used is checked against this specification: its stored `params` and `pert`, with
mission-condition and logging keys excluded. Any mismatch is reported and the file is excluded. This applies to existing results and to
every new job. When the audit session publishes its canonical V4 manifest, the check is pointed at it. Any difference is reported as an
amendment before further flights.

## Phase 1: existing results (no re-flying where a matched result exists)

| Set | Missions | V4 (full) | Competitors | Comparison type |
|---|---|---|---|---|
| E1 | W1 Stage A: seeds 310-314, line/zigzag, gusts x2, {nominal, torque_const, torque_osc, combined}, 0.1 / 0.3 / 0.5 kg | `v4p/phase1` (existing) | NMPC tracking, L1, INDI with `BASE_PERT` (`w1_dev/stageA`, existing) | complete system |
| E2 | Handling evaluation: seeds 310-319, line/zigzag, 7 payload offsets x {gusts x1, x2, 2 m/s headwind, 2 m/s crosswind} | `handling_eval` `prior03_w` at 0.2 / 0.3 / 0.4 kg (existing, 560 each) | L1 and INDI **with** `prior03_w` at 0.2 kg (existing) | shared component (mission layer given to competitors) |
| E3 | Damping factorial: seeds 310-319, line/zigzag, gusts x1 and x2, nominal | **fill-in: full V4 at 0.2 / 0.3 / 0.4 kg (120 flights)** | NMPC tracking (own zeta), NMPC frozen, L1, INDI, Neural-Fly, PID+I; conventional damping (complete system) and inertia-scaled damping (shared damping) (`damp_factorial/dev`, existing) | both |

- **Geometric control:** it has no transport-mission results (only in the general benchmark cells), so it is reported as not
  available.
- **Incomplete-V4 rows:** the damping factorial's own V4 rows (`V4_PERT` without `prior03_w`) are reported only as an "incomplete V4"
  reference.

**Phase 1 statistics:** for each set and mass, paired delivery (exact McNemar), difference with a cluster bootstrap (4000 resamples,
cluster = flight seed) and 95 % CI, Holm correction across the competitors within a set and mass.

## Phase 2: operating-envelope benchmark (Stage M1 small; Stage M2 only if M1 meets its criterion)

### Stage M1: mass x wind, centred parcel, no extra disturbance

Missions:
- seeds 330-334 x line and zigzag;
- masses 0.20 / 0.25 / 0.30 / 0.35 / 0.40 kg, via the `parcel_mass` hook; the 0.25 and 0.35 kg missions reuse the 0.2 and 0.4 kg flight
  seeds (wind realisations), which is disclosed;
- winds: calm (gust multiplier 0, drag only), moderate x1, strong x2, extreme x3;
- 200 missions per configuration.

Configurations:
- **complete system:** V4, NMPC tracking, L1, INDI, each in its frozen setting (baselines with `BASE_PERT`);
- **shared component:** L1, INDI and NMPC tracking + `prior03_w`.

Total: 7 x 200 = 1400 flights.

### Stage M2: disturbances and offsets

Only if M1 meets the advantage criterion for at least one mass range.

Missions:
- seeds 330-334 x line and zigzag;
- masses 0.2 / 0.3 / 0.4 kg;
- gusts x2;
- conditions:
  - payload 4 cm off-centre (battery `offset_payload`);
  - external force: steady 3 m/s headwind;
  - external torque 0.10 N m (`torque_const`);
  - combined;
- the same seven configurations.

Total: 7 x 120 = 840 flights. M2 is not run if M1 fails its criterion.

### Measures, reported for every cell

- delivered;
- completed;
- threshold exceeded;
- median tracking RMSE;
- path end reached within 0.15 m by 20 s;
- rotor saturation;
- energy (integral of sum T_i^1.5);
- mission duration;
- paired wins and losses against V4, with 95 % cluster-bootstrap CIs and exact McNemar p (Holm across competitors per mass x wind
  family).

### Curves

- delivery vs mass, one panel per wind level;
- delivery vs wind level, one panel per mass group.

At most two panels per figure.

## Phase 3: the questions, and how each is answered

1. **Mass range of consistent superiority.** The largest contiguous mass range R in {0.20 ... 0.40} where, pooled over the winds,
   V4 - (best competitor) >= +10 pp with bootstrap lower bound > 0 and Holm p < 0.05, against **both** the complete-system and the
   shared-component competitors, and V4 >= every competitor at every mass point in R (point estimates).
2. **Maximum tolerable wind.** Per controller and mass: the highest wind level with delivery >= 80 %, reported with its exact
   binomial CI.
3. **Does the advantage grow with wind?** V4 - (best competitor) per wind level, with CIs; trend by a cluster-bootstrap slope.
4. **Mass mismatch.** V4's delivery vs |mass - 0.3 kg|, against the competitors' (whose mission layer uses no 0.3 kg assumption,
   except in the shared-component arm).
5. **With equivalent mission layers.** Question 1 against the shared-component competitors.
6. **Paths and offsets.** Per path in M1; per offset and disturbance in M2 (and E2).

**M1 criterion for running M2:** question 1 yields a non-empty range R.

## Phase 4 / 5: reporting and safeguards

- **Report:** every mass and wind cell, including those where V4 loses. The full payload-range results (0.1 and 0.5 kg) from E1 and
  E2 are reported alongside.
- **Tuning disclosure:** competitors keep the settings they were tuned to earlier (`config.json`; NMPC tracking setting; the damping
  factorial's zeta). V4 is not retuned. No further tuning is done for anyone.
- **Fresh-seed validation:** only if R is non-empty and M2 does not contradict it. A separate pre-registration draft is written, with
  hypotheses, proposed fresh seeds not yet flown, size and criteria. It is **not executed without approval.**

## Amendment 1 (Nov 29; written before any M2 result was read)

**Provenance.** Stage M1 met its criterion for 0.20-0.40 kg. The 840 Stage M2 flights were run by the V4-internal audit session from
this branch's runner while this session was stopped. Before analysis:
- all 440 V4 files (e3, m1, m2) were checked against the audit's canonical manifest (`v4i_manifest.verify`, branch
  `experimental/v4-internal-improvements`, with the logging-only `v4p_log` key removed): 440 of 440 match;
- two M2 flights (V4, L1) re-flown with the aerial-contact venv
  (`C:/Users/Yami/.venvs/aerial-contact/Scripts/python.exe`) reproduce the stored logs exactly (difference 0.0).

**Definition of "M2 contradicts M1".** The protocol left this undefined. Over the M1 range 0.20-0.40 kg, for each competitor family
(complete system; shared component), take the strongest competitor (most deliveries). M2 contradicts M1 if either:
- (a) pooled over the four M2 conditions, V4 - strongest has a 95 % cluster-bootstrap upper bound < 0; or
- (b) the point estimate V4 - strongest is < 0 in two or more of the four conditions.

If neither holds, a fresh-seed pre-registration draft is written, but not executed without approval.

<!-- Cups_Y1106 -->
