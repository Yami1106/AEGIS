"""
The analytic load estimate with a calibrated torque reading, and our Bayesian (momentum) estimate with a calibrated thrust, in the
realistic simulator of real_sim.py. The load sits at the end effector (its position is known, as the professor pointed out), so the
mass is the only unknown.

Why calibrate. The closed form (arm_analytic.py) is exact; what limits it on a real robot is how the joint torque is read. A servo
reads its motor current, which is off from the torque at the link by a scale (~10 %), an offset and the gearbox friction, and the
link masses are only known to ~5 %. A real system measures these once on the bench, so we do the same before every flight:

    bench calibration   the drone is held still, level; the arm sweeps through random poses (the same kind of motion it makes in
                        flight), first empty, then holding a known 0.2 kg calibration weight at the end effector. For each joint j
                        a least-squares fit gives
                            tau_read_j = sum_i theta_ij tau_ij  +  kappa_j m a_e,j  +  c_j tanh(q'_j / 0.02)  +  v_j q'_j  +  b_j
                        tau_ij: link i's share of joint j's torque (nominal masses, arm_analytic), theta_ij = scale x mass error,
                        kappa_j: the reading's scale for the load, c_j, v_j: dry and viscous friction, b_j: offset.
                        Samples where the joint barely moves (|q'| < 0.05 rad/s) are left out: there the dry friction can be
                        anything between -c and +c.

    analytic estimate   in flight, every 0.01 s: r_j = tau_read_j - (sum_i theta_ij tau_ij + c_j tanh + v_j q'_j + b_j) = kappa_j m a_e,j
                        m = sum(kappa a_e . r) / sum((kappa a_e)^2) over the last second, shoulder, elbow and wrist (gravity puts no
                        torque on the yaw joint), joints that are moving. Inputs: IMU (accelerometer, gyro), encoders, torque readings.

    Bayesian estimate   our momentum Kalman filter (BayesMass in bayes_mass.py). The rotors' real thrust is off from the commanded one
                        (~5 % each); so for the first 3 s the drone flies empty and the ratio of real to commanded thrust is fitted
                        from the momentum balance (the load is known to be zero then). After that the filter runs on the corrected
                        thrust. The uncalibrated filter (our earlier result) runs too.

Every flight starts empty: the load is picked up at 3 s ('carry') or grabbed at 5 s and released at 14 s ('grab').
"""

import copy
import sys
from pathlib import Path

import mujoco
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bayes_mass import BayesMass  # noqa: E402
from analytic_load import E3, SensedView, Smooth3  # noqa: E402
from am_env import ARM_POSE, G  # noqa: E402
from arm_analytic import ArmModel  # noqa: E402
from moving_arm import RandomArmMotion  # noqa: E402
from real_sim import SERVO_SPEED, SERVO_TAU, RealLoadEnv, quat_of  # noqa: E402

FC = 6.0                    # Hz: the same smoothing on every signal (equal delays)
EVERY = 5                   # physics steps between analytic updates (100 Hz)
WINDOW = 1.0                # s
MIN_SPEED = 0.05            # rad/s: joints slower than this are left out (dry friction undetermined)
M_CAL = 0.2                 # kg: the bench calibration weight
BENCH_T = 12.0              # s per bench phase (empty, then with the weight)
T_CAL = 3.0                 # s: empty flight at the start, used for the thrust calibration
MASS_JOINTS = (1, 2, 3)     # shoulder, elbow, wrist
METHODS = ("none", "true", "analytic", "bayes", "bayes_cal")


class Calibration:
    def __init__(self, coef):
        self.coef = coef                                    # 4 joints x 8: theta (4), kappa, c, v, b

    def residual(self, parts, a_e, tau, qd):
        """r_j = what is left of the reading once the arm, the friction and the offset are taken out, and the load regressor kappa a_e."""
        C = self.coef
        pred = np.einsum("ji,ji->j", C[:, :4], parts) + C[:, 5] * np.tanh(qd / 0.02) + C[:, 6] * qd + C[:, 7]
        return tau - pred, C[:, 4] * a_e


