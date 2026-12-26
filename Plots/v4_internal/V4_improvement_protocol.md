# V4 internal improvements: development evaluation protocol

Written 2026-11-29 and committed before any candidate flight on the evaluation missions (seeds 310-314). Branch
`experimental/v4-internal-improvements` (from frozen V4 a5c377d). Frozen V4 is never edited and never merged; its pre-registered final
evaluations keep priority. Development seeds only. The reserved seeds are not touched:
- AQB 2026;
- MuJoCo 23000-23029, 1300-1319, 1600-1639, 1400-1439;
- grasp 4000-4009.

Amendments only as dated additions below, committed before the flights they affect.

## What was decided before this protocol, and on which data

All candidates were chosen on diagnostic seeds 305-309 and calm-hover probes. Seeds 310-314 were used before this protocol only for:
- V4 itself, the instrumented reference flights (`v4i/fail`, bitwise equal to plain V4), used for failure accounting;
- one sanity check of the heading-integral replica (2 V4 missions, bitwise identical).

No candidate has been flown on 310-314.

## Reference

- **V4:** method `ours`, `config.json`, `V4_PERT` + `prior03_w`, flown in `genesis_env` (Python 3.10.8, numpy 2.1.2, MuJoCo 3.3.5).
- **Gust-x2 and no-payload arms:** `v4i/fail` (already flown).
- **Moderate-gust arm:** flown with this protocol (`v4i_eval.py ref`; V4, not a candidate).
- **Environment noise floor:** in this environment about 10 of 120 missions change outcome on floating-point differences alone
  (re-flown vs stored V4: 3 / 7 discordant).

## Candidates (at most three; each tested alone first)

| Id | Change (hook, `v4i_hooks.py`) | Verified mechanism (diagnostic seeds) | Predicted mechanism metric |
|---|---|---|---|
| M1 | Arm-momentum feed-forward derivative in the body frame: (h_k - h_k-1)/dt + Omega_gyro x h_k (`mc_frame="body"`) | V4 differentiates world-frame momentum at noisy estimated attitudes; 80-95 % of the roll / yaw feed-forward is noise (yaw 0.069 vs 0.0035 N m RMS at 0.5 kg) | yaw-command high-frequency noise `Mz_hf` and yaw clipping share lower |
| M2 | Observer weight handover at estimate-driven mass steps, not at the grasp instant (`handover_est`) | The observer holds (m_true - 0.3) g at the weighing; the thrust overshoots by about 2 N | thrust deviation after the weighing `thrust_dev_weigh` lower |
| M3 | Heading integral with conditional integration: no integration toward a yaw request the yaw-last allocator cannot deliver (`yaw_int = {ti: 0.5, aw: True}`, replacing the harness heading integral; replica verified bitwise with aw off) | The integral sees the unclipped request and sits at its clamp in 56 % of failed heavy-mission steps (19 % delivered) | share of steps with the heading integral at its clamp `yaw_int_clamp` lower |

Not candidates:
- the bounded posture: V4-P Phase 1 already failed with the handling layer;
- arm-yaw damping: no mission effect on the diagnostic seeds;
- attitude feed-forward: diagnostic only;
- the estimated or predicted momentum sources: no better than planned on the diagnostic seeds;
- thrust calibration and the payload-point budget: no verified failure mechanism.

## Missions (per arm, paired by mission)

- Seeds 310-314 x line and zigzag x 0.1 / 0.3 / 0.5 kg x {nominal, torque_const 0.10 N m, torque_osc 0.10 N m at 0.5-3 Hz,
  combined}, gusts x2 (strong): **120**. This is the W1 Stage A / V4-P set.
- Seeds 310-314 x both paths x 3 loads, nominal, gusts x1 (moderate): **30**.
- No payload, both paths, gusts x1: **10**.

These cover:
- light, medium and heavy parcels;
- moderate and strong gusts;
- external torque, rotor imbalance and off-centre parcels (in "combined"), and combined disturbances;
- the braking and reach transitions inside every mission;
- no-payload flight.

## Metrics

- **Primary:** delivered (completed, and the payload acceleration threshold of 0.5 g for 50 ms never exceeded) over the 150 payload
  missions. Failure rules as in the study (score.py, 1 m distance rule).
- **Secondary:**
  - completion;
  - threshold exceedances;
  - selection-bias-free RMSE (a failed flight counts 1 m after its failure);
  - RMSE on missions both arms complete;
  - path end reached;
  - per-mass and per-condition delivery;
  - peak and 50 ms-sustained payload acceleration;
  - rotor saturation;
  - controller compute time;
  - no-payload RMSE and completion;
  - the mechanism metrics in the table above.
- **Statistics:**
  - exact McNemar on discordant delivery pairs;
  - cluster bootstrap of the delivery difference (4000 resamples, cluster = seed x path x load), 95 % CI;
  - Holm over the three single-candidate primary tests;
  - one-sided Wilcoxon signed-rank for the mechanism metric.

## Acceptance (per candidate, against V4 on the same missions)

