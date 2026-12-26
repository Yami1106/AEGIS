# Consolidated ablation: what each component contributes (existing experiments only)

**Ground rules:**
- Each row comes from its own experiment, with its own missions, seeds and failure rule, stated in the row.
- The effects are **not additive**, and rows with different rules must not be compared with each other.
- "Not conducted" means no experiment isolates that component; no value is invented.
- "Delivered" (current rule) means completed, never beyond 1 m, and payload acceleration never above 0.5 g for 50 ms. The 0.5 g limit is an acceleration threshold; the simulator has no grasp contact model.

| Component | Experiment (seeds, rule) | With the component | Without (or the alternative) | Reading |
|---|---|---|---|---|
| **Analytical payload mass estimation** (V4 arm-joint weighing) | Handling, development 310-319, 2240 common missions, current rule (`grasp_ml_eval_downstream.md`) | Prior 0.3 kg, then weighing from 5.6 s: **1963** | Weighing only, no prior: 1576. True mass from the grasp (oracle): 1610 | Weighing alone is not enough. A conservative fixed prior over the grasp transient matters more than accurate early mass. |
| **Rapid learned mass estimate** (direct ridge, 100 ms) | Same 2240 missions | 1517 | Prior: 1963. Physics estimate at 100 ms: 1672 | **Negative in the complete system.** The loss is at 0.1 kg, from payload-acceleration threshold exceedances during the grasp transition (5–7 s). In-flight error was 55 g (offline 17 g). Residual ridge not yet in the controller. |
| **Which component should use an early mass estimate** (mass-use study) | Handling, development 310-319, 0.1 kg, 560 missions, current rule (`grasp_ml_eval_massuse.md`) | True mass with reach held at 0.3 kg: **474** delivered, 560 completed | True mass, all uses: 126. Damping held at 0.3 kg only: 91. Prior: 491 | **The payload-aware reach must not react to an early estimate.** Damping and thrust can use it. |
| **Robustness under disturbances: V4 vs baselines** | Disturbance battery, development 300-304, 100 missions per condition (`v5_observer_dev.md`) | V4: 75 / 76 / 76 / 82 / 80 (torque constant / oscillating / motor / offset / combined) | INDI 42–46, L1 48–58 | V4's combined architecture is far more robust than INDI and L1 under torque-type disturbances (NMPC not in this battery). |
| **Rapid estimate in the controller: Option A (residual ridge) vs B (physics)** | Handling, development 310-319, 2240 missions (`grasp_ml_eval_options.md`) | A: 1749 (reach waits), 1641 (reach held) | B: 1727, 1645; V4 prior rule 1963 | No integration beats V4's prior rule; A and B equal in delivery (p 0.10 / 0.59) |
| **Momentum force (wind) observer + feed-forward** | (a) Factorial, development heavy, wind ×2, 120 flights per cell, **old finish rule** (`Plots/paper/results.md`). (b) AdaptiveQuadBench seed 42 | (a) 88–89 % finished. (b) V4 ranks 2nd of 9 in wind and force (random/hover); V4 or V1 is best in those cells | (a) Feed-forward off: 88 % | No delivery effect under the old rule. Its benefit shows on the independent benchmark (wind-hover development: V4 4.3 cm, INDI 8.9 cm, L1-geo 17 cm). |
| **Gust-adaptive attitude stiffness** | Factorial, old finish rule | 88–89 % | Off: 45–51 % | **The largest single effect** in the historical factorial. Not re-run under the current rule. |
| **Inertia-scaled arm damping** | (a) Factorial, old rule. (b) Damping factorial, development 310-319, current rule, 200 missions per controller (`damping_factorial_dev.md`) | (a) Weighed or fixed: 88–89 %. (b) Delivered, summed over six controllers: 639 of 1200; V4 151 | (a) None: 72–78 %. (b) Tuned conventional constant damping: 625; V4 147 | Damping matters a lot against none. Inertia-scaled vs tuned constant is a small gain; only INDI is below p = 0.05 (unadjusted). Test seeds not flown. |
| **Payload-aware reach** | Balancing study, development 310-319, 1120 missions, current rule (`balance_closeout.md`) | V4 reach: 974 | Fixed 4.5 cm pose: 905 | Reach beats a fixed balancing pose on the original paths. |
| **Payload-dependent acceleration limit** (cap only while carrying) | Addendum F development, 400 missions + general cells | Delivered 289, agile circles 19 of 20 | Cap always on (V1): 288, agile 0 of 20 | No delivery cost, and it restores agile flight without a parcel. |
| **Dynamic CoM management** (4.5 cm with folding before the stop) | Balancing close-out, 1120 missions | V4 991, L1 742, INDI 659 | Reach: V4 974, L1 725, INDI 667 | +17 / +17 / −8. Not significant (p 0.08 / 0.09 / 0.49). With smooth braking, every rule reaches 471–484 of 560 (zigzag only). |
| **Attitude integral** (Addendum F, related) | Addendum F development, 400 missions | ti 0.5–4 s: 185–279 | V4 without it: 290 | Stiffer rejection of attitude disturbances costs parcels. This is the same pattern as the torque observer below. |
| **Torque disturbance observer** (fixed gain, Addendum H/H2) | Addendum H/H2 development, 400 missions | K 0.5–40: 226–284 | V4: 290 | Loses parcels at every gain. It does improve general tracking: AdaptiveQuadBench development median 0.129 → 0.062–0.119 m. |
| **Torque observer with payload-aware bandwidth** (V5 stage 1) | Amended stage 1, development 300-339 | see `v5_observer_dev.md` | V4 | Fill in from stage 1. Its schedule is not validated: both frequency predictors failed. |
| **Jerk/snap feed-forward** | — | not conducted | — | Planned only if the torque observer passes. |
| **Free-flight gain increase** | — | not conducted | — | As above. |

**Historical factorial caveat.** The factorial used the earlier "finished" rule: no 1 m limit, and floor contact allowed. Its percentages show the direction of each effect, not current delivery rates.
<!-- Cups_Y1106 -->
