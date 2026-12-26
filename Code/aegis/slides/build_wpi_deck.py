"""AEGIS 14-slide WPI deck: the topics of AEGIS_WPI_12_Slides on the WPI university template, with the AEGIS videos.

    <aerial-contact python> Code/aegis/slides/build_wpi_deck.py [template.pptx]   # writes Plots/AEGIS/AEGIS_WPI_14_Slides.pptx

Reader-first layout: no source lines, captions or footers on the slides (sources are in the speaker notes), body text >= 16 pt, and
native PowerPoint charts with large labels instead of figure images with small annotations.

The template defaults to ../University-Powerpoint-Templates.pptx (next to the repository folder); its sample slides are removed and only
its master and layouts are used. Numbers come from the registered results (AEGIS_results_manifest.md, AEGIS_claims_vs_evidence.md,
Plots/AEGIS/data/k_descriptive.json); the 83 % milestone is the earlier Nov 19 study. Videos: Code/aegis/render_videos.py.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION, XL_MARKER_STYLE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[3]
TPL = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / "University-Powerpoint-Templates.pptx"
FIG = ROOT / "Plots" / "AEGIS" / "figures"
POST = FIG / "video_posters"
VID = ROOT / "Videos"
OUT = ROOT / "Plots" / "AEGIS" / "AEGIS_WPI_14_Slides.pptx"
KD = json.loads((ROOT / "Plots" / "AEGIS" / "data" / "k_descriptive.json").read_text(encoding="utf-8"))

RED, INK, GREY, LGREY, NAVY, GREEN, GOLD = "AB162B", "272626", "595959", "B2B7BB", "002E6D", "5E7361", "C78A3D"
PINK, PANEL = "D9737F", "F3F3F3"
BODY = 18


def rgb(h):
    return RGBColor.from_string(h)


def _split(name, part):
    acc = defaultdict(lambda: [0, 0])
    for k, (d, n) in KD["cells"][name].items():
        key = k.split("|")[part]
        acc[key][0] += d; acc[key][1] += n
    return acc


def by_wind(name):
    """Delivered % per gust level on the 1,600 registered primary missions (descriptive, from k_descriptive.json)."""
    acc = _split(name, 1)
    return [round(100 * acc[w][0] / acc[w][1], 1) for w in ("1.5", "2.0", "2.5", "3.0")]


def by_mass(name):
    acc = _split(name, 0)
    return {m: round(100 * v[0] / v[1]) for m, v in acc.items()}


prs = Presentation(str(TPL))
lst = prs.slides._sldIdLst
for sid in list(lst):                                   # drop the template's sample slides, keep master + layouts
    prs.part.drop_rel(sid.rId)
    lst.remove(sid)
L_TITLE, L_BODY = prs.slide_layouts[0], prs.slide_layouts[9]     # "Title Slide", "Title Only"
N = [0]


def text(s, x, y, w, h, paras, size=BODY, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=8):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.04)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = anchor
    for i, p in enumerate(paras if isinstance(paras, list) else [paras]):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = align
        para.space_after = Pt(spacing)
        segs = [(p, {})] if isinstance(p, str) else ([p] if isinstance(p[1], dict) else list(p))
        for st, o in segs:
            r = para.add_run()
            r.text = st
            f = r.font
            f.name = "Arial"
            f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", bold)
            f.color.rgb = rgb(o.get("color", color))
    return tb


def box(s, x, y, w, h, fill=PANEL, shape=MSO_SHAPE.RECTANGLE):
    b = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    b.fill.solid(); b.fill.fore_color.rgb = rgb(fill)
    b.line.fill.background()
    b.shadow.inherit = False
    return b


def slide(title, sub):
    N[0] += 1
    s = prs.slides.add_slide(L_BODY)
    tf = s.shapes.title.text_frame
    tf.vertical_anchor = MSO_ANCHOR.BOTTOM
    p = tf.paragraphs[0]
    p.line_spacing = Pt(32)
    r = p.add_run(); r.text = title; r.font.size = Pt(28); r.font.bold = True; r.font.color.rgb = rgb(INK)
    p2 = tf.add_paragraph(); p2.line_spacing = Pt(24)
    r = p2.add_run(); r.text = sub; r.font.size = Pt(18); r.font.bold = False; r.font.color.rgb = rgb(GREY)
    text(s, 10.7, 6.88, 0.6, 0.35, str(N[0]), size=14, color=GREY, align=PP_ALIGN.RIGHT)
    return s


def label(s, x, y, w, head, body, size=BODY, h=None, color=RED):
    text(s, x, y, w, 0.42, [(head, {"bold": True})], size=size + 2, color=color)
    text(s, x, y + 0.48, w, h or 1.4, body, size=size, spacing=6)


def stat(s, x, y, w, big, lab, size=44, color=RED):
    text(s, x, y, w, 0.85, [(big, {"bold": True})], size=size, color=color)
    text(s, x, y + 0.85, w, 0.5, lab, size=BODY, color=GREY)


def callout(s, x, y, w, h, body, size=BODY):
    box(s, x, y, 0.08, h, fill=RED)
    box(s, x + 0.08, y, w - 0.08, h, fill=PANEL)
    text(s, x + 0.3, y, w - 0.45, h, body, size=size, anchor=MSO_ANCHOR.MIDDLE, spacing=2)


def image(s, path, x, y, w, h):
    iw, ih = Image.open(path).size
    r = min(w / iw, h / ih)
    ww, hh = iw * r, ih * r
    return s.shapes.add_picture(str(path), Inches(x + (w - ww) / 2), Inches(y + (h - hh) / 2), Inches(ww), Inches(hh))


def video(s, name, x, y, w, head=None):
    if head:
        text(s, x, y, w, 0.4, [(head, {"bold": True})], size=16, color=INK)
        y += 0.45
    h = w * 9 / 16
    s.shapes.add_movie(str(VID / f"{name}.mp4"), Inches(x), Inches(y), Inches(w), Inches(h),
                       poster_frame_image=str(POST / f"{name}.png"), mime_type="video/mp4")
    return h


def notes(s, t, src):
    s.notes_slide.notes_text_frame.text = t + "\n\nSource: " + src


def steps(s, x, y, w, items, cols=2, rowh=1.4):
    cw = (w - 0.4 * (cols - 1)) / cols
    for i, (head, body) in enumerate(items):
        cx, cy = x + (i % cols) * (cw + 0.4), y + (i // cols) * rowh
        o = box(s, cx, cy, 0.6, 0.6, fill=RED, shape=MSO_SHAPE.OVAL)
        tf = o.text_frame; tf.margin_left = tf.margin_right = 0
        p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = str(i + 1); r.font.size = Pt(20); r.font.bold = True; r.font.color.rgb = rgb("FFFFFF"); r.font.name = "Arial"
        text(s, cx + 0.8, cy + 0.02, cw - 0.8, 0.45, [(head, {"bold": True})], size=20)
        text(s, cx + 0.8, cy + 0.5, cw - 0.8, rowh - 0.5, body, size=BODY)


def bars(s, x, y, w, h, cats, vals, colors, fmt='0"%"', vmax=100, size=16):
    cd = CategoryChartData(); cd.categories = cats; cd.add_series("v", vals)
    ch = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(x), Inches(y), Inches(w), Inches(h), cd).chart
    ch.has_legend = False; ch.has_title = False
    ch.font.name = "Arial"; ch.font.size = Pt(size)
    pl = ch.plots[0]; pl.gap_width = 40; pl.has_data_labels = True
    dl = pl.data_labels; dl.number_format = fmt; dl.number_format_is_linked = False
    dl.position = XL_LABEL_POSITION.OUTSIDE_END; dl.font.size = Pt(size); dl.font.bold = True; dl.font.color.rgb = rgb(INK)
    for i, c in enumerate(colors):
        pt = pl.series[0].points[i]; pt.format.fill.solid(); pt.format.fill.fore_color.rgb = rgb(c)
    ca = ch.category_axis; ca.tick_labels.font.size = Pt(size); ca.tick_labels.font.color.rgb = rgb(INK)
    ca.format.line.color.rgb = rgb(LGREY); ca.reverse_order = True
    va = ch.value_axis; va.maximum_scale = vmax; va.minimum_scale = 0; va.visible = False; va.has_major_gridlines = False
    return ch


def series_chart(s, x, y, w, h, cats, series, kind, size=16, labels=True):
    cd = CategoryChartData(); cd.categories = cats
    for name, vals, _ in series:
        cd.add_series(name, vals)
    ch = s.shapes.add_chart(kind, Inches(x), Inches(y), Inches(w), Inches(h), cd).chart
    ch.has_title = False; ch.font.name = "Arial"; ch.font.size = Pt(size)
    ch.has_legend = True; ch.legend.position = XL_LEGEND_POSITION.TOP; ch.legend.include_in_layout = False
    ch.legend.font.size = Pt(size)
    pl = ch.plots[0]
    line = kind == XL_CHART_TYPE.LINE_MARKERS
    for ser, (_, _, c) in zip(pl.series, series):
        if line:
            ser.format.line.color.rgb = rgb(c); ser.format.line.width = Pt(3.5); ser.smooth = False
            ser.marker.style = XL_MARKER_STYLE.CIRCLE; ser.marker.size = 9
            ser.marker.format.fill.solid(); ser.marker.format.fill.fore_color.rgb = rgb(c); ser.marker.format.line.color.rgb = rgb(c)
        else:
            ser.format.fill.solid(); ser.format.fill.fore_color.rgb = rgb(c)
    if not line:
        pl.gap_width = 60; pl.overlap = -5
    if labels:
        pl.has_data_labels = True
        dl = pl.data_labels; dl.number_format = '0'; dl.number_format_is_linked = False
        dl.font.size = Pt(size - 1); dl.font.color.rgb = rgb(INK)
        dl.position = XL_LABEL_POSITION.ABOVE if line else XL_LABEL_POSITION.OUTSIDE_END
    ca = ch.category_axis; ca.tick_labels.font.size = Pt(size); ca.format.line.color.rgb = rgb(LGREY)
    va = ch.value_axis; va.maximum_scale = 100; va.minimum_scale = 0; va.major_unit = 25
    va.tick_labels.font.size = Pt(size - 2); va.tick_labels.font.color.rgb = rgb(GREY)
    va.has_major_gridlines = True; va.major_gridlines.format.line.color.rgb = rgb("E3E3E3"); va.format.line.fill.background()
    va.has_title = True; va.axis_title.text_frame.text = "Delivered (%)"
    f = va.axis_title.text_frame.paragraphs[0].runs[0].font; f.size = Pt(size - 2); f.bold = False; f.color.rgb = rgb(GREY)
    return ch


GUSTS = ["2.1 m/s", "2.8 m/s", "3.5 m/s", "4.1 m/s"]          # gust RMS at x1.5 / x2 / x2.5 / x3

# 1 ------------------------------------------------------------------ title
N[0] += 1
s = prs.slides.add_slide(L_TITLE)
s.shapes.title.text = "AEGIS: Payload-Aware Flight Control for Aerial Transportation in Gusty Environments"
for r in s.shapes.title.text_frame.paragraphs[0].runs:
    r.font.size = Pt(34)
sp = s.placeholders[1].text_frame
sp.text = "Adaptive Estimation and Gust-resilient Integrated Stabilization"
sp.paragraphs[0].runs[0].font.size = Pt(20)
p = sp.add_paragraph(); r = p.add_run(); r.text = "Ashish Sukumar  ·  Sahil Gajera   |   RBE 594 Capstone  ·  December 2026"
r.font.size = Pt(16); r.font.color.rgb = rgb(GREY)
notes(s, "Ashish Sukumar and Sahil Gajera, RBE 594 Capstone. AEGIS is a drone with a robot arm that picks up a parcel of unknown weight "
         "(0.1-0.5 kg) and carries it through strong, changing gusts. All results are simulation only. Outline: the earlier 83 % milestone, "
         "what we built, what failed, the change that worked, the independent test, where we do not lead, and what the evidence supports.",
      "AEGIS_name_mapping.md.")

# 2 ------------------------------------------------------------------ 83 % milestone
s = slide("Earlier milestone: 83% vs. 53%", "Our November result, before AEGIS existed")
bars(s, 0.55, 1.65, 6.1, 3.3, ["Our earlier controller", "L1 adaptive", "INDI", "PID + I"], [83.3, 53.3, 53.3, 46.7],
     [RED, LGREY, LGREY, LGREY], size=18)
text(s, 0.67, 5.15, 6.0, 1.2, ["30 flights per method, 0.3-0.5 kg parcels, strong gusts.",
                               "Exploratory: replaced by the larger test (slide 9)."])
video(s, "research_vs_L1", 6.95, 1.65, 5.75, "Earlier controller vs. L1 adaptive")
notes(s, "This was a historical finish metric, not the current delivery definition. Original study: 30 heavy-payload flights per method, "
         "0.3-0.5 kg, gusts x2: 25/30 for our controller then, 16/30 for tuned L1 and INDI, 14/30 for PID + I. Our controller told the true "
         "mass and wind also scored 25/30. The video is the same earlier controller stage, not AEGIS. Do not use this as an AEGIS headline.",
      "AEGIS Showcase slide 25; Plots/armature_damping.md (Nov 19), seeds 200-204.")

# 3 ------------------------------------------------------------------ what 83 % measured
s = slide("What the 83% test missed", "Why we replaced it with a stricter definition of success")
label(s, 0.67, 1.7, 5.8, "The old test", "Counted a flight as a success if it finished without crashing. Only our controller had arm damping.")
label(s, 6.87, 1.7, 5.8, "What an audit found", "3 of the 25 successes touched the floor. Without them: 22 of 30 (73%).")
text(s, 0.67, 3.45, 12.0, 0.45, [("New rule: a parcel counts as delivered only if all three hold", {"bold": True})], size=20)
steps(s, 0.67, 4.15, 12.0, [("Completed", "No crash, no floor contact"), ("On the path", "Within 1 m of the route"),
                            ("Parcel protected", "Acceleration below 0.5 g")], cols=3, rowh=1.4)
callout(s, 0.67, 5.65, 12.0, 0.7, "The 0.5 g limit is a simulation stand-in for keeping the parcel safe.")
notes(s, "The original comparison used the earlier no-crash finish rule, and only our controller had payload-aware arm damping. The replay "
         "audit found three of the 25 finishes involved floor contact, giving 22/30 without them. The new rule: completed, within 1 m of the "
         "path, and payload acceleration never above 0.5 g for 50 ms. The parcel is an attached mass; no physical slip is modelled.",
      "AEGIS Showcase slides 3, 13, 25; earlier internal replay audit.")

# 4 ------------------------------------------------------------------ platform
s = slide("The AEGIS platform", "A drone with a four-joint arm that carries a parcel of unknown weight")
image(s, FIG / "render_aegis_carrying_pose.png", 0.67, 1.65, 6.4, 4.75)
label(s, 7.5, 1.7, 5.2, "Simulation model", ["1.52 kg drone with a four-joint arm", "Parcels from 0.1 to 0.5 kg", "10 N maximum per rotor",
                                             "Controller runs 500 times per second"], h=2.3)
callout(s, 7.5, 4.6, 5.2, 1.6, "The controller is never told the parcel's weight or the wind. It must work them out in flight.")
notes(s, "MuJoCo simulation only. 1.05 kg body plus a 0.47 kg arm; rotors 10 N each with 35 ms lag; servos 3 N m stall torque; controller "
         "500 Hz, weighing 10 Hz, 10 ms state-estimate delay. Unknown mass, wind and actuator errors are not supplied to the controller. It is a "
         "physics-based controller, not an RL controller.", "AEGIS Showcase slides 5-9; system model.")

# 5 ------------------------------------------------------------------ what we implemented
s = slide("How AEGIS works", "Four parts, each solving one problem")
blocks = [("Weigh the parcel", "Measures the weight from the arm's joint torques, starting from a 0.3 kg guess.", RED),
          ("Fight the wind", "Estimates the wind force and stiffens control in strong gusts.", NAVY),
          ("Protect the parcel", "Damps the arm and caps how hard the drone accelerates.", GREEN),
          ("Turn gradually (new in AEGIS)", "Turns toward the target heading in steps instead of all at once.", GOLD)]
for i, (h, b, c) in enumerate(blocks):
    x, y = 0.67 + (i % 2) * 6.15, 1.7 + (i // 2) * 2.0
    box(s, x, y, 5.85, 1.8)
    box(s, x, y, 0.1, 1.8, fill=c)
    text(s, x + 0.35, y + 0.2, 5.3, 0.45, [(h, {"bold": True})], size=20)
    text(s, x + 0.35, y + 0.75, 5.3, 1.0, b)
callout(s, 0.67, 5.8, 12.0, 0.65, "The 0.3 kg starting guess alone raised delivery by 16.7 points in development.")
notes(s, "Weighing: joint-torque estimate with a 0.3 kg prior used for 0.6 s after grasp, inertia-scaled arm damping and payload-aware reach. "
         "Wind: momentum observer, composite-CoM SE(3) control, gust-adaptive gains 4-12 rad/s. Protection: arm-momentum feed-forward, 0.40 g "
         "horizontal command cap, yaw-last allocation. AEGIS adds a 60 degree heading-reference governor before the 45 deg/s rate limit; the "
         "governor is the only difference from canonical V4. This is application-specific integration, not a new control theory.",
      "AEGIS Showcase slides 6-9, 11; development factorial for the +16.7 pp prior effect.")

# 6 ------------------------------------------------------------------ what failed
s = slide("What we tried that did not work", "Five ideas we tested and dropped")
rows = [("Learned (RL) arm control", "No gain in deliveries"),
        ("Torque observer", "Better tracking, fewer heavy-parcel deliveries"),
        ("Holding the arm stiffer", "70 vs. 75 of 120 delivered"),
        ("Using the arm to help turn", "Made turning harder for the rotors"),
        ("Learned weight estimate", "More accurate, but no more deliveries")]
tb = s.shapes.add_table(len(rows) + 1, 2, Inches(0.67), Inches(1.7), Inches(12.0), Inches(3.7)).table
tb.columns[0].width = Inches(5.0); tb.columns[1].width = Inches(7.0)
for j, h in enumerate(("Idea", "Result")):
    c = tb.cell(0, j); c.text = h
    c.fill.solid(); c.fill.fore_color.rgb = rgb(RED)
    f = c.text_frame.paragraphs[0].runs[0].font; f.bold = True; f.size = Pt(BODY); f.color.rgb = rgb("FFFFFF"); f.name = "Arial"
for i, (a, b) in enumerate(rows, 1):
    for j, t in enumerate((a, b)):
        c = tb.cell(i, j); c.text = t; c.vertical_anchor = MSO_ANCHOR.MIDDLE
        c.fill.solid(); c.fill.fore_color.rgb = rgb("EDEDED" if i % 2 else "F7F7F7")
        f = c.text_frame.paragraphs[0].runs[0].font; f.size = Pt(BODY); f.bold = j == 0; f.color.rgb = rgb(INK); f.name = "Arial"
callout(s, 0.67, 5.7, 12.0, 0.7, "Decision: keep the physics-based design and fix the real weakness, heading control.")
notes(s, "All development evidence, not the independent test. RL arm-only and adaptive limits did not beat fixed rules. The torque observer "
         "W1 failed its precommitted gates. Bounded posture lowered peak hand acceleration but delivered 70 vs 75 of 120 against full V4. Arm "
         "yaw raised rotor yaw demand; the larger anti-windup test failed the heavy-payload gate. A learned estimator cut the 50 ms error from "
         "95 to 30 g but did not improve delivery. Protocols differ; this is not one common benchmark.",
      "AEGIS Showcase slide 26; project development audit.")

# 7 ------------------------------------------------------------------ heading recovery + video
s = slide("The change that worked: gradual turning", "Same drone, same wind, same parcel; only the heading rule differs")
video(s, "aegis_vs_v4_heading", 0.67, 1.6, 7.5, "Without the change (left) vs. AEGIS (right)")
label(s, 8.55, 1.65, 4.15, "The problem", "The drone has little turning power. Asking for a big turn at once makes it lose control.", h=1.5)
label(s, 8.55, 3.55, 4.15, "The fix", "Never aim more than 60° ahead of the current heading.", h=0.9)
stat(s, 8.55, 5.0, 4.15, "1,054 → 538", "times heading was lost", size=36)
notes(s, "Video: development seed 1100, straight line, 0.4 kg, gusts x2. Canonical V4 (left) fails at 19.5 s; AEGIS (right) delivers. Chosen "
         "by a fixed rule: the first mission where V4 fails and AEGIS delivers. The governor: psi_r = psi + clip(wrap(psi_d - psi), +/-60 deg), "
         "then the existing 45 deg/s rate limit. Maximum yaw torque (0.32 N m) is unchanged. Heading loss was the first observed event in 37 of "
         "58 medium-payload failures. Heading-loss episodes fell from 1,054 to 538 in the 1,440-pair development replication.",
      "AEGIS Showcase slides 10-12, 18; development replication, 1,440 medium-payload pairs, gusts x2.")

# 8 ------------------------------------------------------------------ methodology
s = slide("How we tested it fairly", "Every controller got the same tuning effort and the same missions")
steps(s, 0.67, 1.8, 12.0, [("Tune", "Every competitor: 40 settings tried on 60 practice missions"),
                           ("Freeze", "All code, scoring and analysis locked before testing"),
                           ("Match", "Same wind, parcel and path for every controller"),
                           ("Test", "1,600 new missions never seen during development")], cols=2, rowh=1.6)
callout(s, 0.67, 5.3, 12.0, 0.8, "Nothing was retuned after the test results came in.")
notes(s, "Each competitor got 40 candidate settings x 60 development missions. Manifests, scoring, seeds and analysis were committed before "
         "the reserved seeds were flown. 800 reserved seed clusters x two paths = 1,600 primary matched missions; the other eight configurations "
         "fly a balanced 800. Seed-cluster confidence intervals, clustered McNemar tests and Holm correction. Complete-system and "
         "shared-mission-layer comparisons are reported separately.", "AEGIS Showcase slide 13; Addendum K design.")

# 9 ------------------------------------------------------------------ independent results
s = slide("Independent results: AEGIS delivers the most", "1,600 test missions · parcels 0.2-0.4 kg · strong gusts")
stat(s, 0.67, 1.75, 3.6, "75%", "parcels delivered by AEGIS", size=60)
stat(s, 0.67, 3.35, 3.6, "+20 points", "vs. L1 adaptive")
stat(s, 0.67, 4.75, 3.6, "+13 points", "vs. NMPC with our weighing")
bars(s, 4.6, 1.7, 8.1, 3.9, ["AEGIS", "AEGIS without gradual turning", "NMPC + our weighing", "L1 adaptive"], [75.1, 69.0, 62.4, 55.4],
     [RED, PINK, LGREY, LGREY], fmt='0.0"%"', size=18)
callout(s, 4.75, 5.75, 7.95, 0.65, "AEGIS beat all 10 tuned controllers we tested.")
notes(s, "Delivered: AEGIS 1201/1600 (75.1 %), canonical V4 1104/1600 (69.0 %), NMPC + DOB + shared mass handling 998/1600 (62.4 %), tuned L1 "
         "886/1600 (55.4 %). AEGIS vs L1 +19.7 pp [+17.3, +22.1]; vs NMPC + shared +12.7 pp [+10.4, +15.1]; clustered McNemar, Holm-adjusted "
         "p < 1e-23. Against each of the other eight configurations (balanced 800 missions) +15.5 to +32.8 pp.",
      "AEGIS Showcase slides 14-16; Addendum K (claims A1-A3).")

# 10 ----------------------------------------------------------------- AEGIS vs L1 video
s = slide("AEGIS vs. L1 adaptive in strong gusts", "Same mission for both: zigzag path, 0.3 kg parcel, 3.4 m/s gusts")
video(s, "aegis_vs_l1", 0.67, 1.6, 8.0, "L1 adaptive (left) vs. AEGIS (right)")
label(s, 9.05, 1.7, 3.65, "L1 adaptive", "Finishes, but shakes the parcel past the 0.5 g limit: not delivered.", h=1.6)
label(s, 9.05, 3.75, 3.65, "AEGIS", "Finishes with the parcel protected: delivered.", h=1.2)
notes(s, "Development seed 351, zigzag, 0.3 kg, gusts x2.5 (3.4 m/s RMS). Both finish; L1 exceeds the 0.5 g payload threshold for more than "
         "50 ms, so it is not delivered under the registered rule. Fixed pick rule: first development mission where stored tuned L1 fails and "
         "AEGIS delivers. One example; the population result is on slide 9.", "AEGIS Showcase slide 19; Code/aegis/render_videos.py.")

# 11 ----------------------------------------------------------------- governor value
s = slide("Gradual turning helps most in the strongest wind", "AEGIS vs. the same controller without gradual turning")
stat(s, 0.67, 1.75, 3.7, "109 : 12", "missions only AEGIS delivered vs. only the old version", size=48)
text(s, 0.67, 3.7, 3.7, 2.4, ["+6 points more parcels delivered", "+6 points more missions completed", "Parcel protection unchanged"],
     spacing=14)
series_chart(s, 4.6, 1.65, 8.1, 4.75, GUSTS, [("Without gradual turning", by_wind("V4"), PINK), ("AEGIS", by_wind("V4-G"), RED)],
             XL_CHART_TYPE.COLUMN_CLUSTERED)
notes(s, "Paired on the same 1,600 missions: 109 delivered only by AEGIS, 12 only by canonical V4. Delivery +6.1 pp [4.8, 7.4]; completion "
         "+5.5 pp [4.3, 6.8]; payload-threshold exceedance -0.6 pp [-1.8, +0.8], so no established change in protection. The gain grows "
         "with gust strength. Bars: delivered % per gust level (RMS), 400 missions each.",
      "AEGIS Showcase slides 14, 17, 24; Addendum K9 (claim B1); Plots/AEGIS/data/k_descriptive.json.")

# 12 ----------------------------------------------------------------- broader benchmarks
s = slide("Where we do not lead", "Outside parcel carrying, our flight core is mid-pack")
bars(s, 0.55, 1.65, 6.6, 4.6, ["Adaptive INDI", "L1-MPC", "MPC", "L1 geometric", "Extreme Adaptation", "Our flight core",
                               "Our older version", "Geometric adaptive", "Geometric"],
     [2.19, 3.71, 3.95, 4.14, 4.33, 5.29, 6.43, 7.10, 7.86], [LGREY] * 5 + [RED] + [LGREY] * 3, fmt="0.0", vmax=9.5, size=15)
text(s, 0.67, 6.25, 6.4, 0.4, "Average rank on a public drone benchmark (1 = best)", size=16, color=GREY)
stat(s, 7.55, 1.7, 5.15, "6th of 9", "on the public AdaptiveQuadBench test")
label(s, 7.55, 3.25, 5.15, "Why AEGIS is not ranked", "The benchmark flies a bare drone with no arm and no parcel, so AEGIS's extra "
      "parts cannot run there.", h=1.5)
callout(s, 7.55, 5.35, 5.15, 1.05, "Broader carrying test: a tie with NMPC (no clear winner).")
notes(s, "AdaptiveQuadBench flies a bare quadrotor. The canonical V4 port keeps only the flight core (SE(3) control, observer, gust-adaptive "
         "gains, heading integral); weighing, arm damping, the mass prior and wind-aware heading cannot run, so the heading governor has nothing "
         "to act on. Mean rank over 21 cells: 5.29 on held-out seed 2026 (5.19 on seed 42), sixth of nine on both seeds. AEGIS itself was never "
         "evaluated there. Addendum J (broader transport): canonical V4 vs NMPC with shared mass handling -0.6 pp [-5.9, +4.6], inconclusive, "
         "not equivalence.", "AEGIS Showcase slides 16, 27, 29; independent_benchmark_aqb_seed2026.md; Addendum J.")

# 13 ----------------------------------------------------------------- envelope + failure video
s = slide("Limits: strong wind still causes failures", "Delivery falls as gusts grow, and AEGIS can still fail")
series_chart(s, 0.55, 1.65, 6.3, 4.1, GUSTS, [("AEGIS", by_wind("V4-G"), RED), ("NMPC + our weighing", by_wind("NMPC + DOB (tuned) + prior03_w"), NAVY),
                                              ("L1 adaptive", by_wind("L1 (tuned)"), LGREY)], XL_CHART_TYPE.LINE_MARKERS, labels=False)
text(s, 0.67, 5.85, 6.2, 0.6, "Gust strength (RMS). 90% delivered up to 2.75 m/s.", size=16, color=GREY)
video(s, "aegis_failure", 7.15, 1.6, 5.55, "A failure: old version (left), AEGIS (right)")
text(s, 7.15, 5.3, 5.55, 1.2, ["Heaviest parcel (0.4 kg) on a sharp zigzag.", "Both finish but shake the parcel past the limit."],
     spacing=6)
mL, mA = by_mass("L1 (tuned)"), by_mass("V4-G")
notes(s, f"Line chart: delivered % per gust level on the 1,600 test missions (AEGIS {by_wind('V4-G')}, NMPC + shared "
         f"{by_wind('NMPC + DOB (tuned) + prior03_w')}, L1 {by_wind('L1 (tuned)')}). AEGIS estimated 90 % delivery threshold 2.75 m/s RMS "
         "[2.64, 2.86], a model estimate within the tested range, not a guarantee. At the strongest gusts AEGIS still delivers only 44 %. "
         f"The advantage over L1 grows with parcel mass: AEGIS {mA['0.20']} % vs L1 {mL['0.20']} % at 0.2 kg, {mA['0.40']} % vs "
         f"{mL['0.40']} % at 0.4 kg (descriptive). The registered per-mass comparison was for canonical V4: -0.3 pp [-5.6, +5.0] at 0.2 kg, "
         "+25.9 pp [+20.6, +31.2] at 0.4 kg. Video: development seed 363, zigzag, 0.4 kg, gusts x2; canonical V4 and AEGIS both complete "
         "but exceed the 0.5 g payload threshold; neither crashes.",
      "AEGIS Showcase slides 21-23, 28; Addendum K (claims A14, C1); k_descriptive.json.")

# 14 ----------------------------------------------------------------- conclusion
s = slide("Conclusion: a clear advantage in a specific job", "Carrying unknown parcels through strong gusts")
for i, (big, lab) in enumerate((("75%", "parcels delivered"), ("+20", "points vs. L1"), ("+13", "points vs. NMPC"), ("10 / 10", "controllers beaten"))):
    stat(s, 0.67 + i * 3.05, 1.75, 2.85, big, lab, size=44)
label(s, 0.67, 3.35, 5.8, "Why AEGIS wins", ["Weighs the parcel in flight", "Pushes back against the wind", "Turns gradually"], h=1.6)
label(s, 6.87, 3.35, 5.8, "What it does not show", ["Simulation only, no hardware", "Small advantage with light parcels",
                                                    "Not a general-purpose drone controller"], h=1.6)
callout(s, 0.67, 5.7, 12.0, 0.7, "Tested on 1,600 missions it never saw during development.")
notes(s, "The evidence supports superiority over the ten tested configurations pooled over the registered 0.2-0.4 kg, 2.1-4.1 m/s gust "
         "envelope. It does not show an advantage at every mass or wind, nor against all possible controllers. The contribution is "
         "application-specific integration plus an independently validated heading governor. Limits: simulation-only attached-mass model; "
         "the advantage over L1 is small at 0.2 kg; with 20 ms of added actuation latency every tested transport controller delivered 0 of 200.",
      "AEGIS Showcase slides 14, 17, 21-23, 29-30; Addendum K and J.")

OUT.parent.mkdir(parents=True, exist_ok=True)
prs.save(str(OUT))
print("wrote", OUT, len(prs.slides._sldIdLst), "slides")
# Cups_Y1106
