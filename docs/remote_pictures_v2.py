"""Pictures for the SNAPR target build guide, v2 style (Dec 10): like the NO-SNITCH guide.
Each job gets up to three pictures with the SAME wire numbers:
  conn  : what connects to what (boxes, straight coloured wires, big pin names)
  top   : the top of the board, large, holes numbered, only this job's wires bright
  under : the copper side, drawn mirrored (as you see it with the board flipped left to right)
Same wiring and hole positions as remote_pictures.py (17 x 17 hole board, crack UP). Writes img/v2_*.png.
Used by make_remote_doc_v2.py.  Needs pillow.  Run: python remote_pictures_v2.py"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

IMG = Path(__file__).resolve().parent / "img"
RED, ORANGE, BLACK = (214, 40, 40), (240, 140, 20), (30, 30, 30)
BLUE, GREEN, YELLOW, PURPLE = (40, 110, 220), (40, 150, 70), (225, 190, 20), (140, 70, 190)
INK, GREY, EDGE = (25, 25, 25), (110, 110, 110), (70, 70, 70)
PADC = ((240, 200, 70), (110, 80, 0))
BOARD = (226, 206, 160)
NAME = {RED: "red", ORANGE: "orange", BLACK: "black", BLUE: "blue", GREEN: "green", YELLOW: "yellow", PURPLE: "purple"}
C_BLUE, C_GRN, C_TAN, C_PUR = ((226, 236, 250), (50, 110, 210)), ((230, 244, 230), (50, 150, 70)), \
    ((245, 236, 214), (150, 120, 70)), ((240, 230, 248), (140, 70, 190))
TINT = {RED: (252, 226, 226), ORANGE: (253, 236, 208), BLACK: (225, 225, 225)}


def F(n, b=False):
    return ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial%s.ttf" % (" Bold" if b else ""), n)


def faint(c, k=0.68):
    return tuple(int(v + (b - v) * k) for v, b in zip(c, BOARD))


class Pic:
    def __init__(self, w, h):
        self.im = Image.new("RGB", (w, h), "white")
        self.d = ImageDraw.Draw(self.im)

    def text(self, xy, s, n=30, b=False, fill=INK, anchor="lm"):
        self.d.text(xy, s, font=F(n, b), fill=fill, anchor=anchor)

    def wire(self, pts, col, w=18, edge=EDGE):
        for a, b in zip(pts, pts[1:]):
            self.d.line([a, b], fill=edge, width=w + 6)
        for q in pts[1:-1]:
            self.d.ellipse([q[0] - w / 2 - 3, q[1] - w / 2 - 3, q[0] + w / 2 + 3, q[1] + w / 2 + 3], fill=edge)
        for a, b in zip(pts, pts[1:]):
            self.d.line([a, b], fill=col, width=w)
        for q in pts[1:-1]:
            self.d.ellipse([q[0] - w / 2, q[1] - w / 2, q[0] + w / 2, q[1] + w / 2], fill=col)

    def pad(self, x, y, r=14):
        self.d.ellipse([x - r, y - r, x + r, y + r], fill=PADC[0], outline=PADC[1], width=3)

    def dot(self, x, y, col, r=17):
        self.d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline=EDGE, width=3)

    def badge(self, x, y, n, r=32, size=40):
        self.d.ellipse([x - r, y - r, x + r, y + r], fill="white", outline=INK, width=4)
        self.text((x, y + 1), str(n), size if len(str(n)) < 2 else size - 8, True, anchor="mm")

    def box(self, x0, y0, x1, y1, title, sub, style, bottom=False):
        self.d.rounded_rectangle([x0, y0, x1, y1], radius=18, fill=style[0], outline=style[1], width=5)
        ty = y1 - 95 if bottom else y0 + 50
        self.text(((x0 + x1) / 2, ty), title, 48, True, anchor="mm")
        if sub:
            self.text(((x0 + x1) / 2, ty + 50), sub, 30, fill=GREY, anchor="mm")

    def pill(self, x0, y0, x1, y1, name, col, size=44):
        self.d.rounded_rectangle([x0, y0, x1, y1], radius=12, fill=TINT[col], outline=col, width=8)
        self.text(((x0 + x1) / 2, (y0 + y1) / 2), name, size, True, fill=col if col != BLACK else INK, anchor="mm")

    def lab(self, x, y, s, side, size=42, fill=INK):
        """A pin name just inside its box: side 'l' = the pin is on the box's left edge."""
        self.text((x + (26 if side == "l" else -26), y), s, size, True, fill=fill, anchor="lm" if side == "l" else "rm")

    def conn(self, n, pts, col, badge=None, name="above", w=18, pads=True, text=None):
        """A numbered wire. Call wires() to draw several so the badges end up on top."""
        self.wire(pts, col, w)
        self._late = getattr(self, "_late", [])
        self._late.append((n, pts, col, badge, name, pads, text))

    def finish_conns(self):
        for n, pts, col, b, name, pads, text in getattr(self, "_late", []):
            if pads:
                self.pad(*pts[0]); self.pad(*pts[-1])
            if b is None:
                continue
            if n is not None:
                self.badge(b[0], b[1], n)
            t = text or NAME[col]
            if name == "above":
                self.text((b[0], b[1] - 56), t, 32, fill=GREY, anchor="mm")
            elif name == "below":
                self.text((b[0], b[1] + 58), t, 32, fill=GREY, anchor="mm")
            elif name == "left":
                self.text((b[0] - 46, b[1]), t, 32, fill=GREY, anchor="rm")
            elif name == "right":
                self.text((b[0] + 46, b[1]), t, 32, fill=GREY, anchor="lm")
        self._late = []

    def save(self, name):
        IMG.mkdir(exist_ok=True)
        out = IMG / name
        self.im.save(out)
        return out


