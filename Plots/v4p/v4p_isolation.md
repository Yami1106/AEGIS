# V4-P isolation check (one paired development mission: zigzag, 0.1 kg, seed 310, gusts x2, 0-8 s)

Arm reference recorded at every controller call (4001 calls each). The arm posture objects are: V4 ArmSchedule wrapping PostureMotion; V4-P ArmSchedule wrapping ShapedPosture.

| Joint | max abs difference V4-P - V4 (rad) |
|---|---|
| arm yaw | 0.000e+00 |
| shoulder | 6.112e-01 |
| elbow | 0.000e+00 |
| wrist | 0.000e+00 |

Shoulder difference minus -(phi_P - phi_V4): max abs 2.220e-16 rad, so the shoulder differs only by the posture term; the wiggle and the handling layer's wrist schedule are identical.

Perturbation dictionaries (handling identical, `prior03_w`): V4 `{"wind_heading": true, "yaw_ti": 0.5, "acc_cap": 3.9240000000000004, "att_wn": 8.8835, "cmd_tau": 0.0, "pos_ki": 4.0, "cap_task": true}`; V4-P `{"wind_heading": true, "yaw_ti": 0.5, "acc_cap": 3.9240000000000004, "att_wn": 8.8835, "cmd_tau": 0.0, "pos_ki": 4.0, "cap_task": true, "bounded_posture": {"a_arm": 1.4715}}`.

Code: `v4p_hooks.attach_bounded` replaces only `env.arm_motion` (a PostureMotion) by `ShapedPosture` before the handling layer wraps it; `attach_log` only records. No W1 controller, allocation, observer, cap or integral code is imported.
<!-- Cups_Y1106 -->
