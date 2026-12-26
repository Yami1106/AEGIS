"""
Probe - identify - adapt: conventional handling of a payload with an unknown centre of mass (the baseline any learned handling policy
must beat). It sits on top of V4, which is unchanged: V4 still flies the drone; this layer only (1) moves the arm (wrist and arm-yaw
probes, carrying wrist angle), (2) estimates the payload from the robot's own sensors and models, and (3) hands the estimates to the
controller's own payload model, exactly as the existing weighing hands it the mass. The controller is never told the true centre of mass.

Identification (no simulator truth):
  joint torques   the calibrated weighing residual (calibrated_load.Calibration.residual, the same filters and joints) regressed on an
                  extended load regressor: joint torques per unit (m, m c_x, m c_y, m c_z), c in the gripper frame, built from the
                  arm's analytic model, encoders and IMU (first order in c). Sideways c_y is not visible to these joints
                  (payload_observability.md), so the fit uses (m, m c_x, m c_z); a wrist probe makes c_x and c_z separable.
  body torque     a monitor-only torque observer (the Addendum H observer, NOT applied to the controller) gives the unmodelled body
                  moment. Its change from before the grasp (motor imbalance is the same before and after) gives the sideways moment:
                  c_y = -d(tau_x) / (m g). An optional arm-yaw probe checks that the moment turns with the arm, as a payload's
                  moment does and a motor imbalance or a body-fixed external torque does not.
Adapt:
  - the controller's payload mass becomes the joint-torque fit (the weighing assumes the load at the gripper and is biased by an offset)
  - the controller's model puts the payload at the estimated centre of mass (hand body's mass, centre and inertia)
  - the carrying wrist angle follows a rule (fixed angle, or none)
Options (pert "handling": dict): probe (rad, wrist tilt; 0 = no probe), yaw_probe (rad; 0 = none), adapt_mass, adapt_model (bool),
  wrist (rad, carrying wrist offset), oracle (configuration study only: the model and mass are set to the truth at the grasp, no probe;
  never used for the baseline), t0 (probe start, s), fast_weigh (s: mass only, fitted on the first fast_weigh s after the grasp with
  fast_fc-Hz filters; no probe), prior (kg: fixed rule, the controller assumes this mass from the grasp until prior_until, default the
  end of the weighing window, then the weighing's own estimate), carry (balancing: after the weighing window the reach goal holds the
  robot's centre of mass this far (m) from the rotor centre, computed from the controller's own mass estimate with the payload-aware
  reach's formula; "fold" = the folded pose PHI_MIN; None = V4's payload-aware reach, 0.06 m), ml (dict(h, kind): learned rapid mass
  estimate from the grasp transient replaces the prior at T_GRAB + h, needs pert grasp_log), carry_lead (s: path-aware balancing; the
  balancing pose is held only until this long before the robot's own planned path comes to a stop, then V4's reach returns: a low,
  folded parcel swings harder when the drone pitches to brake).
"""
import numpy as np
import mujoco

import extra_reach as ER
from analytic_load import Smooth3
from calibrated_load import EVERY, FC, MASS_JOINTS, MIN_SPEED

G = 9.81
RAMP = 0.35                                                # s, every scheduled arm move (smooth cosine)
YAW_KEEP = 0.3                                             # yaw check: keep the sideways estimate if >= 30 % of its predicted turn is seen
                                                           # (set on development flights, seeds 301-302; payload_handling_feasibility.md)


def ext_regressor(arm, q, qd, qdd, f, w, dw, delta=0.01):
    """4 x 4: joint torques per unit (m, m c_x, m c_y, m c_z) of a point load at offset c (gripper frame) from the end effector."""
    h = 1e-4
    Ts, cols = arm.frames(q)
    Tp, Tm = arm.frames(q + h * qd)[0][-1], arm.frames(q - h * qd)[0][-1]
    T = Ts[-1]

    def unit(c):
        p, pp, pm = T[:3, :3] @ c + T[:3, 3], Tp[:3, :3] @ c + Tp[:3, 3], Tm[:3, :3] @ c + Tm[:3, 3]
        Jv, _ = arm.point_jacobians(cols, p, 3)
        p_d = Jv @ qd
        p_dd = Jv @ qdd + (pp - 2 * p + pm) / h ** 2
        a = f + np.cross(dw, p) + np.cross(w, np.cross(w, p)) + 2 * np.cross(w, p_d) + p_dd
        return Jv.T @ a
    t0 = unit(np.zeros(3))
    return np.column_stack([t0] + [(unit(delta * e) - t0) / delta for e in np.eye(3)])


