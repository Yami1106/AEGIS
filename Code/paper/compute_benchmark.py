"""
Benchmark of the compute profiles (compute_profile.py) and of GPU training, with correctness checks.

    python Code/paper/compute_benchmark.py sim     # 28 flights already on disk, re-flown under: the old setting (22 workers, normal
                                                   # priority, no shared budget), balanced, low; flights/min, CPU %, RAM; every log
                                                   # compared bit for bit with the stored original
    python Code/paper/compute_benchmark.py ml      # MLP and XGBoost training on CPU vs CUDA (grasp_ml data, 100 ms)
Writes Plots/benchmark/compute_benchmark.md (sections appended per run).
"""
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
REPORT = HERE.parents[1] / "Plots" / "benchmark" / "compute_benchmark.md"


class Sampler(threading.Thread):
    """System CPU % (GetSystemTimes), free RAM, and GPU utilisation / memory (nvidia-smi) once per second."""

    def __init__(self):
        super().__init__(daemon=True)
        self.cpu, self.ram, self.gpu, self.gmem, self.stop = [], [], [], [], False

    @staticmethod
    def _times():
        import ctypes
        i, k, u = ctypes.c_ulonglong(), ctypes.c_ulonglong(), ctypes.c_ulonglong()
        ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(i), ctypes.byref(k), ctypes.byref(u))
        return i.value, k.value + u.value

    def run(self):
        import compute_profile as CP
        i0, t0 = self._times()
        while not self.stop:
            time.sleep(1.0)
            i1, t1 = self._times()
            self.cpu.append(100.0 * (1 - (i1 - i0) / max(t1 - t0, 1)))
            i0, t0 = i1, t1
            self.ram.append(CP.free_ram_gb())
            try:
                o = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used", "--format=csv,noheader,nounits"],
                                   capture_output=True, text=True, timeout=5).stdout.strip().split(",")
                self.gpu.append(float(o[0])); self.gmem.append(float(o[1]))
            except Exception:
                pass

    def summary(self):
        c = np.array(self.cpu[1:] or [np.nan])
        return dict(cpu_mean=float(np.mean(c)), cpu_p90=float(np.percentile(c, 90)), ram_free_min=float(min(self.ram or [np.nan])),
                    gpu_mean=float(np.mean(self.gpu or [np.nan])), gpu_mem_max=float(max(self.gmem or [np.nan])))


def _append(md):
    old = REPORT.read_text(encoding="utf-8") if REPORT.exists() else "# Compute profiles and GPU acceleration: benchmark\n"
    REPORT.write_text(old.rstrip("\n").replace("\n<!-- Cups_Y1106 -->", "") + "\n\n" + "\n".join(md) + "\n<!-- Cups_Y1106 -->\n",
                      encoding="utf-8")


def _old_pool(jobs, workers):
    """The previous harness behaviour: a pool of `workers`, normal priority, no shared budget."""
    import harness as H
    from multiprocessing import Pool
    with Pool(workers) as p:
        list(p.imap_unordered(H.run_job, jobs, chunksize=1))


def sim(n=28):
    import experiments as X
    import harness as H
    cfg = H.load_config()
    src = [j for j in X.handling_eval_dev(cfg) if "_v4mon_" in j[-1]][:n]       # flights already on disk (stage 2, V4 monitor only)
    rows, md = [], ["## Simulation (28 full flights already on disk; idle machine)", "",
                    "| Setting | Pool | Wall time (s) | Flights / min | CPU mean (%) | CPU 90th pct (%) | Free RAM min (GB) | Logs identical to the stored originals |",
                    "|---|---|---|---|---|---|---|---|"]
    for name, prof in (("previous (22 workers, normal priority, no budget)", None), ("balanced profile", "balanced"), ("low profile", "low")):
        exp = f"bench_{prof or 'old'}"
        jobs = [(exp,) + tuple(j[1:]) for j in src]
        for j in jobs:                                     # fresh run every time
            f = H.OUT / exp / f"{H.stem(j[1], j[2], j[3], j[4], j[5], j[8])}.npz"
            if f.exists():
                f.unlink()
        s = Sampler(); s.start(); t0 = time.time()
        if prof is None:
            _old_pool(jobs, 22)
            pool = 22
        else:
            os.environ["CAPSTONE_PROFILE"] = prof
            import compute_profile as CP
            pool = min(22, CP.budget(prof), len(jobs))
            H.run_jobs(jobs, 22, exp)
        wall = time.time() - t0
        s.stop = True; s.join()
        same = 0
        for j, o in zip(jobs, src):
            a = np.load(H.OUT / exp / f"{H.stem(j[1], j[2], j[3], j[4], j[5], j[8])}.npz", allow_pickle=False)["log"]
            b = np.load(H.OUT / o[0] / f"{H.stem(o[1], o[2], o[3], o[4], o[5], o[8])}.npz", allow_pickle=False)["log"]
            same += int(a.shape == b.shape and np.array_equal(np.nan_to_num(a, nan=-9e9), np.nan_to_num(b, nan=-9e9)))
        sm = s.summary()
        rows.append(dict(name=name, wall=wall, **sm))
        md.append(f"| {name} | {pool} | {wall:.0f} | {60 * n / wall:.1f} | {sm['cpu_mean']:.0f} | {sm['cpu_p90']:.0f} | {sm['ram_free_min']:.1f} | {same} of {n} |")
    os.environ.pop("CAPSTONE_PROFILE", None)
    _append(md)
    print("\n".join(md))


def ml():
    import grasp_ml as GM
    import torch
    Dtr, Dte = GM.load("train"), GM.load("test")
    ktr, Xtr, ytr = GM.matrix(Dtr, 0.1)
    kte, Xte, yte = GM.matrix(Dte, 0.1)
    g = np.array([k[3] for k in ktr])
    md = ["## ML training (rapid mass estimation data, 100 ms features: "
          f"{Xtr.shape[0]} x {Xtr.shape[1]} training, {Xte.shape[0]} test)", "",
          "| Model | Device | Train time (s) | Test MAE (g) | Max prediction difference vs CPU (g) | GPU util mean (%) | GPU memory max (MiB) | CPU mean (%) |",
          "|---|---|---|---|---|---|---|---|"]
    ref = {}
    for model in ("MLP (5-net ensemble, 400 epochs)", "XGBoost (CV over depth 3/6 + final fit)"):
        for dev in ("cpu", "cuda"):
            if dev == "cuda" and not torch.cuda.is_available():
                continue
            s = Sampler(); s.start(); t0 = time.time()
            if model.startswith("MLP"):
                p = GM.MLP(device=dev).fit(Xtr, ytr).predict(Xte)
            else:
                m, _ = GM.xgb_fit(Xtr, ytr, g, device=dev)
                p = m.predict(Xte)
            t = time.time() - t0
            s.stop = True; s.join()
            sm = s.summary()
            if dev == "cpu":
                ref[model] = p
            d = 1000 * float(np.max(np.abs(p - ref[model])))
            md.append(f"| {model} | {dev} | {t:.1f} | {1000 * np.mean(np.abs(np.clip(p, 0, 1) - yte)):.1f} | {d:.1f} | "
                      f"{sm['gpu_mean']:.0f} | {sm['gpu_mem_max']:.0f} | {sm['cpu_mean']:.0f} |")
    _append(md)
    print("\n".join(md))


if __name__ == "__main__":
    {"sim": sim, "ml": ml}[sys.argv[1]]()
# Cups_Y1106
