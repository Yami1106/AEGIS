"""Speaker notes + Markdown deliverables -> PDF (via Microsoft Word on this machine).

    <aerial-contact python> Code/aegis/docs_to_pdf.py

1. Extracts the speaker notes of Plots/AEGIS/AEGIS_Final_Presentation.pptx into Plots/AEGIS/AEGIS_Speaker_Notes.md.
2. Converts the Markdown deliverables to styled HTML (python-markdown) in the scratch folder, then to PDF with Word (wdFormatPDF = 17).
"""
import subprocess
import tempfile
from pathlib import Path

import markdown
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[2]
A = ROOT / "Plots" / "AEGIS"
DOCS = {"AEGIS_Speaker_Notes.md": "AEGIS_Speaker_Notes.pdf", "AEGIS_Defense_Preparation.md": "AEGIS_Defense_Preparation.pdf",
        "AEGIS_Executive_Summary.md": "AEGIS_Executive_Summary.pdf",
        "AEGIS_Final_Recommendation_and_Limitations.md": "AEGIS_Final_Recommendation_and_Limitations.pdf"}
CSS = """<style>
body{font-family:Calibri,Arial,sans-serif;font-size:10.5pt;color:#1d232b;line-height:1.35;margin:0}
h1{font-size:18pt;color:#0f2a4d;border-bottom:2px solid #1b4f91;padding-bottom:4px}
h2{font-size:13.5pt;color:#1b4f91;margin-top:14px} h3{font-size:11.5pt;color:#0f2a4d;margin-top:12px}
table{border-collapse:collapse;width:100%;font-size:9.5pt;margin:6px 0} th{background:#eef2f8;text-align:left}
td,th{border:1px solid #d9dde3;padding:3px 5px;vertical-align:top} code{font-family:Consolas,monospace;font-size:9pt}
hr{border:0;border-top:1px solid #d9dde3}
</style>"""


def speaker_notes():
    prs = Presentation(str(A / "AEGIS_Final_Presentation.pptx"))
    md = ["# AEGIS final presentation: speaker notes", "",
          "One entry per slide (20 main slides, then the backup appendix). Figures and numbers are those of the registered results.", ""]
    for i, s in enumerate(prs.slides, 1):
        title = next((sh.text_frame.text for sh in s.shapes if sh.has_text_frame and sh.name == "Title"), "") or ("Title / section slide")
        note = s.notes_slide.notes_text_frame.text.strip() if s.has_notes_slide else ""
        md += [f"### Slide {i}: {title.strip()}", "", note.replace("\n", " ").strip() or "(no notes)", ""]
    md.append("<!-- Cups_Y1106 -->")
    (A / "AEGIS_Speaker_Notes.md").write_text("\n".join(md) + "\n", encoding="utf-8")


def _lists_need_blank_line(src):
    """python-markdown only starts a list after a blank line; add one where a list follows a paragraph line directly."""
    import re
    out, prev = [], ""
    for line in src.splitlines():
        is_item = bool(re.match(r"^\s*([-*]|\d+\.)\s+", line))
        prev_item = bool(re.match(r"^\s*([-*]|\d+\.)\s+", prev)) or prev.startswith("   ")
        if is_item and prev.strip() and not prev_item and not prev.lstrip().startswith("|"):
            out.append("")
        out.append(line)
        prev = line
    return "\n".join(out)


def to_pdf(md_name, pdf_name, tmp):
    html = markdown.markdown(_lists_need_blank_line((A / md_name).read_text(encoding="utf-8")), extensions=["tables", "sane_lists"])
    h = Path(tmp) / (Path(md_name).stem + ".html")
    h.write_text(f"<html><head><meta charset='utf-8'>{CSS}</head><body>{html}</body></html>", encoding="utf-8")
    pdf = A / pdf_name
    ps = (f"$w = New-Object -ComObject Word.Application; $w.Visible = $false; try {{ $d = $w.Documents.Open('{h}', $false, $true); "
          f"$d.PageSetup.TopMargin = 54; $d.PageSetup.BottomMargin = 54; $d.PageSetup.LeftMargin = 60; $d.PageSetup.RightMargin = 60; "
          f"$d.SaveAs([ref]'{pdf}', [ref]17); $d.Close([ref]0) }} finally {{ $w.Quit() }}")
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True)
    print(pdf_name, "ok" if pdf.exists() and r.returncode == 0 else f"FAILED {r.stderr[-400:]}")


def main():
    speaker_notes()
    with tempfile.TemporaryDirectory() as tmp:
        for m, p in DOCS.items():
            to_pdf(m, p, tmp)


if __name__ == "__main__":
    main()
# Cups_Y1106