CHIP_NAME = "LM339 socket"      # the breadboard guide sets this to "LM339 chip"


def chip(p, y1=200, pitch=100, used=(), x0=1000, x1=1400):
    """The LM339 socket seen from the top: pins 1-7 down the left, 14-8 down the right. Returns pin(n) -> (x, y)."""
    top, bot = y1 - 90, y1 + 6 * pitch + 110
    p.d.rounded_rectangle([x0, top, x1, bot], radius=14, fill=(232, 232, 236), outline=(60, 60, 60), width=5)
    cx = (x0 + x1) / 2
    p.d.pieslice([cx - 34, top - 34, cx + 34, top + 34], 0, 180, fill=(150, 150, 155), outline=(60, 60, 60), width=4)
    p.text((cx, bot - 48), CHIP_NAME, 34, True, fill=(70, 70, 70), anchor="mm")

    def pin(n):
        return (x0, y1 + pitch * (n - 1)) if n <= 7 else (x1, y1 + pitch * (14 - n))
    for n in range(1, 15):
        x, y = pin(n)
        on = n in used
        p.text((x + (28 if n <= 7 else -28), y), str(n), 42 if on else 34, on, fill=INK if on else (150, 150, 150),
               anchor="lm" if n <= 7 else "rm")
        if not on:
            p.d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(200, 200, 200), outline=(150, 150, 150), width=2)
    return pin


# ====================================================================== what connects to what
def conn_overview():
    p = Pic(2400, 900)

    def arrow(a, b, label=None, above=True):
        p.d.line([a, b], fill=(90, 90, 90), width=12)
        dx, dy = (1 if b[0] > a[0] else -1 if b[0] < a[0] else 0), (1 if b[1] > a[1] else -1 if b[1] < a[1] else 0)
        tip, back = b, (b[0] - 34 * dx, b[1] - 34 * dy)
        p.d.polygon([tip, (back[0] - 20 * dy, back[1] - 20 * dx), (back[0] + 20 * dy, back[1] + 20 * dx)], fill=(90, 90, 90))
        if label:
            p.text(((a[0] + b[0]) / 2, a[1] + (-40 if above else 44)), label, 30, fill=GREY, anchor="mm")

    p.box(40, 330, 400, 590, "4 mic pods", "section 2", C_PUR)
    p.box(560, 330, 900, 590, "4 jacks", "jobs 2 and 5", C_GRN)
    p.box(1060, 270, 1540, 650, "The board", "jobs 3 and 4", C_TAN)
    p.text((1300, 470), "LM339 chip", 40, True, anchor="mm")
    p.text((1300, 530), "4 trigger-level pots", 40, True, anchor="mm")
    p.box(1740, 270, 2160, 650, "Heltec", "job 6", C_BLUE)
    p.text((1950, 470), "radio + GPS", 40, True, anchor="mm")
    p.text((1950, 530), "times each mic", 40, True, anchor="mm")
    p.box(1060, 30, 1540, 180, "18650 + lit button", "job 1", C_GRN)
    p.box(1740, 740, 2160, 880, "Tilt sensor", "job 7", C_GRN)
    arrow((400, 460), (560, 460), "aux cables")
    arrow((900, 460), (1060, 460), "mic signals")
    arrow((1540, 460), (1740, 460), "4 signals")
    arrow((1300, 180), (1300, 270))
    p.text((1330, 225), "power", 30, fill=GREY)
    arrow((1950, 740), (1950, 650))
    arrow((2160, 460), (2370, 460))
    p.text((2265, 400), "radio to", 30, fill=GREY, anchor="mm")
    p.text((2265, 520), "the bench", 30, fill=GREY, anchor="mm")
    return p.save("v2_overview.png")


def conn_pods():
    p = Pic(2400, 620)
    p.box(120, 50, 800, 570, "Aux cable plug", "the plug you keep", C_GRN)
    p.box(1640, 50, 2280, 570, "Mic board", "MAX4466", C_PUR)
    rows = [(230, "Tip (the very end)", "OUT", PURPLE, "tip wire"), (350, "Ring (middle band)", "VCC", ORANGE, "ring wire"),
            (470, "Sleeve (by the cable)", "GND", BLACK, "shield (braid)")]
    for y, a, b, col, name in rows:
        p.lab(800, y, a, "r"); p.lab(1640, y, b, "l")
        p.conn(None, [(800, y), (1640, y)], col, badge=(1220, y), text=name)
    p.finish_conns()
    return p.save("v2_pods_conn.png")


