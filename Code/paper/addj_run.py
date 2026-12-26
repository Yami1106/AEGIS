"""
Addendum J frozen runner (PREREGISTRATION.md, 75d167f). Flies ONLY the job list whose SHA-256 was recorded by addj_design.py.

    <aerial-contact python> Code/paper/addj_run.py check                     # verify everything, fly nothing
    <aerial-contact python> Code/paper/addj_run.py run --launch [--part core|subsets|grasp|all] [--workers 12]

Refuses to start unless ALL hold:
  - --launch is given (J7: only on the user's explicit approval);
  - the interpreter is the archive interpreter (J1);
  - the sorted job list hashes to EXPECTED (and the part to its recorded hash);
  - every V4 job matches the J1 manifest (git blob b3b18fad...) and matched missions are identical across configurations;
  - no J seed has been flown before (unless resuming this runner's own folder with --resume);
  - Addendum K is registered in PREREGISTRATION.md (J6 leakage safeguard).
AdaptiveQuadBench seed 2026 is not flown here: its commands are in Plots/benchmark/addendum_J_design_check.md.
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import addj_design as D  # noqa: E402
import harness as H  # noqa: E402

EXPECTED = "65a8047528ef08022af19a4a616912ed9796d6f4e1dd91502b511dd75665ab05"      # addj_design.py, NMPC (B) zeta = tracking setting (I1)
EXPECTED_PARTS = {"core": "9b285456f169d9f7221f41921debd00cb5ef42fe6dff8fcd44a9a9be856eb549",
                  "subsets": "680d0bfee564357e169ea84a323d230a2575fdcf7c263f6b48cb03db134606cc",
                  "grasp": "95ca78bef52d4ea60d95fe2c593ab215c3a630fd6c8ba6db6dffca83ccce9f86"}


def preflight(part, resume=False):
    problems = []
    if "aerial-contact" not in sys.executable:
        problems.append(f"interpreter {sys.executable} is not the archive interpreter (J1)")
    if D.NMPC_B_ZETA != "setting":
        problems.append("ADDJ_NMPC_B_ZETA overridden: the recorded hash is for the tracking setting's own zeta (open item I1)")
    allj = D.build_jobs()
    h, n = D.job_hash(allj)
    if h != EXPECTED:
        problems.append(f"job list hash {h} != recorded {EXPECTED}")
    jobs = D.build_jobs(part)
    if part != "all":
        hp, _ = D.job_hash(jobs)
        if hp != EXPECTED_PARTS[part]:
            problems.append(f"part {part} hash {hp} != recorded {EXPECTED_PARTS[part]}")
    m = D.check_manifest(allj)
    if not m["ok"]:
        problems.append(f"manifest check failed: {m}")
    mt = D.check_matching(allj)
    if not mt["ok"]:
        problems.append("matched-mission check failed")
    s = D.check_seeds()
    if s["overlap_K"] or s["overlap_replication"]:
        problems.append("J seeds overlap K or the replication")
    if s["overlap_flown"] and not (resume and s["addj_folder_exists"]):
        problems.append(f"J seeds already flown outside a resume: {s['overlap_flown'][:5]}")
    prereg = (HERE / "PREREGISTRATION.md").read_text(encoding="utf-8")
    if "## Addendum K" not in prereg:
        problems.append("Addendum K is not registered in PREREGISTRATION.md (J6: J is not launched before K)")
    return jobs, n, problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["check", "run"])
    ap.add_argument("--part", default="all", choices=["all", "core", "subsets", "grasp"])
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--launch", action="store_true")
    ap.add_argument("--resume", action="store_true", help="continue this runner's own addj/ folder after an interruption")
    a = ap.parse_args()
    jobs, n, problems = preflight(a.part, a.resume)
    print(f"Addendum J: {len(jobs)} jobs in part '{a.part}' ({n} in total)")
    for p in problems:
        print("  REFUSED:", p)
    if a.what == "check":
        print("check only: nothing flown" + ("" if problems else "; all preflight conditions hold"))
        return
    if not a.launch:
        raise SystemExit("refusing to start without --launch (J7: launched only on the user's explicit approval)")
    if problems:
        raise SystemExit("refusing to start: preflight failed")
    H.run_jobs(jobs, a.workers, f"addj_{a.part}")


if __name__ == "__main__":
    main()
# Cups_Y1106
