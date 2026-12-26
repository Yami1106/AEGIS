"""
Parcel with unknown internal dynamics: a constrained moving internal mass (Direction 1, Plots/benchmark/rl_direction_review.md).

Model (no fluid dynamics, no grasp contacts). The parcel is a rigid shell held at the gripper plus a lumped internal mass that slides
inside it on two axes (gripper frame x: in the arm's plane, y: sideways), centred by a spring and damped, and stopped by the box walls
(joint limits, +-TRAVEL). Per mission, from the flight seed: moving fraction of the parcel's mass, natural frequency and damping ratio
(uniform in the ranges below). The total parcel mass is the mission's load (shell = load - moving mass), so the robot weighs the same
parcel as before. Added through a variant of the robot model (`am_internal.xml`, generated from the unchanged robot file with one extra
body under the hand); the controller's own model has the extra body with negligible mass, and its state is never given to any
controller: it is logged for scoring only.

Carrying options (pert "internal": dict):
  level     keep the box level (wrist = -(shoulder + elbow) on the arm reference) after the grasp; otherwise V4's pose (box tilted with
            the arm, the contents rest against a wall)
  shaper    (Hz) zero-vibration-derivative input shaping of the path reference at this frequency (conventional; robust ZVD)
  comp      model-based compensation: dict(est=path to estimator .npz | "oracle", kp, kd): tilt the box with the wrist against the
            estimated in-plane motion, and move it sideways with the arm yaw against the sideways motion (active damping)
Scores (hidden state, analysis only): wall impacts (arrival at a wall faster than V_IMPACT), RMS displacement.
"""
from pathlib import Path

import numpy as np

import extra_reach as ER

HERE = Path(__file__).resolve().parent
BASE_XML = HERE.parent / "aerial_manipulator_custom_legs.xml"
VARIANT_XML = HERE / "am_internal.xml"
TRAVEL = 0.03                 # m, wall at +-3 cm
FRAC = (0.3, 0.6)             # moving share of the parcel mass
FREQ = (1.5, 4.0)             # Hz, natural frequency of the internal mode
ZETA = (0.03, 0.2)            # damping ratio of the internal mode
V_IMPACT = 0.2                # m/s, a wall arrival faster than this counts as an impact (fixed before any flight)
G = 9.81


def model_path():
    """The robot file with one extra body (the parcel's moving contents) under the hand."""
    x = BASE_XML.read_text(encoding="utf-8")
    anchor = '<site name="ee" pos="0 0 -0.064"/>'
    assert anchor in x
    body = (f'<body name="contents" pos="0 0 -0.045">'
            f'<joint name="cx" type="slide" axis="1 0 0" limited="true" range="{-TRAVEL} {TRAVEL}" damping="0.02" armature="0.0001"/>'
            f'<joint name="cy" type="slide" axis="0 1 0" limited="true" range="{-TRAVEL} {TRAVEL}" damping="0.02" armature="0.0001"/>'
            '<geom name="contents_g" type="sphere" size="0.01" mass="0.0001" contype="0" conaffinity="0" rgba="0.2 0.6 1 1"/>'
            '</body>')
    txt = x.replace(anchor, anchor + body)
    if not VARIANT_XML.exists() or VARIANT_XML.read_text(encoding="utf-8") != txt:
        VARIANT_XML.write_text(txt, encoding="utf-8")
    return VARIANT_XML


def draw(seed):
    r = np.random.default_rng(int(seed) + 7_700_000)
    return dict(frac=float(r.uniform(*FRAC)), f=float(r.uniform(*FREQ)), zeta=float(r.uniform(*ZETA)))


def zvd(f, zeta=0.1):
    """Robust zero-vibration-derivative shaper: impulse amplitudes and times for a mode at f Hz."""
    K = np.exp(-zeta * np.pi / np.sqrt(1 - zeta ** 2))
    Td = 1.0 / (f * np.sqrt(1 - zeta ** 2))
    A = np.array([1.0, 2 * K, K ** 2]) / (1 + K) ** 2
    return A, np.array([0.0, Td / 2, Td])


