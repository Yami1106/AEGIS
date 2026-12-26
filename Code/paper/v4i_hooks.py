"""
V4 internal-improvement study (Plots/v4_internal/): default-off hooks. Nothing here runs unless a flight's pert dict has the key
"v4i_pre" (applied first in harness.apply_perturbation) or "v4i" (applied last, outermost). Frozen V4 flights are unchanged.

pert["v4i_pre"] = dict(...)     applied BEFORE every other perturbation (so later wrappers wrap these)
    hover        True: the path reference is replaced by a fixed hover point (the path's start), for small-signal probes
    bounded_posture  dict(a_arm=...): W1's bounded posture profile (ShapedPosture, unchanged copy from v4p_hooks.py on branch
                 experimental/v4-bounded-posture, itself copied from w1.py) in place of extra_reach.PostureMotion
    motor_tau    float factor on the plant's rotor lag (DIAGNOSTIC plant intervention, never a candidate)
    delay0       True: the controller's state estimate is not delayed (DIAGNOSTIC: est_buffer keeps 1 entry, not 6)
    servo_kp     float factor on the arm stiffness ARM_KP (DIAGNOSTIC; damping rescales via the inertia-scaled rule)
    no_ff        True: no wind feed-forward (DIAGNOSTIC)

pert["v4i"] = dict(...)         applied AFTER every other perturbation (outermost)
    mc           arm-momentum compensation source: "plan" (V4, unchanged), "off", "est" (filtered estimated arm motion),
                 "pred" (servo-response prediction of the realised arm motion from the reference; no measurement differentiation)
    mc_frame     "body": the feed-forward's derivative taken in the body frame with the gyro transport term (see _attach_body_frame)
    mc_fc        Hz, low-pass on the estimated-motion momentum ("est"), default 8
    mc_lead      s, delay compensation for "est" (default: total filter + estimation delay, computed)
    ff           attitude feed-forward: dict(fc=Hz low-pass on the desired rate, wmax=rad/s bound, amax=rad/s^2 bound)
    probe        dict(t=s, dur=s, axis=[x,y,z] body, amp=N m): body-fixed torque pulse on the drone (small-signal probe)
    wn_scale     float: roll/pitch attitude bandwidth scaled (DIAGNOSTIC)
    handover_est True: observer weight handover at estimate-driven mass steps, not at the grasp instant (Phase 9, candidate M2)
    yaw_int      dict(ti, aw): heading integral replica with optional conditional-integration anti-windup; use without pert 'yaw_ti' (M3)
    yaw_damp     True: V4's inertia-scaled servo damping also on the arm-yaw joint (candidate)
    hold_m       True: set_m_hat keeps J_prev/H_prev continuous across a mass step (re-references them to the new mass model)
    instr        True: per-control-step log of controller internals (analysis only, never fed back) -> out["v4i_log"]
"""
import time

import mujoco
import numpy as np

import real_sim as RS
from am_env import full_mass_matrix
from extra_reach import WIGGLE

G = 9.81
E3 = np.array([0.0, 0.0, 1.0])


def _vee(M):
    return np.array([M[2, 1], M[0, 2], M[1, 0]])


def _chain_out(env, fn):
    prev = getattr(env, "_v4i_out", None)
    env._v4i_out = (lambda: dict(prev(), **fn())) if prev else fn


# ------------------------------------------------------------------ bounded posture (unchanged copy of v4p_hooks / w1.ShapedPosture)
LEVER, T_MIN = 0.33, 0.3


class ShapedPosture:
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


# ------------------------------------------------------------------ pre hooks
def attach_pre(env, spec, flight_seed):
    if spec.get("hover"):
        import load_env as LE
        p0 = np.asarray(LE.path_reference(env.traj, 0.0)[0], float).copy()
        ref = lambda name, t: (p0.copy(), np.zeros(3), np.zeros(3))      # noqa: E731
        RS.path_reference = LE.path_reference = ref                      # restored by harness._restore_globals before every flight
    if spec.get("bounded_posture"):
        old = env.arm_motion
        if type(old).__name__ != "PostureMotion":
            raise RuntimeError(f"bounded_posture must replace PostureMotion, found {type(old).__name__}")
        sp = ShapedPosture(old.phi, float(spec["bounded_posture"].get("a_arm", 0.15 * G)))
        sp.goal = old.phi
        sp.set_goal(old.goal)
        env.arm_motion = sp
    if "motor_tau" in spec:                                              # DIAGNOSTIC plant intervention
        env.motor_tau = env.motor_tau * float(spec["motor_tau"])
    if spec.get("delay0"):                                               # DIAGNOSTIC: undelayed state estimate
        orig = env._estimate

        def _estimate(s, f):
            orig(s, f)
            if len(env.est_buffer) > 1:
                del env.est_buffer[:-1]
        env._estimate = _estimate
    if "servo_kp" in spec:                                               # DIAGNOSTIC: stiffer / softer servos
        env.ARM_KP = type(env).ARM_KP * float(spec["servo_kp"])
    if spec.get("no_ff"):                                                # DIAGNOSTIC: no wind feed-forward (acc_cap captures use_ff later)
        env.use_ff = False


