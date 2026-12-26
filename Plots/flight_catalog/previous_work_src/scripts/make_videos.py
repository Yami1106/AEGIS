"""Make one easy-to-read result video per test case (2-D and 3-D) + an HTML report.

    python scripts/make_videos.py                          # all cases, all robots
    python scripts/make_videos.py --variants 3d --cases nonparam_fast
variants: 2d (planar H-frame), 3d (3-D H-frame), team (team drone + 4-DoF arm, 3-D)
Outputs: results/videos/<variant>_<case>.mp4, poster PNGs, and results/index.html
"""
import argparse
import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

OUT = ROOT / "results" / "videos"
COL = {"nominal": (95, 150, 240), "dob": (245, 165, 40), "rl": (175, 110, 245), "single": (150, 150, 155)}

BASE = dict(payload=0.2, stiffness=8e3, damping_ratio=0.5, v_approach=0.15, wall_tilt=0.0, gap0=0.5,
            payload_jump=None, wall_yaw=0.0, yaw0=0.0)

STD3 = [("Nominal controller", "nominal", "full", "nominal"), ("Disturbance observer", "dob", "full", "dob"),
        ("RL + sensor array", "RL", "full", "rl")]

CASES = {
    "param_slow": dict(
        title="Heavy payload (slow parametric error)",
        what="The arm carries 0.45 kg instead of the 0.2 kg the controller's model assumes.",
        watch="Does the drone still push with 5 N and keep the probe straight?",
        params=dict(BASE, payload=0.45, wall_tilt=0.05, wall_yaw=0.08), methods=STD3),
    "param_fast": dict(
        title="Payload jumps mid-inspection (sudden parametric error)",
        what="Payload is 0.1 kg, then suddenly becomes 0.45 kg at t = 3 s while pressing on the wall.",
        watch="Watch the force trace at t = 3 s: who keeps the reading valid?",
        params=dict(BASE, payload=0.1, v_approach=0.2, payload_jump=(3.0, 0.45), wall_yaw=-0.06), methods=STD3),
    "nonparam_slow": dict(
        title="Soft, bouncy surface (slow non-parametric error)",
        what="Very compliant, lightly damped surface (2 kN/m) - the probe sinks in and rebounds.",
        watch="Count the bounces (orange 'BOUNCED OFF') before a steady reading.",
        params=dict(BASE, stiffness=2e3, damping_ratio=0.15, wall_tilt=-0.06), methods=STD3),
    "nonparam_fast": dict(
        title="Stiff wall, fast approach (fast non-parametric error)",
        what="Hard steel-like wall (30 kN/m), approach at 0.45 m/s - a hard impact is unavoidable.",
        watch="Classical controllers bounce off repeatedly; does anyone settle into a valid reading?",
        params=dict(BASE, stiffness=3e4, damping_ratio=0.15, v_approach=0.45, gap0=0.6, wall_yaw=0.05), methods=STD3),
    "ood": dict(
        title="Outside the training range (generalisation)",
        what="Heavier payload (0.5 kg), stiffer wall (50 kN/m), faster approach (0.52 m/s), more tilt - never seen in training.",
        watch="Does the learned correction still help on conditions it was not trained on?",
        params=dict(BASE, payload=0.5, stiffness=5e4, damping_ratio=0.09, v_approach=0.52, wall_tilt=0.15,
                    wall_yaw=0.19, yaw0=-0.2, gap0=0.6), methods=STD3),
    "sensor_array": dict(
        title="Why the sensor array matters: tilted (and turned) wall",
        what="The wall is tilted 8° (and turned 10° in 3-D). Same controller with ONE ToF sensor vs the full array.",
        watch="With one beam the probe cannot line up with the wall (tilt stays > 3°), so no reading is ever valid.",
        params=dict(BASE, wall_tilt=0.14, wall_yaw=0.17, yaw0=-0.1),
        methods=[("Single ToF sensor", "nominal", "single_tof", "single"),
                 ("Full sensor array", "nominal", "full", "nominal"),
                 ("RL + sensor array", "RL", "full", "rl")]),
}


