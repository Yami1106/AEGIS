"""Gymnasium environment: aerial contact inspection with learned model correction.

The RL action is NOT a motor command. It is the model correction
    d_hat = [F_n_hat, tau_pitch_hat]
that is injected into the controller's prediction model (see controllers.py).

controller:
    "nominal"  - d_hat = 0 (action ignored)
    "dob"      - d_hat from a disturbance observer (action ignored)
    "rl"       - d_hat = policy action
    "rl+dob"   - d_hat = DOB + policy action (residual on top of DOB)

obs_set (what the policy sees):
    "array"    - pose/IMU + load cell + the fused pre-contact sensing head
    "basic"    - pose/IMU + load cell only (ablation: no pre-contact sensing)

head (what sensors the robot has at all):
    "full"       - 3x ToF + capacitive + load cell
    "single_tof" - one centre ToF + load cell (ablation: no wall angle, no cap)
"""
from __future__ import annotations

from collections import deque

import gymnasium as gym
import mujoco
import numpy as np

from .controllers import ContactController
from .scene import build_xml
from .sensors import PreContactSensorHead, SensorConfig

SOLREF_TO_STIFFNESS = 4.4  # measured: effective N/m ~= 4.4 * |solref[0]|
TIP_REACH_X = 0.08 + 0.45 + 0.012  # body origin -> tip face at zero pitch/arm
TIP_Z = -0.06

TRAIN_RANGES = dict(
    payload=(0.0, 0.45),            # kg, nominal 0.2
    stiffness=(2e3, 4e4),           # N/m, log-uniform
    damping_ratio=(0.1, 0.8),       # wall contact damping (impact restitution)
    v_approach=(0.15, 0.5),         # m/s final approach speed
    wall_tilt=(-0.14, 0.14),        # rad (~ +-8 deg)
    gap0=(0.3, 0.8),                # m initial tip-to-wall distance
    jump_prob=0.25,                 # chance of a sudden payload change during the episode
)
# Out-of-distribution: values outside the training ranges
OOD_RANGES = dict(
    payload=(0.45, 0.55),
    stiffness=(4e4, 6e4),
    damping_ratio=(0.08, 0.1),
    v_approach=(0.5, 0.55),
    wall_tilt=(-0.16, 0.16),
    gap0=(0.3, 0.8),
)


