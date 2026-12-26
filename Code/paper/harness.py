"""
One evaluation harness for the paper: every flight of every experiment goes through fly() here.

  * A flight always runs to 20 s. It stops early only if the robot touches the floor (or the simulation blows up), so ANY failure rule
    (tilt, distance from the path, floor, parcel slip) is applied afterwards by score.py on the same logs.
  * Methods (METHODS): ours, the four damped baselines (Neural-Fly, L1, INDI, PID-I), hybrids, the factorial ablation, NMPC + DOB.
    Each method's tunable settings are a dict; defaults = the settings frozen so far (Plots/neural_fly_settings.json, armature_settings.json).
  * Perturbations (PERTURB): wind model, drag, sensor noise, control latency, servo armature, robot mass error, rotor thrust limit,
    applied without editing the simulator: wrappers on the flight's wind generator, on real_sim's mj_step, and on the controller.
  * Logs at 100 Hz: time, centre of mass, path point, tilt, busiest rotor (fraction of its limit), gripper acceleration, true wind speed,
    measured load. Saved as one .npz per flight under ../Capstone_local_files/paper/<experiment>/.
"""

import json
import os
import sys
from collections import deque
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import armature_damping as AD  # noqa: E402
import extra_wind_aware as WA  # noqa: E402
import neural_fly as N  # noqa: E402
import load_env as LE  # noqa: E402
import real_sim as RS  # noqa: E402
from analytic_load import Sensors, SpeedKF  # noqa: E402
from calib_compare import PLOTS, ROOT  # noqa: E402
from extra_reach import LOADS, T_GRAB, TRAJS  # noqa: E402

OUT = ROOT.parent / "Capstone_local_files" / "paper"
CONFIG = HERE / "config.json"
DURATION, EVERY = 20.0, 5                 # s; log every 5 physics steps (100 Hz)
G = 9.81

# ------------------------------------------------------------------ module globals a method may set (restored before every flight)
_GLOBALS = {(WA, "K_OBS"): WA.K_OBS, (WA, "WN_GUST"): WA.WN_GUST, (WA, "GUST_FULL"): WA.GUST_FULL, (AD, "PIDI_A_MAX"): AD.PIDI_A_MAX,
            (N, "LAM"): N.LAM, (N, "R_NOISE"): N.R_NOISE, (RS, "F_ROTOR_MAX"): RS.F_ROTOR_MAX,
            (RS, "path_reference"): RS.path_reference, (LE, "path_reference"): LE.path_reference}


def _restore_globals():
    for (mod, name), v in _GLOBALS.items():
        setattr(mod, name, v)


def load_config():
    return json.loads(CONFIG.read_text())


# ------------------------------------------------------------------ methods
_PHI = None


def _phi(steady=False):
    """Neural-Fly's learned model: trained on gusts (neural_fly.py) or on steady wind (nf_steady.py)."""
    global _PHI
    if _PHI is None:
        _PHI = {}
    if steady not in _PHI:
        path = ROOT.parent / "Capstone_local_files" / "neural_fly_steady" / "neural_fly_steady_model.npz" if steady else N.MODEL
        _PHI[steady] = N.Phi(path)
    return _PHI[steady]


def _ours(traj, load, seed, wind, p, ff=True, gust=True, damp="weighed", obs_mass=True):
    """Ours and its ablations. damp: 'weighed' (sized by the measured parcel), 'fixed' (always sized for 0.5 kg), 'none'."""
    WA.K_OBS, WA.WN_GUST, WA.GUST_FULL = p["k_obs"], p["wn_gust"], p["gust_full"]
    S = {"zeta": p["zeta"]}
    variant = {"weighed": "damp", "fixed": "damp_m05", "none": "wind"}[damp]
    env = AD.make_env(variant, traj, load, seed, wind, S)
    if damp == "none":
        env.zeta = None
    env.use_ff, env.use_gust = ff, gust
    if not gust:
        env.gains = True                                   # payload-aware tilt (rule 3) without the gust stiffening
    if not obs_mass:
        env.wmode = "obs_nomass"                           # the observer uses the robot's mass without the load
    return env


def _baseline(kind, steady=False):
    def build(traj, load, seed, wind, p, gust=False):
        S = {"zeta": p.get("zeta", 1.0), "l1_a": p.get("a", 5.0), "l1_wc": p.get("wc", 25.0), "indi_fc": p.get("fc", 3.0),
             "pidi_ki": p.get("ki", 0.5), "nf_q": p.get("q", 100.0), "nf_ks": p.get("ks", 0.0)}
        if kind == "pidi":
            AD.PIDI_A_MAX = p.get("a_max", 5.0)
        if kind == "nf":
            N.LAM, N.R_NOISE = p.get("lam", 0.01), p.get("r", 1.0)
        env = N.make_env(kind, traj, load, seed, wind, S, _phi(steady) if kind == "nf" else None)
        if gust:                                           # hybrid: our gust-aware tilt stiffening (our tuned settings) on top of the baseline
            WA.K_OBS, WA.WN_GUST, WA.GUST_FULL = p["k_obs"], p["wn_gust"], p["gust_full"]
            env.use_gust, env.gains = True, False             # the gust level comes from our wind observer, which runs in every mode
        return env
    return build


def _nmpc(traj, load, seed, wind, p):
    from nmpc_dob import make_env as nmpc_env
    return nmpc_env(traj, load, seed, wind, p)


METHODS = {
    "ours": lambda *a: _ours(*a),
    "nf": _baseline("nf"), "nf_steady": _baseline("nf", steady=True), "l1": _baseline("l1"), "indi": _baseline("indi"), "pidi": _baseline("pidi"),
    "nmpc": _nmpc,
    # hybrids: a baseline + our gust stiffening (needs our wind observer running for the gust level)
    "l1_gust": lambda tr, l, s, w, p: _baseline("l1")(tr, l, s, w, p, gust=True),
    "indi_gust": lambda tr, l, s, w, p: _baseline("indi")(tr, l, s, w, p, gust=True),
}
# factorial ablation of ours: ff (wind feed-forward) x gust (stiffening) x damp (none / fixed / weighed) x obs_mass (observer uses the measured mass)
for ff in (0, 1):
    for gu in (0, 1):
        for dm in ("none", "fixed", "weighed"):
            for om in (0, 1):
                METHODS[f"abl_ff{ff}_g{gu}_{dm}_m{om}"] = (lambda ff_, gu_, dm_, om_: lambda tr, l, s, w, p: _ours(tr, l, s, w, p, bool(ff_), bool(gu_), dm_, bool(om_)))(ff, gu, dm, om)


def method_params(method, cfg, override=None):
    base = method.split("_")[0] if not method.startswith("abl_") else "ours"    # nf_steady -> nf settings
    if method.endswith("_gust"):
        base = method.split("_")[0]
    p = dict(cfg["settings"][base])
    if method.endswith("_gust"):                           # hybrids take our gust-stiffening settings
        p.update({k: cfg["settings"]["ours"][k] for k in ("k_obs", "wn_gust", "gust_full")})
    p.update(override or {})
    return p


# ------------------------------------------------------------------ perturbations
class _WindRNG:
    """The flight's wind generator (Gusts) with a steady mean wind added: the gust process then settles around `mean` (m/s)."""

    def __init__(self, rng, mean, a):
        self.rng, self.a = rng, a
        self.mu = np.asarray(mean, float) * (1 - a) / (np.array([1.0, 1.0, 0.3]) * np.sqrt(1 - a ** 2))

    def normal(self, *a, size=None, **kw):
        x = self.rng.normal(*a, size=size, **kw)
        return x + self.mu if size == 3 else x

    def __getattr__(self, name):
        if name in ("rng", "a", "mu"):
            raise AttributeError(name)
        return getattr(self.rng, name)