def phi_for_offset(d, m):
    """Straight-arm angle from hanging that puts the robot's centre of mass d (m) from the rotor centre with load m (the payload-aware
    reach's formula, extra_reach.com_offset, inverted), within [PHI_MIN, pi/2]."""
    return float(np.clip(np.arcsin(np.clip(d * (ER.M_ROBOT + m) / (ER.S_ARM + m * ER.S_E), 0.0, 1.0)), ER.PHI_MIN, np.pi / 2))


class ArmSchedule:
    """Wraps the arm reference: adds scheduled wrist (q4) and arm-yaw (q1) offsets, and holds the reach goal until released."""

    def __init__(self, env, inner):
        self.env, self.inner, self.moves, self.hold_until, self.hold_phi, self.carry = env, inner, {0: [], 3: []}, -1.0, None, None
        self.carry_until = np.inf

    def move(self, joint, t0, target):
        prev = self._at(joint, t0)[0]
        self.moves[joint].append((t0, prev, target))

    def _at(self, joint, t):
        val, vel, acc = 0.0, 0.0, 0.0
        for t0, a, b in self.moves[joint]:
            if t >= t0 + RAMP:
                val, vel, acc = b, 0.0, 0.0
            elif t >= t0:
                s = (t - t0) / RAMP
                val = a + (b - a) * 0.5 * (1 - np.cos(np.pi * s))
                vel = (b - a) * 0.5 * np.pi / RAMP * np.sin(np.pi * s)
                acc = (b - a) * 0.5 * (np.pi / RAMP) ** 2 * np.cos(np.pi * s)
        return val, vel, acc

    def __call__(self, t):
        q, qd, qdd = self.inner(t)
        q, qd, qdd = q.copy(), qd.copy(), qdd.copy()
        for j in (0, 3):
            v, dv, ddv = self._at(j, t)
            q[j] += v; qd[j] += dv; qdd[j] += ddv
        return q, qd, qdd

    def set_goal(self, phi):
        t = self.env.data.time
        if self.carry is not None and ER.T_GRAB + ER.T_MEASURE <= t < self.carry_until:   # balancing: hold the centre of mass `carry` m off the rotor centre
            phi = ER.PHI_MIN if self.carry == "fold" else phi_for_offset(float(self.carry), self.env.m_hat)
        if t < self.hold_until:
            phi = self.hold_phi
        self.inner.set_goal(phi)

    def __getattr__(self, k):
        if k in ("inner", "env", "moves", "hold_until", "hold_phi", "carry", "carry_until"):
            raise AttributeError(k)
        return getattr(self.inner, k)


class ComIdentifier:
    """Least squares of the calibrated joint-torque residual on the extended regressor, over chosen time windows."""

    def __init__(self, env, fc=FC, min_speed=MIN_SPEED):
        self.env, self.cal, self.arm, self.min_speed = env, env.calib, env.arm_model, min_speed
        self.f = {k: Smooth3(fc, env.dt) for k in ("q", "tau", "gyro", "acc")}
        self.k, self.rows, self.windows = 0, [], []

    def update(self, s):
        q, qd, qdd = self.f["q"](s.q)
        tau = self.f["tau"](s.tau)[0]
        w, dw, _ = self.f["gyro"](s.gyro)
        acc = self.f["acc"](s.acc)[0]
        self.k += 1
        t = self.env.data.time
        if self.k % EVERY or not any(a <= t < b for a, b in self.windows):
            return
        parts, a_e = self.arm.regressors(q, qd, qdd, acc, w, dw)
        r, _ = self.cal.residual(parts, a_e, tau, qd)
        X = self.cal.coef[:, 4][:, None] * ext_regressor(self.arm, q, qd, qdd, acc, w, dw)
        for j in MASS_JOINTS:
            if abs(qd[j]) > self.min_speed:
                self.rows.append((X[j], r[j]))

    def solve(self, cols=(0, 1, 3)):
        if len(self.rows) < 10:
            return None
        X = np.array([x for x, _ in self.rows])[:, list(cols)]
        y = np.array([v for _, v in self.rows])
        th, *_ = np.linalg.lstsq(X, y, rcond=None)
        full = np.zeros(4)
        full[list(cols)] = th
        m = float(full[0])
        return m, (full[1:] / m if m > 0.02 else np.zeros(3)), len(self.rows)