# ------------------------------------------------------------------ momentum-compensation sources
class _LP2:
    """Critically damped second-order low-pass with its derivative state (no raw differentiation)."""

    def __init__(self, fc, dt):
        self.w, self.dt, self.x, self.v = 2 * np.pi * fc, dt, None, None

    def __call__(self, u):
        u = np.asarray(u, float)
        if self.x is None:
            self.x, self.v = u.copy(), np.zeros_like(u)
        else:
            self.v = self.v + self.dt * (self.w ** 2 * (u - self.x) - 2 * self.w * self.v)
            self.x = self.x + self.dt * self.v
        return self.x, self.v


class _ServoPredictor:
    """Realised arm motion predicted from the reference through the nominal servo loop (per joint, decoupled):
        I_j q''_p = K_j (q_d - q_p) + D_j (q'_d - q'_p)
    I_j: the joint's inertia from the controller's own model at the current estimated pose with the measured load (diagonal of the
    fixed-base arm mass matrix, armature included); K_j, D_j: the servo gains the controller is using now (payload-aware damping
    included). Gravity is compensated in the servo law (arm_weight), so it does not appear. No sensor signal is differentiated; the
    prediction is reset to the estimate only at the first call."""

    def __init__(self, env):
        self.env, self.q, self.qd = env, None, None

    def __call__(self, st, q_d, qd_d):
        env = self.env
        if self.q is None:
            self.q, self.qd = np.asarray(st["q"], float).copy(), np.asarray(st["qd"], float).copy()
        I = np.array([env.M_full[i, i] for i in env.dofs])
        K, D = np.asarray(env.ARM_KP, float), np.asarray(env.ARM_KD, float)
        acc = (K * (q_d - self.q) + D * (qd_d - self.qd)) / np.maximum(I, 1e-6)
        h, n = env.dt / 4, 4                                             # sub-steps: D/I reaches ~100 1/s on the light wrist
        for _ in range(n):
            acc = (K * (q_d - self.q) + D * (qd_d - self.qd)) / np.maximum(I, 1e-6)
            self.qd = self.qd + h * acc
            self.q = self.q + h * self.qd
        return self.q.copy(), self.qd.copy()


def _attach_mc(env, mode, fc=8.0, lead=None):
    orig = env._planned
    if mode == "off":
        J0 = [None]

        def planned(st, q_d, qd_d):
            J, H = orig(st, q_d, qd_d)
            if J0[0] is None:
                J0[0] = J.copy()
            return J0[0].copy(), np.zeros(3)                             # both derivative terms vanish
        env._planned = planned
    elif mode == "est":
        fJ, fH = _LP2(fc, env.dt), _LP2(fc, env.dt)
        # group delays: estimate buffer 10 ms + servo-reading filter (Smooth2 20 Hz: 2/w) + this filter (2/w)
        tau = (0.01 + 2 / (2 * np.pi * 20.0) + 2 / (2 * np.pi * fc)) if lead is None else float(lead)

        mlast = [None]

        def planned(st, q_d, qd_d):
            J, H = orig(st, np.asarray(st["q"], float), np.asarray(st["qd"], float))
            if mlast[0] is not None and env.m_hat != mlast[0]:          # a model step is not motion: restart the filters at the new value
                fJ.x = fH.x = None
            mlast[0] = env.m_hat
            jx, jv = fJ(J)
            hx, hv = fH(H)
            return jx + tau * jv, hx + tau * hv                          # first-order delay compensation from the filter's own rate
        env._planned = planned
    elif mode == "pred":
        sp = _ServoPredictor(env)

        def planned(st, q_d, qd_d):
            qp, qdp = sp(st, np.asarray(q_d, float), np.asarray(qd_d, float))
            return orig(st, qp, qdp)
        env._planned = planned
    elif mode != "plan":
        raise ValueError(mode)