VARIANTS = {
    "2d": dict(dim=2, robot="hframe", rl="rl_array", tag="2-D"),
    "3d": dict(dim=3, robot="hframe", rl="rl3d_array", tag="3-D"),
    "team": dict(dim=3, robot="team", rl="rlteam_array", tag="3-D team robot"),
}


def record(variant, label, method, head, params, seed, frame_every=3):
    from acrl.rollout import summarize
    from acrl.viz import SceneRenderer, classify, draw_panel
    from scripts.evaluate import env_for, make_method

    controller, obs_set, policy = make_method(method)
    dim = VARIANTS[variant]["dim"]
    env_cls = env_for(dim, VARIANTS[variant]["robot"])

    def make_env():
        return env_cls(controller=controller, obs_set=obs_set, head=head, params=params)

    # pass 1: find where the probe touches, so the painted target sits at the inspection point
    env = make_env()
    obs, _ = env.reset(seed=seed)
    touch, best = None, (1e9, None)
    while True:
        obs, r, te, tr, info = env.step(np.zeros(2) if policy is None else policy(obs))
        tip = env.data.geom_xpos[env.id_tip] + 0.012 * env.data.xmat[env.model.body("probe").id].reshape(3, 3)[:, 0]
        if touch is None and info["force_true"] > 0.5:
            touch = tip.copy()
        if info["gap_true"] < best[0]:
            best = (info["gap_true"], tip.copy())
        if te or tr:
            break
    target = touch if touch is not None else best[1]

    # pass 2: same seed => same episode, now rendered
    env = make_env()
    rend = SceneRenderer(env)
    rend.set_target(target)
    obs, info = env.reset(seed=seed)
    rend.reset()
    keys = ("t", "force_true", "force_meas", "gap_true", "tilt", "valid")
    tr_ = {k: [] for k in keys + ("d_F", "d_tau", "phase")}
    panels, total_r, valid_s, peak, touched = [], 0.0, 0.0, 0.0, False
    touching, release, bounces = False, 0, 0  # every touch -> release counts as a bounce
    color = COL[label[1]]
    while True:
        obs, r, te, trunc, info = env.step(np.zeros(2) if policy is None else policy(obs))
        total_r += r
        for k in keys:
            tr_[k].append(info[k])
        tr_["d_F"].append(info["d_hat"][0])
        tr_["d_tau"].append(info["d_hat"][1])
        tr_["phase"].append(info["phase"])
        valid_s += env.dt * info["valid"]
        peak = max(peak, info["peak_force_step"])
        touched_now = info["force_true"] > 0.5
        if touched_now:
            touching, release = True, 0
        elif touching and info["force_true"] < 0.05:
            release += 1
            if release >= 3:
                touching, bounces = False, bounces + 1
        if env.steps % frame_every == 0 or te:
            state = classify(info, touched, crashed=te)
            main, inset = rend.render(state, dim)
            live = dict(force=info["force_true"], tilt_deg=np.rad2deg(abs(info["tilt"])), valid_s=valid_s, peak=peak, t=info["t"])
            panels.append(np.asarray(draw_panel(main, inset, label[0], color, state, live, inset_right=dim == 3)))
        touched = touched or touched_now
        if te or trunc:
            break
    rend.close()
    trace = {k: np.asarray(v, dtype=float) for k, v in tr_.items()}
    m = summarize(trace, info, env.f_ref, bool(te), total_r)
    m["valid_s"] = valid_s
    m["contact_losses"] = bounces
    return dict(panels=panels, trace=trace, metrics=m)


