"""Final presentation (EECE 5698, 8 December 2026): 15 minutes, for an audience that does
not work on quantum computing. Main story first, details in backup slides after Questions.

    .venv/bin/python python/make_slides.py        (from the repository root)

Writes final/Bopardikar_Final_Presentation.pptx. Figures come from final/figures/
(python/plot_final.py); every number is in final/REPORT.md with its source file.
Each slide's speaker notes are a script for that slide.
"""
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

OUT = "final/Bopardikar_Final_Presentation.pptx"
FIG = "final/figures/"

# d = 7 parallel design on the card: fill in once the bitstream has run (None = not yet).
# e.g. {"clock": "250 MHz", "luts": "140,000 (12%)", "bram": "6 (0.3%)", "us_round": 0.05}
D7_CARD = {"clock": "133 MHz", "luts": "105,926 (9.0%)", "bram": "2 (0.1%)", "us_round": 0.28}
# d = 11 sliding window, 2 rounds per decode, card run 8 Dec 2026 (results/hw/par_d11r2/): 100,000 shots,
# 0 mismatches, 250 MHz met, wall 0.7348 us per decode incl. I/O = 0.37 us per round; steps p99.9 286
# at 2-3 clocks each = 2.29-3.43 us per decode = 1.14-1.72 us per round; 61,616 LUTs (5.2%), 6 BRAM.
# d = 7 card run, 7 Dec 2026 (results/hw/par_d7/): 100,000 shots, 0 mismatches; wall time 1.9408 us per
# shot incl. launch and I/O = 0.277 us per round (an upper bound on the mean decode time).

NAVY = RGBColor(0x14, 0x21, 0x3D)
BLUE = RGBColor(0x25, 0x7D, 0xE0)
ORANGE = RGBColor(0xF4, 0x72, 0x30)
AQUA = RGBColor(0x00, 0xB8, 0x94)
INK = RGBColor(0x19, 0x19, 0x19)
GREY = RGBColor(0x5F, 0x63, 0x68)
DOT = RGBColor(0xC4, 0xCB, 0xD4)
TINT = RGBColor(0xF1, 0xF5, 0xFA)
AQUA_T = RGBColor(0xCC, 0xF1, 0xE9)
LINE = RGBColor(0xD9, 0xDE, 0xE5)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
ICE = RGBColor(0xC9, 0xD8, 0xF0)
HEAD, BODY = "Cambria", "Calibri"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
TEXTBOXES = []   # (slide number, name, x, y, w, h, paragraphs) for the fit check