def _attach_body_frame(env):
    """Body-frame arm-momentum feed-forward. V4 adds R_k^T (H_k - H_{k-1}) / dt with H the world-frame arm momentum computed at the
    ESTIMATED attitude of each step; the attitude estimate carries white noise (0.5 deg per sample), so the difference contains
    (R_k^T R_{k-1} - I) h / dt, a transport term with a ~6 rad/s RMS noise 'rate' instead of the gyro. Here the same physics,
    d/dt (R h) expressed in the body: (h_k - h_{k-1}) / dt + Omega x h_k, with h = R^T H (independent of the attitude) and Omega the
    gyro the controller already uses. Implemented by re-expressing H_prev so the frozen formula yields exactly this."""
    inner = env._planned
    hb_prev = [None]

    def planned(st, q_d, qd_d):
        J, Hw = inner(st, q_d, qd_d)
        R, Om = st["R"], np.asarray(st["w"], float)
        hb = R.T @ np.asarray(Hw, float)
        if env.H_prev is not None and hb_prev[0] is not None:
            env.H_prev = R @ (hb_prev[0] - env.dt * np.cross(Om, hb))
        hb_prev[0] = hb
        return J, Hw
    env._planned = planned


def _attach_hold_m(env):
    """Keep the momentum feed-forward continuous across a mass-estimate step: instead of dropping J_prev / H_prev (one control step
    without the feed-forward), recompute them at the previous step's estimated state and arm reference with the NEW mass model, so the
    step in the model is not differentiated but the arm's own motion still is. Only for the planned source (mc = "plan")."""
    orig_set, raw = env.set_m_hat, env._planned
    last = dict(st=None, q_d=None, qd_d=None)

    def planned(st, q_d, qd_d):
        last.update(st=st, q_d=np.asarray(q_d, float).copy(), qd_d=np.asarray(qd_d, float).copy())
        return raw(st, q_d, qd_d)
    env._planned = planned

    def set_m_hat(m):
        orig_set(m)
        if env.H_prev is None and last["st"] is not None:
            env._nominal_at(last["st"])                                  # mj_setConst overwrote nd.qpos; the next control step redoes this
            env.J_prev, env.H_prev = raw(last["st"], last["q_d"], last["qd_d"])
    env.set_m_hat = set_m_hat


# ------------------------------------------------------------------ mass-transition consistency (Phase 9)
def _attach_handover_est(env, t_grasp_window=0.02):
    """Observer weight handover at ESTIMATE-driven mass steps. Between an estimate and the next one the momentum observer absorbs the
    model's weight error (m_true - m_hat) g as an external force; when the estimate then steps by dm, the controller's thrust model adds
    dm g while the observer still holds it, so the weight is counted twice for ~1/k_obs. Here dm g is moved out of the observer's
    estimate at the step (as harness._mass_handover) EXCEPT for a model step at the grasp instant (T_GRAB .. T_GRAB + window, the
    gripper-closure event the robot knows), where the parcel and the prior arrive together and the observer holds nothing yet.
    (harness._mass_handover, tried before the prior rule existed, also hands over the grasp-instant step, which would cancel the prior.)"""
    import extra_reach as ER
    import extra_wind_aware as WA
    obs = env._observe

    def observe(v, R):
        m0 = getattr(env, "m_prev", None)
        obs(v, R)
        m1 = getattr(env, "m_prev", None)
        t = env.data.time
        if m0 is not None and m1 is not None and abs(m1 - m0) > 1e-6 and getattr(env, "I", None) is not None                 and not (ER.T_GRAB - 1e-9 <= t < ER.T_GRAB + t_grasp_window):
            dF = (m1 - m0) * G * E3
            env.Fh = env.Fh + dF
            env.I = env.I - dF / WA.K_OBS
    env._observe = observe


