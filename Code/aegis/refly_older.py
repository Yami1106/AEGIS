"""Fly again any catalogued flight that Code/aegis/flight_catalog.py `refly` cannot: the older studies and the general benchmark.

Those flights stored no settings, and most need the code of their own date. This script takes the settings from the file name, extracts
the right commit into a temporary folder, flies the flight there and compares the log with the fingerprint in Plots/flight_catalog/.

    <aerial-contact python> Code/aegis/refly_older.py                      # list the families
    <aerial-contact python> Code/aegis/refly_older.py extra_reach_flights --limit 2
    <aerial-contact python> Code/aegis/refly_older.py paper/benchmark/nmpc_t10_loaded_s20007 --out ../Capstone_local_files

--limit picks an even spread of the matching flights. With --out the .npz files are kept under their original relative path.
"""
import argparse
import csv
import gzip
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CAT, MODELS = ROOT / "Plots" / "flight_catalog", ROOT / "Code" / "paper" / "models" / "trained_inputs"
HERE = "HEAD"
FAMILIES = {                                                # catalog path prefix -> commit that reproduces it
    "armature_damping_flights/": HERE, "ablation_flights/": HERE, "baseline_damp_flights/": HERE, "neural_fly/flights/": HERE,
    "proof_extra/": HERE, "extra_wind_aware_flights/": "archive/arm-as-tail",
    "extra_payload_aware_flights/": "archive/analytical_method", "extra_reach_flights/": "archive/analytical_method",
    "extra_robustness_flights/": "archive/analytical_method", "extra_l1_flights/": "archive/analytical_method",
    "extra_unknown_weight_flights/": "archive/analytical_method", "analytical_method_flights/": "archive/analytical_method",
    "Analytic_vs_Bayes_Calibrated/": "archive/analytic-vs-bayesian-estimate",
    "Analytic_vs_Bayes_Realistic/": "archive/analytic-vs-bayesian-estimate",
    "Analytic_vs_Bayes/": "archive/analytic-vs-bayesian-estimate",
    "paper/benchmark/": "bba8a77", "paper/w1_dev/": "archive/experimental/whole-body-control",
}
WIND = r"(.+)_w([\d.]+)_(line|zigzag)_([\d.]+)kg_seed(\d+)"
CALM = r"(.+)_(line|zigzag)_([\d.]+)kg_seed(\d+)"


def commit_of(path):
    if "/tune_alloc_defect" in path:                         # W1 runs made before each of its two allocation fixes
        return "3f83a67" if "defect2/" in path else "01789fc"
    if re.search(r"\+tdo", path):                           # the torque-observer variants came one commit later
        return "fb5490d"
    return next((c for p, c in FAMILIES.items() if path.startswith(p)), None)


def catalog(text):
    for f in sorted(CAT.glob("*.csv.gz")):
        with gzip.open(f, "rt", encoding="utf-8") as h:
            for r in csv.DictReader(h):
                if text in r["path"] and commit_of(r["path"]) and (r["config"] == "" or "/w1_dev/" in r["path"]):
                    yield r


def checkout(commit, base):
    """<base>/<commit>/repo + the trained inputs where that code looks for them (its sibling Capstone_local_files)."""
    d = base / re.sub(r"\W", "_", commit)
    if not d.exists():
        (d / "repo").mkdir(parents=True)
        tar = d / "code.tar"
        subprocess.run(["git", "-C", str(ROOT), "archive", "-o", str(tar), commit, "Code", "Plots"], check=True)
        with tarfile.open(tar) as t:
            t.extractall(d / "repo", [m for m in t if not m.name.endswith((".mp4", ".pptx", ".png", ".gif"))], filter="data")
        tar.unlink()
        shutil.copytree(MODELS, d / "Capstone_local_files", dirs_exist_ok=True)
    return d / "repo"