class _MjProxy:
    """real_sim's view of mujoco: the same module, except that mj_step first scales the aerodynamic force (drag perturbation)."""

    def __init__(self, real):
        self._real, self.drag_scale, self.drone = real, 1.0, None

    def mj_step(self, m, d):
        if self.drag_scale != 1.0 and self.drone is not None:
            d.xfrc_applied[self.drone, :3] *= self.drag_scale
        return self._real.mj_step(m, d)

    def __getattr__(self, name):
        return getattr(self._real, name)


if not isinstance(RS.mujoco, _MjProxy):
    RS.mujoco = _MjProxy(RS.mujoco)


def _rot(phi):
    """Rotation matrix of the rotation vector phi (Rodrigues)."""
    a = float(np.linalg.norm(phi))
    if a < 1e-12:
        return np.eye(3)
    k = phi / a
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def _latency(env, steps, predict=0, sense=0):
    """Rotor commands (thrust, moments) reach the motors `steps` physics steps late; the servos are not delayed.
    predict > 0: delay compensation (a predictor, added after the validation study) for an assumed delay of `predict` steps. The
    attitude and body rate handed to the controller are the estimated ones propagated through the controller's own last
    `predict` commands (rigid body, J dw/dt = M - w x J w): if the assumed delay is right, those are exactly the commands still on
    their way to the rotors, and the result is the attitude the drone will have when this command arrives. The predictor knows
    only what it sent, not the true delay. The wind observer keeps
    the current state, so its momentum balance still matches the thrust the rotors are producing now.
    sense > 0: also propagate through the last `sense` commands already applied, which the state estimate (itself ~10 ms old,
    calibrated_load's est_buffer) has not seen yet."""
    orig, q, hist, sent = env.controller, deque(), deque(maxlen=max(sense, 1)), deque(maxlen=max(predict, 1))
    if (predict or sense) and hasattr(env, "_observe"):
        obs = env._observe

        def observe(v, R):
            now = getattr(env, "_obs_now", None)
            obs(*(now if now is not None else (v, R)))
        env._observe = observe

    def controller(st, t):
        if (predict or sense) and st is not None and (len(sent) or len(hist)):
            J = getattr(env.ctrl, "J", None)
            if J is not None and np.ndim(J) == 2:
                env._obs_now = (env._nominal_at(st)[1], st["R"]) if hasattr(env, "_observe") else None
                R, w = st["R"].copy(), np.array(st["w"], float)
                Ji = np.linalg.inv(J)
                seq = (list(hist) if sense else []) + (list(sent) if predict else [])
                for _, M in seq:
                    w = w + env.dt * Ji @ (M - np.cross(w, J @ w))
                    R = R @ _rot(w * env.dt)
                st = dict(st, R=R, w=w)
        f, M, tau, x_d = orig(st, t)
        q.append((f, np.array(M, float)))
        sent.append(q[-1])
        f_d, M_d = q.popleft() if len(q) > steps else q[0]      # until the line fills, hold the first command
        hist.append((f_d, M_d))
        return f_d, M_d, tau, x_d
    env.controller = controller


def _yaw_integral(env, ti):
    """Heading integral action (added after the validation study): the shared attitude controller holds heading with a PD law only,
    so a steady yaw moment (in steady wind) leaves a heading error that grows with the wind (-57 deg at 5 m/s, then the drone turns
    round after the pick-up). Adds M_z -= (k_R,yaw / ti) * integral of the heading error, with anti-windup (|integral| <= 0.5 rad s)."""
    orig, acc = env.controller, [0.0]

    def controller(st, t):
        f, M, tau, x_d = orig(st, t)
        kR = getattr(env.ctrl, "k_R", None)
        if st is not None and kR is not None:
            R = st["R"]
            psi_cmd = getattr(env, "_psi_cmd", 0.0)            # the commanded heading (0 unless the wind-aware heading is on)
            e = float(np.angle(np.exp(1j * (np.arctan2(R[1, 0], R[0, 0]) - psi_cmd))))
            acc[0] = float(np.clip(acc[0] + e * env.dt, -0.5, 0.5))
            M = np.array(M, float)
            M[2] -= float(np.ravel(kR)[-1] if np.ndim(kR) == 1 else np.diag(kR)[2]) / ti * acc[0]
        return f, M, tau, x_d
    env.controller = controller


import quadrotor_sim as _QS  # noqa: E402
_se3_compute = _QS.SE3Controller.compute


def _se3_record(self, x, v, R, Om, xd, vd, xdd, b1d, *a, **k):
    """Unchanged geometric controller; also records the tilt error (roll and pitch part of e_R, body frame) for _att_integral."""
    out = _se3_compute(self, x, v, R, Om, xd, vd, xdd, b1d, *a, **k)
    R = np.asarray(R, float)
    A = -self.k_x * (np.asarray(x, float) - xd) - self.k_v * (np.asarray(v, float) - vd) + self.m * self.g * self.e3 + self.m * np.asarray(xdd, float)
    n = float(np.linalg.norm(A))
    if n > 1e-6:
        self._tilt_err = R.T @ np.cross(A / n, R[:, 2])
    return out


_QS.SE3Controller.compute = _se3_record


def _att_integral(env, ti, i_max=0.5, e_max=0.35):
    """Roll/pitch integral action (Addendum F, added after the general benchmark). Every motor has a random gain error (real_sim.py),
    so the rotors produce a steady roll/pitch moment that the PD attitude law balances only with a steady tilt error (4-13 deg),
    which the position loop sees as a 15-45 cm offset. Adds M_xy -= (k_R / ti) * integral of the tilt error (body frame), the same
    form as the heading integral. Anti-windup: |integral| <= i_max rad s per axis, no integration while the tilt error exceeds e_max
    rad (fast manoeuvres). It estimates a moment, so it does not overlap the momentum observer, which estimates a force."""
    orig, acc = env.controller, np.zeros(2)

    def controller(st, t):
        f, M, tau, x_d = orig(st, t)
        e = getattr(env.ctrl, "_tilt_err", None)
        kR = getattr(env.ctrl, "k_R", None)
        if st is not None and e is not None and kR is not None:
            if float(np.hypot(e[0], e[1])) < e_max:
                acc[:] = np.clip(acc + np.asarray(e[:2], float) * env.dt, -i_max, i_max)
            k = np.asarray(kR, float)
            kxy = np.diag(k)[:2] if k.ndim == 2 else (k[:2] if k.ndim == 1 else np.array([float(k)] * 2))
            M = np.array(M, float)
            M[:2] -= kxy / ti * acc
            env._att_int = acc.copy()
        return f, M, tau, x_d
    env.controller = controller