# ------------------------------------------------------------------ heading integral with anti-windup (Phase 11)
def _attach_yaw_integral(env, ti, aw):
    """Exact replica of harness._yaw_integral (same state, clamp and order of operations) with optional conditional integration: the
    heading integral is not advanced in a step where the yaw moment it is part of exceeds what the yaw-last allocator can deliver
    (real_sim.allocate's room after roll and pitch) AND advancing it would push the request further out. Use with pert WITHOUT 'yaw_ti'."""
    orig, acc = env.controller, [0.0]

    def room(f, M):
        base = np.linalg.solve(RS.MIX, np.r_[f, M[0], M[1], 0.0])
        if base.min() < 0.0 or base.max() > RS.F_ROTOR_MAX:
            base = base + np.clip(-base.min(), 0.0, None) - np.clip(base.max() - RS.F_ROTOR_MAX, 0.0, None)
            base = np.clip(base, 0.0, RS.F_ROTOR_MAX)
        yaw = np.linalg.solve(RS.MIX, np.array([0.0, 0.0, 0.0, 1.0]))
        hi = min((RS.F_ROTOR_MAX - b) / y if y > 0 else (0.0 - b) / y for b, y in zip(base, yaw))
        lo = max((0.0 - b) / y if y > 0 else (RS.F_ROTOR_MAX - b) / y for b, y in zip(base, yaw))
        return lo, hi

    def controller(st, t):
        f, M, tau, x_d = orig(st, t)
        kR = getattr(env.ctrl, "k_R", None)
        if st is not None and kR is not None:
            R = st["R"]
            psi_cmd = getattr(env, "_psi_cmd", 0.0)
            e = float(np.angle(np.exp(1j * (np.arctan2(R[1, 0], R[0, 0]) - psi_cmd))))
            k = float(np.ravel(kR)[-1] if np.ndim(kR) == 1 else np.diag(kR)[2]) / ti
            step = True
            if aw:
                mz = float(M[2]) - k * acc[0]                                # the request with the current integral
                lo, hi = room(float(f), np.asarray(M, float))
                d = -k * e                                                   # direction the integral would move the request
                if (mz > hi and d > 0) or (mz < lo and d < 0):
                    step = False
            if step:
                acc[0] = float(np.clip(acc[0] + e * env.dt, -0.5, 0.5))
            M = np.array(M, float)
            M[2] -= k * acc[0]
            env._yaw_int = acc[0]
        return f, M, tau, x_d
    env.controller = controller


# ------------------------------------------------------------------ arm-yaw damping (Phase 3 finding)
def _attach_yaw_damp(env, zeta=None):
    """The payload-aware (inertia-scaled) servo damping D_j = max(D_j0, 2 zeta sqrt(K_j I_j)) that V4 applies to the shoulder, elbow and
    wrist, applied to the arm-yaw joint too (V4 leaves it at D_0 = 0.15 N m s/rad; the hover roll probes show a lightly damped
    roll / body-yaw / arm-yaw mode at 18-42 rad/s, zeta 0.13-0.29, carried by that joint). I_yaw from the controller's own mass matrix
    (armature and measured load included), zeta = V4's arm damping ratio. Set where the servo law reads ARM_KD (after ArmDampEnv sized
    the other joints in this step): in the controller's _planned call, which precedes the servo torque in RealLoadEnv.controller."""
    inner = env._planned

    def planned(st, q_d, qd_d):
        z = float(env.zeta if zeta is None else zeta) if (zeta is not None or getattr(env, "zeta", None) is not None) else None
        if z is not None and getattr(env, "M_full", None) is not None:
            I = float(env.M_full[env.dofs[0], env.dofs[0]])
            KD = np.array(env.ARM_KD, float).copy()
            KD[0] = max(float(type(env).ARM_KD[0]), 2 * z * np.sqrt(float(env.ARM_KP[0]) * max(I, 1e-6)))
            env.ARM_KD = KD
        return inner(st, q_d, qd_d)
    env._planned = planned


# ------------------------------------------------------------------ wind-aware heading replica with options (yaw study)
def _wd(a):
    return float(np.angle(np.exp(1j * a)))


def _attach_wind_heading(env, tau=1.0, thr=0.06, rate=np.radians(45.0), hold=False, hyst=1.0, governor=None):
    """Exact replica of harness._wind_heading (defaults reproduce it bit for bit; use with pert WITHOUT 'wind_heading') with options:
    tau (s) / rate (rad/s): the force low-pass and the commanded-heading rate limit;
    hold: when the low-passed wind force is below the threshold, keep the last target instead of returning to heading 0;
    hyst: the target engages above thr and disengages below hyst * thr (hyst < 1 adds hysteresis);
    governor (rad): gradual heading recovery: the target is kept within +-governor of the CURRENT heading, so a lost heading is not
    demanded back at once (the reference is dragged along with the drone and recovers at the rate limit)."""
    import harness as H
    orig, cc, st_ = env.controller, env.ctrl.compute, {"F": np.zeros(2), "psi": 0.0, "target": 0.0, "on": False}

    def compute(x, v, R, Om, xd, vd, ad, b1d, *a, **k):
        p = st_["psi"]
        return cc(x, v, R, Om, xd, vd, ad, np.array([np.cos(p), np.sin(p), 0.0]), *a, **k)
    env.ctrl.compute = compute

    def controller(st, t):
        Fh = getattr(env, "Fh", None)
        if st is not None and Fh is not None:
            F = st_["F"] = st_["F"] + env.dt / tau * (np.asarray(Fh[:2], float) - st_["F"])
            nF, lim = np.linalg.norm(F), thr * env.m_total * H.G
            st_["on"] = nF > lim if not st_["on"] else nF > hyst * lim
            target = st_["target"] if hold else 0.0
            R = st["R"]
            psi = float(np.arctan2(R[1, 0], R[0, 0]))
            if st_["on"]:
                com = env._nominal_at(st)[0]
                rw = (com - st["p"])[:2]
                alpha = _wd(float(np.arctan2(rw[1], rw[0])) - psi) if np.linalg.norm(rw) > 0.01 else 0.0
                target = _wd(float(np.arctan2(-F[1], -F[0])) - alpha)
            st_["target"] = target
            if governor is not None:
                target = _wd(psi + float(np.clip(_wd(target - psi), -governor, governor)))
            step = float(np.clip(_wd(target - st_["psi"]), -rate * env.dt, rate * env.dt))
            st_["psi"] = env._psi_cmd = _wd(st_["psi"] + step)
        return orig(st, t)
    env.controller = controller


