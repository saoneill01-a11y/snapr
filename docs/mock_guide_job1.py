"""MOCKUP only: Job 1 of the target build guide in the proposed "v2" style (like the NO-SNITCH guide).
Two pictures: what connects to what (boxes and straight wires), and where it goes on the board (zoomed, numbered
holes). Writes img/mock_guide_job1_connect.png, img/mock_guide_job1_board.png and
"SNAPR Target Build Guide v2 mockup (Job 1).docx". Does not touch the real guide.
Needs: python-docx, pillow.  Run from docs/: python mock_guide_job1.py"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ROOT = Path(__file__).resolve().parent
IMG = ROOT / "img"
OUT = ROOT / "SNAPR Target Build Guide v2 mockup (Job 1).docx"

RED, ORANGE, BLACK = (214, 40, 40), (240, 140, 20), (30, 30, 30)
INK, GREY, PADC = (25, 25, 25), (110, 110, 110), ((240, 200, 70), (110, 80, 0))
NAME = {RED: "red", ORANGE: "orange", BLACK: "black"}


def F(n, b=False):
    return ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial%s.ttf" % (" Bold" if b else ""), n)


class Pic:
    def __init__(self, w, h):
        self.im = Image.new("RGB", (w, h), "white")
        self.d = ImageDraw.Draw(self.im)

    def text(self, xy, s, n=30, b=False, fill=INK, anchor="lm"):
        self.d.text(xy, s, font=F(n, b), fill=fill, anchor=anchor)

    def box(self, x0, y0, x1, y1, title, sub, fill, line):
        self.d.rounded_rectangle([x0, y0, x1, y1], radius=18, fill=fill, outline=line, width=5)
        self.text(((x0 + x1) / 2, y0 + 42), title, 36, True, anchor="mm")
        if sub:
            self.text(((x0 + x1) / 2, y0 + 82), sub, 24, fill=GREY, anchor="mm")

    def wire(self, pts, col, w=14):
        self.d.line(pts, fill=(70, 70, 70), width=w + 6, joint="curve")
        self.d.line(pts, fill=col, width=w, joint="curve")

    def pad(self, x, y, r=11):
        self.d.ellipse([x - r, y - r, x + r, y + r], fill=PADC[0], outline=PADC[1], width=3)

    def badge(self, x, y, n, r=24, size=30):
        self.d.ellipse([x - r, y - r, x + r, y + r], fill="white", outline=INK, width=4)
        self.text((x, y + 1), str(n), size, True, anchor="mm")


# ------------------------------------------------------------------ picture 1: what connects to what
def connect_picture():
    p = Pic(2400, 1120)
    blue, bline = (226, 236, 250), (50, 110, 210)
    grn, gline = (230, 244, 230), (50, 150, 70)
    tan, tline = (245, 236, 214), (150, 120, 70)

    def box(x0, y0, x1, y1, title, sub, fill, line):
        p.d.rounded_rectangle([x0, y0, x1, y1], radius=18, fill=fill, outline=line, width=5)
        p.text(((x0 + x1) / 2, y0 + 50), title, 48, True, anchor="mm")
        p.text(((x0 + x1) / 2, y0 + 100), sub, 30, fill=GREY, anchor="mm")

    box(40, 160, 440, 540, "18650 holder", "battery OUT for now", grn, gline)
    box(640, 160, 1030, 680, "Lit button", "go by the letters on its tabs", grn, gline)
    box(1240, 40, 1620, 1080, "The board", "three bare-wire rails", tan, tline)
    box(1860, 40, 2370, 1080, "Heltec", "names are printed on it", blue, bline)

    rails = [(290, 540, RED, (252, 226, 226), "BAT+ rail"), (600, 720, ORANGE, (253, 236, 208), "3V3 rail"),
             (780, 1040, BLACK, (225, 225, 225), "GND rail")]
    for y0, y1, col, tint, name in rails:
        p.d.rounded_rectangle([1262, y0, 1598, y1], radius=12, fill=tint, outline=col, width=8)
        p.text((1430, (y0 + y1) / 2), name, 50, True, fill=col if col != BLACK else INK, anchor="mm")

    def lab(x, y, s, side):                      # pin name inside its box
        p.text((x + (26 if side == "l" else -26), y), s, 42, True, anchor="lm" if side == "l" else "rm")

    lab(440, 350, "red lead  +", "r")
    lab(440, 460, "black lead  −", "r")
    lab(640, 350, "C", "l")
    lab(1030, 350, "NO", "r")
    lab(1030, 470, "+  (light)", "r")
    lab(1030, 590, "−  (light)", "r")
    lab(1860, 350, "Battery lead, red", "l")
    lab(1860, 660, "3V3 (the first one)", "l")
    lab(1860, 850, "GND", "l")
    lab(1860, 970, "Battery lead, black", "l")
    p.text((2115, 200), "Battery lead: the short one", 28, fill=GREY, anchor="mm")
    p.text((2115, 236), "with the tiny white plug.", 28, fill=GREY, anchor="mm")
    p.text((2115, 272), "Leave it unplugged.", 28, fill=GREY, anchor="mm")

    wires = [  # number, points, colour, badge position, where the colour name goes
        (1, [(440, 350), (640, 350)], RED, (540, 350), "above"),
        (2, [(1030, 350), (1262, 350)], RED, (1146, 350), "above"),
        (3, [(1030, 470), (1262, 470)], RED, (1146, 470), "above"),
        (4, [(1030, 590), (1146, 590), (1146, 840), (1262, 840)], BLACK, (1146, 715), "left"),
        (5, [(440, 460), (540, 460), (540, 970), (1262, 970)], BLACK, (850, 970), "above"),
        (6, [(1860, 350), (1598, 350)], RED, (1729, 350), "above"),
        (7, [(1860, 660), (1598, 660)], ORANGE, (1729, 660), "above"),
        (8, [(1860, 850), (1598, 850)], BLACK, (1729, 850), "above"),
        (9, [(1860, 970), (1598, 970)], BLACK, (1729, 970), "above"),
    ]
    for n, pts, col, b, where in wires:
        p.wire(pts, col, 18)
    for n, pts, col, b, where in wires:
        p.pad(*pts[0], r=14); p.pad(*pts[-1], r=14)
        p.badge(b[0], b[1], n, r=32, size=40)
        if where == "above":
            p.text((b[0], b[1] - 56), NAME[col], 32, fill=GREY, anchor="mm")
        else:
            p.text((b[0] - 46, b[1]), NAME[col], 32, fill=GREY, anchor="rm")
    out = IMG / "mock_guide_job1_connect.png"
    p.im.save(out)
    return out


# ------------------------------------------------------------------ picture 2: where it goes on the board
PT, M0, BX, BY = 72, 48, 330, 200
BSZ = 2 * M0 + 16 * PT
BOARD = (226, 206, 160)


def hx(c): return BX + M0 + PT * c
def hy(r): return BY + M0 + PT * r


def dashed_rect(d, x0, y0, x1, y1, col, w=4, n=16):
    def seg(a, b):
        L = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
        k = max(1, int(L // n))
        for i in range(0, k, 2):
            t0, t1 = i / k, min(1, (i + 1) / k)
            d.line([(a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0),
                    (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)], fill=col, width=w)
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        seg(a, b)


def board_picture():
    p = Pic(2080, 1700)
    d = p.d

    def on_board(xy, s, n, b=False, fill=INK, anchor="mm"):
        """Text with a board-coloured patch behind it, so holes don't show through the letters."""
        x0, y0, x1, y1 = d.textbbox(xy, s, font=F(n, b), anchor=anchor)
        d.rectangle([x0 - 8, y0 - 5, x1 + 8, y1 + 5], fill=BOARD)
        p.text(xy, s, n, b, fill, anchor)

    def rail(pts, col, w=18):
        for a, b in zip(pts, pts[1:]):
            d.line([a, b], fill=(70, 70, 70), width=w + 6)
        for q in pts[1:-1]:
            d.ellipse([q[0] - w / 2 - 3, q[1] - w / 2 - 3, q[0] + w / 2 + 3, q[1] + w / 2 + 3], fill=(70, 70, 70))
        for a, b in zip(pts, pts[1:]):
            d.line([a, b], fill=col, width=w)
        for q in pts[1:-1]:
            d.ellipse([q[0] - w / 2, q[1] - w / 2, q[0] + w / 2, q[1] + w / 2], fill=col)

    d.rounded_rectangle([BX, BY, BX + BSZ, BY + BSZ], radius=12, fill=BOARD, outline=(150, 120, 70), width=5)
    k = 3 / 2.54 * PT
    for (x, y) in ((BX + k, BY + k), (BX + BSZ - k, BY + k), (BX + k, BY + BSZ - k), (BX + BSZ - k, BY + BSZ - k)):
        rr = 3.5 / 2.54 * PT
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(200, 192, 174), outline=(140, 130, 110), width=3)
        d.ellipse([x - 28, y - 28, x + 28, y + 28], fill="white", outline=(60, 60, 60), width=4)
    for c in range(17):
        for r in range(17):
            d.ellipse([hx(c) - 7, hy(r) - 7, hx(c) + 7, hy(r) + 7], fill=(170, 140, 90))
    # parts that come later: outlines only
    ghost = (45, 38, 28)
    dashed_rect(d, hx(7) - 36, hy(6) - 50, hx(10) + 36, hy(12) + 50, ghost, w=7, n=20)
    on_board(((hx(7) + hx(10)) / 2, hy(8.5)), "chip socket", 30, fill=ghost)
    on_board(((hx(7) + hx(10)) / 2, hy(9.5)), "(job 3)", 30, fill=ghost)
    for (c, m) in ((4, 10), (4, 14), (13, 13), (13, 9)):
        dashed_rect(d, hx(c) - 62, hy(m) - 126, hx(c) + 62, hy(m) + 126, ghost, w=7, n=20)
        on_board((hx(c), hy(m - 0.5)), "pot", 30, fill=ghost)
        on_board((hx(c), hy(m + 0.5)), "(job 4)", 26, fill=ghost)
    # the three rails
    rail([(hx(3.65), hy(1)), (hx(12.35), hy(1))], RED)
    rail([(hx(2), hy(12.3)), (hx(2), hy(3)), (hx(15), hy(3)), (hx(15), hy(11.3))], ORANGE)
    rail([(hx(2.65), hy(16)), (hx(13.35), hy(16))], BLACK)
    on_board((hx(8), hy(1.5)), "BAT+ rail: row 2, holes 5 to 13", 36, True, RED)
    on_board((hx(8.5), hy(3.5)), "3V3 rail: one wire bent into a U, along row 4", 36, True, (190, 100, 0))
    on_board((hx(2) - 22, hy(12.5)), "to row 13", 28, True, (190, 100, 0), "rm")
    on_board((hx(15) + 20, hy(11.5)), "to row 12", 26, True, (190, 100, 0), "lm")
    on_board((hx(9.6), hy(15.5)), "GND rail: row 17, holes 4 to 14", 36, True, INK)

    # where each wire lands: (number, point on the rail, which way it leaves, label, colour, label side)
    top, bot, rgt = BY - 126, BY + BSZ + 70, BX + BSZ + 80
    lands = [
        (3, (hx(7), hy(1)), "up", "from button +", RED, "rm"),
        (2, (hx(8), hy(1)), "up", "from button NO", RED, "lm"),
        (6, (hx(12.35), hy(1)), "right", "Heltec lead, red", RED, None),
        (7, (hx(15), hy(4)), "right", "Heltec 3V3", ORANGE, None),
        (8, (hx(13.35), hy(16)), "right", "Heltec GND", BLACK, None),
        (5, (hx(3), hy(16)), "down", "battery black (−)", BLACK, "rm"),
        (4, (hx(4), hy(16)), "down", "button −", BLACK, "lm"),
        (9, (hx(12), hy(16)), "down", "Heltec lead, black", BLACK, "lm"),
    ]
    for n, (x, y), way, label, col, anc in lands:
        end = (x, top) if way == "up" else (x, bot) if way == "down" else (rgt, y)
        p.wire([(x, y), end], col, 14)
        d.ellipse([x - 17, y - 17, x + 17, y + 17], fill=col, outline=(70, 70, 70), width=3)
    for i in range(17):                              # hole numbers, counted from the top left corner, on top of the wires
        for xy in ((hx(i), BY - 34), (BX - 38, hy(i))):
            d.ellipse([xy[0] - 23, xy[1] - 23, xy[0] + 23, xy[1] + 23], fill="white")
            p.text(xy, str(i + 1), 30, True, fill=(90, 90, 90), anchor="mm")
    for n, (x, y), way, label, col, anc in lands:
        end = (x, top) if way == "up" else (x, bot) if way == "down" else (rgt, y)
        if way == "right":
            p.badge(end[0] + 32, end[1], n, r=30, size=38)
            p.text((end[0] + 76, end[1]), label, 36, True)
        else:
            by = end[1] + (-32 if way == "up" else 32)
            p.badge(x, by, n, r=30, size=38)
            p.text((x + (46 if anc == "lm" else -46), by), label, 36, True, anchor=anc)
    p.text((50, 1600), "The numbers count holes from the top left corner.  Dashed outlines: parts you add in later jobs.",
           30, fill=GREY)
    p.text((50, 1646), "Grey circles: the box's posts sit under the corners, keep those holes free.", 30, fill=GREY)
    out = IMG / "mock_guide_job1_board.png"
    p.im.save(out)
    return out


