"""
The realistic flight for the load estimates: real-world errors in the robot, and the controller using the estimate (no help).

What is realistic (values are typical ones, chosen by us before any result; every flight draws its own):
    rotors      four rotors at +-0.1 m, 10 N each. Each follows its command with a lag (35 ms +-15 %) and a thrust error
                (+-5 %); the yaw-drag coefficient is off by +-10 %. None of it is known to the controller or the estimators.
    air         drag on the robot and random wind gusts (1 m/s standard deviation, changing over ~1.5 s)
    servos      gearbox friction on every joint (0.04 N*m dry + 0.02 N*m*s/rad viscous); torque falls with speed
                (3 N*m at rest, 0 at 10 rad/s). The torque reading from motor current is off by a common ~10 % (each joint
                another 2 %) plus 0.01 N*m offset and 0.03 N*m noise: it reads the motor, not the link behind the gearbox.
    robot       link masses off by ~5 %, the drone's mass by ~1 %. (This class can put the load up to 3 cm along the gripper;
                in our test CalibLoadEnv puts it at the end effector, which is known.)
    sensors     the same IMU, encoders and motion capture as analytic_load.Sensors; the controller flies on the estimated
                state (Kalman filter for position and speed, IMU attitude, gyro, encoders), 10 ms late
    load        unknown to the controller, which uses the estimate of the method being tested; it can be grabbed and released
                mid-flight (schedule)

The estimators themselves live in calibrated_load.py (CalibLoadEnv adds them to this flight); Regressors below is the
uncalibrated analytic estimate, kept as a reference.
"""

import sys
from pathlib import Path

import mujoco
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bayes_mass import BayesMass  # noqa: E402
from analytic_load import E3, NOISE_1X, AnalyticLoad, SensedView, Sensors, Smooth2, SpeedKF  # noqa: E402
from am_env import G, MODEL_PATH, WN_R, WN_X, ZETA_R, ZETA_X, full_mass_matrix  # noqa: E402
from load_env import LoadEnv, path_reference  # noqa: E402

ROTOR_XY = np.array([[0.1, 0.1], [0.1, -0.1], [-0.1, -0.1], [-0.1, 0.1]])
SPIN = np.array([1.0, -1.0, 1.0, -1.0])
C_TAU, F_ROTOR_MAX, TAU_MOTOR = 0.016, 10.0, 0.035
MIX = np.vstack([np.ones(4), ROTOR_XY[:, 1], -ROTOR_XY[:, 0], C_TAU * SPIN])
SERVO_TAU, SERVO_SPEED = 3.0, 10.0
FRICTION_DRY, FRICTION_VISC = 0.04, 0.02
DELAY = 0.01


def allocate(f, M):
    """Rotor thrusts for thrust f and moments M, yaw last (as real flight controllers do): roll and pitch first, then as much of the
    yaw moment as the rotors still have room for. Yaw on a quadrotor is weak (rotor drag only, 0.32 N*m at most)."""
    base = np.linalg.solve(MIX, np.r_[f, M[0], M[1], 0.0])
    if base.min() < 0.0 or base.max() > F_ROTOR_MAX:                  # not even roll and pitch fit: keep the moments, shift the thrust
        base = base + np.clip(-base.min(), 0.0, None) - np.clip(base.max() - F_ROTOR_MAX, 0.0, None)
        base = np.clip(base, 0.0, F_ROTOR_MAX)
    yaw = np.linalg.solve(MIX, np.array([0.0, 0.0, 0.0, 1.0]))      # rotor change per N*m of yaw
    room = [(F_ROTOR_MAX - b) / y if y > 0 else (0.0 - b) / y for b, y in zip(base, yaw)]
    room_neg = [(0.0 - b) / y if y > 0 else (F_ROTOR_MAX - b) / y for b, y in zip(base, yaw)]
    mz = float(np.clip(M[2], max(room_neg), min(room)))
    return np.clip(base + mz * yaw, 0.0, F_ROTOR_MAX)


def quat_of(R):
    q = np.zeros(4)
    mujoco.mju_mat2Quat(q, R.flatten())
    return q


