"""Build the AEGIS final presentation (16:9) with python-pptx: 20 main slides + backup appendix, speaker notes on every slide.

    <aerial-contact python> Code/aegis/slides/build_deck.py     # writes Plots/AEGIS/AEGIS_Final_Presentation.pptx

Figures are the publication figures (Plots/AEGIS/figures, generated from the registered results); the delivery and ranking bar charts
are native PowerPoint charts. Numbers are copied from AEGIS_claims_vs_evidence.md / AEGIS_results_manifest.md (audited in
FINAL_CLAIMS_AUDIT.md). Controller colours match the figures: AEGIS #1b4f91, canonical V4 #74a7ea, L1 #eb6834, NMPC+shared #1baf7a.
"""
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[3]
FIG = ROOT / "Plots" / "AEGIS" / "figures"
OUT = ROOT / "Plots" / "AEGIS" / "AEGIS_Final_Presentation.pptx"

NAVY, BLUE, V4C, ORANGE, AQUA = "0F2A4D", "1B4F91", "74A7EA", "EB6834", "1BAF7A"
INK, MUTED, BG, CARD, LINE, GOLD = "1D232B", "5B6470", "F6F7F9", "FFFFFF", "D9DDE3", "8A5A00"
HEAD, BODY = "Calibri", "Calibri"
W, H = 13.333, 7.5


def rgb(h):
    return RGBColor.from_string(h)


prs = Presentation()
prs.slide_width, prs.slide_height = Inches(W), Inches(H)
BLANK = prs.slide_layouts[6]
N = {"i": 0}


def text(slide, x, y, w, h, runs, size=16, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, font=BODY,
         bullets=False, spacing=6, name=None):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    tf.vertical_anchor = anchor
    paras = runs if isinstance(runs, list) else [runs]
    for i, p in enumerate(paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = align
        para.space_after = Pt(spacing)
        if isinstance(p, str):
            segs = [(p, {})]
        elif isinstance(p, tuple) and len(p) == 2 and isinstance(p[0], str) and isinstance(p[1], dict):
            segs = [p]
        else:
            segs = list(p)
        for k, (st, opt) in enumerate(segs):
            r = para.add_run()
            r.text = ("•  " if bullets and k == 0 else "") + st
            f = r.font
            f.name = opt.get("font", font)
            f.size = Pt(opt.get("size", size))
            f.bold = opt.get("bold", bold)
            f.italic = opt.get("italic", False)
            f.color.rgb = rgb(opt.get("color", color))
    return tb


def rect(slide, x, y, w, h, fill, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = rgb(fill)
    if line:
        s.line.color.rgb = rgb(line)
        s.line.width = Pt(1)
    else:
        s.line.fill.background()
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    s.shadow.inherit = False
    return s


def chip(slide, label, x=None, y=0.42):
    col = {"INDEPENDENT": BLUE, "DEVELOPMENT": GOLD, "CONCEPTUAL": MUTED, "THIRD-PARTY": BLUE}.get(label.split()[0], MUTED)
    w = 0.45 + 0.105 * len(label)
    x = W - 0.55 - w if x is None else x
    s = rect(slide, x, y, w, 0.34, col, radius=0.5)
    tf = s.text_frame
    tf.margin_left = tf.margin_right = Inches(0.05)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = label
    r.font.size = Pt(10); r.font.bold = True; r.font.color.rgb = rgb("FFFFFF"); r.font.name = BODY
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE


def base(title, subtitle=None, section=None, dark=False, chiplabel=None):
    N["i"] += 1
    s = prs.slides.add_slide(BLANK)
    bg = s.background.fill
    bg.solid()
    bg.fore_color.rgb = rgb(NAVY if dark else BG)
    if not dark:
        text(s, 0.55, 0.32, 9.6, 0.75, [(title, {"bold": True})], size=28, color=INK, font=HEAD, name="Title")
        if subtitle:
            text(s, 0.55, 1.02, 11.8, 0.5, subtitle, size=15, color=MUTED)
        if chiplabel:
            chip(s, chiplabel)
        foot = "AEGIS  |  Payload-aware flight control for aerial transportation  |  RBE 594" + (f"  |  {section}" if section else "")
        text(s, 0.55, H - 0.42, 10, 0.3, foot, size=9.5, color=MUTED)
        text(s, W - 1.1, H - 0.42, 0.6, 0.3, str(N["i"]), size=9.5, color=MUTED, align=PP_ALIGN.RIGHT)
    return s


def image(slide, name, x, y, w=None, h=None):
    p = FIG / name
    iw, ih = Image.open(p).size
    if w and h:
        r = min(w / iw, h / ih)
        ww, hh = iw * r, ih * r
        x, y = x + (w - ww) / 2, y + (h - hh) / 2
    elif w:
        ww, hh = w, w * ih / iw
    else:
        ww, hh = h * iw / ih, h
    return slide.shapes.add_picture(str(p), Inches(x), Inches(y), Inches(ww), Inches(hh))


def stat(slide, x, y, w, big, label, color=BLUE, bigsize=40):
    rect(slide, x, y, w, 1.45, CARD, line=LINE)
    text(slide, x + 0.15, y + 0.08, w - 0.3, 0.8, [(big, {"bold": True})], size=bigsize, color=color, font=HEAD)
    text(slide, x + 0.15, y + 0.86, w - 0.3, 0.55, label, size=12, color=MUTED)


def card(slide, x, y, w, h, head, body, color=BLUE, size=13):
    rect(slide, x, y, w, h, CARD, line=LINE)
    o = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x + 0.2), Inches(y + 0.2), Inches(0.26), Inches(0.26))
    o.fill.solid(); o.fill.fore_color.rgb = rgb(color); o.line.fill.background()
    text(slide, x + 0.55, y + 0.12, w - 0.7, 0.45, [(head, {"bold": True})], size=size + 2, color=INK, font=HEAD)
    text(slide, x + 0.22, y + 0.62, w - 0.4, h - 0.7, body, size=size, color=INK, spacing=5)


def notes(slide, t):
    slide.notes_slide.notes_text_frame.text = t.strip()