# ------------------------------------------------------------------ the mockup pages
def build_doc(pic_a, pic_b):
    TEAL = RGBColor(0x1F, 0x4E, 0x9A)
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.5), Inches(11)
    sec.left_margin = sec.right_margin = Inches(0.8)
    sec.top_margin = sec.bottom_margin = Inches(0.7)
    st = doc.styles["Normal"]
    st.font.name, st.font.size = "Arial", Pt(12)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")

    def para(text="", bold=False, size=None, color=None, space=6, before=0):
        q = doc.add_paragraph()
        q.paragraph_format.space_after, q.paragraph_format.space_before = Pt(space), Pt(before)
        if text:
            r = q.add_run(text)
            r.bold = bold
            if size:
                r.font.size = Pt(size)
            if color:
                r.font.color.rgb = color
        return q

    def picture(path, width):
        doc.add_picture(str(path), width=Inches(width))
        doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        doc.paragraphs[-1].paragraph_format.space_after = Pt(6)

    def shade(cell, hexcol):
        sh = OxmlElement("w:shd")
        sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), hexcol)
        cell._tc.get_or_add_tcPr().append(sh)

    def steps(items):
        for i, s in enumerate(items, 1):
            q = para("", space=3)
            q.paragraph_format.left_indent, q.paragraph_format.first_line_indent = Inches(0.35), Inches(-0.3)
            q.add_run(f"{i}.  ").bold = True
            head, _, rest = s.partition("|")
            q.add_run(head).bold = True
            q.add_run(rest)

    # ---- page 1
    para("Job 1: Rails and power", True, 20, TEAL, space=2)
    para("You add: three bare rails on the board, then power from the battery, the button and the Heltec.", space=8)
    para("What connects to what", True, 13, space=2)
    picture(pic_a, 6.9)
    rows = [("Battery holder red (+)", "Button tab C", RED), ("Button tab NO", "BAT+ rail", RED),
            ("Button tab + (the light)", "BAT+ rail", RED), ("Button tab − (the light)", "GND rail", BLACK),
            ("Battery holder black (−)", "GND rail", BLACK), ("Heltec battery lead, red", "BAT+ rail, right end", RED),
            ("Heltec 3V3 (the first one)", "3V3 rail, top right corner", ORANGE),
            ("Heltec GND", "GND rail, right end", BLACK), ("Heltec battery lead, black", "GND rail", BLACK)]
    widths = (0.55, 2.75, 2.45, 0.3, 0.85)
    t = doc.add_table(rows=1, cols=5)
    t.style = "Table Grid"
    t.autofit = False
    for col_, w in zip(t.columns, widths):
        col_.width = Inches(w)
    for j, (hd, w) in enumerate(zip(("Wire", "From", "To", "", "Color"), widths)):
        c = t.rows[0].cells[j]
        c.width = Inches(w)
        c.paragraphs[0].add_run(hd).bold = True
        shade(c, "DCE6F2")
    for i, (a, b, col) in enumerate(rows, 1):
        cells = t.add_row().cells
        for c, w in zip(cells, widths):
            c.width = Inches(w)
        cells[0].paragraphs[0].add_run(str(i)).bold = True
        cells[1].paragraphs[0].add_run(a)
        cells[2].paragraphs[0].add_run(b)
        shade(cells[3], "%02X%02X%02X" % col)
        cells[4].paragraphs[0].add_run(NAME[col])
    doc.add_page_break()

    # ---- page 2
    para("Where it goes: the top of the board (the side the parts go on)", True, 13, space=2)
    picture(pic_b, 6.9)
    para("Do it in this order", True, 13, space=3, before=4)
    steps(["Battery out| of its holder.",
           "The three rails:| bare wire along the rows shown, soldered every few holes.",
           "The button:| fit it in the box's top wall, nut inside. Then wires 1 to 4.",
           "Battery holder:| its black lead to the GND rail (wire 5).",
           "Heltec:| wires 6 to 9. Leave the white plug unplugged."])
    para("Check before Job 2 (meter on beep)", True, 13, space=3, before=8)
    for s in ("BAT+ rail to GND rail: no beep", "3V3 rail to GND rail: no beep", "BAT+ rail to 3V3 rail: no beep",
              "Battery holder's red lead to BAT+ rail: no beep with the button out, beeps with it in"):
        para("☐  " + s, space=2)
    doc.save(OUT)
    return OUT


if __name__ == "__main__":
    print(build_doc(connect_picture(), board_picture()))
