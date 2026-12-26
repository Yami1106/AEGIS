"""Independent claims audit of the AEGIS deliverables against the registered result files.

    <aerial-contact python> Code/aegis/claims_audit.py      # writes Plots/AEGIS/FINAL_CLAIMS_AUDIT_checks.json and prints a summary

For each headline number, the expected string is computed from the registered JSON (never typed) and searched in every document
that states it: the LaTeX report, the slide text (incl. notes), the executive summary, the defense preparation, the recommendation,
the claims table and the main README. Then wording rules are checked: 'slip' only in negated form, AdaptiveQuadBench never attributed
to AEGIS, no unnegated hardware / deployment / universal-superiority claim. Findings that need human judgement are listed as REVIEW.
"""
import json
import re
from pathlib import Path

from pptx import Presentation

ROOT = Path(__file__).resolve().parents[2]
A = ROOT / "Plots" / "AEGIS"
J_ = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))           # noqa: E731


def docs():
    rep = "\n".join(p.read_text(encoding="utf-8") for p in [ROOT / "Code/aegis/report/main.tex"] +
                    sorted((ROOT / "Code/aegis/report/sections").glob("*.tex")))
    prs = Presentation(str(A / "AEGIS_Final_Presentation.pptx"))
    sl = []
    for s in prs.slides:
        for sh in s.shapes:
            if sh.has_text_frame:
                sl.append(sh.text_frame.text)
            if sh.has_chart:
                ch = sh.chart
                sl.append(" ".join(str(c) for c in ch.plots[0].categories))
                sl.append(" ".join(f"{v}" for v in ch.plots[0].series[0].values))
        if s.has_notes_slide:
            sl.append(s.notes_slide.notes_text_frame.text)
    out = {"report": rep, "slides": "\n".join(sl)}
    for k, f in (("executive_summary", "AEGIS_Executive_Summary.md"), ("defense", "AEGIS_Defense_Preparation.md"),
                 ("recommendation", "AEGIS_Final_Recommendation_and_Limitations.md"), ("claims_table", "AEGIS_claims_vs_evidence.md")):
        out[k] = (A / f).read_text(encoding="utf-8")
    readme = A / "README.md"
    if readme.exists():
        out["readme"] = readme.read_text(encoding="utf-8")
    return out


def norm(t):
    t = t.replace("\u2212", "-").replace("$", "").replace("\\,", " ").replace("\\pp{}", " pp").replace("\\pp", " pp").replace("~", " ")
    t = re.sub(r"\\times10\^\{(-?\d+)\}", r"e\1", t)
    return re.sub(r"\s+", " ", t)


def f1(x, sign=True):
    return f"{x:+.1f}" if sign else f"{x:.1f}"