def _torque_observer(env, k, lim=0.5):
    """Torque disturbance observer (Addendum H): the angular-momentum counterpart of the wind (force) observer. With L = J_c w + R^T H_arm
    (composite inertia about the centre of mass and the arm's planned momentum, the same terms as the arm feed-forward),
        tau_hat = k ( L - L0 - integral( M_applied - w x L + tau_hat ) dt ),   M_cmd = M - tau_hat,
    where M_applied is the moment about the centre of mass of the rotor thrusts the controller believes it applies (nominal mix, minus
    the thrust offset). It catches what the moment model misses: the motor gain mismatch, a parcel's offset weight not yet in the
    model, external torques. |tau_hat| <= lim N m (roll, pitch), 0.3 lim (yaw)."""
    orig, st8 = env.controller, dict(I=None, L0=None, tau=np.zeros(3))
    cap = lim * np.array([1.0, 1.0, 0.3])

    def controller(st, t):
        f, M, tau, x_d = orig(st, t)
        Jp, H = getattr(env, "J_prev", None), getattr(env, "H_prev", None)
        if st is None or Jp is None or H is None:
            return f, M, tau, x_d
        R, w = st["R"], np.asarray(st["w"], float)
        r_c = R.T @ (env.nd.subtree_com[env.drone] - env.nd.xpos[env.drone])
        L = Jp @ w + R.T @ H
        TM = RS.MIX @ np.asarray(env.f_hat_rotor, float)
        M_app = TM[1:4] - np.cross(r_c, np.array([0.0, 0.0, TM[0]]))
        if st8["I"] is None:
            st8["I"], st8["L0"] = np.zeros(3), L.copy()
        st8["I"] += (M_app - np.cross(w, L) + st8["tau"]) * env.dt
        st8["tau"] = np.clip(k * (L - st8["L0"] - st8["I"]), -cap, cap)
        env._tau_hat = st8["tau"].copy()
        return f, np.asarray(M, float) - st8["tau"], tau, x_d
    env.controller = controller


def arm_mode_freq(env):
    """Predicted lowest natural frequency (rad/s) of the arm (shoulder, elbow, wrist servos, stiffness ARM_KP) from the controller's own
    model: the mass matrix env.M_full of the nominal model at the estimated state with the measured load (no simulator truth).
    Returns (fixed-base, floating-base) values: eigenvalues of Maa^-1 K, and of (Maa - Mab Mbb^-1 Mba)^-1 K (the drone body free)."""
    M = getattr(env, "M_full", None)
    if M is None:
        return np.nan, np.nan
    a, b = np.asarray(env.dofs[1:4]), np.arange(6)
    K = np.diag(np.asarray(type(env).ARM_KP, float)[1:4])
    Maa, Mab, Mbb = M[np.ix_(a, a)], M[np.ix_(a, b)], M[np.ix_(b, b)]
    out = []
    for I in (Maa, Maa - Mab @ np.linalg.solve(Mbb, Mab.T)):
        ev = np.linalg.eigvals(np.linalg.solve(I, K)).real
        out.append(float(np.sqrt(max(ev.min(), 1e-9))))
    return tuple(out)


def _torque_observer_sched(env, k_free, c, tau_k=0.5, lim=0.5, model="float"):
    """Payload-aware torque disturbance observer (V5 candidate). The Addendum H observer, with its bandwidth scheduled:
        k_target = min(k_free, c * omega_arm),   omega_arm = predicted lowest arm natural frequency (arm_mode_freq, `model`),
    so that the observer rejects persistent torques but stays below the arm/payload mode, which falls as the measured load grows.
    k follows k_target through a first-order filter (time constant tau_k s), so the change between free flight and carrying is
    smooth, and a change of k is bumpless (the momentum integral is shifted so tau_hat is continuous). Uses only estimated
    quantities (estimated state, the controller's model with the measured load, the controller's own rotor commands)."""
    orig, st8 = env.controller, dict(I=None, L0=None, tau=np.zeros(3), k=None)
    cap = lim * np.array([1.0, 1.0, 0.3])

    def controller(st, t):
        f, M, tau, x_d = orig(st, t)
        Jp, H = getattr(env, "J_prev", None), getattr(env, "H_prev", None)
        if st is None or Jp is None or H is None:
            return f, M, tau, x_d
        wf, wfl = arm_mode_freq(env)
        w_arm = wfl if model == "float" else wf
        k_t = min(float(k_free), float(c) * w_arm) if np.isfinite(w_arm) else float(k_free)
        k_old = st8["k"]
        st8["k"] = k_t if k_old is None else k_old + min(env.dt / tau_k, 1.0) * (k_t - k_old)
        R, w = st["R"], np.asarray(st["w"], float)
        r_c = R.T @ (env.nd.subtree_com[env.drone] - env.nd.xpos[env.drone])
        L = Jp @ w + R.T @ H
        TM = RS.MIX @ np.asarray(env.f_hat_rotor, float)
        M_app = TM[1:4] - np.cross(r_c, np.array([0.0, 0.0, TM[0]]))
        if st8["I"] is None:
            st8["I"], st8["L0"] = np.zeros(3), L.copy()
        elif k_old is not None and st8["k"] != k_old:          # bumpless: keep tau_hat continuous across the gain change
            st8["I"] = L - st8["L0"] - st8["tau"] / st8["k"]
        st8["I"] += (M_app - np.cross(w, L) + st8["tau"]) * env.dt
        st8["tau"] = np.clip(st8["k"] * (L - st8["L0"] - st8["I"]), -cap, cap)
        env._tau_hat, env._tdo_k, env._omega_arm = st8["tau"].copy(), st8["k"], (wf, wfl)
        return f, np.asarray(M, float) - st8["tau"], tau, x_d
    env.controller = controller


def _torque_dist(env, flight_seed, const=0.0, amp=0.0, freq=(0.5, 3.0), t_on=1.0):
    """External torque disturbance on the drone body (V5 development battery), drawn per flight from rng(flight_seed + 777):
    a persistent part of magnitude `const` N m about a random roll/pitch axis, plus an oscillating part amp * sin(2 pi f t) about
    another random roll/pitch axis, f uniform in `freq` Hz; from t_on s."""
    r = np.random.default_rng(flight_seed + 777)
    a1, a2 = r.uniform(0, 2 * np.pi, 2)
    f = float(r.uniform(*freq))
    c_vec = float(const) * np.array([np.cos(a1), np.sin(a1), 0.0])
    o_vec = float(amp) * np.array([np.cos(a2), np.sin(a2), 0.0])
    env._torque_dist = dict(const=c_vec.tolist(), amp=o_vec.tolist(), f=f)
    orig = env.physics_step

    def physics_step(*a, **k):
        d = env.data
        tb = c_vec + o_vec * np.sin(2 * np.pi * f * (d.time - t_on)) if d.time >= t_on else np.zeros(3)
        d.xfrc_applied[env.drone, 3:] = d.xmat[env.drone].reshape(3, 3) @ tb
        return orig(*a, **k)
    env.physics_step = physics_step


def _arm_zeta(env, zeta):
    """Diagnostic only (natural-frequency validation): the inertia-scaled arm damping with another damping ratio."""
    env.zeta = float(zeta)


def _diag_log(env, every=2):
    """Diagnostic log at every `every`-th control step (frequency validation and observer checks; analysis only, never fed back):
    t, true arm joint angles q1-q4, arm reference q_d1-q_d4, true body rates (3), predicted arm frequency fixed / floating base,
    observer gain and torque estimate (3), measured load."""
    orig, rec, n = env.controller, [], [0]
    env._diag = rec

    def controller(st, t):
        out = orig(st, t)
        n[0] += 1
        if n[0] % every == 0:
            d = env.data
            try:
                qd_ref = np.asarray(env.arm_reference(t)[0], float)
            except Exception:
                qd_ref = np.full(4, np.nan)
            om = getattr(env, "_omega_arm", None) or arm_mode_freq(env)
            th = getattr(env, "_tau_hat", np.full(3, np.nan))
            w = d.qvel[3:6]
            rec.append([t, *d.qpos[env.qadr], *qd_ref, *w, om[0], om[1], float(getattr(env, "_tdo_k", np.nan)), *th, float(env.m_hat)])
        return out
    env.controller = controller


