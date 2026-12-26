"""AEGIS conference deck on the WPI template: method explained with equations and flowcharts, results as native charts, and the
full-delivery videos (pick-up, transport, placement).

    <aerial-contact python> Code/aegis/slides/build_conference_deck.py [template.pptx]   # writes Plots/AEGIS/AEGIS_WPI_Conference.pptx

Reader-first rules: no source lines, captions or footers on the slides (sources and exact statistics are in the speaker notes), body
text >= 16 pt, equations typeset with matplotlib mathtext (Computer Modern), diagrams drawn as native PowerPoint shapes.
Equations are those of the report (Code/aegis/report/sections/03-05), checked there against the implementation. Numbers come from the
registered results (AEGIS_results_manifest.md, AEGIS_claims_vs_evidence.md, Plots/AEGIS/data/k_descriptive.json). Videos:
Code/aegis/render_place_videos.py (development seeds, fixed pick rules; placement appended after the registered 20 s mission).
"""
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
OUT = ROOT / "Plots" / "AEGIS" / "AEGIS_WPI_Conference.pptx"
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

# 1 ------------------------------------------------------------------ title
N[0] += 1
s = prs.slides.add_slide(L_TITLE)
s.shapes.title.text = "AEGIS: Payload-Aware Flight Control for Aerial Transportation in Gusty Environments"
for r in s.shapes.title.text_frame.paragraphs[0].runs:
    r.font.size = Pt(34)
sp = s.placeholders[1].text_frame
sp.text = "Adaptive Estimation and Gust-resilient Integrated Stabilization"
sp.paragraphs[0].runs[0].font.size = Pt(20)
p = sp.add_paragraph(); r = p.add_run(); r.text = "Ashish Sukumar  ·  Sahil Gajera   |   RBE 594 Capstone  ·  Worcester Polytechnic Institute"
r.font.size = Pt(16); r.font.color.rgb = rgb(GREY)
notes(s, "AEGIS: a drone with a four-joint arm picks up a parcel of unknown weight and carries it through strong, changing gusts to a "
         "destination. All results are from simulation (MuJoCo).", "AEGIS_name_mapping.md.")

# 2 ------------------------------------------------------------------ problem and contribution
s = slide("The problem: carrying an unknown parcel through gusts", "Three coupled difficulties, and what AEGIS contributes")
items = [("Unknown parcel weight", "0.1-0.5 kg is added in one instant at the grasp: up to a third of the robot's mass."),
         ("Strong, changing gusts", "Wind up to 4.1 m/s RMS pushes the drone and, through the arm's offset, twists it."),
         ("Little turning authority", "The rotors can produce at most 0.32 N·m of yaw torque, and yaw gets what is left.")]
for i, (h, b) in enumerate(items):
    y = 1.75 + i * 1.32
    numbered(s, 0.67, y, i + 1)
    text(s, 1.4, y - 0.04, 5.6, 0.45, [(h, {"bold": True})], size=20)
    text(s, 1.4, y + 0.42, 5.6, 0.85, b, size=17)
image(s, FIG / "render_aegis_carrying_pose.png", 7.35, 1.65, 5.35, 3.95)
callout(s, 0.67, 5.75, 12.0, 0.7, [[("Contribution: ", {"bold": True}), ("in-flight weighing, wind rejection, parcel protection and gradual "
                                    "turning, integrated and tested on 1,600 unseen missions.", {})]], size=17)
notes(s, "Robot mass 1.52 kg; parcel 0.1-0.5 kg attached at 5 s. Wind is an Ornstein-Uhlenbeck process; gust levels x1.5-x3 give "
         "2.07-4.14 m/s horizontal RMS. Maximum yaw moment 2 x 10 N x 0.016 m = 0.32 N m, allocated after roll and pitch. The established "
         "parts (geometric control, momentum observer, critically damped servos, reference governor) are not new; the contribution is "
         "their combination for unknown-payload transport and the independently validated heading governor.",
      "Report sections 1, 3, 4.")

# 3 ------------------------------------------------------------------ earlier milestone + delivery rule
s = slide("From an early milestone to a strict test", "Our November result was promising, but its success rule was too loose")
text(s, 0.67, 1.65, 6.0, 0.45, [("November: heavy parcels in strong gusts", {"bold": True})], size=18)
bars(s, 0.55, 2.1, 6.1, 2.6, ["Our earlier controller", "L1 adaptive", "INDI", "PID + I"], [83.3, 53.3, 53.3, 46.7],
     [RED, LGREY, LGREY, LGREY], size=17)
