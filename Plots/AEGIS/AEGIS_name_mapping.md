# AEGIS: research name to implementation mapping

**AEGIS — Adaptive Estimation and Gust-resilient Integrated Stabilization.**
Research title: *AEGIS: Payload-Aware Flight Control for Robust Aerial Transportation in Gusty Environments.*

Source identifiers, file names, manifests and raw flight files are **not renamed**; renaming them would break the registered job-list
hashes and bit-for-bit reproduction. This table is the only bridge between the research names and the code.

| Research name | What it is | Implementation identifiers | Manifest (SHA-256, LF) | Where it was evaluated |
|---|---|---|---|---|
| **AEGIS** | The final controller: canonical V4 + gradual heading recovery (60 deg heading-reference governor) | `V4-G` (reports), `wh_gov` (hook option), pert `v4i: {wind_heading_r: {governor_deg: 60.0}}` replacing `wind_heading: true`; hook `Code/paper/v4i_hooks.py::_attach_wind_heading(governor=...)`; K files `ours_V4whgov_*` | `Plots/benchmark/V4G_manifest.json`, `ed16b669...` | Heading first test (development, failed A1), heading replication (development, passed), **Addendum K9 (independent, passed K9.5)** |
| **AEGIS without heading governor** | Canonical frozen V4; the ablation baseline for the governor | `V4` / "canonical V4": method `ours` + `config.json` `settings.ours` + `experiments.V4_PERT` + handling `prior03_w`; frozen commit `a5c377d`; K files `ours_V4_*` | `Plots/benchmark/addendum_J_v4_manifest.json`, `b3b18fad...` | Addendum K (primary, S1, C, D, S-x1, S-dist), Addendum J, fair tuned benchmark, like-for-like battery, envelope study |
| **V4** (historical) | Same as above; used when describing development history | as above | as above | development history |
| **V4 port** (AdaptiveQuadBench) | Port of `V4_PERT` to RotorPy **without** the arm, parcel, reach, weighing, damping, prior or wind heading, with plain inverse allocation | `ours_v4` in `Code/paper/aqb_ours.py` | config SHA `277a442a...` (seed 2026) | AdaptiveQuadBench seeds 42 and 2026. **AEGIS was never evaluated on AdaptiveQuadBench.** |
| V1 (historical deployed) | Earlier deployed controller, 0.40 g cap at all times | `ours_v1` (AQB), `DEPLOYED` (MuJoCo) | - | AdaptiveQuadBench, early studies |

**The single implementation difference between AEGIS and canonical V4** (`V4G_manifest_diff.md`):

```diff
-  "wind_heading": true
+  "v4i": {"wind_heading_r": {"governor_deg": 60.0}}
```

With the governor off, the hook reproduces canonical V4 bit for bit (sanity flights, `addendum_K9_sanity.json`).

## Attribution rules used in every deliverable

- AEGIS results come only from experiments that flew AEGIS: the heading tests (development) and Addendum K9 (independent).
- Results of Addendum K's primary family, Addendum J, the fair benchmark, the battery and the envelope study are **canonical V4**
  results. They are reported as "AEGIS without heading governor (canonical V4)", never as AEGIS results.
- AdaptiveQuadBench results are results of the **V4 port** (a subset of canonical V4's flight controller), never of AEGIS.

## Name-conflict check (Dec 1 2026)

Web searches for "AEGIS" with quadrotor, UAV, multirotor, aerial manipulation and drone control found **no aerial-robotics controller
or framework named AEGIS**. The name is used elsewhere in robotics and engineering, none of it in flight control:

- VLSA / AEGIS: a control-barrier-function safety layer for vision-language-action manipulation models (arXiv 2512.11891, Dec 2025);
- AEGIS: a backup-reflex escalation method for long-horizon manipulation (arXiv 2606.06660, June 2026);
- AEGIS: protocol validation for liquid-handling laboratory robots (arXiv 2607.15620, July 2026);
- the Aegis naval combat system and several counter-drone products (not research controllers).

**Assessment:** no substantial conflict in aerial robotics. To avoid confusion with the manipulation-safety AEGIS works, the report
always gives the full expansion and the title on first use.

<!-- Cups_Y1106 -->
