"""Wiring pictures for the SNAPR bench box (built-in mic, 1 channel): the inside of the box seen from above, lid off,
front wall at the bottom. The small perfboard (10 x 15 holes, Dec 10) is drawn to scale, hole for hole; the parts
around it sit roughly where they go. Solid wires are on top, dashed ones are bare links underneath (copper side).
Earlier jobs faint, hops where top wires cross. Writes docs/img/benchbox_job*.png. Used by make_bench_box_doc.py.
Layout as in docs/img/mock_bench_perf.png (mockup_pictures.py perf).

Assumes the crack pushes the mic's signal UP (the bench test checks this): mic on comparator 1's - input (pin 4),
pot on its + input (pin 5) set a little ABOVE rest. Output pin 2 -> Heltec GPIO4 (firmware/SnaprBench/config.h)."""
from PIL import Image, ImageDraw
import build_pictures as bp
from build_pictures import Pic, P, RED, ORANGE, BLACK, BLUE, GREEN, PURPLE, WHITE, J3, J2

bp.W, bp.H = 1290, 1110
IMG = bp.IMG

# ---- the small board: hole (c, r), row 0 at the back, column 0 at the left (Heltec side) ----
PT, BX, BY, M0 = 34, 810, 210, 17
NC, NR = 10, 15
def h(c, r): return (BX + M0 + PT * c, BY + M0 + PT * r)
def hx(c): return h(c, 0)[0]
def hy(r): return h(0, r)[1]
def pin(n): return (4, 4 + n) if n <= 7 else (7, 19 - n)          # pins 1-7 down column 4 from row 5, 14-8 down column 7
POT_C, POT_M = 1, 9                                               # pot legs in column 1, middle leg on row 9
RAILS = [([(hx(1.65), hy(1)), (hx(6.35), hy(1))], RED, "BAT+ rail"),
         ([(hx(-0.35), hy(3)), (hx(9.35), hy(3))], ORANGE, "3V3 rail"),
         ([(hx(1.65), hy(14)), (hx(7.35), hy(14))], BLACK, "GND rail")]

# ---- off the board ----
HX, HX2 = 490, 715                          # Heltec: J3 pads (left edge), J2 pads (right edge)
def hp(name): return (HX, 330 + 36 * J3.index(name))
SOCK_RED, SOCK_BLK = (HX, 968), (HX, 986)   # the Heltec's battery socket: on the back, by the USB-C
BTN = {"C": (122, 284), "-": (122, 316), "NO": (218, 284), "+": (218, 316)}
LIPO_RED, LIPO_BLK = (230, 400), (280, 400)
MIC = {"OUT": (hx(3), 850), "GND": (1040, 850), "VCC": (1110, 850)}