def bar_chart(slide, x, y, w, h, cats, vals, colors, title, fmt='0.0"%"', vmax=100):
    cd = CategoryChartData()
    cd.categories = cats
    cd.add_series(title, vals)
    gf = slide.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(x), Inches(y), Inches(w), Inches(h), cd)
    ch = gf.chart
    ch.has_legend = False
    ch.has_title = False
    pl = ch.plots[0]
    pl.gap_width = 45
    pl.has_data_labels = True
    dl = pl.data_labels
    dl.number_format = fmt
    dl.number_format_is_linked = False
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    dl.font.size = Pt(11); dl.font.color.rgb = rgb(INK)
    ser = pl.series[0]
    for i, c in enumerate(colors):
        pt = ser.points[i]
        pt.format.fill.solid(); pt.format.fill.fore_color.rgb = rgb(c)
    ca = ch.category_axis
    ca.reverse_order = True
    ca.tick_labels.font.size = Pt(11.5); ca.tick_labels.font.color.rgb = rgb(INK)
    ca.format.line.color.rgb = rgb(LINE)
    va = ch.value_axis
    va.maximum_scale = vmax; va.minimum_scale = 0
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = rgb("E6E5E0")
    va.tick_labels.font.size = Pt(10); va.tick_labels.font.color.rgb = rgb(MUTED)
    va.format.line.fill.background()
    return ch


# ===================================================================== MAIN SLIDES
# 1 Title
s = base("", dark=True)
image(s, "render_aegis_title.png", 7.2, 0.0, w=6.133, h=7.5)
rect(s, 0, 0, 7.2, 7.5, NAVY, shape=MSO_SHAPE.RECTANGLE)
text(s, 0.7, 1.35, 6.3, 1.2, [("AEGIS", {"bold": True})], size=66, color="FFFFFF", font=HEAD)
text(s, 0.7, 2.55, 6.3, 0.6, "Adaptive Estimation and Gust-resilient Integrated Stabilization", size=17, color="A9C4EA")
text(s, 0.7, 3.35, 6.2, 1.5, [("Payload-Aware Flight Control for Robust Aerial Transportation in Gusty Environments", {"bold": True})],
     size=24, color="FFFFFF", font=HEAD)
text(s, 0.7, 5.35, 6.2, 0.9, ["Ashish Sukumar  ·  Sahil Gajera", "RBE 594 Capstone  ·  Worcester Polytechnic Institute  ·  December 2026"],
     size=14, color="C9D6E8", spacing=3)
text(s, 0.7, 6.6, 6.2, 0.4, "Simulation study (MuJoCo 3.16). Image: rendered simulation model.", size=10, color="8FA3BF")
notes(s, """
Good morning. Our project is AEGIS, a payload-aware flight controller for a quadrotor with a four-joint arm that picks up parcels of unknown
mass and carries them through strong, gusty wind. Everything I will show is simulation: MuJoCo for the transport missions, and the
third-party AdaptiveQuadBench for a general benchmark. The picture is a render of our simulation model in its carrying pose.
In the next twenty minutes: why transport is hard, how AEGIS works, the one improvement we validated independently - gradual heading
recovery - and how good the controller really is, including where it is not better.
""")

# 2 Motivation
s = base("Why aerial transportation is hard", "A grasp changes the vehicle; wind changes it again", "Motivation")
card(s, 0.55, 1.75, 3.95, 2.1, "Unknown payload", ["Mass, CoM and inertia shift the instant the gripper closes.",
     "The controller must compensate before it can measure the parcel."], color=BLUE, size=14)
card(s, 4.69, 1.75, 3.95, 2.1, "Strong, variable wind", ["Gusts act on the body while the CoM sits out toward the arm.",
     "A horizontal wind force becomes a yaw disturbance."], color=AQUA, size=14)
card(s, 8.83, 1.75, 3.95, 2.1, "Weak yaw authority", ["Yaw comes only from rotor drag: 0.32 N m at most,",
     "typically ~0.10 N m left after roll and pitch."], color=ORANGE, size=14)
text(s, 0.55, 4.3, 12.2, 1.6, [(("Target application: ", {"bold": True}), ("reliable delivery of unknown 0.2–0.4 kg parcels in strong gusts — not universally "
     "better quadrotor control.", {}))], size=18, color=INK)
notes(s, """
Three things make this hard. First, the payload is unknown: at the grasp the total mass, the centre of mass and the inertia all jump,
and the controller has to act before it has weighed the parcel. Second, wind: the drag acts on the body, but the centre of mass is
displaced toward the arm, so the wind also produces a yaw moment. Third, a quadrotor's yaw authority is tiny - only rotor drag, 0.32
newton-metres in our model, and usually about a third of that after roll and pitch are served.
Our application is specific: deliver unknown medium parcels in strong gusts. We are not claiming a universally better quadrotor controller.
""")

# 3 Transport != tracking
s = base("Transportation is not trajectory tracking", "A mission counts only if all three criteria hold", "Motivation")
for i, (h, b, c) in enumerate((("Completes", "no crash, no floor contact,\ntilt ≤ 100°", BLUE), ("Stays in the corridor", "never more than 1 m\nfrom the path", AQUA),
                              ("Protects the payload", "payload acceleration never\n> 0.5 g for 50 ms", ORANGE))):
    x = 0.8 + i * 4.1
    rect(s, x, 1.9, 3.6, 2.2, CARD, line=LINE)
    o = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x + 1.45), Inches(2.05), Inches(0.7), Inches(0.7))
    o.fill.solid(); o.fill.fore_color.rgb = rgb(c); o.line.fill.background()
    text(s, x + 1.45, 2.13, 0.7, 0.55, [(str(i + 1), {"bold": True})], size=22, color="FFFFFF", align=PP_ALIGN.CENTER)
    text(s, x + 0.2, 2.85, 3.2, 0.45, [(h, {"bold": True})], size=17, align=PP_ALIGN.CENTER)
    text(s, x + 0.2, 3.3, 3.2, 0.75, b, size=13, color=MUTED, align=PP_ALIGN.CENTER)
text(s, 0.8, 4.5, 11.8, 1.8, ["A controller can track closely and still fail the mission — or give up a little tracking to deliver more parcels.",
     "The simulator has no grasp-contact model: the 0.5 g threshold is a retention surrogate. We report “payload acceleration threshold "
     "exceeded”, never “slipped”."], size=15, bullets=True)
notes(s, """
Our primary metric is delivery. A mission is delivered only if the flight completes, never leaves a one-metre corridor, and never
accelerates the payload above half a g for fifty milliseconds. Tracking error is secondary. This matters: a controller can track
beautifully and still drop the parcel, and a slightly sloppier controller can deliver more.
One honesty point up front: the simulator has no grasp contact model, so the acceleration threshold is a surrogate. When it is exceeded we
say exactly that; we never claim the parcel slipped.
""")

