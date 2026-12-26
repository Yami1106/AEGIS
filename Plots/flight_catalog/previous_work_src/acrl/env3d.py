"""3-D version of the aerial contact-inspection env (free-flying quadrotor + arm).

Same reward, metrics, controller modes and obs sets as env.AerialContactEnv. New in 3-D:
  * the wall is tilted (pitch) AND turned (yaw); the drone starts with a random heading
  * 4 rotor thrusts, geometric attitude control, yaw to face the wall
  * a 4-beam ToF cross gives the full 3-D wall normal (plane fit)
"""
from __future__ import annotations

from collections import deque

import gymnasium as gym
import mujoco
import numpy as np

from .controllers3d import ContactController3D
from .env import OOD_RANGES, SOLREF_TO_STIFFNESS, TIP_REACH_X, TIP_Z, TRAIN_RANGES, AerialContactEnv
from .scene import build_xml
from .sensors import SensorConfig
from .sensors3d import PreContactSensorHead3D

TRAIN_RANGES_3D = dict(TRAIN_RANGES, wall_yaw=(-0.17, 0.17), yaw0=(-0.2, 0.2))
OOD_RANGES_3D = dict(OOD_RANGES, wall_yaw=(-0.21, 0.21), yaw0=(-0.25, 0.25))


def quat_yaw_pitch(yaw, pitch):
    qz = np.array([np.cos(yaw / 2), 0, 0, np.sin(yaw / 2)])
    qy = np.array([np.cos(pitch / 2), 0, np.sin(pitch / 2), 0])
    q = np.zeros(4)
    mujoco.mju_mulQuat(q, qz, qy)
    return q