def _reach_mass(env, m_fix, until=None):
    """Mass-integration ablation: wherever the payload-aware reach would set the arm goal phi_max(m_hat), use phi_max(m_fix) instead
    (until `until` s if given, e.g. V4's weighing at 5.6 s; then the measured mass again); every other use of the mass is unchanged."""
    import extra_reach as ER
    am = env.arm_motion
    orig = am.set_goal

    def set_goal(phi):
        if (until is None or env.data.time < until) and abs(float(phi) - float(ER.phi_max(env.m_hat))) < 1e-9:
            phi = ER.phi_max(m_fix)
        return orig(phi)
    am.set_goal = set_goal


def _damp_mfix(env, m_fix, until=None):
    """Mass-integration ablation: the inertia-scaled arm damping sized for a fixed load (ArmDampEnv.m_fix) until `until` s (always
    if None), then for the measured load again."""
    env.m_fix = float(m_fix)
    if until is not None:
        orig = env.controller

        def controller(st, t):
            if t >= until:
                env.m_fix = None
            return orig(st, t)
        env.controller = controller


def _payload_com(env, c):
    """Off-centre parcel (feasibility study for active payload identification): the parcel is a point mass at c = (x, y, z) m in the
    gripper (hand) frame instead of dz along the gripper axis; the hand's mass, centre of mass and (diagonal, parallel-axis) inertia
    change accordingly. The controller is not told the offset."""
    c = np.asarray(c, float)
    env._true_c = c.copy()                                 # truth, read only by the labelled oracle reference (payload_handling)
    mh0, ip00, I00 = env.hand_mass0, env.model.body_ipos[env.hand].copy(), env.model.body_inertia[env.hand].copy()

    def apply_load():
        mL = env.m_true
        M = mh0 + mL
        dh = mL * c / M
        r = c - dh
        m = env.model
        m.body_mass[env.hand] = M
        m.body_ipos[env.hand] = ip00 + dh
        m.body_inertia[env.hand] = I00 + mh0 * (dh @ dh - dh ** 2) + mL * (r @ r - r ** 2)
        m.body_mass[env.drone] = env.drone_mass0
    env._apply_load = apply_load


def _conv_damping(env, zeta, m_ref=0.3):
    """Conventional arm damping (damping factorial): constant servo damping D_j = max(D_j0, 2 zeta sqrt(K_j I_j_ref)) on shoulder, elbow
    and wrist, I_j_ref = the joint inertia from the controller's model at the carrying pose for the design-midpoint load (0.3 kg,
    payload-aware reach pose), computed once before the flight. Same stiffness, armature, limits and floor D_j0 as the inertia-scaled
    (adaptive) damping, which instead recomputes I_j from the current pose and the measured load every control step."""
    import mujoco
    import extra_reach as ER
    nom, cls = env.nom, type(env)
    old = float(nom.body_mass[env.hand])
    nom.body_mass[env.hand] = env.hand_mass0 + m_ref
    d = mujoco.MjData(nom)
    d.qpos[:] = nom.qpos0
    d.qpos[7:11] = [0.0, -ER.phi_max(m_ref), 0.0, 0.0]
    mujoco.mj_forward(nom, d)
    from am_env import full_mass_matrix
    M = full_mass_matrix(nom, d, np.zeros((nom.nv, nom.nv)))
    nom.body_mass[env.hand] = old
    I = np.array([M[i, i] for i in env.dofs])
    KD = cls.ARM_KD.copy()
    KD[1:] = np.maximum(KD[1:], 2 * float(zeta) * np.sqrt(cls.ARM_KP[1:] * I[1:]))
    env.zeta, env.ARM_KD, env._conv_kd = None, KD, KD.copy()


def _smooth_end(env, trajs=("zigzag",), brake=2.0):
    """Dynamically feasible end of path (CoM balancing study): the zigzag path ends at full speed (0.9 m/s -> 0 in one step at 18.53 s).
    Here the path's progress slows with a cosine speed profile over `brake` s, centred on the original stop, so the drone follows the
    same path and stops at the same point, braking smoothly (peak ~0.07 g). Other paths unchanged."""
    import load_env as LE
    orig = LE.path_reference
    stops = {}

    def stop_time(name):
        if name not in stops:
            ts = np.arange(0.0, 40.0, 0.005)
            v = np.array([np.linalg.norm(orig(name, t)[1]) for t in ts])
            mv = np.nonzero(v > 1e-3)[0]
            stops[name] = float(ts[mv[-1]]) if len(mv) else np.inf
        return stops[name]

    def ref(name, t):
        if name not in trajs:
            return orig(name, t)
        t1 = stop_time(name) - brake / 2
        if t <= t1:
            return orig(name, t)
        u = min((t - t1) / brake, 1.0)
        sv = t1 + brake * (u / 2 + np.sin(np.pi * u) / (2 * np.pi))
        sd = 0.5 * (1 + np.cos(np.pi * u))
        sdd = -np.pi / (2 * brake) * np.sin(np.pi * u) if u < 1.0 else 0.0
        x, v, a = orig(name, min(sv, stop_time(name) - 1e-9))
        return x, v * sd, a * sd ** 2 + v * sdd
    RS.path_reference = LE.path_reference = ref


def _path_pause(env, t_stop, t_go, ramp=0.8):
    """Pause the mission path (payload handling feasibility): the reference slows smoothly to a stop from t_stop (cosine speed profile over
    `ramp` s), holds, and sets off again at t_go along the unchanged path. The flight is extended by the time lost (t_go - t_stop), so a
    paused flight covers the same path. The controller is unchanged; only the time at which it is asked to be where is changed."""
    base = _GLOBALS[(LE, "path_reference")]
    a, b, c, d = t_stop, t_stop + ramp, t_go, t_go + ramp
    pi = np.pi

    def warp(t):
        if t <= a:
            return t, 1.0, 0.0
        if t < b:
            u = (t - a) / ramp
            return a + ramp * (u / 2 + np.sin(pi * u) / (2 * pi)), 0.5 * (1 + np.cos(pi * u)), -0.5 * pi / ramp * np.sin(pi * u)
        if t < c:
            return a + ramp / 2, 0.0, 0.0
        if t < d:
            u = (t - c) / ramp
            return a + ramp / 2 + ramp * (u / 2 - np.sin(pi * u) / (2 * pi)), 0.5 * (1 - np.cos(pi * u)), 0.5 * pi / ramp * np.sin(pi * u)
        return t - (c - a), 1.0, 0.0

    def ref(name, t):
        s_, sd, sdd = warp(t)
        x, v, acc = base(name, s_)
        return x, v * sd, acc * sd ** 2 + v * sdd
    RS.path_reference = LE.path_reference = ref
    env._extra_time = float(t_go - t_stop)


def _ext_torque(env, tau_body, t_on=None):
    """A constant external torque fixed in the drone body (N m), from t_on (default: the grasp) on: the confound that a before/after
    comparison cannot tell from a sideways payload offset (payload_handling feasibility)."""
    tau_body = np.asarray(tau_body, float)
    t_on = T_GRAB if t_on is None else float(t_on)
    orig = env.physics_step

    def physics_step(*a, **k):
        d = env.data
        d.xfrc_applied[env.drone, 3:] = (d.xmat[env.drone].reshape(3, 3) @ tau_body) if d.time >= t_on else 0.0
        return orig(*a, **k)
    env.physics_step = physics_step


