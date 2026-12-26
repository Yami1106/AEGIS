"""J-A1 item I8 (no flight): freeze and fingerprint the mass-estimation training data and estimator settings, and verify their
separation from the reserved final split (seeds 4000-4009).

    python Code/paper/addj_train_freeze.py     # writes Plots/benchmark/addendum_J_I8_training_freeze.json

Fingerprint: SHA-256 over every training mission of the four priors' train30 sets, in sorted key order, hashing the key and the raw
bytes of every array (recursively through tuples / lists / dicts).
"""
import hashlib
import inspect
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import addj_design as JD  # noqa: E402
import grasp_ml as GM  # noqa: E402
import grasp_ml_eval as GE  # noqa: E402
import harness as H  # noqa: E402


def feed(h, v):
    if isinstance(v, dict):
        for k in sorted(v, key=str):
            h.update(repr(k).encode())
            feed(h, v[k])
    elif isinstance(v, (list, tuple)):
        h.update(f"seq{len(v)}".encode())
        for x in v:
            feed(h, x)
    else:
        a = np.asarray(v)
        if a.dtype.kind == "O":
            h.update(repr(v).encode())
        else:
            h.update(str(a.dtype).encode() + str(a.shape).encode())
            h.update(np.ascontiguousarray(a).tobytes())


def main():
    h = hashlib.sha256()
    per, seeds, n = {}, set(), 0
    for pr in GE.PRIOR_SETS:
        D = GE.data(pr, "train")
        hp = hashlib.sha256()
        for k in sorted(D, key=str):
            for hh in (h, hp):
                hh.update(repr((pr,) + tuple(k)).encode())
                feed(hh, D[k])
            seeds.add(int(k[3]))
            n += 1
        per[pr] = dict(folder=GE.PRIOR_SETS[pr][0], missions=len(D), sha256=hp.hexdigest())
    final = set(GM.SPLITS["final"][0])
    sel = set(GM.SPLITS["test"][0])
    assert final == set(JD.GRASP_SEEDS) == set(range(4000, 4010))
    assert not (seeds & final), "training seeds overlap the final split"
    res = dict(training=dict(split="train30", seeds=f"{min(seeds)}-{max(seeds)}", n_seeds=len(seeds), masses=list(GM.SPLITS["train30"][1]),
                             winds=list(GM.SPLITS["train30"][2]), missions=n, sha256=h.hexdigest(), per_prior=per),
               selection_set=dict(seeds=f"{min(sel)}-{max(sel)}", used_for="model choice in development (residual ridge chosen there)",
                                  overlap_final=sorted(sel & final)),
               final_split=dict(seeds="4000-4009", masses=list(GM.SPLITS["final"][1]), winds=list(GM.SPLITS["final"][2]),
                                priors=list(JD.GRASP_PRIORS), overlap_training=sorted(seeds & final)),
               estimator=dict(function="grasp_ml_eval._residual_ridge", horizons_s=[0.05, 0.10],
                              physics_calibration="np.polyfit(transient_vertical, mass, 1) on the pooled training set",
                              residual_model="ridge on [features, physics estimate] -> mass - physics estimate",
                              lambda_grid=list(inspect.signature(GM.ridge_cv).parameters["lams"].default),
                              model_selection="lambda by 5-fold leave-seed-group-out CV on the training set (folds = np.array_split of the sorted seeds)",
                              conformal="seed-grouped 5-fold CV residuals, folds from np.random.default_rng(0)", output_clip=[0, 1],
                              training="pooled over the four priors (keys prefixed by the prior)"),
               ok=not (seeds & final) and not (sel & final))
    out = H.ROOT / "Plots" / "benchmark" / "addendum_J_I8_training_freeze.json"
    out.write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
# Cups_Y1106