# 4 RQs
s = base("Research questions", "Each answered by its own evidence", "Objectives")
rq = ["Can payload-aware control improve transport reliability in strong gusts?", "Does AEGIS beat competently tuned competitors in its intended application?",
      "Does the advantage remain when competitors get the same shared mission layer?", "Does gradual heading recovery reduce heading-related failures?",
      "What are the reliable operating boundaries in payload mass and wind?", "Can learning-assisted mass estimation improve accuracy (separately from transport)?"]
for i, q in enumerate(rq):
    col, row = i % 2, i // 2
    x, y = 0.55 + col * 6.2, 1.75 + row * 1.5
    rect(s, x, y, 6.0, 1.3, CARD, line=LINE)
    text(s, x + 0.2, y + 0.2, 0.9, 0.9, [(f"RQ{i + 1}", {"bold": True})], size=22, color=BLUE, font=HEAD)
    text(s, x + 1.2, y + 0.18, 4.6, 1.0, q, size=15, anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.55, 6.35, 12, 0.5, "The 0.2–0.4 kg strong-gust envelope was identified from development results, then tested on reserved seeds.", size=13, color=MUTED)
notes(s, """
Six research questions, and we keep their evidence separate. RQ1 and 2: does payload-aware control help, and does it beat competently
tuned competitors? RQ3: does it still win if the competitors get our mission layer? RQ4: does the heading governor help? RQ5: where are the
limits? RQ6, a separate estimation question: can learning help weigh the parcel faster?
Important: we chose the medium-payload, strong-gust envelope after seeing development results, and then tested it on seeds we had never flown.
""")

# 5 Robot & simulation
s = base("Robot and simulation", "1.52 kg quadrotor with a 4-joint arm, simulated in MuJoCo 3.16", "System", chiplabel="CONCEPTUAL / MODEL")
image(s, "fig02_aerial_manipulator_geometry.png", 0.4, 1.55, w=8.3, h=4.9)
text(s, 8.9, 1.7, 4.0, 4.9, ["Body 1.05 kg + arm 0.47 kg; rotors ±0.1 m, 10 N each", "Servos 3 N m stall, friction, torque–speed limit",
     "Parcel: attached point mass at the gripper (no contact model)", "Plant errors per flight: rotor lag 35 ms ±15 %, thrust ±5 %, yaw drag ±10 %",
     "Estimate 10 ms old; IMU noise and bias; mocap 100 Hz", "Wind: Ornstein–Uhlenbeck gusts, 1.38 m/s RMS per gust level (×1.5–×3 = 2.1–4.1 m/s)"],
     size=13, bullets=True, spacing=7)
notes(s, """
The robot is a 1.05 kilogram quadrotor with a 0.47 kilogram four-joint arm. Every flight draws its own hidden plant errors - rotor lag,
thrust and yaw-drag errors, mass errors, torque-reading errors - and the controller flies on a ten-millisecond-old estimate. Wind is an
Ornstein-Uhlenbeck gust process; one gust level is 1.38 metres per second RMS, and our strong-gust range is levels 1.5 to 3, so 2.1 to 4.1.
The parcel is an attached mass at the gripper. The right panel shows the geometry to scale: the reach keeps the centre-of-mass offset at 6 cm.
""")

# 6 Architecture
s = base("AEGIS architecture", "Established techniques, integrated for transport — plus one validated improvement", "Controller", chiplabel="CONCEPTUAL")
image(s, "fig01_aegis_architecture.png", 0.6, 1.5, w=12.1, h=5.45)
notes(s, """
This is the controller. Sensors feed a ten-millisecond-old estimate. Payload identification weighs the parcel with the arm's own joint
torques, with a temporary 0.3 kg prior across the grasp. A momentum observer estimates the wind force. The arm layer chooses the reach and
damping from the estimated mass. Translational control works on the centre of mass with a wind feed-forward and a 0.4 g acceleration limit
while carrying. Attitude control is geometric SE(3) control with inertia-scaled, gust-adaptive gains, and allocation serves roll and pitch
first, yaw last.
Everything in light blue is an established technique; our contribution is the integration for transport. The dark blue block - heading
management with the 60-degree governor - is the only difference between AEGIS and the frozen canonical V4.
""")

# 7 Payload identification
s = base("Payload identification and adaptation", "Conservative first, accurate second", "Controller")
card(s, 0.55, 1.7, 4.0, 2.9, "Temporary 0.3 kg prior", ["From the grasp (5.0 s) to 5.6 s the controller assumes 0.3 kg.",
     "Grasp-instant compensation for medium parcels; delays the light-parcel reach-out."], color=BLUE)
card(s, 4.7, 1.7, 4.0, 3.0, "Joint-torque weighing", ["Least-squares fit of calibrated shoulder, elbow and wrist torque residuals.",
     "1 s window, 10 Hz updates; no extra sensor."], color=BLUE)
card(s, 8.85, 1.7, 3.95, 3.0, "Payload-aware arm", ["Reach keeps the CoM offset ≤ 6 cm: φmax(m̂).",
     "Damping D = max(D0, 2ζ√(K I(m̂))), ζ = 0.8007."], color=BLUE)
stat(s, 0.55, 5.0, 3.6, "+15–17 pp", "delivery from the prior (development decomposition)")
stat(s, 4.3, 5.0, 3.6, "1963 vs 1576", "prior vs weighing only, of 2240 missions (development)", bigsize=32)
stat(s, 8.05, 5.0, 4.75, "974 vs 905", "payload-aware reach vs fixed pose, of 1120 (development)", bigsize=32)
chip(s, "DEVELOPMENT")
notes(s, """
Payload handling is conservative first and accurate second. From the grasp until 5.6 seconds the controller assumes 0.3 kilograms; then the
arm weighs the parcel with its own joint torques. The reach keeps the centre-of-mass offset under 6 centimetres, and the arm damping scales
with the joint inertia including the estimated parcel.
On development data the prior is worth 15 to 17 percentage points of delivery: weighing alone delivers 1576 of 2240, with the prior 1963 -
better even than giving the controller the true mass at the grasp, 1610. The reach beats a fixed balancing pose, 974 versus 905.
""")

# 8 Wind rejection
s = base("Wind rejection and flight stabilization", "Measure the wind, adapt the gains, limit what the payload feels", "Controller")
card(s, 0.55, 1.7, 3.95, 2.6, "Momentum observer", ["F̂ = kₒ(m v − p₀ − ∫(R e₃ f̂ − m g e₃ + F̂) dt)",
     "Wind feed-forward inside the acceleration limit."], color=AQUA)
