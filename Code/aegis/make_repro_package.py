"""Build the AEGIS reproducibility packages (no raw flight data copied; references and checksums only).

    <aerial-contact python> Code/aegis/make_repro_package.py

Compact (submission):  Plots/AEGIS/AEGIS_Reproducibility_Package.zip
    all tracked Code/ (frozen AEGIS and canonical V4, competitors, runners, analyses, figure scripts), configuration manifests,
    tuned competitor settings, registered protocols and amendments, final result tables, environment specifications, raw-data
    checksum index, REPRODUCE.md.
Archival (complete):   ../Capstone_local_files/AEGIS_Reproducibility_Archive.zip  (kept outside the repository)
    compact + every development / validation report folder + the per-file SHA-256 list of the raw flight data.
"""
import hashlib
import json
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT.parent / "Capstone_local_files"
A = ROOT / "Plots" / "AEGIS"
PY = r"C:\Users\Yami\.venvs\aerial-contact\Scripts\python.exe"

REPRODUCE = """# AEGIS reproducibility package

**Controller identity.** AEGIS = canonical V4 + gradual heading recovery (implementation `wh_gov`, 60 deg). The single runtime difference
is `"wind_heading": true` -> `"v4i": {"wind_heading_r": {"governor_deg": 60.0}}`. Manifests: `Plots/benchmark/V4G_manifest.json`
(AEGIS, SHA-256 LF ed16b669...) and `Plots/benchmark/addendum_J_v4_manifest.json` (canonical V4, b3b18fad...). Name mapping:
`Plots/AEGIS/AEGIS_name_mapping.md`. Internal identifiers are unchanged so that job-list hashes and bit-for-bit reproduction hold.

## Environment
- Flights: Python 3.14.6 + MuJoCo 3.16.0 (`env/aerial_contact_pip_freeze.txt`). Bit-for-bit reproduction needs this build; another
  MuJoCo build flips about 10 of 120 outcomes.
- AdaptiveQuadBench: commit d4c2738, RotorPy 07e6e2c (`env/aqb_pip_freeze.txt`, `env/aqb_requirements_pinned.txt`); MPC and L1-MPC run in
  WSL with acados (`env/aqb_pip_freeze_wsl.txt`).
- Raw flight files (about 215,000 `.npz`) are not included. `Plots/AEGIS/AEGIS_raw_data_index.json` gives each folder's file count and
  digest; the archival package lists every file's SHA-256.

## Reproducing each principal claim
| Claim | Command (repository root, archive interpreter) | Output |
|---|---|---|
| K primary, S1, C, D (canonical V4) | `Code/paper/addk_run.py --launch` then `Code/paper/addk_analysis.py` | `Plots/envelope/addendum_K_analysis.md` |
| K9: AEGIS vs V4 and competitors | `Code/paper/addk_run.py --launch --whgov`, then the analysis above | same file, section K9 |
| Validity gates | `Code/paper/addk_run.py --launch --gates-only` | `Plots/envelope/addendum_K_gates.json` |
| J (HJ1, HJ1b, HJ1c, HJ3, HJ4) | `Code/paper/addj_run.py run --launch`, then `Code/paper/addj_analysis.py test` | `Plots/benchmark/addendum_J_results.md` |
| AdaptiveQuadBench seed 2026 | `Code/paper/aqb_eval.py cells|when2fail|delay|report --seed 2026` (AQB venv) | `Plots/benchmark/independent_benchmark_aqb_seed2026.md` |
| Heading replication (development) | `Code/paper/v4i_hrep.py` | `Plots/medium_payload/heading_replication_results.md` |
| Pre-registration verification | `Code/paper/final_verification.py` | `Plots/benchmark/final_preregistration_verification.md` |
| Results manifest, descriptive data, figures | `Code/aegis/results_manifest.py`, `k_descriptive.py`, `figures.py`, `diagrams.py` | `Plots/AEGIS/` |
| Claims audit | `Code/aegis/claims_audit.py` | `Plots/AEGIS/FINAL_CLAIMS_AUDIT_checks.json` |

The runners refuse to fly without `--launch` and check the interpreter, the job-list hashes (K 13f8694f..., K9 e652f00c..., J 65a80475...)
and the manifests first. Do not re-fly reserved seeds for new experiments: they are consumed by the registered evaluations.
<!-- Cups_Y1106 -->
"""


