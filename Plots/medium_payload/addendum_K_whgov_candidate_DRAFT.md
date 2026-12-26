# DRAFT for Addendum K, section K9: gradual heading recovery (wh_gov) as a separate confirmatory candidate

**Status: DRAFT. Not registered. Not executed. No seed named here has been flown.**
- This text replaces the conditional K9 in `Plots/envelope/addendum_K_draft.md` (branch `experimental/v4-medium-envelope`).
- It becomes binding only if the user approves it and it is copied into `Code/paper/PREREGISTRATION.md` on `paper-validation`, with a
  timestamp, before any K flight.

**Eligibility met.** The independent development replication passed every pre-registered criterion
(`heading_replication_results.md`; protocol b6a448a):
- primary 0.2-0.4 kg at gusts x2: +6.04 pp, one-sided 95 % bound +4.44 pp;
- G1 heavy +6.25 pp [+3.45, +9.26];
- G2 overall +6.02 pp;
- G3 no harm and G4 mechanism held.

The first test (271 vs 259, bootstrap lower bound -0.9 pp, A1 not met) stays recorded as failing.

**It never replaces canonical V4.**
- HK1, HK2 and every secondary comparison in K use canonical frozen V4 (K1), whatever HK-opt shows.
- wh_gov is not compared with any competitor.
- A positive HK-opt is reported as "a candidate revision of V4, confirmed on fresh seeds"; a negative one as "not confirmed".

## K9.1 Frozen definition of wh_gov (60 deg)

wh_gov is canonical V4 with one change, to the wind-aware heading reference (`harness._wind_heading`).

**Unchanged from V4:**
- the 1 s low-pass of the observer's horizontal force;
- the 6 %-of-weight threshold;
- the CoM-offset correction alpha;
- the 45 deg/s rate limit on the commanded heading;
- below the threshold, the target returns to heading 0.

**One addition.** After the wind-aware target is computed, it is clipped to within **±60 deg of the drone's current measured heading**:
`target = wrap(psi + clip(wrap(target - psi), -60 deg, +60 deg))`. The rate limit then applies as before.
- **Effect:** when the heading has been lost, the reference is not demanded back at once. It is dragged along with the drone and
  recovers at the rate limit.
- **Inputs:** the controller's own estimated attitude and observer force only. It uses no true plant property, mass or disturbance.

**Code.** The implementation is `v4i_hooks._attach_wind_heading(..., governor=radians(60))`, an exact replica of
`harness._wind_heading` with the governor option.
- At default options it reproduces V4 bit for bit (two sanity flights, `V4_yaw_study_protocol.md`).
- **Frozen:** governor 60 deg; tau 1.0 s; threshold 0.06; rate 45 deg/s; hold off; hysteresis 1.0. No other heading limit, no tuning.

## K9.2 Manifest difference against canonical V4

Against `Plots/benchmark/addendum_J_v4_manifest.json` (identical JSON to `Plots/v4_internal/v4_manifest.json`, SHA-256 of the latter
eb4a8d3b…3684a):

```diff
 definition:            ours + config.json settings['ours'] + experiments.V4_PERT + handling prior03_w      (unchanged)
 config_settings_ours:  k_obs 2.8827, wn_gust 8.8835, gust_full 0.0324, zeta 0.8007                        (unchanged)
 canonical_pert:
-  wind_heading: true
   yaw_ti: 0.5                                                                                              (unchanged)
   acc_cap: 3.924  (0.40 g, carrying only)                                                                  (unchanged)
   att_wn: 8.8835, cmd_tau: 0.0, pos_ki: 4.0, cap_task: true                                                (unchanged)
   handling: {probe 0, adapt_mass false, adapt_model false, wrist 0.6, prior 0.3}                           (unchanged)
+  v4i: {wind_heading_r: {governor_deg: 60.0}}     # replica of the removed wind_heading + the 60 deg governor
 interpreter / numpy / mujoco / class_mro / scoring:                                                        (unchanged)
```

`v4i_manifest.verify` accepts exactly this difference: `wind_heading` is absent only when `wind_heading_r` is present.

**Before registration:**
- The hook and its verifier rule must be committed to the K runner's branch (`experimental/v4-medium-envelope`).
- The replica at default options must be re-checked bit for bit there, against two stored canonical-V4 development flights (no K
  seed).
- Those two sanity flights are the only extra work outside K's own flights. They need the user's approval as part of K.

## K9.3 Hypothesis, test and power on the K design

**HK-opt.** On K's primary mission set under **design K-B**, V4 + wh_gov delivers more missions than canonical frozen V4.
- **Design K-B:** one independent wind realisation per matched mission. Seed = 24000 + 40 x (gust level x mass cell) + replicate,
  so seeds **24000-24799**.
- **Missions:** both paths; masses 0.20 / 0.25 / 0.30 / 0.35 / 0.40 kg; gusts x1.5 / x2 / x2.5 / x3. **1600 matched missions.**
- **Pairing:** wh_gov flies exactly the canonical-V4 missions of HK1 / HK2, with identical wind logs (checked).
- **Delivered:** as in K3.

**Test and claim rule.**
- Exact one-sided McNemar on the 1600 pairs.
- Seed-cluster bootstrap 95 % CI (cluster = one seed's two paths; 2000 resamples).
- **Claimed** only if McNemar p < 0.05 **and** the CI's lower bound > 0.
- **Own family, alpha 0.05.** Not part of the HK1 / HK2 Holm family or the secondary family S1.
- **"Meaningful" (>= 5 pp):** reported, not required.

**Also reported:** per gust level and per mass, heading-loss episodes, time > 60 deg, completion, exceedances, path end, energy and
duration.

**Power** (`addK_whgov_power.json`; mission-level simulation of 1600 pairs, 2000 replications, the claim rule above):

| Assumed true effect (discordance pattern) | Power |
|---|---|
| Replication effect, +6.0 pp (97 : 10 per 1440) | 1.00 |
| Half the replication effect (net wins halved) | 1.00 |
| First-test gusts-x2 effect, +3.3 pp (9 : 5 per 120, much higher discordance) | 0.98 |
| Half the first-test effect | 0.56 |

**Known risks.**
- wh_gov was never tested at gusts x1.5 or x2.5, nor at 0.25 / 0.35 kg.
- At x3 the development evidence is only 6 vs 8 of 20 missions.
- If the gain is confined to x2, the pooled effect over four gust levels is diluted, and the last row of the table becomes the relevant
  one. That is accepted, not adjusted.

## K9.4 Extra flight cost

| Item | Flights |
|---|---|
| wh_gov on the K-B primary set | **1600** |
| Replica sanity flights on the K branch (development seeds) | 2 |
| **Total added to K** | **1602** |

- **Time:** about 40 min at 12 workers (the K6 speed estimate; uninstrumented flights).
- **Not flown for wh_gov:** S-x1, S-dist and the competitor sets.
- **Compute:** balanced profile, shared token budget, `run_jobs`. It is scheduled after canonical V4 and the two primary comparators
  in K, and never in parallel beyond the budget.

<!-- Cups_Y1106 -->
