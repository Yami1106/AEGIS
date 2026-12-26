"""
Why the servo armature makes arm damping possible: a stability bound for the payload-aware damping rule.

Each arm joint, linearised and decoupled, is a PD servo on a filtered velocity:

    I theta'' = -K theta - D v_f,     v_f = H(s) s theta,   H(s) = w_f^2 / (s + w_f)^2   (the servo's 2nd-order, 20 Hz speed filter)

so the closed loop is  I s^4 + 2 I w_f s^3 + (I w_f^2 + K) s^2 + (D w_f^2 + 2 K w_f) s + K w_f^2 = 0.
With D = 2 zeta sqrt(K I) (the damping rule) and the joint's natural frequency w_n = sqrt(K / I), Routh-Hurwitz gives a stability
region in (zeta, r = w_f / w_n) only: the damping ratio a joint can take grows with r, i.e. with sqrt(I). Armature J_a adds to I.

This script
  1. derives the bound numerically (Routh-Hurwitz) and checks it against the exact discrete-time loop at 500 Hz (the simulator's rate,
     Euler-discretised filter as in analytic_load.Smooth2);
  2. puts every arm joint of the robot on that map: empty and with 0.5 kg, without armature and with 0.005 kg m^2, at the tuned zeta;
  3. writes Plots/paper/stability.md and Plots/paper/stability.png.
Usage (from the repo root): python Code/paper/stability.py
"""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as H  # noqa: E402
from load_env import full_mass_matrix  # noqa: E402

W_F, DT = 2 * np.pi * 20.0, 0.002
KP = np.array([6.0, 6.0, 3.0, 1.0])
KD0 = np.array([0.15, 0.15, 0.06, 0.01])
NAMES = ["q1 base yaw", "q2 shoulder", "q3 elbow", "q4 wrist"]


def routh_stable(I, K, D, wf=W_F):
    a4, a3, a2, a1, a0 = I, 2 * I * wf, I * wf ** 2 + K, D * wf ** 2 + 2 * K * wf, K * wf ** 2
    b1 = (a3 * a2 - a4 * a1) / a3
    if b1 <= 0:
        return False
    c1 = (b1 * a1 - a3 * a0) / b1
    return c1 > 0 and a0 > 0


ZGRID = np.linspace(0.0, 8.0, 801)


def zeta_interval(stable):
    """[lowest, highest] damping ratio on ZGRID for which stable(zeta) holds (nan if none)."""
    ok = np.array([stable(z) for z in ZGRID])
    return (float(ZGRID[ok].min()), float(ZGRID[ok].max())) if ok.any() else (np.nan, np.nan)


def interval_continuous(r):
    wn = W_F / r
    I, K = 1.0, wn ** 2
    return zeta_interval(lambda z: routh_stable(I, K, 2 * z * np.sqrt(K * I)))


def interval_discrete(r):
    wn = W_F / r
    I, K = 1e-3, 1e-3 * wn ** 2
    return zeta_interval(lambda z: discrete_radius(I, K, 2 * z * np.sqrt(K * I)) < 1)


def discrete_radius(I, K, D, dt=DT, wf=W_F):
    """Spectral radius of the 500 Hz loop: semi-implicit Euler joint, Euler 2nd-order filter (Smooth2) on the measured angle."""
    # state: theta, omega, x (filter position), v (filter speed = the servo's velocity estimate)
    A = np.zeros((4, 4))
    # torque from the previous filter output: tau = -K theta - D v
    # omega+ = omega + dt/I * (-K theta - D v);  theta+ = theta + dt * omega+
    A[1] = [-dt * K / I, 1.0, 0.0, -dt * D / I]
    A[0] = [1.0 + dt * A[1, 0], dt * A[1, 1], 0.0, dt * A[1, 3]]
    # filter on the new angle: v+ = v + dt (wf^2 (theta+ - x) - 2 wf v);  x+ = x + dt v+
    th = A[0]
    A[3] = dt * wf ** 2 * th + np.array([0.0, 0.0, -dt * wf ** 2, 1.0 - 2 * dt * wf])
    A[2] = np.array([0.0, 0.0, 1.0, 0.0]) + dt * A[3]
    return float(np.max(np.abs(np.linalg.eigvals(A))))


def speed_noise(enc=0.002, n=200_000, seed=0):
    """Std of the servo's speed estimate from encoder noise alone (Smooth2 at 20 Hz on white angle noise, 500 Hz)."""
    r = np.random.default_rng(seed)
    x = v = 0.0
    out = np.empty(n)
    for i, u in enumerate(r.normal(0, enc, n)):
        v = v + DT * (W_F ** 2 * (u - x) - 2 * W_F * v)
        x = x + DT * v
        out[i] = v
    return float(np.std(out[1000:]))


