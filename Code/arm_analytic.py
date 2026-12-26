"""
Analytical model of the 4-joint arm on the drone, written out by hand (no physics engine): space frame {s} -> drone body frame {b}
-> each link and the end effector {e}. This is the professor's ground truth: with every link length and joint angle known and the load
at the end effector, the load mass is the only unknown, and it follows in closed form from the joint torques.

Frames and numbers (from the robot description, aerial_manipulator_custom_legs.xml; all lengths in m, measured in {b} with q = 0,
where the arm hangs straight down):
    q1 (yaw, axis z)       at (0, 0, -0.035)
    q2 (shoulder, axis y)  at (0, 0, -0.085)      upper arm 0.16 m
    q3 (elbow, axis y)     at (0, 0, -0.245)      forearm   0.14 m
    q4 (wrist, axis y)     at (0, 0, -0.385)
    end effector (hand centre of mass, where the load sits) at (0, 0, -0.410)
    link masses 0.12, 0.15, 0.10, 0.10 kg (link1, link2, link3, hand)

Kinematics (product of exponentials, Lynch and Park, Modern Robotics, ch. 4-5). Screw axes in {b} at q = 0: S_k = (w_k, -w_k x p_k).
    T_be(q) = exp([S1] q1) exp([S2] q2) exp([S3] q3) exp([S4] q4) M_e            (M_e: end-effector pose at q = 0)
    T_se    = T_sb T_be(q)      T_sb from the IMU attitude R_sb (and motion capture for the position, not needed for the mass)
    Jacobian in {b}: column k = Ad(exp([S1]q1) ... exp([S_{k-1}]q_{k-1})) S_k;  linear velocity of a point p: v_k + w_k x p.

Dynamics (Kane's method / virtual work, exact for a serial chain on a moving base). Each link i (mass m_i, inertia I_i, centre of
mass c_i) needs the wrench (F_i, N_i) to move as it does; the joint torques are
    tau = sum_i  Jv_i^T F_i + Jw_i^T N_i
    F_i = m_i (f + dw x c_i + w x (w x c_i) + 2 w x c_i' + c_i'')         f: specific force from the IMU's accelerometer (includes
                                                                         gravity, R_sb^T g e3 when hovering), w, dw: gyro rate and
    N_i = I_i^s Om_i' + Om_i x I_i^s Om_i                                its derivative, ' = derivative seen in {b}
The load is a point mass m at the end effector, so its share is linear in m:
    tau = tau_arm(q, q', q'', f, w, dw) + m * a_e,      a_e = Jv_e^T (f + dw x p_e + w x (w x p_e) + 2 w x p_e' + p_e'')
    =>  m = sum(a_e . (tau_measured - tau_arm)) / sum(a_e . a_e)     (least squares over joints and a short time window)
Static special case (robot still): a_e = Jv_e^T R_sb^T g e3, tau_arm = gravity torques: only the IMU attitude, the encoder angles and
the joint torques are needed.

`python Code/arm_analytic.py` checks every formula here against MuJoCo on random states (they agree to ~1e-9).
"""

import sys
from pathlib import Path

import mujoco
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from am_env import MODEL_PATH  # noqa: E402

G = 9.81
E3 = np.array([0.0, 0.0, 1.0])
LINKS = ("link1", "link2", "link3", "hand")


def skew(v):
    return np.array([[0.0, -v[2], v[1]], [v[2], 0.0, -v[0]], [-v[1], v[0], 0.0]])


def exp_rot(w, th):
    """Rodrigues: rotation by th about the unit axis w."""
    K = skew(w)
    return np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * K @ K


def exp_screw(w, v, th):
    """exp([S] th) for a revolute screw S = (w, v), |w| = 1 (Modern Robotics eq. 3.88)."""
    T = np.eye(4)
    R = exp_rot(w, th)
    K = skew(w)
    T[:3, :3] = R
    T[:3, 3] = (np.eye(3) * th + (1 - np.cos(th)) * K + (th - np.sin(th)) * K @ K) @ v
    return T


def adjoint(T):
    R, p = T[:3, :3], T[:3, 3]
    A = np.zeros((6, 6))
    A[:3, :3], A[3:, 3:], A[3:, :3] = R, R, skew(p) @ R
    return A