text(s, 0.67, 4.85, 6.0, 1.5, ["Success meant only \"finished without crashing\".", "An audit found 3 of the 25 successes touched the floor."],
     size=17)
text(s, 7.15, 1.65, 5.6, 0.45, [("New rule: delivered only if all three hold", {"bold": True})], size=18)
rule = [("Completed", "no crash, no floor contact"), ("On the path", "within 1 m of the route"),
        ("Parcel protected", "acceleration ≤ 0.5 g (50 ms)")]
for i, (h, b) in enumerate(rule):
    y = 2.3 + i * 1.05
    numbered(s, 7.15, y, i + 1)
    text(s, 7.9, y - 0.05, 4.8, 0.4, [(h, {"bold": True})], size=19)
    text(s, 7.9, y + 0.38, 4.8, 0.45, b, size=17, color=GREY)
callout(s, 7.15, 5.55, 5.55, 0.85, "Every result after this slide uses the strict rule.", size=17)
notes(s, "Nov 19 study: 30 heavy-payload flights per method (0.3-0.5 kg, gusts x2): 25/30 vs 16/30 (L1, INDI) and 14/30 (PID + I), "
         "earlier no-crash rule, and only our controller had arm damping. The audit found 3 of 25 finishes involved floor contact (22/30 "
         "without them). The registered rule: completed (no floor contact, tilt < 100 deg), within 1 m of the path, and payload "
         "acceleration never above 0.5 g for 50 ms. The parcel is an attached mass; 0.5 g is a retention surrogate.",
      "Plots/armature_damping.md; audit_83_percent.md; report section 3.3.")

# 4 ------------------------------------------------------------------ system model
s = slide("System model", "Rigid-body flight dynamics with an unknown parcel, stochastic wind and limited yaw")
card(s, 0.67, 1.65, 5.95, 1.55, "Centre-of-mass dynamics")
eq(s, "dyn", r"$m\,\ddot{\mathbf{x}} = f\,R\,\mathbf{e}_3 - m g\,\mathbf{e}_3 + \mathbf{F}_w,\qquad m = M_r + m_p$", 0.67, 2.32, 0.5, center_w=5.95)
card(s, 0.67, 3.35, 5.95, 1.55, "Gust model (changes over 1.5 s)", NAVY)
eq(s, "wind", r"$\mathbf{w}_{k+1} = a\,\mathbf{w}_k + \sigma\sqrt{1-a^2}\;\xi_k,\qquad a = e^{-\Delta t/1.5\,\mathrm{s}}$", 0.67, 4.02, 0.5, center_w=5.95)
card(s, 0.67, 5.05, 5.95, 1.4, "Turning limit", GOLD)
eq(s, "yaw", r"$|M_z| \leq 2\,f_{\max}\,c_\tau = 0.32\ \mathrm{N\,m}$", 0.67, 5.7, 0.45, center_w=5.95)
image(s, FIG / "render_aegis_wide.png", 6.95, 1.65, 5.75, 3.25)
text(s, 7.0, 5.05, 5.7, 1.4, [[("m", {"italic": True}), ("p", {"size": 12}), ("  parcel mass, unknown to the controller", {})],
                              [("F", {"italic": True}), ("w", {"size": 12}), ("  wind force, unknown to the controller", {})],
                              ["Simulated in MuJoCo at 500 Hz, with 10 ms sensing delay"]], size=17, spacing=4)
notes(s, "x: centre of mass of body, arm and parcel; m = M_r + m_p with M_r = 1.52 kg; f total thrust; R attitude. Rotational dynamics "
         "about the CoM include the arm's angular momentum and the CoM offset r_c (report eq. 2). Wind: Ornstein-Uhlenbeck per axis, sigma = "
         "(1, 1, 0.3) m/s scaled by the gust level; drag acts on the body only. Every flight draws its own rotor lag (35 ms +/- 15 %), thrust "
         "(+/- 5 %), yaw-drag (+/- 10 %) and link-mass errors, never known to the controller.", "Report section 3.")

