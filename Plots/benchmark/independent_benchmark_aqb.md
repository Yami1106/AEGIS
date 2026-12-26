# Independent benchmark: AdaptiveQuadBench (phase 2)

AdaptiveQuadBench (Zhang, Tao, Cheng, Hovakimyan, Mueller, arXiv 2510.03471), commit d4c2738, RotorPy fork 07e6e2c, unmodified. RotorPy quadrotor of the repository (0.826 kg), 100 Hz, 5 s flights from rest at the origin. Our controller ported without the manipulator features and without tuning (`Code/paper/aqb_ours.py`); pre-registered as Addendum G. Evaluation seed 42 (the benchmark's default). MPC and L1-MPC were run in an isolated WSL (Ubuntu 22.04) environment with acados (see Deviations); every other controller on Windows, and geo gives identical results in both.

## 1. Reproduction of the paper's Table II (benchmark's own pipeline, no disturbance, random trajectories, 100 trials)

| Controller | Paper RMSE (m) | Reproduced RMSE (m) | Paper heading (deg) | Reproduced heading (deg) | Paper / reproduced success |
|---|---|---|---|---|---|
| geo | 0.074 ± 0.016 | 0.058 ± 0.016 | 0.523 | 0.327 | 100 % / 100 % |
| geo-a | 0.065 ± 0.016 | 0.059 ± 0.016 | 0.565 | 0.334 | 100 % / 100 % |
| l1geo | 0.048 ± 0.015 | 0.048 ± 0.016 | 0.223 | 0.219 | 100 % / 100 % |
| indi-a | 0.030 ± 0.007 | 0.029 ± 0.008 | 0.254 | 0.244 | 100 % / 100 % |
| xadap | 0.046 ± 0.009 | 0.047 ± 0.012 | 14.044 | 13.860 | 100 % / 100 % |
| mpc | 0.040 ± 0.012 | 0.040 ± 0.011 | 0.890 | 0.442 | 100 % / 100 % |
| l1mpc | 0.035 ± 0.012 | 0.035 ± 0.012 | 0.224 | 0.206 | 100 % / 100 % |

l1geo, indi-a, xadap, MPC and L1-MPC match the paper in position (MPC's heading error is lower than published); geo and geo-a track about one standard deviation better than published (the repository's quadrotor differs from the paper's Table I: 0.826 vs 0.75 kg, motor time constant 0.005 vs 0.01 s). The paper gives no other numeric results.

## 2. Every experiment and trajectory (100 trials each)

Success: benchmark paper's rule (never more than 5 m off) / strict 1 m rule. RMSE: median over trials (a failed trial counts as worst), and mean ± sd over successful trials (the benchmark's own summary). Saturation: share of control steps with a motor command outside the motor limits. Time: median controller update.

### no - random

| Controller | Success 5 m / 1 m | Median RMSE (m) | Mean ± sd RMSE (m) | Median max dev. (m) | Heading (deg) | Saturation (%) | Time (us) |
|---|---|---|---|---|---|---|---|
| Geometric (geo) | 100 / 100 | 0.056 | 0.058 ± 0.016 | 0.105 | 0.29 | 0.00 | 307 |
| Geometric adaptive (geo-a) | 100 / 100 | 0.059 | 0.059 ± 0.016 | 0.106 | 0.31 | 0.00 | 324 |
| L1 geometric (l1geo) | 100 / 100 | 0.047 | 0.048 ± 0.016 | 0.092 | 0.18 | 0.11 | 399 |
| Adaptive INDI (indi-a) | 100 / 100 | 0.028 | 0.029 ± 0.008 | 0.053 | 0.21 | 0.00 | 226 |
| Extreme Adaptation, learned (xadap) | 100 / 100 | 0.047 | 0.047 ± 0.012 | 0.075 | 13.84 | 0.00 | 273 |
| MPC (mpc) | 100 / 100 | 0.040 | 0.040 ± 0.012 | 0.126 | 0.43 | 0.00 | 63 |
| L1 MPC (l1mpc) | 100 / 100 | 0.035 | 0.036 ± 0.012 | 0.117 | 0.19 | 0.15 | 183 |
| Ours V1 (deployed, 0.40 g cap) | 100 / 100 | 0.042 | 0.045 ± 0.011 | 0.077 | 0.41 | 0.00 | 174 |
| Ours V4 (integral, no cap) | 100 / 100 | 0.046 | 0.047 ± 0.013 | 0.088 | 0.41 | 0.00 | 236 |

### no - hover

| Controller | Success 5 m / 1 m | Median RMSE (m) | Mean ± sd RMSE (m) | Median max dev. (m) | Heading (deg) | Saturation (%) | Time (us) |
|---|---|---|---|---|---|---|---|
| Geometric (geo) | 100 / 100 | 0.026 | 0.026 ± 0.006 | 0.048 | 0.17 | 0.00 | 294 |
| Geometric adaptive (geo-a) | 100 / 100 | 0.015 | 0.015 ± 0.002 | 0.028 | 0.19 | 0.00 | 327 |
| L1 geometric (l1geo) | 100 / 100 | 0.003 | 0.003 ± 0.000 | 0.009 | 0.01 | 0.00 | 402 |
| Adaptive INDI (indi-a) | 100 / 100 | 0.009 | 0.010 ± 0.001 | 0.016 | 0.04 | 0.00 | 226 |
| Extreme Adaptation, learned (xadap) | 100 / 100 | 0.034 | 0.034 ± 0.000 | 0.043 | 13.80 | 0.00 | 268 |
| MPC (mpc) | 100 / 100 | 0.004 | 0.004 ± 0.001 | 0.007 | 0.39 | 0.00 | 65 |
| L1 MPC (l1mpc) | 100 / 100 | 0.003 | 0.003 ± 0.000 | 0.008 | 0.05 | 0.00 | 183 |
| Ours V1 (deployed, 0.40 g cap) | 100 / 100 | 0.024 | 0.023 ± 0.005 | 0.042 | 0.34 | 0.00 | 187 |
| Ours V4 (integral, no cap) | 100 / 100 | 0.025 | 0.026 ± 0.005 | 0.047 | 0.34 | 0.00 | 233 |

### no - circle

| Controller | Success 5 m / 1 m | Median RMSE (m) | Mean ± sd RMSE (m) | Median max dev. (m) | Heading (deg) | Saturation (%) | Time (us) |
|---|---|---|---|---|---|---|---|
| Geometric (geo) | 100 / 100 | 0.309 | 0.309 ± 0.008 | 0.709 | 2.18 | 0.07 | 304 |
| Geometric adaptive (geo-a) | 100 / 100 | 0.320 | 0.320 ± 0.004 | 0.690 | 2.30 | 0.25 | 324 |
| L1 geometric (l1geo) | 100 / 100 | 0.300 | 0.300 ± 0.000 | 0.679 | 2.11 | 0.53 | 398 |
| Adaptive INDI (indi-a) | 100 / 100 | 0.213 | 0.213 ± 0.002 | 0.593 | 2.68 | 1.45 | 229 |
| Extreme Adaptation, learned (xadap) | 100 / 100 | 0.237 | 0.237 ± 0.001 | 0.530 | 3.74 | 0.00 | 271 |
| MPC (mpc) | 100 / 100 | 0.242 | 0.242 ± 0.003 | 0.530 | 15.29 | 0.00 | 66 |
| L1 MPC (l1mpc) | 100 / 100 | 0.330 | 0.353 ± 0.069 | 0.611 | 16.48 | 28.56 | 180 |
| Ours V1 (deployed, 0.40 g cap) | 100 / 0 | 0.919 | 0.910 ± 0.076 | 1.221 | 2.32 | 0.00 | 181 |
| Ours V4 (integral, no cap) | 100 / 100 | 0.282 | 0.283 ± 0.007 | 0.737 | 4.07 | 0.00 | 233 |

### wind - random

| Controller | Success 5 m / 1 m | Median RMSE (m) | Mean ± sd RMSE (m) | Median max dev. (m) | Heading (deg) | Saturation (%) | Time (us) |
|---|---|---|---|---|---|---|---|
| Geometric (geo) | 100 / 100 | 0.127 | 0.135 ± 0.049 | 0.200 | 0.33 | 0.00 | 304 |
| Geometric adaptive (geo-a) | 100 / 100 | 0.161 | 0.158 ± 0.059 | 0.245 | 0.37 | 0.00 | 305 |
| L1 geometric (l1geo) | 100 / 100 | 0.114 | 0.118 ± 0.047 | 0.189 | 0.24 | 0.11 | 401 |
| Adaptive INDI (indi-a) | 100 / 100 | 0.069 | 0.074 ± 0.029 | 0.113 | 0.25 | 0.00 | 232 |
| Extreme Adaptation, learned (xadap) | 100 / 100 | 0.087 | 0.087 ± 0.031 | 0.127 | 13.81 | 0.00 | 273 |
| MPC (mpc) | 100 / 100 | 0.080 | 0.079 ± 0.027 | 0.154 | 0.45 | 0.00 | 67 |
| L1 MPC (l1mpc) | 100 / 100 | 0.065 | 0.068 ± 0.027 | 0.146 | 0.22 | 0.15 | 181 |
| Ours V1 (deployed, 0.40 g cap) | 100 / 100 | 0.056 | 0.058 ± 0.013 | 0.095 | 0.45 | 0.00 | 197 |
| Ours V4 (integral, no cap) | 100 / 100 | 0.060 | 0.062 ± 0.015 | 0.105 | 0.46 | 0.00 | 234 |

### wind - hover

| Controller | Success 5 m / 1 m | Median RMSE (m) | Mean ± sd RMSE (m) | Median max dev. (m) | Heading (deg) | Saturation (%) | Time (us) |
|---|---|---|---|---|---|---|---|
| Geometric (geo) | 100 / 100 | 0.122 | 0.124 ± 0.053 | 0.171 | 0.20 | 0.00 | 300 |
| Geometric adaptive (geo-a) | 100 / 100 | 0.144 | 0.148 ± 0.063 | 0.205 | 0.22 | 0.00 | 321 |
| L1 geometric (l1geo) | 100 / 100 | 0.093 | 0.101 ± 0.051 | 0.129 | 0.05 | 0.00 | 398 |
| Adaptive INDI (indi-a) | 100 / 100 | 0.060 | 0.065 ± 0.032 | 0.088 | 0.06 | 0.00 | 229 |
| Extreme Adaptation, learned (xadap) | 100 / 100 | 0.069 | 0.072 ± 0.034 | 0.094 | 13.66 | 0.00 | 272 |
| MPC (mpc) | 100 / 100 | 0.064 | 0.067 ± 0.028 | 0.091 | 0.38 | 0.00 | 66 |
| L1 MPC (l1mpc) | 100 / 100 | 0.050 | 0.053 ± 0.027 | 0.069 | 0.06 | 0.00 | 184 |
| Ours V1 (deployed, 0.40 g cap) | 100 / 100 | 0.042 | 0.044 ± 0.011 | 0.070 | 0.39 | 0.00 | 193 |
| Ours V4 (integral, no cap) | 100 / 100 | 0.044 | 0.046 ± 0.012 | 0.073 | 0.39 | 0.00 | 236 |

### wind - circle

| Controller | Success 5 m / 1 m | Median RMSE (m) | Mean ± sd RMSE (m) | Median max dev. (m) | Heading (deg) | Saturation (%) | Time (us) |
|---|---|---|---|---|---|---|---|
| Geometric (geo) | 100 / 100 | 0.332 | 0.338 ± 0.034 | 0.710 | 2.29 | 0.12 | 304 |
| Geometric adaptive (geo-a) | 100 / 100 | 0.355 | 0.359 ± 0.034 | 0.691 | 2.44 | 0.28 | 323 |
| L1 geometric (l1geo) | 100 / 100 | 0.314 | 0.319 ± 0.023 | 0.676 | 2.16 | 0.56 | 403 |
| Adaptive INDI (indi-a) | 100 / 100 | 0.221 | 0.225 ± 0.014 | 0.590 | 2.72 | 1.46 | 230 |
| Extreme Adaptation, learned (xadap) | 100 / 100 | 0.245 | 0.247 ± 0.015 | 0.527 | 3.76 | 0.00 | 274 |
| MPC (mpc) | 100 / 100 | 0.249 | 0.253 ± 0.017 | 0.529 | 15.27 | 0.01 | 64 |
| L1 MPC (l1mpc) | 100 / 74 | 0.388 | 0.479 ± 0.257 | 0.692 | 18.78 | 35.12 | 185 |
| Ours V1 (deployed, 0.40 g cap) | 100 / 0 | 0.955 | 0.981 ± 0.244 | 1.379 | 2.37 | 0.00 | 201 |
| Ours V4 (integral, no cap) | 100 / 100 | 0.288 | 0.287 ± 0.015 | 0.736 | 4.12 | 0.00 | 231 |

### uncertainty - random

| Controller | Success 5 m / 1 m | Median RMSE (m) | Mean ± sd RMSE (m) | Median max dev. (m) | Heading (deg) | Saturation (%) | Time (us) |
|---|---|---|---|---|---|---|---|
| Geometric (geo) | 100 / 100 | 0.074 | 0.077 ± 0.025 | 0.132 | 0.29 | 0.00 | 314 |
| Geometric adaptive (geo-a) | 100 / 100 | 0.091 | 0.098 ± 0.044 | 0.157 | 0.33 | 0.00 | 289 |
| L1 geometric (l1geo) | 100 / 100 | 0.046 | 0.048 ± 0.015 | 0.091 | 0.19 | 0.11 | 403 |
| Adaptive INDI (indi-a) | 100 / 100 | 0.028 | 0.029 ± 0.008 | 0.053 | 0.21 | 0.00 | 231 |
| Extreme Adaptation, learned (xadap) | 100 / 100 | 0.046 | 0.048 ± 0.012 | 0.077 | 13.90 | 0.00 | 278 |
| MPC (mpc) | 100 / 100 | 0.048 | 0.050 ± 0.017 | 0.131 | 0.43 | 0.00 | 65 |
| L1 MPC (l1mpc) | 100 / 100 | 0.035 | 0.036 ± 0.012 | 0.117 | 0.18 | 0.15 | 184 |
| Ours V1 (deployed, 0.40 g cap) | 100 / 100 | 0.047 | 0.048 ± 0.014 | 0.079 | 0.41 | 0.00 | 195 |
| Ours V4 (integral, no cap) | 100 / 100 | 0.049 | 0.051 ± 0.016 | 0.088 | 0.41 | 0.00 | 231 |

### uncertainty - hover

| Controller | Success 5 m / 1 m | Median RMSE (m) | Mean ± sd RMSE (m) | Median max dev. (m) | Heading (deg) | Saturation (%) | Time (us) |
|---|---|---|---|---|---|---|---|
| Geometric (geo) | 100 / 100 | 0.052 | 0.056 ± 0.028 | 0.072 | 0.17 | 0.00 | 306 |
| Geometric adaptive (geo-a) | 100 / 100 | 0.072 | 0.079 ± 0.052 | 0.118 | 0.19 | 0.00 | 319 |
| L1 geometric (l1geo) | 100 / 100 | 0.003 | 0.003 ± 0.000 | 0.009 | 0.01 | 0.00 | 395 |
| Adaptive INDI (indi-a) | 100 / 100 | 0.010 | 0.010 ± 0.001 | 0.016 | 0.04 | 0.00 | 229 |
| Extreme Adaptation, learned (xadap) | 100 / 100 | 0.034 | 0.034 ± 0.004 | 0.043 | 13.62 | 0.00 | 276 |
| MPC (mpc) | 100 / 100 | 0.027 | 0.030 ± 0.020 | 0.034 | 0.39 | 0.00 | 65 |
| L1 MPC (l1mpc) | 100 / 100 | 0.003 | 0.003 ± 0.000 | 0.008 | 0.05 | 0.00 | 185 |
| Ours V1 (deployed, 0.40 g cap) | 100 / 100 | 0.030 | 0.029 ± 0.007 | 0.053 | 0.35 | 0.00 | 202 |
| Ours V4 (integral, no cap) | 100 / 100 | 0.031 | 0.031 ± 0.007 | 0.054 | 0.35 | 0.00 | 232 |

### uncertainty - circle

| Controller | Success 5 m / 1 m | Median RMSE (m) | Mean ± sd RMSE (m) | Median max dev. (m) | Heading (deg) | Saturation (%) | Time (us) |
|---|---|---|---|---|---|---|---|
| Geometric (geo) | 100 / 100 | 0.312 | 0.314 ± 0.018 | 0.704 | 2.21 | 0.19 | 295 |
| Geometric adaptive (geo-a) | 100 / 100 | 0.331 | 0.335 ± 0.023 | 0.685 | 2.33 | 0.41 | 325 |
| L1 geometric (l1geo) | 100 / 100 | 0.301 | 0.300 ± 0.011 | 0.679 | 2.10 | 0.96 | 402 |
| Adaptive INDI (indi-a) | 100 / 100 | 0.213 | 0.213 ± 0.003 | 0.594 | 2.68 | 1.45 | 231 |
| Extreme Adaptation, learned (xadap) | 100 / 100 | 0.237 | 0.237 ± 0.002 | 0.529 | 3.62 | 0.00 | 271 |
| MPC (mpc) | 100 / 99 | 0.248 | 0.262 ± 0.086 | 0.537 | 14.63 | 3.93 | 65 |
| L1 MPC (l1mpc) | 69 / 48 | 0.633 | 0.645 ± 0.673 | 1.073 | 33.50 | 55.45 | 183 |
| Ours V1 (deployed, 0.40 g cap) | 100 / 0 | 0.880 | 0.914 ± 0.307 | 1.224 | 2.29 | 0.00 | 203 |
| Ours V4 (integral, no cap) | 100 / 100 | 0.284 | 0.286 ± 0.025 | 0.735 | 4.05 | 0.00 | 232 |

### force - random

| Controller | Success 5 m / 1 m | Median RMSE (m) | Mean ± sd RMSE (m) | Median max dev. (m) | Heading (deg) | Saturation (%) | Time (us) |
|---|---|---|---|---|---|---|---|
| Geometric (geo) | 100 / 100 | 0.129 | 0.137 ± 0.056 | 0.239 | 0.45 | 0.00 | 309 |
| Geometric adaptive (geo-a) | 100 / 100 | 0.144 | 0.159 ± 0.070 | 0.274 | 0.46 | 0.00 | 317 |
| L1 geometric (l1geo) | 100 / 100 | 0.125 | 0.140 ± 0.062 | 0.249 | 0.30 | 0.11 | 403 |
| Adaptive INDI (indi-a) | 100 / 100 | 0.087 | 0.092 ± 0.040 | 0.166 | 0.31 | 0.00 | 227 |
| Extreme Adaptation, learned (xadap) | 100 / 100 | 0.109 | 0.118 ± 0.042 | 0.199 | 13.64 | 0.00 | 270 |
| MPC (mpc) | 100 / 100 | 0.076 | 0.082 ± 0.033 | 0.163 | 0.48 | 0.00 | 65 |
| L1 MPC (l1mpc) | 100 / 100 | 0.073 | 0.078 ± 0.034 | 0.154 | 0.27 | 0.15 | 181 |
| Ours V1 (deployed, 0.40 g cap) | 100 / 100 | 0.065 | 0.065 ± 0.017 | 0.125 | 0.51 | 0.00 | 199 |
| Ours V4 (integral, no cap) | 100 / 100 | 0.070 | 0.073 ± 0.021 | 0.142 | 0.53 | 0.00 | 230 |

### force - hover

| Controller | Success 5 m / 1 m | Median RMSE (m) | Mean ± sd RMSE (m) | Median max dev. (m) | Heading (deg) | Saturation (%) | Time (us) |
|---|---|---|---|---|---|---|---|
| Geometric (geo) | 100 / 100 | 0.102 | 0.114 ± 0.057 | 0.194 | 0.23 | 0.00 | 301 |
| Geometric adaptive (geo-a) | 100 / 100 | 0.116 | 0.130 ± 0.070 | 0.220 | 0.24 | 0.00 | 321 |
| L1 geometric (l1geo) | 100 / 100 | 0.107 | 0.115 ± 0.064 | 0.197 | 0.09 | 0.00 | 400 |
| Adaptive INDI (indi-a) | 100 / 100 | 0.072 | 0.078 ± 0.041 | 0.137 | 0.08 | 0.00 | 193 |
| Extreme Adaptation, learned (xadap) | 100 / 100 | 0.096 | 0.102 ± 0.042 | 0.168 | 13.59 | 0.00 | 276 |
| MPC (mpc) | 100 / 100 | 0.056 | 0.062 ± 0.033 | 0.103 | 0.39 | 0.00 | 63 |
| L1 MPC (l1mpc) | 100 / 100 | 0.055 | 0.060 ± 0.034 | 0.103 | 0.07 | 0.00 | 181 |
| Ours V1 (deployed, 0.40 g cap) | 100 / 100 | 0.046 | 0.049 ± 0.016 | 0.102 | 0.39 | 0.00 | 202 |
| Ours V4 (integral, no cap) | 100 / 100 | 0.051 | 0.056 ± 0.021 | 0.112 | 0.39 | 0.00 | 232 |

### force - circle

| Controller | Success 5 m / 1 m | Median RMSE (m) | Mean ± sd RMSE (m) | Median max dev. (m) | Heading (deg) | Saturation (%) | Time (us) |
|---|---|---|---|---|---|---|---|
| Geometric (geo) | 100 / 100 | 0.324 | 0.333 ± 0.027 | 0.709 | 2.17 | 0.07 | 321 |
| Geometric adaptive (geo-a) | 100 / 100 | 0.350 | 0.359 ± 0.038 | 0.690 | 2.41 | 0.25 | 330 |
| L1 geometric (l1geo) | 100 / 100 | 0.319 | 0.326 ± 0.028 | 0.679 | 2.12 | 0.53 | 399 |
| Adaptive INDI (indi-a) | 100 / 100 | 0.225 | 0.229 ± 0.016 | 0.593 | 2.72 | 1.45 | 226 |
| Extreme Adaptation, learned (xadap) | 100 / 100 | 0.257 | 0.263 ± 0.023 | 0.530 | 3.34 | 0.00 | 273 |
| MPC (mpc) | 100 / 100 | 0.248 | 0.251 ± 0.011 | 0.530 | 15.15 | 0.00 | 65 |
| L1 MPC (l1mpc) | 100 / 98 | 0.335 | 0.363 ± 0.088 | 0.612 | 16.48 | 30.02 | 210 |
| Ours V1 (deployed, 0.40 g cap) | 100 / 0 | 0.953 | 0.977 ± 0.203 | 1.254 | 2.31 | 0.00 | 203 |
| Ours V4 (integral, no cap) | 100 / 100 | 0.288 | 0.290 ± 0.014 | 0.737 | 3.85 | 0.00 | 231 |

### torque - random

| Controller | Success 5 m / 1 m | Median RMSE (m) | Mean ± sd RMSE (m) | Median max dev. (m) | Heading (deg) | Saturation (%) | Time (us) |
|---|---|---|---|---|---|---|---|
| Geometric (geo) | 97 / 89 | 0.254 | 0.335 ± 0.365 | 0.473 | 4.70 | 6.65 | 314 |
| Geometric adaptive (geo-a) | 85 / 82 | 0.093 | 0.125 ± 0.203 | 0.182 | 1.79 | 12.61 | 321 |
| L1 geometric (l1geo) | 99 / 98 | 0.045 | 0.059 ± 0.101 | 0.092 | 0.23 | 1.87 | 395 |
| Adaptive INDI (indi-a) | 100 / 99 | 0.028 | 0.034 ± 0.049 | 0.051 | 0.22 | 2.33 | 209 |
| Extreme Adaptation, learned (xadap) | 100 / 100 | 0.047 | 0.049 ± 0.015 | 0.078 | 13.62 | 0.00 | 277 |
| MPC (mpc) | 100 / 100 | 0.045 | 0.047 ± 0.015 | 0.127 | 20.20 | 0.00 | 64 |
| L1 MPC (l1mpc) | 100 / 100 | 0.034 | 0.036 ± 0.012 | 0.117 | 0.42 | 1.89 | 237 |
| Ours V1 (deployed, 0.40 g cap) | 99 / 91 | 0.208 | 0.250 ± 0.249 | 0.387 | 9.16 | 3.48 | 199 |
| Ours V4 (integral, no cap) | 98 / 94 | 0.153 | 0.171 ± 0.121 | 0.310 | 9.28 | 3.73 | 234 |

### torque - hover

| Controller | Success 5 m / 1 m | Median RMSE (m) | Mean ± sd RMSE (m) | Median max dev. (m) | Heading (deg) | Saturation (%) | Time (us) |
|---|---|---|---|---|---|---|---|
| Geometric (geo) | 98 / 95 | 0.194 | 0.227 ± 0.190 | 0.379 | 5.17 | 3.32 | 272 |
| Geometric adaptive (geo-a) | 95 / 90 | 0.066 | 0.115 ± 0.241 | 0.151 | 1.56 | 7.92 | 272 |
| L1 geometric (l1geo) | 100 / 100 | 0.004 | 0.005 ± 0.001 | 0.009 | 0.09 | 0.21 | 403 |
| Adaptive INDI (indi-a) | 100 / 100 | 0.009 | 0.010 ± 0.002 | 0.016 | 0.04 | 0.68 | 226 |
| Extreme Adaptation, learned (xadap) | 100 / 100 | 0.034 | 0.036 ± 0.009 | 0.048 | 14.87 | 0.00 | 275 |
| MPC (mpc) | 100 / 100 | 0.020 | 0.022 ± 0.012 | 0.038 | 18.25 | 0.00 | 64 |
| L1 MPC (l1mpc) | 100 / 100 | 0.003 | 0.003 ± 0.000 | 0.008 | 0.30 | 0.22 | 225 |
| Ours V1 (deployed, 0.40 g cap) | 100 / 99 | 0.152 | 0.178 ± 0.170 | 0.294 | 8.29 | 0.92 | 207 |
| Ours V4 (integral, no cap) | 100 / 99 | 0.117 | 0.133 ± 0.108 | 0.251 | 8.30 | 0.93 | 233 |

### torque - circle

| Controller | Success 5 m / 1 m | Median RMSE (m) | Mean ± sd RMSE (m) | Median max dev. (m) | Heading (deg) | Saturation (%) | Time (us) |
|---|---|---|---|---|---|---|---|
| Geometric (geo) | 100 / 97 | 0.358 | 0.386 ± 0.090 | 0.710 | 5.90 | 1.53 | 258 |
| Geometric adaptive (geo-a) | 96 / 93 | 0.335 | 0.348 ± 0.080 | 0.690 | 3.15 | 6.32 | 286 |
| L1 geometric (l1geo) | 100 / 100 | 0.299 | 0.299 ± 0.001 | 0.679 | 2.11 | 0.67 | 409 |
| Adaptive INDI (indi-a) | 100 / 100 | 0.213 | 0.213 ± 0.002 | 0.593 | 2.67 | 1.91 | 225 |
| Extreme Adaptation, learned (xadap) | 100 / 100 | 0.241 | 0.241 ± 0.005 | 0.530 | 22.54 | 0.00 | 272 |
| MPC (mpc) | 100 / 100 | 0.244 | 0.245 ± 0.005 | 0.530 | 32.61 | 0.00 | 64 |
| L1 MPC (l1mpc) | 99 / 74 | 0.346 | 0.571 ± 0.518 | 0.629 | 17.69 | 41.07 | 210 |
| Ours V1 (deployed, 0.40 g cap) | 100 / 0 | 0.880 | 0.910 ± 0.245 | 1.515 | 9.11 | 0.25 | 204 |
| Ours V4 (integral, no cap) | 100 / 100 | 0.303 | 0.311 ± 0.036 | 0.737 | 9.67 | 0.14 | 230 |

### rotoreff - random

| Controller | Success 5 m / 1 m | Median RMSE (m) | Mean ± sd RMSE (m) | Median max dev. (m) | Heading (deg) | Saturation (%) | Time (us) |
|---|---|---|---|---|---|---|---|
| Geometric (geo) | 97 / 57 | 0.583 | 0.674 ± 0.423 | 0.808 | 3.16 | 0.44 | 268 |
| Geometric adaptive (geo-a) | 100 / 100 | 0.145 | 0.158 ± 0.064 | 0.255 | 0.55 | 0.00 | 319 |
| L1 geometric (l1geo) | 100 / 100 | 0.048 | 0.049 ± 0.016 | 0.092 | 0.19 | 0.11 | 401 |
| Adaptive INDI (indi-a) | 100 / 100 | 0.028 | 0.029 ± 0.008 | 0.052 | 0.21 | 0.00 | 225 |
| Extreme Adaptation, learned (xadap) | 100 / 100 | 0.048 | 0.050 ± 0.013 | 0.077 | 13.37 | 0.00 | 276 |
| MPC (mpc) | 100 / 100 | 0.088 | 0.090 ± 0.033 | 0.173 | 7.16 | 0.00 | 64 |
| L1 MPC (l1mpc) | 100 / 100 | 0.035 | 0.036 ± 0.012 | 0.118 | 0.21 | 0.15 | 212 |
| Ours V1 (deployed, 0.40 g cap) | 81 / 53 | 0.550 | 0.660 ± 0.651 | 0.770 | 1.85 | 0.00 | 201 |
| Ours V4 (integral, no cap) | 100 / 82 | 0.220 | 0.385 ± 0.325 | 0.412 | 1.99 | 0.00 | 187 |

### rotoreff - hover

| Controller | Success 5 m / 1 m | Median RMSE (m) | Mean ± sd RMSE (m) | Median max dev. (m) | Heading (deg) | Saturation (%) | Time (us) |
|---|---|---|---|---|---|---|---|
| Geometric (geo) | 100 / 68 | 0.534 | 0.652 ± 0.433 | 0.653 | 2.57 | 0.00 | 267 |
| Geometric adaptive (geo-a) | 100 / 100 | 0.135 | 0.147 ± 0.065 | 0.248 | 0.39 | 0.00 | 276 |
| L1 geometric (l1geo) | 100 / 100 | 0.007 | 0.007 ± 0.003 | 0.011 | 0.02 | 0.00 | 405 |
| Adaptive INDI (indi-a) | 100 / 100 | 0.010 | 0.010 ± 0.002 | 0.016 | 0.04 | 0.00 | 221 |
| Extreme Adaptation, learned (xadap) | 100 / 100 | 0.036 | 0.036 ± 0.006 | 0.047 | 13.66 | 0.00 | 237 |
| MPC (mpc) | 100 / 100 | 0.080 | 0.080 ± 0.031 | 0.097 | 8.11 | 0.00 | 74 |
| L1 MPC (l1mpc) | 100 / 100 | 0.004 | 0.004 ± 0.000 | 0.008 | 0.11 | 0.00 | 209 |
| Ours V1 (deployed, 0.40 g cap) | 86 / 69 | 0.409 | 0.563 ± 0.590 | 0.482 | 1.65 | 0.00 | 207 |
| Ours V4 (integral, no cap) | 100 / 92 | 0.200 | 0.332 ± 0.276 | 0.395 | 1.78 | 0.00 | 184 |

### rotoreff - circle

| Controller | Success 5 m / 1 m | Median RMSE (m) | Mean ± sd RMSE (m) | Median max dev. (m) | Heading (deg) | Saturation (%) | Time (us) |
|---|---|---|---|---|---|---|---|
| Geometric (geo) | 88 / 54 | 0.719 | 0.790 ± 0.440 | 0.964 | 4.69 | 7.40 | 249 |
| Geometric adaptive (geo-a) | 100 / 96 | 0.361 | 0.372 ± 0.060 | 0.710 | 2.84 | 0.94 | 329 |
| L1 geometric (l1geo) | 100 / 100 | 0.300 | 0.301 ± 0.006 | 0.680 | 2.11 | 0.72 | 405 |
| Adaptive INDI (indi-a) | 100 / 100 | 0.214 | 0.214 ± 0.004 | 0.594 | 2.67 | 1.51 | 228 |
| Extreme Adaptation, learned (xadap) | 100 / 100 | 0.237 | 0.240 ± 0.012 | 0.533 | 12.89 | 0.00 | 244 |
| MPC (mpc) | 100 / 100 | 0.261 | 0.261 ± 0.021 | 0.533 | 14.40 | 0.01 | 73 |
| L1 MPC (l1mpc) | 82 / 36 | 0.872 | 0.795 ± 0.627 | 1.403 | 45.50 | 61.63 | 230 |
| Ours V1 (deployed, 0.40 g cap) | 49 / 0 | fail | 1.678 ± 0.782 | 5.089 | 4.02 | 0.00 | 204 |
| Ours V4 (integral, no cap) | 98 / 62 | 0.527 | 0.678 ± 0.385 | 0.871 | 6.65 | 0.11 | 180 |

### payload - random

| Controller | Success 5 m / 1 m | Median RMSE (m) | Mean ± sd RMSE (m) | Median max dev. (m) | Heading (deg) | Saturation (%) | Time (us) |
|---|---|---|---|---|---|---|---|
| Geometric (geo) | 98 / 82 | 0.206 | 0.350 ± 0.401 | 0.431 | 0.52 | 1.36 | 270 |
| Geometric adaptive (geo-a) | 100 / 100 | 0.142 | 0.179 ± 0.113 | 0.260 | 0.42 | 0.00 | 321 |
| L1 geometric (l1geo) | 100 / 100 | 0.045 | 0.046 ± 0.015 | 0.088 | 0.18 | 0.11 | 410 |
| Adaptive INDI (indi-a) | 100 / 100 | 0.027 | 0.028 ± 0.007 | 0.050 | 0.21 | 0.00 | 228 |
| Extreme Adaptation, learned (xadap) | 100 / 100 | 0.048 | 0.048 ± 0.012 | 0.081 | 14.96 | 0.00 | 245 |
| MPC (mpc) | 100 / 100 | 0.067 | 0.079 ± 0.045 | 0.165 | 0.47 | 0.00 | 71 |
| L1 MPC (l1mpc) | 100 / 100 | 0.034 | 0.035 ± 0.011 | 0.116 | 0.19 | 0.15 | 228 |
| Ours V1 (deployed, 0.40 g cap) | 91 / 71 | 0.173 | 0.374 ± 0.513 | 0.357 | 0.50 | 0.00 | 208 |
| Ours V4 (integral, no cap) | 100 / 81 | 0.147 | 0.291 ± 0.312 | 0.320 | 0.53 | 0.00 | 181 |

### payload - hover

| Controller | Success 5 m / 1 m | Median RMSE (m) | Mean ± sd RMSE (m) | Median max dev. (m) | Heading (deg) | Saturation (%) | Time (us) |
|---|---|---|---|---|---|---|---|
| Geometric (geo) | 99 / 83 | 0.228 | 0.304 ± 0.282 | 0.458 | 0.40 | 0.00 | 269 |
| Geometric adaptive (geo-a) | 100 / 100 | 0.152 | 0.163 ± 0.114 | 0.271 | 0.27 | 0.00 | 291 |
| L1 geometric (l1geo) | 100 / 100 | 0.005 | 0.006 ± 0.002 | 0.009 | 0.01 | 0.00 | 405 |
| Adaptive INDI (indi-a) | 100 / 100 | 0.010 | 0.010 ± 0.002 | 0.018 | 0.04 | 0.00 | 226 |
| Extreme Adaptation, learned (xadap) | 100 / 100 | 0.035 | 0.036 ± 0.004 | 0.050 | 14.76 | 0.00 | 242 |
| MPC (mpc) | 100 / 100 | 0.058 | 0.063 ± 0.047 | 0.113 | 0.40 | 0.00 | 72 |
| L1 MPC (l1mpc) | 100 / 100 | 0.004 | 0.004 ± 0.001 | 0.008 | 0.05 | 0.00 | 232 |
| Ours V1 (deployed, 0.40 g cap) | 94 / 73 | 0.214 | 0.321 ± 0.360 | 0.457 | 0.43 | 0.00 | 220 |
| Ours V4 (integral, no cap) | 100 / 84 | 0.192 | 0.261 ± 0.254 | 0.395 | 0.46 | 0.00 | 181 |

### payload - circle

| Controller | Success 5 m / 1 m | Median RMSE (m) | Mean ± sd RMSE (m) | Median max dev. (m) | Heading (deg) | Saturation (%) | Time (us) |
|---|---|---|---|---|---|---|---|
| Geometric (geo) | 98 / 76 | 0.397 | 0.475 ± 0.224 | 0.716 | 2.60 | 0.47 | 277 |
| Geometric adaptive (geo-a) | 100 / 100 | 0.345 | 0.366 ± 0.056 | 0.690 | 2.41 | 0.25 | 289 |
| L1 geometric (l1geo) | 100 / 100 | 0.298 | 0.297 ± 0.002 | 0.679 | 2.12 | 0.53 | 405 |
| Adaptive INDI (indi-a) | 100 / 100 | 0.212 | 0.212 ± 0.002 | 0.593 | 2.68 | 1.45 | 225 |
| Extreme Adaptation, learned (xadap) | 100 / 100 | 0.235 | 0.234 ± 0.003 | 0.530 | 4.45 | 0.00 | 243 |
| MPC (mpc) | 100 / 100 | 0.252 | 0.256 ± 0.017 | 0.530 | 15.28 | 0.00 | 72 |
| L1 MPC (l1mpc) | 92 / 74 | 0.366 | 0.550 ± 0.470 | 0.663 | 18.29 | 41.85 | 202 |
| Ours V1 (deployed, 0.40 g cap) | 77 / 0 | 1.417 | 1.337 ± 0.507 | 2.836 | 2.21 | 0.00 | 224 |
| Ours V4 (integral, no cap) | 100 / 74 | 0.391 | 0.468 ± 0.244 | 0.742 | 4.34 | 0.00 | 176 |

## 3. Summary over the 21 experiment-trajectory cells (pre-registered)

| Controller | Mean rank (1 = best) | Ranked first | Cells all 100 trials within 1 m | Trials failed (5 m rule) | Trials beyond 1 m |
|---|---|---|---|---|---|
| Adaptive INDI (indi-a) | 2.19 | 12 | 20 of 21 | 0 | 1 |
| MPC (mpc) | 3.86 | 0 | 20 of 21 | 0 | 1 |
| L1 MPC (l1mpc) | 3.86 | 3 | 15 of 21 | 58 | 196 |
| L1 geometric (l1geo) | 4.19 | 2 | 20 of 21 | 1 | 2 |
| Extreme Adaptation, learned (xadap) | 4.38 | 0 | 21 of 21 | 0 | 0 |
| Ours V4 (integral, no cap) | 5.19 | 0 | 13 of 21 | 4 | 132 |
| Ours V1 (deployed, 0.40 g cap) | 6.43 | 4 | 8 of 21 | 123 | 844 |
| Geometric adaptive (geo-a) | 7.10 | 0 | 17 of 21 | 24 | 39 |
| Geometric (geo) | 7.81 | 0 | 12 of 21 | 25 | 199 |

Ours V4 vs V1 (2100 paired trials, two-sided): median RMSE 0.203 -> 0.144 m, V4 lower in 1380 trials, higher in 720; Wilcoxon two-sided p = 5.1e-158.

## 4. Disturbance tolerance (random trajectories, 50 trials per level)

Highest intensity at which the controller keeps at least 90 % success (all lower levels too), 5 m rule / 1 m rule. '>' = never fell below 90 % on the grid.

| Controller | wind (max 10) | force (max 8) | torque (max 0.5) | rotoreff (max 0.6) | payload (max 2) | uncertainty (max 0.9) |
|---|---|---|---|---|---|---|
| Geometric (geo) | >10 / 8 | 3 / 2 | 0.1 / 0.05 | 0.3 / 0.2 | 0.25 / 0 | none / none |
| Geometric adaptive (geo-a) | >10 / 7 | 3 / 1 | 0.05 / 0.05 | 0.5 / 0.5 | 0.75 / 0.5 | none / none |
| L1 geometric (l1geo) | >10 / >10 | 2 / 1 | 0.1 / 0.1 | >0.6 / >0.6 | 1.25 / 1.25 | 0.4 / 0.4 |
| Adaptive INDI (indi-a) | >10 / >10 | 5 / 3 | 0.1 / 0.1 | >0.6 / >0.6 | 1.25 / 1 | 0.7 / none |
| Extreme Adaptation, learned (xadap) | >10 / >10 | 4 / 3 | 0.15 / 0.1 | >0.6 / >0.6 | 1.25 / 1 | >0.9 / >0.9 |
| MPC (mpc) | >10 / >10 | >8 / 3 | 0.2 / 0.2 | >0.6 / >0.6 | 1 / 1 | none / none |
| L1 MPC (l1mpc) | >10 / >10 | 5 / 3 | 0.1 / 0.05 | >0.6 / >0.6 | 1.25 / 1 | none / none |
| Ours V1 (deployed, 0.40 g cap) | >10 / 8 | 2 / 1 | 0.15 / 0.05 | 0.3 / 0.2 | 0.25 / 0 | none / none |
| Ours V4 (integral, no cap) | >10 / >10 | >8 / 4 | 0.1 / 0.1 | 0.4 / 0.3 | 0.5 / 0.25 | none / none |

Units: wind m/s (mean wind speed), force N, torque N m, rotor efficiency +-fraction, payload x vehicle mass, model uncertainty scale c_max.

### Success (1 m rule) at each level

**wind**

| Controller | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Geometric (geo) | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 94 | 88 | 66 |
| Geometric adaptive (geo-a) | 100 | 100 | 100 | 100 | 100 | 98 | 92 | 90 | 86 | 78 | 64 |
| L1 geometric (l1geo) | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| Adaptive INDI (indi-a) | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| Extreme Adaptation, learned (xadap) | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| MPC (mpc) | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| L1 MPC (l1mpc) | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| Ours V1 (deployed, 0.40 g cap) | 100 | 100 | 100 | 100 | 100 | 100 | 98 | 98 | 94 | 74 | 48 |
| Ours V4 (integral, no cap) | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |

**force**

| Controller | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|---|
| Geometric (geo) | 100 | 100 | 90 | 8 | 0 | 0 | 0 | 0 | 0 |
| Geometric adaptive (geo-a) | 100 | 100 | 42 | 4 | 2 | 0 | 0 | 0 | 0 |
| L1 geometric (l1geo) | 100 | 100 | 84 | 2 | 0 | 0 | 0 | 0 | 0 |
| Adaptive INDI (indi-a) | 100 | 100 | 100 | 98 | 14 | 2 | 0 | 0 | 0 |
| Extreme Adaptation, learned (xadap) | 100 | 100 | 100 | 96 | 14 | 4 | 0 | 0 | 0 |
| MPC (mpc) | 100 | 100 | 100 | 96 | 50 | 24 | 12 | 6 | 2 |
| L1 MPC (l1mpc) | 100 | 100 | 100 | 96 | 50 | 26 | 4 | 0 | 0 |
| Ours V1 (deployed, 0.40 g cap) | 100 | 100 | 60 | 2 | 0 | 0 | 0 | 0 | 0 |
| Ours V4 (integral, no cap) | 100 | 100 | 100 | 94 | 96 | 4 | 0 | 0 | 0 |

**torque**

| Controller | 0 | 0.05 | 0.1 | 0.15 | 0.2 | 0.25 | 0.3 | 0.35 | 0.4 | 0.45 | 0.5 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Geometric (geo) | 100 | 100 | 70 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Geometric adaptive (geo-a) | 100 | 100 | 42 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| L1 geometric (l1geo) | 100 | 100 | 90 | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Adaptive INDI (indi-a) | 100 | 100 | 98 | 10 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Extreme Adaptation, learned (xadap) | 100 | 100 | 100 | 78 | 34 | 18 | 14 | 8 | 6 | 4 | 0 |
| MPC (mpc) | 100 | 100 | 100 | 100 | 98 | 66 | 28 | 12 | 6 | 6 | 0 |
| L1 MPC (l1mpc) | 100 | 100 | 88 | 38 | 56 | 10 | 2 | 0 | 0 | 0 | 0 |
| Ours V1 (deployed, 0.40 g cap) | 100 | 100 | 48 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Ours V4 (integral, no cap) | 100 | 100 | 90 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

**rotoreff**

| Controller | 0 | 0.1 | 0.2 | 0.3 | 0.4 | 0.5 | 0.6 |
|---|---|---|---|---|---|---|---|
| Geometric (geo) | 100 | 100 | 94 | 74 | 50 | 38 | 30 |
| Geometric adaptive (geo-a) | 100 | 100 | 100 | 100 | 100 | 90 | 70 |
| L1 geometric (l1geo) | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| Adaptive INDI (indi-a) | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| Extreme Adaptation, learned (xadap) | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| MPC (mpc) | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| L1 MPC (l1mpc) | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| Ours V1 (deployed, 0.40 g cap) | 100 | 100 | 90 | 68 | 48 | 32 | 28 |
| Ours V4 (integral, no cap) | 100 | 100 | 100 | 90 | 68 | 46 | 38 |

**payload**

| Controller | 0 | 0.25 | 0.5 | 0.75 | 1 | 1.25 | 1.5 | 1.75 | 2 |
|---|---|---|---|---|---|---|---|---|---|
| Geometric (geo) | 100 | 88 | 40 | 22 | 12 | 6 | 4 | 0 | 0 |
| Geometric adaptive (geo-a) | 100 | 100 | 98 | 64 | 30 | 18 | 4 | 2 | 0 |
| L1 geometric (l1geo) | 100 | 100 | 100 | 100 | 96 | 90 | 70 | 44 | 24 |
| Adaptive INDI (indi-a) | 100 | 100 | 100 | 100 | 96 | 88 | 78 | 44 | 24 |
| Extreme Adaptation, learned (xadap) | 100 | 100 | 100 | 100 | 98 | 70 | 36 | 18 | 6 |
| MPC (mpc) | 100 | 100 | 100 | 98 | 90 | 80 | 62 | 34 | 18 |
| L1 MPC (l1mpc) | 100 | 100 | 100 | 100 | 94 | 88 | 72 | 54 | 28 |
| Ours V1 (deployed, 0.40 g cap) | 100 | 80 | 30 | 16 | 8 | 2 | 0 | 0 | 0 |
| Ours V4 (integral, no cap) | 100 | 98 | 46 | 20 | 8 | 0 | 0 | 0 | 0 |

**uncertainty**

| Controller | 0 | 0.1 | 0.2 | 0.3 | 0.4 | 0.5 | 0.6 | 0.7 | 0.8 | 0.9 |
|---|---|---|---|---|---|---|---|---|---|---|
| Geometric (geo) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Geometric adaptive (geo-a) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| L1 geometric (l1geo) | 100 | 100 | 100 | 100 | 90 | 88 | 84 | 78 | 78 | 72 |
| Adaptive INDI (indi-a) | 88 | 94 | 90 | 92 | 94 | 94 | 86 | 84 | 80 | 76 |
| Extreme Adaptation, learned (xadap) | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| MPC (mpc) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| L1 MPC (l1mpc) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Ours V1 (deployed, 0.40 g cap) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Ours V4 (integral, no cap) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## 5. Delay margin (benchmark's test: 0-0.5 s in 0.01 s, 1 m threshold, 5 s)

| Controller | Hover | Circle | Rapid1 | Rapid2 | Rapid3 | Mean |
|---|---|---|---|---|---|---|
| Geometric (geo) | 0.06 | 0.06 | 0.06 | 0.06 | 0.06 | 0.060 |
| Geometric adaptive (geo-a) | 0.04 | 0.04 | 0.05 | 0.04 | 0.04 | 0.042 |
| L1 geometric (l1geo) | 0.02 | 0.02 | 0.01 | 0.02 | 0.01 | 0.016 |
| Adaptive INDI (indi-a) | 0.01 | 0.00 | 0.01 | 0.01 | 0.01 | 0.008 |
| Extreme Adaptation, learned (xadap) | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.000 |
| MPC (mpc) | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.000 |
| L1 MPC (l1mpc) | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.000 |
| Ours V1 (deployed, 0.40 g cap) | 0.06 | -0.01 | 0.07 | 0.06 | 0.06 | 0.048 |
| Ours V4 (integral, no cap) | 0.06 | 0.06 | 0.06 | 0.06 | 0.07 | 0.062 |

Paper (geo, circle): stable at 0.06 s, unstable at 0.07 s.

## 6. Deviations from the benchmark protocol

- Python 3.12.9 virtual environment instead of the conda Python 3.11 environment; pinned package versions as in its environment.yaml, numpy 2.2.3 (not pinned upstream). `pip_freeze.txt` in the local folder.
- Trials run serially in each worker (its multiprocessing pool hangs on Windows); every trial is seeded with its index exactly as upstream, so scenarios are identical.
- Its run_eval.py imports the MPC controllers at the top; our entry point imports each controller only when used.
- xadap constructs an MPC object and calls only its update_trajectory (an acados solver build it never uses); without acados a no-op stand-in is used. xadap's commands are unchanged (its own embedded geometric controller and network).
- MPC and L1-MPC: run in WSL Ubuntu 22.04 (Python 3.10) with acados v0.6.1-11 (commit 7432ad4), tera renderer 0.0.34 and CasADi 3.6.7 (acados warns that it prefers CasADi >= 3.7; the solver builds and runs). acados 0.6 names each generated solver by a hash, so the benchmark's check for an existing solver never matches and parallel workers would build into the same folder at once: a file lock serialises the builds (Code/paper/aqb_original.py, _serialize_mpc_builds); the controllers' computations are unchanged. Under model uncertainty each trial builds its own solver, as upstream. Both fail the delay test at its first step (0.01 s): the benchmark's delay test was run unchanged.
- Random trajectories of the delay test are seeded (unseeded upstream). Extra metrics (max deviation, 1 m rule, saturation, computation time) are computed from the same simulation output; the benchmark's own RMSE and heading error are unchanged.
- Disturbance-tolerance grids and 50 trials per level are ours (the paper gives only wind 0-5 m/s and payload 0-2 examples).
- The repository's quadrotor parameters differ from the paper's Table I; the repository was used as published.

## 7. Our port

- Kept: geometric controller with our natural-frequency gains (position 2.2 rad/s, attitude 10 rad/s), momentum wind observer and feed-forward, gust rule (inactive without a parcel), heading integral; V1 0.40 g cap always on; V4 position integral, no cap.
- Off (manipulator or parcel only): arm-joint weighing, arm damping, payload-aware gain softening, wind-aware heading, arm compensation. The benchmark's payload experiment is therefore flown without our weighing: our observer sees the payload as an external force.
- Uses position, velocity and acceleration of the reference (not jerk and snap, which geo uses for angular-rate feed-forward).