def fly(path, repo, out):
    """Runs inside the child process. Writes the flight into out / <file name>."""
    code = repo / "Code"
    sys.path[:0] = [str(code), str(code / "paper")]
    top, name = path.split("/")[0], Path(path).stem
    m = lambda rx: re.fullmatch(rx, name).groups()
    settings = lambda *fs: {k: v for f in fs for k, v in json.loads((repo / "Plots" / f).read_text()).items()}
    if top in ("armature_damping_flights", "ablation_flights", "baseline_damp_flights"):
        import armature_damping as A
        import numpy as np
        v, w, tr, load, seed = m(WIND)
        job, S = (tr, float(load), int(seed), float(w)), settings("armature_settings.json")
        if top == "baseline_damp_flights":                  # the deck's baseline settings, with our arm damping added
            import neural_fly as N
            env = N.make_env(v.removesuffix("_damp"), *job, S)
        else:
            v = {"damp_m0.5": "damp_m05"}.get(v, v)
            v = re.sub(r"_(a|wc|fc|ki|zeta)([\d.]+)", r",\1=\2", v)
            lim = re.search(r"_fmax([\d.]+)$", v)            # rotor-limit variants (Code/proof_figures.py lists the source)
            if lim:
                v = v[:lim.start()]
                import real_sim
                real_sim.F_ROTOR_MAX = float(lim[1])
            env = A.make_env(v, *job, S)
        np.savez_compressed(out / f"{name}.npz", log=env.run()[0], crashed=env.stats["crashed"])
    elif top == "neural_fly":
        import neural_fly as N
        v, w, tr, load, seed = m(WIND)
        N.FLIGHTS = out
        v = re.sub(r"_(a|wc|fc|ki|q|ks)([\d.]+)", r",\1=\2", v)
        N.fly((v, tr, float(load), int(seed), float(w), settings("armature_settings.json", "neural_fly_settings.json")))
    elif top == "proof_extra":
        import proof_extra as P
        kind, v, w, tr, load, seed = m(r"(floor|sweep|nocut)_(.+?)(?:_w([\d.]+))?_(line|zigzag)_([\d.]+)kg_seed(\d+)")
        P.OUT = out
        getattr(P, f"fly_{kind}")((v, tr, float(load), int(seed)) + ((float(w),) if w else ()))
    elif top == "extra_wind_aware_flights":
        import extra_wind_aware as A
        A.FLIGHTS = out
        v, w, tr, load, seed = m(WIND)
        A.fly((v, tr, float(load), int(seed), float(w)))
    elif top in ("extra_payload_aware_flights", "extra_reach_flights"):
        d = re.search(r"/D([\d.]+)/", path)                 # centre-of-mass limit variants
        if d:
            os.environ["CAPSTONE_D_LIM"] = d[1]
        A = __import__(top.removesuffix("_flights"))
        A.FLIGHTS = out
        v, tr, load, seed = m(CALM)
        A.fly((v, tr, float(load), int(seed)))
    elif top == "extra_robustness_flights":
        import extra_robustness as A
        A.FLIGHTS = out
        case, w, d, sc, load, seed = m(r"(.+)_w([\d.]+)_d([-\d.]+)_(.+)_([\d.]+)kg_seed(\d+)")
        A.fly((case, float(w), float(d), sc, float(load), int(seed)))
    elif top == "extra_l1_flights":
        import extra_l1 as A
        a, wc, v, w, sc, load, seed = m(r"(?:a([\d.]+)_wc([\d.]+)_)?(.+?)_w([\d.]+)_(.+)_([\d.]+)kg_seed(\d+)")
        S = settings("extra_l1_settings.json")              # test flights use the chosen setting and carry no prefix
        l1, tag = ((float(a), float(wc)), f"a{a}_wc{wc}_") if a else ((S["a"], S["w_c"]), "")
        A.fly((v, float(w), sc, float(load), int(seed), l1, tag, str(out)))
    elif top in ("analytical_method_flights", "Analytic_vs_Bayes_Calibrated", "Analytic_vs_Bayes_Realistic"):
        A = __import__("real_compare" if "Realistic" in top else "calib_compare")
        A.FLIGHTS = out
        sc, load, v, seed = m(r"(.+?)_([\d.]+)kg_(.+)_seed(\d+)")
        A.fly((sc, float(load), v, int(seed)))
    elif top == "Analytic_vs_Bayes":
        import estimate_compare as A
        A.FLIGHTS = out
        sc, load, v, seed = m(r"(.+?)_([\d.]+)kg_(.+)_seed(\d+)")
        A.fly((sc, float(load), v, int(seed)))
    elif top == "extra_unknown_weight_flights":
        import extra_unknown_weight as A
        A.FLIGHTS = out
        sc, seed = m(r"(.+)_seed(\d+)")
        A.fly((sc, int(seed)))
    elif "/benchmark/" in path:
        import benchmark as B
        B.OUT = out
        ctrl, test, cfg, seed = m(r"(.+)_t(\d+)_(\w+?)_s(\d+)")
        jobs = [(ctrl, t, cfg, int(seed) - b) for t in (int(test), test, f"t{test}") for b in range(20000, 25000, 1000)]
        def named(j):
            try:
                return B.stem(*j) == name
            except Exception:                                # an index outside that seed block
                return False
        B.fly(next(j for j in jobs if named(j)))
    elif "/w1_dev/" in path:                                 # the W1 study: settings from the catalog, code of its own branch
        import harness as H
        import numpy as np
        with gzip.open(CAT / "paper.csv.gz", "rt", encoding="utf-8") as h:
            r = next(x for x in csv.DictReader(h) if x["path"] == path)
        with gzip.open(CAT / "configs.json.gz", "rt", encoding="utf-8") as h:
            c = json.load(h)[int(r["config"])]
        o = H.fly(r["method"].split("_")[0], r["traj"], float(r["load"]), int(r["seed"]), float(r["wind"]),
                  c["params"], c["pert"])
        np.savez_compressed(out / f"{name}.npz", params=json.dumps(c["params"]), pert=json.dumps(c["pert"]), **o)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("text", nargs="?")
    p.add_argument("--limit", type=int, default=2)
    p.add_argument("--out", type=Path)
    p.add_argument("--child", nargs=2, help=argparse.SUPPRESS)
    a = p.parse_args()
    if a.child:
        return fly(a.text, Path(a.child[0]), Path(a.child[1]))
    if not a.text:
        return print("\n".join(f"{k:34s} code: {v}" for k, v in FAMILIES.items()))
    sys.path.insert(0, str(Path(__file__).parent))
    import numpy as np
    from flight_catalog import log_sha
    rows = list(catalog(a.text))
    rows = rows[::max(1, -(-len(rows) // a.limit))][:a.limit]
    same = 0
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        for r in rows:
            repo, out = checkout(commit_of(r["path"]), Path(tmp)), Path(tmp) / "out"
            out.mkdir(exist_ok=True)
            env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")
            c = subprocess.run([sys.executable, "-X", "utf8", __file__, r["path"], "--child", str(repo), str(out)], env=env,
                               capture_output=True, text=True, encoding="utf-8")
            f = out / Path(r["path"]).name
            if not f.exists():
                print(json.dumps({"path": r["path"], "exit": c.returncode, "error": (c.stderr or c.stdout).strip()[-300:]}), flush=True)
                continue
            z = np.load(f)
            ok = log_sha(z["log"] if "log" in z.files else z["est"]) == r["log_sha256"]
            same += ok
            print(json.dumps({"path": r["path"], "identical": bool(ok)}), flush=True)
            if a.out:
                (a.out / r["path"]).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, a.out / r["path"])
    print(f"{same} of {len(rows)} bit-identical")


if __name__ == "__main__":
    main()
# Cups_Y1106
