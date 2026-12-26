"""Audit: re-fly the presentation's heavy-parcel, strong-gust test flights with the exact code of a given commit (git worktree),
into a fresh folder, so they can be compared with the stored logs.
Usage: python refly.py <worktree> <out_dir> <mode> [<mode> ...]"""
import json
import os
import sys
from multiprocessing import Pool
from pathlib import Path

WT, OUT, MODES = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
os.environ["CAPSTONE_ARMATURE_FLIGHTS"] = str(OUT)
sys.path.insert(0, str(WT / "Code"))
import armature_damping as A  # noqa: E402


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    settings = json.loads((WT / "Plots" / "armature_settings.json").read_text())
    jobs = [(m, tr, l, s, 2.0, settings) for m in MODES for tr in A.TRAJS for l in A.HEAVY for s in A.SEEDS]
    jobs = [j for j in jobs if not (OUT / f"{A.stem(*j[:5])}.npz").exists()]
    print(len(jobs), "flights", flush=True)
    with Pool(20) as p:
        for k, _ in enumerate(p.imap_unordered(A.fly, jobs), 1):
            if k % 30 == 0:
                print(k, flush=True)


if __name__ == "__main__":
    main()
# Cups_Y1106