# ------------------------------------------------------------------ arm-yaw assist (Priority 4 feasibility)
def _attach_arm_yaw(env, tau=1.0, thr=0.06, rate=0.5, acc=1.0, q1_max=np.pi / 2):
    """Point the CoM offset (arm + parcel) into the measured mean wind with the arm's yaw joint q1 instead of yawing the body. The wind
    drag acts at the drone body; its moment about the CoM vanishes when the CoM offset points upwind, so this removes the persistent
    weathervane moment without rotor yaw. Desired q1 = upwind - heading - (CoM direction in the body at q1 = 0), from the same 1 s
    low-passed observer force and threshold as the wind-aware heading (zero below it), clipped to +-q1_max, and reached by a
    rate- (rate rad/s) and acceleration-limited (acc rad/s^2) profile added to the arm reference (q, q', q'' consistent), so the planned
    momentum feed-forward compensates the arm's own reaction. The wind-aware heading is unchanged: with the CoM already upwind its
    target is the current heading, so it stops demanding body yaw. Controller-side quantities only."""
    import harness as H
    orig_ref = env.arm_reference
    s = dict(F=np.zeros(2), q=0.0, qd=0.0, qdd=0.0, last_t=None, tgt=0.0)

    def update(st):
        Fh = getattr(env, "Fh", None)
        if st is None or Fh is None:
            return
        F = s["F"] = s["F"] + env.dt / tau * (np.asarray(Fh[:2], float) - s["F"])
        tgt = 0.0
        if np.linalg.norm(F) > thr * env.m_total * H.G:
            R = st["R"]
            psi = float(np.arctan2(R[1, 0], R[0, 0]))
            com = env._nominal_at(st)[0]
            rw = R.T @ np.r_[(com - st["p"])[:2], 0.0]
            alpha_q = float(np.arctan2(rw[1], rw[0])) if np.linalg.norm(rw[:2]) > 0.01 else 0.0
            alpha0 = _wd(alpha_q - float(np.asarray(st["q"])[0]))            # CoM direction in the body with q1 = 0
            tgt = float(np.clip(_wd(float(np.arctan2(-F[1], -F[0])) - psi - alpha0), -q1_max, q1_max))
        s["tgt"] = tgt
        # rate- and acceleration-limited tracking of the target (bang-bang braking distance)
        e, v = tgt - s["q"], s["qd"]
        v_des = float(np.clip(np.sign(e) * np.sqrt(2 * acc * abs(e)), -rate, rate))
        a_ = float(np.clip((v_des - v) / env.dt, -acc, acc))
        s["qdd"] = a_
        s["qd"] = v + a_ * env.dt
        s["q"] = s["q"] + s["qd"] * env.dt

    oc = env.controller

    def controller(st, t):
        update(st)
        return oc(st, t)
    env.controller = controller

    def arm_reference(t):
        q, qd, qdd = orig_ref(t)
        q, qd, qdd = np.array(q, float), np.array(qd, float), np.array(qdd, float)
        q[0] += s["q"]; qd[0] += s["qd"]; qdd[0] += s["qdd"]
        return q, qd, qdd
    env.arm_reference = arm_reference
    env._arm_yaw = s