def conn_job1():
    p = Pic(2400, 1120)
    p.box(40, 160, 440, 540, "18650 holder", "battery OUT for now", C_GRN)
    p.box(640, 160, 1030, 680, "Lit button", "go by the letters on its tabs", C_GRN)
    p.box(1240, 40, 1620, 1080, "The board", "three bare-wire rails", C_TAN)
    p.box(1860, 40, 2370, 1080, "Heltec", "names are printed on it", C_BLUE)
    p.pill(1262, 290, 1598, 540, "BAT+ rail", RED, 50)
    p.pill(1262, 600, 1598, 720, "3V3 rail", ORANGE, 50)
    p.pill(1262, 780, 1598, 1040, "GND rail", BLACK, 50)
    p.lab(440, 350, "red lead  +", "r"); p.lab(440, 460, "black lead  −", "r")
    p.lab(640, 350, "C", "l"); p.lab(1030, 350, "NO", "r")
    p.lab(1030, 470, "+  (light)", "r"); p.lab(1030, 590, "−  (light)", "r")
    p.lab(1860, 350, "Battery lead, red", "l"); p.lab(1860, 660, "3V3 (the first one)", "l")
    p.lab(1860, 850, "GND", "l"); p.lab(1860, 970, "Battery lead, black", "l")
    for i, s in enumerate(("Battery lead: the short one", "with the tiny white plug.", "Leave it unplugged.")):
        p.text((2115, 200 + 36 * i), s, 28, fill=GREY, anchor="mm")
    p.conn(1, [(440, 350), (640, 350)], RED, (540, 350))
    p.conn(2, [(1030, 350), (1262, 350)], RED, (1146, 350))
    p.conn(3, [(1030, 470), (1262, 470)], RED, (1146, 470))
    p.conn(4, [(1030, 590), (1146, 590), (1146, 840), (1262, 840)], BLACK, (1146, 715), "left")
    p.conn(5, [(440, 460), (540, 460), (540, 970), (1262, 970)], BLACK, (850, 970))
    p.conn(6, [(1860, 350), (1598, 350)], RED, (1729, 350))
    p.conn(7, [(1860, 660), (1598, 660)], ORANGE, (1729, 660))
    p.conn(8, [(1860, 850), (1598, 850)], BLACK, (1729, 850))
    p.conn(9, [(1860, 970), (1598, 970)], BLACK, (1729, 970))
    p.finish_conns()
    return p.save("v2_job1_conn.png")


def conn_job2():
    p = Pic(2400, 1000)
    p.box(40, 40, 520, 960, "The board", "", C_TAN)
    p.pill(70, 150, 490, 290, "3V3 rail", ORANGE, 50)
    p.pill(70, 730, 490, 870, "GND rail", BLACK, 50)
    p.text((280, 340), "bottom end of its left leg", 28, fill=GREY, anchor="mm")
    xs = [800 + 400 * i for i in range(4)]
    for i, x0 in enumerate(xs):
        p.box(x0, 370, x0 + 340, 650, "", "", C_GRN)
        p.text((x0 + 170, 510), f"Jack {i + 1}", 48, True, anchor="mm")
        p.text((x0 + 95, 415), "R", 42, True, anchor="mm")
        p.text((x0 + 245, 415), "T", 42, True, fill=(150, 150, 150), anchor="mm")
        p.text((x0 + 170, 607), "S", 42, True, anchor="mm")
        p.d.ellipse([x0 + 236, 361, x0 + 254, 379], fill=(200, 200, 200), outline=(150, 150, 150), width=2)
    p.text((xs[3] + 245, 330), "T: empty until job 5", 28, fill=GREY, anchor="mm")
    p.wire([(xs[3] + 95, 370), (xs[3] + 95, 220), (490, 220)], ORANGE)
    p.wire([(xs[3] + 170, 650), (xs[3] + 170, 800), (490, 800)], BLACK)
    for x0 in xs[:3]:
        p.wire([(x0 + 95, 370), (x0 + 95, 220)], ORANGE)
        p.wire([(x0 + 170, 650), (x0 + 170, 800)], BLACK)
        p.dot(x0 + 95, 220, ORANGE); p.dot(x0 + 170, 800, BLACK)
    for x0 in xs:
        p.pad(x0 + 95, 370); p.pad(x0 + 170, 650)
    p.pad(490, 220); p.pad(490, 800)
    p.badge(660, 800, 1); p.badge(660, 220, 2)
    p.text((1500, 858), "one black wire, lug to lug along the four S lugs, then to the GND rail", 32, fill=GREY, anchor="mm")
    p.text((1400, 162), "one orange wire, lug to lug along the four R lugs, then to the 3V3 rail", 32, fill=GREY, anchor="mm")
    return p.save("v2_job2_conn.png")


def conn_job3():
    p = Pic(2400, 1010)
    pin = chip(p, 200, used=(3, 12))
    p.pill(160, 330, 540, 470, "BAT+ rail", RED, 50)
    p.conn(5, [(540, 400), (770, 400)], RED, (655, 400), text="red, on top")
    p.conn(4, [(770, 400), pin(3)], RED, (885, 400), text="underneath")
    p.text((770, 462), "the empty hole", 28, fill=GREY, anchor="mm")
    p.text((770, 496), "beside pin 3", 28, fill=GREY, anchor="mm")
    # capacitor across the chip, pin 3 to pin 12
    p.d.line([(1090, 400), (1310, 400)], fill=(120, 120, 120), width=8)
    p.d.ellipse([1160, 366, 1240, 434], fill=(235, 160, 40), outline=(120, 80, 0), width=4)
    p.badge(1200, 318, 3)
    p.text((1200, 452), "100 nF capacitor, underneath", 24, fill=GREY, anchor="mm")
    # spine
    p.wire([(1720, 240), (1720, 800)], BLACK, 26)
    p.text((1760, 290), "GND spine", 44, True)
    p.text((1760, 340), "a bare wire underneath,", 30, fill=GREY)
    p.text((1760, 378), "between the two rows of pins", 30, fill=GREY)
    p.pill(1530, 800, 1910, 940, "GND rail", BLACK, 50)
    p.badge(1720, 640, 1)
    p.text((1766, 640), "black", 32, fill=GREY)
    p.conn(2, [pin(12), (1720, 400)], BLACK, (1560, 400))
    p.finish_conns()
    p.dot(1720, 400, BLACK)
    return p.save("v2_job3_conn.png")