class AerialContactEnv(gym.Env):
    metadata = {"render_modes": ["rgb_array"], "render_fps": 50}

    def __init__(self, controller="rl", obs_set="array", head="full", ranges=None,
                 episode_s=6.0, f_ref=5.0, frame_stack=3, render_mode=None, params=None):
        self.model = mujoco.MjModel.from_xml_string(build_xml(dim=2))
        self.data = mujoco.MjData(self.model)
        self.frame_skip = 10
        self.dt = self.model.opt.timestep * self.frame_skip  # 100 Hz control
        self.controller_type = controller
        self.obs_set = obs_set
        self.head_type = head
        self.ranges = ranges or TRAIN_RANGES
        self.fixed_params = params  # dict overriding random draws (for eval/demo)
        self.max_steps = int(episode_s / self.dt)
        self.f_ref = f_ref
        self.frame_stack = frame_stack
        self.render_mode = render_mode
        self._renderer = None

        m = self.model
        self.id_drone = m.body("drone").id
        self.id_payload = m.body("payload").id
        self.id_wall_body = m.body("wall").id
        self.id_wall = m.geom("wall").id
        self.id_tip = m.geom("tip").id
        self.id_floor = m.geom("floor").id
        self.payload_inertia0 = m.body_inertia[self.id_payload].copy()

        self.ctrl = ContactController(use_dob=controller in ("dob", "rl+dob"), dt=self.dt)
        self.head = PreContactSensorHead(SensorConfig(), dt=self.dt)

        self.act_scale = np.array([6.0, 0.6])  # N, N*m
        self.action_space = gym.spaces.Box(-1.0, 1.0, shape=(2,), dtype=np.float32)
        n = 10 + (6 if obs_set == "array" else 0)
        self.observation_space = gym.spaces.Box(-np.inf, np.inf, shape=(n * frame_stack,), dtype=np.float32)

    # ------------------------------------------------------------------ setup
    def _sample_params(self):
        r, rng = self.ranges, self.np_random
        p = dict(
            payload=rng.uniform(*r["payload"]),
            stiffness=float(np.exp(rng.uniform(*np.log(r["stiffness"])))),
            damping_ratio=rng.uniform(*r["damping_ratio"]),
            v_approach=rng.uniform(*r["v_approach"]),
            wall_tilt=rng.uniform(*r["wall_tilt"]),
            gap0=rng.uniform(*r["gap0"]),
            payload_jump=None,
        )
        if rng.random() < r.get("jump_prob", 0.0):
            p["payload_jump"] = (rng.uniform(2.0, 5.0), rng.uniform(*r["payload"]))
        if self.fixed_params:
            p.update(self.fixed_params)
        return p

    def _apply_params(self, p):
        m = self.model
        self._set_payload(p["payload"])
        k = p["stiffness"] / SOLREF_TO_STIFFNESS
        m_eff = 0.5  # rough effective mass at the tip
        b = 2 * p["damping_ratio"] * np.sqrt(k * m_eff)
        m.geom_solref[self.id_wall] = [-k, -b]
        # Wall face passes through (wall_x, tip height), tilted by wall_tilt
        wall_x = TIP_REACH_X + p["gap0"]
        m.body_pos[self.id_wall_body] = [wall_x, 0.0, 1.0 + TIP_Z]
        a = p["wall_tilt"]
        m.body_quat[self.id_wall_body] = [np.cos(a / 2), 0.0, np.sin(a / 2), 0.0]

    def _set_payload(self, mass):
        mass = max(mass, 1e-4)
        self.model.body_mass[self.id_payload] = mass
        self.model.body_inertia[self.id_payload] = self.payload_inertia0 * mass / 0.2

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        self.params = self._sample_params()
        self._apply_params(self.params)
        mujoco.mj_resetData(self.model, self.data)
        mujoco.mj_forward(self.model, self.data)

        self.ctrl.reset(z_ref=1.0, f_ref=self.f_ref, v_approach=self.params["v_approach"])
        self.head.reset(rng=np.random.default_rng(self.np_random.integers(1 << 31)))
        if self.head_type == "single_tof":
            self.head.cfg.cap_range = -1.0  # disables the capacitive sensor
        self.steps = 0
        self.prev_action = np.zeros(2)
        self.established = False
        self.est_timer = 0.0
        self.zero_force_timer = 0.0
        self.contact_losses = 0
        self.f_window = deque(maxlen=10)
        self.ep = dict(peak_force=0.0, valid_steps=0, contact_steps=0, losses=0)
        self.truth = self._truth()
        self.sens = self.head.step(self.truth)
        self.hist = deque([self._obs_frame()] * self.frame_stack, maxlen=self.frame_stack)
        return self._obs(), self._info()

    # ------------------------------------------------------------- sim truth
    def _contact_forces(self):
        m, d = self.model, self.data
        f6 = np.zeros(6)
        tip_force, body_hit = 0.0, False
        for i in range(d.ncon):
            c = d.contact[i]
            pair = {c.geom1, c.geom2}
            if pair == {self.id_tip, self.id_wall}:
                mujoco.mj_contactForce(m, d, i, f6)
                tip_force += f6[0]
            elif self.id_wall in pair or self.id_floor in pair:
                body_hit = True
        return tip_force, body_hit

    def _truth(self):
        m, d = self.model, self.data
        ranges = d.sensordata[0:3].copy()
        if self.head_type == "single_tof":
            ranges[[0, 2]] = -1.0
        gap = mujoco.mj_geomDistance(m, d, self.id_tip, self.id_wall, 1.0, None)
        force, hit = self._contact_forces()
        pos = d.xpos[self.id_drone]
        return dict(
            tof_ranges=ranges, gap=gap, force=force, body_hit=hit,
            x=pos[0], z=pos[2], pitch=d.qpos[2], arm=d.qpos[3],
            vx=d.qvel[0], vz=d.qvel[1], pitch_rate=d.qvel[2], ax=d.qacc[0],
            tilt=d.qpos[2] + d.qpos[3] - self.params["wall_tilt"],
        )

    # ------------------------------------------------------------------ step
    def step(self, action):
        action = np.clip(np.asarray(action, dtype=float), -1, 1)
        d_ext = action * self.act_scale if self.controller_type.startswith("rl") else np.zeros(2)
        u, cinfo = self.ctrl.compute(self.sens, d_ext)
        self.data.ctrl[:] = u

        peak = 0.0
        for _ in range(self.frame_skip):
            self._inner_control()
            mujoco.mj_step(self.model, self.data)
            f, _ = self._contact_forces()
            peak = max(peak, f)
        self.steps += 1
        jump = self.params.get("payload_jump")  # (time_s, new_mass): sudden parametric change
        if jump is not None and abs(self.steps * self.dt - jump[0]) < 0.5 * self.dt:
            self._set_payload(jump[1])
        self.head.advance()
        self.truth = t = self._truth()
        self.sens = self.head.step(t)

        reward, terminated = self._reward(t, peak, action)
        truncated = self.steps >= self.max_steps
        self.prev_action = action
        self.hist.append(self._obs_frame())
        info = self._info()
        info.update(peak_force_step=peak, phase=cinfo["phase"], d_hat=cinfo["d_hat"])
        return self._obs(), reward, terminated, truncated, info

    def _inner_control(self):
        """Hook for a fast (1 kHz) inner loop; the default robots need none."""

    def _reward(self, t, peak, action):
        fr = self.f_ref
        f = t["force"]
        # contact bookkeeping
        if f > 0.5:
            self.est_timer += self.dt
            self.zero_force_timer = 0.0
            if self.est_timer > 0.1:
                self.established = True
        else:
            self.est_timer = 0.0
        lost = False
        if self.established and f < 0.05:
            self.zero_force_timer += self.dt
            if self.zero_force_timer >= 0.03 and self.zero_force_timer < 0.03 + self.dt:
                lost = True
                self.ep["losses"] += 1
        self.ep["peak_force"] = max(self.ep["peak_force"], peak)

        # A reading is valid when the force averaged over the probe's 0.1 s
        # measurement window is within +-1 N of the target and tilt < 3 deg.
        self.f_window.append(f)
        f_avg = float(np.mean(self.f_window))
        valid = self.established and abs(f_avg - fr) < 1.0 and abs(t["tilt"]) < np.deg2rad(3)
        self.ep["valid_steps"] += int(valid)
        self.ep["contact_steps"] += int(f > 0.5)
        self.valid = valid

        r = 0.0
        if self.established:
            r -= abs(f - fr) / fr
        else:
            r -= 0.3  # not yet touching: stops the policy from learning to avoid the wall
        r -= 0.5 * min(abs(t["tilt"]) / 0.1, 3.0)
        r -= 0.3 * min(abs(t["z"] - 1.0) / 0.1, 3.0)
        r -= 1.0 * max(0.0, peak - 2 * fr) / fr
        r -= 5.0 * lost
        r += 1.0 * valid
        r -= 0.02 * float(np.sum(np.square(action - self.prev_action)))

        crashed = t["z"] < 0.3 or abs(t["pitch"]) > 1.0 or t["body_hit"]
        if crashed:
            r -= 50.0
        return r, bool(crashed)

    # ------------------------------------------------------------------- obs
    def _obs_frame(self):
        s = self.sens
        base = [
            (s["z"] - 1.0) / 0.1, s["vx"] / 0.5, s["vz"] / 0.5, s["pitch"] / 0.3,
            s["pitch_rate"] / 2.0, s["arm"] / 0.5, s["force"] / self.f_ref,
            float(self.ctrl.phase), *self.prev_action,
        ]
        if self.obs_set == "array":
            base += [
                np.clip(s["gap"], -0.01, 1.0) / 0.3, np.clip(s["gap_rate"], -2, 2) / 0.5,
                np.clip(s["ttc"], 0, 2) / 2.0, np.clip(s["wall_rel_angle"], -0.5, 0.5) / 0.2,
                s["tof_valid"] / 3.0, float(s["cap_valid"]),
            ]
        return np.asarray(base, dtype=np.float32)

    def _obs(self):
        return np.concatenate(self.hist).astype(np.float32)

    def _info(self):
        t, s = self.truth, self.sens
        return dict(
            t=self.steps * self.dt, force_true=t["force"], force_meas=s["force"], gap_true=t["gap"],
            gap_est=s["gap"], tilt=t["tilt"], tilt_est=s["wall_rel_angle"], z=t["z"], x=t["x"],
            pitch=t["pitch"], valid=getattr(self, "valid", False), params=dict(self.params), ep=dict(self.ep),
        )

    # ---------------------------------------------------------------- render
    def render(self):
        if self._renderer is None:
            self._renderer = mujoco.Renderer(self.model, 540, 960)
            self._cam = mujoco.MjvCamera()
            self._cam.type = mujoco.mjtCamera.mjCAMERA_FREE
            self._cam.azimuth, self._cam.elevation, self._cam.distance = 90.0, -4.0, 1.9
        wall_x = self.model.body_pos[self.id_wall_body][0]
        self._cam.lookat[:] = [0.5 * (wall_x + self.data.xpos[self.id_drone][0]) + 0.05, 0.0, 0.95]
        self._renderer.update_scene(self.data, self._cam)
        return self._renderer.render()

    def close(self):
        if self._renderer is not None:
            self._renderer.close()
            self._renderer = None