class TorqueMonitor:
    """The Addendum H torque observer, monitor only (its estimate is never added to the controller's moment)."""

    def __init__(self, env, k=5.0):
        self.env, self.k, self.I, self.L0, self.tau, self.log = env, k, None, None, np.zeros(3), []
        orig = env.controller

        def controller(st, t):
            out = orig(st, t)
            self._step(st)
            return out
        env.controller = controller

    def _step(self, st):
        env = self.env
        Jp, H = getattr(env, "J_prev", None), getattr(env, "H_prev", None)
        if st is None or Jp is None or H is None:
            return
        R, w = st["R"], np.asarray(st["w"], float)
        r_c = R.T @ (env.nd.subtree_com[env.drone] - env.nd.xpos[env.drone])
        L = Jp @ w + R.T @ H
        import real_sim as RS
        TM = RS.MIX @ np.asarray(env.f_hat_rotor, float)
        M_app = TM[1:4] - np.cross(r_c, np.array([0.0, 0.0, TM[0]]))
        if self.I is None:
            self.I, self.L0 = np.zeros(3), L.copy()
        self.I += (M_app - np.cross(w, L) + self.tau) * env.dt
        self.tau = np.clip(self.k * (L - self.L0 - self.I), -1.0, 1.0)
        if env.stats["n"] % 10 == 0:
            Fh = np.asarray(getattr(env, "Fh", np.zeros(3)), float)          # wind force from the momentum observer (world)
            tw = np.cross(-r_c, R.T @ Fh)                                      # its moment about the centre of mass: it acts at the body
            self.log.append((env.data.time, *self.tau, float(TM[0]), *tw))

    def mean(self, a, b, col, wind_corrected=False):
        v = [r[1 + col] - (r[5 + col] if wind_corrected and col < 3 else 0.0) for r in self.log if a <= r[0] < b]
        return float(np.mean(v)) if v else np.nan


def set_payload_model(env, m, c):
    """The controller's model: payload of mass m at c (gripper frame) in the hand body (mass, centre of mass, diagonal inertia)."""
    mh0, ip0, I0 = env.hand_mass0, env._nom_hand_ipos0, env._nom_hand_I0
    M = mh0 + m
    dh = m * np.asarray(c, float) / M
    r = np.asarray(c, float) - dh
    env.nom.body_mass[env.hand] = M
    env.nom.body_ipos[env.hand] = ip0 + dh
    env.nom.body_inertia[env.hand] = I0 + mh0 * (dh @ dh - dh ** 2) + m * (r @ r - r ** 2)
    mujoco.mj_setConst(env.nom, env.nd)
    env.H_prev = env.J_prev = None