def conn_job4():
    p = Pic(2400, 1010)
    pin = chip(p, 200, used=(5, 7, 9, 11))

    def pot(x0, y0, name, mic, outer):
        p.box(x0, y0, x0 + 300, y0 + 340, name, f"sets mic {mic}'s level", C_BLUE)
        xo, xi = (x0, x0 + 300) if outer == "l" else (x0 + 300, x0)
        p.lab(xo, y0 + 150, "top", outer, 36); p.lab(xo, y0 + 310, "bottom", outer, 36)
        p.lab(xi, y0 + 230, "middle", "r" if outer == "l" else "l", 36)
        return (xo, y0 + 150), (xi, y0 + 230), (xo, y0 + 310)

    t1, m1, b1 = pot(350, 50, "P1", 1, "l")
    t2, m2, b2 = pot(350, 570, "P2", 2, "l")
    t4, m4, b4 = pot(1750, 50, "P4", 4, "r")
    t3, m3, b3 = pot(1750, 470, "P3", 3, "r")
    p.pill(10, 150, 210, 250, "GND", BLACK); p.pill(10, 480, 210, 580, "3V3 rail", ORANGE, 38)
    p.pill(10, 830, 210, 930, "GND rail", BLACK, 38)
    p.pill(2190, 150, 2390, 250, "GND", BLACK); p.pill(2190, 400, 2390, 500, "3V3 rail", ORANGE, 38)
    p.pill(2190, 730, 2390, 830, "GND rail", BLACK, 38)
    p.conn(1, [t1, (210, 200)], BLACK, (280, 200), None)
    p.conn(3, [b2, (210, 880)], BLACK, (280, 880), None)
    p.conn(5, [b1, (280, b1[1]), (280, t2[1]), t2], ORANGE, (280, 445), None)
    p.wire([(280, 530), (210, 530)], ORANGE)
    p.conn(2, [t4, (2190, 200)], BLACK, (2120, 200), None)
    p.conn(4, [b3, (2190, 780)], BLACK, (2120, 780), None)
    p.conn(6, [b4, (2120, b4[1]), (2120, t3[1]), t3], ORANGE, (2120, 530), None)
    p.wire([(2120, 450), (2190, 450)], ORANGE)
    p.conn(7, [m1, (820, m1[1]), (820, pin(5)[1]), pin(5)], GREEN, (820, 440), "left")
    p.conn(8, [m2, pin(7)], GREEN, (825, 800))
    p.conn(9, [m3, pin(9)], GREEN, (1575, 700))
    p.conn(10, [m4, (1580, m4[1]), (1580, pin(11)[1]), pin(11)], GREEN, (1580, 390), "right")
    p.finish_conns()
    p.dot(280, 530, ORANGE); p.dot(2120, 450, ORANGE)
    p.pad(210, 530); p.pad(2190, 450)
    return p.save("v2_job4_conn.png")


def conn_job5():
    p = Pic(2400, 1010)
    pin = chip(p, 200, used=(4, 6, 8, 10))
    spec = [(1, 4, "l"), (2, 6, "l"), (4, 10, "r"), (3, 8, "r")]
    for jack, pn, side in spec:
        x, y = pin(pn)
        if side == "l":
            p.box(180, y - 110, 560, y + 70, f"Jack {jack}", "", C_GRN)
            p.lab(560, y, "T (tip)", "r")
            p.conn(jack, [(560, y), (x, y)], PURPLE, (700, y))
            p.pad(880, y)
        else:
            p.box(1840, y - 110, 2220, y + 70, f"Jack {jack}", "", C_GRN)
            p.lab(1840, y, "T (tip)", "l")
            p.conn(jack, [(1840, y), (x, y)], PURPLE, (1700, y))
            p.pad(1520, y)
    p.finish_conns()
    for jack, pn, side in spec:
        p.pad(880 if side == "l" else 1520, pin(pn)[1])
    p.text((60, 150), "Yellow dot beside a pin: the empty hole next to it.", 32, fill=GREY)
    p.text((60, 192), "The wire goes in that hole, on top. A short", 32, fill=GREY)
    p.text((60, 234), "link underneath joins the hole to the pin.", 32, fill=GREY)
    p.text((1560, 150), "The S and R lugs were wired in job 2.", 32, fill=GREY)
    return p.save("v2_job5_conn.png")


def conn_job6():
    p = Pic(2400, 1030)
    pin = chip(p, 400, pitch=80, used=(1, 2, 13, 14))
    p.box(1900, 40, 2350, 720, "Heltec", "go by the printed numbers", C_BLUE, bottom=True)
    rows = [(1, 2, 130, "6", BLUE, "mic 1"), (2, 1, 230, "45", YELLOW, "mic 2"), (3, 14, 400, "3", BLUE, "mic 3"),
            (4, 13, 480, "4", YELLOW, "mic 4")]
    for n, pn, y, hp, col, mic in rows:
        p.lab(1900, y, hp, "l", 48)
        p.text((2060, y), mic, 32, fill=GREY)
    p.conn(1, [pin(2), (820, 480), (820, 130), (1900, 130)], BLUE, (1250, 130))
    p.conn(2, [pin(1), (900, 400), (900, 230), (1900, 230)], YELLOW, (1250, 230), "below")
    p.conn(3, [pin(14), (1900, 400)], BLUE, (1650, 400))
    p.conn(4, [pin(13), (1900, 480)], YELLOW, (1650, 480), "below")
    p.finish_conns()
    for pn in (1, 2, 13, 14):
        x, y = pin(pn)
        p.pad(x + (-70 if pn <= 7 else 70), y)
    p.text((60, 700), "Yellow dot beside a pin: the empty hole next to it.", 32, fill=GREY)
    p.text((60, 742), "The wire goes in that hole, on top. A short", 32, fill=GREY)
    p.text((60, 784), "link underneath joins the hole to the pin.", 32, fill=GREY)
    return p.save("v2_job6_conn.png")