def _wd(a):
    return float(np.angle(np.exp(1j * a)))


def _wind_heading(env, tau=1.0, thr=0.06, rate=np.radians(45.0)):
    """Wind-aware heading (added after diagnosing the steady-wind failure). The wind pushes on the drone body while the centre of mass
    sits out toward the arm and parcel, so flying with the arm downwind is an unstable weathervane: a small heading error grows until
    the drone turns round, and the rotors' yaw authority cannot hold it. Here the heading is commanded so that the horizontal offset of
    the centre of mass points INTO the measured mean wind (the stable weathervane: the wind moment then restores the heading).
    Mean wind force: the momentum observer's estimate low-passed with time constant `tau`; engaged when it exceeds `thr` x weight,
    otherwise heading 0 as before; the commanded heading moves at most `rate` rad/s. Needs the observer (env._observe / env.Fh)."""
    orig, cc, st_ = env.controller, env.ctrl.compute, {"F": np.zeros(2), "psi": 0.0}

    def compute(x, v, R, Om, xd, vd, ad, b1d, *a, **k):
        p = st_["psi"]
        return cc(x, v, R, Om, xd, vd, ad, np.array([np.cos(p), np.sin(p), 0.0]), *a, **k)
    env.ctrl.compute = compute

    def controller(st, t):
        Fh = getattr(env, "Fh", None)
        if st is not None and Fh is not None:
            F = st_["F"] = st_["F"] + env.dt / tau * (np.asarray(Fh[:2], float) - st_["F"])
            target = 0.0
            if np.linalg.norm(F) > thr * env.m_total * G:
                R = st["R"]
                com = env._nominal_at(st)[0]
                rw = (com - st["p"])[:2]
                psi = float(np.arctan2(R[1, 0], R[0, 0]))
                alpha = _wd(float(np.arctan2(rw[1], rw[0])) - psi) if np.linalg.norm(rw) > 0.01 else 0.0   # CoM offset, body frame
                target = _wd(float(np.arctan2(-F[1], -F[0])) - alpha)                                       # CoM offset upwind
            step = float(np.clip(_wd(target - st_["psi"]), -rate * env.dt, rate * env.dt))
            st_["psi"] = env._psi_cmd = _wd(st_["psi"] + step)
        return orig(st, t)
    env.controller = controller


def _gust_fold(env, full=0.05):
    """Gust-aware carrying posture (added after diagnosing the delivery failures). After the grasp the payload-aware reach holds the
    parcel out until the centre of mass is 6 cm off centre; in gusts that offset is the lever that spins the drone (the wind acts on the
    body) and swings the parcel. Here the reach goal blends from the payload-aware reach (calm) to the folded pose PHI_MIN (gusty) with
    the gust level: RMS horizontal wind-force estimate / (`full` x weight), clipped to [0, 1]. Before the grasp nothing changes."""
    import extra_reach as ER
    orig = env.physics_step

    def physics_step(*a, **k):
        orig(*a, **k)
        t = env.data.time
        if t >= ER.T_GRAB + ER.T_MEASURE and getattr(env, "arm_motion", None) is not None:
            gust = float(np.clip(np.sqrt(getattr(env, "g2", 0.0)) / (full * env.m_total * G), 0.0, 1.0))
            env.arm_motion.set_goal((1 - gust) * ER.phi_max(env.m_hat) + gust * ER.PHI_MIN)
    env.physics_step = physics_step


def _slow_ff(env, tau):
    """Low-passed wind feed-forward (added after diagnosing the delivery failures; ours only). The factorial ablation showed the wind
    feed-forward adds ~nothing to completion in gusts but costs ~9 points of delivery: it puts the fast-changing gust estimate straight
    into the acceleration command, which jerks the parcel. Here only the slow part of the estimate (first-order low-pass, time constant
    `tau` s) is fed forward; tau = 0 switches the feed-forward off."""
    if not getattr(env, "use_ff", False):
        return
    env.use_ff = False
    cc, lp = env.ctrl.compute, [None]

    def compute(x, v, R, Om, xd, vd, ad, *a, **k):
        if tau > 0:
            F = np.asarray(env.Fh, float)
            lp[0] = F.copy() if lp[0] is None else lp[0] + env.dt / tau * (F - lp[0])
            ad = ad - lp[0] / env.m_total
        return cc(x, v, R, Om, xd, vd, ad, *a, **k)
    env.ctrl.compute = compute


def _mass_handover(env):
    """Clean mass handover in the wind observer (added after diagnosing the delivery failures). Between the grasp and the mass
    estimate's update the observer correctly reads the parcel's weight as an external force; when the estimate then jumps, the
    controller adds that weight as well while the observer still holds it, so the weight is counted twice and the parcel is jerked
    upward. Here, whenever the observer's mass changes by dm, the now-modelled weight dm g is moved out of the estimate at once."""
    if not hasattr(env, "_observe"):
        return
    obs = env._observe

    def observe(v, R):
        m0 = getattr(env, "m_prev", None)
        obs(v, R)
        m1 = getattr(env, "m_prev", None)
        if m0 is not None and m1 is not None and abs(m1 - m0) > 1e-6 and getattr(env, "I", None) is not None:
            dF = (m1 - m0) * G * np.array([0.0, 0.0, 1.0])
            env.Fh = env.Fh + dF
            env.I = env.I - dF / WA.K_OBS
    env._observe = observe