def main():
    D = {k: norm(v) for k, v in docs().items()}
    K = J_("Plots/envelope/addendum_K_analysis.json")
    KD = J_("Plots/AEGIS/data/k_descriptive.json")
    JR = J_("Plots/benchmark/addendum_J_results.json")
    g0 = K["K9"]["F2"]["HK-G0 (V4-G vs canonical V4)"]
    g1, g2 = K["K9"]["F3"]["HK-G1 (V4-G vs complete-system L1)"], K["K9"]["F3"]["HK-G2 (V4-G vs shared-component NMPC)"]
    a, b = K["F1"]["HK-A (complete system)"], K["F1"]["HK-B (shared component)"]
    th = K["D"]["thresholds"]
    h1, h1b = JR["HJ1"]["HJ1"], JR["HJ1"]["HJ1b"]
    h4 = JR["HJ4"]
    s26 = J_("Plots/benchmark/aqb_summary_s2026.json")["rank"]
    reg = K["K9"]["regressions"]
    checks = [
        ("AEGIS delivered", f"{g0['treat_delivered']}", ["report", "slides", "executive_summary", "claims_table"]),
        ("canonical V4 delivered (K)", f"{g0['comp_delivered']}", ["report", "slides", "executive_summary", "claims_table"]),
        ("L1 delivered (K)", f"{g1['comp_delivered']}", ["report", "slides", "executive_summary", "claims_table"]),
        ("NMPC+shared delivered (K)", f"{g2['comp_delivered']}", ["report", "slides", "executive_summary", "claims_table"]),
        ("AEGIS vs L1 effect", f"{f1(g1['diff'])} pp", ["report", "slides", "executive_summary", "claims_table"]),
        ("AEGIS vs L1 CI", f"[{f1(g1['ci'][0])}, {f1(g1['ci'][1])}]", ["report", "slides", "executive_summary", "claims_table"]),
        ("AEGIS vs NMPC+shared effect", f"{f1(g2['diff'])} pp", ["report", "slides", "executive_summary", "claims_table"]),
        ("AEGIS vs NMPC+shared CI", f"[{f1(g2['ci'][0])}, {f1(g2['ci'][1])}]", ["report", "slides", "executive_summary", "claims_table"]),
        ("AEGIS vs V4 effect", f"{f1(g0['diff'])} pp", ["report", "slides", "executive_summary", "recommendation", "claims_table", "defense"]),
        ("AEGIS vs V4 CI", f"[{f1(g0['ci'][0])}, {f1(g0['ci'][1])}]", ["report", "slides", "executive_summary", "recommendation", "claims_table"]),
        ("AEGIS vs V4 discordant", f"{g0['wins']}", ["report", "slides", "defense"]),
        ("completion regression CI", f"[{f1(reg['completion_ci'][0])}, {f1(reg['completion_ci'][1])}]", ["report", "slides", "recommendation", "claims_table"]),
        ("exceedance regression CI", f"[{f1(reg['exceed_ci'][0])}, {f1(reg['exceed_ci'][1])}]", ["report", "slides", "recommendation", "claims_table"]),
        ("V4 vs L1 (HK-A)", f"{f1(a['diff'])} pp", ["report", "claims_table"]),
        ("V4 vs NMPC+shared (HK-B)", f"{f1(b['diff'])} pp", ["report", "claims_table", "defense"]),
        ("HK-B CI", f"[{f1(b['ci'][0])}, {f1(b['ci'][1])}]", ["report", "claims_table", "slides"]),
        ("AEGIS w90", f"{th['V4-G']['pooled']['0.9']['est']:.2f}", ["report", "slides", "executive_summary", "claims_table"]),
        ("AEGIS w90 CI", f"[{th['V4-G']['pooled']['0.9']['ci'][0]:.2f}, {th['V4-G']['pooled']['0.9']['ci'][1]:.2f}]", ["report", "slides", "executive_summary", "claims_table"]),
        ("AEGIS w95", f"{th['V4-G']['pooled']['0.95']['est']:.2f}", ["report", "slides", "executive_summary", "claims_table"]),
        ("V4 w90", f"{th['V4']['pooled']['0.9']['est']:.2f}", ["report", "slides", "executive_summary", "claims_table"]),
        ("AEGIS completed (descriptive)", f"{KD['primary']['V4-G']['completed']}", ["report", "defense"]),
        ("J HJ1b effect", f"{f1(h1b['diff_pp'])} pp", ["report", "slides", "executive_summary", "recommendation", "claims_table", "defense"]),
        ("J HJ1b CI", f"[{f1(h1b['ci95'][0])}, {f1(h1b['ci95'][1])}]", ["report", "slides", "executive_summary", "recommendation", "claims_table", "defense"]),
        ("J HJ1 effect", f"{f1(h1['diff_pp'])} pp", ["report", "claims_table"]),
        ("J V4 delivered", f"{JR['summary']['V4']['d']}", ["report", "claims_table", "defense"]),
        ("J NMPC(B) delivered", f"{JR['summary']['NMPC_B']['d']}", ["report", "claims_table", "defense"]),
        ("HJ4 ridge 50 ms", f"{h4['50ms']['mae_ridge_g']:.1f}", ["report", "claims_table"]),
        ("HJ4 physics 50 ms", f"{h4['50ms']['mae_physics_g']:.1f}", ["report", "claims_table"]),
        ("AQB V4 port rank s2026", f"{s26['ours_v4']:.2f}", ["report", "slides"]),
        ("lat20 0 of 200", "0 of 200", ["report", "slides", "defense", "recommendation"]),
    ]
    rows = []
    for name, exp, where in checks:
        e = norm(exp)
        res = {w: (e in D[w]) if w in D else None for w in where}
        rows.append(dict(claim=name, expected=exp, found=res, ok=all(v for v in res.values() if v is not None)))
    # wording rules
    review = []
    for w, t in D.items():
        if w == "claims_table":
            continue
        for m in re.finditer(r"[^.]*\bslip\w*[^.]*\.", t, flags=re.I):
            s = m.group(0)
            if not re.search(r"\b(never|not|no)\b", s, flags=re.I):
                review.append(dict(doc=w, rule="'slip' must be negated", text=s.strip()[:220]))
        for m in re.finditer(r"[^.]*AdaptiveQuadBench[^.]*\.", t):
            s = m.group(0)
            if "AEGIS" in s and not re.search(r"\b(not|never|only)\b", s):
                review.append(dict(doc=w, rule="AQB attributed to AEGIS?", text=s.strip()[:220]))
        for m in re.finditer(r"[^.]*\b(hardware|deploy\w*|physical validation|universal\w*)\b[^.]*\.", t, flags=re.I):
            s = m.group(0)
            if not re.search(r"\b(no|not|never|untested|without|future|first|next|limitation|would|must|start)\b", s, flags=re.I):
                review.append(dict(doc=w, rule="unnegated hardware / deployment / universality", text=s.strip()[:220]))
    out = dict(checks=rows, review=review, n_ok=sum(r["ok"] for r in rows), n=len(rows))
    (A / "FINAL_CLAIMS_AUDIT_checks.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    for r in rows:
        if not r["ok"]:
            print("MISSING", r["claim"], r["expected"], {k: v for k, v in r["found"].items() if v is False})
    for r in review:
        print("REVIEW", r["doc"], r["rule"], "|", r["text"])
    print(f"{out['n_ok']}/{out['n']} number checks pass; {len(review)} wording items to review")


if __name__ == "__main__":
    main()
# Cups_Y1106