# ------------------------------------------------------------------ attitude feed-forward (Phase 4)
def _attach_ff(env, fc=5.0, wmax=1.5, amax=10.0):
    """Desired body rate and acceleration from the FINAL desired attitude (after wind feed-forward, cap, integral and heading), taken
    inside the geometric controller where R_d is formed: R_d is low-passed on SO(3) (second order, fc Hz), Omega_d = vee(R_f^T dR_f/dt)
    from the filter's own rate, Omega_d' from its derivative state; both bounded (wmax rad/s, amax rad/s^2). Reset across a jump of
    R_d larger than 0.5 rad (heading reversal / saturation)."""
    import harness as H
    st8 = dict(R=None, W=np.zeros(3), Wd=np.zeros(3), on=True)
    w = 2 * np.pi * fc
    env.ctrl._v4i_ff = st8
    st8["w"], st8["dt"], st8["wmax"], st8["amax"] = w, env.dt, wmax, amax
    if not getattr(H, "_v4i_ff_installed", False):
        base = H._se3_compute

        def se3(self, x, v, R, Om, xd, vd, xdd, b1d, Omega_d=None, Omega_d_dot=None):
            s = getattr(self, "_v4i_ff", None)
            if s is None or Omega_d is not None:
                return base(self, x, v, R, Om, xd, vd, xdd, b1d, Omega_d, Omega_d_dot)
            A = -self.k_x * (np.asarray(x) - xd) - self.k_v * (np.asarray(v) - vd) + self.m * self.g * self.e3 + self.m * np.asarray(xdd)
            b3 = A / max(np.linalg.norm(A), 1e-9)
            b2 = np.cross(b3, b1d)
            n2 = np.linalg.norm(b2)
            if n2 < 1e-6:
                return base(self, x, v, R, Om, xd, vd, xdd, b1d, None, None)
            b2 = b2 / n2
            Rd = np.column_stack([np.cross(b2, b3), b2, b3])
            if s["R"] is None:
                s["R"], s["W"], s["Wd"] = Rd.copy(), np.zeros(3), np.zeros(3)
            e = _vee(s["R"].T @ Rd - Rd.T @ s["R"]) / 2                     # filter error on SO(3) (body of the filtered frame)
            if np.linalg.norm(e) > 0.5:
                s["R"], s["W"], s["Wd"] = Rd.copy(), np.zeros(3), np.zeros(3)
                e = np.zeros(3)
            wd = s["w"] ** 2 * e - 2 * s["w"] * s["W"]
            s["W"] = s["W"] + s["dt"] * wd
            th = s["W"] * s["dt"]
            a = float(np.linalg.norm(th))
            if a > 1e-12:
                k = th / a
                K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
                s["R"] = s["R"] @ (np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K)
            Wb = s["W"].copy()
            nw = np.linalg.norm(Wb)
            if nw > s["wmax"]:
                Wb *= s["wmax"] / nw
            Ab = np.clip(wd, -s["amax"], s["amax"])
            s["W_out"], s["A_out"] = Wb, Ab
            # the controller uses R_d (unfiltered, as V4) with Omega_d expressed in the R_d frame: R^T R_d Omega_d
            return base(self, x, v, R, Om, xd, vd, xdd, b1d, Wb, Ab)
        H._se3_compute = se3
        H._v4i_ff_installed = True


# ------------------------------------------------------------------ probe
def _attach_probe(env, t0, dur, axis, amp):
    ax = np.asarray(axis, float)
    ax = ax / np.linalg.norm(ax)
    orig = env.physics_step

    def physics_step(*a, **k):
        d = env.data
        on = t0 <= d.time < t0 + dur
        d.xfrc_applied[env.drone, 3:] = (d.xmat[env.drone].reshape(3, 3) @ (amp * ax)) if on else 0.0
        return orig(*a, **k)
    env.physics_step = physics_step


