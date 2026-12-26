"""Static checks for the AEGIS LaTeX source (no TeX engine on this machine; the report compiles on Overleaf).

    python Code/aegis/latex_lint.py [Code/aegis/report]

Checks: balanced braces and \\begin/\\end environments per file; every \\ref/\\eqref target has a \\label; duplicate labels; every \\cite key
is in refs.bib; every \\includegraphics file exists in report/figures; unescaped % in numbers (e.g. '90 %'); stray non-ASCII characters
that pdfLaTeX with inputenc may reject. Exits non-zero on any error.
"""
import re
import sys
from pathlib import Path

root = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent / "report")
files = [root / "main.tex"] + sorted((root / "sections").glob("*.tex"))
errors, labels, refs, cites, graphics = [], [], set(), set(), set()
for f in files:
    raw = f.read_text(encoding="utf-8")
    txt = "\n".join(re.sub(r"(?<!\\)%.*$", "", line) for line in raw.splitlines())      # strip comments
    clean = re.sub(r"\\[{}]", "", txt)
    depth = 0
    for i, ch in enumerate(clean):
        depth += (ch == "{") - (ch == "}")
        if depth < 0:
            errors.append(f"{f.name}: unbalanced '}}' near char {i}"); depth = 0
    if depth:
        errors.append(f"{f.name}: {depth} unclosed '{{'")
    stack = []
    for m in re.finditer(r"\\(begin|end)\{([^}]+)\}", txt):
        if m.group(1) == "begin":
            stack.append(m.group(2))
        elif not stack or stack.pop() != m.group(2):
            errors.append(f"{f.name}: \\end{{{m.group(2)}}} does not match")
    if stack:
        errors.append(f"{f.name}: unclosed environments {stack}")
    labels += re.findall(r"\\label\{([^}]+)\}", txt)
    refs |= set(re.findall(r"\\(?:eq)?ref\{([^}]+)\}", txt))
    for m in re.finditer(r"\\(?:figref|tabref|secref)\{([^}]+)\}", txt):
        refs.add(m.group(1))
    for m in re.finditer(r"\\cite[pt]?\*?(?:\[[^\]]*\])?\{([^}]+)\}", txt):
        cites |= {k.strip() for k in m.group(1).split(",")}
    graphics |= set(re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", txt))
    for n, line in enumerate(raw.splitlines(), 1):
        code = re.sub(r"(?<!\\)%.*$", "", line)
        m = re.search(r"(?<!\\)%", line)
        if m and line[:m.start()].strip():
            errors.append(f"{f.name}:{n}: unescaped % after text (would comment out the rest of the line)")
        bad = [c for c in code if ord(c) > 127]
        if bad:
            errors.append(f"{f.name}:{n}: non-ASCII {''.join(sorted(set(bad)))!r}")
dups = {l for l in labels if labels.count(l) > 1}
if dups:
    errors.append(f"duplicate labels: {sorted(dups)}")
missing = refs - set(labels) - {"#1"}
if missing:
    errors.append(f"refs without label: {sorted(missing)}")
bib = (root / "refs.bib").read_text(encoding="utf-8")
keys = set(re.findall(r"@\w+\{([^,]+),", bib))
if cites - keys:
    errors.append(f"cite keys missing in refs.bib: {sorted(cites - keys)}")
figdir = root / "figures"
for g in graphics:
    if not any((figdir / (g + ext)).exists() for ext in ("", ".pdf", ".png")):
        errors.append(f"figure not found: {g}")
print(f"{len(files)} files, {len(labels)} labels, {len(refs)} refs, {len(cites)} cites ({len(keys)} bib keys), {len(graphics)} figures")
print(f"uncited bib entries: {sorted(keys - cites)}")
for e in errors:
    print("ERROR", e)
sys.exit(1 if errors else 0)
# Cups_Y1106
