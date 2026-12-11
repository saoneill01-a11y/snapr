"""Wiring pictures for the SNAPR target unit ("remote": 4 mics), drawn to the real board layout (Dec 10): a 17 x 17
hole perfboard, every part in the hole it goes in. One picture per job, earlier jobs faint, hops where top wires cross.
Solid wires are on top; dashed ones are bare links underneath (copper side). Writes docs/img/remote_job*.png and
remote_all.png. Used by make_remote_doc.py. Layout as in docs/img/mock_target_perf.png (mockup_pictures.py tperf).

Assumes the crack pushes each mic's signal UP (the bench test checks this): mic on each comparator's - input, pot on
its + input set a little ABOVE the mic's resting voltage. If the bench test says DOWN, swap each channel's mic and pot
wires at the chip (see the guide)."""
from PIL import Image, ImageDraw
import build_pictures as bp
from build_pictures import (Pic, P, f, faint, J3, J2, RED, ORANGE, BLACK, BLUE, GREEN, YELLOW, PURPLE, WHITE, BTN,
                            BAT_RED, BAT_BLK)

bp.W, bp.H = 1340, 1060          # canvas (Pic reads these when it is made)
IMG = bp.IMG

# ---- the board: hole (c, r), row 0 at the top (GPS end of the box), column 0 at the left (battery side) ----
PT = 36                                              # picture units per hole (2.54 mm)
BX, BY = 300, 150                                    # board's top-left corner
M0 = 24                                              # board edge to the first hole (1.68 mm)
BSZ = 2 * M0 + 16 * PT                               # 44 mm


def h(c, r):
    return (BX + M0 + PT * c, BY + M0 + PT * r)


def hx(c): return h(c, 0)[0]
def hy(r): return h(0, r)[1]


L, R, TOP = 7, 10, 6                                 # socket pins: 1-7 down column 7, 14-8 down column 10, from row 6


def pin(n):
    return (L, TOP + n - 1) if n <= 7 else (R, TOP + 14 - n)


POTS = [(4, 10, "P1"), (4, 14, "P2"), (13, 13, "P3"), (13, 9, "P4")]   # column, middle-leg row
LAND = {1: (6, 6), 2: (6, 7), 3: (6, 8), 4: (6, 9), 6: (6, 11),         # the hole beside each pin that takes a wire
        14: (11, 6), 13: (11, 7), 10: (11, 10), 8: (11, 12)}

# ---- off the board ----
HX = 1080                                            # Heltec J3 pads
def hp(name, nth=0):
    idx = [i for i, n in enumerate(J3) if n == name][nth]
    return (HX, 230 + 40 * idx)


SOCK_RED, SOCK_BLK = (HX, 932), (HX, 950)            # Heltec battery socket (on its back, by the USB-C)
JX = [380, 530, 690, 840]                            # jacks 1-4, left to right
JLUG_Y = 868
def jl(k, which): return (JX[k] + {"S": -30, "R": 0, "T": 30}[which], JLUG_Y)
SBUS, RBUS = 826, 842                                # the daisy-chains run above the jacks

# rails on top (bare wire): (points, colour)
RAILS = [([(hx(3.65), hy(1)), (hx(12.35), hy(1))], RED),
         ([(hx(2), hy(12.3)), (hx(2), hy(3)), (hx(15), hy(3)), (hx(15), hy(11.3))], ORANGE),
         ([(hx(2.65), hy(16)), (hx(13.35), hy(16))], BLACK)]


def H(*cr):
    return h(*cr)