class Regressors(AnalyticLoad):
    """The uncalibrated analytic estimate (reference). Also keeps tau_arm (nominal, no load), a0 (per kg at the hand's centre of
    mass) and a1 (per kg*m of first moment along the gripper axis), plus the smoothed torque reading."""

    def __init__(self, dt, fc=6.0, window=1.0):
        super().__init__("dynamic", dt, fc, window)
        self.off = mujoco.MjModel.from_xml_path(str(MODEL_PATH))       # 1 kg, 1 cm along the hand's z axis
        h = self.off.body("hand").id
        mh, d = self.off.body_mass[h], 0.01
        self.off.body_mass[h] = mh + 1.0
        dh = 1.0 * d / (mh + 1.0)
        self.off.body_ipos[h] = self.off.body_ipos[h] + np.array([0, 0, dh])
        self.off.body_inertia[h] = self.off.body_inertia[h] + (mh * dh**2 + 1.0 * (d - dh)**2) * np.array([1.0, 1.0, 0.0])
        self.do = mujoco.MjData(self.off)
        self.last = None

    def update(self, s):
        q, qd, qdd = self.f["q"](s.q)
        tau = self.f["tau"](s.tau)[0]
        w, wd, _ = self.f["gyro"](s.gyro)
        acc = self.f["acc"](s.acc)[0]
        self.f["up"](s.R.T @ E3)
        self.k += 1
        if self.k % 5:
            return
        qpos, qvel, qacc = np.zeros(11), np.zeros(10), np.zeros(10)
        qpos[3:7], qpos[7:11] = [1.0, 0, 0, 0], q
        qvel[3:6], qvel[6:10] = w, qd
        qacc[0:3], qacc[3:6], qacc[6:10] = acc - G * E3, wd, qdd
        t_nom = self._rne(self.nom, self.dn, qpos, qvel, qacc)
        a0 = self._rne(self.unit, self.du, qpos, qvel, qacc) - t_nom
        a1 = (self._rne(self.off, self.do, qpos, qvel, qacc) - t_nom - a0) / 0.01
        self.ab.append((a0, tau - t_nom))
        if len(self.ab) > self.n_keep:
            self.ab.pop(0)
        self.last = (t_nom, a0, a1, tau, qd)