class Level:
    """Arm reference wrapper: after the grasp, the wrist keeps the box level (hand pitch = shoulder + elbow + wrist = 0), plus offsets."""

    def __init__(self, env, inner, level):
        self.env, self.inner, self.level = env, inner, level
        self.off = np.zeros(4)                             # extra joint offsets (compensation / policy)
        self.offd = np.zeros(4)

    def __call__(self, t):
        q, qd, qdd = self.inner(t)
        q, qd, qdd = q.copy(), qd.copy(), qdd.copy()
        if self.level and t >= ER.T_GRAB - 1.0:            # the gripper is levelled in the second before it closes on the parcel
            u = min(1.0, (t - ER.T_GRAB + 1.0) / 0.5)
            w = 0.5 * (1 - np.cos(np.pi * u))              # smooth blend over 0.5 s (velocity term below is the frozen-weight part)
            q[3] = (1 - w) * q[3] + w * (-(q[1] + q[2]))
            qd[3] = (1 - w) * qd[3] + w * (-(qd[1] + qd[2]))
            qdd[3] = (1 - w) * qdd[3] + w * (-(qdd[1] + qdd[2]))
        return q + self.off, qd + self.offd, qdd

    def set_goal(self, phi):
        self.inner.set_goal(phi)

    def __getattr__(self, k):
        if k in ("env", "inner", "level", "off", "offd"):
            raise AttributeError(k)
        return getattr(self.inner, k)


def attach(env, seed, level=True, shaper=None, comp=None, params=None, zeta_range=None, center_at_grasp=True):
    import mujoco
    p = dict(draw(seed), **(params or {}))
    if zeta_range is not None:                             # sensitivity: same mission, damping ratio remapped into zeta_range
        u = (p["zeta"] - ZETA[0]) / (ZETA[1] - ZETA[0])
        p["zeta"] = float(zeta_range[0] + u * (zeta_range[1] - zeta_range[0]))
    m = env.model
    b = m.body("contents").id
    jx, jy = m.joint("cx").id, m.joint("cy").id
    dx, dy = m.jnt_dofadr[jx], m.jnt_dofadr[jy]
    qx, qy = m.jnt_qposadr[jx], m.jnt_qposadr[jy]
    load = float(env.schedule[-1][1])
    mi = p["frac"] * load
    k = mi * (2 * np.pi * p["f"]) ** 2
    c = 2 * p["zeta"] * np.sqrt(k * mi)
    env.schedule = [(t, (mass - mi if t >= ER.T_GRAB - 1e-9 and mass > 0 else mass)) for t, mass in env.schedule]
    st = dict(on=False, log=[], p=dict(p, m_int=mi, k=k, c=c), impacts=0, impact_v=[], prev=np.zeros(2))
    env.arm_motion = Level(env, env.arm_motion, level)
    if shaper:
        _shape(env, float(shaper))
    est = None
    if comp is not None and comp.get("est") not in (None, "oracle"):
        est = Estimator(comp["est"])
    feats = Features(env)
    orig = env.physics_step

    def physics_step(*a, **kw):
        t = env.data.time
        if not st["on"] and t >= ER.T_GRAB:
            m.body_mass[b] = mi
            m.body_inertia[b] = np.full(3, 0.4 * mi * 0.01 ** 2)
            m.jnt_stiffness[jx] = m.jnt_stiffness[jy] = k
            m.dof_damping[dx] = m.dof_damping[dy] = c
            if center_at_grasp:                            # picked up with the contents at rest in the centre (before the grasp the
                d0 = env.data                              # massless placeholder can drift to a wall); False reproduces the first,
                d0.qpos[qx] = d0.qpos[qy] = 0.0            # invalid run (archived only, internal_bug_archive)
                d0.qvel[dx] = d0.qvel[dy] = 0.0
            mujoco.mj_setConst(m, mujoco.MjData(m))       # (on a scratch copy: it resets the state it is given)
            st["on"] = True
        out = orig(*a, **kw)
        d = env.data
        x = np.array([d.qpos[qx], d.qpos[qy]])
        v = np.array([d.qvel[dx], d.qvel[dy]])
        if st["on"]:
            at = np.abs(x) >= TRAVEL - 5e-4
            arrive = at & (np.abs(st["prev"]) < TRAVEL - 5e-4)
            for i in np.nonzero(arrive)[0]:
                st["impact_v"].append(float(abs(v[i])))
                st["impacts"] += int(abs(v[i]) > V_IMPACT)
        st["prev"] = x
        if env.stats["n"] % 5 == 0:                        # 100 Hz
            f = feats.update()
            if st["on"]:
                st["log"].append([t, *x, *v, *f[:12]])
            if comp is not None and t >= ER.T_GRAB + 0.6:
                if comp.get("est") == "oracle":
                    xe, ve = x, v
                else:
                    xe, ve = est(feats.window())
                kp, kd = float(comp.get("kp", 0.0)), float(comp.get("kd", 1.0))
                # wrist tilt th: the contents feel g sin(th) along x -> active damping/centring; arm yaw moves the box sideways
                tilt = np.clip(-(kp * xe[0] + kd * ve[0]) / G, -0.35, 0.35)
                # sideways: no roll joint, so move the box: box velocity ~ kd * y (box acceleration ~ kd * y'), i.e. the yaw offset is a
                # leaky integral of the sideways displacement (0.2 m: horizontal reach of the gripper; 1 s leak)
                st["yaw"] = float(np.clip(st.get("yaw", 0.0) + 0.01 * (kd * xe[1] / 0.2 - st.get("yaw", 0.0) / 1.0), -0.35, 0.35))
                env.arm_motion.off = np.array([st["yaw"], 0.0, 0.0, tilt])
        return out
    env.physics_step = physics_step
    env._internal = st
    return env