# ---- the jobs: (title, note, top wires [(points, colour, dots)], links underneath [(holes, colour)]) ----
JOBS = [
    ("Job 1: Rails and power",
     "The three bare rails, then the battery, the lit button and the Heltec's power. Chip and pots come later.", [
        ([BAT_RED, (320, 40), (320, 50), BTN["C"]], RED, []),
        ([BAT_BLK, (276, 78), (276, 762), (440, 762), (440, hy(16))], BLACK, [(440, hy(16))]),
        ([BTN["-"], (288, 82), (288, 774), (462, 774), (462, hy(16))], BLACK, [(462, hy(16))]),
        ([BTN["NO"], (600, 50), (600, hy(1))], RED, [(600, hy(1))]),
        ([BTN["+"], (570, 82), (570, hy(1))], RED, [(570, hy(1))]),
        ([SOCK_RED, (1010, SOCK_RED[1]), (1010, hy(1)), (hx(12.35), hy(1))], RED, []),
        ([SOCK_BLK, (1038, SOCK_BLK[1]), (1038, 788), (780, 788), (780, hy(16))], BLACK, [(780, hy(16))]),
        ([hp("GND"), (1024, hp("GND")[1]), (1024, hy(16)), (hx(13.35), hy(16))], BLACK, []),
        ([hp("3V3"), (996, hp("3V3")[1]), (996, hy(3.6)), (hx(15), hy(3.6))], ORANGE, [(hx(15), hy(3.6))]),
     ], []),
    ("Job 2: The four jacks",
     "Black links the four sleeve lugs and goes up to the GND rail; orange links the ring lugs and goes up to the 3V3 rail.", [
        ([jl(0, "S"), (jl(0, "S")[0], SBUS), (jl(3, "S")[0], SBUS), jl(3, "S")], BLACK, []),
        *[([(jl(k, "S")[0], SBUS), jl(k, "S")], BLACK, [(jl(k, "S")[0], SBUS)]) for k in (1, 2)],
        ([(hx(8), SBUS), (hx(8), hy(16))], BLACK, [(hx(8), SBUS), (hx(8), hy(16))]),
        ([jl(0, "R"), (jl(0, "R")[0], RBUS), (jl(3, "R")[0], RBUS), jl(3, "R")], ORANGE, []),
        *[([(jl(k, "R")[0], RBUS), jl(k, "R")], ORANGE, [(jl(k, "R")[0], RBUS)]) for k in (1, 2)],
        ([(hx(2), RBUS), (hx(2), hy(12.3))], ORANGE, [(hx(2), RBUS), (hx(2), hy(12.3))]),
     ], []),
    ("Job 3: The LM339 socket",
     "Socket in, notch at the top. Underneath: the GND spine, pin 12 onto it, the capacitor. On top: pin 3 to BAT+.", [
        ([H(*LAND[3]), (hx(5.2), hy(8)), (hx(5.2), hy(1))], RED, [(hx(5.2), hy(1))]),
     ], [
        ([(9, 4), (9, 16)], BLACK),
        ([(10, 8), (9, 8)], BLACK),
        ([(7, 8), (6, 8)], RED),
     ]),
    ("Job 4: The four trigger-level pots",
     "All four pots are wired underneath: end legs to GND and 3V3, each middle leg to its pin on the chip.", [], [
        ([(4, 9), (4, 4), (9, 4)], BLACK),
        ([(13, 8), (10, 8)], BLACK),
        ([(4, 15), (4, 16)], BLACK),
        ([(13, 14), (13, 16)], BLACK),
        ([(4, 11), (4, 13)], ORANGE), ([(4, 12), (2, 12)], ORANGE),
        ([(13, 10), (13, 12)], ORANGE), ([(13, 11), (15, 11)], ORANGE),
        ([(4, 10), (7, 10)], GREEN),
        ([(4, 14), (5, 14), (5, 12), (7, 12)], GREEN),
        ([(13, 9), (10, 9)], GREEN),
        ([(13, 13), (12, 13), (12, 11), (10, 11)], GREEN),
     ]),
    ("Job 5: The four mic wires",
     "Join pins 4, 6, 8 and 10 to the hole beside each, underneath. Then each jack's tip lug to its hole, on top.", [
        ([jl(0, "T"), (jl(0, "T")[0], 790), (hx(5.75), 790), (hx(5.75), hy(9)), H(6, 9)], PURPLE, []),
        ([jl(1, "T"), (jl(1, "T")[0], 802), (hx(6.2), 802), (hx(6.2), hy(11)), H(6, 11)], PURPLE, []),
        ([jl(2, "T"), (jl(2, "T")[0], 814), (hx(10.8), 814), (hx(10.8), hy(12)), H(11, 12)], PURPLE, []),
        ([jl(3, "T"), (jl(3, "T")[0], 802), (hx(11.25), 802), (hx(11.25), hy(10)), H(11, 10)], PURPLE, []),
     ], [
        ([(7, 9), (6, 9)], PURPLE), ([(7, 11), (6, 11)], PURPLE),
        ([(10, 12), (11, 12)], PURPLE), ([(10, 10), (11, 10)], PURPLE),
     ]),
    ("Job 6: Outputs to the Heltec",
     "Join pins 1, 2, 13 and 14 to the hole beside each, underneath. Then four wires to the Heltec's pins 6, 45, 3 and 4.", [
        ([H(6, 7), (hx(5.6), hy(7)), (hx(5.6), hy(4.2)), (940, hy(4.2)), (940, hp("6")[1]), hp("6")], BLUE, []),
        ([H(6, 6), (hx(6), hy(4.7)), (954, hy(4.7)), (954, hp("45")[1]), hp("45")], YELLOW, []),
        ([H(11, 6), (hx(11), hy(5.2)), (968, hy(5.2)), (968, hp("3")[1]), hp("3")], BLUE, []),
        ([H(11, 7), (hx(11.6), hy(7)), (hx(11.6), hy(5.6)), (982, hy(5.6)), (982, hp("4")[1]), hp("4")], YELLOW, []),
     ], [
        ([(7, 6), (6, 6)], YELLOW), ([(7, 7), (6, 7)], BLUE),
        ([(10, 6), (11, 6)], BLUE), ([(10, 7), (11, 7)], YELLOW),
     ]),
]


