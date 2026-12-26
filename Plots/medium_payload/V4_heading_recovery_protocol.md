# Gradual heading recovery (wh_gov): paired development evaluation

Written 2026-11-29 and committed before any flight described here. The user approved a 660-flight paired development test (relayed by
the main session): "Preserve the existing committed acceptance and rejection criteria ... Only adopt the modification if it passes its
committed protocol."

**Criteria.** This uses the committed criteria structure of the M3 evaluation (`V4_M3_protocol.md`: A1-A4 and the readings), as the yaw
study's selection rule required (`V4_yaw_study_protocol.md`: "a candidate would need its own pre-registered paired evaluation like M3's").
Count thresholds are scaled to this size and stated below. Heading requirements, scoring rules and failure criteria are unchanged.

## Configurations (archive interpreter `aerial-contact`; every job passes `v4i_manifest.verify_jobs`)

- **V4:** canonical frozen V4.
- **wh_gov:** V4 with the wind-aware heading replaced by its exact replica (verified bit for bit at default options) with one option.
  The heading target is kept within ±60 deg of the current heading, so a lost heading is recovered gradually at the existing 45 deg/s
  rate limit instead of being demanded back at once. Nothing else changes: the same target, threshold, low-pass, rate limit and heading
  integral.
- **Selection:** made on seeds 305-309 (yaw study): 53 vs 49 delivered, heavy 37 vs 33, +4 / -0; heading-loss episodes 23 -> 14;
  time > 60 deg lower (p 0.001).

## Missions (paired; seeds never used for any heading variant)

Development seeds 315-319, both paths, 0.1-0.5 kg. The same mission mix as the M3 evaluation:
- nominal, torque_const, torque_osc and combined at gusts x2;
- crosswind 2 m/s + gusts x1;
- nominal at gusts x1;
- nominal at gusts x3 for 0.4 / 0.5 kg;
- no payload at gusts x1.

Per arm: 320 payload + 10 no-payload missions. 660 flights in total. Seeds 24000-24019 (reserved) are not used.

## Metrics

- **Primary:** delivered over the 320 payload missions.
- **Key secondary:**
  - heavy (0.4-0.5 kg, 120 missions);
  - **medium (0.2-0.4 kg, 180 missions; the stated application range)**.
- **Reported (as M3):**
  - per mass;
  - completion, path end, duration, exceedances;
  - RMSE with failed flights counted as 1 m after failure, and on both-completed missions;
  - tilt error;
  - pre-failure and whole-flight rotor saturation;
  - energy;
  - heading-loss episodes and recovery within 3 s, time > 60 deg, heading error RMS;
  - yaw-saturation time, integral magnitude, requested vs achieved yaw RMS and deficit.

## Acceptance (M3's committed structure, thresholds scaled from 640 to 320 missions)

**A1 (improvement):** wh_gov - V4 >= +5 delivered of 320 (+1.6 pp, as M3's +10 of 640), exact two-sided McNemar p < 0.05, and
cluster-bootstrap 95 % lower bound > 0 (4000 resamples, cluster = seed x path x mass).

**A2 (heavy, and the application range):**
- heavy delivered >= V4 - 1 (of 120), and heavy bootstrap lower bound > -2 pp;
- medium (0.2-0.4 kg) delivered >= V4 - 1 (of 180).

**A3 (no harm):**
- completion >= V4 - 3;
- path end >= V4 - 3;
- median RMSE (failed = 1 m) <= 1.05 x V4;
- pre-failure rotor saturation mean <= V4 + 0.5 pp;
- no-payload: median RMSE <= 1.05 x V4 and completion >= V4 - 1;
- median energy (completed in both) <= 1.02 x V4;
- median duration <= V4 + 0.5 s.

**A4 (genuine recovery, not shifted failure timing):**
- (i) time with heading error > 60 deg lower (one-sided Wilcoxon on paired missions, p < 0.05);
- (ii) heading-loss episodes per mission lower (one-sided Wilcoxon, p < 0.05).

Also reported:
- the recovered share of episodes;
- for missions both arms fail, the failure-time shift (a later failure alone is not a benefit);
- for each mission wh_gov recovers, whether its V4 failure involved heading loss.

**Readings (as M3):**
- A1-A4 hold: **development-supported**. It is adopted only as a candidate for a separately pre-registered fresh-seed test, run with the
  user's approval. Frozen V4 is not changed.
- A2-A4 hold, A1 fails: **consistency fix, no delivery evidence**. Not adopted.
- A2 or A3 fails: **reject**.

## Stopping

- One stage, 660 flights, no extension, no re-tuning (the ±60 deg governor is fixed).
- No interim analysis: the stage is small (about 30 min of compute). Results are read once, after all 660 flights.

<!-- Cups_Y1106 -->
