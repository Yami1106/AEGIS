# AEGIS: final controller recommendation and limitations summary

## Recommendation

**Adopt AEGIS** (implementation: canonical V4 + `wh_gov`, 60 deg heading-reference governor; manifest `Plots/benchmark/V4G_manifest.json`,
SHA-256 ed16b669...) as the final recommended controller for transporting unknown 0.2–0.4 kg parcels in strong gusts. Scope: simulation,
within the registered envelope.

**Basis: Addendum K9.5 rule, pre-registered.** AEGIS was to be recommended only if all three held:

| Condition of the rule | Result | Met |
|---|---|---|
| HK-G0 supported: gain over canonical V4 | +6.1 pp [+4.8, +7.4], clustered McNemar p 2.1e-18 | yes |
| Completion non-inferior (lower bound > −5 pp) | +5.5 pp [+4.3, +6.8] | yes |
| Exceedances non-inferior (upper bound < +5 pp) | −0.6 pp [−1.8, +0.8] | yes |

No regression flag was raised in any gust-level or mass stratum.

**Canonical V4** (manifest b3b18fad...) stays archived unchanged as the reference configuration and ablation baseline. Neither controller
was modified in response to held-out results.

## Limitations summary

| Limitation | Evidence | Consequence for claims |
|---|---|---|
| Simulation only | MuJoCo 3.16; AdaptiveQuadBench (RotorPy) | No hardware or deployment-readiness claim |
| Simplified payload: attached mass, no grasp contact | Model definition | Threshold exceedance is a surrogate, never "slipping" |
| Envelope selected after development | Development history; registered afterwards | Claims are limited to 0.2–0.4 kg under gust levels ×1.5–×3 |
| No advantage over L1 at 0.2 kg | K strata: −0.3 pp [−5.6, +5.0] | The advantage is a medium-to-heavy-parcel advantage |
| No advantage at weak wind | K S-x1: every configuration 93.5–99.5 % | The advantage is a strong-gust advantage |
| Shared-component NMPC in broader conditions | J HJ1b: −0.6 pp [−5.9, +4.6] (canonical V4) | Superiority not established outside K's envelope; inconclusive, not equivalence |
| General-purpose control | AdaptiveQuadBench: V4 port 6th of 9 (seeds 42, 2026) | No general-quadrotor superiority claim; AEGIS not tested there |
| Rotational disturbances | AdaptiveQuadBench: rotor efficiency 0.2, torque 0.1 N m, model uncertainty none | Weak where stiff rejection is rewarded |
| Limited yaw authority | Yaw limit 0.32 N m; 3 of 24 extreme-wind failures authority-bound | The governor cannot exceed the physical limit |
| Actuation latency | J: +20 ms, every controller 0 of 200 | Latency robustness is not established |
| Learned mass estimation downstream | 1749 / 1727 vs 1963 of 2240 (development) | The estimator is a separate accuracy result; AEGIS uses no ML |
| HJ4 physics baseline | Pooled calibration over four priors | The 3x accuracy gain shrinks to 5–8 g against per-prior calibration |
| Threshold uncertainty | w90 2.75 [2.64, 2.86] m/s; AEGIS fit has no x1 missions | Estimates, not guarantees; no extrapolation |
| Mechanism evidence | Heading not logged in K | Heading-loss reduction is development evidence |
| Interpreter dependence | Another MuJoCo build flips about 10 of 120 outcomes | Exact reproduction needs the archive interpreter |
| Hardware transfer | Arm and parcel aerodynamics, servo and rotor dynamics not identified | Physical validation is the first item of future work |

<!-- Cups_Y1106 -->