def attach(env, probe=0.6, yaw_probe=0.0, adapt_mass=True, adapt_model=True, wrist=0.0, oracle=False, t0=None, monitor_k=5.0, oracle_at=None,
           fast_weigh=None, fast_fc=30.0, fast_min_speed=MIN_SPEED, prior=None, prior_until=None, carry=None, carry_lead=None, ml=None):
    T_GRAB, T_MEAS = ER.T_GRAB, ER.T_MEASURE
    t0 = T_GRAB + T_MEAS if t0 is None else float(t0)
    env._nom_hand_ipos0, env._nom_hand_I0 = env.nom.body_ipos[env.hand].copy(), env.nom.body_inertia[env.hand].copy()
    sched = ArmSchedule(env, env.arm_motion)
    env.arm_motion = sched
    if fast_weigh:                                             # fast weighing at the grasp: mass only, from the first fast_weigh s of joint
        probe, yaw_probe, adapt_model = 0.0, 0.0, False        # torques, with faster filters than the weighing's 6 Hz (no probe)
    ident = ComIdentifier(env, fast_fc, fast_min_speed) if fast_weigh else ComIdentifier(env)
    mon = TorqueMonitor(env, monitor_k)
    orig_update = env.cal_est.update

    def cal_update(s):
        orig_update(s)
        ident.update(s)
    env.cal_est.update = cal_update
    st = dict(done=False, m=None, c=None, t_id=None, rows=0, cy=np.nan, yaw_ratio=np.nan)
    # timeline
    t_probe_end = t0 + (2 * RAMP + 0.35 if probe else 0.0)
    t_yaw_end = t_probe_end + (2 * RAMP + 0.35 if yaw_probe else 0.0)
    t_id = t_yaw_end if not oracle else T_GRAB + 0.02          # oracle: just after the parcel is on (it appears within the grasp step)
    if oracle and oracle_at is not None:                       # oracle told the truth only at a later time (timing control)
        t_id = float(oracle_at)
    if fast_weigh:
        t_id = T_GRAB + float(fast_weigh)
    sched.hold_until, sched.hold_phi = (t_id if (not oracle or oracle_at is not None) else -1.0), ER.phi_max(ER.M_DESIGN)
    if carry is not None:
        sched.carry = carry
        if carry_lead is not None:                             # the robot's own planned path: when does it stop?
            import load_env as LE
            ts = np.arange(T_GRAB, env.duration, 0.01)
            v = np.array([np.linalg.norm(LE.path_reference(env.traj, t)[1]) for t in ts])
            moving = np.nonzero(v > 0.02)[0]
            sched.carry_until = (ts[moving[-1]] if len(moving) else env.duration) - float(carry_lead)
    ident.windows = [(T_GRAB + 0.25, t0)] + ([(t0, t_probe_end)] if probe else [])
    if fast_weigh:
        ident.windows = [(T_GRAB + 0.005, t_id)]
    if probe and not oracle:
        sched.move(3, t0, probe)
        sched.move(3, t0 + RAMP + 0.35, 0.0)
    if yaw_probe and not oracle:
        sched.move(0, t_probe_end, yaw_probe)
        sched.move(0, t_probe_end + RAMP + 0.35, 0.0)
    orig_set = env.set_m_hat

    p_until = T_GRAB + T_MEAS if prior_until is None else float(prior_until)
    pr = dict(m=prior, ml_done=ml is None, ml_m=np.nan, ml_sd=np.nan)
    if ml is not None:                                     # learned rapid mass estimate (grasp_ml.py): replaces the prior at T_GRAB + h
        import grasp_ml as GM
        import harness as H
        ml_h = float(ml["h"])
        if ml.get("kind") in ("residual", "physics_eq"):   # deployable residual ridge / equally trained physics (grasp_ml_eval.deploy)
            import pickle
            dm = pickle.loads((H.OUT / "grasp_deploy_models.pkl").read_bytes())[ml_h]
            vcal = dm["vcal"]
            if ml["kind"] == "residual":
                ml_model = lambda x, p: (float(p + dm["rr"].predict(np.r_[x, p][None])[0]), np.nan)   # noqa: E731
        elif ml.get("kind", "mlp") == "mlp":
            ml_model = GM.NumpyMLP(H.OUT / f"grasp_mlp_{int(round(1000 * ml_h))}ms.npz")
        else:
            import pickle
            gm = pickle.loads((H.OUT / "grasp_models.pkl").read_bytes())[ml_h]
            rd, vcal = gm["ridge"], gm["vcal"]
            ml_model = lambda x: (float(rd.predict(x[None])[0]), np.nan)   # noqa: E731
            if ml.get("kind") == "vertical":                 # conventional vertical-dynamics estimate (no learning), same timing
                ml_vertical = True

    def set_m_hat(m):
        if st["done"] and adapt_mass and st["m"] is not None:
            m = st["m"]
        if prior is not None and T_GRAB <= env.data.time < p_until:   # fixed rule: assume the prior mass from the grasp until the weighing is in
            m = pr["m"]
        orig_set(m)
        if st["done"] and adapt_model and st["c"] is not None:
            set_payload_model(env, env.m_hat, st["c"])
    env.set_m_hat = set_m_hat
    orig_ps = env.physics_step

    def physics_step(*a, **k):
        t = env.data.time
        if not pr["ml_done"] and t >= T_GRAB + ml_h:      # the learned estimate from the onboard signals since the grasp
            A = np.asarray(env._grasp_rec, float)
            A[:, 0] -= T_GRAB
            if ml.get("kind") in ("vertical", "physics_eq"):
                pr["ml_m"], pr["ml_sd"] = float(np.polyval(vcal, GM.transient_vertical(A, ml_h))), np.nan
            elif ml.get("kind") == "residual":
                pr["ml_m"], pr["ml_sd"] = ml_model(GM.features(A, ml_h), float(np.polyval(vcal, GM.transient_vertical(A, ml_h))))
            else:
                pr["ml_m"], pr["ml_sd"] = ml_model(GM.features(A, ml_h))
            pr["m"], pr["ml_done"] = float(np.clip(pr["ml_m"], 0.0, 0.6)), True
            st["ml_m"], st["ml_sd"] = pr["ml_m"], pr["ml_sd"]
        if prior is not None and T_GRAB <= t < p_until and env.m_hat != pr["m"]:
            env.set_m_hat(pr["m"])
        if not st["done"] and t >= t_id:
            if oracle:
                st["m"], st["c"] = float(env.m_true), np.asarray(getattr(env, "_true_c", np.zeros(3)), float)
            else:
                sol = ident.solve()
                if sol is not None:
                    m, c, n = sol
                    st["m"], st["rows"] = float(np.clip(m, 0.0, 1.0)), n
                    mg = max(st["m"], 0.05) * G
                    # sideways offset from the roll moment's change across the grasp (a motor imbalance is the same before and
                    # after), with the wind's moment about the centre of mass (observer force x lever) taken out
                    tau_x0 = mon.mean(T_GRAB - 2.0, T_GRAB - 0.1, 0, True)
                    tau_x1 = mon.mean(T_GRAB + 0.4, t_probe_end, 0, True)
                    cy = -(tau_x1 - tau_x0) / mg
                    st["cy_raw"] = cy
                    if yaw_probe and np.isfinite(cy):
                        # yaw the arm: a payload's sideways moment turns with it, a motor imbalance or a body-fixed torque does not
                        ref = (mon.mean(T_GRAB + 0.4, t_probe_end, 0, True), mon.mean(T_GRAB + 0.4, t_probe_end, 1, True))
                        a0, a1 = t_probe_end + RAMP, t_probe_end + RAMP + 0.35
                        meas = np.array([mon.mean(a0, a1, 0, True) - ref[0], mon.mean(a0, a1, 1, True) - ref[1]])
                        th = yaw_probe                    # payload moment (body frame) ~ -m g c_y (cos th, sin th): its change
                        Rh = env.arm_model.T_be(np.array([0.0, -sched.hold_phi, 0.0, 0.0]))[:3, :3]
                        hx = float((Rh @ np.array([c[0], 0.0, c[2]]))[0])           # in-plane offset's forward part (joint fit)
                        meas = meas - mg * hx * np.array([-np.sin(th), np.cos(th) - 1.0])  # its moment turns too: known, removed
                        pred = -mg * cy * np.array([np.cos(th) - 1.0, np.sin(th)])
                        npred = float(pred @ pred)
                        kr = float(meas @ pred / npred) if npred > 1e-6 else np.nan
                        st["yaw_ratio"] = kr              # 1: the moment is the payload's; 0: it is body-fixed (not the payload)
                        if np.isfinite(kr) and kr < YAW_KEEP:  # the moment did not turn with the arm: not the payload's
                            cy = 0.0
                    st["cy"] = cy
                    c = np.array([c[0], cy if np.isfinite(cy) else 0.0, c[2]])
                    st["c"] = c
            st["done"], st["t_id"] = True, t
            if st["m"] is not None:
                env.set_m_hat(env.m_hat)                # applies the identified mass and model now
            if wrist:
                sched.move(3, t, wrist)
        return orig_ps(*a, **k)
    env.physics_step = physics_step
    env._handling = dict(state=st, ident=ident, monitor=mon, sched=sched)
    return env
# Cups_Y1106