def bench_calibrate(env, seed, level=1.0, arm=None, m_cal=M_CAL):
    """Simulate the bench routine on this flight's real robot (true masses, friction, torque-reading errors) and fit the calibration.
    m_cal: the known calibration weight (kg). m_cal=0: no known weight at all (the arm sweeps empty only); the reading's scale for the
    load, kappa_j, is then taken from the arm's own links (the mean of theta_ij over the links that load joint j), since the reading's
    scale is the same for the arm's weight and the load's (extra_unknown_weight.py)."""
    arm = ArmModel() if arm is None else arm
    rng = np.random.default_rng(seed)
    bm = copy.deepcopy(env.model)
    drone, hand = env.drone, env.hand
    bm.body_mass[drone] *= 1e4                              # the drone is clamped to the bench
    bm.body_inertia[drone] *= 1e4
    mh, ip0, I0 = env.plant_hand
    acts = [env.act[f"tau{i}"] for i in range(1, 5)]
    kp, kd = np.array([20.0, 20.0, 10.0, 3.0]), np.array([1.0, 1.0, 0.4, 0.1])
    rows = []
    for phase, m_w in enumerate((0.0, m_cal) if m_cal > 0 else (0.0,)):
        bm.body_mass[hand], bm.body_ipos[hand], bm.body_inertia[hand] = mh + m_w, ip0, I0
        d = mujoco.MjData(bm)
        d.qpos[2], d.qpos[3], d.qpos[7:11] = 2.0, 1.0, ARM_POSE
        mujoco.mj_forward(bm, d)
        motion = RandomArmMotion(seed + 7 * phase, BENCH_T, t_start=0.5)
        fq, ft = Smooth3(FC, env.dt), Smooth3(FC, env.dt)
        k = 0
        while d.time < BENCH_T:
            q_d, qd_d, _ = motion(d.time)
            q, qd = d.qpos[7:11].copy(), d.qvel[6:10].copy()
            tau = kp * (q_d - q) + kd * (qd_d - qd) + d.qfrc_bias[6:10]
            lim = SERVO_TAU * np.clip(1 - np.abs(qd) / SERVO_SPEED, 0.05, 1.0)
            tau = np.clip(tau, -lim, lim)
            d.ctrl[acts] = tau
            d.xfrc_applied[drone, :3] = [0.0, 0.0, float(bm.body_mass[1:].sum()) * G]
            mujoco.mj_step(bm, d)
            reading = env.k_tau * tau + env.sensors.b_tau + rng.normal(0, 0.03 * level, 4)
            qs, qds, qdds = fq(q + rng.normal(0, 0.002 * level, 4))
            ts = ft(reading)[0]
            k += 1
            if k % EVERY or d.time < 1.0:
                continue
            R = d.xmat[drone].reshape(3, 3)
            parts, a_e = arm.regressors(qs, qds, qdds, G * R.T @ E3, np.zeros(3), np.zeros(3))
            rows.append((parts, m_w * a_e, qds, ts))
    coef = np.zeros((4, 8))
    for j in range(4):
        X = np.array([np.r_[p[j], la[j], np.tanh(qd[j] / 0.02), qd[j], 1.0] for p, la, qd, _ in rows])
        y = np.array([t[j] for *_, t in rows])
        keep = np.abs(X[:, 6]) > MIN_SPEED
        live = np.abs(X[keep]).max(axis=0) > 1e-9                 # links before joint j give no torque there
        sol = np.linalg.lstsq(X[keep][:, live], y[keep], rcond=None)[0]
        coef[j, live] = sol
        if m_cal <= 0:                                            # no known weight: the arm's own links give the scale
            links = [i for i in range(4) if live[i]]
            coef[j, 4] = float(np.mean(coef[j, links])) if links else 1.0
    return Calibration(coef)


class CalibratedAnalytic:
    """Closed-form load mass from the calibrated joint-torque readings (arm_analytic model, IMU, encoders)."""

    def __init__(self, dt, calib, arm=None):
        self.cal, self.arm = calib, (ArmModel() if arm is None else arm)
        self.f = {k: Smooth3(FC, dt) for k in ("q", "tau", "gyro", "acc")}
        self.keep = int(round(WINDOW / (EVERY * dt)))
        self.buf, self.k, self.m = [], 0, 0.0

    def update(self, s):
        q, qd, qdd = self.f["q"](s.q)
        tau = self.f["tau"](s.tau)[0]
        w, dw, _ = self.f["gyro"](s.gyro)
        acc = self.f["acc"](s.acc)[0]
        self.k += 1
        if self.k % EVERY:
            return
        parts, a_e = self.arm.regressors(q, qd, qdd, acc, w, dw)
        r, x = self.cal.residual(parts, a_e, tau, qd)
        use = [j for j in MASS_JOINTS if abs(qd[j]) > MIN_SPEED]
        self.buf.append((x[use], r[use]))
        if len(self.buf) > self.keep:
            self.buf.pop(0)

    def estimate(self):
        if self.buf:
            X = np.concatenate([b[0] for b in self.buf]); Y = np.concatenate([b[1] for b in self.buf])
            den = float(X @ X)
            if den > 1e-4:
                self.m = float(X @ Y / den)
        return self.m


