# Stability of the payload-aware arm damping

Joint model: I theta'' = -K theta - D v_f, v_f = the servo's speed estimate (2nd-order 20 Hz filter of the encoder angle), damping rule D = 2 zeta sqrt(K I). The closed loop I s^4 + 2 I w_f s^3 + (I w_f^2 + K) s^2 + (D w_f^2 + 2 K w_f) s + K w_f^2 is stable for a band of zeta that depends only on r = w_f / w_n (w_n = sqrt(K / I)); Routh-Hurwitz's first condition is D < 2 I w_f, i.e. zeta < r: the damping a joint can take grows with its inertia.

| r = w_f / w_n | 1.5 | 2 | 3 | 5 | 10 | 20 |
|---|---|---|---|---|---|---|
| stable zeta, continuous | 0.01-0.83 | 0.00-1.50 | 0.01-2.66 | 0.01-4.79 | 0.01-8.00 | 0.01-8.00 |
| stable zeta, 500 Hz loop | 0.00-2.34 | 0.00-3.52 | 0.00-5.69 | 0.01-8.00 | 0.01-8.00 | 0.01-8.00 |

Encoder noise (0.002 rad per sample) gives a speed-estimate noise of 0.074 rad/s; through the damping it becomes a joint acceleration jitter of D x that / I_eff, which falls as the inertia rises.

## The robot's joints at the tuned zeta = 0.80 (carrying posture; I_eff = effective inertia with the drone and the other joints free)

| Joint | Parcel | Armature (kg m^2) | I diag | I_eff | w_n (rad/s) | r | D by the rule | stable zeta band (500 Hz) | stable | jitter from noise (rad/s^2) |
|---|---|---|---|---|---|---|---|---|---|---|
| q2 shoulder | 0 kg | 0 | 4.94e-02 | 8.50e-04 | 84 | 1.50 | 0.872 (zeta_eff 6.10) | 0.00-2.33 | NO | 75 |
| q3 elbow | 0 kg | 0 | 1.17e-02 | 2.88e-04 | 102 | 1.23 | 0.300 (zeta_eff 5.11) | 0.00-1.66 | NO | 77 |
| q4 wrist | 0 kg | 0 | 2.87e-04 | 3.53e-05 | 168 | 0.75 | 0.027 (zeta_eff 2.28) | 0.01-0.15 | NO | 57 |
| q2 shoulder | 0.5 kg | 0 | 4.94e-02 | 8.50e-04 | 84 | 1.50 | 0.872 (zeta_eff 6.10) | 0.00-2.33 | NO | 75 |
| q3 elbow | 0.5 kg | 0 | 1.17e-02 | 2.88e-04 | 102 | 1.23 | 0.300 (zeta_eff 5.11) | 0.00-1.66 | NO | 77 |
| q4 wrist | 0.5 kg | 0 | 2.87e-04 | 3.53e-05 | 168 | 0.75 | 0.027 (zeta_eff 2.28) | 0.00-0.15 | NO | 57 |
| q2 shoulder | 0 kg | 0.005 | 5.44e-02 | 6.87e-03 | 30 | 4.25 | 0.915 (zeta_eff 2.25) | 0.01-8.00 | yes | 10 |
| q3 elbow | 0 kg | 0.005 | 1.67e-02 | 6.01e-03 | 22 | 5.62 | 0.358 (zeta_eff 1.33) | 0.01-8.00 | yes | 4 |
| q4 wrist | 0 kg | 0.005 | 5.29e-03 | 5.07e-03 | 14 | 8.95 | 0.116 (zeta_eff 0.82) | 0.01-8.00 | yes | 2 |
| q2 shoulder | 0.5 kg | 0.005 | 5.44e-02 | 6.87e-03 | 30 | 4.25 | 0.915 (zeta_eff 2.25) | 0.00-8.00 | yes | 10 |
| q3 elbow | 0.5 kg | 0.005 | 1.67e-02 | 6.01e-03 | 22 | 5.62 | 0.358 (zeta_eff 1.33) | 0.01-8.00 | yes | 4 |
| q4 wrist | 0.5 kg | 0.005 | 5.29e-03 | 5.07e-03 | 14 | 8.95 | 0.116 (zeta_eff 0.82) | 0.01-8.00 | yes | 2 |

zeta_eff = the damping ratio the joint really gets: D is sized with the model's diagonal inertia, but a fast joint mode moves only its effective inertia. Stable = the exact 500 Hz loop's spectral radius < 1.

