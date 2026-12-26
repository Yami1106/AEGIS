"""
Run experiments one after another at below-normal priority under the shared CPU budget (compute_profile.py). Several queues may run
at once: together they never fly more flights at a time than the active profile's budget. Completed flights are skipped, so a queue
can be stopped and started again without losing work.

    python Code/paper/run_queue.py handling_ml_dev grasp_priors grasp_robust
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compute_profile as CP  # noqa: E402

if __name__ == "__main__":
    CP.below_normal()
    logs = HERE.parents[2] / "Capstone_local_files" / "paper"
    for name in sys.argv[1:]:
        with open(logs / f"{name}.log", "a") as f:
            f.write(f"--- queued run, profile {CP.profile()} ---\n")
            f.flush()
            rc = subprocess.call([sys.executable, str(HERE / "experiments.py"), name, "--workers", "22"], stdout=f, stderr=subprocess.STDOUT,
                                 cwd=str(HERE))
            f.write(f"done (exit {rc})\n")
# Cups_Y1106
