"""Shared slide style for the AEGIS decks (helpers copied from build_deck.py so the original builder stays untouched).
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
OUT = ROOT / "Plots" / "AEGIS" / "AEGIS_Showcase_30.pptx"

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



# Cups_Y1106
