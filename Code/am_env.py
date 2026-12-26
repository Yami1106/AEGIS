"""
Flight environment for the learning strategies.

The 4-link aerial manipulator (arm frozen straight forward, as in liftoff.py) flies a reference trajectory with
the lift-off controller: SE(3) tracking of the centre of mass (CoM) + thrust-offset compensation.

Trajectories (CoM reference, all start at rest and speed up smoothly):
    line    straight line along +x at constant height                (1D motion)
    circle  circle of radius 1 m in the horizontal plane              (2D motion)
    spiral  the same circle while climbing                            (3D motion)

Model error: a payload of mass m_p can be put in the gripper. The controller is built from the nominal model and
does not know about it, so the robot sags (missing weight) and tilts (payload torque). A learning agent can add
two corrections to the controller's model, the same structure as d_t = [F_hat, tau_pitch_hat] in the proposal:
    f_hat    [N]    added to the desired force along world z
    tau_hat  [N*m]  added to the pitch moment (body y)

Usage (from the repo root), watch the controller fly without learning:
    python Code/am_env.py --traj spiral
    python Code/am_env.py --traj circle --payload 0.1      # payload, no correction: watch it sag
"""

import argparse
import sys
import time
from pathlib import Path

import mujoco
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fly_manipulator import ArmController, full_mass_matrix  # noqa: E402
from quadrotor_sim import SE3Controller                      # noqa: E402

MODEL_PATH = ROOT / "Code" / "aerial_manipulator_custom_legs.xml"
ARM_POSE = np.array([0.0, -np.pi / 2, 0.0, 0.0])  # arm straight forward, below the rotors
WN_X, ZETA_X = 2.2, 0.9
WN_R, ZETA_R = 15.0, 0.8
G = 9.81
Z0 = 1.5          # flight height (m)
T_RAMP = 2.0      # time to reach full speed (s)


# ---------------------------------------------------------------- trajectories
def progress(t):
    """Time-warp p(t): speed dp/dt ramps 0 -> 1 over T_RAMP with zero initial acceleration (smoothstep)."""
    if t < T_RAMP:
        u = t / T_RAMP
        return T_RAMP * (u**3 - u**4 / 2), 3 * u**2 - 2 * u**3, (6 * u - 6 * u**2) / T_RAMP
    return T_RAMP / 2 + (t - T_RAMP), 1.0, 0.0


def path_point(name, p):
    """Position on the path at progress p, and its first/second derivative with respect to p."""
    if name == "line":            # 0.25 m/s along +x
        V = 0.25
        return np.array([V * p, 0.0, Z0]), np.array([V, 0.0, 0.0]), np.zeros(3)
    r, w = 1.0, 0.5               # circle: radius 1 m, 0.5 rad/s
    c, s = np.cos(w * p), np.sin(w * p)
    x = np.array([r * c, r * s, Z0])
    dx = np.array([-r * w * s, r * w * c, 0.0])
    ddx = np.array([-r * w**2 * c, -r * w**2 * s, 0.0])
    if name == "spiral":          # + climb at 0.1 m/s
        x[2] += 0.1 * p
        dx[2] = 0.1
    elif name != "circle":
        raise ValueError(name)
    return x, dx, ddx


def reference(name, t):
    """x_d, v_d, a_d at time t (chain rule through the time-warp)."""
    p, pd, pdd = progress(t)
    x, dx, ddx = path_point(name, p)
    return x, dx * pd, ddx * pd**2 + dx * pdd