card(s, 4.69, 1.7, 3.95, 2.6, "Gust-adaptive attitude gains", ["Gains from the composite inertia J_c;",
     "bandwidth moves with the measured gust level (4–12 rad/s)."], color=AQUA)
card(s, 8.83, 1.7, 3.95, 2.6, "Payload acceleration limit", ["Total horizontal command capped at 0.40 g while carrying.",
     "Off without a parcel: agile flight restored."], color=AQUA)
text(s, 0.55, 4.7, 12.2, 1.4, ["Historical factorial (earlier finish rule): gust-adaptive stiffness was the largest single effect (88–89 % vs 45–51 % finished).",
     "Stiffer rejection is not better here: attitude integrals and torque observers improved tracking but lost parcels (226–284 vs 290 of 400)."],
     size=14, bullets=True)
chip(s, "DEVELOPMENT")
notes(s, """
Wind handling has three parts. A momentum observer reconstructs the external force from the momentum balance, and its estimate is fed
forward inside the acceleration limit. Attitude gains come from the current composite inertia and stiffen or soften with the measured gust
level. And the total horizontal command is capped at 0.4 g while a parcel is carried.
A lesson from development: stiffer disturbance rejection is not better for transport. Attitude integrators and torque observers improved
tracking but lost parcels at every gain we tried.
""")

# 9 Heading failure
s = base("Identifying the dominant failure: heading", "Diagnosis of canonical V4 failures in strong gusts", "Heading", chiplabel="DEVELOPMENT")
image(s, "fig14_heading_failure_mechanisms.png", 0.45, 1.55, w=8.0, h=4.0)
stat(s, 8.75, 1.65, 4.05, "26 of 45", "failures start with a heading demand")
stat(s, 8.75, 3.25, 4.05, "0.32 N m", "absolute yaw limit; median ~0.10 N m left after roll/pitch")
stat(s, 8.75, 4.85, 4.05, "9 of 24", "x3 failures: heading lost while yaw was feasible", bigsize=36)
text(s, 0.55, 5.8, 8.0, 0.9, "Wind acts on the body; the CoM offset makes it a yaw moment (~0.06 N m RMS, P90 0.10 N m). A strict heading "
     "reference then saturates yaw and winds up the heading integral.", size=13, color=INK)
notes(s, """
The internal audit asked: when canonical V4 fails in strong gusts, what fails first? In 26 of 45 failures it was a heading demand. The
physics: drag acts at the body, the centre of mass is offset toward the arm, so wind produces a yaw moment of the same order as the yaw
room the rotors have left. At the strongest gusts, 9 of 24 failures were heading losses while the yaw demand was still feasible - so
recoverable by control, not limited by hardware. Only 3 exceeded the yaw authority.
""")

# 10 Governor
s = base("Gradual heading recovery", "Change the reference, not the authority", "Heading", chiplabel="CONCEPTUAL")
image(s, "fig15_heading_governor_illustration.png", 0.45, 1.5, w=7.6, h=4.9)
rect(s, 8.3, 1.65, 4.5, 1.55, CARD, line=LINE)
text(s, 8.45, 1.72, 4.2, 1.4, [("ψ′ₜ = wrap(ψ + sat₆₀°(wrap(ψₜ − ψ)))", {"bold": True, "size": 15}),
     ("then the unchanged 45°/s rate limit", {"size": 12, "color": MUTED})], size=15, align=PP_ALIGN.CENTER)
text(s, 8.3, 3.4, 4.5, 3.0, ["Target kept within 60° of the current heading", "A lost heading is not demanded back at once",
     "No extra yaw authority, no allocation or scoring change", "Inputs: estimated attitude and observer force only",
     "Rejected alternatives: anti-windup (+2/+3, n.s.); arm-yaw actuation (40 vs 49 of 60)"], size=13.5, bullets=True)
notes(s, """
The fix is gradual heading recovery. After the wind-aware heading target is computed, the governor clips it to within 60 degrees of the
current heading, and the existing 45-degrees-per-second rate limit applies as before. So when a gust turns the body, the reference is
dragged along and then walks back at a feasible rate, instead of demanding 150 degrees back at once and saturating.
It does not add yaw authority and it does not change the scoring. We tried two alternatives first: integrator anti-windup changed delivery
by only two or three missions, and using the arm-yaw joint as a heading actuator made delivery worse.
""")

# 11 Methodology
s = base("Fair, pre-registered methodology", "Development seeds for design; reserved seeds for claims", "Method")
steps = [("Develop", "all design choices,\nincl. the 60° value"), ("Replicate", "heading governor on\nnew development seeds"),
         ("Register", "Addendum K (Nov 30,\n09:24 EST) + J-A1"), ("Fly reserved", "K: seeds 24000–24799\n15,720 flights"), ("Analyse", "frozen code;\ngates must pass")]
for i, (a, b) in enumerate(steps):
    x = 0.55 + i * 2.5
    rect(s, x, 1.75, 2.25, 1.55, BLUE if i == 3 else CARD, line=None if i == 3 else LINE)
    text(s, x + 0.1, 1.85, 2.05, 0.45, [(a, {"bold": True})], size=16, color="FFFFFF" if i == 3 else INK, align=PP_ALIGN.CENTER)
    text(s, x + 0.1, 2.32, 2.05, 0.9, b, size=12, color="E8EEF8" if i == 3 else MUTED, align=PP_ALIGN.CENTER)
text(s, 0.55, 3.65, 12.2, 2.9, ["Competitors: NMPC+DOB, INDI, L1, Neural-Fly, PID+I — each tuned with our budget (40 candidates × 60 missions); AEGIS not retuned",
     "Complete system (own mission handling) and shared component (+ our mass handling) versions of every competitor",
     "Unit = seed (shared wind): clustered McNemar (Durkalski 2003), seed-cluster bootstrap CIs, Holm within each family",
     "Claim only if Holm p < 0.05 AND CI lower bound > 0; AEGIS recommended only if it beats V4 and passes 5 pp non-inferiority",
     "Validity gates: file completeness, manifests, identical wind per mission, bit-identical re-flights — all passed"], size=14, bullets=True, spacing=8)
notes(s, """
How we made the comparison fair. Everything was designed on development seeds. The heading governor was replicated on new development
seeds. Then we registered Addendum K, with a time stamp, before flying any reserved seed, and flew 15,720 flights on seeds 24000 to 24799.
Every competitor was tuned for this exact task with the same budget our controller had, and each appears twice: as a complete system and
with our shared mass handling. Missions that share a seed share a wind realisation, so the seed is the statistical unit; we use a clustered
McNemar test with cluster-bootstrap intervals and Holm correction. A claim needs both a corrected p below 0.05 and a confidence interval
above zero.
""")

