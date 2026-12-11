"""Pictures for the SNAPR bench box build guide, v2 style (Dec 10), like the target guide v2:
  conn  : what connects to what (boxes, straight coloured wires, numbered)
  top   : the small board (10 x 15 holes), large, holes numbered, only this job's wires bright
  under : the copper side, drawn mirrored (as you see it with the board flipped left to right)
Same wiring and hole positions as bench_box_pictures.py (crack UP: mic on pin 4, pot on pin 5, output pin 2 ->
Heltec 4). Hole (c, r): c across from the left (Heltec side), r from the back of the box, both from 0.
Writes img/v2bb_*.png. Used by make_bench_box_doc_v2.py.  Needs pillow.  Run: python bench_box_pictures_v2.py"""
from PIL import Image, ImageDraw, ImageChops
from remote_pictures_v2 import (Pic, chip, F, faint, RED, ORANGE, BLACK, BLUE, GREEN, PURPLE, INK, GREY, EDGE,
                                BOARD, C_BLUE, C_GRN, C_TAN, C_PUR)

NC, NR, PT, M0 = 10, 15, 100, 50
BW, BH = 2 * M0 + PT * (NC - 1), 2 * M0 + PT * (NR - 1)
GHOST = (45, 38, 28)


def pin(n):
    return (4, 4 + n) if n <= 7 else (7, 19 - n)          # 1-7 down hole 5 from row 6, 14-8 down hole 8


POT_C, POT_M = 1, 9                                       # legs in hole 2, rows 9 to 11
RAILS = [([(1.65, 1), (6.35, 1)], RED), ([(-0.35, 3), (9.35, 3)], ORANGE), ([(1.65, 14), (7.35, 14)], BLACK)]
LANDS = {(3, 6), (3, 7), (3, 8)}                          # the hole beside pins 2, 3 and 4
POSTS = [(0.68, 0.68), (8.32, 0.68), (0.68, 13.32), (8.32, 13.32)]   # 3 mm in from each corner, 3.5 mm round

# bare links underneath: job -> (number, holes, colour, badge hole)
LINKS = {
    1: [(1, [(4, 7), (3, 7)], RED, (2.35, 7)), (3, [(7, 7), (7, 14)], BLACK, (7, 12.9)),
        (4, [(4, 10), (4, 11), (7, 11)], BLACK, (5.5, 11))],
    2: [(1, [(1, 8), (1, 3)], ORANGE, (1, 5.5)), (2, [(1, 9), (4, 9)], GREEN, (2.5, 9)),
        (3, [(1, 10), (4, 10)], BLACK, (2.5, 10))],
    3: [(1, [(4, 8), (3, 8)], PURPLE, (2.35, 8))],
    5: [(1, [(4, 6), (3, 6)], BLUE, (2.35, 6))],
}
# wires on top: job -> (number, points, colour, label or None, label side, badge hole or None)
TOPW = {
    1: [(2, [(3, 7), (2.5, 7), (2.5, 1)], RED, None, None, (2.5, 5))],
    3: [(2, [(3, 8), (3, 15.7)], PURPLE, "from mic OUT", "rm", None),
        (3, [(6, 14), (6, 15.7)], BLACK, "from mic GND", "lm", None),
        (4, [(9, 3), (10.7, 3)], ORANGE, "from mic VCC", "lm", None)],
    4: [(2, [(4, 1), (4, -1.3), (-1.6, -1.3)], RED, "from button NO", "rm", None),
        (6, [(6, 1), (6, -2.0), (-1.6, -2.0)], RED, "Heltec battery lead, red", "rm", None),
        (7, [(0, 3), (-1.6, 3)], ORANGE, "Heltec 3V3", "rm", None),
        (4, [(2, 14), (2, 15.3), (-1.6, 15.3)], BLACK, "from button −", "rm", None),
        (5, [(4, 14), (4, 16.0), (-1.6, 16.0)], BLACK, "LiPo black (−)", "rm", None),
        (9, [(5, 14), (5, 16.7), (-1.6, 16.7)], BLACK, "Heltec battery lead, black", "rm", None),
        (8, [(7, 14), (7, 17.4), (-1.6, 17.4)], BLACK, "Heltec GND", "rm", None)],
    5: [(2, [(3, 6), (-1.6, 6)], BLUE, "to Heltec 4", "rm", None)],
}