- **A1, improvement:** delivered >= V4 + 5 (>= +3.3 pp of 150), Holm-adjusted McNemar p < 0.05, and bootstrap lower bound > 0.
- **A2, heavy non-inferiority:** 0.5 kg delivered >= V4 - 2 (of 50) and 0.3 kg >= V4 - 2.
- **A3, no harm:**
  - completion >= V4 - 3;
  - path end reached >= V4 - 3;
  - median selection-bias-free RMSE <= 1.05 x V4;
  - no-payload median RMSE <= 1.05 x V4 and no-payload completion >= V4 - 1;
  - mean rotor saturation <= V4 + 0.5 pp;
  - median controller time <= 1.2 x V4.
- **A4, mechanism:** the predicted mechanism metric is lower, Wilcoxon one-sided p < 0.05.

**Readings:**
- A1-A4 all hold: **adopt-candidate** (development evidence only; any adoption needs a fresh-seed validation the user approves).
- A2-A4 hold, A1 fails: **consistency fix, no delivery evidence**. It may be listed as a defect correction with its measured effect,
  never as an improvement.
- A2 or A3 fails: **reject**.

## Combination (Phase 16)

Flown only if no single candidate is rejected (A2 and A3 hold for each). One pre-specified bundle, **B = M1 + M2 + M3**, on the same
160 missions, with the same criteria against V4. If B passes A1, then:
- B + each single are compared to show which component carries the gain (descriptive);
- `nmpc_track`, L1 and INDI are re-flown in this environment on the same missions for the complete-system comparison (labelled; the
  mission layer is shared).

Otherwise no baseline flights.

## Budget and stopping

| Item | Flights |
|---|---|
| V4 moderate-gust arm | 30 |
| Three singles | 3 x 160 = 480 |
| Bundle | <= 160 |
| Baselines, only if allowed | <= 480 |
| **Maximum** | **about 1150** |

- Balanced compute profile, shared token budget, `run_jobs` only.
- No re-tuning, no added variants, no expansion of a failed grid.
- **Deterministic early rejection:** a candidate whose gust-x2 missions alone (120) show delivered <= V4 - 6, or 0.5 kg <= V4 - 4, is
  rejected without further analysis. Its remaining flights may still be completed for the record.

<!-- Cups_Y1106 -->

## Amendment 1 (2026-11-29, before any decomposition flight; the single-candidate flights had already started and are unaffected)

These additions follow the user's requirements, forwarded by the W1 session.

**Canonical configuration check.** Every job is checked by `v4i_manifest.verify_jobs` before `run_jobs`. A job must contain the canonical
V4 dict (`V4_PERT` + `prior03_w`, `config.json` ours) unchanged, plus only:
- declared study hooks (`v4i`, `v4i_pre`, `stop_at`);
- mission-condition keys.

The heading-integral replica (M3) may replace `yaw_ti` only at the same t_i. The 480 single-candidate jobs (launched before this
amendment) and the 145 stored V4 reference flights pass the check. A `V4_PERT`-only configuration fails it.

**prior03_w decomposition** (descriptive; it changes no acceptance rule). Three declared NON-V4 reference arms, flown on the same 150
payload missions as the candidates (seeds 310-314, `v4i/decomp`), each with the instrumented log:
- `neither`: `V4_PERT` without the handling layer (original mass handling, original wrist);
- `prior_only`: 0.3 kg prior until the weighing, carrying wrist 0;
- `wrist_only`: carrying wrist 0.6 rad, no prior (= `v4mon_w`).

`both` = canonical V4 (`v4i/fail` + the moderate-gust reference). These four are needed because the stored handling flights have no
prior-only arm, and stored flights cannot be paired with this environment.

**Reported:**
- delivery per arm and parcel mass (0.1 / 0.3 / 0.5 kg);
- the main effects (prior, wrist) and their interaction, as paired differences with cluster-bootstrap CIs (2 x 2 factorial on the same
  missions);
- mechanism metrics over 5.0-7.0 s and in the carrying phase: hand acceleration and its decomposition, thrust deviation at the
  weighing, arm reaction moment, body attitude rates, heading error and yaw clipping.

**Budget:** 450 flights. No other arms are added.

## Amendment 2 (2026-11-30, after the single-candidate results in genesis_env; before any flight it describes)

**Interpreter.** The stored archive (V4-P, W1, handling, damping factorial) was flown with
`C:\Users\Yami\.venvs\aerial-contact\Scripts\python.exe` (Python 3.14.6, MuJoCo 3.16.0). From this branch, with and without
instrumentation, that interpreter reproduces stored complete V4 (`v4p/phase1`) and W1's `V4_PERT` arm **bit for bit** (9 of 9 flights,
`v4_repro_aerial_contact.json`). The genesis_env (MuJoCo 3.3.5) runs above are internally paired and keep their verdicts.

**Replication.** In the canonical interpreter, on the Stage A missions (120 gust-x2 payload + 10 no-payload; the moderate-gust set is not
repeated), `v4i_ac/eval`:
- instrumented V4;
- M1, M2, M3;
- the decomposition arms neither / prior_only / wrist_only (payload missions).

All jobs pass the manifest check. 880 flights.

**Reading (descriptive; acceptance verdicts are not upgraded by it).** For each candidate, the replication reports:
- the delivery difference (McNemar, cluster bootstrap);
- heavy-parcel delivery;
- the mechanism metric.

A candidate whose replication reverses the direction of its genesis_env delivery difference, or fails A2 or A3, is reported as
"not robust across interpreters". The decomposition is reported from both interpreters.
