# Mockup (Dec 11, v2 at Sean's idea): the 915 MHz antenna's SMA socket in the target box's RIGHT wall, between the
# Heltec's top end and the power button's corner, so the hinged antenna folds up or down along the box's side.
# Checked clear inside in the CAD (x 103-114.5 at y 68, z 16). Writes docs/img/mock_target_sma.png.
from PIL import Image, ImageDraw, ImageFont
import os, math
W, H = 1200, 1620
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
d.text((40, 25), "Target box: antenna socket in the right wall", fill=DARK, font=ft)
HY, HZ = 68, 16   # hole: 68 mm up from the bottom, 16 mm from the back

# 1. right wall from the right (depth across: back at the left, lid at the right; up = up)
S = 5; ox, oy = 110, 190
d.text((40, 85), "1. Right wall, seen from the right", fill=DARK, font=fb)
d.rounded_rectangle([ox, oy, ox + 30.5 * S, oy + 93 * S], 14, fill=(205, 220, 200), outline=DARK, width=3)
cx, cy = ox + HZ * S, oy + (93 - HY) * S
d.ellipse([cx - 3.25 * S, cy - 3.25 * S, cx + 3.25 * S, cy + 3.25 * S], fill="white", outline=RED, width=4)
d.text((ox + 30.5 * S + 20, cy - 12), "6.5 mm hole", fill=RED, font=fb)
d.text((ox - 5, oy + 93 * S + 6), "back      lid", fill=DARK, font=f)
arrow(ox + 30.5 * S + 200, oy + 93 * S, ox + 30.5 * S + 200, cy, "68 mm up from\nthe bottom", ox + 30.5 * S + 215, cy + 90)
arrow(ox + 30.5 * S + 200, oy, ox + 30.5 * S + 200, cy, "25 mm down\nfrom the top", ox + 30.5 * S + 215, oy + 10)
arrow(ox, oy - 25, cx, oy - 25, "16 mm", ox + 10, oy - 58)
d.text((ox + 30.5 * S + 20, cy + 30), "halfway front-to-back", fill=DARK, font=f)

# 2. inside, lid off, box standing up; antenna folded up (solid) or down (dashed)
s2 = 4.0; ox2, top = 200, 930
d.text((40, top - 90), "2. Inside, lid off (box standing up)", fill=DARK, font=fb)
def P(x, y): return (ox2 + x * s2, top + (93 - y) * s2)
def R(x0, y0, x1, y1, **k):
    a, b = P(x0, y1); c, e = P(x1, y0); d.rectangle([a, b, c, e], **k)
d.rounded_rectangle([*P(0, 93), *P(117, 0)], 14, fill=(205, 220, 200), outline=DARK, width=3)
R(2.5, 2.5, 114.5, 90.5, fill="white", outline=GREY)
for (x0, y0) in ((2.5, 2.5), (106.5, 2.5), (2.5, 82.5), (106.5, 82.5)): R(x0, y0, x0 + 8, y0 + 8, fill=GREY)
R(12, 6, 33, 80, fill=(230, 210, 120), outline=DARK); d.text(P(13, 45), "battery", fill=DARK, font=f)
R(34.5, 32.5, 78.5, 76.5, fill=(200, 160, 90), outline=DARK); d.text(P(42, 55), "perfboard", fill=DARK, font=f)
R(62, 72, 78, 90, fill=(90, 120, 90), outline=DARK); d.text(P(63, 87), "GPS", fill="white", font=f)
R(80.5, 2.5, 106, 53.5, fill=(60, 60, 70), outline=DARK); d.text(P(84, 30), "Heltec", fill="white", font=f)
R(88.7, 58.5, 101.7, 90.5, fill=(150, 150, 160), outline=DARK); d.text(P(84, 98), "button", fill=DARK, font=f)
R(104.5, HY - 4.5, 114.5, HY + 4.5, fill=(200, 170, 60), outline=DARK)
d.line([P(105, HY), P(103, 60), P(95, 54)], fill=RED, width=4)
# outside: hinge foot 40 mm out, then up (solid) or down (dashed)
R(117, HY - 5, 157, HY + 5, fill=(30, 30, 30))
R(147, HY, 157, HY + 170 * .42, fill=(30, 30, 30))
y = HY
while y > HY - 170 * .42:
    R(147, max(y - 6, HY - 170 * .42), 157, y, outline=(30, 30, 30), width=2); y -= 10
d.text(P(162, HY + 60), "fold UP\n(7 in)", fill=DARK, font=f)
d.text(P(162, HY - 55), "or DOWN\n(dashed)", fill=DARK, font=f)
d.text((40, top + 93 * s2 + 110), "The socket sits between the Heltec's top end and the corner block, beside the power button\n(about 2 mm clear of it). The red pigtail is short here: the Heltec's LoRa plug is under its top end.\nPlug it in before the Heltec is screwed down. The coiled antenna comes off.\n\nThe antenna runs along the box's side, so seen from the shooter it is hidden behind the box's\nedge as long as this RIGHT wall faces downrange (away from the shooter). Up or down: up gives\na little more range; down keeps it below the box.", fill=DARK, font=f)
im.save(os.path.join(os.path.dirname(__file__), "img", "mock_target_sma.png")); print("ok")