def make_case(variant, case, seed=3, fps=30):
    import imageio.v2 as imageio
    from PIL import Image

    from acrl.viz import draw_header, draw_scorecard, draw_timeline

    spec = CASES[case]
    V = VARIANTS[variant]
    params = dict(spec["params"])
    if V["dim"] == 2:
        params.pop("wall_yaw"), params.pop("yaw0")
    methods = [(lab, V["rl"] if meth == "RL" else meth, head, ck) for lab, meth, head, ck in spec["methods"]]
    runs = [record(variant, (lab, ck), meth, head, params, seed) for lab, meth, head, ck in methods]

    W = 640 * len(runs)
    n = max(len(r["panels"]) for r in runs)
    dt_frame = 0.03
    t_end = 6.0
    series = [(lab, COL[ck], r["trace"]["t"], r["trace"]["force_true"], r["trace"]["valid"])
              for (lab, _, _, ck), r in zip(methods, runs)]
    short = [(s[0].replace("Disturbance observer", "DOB").replace("Nominal controller", "Nominal"),) + s[1:] for s in series]
    title = f"{V['tag']} | {spec['title']}"
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{variant}_{case}.mp4"
    w = imageio.get_writer(path, fps=fps, codec="libx264", quality=7, pixelformat="yuv420p", macro_block_size=16)
    last = None
    for i in range(n):
        t_now = (i + 1) * dt_frame
        head = draw_header(W, 84, title, f"{spec['what']}   Watch: {spec['watch']}", t_now, "≈ real time")
        row = np.concatenate([r["panels"][min(i, len(r["panels"]) - 1)] for r in runs], axis=1)
        tl = draw_timeline(W, 220, short, t_now, t_end)
        frame = np.concatenate([np.asarray(head), row, np.asarray(tl)], axis=0)
        w.append_data(frame)
        last = frame
        if i == int(2.6 / dt_frame):
            Image.fromarray(frame).save(OUT / f"{variant}_{case}_moment.png")
    rows = [(lab, COL[ck], r["metrics"]) for (lab, _, _, ck), r in zip(methods, runs)]
    ok = [lab for lab, _, mtr in rows if mtr["success"]]
    best = max(rows, key=lambda x: (x[2]["success"], x[2]["valid_s"]))[0]
    if not ok:
        verdict = "No method got a valid reading in this case."
    elif len(ok) == 1:
        verdict = f"Only '{ok[0]}' achieved a valid inspection reading."
    else:
        verdict = f"Longest valid reading: '{best}'."
    card = np.asarray(draw_scorecard(Image.fromarray(last), title, rows, verdict))
    for _ in range(int(3.5 * fps)):
        w.append_data(card)
    w.close()
    Image.fromarray(card).save(OUT / f"{variant}_{case}_score.png")
    return dict(variant=variant, case=case, video=path.name, rows=[(lab, {k: (float(v) if not isinstance(v, bool) else v)
                                                              for k, v in mtr.items()}) for lab, _, mtr in rows], verdict=verdict)


def write_html(results):
    res_dir = ROOT / "results"

    def eval_table(variant):
        f = res_dir / {"2d": "eval.csv", "3d": "eval_3d.csv", "team": "eval_team.csv"}[variant]
        if not f.exists():
            return ""
        rows = list(csv.DictReader(open(f)))
        conds = list(dict.fromkeys(r["condition"] for r in rows))
        meths = list(dict.fromkeys(r["method"] for r in rows))
        h = "<table><tr><th>success rate</th>" + "".join(f"<th>{m}</th>" for m in meths) + "</tr>"
        for c in conds:
            vals = {r["method"]: float(r["success"]) for r in rows if r["condition"] == c}
            top = max(vals.values())
            h += f"<tr><td>{c}</td>" + "".join(
                f"<td class='{'best' if vals[m] == top and top > 0 else ''}'>{vals[m]:.0%}</td>" for m in meths) + "</tr>"
        return h + "</table>"

    heads = {"2d": "2-D simulation (planar H-frame drone)",
             "3d": "3-D simulation (H-frame drone, 1-DoF arm)",
             "team": "3-D simulation: team drone + 4-DoF arm (team/aerial_manipulator_custom.xml, team SE(3) controller)"}
    sec = ""
    for variant in VARIANTS:
        items = [r for r in results if r["variant"] == variant]
        if not items:
            continue
        sec += f"<h2>{heads[variant]}</h2>"
        tbl = eval_table(variant)
        if tbl:
            sec += f"<p class='muted'>Success rate over 20 random episodes per condition (at least 1 s continuous valid reading):</p>{tbl}"
        for r in items:
            spec = CASES[r["case"]]
            cells = "".join(
                f"<tr><td>{lab}</td><td class='{'ok' if m['success'] else 'bad'}'>{'SUCCESS' if m['success'] else ('CRASHED' if m['crashed'] else 'FAILED')}</td>"
                f"<td>{m['valid_s']:.1f} s</td><td>{m['peak_force']:.0f} N</td><td>{m['contact_losses']:.0f}</td></tr>"
                for lab, m in r["rows"])
            sec += (f"<section><h3>{spec['title']}</h3>"
                    f"<p><b>What is tested:</b> {spec['what']}<br><b>What to watch:</b> {spec['watch']}</p>"
                    f"<video controls preload='metadata' poster='videos/{r['variant']}_{r['case']}_moment.png' src='videos/{r['video']}'></video>"
                    f"<table><tr><th>method</th><th>result</th><th>valid reading time</th><th>peak impact</th><th>bounces</th></tr>{cells}</table>"
                    f"<p class='verdict'>{r['verdict']}</p></section>")
    html = f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Aerial Contact Inspection Results</title>