# 12 Independent results (native chart)
s = base("Independent result: AEGIS delivers the most parcels", "0.2–0.4 kg, gust RMS 2.1–4.1 m/s, reserved seeds (Addendum K)", "Results", chiplabel="INDEPENDENT")
cats = ["AEGIS", "Canonical V4", "NMPC+DOB + shared", "L1+shared", "NMPC+DOB", "L1", "INDI+shared", "Neural-Fly+shared", "INDI", "PID+I+shared", "Neural-Fly", "PID+I"]
vals = [75.1, 69.0, 62.4, 60.2, 56.5, 55.4, 55.4, 52.0, 51.9, 46.8, 46.2, 43.0]
cols = [BLUE, V4C, AQUA, "A3A19B", "A3A19B", ORANGE, "A3A19B", "A3A19B", "A3A19B", "A3A19B", "A3A19B", "A3A19B"]
bar_chart(s, 0.45, 1.5, 7.9, 5.4, cats, vals, cols, "Delivered (%)")
stat(s, 8.65, 1.6, 4.15, "+19.7 pp", "vs tuned L1 (complete): 1201 vs 886 of 1600 [+17.3, +22.1]")
stat(s, 8.65, 3.2, 4.15, "+12.7 pp", "vs tuned NMPC + shared mass handling: 1201 vs 998 [+10.4, +15.1]")
stat(s, 8.65, 4.8, 4.15, "10 / 10", "tuned configurations beaten; Holm-corrected, every CI > 0", bigsize=36)
text(s, 0.55, 6.85, 8, 0.3, "AEGIS, V4, L1, NMPC+shared: 1600 missions each; others 800.", size=10, color=MUTED)
notes(s, """
The headline. On 1,600 independent matched missions, AEGIS delivered 1201 parcels, 75 percent. The strongest complete-system competitor,
tuned L1, delivered 886: plus 19.7 percentage points, interval 17.3 to 22.1. Tuned NMPC, even with our shared mass handling, delivered 998:
plus 12.7 points. AEGIS beat all ten tuned configurations, every comparison Holm-corrected with its interval above zero.
Note the canonical V4 bar at 69 percent - that is AEGIS without the governor, already ahead of every competitor.
""")

# 13 AEGIS vs V4
s = base("AEGIS vs canonical V4: the governor alone", "Identical independent missions (Addendum K9)", "Results", chiplabel="INDEPENDENT")
image(s, "fig06_aegis_vs_canonical_v4.png", 0.45, 1.5, w=8.2, h=4.6)
stat(s, 8.9, 1.6, 3.9, "+6.1 pp", "1201 vs 1104 of 1600 [+4.8, +7.4]")
stat(s, 8.9, 3.2, 3.9, "109 : 12", "missions delivered only by AEGIS : only by V4", bigsize=36)
stat(s, 8.9, 4.8, 3.9, "+5.5 pp", "completion [+4.3, +6.8]; exceedances not increased [−1.8, +0.8]")
text(s, 0.55, 6.3, 8.2, 0.6, "Positive at every gust level and mass. Development mechanism: heading-loss episodes 1054 → 538, same yaw request.", size=13)
notes(s, """
Now the governor alone. Same missions, same everything except one setting. AEGIS 1201, canonical V4 1104: plus 6.1 points, interval 4.8
to 7.4. 109 missions were saved by the governor, 12 lost. Completion went up 5.5 points and payload threshold exceedances did not increase.
The gain is positive at every gust level and every mass. Heading was not logged in K, so the mechanism evidence is the development
replication: heading-loss episodes halved with the same yaw request. By our pre-registered rule, AEGIS is the recommended configuration.
""")

# 14 Envelope
s = base("Operating envelope", "Estimates within the tested range — not a safety guarantee", "Envelope", chiplabel="INDEPENDENT")
image(s, "fig08_reliability_vs_wind.png", 0.45, 1.5, w=7.6, h=4.9)
stat(s, 8.4, 1.6, 4.4, "2.75 m/s", "AEGIS w90 RMS gust [2.64, 2.86]; w95 2.34 [2.19, 2.48]")
stat(s, 8.4, 3.2, 4.4, "2.51 m/s", "V4 w90 [2.40, 2.62]; development 2.61 (reproduced)", color=V4C)
rect(s, 8.4, 4.8, 4.4, 1.6, CARD, line=LINE)
text(s, 8.55, 4.88, 4.1, 1.5, ["No advantage over L1 at 0.2 kg (−0.3 pp)", "Advantage grows to +25.9 pp at 0.4 kg", "At x1 all configurations deliver 93.5–99.5 %"],
     size=12.5, bullets=True, spacing=3)
notes(s, """
Where does it work? Fitting delivery against RMS gust speed, AEGIS keeps an estimated 90 percent delivery up to 2.75 metres per second,
95 percent up to 2.34. These are model estimates within the tested range, not guarantees, and the AEGIS fit has no level-1 missions. The
independent estimate for canonical V4, 2.51, reproduces the development value of 2.61.
And where it does not: at 0.2 kg there is no advantage over L1; the advantage grows with mass to almost 26 points at 0.4 kg; and in light
wind everyone delivers.
""")

# 15 Tracking/completion
s = base("Tracking, completion and payload protection", "Better tracking without trading away completion or payload protection", "Results", chiplabel="INDEPENDENT")
image(s, "fig12_tracking.png", 0.4, 1.5, w=6.4, h=3.7)
image(s, "fig13_completion_exceedance.png", 6.85, 1.5, w=6.1, h=3.7)
text(s, 0.55, 5.45, 12.2, 1.3, ["Claim C holds: paired RMSE +4.9 cm vs L1 and +10.8 cm vs NMPC+shared (competitor − V4); completion +12.6 / +6.4 pp",
     "Exceedances within the 5 pp margin (−1.0 and −0.2 pp). Energy within 2 %; controller time 0.47 ms (AEGIS, Python) vs 2 ms period"], size=13.5, bullets=True)
notes(s, """
Tracking. Canonical V4 tracks better than both primary competitors on jointly completed missions - by 4.9 cm against L1 and 10.8 against
NMPC - while completing more missions and keeping exceedances within the five-point margin. Energy is the same within 2 percent, and the
controller takes about half a millisecond per call in Python, well inside the 2 ms control period.
""")

