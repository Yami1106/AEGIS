"""3-D env with the TEAM's aerial manipulator (team/aerial_manipulator_custom.xml).

Same task, reward, metrics, sensors and controller modes as env3d.AerialContactEnv3D;
only the robot and its inner-loop controller (team SE(3) controller) differ.
"""
from __future__ import annotations

import mujoco
import numpy as np

from .controllers_team import TeamContactController
from .env3d import AerialContactEnv3D
from .team_robot import ARM_POSE, build_team_xml

_XML = None


def team_xml():
    global _XML
    if _XML is None:
        _XML = build_team_xml()
    return _XML


class AerialContactEnvTeam(AerialContactEnv3D):
    robot = "team"

    def __init__(self, *args, **kwargs):
        m = mujoco.MjModel.from_xml_string(team_xml())
        d = mujoco.MjData(m)
        self._qadr = [m.joint(q).qposadr[0] for q in ARM_POSE]
        for a, v in zip(self._qadr, ARM_POSE.values()):
            d.qpos[a] = v
        mujoco.mj_forward(m, d)
        tip = d.geom_xpos[m.geom("tip").id]
        self.tip_home = (float(tip[0] + 0.012), float(tip[2]))
        self.arm_qadr = self._qadr[3]  # wrist joint is reported as "arm"
        super().__init__(*args, **kwargs)
        self.id_drone_body = self.model.body("drone").id
        self._gyro_adr = self.model.sensor_adr[self.model.sensor("gyro").id]

    def _build_xml(self):
        return team_xml()

    def _make_controller(self, use_dob):
        return TeamContactController(team_xml(), use_dob=use_dob, dt=self.dt)

    def _init_robot_pose(self):
        for a, v in zip(self._qadr, ARM_POSE.values()):
            self.data.qpos[a] = v
        self.data.ctrl[4:8] = list(ARM_POSE.values())

    def _inner_control(self):
        """1 kHz attitude loop: team SE(3) controller on IMU attitude + gyro (with sensor noise)."""
        d = self.data
        cfg = self.head.cfg
        R = d.xmat[self.id_drone].reshape(3, 3)
        w = d.sensordata[self._gyro_adr:self._gyro_adr + 3] + self._rng.normal(0, cfg.rate_sigma, 3)
        f, M = self.ctrl.inner(R, w)
        d.ctrl[0] = f
        d.ctrl[1:4] = M

    def reset(self, *, seed=None, options=None):
        out = super().reset(seed=seed, options=options)
        self._rng = np.random.default_rng(self.np_random.integers(1 << 31))
        return out

    def _truth_extra(self, d):
        R = d.xmat[self.id_drone].reshape(3, 3)
        Rp = d.xmat[self.id_probe].reshape(3, 3)
        return dict(R_probe_rel=R.T @ Rp, q=np.array([d.qpos[a] for a in self._qadr]))