# 5 ------------------------------------------------------------------ architecture flowchart
s = slide("AEGIS architecture", "One control step every 2 ms; the red block is the only change from the earlier controller")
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
notes(s, "Order of one 2 ms step (report Algorithm 1): read the 10 ms-old estimate; mass estimate (0.3 kg prior for 0.6 s after grasp, then "
         "weighing); wind-aware heading target, governor, 45 deg/s rate limit; arm damping and attitude gains from the composite inertia; "
         "acceleration command with wind feed-forward, integral and the 0.40 g limit; observer update; thrust and attitude reference; "
         "moment with arm-momentum feed-forward and heading integral; servo torques; allocation with roll/pitch first and yaw last. The "
         "governor block is the only implementation difference between AEGIS and canonical V4.", "Report section 4, Algorithm 1, Fig. 1.")

# 6 ------------------------------------------------------------------ estimation
s = slide("Estimating the parcel and the wind in flight", "Two estimators run on board; neither is told the truth")
card(s, 0.67, 1.65, 5.85, 4.75, "Parcel weighing with the arm")
eq(s, "weigh", r"$\hat{m}_w = \dfrac{\sum\,\mathbf{x}^{T}\mathbf{r}}{\sum\,\mathbf{x}^{T}\mathbf{x}}$", 0.67, 2.35, 0.95, center_w=5.85)
text(s, 0.9, 3.5, 5.4, 1.3, [[("r", {"italic": True, "bold": True}), ("  joint-torque readings left after the arm's own model", {})],
                             [("x", {"italic": True, "bold": True}), ("  torque that 1 kg at the gripper would cause", {})]], size=16, spacing=6)
box(s, 0.9, 4.75, 1.6, 0.6, fill=RED, txt=[("5.0 s", {"bold": True, "color": WHITE})])
box(s, 2.5, 4.75, 1.8, 0.6, fill=PINK, txt=[("0.3 kg guess", {"bold": True, "color": WHITE, "size": 15})])
box(s, 4.3, 4.75, 1.95, 0.6, fill=NAVY, txt=[("measured mass", {"bold": True, "color": WHITE, "size": 15})])
text(s, 0.9, 5.45, 5.4, 0.9, "Grasp → hold a 0.3 kg guess for 0.6 s → switch to the measurement (+16.7 points delivery).", size=15, color=GREY)
card(s, 6.85, 1.65, 5.85, 4.75, "Wind-force observer", NAVY)
eq(s, "obs", r"$\hat{\mathbf{F}} = k_o\left(m\mathbf{v} - \mathbf{p}_0 - \int_0^t \left(R\mathbf{e}_3 \hat{f} - m g\,\mathbf{e}_3 + \hat{\mathbf{F}}\right) d\tau\right)$",
   6.85, 2.45, 0.62, center_w=5.85)
text(s, 7.1, 3.4, 5.4, 3.0, ["Compares the momentum the drone has with the momentum its thrust should have produced.",
                             "The difference is the push from the wind.",
                             "Used to lean into the wind and to stiffen control when gusts grow."], size=16, spacing=10)
notes(s, "Weighing (report eq. 9): residual of shoulder, elbow and wrist torque readings regressed on the per-kg load regressor over a 1 s "
         "window at 100 Hz, only joints moving faster than 0.05 rad/s; the controller's mass is updated at 10 Hz. Prior 0.3 kg from 5.0 to "
         "5.6 s, then the measurement. Observer (eq. 4): k_o = 2.88 1/s, a first-order filter of the momentum residual, clipped at 0.5 mg; p0 "
         "is shifted when the mass estimate changes. The gust level gamma in [0, 1] comes from the low-passed horizontal force estimate. The "
         "+16.7 pp is the development factorial effect of the prior.", "Report section 4.2, 4.6; development factorial.")

# 7 ------------------------------------------------------------------ protection and arm
s = slide("Protecting the parcel", "Limit how hard the drone accelerates, and keep the arm calm")
card(s, 0.67, 1.65, 3.85, 3.75, "Acceleration cap", GREEN)
eq(s, "cap", r"$\Vert\mathbf{a}_{xy}\Vert \leq 0.40\,g$", 0.67, 2.45, 0.55, center_w=3.85)
text(s, 0.9, 3.35, 3.4, 3.0, ["Applies to the total sideways command while a parcel is carried.",
                              "Nothing downstream can undo it."], size=16, spacing=10)
card(s, 4.74, 1.65, 3.85, 3.75, "Payload-aware reach", GOLD)
eq(s, "reach", r"$\sin\phi_{\max} = \dfrac{D_{\lim}\,(M_r+m)}{S_{\mathrm{arm}} + m\,s_e}$", 4.74, 2.35, 0.8, center_w=3.85)
text(s, 4.97, 3.35, 3.4, 3.0, ["Chooses the arm angle so the centre of mass never moves more than 6 cm sideways.",
                               "Heavier parcel: arm held closer."], size=16, spacing=10)
