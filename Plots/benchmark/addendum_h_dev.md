# Addendum H development results (MuJoCo seeds 21000-21009 and 300-319; AdaptiveQuadBench seed 7)

| Variant | MuJoCo delivered (of 400) | Agile circle (of 20) | Parcel cells (of 20) | MuJoCo no-parcel tracking (cm) | AdaptiveQuadBench score (mean log median RMSE; lower is better) | Eligible |
|---|---|---|---|---|---|---|
| V4 | 290 | 20 | 18 | 4.0 | -2.045 (median 0.129 m) | reference |
| V4 + torque observer K = 5 | 278 | 20 | 18 | 2.1 | -2.500 (median 0.082 m) | no |
| V4 + torque observer K = 10 | 284 | 20 | 20 | 1.9 | -2.633 (median 0.072 m) | no |
| V4 + torque observer K = 20 | 261 | 20 | 19 | 1.8 | -2.724 (median 0.066 m) | no |
| V4 + torque observer K = 40 | 226 | 20 | 19 | 1.8 | -2.784 (median 0.062 m) | no |
| V4 + torque observer K = 0.5 | 281 | 20 | 19 | 3.4 | -2.132 (median 0.119 m) | no |
| V4 + torque observer K = 1 | 274 | 20 | 20 | 3.0 | -2.202 (median 0.111 m) | no |
| V4 + torque observer K = 2 | 275 | 20 | 20 | 2.5 | -2.313 (median 0.099 m) | no |

Selected: none (no candidate eligible).