<style>
body{{font-family:Segoe UI,Arial,sans-serif;background:#12161e;color:#e6e9ef;max-width:1400px;margin:0 auto;padding:16px}}
h1{{margin-bottom:4px}} h2{{border-bottom:1px solid #333a48;padding-bottom:6px;margin-top:40px}}
section{{background:#1a1f2a;border-radius:10px;padding:14px 18px;margin:18px 0}}
video{{width:100%;border-radius:6px;background:#000}}
table{{border-collapse:collapse;margin:10px 0}} td,th{{padding:6px 14px;border-bottom:1px solid #2c3342;text-align:left}}
.ok{{color:#4cd07d;font-weight:700}} .bad{{color:#ff6b5e;font-weight:700}} .best{{color:#4cd07d;font-weight:700}}
.verdict{{color:#ffe08a;font-weight:600}} .muted{{color:#9aa3b2}}
.legend span{{display:inline-block;margin-right:18px}}
</style></head><body>
<h1>Learned model correction for aerial contact inspection</h1>
<p class="muted">Drone + arm presses an NDT probe on a wall. Goal: 5 N ± 1 N, probe within 3° of perpendicular, for at least 1 s.</p>
<p class="legend"><span>Probe tip colour: <b style="color:#9aa">grey</b> approaching, <b style="color:#ff4433">red</b> impact,
<b style="color:#ffb31a">amber</b> touching, <b style="color:#33ee66">green</b> valid reading, <b style="color:#ff7a1a">orange</b> bounced off</span>
<span><b style="color:#ff4433">Red arrow</b> = contact force</span><span><b style="color:#ffd21a">Yellow lines</b> = ToF beams</span></p>
{sec}
</body></html>"""
    (res_dir / "index.html").write_text(html, encoding="utf-8")


def _job(a):
    return make_case(*a)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variants", nargs="+", default=list(VARIANTS), choices=list(VARIANTS))
    ap.add_argument("--cases", nargs="+", default=list(CASES))
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    jobs = [(v, c) for v in args.variants for c in args.cases]
    with ProcessPoolExecutor(args.workers) as ex:
        results = list(ex.map(_job, jobs))
    for r in results:
        print(f"{r['variant']:5s} {r['case']:14s} " + " | ".join(
            f"{lab}: {'OK' if m['success'] else 'x'} {m['valid_s']:.1f}s pk{m['peak_force']:.0f}" for lab, m in r["rows"]))
    # merge with any previous results so the report always lists every video made
    import json
    store = ROOT / "results" / "videos" / "results.json"
    old = [r for r in (json.loads(store.read_text()) if store.exists() else []) if "variant" in r]
    keep = {(r["variant"], r["case"]): r for r in old}
    keep.update({(r["variant"], r["case"]): r for r in results})
    merged = sorted(keep.values(), key=lambda r: (list(VARIANTS).index(r["variant"]), list(CASES).index(r["case"])))
    store.write_text(json.dumps(merged, indent=1))
    write_html(merged)
    print(f"wrote {ROOT / 'results' / 'index.html'}")


if __name__ == "__main__":
    main()