def _shape(env, f):
    """ZVD input shaping of the path reference (position, velocity, acceleration are the weighted sums of delayed references)."""
    import load_env as LE
    import real_sim as RS
    orig = LE.path_reference
    A, T = zvd(f)

    def ref(name, t):
        xs, vs, as_ = 0.0, 0.0, 0.0
        for a, ti in zip(A, T):
            x, v, acc = orig(name, max(t - ti, 0.0))
            xs, vs, as_ = xs + a * x, vs + a * v, as_ + a * acc
        return xs, vs, as_
    RS.path_reference = LE.path_reference = ref


class Features:
    """Onboard signals at 100 Hz (no hidden state): arm encoder error to the reference (4), encoder speeds (4), gyro (3), gripper
    acceleration (1). Kept as a 0.2 s window for the estimator / policy."""
    N = 20

    def __init__(self, env):
        self.env, self.buf = env, []

    def update(self):
        e = self.env
        s = e._estimated()
        if s is None:
            f = np.zeros(12)
        else:
            q_d, _, _ = e.arm_reference(e.data.time)
            g = getattr(e, "grip", None)
            f = np.concatenate([s["q"] - q_d, s["qd"], s["w"], [g[-1] / G if g else 0.0]])
        self.buf.append(f)
        if len(self.buf) > self.N:
            self.buf.pop(0)
        return f

    def window(self):
        b = self.buf if len(self.buf) == self.N else [self.buf[0]] * (self.N - len(self.buf)) + self.buf
        return np.concatenate(b)


class Estimator:
    """Linear (ridge) estimator of the contents' displacement and velocity from the 0.2 s feature window; fitted offline on
    training-seed flights (internal_feasibility.py fit), evaluated on development seeds."""

    def __init__(self, path):
        z = np.load(path)
        self.W, self.mu, self.sd = z["W"], z["mu"], z["sd"]

    def __call__(self, w):
        y = ((w - self.mu) / self.sd) @ self.W[:-1] + self.W[-1]
        return y[:2], y[2:4]
# Cups_Y1106
