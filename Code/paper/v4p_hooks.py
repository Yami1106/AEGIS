"""
V4-P study (Plots/v4p/V4P_protocol.md): default-off harness hooks.

  attach_bounded(env, a_arm)   pert "bounded_posture": replaces the posture generator inside the arm reference (extra_reach.PostureMotion,
                               a critically damped 8 rad/s filter toward the reach goal) by the W1 bounded profile (ShapedPosture, copied
                               unchanged from w1.py on branch experimental/whole-body-control). Nothing else is touched: the goals (reach,
                               safe pose, the handling layer's hold and wrist moves, which wrap this object), the controller, observers,
                               damping and mass handling are unchanged. Must be applied before the "handling" layer wraps the posture.
  attach_log(env)              pert "v4p_log" (logging only, outermost): energy (integral of sum T_i^1.5 dt, true rotor thrusts), controller
                               wall time per step, and at 100 Hz the posture reference actually used by the controller (phi_ref, goal,
                               phi_ref'', shoulder reference) and the true shoulder angle.
"""
import time

import numpy as np

from extra_reach import WIGGLE

LEVER = 0.33                     # m: shoulder to hand centre of mass (S_E of extra_reach, straight arm)
T_MIN = 0.3                      # s: shortest posture transition


class ShapedPosture:
    """Drop-in for extra_reach.PostureMotion (same interface: set_goal, __call__(t) -> q, q', q''; attributes phi, goal, W).
    A goal change starts a quintic from the current reference state (position, speed, acceleration) to rest at the goal, over
    T = max(T_MIN, sqrt(5.77 LEVER |dphi| / a_arm)), so the hand acceleration the reference itself commands stays near a_arm.
    Goal changes below 0.02 rad (estimate jitter) are ignored. (Unchanged copy of w1.ShapedPosture.)"""

    W = 8.0

    def __init__(self, phi0, a_arm):
        self.a_arm, self.phi, self.phid, self.phidd, self.goal, self.t = a_arm, phi0, 0.0, 0.0, phi0, 0.0
        self.seg = None

    def set_goal(self, phi):
        if abs(phi - self.goal) <= 0.02:
            return
        self.goal = float(phi)
        d = self.goal - self.phi
        T = max(T_MIN, float(np.sqrt(5.77 * LEVER * abs(d) / self.a_arm)))
        p0, v0, a0, pf = self.phi, self.phid, self.phidd, self.goal
        A = np.array([[T ** 3, T ** 4, T ** 5], [3 * T ** 2, 4 * T ** 3, 5 * T ** 4], [6 * T, 12 * T ** 2, 20 * T ** 3]])
        rhs = np.array([pf - p0 - v0 * T - 0.5 * a0 * T ** 2, -v0 - a0 * T, -a0])
        c3, c4, c5 = np.linalg.solve(A, rhs)
        self.seg = (self.t, T, np.array([p0, v0, 0.5 * a0, c3, c4, c5]))

    def __call__(self, t):
        self.t = t
        if self.seg is not None:
            t0, T, c = self.seg
            s = min(max(t - t0, 0.0), T)
            self.phi = float(c @ s ** np.arange(6))
            self.phid = float(c[1:] @ (np.arange(1, 6) * s ** np.arange(5)))
            self.phidd = float(c[2:] @ (np.array([2, 6, 12, 20]) * s ** np.arange(4))) if t - t0 < T else 0.0
            if t - t0 >= T:
                self.phi, self.phid, self.phidd, self.seg = self.goal, 0.0, 0.0, None
        f = np.array([0.0, 0.5, 0.6, 0.7]) * 2 * np.pi
        ph = np.array([0.0, 0.0, 1.0, 2.0])
        amp = np.array([0.0, WIGGLE, WIGGLE, WIGGLE]) * min(1.0, t / 1.0)
        q = np.array([0.0, -self.phi, 0.0, 0.0]) + amp * np.sin(f * t + ph)
        qd = np.array([0.0, -self.phid, 0.0, 0.0]) + amp * f * np.cos(f * t + ph)
        qdd = np.array([0.0, -self.phidd, 0.0, 0.0]) - amp * f ** 2 * np.sin(f * t + ph)
        return q, qd, qdd


def attach_bounded(env, a_arm=0.15 * 9.81):
    old = env.arm_motion
    if type(old).__name__ != "PostureMotion":
        raise RuntimeError(f"bounded_posture must replace extra_reach.PostureMotion, found {type(old).__name__} (apply it before 'handling')")
    sp = ShapedPosture(old.phi, float(a_arm))
    sp.goal = old.phi
    sp.set_goal(old.goal)
    env.arm_motion = sp


def _chain_out(env, fn):
    prev = getattr(env, "_v4p_out", None)
    env._v4p_out = (lambda: dict(prev(), **fn())) if prev else fn


def attach_log(env):
    orig_c, orig_p, orig_ref = env.controller, env.physics_step, env.arm_reference
    acc = dict(E=0.0, ct=[], last=None, rows=[])

    def arm_reference(t):                                  # records the reference the controller actually uses (no extra calls)
        out = orig_ref(t)
        acc["last"] = (t, np.asarray(out[0], float)[1])
        return out

    def controller(st, t):
        t0 = time.perf_counter()
        out = orig_c(st, t)
        acc["ct"].append(time.perf_counter() - t0)
        return out

    def physics_step(*a, **k):
        r = orig_p(*a, **k)
        acc["E"] += float(np.sum(np.clip(env.f_rotor, 0.0, None) ** 1.5)) * env.dt
        if env.stats["n"] % 5 == 0 and acc["last"] is not None:
            am = env.arm_motion
            acc["rows"].append([env.data.time, float(am.phi), float(am.goal), float(am.phidd), acc["last"][1],
                                float(env.data.qpos[env.qadr[1]])])
        return r
    env.controller, env.physics_step, env.arm_reference = controller, physics_step, arm_reference

    def out():
        ct = np.asarray(acc["ct"]) * 1e3
        return dict(energy=acc["E"], ctrl_ms_mean=float(ct.mean()) if len(ct) else np.nan,
                    ctrl_ms_p99=float(np.percentile(ct, 99)) if len(ct) else np.nan, posture=np.asarray(acc["rows"], np.float32))
    _chain_out(env, out)
# Cups_Y1106