JOBS = [
    ("Job 1: The small board", "Three rails, the socket and, underneath, its capacitor and the ground links for the three unused comparators.", [
        ([h(3, 7), h(2, 7), (hx(2), hy(1))], RED, [(hx(2), hy(1))]),
     ], [
        ([(7, 7), (7, 14)], BLACK),
        ([(4, 10), (4, 11), (7, 11)], BLACK),
        ([(4, 7), (3, 7)], RED),
     ]),
    ("Job 2: The trigger-level pot", "All underneath: one end leg to the 3V3 rail, the other to pin 6 (ground), the middle leg to pin 5.", [], [
        ([(1, 8), (1, 3)], ORANGE),
        ([(1, 9), (4, 9)], GREEN),
        ([(1, 10), (4, 10)], BLACK),
     ]),
    ("Job 3: The microphone", "The mic board sits upright behind the hole in the front wall. Three wires to the small board.", [
        ([MIC["OUT"], (hx(3), hy(8))], PURPLE, []),
        ([MIC["GND"], (1040, hy(14))], BLACK, [(1040, hy(14))]),
        ([MIC["VCC"], (1110, 806), (1232, 806), (1232, hy(3)), (hx(9.35), hy(3))], ORANGE, []),
     ], [
        ([(4, 8), (3, 8)], PURPLE),
     ]),
    ("Job 4: Power", "Battery, lit button, and power to the Heltec. Leave the Heltec battery lead unplugged and the chip out.", [
        ([LIPO_RED, (230, 260), (100, 260), (100, BTN["C"][1]), BTN["C"]], RED, []),
        ([BTN["NO"], (250, 284), (250, 130), (1020, 130), (1020, hy(1))], RED, [(1020, hy(1))]),
        ([BTN["+"], BTN["NO"]], RED, []),
        ([BTN["-"], (58, 316), (58, 150), (752, 150), (752, 772), (915, 772), (915, hy(14))], BLACK, [(915, hy(14))]),
        ([LIPO_BLK, (300, 400), (300, 165), (740, 165), (740, 786), (1000, 786), (1000, hy(14))], BLACK,
         [(1000, hy(14))]),
        ([SOCK_RED, (435, SOCK_RED[1]), (435, 115), (1040, 115), (1040, hy(1))], RED, [(1040, hy(1))]),
        ([SOCK_BLK, (455, SOCK_BLK[1]), (455, 180), (764, 180), (764, 758), (901, 758), (901, hy(14))], BLACK,
         [(901, hy(14))]),
        ([hp("GND"), (475, hp("GND")[1]), (475, 196), (776, 196), (776, 744), (887, 744), (887, hy(14))], BLACK,
         [(887, hy(14))]),
        ([hp("3V3"), (415, hp("3V3")[1]), (415, 236), (800, 236), (800, hy(3)), (hx(-0.35), hy(3))], ORANGE, []),
     ], []),
    ("Job 5: Output to the Heltec", "Join socket pin 2 to the hole beside it, underneath. Then one wire from that hole to the Heltec's pin 4.", [
        ([h(3, 6), (790, hy(6)), (790, 95), (390, 95), (390, hp("4")[1]), hp("4")], BLUE, []),
     ], [
        ([(4, 6), (3, 6)], BLUE),
     ]),
]


def dashed(p, holes, col, dim):
    """A bare link underneath: dashed, along the holes, with a pad at each end."""
    col = bp.faint(col) if dim else col
    pts = [h(*a) for a in holes]
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5 // 12))
        for i in range(0, n, 2):
            t0, t1 = i / n, min(1, (i + 1) / n)
            p.d.line([P(a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0),
                      P(a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)], fill=col, width=5 * bp.S)
    for q in pts[1:-1]:
        p.d.ellipse([P(q[0] - 2.5, q[1] - 2.5), P(q[0] + 2.5, q[1] + 2.5)], fill=col)
    p.pad(*pts[0]); p.pad(*pts[-1])


def board(p):
    p.rect(BX, BY, BX + 2 * M0 + PT * (NC - 1), BY + 2 * M0 + PT * (NR - 1), (218, 196, 146), (150, 120, 70), r=6, w=2)
    for c in range(NC):
        for r in range(NR):
            x, y = h(c, r)
            p.d.ellipse([P(x - 3, y - 3), P(x + 3, y + 3)], fill=(176, 148, 96))
    k, bw, bh = 3 / 2.54 * PT, 2 * M0 + PT * (NC - 1), 2 * M0 + PT * (NR - 1)
    for (x, y) in ((BX + k, BY + k), (BX + bw - k, BY + k), (BX + k, BY + bh - k), (BX + bw - k, BY + bh - k)):
        rr = 3.5 / 2.54 * PT
        p.d.ellipse([P(x - rr, y - rr), P(x + rr, y + rr)], fill=(196, 188, 170), outline=(140, 130, 110), width=bp.S)
        p.d.ellipse([P(x - 13, y - 13), P(x + 13, y + 13)], fill=WHITE, outline=(60, 60, 60), width=2 * bp.S)
    for pts, col, lab in RAILS:
        p.d.line([P(*a) for a in pts], fill=(90, 90, 90), width=9 * bp.S)
        p.d.line([P(*a) for a in pts], fill=col, width=5 * bp.S)
        p.segs.extend(zip(pts, pts[1:]))
    p.text(hx(4), hy(1) - 13, "BAT+ rail", 11, True, fill=RED, anchor="mb")
    p.text(hx(6), hy(3) - 9, "3V3 rail", 11, True, fill=(200, 110, 10), anchor="mb")
    p.text(hx(5.6), hy(14) - 10, "GND rail", 11, True, fill=BLACK, anchor="mb")