def _acc_cap(env, a_max, guard=None, cmd_tau=0.0, ki=0.0, i_max=0.30 * 9.81, e_max=0.5, task_cap=False):
    """Horizontal acceleration cap (added after diagnosing the delivery failures): the total commanded horizontal acceleration
    (path + feedback + wind feed-forward) is limited to `a_max` m/s^2, so a gust correction cannot hold the parcel above the slip
    limit for long. Takes over the wind feed-forward (raw estimate) so that it is inside the cap.
    guard = (g_on, a_low, hold): slip guard. The cap is `a_max` normally; when the gripper accelerometer (the gripper acceleration,
    updated every 10 ms) exceeds g_on m/s^2, the cap drops to a_low for `hold` seconds.
    cmd_tau (s, after the grasp): first-order smoothing of the capped horizontal command, which sets how fast the drone may change
    its tilt (a jerk limit on the command). env.cmd_tau_now, if set (learned supervisor), overrides it in flight.
    ki (1/s^3, added after the general benchmark, Addendum F): horizontal position integral, a_I = ki * integral of the position error,
    subtracted from the command inside the cap. The simulator's motor gain mismatch leaves a steady tilt error that the PD law cannot
    remove (15-30 cm hover offset). Anti-windup: |a_I| <= i_max, and no integration while the cap is limiting the command or the
    position error exceeds e_max (large transients are left to the feedback and the momentum observer).
    task_cap (Addendum F): the cap protects the parcel, so it applies only while one is carried (after the grasp, mass estimate above
    0.05 kg); otherwise only the robot's own thrust and tilt limits apply."""
    use_ff = getattr(env, "use_ff", False)
    env.use_ff = False
    cc, until, seen, filt, integ = env.ctrl.compute, [-1.0], [0], [None], np.zeros(2)

    def compute(x, v, R, Om, xd, vd, ad, *a, **k):
        c, m = env.ctrl, env.m_total
        a_lim = float(getattr(env, "acc_cap_now", a_max))  # a learned supervisor (rl_absorber.py, mode armcap) may move the cap in flight
        if task_cap and not (env.data.time >= T_GRAB and env.m_hat > 0.05):
            a_lim = 1e9
        if guard is not None:
            g = getattr(env, "grip", None)
            if g is not None and len(g) > seen[0]:
                seen[0] = len(g)
                if g[-1] > guard[0]:
                    until[0] = env.data.time + guard[2]
            if env.data.time < until[0]:
                a_lim = min(a_lim, guard[1])
        if use_ff:
            ad = ad - np.asarray(env.Fh, float) / m
        k_x, k_v = np.ravel(c.k_x)[0] if np.ndim(c.k_x) else c.k_x, np.ravel(c.k_v)[0] if np.ndim(c.k_v) else c.k_v
        pd = (k_x * (np.asarray(x) - xd) + k_v * (np.asarray(v) - vd)) / m      # the controller's own feedback, per unit mass
        tot = ad - pd
        if ki > 0:
            tot = np.array(tot, float); tot[:2] -= ki * integ
            ad = tot + pd
        h = float(np.hypot(tot[0], tot[1]))
        env._acc_demand = h
        if ki > 0:
            e = np.asarray(x, float)[:2] - np.asarray(xd, float)[:2]
            if h <= a_lim and float(np.hypot(*e)) < e_max:
                integ[:] = integ + e * env.dt
                n = ki * float(np.hypot(*integ))
                if n > i_max:
                    integ[:] *= i_max / n
            env._pos_int = ki * integ.copy()
        if h > a_lim:
            tot = tot.copy(); tot[:2] *= a_lim / h
            ad = tot + pd
        tau = float(getattr(env, "cmd_tau_now", cmd_tau))
        if env.data.time > T_GRAB and (tau > 0 or filt[0] is not None):
            if filt[0] is None:
                filt[0] = np.array(tot[:2], float)
            filt[0] = filt[0] + (env.dt / max(tau, env.dt)) * (np.asarray(tot[:2], float) - filt[0])
            tot = np.array(tot, float); tot[:2] = filt[0]
            ad = tot + pd
        ra = getattr(env, "res_acc", None)                 # counterfactual residual (counterfactual.py): (t0, t1, ax, ay) m/s^2 added
        if ra is not None and ra[0] <= env.data.time < ra[1]:  # to the final horizontal command in the window [t0, t1)
            tot = np.array(tot, float); tot[:2] += np.asarray(ra[2:4], float)
            ad = tot + pd
        return cc(x, v, R, Om, xd, vd, ad, *a, **k)
    env.ctrl.compute = compute


def _pickup(env, ramp=0.0, prior=0.0, arm_w=None):
    """Pickup handover (added after the failure analysis: a third of the failed missions are a parcel jolt in the first second after
    the grasp, peaking just after the weight estimate arrives in one step ~0.2 s after the grasp, when the controller suddenly adds the
    parcel's thrust and torque). Controller-side only; the parcel and the physics are unchanged.
      ramp   (s) after the grasp the mass the controller uses follows the estimate through a first-order lag instead of a step
      prior  (kg) from the moment the gripper closes (known to the robot) until the first estimate arrives, the controller assumes
             this mass instead of none
      arm_w  (rad/s) natural frequency of the arm's posture motion (default 8). With a light parcel the arm reaches out 0.6 s after
             the grasp (payload-aware reach); a lower value makes that reach-out slower"""
    orig, st, ps = env.set_m_hat, dict(target=0.0, seen=False), env.physics_step

    def set_m_hat(m):                                  # the estimator (10 Hz) only sets the target after the grasp
        st["target"] = float(m)
        if env.data.time < T_GRAB - 1e-9:
            return orig(m)
        if m > 0.05:
            st["seen"] = True

    def physics_step(*a, **k):                         # the controller's mass moves toward the target every physics step
        if env.data.time >= T_GRAB - 1e-9:
            tgt = st["target"] if (st["seen"] or prior <= 0) else prior
            cur = env.m_hat
            new = tgt if ramp <= 0 else cur + min(env.dt / ramp, 1.0) * (tgt - cur)
            if abs(new - cur) > 1e-6:
                orig(new)
        return ps(*a, **k)
    env.physics_step = physics_step
    env.set_m_hat = set_m_hat
    if arm_w is not None and getattr(env, "arm_motion", None) is not None:
        env.arm_motion.W = float(arm_w)


def _att_stiffness(env, wn_target):
    """Tilt-loop bandwidth after the grasp: the gust schedule moves from the load-softened bandwidth wn_p to `wn_target` (rad/s) as the
    gust level rises; unlike the frozen schedule, a target below wn_p softens the tilt loop in gusts instead of being ignored.
    env.wn_adj (rad/s, learned supervisor) is added on top; the result is clipped to [4, 12] rad/s. Roll and pitch gains are rescaled
    (k_R ~ wn^2, k_Omega ~ wn), so stiffness and damping stay in the controller's own physical relation; yaw is unchanged."""
    cc = env.ctrl.compute

    def compute(*a, **k):
        c = env.ctrl
        if env.data.time > T_GRAB and getattr(env, "ratio0", None) and np.ndim(getattr(c, "J", None)) == 2:
            wn0 = float(env.WN_ATT)
            wn_p = float(np.clip(10.0 * np.sqrt((env.m_total / c.J[1, 1]) / env.ratio0), 5.0, 10.0))
            gust = float(np.clip(np.sqrt(env.g2) / (WA.GUST_FULL * env.m_total * 9.81), 0.0, 1.0))
            wt = wn0 if wn_target is None else wn_p + (wn_target - wn_p) * gust
            wn = float(np.clip(wt + float(getattr(env, "wn_adj", 0.0)), 4.0, 12.0))
            env.wn_now = wn
            s = wn / wn0
            kR, kO = np.array(c.k_R, float).copy(), np.array(c.k_Omega, float).copy()
            kR[:2] *= s * s
            kO[:2] *= s
            c.k_R, c.k_Omega = kR, kO
        return cc(*a, **k)
    env.ctrl.compute = compute