def conn_job7():
    p = Pic(2400, 640)
    p.box(160, 40, 760, 600, "GY-521 tilt sensor", "", C_GRN)
    p.box(1560, 40, 2320, 600, "Heltec", "", C_BLUE)
    rows = [(1, 210, "VCC", "3V3 (the second one)", ORANGE), (2, 310, "GND", "GND (top of the other row)", BLACK),
            (3, 410, "SDA", "17", BLUE), (4, 510, "SCL", "18", YELLOW)]
    for n, y, a, b, col in rows:
        p.lab(760, y, a, "r"); p.lab(1560, y, b, "l")
        p.conn(n, [(760, y), (1560, y)], col, (1160, y))
    p.finish_conns()
    return p.save("v2_job7_conn.png")


# ====================================================================== the board, top and underneath
PT, M0 = 72, 48
BSZ = 2 * M0 + 16 * PT
L, R, TOP = 7, 10, 6                                  # socket pins: 1-7 down column 7, 14-8 down column 10, from row 6


def pinhole(n):
    return (L, TOP + n - 1) if n <= 7 else (R, TOP + 14 - n)


POTS = [(4, 10, "P1"), (4, 14, "P2"), (13, 13, "P3"), (13, 9, "P4")]   # column, middle-leg row
RAILS = [([(3.65, 1), (12.35, 1)], RED), ([(2, 12.3), (2, 3), (15, 3), (15, 11.3)], ORANGE),
         ([(2.65, 16), (13.35, 16)], BLACK)]
GHOST = (45, 38, 28)
LANDS = {(6, 6), (6, 7), (6, 8), (6, 9), (6, 11), (11, 6), (11, 7), (11, 10), (11, 12)}   # the hole beside a pin

# links underneath, job by job (index 0 = job 1): (number, holes, colour, badge hole)
LINKS = {
    3: [(1, [(9, 4), (9, 16)], BLACK, (9, 14.5)), (2, [(10, 8), (9, 8)], BLACK, (11, 8)),
        (4, [(7, 8), (6, 8)], RED, (5.1, 8))],
    4: [(1, [(4, 9), (4, 4), (9, 4)], BLACK, (6.5, 4)), (2, [(13, 8), (10, 8)], BLACK, (12, 8)),
        (3, [(4, 15), (4, 16)], BLACK, (3.1, 15.5)), (4, [(13, 14), (13, 16)], BLACK, (13.9, 15)),
        (5, [(4, 11), (4, 13)], ORANGE, None), (5, [(4, 12), (2, 12)], ORANGE, (3, 12)),
        (6, [(13, 10), (13, 12)], ORANGE, None), (6, [(13, 11), (15, 11)], ORANGE, (14, 11)),
        (7, [(4, 10), (7, 10)], GREEN, (5.5, 10)), (8, [(4, 14), (5, 14), (5, 12), (7, 12)], GREEN, (5, 13)),
        (9, [(13, 13), (12, 13), (12, 11), (10, 11)], GREEN, (12, 12)), (10, [(13, 9), (10, 9)], GREEN, (11, 9))],
    5: [(1, [(7, 9), (6, 9)], PURPLE, (5, 9)), (2, [(7, 11), (6, 11)], PURPLE, (5, 11)),
        (3, [(10, 12), (11, 12)], PURPLE, (11, 12.9)), (4, [(10, 10), (11, 10)], PURPLE, (12, 10))],
    6: [(1, [(7, 7), (6, 7)], BLUE, (5, 7)), (2, [(7, 6), (6, 6)], YELLOW, (5, 6)),
        (3, [(10, 6), (11, 6)], BLUE, (12, 6)), (4, [(10, 7), (11, 7)], YELLOW, (12, 7))],
}
# wires on top, job by job: (number, points in hole units, colour, label, label side, badge hole or None, width)
TOPW = {
    1: [(3, [(7, 1), (7, -2.4)], RED, "from button +", "rm", None, 14),
        (2, [(8, 1), (8, -2.4)], RED, "from button NO", "lm", None, 14),
        (6, [(12.35, 1), (17.8, 1)], RED, "Heltec lead, red", "lm", None, 14),
        (7, [(15, 4), (17.8, 4)], ORANGE, "Heltec 3V3", "lm", None, 14),
        (8, [(13.35, 16), (17.8, 16)], BLACK, "Heltec GND", "lm", None, 14),
        (5, [(3, 16), (3, 17.65)], BLACK, "battery black (−)", "rm", None, 14),
        (4, [(4, 16), (4, 17.65)], BLACK, "button −", "lm", None, 14),
        (9, [(12, 16), (12, 17.65)], BLACK, "Heltec lead, black", "lm", None, 14)],
    2: [(1, [(8, 16), (8, 17.65)], BLACK, "from the four S lugs", "lm", None, 14),
        (2, [(2, 12.3), (2, 17.65)], ORANGE, "from the four R lugs", "rm", None, 14)],
    3: [(5, [(6, 8), (5.1, 8), (5.1, 1)], RED, None, None, (5.1, 4.5), 14)],
    5: [(1, [(6, 9), (5.6, 9), (5.6, 17.1), (3.2, 17.1), (3.2, 17.65)], PURPLE, "jack 1", "rm", None, 12),
        (2, [(6, 11), (6, 17.65)], PURPLE, "jack 2", "lm", None, 12),
        (3, [(11, 12), (11, 17.65)], PURPLE, "jack 3", "rm", None, 12),
        (4, [(11, 10), (11.4, 10), (11.4, 17.1), (13.8, 17.1), (13.8, 17.65)], PURPLE, "jack 4", "lm", None, 12)],
    6: [(1, [(6, 7), (5.7, 7), (5.7, 4.4), (17.2, 4.4), (17.2, 2.6), (18, 2.6)], BLUE, "Heltec 6", "lm", None, 10),
        (2, [(6, 6), (6, 4.75), (17.6, 4.75), (17.6, 3.5), (18, 3.5)], YELLOW, "Heltec 45", "lm", None, 10),
        (3, [(11, 6), (11, 5.1), (17.6, 5.1), (17.6, 6.0), (18, 6.0)], BLUE, "Heltec 3", "lm", None, 10),
        (4, [(11, 7), (11.6, 7), (11.6, 5.45), (17.2, 5.45), (17.2, 7.0), (18, 7.0)], YELLOW, "Heltec 4", "lm", None, 10)],
}


