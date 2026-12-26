"""Final manifests for the two frozen controller configurations (no flight):

    python Code/paper/v4g_manifest.py

- canonical V4: Plots/benchmark/addendum_J_v4_manifest.json (unchanged; its LF SHA-256 is re-checked here);
- V4-G (= V4 with gradual heading recovery; implementation name wh_gov, 60 deg): Plots/benchmark/V4G_manifest.json, written here as
  the canonical manifest plus the one declared difference, and Plots/benchmark/V4G_manifest_diff.md with the exact diff.

Checks: every K9 job (addk_design.whgov_jobs) passes v4i_manifest.verify (logging key v4p_log aside) and differs from its canonical-V4 core job only by the
declared difference; the hook's frozen options equal v4i_hooks._attach_wind_heading's defaults plus governor 60 deg.
"""
import hashlib
import inspect
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import addk_design as KD  # noqa: E402
import harness as H  # noqa: E402
import specialised_dev as SP  # noqa: E402
import v4i_hooks as VH  # noqa: E402

OUT = H.ROOT / "Plots" / "benchmark"
CANON = OUT / "addendum_J_v4_manifest.json"
CANON_SHA = "b3b18fad30e97e09e28d764969399edccd6b934e2bc5b72f8d1140e8a89176cb"


def lf_sha(p):
    return hashlib.sha256(Path(p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def git_blob(path):
    return subprocess.run(["git", "rev-parse", f"HEAD:{path}"], capture_output=True, text=True, cwd=str(H.ROOT)).stdout.strip()


def main():
    assert lf_sha(CANON) == CANON_SHA, "canonical V4 manifest changed"
    m = json.loads(CANON.read_text())
    sig = inspect.signature(VH._attach_wind_heading)
    defaults = {k: v.default for k, v in sig.parameters.items() if k != "env"}
    frozen = dict(tau=defaults["tau"], thr=defaults["thr"], rate_deg_s=float(np.degrees(defaults["rate"])), hold=defaults["hold"],
                  hyst=defaults["hyst"], governor_deg=60.0)
    assert (frozen["tau"], frozen["thr"], round(frozen["rate_deg_s"], 9), frozen["hold"], frozen["hyst"]) == (1.0, 0.06, 45.0, False, 1.0)
    cp = dict(m["canonical_pert"])
    cp.pop("wind_heading")
    cp["v4i"] = dict(KD.WH_GOV)
    g = dict(m)
    g.update(
        name="V4-G",
        meaning="canonical frozen V4 with gradual heading recovery (implementation name wh_gov); a separate candidate, never merged into "
                "canonical V4",
        derived_from=dict(manifest=CANON.name, sha256_lf=CANON_SHA),
        definition=m["definition"] + "; harness wind_heading replaced by v4i_hooks wind_heading_r with governor_deg 60",
        canonical_pert=cp,
        difference=dict(removed={"wind_heading": True}, added={"v4i": dict(KD.WH_GOV)},
                        hook="v4i_hooks._attach_wind_heading (exact replica of harness._wind_heading plus the governor option)",
                        frozen_hook_options=frozen,
                        rule="target = wrap(psi + clip(wrap(target - psi), -60 deg, +60 deg)) after the wind-aware target is computed; "
                             "the 45 deg/s rate limit then applies as before; inputs: estimated attitude and observer force only"),
        code=dict(frozen_v4_commit=m["frozen_v4_commit"], v4i_hooks_blob=git_blob("Code/paper/v4i_hooks.py"),
                  harness_blob=git_blob("Code/paper/harness.py"), selected_by="pert key v4i (default off)"),
        evidence=dict(first_test="failed criterion A1 (271 vs 259; bootstrap lower bound -0.9 pp) - verdict unchanged",
                      replication="passed every pre-registered criterion (+6.04 pp; one-sided 5th percentile +4.44 pp), protocol b6a448a",
                      sanity="Plots/envelope/addendum_K9_sanity.json (4 development flights, all bit-identical)"),
    )
    g.pop("study_head", None)
    g["verifier"] = "v4i_manifest.verify(pert) accepts exactly this difference; addk_design.verify_whgov(job)"
    # every K9 job: passes verify and differs from its canonical core job only by the declared difference
    specs = SP.eval_specs()
    core = {(j[2], j[3], j[4], j[5]): j for j in KD.core_jobs(specs) if j[0] == "addk/primary" and j[8].startswith(SP._tag("V4") + "_")}
    wj = KD.whgov_jobs(specs)
    assert len(wj) == len(core) == 1600
    for j in wj:
        KD.verify_whgov(j)                       # v4i_manifest.verify after dropping the logging-only key v4p_log
        c = core[(j[2], j[3], j[4], j[5])]
        a, b = dict(j[7]), dict(c[7])
        assert a.pop("v4i") == KD.WH_GOV and b.pop("wind_heading") is True and a == b and j[6] == c[6] and j[1] == c[1]
    g["k9_jobs_checked"] = len(wj)
    p = OUT / "V4G_manifest.json"
    p.write_text(json.dumps(g, indent=1, default=str) + "\n", encoding="utf-8")
    sha_g = lf_sha(p)
    diff = ["# V4-G manifest and exact difference from canonical V4", "",
            "**V4-G** = canonical frozen V4 with gradual heading recovery. The implementation keeps its name `wh_gov` (60 deg), unchanged. "
            "It is a separate, independently reproducible configuration and is **not** merged into canonical V4.", "",
            f"- Canonical V4 manifest: `{CANON.name}`, SHA-256 (LF) `{CANON_SHA}` (unchanged).",
            f"- V4-G manifest: `{p.name}`, SHA-256 (LF) `{sha_g}` (written by `Code/paper/v4g_manifest.py`).",
            f"- Hook code: `Code/paper/v4i_hooks.py` blob `{g['code']['v4i_hooks_blob']}`; harness blob `{g['code']['harness_blob']}`.", "",
            "## Exact difference of the runtime settings (`canonical_pert`)", "", "```diff",
            " definition:  ours + config.json settings['ours'] + experiments.V4_PERT + handling prior03_w   (unchanged)",
            " config_settings_ours: k_obs 2.8827, wn_gust 8.8835, gust_full 0.0324, zeta 0.8007            (unchanged)",
            "-  \"wind_heading\": true",
            "+  \"v4i\": {\"wind_heading_r\": {\"governor_deg\": 60.0}}",
            "   every other key (yaw_ti 0.5, acc_cap 3.924 = 0.40 g carrying, att_wn 8.8835, cmd_tau 0, pos_ki 4, cap_task, handling",
            "   {prior 0.3, wrist 0.6, ...}) unchanged", "```", "",
            "## Frozen hook options", "",
            "| tau (s) | threshold (weight fraction) | rate (deg/s) | hold | hysteresis | governor (deg) |", "|---|---|---|---|---|---|",
            f"| {frozen['tau']} | {frozen['thr']} | {frozen['rate_deg_s']:.1f} | {frozen['hold']} | {frozen['hyst']} | {frozen['governor_deg']} |", "",
            "Rule: " + g["difference"]["rule"] + ".", "",
            "## Checks", "",
            f"- All {len(wj)} K9 jobs pass `v4i_manifest.verify` and differ from their canonical-V4 core job **only** by the two lines above "
            "(same method, controller parameters and mission fields).",
            "- Replica sanity (`addendum_K9_sanity.json`): the hook with the governor off reproduces two stored canonical-V4 development flights "
            "bit for bit, and with the 60 deg governor reproduces two archived replication flights bit for bit.",
            "- Evidence history kept: the first heading-recovery test failed criterion A1 and that verdict is unchanged; the independent "
            "development replication passed every criterion.", "", "<!-- Cups_Y1106 -->"]
    (OUT / "V4G_manifest_diff.md").write_text("\n".join(diff) + "\n", encoding="utf-8")
    print(json.dumps(dict(canonical_sha=CANON_SHA, v4g_sha=sha_g, k9_jobs=len(wj)), indent=1))


if __name__ == "__main__":
    main()
# Cups_Y1106
