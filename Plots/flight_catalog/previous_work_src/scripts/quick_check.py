"""Run the classical controllers on a few hand-picked scenarios and print metrics.

    python scripts/quick_check.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402

from acrl import AerialContactEnv  # noqa: E402
from acrl.rollout import run_episode  # noqa: E402

SCENARIOS = {
    "easy":           dict(payload=0.2, stiffness=8e3, damping_ratio=0.5, v_approach=0.15, wall_tilt=0.0, gap0=0.5, payload_jump=None),
    "heavy payload":  dict(payload=0.45, stiffness=8e3, damping_ratio=0.5, v_approach=0.15, wall_tilt=0.0, gap0=0.5, payload_jump=None),
    "tilted wall":    dict(payload=0.2, stiffness=8e3, damping_ratio=0.5, v_approach=0.15, wall_tilt=0.12, gap0=0.5, payload_jump=None),
    "fast + stiff":   dict(payload=0.2, stiffness=3e4, damping_ratio=0.2, v_approach=0.45, wall_tilt=0.0, gap0=0.6, payload_jump=None),
}


def main():
    cols = ("success", "crashed", "peak_force", "contact_losses", "force_rmse", "tilt_rms_deg", "valid_frac")
    print(f"{'scenario':16s} {'ctrl':8s} {'head':10s} " + " ".join(f"{c:>13s}" for c in cols))
    for name, p in SCENARIOS.items():
        for ctrl, head in (("nominal", "single_tof"), ("nominal", "full"), ("dob", "full")):
            env = AerialContactEnv(controller=ctrl, head=head, params=p)
            m, _, _ = run_episode(env, seed=1)
            vals = " ".join(f"{m[c]:13.2f}" if isinstance(m[c], float) else f"{str(m[c]):>13s}" for c in cols)
            print(f"{name:16s} {ctrl:8s} {head:10s} {vals}")


if __name__ == "__main__":
    main()