class ArmModel:
    """The arm's kinematic chain and inertial data in the drone body frame {b}, read once from the robot description."""

    def __init__(self, masses=None, model_path=MODEL_PATH):
        m = mujoco.MjModel.from_xml_path(str(model_path))
        ids = [m.body(n).id for n in LINKS]
        origin, R0 = np.zeros(3), np.eye(3)                         # body frame of each link at q = 0, in {b}
        self.w, self.p, self.M, self.mass, self.inertia = [], [], [], [], []
        for k, b in enumerate(ids):
            Rq = np.zeros(9)
            mujoco.mju_quat2Mat(Rq, m.body_quat[b])
            origin = origin + R0 @ m.body_pos[b]
            R0 = R0 @ Rq.reshape(3, 3)
            j = m.body_jntadr[b]
            self.w.append(R0 @ m.jnt_axis[j])                         # joint axis in {b}
            self.p.append(origin + R0 @ m.jnt_pos[j])                 # a point on the axis, in {b}
            Ri = np.zeros(9)
            mujoco.mju_quat2Mat(Ri, m.body_iquat[b])
            Mi = np.eye(4)
            Mi[:3, :3], Mi[:3, 3] = R0 @ Ri.reshape(3, 3), origin + R0 @ m.body_ipos[b]   # centre-of-mass frame at q = 0
            self.M.append(Mi)
            self.mass.append(float(m.body_mass[b]))
            self.inertia.append(np.diag(m.body_inertia[b]))
        if masses is not None:
            self.mass = list(masses)
        self.S = [np.r_[w, -np.cross(w, p)] for w, p in zip(self.w, self.p)]
        self.n = 4

    # ------------------------------------------------------------------ kinematics
    def frames(self, q):
        """Centre-of-mass frames of the 4 links in {b} (the last one is the end effector) and the Jacobian columns (w_k, v_k) in {b}."""
        T, cols, out = np.eye(4), [], []
        for k in range(self.n):
            cols.append(adjoint(T) @ self.S[k])                     # Ad(exp[S1]q1 ... exp[S_{k-1}]q_{k-1}) S_k
            T = T @ exp_screw(self.w[k], self.S[k][3:], q[k])
            out.append(T @ self.M[k])
        return out, np.array(cols)                                  # cols: 4 x 6

    def T_be(self, q):
        return self.frames(q)[0][-1]

    @staticmethod
    def point_jacobians(cols, p, upto):
        """Linear and angular Jacobians (3 x 4, in {b}) of a point p on link `upto` (0-based)."""
        Jv, Jw = np.zeros((3, 4)), np.zeros((3, 4))
        for k in range(upto + 1):
            w, v = cols[k][:3], cols[k][3:]
            Jw[:, k], Jv[:, k] = w, v + np.cross(w, p)
        return Jv, Jw

    def _points(self, q):
        Ts, cols = self.frames(q)
        return [T[:3, 3] for T in Ts], Ts, cols

    # ------------------------------------------------------------------ dynamics
    def link_terms(self, q, qd, qdd, f, w, dw):
        """For each link: (Jv, Jw, specific acceleration a_i of its centre of mass, angular velocity Om_i, angular acceleration
        dOm_i, rotation R_i), everything in {b}. f: specific force (accelerometer), w, dw: body rate and its derivative."""
        h = 1e-4
        pts, Ts, cols = self._points(q)
        pts_p = self._points(q + h * qd)[0]
        pts_m = self._points(q - h * qd)[0]
        out = []
        for i in range(self.n):
            c = pts[i]
            Jv, Jw = self.point_jacobians(cols, c, i)
            c_d = Jv @ qd
            c_dd = Jv @ qdd + (pts_p[i] - 2 * c + pts_m[i]) / h**2          # Jv qdd + (dJv/dt) qd
            a = f + np.cross(dw, c) + np.cross(w, np.cross(w, c)) + 2 * np.cross(w, c_d) + c_dd
            om_rel = Jw @ qd
            dom_rel = Jw @ qdd
            acc = np.zeros(3)
            for k in range(i + 1):                                           # d(w_k)/dt = (rates of the joints before k) x w_k
                dom_rel += np.cross(acc, cols[k][:3]) * qd[k]
                acc = acc + cols[k][:3] * qd[k]
            Om = w + om_rel
            dOm = dw + dom_rel + np.cross(w, om_rel)
            out.append((Jv, Jw, a, Om, dOm, Ts[i][:3, :3]))
        return out

    def torques(self, q, qd, qdd, f, w, dw, masses=None, per_link=False):
        """Joint torques the arm itself needs (no load). per_link=True returns the 4 x 4 matrix of each link's share (columns)."""
        masses = self.mass if masses is None else masses
        parts = np.zeros((4, self.n))
        for i, (Jv, Jw, a, Om, dOm, R) in enumerate(self.link_terms(q, qd, qdd, f, w, dw)):
            I = R @ self.inertia[i] @ R.T
            parts[:, i] = Jv.T @ (masses[i] * a) + Jw.T @ (I @ dOm + np.cross(Om, I @ Om))
        return parts if per_link else parts.sum(axis=1)

    def regressors(self, q, qd, qdd, f, w, dw, masses=None):
        """Both at once (one pass over the chain): each link's torque share (4 x 4, columns) and the load regressor a_e."""
        masses = self.mass if masses is None else masses
        terms = self.link_terms(q, qd, qdd, f, w, dw)
        parts = np.zeros((4, self.n))
        for i, (Jv, Jw, a, Om, dOm, R) in enumerate(terms):
            I = R @ self.inertia[i] @ R.T
            parts[:, i] = Jv.T @ (masses[i] * a) + Jw.T @ (I @ dOm + np.cross(Om, I @ Om))
        Jv, _, a, _, _, _ = terms[-1]
        return parts, Jv.T @ a

    def load_regressor(self, q, qd, qdd, f, w, dw):
        """a_e: joint torques per kg of load at the end effector (the load is a point mass there)."""
        Jv, _, a, _, _, _ = self.link_terms(q, qd, qdd, f, w, dw)[-1]
        return Jv.T @ a

    def static_terms(self, q, up):
        """Robot still: up = R_sb^T e3 (world 'up' seen in {b}, from the IMU attitude). Returns (gravity torques of the arm, a_e)."""
        f, z = G * up, np.zeros(4)
        return self.torques(q, z, z, f, np.zeros(3), np.zeros(3)), self.load_regressor(q, z, z, f, np.zeros(3), np.zeros(3))


