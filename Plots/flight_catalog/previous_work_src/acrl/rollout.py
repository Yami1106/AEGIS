"""Episode rollout + the metrics from the proposal."""
from __future__ import annotations

import numpy as np


def run_episode(env, policy=None, seed=None, record_frames=False, frame_every=2):
    """policy: callable obs -> action, or None (zero action).

    Returns (metrics dict, trace dict of arrays, frames list).
    """
    obs, info = env.reset(seed=seed)
    keys = ("t", "force_true", "force_meas", "gap_true", "gap_est", "tilt", "tilt_est", "z", "x", "pitch", "valid")
    trace = {k: [] for k in keys + ("d_F", "d_tau", "phase")}
    frames = []
    total_r, crashed = 0.0, False
    while True:
        a = np.zeros(2) if policy is None else policy(obs)
        obs, r, term, trunc, info = env.step(a)
        total_r += r
        for k in keys:
            trace[k].append(info[k])
        trace["d_F"].append(info["d_hat"][0])
        trace["d_tau"].append(info["d_hat"][1])
        trace["phase"].append(info["phase"])
        if record_frames and env.steps % frame_every == 0:
            frames.append(env.render())
        if term or trunc:
            crashed = bool(term)
            break
    trace = {k: np.asarray(v, dtype=float) for k, v in trace.items()}
    metrics = summarize(trace, info, env.f_ref, crashed, total_r)
    return metrics, trace, frames


def summarize(trace, info, f_ref, crashed, total_r):
    ep = info["ep"]
    f = trace["force_true"]
    in_contact = f > 0.5
    first = np.argmax(in_contact) if in_contact.any() else len(f)
    hold = slice(min(first + 50, len(f)), len(f))  # skip the first 0.5 s after touchdown
    f_hold = f[hold]
    # longest continuous valid stretch (seconds)
    best = run = 0
    for v in trace["valid"]:
        run = run + 1 if v else 0
        best = max(best, run)
    dt = trace["t"][1] - trace["t"][0] if len(trace["t"]) > 1 else 0.01
    return dict(
        crashed=crashed,
        reward=total_r,
        peak_force=ep["peak_force"],
        contact_losses=ep["losses"],
        force_rmse=float(np.sqrt(np.mean((f_hold - f_ref) ** 2))) if len(f_hold) else np.nan,
        tilt_rms_deg=float(np.rad2deg(np.sqrt(np.mean(trace["tilt"][hold] ** 2)))) if len(f_hold) else np.nan,
        valid_frac=float(np.mean(trace["valid"])),
        longest_valid_s=best * dt,
        success=bool(best * dt >= 1.0 and not crashed),  # >= 1 s continuous valid reading
        time_to_contact=float(trace["t"][first]) if first < len(f) else np.nan,
    )
