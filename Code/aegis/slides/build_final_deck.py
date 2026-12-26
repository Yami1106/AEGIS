"""AEGIS final presentation (12 slides, WPI template) for the Dec 9 meeting and the capstone presentation.

    <aerial-contact python> Code/aegis/slides/build_final_deck.py [template.pptx]   # writes Plots/AEGIS/AEGIS_Final_Presentation_12.pptx

Same helpers and style as build_conference_deck.py (reader-first: no footers or source lines on slides, body >= 16 pt, native charts).
Adds the draft-feedback results (Code/aegis/feedback_analysis.py: payload-threshold sensitivity, failure modes, tilt evidence) and the
12-frame corner sequence and 0.25x video (feedback_snapshots.py). Registered numbers from Plots/envelope/addendum_K_analysis.json and
Plots/AEGIS/data/k_descriptive.json; sensitivity numbers from ../Capstone_local_files/feedback_dec/S*.csv. Videos are set to start
automatically and loop by Code/aegis/slides/set_autoplay.ps1 after saving.
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from lxml import etree  # noqa: E402
from PIL import Image  # noqa: E402
from pptx import Presentation  # noqa: E402
from pptx.chart.data import CategoryChartData  # noqa: E402
from pptx.dml.color import RGBColor  # noqa: E402
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION, XL_MARKER_STYLE  # noqa: E402
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE  # noqa: E402
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN  # noqa: E402
from pptx.util import Inches, Pt  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
TPL = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / "University-Powerpoint-Templates.pptx"
FIG = ROOT / "Plots" / "AEGIS" / "figures"
EQ = FIG / "equations"
POST = FIG / "video_posters"
VID = ROOT / "Videos"
OUT = ROOT / "Plots" / "AEGIS" / "AEGIS_Final_Presentation_12.pptx"
FB = ROOT.parent / "Capstone_local_files" / "feedback_dec"
KD = json.loads((ROOT / "Plots" / "AEGIS" / "data" / "k_descriptive.json").read_text(encoding="utf-8"))

RED, INK, GREY, LGREY, NAVY, GREEN, GOLD = "AB162B", "272626", "595959", "B2B7BB", "002E6D", "5E7361", "C78A3D"
PINK, PANEL, WHITE = "D9737F", "F3F3F3", "FFFFFF"
BODY = 18
plt.rcParams["mathtext.fontset"] = "cm"


def rgb(h):
    return RGBColor.from_string(h)


def _split(name, part):
    acc = defaultdict(lambda: [0, 0])
    for k, (d, n) in KD["cells"][name].items():
        key = k.split("|")[part]
        acc[key][0] += d; acc[key][1] += n
    return acc


def by_wind(name):
    acc = _split(name, 1)
    return [round(100 * acc[w][0] / acc[w][1], 1) for w in ("1.5", "2.0", "2.5", "3.0")]


prs = Presentation(str(TPL))
lst = prs.slides._sldIdLst
for sid in list(lst):                                   # drop the template's sample slides, keep master + layouts
    prs.part.drop_rel(sid.rId)
    lst.remove(sid)
L_TITLE, L_BODY = prs.slide_layouts[0], prs.slide_layouts[9]
N = [0]


# ------------------------------------------------------------------ primitives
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
        if isinstance(p, str):
            segs = [(p, {})]
        elif isinstance(p, tuple) and len(p) == 2 and isinstance(p[1], dict):
            segs = [p]
        else:
            segs = [(q, {}) if isinstance(q, str) else q for q in p]
        for st, o in segs:
            r = para.add_run()
            r.text = st
            f = r.font
            f.name = "Arial"
            f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", bold)
            f.italic = o.get("italic", False)
            f.color.rgb = rgb(o.get("color", color))
    return tb


def box(s, x, y, w, h, fill=PANEL, shape=MSO_SHAPE.RECTANGLE, line=None, txt=None, size=16, color=INK, bold=False, radius=0.12):
    b = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        b.fill.background()
    else:
        b.fill.solid(); b.fill.fore_color.rgb = rgb(fill)
    if line:
        b.line.color.rgb = rgb(line); b.line.width = Pt(1.5)
    else:
        b.line.fill.background()
    b.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        b.adjustments[0] = radius
    if txt is not None:
        tf = b.text_frame; tf.word_wrap = True
        tf.margin_left = tf.margin_right = Inches(0.08); tf.margin_top = tf.margin_bottom = Inches(0.04)
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        for i, line_ in enumerate(txt if isinstance(txt, list) else [txt]):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = PP_ALIGN.CENTER
            segs = [(line_, {})] if isinstance(line_, str) else [line_]
            for st, o in segs:
                r = p.add_run(); r.text = st
                r.font.name = "Arial"; r.font.size = Pt(o.get("size", size)); r.font.bold = o.get("bold", bold)
                r.font.color.rgb = rgb(o.get("color", color))
    return b


def arrow(s, x1, y1, x2, y2, color=GREY, width=2.25):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = rgb(color); c.line.width = Pt(width)
    ln = c.line._get_or_add_ln()
    tail = etree.SubElement(ln, "{http://schemas.openxmlformats.org/drawingml/2006/main}tailEnd")
    tail.set("type", "triangle"); tail.set("w", "med"); tail.set("len", "med")
    return c


def eq(s, name, latex, x, y, h, color=INK, center_w=None, max_w=None):
    """A typeset equation (matplotlib mathtext, Computer Modern) placed at height h inches (shrunk to fit max_w, or center_w less a
    margin); centred in center_w if given."""
    EQ.mkdir(parents=True, exist_ok=True)
    p = EQ / f"{name}.png"
    f = plt.figure()
    f.text(0, 0, latex, fontsize=40, color="#" + color)
    f.savefig(p, dpi=300, bbox_inches="tight", pad_inches=0.04, transparent=True)
    plt.close(f)
    iw, ih = Image.open(p).size
    w = h * iw / ih
    lim = max_w or (center_w - 0.35 if center_w else None)
    if lim and w > lim:
        h, w = h * lim / w, lim
    if center_w:
        x = x + (center_w - w) / 2
    s.shapes.add_picture(str(p), Inches(x), Inches(y), Inches(w), Inches(h))
    return w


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


def card(s, x, y, w, h, head, color=RED):
    box(s, x, y, w, h, fill=PANEL)
    box(s, x, y, w, 0.08, fill=color)
    text(s, x + 0.2, y + 0.18, w - 0.4, 0.45, [(head, {"bold": True})], size=19)


def image(s, path, x, y, w, h):
    iw, ih = Image.open(path).size
    r = min(w / iw, h / ih)
    ww, hh = iw * r, ih * r
    return s.shapes.add_picture(str(path), Inches(x + (w - ww) / 2), Inches(y + (h - hh) / 2), Inches(ww), Inches(hh))


PREVIEW = {"aegis_place_vs_v4": "aegis_vs_v4_heading", "aegis_place_vs_l1": "aegis_vs_l1", "aegis_place_failure": "aegis_failure"}


def video(s, name, x, y, w, head=None):
    if not (VID / f"{name}.mp4").exists():                 # layout preview while the placement videos render
        name = PREVIEW[name]
    else:
        poster(name)
    if head:
        text(s, x, y, w, 0.4, [(head, {"bold": True})], size=16)
        y += 0.45
    h = w * 9 / 16
    s.shapes.add_movie(str(VID / f"{name}.mp4"), Inches(x), Inches(y), Inches(w), Inches(h),
                       poster_frame_image=str(POST / f"{name}.png"), mime_type="video/mp4")
    return y + h


def poster(name):
    """Poster frame = the final held frame (outcome badges visible)."""
    import imageio.v2 as iio
    POST.mkdir(parents=True, exist_ok=True)
    r = iio.get_reader(str(VID / f"{name}.mp4"))
    n = r.count_frames()
    Image.fromarray(r.get_data(n - 5)).save(POST / f"{name}.png")
    r.close()


def notes(s, t, src):
    s.notes_slide.notes_text_frame.text = t + "\n\nSource: " + src


def numbered(s, x, y, n, d=0.55):
    box(s, x, y, d, d, fill=RED, shape=MSO_SHAPE.OVAL, txt=[(str(n), {"bold": True, "color": WHITE, "size": 18})])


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



def stacked(s, x, y, w, h, cats, series, size=13):
    """100 % stacked horizontal bars (native chart)."""
    cd = CategoryChartData(); cd.categories = cats
    for name, vals, _ in series:
        cd.add_series(name, vals)
    ch = s.shapes.add_chart(XL_CHART_TYPE.BAR_STACKED_100, Inches(x), Inches(y), Inches(w), Inches(h), cd).chart
    ch.has_title = False; ch.font.name = "Arial"; ch.font.size = Pt(size)
    ch.has_legend = True; ch.legend.position = XL_LEGEND_POSITION.BOTTOM; ch.legend.include_in_layout = False; ch.legend.font.size = Pt(size)
    pl = ch.plots[0]; pl.gap_width = 45; pl.overlap = 100
    for ser, (_, _, c) in zip(pl.series, series):
        ser.format.fill.solid(); ser.format.fill.fore_color.rgb = rgb(c)
    pl.has_data_labels = True
    dl = pl.data_labels; dl.number_format = '0'; dl.number_format_is_linked = False; dl.font.size = Pt(size - 2); dl.font.color.rgb = rgb(WHITE)
    dl.position = XL_LABEL_POSITION.CENTER
    ca = ch.category_axis; ca.reverse_order = True; ca.tick_labels.font.size = Pt(size); ca.format.line.color.rgb = rgb(LGREY)
    va = ch.value_axis; va.has_major_gridlines = False; va.tick_labels.font.size = Pt(size - 2); va.tick_labels.font.color.rgb = rgb(GREY)
    va.format.line.fill.background()
    return ch


KD = json.loads((ROOT / "Plots" / "AEGIS" / "data" / "k_descriptive.json").read_text(encoding="utf-8"))
CFG = [("V4-G", "AEGIS"), ("NMPC + DOB (tuned) + prior03_w", "NMPC-DOB* + shared"), ("L1 (tuned) + prior03_w", "L1* + shared"),
       ("NMPC + DOB (tuned)", "NMPC-DOB*"), ("INDI (tuned) + prior03_w", "INDI* + shared"), ("L1 (tuned)", "L1*"),
       ("Neural-Fly (tuned) + prior03_w", "Neural-Fly* + shared"), ("INDI (tuned)", "INDI*"), ("PID + I (tuned) + prior03_w", "PID+I* + shared"),
       ("Neural-Fly (tuned)", "Neural-Fly*"), ("PID + I (tuned)", "PID+I*")]
S1 = list(csv.DictReader(open(FB / "S1_delivery_grid_acceleration_x_tilt.csv", encoding="utf-8")))
S4 = {r["configuration"]: r for r in csv.DictReader(open(FB / "S4_failure_modes_first_event.csv", encoding="utf-8"))}
SNAP = json.loads((FB / "snapshot_mission.json").read_text(encoding="utf-8"))


def grid(name, a, T="100"):
    return float(next(r["delivered_pct"] for r in S1 if r["configuration"] == name and r["accel_threshold_g"] == a and r["tilt_limit_deg"] == T))


# 1 ------------------------------------------------------------------ title
N[0] += 1
s = prs.slides.add_slide(L_TITLE)
s.shapes.title.text = "AEGIS: Payload-Aware Aerial Transport in Gusty Wind"
for r in s.shapes.title.text_frame.paragraphs[0].runs:
    r.font.size = Pt(36)
sp = s.placeholders[1].text_frame
sp.text = "Adaptive Estimation and Gust-resilient Integrated Stabilization"
sp.paragraphs[0].runs[0].font.size = Pt(20)
p = sp.add_paragraph(); r = p.add_run(); r.text = "Ashish Sukumar  ·  Sahil Gajera   |   RBE 594 Capstone  ·  Worcester Polytechnic Institute"
r.font.size = Pt(16); r.font.color.rgb = rgb(GREY)
text(s, 12.2, 6.9, 0.6, 0.35, str(N[0]), size=14, color=GREY, align=PP_ALIGN.RIGHT)
notes(s, "A drone with a four-joint arm picks up a parcel of unknown weight and carries it through strong, changing gusts. All results are "
         "from simulation (MuJoCo). Title shortened after the draft feedback.", "AEGIS_name_mapping.md.")

# 2 ------------------------------------------------------------------ problem
s = slide("The problem: carrying an unknown parcel through gusts", "Three coupled difficulties, and what AEGIS contributes")
items = [("Unknown parcel weight", "0.1–0.5 kg is added in one instant at the grasp: up to a third of the robot's mass."),
         ("Strong, changing gusts", "Wind up to 4.1 m/s RMS pushes the drone and, through the arm's offset, twists it."),
         ("Little turning authority", "The rotors can produce at most 0.32 N·m of yaw torque, and yaw gets what is left.")]
for i, (h, b) in enumerate(items):
    y = 1.75 + i * 1.32
    numbered(s, 0.67, y, i + 1)
    text(s, 1.4, y - 0.04, 5.6, 0.45, [(h, {"bold": True})], size=20)
    text(s, 1.4, y + 0.42, 5.6, 0.85, b, size=17)
image(s, FIG / "render_aegis_carrying_pose.png", 7.35, 1.65, 5.35, 3.95)
callout(s, 0.67, 5.75, 12.0, 0.7, [[("Contribution: ", {"bold": True}), ("established control components integrated for unknown-parcel "
                                    "transport, plus gradual heading recovery, tested on 1,600 unseen missions.", {})]], size=17)
notes(s, "Robot 1.52 kg; parcel attached at 5 s. Gusts x1.5-x3 give 2.07-4.14 m/s horizontal RMS. Yaw: 2 x 10 N x 0.016 m = 0.32 N m, "
         "allocated after roll and pitch. Geometric control, momentum observer, critically damped servos and reference governors are not "
         "new; the contribution is their integration for this task and the independently validated heading governor.", "Report sections 1, 3, 4.")

# 3 ------------------------------------------------------------------ architecture
s = slide("How AEGIS works", "One control step every 2 ms; the red block is AEGIS's addition")
bw, bh = 2.05, 0.95
box(s, 0.55, 2.95, 1.75, 1.3, fill=INK, shape=MSO_SHAPE.ROUNDED_RECTANGLE, txt=[("Sensors", {"bold": True, "color": WHITE}),
    ("IMU · camera · joints", {"color": WHITE, "size": 14})])
est = [("State estimate", "Kalman filter"), ("Parcel weighing", "joint torques, 10 Hz"), ("Wind observer", "momentum residual")]
for i, (h, b) in enumerate(est):
    y = 1.9 + i * 1.2
    box(s, 2.85, y, bw, bh, fill=NAVY, shape=MSO_SHAPE.ROUNDED_RECTANGLE, txt=[(h, {"bold": True, "color": WHITE}), (b, {"color": WHITE, "size": 14})])
    arrow(s, 2.3, 3.6, 2.85, y + bh / 2)
gd = [("Gradual turning", "heading target ±60°", RED), ("Position loop", "0.4 g cap while carrying", GREEN)]
for i, (h, b, c) in enumerate(gd):
    y = 2.0 + i * 1.6
    box(s, 5.45, y, bw, bh + 0.1, fill=c, shape=MSO_SHAPE.ROUNDED_RECTANGLE, txt=[(h, {"bold": True, "color": WHITE}), (b, {"color": WHITE, "size": 14})])
for ya in (2.375, 3.575, 4.775):
    for yb in (2.52, 4.12):
        arrow(s, 4.9, ya, 5.45, yb, color=LGREY, width=1.5)
box(s, 8.05, 2.95, bw, 1.3, fill=GREEN, shape=MSO_SHAPE.ROUNDED_RECTANGLE, txt=[("Attitude loop", {"bold": True, "color": WHITE}),
    ("gains follow gusts", {"color": WHITE, "size": 14})])
arrow(s, 7.5, 2.52, 8.05, 3.45); arrow(s, 7.5, 4.12, 8.05, 3.75)
box(s, 10.65, 2.95, 2.05, 1.3, fill=INK, shape=MSO_SHAPE.ROUNDED_RECTANGLE, txt=[("Rotors", {"bold": True, "color": WHITE}),
    ("roll/pitch first, yaw last", {"color": WHITE, "size": 14})])
arrow(s, 10.1, 3.6, 10.65, 3.6)
box(s, 5.45, 5.35, 4.65, 0.95, fill=GOLD, shape=MSO_SHAPE.ROUNDED_RECTANGLE, txt=[("Arm: payload-aware reach + damping",
    {"bold": True, "color": WHITE, "size": 16}), ("centre-of-mass offset ≤ 6 cm, parcel kept still", {"color": WHITE, "size": 14})])
arrow(s, 4.9, 4.775, 5.45, 5.82)
box(s, 10.65, 5.35, 2.05, 0.95, fill=INK, shape=MSO_SHAPE.ROUNDED_RECTANGLE, txt=[("Arm servos", {"bold": True, "color": WHITE})])
arrow(s, 10.1, 5.82, 10.65, 5.82)
for x, t in ((2.85, "Estimate"), (5.45, "Guidance"), (8.05, "Control"), (10.65, "Actuate")):
    text(s, x, 1.45, 2.05, 0.4, [(t, {"bold": True})], size=16, color=GREY, align=PP_ALIGN.CENTER)
notes(s, "Weighing: joint-torque regression, 0.3 kg prior for 0.6 s after the grasp. Wind: momentum observer, feed-forward and gust-adaptive "
         "attitude gains. Protection: 0.40 g horizontal cap while carrying, payload-aware reach, inertia-scaled arm damping. Rotor allocation "
         "serves roll and pitch first, yaw last. The governor is the only difference from the earlier controller (canonical V4).",
      "Report section 4, Algorithm 1.")

# 4 ------------------------------------------------------------------ heading recovery
s = slide("The key addition: gradual heading recovery", "Heading loss was the most frequent first failure; change the reference, not the hardware")
flow = [("Wind-aware target", "point the arm's offset upwind", NAVY), ("Governor (new)", "stay within 60° of the current heading", RED),
        ("Rate limit", "at most 45° per second", GREY), ("Attitude loop", "yaw torque, yaw last", GREEN)]
for i, (h, b_, c) in enumerate(flow):
    x = 0.67 + i * 3.08
    box(s, x, 1.75, 2.6, 1.25, fill=c, shape=MSO_SHAPE.ROUNDED_RECTANGLE, txt=[(h, {"bold": True, "color": WHITE, "size": 17}),
                                                                             (b_, {"color": WHITE, "size": 14})])
    if i < 3:
        arrow(s, x + 2.6, 2.38, x + 3.08, 2.38, color=INK, width=2.5)
eq(s, "gov", r"$\psi_t^{\,\prime} = \psi + \mathrm{clip}_{\pm 60^{\circ}}\!\left(\mathrm{wrap}(\psi_t - \psi)\right)$", 0.67, 3.4, 0.62, center_w=7.4)
text(s, 0.67, 4.2, 7.4, 1.0, "A lost heading is no longer demanded back at once, so the weak yaw channel is not saturated.", size=17,
     color=GREY, align=PP_ALIGN.CENTER)
stat(s, 8.6, 3.25, 4.1, "+6.1 points", "delivery vs the same controller without it (independent)", size=40)
callout(s, 0.67, 5.45, 12.0, 0.9, "Heading-loss episodes halved (1,054 → 538, development). Same rotors, same yaw limit, same scoring.", size=17)
notes(s, "Heading loss was the first failure event in 26 of 45 strong-gust failures (V4 audit) and 37 of 58 medium-payload failures. Governor: "
         "psi_t' = wrap(psi + sat_60(wrap(psi_t - psi))), then the unchanged 45 deg/s rate limit. Independent K9: 1201 vs 1104 of 1600, +6.1 pp "
         "[+4.8, +7.4], 109 vs 12 discordant, Holm p = 2.1e-18; completion +5.5 pp; exceedance -0.6 [-1.8, +0.8].",
      "Addendum K9; heading replication.")

# 5 ------------------------------------------------------------------ evaluation
s = slide("A fair, pre-registered test", "Ten tuned competitor configurations, identical missions, strict success rule")
steps_ = [("Tune", "40 settings × 60 practice missions each"), ("Freeze", "code, scoring, analysis locked"),
          ("Match", "same wind, parcel, route"), ("Test", "1,600 unseen missions")]
for i, (h, b_) in enumerate(steps_):
    x = 0.67 + i * 3.02
    ch = s.shapes.add_shape(MSO_SHAPE.CHEVRON if i else MSO_SHAPE.PENTAGON, Inches(x), Inches(1.75), Inches(3.05), Inches(0.95))
    ch.fill.solid(); ch.fill.fore_color.rgb = rgb(RED if i == 3 else NAVY); ch.line.fill.background(); ch.shadow.inherit = False
    tf = ch.text_frame; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    r = tf.paragraphs[0].add_run(); r.text = h; r.font.size = Pt(22); r.font.bold = True; r.font.color.rgb = rgb(WHITE); r.font.name = "Arial"
    tf.paragraphs[0].alignment = PP_ALIGN.CENTER
    text(s, x + 0.3, 2.85, 2.6, 0.8, b_, size=16, align=PP_ALIGN.CENTER)
text(s, 0.67, 3.75, 6.0, 0.45, [("Delivered only if all three hold", {"bold": True})], size=19)
for i, (h, b_) in enumerate((("Completed", "no flip, no ground contact"), ("On the path", "within 1 m of the route"),
                             ("Parcel protected", "acceleration ≤ 0.5 g for 50 ms"))):
    y = 4.35 + i * 0.68
    numbered(s, 0.67, y, i + 1, d=0.48)
    text(s, 1.3, y + 0.04, 5.4, 0.45, [[(h + ": ", {"bold": True}), (b_, {})]], size=17)
label(s, 7.15, 3.75, 5.55, "Competitors (adapted*)", ["L1, NMPC-DOB, INDI, Neural-Fly, PID+I,", "alone and with our mass handling"], h=1.1)
callout(s, 7.15, 5.45, 5.55, 0.95, "*Our implementations, same robot and sensors. Nothing retuned after results.", size=15)
notes(s, "Addendum K, registered Nov 30 2026 before any flight on reserved seeds 24000-24799: 0.2-0.4 kg, gust levels x1.5-x3. AEGIS, L1 and "
         "NMPC-DOB + shared fly 1,600 matched missions; the other eight a balanced 800. Clustered McNemar with Holm correction, seed-cluster "
         "bootstrap CIs. Competitors are our re-implementations inside the shared stack (not the authors' code).", "Addendum K design.")

# 6 ------------------------------------------------------------------ results
s = slide("Results: AEGIS delivers the most parcels", "1,600 unseen missions · 0.2–0.4 kg · gusts 2.1–4.1 m/s RMS")
vals = [100 * KD["primary"][k]["delivered"] / KD["primary"][k]["n"] for k, _ in CFG]
bars(s, 0.45, 1.6, 7.9, 4.95, [l for _, l in CFG], vals, [RED] + [LGREY] * 10, fmt='0.0"%"', size=14)
stat(s, 8.75, 1.75, 3.95, "75%", "parcels delivered by AEGIS", size=54)
stat(s, 8.75, 3.25, 3.95, "+19.7 points", "vs. L1*", size=34)
stat(s, 8.75, 4.55, 3.95, "+12.7 points", "vs. NMPC-DOB* + shared", size=34)
text(s, 8.75, 5.95, 3.95, 0.5, "* adapted implementation", size=14, color=GREY)
notes(s, "AEGIS 1201/1600 (75.1 %); NMPC-DOB + shared 998/1600; L1 886/1600; vs L1 +19.7 pp [+17.3, +22.1]; vs NMPC-DOB + shared +12.7 pp [+10.4, +15.1]; the other eight on 800 each. AEGIS beats all ten (+12.7 to "
         "+32.8 pp, all Holm-supported). Completion 90.1 %. Simulation only; the envelope was selected after development and validated on "
         "reserved seeds.", "Addendum K9 F3/F4; k_descriptive.json.")

# 7 ------------------------------------------------------------------ metric sensitivity
s = slide("Is the success rule biased toward AEGIS?", "Re-scoring the same flights at every payload-acceleration threshold")
acc = ["0.3", "0.4", "0.5", "0.6", "0.7", "0.8", "0.9", "1.0", "none"]
ser = [("AEGIS", [grid("V4-G", a) for a in acc], RED),
       ("NMPC-DOB* + shared", [grid("NMPC + DOB (tuned) + prior03_w", a) for a in acc], "009E73"),
       ("L1*", [grid("L1 (tuned)", a) for a in acc], "E69F00"),
       ("INDI*", [grid("INDI (tuned)", a) for a in acc], "CC79A7"),
       ("PID+I*", [grid("PID + I (tuned)", a) for a in acc], "7F7F7F")]
ch = series_chart(s, 0.45, 1.6, 7.7, 4.85, [f"{a} g" if a != "none" else "none" for a in acc], ser, XL_CHART_TYPE.LINE_MARKERS, size=14, labels=False)
label(s, 8.55, 1.7, 4.15, "AEGIS ranks first everywhere", ["at all 9 thresholds,", "including no payload rule:",
      [("90.1% vs 78.1%", {"bold": True}), (" (best competitor)", {})]], h=1.6)
label(s, 8.55, 3.55, 4.15, "Not a rule only AEGIS fits", ["Competitors tuned their own", "acceleration caps (0.30–0.58 g)."], h=1.1)
callout(s, 8.55, 5.15, 4.15, 1.3, "Unfavourable: at 0.3 g all controllers drop to ≤ 20%, and the lead narrows to ~4 points.", size=15)
notes(s, "Post hoc sensitivity analysis of the stored reserved-seed flights; the registered result is unchanged. Re-scoring at 0.5 g reproduces "
         "all registered counts exactly. AEGIS minus each competitor stays positive with 95 % CIs above zero at every threshold (140 of 140): "
         "+3.9 to +16.9 pp at 0.3 g, +11.9 to +29.8 pp with no payload rule. Competitor caps from the equal-budget tuning: INDI 0.30 g, "
         "Neural-Fly 0.37 g, L1 0.41 g, PID+I 0.58 g; NMPC's position loop is not capped. The rule measures acceleration at the hand, which "
         "includes rotation and arm motion, not only the commanded translation AEGIS caps.", "feedback_analysis.py S1-S3.")

# 8 ------------------------------------------------------------------ failure modes + tilt
s = slide("How each controller fails", "First rule broken in each mission; tilt and crashes never occurred first")
cats = [l for _, l in CFG]
N_ = {k: float(S4[k]["n_missions"]) for k, _ in CFG}
stacked(s, 0.45, 1.55, 7.9, 5.0, cats,
        [("Delivered", [100 * float(S4[k]["first_event:delivered"]) / N_[k] for k, _ in CFG], RED),
         ("Parcel acceleration > 0.5 g", [100 * float(S4[k]["first_event:acceleration"]) / N_[k] for k, _ in CFG], "E69F00"),
         ("Left the 1 m corridor", [100 * float(S4[k]["first_event:tracking (1 m corridor)"]) / N_[k] for k, _ in CFG], "9E9E9E")], size=13)
label(s, 8.75, 1.65, 3.95, "Why a 100° tilt limit?", ["It is a flip detector, not a", "flight limit: past 90° the rotors", "push downward."], h=1.4)
stat(s, 8.75, 3.55, 3.95, "0 missions", "exceeded 90° tilt (12,800 missions)", size=36)
callout(s, 8.75, 5.05, 3.95, 1.4, "Delivered flights peaked ≤ 34°. Any limit from 45° to 100° gives identical results.", size=15)
notes(s, "First violated rule in time; delivered if none. AEGIS: 1201 delivered, 295 payload rule first (18 %), 104 corridor first (6.5 %), 0 tilt, "
         "0 ground contact, 0 numerical. Competitors: payload rule first 17-39 %, corridor 11-28 %. Ground contact does occur (up to 115 missions "
         "for NMPC-DOB + shared) but only after a corridor exit, because flights continue after failure. Tilt = angle between body z and world "
         "z from the true state; 100 deg introduced Oct 31 as a crash detector and pre-registered. A 30 deg limit removes 5 AEGIS deliveries.",
      "feedback_analysis.py S4-S6.")

# 9 ------------------------------------------------------------------ motion sequence
s = slide("AEGIS through a hard corner in strong gusts", f"Reserved mission {SNAP['seed']}: 0.4 kg parcel, 4.1 m/s RMS gusts, path turns 152° in 1 s")
image(s, ROOT / "Plots" / "AEGIS" / "figures" / "aegis_zigzag_corner_12_snapshots.png", 0.55, 1.5, 12.2, 5.25)
notes(s, f"Fixed rule: AEGIS, zigzag, hardest cell (0.40 kg, gust level x3), lowest reserved seed delivered ({SNAP['seed']}); corner = sharpest "
         f"reference-heading change ({SNAP['heading_change_deg_per_1s']:.0f} deg in 1 s at t = {SNAP['corner_t_s']:.2f} s). Replay bit-identical to the "
         "stored registered flight. 12 frames every 0.30 s, one fixed camera. Orange: parcel trail (1.5 s); green: reference path; rotor colours: "
         f"thrust. Peak sustained parcel acceleration {SNAP['m5_g']:.2f} g, peak tilt {SNAP['max_tilt_deg']:.0f} deg, max {SNAP['max_dist_m']:.2f} m from the path.",
      "feedback_snapshots.py.")

# 10 ----------------------------------------------------------------- videos
s = slide("AEGIS in flight", "Left: the same corner at 0.25× speed.  Right: AEGIS vs L1, with placement on a pedestal")
video(s, "aegis_zigzag_corner_slowmo_0.25x", 0.55, 1.55, 6.0, "Hard corner, 0.25× slow motion")
video(s, "aegis_place_vs_l1", 6.8, 1.55, 6.0, "L1* (left) vs AEGIS (right)")
text(s, 0.55, 5.55, 6.0, 0.9, "Reserved mission, replayed exactly; parcel trail shows the payload swing.", size=16)
text(s, 6.8, 5.55, 6.0, 0.9, "L1 shakes the parcel past the 0.5 g limit; AEGIS delivers.", size=16)
notes(s, "Left: 0.25x slow motion of slide 9's corner (t = 8.0-12.0 s). Right: development seed 351, zigzag, 0.3 kg, 3.45 m/s RMS; the registered "
         "20 s outcome is L1 not delivered (payload threshold), AEGIS delivered; the placement after 20 s is a demonstration only.",
      "feedback_snapshots.py; render_place_videos.py.")

# 11 ----------------------------------------------------------------- conclusion and limits
s = slide("Conclusion", "A validated advantage for a specific job: carrying unknown parcels through strong gusts")
for i, (big, lab) in enumerate((("75%", "parcels delivered"), ("+20", "points vs. L1"), ("+13", "points vs. NMPC"), ("10 / 10", "configurations beaten"))):
    stat(s, 0.67 + i * 3.05, 1.7, 2.85, big, lab, size=44)
label(s, 0.67, 3.3, 5.8, "What makes it work", ["Weighs the parcel in flight", "Estimates and rejects the wind", "Turns gradually"], h=1.6)
label(s, 6.87, 3.3, 5.8, "Limits", ["Simulation only; parcel attached, no grasp contact", "Little advantage for light (0.2 kg) parcels",
                                    "Competitors are our adapted implementations"], h=1.6)
callout(s, 0.67, 5.65, 12.0, 0.75, "Next: hardware flights with a real gripper and measured parcel retention.")
notes(s, "Superiority holds over the ten tested configurations pooled over the registered 0.2-0.4 kg, 2.1-4.1 m/s envelope, and at every payload "
         "threshold. It does not hold for every mass (no advantage over L1 at 0.2 kg), was not established against NMPC with shared mass handling "
         "in the broader Addendum J conditions (-0.6 pp, inconclusive), and the flight core ranks 6th of 9 on AdaptiveQuadBench. With +20 ms "
         "actuation latency every controller delivered 0 of 200.", "Addendum K, J; AQB; claims audit.")

# 12 ----------------------------------------------------------------- thank you
N[0] += 1
s = prs.slides.add_slide(L_TITLE)
s.shapes.title.text = "Thank you"
for r in s.shapes.title.text_frame.paragraphs[0].runs:
    r.font.size = Pt(44)
sp = s.placeholders[1].text_frame
sp.text = "Questions?"
sp.paragraphs[0].runs[0].font.size = Pt(28)
p = sp.add_paragraph(); r = p.add_run(); r.text = "Ashish Sukumar  ·  Sahil Gajera   |   RBE 594 Capstone"
r.font.size = Pt(16); r.font.color.rgb = rgb(GREY)
text(s, 12.2, 6.9, 0.6, 0.35, str(N[0]), size=14, color=GREY, align=PP_ALIGN.RIGHT)
notes(s, "Backup answers: metric sensitivity (slide 7), tilt rule (slide 8), competitor fidelity (adapted implementations in our stack), "
         "AdaptiveQuadBench (V4 flight core 6th of 9; AEGIS not evaluated there), Addendum J (inconclusive vs NMPC + shared).", "-")

OUT.parent.mkdir(parents=True, exist_ok=True)
prs.save(str(OUT))
print("wrote", OUT, len(prs.slides._sldIdLst), "slides")
# Cups_Y1106