def check(n=200, seed=0):
    """Compare forward kinematics and inverse dynamics with MuJoCo on random states."""
    rng = np.random.default_rng(seed)
    arm = ArmModel()
    m = mujoco.MjModel.from_xml_path(str(MODEL_PATH))
    m1 = mujoco.MjModel.from_xml_path(str(MODEL_PATH))
    m1.body_mass[m1.body("hand").id] += 1.0
    d, d1 = mujoco.MjData(m), mujoco.MjData(m1)
    hand = m.body("hand").id
    e_fk, e_tau, e_load, scale = 0.0, 0.0, 0.0, 0.0
    for _ in range(n):
        q, qd, qdd = rng.uniform(-2, 2, 4), rng.uniform(-3, 3, 4), rng.uniform(-20, 20, 4)
        w, dw, acc = rng.uniform(-2, 2, 3), rng.uniform(-10, 10, 3), rng.uniform(-5, 5, 3)
        out = []
        for mm, dd in ((m, d), (m1, d1)):
            dd.qpos[:] = 0
            dd.qpos[3], dd.qpos[7:11] = 1.0, q                              # {b} = world at this instant
            dd.qvel[:] = 0
            dd.qvel[3:6], dd.qvel[6:10] = w, qd
            dd.qacc[0:3], dd.qacc[3:6], dd.qacc[6:10] = acc, dw, qdd
            mujoco.mj_kinematics(mm, dd); mujoco.mj_comPos(mm, dd); mujoco.mj_comVel(mm, dd)
            res = np.zeros(mm.nv)
            mujoco.mj_rne(mm, dd, 1, res)
            out.append(res[6:10])
        f = acc + G * E3                                                     # what an accelerometer at the body origin reads
        tau = arm.torques(q, qd, qdd, f, w, dw)
        a_e = arm.load_regressor(q, qd, qdd, f, w, dw)
        p_mj = d.xipos[hand] - d.xpos[1]
        e_fk = max(e_fk, np.abs(arm.T_be(q)[:3, 3] - p_mj).max())
        e_tau = max(e_tau, np.abs(tau - out[0]).max())
        e_load = max(e_load, np.abs(a_e - (out[1] - out[0])).max())
        scale = max(scale, np.abs(out[0]).max())
    print(f"{n} random states: end-effector position error {e_fk:.2e} m; arm torque error {e_tau:.2e} N*m (largest torque {scale:.1f}); "
          f"load regressor error {e_load:.2e} N*m/kg")
    return e_fk, e_tau, e_load


if __name__ == "__main__":
    check()