card(s, 8.81, 1.65, 3.89, 3.75, "Inertia-scaled damping", NAVY)
eq(s, "damp", r"$D_j = \max\!\left(D_{j,0},\; 2\zeta\sqrt{K_j I_j(\mathbf{q},\hat{m})}\right)$", 8.81, 2.5, 0.48, center_w=3.89)
text(s, 9.04, 3.35, 3.45, 3.0, ["Each joint is damped to match the inertia it now carries.",
                                "The parcel stops swinging instead of bouncing."], size=16, spacing=10)
callout(s, 0.67, 5.65, 12.0, 0.75, "Together they aim to keep the parcel below the 0.5 g delivery limit while the drone fights the wind.", size=17)
notes(s, "Cap (eq. 5): per unit mass tau = a_d - F_hat/m - p - k_i I, horizontal part scaled to 0.40 g = 3.92 m/s^2 when t >= 5 s and "
         "m_hat > 0.05 kg; the integral pauses while saturated. Reach (eq. 12): D_lim = 6 cm, S_arm = 0.0675 kg m, s_e = 0.325 m, phi_min = "
         "0.3 rad, reached through a critically damped 8 rad/s filter. Damping (eq. 13): zeta = 0.80, K = (6, 6, 3, 1) N m/rad, I_j the "
         "joint's diagonal entry of the current mass matrix including armature and the estimated parcel.", "Report sections 4.3, 4.7.")

# 8 ------------------------------------------------------------------ why heading fails
s = slide("Why heading control fails in strong wind", "The arm shifts the centre of mass, so wind on the body becomes a twist")
cx, cy = 3.1, 3.9
box(s, cx - 0.55, cy - 0.55, 1.1, 1.1, fill=INK, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
    box(s, cx + dx * 0.95 - 0.38, cy + dy * 0.95 - 0.38, 0.76, 0.76, fill=None, shape=MSO_SHAPE.OVAL, line=GREY)
box(s, cx + 0.95, cy - 0.17, 0.34, 0.34, fill=GOLD, shape=MSO_SHAPE.OVAL)
arrow(s, cx, cy, cx + 0.93, cy, color=GOLD, width=3)
text(s, cx + 0.15, cy + 0.05, 0.8, 0.4, [("r", {"italic": True, "bold": True})], size=16, color=GOLD)
b = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(0.6), Inches(cy - 1.95), Inches(1.6), Inches(0.55))
b.fill.solid(); b.fill.fore_color.rgb = rgb(NAVY); b.line.fill.background(); b.rotation = 35
c = s.shapes.add_shape(MSO_SHAPE.CIRCULAR_ARROW, Inches(cx - 1.75), Inches(cy - 1.75), Inches(3.5), Inches(3.5))
c.fill.solid(); c.fill.fore_color.rgb = rgb(RED); c.line.fill.background()
for i, (col, t) in enumerate(((NAVY, "wind force F"), (GOLD, "centre-of-mass offset r"), (RED, "resulting yaw twist"))):
    box(s, 0.8, 5.6 + i * 0.32, 0.22, 0.22, fill=col, shape=MSO_SHAPE.OVAL)
    text(s, 1.1, 5.52 + i * 0.32, 4.3, 0.35, t, size=15)
eq(s, "vane", r"$M_z = \Vert\mathbf{r}\Vert\,\Vert\mathbf{F}\Vert\,\sin(\theta_r - \theta_F)$", 6.1, 1.75, 0.5)
bars(s, 6.0, 2.45, 6.7, 2.3, ["Rotors' maximum yaw torque", "Yaw torque left after roll and pitch", "Wind twist (90th percentile)"],
     [0.32, 0.11, 0.105], [LGREY, GOLD, RED], fmt='0.00" N·m"', vmax=0.42, size=16)
callout(s, 6.1, 4.95, 6.6, 1.45, [[("Heading loss came first ", {}), ("in 26 of 45", {"bold": True}),
                                    (" failed strong-gust missions. A strict heading target keeps demanding the full lost angle, so yaw "
                                     "saturates and the drone fights the wind instead of recovering.", {})]], size=16)
