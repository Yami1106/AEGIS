# AEGIS: executive summary

**AEGIS (Adaptive Estimation and Gust-resilient Integrated Stabilization).** Payload-aware flight control for robust aerial
transportation in gusty environments. RBE 594 capstone; Ashish Sukumar and Sahil Gajera; December 2026. Simulation study (MuJoCo 3.16).

**Problem.** A 1.52 kg quadrotor with a 4-joint arm must grasp parcels of unknown mass and deliver them in strong wind. A mission is
delivered only if it completes, stays within 1 m of the path, and never exceeds 0.5 g payload acceleration for 50 ms. The threshold
is a retention surrogate (no contact model).

**Controller.** AEGIS integrates established techniques (geometric SE(3) control, a momentum-based wind observer, gust-adaptive gains,
joint-torque weighing with a temporary 0.3 kg prior, inertia-scaled arm damping, planned arm-momentum compensation, payload-aware reach
and a 0.40 g acceleration limit while carrying). The one new, independently validated element is **gradual heading recovery**: a 60°
heading-reference governor that keeps the commanded heading within reach of the actual heading. It changes the reference only, not the
0.32 N m rotor yaw authority.

**Independent results.** Pre-registered Addendum K: 1,600 matched missions on 800 reserved seeds, 0.2–0.4 kg parcels, gust RMS
2.1–4.1 m/s.

| Comparison | Delivered | Paired difference [95 % CI] |
|---|---|---|
| AEGIS vs tuned L1 (complete system) | 1201 vs 886 | **+19.7 pp** [+17.3, +22.1] |
| AEGIS vs tuned NMPC+DOB with shared mass handling | 1201 vs 998 | **+12.7 pp** [+10.4, +15.1] |
| AEGIS vs the other eight tuned configurations | 1201/1600 vs 344–482/800 | +15.5 to +32.8 pp |
| AEGIS vs canonical V4 (governor alone) | 1201 vs 1104 | **+6.1 pp** [+4.8, +7.4] |

The governor did not increase payload-threshold exceedances.

**Envelope.** Estimated 90 % delivery up to **2.75 m/s** [2.64, 2.86] RMS gust, and 95 % up to 2.34 m/s. The independent estimate for
canonical V4 (2.51 m/s) reproduces the development estimate (2.61 m/s).

**Mass estimation (separate).** A residual ridge estimate made 50 ms after the grasp was off by 30 g, against 95 g for the pooled
physics calibration. Against a per-prior calibration the gain is only 5–8 g. Feeding the estimate into the controller did not improve
delivery.

**Limitations.**
- Simulation only, and the envelope was chosen after the development results.
- No advantage over L1 at 0.2 kg.
- Broader conditions (Addendum J): canonical V4 vs NMPC with shared mass handling −0.6 pp [−5.9, +4.6], so superiority is not established.
- With 20 ms of added actuation latency, every controller fails.
- AdaptiveQuadBench: the V4 port ranks 6th of 9; AEGIS was not tested there.

**Recommendation.** Adopt AEGIS for transport of unknown medium payloads in strong gusts, within the validated envelope and in
simulation. Canonical V4 stays archived as the reference configuration. We do not claim universal superiority or deployment readiness.

<!-- Cups_Y1106 -->