def dashed(p, holes, col, dim):
    """A bare link underneath: dashed, along the holes, with a pad at each end."""
    col = faint(col) if dim else col
    pts = [h(*a) for a in holes]
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5 // 12))
        for i in range(n):
            if i % 2:
                continue
            t0, t1 = i / n, min(1, (i + 1) / n)
            p.d.line([P(a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0),
                      P(a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)], fill=col, width=5 * bp.S)
    for q in pts[1:-1]:
        p.d.ellipse([P(q[0] - 2.5, q[1] - 2.5), P(q[0] + 2.5, q[1] + 2.5)], fill=col)
    p.pad(*pts[0]); p.pad(*pts[-1])


def board(p):
    """Perfboard, holes, corner screws, rails, labels."""
    p.rect(BX, BY, BX + BSZ, BY + BSZ, (218, 196, 146), (150, 120, 70), r=6, w=2)
    for c in range(17):
        for r in range(17):
            x, y = h(c, r)
            p.d.ellipse([P(x - 3, y - 3), P(x + 3, y + 3)], fill=(176, 148, 96))
    k = 3 / 2.54 * PT
    for (x, y) in ((BX + k, BY + k), (BX + BSZ - k, BY + k), (BX + k, BY + BSZ - k), (BX + BSZ - k, BY + BSZ - k)):
        rr = 3.5 / 2.54 * PT
        p.d.ellipse([P(x - rr, y - rr), P(x + rr, y + rr)], fill=(196, 188, 170), outline=(140, 130, 110), width=bp.S)
        p.d.ellipse([P(x - 14, y - 14), P(x + 14, y + 14)], fill=WHITE, outline=(60, 60, 60), width=2 * bp.S)
    for pts, col in RAILS:
        p.d.line([P(*a) for a in pts], fill=(90, 90, 90), width=9 * bp.S, joint="curve")
        p.d.line([P(*a) for a in pts], fill=col, width=5 * bp.S, joint="curve")
        p.segs.extend(zip(pts, pts[1:]))
    p.text(hx(10.2), hy(1) - 14, "BAT+ rail", 12, True, fill=RED, anchor="mb")
    p.text(hx(8.5), hy(3) - 9, "3V3 rail (one bent wire)", 12, True, fill=(200, 110, 10), anchor="mb")
    p.text(hx(5.2), hy(16) + 22, "GND rail", 12, True, fill=BLACK, anchor="mt")