notes(s, "Drag acts on the body while the CoM sits up to 6 cm toward the arm, so a horizontal wind force creates a yaw moment about the CoM "
         "(restoring when the offset points upwind). Measured weathervane moments 0.06 N m RMS, 90th percentile 0.10-0.11 N m; median yaw "
         "room left after roll and pitch 0.10-0.12 N m of 0.32 N m. In an internal audit of canonical V4 (gusts x2, development), the first "
         "failure event was a heading demand in 26 of 45 failures. In failed heavy-parcel missions the heading integral sat at its clamp in "
         "56 % of steps. Anti-windup (M3) and arm-yaw actuation were tried and rejected on pre-committed criteria.",
      "Report section 5.1-5.3; Fig. 14.")

# 9 ------------------------------------------------------------------ gradual turning pipeline
s = slide("The fix: gradual heading recovery", "A reference governor: change what is asked for, not the hardware")
flow = [("Wind-aware target", "point the arm's offset upwind", NAVY), ("Governor (new)", "stay within 60° of the current heading", RED),
        ("Rate limit", "at most 45° per second", GREY), ("Attitude loop", "yaw torque, yaw last", GREEN)]
for i, (h, b_, c) in enumerate(flow):
    x = 0.67 + i * 3.08
    box(s, x, 1.75, 2.6, 1.25, fill=c, shape=MSO_SHAPE.ROUNDED_RECTANGLE, txt=[(h, {"bold": True, "color": WHITE, "size": 17}),
                                                                             (b_, {"color": WHITE, "size": 14})])
    if i < 3:
        arrow(s, x + 2.6, 2.38, x + 3.08, 2.38, color=INK, width=2.5)
eq(s, "gov", r"$\psi_t^{\,\prime} = \psi + \mathrm{clip}_{\pm 60^{\circ}}\!\left(\mathrm{wrap}(\psi_t - \psi)\right)$", 0.67, 3.4, 0.62, center_w=7.4)
text(s, 0.67, 4.2, 7.4, 1.0, "ψ is the current heading. A lost heading is no longer demanded back at once; the target moves with the "
     "drone and returns at a feasible rate.", size=17, color=GREY, align=PP_ALIGN.CENTER)
stat(s, 8.6, 3.35, 4.1, "1,054 → 538", "heading-loss episodes (development)", size=40)
callout(s, 0.67, 5.45, 12.0, 0.9, "Same rotors, same yaw limit (0.32 N·m), same scoring. Only the heading reference changes.", size=17)
notes(s, "Governor (eq. 7): psi_t' = wrap(psi + sat_60(wrap(psi_t - psi))), followed by the unchanged rate limit (45 deg/s at 2 ms) and "
         "b1d = (cos psi_cmd, sin psi_cmd, 0). Canonical V4 uses psi_t directly. The governor uses only the estimated attitude and observer "
         "force. Development: the first smaller test failed its gate (A1); the larger pre-registered replication passed (1,440 medium-payload "
         "pairs, gusts x2), with heading-loss episodes falling from 1,054 to 538. With the governor off the hook reproduces V4 bit for bit.",
      "Report section 5.4; v4i_hooks.py; heading replication (development).")

# 10 ----------------------------------------------------------------- video: heading
s = slide("Gradual turning in flight", "Same drone, wind and parcel: 0.4 kg on a straight route in 2.8 m/s gusts")
video(s, "aegis_place_vs_v4", 0.67, 1.55, 8.4, "Without gradual turning (left)  ·  AEGIS (right)")
label(s, 9.4, 1.65, 3.3, "Without", "Drifts more than 1 m off the route at 19.5 s: not delivered.", h=1.3)
label(s, 9.4, 3.3, 3.3, "AEGIS", "Stays on the route, completes it and sets the parcel down.", h=1.6)
notes(s, "Development seed 1100, straight line, 0.4 kg, gusts x2 (2.8 m/s RMS). Fixed pick rule: the first heading-replication mission where "
         "canonical V4 fails and AEGIS delivers. Registered 20 s outcome: canonical V4 leaves the 1 m route corridor at 19.5 s; AEGIS delivers. After 20 s a placement "
         "phase is appended for the demonstration only (brake, descend 15 cm, ideal release at 24 s, climb); the first 20 s are bit-identical "
         "to the registered flight. Lower charts: parcel acceleration sustained over 50 ms against the 0.5 g limit, and the busiest rotor.",
      "Code/aegis/render_place_videos.py; render_videos.py pick rules.")

