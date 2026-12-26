"""
Flight environment for carrying a load: unknown payload in the gripper, arm moving, non-repeating paths.

What the controller is allowed to know (the plant may differ from all of this):
    - the nominal robot model, plus m_hat: its current estimate of the payload mass
    - the measured drone pose and speed, and the measured joint angles and speeds
It does NOT read the true CoM or the true mass. Every model quantity is recomputed from the nominal model with m_hat
in the hand: CoM, r_c(q), J_c(q), total mass, arm gravity and inertia, and the arm's momentum feed-forward.
So one learned number corrects thrust, drone torque and arm torque together, and the correction stays right as the
arm moves (a constant pitch correction cannot, because the payload's torque depends on the arm pose).

The older free corrections [f_hat, tau_hat] are still accepted, to compare against.

Paths:
    line, circle, spiral    from am_env.py
    zigzag                  fixed list of legs, all different in length, width and height: nothing repeats
    random<N>               a different smooth random path for each N

Payload can change during a flight (grab / release): schedule = [(t, mass_kg), ...].

Usage (from the repo root):
    python Code/load_env.py --traj zigzag --payload 0.3 --m-hat 0.3     # watch (m_hat = true mass: ideal)
    python Code/load_env.py --traj zigzag --payload 0.3                 # no estimate: watch it sag
"""

import argparse
import sys
from pathlib import Path

import mujoco
import numpy as np
from scipy.interpolate import CubicSpline

sys.path.insert(0, str(Path(__file__).resolve().parent))
from am_env import G, MODEL_PATH, WN_R, WN_X, ZETA_R, ZETA_X, Z0, full_mass_matrix, progress, reference, view  # noqa: E402
from fly_manipulator import ArmController  # noqa: E402
from moving_arm import ARM_POSE, ARM_SEG, RandomArmMotion  # noqa: E402
from am_env import AMEnv  # noqa: E402
from quadrotor_sim import SE3Controller  # noqa: E402

M_HAT_MAX = 0.5      # kg; the estimate is kept in [0, M_HAT_MAX]
MAX_LOAD = 0.4       # kg; arm straight forward needs 1.92 of the 2 N*m body moment here (0.5 kg needs 2.23: not flyable)

# dx, dy, dz of each zigzag leg: all different, so the path never repeats itself
ZIGZAG_LEGS = [(0.5, 0.9, 0.0), (0.7, -1.5, 0.3), (0.4, 1.1, -0.2), (0.9, -0.7, 0.4), (0.3, 1.6, -0.5),
               (0.8, -1.2, 0.1), (0.6, 0.5, 0.3), (0.5, -1.7, -0.3), (1.0, 1.0, 0.2), (0.4, -0.6, -0.4)]
PATH_SPEED = 0.75    # m/s, mean speed along a leg


def _spline(legs, speed=PATH_SPEED):
    pts = np.vstack([[0.0, 0.0, Z0], np.array([0.0, 0.0, Z0]) + np.cumsum(legs, axis=0)])
    dt = np.maximum(np.linalg.norm(np.diff(pts, axis=0), axis=1) / speed, 1.0)
    return CubicSpline(np.concatenate([[0.0], np.cumsum(dt)]), pts, bc_type="natural")


def _zigzag_spiral(n_legs=4, r=0.6, rise=0.15, turns=2.0, speed=PATH_SPEED):
    """The first zigzag legs, then a rising spiral that starts where the zigzag ends."""
    pts = np.vstack([[0.0, 0.0, Z0], np.array([0.0, 0.0, Z0]) + np.cumsum(ZIGZAG_LEGS[:n_legs], axis=0)])
    times = np.concatenate([[0.0], np.cumsum(np.maximum(np.linalg.norm(np.diff(pts, axis=0), axis=1) / speed, 1.0))])
    th = np.linspace(np.pi, np.pi + 2 * np.pi * turns, int(16 * turns) + 1)[1:]
    centre = pts[-1] + np.array([r, 0.0, 0.0])
    spiral = centre + np.column_stack([r * np.cos(th), r * np.sin(th), rise * (th - np.pi) / (2 * np.pi)])
    step = 2 * np.pi * r / 16 / speed
    return CubicSpline(np.concatenate([times, times[-1] + step * np.arange(1, len(th) + 1)]), np.vstack([pts, spiral]), bc_type="natural")


