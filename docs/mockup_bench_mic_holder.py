"""Mockup (Dec 16, 2026; modeled Dec 16: cad/bench/snapr_bench_mic_holder.sc): a small printed holder for the bench box's mic board, so it doesn't have to
be glued freehand. It stands on the floor with a short ring in the 6 mm mic hole, which puts it in the right place; the mic
board slides down into two grooves, wires at the top. To scale from the bench box CAD (wall, hole, Heltec, corner block,
perfboard, lid) and the mic board's drawing (20.8 x 13.8, mic's middle 6.7 from the hole end, from Sean's photos).
Writes img/mock_bench_mic_holder.png."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
Q = 2
W, H = 1900, 1500
im = Image.new("RGB", (W * Q, H * Q), "white"); d = ImageDraw.Draw(im)
A = "/System/Library/Fonts/Supplemental/Arial"
F = lambda n, b=False: ImageFont.truetype(A + (" Bold" if b else "") + ".ttf", n * Q)
DK, GY, BOX, OR, PU, SI, BK, BL = "#282828", "#aaaaaa", "#cddcc8", "#f08a24", "#6a2c91", "#c9ced6", "#3c3c46", "#285ac8"
t = lambda x, y, s, c=DK, n=23, b=False: d.multiline_text((x * Q, y * Q), s, fill=c, font=F(n, b), spacing=6 * Q)
def view(ox, oy, s, flip=True):
    P = lambda a, b: ((ox + a * s) * Q, (oy - b * s if flip else oy + b * s) * Q)
    def R(a0, b0, a1, b1, **k):
        p, q = P(a0, b0), P(a1, b1); k.setdefault("width", 2 * Q if k.get("outline") else 1)
        d.rectangle([min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1])], **k)
    return P, R
def lead(a, b, c=DK): d.line([a, (b[0] * Q, b[1] * Q)], fill=c, width=2 * Q); d.ellipse([a[0] - 5 * Q, a[1] - 5 * Q, a[0] + 5 * Q, a[1] + 5 * Q], fill=c)
t(40, 24, "Shooting bench box: a printed holder for the mic board", n=34, b=True)
t(40, 72, "Orange = the new part. It goes in the box you already have: nothing else gets printed again.", n=24)
MX, MZ, WALL, FLOOR = 78.5, 14, 2.5, 2.5
PL, GAP, DEEP, TH = 1.2, 0.6, 7.2, 1.6          # plate, plate to mic face, mic face to board back, board
face = WALL + PL + GAP; back = face + DEEP; front = back - TH
BW, BLEN, ME = 13.8, 20.8, 6.7
z0 = MZ - ME; z1 = z0 + BLEN; x0, x1 = MX - BW / 2, MX + BW / 2
HX0, HX1, YE = x0 - 2.2, x1 + 2.2, back + 1.2
# 1 from above
t(40, 130, "1. From above, lid off (the front wall at the bottom)", b=True, n=25)
P, R = view(40 - 58 * 17, 640, 17)
R(58, 0, 102, WALL, fill=BOX, outline=DK); R(99.5, 0, 102, 27, fill=BOX, outline=DK)
R(MX - 3, 0, MX + 3, WALL, fill="white", outline=DK)
R(91.5, WALL, 99.5, 10.5, fill=GY, outline=DK); R(58, 3.5, 67.9, 27, fill=BK, outline=DK); R(71.5, 20.9, 96.9, 27, fill="#c8a05a", outline=DK)
R(HX0, WALL, HX1, WALL + PL, fill=OR, outline=DK); R(MX - 2.9, .3, MX - 2, WALL, fill=OR); R(MX + 2, .3, MX + 2.9, WALL, fill=OR)
for a, b in ((HX0, x0 + 1.3), (x1 - 1.3, HX1)): R(a, WALL + PL, b, YE, fill=OR, outline=DK)
R(MX - 4.85, face, MX + 4.85, front, fill=SI, outline=DK); R(x0, front, x1, back, fill=PU, outline=DK)
R(MX - 2, back, MX + 2, back + 1.8, fill=SI, outline=DK)
t(50, 300, "Heltec", "white", b=True); t(340, 205, "small perfboard"); t(P(92, 8)[0] / Q, P(92, 8)[1] / Q, "corner\nblock", n=20)
t(P(MX - 2.3, 7.6)[0] / Q, P(MX, 7.6)[1] / Q, "mic", n=21)
lead(P(MX + 1, back + 1.2), (470, 345)); t(410, 315, "gain screw: you can still reach it", n=20)
t(250, 655, "sound comes in here", BL, 21)
# 2 side cut
t(900, 130, "2. Cut through the middle, seen from the side", b=True, n=25)
P2, R2 = view(930, 660, 14.5)
R2(0, 0, 24, FLOOR, fill=BOX, outline=DK); R2(0, 0, WALL, 29.5, fill=BOX, outline=DK)
R2(0, MZ - 3, WALL, MZ + 3, fill="white", outline=DK); R2(0, 31, 24, 34.5, fill="#e0e6ec", outline=DK); R2(2.9, 28, 4.6, 31, fill="#e0e6ec", outline=DK)
R2(0, 29.5, WALL, 31, fill="#444")
R2(WALL, FLOOR, WALL + PL, 20, fill=OR, outline=DK); R2(WALL + PL, FLOOR, YE, z0, fill=OR, outline=DK)
R2(WALL - .1, MZ - 2, WALL + PL + .1, MZ + 2, fill="white")
R2(.3, MZ - 2.9, WALL, MZ - 2, fill=OR); R2(.3, MZ + 2, WALL, MZ + 2.9, fill=OR)
R2(face, MZ - 4.85, front, MZ + 4.85, fill=SI, outline=DK); R2(front, z0, back, z1, fill=PU, outline=DK)
d.line([P2(back, z1 - 1.5), P2(back + 2.5, z1 - 1), P2(back + 5, z1 - 4), P2(back + 8, z1 - 5)], fill="#8e44ad", width=5 * Q, joint="curve")
t(1300, 172, "lid"); lead(P2(back + 5, z1 - 4), (1330, 290)); t(1335, 272, "the 3 wires come\noff at the top")
lead(P2(back - .8, 19), (1330, 385)); t(1335, 368, "mic board slides\ndown into two grooves")
lead(P2(9, 4.5), (1330, 560), OR); t(1335, 512, "foot stands on the floor,\nso the mic is at the\nright height and straight")
lead(P2(1, MZ - 2.5), (1130, 715), OR); t(950, 712, "short ring goes into the mic hole: it finds its own place", n=22)
# 3 from inside
t(40, 760, "3. From inside the box, looking at the front wall", b=True, n=25)
P3, R3 = view(40, 1345, 15)
k = lambda x: 102 - x      # seen from inside: left and right swap
R3(0, 0, 44, 29.5, fill=BOX, outline=DK); R3(2.5, FLOOR, 44, 29.5, fill="#eef4ec", outline=DK)
R3(2.5, FLOOR, 10.5, 27, fill=GY, outline=DK); R3(k(67.9), 10.5, 44, 16, fill=BK, outline=DK)
R3(k(HX1), FLOOR, k(HX0), 20, fill=OR, outline=DK)
R3(k(x1) + .8, z0, k(x0) - .8, z1, fill=PU, outline=DK); R3(k(x1), 20, k(x0), z1, fill=PU, outline=DK); R3(k(x1) + .8, 18, k(x0) - .8, 21, fill=PU)
cx, cy = P3(k(MX), MZ); r = 4.85 * 15 * Q
for a in range(0, 360, 14): d.arc([cx - r, cy - r, cx + r, cy + r], a, a + 8, fill="white", width=3 * Q)
t(cx / Q - 48, cy / Q - 26, "mic on the\nother side", "white", 20)
for i, n in enumerate(("OUT", "GND", "VCC")):
    X, Y = P3(k(MX) + (i - 1) * 2.54, z1 - 1.5); d.ellipse([X - 13 * Q, Y - 13 * Q, X + 13 * Q, Y + 13 * Q], fill="#d8b13c")
t(P3(3.1, 16)[0] / Q, P3(3, 16)[1] / Q, "corner\nblock", n=20); t(P3(36, 14.6)[0] / Q, P3(36, 14.6)[1] / Q, "Heltec", "white", 21)
lead(P3(k(MX) + 1, z1 - 1.5), (720, 900)); t(728, 882, "wires")
t(40, 1375, "Solder the wires on first, then slide the board in.", n=22)
# notes
t(900, 800, "How it goes in", b=True, n=27)
t(900, 845, "1.  Put glue or double-sided tape on the holder's flat face.\n2.  Push its ring into the mic hole, with its foot on the floor.\n3.  Slide the mic board down, mic toward the wall, until it stops.\n4.  A small dab of hot glue at the top keeps it there. Peel the dab\n     off and the board slides out again.\n\nThe foam disc isn't needed: the mic sits 0.6 mm behind the\nholder's plate, with a 4 mm hole for the sound.", n=24)
t(900, 1115, "Please measure the mic board before I make it", "#c62828", 27, True)
t(900, 1160, "A.  Width (I have 13.8 mm)\nB.  Length (I have 20.8 mm)\nC.  From the end with the two big holes to the MIDDLE of the mic\n     (I have 7.4 mm: only worked out from a photo)\nD.  Thickness of the bare purple board (I have 1.6 mm)", n=24)
t(900, 1345, "About 19 x 10 x 20 mm, plus the ring. A small, quick print with no supports.", GY, 21)
out = Path(__file__).resolve().parent / "img" / "mock_bench_mic_holder.png"
im.resize((W, H), Image.LANCZOS).save(out); print(out, "board z", z0, z1, "holder x", HX0, HX1, "y to", YE)