# 11 ----------------------------------------------------------------- what failed
s = slide("What we tried that did not work", "Five ideas tested and dropped on pre-committed criteria")
rows = [("Learned (RL) arm control", "No gain in deliveries"), ("Torque observer", "Better tracking, fewer heavy-parcel deliveries"),
        ("Holding the arm stiffer", "70 vs. 75 of 120 delivered"), ("Using the arm to help turn", "Fewer deliveries: 40 vs. 49 of 60"),
        ("Learned weight estimate", "More accurate, but no more deliveries")]
tb = s.shapes.add_table(len(rows) + 1, 2, Inches(0.67), Inches(1.7), Inches(12.0), Inches(3.7)).table
tb.columns[0].width = Inches(5.0); tb.columns[1].width = Inches(7.0)
for j, h in enumerate(("Idea", "Result")):
    c = tb.cell(0, j); c.text = h
    c.fill.solid(); c.fill.fore_color.rgb = rgb(RED)
    f = c.text_frame.paragraphs[0].runs[0].font; f.bold = True; f.size = Pt(BODY); f.color.rgb = rgb(WHITE); f.name = "Arial"
for i, (a, b_) in enumerate(rows, 1):
    for j, t in enumerate((a, b_)):
        c = tb.cell(i, j); c.text = t; c.vertical_anchor = MSO_ANCHOR.MIDDLE
        c.fill.solid(); c.fill.fore_color.rgb = rgb("EDEDED" if i % 2 else "F7F7F7")
        f = c.text_frame.paragraphs[0].runs[0].font; f.size = Pt(BODY); f.bold = j == 0; f.color.rgb = rgb(INK); f.name = "Arial"
callout(s, 0.67, 5.7, 12.0, 0.7, "Decision: keep the physics-based design and fix the real weakness, heading control.")
notes(s, "All development evidence. RL arm-only and adaptive limits did not beat fixed rules. The torque observer W1 failed its gates. "
         "Bounded posture lowered peak hand acceleration but delivered 70 vs 75 of 120. Arm-yaw heading actuation reduced delivery from 49 "
         "to 40 of 60 (McNemar p = 0.02) and was closed by its stop rule. A learned estimator cut the 50 ms error from 95 to 30 g without "
         "improving delivery.", "AEGIS Showcase slide 26; report section 5.3.")

# 12 ----------------------------------------------------------------- protocol
s = slide("How we tested it fairly", "A pre-registered, matched comparison against ten tuned controllers")
steps = [("Tune", "40 settings × 60 practice missions for every controller"), ("Freeze", "code, scoring and analysis locked"),
         ("Match", "same wind, parcel and route for all"), ("Test", "1,600 missions never seen before")]
for i, (h, b_) in enumerate(steps):
    x = 0.67 + i * 3.02
    ch = s.shapes.add_shape(MSO_SHAPE.CHEVRON if i else MSO_SHAPE.PENTAGON, Inches(x), Inches(1.8), Inches(3.05), Inches(1.0))
    ch.fill.solid(); ch.fill.fore_color.rgb = rgb(RED if i == 3 else NAVY); ch.line.fill.background(); ch.shadow.inherit = False
    tf = ch.text_frame; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    r = tf.paragraphs[0].add_run(); r.text = h; r.font.size = Pt(22); r.font.bold = True; r.font.color.rgb = rgb(WHITE); r.font.name = "Arial"
    tf.paragraphs[0].alignment = PP_ALIGN.CENTER
    text(s, x + 0.3, 3.0, 2.6, 1.2, b_, size=17, align=PP_ALIGN.CENTER)
label(s, 0.67, 4.35, 5.8, "Statistics", ["Paired by mission, clustered by seed", "Holm correction for multiple tests"], h=1.0)
label(s, 6.87, 4.35, 5.8, "Competitors", ["L1, NMPC, INDI, Neural-Fly, PID", "each with and without our weighing"], h=1.0)
callout(s, 0.67, 5.85, 12.0, 0.6, "Nothing was retuned after the test results came in.", size=17)
notes(s, "Addendum K: 800 reserved seed clusters x two routes = 1,600 primary matched missions for AEGIS, canonical V4, tuned L1 and NMPC + "
         "DOB + shared mass handling; the other eight configurations fly a balanced 800. Clustered McNemar (Durkalski) with Holm correction; "
         "seed-cluster confidence intervals. Envelope 0.2-0.4 kg, gusts x1.5-x3 (selected from development data, then tested independently).",
      "AEGIS Showcase slide 13; Addendum K design.")

