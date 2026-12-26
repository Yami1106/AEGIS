# Can the arm's joint torques see an unknown payload's properties? (feasibility check before any RL)

Static payload torques are linear in (m, m c_x, m c_y, m c_z), c = centre of mass in the gripper frame (x along the arm's plane, y sideways, z along the gripper). Regressor from the simulator's own arm model; joint-torque noise 0.03 N m, 50 samples per pose; standard errors for a 0.4 kg payload.

| Arm poses used | Rank (of 4) | Mass s.e. (g) | CoM s.e. x / y / z (mm) | Invisible combination |
|---|---|---|---|---|
| carrying pose only | 2 | - | - | (+0.00, -1.00, +0.00, +0.00); (+0.00, +0.00, +1.00, +0.00) in (m, mc_x, mc_y, mc_z) |
| carrying pose + wrist pitch | 3 | 1.4 | 1.2 / not visible / 0.8 | (+0.00, +0.00, +1.00, +0.00) in (m, mc_x, mc_y, mc_z) |
| carrying pose + elbow bend | 2 | - | - | (-0.00, -1.00, +0.00, +0.00); (+0.00, +0.00, -1.00, +0.00) in (m, mc_x, mc_y, mc_z) |
| carrying pose + yaw 60 deg | 2 | - | - | (+0.00, +0.00, +1.00, +0.00); (+0.00, -1.00, +0.00, +0.00) in (m, mc_x, mc_y, mc_z) |
| all five arm-forward poses | 3 | 0.9 | 0.8 / not visible / 0.5 | (-0.00, -0.00, +1.00, +0.00) in (m, mc_x, mc_y, mc_z) |
| heavy-parcel pose only | 2 | - | - | (+0.00, -0.56, +0.00, -0.83); (+0.00, +0.00, -1.00, +0.00) in (m, mc_x, mc_y, mc_z) |
| heavy-parcel pose + wrist probe (pia) | 3 | 2.6 | 0.8 / not visible / 1.4 | (+0.00, +0.00, +1.00, +0.00) in (m, mc_x, mc_y, mc_z) |
| heavy-parcel pose + wrist probe + yaw (pia_yaw) | 3 | 2.1 | 0.8 / not visible / 1.2 | (+0.00, +0.00, -1.00, +0.00) in (m, mc_x, mc_y, mc_z) |

Reading: a parameter combination in the 'invisible' column produces no joint torque at those poses, so no estimator, learned or not, can recover it from the joint torques there. A sideways offset (c_y) is invisible at every static pose of this arm (one vertical yaw joint and three parallel pitch joints: gravity's twist about the arm's own axis reaches no joint). It acts on the drone body instead (a roll moment), so it must be sensed from the drone's attitude and rotor commands. The in-plane offset needs at least two different hand angles.
