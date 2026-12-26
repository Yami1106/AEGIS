"""
NMPC + disturbance observer baseline (the DOB-MPC design used for aerial grasping, e.g. arXiv 2409.14115), on the same robot,
flight controller underneath and arm damping as every other method.

  model      the centre of mass:  p'' = u - g e3 + d_hat / m,   u = thrust acceleration (3), d_hat = disturbance from the momentum
             observer (the standard DOB; gain k_dob), m = robot + measured load
  horizon    15 steps of 0.05 s (0.75 s), multiple shooting, exact discretisation of the double integrator
  cost       w_pos |p - p_ref|^2 + w_vel |v - v_ref|^2 + w_acc |u - u_ff|^2 per stage (w_vel = 2 sqrt(w_pos), critically damped),
             u_ff = a_ref + g e3 - d_hat / m, terminal position and velocity at 5x
  limits     |u| <= 0.95 * 4 F_max / m (rotor thrust), tilt <= 50 deg (|u_xy| <= tan(50 deg) u_z), u_z >= 0
  solver     IPOPT (CasADi), warm-started, re-solved every 10 physics steps (50 Hz); the first u is handed to the geometric attitude
             controller as the commanded acceleration (position error zeroed, so the NMPC is the position loop)
"""

import sys
from pathlib import Path

import casadi as ca
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import armature_damping as AD  # noqa: E402
import extra_wind_aware as WA  # noqa: E402
import real_sim as RS  # noqa: E402
from load_env import path_reference  # noqa: E402

NH, H_STEP, EVERY, TILT = 15, 0.05, 10, np.radians(50.0)
G = 9.81
E3 = np.array([0.0, 0.0, 1.0])
_SOLVER = None


def _solver():
    global _SOLVER
    if _SOLVER is None:
        _SOLVER = _build_with_d()
    return _SOLVER


def _build_with_d():
    """The NLP with the disturbance acceleration d_hat/m as 3 extra parameters (held constant over the horizon)."""
    X = ca.SX.sym("X", 6, NH + 1)
    U = ca.SX.sym("U", 3, NH)
    NP = 6 + 6 * NH + 3 * NH + 5 + 3
    P = ca.SX.sym("P", NP)
    x0 = P[0:6]
    ref = ca.reshape(P[6:6 + 6 * NH], 6, NH)
    uff = ca.reshape(P[6 + 6 * NH:6 + 9 * NH], 3, NH)
    w_pos, w_vel, w_acc, umax, tant = [P[6 + 9 * NH + i] for i in range(5)]
    dacc = P[NP - 3:NP]
    h, gz = H_STEP, ca.DM([0.0, 0.0, G])
    g, lb, ub, cost = [X[:, 0] - x0], [0.0] * 6, [0.0] * 6, 0
    for k in range(NH):
        p, v, u = X[0:3, k], X[3:6, k], U[:, k]
        a = u - gz + dacc
        g += [X[0:3, k + 1] - (p + h * v + 0.5 * h * h * a), X[3:6, k + 1] - (v + h * a)]
        lb += [0.0] * 6
        ub += [0.0] * 6
        wt = 5.0 if k == NH - 1 else 1.0
        cost += wt * (w_pos * ca.sumsqr(X[0:3, k + 1] - ref[0:3, k]) + w_vel * ca.sumsqr(X[3:6, k + 1] - ref[3:6, k])) + w_acc * ca.sumsqr(u - uff[:, k])
        g += [ca.sumsqr(u) - umax ** 2, ca.sumsqr(u[0:2]) - (tant * u[2]) ** 2, -u[2]]
        lb += [-ca.inf, -ca.inf, -ca.inf]
        ub += [0.0, 0.0, 0.0]
    nlp = {"x": ca.vertcat(ca.vec(X), ca.vec(U)), "p": P, "f": cost, "g": ca.vertcat(*g)}
    opts = {"ipopt.print_level": 0, "print_time": False, "ipopt.sb": "yes", "ipopt.max_iter": 40, "ipopt.tol": 1e-5}
    return ca.nlpsol("nmpc", "ipopt", nlp, opts), np.array(lb), np.array(ub)


class NMPCDOB:
    def __init__(self, env, w_pos, w_acc):
        self.env, self.w_pos, self.w_vel, self.w_acc = env, w_pos, 2.0 * np.sqrt(w_pos), w_acc
        self.k, self.u, self.z = 0, None, None

    def command(self, x, v, t):
        e = self.env
        m = e.m_total
        dacc = e.Fh / m                                           # momentum DOB (gain WA.K_OBS = k_dob)
        if self.k % EVERY == 0 or self.u is None:
            refs, uff = [], []
            for j in range(1, NH + 1):
                pr, vr, ar = path_reference(e.traj, t + j * H_STEP)
                refs.append(np.r_[pr, vr])
                uff.append(ar + G * E3 - dacc)
            umax = 0.95 * 4 * RS.F_ROTOR_MAX / m
            P = np.r_[x, v, np.concatenate(refs), np.concatenate(uff), self.w_pos, self.w_vel, self.w_acc, umax, np.tan(TILT), dacc]
            S, lb, ub = _solver()
            if self.z is None:
                z0 = np.r_[np.tile(np.r_[x, v], NH + 1), np.tile(G * E3, NH)]
            else:                                                 # warm start from the previous solution
                z0 = self.z
            try:
                sol = S(x0=z0, p=P, lbg=lb, ubg=ub)
                z = np.asarray(sol["x"]).ravel()
                self.z = z
                self.u = z[6 * (NH + 1):6 * (NH + 1) + 3]
            except Exception:
                self.u = uff[0] if self.u is None else self.u
        self.k += 1
        return self.u


def make_env(traj, load, seed, wind, p):
    """Payload-aware flight + the same arm damping, position loop replaced by the NMPC, disturbance from the momentum observer."""
    WA.K_OBS = p["k_dob"]
    env = AD.make_env("payload", traj, load, seed, wind, {"zeta": p.get("zeta", 1.0)})
    env.zeta = float(p.get("zeta", 1.0))
    mpc = NMPCDOB(env, p["w_pos"], p["w_acc"])
    inner = env.ctrl.compute                                     # WindAwareEnv's wrapper: runs the observer, then the geometric controller

    def compute(x, v, R, Om, xd, vd, ad, b1d, Omega_d=None, Omega_d_dot=None):
        u = mpc.command(np.asarray(x, float), np.asarray(v, float), env.data.time)
        return inner(x, v, R, Om, x, v, u - G * E3, b1d, Omega_d, Omega_d_dot)   # zero position error: the NMPC is the position loop
    env.ctrl.compute = compute
    env.nmpc = mpc
    return env
# Cups_Y1106