# 13 ----------------------------------------------------------------- results
s = slide("Independent results: AEGIS delivers the most", "1,600 unseen missions · parcels 0.2-0.4 kg · gusts 2.1-4.1 m/s")
stat(s, 0.67, 1.75, 3.6, "75%", "parcels delivered by AEGIS", size=60)
stat(s, 0.67, 3.35, 3.6, "+20 points", "vs. L1 adaptive")
stat(s, 0.67, 4.75, 3.6, "+13 points", "vs. NMPC with our weighing")
bars(s, 4.6, 1.7, 8.1, 3.9, ["AEGIS", "AEGIS without gradual turning", "NMPC + our weighing", "L1 adaptive"], [75.1, 69.0, 62.4, 55.4],
     [RED, PINK, LGREY, LGREY], fmt='0.0"%"', size=18)
callout(s, 4.75, 5.75, 7.95, 0.65, "AEGIS beat all 10 tuned controllers we tested.")
notes(s, "AEGIS 1201/1600 (75.1 %), canonical V4 1104/1600 (69.0 %), NMPC + DOB + shared 998/1600 (62.4 %), tuned L1 886/1600 (55.4 %). AEGIS "
         "vs L1 +19.7 pp [+17.3, +22.1]; vs NMPC + shared +12.7 pp [+10.4, +15.1]; clustered McNemar, Holm-adjusted p < 1e-23. Against each "
         "of the other eight configurations (balanced 800) +15.5 to +32.8 pp.", "Addendum K (claims A1-A3).")

# 14 ----------------------------------------------------------------- video vs L1
s = slide("AEGIS vs. L1 adaptive", "Same mission: 0.3 kg parcel on a zigzag route in 3.4 m/s gusts")
video(s, "aegis_place_vs_l1", 0.67, 1.55, 8.4, "L1 adaptive (left)  ·  AEGIS (right)")
label(s, 9.4, 1.65, 3.3, "L1 adaptive", "Finishes, but shakes the parcel past the 0.5 g limit: not delivered.", h=1.6)
label(s, 9.4, 3.6, 3.3, "AEGIS", "Keeps the parcel below the limit and sets it down: delivered.", h=1.6)
notes(s, "Development seed 351, zigzag, 0.3 kg, gusts x2.5 (3.4 m/s RMS). Fixed pick rule: first development mission where stored tuned L1 is "
         "not delivered and AEGIS delivers. Registered 20 s outcome: L1 completes but exceeds the payload acceleration threshold; AEGIS "
         "delivers. Placement after 20 s is a demonstration only.", "Code/aegis/render_place_videos.py.")

# 15 ----------------------------------------------------------------- governor by gust
s = slide("Gradual turning helps most in the strongest wind", "AEGIS vs. the same controller without gradual turning, same missions")
stat(s, 0.67, 1.75, 3.7, "109 : 12", "missions only AEGIS delivered vs. only the version without it", size=48)
text(s, 0.67, 3.85, 3.7, 2.4, ["+6 points more parcels delivered", "+6 points more missions completed", "Parcel protection unchanged"],
     spacing=14)
series_chart(s, 4.6, 1.65, 8.1, 4.75, GUSTS, [("Without gradual turning", by_wind("V4"), PINK), ("AEGIS", by_wind("V4-G"), RED)],
             XL_CHART_TYPE.COLUMN_CLUSTERED)
notes(s, "Paired on the same 1,600 missions: 109 delivered only by AEGIS, 12 only by canonical V4. Delivery +6.1 pp [4.8, 7.4]; completion "
         "+5.5 pp [4.3, 6.8]; payload-threshold exceedance -0.6 pp [-1.8, +0.8]. Bars: delivered % per gust level, 400 missions each.",
      "Addendum K9 (claim B1); k_descriptive.json.")

# 16 ----------------------------------------------------------------- where we do not lead
s = slide("Where we do not lead", "Outside parcel carrying, our flight core is mid-pack")
bars(s, 0.55, 1.65, 6.6, 4.6, ["Adaptive INDI", "L1-MPC", "MPC", "L1 geometric", "Extreme Adaptation", "Our flight core",
                               "Our older version", "Geometric adaptive", "Geometric"],
     [2.19, 3.71, 3.95, 4.14, 4.33, 5.29, 6.43, 7.10, 7.86], [LGREY] * 5 + [RED] + [LGREY] * 3, fmt="0.0", vmax=9.5, size=15)