# ------------------------------------------------------------------ instrumentation (analysis only)
class _Instr:
    COLS = ["t", "px", "py", "pz", "qw", "qx", "qy", "qz", "wx", "wy", "wz", "q1", "q2", "q3", "q4", "qd1", "qd2", "qd3", "qd4",
            "hx", "hy", "hz", "rbx", "rby", "rbz",                                  # true: hand CoM (world), hand CoM in body frame
            "qr1", "qr2", "qr3", "qr4", "qdr1", "qdr2", "qdr3", "qdr4",               # arm reference used by the controller
            "m_hat", "wn_att", "f", "Mg_x", "Mg_y", "Mg_z",                             # geometric controller output
            "Mrc_x", "Mrc_y", "Mrc_z", "Mj_x", "Mj_y", "Mj_z", "Mh_x", "Mh_y", "Mh_z",  # r_c x f, Jdot Omega, R^T Hdot (as applied)
            "Mfin_x", "Mfin_y", "Mfin_z", "Mach_x", "Mach_y", "Mach_z", "f_ach",        # final command (after yaw integral), allocated
            "Hp_x", "Hp_y", "Hp_z", "He_x", "He_y", "He_z", "Ht_x", "Ht_y", "Ht_z",     # arm momentum: planned / estimated / true (world)
            "Fh_x", "Fh_y", "Fh_z", "acc_dem", "pos_int_x", "pos_int_y", "tilt_ex", "tilt_ey", "psi_cmd",
            "rc_x", "rc_y", "rc_z", "est_age", "ctrl_us", "mc_on",
            "adx", "ady", "adz", "kR_x", "kR_y", "kR_z", "Wdx", "Wdy", "Wdz"]

    def __init__(self, env, every=1):
        self.env, self.every, self.rows, self.n = env, every, [], 0
        self.cur = {}
        self.pd = mujoco.MjData(env.model)          # plant copy for the true arm momentum (diagnostic only)
        self.nd2 = mujoco.MjData(env.nom)           # nominal copy for the estimated arm momentum
        op, oc, occ, ops = env._planned, env.controller, env.ctrl.compute, env.physics_step

        def planned(st, q_d, qd_d):
            J, Hh = op(st, q_d, qd_d)
            Jp, Hp = env.J_prev, env.H_prev                              # after the inner call: a hook may re-express H_prev
            R, Om = st["R"], np.asarray(st["w"], float)
            if Hp is not None and Jp is not None:
                self.cur["Mj"] = (J - Jp) / env.dt @ Om
                self.cur["Mh"] = R.T @ (Hh - Hp) / env.dt
                self.cur["mc_on"] = 1.0
            else:
                self.cur["Mj"] = self.cur["Mh"] = np.zeros(3)
                self.cur["mc_on"] = 0.0
            self.cur["Hp"] = np.asarray(Hh, float).copy()
            self.cur["qr"], self.cur["qdr"] = np.asarray(q_d, float).copy(), np.asarray(qd_d, float).copy()
            self.cur["st"] = st
            return J, Hh

        def compute(x, v, R, Om, xd, vd, ad, b1d, *a, **k):
            f, M = occ(x, v, R, Om, xd, vd, ad, b1d, *a, **k)
            r_c = np.asarray(R).T @ (np.asarray(x) - env.nd.xpos[env.drone])
            self.cur["f"], self.cur["Mg"], self.cur["rc"] = float(f), np.asarray(M, float).copy(), r_c
            self.cur["Mrc"] = np.cross(r_c, np.array([0.0, 0.0, f]))
            self.cur["ad"] = np.asarray(ad, float).copy()
            self.cur["kR"] = np.array(np.diag(env.ctrl.k_R) if np.ndim(env.ctrl.k_R) == 2 else env.ctrl.k_R, float).ravel()[:3]
            ffs = getattr(env.ctrl, "_v4i_ff", None)
            self.cur["Wd"] = np.asarray(ffs.get("W_out", np.zeros(3)), float) if ffs else np.zeros(3)
            return f, M

        def controller(st, t):
            t0 = time.perf_counter()
            out = oc(st, t)
            self.cur["ctrl_us"] = (time.perf_counter() - t0) * 1e6
            self.cur["Mfin"] = np.asarray(out[1], float).copy()
            self.cur["ffin"] = float(out[0])
            return out

        def physics_step(*a, **k):
            self.cur = {}
            r = ops(*a, **k)
            self.n += 1
            if self.n % self.every == 0 and "Mfin" in self.cur and not env.stats["crashed"]:
                self.record()
            return r
        env._planned, env.controller, env.ctrl.compute, env.physics_step = planned, controller, compute, physics_step

    def _arm_momentum(self, model, data, qpos, qvel_arm):
        data.qpos[:] = qpos
        data.qvel[:] = 0.0
        data.qvel[self.env.dofs] = qvel_arm
        mujoco.mj_kinematics(model, data)
        mujoco.mj_comPos(model, data)
        mujoco.mj_comVel(model, data)
        mujoco.mj_subtreeVel(model, data)
        return data.subtree_angmom[self.env.drone].copy()

    def record(self):
        env, d, c = self.env, self.env.data, self.cur
        self.E = getattr(self, "E", 0.0) + float(np.sum(np.clip(env.f_rotor, 0.0, None) ** 1.5)) * env.dt * self.every
        R = d.xmat[env.drone].reshape(3, 3)
        hand = d.xipos[env.hand].copy()
        rb = R.T @ (hand - d.xpos[env.drone])
        Ht = self._arm_momentum(env.model, self.pd, d.qpos, d.qvel[env.dofs])
        st = c.get("st")
        if st is not None:
            qp = np.zeros(env.nom.nq)
            qp[0:3], qp[3:7], qp[7:11] = st["p"], RS.quat_of(st["R"]), st["q"]
            He = self._arm_momentum(env.nom, self.nd2, qp, np.asarray(st["qd"], float))
        else:
            He = np.full(3, np.nan)
        cmd = RS.allocate(c["ffin"], c["Mfin"])
        ach = RS.MIX @ cmd
        te = getattr(env.ctrl, "_tilt_err", np.zeros(3))
        pi = getattr(env, "_pos_int", np.zeros(2))
        Fh = np.asarray(getattr(env, "Fh", np.zeros(3)), float)
        row = [d.time, *d.qpos[0:3], *d.qpos[3:7], *d.qvel[3:6], *d.qpos[env.qadr], *d.qvel[env.dofs], *hand, *rb,
               *c.get("qr", np.full(4, np.nan)), *c.get("qdr", np.full(4, np.nan)),
               float(env.m_hat), float(getattr(env, "wn_now", env.WN_ATT)), c.get("f", np.nan), *c.get("Mg", np.full(3, np.nan)),
               *c.get("Mrc", np.full(3, np.nan)), *c.get("Mj", np.full(3, np.nan)), *c.get("Mh", np.full(3, np.nan)),
               *c["Mfin"], *ach[1:4], ach[0], *c.get("Hp", np.full(3, np.nan)), *He, *Ht,
               *Fh, float(getattr(env, "_acc_demand", np.nan)), *np.asarray(pi, float)[:2], float(te[0]), float(te[1]),
               float(getattr(env, "_psi_cmd", 0.0)), *c.get("rc", np.full(3, np.nan)), c.get("est_age", np.nan), c.get("ctrl_us", np.nan),
               c.get("mc_on", np.nan), *c.get("ad", np.full(3, np.nan)), *c.get("kR", np.full(3, np.nan)), *c.get("Wd", np.full(3, np.nan))]
        self.rows.append(row)