# 16 Mass estimation
s = base("Learning-assisted mass estimation", "A separate estimation result — AEGIS itself uses no learned model", "Estimation", chiplabel="INDEPENDENT + DEVELOPMENT")
image(s, "fig23_mass_estimation_conventional_vs_learned.png", 0.45, 1.5, w=8.0, h=3.6)
stat(s, 8.7, 1.6, 4.1, "30 vs 95 g", "MAE at 50 ms: residual ridge vs pooled physics (independent)", bigsize=36)
stat(s, 8.7, 3.2, 4.1, "5–8 g", "gain vs a per-prior physics calibration (development)", color=GOLD, bigsize=36)
text(s, 0.55, 5.35, 12.2, 1.4, ["Residual ridge on 308 grasp-transient features (0.15 ms per estimate); training frozen, seeds separated",
     "Downstream negative result: no integration beat the 0.3 kg prior (1749 / 1727 vs 1963 of 2240) — the reach must not react early"],
     size=13.5, bullets=True)
notes(s, """
Our sixth question was about learning. A residual ridge regression corrects a physics-based estimate from the first tens of milliseconds
after the grasp. On the independent split it cut the error at 50 ms from 95 to 30 grams. Be careful with that number: the registered physics
baseline uses one calibration pooled over four mass priors, which inflates its error; against a per-prior calibration the gain is only 5 to
8 grams.
And the important negative result: putting any rapid estimate into the controller reduced delivery. The prior already captures the benefit,
and the reach must not react to an early estimate. AEGIS is not an ML-controlled system.
""")

# 17 AQB
s = base("Independent general-purpose benchmark", "AdaptiveQuadBench evaluated a port of canonical V4 — never AEGIS", "Benchmark", chiplabel="THIRD-PARTY")
cats = ["Adaptive INDI", "L1-MPC", "MPC", "L1 geometric", "Extreme Adapt.", "V4 port", "V1 port", "Geometric adaptive", "Geometric"]
vals = [2.19, 3.71, 3.95, 4.14, 4.33, 5.29, 6.43, 7.10, 7.86]
cols = ["A3A19B"] * 5 + [V4C] + ["A3A19B"] * 3
ch = bar_chart(s, 0.45, 1.5, 7.4, 5.2, cats, vals, cols, "Mean rank", fmt="0.00", vmax=9)
stat(s, 8.2, 1.6, 4.6, "6th of 9", "mean rank 5.29 (seed 2026) / 5.19 (seed 42)", color=V4C)
rect(s, 8.2, 3.2, 4.6, 3.3, CARD, line=LINE)
text(s, 8.35, 3.28, 4.3, 3.2, [(("Strong: ", {"bold": True}), ("external force (4 N at 1 m rule, best), wind, delay margin 0.06 s (tied best)", {}))], size=13)
text(s, 8.35, 4.4, 4.3, 2.0, [(("Weak: ", {"bold": True}), ("rotor-efficiency loss, torque disturbances, model uncertainty. Port lacks the arm, parcel layers and yaw-last allocator.", {}))], size=13)
text(s, 0.55, 6.7, 7.4, 0.3, "Mean rank over 21 cells x 100 trials, lower is better (seed 2026).", size=10, color=MUTED)
notes(s, """
To bound our claims we ran a third-party general-purpose benchmark, AdaptiveQuadBench, on its original seed and a held-out seed. It
evaluated a port of canonical V4's flight controller - no arm, no parcel layers - not AEGIS. It ranks sixth of nine on both seeds.
It is strongest under external forces and has the largest delay margin, and it is weak against rotor-efficiency loss, torque disturbances
and model uncertainty - exactly where stiff rejection pays, which our task punishes. So: specialised, not universal.
""")

# 18 Limitations
s = base("Limitations and negative findings", "Reported, not hidden", "Limitations")
left = ["Simulation only; no hardware validation", "Attached-mass parcel, no grasp-contact model (threshold surrogate)",
        "Envelope 0.2–0.4 kg selected after development", "No advantage over L1 at 0.2 kg", "Rotor-drag yaw authority bounds heading"]
right = ["Addendum J: V4 vs NMPC + shared mass handling −0.6 pp [−5.9, +4.6] — superiority not established",
         "V4 port 6th of 9 on AdaptiveQuadBench", "+20 ms actuation latency: every controller 0 of 200",
         "Learned mass estimate: no transport benefit", "Thresholds are estimates with uncertainty"]
text(s, 0.55, 1.7, 6.0, 4.8, left, size=15, bullets=True, spacing=12)
text(s, 6.75, 1.7, 6.0, 4.8, right, size=15, bullets=True, spacing=12)
notes(s, """
Limitations, stated plainly. Simulation only. The parcel is an attached mass, so payload protection is a threshold, not observed retention.
We picked the medium envelope after development. At 0.2 kg we are no better than L1. Yaw authority is physical.
In the broader Addendum J, canonical V4 did not beat NMPC with our shared mass handling: minus 0.6 points, inconclusive - which is not the
same as equivalent. The general benchmark ranks the V4 port sixth. With 20 ms added actuation latency every controller failed every
mission. And the learned estimator did not help transport.
""")

# 19 Contributions
s = base("Research contributions", None, "Contributions")
cards = [("1  Integrated payload-aware control", "Established techniques integrated for unknown-payload transport; self-contained, code-verified formulation.", BLUE),
         ("2  Gradual heading recovery", "60° heading-reference governor; diagnosis → replication → independent +6.1 pp.", BLUE),
         ("3  Quantified operating envelope", "w90 2.75 m/s with uncertainty; observed rates per cell; where the advantage disappears.", AQUA),
         ("4  Learning-assisted mass estimation", "Residual ridge: better accuracy; negative downstream integration reported.", GOLD)]
for i, (h, b, c) in enumerate(cards):
    col, row = i % 2, i // 2
    card(s, 0.55 + col * 6.2, 1.55 + row * 2.45, 6.0, 2.15, h, [b], color=c, size=17)
notes(s, """
Four contributions. One: an integrated, payload-aware controller for transport, with a formulation verified against the code - the components
are established; the integration and its fair evaluation are ours. Two: gradual heading recovery, taken from failure diagnosis through a
failed first test and a successful replication to independent validation. Three: a quantified operating envelope with uncertainty. Four:
learning-assisted mass estimation, reported with its negative downstream result.
""")

