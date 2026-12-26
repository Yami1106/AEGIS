"""
NMPC + DOB diagnostic (development seeds 310-311 only): separates solver-budget problems from controller-design limits. Flies the
frozen setting (config.json) and the tracking setting (nmpc_track_setting.json, chosen earlier on tuning seeds) on 16 delivery missions
each, recording every IPOPT solve: return status, iterations, and the time the vehicle first leaves 1 m. Flights are not changed (the
recorder only reads the solver's statistics).

    python Code/paper/nmpc_diag.py   -> Plots/benchmark/nmpc_diagnostic.md
"""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import compute_profile as CP  # noqa: E402
import harness as H  # noqa: E402
import nmpc_dob as N  # noqa: E402
import score as S  # noqa: E402


def fly(args):
    name, p, tr, l, sd, w = args
    stats = []
    orig = N.NMPCDOB.command

    def command(self, x, v, t):
        k0 = self.k
        u = orig(self, x, v, t)
        if k0 % N.EVERY == 0:
            st = N._solver()[0].stats()
            stats.append((t, st.get("return_status", "?"), int(st.get("iter_count", -1)), bool(st.get("success", False))))
        return u
    N.NMPCDOB.command = command
    import experiments as X
    with CP.token():
        r = H.fly("nmpc", tr, l, sd, w, p, dict(X.BASE_PERT))
    N.NMPCDOB.command = orig
    L = r["log"].astype(float)
    ft = S.fail_time(L, r["floor_t"], r["blew_up"], dist=1.0)
    e = np.linalg.norm(L[:, 1:4] - L[:, 4:7], axis=1)
    return dict(name=name, tr=tr, l=l, sd=sd, w=w, fail_t=ft, delivered=bool(S.delivered(L, r["floor_t"], r["blew_up"], dist=1.0)),
                rmse_pre=100 * float(np.sqrt(np.mean(e[(L[:, 0] > 2) & (L[:, 0] < 5)] ** 2))),
                status=Counter(s[1] for s in stats), iters=float(np.mean([s[2] for s in stats])), max_iter_hits=sum(s[2] >= 40 for s in stats),
                n=len(stats), maxdev_pre=100 * float(np.max(e[L[:, 0] < 5])))


if __name__ == "__main__":
    from multiprocessing import Pool
    cfg = H.load_config()
    settings = {"frozen (config.json)": H.method_params("nmpc", cfg),
                "tracking (nmpc_track_setting.json)": json.loads((H.OUT / "nmpc_track_setting.json").read_text())}
    jobs = [(n, p, tr, l, sd, w) for n, p in settings.items() for tr in cfg["trajs"] for l in (0.2, 0.5) for sd in (310, 311) for w in (1.0, 2.0)]
    CP.limit_threads()
    with Pool(min(8, CP.budget()), initializer=CP.worker_init) as pool:
        R = pool.map(fly, jobs, chunksize=1)
    md = ["# NMPC + DOB diagnostic (development seeds 310-311; 16 delivery missions per setting)", "",
          "Solver: IPOPT via CasADi, warm-started, max 40 iterations, every 20 ms. 'Leaves 1 m' = first time the vehicle is more than "
          "1 m from the path (or floor contact).", "",
          "| Setting | Delivered | Completed | Median time it leaves 1 m (s) | Median RMSE 2-5 s, before the grasp (cm) | Median max deviation before the grasp (cm) | "
          "Solves | Mean iterations | Solves at the 40-iteration cap | Return statuses |", "|---|---|---|---|---|---|---|---|---|---|"]
    for n in settings:
        X = [r for r in R if r["name"] == n]
        ft = [r["fail_t"] for r in X if r["fail_t"] is not None]
        st = sum((r["status"] for r in X), Counter())
        md.append(f"| {n} | {sum(r['delivered'] for r in X)} of {len(X)} | {sum(r['fail_t'] is None for r in X)} | {np.median(ft) if ft else float('nan'):.1f} | "
                  f"{np.median([r['rmse_pre'] for r in X]):.1f} | {np.median([r['maxdev_pre'] for r in X]):.1f} | {sum(r['n'] for r in X)} | "
                  f"{np.mean([r['iters'] for r in X]):.1f} | {sum(r['max_iter_hits'] for r in X)} | {dict(st)} |")
    (H.ROOT / "Plots" / "benchmark" / "nmpc_diagnostic.md").write_text("\n".join(md) + "\n<!-- Cups_Y1106 -->\n", encoding="utf-8")
    (H.OUT / "nmpc_diagnostic.json").write_text(json.dumps(R, default=str, indent=1))
    print("\n".join(md))
# Cups_Y1106
