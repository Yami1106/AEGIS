"""Tracking-error analysis of the specialised benchmark that accounts for selection bias (descriptive, no new flight).

The benchmark table reports median RMSE over each configuration's *completed* missions, so a controller that fails the hard missions
looks better than it is. Here, for V4 vs each tuned configuration:
  (a) common set: missions completed by both, paired median difference with a flight-seed cluster bootstrap 95 % CI;
  (b) failure-inclusive median: failed missions ranked worst (RMSE = +inf), over all 200 missions;
  (c) RMSE up to failure: tracking error over the flown part (t >= 2 s up to the failure time or the end), all missions.
Writes Plots/envelope/specialised_rmse.md / .json.
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import envelope_dev as D  # noqa: E402
import harness as H  # noqa: E402
import score as S  # noqa: E402
import specialised_dev as SP  # noqa: E402


def to_failure(f):
    with np.load(f, allow_pickle=False) as z:
        L = z["log"].astype(float)
        ft, bu = float(z["floor_t"]), bool(z["blew_up"])
    if not len(L):
        return np.nan
    t_f = S.fail_time(L, ft, bu, dist=1.0)
    keep = (L[:, 0] >= 2.0) & (L[:, 0] <= (t_f if t_f is not None else np.inf))
    e = np.linalg.norm(L[keep, 1:4] - L[keep, 4:7], axis=1)
    return float(np.sqrt(np.mean(e ** 2))) * 100 if len(e) else np.nan


def files(name, spec):
    m = spec[0]
    return [H.OUT / "special/eval" / f"{H.stem(m, tr, D.MKEY[ms], sd, w, f'{SP._tag(name)}_m{int(round(ms * 1000))}')}.npz"
            for w in SP.EVAL_WINDS for tr in D.TRAJS for ms in D.MASSES for sd in SP.EVAL_SEEDS]


def boot_median_diff(a, b, cl, n=2000, seed=0):
    rng = np.random.default_rng(seed)
    keys = np.unique(cl)
    idx = {k: np.nonzero(cl == k)[0] for k in keys}
    out = []
    for _ in range(n):
        s = np.concatenate([idx[k] for k in rng.choice(keys, len(keys))])
        out.append(np.median(b[s]) - np.median(a[s]))
    return np.percentile(out, [2.5, 97.5])


def main():
    specs = SP.eval_specs()
    rows = {k: SP.eval_rows(k, s) for k, s in specs.items()}
    tf = {k: np.array([to_failure(f) for f in files(k, s)]) for k, s in specs.items()}
    v = rows["V4"]
    rv = np.array([r["rmse"] for r in v])
    cl = np.array([r["fs"][0] for r in v])
    inf_med = lambda x: float(np.median(np.where(np.isfinite(x), x, np.inf)))
    md = ["# Tracking error in the specialised benchmark, corrected for selection bias (development seeds 350-354)", "",
          "Benchmark table RMSE = median over each configuration's own completed missions (biased towards controllers that fail the hard "
          "missions). Here: (a) missions completed by **both** V4 and the competitor, paired, with a flight-seed cluster bootstrap 95 % CI "
          "(clusters span gust levels, so wider than a mission-level bootstrap); (b) median over all 200 missions with failures ranked worst; "
          "(c) RMSE over the flown part up to failure, all missions. RMSE in cm, t >= 2 s.", "",
          "| Configuration | Both completed | V4 / competitor median (a) | Competitor - V4 [95 % CI] | Failure-inclusive median V4 / competitor (b) | "
          "Up-to-failure median V4 / competitor (c) |", "|---|---|---|---|---|---|"]
    out = {}
    for k in specs:
        if k == "V4":
            continue
        rc = np.array([r["rmse"] for r in rows[k]])
        both = np.isfinite(rv) & np.isfinite(rc)
        a, b = rv[both], rc[both]
        lo, hi = boot_median_diff(a, b, cl[both])
        fb = (inf_med(rv), inf_med(rc))
        fc = (float(np.nanmedian(tf["V4"])), float(np.nanmedian(tf[k])))
        out[k] = dict(n_both=int(both.sum()), v4=float(np.median(a)), comp=float(np.median(b)), diff=float(np.median(b) - np.median(a)),
                      ci=[float(lo), float(hi)], fail_incl=fb, to_failure=fc)
        fmt = lambda x: "inf (> half failed)" if not np.isfinite(x) else f"{x:.1f}"
        md.append(f"| {k} | {both.sum()} | {np.median(a):.1f} / {np.median(b):.1f} | {np.median(b) - np.median(a):+.1f} [{lo:+.1f}, {hi:+.1f}] | "
                  f"{fmt(fb[0])} / {fmt(fb[1])} | {fc[0]:.1f} / {fc[1]:.1f} |")
    md += ["", "<!-- Cups_Y1106 -->"]
    (D.PLOTS / "specialised_rmse.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (D.PLOTS / "specialised_rmse.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
# Cups_Y1106