def tracked(prefix):
    r = subprocess.run(["git", "ls-files", prefix], cwd=ROOT, capture_output=True, text=True, check=True)
    return [ROOT / p for p in r.stdout.splitlines() if (ROOT / p).is_file()]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    env = A / "env"
    env.mkdir(exist_ok=True)
    fr = subprocess.run([PY, "-m", "pip", "freeze"], capture_output=True, text=True).stdout
    (env / "aerial_contact_pip_freeze.txt").write_text("# Python 3.14.6, MuJoCo 3.16.0 (archive interpreter)\n" + fr, encoding="utf-8")
    for src, dst in (("adaptivequadbench/pip_freeze.txt", "aqb_pip_freeze.txt"), ("adaptivequadbench/pip_freeze_wsl.txt", "aqb_pip_freeze_wsl.txt"),
                     ("adaptivequadbench/requirements_pinned.txt", "aqb_requirements_pinned.txt")):
        if (LOCAL / src).exists():
            (env / dst).write_bytes((LOCAL / src).read_bytes())
    cfg = A / "configs"
    cfg.mkdir(exist_ok=True)
    if (LOCAL / "paper" / "nmpc_track_setting.json").exists():          # local-only setting used by J (hash f40800a2... recorded in J-A1)
        (cfg / "nmpc_track_setting.json").write_bytes((LOCAL / "paper" / "nmpc_track_setting.json").read_bytes())
    (A / "REPRODUCE.md").write_text(REPRODUCE, encoding="utf-8")
    compact = tracked("Code") + [ROOT / p for p in (
        "Plots/benchmark/V4G_manifest.json", "Plots/benchmark/V4G_manifest_diff.md", "Plots/benchmark/addendum_J_v4_manifest.json",
        "Plots/benchmark/addendum_J_amendment1.md", "Plots/benchmark/addendum_J_design_check.md", "Plots/benchmark/addendum_J_results.md",
        "Plots/benchmark/addendum_J_results.json", "Plots/benchmark/addendum_J_lat20_note.md", "Plots/benchmark/addendum_J_I7_logging_check.json",
        "Plots/benchmark/addendum_J_I8_training_freeze.json", "Plots/benchmark/final_preregistration_verification.md",
        "Plots/benchmark/final_preregistration_verification.json", "Plots/benchmark/independent_benchmark_aqb.md",
        "Plots/benchmark/independent_benchmark_aqb_seed2026.md", "Plots/benchmark/aqb_summary_s2026.json", "Plots/benchmark/damping_factorial_setting.json",
        "Plots/envelope/addendum_K_final.md", "Plots/envelope/addendum_K_analysis.md", "Plots/envelope/addendum_K_analysis.json",
        "Plots/envelope/addendum_K_gates.json", "Plots/envelope/addendum_K_power.md", "Plots/envelope/addendum_K9_sanity.json",
        "Plots/envelope/specialised_tuning.json", "Plots/envelope/specialised_tuning.md", "Plots/medium_payload/heading_replication_protocol.md",
        "Plots/medium_payload/heading_replication_results.md", "Plots/medium_payload/V4_heading_recovery_protocol.md")] + \
        [p for p in A.rglob("*") if p.is_file() and p.suffix in (".md", ".json", ".txt") and "report" not in p.parts]
    compact = sorted({p for p in compact if p.exists()})
    out = A / "AEGIS_Reproducibility_Package.zip"
    man = []
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in compact:
            rel = p.relative_to(ROOT).as_posix()
            z.write(p, "AEGIS_Reproducibility_Package/" + rel)
            man.append(f"{sha(p)}  {rel}")
        z.writestr("AEGIS_Reproducibility_Package/SHA256SUMS.txt", "\n".join(man) + "\n")
    print(f"compact: {len(compact)} files, {out.stat().st_size / 1e6:.1f} MB")
    arch = LOCAL / "AEGIS_Reproducibility_Archive.zip"
    extra = [p for d in ("Plots/benchmark", "Plots/envelope", "Plots/medium_payload", "Plots/v4_internal", "Plots/v4p", "Plots/paper")
             for p in tracked(d)]
    with zipfile.ZipFile(arch, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(set(compact) | set(extra)):
            z.write(p, "AEGIS_Reproducibility_Archive/" + p.relative_to(ROOT).as_posix())
        if (LOCAL / "aegis_raw_data_files.txt").exists():
            z.write(LOCAL / "aegis_raw_data_files.txt", "AEGIS_Reproducibility_Archive/raw_data/aegis_raw_data_files.txt")
    print(f"archive: {arch} {arch.stat().st_size / 1e6:.1f} MB, sha256 {sha(arch)}")
    (A / "AEGIS_archive_location.json").write_text(json.dumps(dict(path=str(arch.relative_to(ROOT.parent)).replace("\\", "/"),
                                                                   bytes=arch.stat().st_size, sha256=sha(arch)), indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
# Cups_Y1106
