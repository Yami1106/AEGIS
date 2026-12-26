"""Catalog of every simulated flight, so the raw logs (~75 GB of .npz) do not have to be kept.

The catalog (Plots/flight_catalog/) holds, per flight: file path, controller, path, load, seed, wind, settings id, outcome numbers and
a SHA-256 of the 100 Hz log. Harness flights (paper/) are fully determined by (method, traj, load, seed, wind, params, pert), all of
which are in the catalog, so any one of them can be flown again and compared with its fingerprint.

    <aerial-contact python> Code/aegis/flight_catalog.py setup                    # put the trained-model inputs where the code reads them
    <aerial-contact python> Code/aegis/flight_catalog.py find v4i_ac/hrep [n]     # list flights whose path contains the text
    <aerial-contact python> Code/aegis/flight_catalog.py refly v4i_ac/hrep [--limit 5] [--workers 8] [--out DIR]
    <aerial-contact python> Code/aegis/flight_catalog.py sample [--per-folder 1]  # re-fly a sample of every folder, write refly_check.json
    <aerial-contact python> Code/aegis/flight_catalog.py build                    # (needs the raw data) make the catalog

refly writes full .npz files (default ../Capstone_local_files/<original path>) and says whether each log is bit-identical.
"""
import argparse
import csv
import gzip
import hashlib
import json
import os
import re
import shutil
import sys
import time
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT.parent / "Capstone_local_files"
CAT = ROOT / "Plots" / "flight_catalog"
MODELS = ROOT / "Code" / "paper" / "models" / "trained_inputs"
SKIP = {"adaptivequadbench", "Coupled_NMPC", "_archive_previous_work", "rl_absorber", "extra_rl_arm"}
NAME = re.compile(r"^(.*)_w([\d.]+)_([a-z_]+?)_([\d.]+)kg_seed(\d+)$")
FIELDS = ["path", "method", "tag", "traj", "load", "seed", "wind", "config", "rows", "finished", "delivered", "rmse_cm", "max_tilt_deg",
          "peak_grip_g", "sat_pct", "floor_t", "blew_up", "extra_arrays", "log_sha256"]


def log_sha(L):
    return hashlib.sha256(str(L.dtype).encode() + str(L.shape).encode() + L.tobytes()).hexdigest()


def describe(p):
    """One catalog row from a stored flight (settings returned as text, replaced by an id in build)."""
    sys.path.insert(0, str(ROOT / "Code" / "paper"))
    import score as S
    r = dict.fromkeys(FIELDS, "")
    r["path"] = p.relative_to(LOCAL).as_posix()
    try:
        with np.load(p, allow_pickle=False) as z:
            k = set(z.files)
            if "log" not in k:
                return dict(r, extra_arrays=" ".join(sorted(k))), None
            L = z["log"]
            r.update(rows=len(L), log_sha256=log_sha(L), extra_arrays=" ".join(sorted(k - {"log", "params", "pert", "floor_t", "blew_up", "fmax"})))
            cfg = (str(z["params"]), str(z["pert"])) if {"params", "pert"} <= k else None
            m = NAME.match(p.stem)
            if m:
                r.update(method=m[1], wind=m[2], traj=m[3], load=m[4], seed=m[5])
            A = L.astype(float)
            if cfg and len(A):
                ft, bu = float(z["floor_t"]), bool(z["blew_up"])
                fail = S.fail_time(A, ft, bu, dist=1.0)
                r.update(floor_t="" if np.isnan(ft) else round(ft, 3), blew_up=int(bu), finished=int(fail is None),
                         delivered=int(S.delivered(A, ft, bu, dist=1.0)), max_tilt_deg=round(float(np.nanmax(A[:, 7])), 2),
                         sat_pct=round(100 * float(np.mean(A[:, 8] > 0.999)), 2))
                g = A[:, 9][np.isfinite(A[:, 9])]
                r["peak_grip_g"] = round(float(g.max()) / 9.81, 3) if len(g) else ""
            elif "crashed" in k:
                r["finished"] = int(not bool(z["crashed"]))
            if len(A) and A.shape[1] >= 7:
                sel = A[:, 0] >= 2.0
                if sel.any():
                    r["rmse_cm"] = round(100 * float(np.sqrt(np.mean(np.sum((A[sel, 1:4] - A[sel, 4:7]) ** 2, 1)))), 3)
            return r, cfg
    except Exception as e:  # noqa: BLE001 (an unreadable file is itself a finding)
        return dict(r, extra_arrays=f"ERROR {type(e).__name__}: {e}"[:200]), None


def _methods():
    sys.path.insert(0, str(ROOT / "Code" / "paper"))
    import harness as H
    return sorted(H.METHODS, key=len, reverse=True)