# ---------------------------------------------------------------- environment
class AMEnv:
    DT_AGENT = 0.1    # the agent acts every 0.1 s (50 physics steps)

    def __init__(self):
        self.model = mujoco.MjModel.from_xml_path(str(MODEL_PATH))
        self.dt = self.model.opt.timestep
        self.drone = self.model.body("drone").id
        self.hand = self.model.body("hand").id
        self.hand_mass0 = self.model.body_mass[self.hand]
        self.act = {n: self.model.actuator(n).id for n in ("thrust", "mx", "my", "mz", "tau1", "tau2", "tau3", "tau4")}
        self.f_max = self.model.actuator_ctrlrange[self.act["thrust"], 1]
        self.m_max = self.model.actuator_ctrlrange[self.act["mx"], 1]

        # Nominal rigid-body properties (no payload), same as liftoff.py
        d = mujoco.MjData(self.model)
        d.qpos[7:11] = ARM_POSE
        mujoco.mj_forward(self.model, d)
        self.m = self.model.body_subtreemass[self.drone]
        self.r_c = d.subtree_com[self.drone] - d.xpos[self.drone]          # body frame = world frame here (R = I)
        M_full = np.zeros((self.model.nv, self.model.nv))
        full_mass_matrix(self.model, d, M_full)
        self.J_c = M_full[3:6, 3:6] - self.m * (self.r_c @ self.r_c * np.eye(3) - np.outer(self.r_c, self.r_c))

    def reset(self, traj="line", payload=0.0, duration=15.0):
        self.traj, self.payload, self.duration = traj, payload, duration
        self.model.body_mass[self.hand] = self.hand_mass0 + payload        # the controller is not told
        self.data = mujoco.MjData(self.model)
        x0, _, _ = reference(traj, 0.0)
        self.data.qpos[0:3] = x0 - self.r_c                                # put the nominal CoM on the start point
        self.data.qpos[7:11] = ARM_POSE
        mujoco.mj_forward(self.model, self.data)

        self.ctrl = SE3Controller(self.m, np.diag(self.J_c))
        self.ctrl.J = self.J_c
        self.ctrl.k_x, self.ctrl.k_v = self.m * WN_X**2, 2 * ZETA_X * self.m * WN_X
        self.ctrl.k_R = np.diag(self.J_c) * WN_R**2
        self.ctrl.k_Omega = 2 * ZETA_R * np.diag(self.J_c) * WN_R
        self.arm = ArmController(self.model, ["q1", "q2", "q3", "q4"])
        self.log = []
        return self.observe()

    def observe(self):
        mujoco.mj_subtreeVel(self.model, self.data)
        x = self.data.subtree_com[self.drone].copy()
        v = self.data.subtree_linvel[self.drone].copy()
        x_d, v_d, _ = reference(self.traj, self.data.time)
        return dict(t=self.data.time, x=x, x_d=x_d, e_x=x - x_d, e_v=v - v_d,
                    e_R=self.e_R.copy() if hasattr(self, "e_R") else np.zeros(3),
                    Omega=self.data.qvel[3:6].copy())

    def physics_step(self, f_hat, tau_hat):
        mujoco.mj_subtreeVel(self.model, self.data)
        x = self.data.subtree_com[self.drone].copy()
        v = self.data.subtree_linvel[self.drone].copy()
        R = self.data.xmat[self.drone].reshape(3, 3).copy()
        Omega = self.data.qvel[3:6].copy()
        x_d, v_d, a_d = reference(self.traj, self.data.time)

        # f_hat enters the desired force A = ... + m * a_d, so add it as an extra acceleration f_hat / m along z
        f, M = self.ctrl.compute(x, v, R, Omega, x_d, v_d, a_d + np.array([0.0, 0.0, f_hat / self.m]),
                                 np.array([1.0, 0.0, 0.0]))
        M = M + np.cross(self.r_c, np.array([0.0, 0.0, f]))   # thrust-offset compensation (nominal r_c)
        M[1] += tau_hat
        self.e_R = self._attitude_error(R, f, x, v, x_d, v_d, a_d, f_hat)

        self.data.ctrl[self.act["thrust"]] = np.clip(f, 0.0, self.f_max)
        self.data.ctrl[[self.act["mx"], self.act["my"], self.act["mz"]]] = np.clip(M, -self.m_max, self.m_max)
        self.data.ctrl[[self.act["tau1"], self.act["tau2"], self.act["tau3"], self.act["tau4"]]] = \
            self.arm.compute(self.model, self.data, ARM_POSE, self.dt)
        mujoco.mj_step(self.model, self.data)
        tilt = np.degrees(np.arccos(np.clip(R[2, 2], -1.0, 1.0)))
        self.log.append([self.data.time, *x, *x_d, f_hat, tau_hat, tilt])

    def _attitude_error(self, R, f, x, v, x_d, v_d, a_d, f_hat):
        # Same e_R as SE3Controller.compute (recomputed here because compute() only returns f, M)
        c = self.ctrl
        A = -c.k_x * (x - x_d) - c.k_v * (v - v_d) + self.m * G * np.array([0, 0, 1.0]) + self.m * a_d \
            + np.array([0, 0, f_hat])
        b3 = A / np.linalg.norm(A)
        b2 = np.cross(b3, [1.0, 0, 0]); b2 /= np.linalg.norm(b2)
        R_d = np.column_stack([np.cross(b2, b3), b2, b3])
        E = R_d.T @ R - R.T @ R_d
        return 0.5 * np.array([E[2, 1], E[0, 2], E[1, 0]])

    def step(self, f_hat=0.0, tau_hat=0.0):
        """Hold the corrections for DT_AGENT seconds. Returns (observation, done)."""
        for _ in range(int(round(self.DT_AGENT / self.dt))):
            self.physics_step(f_hat, tau_hat)
        return self.observe(), self.data.time >= self.duration - 1e-9