text(s, 0.67, 6.25, 6.4, 0.4, "Average rank on a public drone benchmark (1 = best)", size=16, color=GREY)
stat(s, 7.55, 1.7, 5.15, "6th of 9", "on the public AdaptiveQuadBench test")
label(s, 7.55, 3.25, 5.15, "Why AEGIS is not ranked", "The benchmark flies a bare drone with no arm and no parcel, so AEGIS's extra "
      "parts cannot run there.", h=1.5)
callout(s, 7.55, 5.35, 5.15, 1.05, "Broader carrying test: a tie with NMPC (no clear winner).")
notes(s, "AdaptiveQuadBench flies a bare quadrotor; the canonical V4 port keeps only the flight core. Mean rank over 21 cells 5.29 on held-out "
         "seed 2026 (5.19 on seed 42). AEGIS itself was never evaluated there. Addendum J: canonical V4 vs NMPC with shared mass handling "
         "-0.6 pp [-5.9, +4.6], inconclusive, not equivalence.", "independent_benchmark_aqb_seed2026.md; Addendum J.")

# 17 ----------------------------------------------------------------- limits + failure video
s = slide("Limits: strong wind still causes failures", "Delivery falls as gusts grow, and AEGIS can still fail")
series_chart(s, 0.55, 1.65, 6.3, 4.1, GUSTS, [("AEGIS", by_wind("V4-G"), RED), ("NMPC + our weighing", by_wind("NMPC + DOB (tuned) + prior03_w"), NAVY),
                                              ("L1 adaptive", by_wind("L1 (tuned)"), LGREY)], XL_CHART_TYPE.LINE_MARKERS, labels=False)
text(s, 0.67, 5.85, 6.2, 0.6, "Gust strength (RMS). 90% delivered up to 2.75 m/s.", size=16, color=GREY)
yb = video(s, "aegis_place_failure", 7.15, 1.55, 5.55, "A failure case (both versions)")
text(s, 7.15, yb + 0.15, 5.55, 1.2, ["0.4 kg parcel on a sharp zigzag.", "Both shake the parcel past the 0.5 g limit."], spacing=6)
notes(s, "AEGIS estimated 90 % delivery threshold 2.75 m/s RMS [2.64, 2.86], a model estimate within the tested range. At the strongest gusts "
         "AEGIS still delivers only 44 %. Video: development seed 363, zigzag, 0.4 kg, gusts x2; fixed rule: first mission where both AEGIS "
         "and canonical V4 fail. Both complete the registered mission but exceed the 0.5 g threshold, so neither is delivered; the placement "
         "after 20 s is a demonstration only.", "Addendum K (claim C1); k_descriptive.json; render_place_videos.py.")

# 18 ----------------------------------------------------------------- conclusion
s = slide("Conclusion", "A validated advantage for a specific job: carrying unknown parcels through strong gusts")
for i, (big, lab) in enumerate((("75%", "parcels delivered"), ("+20", "points vs. L1"), ("+13", "points vs. NMPC"), ("10 / 10", "controllers beaten"))):
    stat(s, 0.67 + i * 3.05, 1.75, 2.85, big, lab, size=44)
label(s, 0.67, 3.35, 5.8, "What makes it work", ["Weighs the parcel in flight", "Estimates and rejects the wind", "Turns gradually"], h=1.6)
label(s, 6.87, 3.35, 5.8, "What it does not show", ["Simulation only, no hardware yet", "Small advantage with light parcels",
                                                    "Not a general-purpose drone controller"], h=1.6)
callout(s, 0.67, 5.7, 12.0, 0.7, "Next step: hardware flights with a real gripper and measured parcel retention.")
notes(s, "Superiority holds over the ten tested configurations pooled over the registered 0.2-0.4 kg, 2.1-4.1 m/s envelope, not at every "
         "mass or wind and not against all possible controllers. Limits: simulation-only attached-mass model; small advantage at 0.2 kg; with "
         "20 ms of added actuation latency every tested transport controller delivered 0 of 200.", "Addendum K and J; claims audit.")

OUT.parent.mkdir(parents=True, exist_ok=True)
prs.save(str(OUT))
print("wrote", OUT, len(prs.slides._sldIdLst), "slides")
# Cups_Y1106