def random_legs(seed, n=14):
    rng = np.random.default_rng(seed)
    legs, side = [], rng.choice([-1.0, 1.0])
    for _ in range(n):
        legs.append((rng.uniform(0.3, 1.0), side * rng.uniform(0.4, 1.6), rng.uniform(-0.4, 0.4)))
        side = -side
    # keep the height in a safe band
    z = 0.0
    for i, (dx, dy, dz) in enumerate(legs):
        dz = dz if -0.5 < z + dz < 0.8 else -dz
        legs[i], z = (dx, dy, dz), z + dz
    return legs


_splines = {}


def path_reference(name, t):
    """x_d, v_d, a_d at time t. Starts at rest (same time-warp as am_env), stops at the end of the path."""
    if name in ("line", "circle", "spiral"):
        return reference(name, t)
    if name not in _splines:
        if name == "zigzag_spiral":
            _splines[name] = _zigzag_spiral()
        else:
            _splines[name] = _spline(ZIGZAG_LEGS if name == "zigzag" else random_legs(int(name.removeprefix("random"))))
    sp = _splines[name]
    p, pd, pdd = progress(t)
    if p >= sp.x[-1]:
        return sp(sp.x[-1]), np.zeros(3), np.zeros(3)
    dx = sp(p, 1)
    return sp(p), dx * pd, sp(p, 2) * pd**2 + dx * pdd