def rms_error(log, t_from=3.0):
    """RMS CoM tracking error (m) after t_from seconds."""
    L = np.asarray(log)
    keep = L[:, 0] >= t_from
    return float(np.sqrt(np.mean(np.sum((L[keep, 1:4] - L[keep, 4:7]) ** 2, axis=1))))


def view(env, policy=None):
    """Fly one episode in the MuJoCo viewer. policy(obs) -> (f_hat, tau_hat); None = controller only."""
    import mujoco.viewer
    obs = env.observe()
    f_hat = tau_hat = 0.0
    with mujoco.viewer.launch_passive(env.model, env.data) as viewer:
        done = False
        while viewer.is_running() and not done:
            t0 = time.time()
            if policy is not None:
                f_hat, tau_hat = policy(obs)
            obs, done = env.step(f_hat, tau_hat)
            viewer.user_scn.ngeom = 0
            for tr in np.arange(0.0, env.duration, 0.25):        # green reference path
                if viewer.user_scn.ngeom >= viewer.user_scn.maxgeom:
                    break
                mujoco.mjv_initGeom(viewer.user_scn.geoms[viewer.user_scn.ngeom], mujoco.mjtGeom.mjGEOM_SPHERE,
                                    [0.012, 0, 0], reference(env.traj, tr)[0], np.eye(3).flatten(),
                                    np.array([0, 1, 0, 0.4], dtype=np.float32))
                viewer.user_scn.ngeom += 1
            viewer.sync()
            remaining = env.DT_AGENT - (time.time() - t0)
            if remaining > 0:
                time.sleep(remaining)
    print(f"RMS tracking error after 3 s: {rms_error(env.log) * 100:.1f} cm")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--traj", choices=["line", "circle", "spiral"], default="line")
    p.add_argument("--payload", type=float, default=0.0, help="payload mass in the gripper (kg), unknown to the controller")
    p.add_argument("--duration", type=float, default=15.0)
    p.add_argument("--headless", action="store_true", help="no viewer: just print the tracking error")
    a = p.parse_args()
    env = AMEnv()
    env.reset(a.traj, a.payload, a.duration)
    if a.headless:
        done = False
        while not done:
            _, done = env.step()
        print(f"{a.traj}, payload {a.payload} kg: RMS tracking error after 3 s = {rms_error(env.log) * 100:.2f} cm")
    else:
        view(env)
