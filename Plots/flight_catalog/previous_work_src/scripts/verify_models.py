"""Headless versions of the team's checks (team/quadrotor_test.py, quadrotor_sim.py, quadrotor_pos.py)
run on every model in the project, plus a pitch-moment budget for the team arm.

    python scripts/verify_models.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import mujoco  # noqa: E402
import numpy as np  # noqa: E402

from acrl.team_robot import ARM_POSE, build_team_xml  # noqa: E402
from team.quadrotor_sim import MODEL_PATH, SE3Controller, lissajous_trajectory, quat_to_rot  # noqa: E402

G = 9.81


def fall_and_hover(model, body, seconds=2.0, arm_pose=None):
    """team/quadrotor_test.py: mode 0 free fall, mode 1 hover with thrust = weight."""
    out = {}
    for mode in ("fall", "hover"):
        T = 0.3 if mode == "fall" else seconds  # stop the fall before it hits the floor
        d = mujoco.MjData(model)
        if arm_pose:
            for q, v in arm_pose.items():
                d.qpos[model.joint(q).qposadr[0]] = v
        mujoco.mj_forward(model, d)
        z0 = d.xpos[body][2]
        for _ in range(int(T / model.opt.timestep)):
            d.ctrl[:] = 0.0
            if arm_pose:
                for q, v in arm_pose.items():
                    name = f"{q}_servo"
                    if mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, name) >= 0:
                        d.ctrl[model.actuator(name).id] = v
            if mode == "hover":
                d.ctrl[0] = model.body_subtreemass[body] * G
            mujoco.mj_step(model, d)
        dz = d.xpos[body][2] - z0
        out[mode] = (dz, 2 * dz / T ** 2, np.degrees(np.arccos(np.clip(d.xmat[body][8], -1, 1))))
    return out


def se3_tracking():
    """team/quadrotor_sim.py --mode control, fixed target and Lissajous path."""
    m = mujoco.MjModel.from_xml_path(MODEL_PATH)
    b = m.body("drone_1").id
    gy = m.sensor_adr[m.sensor("drone_1_gyro").id]
    res = {}
    for mode in ("fixed point (1,1,3)", "Lissajous figure-8"):
        d = mujoco.MjData(m)
        ctrl = SE3Controller(m.body_mass[b], m.body_inertia[b].copy())
        if mode.startswith("Lis"):
            d.qpos[0:3] = lissajous_trajectory(0)[0]
            mujoco.mj_forward(m, d)
        err = []
        for _ in range(int(20 / m.opt.timestep)):
            if mode.startswith("fixed"):
                xd, vd, ad = np.array([1.0, 1.0, 3.0]), np.zeros(3), np.zeros(3)
            else:
                xd, vd, ad = lissajous_trajectory(d.time)
            f, M = ctrl.compute(d.qpos[0:3], d.qvel[0:3], quat_to_rot(d.qpos[3:7]), d.sensordata[gy:gy + 3], xd, vd, ad,
                                np.array([1.0, 0, 0]))
            d.ctrl[0] = np.clip(f, 0, 40)
            d.ctrl[1:4] = np.clip(M, -0.5, 0.5)
            mujoco.mj_step(m, d)
            err.append(np.linalg.norm(d.qpos[0:3] - xd))
        e = np.asarray(err)
        res[mode] = (e[-1], np.sqrt(np.mean(e[len(e) // 2:] ** 2)))
    return res


def moment_budget(xml, with_cw):
    m = mujoco.MjModel.from_xml_string(xml)
    d = mujoco.MjData(m)
    for q, v in ARM_POSE.items():
        d.qpos[m.joint(q).qposadr[0]] = v
    mujoco.mj_forward(m, d)
    drone = m.body("drone").id
    p = d.xpos[drone]
    tau = 0.0
    for bid in range(m.nbody):
        b = bid
        inside = False
        while b != 0:
            if b == drone:
                inside = True
                break
            b = m.body_parentid[b]
        if inside and bid != drone:
            tau += (d.xipos[bid][0] - p[0]) * m.body_mass[bid] * G
    tip = d.geom_xpos[m.geom("tip").id]
    contact = 5.0 * (p[2] - tip[2])
    return m.body_subtreemass[drone], tau, contact


def main():
    print("== team/quadrotor_verify_mass_inertia.xml (bare quad)")
    m = mujoco.MjModel.from_xml_path(MODEL_PATH)
    b = m.body("drone_1").id
    r = fall_and_hover(m, b)
    print(f"   mass {m.body_subtreemass[b]:.3f} kg | free fall: a = {r['fall'][1]:+.2f} m/s^2 (expect -9.81) | "
          f"hover at m*g: drift {r['hover'][0] * 1000:+.2f} mm, tilt {r['hover'][2]:.2f} deg")
    for k, (fin, rms) in se3_tracking().items():
        print(f"   SE(3) controller, {k:22s}: final error {fin * 100:5.1f} cm, RMS (last 10 s) {rms * 100:4.1f} cm")

    print("== team/aerial_manipulator_custom.xml (as delivered: torque motors, arm hanging)")
    m = mujoco.MjModel.from_xml_path(str(ROOT / "team" / "aerial_manipulator_custom.xml"))
    b = m.body("drone").id
    r = fall_and_hover(m, b)
    print(f"   mass {m.body_subtreemass[b]:.3f} kg (drone {m.body_mass[b]:.2f} + arm {m.body_subtreemass[b] - m.body_mass[b]:.2f}) | "
          f"hover at m*g: drift {r['hover'][0] * 1000:+.1f} mm, tilt {r['hover'][2]:.2f} deg")

    print("== inspection robot built from the team files (probe, payload, servos, counterweight)")
    import acrl.team_robot as tr
    for cw in (0.0, tr.COUNTERWEIGHT_KG):
        old = tr.COUNTERWEIGHT_KG
        tr.COUNTERWEIGHT_KG = cw
        xml = build_team_xml()
        tr.COUNTERWEIGHT_KG = old
        mass, tau, contact = moment_budget(xml, cw > 0)
        hover = mass * G
        avail = 0.1 * hover  # 4 rotors at +-0.1 m: front pair can drop to 0 while the back pair carries hover thrust
        print(f"   counterweight {cw:.2f} kg: mass {mass:.2f} kg | arm gravity pitch moment {tau:+.2f} N*m + 5 N push "
              f"{contact:+.2f} N*m = {tau + contact:+.2f} N*m | limit: team file +-2.0, rotors ~{avail:.1f} N*m")
    m = mujoco.MjModel.from_xml_string(build_team_xml())
    b = m.body("drone").id
    r = fall_and_hover(m, b, arm_pose=ARM_POSE)
    print(f"   arm held forward, thrust = weight, zero moment: after 2 s drift {r['hover'][0] * 1000:+.0f} mm, "
          f"tilt {r['hover'][2]:.1f} deg  (it tips over -> needs the pitch moment above)")


if __name__ == "__main__":
    main()