# 20 Conclusion
s = base("", dark=True)
text(s, 0.8, 0.8, 11.7, 0.9, [("Conclusion", {"bold": True})], size=36, color="FFFFFF", font=HEAD)
for i, (big, lab) in enumerate((("75.1 %", "AEGIS delivery vs 43–62 % for ten tuned configurations"),
                                ("+6.1 pp", "from gradual heading recovery alone, independently validated"),
                                ("2.75 m/s", "estimated 90 % delivery threshold (0.2–0.4 kg)"))):
    x = 0.8 + i * 4.0
    rect(s, x, 2.0, 3.7, 2.0, "16375F")
    text(s, x + 0.2, 2.15, 3.3, 0.9, [(big, {"bold": True})], size=40, color="FFFFFF", font=HEAD)
    text(s, x + 0.2, 3.05, 3.3, 0.9, lab, size=13, color="C9D6E8")
text(s, 0.8, 4.4, 11.7, 2.2, ["Specialised, independently validated advantage for unknown-parcel transport in strong gusts — in simulation",
     "Not universally superior: light parcels, weak wind, broader shared-component NMPC (inconclusive), 6th of 9 general benchmark",
     "Next: hardware validation, grasp-contact modelling, yaw-authority management"], size=17, color="FFFFFF", bullets=True, spacing=10)
notes(s, """
To conclude. AEGIS delivered 75 percent of independent strong-gust missions against 43 to 62 percent for ten competently tuned
configurations. Gradual heading recovery alone added 6.1 points, validated on reserved seeds. The estimated 90 percent delivery threshold is
2.75 metres per second RMS gust.
It is not the best controller at everything, and we showed exactly where it is not. Within its envelope, and in simulation, it is a
particularly effective controller for robust aerial transportation. The next step is hardware. Thank you - happy to take questions.
""")

# ===================================================================== BACKUP
s = base("Backup", dark=True)
text(s, 0.8, 3.0, 11, 1.2, [("Backup slides", {"bold": True})], size=40, color="FFFFFF", font=HEAD)
text(s, 0.8, 4.1, 11, 1.0, "Equations · parameters · statistics · shared components · ablations · failed directions · reproducibility · AdaptiveQuadBench · Q&A",
     size=16, color="C9D6E8")
notes(s, "Backup appendix.")

s = base("B1  Controller equations (verified against the code)", None, "Backup")
eqs = ["Position: A = −kₓeₓ − kᵥeᵥ + m g e₃ + m a_cmd,   f = A·R e₃,   b₃d = A/‖A‖   (kₓ = mωₓ², kᵥ = 2ζₓmωₓ; 2.2 rad/s, 0.9)",
       "Command: τ = a_d − F̂/m − p − kᵢI;  τₓᵧ ← τₓᵧ min(1, a_lim/‖τₓᵧ‖);  a_cmd = τ + p   (a_lim = 0.40 g while carrying)",
       "Observer: F̂ = kₒ(m v − p₀ − ∫(R e₃ f̂_r − m g e₃ + F̂)dt),  ‖F̂‖ ≤ 0.5 m g,  kₒ = 2.8827 s⁻¹",
       "Heading: ψₜ = wrap(atan2(−F̄_y, −F̄_x) − α);  ψ′ₜ = wrap(ψ + sat₆₀°(wrap(ψₜ − ψ)));  rate ≤ 45°/s",
       "Attitude: M = −K_R e_R − K_Ω Ω + Ω×J_cΩ + r_c×f e₃ + M_h − (k_R,z/tᵢ) I_ψ e₃;  K_R,ii = J_c,ii (sᵢω_a)², s = (1, 1, 0.3)",
       "Gust schedule: ω_a = clip(ω_p + (8.8835 − ω_p)γ, 4, 12) after the grasp;  γ = clip(√ḡ₂/(0.0324 m g), 0, 1)",
       "Weighing: m̂ = Σxᵀr / Σxᵀx (1 s window, joints 2–4);  prior 0.3 kg on [5.0, 5.6) s",
       "Reach: φmax(m) = clip(asin min(1, D_lim(M_r+m)/(S_arm + m s_e)), 0.3, π/2);  damping Dⱼ = max(Dⱼ₀, 2ζ√(KⱼIⱼ)), ζ = 0.8007",
       "Allocation: roll/pitch first (shift + clip to [0, 10] N), yaw with the remaining room, |M_z| ≤ 0.32 N m"]
text(s, 0.55, 1.3, 12.3, 5.6, eqs, size=13.5, spacing=9, font="Cambria Math")
notes(s, "Full formulation: report Section 4 and Table 3. Every equation traced to the code (quadrotor_sim, extra_wind_aware, harness, v4i_hooks, real_sim, armature_damping, extra_reach, calibrated_load, payload_handling).")

s = base("B2  Exact parameter values", None, "Backup")
rows = [("Control / estimate", "500 Hz; estimate 10 ms old; mocap 100 Hz; mass 10 Hz"), ("Position", "ωx 2.2 rad/s, ζx 0.9; ki 4 s⁻³, |ki I| ≤ 0.3 g"),
        ("Acceleration limit", "0.40 g = 3.924 m/s², only while carrying"), ("Observer", "k_obs 2.8827 s⁻¹; clip 0.5 m g"),
        ("Gusts", "ω_g 8.8835 rad/s; full gust 0.0324 m g; clip [4, 12] rad/s"), ("Attitude", "ζR 0.8; yaw scale 0.3"),
        ("Heading", "low-pass 1 s; threshold 0.06 m g; 45°/s; ti 0.5 s, |I| ≤ 0.5 rad s; governor 60°"),
        ("Payload", "prior 0.3 kg on [5.0, 5.6) s; wrist +0.6 rad (0.35 s cosine)"), ("Reach / damping", "D_lim 0.06 m; φmin 0.3 rad; filter 8 rad/s; ζ 0.8007; K (6, 6, 3, 1) N m/rad"),
        ("Rotors", "±0.1 m; [0, 10] N; cτ 0.016 m; |Mz| ≤ 0.32 N m; lag 35 ms")]
tbl = s.shapes.add_table(len(rows), 2, Inches(0.55), Inches(1.35), Inches(12.2), Inches(5.3)).table
tbl.first_row = False
tbl.columns[0].width = Inches(3.0); tbl.columns[1].width = Inches(9.2)
for i, (a, b) in enumerate(rows):
    for j, v in enumerate((a, b)):
        c = tbl.cell(i, j); c.text = v
        p = c.text_frame.paragraphs[0]; p.runs[0].font.size = Pt(13); p.runs[0].font.bold = j == 0; p.runs[0].font.name = BODY
        p.runs[0].font.color.rgb = rgb(INK)
        c.fill.solid(); c.fill.fore_color.rgb = rgb("FFFFFF" if i % 2 else "EEF2F8")
