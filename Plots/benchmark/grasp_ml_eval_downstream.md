# Rapid mass estimation in the complete system: downstream delivery (development seeds 310-319)

Missions flown by every method: 2240 (seven parcel offsets incl. off-centre, four wind conditions, 0.1 / 0.2 / 0.4 / 0.5 kg, both paths). The learned estimate replaces the 0.3 kg prior at 100 ms after the grasp and is held until V4's weighing takes over at 5.6 s; it sets the controller's payload mass, which the thrust model, the inertia-scaled arm damping and the payload-aware reach all use (these uses are not separated here). Delivered = completed, never beyond 1 m, payload acceleration never above 0.5 g for 50 ms (threshold, not a simulated grasp failure). The learned estimator in this hook is the direct ridge (the residual ridge was selected later and is not yet in the hook).

| Method | Delivered | Completed | Threshold exceeded | Median tracking (cm) | vs prior: rescued / lost (p) | vs physics estimate: rescued / lost (p) |
|---|---|---|---|---|---|---|
| 0.3 kg prior from the grasp, weighing from 5.6 s | 1963 | 2117 | 154 | 10.8 | - | +309 / -18 (0.000) |
| physics estimate at 100 ms, then weighing | 1672 | 2118 | 446 | 10.6 | +18 / -309 (0.000) | - |
| learned (ridge) estimate at 100 ms, then weighing | 1517 | 2119 | 602 | 10.6 | +17 / -463 (0.000) | +29 / -184 (0.000) |
| oracle: true mass at the grasp (reference only) | 1610 | 2111 | 501 | 10.6 | +45 / -398 (0.000) | +78 / -140 (0.000) |
| V4 weighing only (no prior) | 1576 | 2080 | 504 | 11.1 | +17 / -404 (0.000) | +138 / -234 (0.000) |

## By parcel mass (delivered of missions)

| Method | 0.1 kg | 0.2 kg | 0.4 kg | 0.5 kg |
|---|---|---|---|---|
| 0.3 kg prior from the grasp, weighing from 5.6 s | 491 of 560 | 528 of 560 | 498 of 560 | 446 of 560 |
| physics estimate at 100 ms, then weighing | 198 of 560 | 528 of 560 | 497 of 560 | 449 of 560 |
| learned (ridge) estimate at 100 ms, then weighing | 45 of 560 | 527 of 560 | 501 of 560 | 444 of 560 |
| oracle: true mass at the grasp (reference only) | 126 of 560 | 526 of 560 | 512 of 560 | 446 of 560 |
| V4 weighing only (no prior) | 242 of 560 | 507 of 560 | 435 of 560 | 392 of 560 |

## By parcel offset (delivered)

| Method | centred | top | bottom | outward | side5 | side10 | top_side |
|---|---|---|---|---|---|---|---|
| 0.3 kg prior from the grasp, weighing from 5.6 s | 297 | 293 | 293 | 286 | 288 | 236 | 270 |
| physics estimate at 100 ms, then weighing | 257 | 247 | 245 | 241 | 247 | 201 | 234 |
| learned (ridge) estimate at 100 ms, then weighing | 228 | 217 | 220 | 255 | 218 | 175 | 204 |
| oracle: true mass at the grasp (reference only) | 247 | 235 | 242 | 229 | 235 | 199 | 223 |
| V4 weighing only (no prior) | 241 | 220 | 232 | 246 | 231 | 185 | 221 |

## In-flight estimate at 100 ms (the value the controller used)

| Estimator | MAE (g) | Missions |
|---|---|---|
| learned (ridge) estimate at 100 ms, then weighing | 55.4 | 2240 |
| physics estimate at 100 ms, then weighing | 31.1 | 2240 |

Learned vs 0.3 kg prior from the grasp, weighing from 5.6 s: delivery difference -19.9 points, 95 % seed-bootstrap CI [-21.1, -18.7].

Learned vs physics estimate at 100 ms, then weighing: delivery difference -6.9 points, 95 % seed-bootstrap CI [-11.7, -2.9].
<!-- Cups_Y1106 -->