def apply_perturbation(env, pert, flight_seed):
    """pert: dict, e.g. {"wind_tau": 0.5}, {"steady": [4, 0, 0]}, {"drag": 1.5}, {"noise": 2}, {"latency_ms": 20}, {"armature": 0.01},
    {"mass": 1.15}, {"fmax": 8}."""
    if "v4i_pre" in pert:                                 # V4 internal-improvement study (v4i_hooks.py): applied first; default off
        if str(HERE) not in sys.path:
            sys.path.insert(0, str(HERE))
        import v4i_hooks
        v4i_hooks.attach_pre(env, pert["v4i_pre"], flight_seed)
    if "bounded_posture" in pert:                         # V4-P study (v4p_hooks.py): bounded arm posture profile; before "handling" wraps it
        if str(HERE) not in sys.path:
            sys.path.insert(0, str(HERE))
        import v4p_hooks
        v4p_hooks.attach_bounded(env, **pert["bounded_posture"])
    if "parcel_mass" in pert:                             # parcel mass other than the five standard loads (grasp_ml.py datasets)
        env.schedule = [(t, (float(pert["parcel_mass"]) if m > 0 else m)) for t, m in env.schedule]
    RS.mujoco.drag_scale, RS.mujoco.drone = pert.get("drag", 1.0), env.drone
    if "wind_tau" in pert:
        env.wind_a = float(np.exp(-env.dt / pert["wind_tau"]))
    if "steady" in pert:
        env.rrng = _WindRNG(env.rrng, pert["steady"], env.wind_a)
        env.wind_x = np.asarray(pert["steady"], float).copy()
    if "noise" in pert:
        env.sensors = Sensors(pert["noise"], flight_seed + 1)
        env.kf = SpeedKF(pert["noise"], env.dt)
    if "latency_ms" in pert or "sense_ms" in pert:
        ms = lambda k: int(round(pert.get(k, 0) / 1000 / env.dt))
        _latency(env, ms("latency_ms"), ms("predict_ms"), ms("sense_ms"))
    if "armature" in pert:
        for mdl in (env.model, env.nom):
            mdl.dof_armature[env.dofs] = pert["armature"]
    if "mass" in pert:                                     # the real robot is heavier / lighter than the controller's model
        env.drone_mass0 *= pert["mass"]
        env.model.body_inertia[env.drone] *= pert["mass"]
    if "fmax" in pert:
        RS.F_ROTOR_MAX = float(pert["fmax"])
    if pert.get("handover"):
        _mass_handover(env)
    if "acc_cap" in pert or "slip_guard" in pert or "cmd_tau" in pert or "pos_ki" in pert:
        _acc_cap(env, float(pert.get("acc_cap", 1e9)), pert.get("slip_guard"), float(pert.get("cmd_tau", 0.0)),
                 ki=float(pert.get("pos_ki", 0.0)), task_cap=bool(pert.get("cap_task", False)))
    if "pickup" in pert:                                   # pickup handover: dict(ramp=s, prior=kg, arm_w=rad/s)
        _pickup(env, **pert["pickup"])
    if "res_acc" in pert:                                 # counterfactual residual command (needs the acc_cap hook above)
        env.res_acc = tuple(float(v) for v in pert["res_acc"])
    if "att_wn" in pert:                                  # tilt stiffness in gusts (supervisor study); None keeps the frozen schedule
        _att_stiffness(env, None if pert["att_wn"] is None else float(pert["att_wn"]))
    if "ff_tau" in pert:
        _slow_ff(env, float(pert["ff_tau"]))
    if pert.get("gust_fold"):
        _gust_fold(env)
    if pert.get("wind_heading"):
        _wind_heading(env)
    if "yaw_ti" in pert:
        _yaw_integral(env, float(pert["yaw_ti"]))
    if "att_ti" in pert:                                  # roll/pitch integral (Addendum F)
        _att_integral(env, float(pert["att_ti"]))
    if "payload_com" in pert:                             # off-centre parcel, gripper frame (m)
        _payload_com(env, pert["payload_com"])
    if "tdo_k" in pert:                                   # torque disturbance observer (Addendum H)
        _torque_observer(env, float(pert["tdo_k"]))
    if "tds" in pert:                                     # payload-aware torque observer (V5 candidates): dict(k_free, c, tau_k, model)
        _torque_observer_sched(env, **pert["tds"])
    if "torque_dist" in pert:                             # external torque battery: dict(const, amp, freq, t_on)
        _torque_dist(env, flight_seed, **pert["torque_dist"])
    if "arm_zeta" in pert:                                # diagnostic: another arm damping ratio
        _arm_zeta(env, pert["arm_zeta"])
    if pert.get("diag_log"):                              # diagnostic log (analysis only), attached outside the observer
        _diag_log(env)
    if "motor_err" in pert:                               # larger random motor thrust errors (uniform +-motor_err per motor, grasp_ml robustness)
        r = np.random.default_rng(flight_seed + 991)
        env.motor_gain = 1.0 + r.uniform(-1.0, 1.0, 4) * float(pert["motor_err"])
    if "motor_gain" in pert:                              # set the motor gain errors (default: random +-5 %, real_sim)
        env.motor_gain = np.asarray(pert["motor_gain"], float)
    if "ext_torque" in pert:                              # body-fixed external torque from the grasp on (N m)
        _ext_torque(env, pert["ext_torque"])
    if "damping_conv" in pert:                            # conventional constant arm damping instead of the inertia-scaled one (zeta)
        _conv_damping(env, float(pert["damping_conv"]))
    if pert.get("smooth_end"):                            # smooth braking at the zigzag path's end (CoM balancing study)
        _smooth_end(env)
    if "pause" in pert:                                   # pause the path [t_stop, t_go] (payload handling feasibility)
        _path_pause(env, *pert["pause"])
    if "handling" in pert:                                # probe - identify - adapt payload handling (payload_handling.py)
        import payload_handling
        payload_handling.attach(env, **pert["handling"])
    if pert.get("grasp_log"):                             # onboard signals around the grasp at 500 Hz (grasp_ml.py; logging only)
        import grasp_ml
        grasp_ml.attach_logger(env)
    if "internal" in pert:                                # parcel with a moving internal mass (internal_payload.py)
        import internal_payload as IP
        IP.attach(env, flight_seed, **pert["internal"])
    if "damp_mfix" in pert:                               # diagnostic: arm damping sized for a fixed load (ArmDampEnv.m_fix), mass elsewhere unchanged
        _damp_mfix(env, float(pert["damp_mfix"]), pert.get("fix_until"))
    if "reach_mass" in pert:                              # diagnostic: the payload-aware reach pose computed for a fixed load
        _reach_mass(env, float(pert["reach_mass"]), pert.get("fix_until"))
    if "rl_sup" in pert:                                   # learned flight supervisor (rl_supervisor.py): needs the cap and stiffness hooks
        import rl_supervisor
        if "acc_cap" not in pert:
            _acc_cap(env, 0.40 * 9.81)
        if "att_wn" not in pert:
            _att_stiffness(env, None)
        rl_supervisor.attach(env, str(OUT.parent / "rl_supervisor" / pert["rl_sup"]))
    if "rl_pickup" in pert:                                # event-triggered residual pickup policy (rl_pickup.py): needs the acc_cap hook
        import rl_pickup
        rl_pickup.attach(env, str(OUT.parent / "rl_pickup" / pert["rl_pickup"]))
    if "rl_arm" in pert:                                   # learned arm shock absorber (rl_absorber.py); attached last, outermost
        import rl_absorber
        rl_absorber.attach(env, str(OUT.parent / "rl_absorber" / pert["rl_arm"]))
    if "v4i" in pert:                                     # V4 internal-improvement study (v4i_hooks.py): outermost; default off
        import v4i_hooks
        v4i_hooks.attach(env, pert["v4i"], flight_seed)
    if pert.get("v4p_log"):                               # V4-P study: energy, controller time, posture log (logging only, outermost)
        import v4p_hooks
        v4p_hooks.attach_log(env)


DEPLOYED = {"wind_heading": True, "yaw_ti": 0.5, "acc_cap": 0.40 * 9.81, "att_wn": 8.8835, "cmd_tau": 0.0}   # frozen setting (Addendum D, sweep)


