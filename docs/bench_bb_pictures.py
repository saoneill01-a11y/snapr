"""Pictures for the SNAPR bench test guide, BREADBOARD version (Dec 10): a full-size breadboard (rows 1-63, a-e / f-j,
power strips both sides; only rows 1-30 are used and drawn). One picture per job with numbered wires in their exact
holes, earlier jobs faint, plus the finished board. Same wiring as build_pictures.py; the layout is new.
Writes img/bb_*.png. Used by make_build_doc_bb.py.  Needs pillow.  Run: python bench_bb_pictures.py"""
import shutil
import remote_pictures_v2 as rp
from remote_pictures_v2 import Pic, IMG, RED, ORANGE, BLACK, BLUE, GREEN, YELLOW, PURPLE, GREY, INK, EDGE, PADC
import bench_pictures_v2 as bp

BG = (247, 245, 238)
# columns in hole units: left strips, a-e, the middle gap, f-j, right strips
LP, LM, RP, RM = 0, 1, 16, 17
COL = dict(zip("abcde", range(3, 8))); COL.update(zip("fghij", range(10, 15)))
CHIP_ROW = 10                                   # pin 1 in e10, pin 14 in f10; pins run down to row 16
POTS = [("Pot A", 21), ("Pot B", 26)]           # legs in column h, middle-leg row
CAP_ROW = 14


def pin_hole(n):
    return (COL["e"], CHIP_ROW + n - 1) if n <= 7 else (COL["f"], CHIP_ROW + 14 - n)


# wires, job by job. Off-board wires: hole, side, label. On-board: points, badge position (all in hole units).
WIRES = {
    1: [dict(n=2, hole=(LP, 2), side="L", col=RED, label="from button NO"),
        dict(n=3, hole=(LP, 3), side="L", col=RED, label="from button +"),
        dict(n=6, hole=(LP, 4), side="L", col=RED, label="Heltec battery lead, red"),
        dict(n=4, hole=(LM, 6), side="L", col=BLACK, label="from button −"),
        dict(n=5, hole=(LM, 7), side="L", col=BLACK, label="battery holder black (−)"),
        dict(n=9, hole=(LM, 8), side="L", col=BLACK, label="Heltec battery lead, black"),
        dict(n=7, hole=(RP, 3), side="R", col=ORANGE, label="Heltec 3V3"),
        dict(n=8, hole=(RM, 5), side="R", col=BLACK, label="Heltec GND"),
        dict(n=10, pts=[(LM, 30), (LM, 30.9), (RM, 30.9), (RM, 30)], col=BLACK, badge=(9, 30.9))],
    2: [dict(n=1, pts=[(COL["a"], 12), (LP, 12)], col=RED, badge=(2, 12)),
        dict(n=2, pts=[(COL["j"], 12), (RM, 12)], col=BLACK, badge=(15, 12))] +
       [dict(n=3, pts=[(COL["j"], r), (RM, r)], col=BLACK, badge=(15, r)) for r in (13, 14, 15, 16)],
    3: [dict(n=1, hole=(RP, 18), side="R", col=ORANGE, label="from mic VCC"),
        dict(n=2, hole=(COL["a"], 13), side="L", col=PURPLE, label="from mic OUT"),
        dict(n=3, pts=[(COL["b"], 13), (COL["b"], 16)], col=PURPLE, badge=(COL["b"], 14.5)),
        dict(n=4, hole=(LM, 18), side="L", col=BLACK, label="from mic GND")],
    4: [dict(n=1, pts=[(COL["j"], 20), (RP, 20)], col=ORANGE, badge=(15, 20)),
        dict(n=2, pts=[(COL["f"], 21), (COL["d"], 21), (COL["d"], 14)], col=GREEN, badge=(8.5, 21)),
        dict(n=3, pts=[(COL["j"], 22), (RM, 22)], col=BLACK, badge=(15, 22)),
        dict(n=4, pts=[(COL["j"], 25), (RM, 25)], col=BLACK, badge=(15, 25)),
        dict(n=5, pts=[(COL["f"], 26), (COL["c"], 26), (COL["c"], 15)], col=GREEN, badge=(8.5, 26)),
        dict(n=6, pts=[(COL["j"], 27), (RP, 27)], col=ORANGE, badge=(15, 27))],
    5: [dict(n=1, hole=(COL["a"], 11), side="L", col=BLUE, label="to Heltec 4"),
        dict(n=2, hole=(COL["a"], 10), side="L", col=YELLOW, label="to Heltec 6")],
}


def faint(c, k=0.72):
    return tuple(int(v + (b - v) * k) for v, b in zip(c, BG))