class Board(Pic):
    def __init__(self, under=False):
        super().__init__(2080, 1700)
        self.under, self.bx, self.by = under, 330, 200
        self.late = []
        d = self.d
        d.rounded_rectangle([self.bx, self.by, self.bx + BSZ, self.by + BSZ], radius=12, fill=BOARD,
                            outline=(150, 120, 70), width=5)
        k, rr = 3 / 2.54 * PT, 3.5 / 2.54 * PT
        for (x, y) in ((self.bx + k, self.by + k), (self.bx + BSZ - k, self.by + k), (self.bx + k, self.by + BSZ - k),
                       (self.bx + BSZ - k, self.by + BSZ - k)):
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(200, 192, 174), outline=(140, 130, 110), width=3)
            d.ellipse([x - 28, y - 28, x + 28, y + 28], fill="white", outline=(60, 60, 60), width=4)
        for c in range(17):
            for r in range(17):
                x, y = self.q(c, r)
                d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(170, 140, 90))

    def X(self, c): return self.bx + M0 + PT * ((16 - c) if self.under else c)
    def Y(self, r): return self.by + M0 + PT * r
    def q(self, c, r): return (self.X(c), self.Y(r))

    def on_board(self, cr, s, n, b=False, fill=INK, anchor="mm"):
        xy = self.q(*cr)
        x0, y0, x1, y1 = self.d.textbbox(xy, s, font=F(n, b), anchor=anchor)
        self.d.rectangle([x0 - 8, y0 - 5, x1 + 8, y1 + 5], fill=BOARD)
        self.text(xy, s, n, b, fill, anchor)

    def dashed(self, c0, r0, c1, r1, col, w=7, n=20, pad=(0, 0)):
        """Dashed rectangle round holes (c0, r0)-(c1, r1), grown by pad pixels."""
        xa, xb = sorted((self.X(c0), self.X(c1)))
        x0, y0, x1, y1 = xa - pad[0], self.Y(r0) - pad[1], xb + pad[0], self.Y(r1) + pad[1]
        for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            ln = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
            k = max(1, int(ln // n))
            for i in range(0, k, 2):
                t0, t1 = i / k, min(1, (i + 1) / k)
                self.d.line([(a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0),
                             (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)], fill=col, width=w)

    # ---- rails
    def rails(self, labels="short"):
        for pts, col in RAILS:
            if self.under:
                for a, b in zip(pts, pts[1:]):
                    self.d.line([self.q(*a), self.q(*b)], fill=faint(col, 0.6), width=20)
            else:
                self.wire([self.q(*a) for a in pts], col, 18)
        if self.under:
            return
        if labels == "long":
            self.on_board((8, 1.5), "BAT+ rail: row 2, holes 5 to 13", 36, True, RED)
            self.on_board((8.5, 3.5), "3V3 rail: one wire bent into a U, along row 4", 36, True, (190, 100, 0))
            self.on_board((1.7, 12.5), "to row 13", 28, True, (190, 100, 0), "rm")
            self.on_board((15.28, 11.5), "to row 12", 26, True, (190, 100, 0), "lm")
            self.on_board((9.6, 15.5), "GND rail: row 17, holes 4 to 14", 36, True, INK)
        elif labels == "short":
            self.on_board((10, 0.45), "BAT+ rail", 32, True, RED)
            self.on_board((9.5, 2.5), "3V3 rail", 32, True, (190, 100, 0))
            self.on_board((9.6, 15.5), "GND rail", 32, True, INK)

    # ---- parts
    def socket(self, state):
        d = self.d
        if state == "ghost":
            self.dashed(7, 6, 10, 12, GHOST, pad=(36, 50))
            self.on_board((8.5, 8.5), "chip socket", 30, fill=GHOST)
            self.on_board((8.5, 9.5), "(job 3)", 30, fill=GHOST)
            return
        if self.under:
            self.dashed(7, 6, 10, 12, (120, 105, 80), w=4, n=16, pad=(36, 50))
        else:
            x0, x1 = self.X(7) - 36, self.X(10) + 36
            y0, y1 = self.Y(6) - 50, self.Y(12) + 50
            d.rounded_rectangle([x0, y0, x1, y1], radius=8, fill=(150, 150, 156), outline=(30, 30, 30),
                                width=8 if state == "new" else 4)
            d.rectangle([x0 + 62, y0 + 20, x1 - 62, y1 - 20], fill=(105, 105, 112))
            cx = (x0 + x1) / 2
            d.pieslice([cx - 24, y0 - 24, cx + 24, y0 + 24], 0, 180, fill=(60, 60, 64))
            self.text((cx, (y0 + y1) / 2 - 20), "chip", 30, True, fill="white", anchor="mm")
            self.text((cx, (y0 + y1) / 2 + 20), "socket", 30, True, fill="white", anchor="mm")
        for n in range(1, 15):
            c, r = pinhole(n)
            x, y = self.q(c, r)
            self.pad(x, y, 12)
            inner = 1 if (n <= 7) != self.under else -1          # toward the middle of the socket
            if self.under:
                self.late.append(("pin", (x + 32 * inner, y - 24), str(n)))
            else:
                self.text((x + 22 * inner, y), str(n), 24, True, fill=INK, anchor="lm" if inner > 0 else "rm")

    def pots(self, state):
        d = self.d
        for (c, m, name) in POTS:
            if state == "ghost":
                self.dashed(c, m, c, m, GHOST, pad=(62, 126))
                self.on_board((c, m - 0.5), "pot", 30, fill=GHOST)
                self.on_board((c, m + 0.5), "(job 4)", 26, fill=GHOST)
                continue
            x, y = self.q(c, m)
            if self.under:
                self.dashed(c, m, c, m, (120, 105, 80), w=4, n=16, pad=(62, 126))
                self.late.append(("pot", self.q(c + (-1.3 if c < 8 else 1.3), m), name))
            else:
                d.rounded_rectangle([x - 62, y - 126, x + 62, y + 126], radius=8, fill=(110, 140, 205),
                                    outline=(20, 40, 110), width=8 if state == "new" else 4)
                d.ellipse([x - 20, y - 118, x + 20, y - 78], fill=(215, 175, 70), outline=(120, 90, 20), width=3)
                d.line([(x - 12, y - 98), (x + 12, y - 98)], fill=(120, 90, 20), width=4)
                self.text((x + 30, y + 100), name, 32, True, fill="white", anchor="mm")
            for k in (-1, 0, 1):
                self.pad(*self.q(c, m + k), 12)

    # ---- wires
    def link(self, holes, col, dim=False):
        """A bare link underneath, hole to hole."""
        pts = [self.q(*a) for a in holes]
        if dim:
            self.wire(pts, faint(col, 0.55), 10, edge=faint(EDGE, 0.55))
        else:
            self.wire(pts, col, 16)
            self.late.append(("ends", pts[0], pts[-1]))

    def cap(self, dim=False):
        (xa, y), (xb, _) = self.q(*pinhole(3)), self.q(*pinhole(12))
        g, o = ((120, 120, 120), (235, 160, 40)) if not dim else (faint((120, 120, 120), 0.5), faint((235, 160, 40), 0.5))
        self.d.line([(xa, y + 20), (xb, y + 20)], fill=g, width=6)
        self.d.line([(xa, y), (xa, y + 20)], fill=g, width=6)
        self.d.line([(xb, y), (xb, y + 20)], fill=g, width=6)
        cx = self.X(8.25)
        self.d.ellipse([cx - 30, y - 4, cx + 30, y + 44], fill=o, outline=faint((120, 80, 0), 0.5) if dim else (120, 80, 0), width=3)
        if not dim:
            self.late.append(("badge", (cx, y - 50), 3))

    def topwire(self, n, pts, col, label, side, badge, w, dim=False, plain=False):
        if plain:                                            # the finished board: cut off just past the edge
            cut = []
            for a in pts:
                if -1 <= a[0] <= 17 and -1 <= a[1] <= 17:
                    cut.append(a)
                else:
                    cut.append((min(max(a[0], -1), 17), min(max(a[1], -1), 17)))
                    break
            pts = cut
        px = [self.q(*a) for a in pts]
        if dim:
            # only the part on the board, drawn faint
            inside = []
            for a in pts:
                if -0.67 <= a[0] <= 16.67 and -0.67 <= a[1] <= 16.67:
                    inside.append(a)
                else:
                    if len(inside) > 1:
                        inside.append((min(max(a[0], -0.67), 16.67), min(max(a[1], -0.67), 16.67)))
                    break
            if len(inside) > 1:
                self.wire([self.q(*a) for a in inside], faint(col, 0.55), 8, edge=faint(EDGE, 0.55))
            return
        self.wire(px, col, w)
        if tuple(pts[0]) in LANDS:
            self.late.append(("pad", px[0]))
        else:
            self.late.append(("dot", px[0], col))
        if plain:
            return
        if badge:
            if abs(pts[-1][1] - 1) < 0.01:
                self.late.append(("dot", px[-1], col))
            self.late.append(("badge", self.q(*badge), n))
            return
        (xa, ya), (xb, yb) = px[-2], px[-1]
        if xa == xb:                                         # ends going up or down
            by = yb + (32 if yb > ya else -32)
            self.late.append(("badge", (xb, by), n))
            self.late.append(("label", (xb + (46 if side == "lm" else -46), by), label, side))
        else:
            self.late.append(("badge", (xb + 32, yb), n))
            self.late.append(("label", (xb + 76, yb), label, "lm"))

    def finish(self, name, notes):
        d = self.d
        for i in range(17):                                  # hole numbers, on top of everything
            for xy in ((self.X(i), self.by - 34), (self.bx - 38, self.Y(i))):
                d.ellipse([xy[0] - 23, xy[1] - 23, xy[0] + 23, xy[1] + 23], fill="white")
                self.text(xy, str(i + 1), 30, True, fill=(90, 90, 90), anchor="mm")
        for it in self.late:
            if it[0] == "ends":
                self.pad(*it[1], 12); self.pad(*it[2], 12)
        for it in self.late:
            if it[0] == "pad":
                self.pad(*it[1], 13)
            elif it[0] == "dot":
                self.dot(*it[1], it[2])
            elif it[0] == "pin":
                x0, y0, x1, y1 = d.textbbox(it[1], it[2], font=F(24, True), anchor="mm")
                d.rectangle([x0 - 3, y0 - 2, x1 + 3, y1 + 2], fill=BOARD)
                self.text(it[1], it[2], 24, True, fill=(60, 50, 30), anchor="mm")
            elif it[0] == "pot":
                x0, y0, x1, y1 = d.textbbox(it[1], it[2], font=F(30, True), anchor="mm")
                d.rectangle([x0 - 4, y0 - 3, x1 + 4, y1 + 3], fill=BOARD)
                self.text(it[1], it[2], 30, True, fill=(20, 40, 110), anchor="mm")
        for it in self.late:
            if it[0] == "badge":
                self.badge(it[1][0], it[1][1], it[2], r=30, size=38)
            elif it[0] == "label":
                self.text(it[1], it[2], 36, True, anchor=it[3])
        # crop to what is drawn (same scale in every picture), then the notes underneath
        from PIL import ImageChops
        x0, y0, x1, y1 = ImageChops.difference(self.im, Image.new("RGB", self.im.size, "white")).getbbox()
        x0, y0, x1 = max(0, min(x0, 240) - 30), max(0, y0 - 20), min(self.im.size[0], max(x1, 1620) + 30)
        out = Image.new("RGB", (max(x1 - x0, 1560), y1 - y0 + 40 + 44 * len(notes)), "white")
        out.paste(self.im.crop((x0, y0, x1, y1 + 20)), (0, 0))
        self.im, self.d = out, ImageDraw.Draw(out)
        for i, s in enumerate(notes):
            self.text((30, y1 - y0 + 50 + 44 * i), s, 28, fill=GREY)
        return self.save(name)


N_TOP = "The numbers count holes: across from the left, rows from the top."
N_POST = "Grey circles: the box's posts sit under the corners, keep those holes free."
N_UNDER = "Underneath, as you see it with the board flipped over left to right: hole 1 across is now on the RIGHT."
N_UNDER2 = "Pale stripes: the rails, on the other side. Small numbers: the socket's pins."


def parts_state(job, part):
    """ghost before its job, new in its job, old after. part: 3 = socket, 4 = pots."""
    return "ghost" if job < part else "new" if job == part else "old"


def top_picture(job, final=False):
    b = Board()
    b.rails("long" if job == 1 else "short")
    for j in range(1, job + 1):
        if j == job and not final:
            continue
        for w in TOPW.get(j, []):
            if final:
                b.topwire(*w, plain=True)
            else:                                            # earlier wires: only the part on the board, faint
                b.topwire(*w, dim=True)
    b.socket("old" if final else parts_state(job, 3))
    b.pots("old" if final else parts_state(job, 4))
    if final:
        return b.finish("v2_all_top.png", ["The finished board, top. Wires that leave the board are cut short here.", N_POST])
    for w in TOPW.get(job, []):
        b.topwire(*w)
    notes = [N_TOP + ("  Dashed outlines: parts you add in later jobs." if job < 4 else ""), N_POST]
    return b.finish(f"v2_job{job}_top.png", notes)


def under_picture(job, final=False):
    b = Board(under=True)
    b.rails()
    b.socket("old")
    if job >= 4:
        b.pots("old")
    for j in range(3, job + 1):
        dim = j < job and not final
        if j == 3:
            b.cap(dim or final)
        for n, holes, col, badge in LINKS[j]:
            b.link(holes, col, dim)
            if badge and j == job and not final:
                b.late.append(("badge", b.q(*badge), n))
    if final:
        b.cap(False)
        b.late = [it for it in b.late if it[0] != "badge"]
        return b.finish("v2_all_under.png", ["The finished board, underneath (flipped left to right).", N_UNDER2])
    return b.finish(f"v2_job{job}_under.png", [N_UNDER, N_UNDER2])


def all_pictures():
    out = {"overview": conn_overview(), "pods": conn_pods()}
    for j, fn in enumerate((conn_job1, conn_job2, conn_job3, conn_job4, conn_job5, conn_job6, conn_job7), 1):
        out[f"conn{j}"] = fn()
    for j in range(1, 7):
        out[f"top{j}"] = top_picture(j)
    for j in range(3, 7):
        out[f"under{j}"] = under_picture(j)
    out["all_top"] = top_picture(6, final=True)
    out["all_under"] = under_picture(6, final=True)
    return out


if __name__ == "__main__":
    for k, v in all_pictures().items():
        print(k, v.name)