def parts(p):
    """Socket, chip and pot, see-through so the links underneath show."""
    ov = Image.new("RGBA", p.im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    x0, x1 = hx(4) - 18, hx(7) + 18
    y0, y1 = hy(5) - 28, hy(11) + 28
    d.rounded_rectangle([P(x0, y0), P(x1, y1)], radius=3 * bp.S, fill=(95, 95, 98, 120), outline=(40, 40, 40, 255),
                        width=2 * bp.S)
    d.rectangle([P(x0 + 18, y0 + 8), P(x1 - 18, y1 - 8)], fill=(28, 28, 32, 110))
    cx, cy = h(POT_C, POT_M)
    d.rounded_rectangle([P(cx - 0.95 * PT, cy - 1.9 * PT), P(cx + 0.95 * PT, cy + 1.9 * PT)], radius=3 * bp.S, fill=(40, 90, 200, 105),
                        outline=(20, 40, 110, 255), width=2 * bp.S)
    p.im = Image.alpha_composite(p.im.convert("RGBA"), ov).convert("RGB")
    p.d = ImageDraw.Draw(p.im)
    mx = (x0 + x1) / 2
    p.d.pieslice([P(mx - 10, y0 - 10), P(mx + 10, y0 + 10)], 0, 180, fill=(95, 95, 98))
    for n in range(1, 15):
        x, y = h(*pin(n))
        p.pad(x, y)
        p.text(x + (13 if n <= 7 else -13), y, str(n), 11, True, fill=(250, 250, 250), anchor="lm" if n <= 7 else "rm")
    p.text(mx, y1 + 8, "LM339", 11, True, fill=(80, 60, 30), anchor="mt")
    p.d.ellipse([P(cx - 9, cy - 1.75 * PT), P(cx + 9, cy - 1.75 * PT + 18)], fill=(210, 170, 60), outline=(120, 90, 20))
    p.text(cx, cy + 1.45 * PT, "pot", 12, True, fill=WHITE, anchor="mm")
    for k in (-1, 0, 1):
        p.pad(*h(POT_C, POT_M + k))


def offboard(p):
    p.rect(40, 70, 1250, 1062, (247, 247, 244), (150, 150, 150), r=14, w=3)
    p.text(645, 1072, "FRONT WALL (mic hole and USB-C; faces the muzzle)", 12, True, fill=(110, 110, 110), anchor="mt")
    p.text(48, 1050, "left wall: button", 11, fill=(130, 130, 130), anchor="lb")
    p.rect(70, 420, 330, 985, (60, 110, 190), (20, 40, 90), r=10, w=2)
    p.text(200, 680, "2000 mAh", 15, True, fill=WHITE, anchor="mm")
    p.text(200, 704, "flat LiPo", 15, True, fill=WHITE, anchor="mm")
    p.text(200, 732, "taped to the floor", 11, fill=(220, 230, 245), anchor="mm")
    for (x, y), col in ((LIPO_RED, RED), (LIPO_BLK, BLACK)):
        p.d.line([P(x, 420), P(x, y)], fill=col, width=4 * bp.S)
        p.pad(x, y)
    p.text(255, 432, "plug cut off", 10, fill=WHITE, anchor="mt")
    bx, by = 170, 300
    p.d.ellipse([P(bx - 36, by - 36), P(bx + 36, by + 36)], fill=(200, 202, 206), outline=(90, 90, 90), width=2 * bp.S)
    p.d.ellipse([P(bx - 22, by - 22), P(bx + 22, by + 22)], fill=(60, 110, 200), outline=(40, 60, 120), width=2 * bp.S)
    p.text(bx, by, "back", 10, True, fill=WHITE, anchor="mm")
    p.text(70, 236, "lit button (back)", 12, True, anchor="lm")
    for k, (x, y) in BTN.items():
        p.d.rectangle([P(x - 4 if x < bx else x - 14, y - 4), P(x + 14 if x < bx else x + 4, y + 4)],
                      fill=(190, 190, 190), outline=(90, 90, 90))
        p.pad(x, y)
        p.text(x + (16 if x < bx else -16), y, k, 11, True, anchor="lm" if x < bx else "rm")
    p.rect(470, 215, 735, 1040, (38, 40, 46), (10, 10, 10), r=10)
    p.rect(555, 200, 650, 227, (190, 192, 196), (90, 90, 90), r=4)
    p.text(602, 258, "LoRa antenna socket", 10, fill=(190, 190, 190), anchor="mm")
    p.rect(555, 1028, 650, 1058, (190, 192, 196), (90, 90, 90), r=8)
    p.text(602, 1043, "USB-C", 11, True, fill=(40, 40, 40), anchor="mm")
    p.text(602, 600, "Heltec", 16, True, fill=WHITE, anchor="mm")
    p.text(602, 622, "WiFi LoRa 32 V4", 12, fill=(200, 200, 200), anchor="mm")
    p.text(602, 642, "+ GPS on its plug", 10, fill=(170, 170, 170), anchor="mm")
    p.rect(493, 959, 533, 995, (240, 240, 235), (120, 120, 120), r=3)
    p.text(539, 962, "BAT socket (back):", 9, True, fill=(220, 220, 220), anchor="lm")
    p.text(539, 976, "plug in, no solder", 9, fill=(220, 220, 220), anchor="lm")
    for i, n in enumerate(J3):
        y = 330 + 36 * i
        p.pad(HX, y)
        p.text(HX + 13, y, n, 12, n in ("GND", "3V3", "4"), fill=(255, 230, 90) if n == "4" else (210, 210, 210))
    for i, n in enumerate(J2):
        y = 330 + 36 * i
        p.pad(HX2, y)
        p.text(HX2 - 13, y, n, 11, fill=(130, 130, 130), anchor="rm")
    # mic board, upright behind the front-wall hole (drawn face on)
    p.rect(900, 832, 1150, 990, (110, 50, 140), (50, 20, 70), r=8, w=3)
    p.d.ellipse([P(990, 900), P(1060, 970)], fill=(40, 40, 40), outline=(10, 10, 10), width=2 * bp.S)
    p.d.ellipse([P(1008, 918), P(1042, 952)], fill=(90, 90, 90))
    p.text(1015, 1006, "mic board, glued upright behind the mic hole", 11, True, fill=(80, 40, 110), anchor="mm")
    p.d.ellipse([P(1000, 1030), P(1030, 1050)], fill=(60, 60, 60))
    p.text(1037, 1040, "mic hole", 10, fill=(90, 90, 90), anchor="lm")
    for k, (x, y) in MIC.items():
        p.pad(x, y)
        p.text(x, y + 14, k, 11, True, fill=WHITE, anchor="mt")


def cap(p, dim):
    col = bp.faint((230, 160, 40)) if dim else (230, 160, 40)
    (xa, y), (xb, _) = h(*pin(3)), h(*pin(12))
    p.d.line([P(xa, y), P(xb, y)], fill=bp.faint((120, 120, 120)) if dim else (120, 120, 120), width=3 * bp.S)
    p.d.ellipse([P((xa + xb) / 2 - 10, y - 9), P((xa + xb) / 2 + 10, y + 9)], fill=col, outline=(120, 80, 0),
                width=2 * bp.S)


def picture(job_index, everything=False):
    if everything:
        title, note = "The whole bench box", "All five jobs together. Compare yours with this before switching on."
    else:
        title, note = JOBS[job_index][0], JOBS[job_index][1]
    p = Pic(title, note)
    offboard(p)
    board(p)
    last = len(JOBS) - 1 if everything else job_index
    for j in range(last + 1):
        dim = (j < job_index) and not everything
        for holes, col in JOBS[j][3]:
            dashed(p, holes, col, dim)
        if j == 0:
            cap(p, dim)
    parts(p)
    for j in range(last + 1):
        dim = (j < job_index) and not everything
        for pts, col, dots in JOBS[j][2]:
            p.wire(pts, col, dots, dim)
    p.finish_pads()
    p.text(48, 1100, "Solid = wire on top.  Dashed = bare wire underneath (copper side).  Grey circles: posts under "
                     "the corner screws, keep those holes free.", 11, fill=(70, 70, 70), anchor="lm")
    IMG.mkdir(parents=True, exist_ok=True)
    out = IMG / ("benchbox_all.png" if everything else f"benchbox_job{job_index + 1}.png")
    p.im.save(out)
    return out


def all_pictures():
    return [picture(i) for i in range(len(JOBS))] + [picture(0, everything=True)]


if __name__ == "__main__":
    print(all_pictures())