def variant_pert(mods):
    """Addendum F controller variants, e.g. ['ti1', 'task'] -> {'att_ti': 1.0, 'cap_task': True}: 'ti<s>' roll/pitch integral time,
    'ki<k>' horizontal position integral gain, 'task' acceleration cap only while a parcel is carried."""
    extra = {}
    for m in mods:
        if m.startswith("ti"):
            extra["att_ti"] = float(m[2:])
        elif m.startswith("ki"):
            extra["pos_ki"] = float(m[2:])
        elif m == "task":
            extra["cap_task"] = True
        elif m.startswith("tdo"):
            extra["tdo_k"] = float(m[3:])
        elif m.startswith("tds"):                         # 'tds<k_free>c<c>': payload-aware torque observer (V5)
            kf, cc = m[3:].split("c")
            extra["tds"] = dict(k_free=float(kf), c=float(cc.rstrip("f")), model="fixed" if cc.endswith("f") else "float")
        elif m:
            raise ValueError(m)
    return extra


# ------------------------------------------------------------------ one flight
def flight_seed(traj, load, seed):
    return 10_000 * seed + 500 + 10 * TRAJS.index(traj) + LOADS.index(load)


def stem(method, traj, load, seed, wind, tag=""):
    return f"{method}{tag}_w{wind:g}_{traj}_{load:g}kg_seed{seed}"


def fly(method, traj, load, seed, wind, params, pert=None):
    """Fly one flight to 20 s (or the floor) and return the logs as a dict of arrays."""
    _restore_globals()
    pert = pert or {}
    if "internal" in pert:                                 # parcel with a moving internal mass: the robot model gets one extra body
        import am_env
        import internal_payload as IP
        # the plant and the models that copy the plant's full state (controller model, Bayesian weighing) get the body; those copies keep
        # negligible mass, so they know nothing about the contents; the estimators fed with estimated states keep the robot file
        import bayes_mass as BM
        saved = (am_env.MODEL_PATH, LE.MODEL_PATH, BM.MODEL_PATH)
        am_env.MODEL_PATH = LE.MODEL_PATH = BM.MODEL_PATH = IP.model_path()
        try:
            env = METHODS[method](traj, load, seed, wind, params)
        finally:
            am_env.MODEL_PATH, LE.MODEL_PATH, BM.MODEL_PATH = saved
    else:
        env = METHODS[method](traj, load, seed, wind, params)
    apply_perturbation(env, pert, flight_seed(traj, load, seed))
    env.CRASH_TILT, env.CRASH_DIST = 1e9, 1e9              # no early end: failure rules are applied afterwards
    floor = env.model.geom("floor").id
    fmax = RS.F_ROTOR_MAX
    rows, floor_t, blew_up, n_grip = [], np.nan, False, 0
    grip_now = np.nan
    dur = DURATION + getattr(env, "_extra_time", 0.0)     # a paused path (pause) is flown to its end
    if "stop_at" in pert:                                  # short flights (data collection)
        dur = min(dur, float(pert["stop_at"]))
    while env.data.time < dur - 1e-9:
        env.physics_step()
        if env.stats["crashed"]:                           # only a numerical blow-up can set it now
            blew_up = True
            break
        d = env.data
        if any(d.contact[i].geom1 == floor or d.contact[i].geom2 == floor for i in range(d.ncon)):
            floor_t = d.time
            break
        if env.stats["n"] % EVERY:
            continue
        g = getattr(env, "grip", None)
        if g is not None and len(g) > n_grip:
            n_grip, grip_now = len(g), g[-1]
        r = env.log[-1]
        rows.append([r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[-1], float(np.max(env.f_rotor)) / fmax,
                     grip_now if d.time > T_GRAB else np.nan, float(np.hypot(*env.wind_x[:2])), float(env.m_hat)])
    L = np.asarray(rows, np.float32)
    RS.mujoco.drag_scale = 1.0
    out = dict(log=L, floor_t=floor_t, blew_up=blew_up, fmax=fmax)
    hd = getattr(env, "_handling", None)
    if hd is not None:                                     # payload handling: its estimates and the body monitor (time, tau, thrust, wind tau)
        stt = {k: (v.tolist() if isinstance(v, np.ndarray) else v) for k, v in hd["state"].items()}
        out["handling"] = json.dumps(stt, default=float)
        out["hmon"] = np.asarray(hd["monitor"].log, np.float32)
    if getattr(env, "_grasp_rec", None) is not None:
        out["grasp"] = np.asarray(env._grasp_rec, np.float32)
    it = getattr(env, "_internal", None)
    if it is not None:                                     # moving internal mass: hidden state and onboard features (scoring / fitting only)
        out["internal_log"] = np.asarray(it["log"], np.float32)
        out["internal"] = json.dumps(dict(it["p"], impacts=it["impacts"], impact_v=it["impact_v"]), default=float)
    dg = getattr(env, "_diag", None)
    if dg:                                                 # diagnostic log (analysis only)
        out["diag"] = np.asarray(dg, np.float32)
    if getattr(env, "_torque_dist", None) is not None:
        out["torque_dist"] = json.dumps(env._torque_dist)
    for _attr in ("_v4i_out", "_v4p_out"):                # study logging (v4i_hooks.py, v4p_hooks.py); default off
        vo = getattr(env, _attr, None)
        if vo is not None:
            out.update(vo())
    ab = getattr(env, "_absorber", None)
    if ab is not None and ab.caps:                         # learned acceleration cap (rl_absorber.py, mode armcap): its mean over the flight
        out["cap_mean"] = float(np.mean(ab.caps))
    return out


COLS = dict(t=0, x=slice(1, 4), xd=slice(4, 7), tilt=7, rotor=8, grip=9, wind=10, mhat=11)


def run_job(job):
    """job = (experiment, method, traj, load, seed, wind, params, pert, tag). Skips flights already on disk."""
    exp, method, traj, load, seed, wind, params, pert, tag = job
    f = OUT / exp / f"{stem(method, traj, load, seed, wind, tag)}.npz"
    if f.exists():
        return str(f)
    f.parent.mkdir(parents=True, exist_ok=True)
    import gc
    gc.collect()                                           # free the previous flight now (its environment is held by reference cycles)
    try:
        r = fly(method, traj, load, seed, wind, params, pert)
    except Exception as e:                                 # a failed flight is recorded, never silently dropped
        np.savez_compressed(f, log=np.zeros((0, 12), np.float32), floor_t=np.nan, blew_up=True, fmax=RS.F_ROTOR_MAX, error=str(e)[:500],
                            params=json.dumps(params), pert=json.dumps(pert or {}))
        return str(f)
    np.savez_compressed(f, **r, params=json.dumps(params), pert=json.dumps(pert or {}))
    return str(f)


def run_job_budgeted(job):
    """run_job while holding one shared CPU token (the flight itself is unchanged)."""
    import compute_profile as CP
    with CP.token():
        return run_job(job)


def run_jobs(jobs, workers=22, label=""):
    from multiprocessing import Pool
    todo = [j for j in jobs if not (OUT / j[0] / f"{stem(j[1], j[2], j[3], j[4], j[5], j[8])}.npz").exists()]
    print(f"{label}: {len(todo)} of {len(jobs)} flights to fly", flush=True)
    if not todo:
        return
    import compute_profile as CP                           # shared CPU budget across pipelines (compute_profile.py)
    CP.limit_threads()
    CP.below_normal()
    n = min(workers, CP.budget(), len(todo))
    print(f"{label}: profile {CP.profile()}, pool {n} (asked {workers}, shared budget {CP.budget()})", flush=True)
    with Pool(n, initializer=CP.worker_init) as pool:
        for i, _ in enumerate(pool.imap_unordered(run_job_budgeted, todo, chunksize=1), 1):
            if i % 200 == 0 or i == len(todo):
                print(f"{label}: {i}/{len(todo)}", flush=True)
# Cups_Y1106