notes(s, "Runtime values from the configuration manifests (V4: b3b18fad..., AEGIS: ed16b669...).")

s = base("B3  Statistical tests and confidence intervals", "Clustered McNemar, Holm families, seed-cluster CIs", "Backup", chiplabel="INDEPENDENT")
image(s, "fig07_paired_effect_sizes.png", 0.45, 1.5, w=12.4, h=5.4)
notes(s, "Every K comparison: Durkalski clustered McNemar, 800 seed clusters, 2000-resample cluster bootstrap; families F1 (2), S1 (8), F2 (1), F3 (2), F4 (8). J: exact sign-flip over 20 seeds.")

s = base("B4  Shared-component comparisons", None, "Backup", chiplabel="INDEPENDENT")
image(s, "fig11_complete_vs_shared.png", 0.45, 1.5, w=12.4, h=4.6)
text(s, 0.55, 6.25, 12.2, 0.6, "K: V4 vs NMPC+shared +6.6 pp [+4.5, +8.8] (supported).  J: V4 vs NMPC tracking (B) −0.6 pp [−5.9, +4.6] (not established).", size=13)
notes(s, "Shared mass handling helped NMPC (+8.8 pp) and INDI (+4.1 pp) in J. The K/J difference is the envelope: strong gusts and medium parcels vs broader masses and milder winds.")

s = base("B5  Ablations and rejected modifications", None, "Backup", chiplabel="DEVELOPMENT")
image(s, "fig17_ablations.png", 0.45, 1.45, w=12.4, h=5.5)
notes(s, "Each row its own experiment and baseline; effects not additive. Old-rule factorial results are not shown here.")

s = base("B6  Failed directions: RL, whole-body control, alternatives", None, "Backup", chiplabel="DEVELOPMENT")
text(s, 0.55, 1.4, 12.2, 5.3, ["RL arm shock absorber, RL pickup residual, RL supervisor: no improvement over analytic rules (Addendum E, review)",
     "Whole-body control (W1): no improvement on complete V4; its light-parcel finding did not carry over once the 0.3 kg prior was present",
     "Torque disturbance observers (fixed and payload-aware bandwidth): better general tracking, fewer deliveries (226–284 vs 290 of 400)",
     "Attitude integral: 185–279 vs 290 of 400;  attitude feed-forward from desired attitude: 1 vs 47 of 60",
     "Arm-yaw heading actuation: 40 vs 49 of 60 (p 0.02);  bounded posture (V4-P): 70 vs 75 of 120",
     "M1 / M2 / M3 internal fixes: verified mechanisms, no established delivery gain",
     "Lesson: in transport, stiffer rejection and more actuation transmit disturbances to the payload"], size=15, bullets=True, spacing=10)
notes(s, "Negative results organised by insight; full list in the report, Section 11.")

s = base("B7  Reproducibility", None, "Backup")
text(s, 0.55, 1.4, 12.2, 5.3, ["Interpreter: Python 3.14.6 + MuJoCo 3.16.0 (archive); bit-identical re-flights verified",
     "AEGIS = canonical V4 + {\"v4i\": {\"wind_heading_r\": {\"governor_deg\": 60}}} replacing \"wind_heading\": true",
     "Manifests: V4 b3b18fad…, AEGIS ed16b669…;  job lists: K 13f8694f… (14,120), K9 e652f00c… (1,600), J 65a80475… (15,600)",
     "Registered: PREREGISTRATION.md — K and J-A1 at 84b4b77 (Nov 30 2026, 09:24 EST), J at 75d167f",
     "Run: addk_run.py --launch; addk_analysis.py; addj_run.py run --launch; addj_analysis.py test; aqb_eval.py --seed 2026",
     "Every number traceable: Plots/AEGIS/AEGIS_results_manifest.md and AEGIS_claims_vs_evidence.md"], size=15, bullets=True, spacing=10)
notes(s, "Raw flight files (~215,000 npz) stay outside the repository; analysis scripts read them by registered paths.")

s = base("B8  AdaptiveQuadBench: disturbance tolerance", None, "Backup", chiplabel="THIRD-PARTY")
image(s, "fig21_aqb_disturbances.png", 1.2, 1.45, w=10.9, h=5.5)
notes(s, "Seed 2026 tolerance grid (1 m rule). V4 port: force 4 N (best at 1 m), wind >10, rotor efficiency 0.2, torque 0.1, uncertainty none. Delay margin 0.06 s.")

s = base("B9  Heading time series and envelope cells", None, "Backup", chiplabel="DEVELOPMENT + INDEPENDENT")
image(s, "fig16_heading_time_series.png", 0.4, 1.45, w=6.6, h=5.3)
image(s, "fig10_envelope_heatmap.png", 7.1, 1.45, w=5.9, h=5.3)
notes(s, "Left: development replication flight selected by a fixed rule. Right: observed K delivery per cell (not fitted).")

s = base("B10  Anticipated questions", None, "Backup")
qa = [("What is novel?", "The integration for transport and gradual heading recovery, validated fairly; not the components themselves."),
      ("Is 0.2–0.4 kg cherry-picked?", "It was chosen after development — disclosed — and then tested on reserved seeds; we report where it fails."),
      ("Why 6th on AdaptiveQuadBench?", "Port of V4 without the arm layers or yaw-last allocator; the design trades stiff rejection for payload protection."),
      ("Does the governor add yaw authority?", "No. It changes only the heading reference; allocation and limits are unchanged."),
      ("What does J's NMPC result mean?", "In broader conditions the advantage over shared-component NMPC is not established — inconclusive, not equivalence."),
      ("Why does latency break everything?", "20 ms actuation latency destabilizes the post-grasp transient for every controller (0 of 200)."),
      ("Hardware transfer?", "Wind-tunnel grasp and heading tests first; arm/parcel aerodynamics, servo and rotor models must be identified.")]
for i, (q, a) in enumerate(qa):
    y = 1.35 + i * 0.78
    text(s, 0.55, y, 3.6, 0.7, [(q, {"bold": True})], size=13.5, color=BLUE)
    text(s, 4.2, y, 8.6, 0.7, a, size=13)
notes(s, "Full answers: AEGIS_Defense_Preparation.pdf.")

OUT.parent.mkdir(parents=True, exist_ok=True)
prs.save(OUT)
print(f"wrote {OUT} ({len(prs.slides)} slides)")
# Cups_Y1106