class RealLoadEnv(LoadEnv):
    SOFT_ARM = True
    WN_ATT, YAW_SCALE = 10.0, 0.3      # attitude bandwidth (rad/s) and yaw 0.3x as stiff: chosen so the true-load controller flies (seeds 900-901)

    def reset(self, traj, duration, seed, schedule, method, flight_seed, arm="random", arm_seg=(1.0, 2.5), level=1.0):
        self.method, self.level = method, level
        rng = self.rrng = np.random.default_rng(flight_seed)
        m = self.model
        if not hasattr(self, "_defaults"):
            self._defaults = (m.body_mass.copy(), m.body_ipos.copy(), m.body_inertia.copy(), m.dof_frictionloss.copy(), m.dof_damping.copy())
            for a in ("thrust", "mx", "my", "mz"):
                m.actuator_ctrlrange[self.model.actuator(a).id] = [-100.0, 100.0]
        bm, bi, bI, fl, dp = self._defaults
        m.body_mass[:], m.body_ipos[:], m.body_inertia[:], m.dof_frictionloss[:], m.dof_damping[:] = bm, bi, bI, fl, dp
        # ---- this flight's real robot
        m.body_mass[self.drone] = bm[self.drone] * (1 + 0.01 * rng.normal())
        for name in ("link1", "link2", "link3", "hand"):
            b = m.body(name).id
            m.body_mass[b] = bm[b] * (1 + 0.05 * rng.normal())
        self.drone_mass0 = m.body_mass[self.drone]
        self.plant_hand = (m.body_mass[self.hand], bi[self.hand].copy(), bI[self.hand].copy())
        m.dof_frictionloss[6:10], m.dof_damping[6:10] = FRICTION_DRY, FRICTION_VISC
        self.motor_tau = TAU_MOTOR * (1 + rng.uniform(-0.15, 0.15, 4))
        self.motor_gain = 1 + np.clip(0.05 * rng.normal(size=4), -0.1, 0.1)
        mix = MIX.copy()
        mix[3] *= 1 + 0.10 * rng.normal()
        self.mix_true = mix
        k_common = 1 + np.clip(0.10 * rng.normal(), -0.25, 0.25)
        self.k_tau = k_common * (1 + 0.02 * rng.normal(size=4))
        self.dz = rng.uniform(-0.03, 0.03)
        self.wind_x, self.wind_a = np.zeros(3), np.exp(-self.dt / 1.5)
        self.truth = dict(k_T=float(self.motor_gain.mean()), k_tau=float(k_common), dz=float(self.dz))
        super().reset(traj, schedule[0][1], duration, seed, arm=arm, arm_seg=arm_seg, schedule=schedule, m_hat=0.0, noise=0.0)
        # ---- sensing and estimation
        self.sensors = Sensors(level, flight_seed + 1)
        self.kf = SpeedKF(level, self.dt)
        self.qd_filter = Smooth2(20.0, self.dt)
        self.reg = Regressors(self.dt)
        self.view = SensedView(m.nq, m.nv)
        self.momentum_ls = BayesMass(self.view)
        self.f_hat_rotor = np.full(4, self.m * G / 4)
        self.f_rotor = np.full(4, self.m_total_true() * G / 4)
        self.est_buffer, self.n_step, self.est = [], 0, []
        self.state, self.servo_reading, self.n_phys = None, None, 0
        return None

    def m_total_true(self):
        return float(self.model.body_mass[1:].sum())

    def _apply_load(self):
        """The load: a point mass dz along the gripper axis from the hand's centre of mass (changes the hand's mass, CoM and inertia)."""
        mh, ip0, I0 = getattr(self, "plant_hand", (self.hand_mass0, self.model.body_ipos[self.hand].copy(), self.model.body_inertia[self.hand].copy()))
        mL, dz = self.m_true, getattr(self, "dz", 0.0)
        M = mh + mL
        dh = mL * dz / M
        m = self.model
        m.body_mass[self.hand] = M
        m.body_ipos[self.hand] = ip0 + np.array([0, 0, dh])
        m.body_inertia[self.hand] = I0 + (mh * dh**2 + mL * (dz - dh)**2) * np.array([1.0, 1.0, 0.0])
        m.body_mass[self.drone] = self.drone_mass0

    # ------------------------------------------------------------ the controller's view, from the estimated state
    def _estimated(self):
        if not self.est_buffer:
            return None
        return self.est_buffer[0]

    def _nominal_at(self, st):
        n, nd = self.nom, self.nd
        nd.qpos[0:3], nd.qpos[3:7], nd.qpos[7:11] = st["p"], quat_of(st["R"]), st["q"]
        nd.qvel[0:3], nd.qvel[3:6], nd.qvel[6:10] = st["v"], st["w"], st["qd"]
        mujoco.mj_fwdPosition(n, nd)
        mujoco.mj_fwdVelocity(n, nd)
        mujoco.mj_subtreeVel(n, nd)
        return nd.subtree_com[self.drone].copy(), nd.subtree_linvel[self.drone].copy()

    def _planned(self, st, q_d, qd_d):
        """Inertia about the CoM and the arm's angular momentum at the planned arm pose and speed (base attitude as estimated)."""
        s, n = self.scratch, self.nom
        s.qpos[:] = self.nd.qpos
        s.qpos[7:11] = q_d
        s.qvel[:] = 0.0
        s.qvel[self.dofs] = qd_d
        mujoco.mj_kinematics(n, s)
        mujoco.mj_comPos(n, s)
        mujoco.mj_comVel(n, s)
        mujoco.mj_subtreeVel(n, s)
        if not hasattr(self, "_Mp"):
            self._Mp = np.zeros((n.nv, n.nv))
        mujoco.mj_crb(n, s)
        full_mass_matrix(n, s, self._Mp)
        R = st["R"]
        r_c = R.T @ (s.subtree_com[self.drone] - s.xpos[self.drone])
        J = self._Mp[3:6, 3:6] - self.m_total * (r_c @ r_c * np.eye(3) - np.outer(r_c, r_c))
        return J, s.subtree_angmom[self.drone].copy()

    def _arm_weight(self):
        s = self.scratch
        s.qpos[:] = self.nd.qpos
        s.qvel[:] = 0.0
        mujoco.mj_kinematics(self.nom, s)
        mujoco.mj_comPos(self.nom, s)
        out = np.zeros(self.nom.nv)
        mujoco.mj_rne(self.nom, s, 0, out)
        return out[self.dofs]

    def controller(self, st, t):
        x, v = self._nominal_at(st)
        R, Omega = st["R"], st["w"]
        x_d, v_d, a_d = path_reference(self.traj, t)
        full_mass_matrix(self.nom, self.nd, self.M_full)
        q_d, qd_d, _ = self.arm_reference(t)
        c = self.ctrl
        r_c = R.T @ (x - self.nd.xpos[self.drone])
        J_c = self.M_full[3:6, 3:6] - self.m_total * (r_c @ r_c * np.eye(3) - np.outer(r_c, r_c))
        c.m, c.J = self.m_total, J_c
        c.k_x, c.k_v = self.m_total * WN_X**2, 2 * ZETA_X * self.m_total * WN_X
        wn = self.WN_ATT * np.array([1.0, 1.0, self.YAW_SCALE])
        c.k_R, c.k_Omega = np.diag(J_c) * wn**2, 2 * ZETA_R * np.diag(J_c) * wn
        f, M = c.compute(x, v, R, Omega, x_d, v_d, a_d, np.array([1.0, 0.0, 0.0]))
        M = M + np.cross(r_c, np.array([0.0, 0.0, f]))
        J_plan, H_arm = self._planned(st, q_d, qd_d)          # the arm's own motion, from its plan (smooth), not from noisy readings
        if self.H_prev is not None and self.J_prev is not None:
            M = M + (J_plan - self.J_prev) / self.dt @ Omega + R.T @ (H_arm - self.H_prev) / self.dt
        self.H_prev, self.J_prev = H_arm, J_plan
        q_s, qd_s = self.servo_reading if self.servo_reading is not None else (st["q"], st["qd"])
        tau = self.ARM_KP * (q_d - q_s) + self.ARM_KD * (qd_d - qd_s) + self._arm_weight()   # each servo reads its own encoder, no delay
        return f, M, tau, x_d

    # ------------------------------------------------------------ one physics step
    def physics_step(self, f_hat=0.0, tau_hat=0.0):
        d = self.data
        for t_change, mass in self.schedule:
            if d.time >= t_change:
                self.m_true = mass
        self._apply_load()
        st = self._estimated()
        if st is None:                                          # first step: start from the true state (robot at rest)
            Rt = d.xmat[self.drone].reshape(3, 3).copy()
            st = dict(p=d.qpos[0:3].copy(), R=Rt, v=np.zeros(3), w=np.zeros(3), q=d.qpos[7:11].copy(), qd=np.zeros(4))
        f, M, tau_cmd, x_d = self.controller(st, d.time)
        # rotors: allocation from the nominal mix, then the real motors (lag, thrust error, yaw-drag error)
        cmd = allocate(f, M)
        if self.n_phys == 0:                                    # the rotors already hold the robot at the start
            self.f_rotor, self.f_hat_rotor = self.motor_gain * cmd, cmd.copy()
        self.n_phys += 1
        self.f_rotor += self.dt / self.motor_tau * (self.motor_gain * cmd - self.f_rotor)
        self.f_hat_rotor += self.dt / TAU_MOTOR * (cmd - self.f_hat_rotor)          # what the controller thinks the rotors give
        d.ctrl[[self.act["thrust"], self.act["mx"], self.act["my"], self.act["mz"]]] = self.mix_true @ self.f_rotor
        # servos: torque falls with speed
        qd_true = d.qvel[self.dofs]
        lim = SERVO_TAU * np.clip(1 - np.abs(qd_true) / SERVO_SPEED, 0.05, 1.0)
        tau_motor = np.clip(tau_cmd, -lim, lim)
        d.ctrl[[self.act["tau1"], self.act["tau2"], self.act["tau3"], self.act["tau4"]]] = tau_motor
        # air
        self.wind_x = self.wind_a * self.wind_x + np.array([1.0, 1.0, 0.3]) * np.sqrt(1 - self.wind_a**2) * self.rrng.normal(size=3)
        v_air = d.qvel[0:3] - self.wind_x
        mt = self.m_total_true()
        d.xfrc_applied[self.drone, :3] = -mt * np.array([0.3, 0.3, 0.1]) * v_air - 0.5 * 1.2 * 0.02 * np.linalg.norm(v_air) * v_air
        qpos0, qvel0 = d.qpos.copy(), d.qvel.copy()
        t_before = d.time
        mujoco.mj_step(self.model, d)
        if d.time < t_before:
            self.stats["crashed"] = True
            return
        # sensors (the torque reading sees the motor, before the gearbox friction)
        s = self.sensors.read(qpos0, qvel0, d.qacc.copy(), self.k_tau * tau_motor)
        self._estimate(s, f)
        R = d.xmat[self.drone].reshape(3, 3)
        tilt = np.degrees(np.arccos(np.clip(R[2, 2], -1.0, 1.0)))
        com = self.true_com()
        self.log.append([d.time, *com, *x_d, self.m_hat, self.m_true, tilt])
        self.stats["crashed"] = bool(tilt > self.CRASH_TILT or np.linalg.norm(com - x_d) > self.CRASH_DIST)
        self.stats["n"] += 1

    def run(self):
        while self.data.time < self.duration - 1e-9 and not self.stats["crashed"]:
            self.physics_step()
        L, E = np.asarray(self.log), np.asarray(self.est)
        return L, E