class CalibLoadEnv(RealLoadEnv):
    """real_sim.RealLoadEnv with the load at the end effector, a bench calibration before the flight and an empty start."""

    def reset(self, traj, duration, seed, schedule, method, flight_seed, arm="random", arm_seg=(1.0, 2.5), level=1.0):
        assert method in METHODS
        super().reset(traj, duration, seed, schedule, "none", flight_seed, arm=arm, arm_seg=arm_seg, level=level)
        self.method = method
        self.dz = 0.0                                           # the load sits at the end effector (known)
        self.truth["dz"] = 0.0
        self.arm_model = ArmModel()
        self.calib = bench_calibrate(self, flight_seed + 3, level, self.arm_model)
        self.truth["kappa"] = self.calib.coef[:, 4].tolist()
        self.truth["k_tau_true"] = self.k_tau.tolist()
        self.cal_est = CalibratedAnalytic(self.dt, self.calib, self.arm_model)
        self.view_cal = SensedView(self.model.nq, self.model.nv)
        self.bayes_cal = BayesMass(self.view_cal)
        self.kT_sums, self.kT_hat, self.mom_prev = np.zeros(2), np.nan, None
        return None

    def _estimate(self, s, f):
        v_lin = self.kf.step(s)
        q_f, qd_f = self.qd_filter(s.q)
        self.servo_reading = (s.q.copy(), qd_f.copy())
        self.cal_est.update(s)
        self.reg.update(s)                                      # the uncalibrated analytic estimate (earlier result), watching
        if v_lin is None:
            return
        st = dict(p=self.kf.x[0].copy(), R=s.R, v=v_lin.copy(), w=s.gyro.copy(), q=q_f.copy(), qd=qd_f.copy())
        self.est_buffer.append(st)
        if len(self.est_buffer) > int(round(0.01 / self.dt)) + 1:
            self.est_buffer.pop(0)
        imp = self.f_hat_rotor.sum() * s.R[:, 2] * self.dt
        quat = quat_of(s.R)
        for v in (self.view, self.view_cal):
            v.impulse += imp
            v.data.qpos[0:3], v.data.qpos[3:7], v.data.qpos[7:11] = st["p"], quat, s.q
            v.vm[0:3], v.vm[3:6], v.vm[6:10] = st["v"], s.gyro, qd_f
        self.n_step += 1
        if self.n_step % 50:
            return
        t = self.data.time
        self.momentum_ls(dict(t=t))                             # the uncalibrated Bayesian estimate (earlier result)
        c0, _ = self.bayes_cal._speeds()
        if t < T_CAL:                                           # empty: fit the real-to-commanded thrust ratio
            if self.mom_prev is not None and t >= 0.5:
                T = t - self.mom_prev[0]
                y = self.bayes_cal.m0 * (c0 - self.mom_prev[1] + G * E3 * T)
                I = self.view_cal.impulse
                self.kT_sums += [float(I @ y), float(I @ I)]
            self.view_cal.impulse[:] = 0.0
        else:
            if np.isnan(self.kT_hat):
                self.kT_hat = self.kT_sums[0] / self.kT_sums[1] if self.kT_sums[1] > 0 else 1.0
                self.bayes_cal.reset()
            self.view_cal.impulse *= self.kT_hat                # the fit gives y = kT_hat * impulse, in the nominal model's units
            self.bayes_cal(dict(t=t))
        self.mom_prev = (t, c0)
        ests = dict(analytic=self.cal_est.estimate(), analytic_uncal=self.reg.estimate(), bayes=self.momentum_ls.mean,
                    bayes_cal=self.bayes_cal.mean if t >= T_CAL else 0.0)
        use = {"none": 0.0, "true": self.m_true}.get(self.method, ests.get(self.method, 0.0))
        self.set_m_hat(float(np.clip(use, 0.0, 0.5)))
        self.est.append([t, self.m_true, ests["analytic"], ests["analytic_uncal"], ests["bayes"], ests["bayes_cal"], self.m_hat, self.kT_hat])
