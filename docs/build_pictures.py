"""Board-style wiring pictures for the SNAPR bench test, NOT-ASS style: the real parts drawn where they sit, every
wire run from pad to pin. One picture per job; earlier jobs' wires are drawn faint so each picture shows only what to
add now. Wires that cross get a little hop (they don't touch). Writes docs/img/job*.png. Used by make_build_doc.py."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

IMG = Path(__file__).resolve().parent / "img"
FONT = "/System/Library/Fonts/Supplemental/Arial.ttf"
BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
S, OY, W, H = 2, 96, 1110, 1000

RED, ORANGE, BLACK = (214, 40, 40), (240, 140, 20), (30, 30, 30)
BLUE, GREEN, YELLOW, PURPLE, WHITE = (40, 110, 220), (40, 150, 70), (225, 190, 20), (140, 70, 190), (250, 250, 250)
PAD = ((230, 190, 70), (110, 80, 0))

# ---- where things sit (picture units) ----
RAIL_BAT, RAIL_3V3, RAIL_GND = 160, 210, 972
CHIP_L, CHIP_R = 550, 650                     # pin pads, left and right rows
def cy(pin):                                   # LM339 pin -> y (1-7 down the left, 14-8 down the right)
    return 510 + 36 * ((pin - 1) if pin <= 7 else (14 - pin))
def cp(pin):
    return (CHIP_L if pin <= 7 else CHIP_R, cy(pin))

J3 = ["GND", "3V3", "3V3", "37", "46", "45", "42", "41", "40", "39", "38", "1", "2", "3", "4", "5", "6", "7"]
J2 = ["GND", "5V", "Ve", "Ve", "RX", "TX", "RST", "0", "36", "35", "34", "33", "47", "48", "26", "21", "20", "19"]
HX = 850
def hp(name, nth=0):
    idx = [i for i, n in enumerate(J3) if n == name][nth]
    return (HX, 230 + 40 * idx)

MIC = {"VCC": (230, 540), "OUT": (230, 618), "GND": (230, 698)}
POT_A = {"L": (338, 788), "M": (358, 788), "R": (378, 788)}
POT_B = {"L": (428, 788), "M": (448, 788), "R": (468, 788)}
BAT_RED, BAT_BLK = (268, 40), (268, 78)
BTN = {"C": (382, 50), "-": (382, 82), "NO": (478, 50), "+": (478, 82)}
SOCK_RED, SOCK_BLK = (HX, 930), (HX, 948)     # battery socket: on the back, by the USB-C
RAIL_GNDV = 296                                # the GND rail also runs down the left edge

# ---- the wires, job by job: (points, colour, junction dots) ----
JOBS = [
    ("Job 1: Power", "Battery, lit button, the three rails and the Heltec's power. Leave the chip out of its socket for now.", [
        ([BAT_RED, (320, 40), (320, 50), BTN["C"]], RED, []),
        ([BAT_BLK, (RAIL_GNDV, 78), (RAIL_GNDV, 140)], BLACK, []),
        ([BTN["-"], (310, 82), (310, 152), (RAIL_GNDV, 152)], BLACK, [(RAIL_GNDV, 152)]),
        ([BTN["NO"], (520, 50), (520, RAIL_BAT)], RED, [(520, RAIL_BAT)]),
        ([BTN["+"], (500, 82), (500, RAIL_BAT)], RED, [(500, RAIL_BAT)]),
        ([hp("GND"), (785, hp("GND")[1]), (785, RAIL_GND)], BLACK, [(785, RAIL_GND)]),
        ([hp("3V3"), (765, hp("3V3")[1]), (765, RAIL_3V3), (745, RAIL_3V3)], ORANGE, []),
        ([SOCK_RED, (827, SOCK_RED[1]), (827, RAIL_BAT), (745, RAIL_BAT)], RED, []),
        ([SOCK_BLK, (772, SOCK_BLK[1]), (772, RAIL_GND)], BLACK, [(772, RAIL_GND)]),
    ]),
    ("Job 2: The LM339 socket", "Socket in, notch toward the top. Power to pins 3 and 12, and the spare pins 8 to 11 to GND.", [
        ([cp(3), (318, cy(3)), (318, RAIL_BAT)], RED, []),
        ([cp(12), (680, cy(12)), (680, RAIL_GND)], BLACK, [(680, RAIL_GND)]),
        ([cp(11), (680, cy(11))], BLACK, [(680, cy(11))]),
        ([cp(10), (680, cy(10))], BLACK, [(680, cy(10))]),
        ([cp(9), (680, cy(9))], BLACK, [(680, cy(9))]),
        ([cp(8), (680, cy(8))], BLACK, [(680, cy(8))]),
    ]),
    ("Job 3: Microphone", "Three wires from the mic board, and a short purple link from socket pin 4 to pin 7.", [
        ([MIC["VCC"], (372, 540), (372, RAIL_3V3)], ORANGE, [(372, RAIL_3V3)]),
        ([MIC["OUT"], cp(4)], PURPLE, []),
        ([cp(4), (540, cy(4) + 10), (540, cy(7)), cp(7)], PURPLE, []),
        ([MIC["GND"], (RAIL_GNDV, 698)], BLACK, [(RAIL_GNDV, 698)]),
    ]),
    ("Job 4: The two trigger-level pots", "Each pot: one end to 3V3, the other end to GND, the middle leg to the chip.", [
        ([POT_A["L"], (338, RAIL_3V3)], ORANGE, [(338, RAIL_3V3)]),
        ([POT_A["M"], (358, cy(5)), cp(5)], GREEN, []),
        ([POT_A["R"], (395, 788), (395, RAIL_GND)], BLACK, [(395, RAIL_GND)]),
        ([POT_B["L"], (411, 788), (411, RAIL_GND)], BLACK, [(411, RAIL_GND)]),
        ([POT_B["M"], (448, cy(6)), cp(6)], GREEN, []),
        ([POT_B["R"], (468, 770), (700, 770), (700, RAIL_3V3)], ORANGE, [(700, RAIL_3V3)]),
    ]),
    ("Job 5: Outputs to the Heltec", "Two wires from the chip to the Heltec's pins 4 and 6. That's the last of them.", [
        ([cp(2), (505, cy(2)), (505, 400), (811, 400), (811, hp("4")[1]), hp("4")], BLUE, []),
        ([cp(1), (525, cy(1)), (525, 420), (797, 420), (797, hp("6")[1]), hp("6")], YELLOW, []),
    ]),
]


def f(size, bold=False):
    return ImageFont.truetype(BOLD if bold else FONT, size * S)


def P(x, y):
    return (x * S, (y + OY) * S)


def faint(c):
    return tuple(int(v + (255 - v) * 0.72) for v in c)


class Pic:
    def __init__(self, title, note):
        self.im = Image.new("RGB", (W * S, (H + OY) * S), "white")
        self.d = ImageDraw.Draw(self.im)
        self.d.text((24 * S, 14 * S), title, font=f(28, True), fill=(20, 20, 20))
        self.d.text((24 * S, 52 * S), note, font=f(15), fill=(90, 90, 90))
        self.segs = []          # wire segments already drawn, for hops
        self.pads = []

    def text(self, x, y, s, size=13, bold=False, fill=(20, 20, 20), anchor="lm"):
        self.d.text(P(x, y), s, font=f(size, bold), fill=fill, anchor=anchor)

    def rect(self, x0, y0, x1, y1, fill, outline=None, r=6, w=2):
        self.d.rounded_rectangle([P(x0, y0), P(x1, y1)], radius=r * S, fill=fill, outline=outline, width=w * S)

    def pad(self, x, y, label=None, side="l", size=12, fill=(20, 20, 20)):
        self.pads.append((x, y))
        if label:
            off = {"r": (12, 0, "lm"), "l": (-12, 0, "rm"), "u": (0, -13, "mb"), "d": (0, 13, "mt")}[side]
            self.text(x + off[0], y + off[1], label, size, True, fill=fill, anchor=off[2])

    # ---- wires with hops ----
    def _line(self, a, b, col, w):
        self.d.line([P(*a), P(*b)], fill=col, width=w * S)

    def _hop(self, c, horiz, col, w):
        x, y = c
        bb = [P(x - 9, y - 9), P(x + 9, y + 9)]
        if horiz:
            self.d.arc(bb, 180, 360, fill=col, width=w * S)
        else:
            self.d.arc(bb, 90, 270, fill=col, width=w * S)

    def wire(self, pts, col, dots=(), dim=False):
        col = faint(col) if dim else col
        edge = faint((55, 55, 55)) if dim else (55, 55, 55)
        for layer, (c, w) in enumerate(((edge, 10), (col, 6))):
            for a, b in zip(pts, pts[1:]):
                horiz = a[1] == b[1]
                lo, hi = sorted((a[0], b[0]) if horiz else (a[1], b[1]))
                cuts = []
                for (p, q) in self.segs:
                    if (p[1] == q[1]) == horiz:
                        continue
                    if horiz:
                        x, y0, y1 = p[0], *sorted((p[1], q[1]))
                        if lo + 4 < x < hi - 4 and y0 + 4 < a[1] < y1 - 4:
                            cuts.append(x)
                    else:
                        y, x0, x1 = p[1], *sorted((p[0], q[0]))
                        if lo + 4 < y < hi - 4 and x0 + 4 < a[0] < x1 - 4:
                            cuts.append(y)
                cuts.sort()
                start = lo
                for cpos in cuts:
                    s0, s1 = (start, a[1]), (cpos - 9, a[1])
                    if not horiz:
                        s0, s1 = (a[0], start), (a[0], cpos - 9)
                    self._line(s0, s1, c, w)
                    self._hop((cpos, a[1]) if horiz else (a[0], cpos), horiz, c, w)
                    start = cpos + 9
                e0, e1 = ((start, a[1]), (hi, a[1])) if horiz else ((a[0], start), (a[0], hi))
                self._line(e0, e1, c, w)
            for p in pts[1:-1]:
                self.d.ellipse([P(p[0] - w / 2, p[1] - w / 2), P(p[0] + w / 2, p[1] + w / 2)], fill=c)
        for a, b in zip(pts, pts[1:]):
            self.segs.append((a, b))
        for x, y in dots:
            self.d.ellipse([P(x - 7, y - 7), P(x + 7, y + 7)], fill=col, outline=edge, width=2 * S)

    def finish_pads(self):
        for x, y in self.pads:
            self.d.ellipse([P(x - 5, y - 5), P(x + 5, y + 5)], fill=PAD[0], outline=PAD[1], width=2 * S)


def base(p):
    """Everything that sits still: perfboard, rails, parts, the Heltec."""
    # perfboard with holes
    p.rect(286, 130, 800, 995, (218, 196, 146), (150, 120, 70), r=8, w=2)
    for gx in range(300, 795, 20):
        for gy in range(145, 990, 20):
            p.d.ellipse([P(gx - 2, gy - 2), P(gx + 2, gy + 2)], fill=(176, 148, 96))
    p.text(296, 985, "perfboard", 11, fill=(120, 95, 50), anchor="lb")
    # rails (bare wires along the board)
    for y, x0, x1, col, lab in ((RAIL_BAT, 318, 745, RED, "BAT+ rail"), (RAIL_3V3, 330, 745, ORANGE, "3V3 rail"),
                                (RAIL_GND, 290, 790, BLACK, "GND rail")):
        p.d.line([P(x0, y), P(x1, y)], fill=(90, 90, 90), width=9 * S)
        p.d.line([P(x0, y), P(x1, y)], fill=col, width=5 * S)
        p.text(660 if lab == "GND rail" else x1 - 4, y - 9, lab, 12, True, fill=col, anchor="rb")
    p.d.line([P(RAIL_GNDV, 140), P(RAIL_GNDV, RAIL_GND)], fill=(90, 90, 90), width=9 * S)
    p.d.line([P(RAIL_GNDV, 140), P(RAIL_GNDV, RAIL_GND)], fill=BLACK, width=5 * S)
    p.segs.append(((RAIL_GNDV, 140), (RAIL_GNDV, RAIL_GND)))
    # battery holder
    p.rect(30, 22, 250, 96, (40, 40, 44), (10, 10, 10), r=6)
    p.rect(44, 34, 236, 84, (60, 110, 190), (20, 40, 90), r=20)
    p.text(140, 59, "18650 in its holder", 13, True, fill=WHITE, anchor="mm")
    p.text(228, 59, "+", 16, True, fill=WHITE, anchor="mm")
    for (x, y), lab, col in ((BAT_RED, "red", RED), (BAT_BLK, "black", BLACK)):
        p.d.line([P(250, y), P(x, y)], fill=col, width=4 * S)
        p.pad(x, y)
    # lit button, seen from the back
    bx, by = 430, 66
    p.d.ellipse([P(bx - 36, by - 36), P(bx + 36, by + 36)], fill=(200, 202, 206), outline=(90, 90, 90), width=2 * S)
    p.d.ellipse([P(bx - 22, by - 22), P(bx + 22, by + 22)], fill=(60, 110, 200), outline=(40, 60, 120), width=2 * S)
    p.text(bx, by, "back", 10, True, fill=WHITE, anchor="mm")
    p.text(bx, 118, "lit button (back)", 12, True, anchor="mt")
    for k, (x, y) in BTN.items():
        p.d.rectangle([P(x - 4 if x < bx else x - 14, y - 4), P(x + 14 if x < bx else x + 4, y + 4)],
                      fill=(190, 190, 190), outline=(90, 90, 90))
        p.pad(x, y)
        p.text(x + (16 if x < bx else -16), y, k, 12, True, anchor="lm" if x < bx else "rm")
    # mic board
    p.rect(30, 500, 230, 740, (110, 50, 140), (50, 20, 70), r=8, w=3)
    p.text(130, 488, "MAX4466 mic board", 13, True, anchor="mb")
    p.d.ellipse([P(55, 580), P(135, 660)], fill=(40, 40, 40), outline=(10, 10, 10), width=2 * S)
    p.d.ellipse([P(75, 600), P(115, 640)], fill=(90, 90, 90))
    p.d.ellipse([P(150, 700), P(166, 716)], fill=(40, 90, 200), outline=(10, 10, 10))
    p.text(158, 730, "gain (back)", 10, fill=WHITE, anchor="mm")
    for k, (x, y) in MIC.items():
        p.pad(x, y, k, "l", 12, fill=WHITE)
    # pots (legs up)
    for name, legs, x0 in (("Pot A", POT_A, 330), ("Pot B", POT_B, 420)):
        p.rect(x0, 800, x0 + 56, 850, (40, 90, 200), (20, 40, 110), r=3)
        p.d.ellipse([P(x0 + 6, 806), P(x0 + 18, 818)], fill=(210, 170, 60), outline=(120, 90, 20))
        p.text(x0 + 28, 862, name, 12, True, anchor="mt")
        for x, y in legs.values():
            p.d.line([P(x, 800), P(x, y)], fill=(150, 150, 150), width=3 * S)
            p.pad(x, y)
        p.text(x0 + 28, 836, "10k", 11, True, fill=WHITE, anchor="mm")
    # LM339 in its socket
    p.rect(556, 488, 644, 752, (95, 95, 98), (40, 40, 40), r=4)
    p.rect(566, 494, 634, 746, (28, 28, 32), (5, 5, 5), r=3)
    p.d.pieslice([P(591, 485), P(609, 503)], 0, 180, fill=(95, 95, 98))
    p.d.ellipse([P(572, 500), P(580, 508)], fill=(170, 170, 170))
    for pin in range(1, 15):
        x, y = cp(pin)
        p.d.line([P(x, y), P(566 if pin <= 7 else 634, y)], fill=(170, 170, 170), width=3 * S)
        p.text(575 if pin <= 7 else 625, y, str(pin), 11, True, fill=(230, 230, 230), anchor="lm" if pin <= 7 else "rm")
        p.pad(x, y)
    p.text(600, 472, "LM339, notch at the top", 12, True, fill=(80, 60, 30), anchor="mm")
    # Heltec V4
    p.rect(830, 110, 1095, 975, (38, 40, 46), (10, 10, 10), r=10)
    p.rect(915, 95, 1010, 122, (190, 192, 196), (90, 90, 90), r=4)
    p.text(962, 140, "antenna socket end", 10, fill=(190, 190, 190), anchor="mm")
    p.rect(915, 960, 1010, 990, (190, 192, 196), (90, 90, 90), r=8)
    p.text(962, 975, "USB-C", 11, True, fill=(40, 40, 40), anchor="mm")
    p.text(962, 520, "Heltec", 16, True, fill=WHITE, anchor="mm")
    p.text(962, 542, "WiFi LoRa 32 V4", 12, fill=(200, 200, 200), anchor="mm")
    p.rect(853, 921, 893, 957, (240, 240, 235), (120, 120, 120), r=3)
    p.text(899, 924, "BAT socket (back):", 9, True, fill=(220, 220, 220), anchor="lm")
    p.text(899, 938, "plug in, no solder", 9, fill=(220, 220, 220), anchor="lm")
    for i, n in enumerate(J3):
        y = 230 + 40 * i
        p.pad(HX, y)
        p.text(HX + 13, y, n, 12, n in ("GND", "3V3", "4", "6"), fill=(255, 230, 90) if n in ("4", "6") else (210, 210, 210))
    for i, n in enumerate(J2):
        y = 230 + 40 * i
        p.pad(1080, y)
        p.text(1067, y, n, 11, fill=(130, 130, 130), anchor="rm")


def cap(p, dim):
    col = faint((230, 160, 40)) if dim else (230, 160, 40)
    p.d.line([P(586, cy(3)), P(614, cy(3))], fill=faint((120, 120, 120)) if dim else (120, 120, 120), width=3 * S)
    p.d.ellipse([P(592, cy(3) - 8), P(608, cy(3) + 8)], fill=col, outline=(120, 80, 0), width=2 * S)



def picture(job_index, everything=False):
    if everything:
        title, note = "The whole bench board", "All five jobs together. Compare your board with this before switching on."
    else:
        title, note = JOBS[job_index][0], JOBS[job_index][1]
    p = Pic(title, note)
    base(p)
    last = len(JOBS) - 1 if everything else job_index
    for j in range(last + 1):
        dim = (j < job_index) and not everything
        if j == 1:
            cap(p, dim)
        for pts, col, dots in JOBS[j][2]:
            p.wire(pts, col, dots, dim)
    p.finish_pads()
    IMG.mkdir(parents=True, exist_ok=True)
    out = IMG / ("job_all.png" if everything else f"job{job_index + 1}.png")
    p.im.save(out)
    return out


def all_pictures():
    return [picture(i) for i in range(len(JOBS))] + [picture(0, everything=True)]


if __name__ == "__main__":
    print(all_pictures())