class AerialContactEnv3D(AerialContactEnv):
    dim = 3
    robot = "hframe"
    arm_qadr = 7                       # qpos index of the joint reported as "arm"
    tip_home = (TIP_REACH_X, 1.0 + TIP_Z)  # tip x, z at the start pose (wall is placed gap0 ahead)

    # hooks a robot variant can override
    def _build_xml(self):
        return build_xml(dim=3)

    def _make_controller(self, use_dob):
        return ContactController3D(use_dob=use_dob, dt=self.dt)

    def _init_robot_pose(self):
        pass

    def _truth_extra(self, d):
        return {}

    def __init__(self, controller="rl", obs_set="array", head="full", ranges=None,
                 episode_s=6.0, f_ref=5.0, frame_stack=3, render_mode=None, params=None):
        gym.Env.__init__(self)
        self.model = mujoco.MjModel.from_xml_string(self._build_xml())
        self.data = mujoco.MjData(self.model)
        self.frame_skip = 10
        self.dt = self.model.opt.timestep * self.frame_skip
        self.controller_type = controller
        self.obs_set = obs_set
        self.head_type = head
        self.ranges = ranges or TRAIN_RANGES_3D
        self.fixed_params = params
        self.max_steps = int(episode_s / self.dt)
        self.f_ref = f_ref
        self.frame_stack = frame_stack
        self.render_mode = render_mode
        self._renderer = None

        m = self.model
        self.id_drone = m.body("drone").id
        self.id_payload = m.body("payload").id
        self.id_probe = m.body("probe").id
        self.id_wall_body = m.body("wall").id
        self.id_wall = m.geom("wall").id
        self.id_tip = m.geom("tip").id
        self.id_floor = m.geom("floor").id
        self.payload_inertia0 = m.body_inertia[self.id_payload].copy()

        self.ctrl = self._make_controller(controller in ("dob", "rl+dob"))
        self.head = PreContactSensorHead3D(SensorConfig(), dt=self.dt)

        self.act_scale = np.array([6.0, 0.6])
        self.action_space = gym.spaces.Box(-1.0, 1.0, shape=(2,), dtype=np.float32)
        n = 16 + (7 if obs_set == "array" else 0)
        self.observation_space = gym.spaces.Box(-np.inf, np.inf, shape=(n * frame_stack,), dtype=np.float32)

    # ------------------------------------------------------------------ setup
    def _sample_params(self):
        r, rng = self.ranges, self.np_random
        p = super()._sample_params()
        p.setdefault("wall_yaw", rng.uniform(*r["wall_yaw"]))
        p.setdefault("yaw0", rng.uniform(*r["yaw0"]))
        if self.fixed_params:
            p.update(self.fixed_params)
        return p

    def _apply_params(self, p):
        m = self.model
        self._set_payload(p["payload"])
        k = p["stiffness"] / SOLREF_TO_STIFFNESS
        b = 2 * p["damping_ratio"] * np.sqrt(k * 0.5)
        m.geom_solref[self.id_wall] = [-k, -b]
        m.body_pos[self.id_wall_body] = [self.tip_home[0] + p["gap0"], 0.0, self.tip_home[1]]
        m.body_quat[self.id_wall_body] = quat_yaw_pitch(p["wall_yaw"], p["wall_tilt"])

    def reset(self, *, seed=None, options=None):
        gym.Env.reset(self, seed=seed)
        self.params = self._sample_params()
        self._apply_params(self.params)
        mujoco.mj_resetData(self.model, self.data)
        yaw0 = self.params["yaw0"]
        self.data.qpos[3:7] = [np.cos(yaw0 / 2), 0, 0, np.sin(yaw0 / 2)]
        self._init_robot_pose()
        mujoco.mj_forward(self.model, self.data)
        q = np.zeros(9)
        mujoco.mju_quat2Mat(q, self.model.body_quat[self.id_wall_body])
        self.n_true = q.reshape(3, 3)[:, 0]

        self.ctrl.reset(z_ref=1.0, f_ref=self.f_ref, v_approach=self.params["v_approach"],
                        heading0=np.array([np.cos(yaw0), np.sin(yaw0), 0.0]))
        self.head.reset(rng=np.random.default_rng(self.np_random.integers(1 << 31)))
        if self.head_type == "single_tof":
            self.head.cfg.cap_range = -1.0
        self.steps = 0
        self.prev_action = np.zeros(2)
        self.established = False
        self.est_timer = self.zero_force_timer = 0.0
        self.contact_losses = 0
        self.f_window = deque(maxlen=10)
        self.ep = dict(peak_force=0.0, valid_steps=0, contact_steps=0, losses=0)
        self.truth = self._truth()
        self.sens = self.head.step(self.truth)
        self.hist = deque([self._obs_frame()] * self.frame_stack, maxlen=self.frame_stack)
        return self._obs(), self._info()

    # ------------------------------------------------------------- sim truth
    def _truth(self):
        m, d = self.model, self.data
        ranges = d.sensordata[0:4].copy()
        if self.head_type == "single_tof":
            ranges[1:] = -1.0
        gap = mujoco.mj_geomDistance(m, d, self.id_tip, self.id_wall, 1.0, None)
        force, hit = self._contact_forces()
        R = d.xmat[self.id_drone].reshape(3, 3).copy()
        probe_x = d.xmat[self.id_probe].reshape(3, 3)[:, 0]
        p = d.xpos[self.id_drone].copy()
        upright = float(np.arccos(np.clip(R[2, 2], -1, 1)))
        return dict(
            tof_ranges=ranges, gap=gap, force=force, body_hit=hit,
            p=p, v=d.qvel[0:3].copy(), w=d.qvel[3:6].copy(), a=d.qacc[0:3].copy(), R=R, arm=d.qpos[self.arm_qadr],
            x=p[0], z=p[2], pitch=upright,
            tilt=float(np.arccos(np.clip(probe_x @ self.n_true, -1, 1))),
            **self._truth_extra(d),
        )

    # ------------------------------------------------------------------- obs
    def _obs_frame(self):
        s = self.sens
        _, nh, t = self.ctrl._wall_frame(s)
        R = s["R"]
        roll = np.arctan2(R[2, 1], R[2, 2])
        pitch = -np.arcsin(np.clip(R[2, 0], -1, 1))
        heading = np.arctan2(R[1, 0], R[0, 0])
        yaw_err = np.angle(np.exp(1j * (heading - np.arctan2(nh[1], nh[0]))))
        lat = (s["p"] - self.ctrl.lateral_ref) @ t if self.ctrl.lateral_ref is not None else 0.0
        base = [
            (s["p"][2] - 1.0) / 0.1, (s["v"] @ nh) / 0.5, (s["v"] @ t) / 0.5, s["v"][2] / 0.5,
            lat / 0.1, roll / 0.3, pitch / 0.3, yaw_err / 0.3, *(s["w"] / 2.0),
            s["arm"] / 0.5, s["force"] / self.f_ref, float(self.ctrl.phase), *self.prev_action,
        ]
        if self.obs_set == "array":
            base += [
                np.clip(s["gap"], -0.01, 1.0) / 0.3, np.clip(s["gap_rate"], -2, 2) / 0.5,
                np.clip(s["ttc"], 0, 2) / 2.0, np.clip(s["rel_pitch"], -0.5, 0.5) / 0.2,
                np.clip(s["rel_yaw"], -0.5, 0.5) / 0.2, s["tof_valid"] / 4.0, float(s["cap_valid"]),
            ]
        return np.asarray(base, dtype=np.float32)

    def _info(self):
        t, s = self.truth, self.sens
        return dict(
            t=self.steps * self.dt, force_true=t["force"], force_meas=s["force"], gap_true=t["gap"],
            gap_est=s["gap"], tilt=t["tilt"], tilt_est=s["tilt_est"], z=t["z"], x=t["x"],
            pitch=t["pitch"], valid=getattr(self, "valid", False), params=dict(self.params), ep=dict(self.ep),
        )
