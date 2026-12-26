"""
Feasibility check for active payload identification (before any RL): which payload properties can the arm's joint-torque sensors see?

With the arm held still, a payload of mass m whose centre of mass sits at c (gripper frame) adds joint torques that are linear in
theta = (m, m c_x, m c_y, m c_z):   tau = Y(q) theta,   Y(q) = [ Jp^T g ,  -Jr^T [g]x R_hand ]
(Jp, Jr: the hand's translational and rotational Jacobians on the 4 arm joints, from the simulator's own model). The rank of Y at one pose,
and of Y stacked over several poses, says what is identifiable; with the torque sensor noise of the simulator (0.03 N m per joint), the
standard error of each parameter for a 0.4 kg payload is computed for one pose and for probing sets. Writes Plots/benchmark/payload_observability.md.
"""
import sys
from pathlib import Path

import mujoco
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import am_env  # noqa: E402

SIG_TAU = 0.03                                             # N m, joint-torque sensor noise (analytic_load.NOISE_1X)
N_SAMPLES = 50                                             # torque samples averaged per pose (0.1 s at 500 Hz)
G = np.array([0.0, 0.0, -9.81])


def regressor(model, data, hand, dofs, q):
    data.qpos[:] = model.qpos0
    data.qpos[7:11] = q
    mujoco.mj_forward(model, data)
    jp, jr = np.zeros((3, model.nv)), np.zeros((3, model.nv))
    mujoco.mj_jacBody(model, data, jp, jr, hand)
    Jp, Jr = jp[:, dofs], jr[:, dofs]
    R = data.xmat[hand].reshape(3, 3)
    gx = np.array([[0, -G[2], G[1]], [G[2], 0, -G[0]], [-G[1], G[0], 0]])
    return np.column_stack([Jp.T @ G, -Jr.T @ gx @ R])     # 4 joints x 4 parameters


def analyse(Ys, m=0.4):
    Y = np.vstack(Ys)
    s = np.linalg.svd(Y, compute_uv=False)
    rank = int(np.sum(s > 1e-6 * s[0]))
    out = dict(rank=rank, cond=float(s[0] / s[rank - 1]) if rank else np.inf)
    if rank == 4:
        cov = np.linalg.inv(Y.T @ Y) * SIG_TAU ** 2 / N_SAMPLES   # parameters theta
        se = np.sqrt(np.diag(cov))
        out.update(se_m=se[0], se_c=se[1:] / m)              # standard error of c = (m c)/m, for a 0.4 kg payload (first order)
    else:
        Yr = Y[:, [0, 1, 3]]                               # without the sideways offset (never visible): mass, c_x, c_z
        if np.linalg.matrix_rank(Yr) == 3:
            se = np.sqrt(np.diag(np.linalg.inv(Yr.T @ Yr) * SIG_TAU ** 2 / N_SAMPLES))
            out.update(se_m3=se[0], se_c3=(se[1] / m, se[2] / m))
        # which parameter combinations are invisible: null space of Y
        _, _, vt = np.linalg.svd(Y)
        out["null"] = vt[rank:]
    return out


def main():
    model = mujoco.MjModel.from_xml_path(str(am_env.MODEL_PATH))
    data = mujoco.MjData(model)
    hand = model.body("hand").id
    dofs = [model.jnt_dofadr[model.joint(n).id] for n in ("q1", "q2", "q3", "q4")]
    poses = {"carrying pose (arm forward)": np.array([0.0, -np.pi / 2, 0.0, 0.0]),
             "wrist pitched down 40 deg": np.array([0.0, -np.pi / 2, 0.0, np.radians(40)]),
             "elbow bent 45 deg": np.array([0.0, -np.pi / 2, np.radians(45), -np.radians(45)]),
             "arm yawed 60 deg": np.array([np.radians(60), -np.pi / 2, 0.0, 0.0]),
             "yawed 60 deg + wrist 40 deg": np.array([np.radians(60), -np.pi / 2, 0.0, np.radians(40)]),
             "heavy-parcel carrying pose (0.6 rad from hanging)": np.array([0.0, -0.6, 0.0, 0.0]),
             "same + wrist probe 0.6 rad (as flown)": np.array([0.0, -0.6, 0.0, 0.6]),
             "same + arm yaw 0.5 rad (as flown)": np.array([0.5, -0.6, 0.0, 0.0])}
    Y = {k: regressor(model, data, hand, dofs, q) for k, q in poses.items()}
    sets = {"carrying pose only": ["carrying pose (arm forward)"],
            "carrying pose + wrist pitch": ["carrying pose (arm forward)", "wrist pitched down 40 deg"],
            "carrying pose + elbow bend": ["carrying pose (arm forward)", "elbow bent 45 deg"],
            "carrying pose + yaw 60 deg": ["carrying pose (arm forward)", "arm yawed 60 deg"],
            "all five arm-forward poses": list(poses)[:5],
            "heavy-parcel pose only": ["heavy-parcel carrying pose (0.6 rad from hanging)"],
            "heavy-parcel pose + wrist probe (pia)": ["heavy-parcel carrying pose (0.6 rad from hanging)", "same + wrist probe 0.6 rad (as flown)"],
            "heavy-parcel pose + wrist probe + yaw (pia_yaw)": ["heavy-parcel carrying pose (0.6 rad from hanging)", "same + wrist probe 0.6 rad (as flown)",
                                                               "same + arm yaw 0.5 rad (as flown)"]}
    md = ["# Can the arm's joint torques see an unknown payload's properties? (feasibility check before any RL)", "",
          "Static payload torques are linear in (m, m c_x, m c_y, m c_z), c = centre of mass in the gripper frame (x along the arm's plane, "
          "y sideways, z along the gripper). Regressor from the simulator's own arm model; joint-torque noise 0.03 N m, 50 samples per pose; "
          "standard errors for a 0.4 kg payload.", "",
          "| Arm poses used | Rank (of 4) | Mass s.e. (g) | CoM s.e. x / y / z (mm) | Invisible combination |", "|---|---|---|---|---|"]
    for name, ks in sets.items():
        r = analyse([Y[k] for k in ks])
        if r["rank"] == 4:
            md.append(f"| {name} | 4 | {1000 * r['se_m']:.1f} | {' / '.join(f'{1000 * v:.1f}' for v in r['se_c'])} | none |")
        else:
            inv = "; ".join("(" + ", ".join(f"{v:+.2f}" for v in n) + ")" for n in r["null"])
            se = (f"{1000 * r['se_m3']:.1f} | {1000 * r['se_c3'][0]:.1f} / not visible / {1000 * r['se_c3'][1]:.1f}" if "se_m3" in r else "- | -")
            md.append(f"| {name} | {r['rank']} | {se} | {inv} in (m, mc_x, mc_y, mc_z) |")
    md += ["", "Reading: a parameter combination in the 'invisible' column produces no joint torque at those poses, so no estimator, learned "
           "or not, can recover it from the joint torques there. A sideways offset (c_y) is invisible at every static pose of this arm (one "
           "vertical yaw joint and three parallel pitch joints: gravity's twist about the arm's own axis reaches no joint). It acts on the "
           "drone body instead (a roll moment), so it must be sensed from the drone's attitude and rotor commands. The in-plane offset needs "
           "at least two different hand angles."]
    out = HERE.parents[1] / "Plots" / "benchmark" / "payload_observability.md"
    out.write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
# Cups_Y1106