class LoadEnv(AMEnv):
    KD_MAX, TAU_MAX, BETA = 40.0, 3.0, 0.8  # stiff arm: at most 20 rad/s; see arm_gains
    # Soft arm: each joint motor is a spring and a light damper towards its planned pose, plus the weight of the arm as the controller
    # knows it (its load estimate included). A load it is not told about makes the arm sag, and the arm swings when the drone moves.
    # At 0.4 kg: 12 deg of sag at the shoulder, swinging at about 1.5 Hz.
    SOFT_ARM = True
    ARM_KP = np.array([6.0, 6.0, 3.0, 1.0])         # N*m/rad
    ARM_KD = np.array([0.15, 0.15, 0.06, 0.01])     # N*m*s/rad
    path_reference = staticmethod(path_reference)
    CRASH_TILT, CRASH_DIST = 100.0, 5.0     # a flight past these (deg, m from the path) has failed: it ends and is counted as a crash

    def __init__(self):
        super().__init__()                  # self.model: the plant (true masses); m, r_c, J_c: nominal, arm forward
        self.nom = mujoco.MjModel.from_xml_path(str(MODEL_PATH))    # the controller's model
        self.nd, self.scratch = mujoco.MjData(self.nom), mujoco.MjData(self.nom)
        self.qadr = np.array([self.model.jnt_qposadr[self.model.joint(j).id] for j in ("q1", "q2", "q3", "q4")])
        self.dofs = np.array([self.model.jnt_dofadr[self.model.joint(j).id] for j in ("q1", "q2", "q3", "q4")])
        self.M_full = np.zeros((self.model.nv, self.model.nv))
        self.m_hat = 0.0
        self.drone_mass0 = self.model.body_mass[self.drone]

    def reset(self, traj="line", payload=0.0, duration=15.0, arm_seed=0, arm="random", arm_seg=ARM_SEG["normal"],
              schedule=None, m_hat=0.0, load_body="hand", thrust_gain=1.0, noise=0.0, noise_seed=0, pushes=()):
        """load_body: where the load sits. thrust_gain: real thrust / commanded (unknown to the controller).
        noise: standard deviation of the speed sensors (m/s, rad/s), white, unknown to the plant.
        pushes: (start s, duration s, force N world xyz) on the drone's body, unknown to the controller."""
        self.traj, self.duration, self.pushes = traj, duration, list(pushes)
        self.push_now = np.zeros(3)
        self.schedule = sorted(schedule) if schedule is not None else [(0.0, payload)]
        self.m_true = self.schedule[0][1]
        self.load_id = self.drone if load_body == "drone" else self.hand
        self.thrust_gain, self.noise = thrust_gain, noise
        self.noise_rng = np.random.default_rng(noise_seed)
        self._apply_load()
        self.arm_motion = RandomArmMotion(arm_seed, duration, seg=arm_seg) if arm == "random" else None
        self.set_m_hat(m_hat)

        self.data = mujoco.MjData(self.model)
        self.data.qpos[0:3] = path_reference(traj, 0.0)[0] - self.r_c
        self.data.qpos[7:11] = ARM_POSE
        mujoco.mj_forward(self.model, self.data)

        self.ctrl = SE3Controller(self.m, np.diag(self.J_c))
        self.ctrl.J = self.J_c
        self.arm = ArmController(self.model, ["q1", "q2", "q3", "q4"])
        self.H_prev = self.J_prev = None
        self.e_R = np.zeros(3)
        self.log = []
        self.stats = dict(arm_err=0.0, arm_sq=0.0, m_sat=0, tau_sat=0, contacts=0, m_peak=0.0, f_peak=0.0, n=0, crashed=False)
        self.impulse = np.zeros(3)                      # commanded thrust impulse since the last read (world, N*s)
        return self.observe()

    def _apply_load(self):
        self.model.body_mass[self.hand], self.model.body_mass[self.drone] = self.hand_mass0, self.drone_mass0
        self.model.body_mass[self.load_id] += self.m_true

    def _measure(self):
        """The speeds the controller reads: true speeds + sensor noise."""
        self.vm = self.data.qvel.copy()
        if self.noise > 0:
            self.vm += self.noise_rng.normal(0.0, self.noise, self.vm.shape)

    # ------------------------------------------------------------ the controller's view of the robot
    def set_m_hat(self, m_hat):
        m_hat = float(np.clip(m_hat, 0.0, M_HAT_MAX))
        if m_hat != self.m_hat:
            self.H_prev = self.J_prev = None         # a step in the estimate is not a real change of momentum
        self.m_hat = m_hat
        self.nom.body_mass[self.hand] = self.hand_mass0 + self.m_hat
        mujoco.mj_setConst(self.nom, self.nd)        # recompute subtree masses; overwrites nd.qpos, synced before use
        self.m_total = self.m + self.m_hat

    def _sync(self):
        """Nominal model at the measured pose and speeds."""
        n, nd, d = self.nom, self.nd, self.data
        self._measure()
        nd.qpos[:], nd.qvel[:] = d.qpos, self.vm
        mujoco.mj_fwdPosition(n, nd)
        mujoco.mj_fwdVelocity(n, nd)
        mujoco.mj_subtreeVel(n, nd)
        return nd.subtree_com[self.drone].copy(), nd.subtree_linvel[self.drone].copy()

    def true_com(self):
        return self.model.body_mass[1:] @ self.data.xipos[1:] / self.model.body_mass[1:].sum()

    def arm_reference(self, t):
        return self.arm_motion(t) if self.arm_motion is not None else (ARM_POSE, np.zeros(4), np.zeros(4))

    def arm_momentum(self, qd_d):
        """Angular momentum about the CoM (world) from the planned joint speeds alone: no feedback from applied torque."""
        s = self.scratch
        s.qpos[:] = self.data.qpos
        s.qvel[:] = 0.0
        s.qvel[self.dofs] = qd_d
        mujoco.mj_kinematics(self.nom, s)
        mujoco.mj_comPos(self.nom, s)
        mujoco.mj_comVel(self.nom, s)
        mujoco.mj_subtreeVel(self.nom, s)
        return s.subtree_angmom[self.drone].copy()

    def observe(self):
        x, v = self._sync()
        x_d, v_d, _ = path_reference(self.traj, self.data.time)
        return dict(t=self.data.time, x=x, x_d=x_d, e_x=x - x_d, e_v=v - v_d, e_R=self.e_R.copy(),
                    Omega=self.vm[3:6].copy(), q=self.data.qpos[self.qadr].copy(),
                    qd=self.vm[self.dofs].copy(), m_hat=self.m_hat)

    # ------------------------------------------------------------ one physics step
    def drone_command(self, x, v, R, Omega, x_d, v_d, a_d, qd_d, f_hat, tau_hat):
        """Geometric controller on the CoM + thrust-offset compensation + the arm's momentum feed-forward."""
        d, c = self.data, self.ctrl
        r_c = R.T @ (x - d.xpos[self.drone])
        J_c = self.M_full[3:6, 3:6] - self.m_total * (r_c @ r_c * np.eye(3) - np.outer(r_c, r_c))
        c.m, c.J = self.m_total, J_c
        c.k_x, c.k_v = self.m_total * WN_X**2, 2 * ZETA_X * self.m_total * WN_X
        c.k_R, c.k_Omega = np.diag(J_c) * WN_R**2, 2 * ZETA_R * np.diag(J_c) * WN_R

        a_ff = a_d + np.array([0.0, 0.0, f_hat / self.m_total])
        f, M = c.compute(x, v, R, Omega, x_d, v_d, a_ff, np.array([1.0, 0.0, 0.0]))
        M = M + np.cross(r_c, np.array([0.0, 0.0, f]))      # thrust-offset compensation, with the current r_c
        H_arm = self.arm_momentum(qd_d)
        if self.H_prev is not None and self.J_prev is not None:
            M = M + (J_c - self.J_prev) / self.dt @ Omega + R.T @ (H_arm - self.H_prev) / self.dt
        self.H_prev, self.J_prev = H_arm, J_c
        M[1] += tau_hat
        return f, M, a_ff

    def physics_step(self, f_hat=0.0, tau_hat=0.0):
        d = self.data
        for t_change, mass in self.schedule:            # grab / release
            if d.time >= t_change:
                self.m_true = mass
        self._apply_load()

        x, v = self._sync()
        R = d.xmat[self.drone].reshape(3, 3).copy()
        Omega = self.vm[3:6].copy()
        x_d, v_d, a_d = path_reference(self.traj, d.time)
        full_mass_matrix(self.nom, self.nd, self.M_full)

        q_d, qd_d, qdd_d = self.arm_reference(d.time)
        f, M, a_ff = self.drone_command(x, v, R, Omega, x_d, v_d, a_d, qd_d, f_hat, tau_hat)
        self.e_R = self._attitude_error(R, x, v, x_d, v_d, a_ff)

        q, qd = d.qpos[self.qadr], self.vm[self.dofs]
        if self.SOFT_ARM:
            tau = self.ARM_KP * (q_d - q) + self.ARM_KD * (qd_d - qd) + self.arm_weight()
        else:
            Maa = self.M_full[np.ix_(self.dofs, self.dofs)]
            kp, kd = self.arm_gains(Maa)
            tau = Maa @ (qdd_d + kp * (q_d - q) + kd * (qd_d - qd)) + self.nd.qfrc_bias[self.dofs]

        f_cmd = np.clip(f, 0.0, self.f_max)
        d.ctrl[self.act["thrust"]] = self.thrust_gain * f_cmd
        self.impulse += f_cmd * R[:, 2] * self.dt
        d.ctrl[[self.act["mx"], self.act["my"], self.act["mz"]]] = np.clip(M, -self.m_max, self.m_max)
        d.ctrl[[self.act["tau1"], self.act["tau2"], self.act["tau3"], self.act["tau4"]]] = \
            np.clip(tau, -self.TAU_MAX, self.TAU_MAX)
        s = self.stats
        s["arm_err"] = max(s["arm_err"], float(np.abs(q_d - q).max()))
        s["arm_sq"] += float(np.sum((q_d - q) ** 2))
        s["n"] += 1
        s["m_sat"] += int(np.any(np.abs(M) > self.m_max))
        s["tau_sat"] += int(np.any(np.abs(tau) > self.TAU_MAX))
        s["m_peak"] = max(s["m_peak"], float(np.abs(M).max()))
        s["f_peak"] = max(s["f_peak"], float(f))
        s["contacts"] = max(s["contacts"], d.ncon)
        self.push_now = sum((np.asarray(F, dtype=float) for t0, T, F in self.pushes if t0 <= d.time < t0 + T), np.zeros(3))
        d.xfrc_applied[self.drone, :3] = self.push_now
        t_before = d.time
        mujoco.mj_step(self.model, d)
        if d.time < t_before:                           # MuJoCo blew up and reset itself: time went back to 0
            s["crashed"] = True
            return
        tilt = np.degrees(np.arccos(np.clip(R[2, 2], -1.0, 1.0)))
        self.log.append([d.time, *self.true_com(), *x_d, f_hat, tau_hat, tilt, self.m_hat, self.m_true, *x])
        s["crashed"] = bool(tilt > self.CRASH_TILT or np.linalg.norm(self.true_com() - x_d) > self.CRASH_DIST)

    def arm_weight(self):
        """Joint torques that hold up the arm (and the estimated load) at the measured pose: gravity only, no speed terms."""
        s = self.scratch
        s.qpos[:] = self.data.qpos
        s.qvel[:] = 0.0
        mujoco.mj_kinematics(self.nom, s)
        mujoco.mj_comPos(self.nom, s)
        out = np.zeros(self.nom.nv)
        mujoco.mj_rne(self.nom, s, 0, out)
        return out[self.dofs]

    def arm_gains(self, Maa):
        """Critically damped gains per joint, softened where the joint would otherwise shake the drone.

        A joint pushes against the drone, which is far lighter in rotation than a loaded arm: at high frequency the
        joint sees the free-floating inertia M_eff (Schur complement), up to ~20x smaller than Maa. The velocity gain
        then acts as kd * Maa / M_eff, and above about 1 / dt the 500 Hz loop goes unstable. So kd is capped per joint.
        """
        Mab = self.M_full[np.ix_(self.dofs, np.arange(6))]
        M_eff = Maa - Mab @ np.linalg.solve(self.M_full[:6, :6], Mab.T)
        kd = np.minimum(self.KD_MAX, self.BETA * np.diag(M_eff) / (np.diag(Maa) * self.dt))
        return (kd / 2) ** 2, kd

    def _attitude_error(self, R, x, v, x_d, v_d, a_ff):
        c = self.ctrl
        A = -c.k_x * (x - x_d) - c.k_v * (v - v_d) + self.m_total * G * np.array([0, 0, 1.0]) + self.m_total * a_ff
        b3 = A / np.linalg.norm(A)
        b2 = np.cross(b3, [1.0, 0, 0]); b2 /= np.linalg.norm(b2)
        R_d = np.column_stack([np.cross(b2, b3), b2, b3])
        E = R_d.T @ R - R.T @ R_d
        return 0.5 * np.array([E[2, 1], E[0, 2], E[1, 0]])

    def step(self, f_hat=0.0, tau_hat=0.0, m_hat=None):
        """Hold the corrections for DT_AGENT seconds. Returns (observation, done)."""
        if m_hat is not None:
            self.set_m_hat(m_hat)
        for _ in range(int(round(self.DT_AGENT / self.dt))):
            self.physics_step(f_hat, tau_hat)
            if self.stats["crashed"]:
                break
        return self.observe(), self.stats["crashed"] or self.data.time >= self.duration - 1e-9


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--traj", default="zigzag", help="line, circle, spiral, zigzag, random<N>")
    p.add_argument("--payload", type=float, default=0.0)
    p.add_argument("--m-hat", type=float, default=0.0, help="the controller's payload estimate (fixed for this flight)")
    p.add_argument("--seed", type=int, default=0, help="random arm motion")
    p.add_argument("--speed", choices=list(ARM_SEG), default="normal")
    p.add_argument("--duration", type=float, default=15.0)
    p.add_argument("--headless", action="store_true")
    a = p.parse_args()
    env = LoadEnv()
    env.reset(a.traj, a.payload, a.duration, a.seed, arm_seg=ARM_SEG[a.speed], m_hat=a.m_hat)
    if a.headless:
        done = False
        while not done:
            _, done = env.step()
        L = np.asarray(env.log)
        keep = L[:, 0] >= 3.0
        err = np.linalg.norm(L[keep, 1:4] - L[keep, 4:7], axis=1) * 100
        print(f"{a.traj}, payload {a.payload} kg, m_hat {a.m_hat} kg: RMS {np.sqrt(np.mean(err**2)):.2f} cm, peak {err.max():.2f} cm, "
              f"max tilt {L[keep, 9].max():.1f} deg, {env.stats}")
    else:
        view(env)