def parts(p):
    """Socket, chip and pots, see-through so the links underneath show."""
    ov = Image.new("RGBA", p.im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    x0, x1 = hx(L) - 18, hx(R) + 18
    y0, y1 = hy(TOP) - 30, hy(TOP + 6) + 30
    d.rounded_rectangle([P(x0, y0), P(x1, y1)], radius=3 * bp.S, fill=(95, 95, 98, 120), outline=(40, 40, 40, 255),
                        width=2 * bp.S)
    d.rectangle([P(x0 + 16, y0 + 8), P(x1 - 16, y1 - 8)], fill=(28, 28, 32, 110))
    for (c, m, name) in POTS:
        cx, cy = h(c, m)
        d.rounded_rectangle([P(cx - 34, cy - 67), P(cx + 34, cy + 67)], radius=3 * bp.S, fill=(40, 90, 200, 105),
                            outline=(20, 40, 110, 255), width=2 * bp.S)
    p.im = Image.alpha_composite(p.im.convert("RGBA"), ov).convert("RGB")
    p.d = ImageDraw.Draw(p.im)
    cx = (x0 + x1) / 2
    p.d.pieslice([P(cx - 10, y0 - 10), P(cx + 10, y0 + 10)], 0, 180, fill=(95, 95, 98))
    for n in range(1, 15):
        x, y = h(*pin(n))
        p.pad(x, y)
        p.text(x + (13 if n <= 7 else -13), y, str(n), 11, True, fill=(250, 250, 250),
               anchor="lm" if n <= 7 else "rm")
    p.text(cx, y1 + 10, "LM339", 11, True, fill=(80, 60, 30), anchor="mt")
    for (c, m, name) in POTS:
        cx, cy = h(c, m)
        p.d.ellipse([P(cx - 9, cy - 62), P(cx + 9, cy - 44)], fill=(210, 170, 60), outline=(120, 90, 20))
        p.text(cx + 15, cy + 52, name, 12, True, fill=WHITE, anchor="mm")
        for k in (-1, 0, 1):
            p.pad(*h(c, m + k))


def offboard(p):
    """Battery, lit button, jacks, Heltec."""
    p.rect(30, 22, 250, 96, (40, 40, 44), (10, 10, 10), r=6)
    p.rect(44, 34, 236, 84, (60, 110, 190), (20, 40, 90), r=20)
    p.text(140, 59, "18650 in its holder", 13, True, fill=WHITE, anchor="mm")
    p.text(228, 59, "+", 16, True, fill=WHITE, anchor="mm")
    for (x, y), col in ((BAT_RED, RED), (BAT_BLK, BLACK)):
        p.d.line([P(250, y), P(x, y)], fill=col, width=4 * bp.S)
        p.pad(x, y)
    bx, by = 430, 66
    p.d.ellipse([P(bx - 36, by - 36), P(bx + 36, by + 36)], fill=(200, 202, 206), outline=(90, 90, 90), width=2 * bp.S)
    p.d.ellipse([P(bx - 22, by - 22), P(bx + 22, by + 22)], fill=(60, 110, 200), outline=(40, 60, 120), width=2 * bp.S)
    p.text(bx, by, "back", 10, True, fill=WHITE, anchor="mm")
    p.text(bx, 116, "lit button (back)", 12, True, anchor="mt")
    for k, (x, y) in BTN.items():
        p.d.rectangle([P(x - 4 if x < bx else x - 14, y - 4), P(x + 14 if x < bx else x + 4, y + 4)],
                      fill=(190, 190, 190), outline=(90, 90, 90))
        p.pad(x, y)
        p.text(x + (16 if x < bx else -16), y, k, 12, True, anchor="lm" if x < bx else "rm")
    # jacks, seen from inside the box
    for k, x in enumerate(JX):
        p.rect(x - 52, JLUG_Y + 12, x + 52, JLUG_Y + 72, (150, 152, 156), (80, 80, 80), r=4)
        p.d.ellipse([P(x - 20, JLUG_Y + 76), P(x + 20, JLUG_Y + 116)], fill=(185, 187, 190), outline=(80, 80, 80),
                    width=2 * bp.S)
        p.d.ellipse([P(x - 8, JLUG_Y + 88), P(x + 8, JLUG_Y + 104)], fill=(40, 40, 40))
        p.text(x, JLUG_Y + 52, f"jack {k + 1}", 13, True, fill=(30, 30, 30), anchor="mm")
        for w in "SRT":
            lx, ly = jl(k, w)
            p.d.line([P(lx, ly), P(lx, JLUG_Y + 12)], fill=(120, 120, 120), width=3 * bp.S)
            p.pad(lx, ly)
            p.text(lx, JLUG_Y + 24, w, 10, True, fill=(30, 30, 30), anchor="mm")
    p.text(30, JLUG_Y - 10 + 30, "T = tip (mic signal)", 10, fill=(60, 60, 60), anchor="lt")
    p.text(30, JLUG_Y - 10 + 45, "R = ring (3V3)", 10, fill=(60, 60, 60), anchor="lt")
    p.text(30, JLUG_Y - 10 + 60, "S = sleeve (GND)", 10, fill=(60, 60, 60), anchor="lt")
    p.text(30, JLUG_Y - 10 + 80, "In the box: 1 2 nearer the lid,", 10, fill=(60, 60, 60), anchor="lt")
    p.text(30, JLUG_Y - 10 + 95, "3 4 behind them (2 x 2)", 10, fill=(60, 60, 60), anchor="lt")
    # Heltec V4
    p.rect(1060, 110, 1325, 990, (38, 40, 46), (10, 10, 10), r=10)
    p.rect(1145, 95, 1240, 122, (190, 192, 196), (90, 90, 90), r=4)
    p.text(1192, 140, "antenna socket end", 10, fill=(190, 190, 190), anchor="mm")
    p.rect(1145, 975, 1240, 1005, (190, 192, 196), (90, 90, 90), r=8)
    p.text(1192, 990, "USB-C", 11, True, fill=(40, 40, 40), anchor="mm")
    p.text(1192, 520, "Heltec", 16, True, fill=WHITE, anchor="mm")
    p.text(1192, 542, "WiFi LoRa 32 V4", 12, fill=(200, 200, 200), anchor="mm")
    p.text(1192, 562, "+ GPS module on its plug", 10, fill=(170, 170, 170), anchor="mm")
    p.rect(1093, 923, 1133, 959, (240, 240, 235), (120, 120, 120), r=3)
    p.text(1139, 932, "BAT socket (back):", 9, True, fill=(220, 220, 220), anchor="lm")
    p.text(1139, 946, "plug in, no solder", 9, fill=(220, 220, 220), anchor="lm")
    gp = {"45", "6", "3", "4"}
    for i, n in enumerate(J3):
        y = 230 + 40 * i
        p.pad(HX, y)
        p.text(HX + 13, y, n, 12, n in gp or n in ("GND", "3V3"),
               fill=(255, 230, 90) if n in gp else (210, 210, 210))
    for i, n in enumerate(J2):
        y = 230 + 40 * i
        p.pad(1310, y)
        p.text(1297, y, n, 11, fill=(130, 130, 130), anchor="rm")


def cap(p, dim):
    """100 nF across pins 3 and 12, on the copper side."""
    col = faint((230, 160, 40)) if dim else (230, 160, 40)
    (xa, y), (xb, _) = h(*pin(3)), h(*pin(12))
    p.d.line([P(xa, y), P(xb, y)], fill=faint((120, 120, 120)) if dim else (120, 120, 120), width=3 * bp.S)
    p.d.ellipse([P((xa + xb) / 2 - 10, y - 9), P((xa + xb) / 2 + 10, y + 9)], fill=col, outline=(120, 80, 0),
                width=2 * bp.S)


def picture(job_index, everything=False):
    if everything:
        title, note = "The whole target-unit board", "All six jobs together. Compare your board with this before switching on."
    else:
        title, note = JOBS[job_index][0], JOBS[job_index][1]
    p = Pic(title, note)
    board(p)
    offboard(p)
    last = len(JOBS) - 1 if everything else job_index
    for j in range(last + 1):
        for holes, col in JOBS[j][3]:
            dashed(p, holes, col, (j < job_index) and not everything)
        if j == 2:
            cap(p, (j < job_index) and not everything)
    parts(p)
    for j in range(last + 1):
        dim = (j < job_index) and not everything
        for pts, col, dots in JOBS[j][2]:
            p.wire(pts, col, dots, dim)
    p.finish_pads()
    p.text(30, 1048, "Solid = wire on top.  Dashed = bare wire underneath (copper side).  Grey circles: the posts "
                     "under the corner screws, keep those holes free.", 12, fill=(70, 70, 70), anchor="lm")
    IMG.mkdir(parents=True, exist_ok=True)
    out = IMG / ("remote_all.png" if everything else f"remote_job{job_index + 1}.png")
    p.im.save(out)
    return out


def all_pictures():
    return [picture(i) for i in range(len(JOBS))] + [picture(0, everything=True)]


if __name__ == "__main__":
    print(all_pictures())