class BB(Pic):
    PT, bx, by = 64, 560, 220

    def __init__(self):
        super().__init__(2080, 2270)
        self.late = []

    def X(self, u): return self.bx + u * self.PT
    def Y(self, r): return self.by + (r - 1) * self.PT
    def q(self, u, r): return (self.X(u), self.Y(r))

    def ptext(self, xy, t, n):
        """Text on a board-coloured patch, so the holes behind don't show through."""
        from remote_pictures_v2 import F
        x0, y0, x1, y1 = self.d.textbbox(xy, t, font=F(n), anchor="mm")
        self.d.rectangle([x0 - 8, y0 - 5, x1 + 8, y1 + 5], fill=BG)
        self.text(xy, t, n, fill=(60, 50, 40), anchor="mm")

    def dashed(self, x0, y0, x1, y1, col=(45, 38, 28), w=5, n=18):
        for a, b, horiz in (((x0, y0), (x1, y0), 1), ((x0, y1), (x1, y1), 1), ((x0, y0), (x0, y1), 0), ((x1, y0), (x1, y1), 0)):
            t, end = (a[0], b[0]) if horiz else (a[1], b[1])
            while t < end:
                e = min(t + n, end)
                self.d.line([(t, a[1]), (e, a[1])] if horiz else [(a[0], t), (a[0], e)], fill=col, width=w)
                t += n * 1.8

    def base(self):
        d = self.d
        d.rounded_rectangle([self.X(-0.9), self.Y(-0.1), self.X(17.9), self.Y(31.6)], radius=16, fill=BG,
                            outline=(150, 150, 150), width=4)
        for u, col in ((LP - 0.5, RED), (LM + 0.5, BLUE), (RP - 0.5, RED), (RM + 0.5, BLUE)):
            d.line([(self.X(u), self.Y(0.6)), (self.X(u), self.Y(30.4))], fill=col, width=5)
        self.text((self.X(0.35), self.by - 150), "BAT+", 34, True, fill=RED, anchor="rm")
        self.text((self.X(0.65), self.by - 150), "GND", 34, True, anchor="lm")
        self.text((self.X(16.35), self.by - 150), "3V3", 34, True, fill=(200, 110, 0), anchor="rm")
        self.text((self.X(16.65), self.by - 150), "GND", 34, True, anchor="lm")
        for u, s, col in ((LP, "+", RED), (LM, "−", BLUE), (RP, "+", RED), (RM, "−", BLUE)):
            self.text((self.X(u), self.by - 100), s, 36, True, fill=col, anchor="mm")
        for ch, u in COL.items():
            self.text((self.X(u), self.Y(0.25)), ch, 28, True, fill=(90, 90, 90), anchor="mm")
        for r in range(1, 31):
            for u in (2, 15):
                self.text((self.X(u), self.Y(r)), str(r), 27, r % 5 == 0, fill=(90, 90, 90), anchor="mm")
            for u in [LP, LM, RP, RM] + list(COL.values()):
                x, y = self.q(u, r)
                d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(120, 120, 120))
        d.line([(self.X(8.5), self.Y(0.7)), (self.X(8.5), self.Y(30.3))], fill=(215, 212, 200), width=10)

    def chip(self, state):
        x0, y0, x1, y1 = self.X(7.4), self.Y(CHIP_ROW - 0.45), self.X(9.6), self.Y(CHIP_ROW + 6.45)
        if state == "ghost":
            self.dashed(x0, y0, x1, y1)
            self.ptext((self.X(8.5), self.Y(CHIP_ROW - 1.0)), "chip goes here (section 4)", 26)
        else:
            for n in range(1, 15):
                x, y = self.q(*pin_hole(n))
                self.d.line([(x, y), (self.X(8.5), y)], fill=(170, 170, 170), width=8)
            self.d.rounded_rectangle([x0, y0, x1, y1], radius=8, fill=(62, 62, 68), outline=(20, 20, 20), width=4)
            cx = self.X(8.5)
            self.d.pieslice([cx - 20, y0 - 20, cx + 20, y0 + 20], 0, 180, fill=(150, 150, 155))
        for n in range(1, 15):
            u, r = pin_hole(n)
            self.text((self.X(8.05 if n <= 7 else 8.95), self.Y(r)), str(n), 24, True,
                      fill=(235, 235, 235) if state == "solid" else (60, 50, 40), anchor="mm")
            if state == "solid":
                self.late.append(("pad", self.q(u, r)))

    def pots(self, state):
        for name, m in POTS:
            x0, y0, x1, y1 = self.X(11.05), self.Y(m - 1.87), self.X(12.95), self.Y(m + 1.87)
            if state == "ghost":
                self.dashed(x0, y0, x1, y1)
                self.ptext((self.X(12), self.Y(m - 2.4)), name + " (job 4)", 26)
                continue
            self.d.rounded_rectangle([x0, y0, x1, y1], radius=8, fill=faint((70, 110, 200), 0.0 if state == "solid" else 0.6),
                                     outline=(20, 40, 110), width=4)
            self.d.ellipse([x0 + 10, y0 + 8, x0 + 46, y0 + 44], fill=(215, 175, 70), outline=(120, 90, 20), width=3)
            self.text((self.X(12), self.Y(m - 2.35)), name, 28, True, fill=(20, 40, 110), anchor="mm")
            for r in (m - 1, m, m + 1):
                self.late.append(("pad", self.q(COL["h"], r)))

    def cap(self, dim, badge):
        x0, x1, y = self.X(LP), self.X(LM), self.Y(CAP_ROW)
        o = faint((235, 160, 40)) if dim else (235, 160, 40)
        self.d.ellipse([x0 - 6, y - 24, x1 + 6, y + 24], fill=o, outline=faint((120, 80, 0)) if dim else (120, 80, 0), width=4)
        if not dim:
            self.late.append(("pad", (x0, y))); self.late.append(("pad", (x1, y)))
        if badge:
            self.late.append(("badge", (self.X(-0.2), self.Y(CAP_ROW + 1.1)), badge))

    def wire_spec(self, w, dim=False, number=True):
        col, edge = (faint(w["col"]), faint(EDGE)) if dim else (w["col"], EDGE)
        if "hole" in w:
            u, r = w["hole"]
            left = w["side"] == "L"
            end = (-1.5 if left else 18.5, r)
            self.wire([self.q(u, r), self.q(*end)], col, 12, edge)
            if dim:
                return
            self.late.append(("pad", self.q(u, r)))
            bxp = self.X(-2.1 if left else 19.1)
            if number:
                self.late.append(("badge", (bxp, self.Y(r)), w["n"]))
            self.late.append(("label", (bxp + (-40 if left else 40), self.Y(r)), w["label"], "rm" if left else "lm"))
        else:
            px = [self.q(*a) for a in w["pts"]]
            self.wire(px, col, 12, edge)
            if dim:
                return
            self.late.append(("pad", px[0])); self.late.append(("pad", px[-1]))
            if number:
                self.late.append(("badge", self.q(*w["badge"]), w["n"]))

    def finish(self, name):
        for it in self.late:
            if it[0] == "pad":
                x, y = it[1]
                self.d.ellipse([x - 11, y - 11, x + 11, y + 11], fill=PADC[0], outline=PADC[1], width=3)
        for it in self.late:
            if it[0] == "badge":
                self.badge(it[1][0], it[1][1], it[2], r=24, size=30)
            elif it[0] == "label":
                self.text(it[1], it[2], 30, True, anchor=it[3])
        from PIL import Image, ImageChops, ImageDraw          # crop to what is drawn
        x0, y0, x1, y1 = ImageChops.difference(self.im, Image.new("RGB", self.im.size, "white")).getbbox()
        self.im = self.im.crop((max(0, x0 - 20), max(0, y0 - 20), min(self.im.size[0], x1 + 20), y1 + 20))
        self.d = ImageDraw.Draw(self.im)
        return self.save(name)