def build(workers):
    t0 = time.time()
    files = sorted(p for d in LOCAL.iterdir() if d.is_dir() and d.name not in SKIP for p in d.rglob("*.npz"))
    print(len(files), "files", flush=True)
    M, configs, rows = _methods(), {}, []
    with Pool(workers) as pool:
        for i, (r, cfg) in enumerate(pool.imap(describe, files, chunksize=64), 1):
            if cfg:
                r["config"] = configs.setdefault(cfg, len(configs))
                s = r["method"]
                m = next((x for x in M if s == x or s.startswith(x + "_")), None)
                if m:
                    r["method"], r["tag"] = m, s[len(m):]
            rows.append(r)
            if i % 20000 == 0:
                print(i, round(time.time() - t0), "s", flush=True)
    CAT.mkdir(parents=True, exist_ok=True)
    by = defaultdict(list)
    for r in rows:
        by[r["path"].split("/")[0]].append(r)
    for top, rs in by.items():
        with gzip.open(CAT / f"{top}.csv.gz", "wt", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, FIELDS)
            w.writeheader()
            w.writerows(rs)
    with gzip.open(CAT / "configs.json.gz", "wt", encoding="utf-8") as f:
        json.dump([dict(params=json.loads(a), pert=json.loads(b)) for a, b in configs], f)
    print("rows", len(rows), "configs", len(configs), "errors", sum("ERROR" in str(r["extra_arrays"]) for r in rows), round(time.time() - t0), "s")


def rows_of(text=""):
    for f in sorted(CAT.glob("*.csv.gz")):
        with gzip.open(f, "rt", newline="", encoding="utf-8") as h:
            for r in csv.DictReader(h):
                if text in r["path"]:
                    yield r


def configs():
    with gzip.open(CAT / "configs.json.gz", "rt", encoding="utf-8") as f:
        return json.load(f)


def setup():
    for src in (f for f in MODELS.rglob("*.*") if f.is_file()):
        dst = LOCAL / src.relative_to(MODELS)
        if not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            print("placed", dst)


def _refly(job):
    r, c, out = job
    t0 = time.time()
    try:
        sys.path.insert(0, str(ROOT / "Code" / "paper"))
        import harness as H
        o = H.fly(r["method"], r["traj"], float(r["load"]), int(r["seed"]), float(r["wind"]), c["params"], c["pert"])
        same = log_sha(np.asarray(o["log"])) == r["log_sha256"]
        if out:
            p = Path(out) / r["path"]
            p.parent.mkdir(parents=True, exist_ok=True)
            np.savez_compressed(p, params=json.dumps(c["params"]), pert=json.dumps(c["pert"]), **o)
        L = np.asarray(o["log"], float)
        sel = L[:, 0] >= 2.0
        rm = round(100 * float(np.sqrt(np.mean(np.sum((L[sel, 1:4] - L[sel, 4:7]) ** 2, 1)))), 3) if sel.any() else ""
        return dict(path=r["path"], identical=same, rows=(r["rows"], len(L)), rmse_cm=(r["rmse_cm"], rm), s=round(time.time() - t0, 1))
    except Exception as e:  # noqa: BLE001
        return dict(path=r["path"], identical=False, error=f"{type(e).__name__}: {e}"[:300])


def refly(rows, workers, out):
    C = configs()
    jobs = [(r, C[int(r["config"])], out) for r in rows if r["config"] != ""]
    res = []
    with Pool(max(1, min(workers, len(jobs)))) as pool:
        for x in pool.imap_unordered(_refly, jobs):
            res.append(x)
            print(json.dumps(x), flush=True)
    print(f"{sum(x['identical'] for x in res)} of {len(res)} bit-identical")
    return res


def main():
    a = argparse.ArgumentParser()
    a.add_argument("cmd", choices=["setup", "find", "refly", "sample", "build"])
    a.add_argument("text", nargs="?", default="")
    a.add_argument("--limit", type=int, default=5)
    a.add_argument("--workers", type=int, default=8)
    a.add_argument("--per-folder", type=int, default=1)
    a.add_argument("--out", default=str(LOCAL))
    a = a.parse_args()
    if a.cmd == "setup":
        setup()
    elif a.cmd == "build":
        build(a.workers)
    elif a.cmd == "find":
        for i, r in enumerate(rows_of(a.text)):
            if i >= a.limit:
                break
            print(json.dumps(r))
    elif a.cmd == "refly":
        rows = [r for r in rows_of(a.text) if r["config"] != ""][: a.limit or None]
        refly(rows, a.workers, a.out)
    else:
        by = defaultdict(list)
        for r in rows_of(a.text):
            if r["config"] != "":
                by[r["path"].rsplit("/", 1)[0]].append(r)
        rng = np.random.default_rng(0)
        pick = [rs[i] for rs in by.values() for i in rng.choice(len(rs), min(a.per_folder, len(rs)), replace=False)]
        res = refly(pick, a.workers, None)
        (CAT / "refly_check.json").write_text(json.dumps(sorted(res, key=lambda x: x["path"]), indent=1))


if __name__ == "__main__":
    main()
# Cups_Y1106
