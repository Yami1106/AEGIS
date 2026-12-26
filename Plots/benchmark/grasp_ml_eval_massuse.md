# Which use of the payload mass hurts light parcels (0.1 kg; development seeds 310-319)

Common missions: 560 (seven offsets, four winds, both paths). 'Threshold exceeded' = payload acceleration above 0.5 g for 50 ms (not a simulated grasp failure). The thrust model and every other use of the mass are unchanged in the damping / reach rows.

| Setting | Delivered | Threshold exceeded | Completed | vs true mass (all uses): rescued / lost (p) |
|---|---|---|---|---|
| 0.3 kg prior, then weighing | 491 | 44 | 535 | +370 / -5 (1.58e-102) |
| true mass from the grasp (all uses) | 126 | 408 | 534 | - |
| true mass, arm damping sized for 0.3 kg | 91 | 443 | 534 | +3 / -38 (1.05e-08) |
| true mass, reach pose for 0.3 kg | 474 | 86 | 560 | +350 / -2 (1.35e-101) |
| true mass, damping and reach for 0.3 kg | 479 | 81 | 560 | +355 / -2 (4.35e-103) |
| learned estimate at 100 ms (all uses) | 45 | 488 | 533 | +31 / -112 (5.84e-12) |
<!-- Cups_Y1106 -->