def board(job, final=False):
    b = BB()
    b.base()
    last = 5 if final else job
    b.chip("solid" if final else "ghost")
    b.pots("ghost" if last < 4 else "solid")
    if last >= 2:
        b.cap(dim=(not final and job > 2), badge=4 if job == 2 and not final else None)
    for j in range(1, last + 1):
        for w in WIRES[j]:
            b.wire_spec(w, dim=(j < job and not final), number=not final)
    if not final and job == 1:
        b.text((b.X(9), b.Y(31.35)), "wire 10 joins the two GND strips", 24, fill=GREY, anchor="mm")
    return b.finish("bb_all.png" if final else f"bb_job{job}.png")


def conn_job2():
    p = Pic(2400, 1010)
    pin = rp.chip(p, 200, used=(3, 8, 9, 10, 11, 12))
    p.pill(160, 330, 540, 470, "BAT+ rail", RED, 50)
    p.pill(1840, 330, 2220, 870, "GND rail", BLACK, 50)
    p.pill(160, 620, 540, 760, "GND rail", BLACK, 50)
    p.conn(1, [(540, 400), pin(3)], RED, (770, 400))
    p.conn(2, [pin(12), (1840, 400)], BLACK, (1620, 400))
    for n in (11, 10, 9, 8):
        p.conn(3, [pin(n), (1840, pin(n)[1])], BLACK, (1620, pin(n)[1]), None)
    p.wire([(350, 470), (350, 620)], (120, 120, 120), 8, (120, 120, 120))
    p.d.ellipse([310, 511, 390, 579], fill=(235, 160, 40), outline=(120, 80, 0), width=4)
    p.finish_conns()
    p.badge(440, 545, 4)
    p.text((490, 545), "100 nF capacitor", 30, fill=GREY)
    return p.save("bb_job2_conn.png")


def all_pictures():
    d = {"overview": bp.overview(), "conn1": bp.job1(), "all": board(5, final=True)}
    rp.CHIP_NAME = "LM339 chip"                 # no socket on a breadboard
    d["conn2"] = conn_job2()
    for j, fn in ((3, bp.job3), (4, bp.job4), (5, bp.job5)):
        d[f"conn{j}"] = shutil.copy(fn(), IMG / f"bb_job{j}_conn.png")
    rp.CHIP_NAME = "LM339 socket"
    for fn in (bp.job3, bp.job4, bp.job5):      # put the perfboard guide's pictures back as they were
        fn()
    for j in range(1, 6):
        d[f"bb{j}"] = board(j)
    return d


if __name__ == "__main__":
    for k, v in all_pictures().items():
        print(k, v.name)
