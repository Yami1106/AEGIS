"""Build the Overleaf source package for the AEGIS report.

    python Code/aegis/make_overleaf.py      # copies figures, runs the LaTeX lint, writes Plots/AEGIS/AEGIS_Overleaf_Source.zip

The ZIP contains main.tex, sections/, refs.bib and figures/ (PDF), ready to upload to Overleaf (compiler: pdfLaTeX; BibTeX runs
automatically). There is no TeX engine on the build machine, so compile on Overleaf and inspect the PDF there.
"""
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REP = ROOT / "Code" / "aegis" / "report"
OUT = ROOT / "Plots" / "AEGIS" / "AEGIS_Overleaf_Source.zip"


def main():
    (REP / "figures").mkdir(exist_ok=True)
    for f in (ROOT / "Plots" / "AEGIS" / "figures").glob("fig*.pdf"):
        shutil.copy2(f, REP / "figures" / f.name)
    r = subprocess.run([sys.executable, str(ROOT / "Code" / "aegis" / "latex_lint.py"), str(REP)], capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode:
        raise SystemExit("lint failed: not packaging")
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(REP.rglob("*")):
            if f.is_file() and f.suffix in (".tex", ".bib", ".pdf", ".png"):
                z.write(f, "AEGIS_Overleaf_Source/" + f.relative_to(REP).as_posix())
    print(f"wrote {OUT} ({OUT.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
# Cups_Y1106