def joint_inertias(load, armature):
    """Joint inertias (kg m^2) at the carrying posture: the mass-matrix diagonal and the effective inertia 1 / (M^-1)_jj."""
    cfg = H.load_config()
    env = H.METHODS["ours"]("line", 0.3, 300, 1.0, H.method_params("ours", cfg))
    env.nom.dof_armature[env.dofs] = armature
    env.set_m_hat(load)
    for _ in range(int(5.5 / env.dt)):                    # fly to the carrying posture (parcel picked up at 5 s)
        env.physics_step()
    nd = env.nd
    nd.qpos[:] = env.data.qpos
    import mujoco
    mujoco.mj_fwdPosition(env.nom, nd)
    M = np.zeros((env.nom.nv, env.nom.nv))
    full_mass_matrix(env.nom, nd, M)
    Minv = np.linalg.inv(M)
    return np.array([M[d, d] for d in env.dofs]), np.array([1.0 / Minv[d, d] for d in env.dofs])   # diagonal; effective (floating base, other joints free)


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    zeta = json.loads(H.CONFIG.read_text())["settings"]["ours"]["zeta"]
    rs = np.logspace(0, 1.6, 90)
    ic = np.array([interval_continuous(r) for r in rs])
    idd = np.array([interval_discrete(r) for r in rs])
    sv = speed_noise()
    lines = ["# Stability of the payload-aware arm damping", "",
             "Joint model: I theta'' = -K theta - D v_f, v_f = the servo's speed estimate (2nd-order 20 Hz filter of the encoder angle), "
             "damping rule D = 2 zeta sqrt(K I). The closed loop I s^4 + 2 I w_f s^3 + (I w_f^2 + K) s^2 + (D w_f^2 + 2 K w_f) s + K w_f^2 is "
             "stable for a band of zeta that depends only on r = w_f / w_n (w_n = sqrt(K / I)); Routh-Hurwitz's first condition is D < 2 I w_f, "
             "i.e. zeta < r: the damping a joint can take grows with its inertia.", "",
             "| r = w_f / w_n | " + " | ".join(f"{r:g}" for r in (1.5, 2, 3, 5, 10, 20)) + " |", "|---|" + "---|" * 6,
             "| stable zeta, continuous | " + " | ".join("%.2f-%.2f" % interval_continuous(r) for r in (1.5, 2, 3, 5, 10, 20)) + " |",
             "| stable zeta, 500 Hz loop | " + " | ".join("%.2f-%.2f" % interval_discrete(r) for r in (1.5, 2, 3, 5, 10, 20)) + " |", "",
             f"Encoder noise (0.002 rad per sample) gives a speed-estimate noise of {sv:.3f} rad/s; through the damping it becomes a joint "
             "acceleration jitter of D x that / I_eff, which falls as the inertia rises.", "",
             f"## The robot's joints at the tuned zeta = {zeta:.2f} (carrying posture; I_eff = effective inertia with the drone and the other joints free)", "",
             "| Joint | Parcel | Armature (kg m^2) | I diag | I_eff | w_n (rad/s) | r | D by the rule | stable zeta band (500 Hz) | stable | jitter from noise (rad/s^2) |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    pts = []
    for arm in (0.0, 0.005):
        for load in (0.0, 0.5):
            Id, Ie = joint_inertias(load, arm)
            for j in (1, 2, 3):                            # the rule damps shoulder, elbow, wrist (yaw keeps its fixed damping)
                K = KP[j]
                D = max(KD0[j], 2 * zeta * np.sqrt(K * Id[j]))        # the controller sizes D with its model's diagonal inertia
                I = Ie[j]                                             # the loop itself sees the effective inertia
                wn = np.sqrt(K / I)
                r = W_F / wn
                ze = D / (2 * np.sqrt(K * I))                         # the damping ratio the loop actually gets
                lo, hi = interval_discrete(r)
                ok = discrete_radius(I, K, D) < 1
                jit = D * sv / I
                pts.append((r, ze, arm, load, j, ok))
                lines.append(f"| {NAMES[j]} | {load:g} kg | {arm:g} | {Id[j]:.2e} | {I:.2e} | {wn:.0f} | {r:.2f} | {D:.3f} (zeta_eff {ze:.2f}) | "
                             f"{lo:.2f}-{hi:.2f} | {'yes' if ok else 'NO'} | {jit:.0f} |")
    lines += ["", "zeta_eff = the damping ratio the joint really gets: D is sized with the model's diagonal inertia, but a fast joint mode moves "
              "only its effective inertia. Stable = the exact 500 Hz loop's spectral radius < 1.", ""]
    fig, ax = plt.subplots(figsize=(8.5, 5))
    ax.fill_between(rs, idd[:, 0], idd[:, 1], color="#E5F4E4", label="stable band (500 Hz loop)")
    ax.plot(rs, ic[:, 1], "k--", lw=1, label="upper bound, continuous (Routh-Hurwitz)")
    ax.plot(rs, ic[:, 0], "k:", lw=1, label="lower bound, continuous")
    mk = {(0.0, 0.0): ("o", "no armature, empty"), (0.0, 0.5): ("s", "no armature, 0.5 kg"), (0.005, 0.0): ("o", "armature, empty"), (0.005, 0.5): ("s", "armature, 0.5 kg")}
    for (arm, load), (m, lab) in mk.items():
        sel = [p for p in pts if p[2] == arm and p[3] == load]
        ax.scatter([p[0] for p in sel], [p[1] for p in sel], marker=m, s=60, color="#AB192D" if arm else "#7A6A4F", edgecolor="k", zorder=3, label=lab)
        for p in sel:
            ax.annotate(NAMES[p[4]].split()[1], (p[0], p[1]), textcoords="offset points", xytext=(5, 4), fontsize=7)
    ax.set_xscale("log"); ax.set_xlabel("r = speed-filter bandwidth / joint natural frequency  (grows with sqrt(effective inertia))")
    ax.set_ylabel("damping ratio the joint gets"); ax.set_ylim(0, 8); ax.grid(alpha=0.3, which="both")
    ax.set_title(f"Arm damping stability: every damped joint at the tuned zeta = {zeta:.2f}", fontsize=10)
    ax.legend(fontsize=7, loc="upper right")
    out = H.PLOTS / "paper"
    out.mkdir(parents=True, exist_ok=True)
    fig.tight_layout(); fig.savefig(out / "stability.png", dpi=160); plt.close(fig)
    (out / "stability.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
# Cups_Y1106