def attach(env, spec, flight_seed):
    if "arm_yaw" in spec:                                                # Priority 4 feasibility (before the heading replica / integral)
        _attach_arm_yaw(env, **spec["arm_yaw"])
    if "wind_heading_r" in spec:                                         # replaces pert 'wind_heading' (must be absent)
        o = dict(spec["wind_heading_r"])
        if "rate_deg" in o:
            o["rate"] = np.radians(o.pop("rate_deg"))
        if "governor_deg" in o:
            o["governor"] = np.radians(o.pop("governor_deg"))
        _attach_wind_heading(env, **o)
    if "yaw_int" in spec:                                                # replaces pert 'yaw_ti' (must be absent): dict(ti, aw)
        _attach_yaw_integral(env, float(spec["yaw_int"]["ti"]), bool(spec["yaw_int"].get("aw", False)))
    if spec.get("handover_est"):
        _attach_handover_est(env)
    if spec.get("yaw_damp"):
        _attach_yaw_damp(env)
    if spec.get("hold_m"):
        _attach_hold_m(env)
    if "mc" in spec:
        _attach_mc(env, spec["mc"], float(spec.get("mc_fc", 8.0)), spec.get("mc_lead"))
    if spec.get("mc_frame") == "body":
        _attach_body_frame(env)
    if spec.get("ff"):
        _attach_ff(env, **spec["ff"])
    if "wn_scale" in spec:                                               # DIAGNOSTIC: roll/pitch attitude bandwidth x s (k_R ~ s^2, k_Omega ~ s)
        sc, cc = float(spec["wn_scale"]), env.ctrl.compute

        def compute(*a, **k):
            c = env.ctrl
            kR, kO = np.array(c.k_R, float).copy(), np.array(c.k_Omega, float).copy()
            kR[:2] *= sc * sc
            kO[:2] *= sc
            c.k_R, c.k_Omega = kR, kO
            return cc(*a, **k)
        env.ctrl.compute = compute
    if spec.get("probe"):
        p = spec["probe"]
        _attach_probe(env, float(p["t"]), float(p["dur"]), p["axis"], float(p["amp"]))
    if spec.get("instr"):
        ins = _Instr(env, int(spec.get("every", 1)))
        _chain_out(env, lambda: dict(v4i_log=np.asarray(ins.rows, np.float64), v4i_cols=np.array(_Instr.COLS), energy=float(getattr(ins, "E", np.nan))))
# Cups_Y1106
