"""Checksum index of the raw flight data behind the registered AEGIS results (the data stay outside the repository).

    <aerial-contact python> Code/aegis/raw_data_index.py

Writes Plots/AEGIS/AEGIS_raw_data_index.json (per folder: file count, bytes, and a digest = SHA-256 over the sorted lines
'<relative path> <file SHA-256>') and the full per-file list to ../Capstone_local_files/aegis_raw_data_files.txt (for the archival package).
Anyone holding a copy of the data can re-run this script and compare digests.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT.parent / "Capstone_local_files"
FOLDERS = {
    "addendum_K (primary, S-x1, S-dist; incl. AEGIS ours_V4whgov_*)": LOCAL / "paper" / "addk",
    "addendum_J (core, subsets, grasp_final_*)": LOCAL / "paper" / "addj",
    "heading replication (development)": LOCAL / "paper" / "v4i_ac" / "hrep",
    "heading first test (development)": LOCAL / "paper" / "v4i_ac" / "hdg",
    "like-for-like disturbance battery (development)": LOCAL / "paper" / "v4i_ac" / "battery",
    "fair tuned benchmark evaluation (development)": LOCAL / "paper" / "special" / "eval",
    "AdaptiveQuadBench results (seeds 7, 42, 2026)": LOCAL / "adaptivequadbench" / "results",
}


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    index, lines = {}, []
    for name, d in FOLDERS.items():
        if not d.exists():
            index[name] = dict(path=str(d.relative_to(ROOT.parent)), present=False)
            continue
        files = sorted(p for p in d.rglob("*") if p.is_file())
        rows = [f"{p.relative_to(LOCAL).as_posix()} {sha(p)}" for p in files]
        lines += rows
        index[name] = dict(path=str(d.relative_to(ROOT.parent)).replace("\\", "/"), present=True, files=len(files),
                           bytes=sum(p.stat().st_size for p in files),
                           digest_sha256=hashlib.sha256("\n".join(rows).encode()).hexdigest())
        print(name, len(files))
    out = ROOT / "Plots" / "AEGIS" / "AEGIS_raw_data_index.json"
    out.write_text(json.dumps(dict(note="Raw data kept outside the repository (Capstone_local_files). Digest = SHA-256 of sorted "
                                        "'<path> <sha256>' lines; full list in Capstone_local_files/aegis_raw_data_files.txt.",
                                   folders=index), indent=1), encoding="utf-8")
    (LOCAL / "aegis_raw_data_files.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", out)


if __name__ == "__main__":
    main()
# Cups_Y1106
