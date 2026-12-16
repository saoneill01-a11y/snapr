# Mockup (Dec 15, 2026; OK'd by Sean Dec 15; also used in the target box guide): the flat Bluetooth antenna from the Heltec kit, stuck on the inside of the
# target box's RIGHT wall beside the Heltec. The wall is bare there in the CAD (print_box.stl: x 114.5 from y 14 to 62,
# every depth), 8.6 mm from the Heltec's edge. Writes docs/img/mock_target_bt.png.
from PIL import Image, ImageDraw, ImageFont
import os, math
W, H = 1200, 1500
im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im)
def F(n, b=False):
    for p in (["/System/Library/Fonts/Supplemental/Arial Bold.ttf"] if b else []) + ["/System/Library/Fonts/Supplemental/Arial.ttf"]:
        if os.path.exists(p): return ImageFont.truetype(p, n)
    return ImageFont.load_default()
f, fb, ft = F(22), F(24, True), F(30, True)
DARK, RED, BLUE, GREY = (40, 40, 40), (210, 40, 40), (40, 90, 200), (170, 170, 170)
def arrow(x1, y1, x2, y2, t, tx, ty):
    d.line([x1, y1, x2, y2], fill=BLUE, width=3)
    for (a, b, e, g) in ((x1, y1, x2, y2), (x2, y2, x1, y1)):
        an = math.atan2(g - b, e - a)
        d.polygon([(a, b), (a + 14 * math.cos(an + .4), b + 14 * math.sin(an + .4)), (a + 14 * math.cos(an - .4), b + 14 * math.sin(an - .4))], fill=BLUE)
    d.text((tx, ty), t, fill=BLUE, font=f)
d.text((40, 25), "Target box: where the flat Bluetooth antenna goes", fill=DARK, font=ft)
ORG = (235, 130, 30)
Y0, Y1, Z0, Z1 = 15, 53, 14, 24      # the antenna: 38 x 10 mm, mm from the box's bottom and back

# 1. inside, lid off, box standing up
s2 = 6.2; ox2, top = 60, 170
d.text((40, 85), "1. Lid off, box standing up, looking in", fill=DARK, font=fb)
def P(x, y): return (ox2 + x * s2, top + (93 - y) * s2)
def R(x0, y0, x1, y1, **k):
    a, b = P(x0, y1); c, e = P(x1, y0); d.rectangle([a, b, c, e], **k)
d.rounded_rectangle([*P(0, 93), *P(117, 0)], 20, fill=(205, 220, 200), outline=DARK, width=3)
R(2.5, 2.5, 114.5, 90.5, fill="white", outline=GREY)
for (x0, y0) in ((2.5, 2.5), (106.5, 2.5), (2.5, 82.5), (106.5, 82.5)): R(x0, y0, x0 + 8, y0 + 8, fill=GREY)
R(12, 6, 33, 80, fill=(230, 210, 120), outline=DARK); d.text(P(16, 45), "battery", fill=DARK, font=f)
R(34.5, 32.5, 78.5, 76.5, fill=(200, 160, 90), outline=DARK); d.text(P(48, 56), "perfboard", fill=DARK, font=f)
R(62, 72, 78, 90, fill=(90, 120, 90), outline=DARK); d.text(P(65.5, 84), "GPS", fill="white", font=f)
R(80.5, 3.5, 106, 55.2, fill=(60, 60, 70), outline=DARK); d.text(P(85, 44), "Heltec", fill="white", font=f)
R(88.7, 58.5, 101.7, 90.5, fill=(150, 150, 160), outline=DARK); d.text(P(90, 78), "button", fill=DARK, font=f)
R(104.5, 63.5, 114.5, 72.5, fill=(200, 170, 60), outline=DARK)
d.text(P(85.5, 8), "USB-C end", fill=GREY, font=F(18))
R(112.6, Y0, 114.5, Y1, fill=ORG)
px, py = P(92, 21.5)
d.line([(px, py), P(100, 24), P(109, 23), P(113, 20)], fill=ORG, width=4)
d.ellipse([px - 9, py - 9, px + 9, py + 9], fill=(200, 170, 60), outline="white", width=2)
d.text(P(120, 46), "Flat Bluetooth\nantenna, stuck on\nthe right wall\n(seen edge-on here)", fill=ORG, font=fb)
d.text(P(120, 71), "LoRa antenna\nsocket", fill=DARK, font=f)
d.line([P(119.5, 38), P(115, 36)], fill=ORG, width=3)
d.text(P(120, 22), "Its plug goes on the small\ngold socket by the CE and\nFCC marks (faces the lid)", fill=DARK, font=f)
d.line([P(119.5, 17), (px + 12, py + 4)], fill=DARK, width=2)

# 2. the right wall seen from inside the box (back at the right, lid at the left)
S = 6.2; ox, oy = 250, 870
d.text((40, 800), "2. The right wall, seen from inside the box", fill=DARK, font=fb)
def Q(z, y): return (ox + (30.5 - z) * S, oy + (93 - y) * S)
def RQ(z0, y0, z1, y1, **k): a, b = Q(z1, y1); c, e = Q(z0, y0); d.rectangle([a, b, c, e], **k)
RQ(0, 0, 30.5, 93, fill=(205, 220, 200), outline=DARK, width=3)
for y in (2.5, 82.5): RQ(2.5, y, 30.5, y + 8, fill=GREY)
x, y = Q(16, 68); d.ellipse([x - 20, y - 20, x + 20, y + 20], fill=(200, 170, 60), outline=DARK, width=2)
RQ(Z0, Y0, Z1, Y1, fill=ORG, outline=DARK)
d.text((ox - 45, oy + 93 * S / 2), "lid", fill=DARK, font=f); d.text((ox + 30.5 * S + 12, oy + 93 * S - 30), "back", fill=DARK, font=f)
ax = ox + 30.5 * S + 80
arrow(ax, Q(0, Y1)[1], ax, Q(0, Y0)[1], "38 mm", ax + 15, Q(0, 36)[1])
arrow(ax, Q(0, Y0)[1], ax, Q(0, 0)[1], "15 mm up from\nthe bottom", ax + 15, Q(0, 12)[1])
d.text((ax + 170, oy + 10), "Nothing to drill or print again.\n\nPeel-and-stick or a little hot\nglue, and a dab of glue over\nthe tiny plug.\n\nUp and down, about halfway\nfront to back. Keep the wires\nto the Heltec off it.\n\nThe LoRa antenna stays as it is.\n\nBluetooth is off except for an\nupdate, so it can't bother\nthe mics while you shoot.", fill=DARK, font=f)
im.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "img", "mock_target_bt.png")); print("ok")