# ---- helpers -------------------------------------------------------------------------
def text(slide, x, y, w, h, runs, size=18, color=INK, font=BODY, bold=False,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, space_after=8, name=None):
    """runs: a string, or a list of paragraphs; a paragraph is a string or a list of
    (text, options) pieces. A paragraph starting with "• " becomes a real bullet."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tb.name = name or f"Text {len(slide.shapes)}"
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    paras = [runs] if isinstance(runs, str) else runs
    record = []
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space_after)
        pieces = [(para, {})] if isinstance(para, str) else list(para)
        if pieces and pieces[0][0].startswith("• "):
            pieces[0] = (pieces[0][0][2:], pieces[0][1])
            pPr = p._p.get_or_add_pPr()
            pPr.set("marL", str(Inches(0.28)))
            pPr.set("indent", str(-Inches(0.28)))
            pPr.append(pPr.makeelement(qn("a:buChar"), {"char": "•"}))
        line, big = "", 0
        for t, o in pieces:
            r = p.add_run()
            r.text = t
            f = r.font
            f.name = o.get("font", font)
            f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", bold)
            f.italic = o.get("italic", False)
            f.color.rgb = o.get("color", color)
            line += t
            big = max(big, o.get("size", size))
        record.append((line, big, o.get("font", font) if pieces else font, space_after))
    TEXTBOXES.append((n, tb.name, x, y, w, h, record))
    return tb


def shape(slide, kind, x, y, w, h, fill=TINT, line=None, line_w=1.0, name=None):
    s = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        s.name = name
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(line_w)
    s.shadow.inherit = False
    if kind == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = 0.08
    return s


def card(slide, x, y, w, h, fill=TINT):
    return shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h, fill=fill)


def badge(slide, x, y, label, color=BLUE, d=0.55, size=18):
    c = shape(slide, MSO_SHAPE.OVAL, x, y, d, d, fill=color)
    tf = c.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = str(label)
    r.font.name, r.font.size, r.font.bold, r.font.color.rgb = HEAD, Pt(size), True, WHITE
    return c


def line(slide, x1, y1, x2, y2, color=NAVY, w=3.0):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(w)
    return c


def title(slide, t, sub=None):
    text(slide, 0.6, 0.45, 12.1, 0.75, t, size=36, font=HEAD, bold=True, color=NAVY, name="Title")
    if sub:
        text(slide, 0.6, 1.25, 12.1, 0.45, sub, size=18, color=GREY, name="Subtitle")


def footer(slide, dark=False, backup=False):
    c = ICE if dark else GREY
    text(slide, 0.6, 7.0, 8, 0.3, "Backup" if backup else "Real-time quantum error decoding on an FPGA",
         size=10, color=c, name="Footer")
    text(slide, 11.7, 7.0, 1.0, 0.3, str(n), size=10, color=c, align=PP_ALIGN.RIGHT, name="Slide number")


def cite(slide, t):
    """Sources used on this slide, bottom right next to the slide number (IEEE numbers)."""
    text(slide, 5.6, 7.0, 5.9, 0.3, t, size=10, color=GREY, align=PP_ALIGN.RIGHT, name="Sources")


def stat(slide, x, y, w, h, big, label, color=BLUE, big_size=48):
    card(slide, x, y, w, h)
    bh = big_size / 72 * 1.25
    text(slide, x + 0.3, y + 0.25, w - 0.6, bh, big, size=big_size, font=HEAD, bold=True, color=color)
    text(slide, x + 0.3, y + 0.3 + bh, w - 0.6, h - 0.55 - bh, label, size=16)


def table(slide, x, y, w, rows, col_w, size=16, row_h=0.5, highlight_rows=()):
    nr, nc = len(rows), len(rows[0])
    gt = slide.shapes.add_table(nr, nc, Inches(x), Inches(y), Inches(w), Inches(row_h * nr))
    t = gt.table
    for j, cw in enumerate(col_w):
        t.columns[j].width = Inches(cw)
    for i in range(nr):
        t.rows[i].height = Inches(row_h)
        for j in range(nc):
            cell = t.cell(i, j)
            cell.margin_left = cell.margin_right = Inches(0.1)
            cell.margin_top = cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = (NAVY if i == 0 else AQUA_T if i in highlight_rows
                                        else WHITE if i % 2 else TINT)
            p = cell.text_frame.paragraphs[0]
            cell.text_frame.word_wrap = True
            p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.RIGHT
            r = p.add_run()
            r.text = rows[i][j]
            r.font.name, r.font.size = BODY, Pt(size)
            r.font.bold = i == 0
            r.font.color.rgb = WHITE if i == 0 else INK
    return gt


def picture(slide, path, x, y, w=None, h=None, alt=""):
    pic = slide.shapes.add_picture(path, Inches(x), Inches(y),
                                   Inches(w) if w else None, Inches(h) if h else None)
    pic._element.nvPicPr.cNvPr.set("descr", alt)
    return pic


def style_chart(ch, colors, fmt):
    ch.has_legend = True
    ch.legend.position = XL_LEGEND_POSITION.TOP
    ch.legend.include_in_layout = False
    ch.legend.font.size, ch.legend.font.name = Pt(14), BODY
    for ser, col in zip(ch.series, colors):
        ser.format.fill.solid()
        ser.format.fill.fore_color.rgb = col
        dl = ser.data_labels
        dl.show_value = True
        dl.number_format, dl.number_format_is_linked = fmt, False
        dl.position = XL_LABEL_POSITION.OUTSIDE_END
        dl.font.size, dl.font.name = Pt(12), BODY
        dl.font.color.rgb = INK
    ch.plots[0].gap_width = 60
    ch.plots[0].overlap = -10
    va = ch.value_axis
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = LINE
    va.tick_labels.font.size, va.tick_labels.font.name = Pt(12), BODY
    va.tick_labels.font.color.rgb = GREY
    va.format.line.fill.background()
    ca = ch.category_axis
    ca.tick_labels.font.size, ca.tick_labels.font.name = Pt(14), BODY
    ca.tick_labels.font.color.rgb = INK
    ca.format.line.color.rgb = LINE


def axis_title(ax, t):
    ax.has_title = True
    ax.axis_title.text_frame.text = t
    r = ax.axis_title.text_frame.paragraphs[0].runs[0]
    r.font.size, r.font.bold, r.font.name = Pt(12), False, BODY
    r.font.color.rgb = GREY


n = 0


def new(dark=False, section=None):
    global n
    n += 1
    s = prs.slides.add_slide(BLANK)
    if dark:
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = NAVY
    return s


def notes(slide, t):
    slide.notes_slide.notes_text_frame.text = t


# ---- 1. Title ----------------------------------------------------------------
s = new(dark=True)
text(s, 0.8, 1.8, 11.7, 1.9, "Catching a quantum computer's errors in under a microsecond",
     size=46, font=HEAD, bold=True, color=WHITE)
text(s, 0.8, 3.95, 11.7, 0.9, "A union-find error decoder on an FPGA (AMD Alveo U280), built two ways and measured on the card",
     size=20, color=ICE)
text(s, 0.8, 5.45, 8, 0.9, ["Soham Bopardikar", "EECE 5698 · Final project · 8 December 2026"],
     size=18, color=WHITE, space_after=4)
for i, c in enumerate((BLUE, ORANGE, AQUA)):
    shape(s, MSO_SHAPE.OVAL, 10.9 + i * 0.55, 5.6, 0.35, 0.35, fill=c)
notes(s, "Hi everyone. My project is about a piece of classical hardware that a quantum computer "
         "needs in order to work at all: the error decoder. I built it on an FPGA in two different "
         "ways and measured both on a real board. You do not need to know quantum physics for this "
         "talk; I will first explain just the parts of quantum error correction this project needs. (About 30 seconds.)")

# ---- 2. What a qubit is and how it breaks ------------------------------------
s = new()
title(s, "What a qubit is, and how it breaks",
      "Only the ideas this project needs: no physics background required")
for i, (h, d, c) in enumerate((
        ("A qubit holds a blend", "A normal bit is 0 or 1. A qubit (quantum bit) can be a blend of 0 and 1 at once. "
         "Quantum programs work on these blends, so the blend is what we must protect.", BLUE),
        ("Two ways to break", "Bit flip: 0 and 1 swap, just like a normal bit. Phase flip: the blend is disturbed "
         "in a way a normal bit cannot be. Every error is a mix of these two.", ORANGE),
        ("It breaks constantly", "About 1 operation in 1,000 goes wrong on today's machines. Useful programs need "
         "billions of operations, so errors must be fixed while the program runs.", AQUA))):
    x = 0.6 + i * 4.13
    card(s, x, 1.95, 3.85, 3.75)
    badge(s, x + 0.3, 2.25, i + 1, color=c)
    text(s, x + 0.3, 3.0, 3.3, 0.55, h, size=20, font=HEAD, bold=True, color=NAVY)
    text(s, x + 0.3, 3.65, 3.3, 1.95, d, size=16)
card(s, 0.6, 5.95, 12.1, 0.85, fill=AQUA_T)
text(s, 0.9, 6.05, 11.5, 0.65, [[("Two rules make this hard: ", {"bold": True}),
                                 ("reading a qubit destroys its blend, and a qubit cannot be copied. "
                                  "So we cannot simply look at the qubits to find the error.", {})]],
     size=18, anchor=MSO_ANCHOR.MIDDLE)
footer(s)
cite(s, "Sources: [1], [3]")
notes(s, "Just enough quantum for this talk. A normal bit is 0 or 1. A qubit can be a blend of 0 "
         "and 1, and quantum programs compute on those blends. A qubit can break in two ways: a bit "
         "flip, which swaps 0 and 1 like in normal memory, and a phase flip, which disturbs the "
         "blend in a way normal bits never experience. Today roughly one operation in a thousand "
         "goes wrong, and useful programs need billions of operations, so errors have to be fixed "
         "continuously. The catch: reading a qubit destroys the blend, and you cannot copy it, so "
         "we cannot simply look. (About 1 minute.)")

# ---- 3. Parity checks: the key trick -----------------------------------------
s = new()
title(s, "The trick: check whether neighbours agree",
      "Simplest example: store 0 as 000 (or 1 as 111) on three qubits A, B, C")
card(s, 0.6, 1.95, 6.9, 3.45)
xs = (1.45, 4.05, 6.65)
line(s, xs[0], 3.0, xs[2], 3.0, color=DOT, w=2.5)
for k, (lab, val) in enumerate((("A", "0"), ("B", "1"), ("C", "0"))):
    q = shape(s, MSO_SHAPE.OVAL, xs[k] - 0.38, 2.62, 0.76, 0.76, fill=ORANGE if lab == "B" else NAVY,
              name=f"Qubit {lab}")
    text(s, xs[k] - 0.38, 2.62, 0.76, 0.76, lab, size=22, font=HEAD, bold=True, color=WHITE,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(s, xs[k] - 0.7, 3.5, 1.4, 0.4, "now " + val, size=15, color=ORANGE if lab == "B" else GREY,
         align=PP_ALIGN.CENTER)
for k, lab in enumerate(("A = B ?", "B = C ?")):
    cx = (xs[k] + xs[k + 1]) / 2
    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, cx - 0.3, 2.7, 0.6, 0.6, fill=ORANGE, line=NAVY, line_w=1.5,
          name=f"Check {k + 1}")
    text(s, cx - 1.0, 2.1, 2.0, 0.4, f"check {k + 1}", size=15, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    text(s, cx - 1.05, 3.5, 2.1, 0.4, lab + "  no: lit", size=15, color=ORANGE, bold=True, align=PP_ALIGN.CENTER)
text(s, 0.9, 4.2, 6.3, 1.1, [[("Example: B flipped. ", {"bold": True}),
                              ("Both checks see a disagreement, and only an error on B lights both.", {})]],
     size=16)
rows = [["Error on", "Check 1", "Check 2"],
        ["none", "–", "–"], ["A", "lit", "–"], ["B", "lit", "lit"], ["C", "–", "lit"]]
table(s, 7.85, 1.95, 4.85, rows, [1.65, 1.6, 1.6], size=17, row_h=0.55, highlight_rows=(3,))
text(s, 7.85, 4.85, 4.85, 0.55, "Each error leaves its own pattern of lit checks", size=15, color=GREY)
text(s, 0.6, 5.7, 12.1, 1.1, [[("A check only reports whether its neighbours agree, never their values, ", {"bold": True}),
                               ("so the blend survives. The pattern of lit checks points to the error; "
                                "turning that pattern into \"where is the error?\" is the decoder's job.", {})]],
     size=18)
footer(s)
cite(s, "Sources: [1], [2]")
notes(s, "Here is the key trick, in its simplest form. Store one bit on three qubits: 000 or 111. "
         "Instead of reading them, we measure checks: is A the same as B, is B the same as C? A "
         "check never says whether the value is 0 or 1, only whether neighbours agree, so the "
         "quantum blend is not destroyed. If B flips, both checks light up, and the table shows "
         "every single error gives its own pattern. Going from the pattern of lit checks back to "
         "the error is exactly what a decoder does. (About 1 minute.)")

# ---- 4. One check as a quantum circuit ---------------------------------------
s = new()
title(s, "One check, as a quantum circuit",
      "One extra \"check qubit\" per check; it is the only qubit that gets read")
ys = (2.25, 2.85, 3.45, 4.05)
yc = 4.95
x0, x1 = 2.05, 7.0
for k, y in enumerate(ys):
    text(s, 0.6, y - 0.2, 1.35, 0.4, f"data {k + 1}", size=16, color=NAVY, align=PP_ALIGN.RIGHT,
         anchor=MSO_ANCHOR.MIDDLE)
    line(s, x0, y, x1, y, color=GREY, w=1.75)
text(s, 0.6, yc - 0.3, 1.35, 0.6, ["check", "starts at 0"], size=14, bold=True, color=BLUE,
     align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE, space_after=0)
line(s, x0, yc, 6.0, yc, color=BLUE, w=1.75)
for k, y in enumerate(ys):
    xk = 2.75 + k * 0.85
    line(s, xk, y, xk, yc, color=NAVY, w=2.0)
    shape(s, MSO_SHAPE.OVAL, xk - 0.1, y - 0.1, 0.2, 0.2, fill=NAVY, name=f"Control {k + 1}")
    shape(s, MSO_SHAPE.OVAL, xk - 0.21, yc - 0.21, 0.42, 0.42, fill=WHITE, line=NAVY, line_w=2.0,
          name=f"Target {k + 1}")
    line(s, xk - 0.21, yc, xk + 0.21, yc, color=NAVY, w=2.0)
    line(s, xk, yc - 0.21, xk, yc + 0.21, color=NAVY, w=2.0)
m = shape(s, MSO_SHAPE.RECTANGLE, 6.0, yc - 0.32, 1.0, 0.64, fill=NAVY, name="Measure")
text(s, 6.0, yc - 0.32, 1.0, 0.64, "read", size=16, bold=True, color=WHITE, align=PP_ALIGN.CENTER,
     anchor=MSO_ANCHOR.MIDDLE)
line(s, 7.0, yc, 7.35, yc, color=NAVY, w=1.75)
text(s, 7.45, yc - 0.32, 1.0, 0.64, ["0 or 1"], size=16, bold=True, color=ORANGE, anchor=MSO_ANCHOR.MIDDLE)
text(s, 2.5, 5.45, 3.6, 0.35, "time  →", size=14, color=GREY)
card(s, 0.6, 5.85, 7.85, 0.95)
shape(s, MSO_SHAPE.RECTANGLE, 0.9, 6.0, 0.62, 0.62, fill=ICE, name="Plaquette")
for (dx, dy) in ((0, 0), (0.62, 0), (0, 0.62), (0.62, 0.62)):
    shape(s, MSO_SHAPE.OVAL, 0.9 + dx - 0.08, 6.0 + dy - 0.08, 0.16, 0.16, fill=NAVY)
shape(s, MSO_SHAPE.OVAL, 1.13, 6.23, 0.16, 0.16, fill=BLUE)
text(s, 1.85, 5.95, 6.45, 0.75, "On the chip the check qubit (blue) sits in the middle of its 4 data qubits: "
     "this circuit runs for every check at once.", size=15, anchor=MSO_ANCHOR.MIDDLE)
card(s, 8.75, 1.95, 3.95, 4.85)
text(s, 9.05, 2.15, 3.4, 4.5, [
    [("How to read it", {"bold": True, "size": 20, "font": HEAD, "color": NAVY})],
    "• ⊕ means: flip the check qubit if this data qubit is 1",
    "• After four flips the check holds the parity: 0 if its neighbours agree (even), 1 if not",
    "• Only the check qubit is read; the data qubits are untouched",
    "• Repeated every round, about once a microsecond",
    "• Any gate here can fail too: our test data puts that error rate on every step",
], size=15, space_after=7)
footer(s)
cite(s, "Source: [1]")
notes(s, "This is what a check actually is: a small quantum circuit. Each horizontal line is a qubit "
         "over time, left to right. The bottom one is an extra check qubit that starts at 0. Each "
         "dot-and-plus is a controlled-NOT gate: it flips the check qubit if that data qubit is 1. "
         "After four of them, the check qubit holds the parity of its four neighbours, 0 if they "
         "agree and 1 if not, and we read only the check qubit, leaving the data alone. This checks "
         "for bit flips; a variant with a couple of extra gates checks for phase flips. On the chip "
         "this runs for every check at once, about every microsecond. And every gate in it can "
         "fail too, which is the noise model of my test data. (About 1.5 minutes.)")

# ---- 5. The surface code -----------------------------------------------------
s = new()
title(s, "The surface code: checks on a grid",
      "The layout used by today's leading machines; drawn here at code size d = 3")
card(s, 0.6, 1.95, 5.3, 4.85)
sp, gx, gy = 1.15, 1.95, 2.75
Z_T, X_T = ICE, RGBColor(0xFB, 0xD9, 0xC6)
for i in range(2):
    for j in range(2):
        shape(s, MSO_SHAPE.RECTANGLE, gx + i * sp, gy + j * sp, sp, sp,
              fill=Z_T if (i + j) % 2 == 0 else X_T, line=WHITE, line_w=1.5, name=f"Check {i}{j}")
for (bx, by, bw, bh, f) in ((gx, gy - sp / 2, sp, sp / 2, X_T),            # top
                            (gx + sp, gy + 2 * sp, sp, sp / 2, X_T),      # bottom
                            (gx - sp / 2, gy + sp, sp / 2, sp, Z_T),      # left
                            (gx + 2 * sp, gy, sp / 2, sp, Z_T)):          # right
    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, bx, by, bw, bh, fill=f, line=WHITE, line_w=1.5)
for i in range(3):
    for j in range(3):
        shape(s, MSO_SHAPE.OVAL, gx + i * sp - 0.15, gy + j * sp - 0.15, 0.3, 0.3, fill=NAVY)
text(s, 0.9, 5.65, 4.8, 1.05, [
    [("●  ", {"color": NAVY, "bold": True}), ("data qubit: holds the information", {})],
    [("■  ", {"color": BLUE, "bold": True}), ("blue check: catches bit flips", {})],
    [("■  ", {"color": ORANGE, "bold": True}), ("orange check: catches phase flips", {})],
], size=14, space_after=2)
rows = [["Code size d", "Qubits", "Errors always fixed", "Checks per decode"],
        ["3", "17", "1", "24"], ["5", "49", "2", "120"], ["7", "97", "3", "336"], ["11", "241", "5", "1,320"]]
table(s, 6.2, 1.95, 6.5, rows, [1.4, 1.0, 2.0, 2.1], size=16, row_h=0.52, highlight_rows=(3,))
text(s, 6.2, 4.75, 6.5, 2.05, [
    "• d × d data qubits plus a check per square: 9 + 8 = 17 at d = 3",
    "• Fixes any (d − 1)/2 errors: bigger d, far fewer failures",
    "• But the decoder has much more to read, in the same time",
    "• The decoder reads both colours, d rounds of each",
], size=15, space_after=6)
footer(s)
cite(s, "Source: [1]")
notes(s, "The surface code is this checking idea laid out on a grid. The dark dots are data qubits; "
         "every coloured square is a check on its corner qubits, blue ones catch bit flips, orange "
         "ones phase flips. The size d is the side of the grid. A size-d code can always fix any "
         "(d minus 1) over 2 errors, so going bigger makes failures much rarer. The table shows the "
         "cost: at d = 11 it is 241 qubits and the decoder reads 1,320 check results for each decode. The "
         "decoder reads both colours of check, over d rounds. "
         "(About 1 minute.)")

# ---- 6. Errors in space and time ---------------------------------------------
s = new()
title(s, "Checks can be wrong too, so we repeat them",
      "The decoder sees which checks changed from one round to the next")
for k in range(3):
    x0 = 0.6 + k * 2.75
    card(s, x0, 1.95, 2.55, 2.75)
    text(s, x0 + 0.3, 2.1, 2.0, 0.4, f"round {k + 1}", size=16, bold=True, color=NAVY)
    gx, gy, sp = x0 + 0.5, 2.85, 0.5
    for i in range(4):
        for j in range(3):
            lit_d = k == 1 and (i, j) in ((0, 0), (1, 0))      # data error: two neighbours change
            lit_m = k in (1, 2) and (i, j) == (2, 2)           # measurement error: changes, then back
            d = 0.26 if (lit_d or lit_m) else 0.14
            shape(s, MSO_SHAPE.OVAL, gx + i * sp - d / 2, gy + j * sp - d / 2, d, d,
                  fill=ORANGE if lit_d else AQUA if lit_m else DOT)
text(s, 0.6, 4.95, 8.0, 1.9, [
    [("●  ", {"color": ORANGE, "bold": True}), ("A data qubit flipped: ", {"bold": True}),
     ("the two checks next to it change, in the same round", {})],
    [("●  ", {"color": AQUA, "bold": True}), ("A check was read wrong: ", {"bold": True}),
     ("that one check changes, then changes back next round", {})],
    "Repeating d rounds lets the decoder tell these apart: it decodes a 3-D grid (space × time).",
], size=16, space_after=8)
card(s, 8.95, 1.95, 3.75, 4.85, fill=AQUA_T)
text(s, 9.25, 2.15, 3.2, 4.5, [
    [("The decoder's job", {"bold": True, "size": 20, "font": HEAD, "color": NAVY})],
    [("In: ", {"bold": True}), ("which checks changed, one bit per check per round (24 bits at d = 3, 1,320 at d = 11)", {})],
    [("Out: ", {"bold": True}), ("one bit: was the stored value flipped?", {})],
    [("Wrong answer: ", {"bold": True}), ("a logical error. How often that happens is the accuracy.", {})],
    [("Deadline: ", {"bold": True}), ("before the next round arrives", {})],
], size=15, space_after=9)
footer(s)
cite(s, "Sources: [1], [9]")
notes(s, "One more wrinkle: the check circuits can fail too, so a check can simply be read wrong. "
         "That is why the checks are repeated for d rounds, and the decoder looks at which checks "
         "changed from one round to the next. A real data error makes two neighbouring checks "
         "change in the same round, the orange pair. A bad reading makes one check change and then "
         "change back, the green pair. So the decoder really works on a 3-D grid, space times time. "
         "Its input is those changes, one bit per check per round; its output is a single bit, was "
         "the stored value flipped. If it guesses wrong, that is a logical error, and that rate is "
         "what I call accuracy later. (About 1 minute.)")

# ---- 7. What the decoder does (diagram) --------------------------------------
s = new()
title(s, "The decoder turns lit checks into errors",
      "Union-find, the method I built, in three steps (drawn flat; the real grid also has time)")
lit = [(1, 1), (3, 1), (4, 3), (5, 3)]
pairs = [((1, 1), (3, 1)), ((4, 3), (5, 3))]
steps = ("Some checks light up", "Grow a region around each until they touch", "Join touching ones: the error is the path between")
for k in range(3):
    x0, y0 = 0.6 + k * 4.13, 1.95
    card(s, x0, y0, 3.85, 3.7)
    gx, gy, sp = x0 + 0.55, y0 + 0.55, 0.5
    if k >= 1:   # grown regions (drawn first, behind the dots)
        for (a, b) in pairs:
            cx1, cx2 = gx + a[0] * sp, gx + b[0] * sp
            cy = gy + a[1] * sp
            shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, cx1 - 0.3, cy - 0.3, cx2 - cx1 + 0.6, 0.6,
                  fill=AQUA_T, line=AQUA, line_w=1.25)
    for i in range(6):
        for j in range(5):
            on = (i, j) in lit
            d = 0.24 if on else 0.14
            shape(s, MSO_SHAPE.OVAL, gx + i * sp - d / 2, gy + j * sp - d / 2, d, d,
                  fill=ORANGE if on else DOT)
    if k == 2:
        for (a, b) in pairs:
            line(s, gx + a[0] * sp + 0.12, gy + a[1] * sp, gx + b[0] * sp - 0.12, gy + b[1] * sp, color=NAVY, w=3.5)
    badge(s, x0 + 0.3, y0 + 2.85, k + 1, color=(ORANGE, AQUA, NAVY)[k], d=0.5, size=16)
    text(s, x0 + 0.95, y0 + 2.8, 2.7, 0.8, steps[k], size=16, bold=True, color=NAVY)
text(s, 0.6, 6.0, 12.1, 0.8, [[("Why union-find? ", {"bold": True}),
                               ("Only grow, merge and compare: easy to build in hardware, and almost as accurate as the best "
                                "(much slower) method, minimum-weight matching.", {})]], size=18)
footer(s)
cite(s, "Sources: [5]–[8]")
notes(s, "This is the whole job of the decoder. Some checks light up, the orange dots. The "
         "decoder grows a region around each lit check, step by step, until regions touch. "
         "Touching regions are joined, and the most likely error is the short path between them. "
         "That is union-find: grow, merge, and read off the answer. It only needs additions and "
         "comparisons, which is why it suits hardware. (About 1.5 minutes.)")

# ---- 9. Goals ----------------------------------------------------------------
s = new()
title(s, "My project: four questions", "Union-find decoder on an AMD Alveo U280 FPGA card, in the Open Cloud Testbed")
for i, (h, d, c) in enumerate((
        ("Correct?", "Same answer as a trusted software decoder, on every test case", BLUE),
        ("Accurate?", "How many errors slip through, against the best known method", ORANGE),
        ("Fast?", "Time per round against 1 µs, average and worst case", AQUA),
        ("Small?", "How much of the chip it uses, and the largest code that fits", NAVY))):
    x = 0.6 + i * 3.08
    card(s, x, 2.05, 2.85, 3.9)
    badge(s, x + 0.3, 2.35, i + 1, color=c, d=0.6)
    text(s, x + 0.3, 3.2, 2.3, 0.6, h, size=26, font=HEAD, bold=True, color=NAVY)
    text(s, x + 0.3, 3.95, 2.3, 1.9, d, size=17)
text(s, 0.6, 6.25, 12.1, 0.5, "Test data: 100,000 to 1,000,000 simulated test cases per setting (Stim simulator), error rates 0.1% to 1%.",
     size=16, color=GREY)
footer(s)
cite(s, "Sources: [9], [16]")
notes(s, "So my project asks four questions about a union-find decoder on an FPGA. Is it correct, "
         "meaning does the hardware give exactly the same answer as trusted software? Is it "
         "accurate? Is it fast enough, on average and in the worst case? And how much of the chip "
         "does it use? (About 45 seconds.)")

# ---- What runs where: hardware and software --------------------------------
s = new()
title(s, "What runs where: software and hardware",
      "Only the decoder is on the FPGA; everything that runs once stays in software")
for i, (tag, h, d) in enumerate((
        ("SOFTWARE", "1. Make test data", "Python + Stim simulator [9]: the grid and 100k–1M test cases with their true answers. PyMatching [7]: the accuracy baseline."),
        ("SOFTWARE", "2. Reference answers", "My C++ union-find decoder computes the expected answer for every test case."),
        ("SOFTWARE", "3. Host program", "C++ with AMD XRT [15] on the server: loads data into card memory, starts the decoder, reads answers, compares every one."),
        ("HARDWARE", "4. The decoder", "My C++ decoder, turned into a circuit by Vitis HLS [15]: one answer bit per test case, plus its own clock-cycle count."))):
    x = 0.6 + i * 3.1
    hw = tag == "HARDWARE"
    card(s, x, 1.95, 2.8, 2.95, fill=AQUA_T if hw else TINT)
    text(s, x + 0.25, 2.1, 2.3, 0.3, tag, size=12, bold=True, color=AQUA if hw else BLUE)
    text(s, x + 0.25, 2.42, 2.3, 0.45, h, size=15, font=HEAD, bold=True, color=NAVY)
    text(s, x + 0.25, 2.95, 2.35, 1.9, d, size=13)
    if i < 3:
        shape(s, MSO_SHAPE.RIGHT_ARROW, x + 2.83, 3.25, 0.25, 0.35, fill=NAVY, name=f"Arrow {i + 1}")
card(s, 0.6, 5.15, 5.9, 1.65)
text(s, 0.85, 5.27, 5.4, 1.45, [
    [("Why the decoder goes in hardware", {"bold": True, "size": 17, "font": HEAD, "color": NAVY})],
    "• It must finish every 1 µs round, worst case included, so it needs predictable timing and every node working at once",
], size=14, space_after=5)
card(s, 6.8, 5.15, 5.9, 1.65)
text(s, 7.05, 5.27, 5.4, 1.45, [
    [("Where code and data come from", {"bold": True, "size": 17, "font": HEAD, "color": NAVY})],
    "• All decoder, host, test and analysis code: written by me",
    "• Unmodified tools: Stim, PyMatching, Vitis 2023.1, XRT. Data: simulated (Stim). Card: Open Cloud Testbed [16]",
], size=14, space_after=4)
footer(s)
notes(s, "Here is the split between software and hardware. Test data is made once, in software: "
         "the Stim simulator generates the grid and hundreds of thousands of test cases with the "
         "true answers, and PyMatching gives the accuracy baseline. My C++ reference decoder "
         "computes the expected answer for each one. On the server, a host program loads the data "
         "onto the FPGA card, starts the decoder, and compares every answer that comes back. Only "
         "the decoder itself is hardware, because it has to finish every microsecond, worst case "
         "included. All of the decoder, host, test and analysis code is mine; the simulator, "
         "matching library and AMD tools are used as they are. (About 1 minute.)")

# ---- 10. Two designs ---------------------------------------------------------
s = new()
title(s, "Two ways to build it", "Like one fast worker walking the grid, or a worker standing at every point")
for x, c, name, tag, pts in (
        (0.6, BLUE, "Sequential", "one engine visits the lit checks one by one",
         ["Any code size and noise model: the grid is loaded at run time",
          "Small: about 2% of the chip",
          "Time grows quickly with the code size"]),
        (6.85, AQUA, "Parallel", "a small circuit at every check and connection",
         ["All regions grow at the same time, one step per clock tick",
          "Much faster, and the worst case stays short",
          "The grid is built into the circuit: one chip design per code size"])):
    card(s, x, 1.95, 5.9, 4.7)
    shape(s, MSO_SHAPE.OVAL, x + 0.35, 2.28, 0.4, 0.4, fill=c)
    text(s, x + 0.95, 2.2, 4.7, 0.6, name, size=28, font=HEAD, bold=True, color=NAVY)
    text(s, x + 0.35, 2.95, 5.3, 0.5, tag, size=17, color=GREY)
    text(s, x + 0.35, 3.65, 5.3, 2.8, ["• " + p for p in pts], size=18, space_after=12)
footer(s)
cite(s, "Parallel style as in [12], [13]")
notes(s, "I built the decoder two ways. The sequential design is one engine that walks through the "
         "lit checks one at a time. It is flexible, one design handles any code size, and small, "
         "but its time grows quickly as codes get bigger. The parallel design puts a tiny circuit "
         "at every check and every connection, so all regions grow at once, one step per clock "
         "tick. It is much faster, but the grid is wired into the circuit. Helios and Collision "
         "Clustering, two published decoders, use this second style. (About 1 minute.)")

# ---- 11. Correct: what went through the card ------------------------------------
s = new()
title(s, "Correct: 10 million tests, 0 wrong answers",
      "Totals over the whole project; every answer checked against my C++ reference decoder")
for i, (big, lab, c) in enumerate((
        ("10 M", "test cases decoded on the FPGA card (all versions)", BLUE),
        ("≈ 1 GB", "of test data sent to the card (one bit per check)", BLUE),
        ("≈ 8 min", "of decoding time on the card in total", AQUA),
        ("372", "runs on the card, every one passed: 0 answers different from the reference", ORANGE))):
    stat(s, 0.6 + i * 3.08, 2.0, 2.85, 2.55, big, lab, color=c, big_size=40)
card(s, 0.6, 4.85, 12.1, 1.9, fill=AQUA_T)
text(s, 0.9, 5.0, 11.5, 1.65, [
    [("The two final designs alone: ", {"bold": True}),
     ("4.3 million test cases (about 0.5 GB) in 44 seconds of card time.", {})],
    "• Sequential: 1.9 million cases, code sizes 3 to 17.   Parallel: 2.4 million cases, code sizes 3, 5, 7 and 11, error rates 0.1% to 1%",
    "• Everything ran on the real U280 card, not only in simulation",
    "• Accurate too: 8–26% more logical errors than exact matching (PyMatching), a small price for hardware",
], size=16, space_after=6)
footer(s)
notes(s, "First, does it work. Over the whole project the card decoded about ten million test "
         "cases, roughly one gigabyte of test data, in about eight minutes of decoding time. "
         "Every one of the 372 runs on the card was checked answer by answer against my C++ "
         "reference decoder, and not a single answer differed. The two final designs alone "
         "decoded 4.3 million test cases in 44 seconds of card time. And accuracy: compared with exact "
         "matching, the most accurate practical method, union-find lets through 8 to 26 percent "
         "more errors, a small price for something you can build in hardware. (About 1 minute.)")

# ---- 12. Speed vs size -------------------------------------------------------
s = new()
title(s, "Fast: parallel stays far under 1 µs",
      "Decoding time per round as the code grows (error rate 0.3%)")
picture(s, FIG + "fig_talk_latency.png", 0.5, 1.85, h=5.0,
        alt="Time per round against code size: sequential crosses 1 microsecond at d = 9; parallel measured on the card at d = 3, 5 and 7, all below 0.3")
text(s, 9.1, 2.0, 3.7, 4.7, [
    [("One worker", {"bold": True, "color": BLUE, "size": 20})],
    "Fits the budget up to d = 7, then crosses it",
    "",
    [("A worker per node", {"bold": True, "color": AQUA, "size": 20})],
    "10–12× faster at d = 3 and 5, ≥ 2.7× at d = 7. d = 11, 2 rounds at a time: 0.37 µs per round",
    "",
    [("Worst case, on the card", {"bold": True, "color": ORANGE, "size": 20})],
    "Slowest of 100,000 decodes (d = 5, 1% errors): 0.50 µs per round",
], size=17, space_after=6)
footer(s)
cite(s, "Figure: my own measurements")
notes(s, "Here is speed against code size, on a log scale. The orange dotted line is the one "
         "microsecond budget. The sequential design, in blue, is measured on the card: it is "
         "under the budget for small codes and crosses it around d = 9, because its work grows "
         "roughly as d cubed. The parallel design, in green, is measured on the card at all three "
         "sizes. It is 10 to 12 times faster at d = 3 and 5. At d = 7 it is still at least 2.7 times "
         "faster, at 0.28 microseconds per round including all data transfer, but the gap narrowed: "
         "the d = 7 design only reached 133 megahertz, and each of its steps takes two to three clocks. "
         "The green diamond is code size 11, decoded two rounds at a time: 0.37 microseconds per round. "
         "And the worst case holds up: even at 1 percent errors, the slowest of 100,000 decodes on the "
         "card took half a microsecond per round. (About 1 minute.)")

# ---- FPGA against a laptop CPU --------------------------------------------------
s = new()
title(s, "FPGA against a normal CPU",
      "Average time per decode in µs, lower is better; 0.3% errors, 100,000 test cases")
cd = CategoryChartData()
cd.categories = ["code size 5", "code size 7"]
cd.add_series("CPU: my decoder", (1.957, 7.331))
cd.add_series("CPU: PyMatching (best public software)", (0.805, 2.623))
cd.add_series("FPGA: one worker", (1.860, 5.303))
cd.add_series("FPGA: worker per node", (0.233, 1.941))
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.6), Inches(1.95), Inches(7.6), Inches(4.8), cd)
style_chart(gf.chart, (GREY, RGBColor(0xA9, 0xB0, 0xBA), BLUE, AQUA), "0.00")
axis_title(gf.chart.value_axis, "µs per decode")
stat(s, 8.6, 1.95, 4.1, 1.55, "8× faster", "than the CPU running the same decoder (code size 5)", color=AQUA, big_size=28)
stat(s, 8.6, 3.65, 4.1, 1.55, "19× shorter", "worst case (slowest 1 in 1,000): CPU 19.5 µs, FPGA 1.0 µs", color=ORANGE, big_size=28)
card(s, 8.6, 5.35, 4.1, 1.4)
text(s, 8.85, 5.45, 3.6, 1.25, "One worker on the FPGA is only as fast as the CPU: a 300 MHz chip doing one thing at a "
     "time cannot beat a 4 GHz processor. The win comes from doing everything at once.", size=13)
footer(s)
cite(s, "CPU: Apple M3, one core; PyMatching [7]. FPGA times include data transfer")
notes(s, "How does this compare with just running it on a computer? I ran the same 100,000 test "
         "cases on my laptop, an Apple M3, one core. Grey is the CPU: my own decoder, and "
         "PyMatching, the best public decoding software. Blue is my one-worker FPGA design: about "
         "as fast as the laptop, because a 300 megahertz chip doing one thing at a time cannot "
         "beat a 4 gigahertz processor. Green is the parallel design: 8 times faster than the "
         "laptop running the same decoder at code size 5, including sending the data. And the "
         "worst case is where it really matters: the slowest one in a thousand decodes takes "
         "19.5 microseconds on the CPU and 1 microsecond on the FPGA. (About 1 minute.)")

# ---- 13. Chip cost (professor's request) -------------------------------------
s = new()
title(s, "Small: what each design uses on the chip",
      "Measured after place and route; % of what the U280 leaves for user designs")
rows = [["Design", "Code size", "Clock", "Logic (LUTs)", "Memory (BRAM)", "DSP blocks"],
        ["Sequential", "up to 11", "300 MHz", "22,033 (1.9%)", "208 (11.4%)", "6"],
        ["Sequential, large", "up to 17", "224 MHz", "22,559 (1.9%)", "691 (38.0%)", "6"],
        ["Parallel", "3", "300 MHz", "10,437 (0.9%)", "2 (0.1%)", "0"],
        ["Parallel", "5", "250 MHz", "52,456 (4.4%)", "4 (0.2%)", "0"]]
if D7_CARD:
    rows.append(["Parallel", "7", D7_CARD["clock"], D7_CARD["luts"], D7_CARD["bram"], "0"])
rows.append(["Parallel", "11, 2 rounds", "250 MHz", "61,616 (5.2%)", "6 (0.3%)", "0"])
table(s, 0.6, 1.85, 12.1, rows, [2.6, 1.7, 1.6, 2.2, 2.2, 1.8], size=15, row_h=0.41)
card(s, 0.6, 4.85, 5.9, 1.9)
text(s, 0.9, 5.05, 5.3, 1.6, [[("Different limits", {"bold": True, "size": 20, "font": HEAD, "color": NAVY})],
                             "Sequential runs out of memory as codes grow; parallel runs out of logic and wiring (135 LUTs per connection at d = 3, 68 after the d = 7 rework)."],
     size=16, space_after=6)
card(s, 6.8, 4.85, 5.9, 1.9)
text(s, 7.1, 5.05, 5.3, 1.6, [[("Are we using DSPs?", {"bold": True, "size": 20, "font": HEAD, "color": NAVY})],
                             "Not for decoding: union-find only adds and compares. The 6 are multipliers in the sequential design's memory addressing."],
     size=16, space_after=6)
footer(s)
notes(s, "This table answers how much chip each design uses, measured after the design is placed "
         "and routed. The sequential design uses under 2 percent of the logic; what grows is "
         "memory, because it stores the grid. The parallel design uses almost no memory, but its "
         "logic grows with every connection in the grid. Neither design uses multiplier blocks "
         "(DSPs) for decoding; the sequential design's six are for computing memory addresses. "
         "(About 1 minute.)")

# ---- d = 11 on the card: sliding window ------------------------------------------
s = new()
title(s, "Code size 11 on the card: 2 rounds at a time",
      "All 11 rounds at once is too big for the chip, so decode a small window and slide it forward [4]")
for i, (big, lab, c) in enumerate((
        ("0 wrong", "in 100,000 test cases on the card", AQUA),
        ("0.37 µs", "per round on average, including data transfer", AQUA),
        ("250 MHz", "the full clock; d = 7 only reached 133 MHz", BLUE),
        ("5.2%", "of the chip's logic (61,616 LUTs)", BLUE))):
    stat(s, 0.6 + i * 3.08, 1.95, 2.85, 2.1, big, lab, color=c, big_size=36)
card(s, 0.6, 4.25, 7.2, 2.5)
text(s, 0.9, 4.35, 6.7, 0.45, "Decode rounds 1–2, keep the answer, slide forward, repeat",
     size=16, bold=True, color=NAVY)
for k in range(11):
    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 0.9 + k * 0.52, 4.95, 0.42, 1.0,
          fill=AQUA if k < 2 else (AQUA_T if k < 4 else WHITE), line=None if k < 4 else GREY, line_w=0.75)
shape(s, MSO_SHAPE.RIGHT_ARROW, 6.75, 5.25, 0.8, 0.4, fill=AQUA)
text(s, 0.9, 6.05, 6.7, 0.5, "11 rounds of checks, oldest on the left  (120 checks per round)",
     size=13, color=GREY)
card(s, 8.0, 4.25, 4.7, 2.5, fill=AQUA_T)
text(s, 8.25, 4.38, 4.25, 2.3, [
    [("≈ 3× faster ", {"bold": True}), ("than PyMatching on my laptop (1.13 µs per round)", {})],
    [("Slowest 1 in 1,000: ", {"bold": True}), ("1.1–1.7 µs per round, just over budget", {})],
    "Each window matches my C++ reference; joining windows over a long run is future work",
], size=14, space_after=6)
footer(s)
cite(s, "Method: sliding window [4]")
notes(s, "Code size 11 decoded as one block, all 11 rounds at once, is too big for this chip. "
         "Real decoders don't wait for the whole experiment anyway: they decode a small window of "
         "rounds, keep the answer, and slide forward. That's the method from reference 4. My window "
         "is two rounds, 240 checks. On the card: zero wrong answers in 100,000 test cases, 0.37 "
         "microseconds per round on average including all data transfer, at the full 250 megahertz "
         "clock, because the small window keeps the wiring short, and only 5 percent of the chip. "
         "That's about three times faster than PyMatching on my laptop. Honest caveats: the slowest "
         "one in a thousand is a little over the budget, and I checked each window against my "
         "reference decoder; stitching windows into one long run is future work. (About 1 minute.)")

# ---- Lessons learned ----------------------------------------------------------
s = new()
title(s, "What I learned", "What worked, what surprised me, and what I would do differently")
for i, (c, h, pts) in enumerate((
        (BLUE, "What worked", [
            "Both designs on the real card: 0 wrong answers in 4 million tests",
            "Parallel is 10× faster at d = 5 and meets 1 µs even in its worst case",
            "Checking every single answer against the reference caught bugs early"]),
        (ORANGE, "What surprised me", [
            "The limit was wiring, not logic: d = 7 used 16% of the chip but could not be routed",
            "One chip-wide signal set the clock: registering it took d = 5 from 214 to 250 MHz",
            "Wiring also costs speed: d = 7 routed, but only at 133 MHz (d = 5: 250)"]),
        (AQUA, "Do differently", [
            "Give every node its own control from the start, like Helios [12], not one central state machine",
            "Take a small design all the way to the chip early, instead of trusting estimates",
            "Plan around build time: one d = 7 build takes 4–6 hours"]))):
    x = 0.6 + i * 4.13
    card(s, x, 1.95, 3.85, 4.85)
    shape(s, MSO_SHAPE.OVAL, x + 0.3, 2.22, 0.34, 0.34, fill=c)
    text(s, x + 0.8, 2.15, 2.9, 0.5, h, size=20, font=HEAD, bold=True, color=NAVY)
    text(s, x + 0.3, 2.85, 3.3, 3.85, ["• " + p for p in pts], size=15, space_after=10)
footer(s)
cite(s, "Source: [12]")
notes(s, "What I learned. What worked: both designs run on the real card with zero wrong answers in "
         "four million tests, and the parallel one is ten times faster and meets the deadline even "
         "in its worst case. Checking every single answer against the reference caught bugs "
         "immediately. What surprised me: the limit was wiring, not logic; at d = 7 the design used "
         "16 percent of the chip and still could not be routed. One chip-wide signal set the clock "
         "of the whole design, and the compiler's estimates were two to four times too high. What I "
         "would do differently: give every node its own control from the start, as Helios does, "
         "instead of one central state machine; push a small design all the way to the chip early; "
         "and plan around build times of several hours. (About 1 minute.)")

# ---- Future work --------------------------------------------------------------
s = new()
title(s, "Future work", "What is left this semester, and what I would do with more time")
d7_line = (f"d = 7 parallel design on the card: done, 0 wrong answers, at most {D7_CARD['us_round']:.2f} µs per round" if D7_CARD
           else "d = 7 parallel design on the card: the build now routes; finishing its clock")
for x, c, h, pts in (
        (0.6, BLUE, "This semester", [
            d7_line,
            "d = 11 grid, 2 rounds at a time, on the card: done, 0 wrong answers, 0.37 µs per round",
            "Final report, with all code and data on GitHub"]),
        (6.8, AQUA, "With more time", [
            "Local control in every node, then a hand-written (RTL) core: smaller, toward d = 11–21",
            "Reuse one layer of hardware across rounds (sliding window [4]) for long runs",
            "Several decodes in flight at once, for more throughput",
            "On-chip matching next to union-find, for exact-matching accuracy [14]"])):
    card(s, x, 1.95, 5.9, 4.85)
    shape(s, MSO_SHAPE.OVAL, x + 0.35, 2.25, 0.36, 0.36, fill=c)
    text(s, x + 0.9, 2.17, 4.8, 0.5, h, size=20, font=HEAD, bold=True, color=NAVY)
    text(s, x + 0.35, 2.9, 5.3, 3.8, ["• " + p for p in pts], size=17, space_after=12)
footer(s)
cite(s, "Sources: [4], [14]")
notes(s, "Future work. This semester: the d = 7 parallel design and the d = 11 grid, "
         "decoded two rounds at a time, both now run on the card; what is left is to put the final report, code and data on GitHub. "
         "With more time, I would give every node its own control and rewrite the core in a "
         "hardware language, which is how the published designs reach d = 21; reuse one layer of "
         "hardware across rounds with a sliding window; keep several decodes in flight; and add "
         "on-chip matching for the best accuracy. (About 45 seconds.)")

# ---- References ---------------------------------------------------------------
s = new()
title(s, "References")
REFS = [
    "[1] A. G. Fowler, M. Mariantoni, J. M. Martinis, and A. N. Cleland, \"Surface codes: Towards practical large-scale quantum computation,\" Phys. Rev. A, vol. 86, no. 3, Art. no. 032324, 2012.",
    "[2] B. M. Terhal, \"Quantum error correction for quantum memories,\" Rev. Mod. Phys., vol. 87, no. 2, pp. 307–346, 2015.",
    "[3] F. Battistel et al., \"Real-time decoding for fault-tolerant quantum computing: Progress, challenges and outlook,\" Nano Futures, vol. 7, no. 3, Art. no. 032003, 2023.",
    "[4] L. Skoric, D. E. Browne, K. M. Barnes, N. I. Gillespie, and E. T. Campbell, \"Parallel window decoding enables scalable fault tolerant quantum computation,\" Nat. Commun., vol. 14, Art. no. 7040, 2023.",
    "[5] N. Delfosse and N. H. Nickerson, \"Almost-linear time decoding algorithm for topological codes,\" Quantum, vol. 5, p. 595, 2021.",
    "[6] S. Huang, M. Newman, and K. R. Brown, \"Fault-tolerant weighted union-find decoding on the toric code,\" Phys. Rev. A, vol. 102, no. 1, Art. no. 012419, 2020.",
    "[7] O. Higgott, \"PyMatching: A Python package for decoding quantum codes with minimum-weight perfect matching,\" 2021, arXiv:2105.13082.",
    "[8] O. Higgott and C. Gidney, \"Sparse blossom: Correcting a million errors per core second with minimum-weight matching,\" Quantum, vol. 9, p. 1600, 2025.",
    "[9] C. Gidney, \"Stim: A fast stabilizer circuit simulator,\" Quantum, vol. 5, p. 497, 2021.",
    "[10] P. Das et al., \"AFS: Accurate, fast, and scalable error-decoding for fault-tolerant quantum computers,\" in Proc. IEEE HPCA, 2022, pp. 259–273.",
    "[11] N. Liyanage, Y. Wu, A. Deters, and L. Zhong, \"Scalable quantum error correction for surface codes using FPGA,\" in Proc. IEEE QCE, 2023, pp. 916–927.",
    "[12] N. Liyanage, Y. Wu, S. Tagare, and L. Zhong, \"FPGA-based distributed union-find decoder for surface codes,\" IEEE Trans. Quantum Eng., vol. 5, 2024.",
    "[13] B. Barber et al., \"A real-time, scalable, fast and resource-efficient decoder for a quantum computer,\" Nat. Electron., vol. 8, p. 84, 2025.",
    "[14] Y. Wu, N. Liyanage, and L. Zhong, \"Micro Blossom: Accelerated minimum-weight perfect matching decoding for quantum error correction,\" in Proc. ASPLOS, 2025, pp. 639–654.",
    "[15] AMD, Vitis High-Level Synthesis User Guide (UG1399), v2023.1. [Online]. Available: https://docs.amd.com/r/2023.1-English/ug1399-vitis-hls (accessed Dec. 7, 2026).",
    "[16] Open Cloud Testbed (OCT), hosted on CloudLab. [Online]. Available: https://www.cloudlab.us (accessed Dec. 7, 2026).",
]
text(s, 0.6, 1.35, 12.1, 5.45, REFS, size=10, space_after=3, name="Reference list")
text(s, 0.6, 6.8, 6.0, 0.2, "Figures and diagrams: my own, from my measured data.", size=10, color=GREY)
footer(s)

# ---- 17. Questions -----------------------------------------------------------
s = new(dark=True)
text(s, 0.8, 2.6, 11.5, 1.2, "Thank you. Questions?", size=54, font=HEAD, bold=True, color=WHITE)
text(s, 0.8, 3.95, 11.5, 0.6, "Code, data and every result: github.com/bopardikarsoham/EECE5698", size=20, color=ICE)

# ---- 14. Scaling the parallel design to d = 7 --------------------------------
s = new()
title(s, "Backup: growing the parallel design to d = 7",
      "Two walls: the compiler's memory, then the chip's wiring")
for i, (c, h, d) in enumerate((
        (ORANGE, "The compiler ran out of memory",
         "As one giant circuit it ran out of memory at 79 GB while compiling. Split into 16 slices of the grid: 24 GB."),
        (ORANGE, "Then the wires ran out",
         "It used only 16% of the logic, but the tools packed it into one of the chip's three dies "
         "at 61%. Too many wires in one place: it could not be routed."),
        (AQUA, "Fix: fewer chip-wide wires",
         "Grow one step per clock instead of searching all 1,558 connections for the next step. "
         "Shorter labels (9 bits, not 16). It routed: 106k LUTs, 9% of the chip."))):
    x = 0.6 + i * 4.13
    card(s, x, 1.95, 3.85, 3.55)
    badge(s, x + 0.3, 2.25, i + 1, color=c)
    text(s, x + 0.3, 2.98, 3.3, 0.85, h, size=21, font=HEAD, bold=True, color=NAVY)
    text(s, x + 0.3, 3.85, 3.3, 1.6, d, size=15)
if D7_CARD:
    res = [("d = 7 on the card: ", {"bold": True, "color": AQUA}),
           (f"0 wrong answers in 100,000, at most {D7_CARD['us_round']:.2f} µs per round. ", {"bold": True}),
           ("But only 133 MHz: wiring now limits the speed.", {})]
else:
    res = [("Result: ", {"bold": True, "color": AQUA}),
           ("a third less logic at d = 5 (compiler estimate), fewer steps per decode (d = 7: 104 → 94.5), "
            "and still 0 wrong answers from d = 3 to 11 in simulation.", {})]
card(s, 0.6, 5.75, 12.1, 1.0, fill=AQUA_T)
text(s, 0.9, 5.92, 11.5, 0.7, [res], size=18, anchor=MSO_ANCHOR.MIDDLE)
footer(s, backup=True)
notes(s, "Growing the parallel design past d = 5 hit two walls. First the compiler: written as one "
         "giant circuit, d = 7 ran out of memory at 79 gigabytes while compiling, so I split the "
         "grid into 16 slices, which brought it down to 24. Then the chip itself: the design used "
         "only 16 percent of the logic, but the tools packed it all into one of the chip's three "
         "dies, and there were simply too many wires in one place to connect. The fix was to "
         "remove chip-wide wiring: instead of searching all 1,558 connections for the size of the "
         "next growth step, every region grows by one step per clock; labels are 9 bits instead of "
         "16. That cut the logic by a third and even reduced the steps per decode, with exactly "
         "the same answers. And it worked: d = 7 routed, using 106 thousand LUTs, 9 percent of the "
         "chip, and on the card it gave zero wrong answers in 100,000 test cases, at most 0.28 "
         "microseconds per round including all data transfer. The cost showed up in speed: the "
         "tools could only close timing at 133 megahertz, about half of d = 5, because the design "
         "spread across two of the chip's dies, with thousands of wires crossing between them. (About 1.5 minutes.)")

# ---- 15. Accurate ------------------------------------------------------------
s = new()
title(s, "Backup: accurate, close to the best method",
      "How often the protected bit still comes out wrong; 0.3% errors, 1 million test cases each")
cd = CategoryChartData()
cd.categories = ["d = 5", "d = 7", "d = 9", "d = 11"]
cd.add_series("Union-find (this work)", (0.364, 0.165, 0.071, 0.025))
cd.add_series("Exact matching (PyMatching)", (0.334, 0.148, 0.060, 0.021))
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.6), Inches(1.95), Inches(7.6), Inches(4.8), cd)
style_chart(gf.chart, (BLUE, GREY), '0.000"%"')
axis_title(gf.chart.value_axis, "logical error rate (%)")
stat(s, 8.6, 1.95, 4.1, 2.3, "8–26%", "more logical errors than exact matching, which is far harder to build in hardware",
     color=BLUE, big_size=44)
stat(s, 8.6, 4.45, 4.1, 2.3, "15×", "fewer errors from d = 5 to d = 11: a bigger code really does protect better",
     color=AQUA, big_size=44)
footer(s, backup=True)
cite(s, "Sources: [7], [8]; data: my own runs")
notes(s, "Speed is useless if the answers are worse, so I compared accuracy with exact matching, "
         "the most accurate practical method, on the same simulated data. Union-find lets through "
         "8 to 26 percent more errors, a small price for something you can build in hardware. And "
         "as the code grows from 5 to 11, errors drop about 15 times, so the bigger code works. "
         "(About 1 minute.)")

# ---- Backup: the time limit -------------------------------------------------------
s = new()
title(s, "Backup: why the deadline is hard",
      "A new round of checks arrives every microsecond, forever")
stat(s, 0.6, 2.0, 4.0, 2.4, "1 µs", "to decode each round. Slower, and unread rounds pile up until the computer stalls.",
     color=ORANGE, big_size=60)
stat(s, 4.72, 2.0, 4.0, 2.4, "6,718", "connections to search at d = 11; the work grows as d³", color=BLUE, big_size=52)
stat(s, 8.84, 2.0, 3.9, 2.4, "Worst case", "matters as much as the average: one slow round still causes a backlog",
     color=AQUA, big_size=36)
text(s, 0.6, 4.85, 12.1, 1.8, [
    "• A normal CPU is fast on average but not predictable, and sits far from the quantum machine",
    "• An FPGA is a chip you can rewire into a custom circuit: predictable timing, many things at once",
], size=18, space_after=12)
footer(s, backup=True)
cite(s, "Sources: [3], [4]")
notes(s, "The hard part is time. A new round of checks arrives every microsecond, and the decoder "
         "has to finish before the next one, or rounds pile up. Bigger codes protect better but "
         "give the decoder much more work. And it is not enough to be fast on average: a slow "
         "worst case also causes a backlog. That is why people build decoders on FPGAs, chips "
         "that you rewire into a custom circuit with predictable timing. (About 1 minute.)")

# ---- Backup: 334x -------------------------------------------------------------------------
s = new()
title(s, "Backup: one-worker design, 334× faster", "Same card, same clock; d = 11, error rate 0.1%")
picture(s, FIG + "fig_versions.png", 0.6, 1.95, w=7.6,
        alt="Bar chart, log scale: microseconds per shot falling from 2,499 for v1 to 7.47 for v9c")
text(s, 8.6, 2.05, 4.2, 4.6, [
    [("2,499 µs → 7.47 µs", {"bold": True, "size": 26, "font": HEAD, "color": BLUE})],
    "per d = 11 decode (11 rounds of checks), over nine versions",
    "",
    [("What changed", {"bold": True})],
    "• Do work only where checks lit up, not over the whole grid",
    "• Every loop runs one step per clock",
    "• 12 lanes working side by side",
], size=17, space_after=8)
footer(s, backup=True)
cite(s, "Figure: my own measurements")
notes(s, "My first version was a direct translation of the software and took 2.5 milliseconds per "
         "decode. Over nine versions I got it to 7.5 microseconds, 334 times faster, on the same "
         "card. The big wins were doing work only where checks lit up, making every loop do one "
         "step per clock, and running 12 lanes side by side. (About 1 minute.)")

# ---- Backup: on the card across noise ----------------------------------------------------
s = new()
title(s, "Backup: on the card, 10× faster at any noise",
      "Code size 5; average decoding time per round (µs)")
cd = CategoryChartData()
cd.categories = ["0.1% errors", "0.3% errors", "0.5% errors", "1% errors"]
cd.add_series("Sequential", (0.150, 0.372, 0.600, 1.178))
cd.add_series("Parallel", (0.014, 0.037, 0.059, 0.108))
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.6), Inches(1.95), Inches(7.6), Inches(4.8), cd)
style_chart(gf.chart, (BLUE, AQUA), "0.000")
axis_title(gf.chart.value_axis, "µs per round")
stat(s, 8.6, 1.95, 4.1, 2.3, "0.50 µs", "per round for the slowest of 100,000 test cases, even at 1% errors: half the budget",
     color=AQUA, big_size=44)
stat(s, 8.6, 4.45, 4.1, 2.3, "11×", "shorter 1-in-1,000 worst case than the sequential design (0.3% errors)",
     color=ORANGE, big_size=44)
footer(s, backup=True)
notes(s, "This is measured on the card for code size 5, at four error rates. The parallel design is "
         "about ten times faster at every one. What matters most for a real machine is the worst "
         "case: even at 1 percent errors, ten times worse than good hardware, the slowest of "
         "100,000 test cases took half a microsecond per round. Its 99.9th-percentile time is 11 times shorter "
         "than the sequential design's. (About 1 minute.)")

# ---- Backup: is the comparison fair? ---------------------------------------------
s = new()
title(s, "Backup: best CPU against best FPGA?", "What changes if each side gets its best hardware and software")
for i, (c, h, pts) in enumerate((
        (GREY, "A better CPU", [
            "My laptop core (Apple M3) is already one of the fastest single cores",
            "More cores decode more test cases at once, but do not make one decode faster",
            "Even PyMatching, the best public software, misses 1 µs per round at code size 11: 1.13 µs. My card: 0.37 µs"]),
        (BLUE, "A better FPGA", [
            "My designs are written in C++ (HLS) and run at 133–300 MHz",
            "Hand-written designs are about 10× faster than mine: Helios [12], Collision Clustering [13]",
            "So the best FPGA wins by more than my numbers show"]),
        (AQUA, "What decides it", [
            "The worst case, not the average: a late answer stalls the quantum computer",
            "FPGA timing is fixed by the circuit; a CPU's varies (19.5 µs vs 1.0 µs, slowest 1 in 1,000)",
            "Power and size: a decoder chip can be tiny (8 mW [13]); a CPU core needs watts"]))):
    x = 0.6 + i * 4.13
    card(s, x, 1.95, 3.85, 4.85)
    shape(s, MSO_SHAPE.OVAL, x + 0.3, 2.22, 0.34, 0.34, fill=c)
    text(s, x + 0.8, 2.15, 2.9, 0.5, h, size=20, font=HEAD, bold=True, color=NAVY)
    text(s, x + 0.3, 2.85, 3.3, 3.85, ["• " + p for p in pts], size=15, space_after=10)
footer(s, backup=True)
cite(s, "Sources: [7], [12], [13]; CPU numbers: my own runs")
notes(s, "If someone asks whether the comparison is fair. A better CPU: my laptop core is already "
         "among the fastest single cores; more cores raise throughput but not the time of one "
         "decode, and even PyMatching misses the budget at code size 11. A better FPGA: my designs "
         "are high-level synthesis on a shared cloud card; hand-written designs like Helios and "
         "Collision Clustering are around ten times faster, so the gap would grow. And what "
         "decides it is the worst case, predictability and power, not the average.")

# ---- Backup: papers ------------------------------------------------------------------
s = new()
title(s, "Backup: against published FPGA decoders",
      "Each paper's own conditions, so compare orders of magnitude, not exact ratios")
rows = [["Decoder", "Method", "Code size", "Time per round", "Logic (LUTs)"],
        ["This work, sequential", "union-find, grid at run time", "11", "0.49 µs", "22,033"],
        ["This work, parallel", "union-find, unit per node", "5", "0.037 µs (card)", "52,456"],
        ["Collision Clustering (2025)", "union-find variant", "11", "0.11 µs", "4,600"],
        ["Helios (2024)", "union-find, unit per node", "17", "0.024 µs", "340,084 (d = 13)"],
        ["Micro Blossom (2025)", "exact matching, FPGA + ARM", "13", "0.8 µs per block", "553,000"]]
table(s, 0.6, 1.95, 12.1, rows, [3.3, 3.4, 1.5, 2.1, 1.8], size=16, row_h=0.55, highlight_rows=(1, 2))
text(s, 0.6, 5.5, 12.1, 1.2, [
    "• Sequential: 3–4.5× slower than Collision Clustering, but one design for every code size",
    "• Parallel: in the speed class of Helios and Collision Clustering, with more logic per connection",
], size=17, space_after=8)
footer(s, backup=True)
cite(s, "Sources: [12]–[14]")
notes(s, "If asked how this compares with published work. The sequential number uses Collision "
         "Clustering's milder noise model so the comparison is fair.")

# ---- Backup: limits ------------------------------------------------------------------
s = new()
title(s, "Backup: what limits each design")
for i, (c, h, d) in enumerate((
        (BLUE, "Sequential: a dependency", "The peeling search (25% of cycles) can only take a step every 6 clocks: a node added in one step may be needed in the next."),
        (BLUE, "Sequential: memory vs clock", "Supporting d = 17 needs 38% of the chip's memory and drops the clock from 300 to 224 MHz."),
        (AQUA, "Parallel: chip-wide signals", "One \"did anything change?\" signal spans the chip; registering it raised d = 5 from 214 to 250 MHz."),
        (AQUA, "Parallel: compiler and wiring", "d = 7 ran out at 79 GB in HLS until split into 16 slice modules (24 GB); then routing failed at congestion level 7 with all logic in one die."))):
    x, y = 0.6 + (i % 2) * 6.2, 1.7 + (i // 2) * 2.6
    card(s, x, y, 5.9, 2.35)
    badge(s, x + 0.3, y + 0.3, i + 1, color=c)
    text(s, x + 1.05, y + 0.32, 4.6, 0.5, h, size=20, font=HEAD, bold=True, color=NAVY)
    text(s, x + 1.05, y + 0.95, 4.6, 1.3, d, size=16)
footer(s, backup=True)

# ---- Backup: detailed latency --------------------------------------------------------
s = new()
title(s, "Backup: latency at both error rates")
picture(s, FIG + "fig_latency_d.png", 0.6, 1.4, h=5.4,
        alt="Mean microseconds per round against d for the sequential design at two error rates and the parallel design")
text(s, 9.5, 1.6, 3.3, 5.0, [
    "Sequential at 0.1% errors meets 1 µs on the average up to d = 11 (0.68 µs) but not the worst case (about 1.9 µs at the 99.9th percentile).",
    "",
    "The step at d = 13 is the large-memory build's lower clock (224 MHz).",
], size=16, space_after=6)
footer(s, backup=True)
cite(s, "Figure: my own measurements")

prs.save(OUT)


# ---- layout check: text that may not fit, shapes past the slide edge ------------------
def check():
    W = {"Calibri": 0.49, "Cambria": 0.53}
    bad = []
    for (sn, name, x, y, w, h, paras) in TEXTBOXES:
        need = 0.0
        for (t, size, font, after) in paras:
            cpl = max(1, int(w * 72 / (size * W.get(font, 0.5))))
            lines = max(1, -(-len(t) // cpl)) if t else 1
            need += lines * size * 1.2 / 72 + after / 72
        need -= paras[-1][3] / 72 if paras else 0
        if need > h + 0.05:
            bad.append(f"slide {sn} '{name}': needs ~{need:.2f} in, box {h:.2f} in")
        if x + w > 13.333 + 0.01 or y + h > 7.5 + 0.01:
            bad.append(f"slide {sn} '{name}': past the slide edge")
    return bad


problems = check()
print("wrote", OUT, "with", n, "slides")
print("\n".join(problems) if problems else "layout check: all text fits")
