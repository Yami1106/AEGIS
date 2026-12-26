"""The arm's joint controller and the full mass matrix, used by the flight environments."""


import mujoco
import numpy as np

def full_mass_matrix(model, data, out):
    """Dense joint-space inertia matrix; handles both the old and new mj_fullM signatures."""
    try:
        mujoco.mj_fullM(model, data, out)        # MuJoCo >= 3.3
    except TypeError:
        mujoco.mj_fullM(model, out, data.qM)     # older MuJoCo
    return out


class ArmController:
    """Computed-torque PD: tau = M_arm (Kp e + Kd de) + bias (gravity + Coriolis)."""

    def __init__(self, model, joints, kp=100.0, kd=20.0, tau_max=3.0, smooth_tau=0.4):
        self.dofs = np.array([model.jnt_dofadr[model.joint(j).id] for j in joints])
        self.qadr = np.array([model.jnt_qposadr[model.joint(j).id] for j in joints])
        self.kp, self.kd, self.tau_max, self.smooth_tau = kp, kd, tau_max, smooth_tau
        self.q_ref = None
        self.M = np.zeros((model.nv, model.nv))

    def compute(self, model, data, q_target, dt):
        if self.q_ref is None:
            self.q_ref = data.qpos[self.qadr].copy()
        # first-order smoothing of the target, so a new pose does not cause a torque jump
        a = dt / (self.smooth_tau + dt)
        q_prev = self.q_ref.copy()
        self.q_ref = (1 - a) * self.q_ref + a * q_target
        dq_ref = (self.q_ref - q_prev) / dt
        q, dq = data.qpos[self.qadr], data.qvel[self.dofs]
        full_mass_matrix(model, data, self.M)
        Maa = self.M[np.ix_(self.dofs, self.dofs)]
        tau = Maa @ (self.kp * (self.q_ref - q) + self.kd * (dq_ref - dq)) + data.qfrc_bias[self.dofs]
        return np.clip(tau, -self.tau_max, self.tau_max)