def clip(pts, lo, hi_c, hi_r, stop_short):
    """The part of a wire inside the box lo..hi (hole units); the first point outside is pulled onto the edge."""
    out = []
    for a in pts:
        if lo <= a[0] <= hi_c and lo <= a[1] <= hi_r:
            out.append(a)
        else:
            if len(out) or not stop_short:
                out.append((min(max(a[0], lo), hi_c), min(max(a[1], lo), hi_r)))
            break
    return out


class BoxBoard(Pic):
    def __init__(self, under=False):
        super().__init__(2400, 2400)
        self.under, self.bx, self.by = under, 760, 330
        self.late = []
        d = self.d
        d.rounded_rectangle([self.bx, self.by, self.bx + BW, self.by + BH], radius=12, fill=BOARD,
                            outline=(150, 120, 70), width=5)
        rr = 3.5 / 2.54 * PT
        for c, r in POSTS:
            x, y = self.q(c, r)
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(200, 192, 174), outline=(140, 130, 110), width=3)
            d.ellipse([x - 36, y - 36, x + 36, y + 36], fill="white", outline=(60, 60, 60), width=4)
        for c in range(NC):
            for r in range(NR):
                x, y = self.q(c, r)
                d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=(170, 140, 90))

    def X(self, c): return self.bx + M0 + PT * ((NC - 1 - c) if self.under else c)
    def Y(self, r): return self.by + M0 + PT * r
    def q(self, c, r): return (self.X(c), self.Y(r))

    def on_board(self, cr, s, n, b=False, fill=INK, anchor="mm"):
        xy = self.q(*cr)
        x0, y0, x1, y1 = self.d.textbbox(xy, s, font=F(n, b), anchor=anchor)
        self.d.rectangle([x0 - 8, y0 - 5, x1 + 8, y1 + 5], fill=BOARD)
        self.text(xy, s, n, b, fill, anchor)

    def dashed(self, x0, y0, x1, y1, col, w=7, n=20):
        for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            ln = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
            k = max(1, int(ln // n))
            for i in range(0, k, 2):
                t0, t1 = i / k, min(1, (i + 1) / k)
                self.d.line([(a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0),
                             (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)], fill=col, width=w)

    def box_round(self, c0, r0, c1, r1, padx, pady):
        xa, xb = sorted((self.X(c0), self.X(c1)))
        return xa - padx, self.Y(r0) - pady, xb + padx, self.Y(r1) + pady

    # ---- rails
    def rails(self, labels="short"):
        for pts, col in RAILS:
            if self.under:
                self.d.line([self.q(*a) for a in pts], fill=faint(col, 0.6), width=20)
            else:
                self.wire([self.q(*a) for a in pts], col, 18)
        if self.under:
            return
        if labels == "long":
            self.text((self.X(4), self.Y(-1.55)), "BAT+ rail: row 2, holes 3 to 7", 34, True, fill=RED, anchor="mm")
            self.on_board((6, 2.45), "3V3 rail: all of row 4", 32, True, (190, 100, 0))
            self.text((self.X(4.5), self.Y(15.25)), "GND rail: row 15, holes 3 to 8", 34, True, anchor="mm")
        else:
            self.on_board((4.6, 1.55), "BAT+ rail", 30, True, RED)
            self.on_board((6.3, 2.45), "3V3 rail", 30, True, (190, 100, 0))
            self.on_board((4.6, 13.45), "GND rail", 30, True, INK)

    # ---- parts
    def socket(self, state):
        x0, y0, x1, y1 = self.box_round(4, 5, 7, 11, 50, 70)
        if self.under:
            self.dashed(x0, y0, x1, y1, (120, 105, 80), w=4, n=16)
        else:
            self.d.rounded_rectangle([x0, y0, x1, y1], radius=8, fill=(150, 150, 156), outline=(30, 30, 30),
                                     width=8 if state == "new" else 4)
            self.d.rectangle([x0 + 86, y0 + 28, x1 - 86, y1 - 28], fill=(105, 105, 112))
            cx = (x0 + x1) / 2
            self.d.pieslice([cx - 30, y0 - 30, cx + 30, y0 + 30], 0, 180, fill=(60, 60, 64))
            self.text((cx, (y0 + y1) / 2 - 24), "chip", 34, True, fill="white", anchor="mm")
            self.text((cx, (y0 + y1) / 2 + 24), "socket", 34, True, fill="white", anchor="mm")
        for n in range(1, 15):
            x, y = self.q(*pin(n))
            self.pad(x, y, 14)
            inner = 1 if (n <= 7) != self.under else -1
            if self.under:
                self.late.append(("pin", (x + 34 * inner, y - 30), str(n)))
            else:
                self.text((x + 26 * inner, y), str(n), 28, True, fill=INK, anchor="lm" if inner > 0 else "rm")

    def pot(self, state):
        x0, y0, x1, y1 = self.box_round(POT_C, POT_M, POT_C, POT_M, 95, 190)
        if state == "ghost":
            self.dashed(x0, y0, x1, y1, GHOST)
            self.on_board((POT_C, POT_M - 0.5), "pot", 30, fill=GHOST)
            self.on_board((POT_C, POT_M + 0.5), "(job 2)", 26, fill=GHOST)
            return
        if self.under:
            self.dashed(x0, y0, x1, y1, (120, 105, 80), w=4, n=16)
            self.late.append(("potlab", (self.X(POT_C), y1 + 34), "pot"))
        else:
            x = self.X(POT_C)
            self.d.rounded_rectangle([x0, y0, x1, y1], radius=8, fill=(110, 140, 205), outline=(20, 40, 110),
                                     width=8 if state == "new" else 4)
            self.d.ellipse([x - 26, y0 + 10, x + 26, y0 + 62], fill=(215, 175, 70), outline=(120, 90, 20), width=3)
            self.d.line([(x - 16, y0 + 36), (x + 16, y0 + 36)], fill=(120, 90, 20), width=5)
            self.text((x, y1 - 34), "pot", 32, True, fill="white", anchor="mm")
        for k in (-1, 0, 1):
            self.pad(*self.q(POT_C, POT_M + k), 14)

    # ---- wires
    def link(self, holes, col, dim=False):
        pts = [self.q(*a) for a in holes]
        if dim:
            self.wire(pts, faint(col, 0.55), 12, edge=faint(EDGE, 0.55))
        else:
            self.wire(pts, col, 20)
            self.late.append(("ends", pts[0], pts[-1]))

    def cap(self, dim=False, badge=False):
        (xa, y), (xb, _) = self.q(*pin(3)), self.q(*pin(12))
        g, o = ((120, 120, 120), (235, 160, 40)) if not dim else (faint((120, 120, 120), 0.5), faint((235, 160, 40), 0.5))
        for seg in (((xa, y + 24), (xb, y + 24)), ((xa, y), (xa, y + 24)), ((xb, y), (xb, y + 24))):
            self.d.line(seg, fill=g, width=7)
        cx = (xa + xb) / 2
        self.d.ellipse([cx - 40, y - 2, cx + 40, y + 52], fill=o, outline=faint((120, 80, 0), 0.5) if dim else (120, 80, 0), width=3)
        if badge:
            self.late.append(("badge", (cx, y - 52), 5))

    def topwire(self, n, pts, col, label, side, badge, dim=False, plain=False):
        if dim:
            inside = clip(pts, -0.5, NC - 0.5, NR - 0.5, True)
            if len(inside) > 1:
                self.wire([self.q(*a) for a in inside], faint(col, 0.55), 10, edge=faint(EDGE, 0.55))
            return
        if plain:
            pts = clip(pts, -1.0, NC, NR, False)
        px = [self.q(*a) for a in pts]
        self.wire(px, col, 16)
        self.late.append(("pad", px[0]) if tuple(pts[0]) in LANDS else ("dot", px[0], col))
        if plain:
            return
        if badge:
            self.late.append(("dot", px[-1], col))
            self.late.append(("badge", self.q(*badge), n))
            return
        (xa, ya), (xb, yb) = px[-2], px[-1]
        if xa == xb:                                       # ends going down (or up)
            by = yb + (34 if yb > ya else -34)
            self.late.append(("badge", (xb, by), n))
            self.late.append(("label", (xb + (48 if side == "lm" else -48), by), label, side))
        elif xb < xa:                                      # ends going left
            self.late.append(("badge", (xb - 34, yb), n))
            self.late.append(("label", (xb - 78, yb), label, "rm"))
        else:
            self.late.append(("badge", (xb + 34, yb), n))
            self.late.append(("label", (xb + 78, yb), label, "lm"))

    def finish(self, name, notes):
        d = self.d
        for i in range(NC):                                # hole numbers last, on white discs
            xy = (self.X(i), self.by - 40)
            d.ellipse([xy[0] - 24, xy[1] - 24, xy[0] + 24, xy[1] + 24], fill="white")
            self.text(xy, str(i + 1), 32, True, fill=(90, 90, 90), anchor="mm")
        for i in range(NR):
            xy = (self.bx + BW + 46, self.Y(i))
            d.ellipse([xy[0] - 24, xy[1] - 24, xy[0] + 24, xy[1] + 24], fill="white")
            self.text(xy, str(i + 1), 32, True, fill=(90, 90, 90), anchor="mm")
        for it in self.late:
            if it[0] == "ends":
                self.pad(*it[1], 14); self.pad(*it[2], 14)
        for it in self.late:
            if it[0] == "pad":
                self.pad(*it[1], 15)
            elif it[0] == "dot":
                self.dot(*it[1], it[2])
            elif it[0] in ("pin", "potlab"):
                n, fill = (26, (60, 50, 30)) if it[0] == "pin" else (32, (20, 40, 110))
                x0, y0, x1, y1 = d.textbbox(it[1], it[2], font=F(n, True), anchor="mm")
                d.rectangle([x0 - 4, y0 - 3, x1 + 4, y1 + 3], fill=BOARD)
                self.text(it[1], it[2], n, True, fill=fill, anchor="mm")
        for it in self.late:
            if it[0] == "badge":
                self.badge(it[1][0], it[1][1], it[2], r=30, size=38)
            elif it[0] == "label":
                self.text(it[1], it[2], 36, True, anchor=it[3])
        x0, y0, x1, y1 = ImageChops.difference(self.im, Image.new("RGB", self.im.size, "white")).getbbox()
        x0, y0, x1 = max(0, x0 - 20), max(0, y0 - 20), min(self.im.size[0], x1 + 20)
        w = max(x1 - x0, 1500)
        out = Image.new("RGB", (w, y1 - y0 + 50 + 44 * len(notes)), "white")
        out.paste(self.im.crop((x0, y0, x1, y1 + 20)), (0, 0))
        self.im, self.d = out, ImageDraw.Draw(out)
        for i, s in enumerate(notes):
            self.text((20, y1 - y0 + 60 + 44 * i), s, 28, fill=GREY)
        return self.save(name)


N_TOP = "The numbers count holes: across from the left (the Heltec side), rows from the back of the box."
N_POST = "Grey circles: the box's posts sit under the corners, keep those holes free."
N_UNDER = "Underneath, with the board flipped over left to right: hole 1 across is now on the RIGHT."
N_UNDER2 = "Pale stripes: the rails, on the other side. Small numbers: the socket's pins."


def top_picture(job, final=False):
    b = BoxBoard()
    b.rails("long" if job == 1 and not final else "short")
    for j in range(1, 6):
        if final:
            for w in TOPW.get(j, []):
                b.topwire(*w, plain=True)
        elif j < job:
            for w in TOPW.get(j, []):
                b.topwire(*w, dim=True)
    b.socket("new" if job == 1 and not final else "old")
    b.pot("old" if final else "ghost" if job < 2 else "new" if job == 2 else "old")
    if final:
        return b.finish("v2bb_all_top.png", ["The finished board, top. Wires that leave the board are cut short here.", N_POST])
    for w in TOPW.get(job, []):
        b.topwire(*w)
    return b.finish(f"v2bb_job{job}_top.png", [N_TOP + ("  Dashed outline: the pot, in job 2." if job == 1 else ""), N_POST])


def under_picture(job, final=False):
    b = BoxBoard(under=True)
    b.rails()
    b.socket("old")
    if job >= 2 or final:
        b.pot("old")
    for j in (1, 2, 3, 5):
        if j > job:
            break
        dim = j < job and not final
        if j == 1:
            b.cap(dim, badge=(job == 1 and not final))
        for n, holes, col, badge in LINKS[j]:
            b.link(holes, col, dim)
            if badge and j == job and not final:
                b.late.append(("badge", b.q(*badge), n))
    if final:
        return b.finish("v2bb_all_under.png", ["The finished board, underneath (flipped left to right).", N_UNDER2])
    return b.finish(f"v2bb_job{job}_under.png", [N_UNDER, N_UNDER2])


# ====================================================================== what connects to what
def conn_overview():
    p = Pic(2400, 920)

    def arrow(a, b, label=None):
        p.d.line([a, b], fill=(90, 90, 90), width=12)
        dx, dy = (1 if b[0] > a[0] else -1 if b[0] < a[0] else 0), (1 if b[1] > a[1] else -1 if b[1] < a[1] else 0)
        back = (b[0] - 34 * dx, b[1] - 34 * dy)
        p.d.polygon([b, (back[0] - 20 * dy, back[1] - 20 * dx), (back[0] + 20 * dy, back[1] + 20 * dx)], fill=(90, 90, 90))
        if label:
            p.text(((a[0] + b[0]) / 2, a[1] - 40), label, 30, fill=GREY, anchor="mm")

    p.box(40, 330, 400, 590, "Mic board", "job 3", C_PUR)
    p.box(560, 270, 1040, 650, "The board", "jobs 1 and 2", C_TAN)
    p.text((800, 470), "LM339 chip", 40, True, anchor="mm")
    p.text((800, 530), "trigger-level pot", 40, True, anchor="mm")
    p.box(1240, 270, 1720, 650, "Heltec", "jobs 4 and 5", C_BLUE)
    p.text((1480, 470), "radio, GPS", 40, True, anchor="mm")
    p.text((1480, 530), "and Bluetooth", 40, True, anchor="mm")
    p.box(1960, 330, 2360, 590, "Range Book", "on your phone", C_GRN)
    p.box(560, 30, 1040, 180, "LiPo + lit button", "job 4", C_GRN)
    p.box(1240, 760, 1720, 900, "Target box", "downrange", C_GRN)
    arrow((400, 460), (560, 460), "mic signal")
    arrow((1040, 460), (1240, 460), "shot heard")
    arrow((1720, 460), (1960, 460), "Bluetooth")
    arrow((800, 180), (800, 270))
    p.text((830, 225), "power", 30, fill=GREY)
    arrow((1480, 760), (1480, 650))
    p.text((1510, 705), "hits, by radio", 30, fill=GREY)
    return p.save("v2bb_overview.png")


def conn_job1():
    p = Pic(2400, 1120)
    pin_ = chip(p, 200, used=(3, 6, 7, 8, 9, 10, 11, 12))
    p.pill(160, 330, 540, 470, "BAT+ rail", RED, 50)
    p.conn(2, [(540, 400), (770, 400)], RED, (655, 400), text="red, on top")
    p.conn(1, [(770, 400), pin_(3)], RED, (885, 400), text="underneath")
    p.text((770, 462), "the empty hole", 28, fill=GREY, anchor="mm")
    p.text((770, 496), "beside pin 3", 28, fill=GREY, anchor="mm")
    p.d.line([(1090, 400), (1310, 400)], fill=(120, 120, 120), width=8)
    p.d.ellipse([1160, 366, 1240, 434], fill=(235, 160, 40), outline=(120, 80, 0), width=4)
    p.badge(1200, 318, 5)
    p.text((1200, 452), "100 nF capacitor, underneath", 24, fill=GREY, anchor="mm")
    S = 1560
    p.wire([pin_(12), (S, 400), (S, 800)], BLACK, 18)
    for n in (11, 10, 9, 8):
        p.wire([pin_(n), (S, pin_(n)[1])], BLACK, 18)
    p.pill(1800, 540, 2180, 660, "GND rail", BLACK, 48)
    p.wire([(S, 600), (1800, 600)], BLACK, 18)
    p.wire([pin_(6), (900, 700), (900, 990), (1480, 990), (1480, 800)], BLACK, 18)
    p.wire([pin_(7), (900, 800)], BLACK, 18)
    for n in (6, 7, 8, 9, 10, 11, 12):
        p.pad(*pin_(n))
    p.pad(1800, 600)
    for xy in ((S, 500), (S, 600), (S, 700), (S, 800), (900, 800), (1480, 800)):
        p.dot(*xy, BLACK)
    p.badge(1680, 600, 3)
    p.text((1680, 544), "black", 32, fill=GREY, anchor="mm")
    p.text((1600, 860), "one bare wire underneath,", 28, fill=GREY)
    p.text((1600, 896), "soldered to pins 12 to 8", 28, fill=GREY)
    p.badge(1190, 990, 4)
    p.text((1190, 1050), "bare wire underneath: pins 6 and 7, on to pin 8", 28, fill=GREY, anchor="mm")
    p.finish_conns()
    return p.save("v2bb_job1_conn.png")


def conn_job2():
    p = Pic(2400, 1010)
    pin_ = chip(p, 200, used=(5, 6))
    p.box(240, 250, 700, 800, "Pot", "sets the trigger level", C_BLUE)
    p.lab(700, 450, "back leg", "r"); p.lab(700, 600, "middle leg", "r"); p.lab(700, 700, "front leg", "r")
    p.pill(720, 40, 1000, 150, "3V3 rail", ORANGE, 44)
    p.conn(1, [(700, 450), (860, 450), (860, 150)], ORANGE, (860, 300), "left")
    p.conn(2, [(700, 600), pin_(5)], GREEN, (900, 600), "above")
    p.conn(3, [(700, 700), pin_(6)], BLACK, (900, 700), "below")
    p.finish_conns()
    p.text((1460, 700), "pin 6 is grounded (job 1)", 32, fill=GREY)
    p.text((300, 880), "All three wires are bare links underneath.", 32, fill=GREY)
    return p.save("v2bb_job2_conn.png")


def conn_job3():
    p = Pic(2400, 1040)
    pin_ = chip(p, 200, used=(4,))
    p.box(60, 200, 560, 760, "Mic board", "MAX4466", C_PUR)
    p.lab(560, 380, "VCC", "r"); p.lab(560, 500, "OUT", "r"); p.lab(560, 660, "GND", "r")
    p.pill(620, 40, 900, 150, "3V3 rail", ORANGE, 44)
    p.pill(430, 880, 810, 1000, "GND rail", BLACK, 50)
    p.conn(2, [(560, 500), (780, 500)], PURPLE, (670, 500), "above", text="purple, on top")
    p.conn(1, [(780, 500), pin_(4)], PURPLE, (890, 500), "below", text="underneath")
    p.text((780, 600), "the empty hole beside pin 4", 28, fill=GREY, anchor="mm")
    p.conn(3, [(560, 660), (620, 660), (620, 880)], BLACK, (620, 770), "right")
    p.conn(4, [(560, 380), (760, 380), (760, 150)], ORANGE, (760, 265), "right")
    p.finish_conns()
    return p.save("v2bb_job3_conn.png")


def conn_job4():
    p = Pic(2400, 1120)
    p.box(40, 160, 440, 540, "LiPo", "plug cut off", C_GRN)
    p.box(640, 160, 1030, 680, "Lit button", "go by the letters on its tabs", C_GRN)
    p.box(1240, 40, 1620, 1080, "The board", "three bare-wire rails", C_TAN)
    p.box(1860, 40, 2370, 1080, "Heltec", "names are printed on it", C_BLUE)
    p.pill(1262, 290, 1598, 540, "BAT+ rail", RED, 50)
    p.pill(1262, 600, 1598, 720, "3V3 rail", ORANGE, 50)
    p.pill(1262, 780, 1598, 1040, "GND rail", BLACK, 50)
    p.lab(440, 350, "red  +", "r"); p.lab(440, 460, "black  −", "r")
    p.lab(640, 350, "C", "l"); p.lab(1030, 350, "NO", "r")
    p.lab(1030, 470, "+  (light)", "r"); p.lab(1030, 590, "−  (light)", "r")
    p.lab(1860, 350, "Battery lead, red", "l"); p.lab(1860, 660, "3V3", "l")
    p.lab(1860, 850, "GND", "l"); p.lab(1860, 970, "Battery lead, black", "l")
    for i, s in enumerate(("Battery lead: the short one", "with the tiny white plug.", "Leave it unplugged.")):
        p.text((2115, 200 + 36 * i), s, 28, fill=GREY, anchor="mm")
    p.conn(1, [(440, 350), (640, 350)], RED, (540, 350))
    p.conn(2, [(1030, 350), (1262, 350)], RED, (1170, 350))
    p.conn(3, [(1030, 470), (1080, 470), (1080, 350)], RED, (1080, 420), None, pads=False)
    p.conn(4, [(1030, 590), (1146, 590), (1146, 840), (1262, 840)], BLACK, (1146, 715), "left")
    p.conn(5, [(440, 460), (540, 460), (540, 970), (1262, 970)], BLACK, (850, 970))
    p.conn(6, [(1860, 350), (1598, 350)], RED, (1729, 350))
    p.conn(7, [(1860, 660), (1598, 660)], ORANGE, (1729, 660))
    p.conn(8, [(1860, 850), (1598, 850)], BLACK, (1729, 850))
    p.conn(9, [(1860, 970), (1598, 970)], BLACK, (1729, 970))
    p.finish_conns()
    p.pad(1030, 470)
    p.dot(1080, 350, RED, 14)
    return p.save("v2bb_job4_conn.png")


def conn_job5():
    p = Pic(2400, 1010)
    pin_ = chip(p, 200, used=(2,))
    p.box(160, 100, 560, 640, "Heltec", "go by the printed numbers", C_BLUE, bottom=True)
    p.lab(560, 300, "4", "r", 50)
    p.conn(2, [(560, 300), (780, 300)], BLUE, (670, 300), "below", text="blue, on top")
    p.conn(1, [(780, 300), pin_(2)], BLUE, (890, 300), "above", text="underneath")
    p.text((780, 420), "the empty hole beside pin 2", 28, fill=GREY, anchor="mm")
    p.finish_conns()
    p.text((1460, 300), "pin 2: the chip's output", 32, fill=GREY)
    return p.save("v2bb_job5_conn.png")


def all_pictures():
    out = {"overview": conn_overview()}
    for j, fn in enumerate((conn_job1, conn_job2, conn_job3, conn_job4, conn_job5), 1):
        out[f"conn{j}"] = fn()
        out[f"top{j}"] = top_picture(j)
    for j in (1, 2, 3, 5):
        out[f"under{j}"] = under_picture(j)
    out["all_top"] = top_picture(5, final=True)
    out["all_under"] = under_picture(5, final=True)
    return out


if __name__ == "__main__":
    for k, v in all_pictures().items():
        print(k, v.name)
