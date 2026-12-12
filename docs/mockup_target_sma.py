# Mockup (Dec 11): where the 915 MHz antenna's SMA socket goes on the target box: top wall, x 45 (between the battery
# holder and the GPS clip), halfway front-to-back. Writes docs/img/mock_target_sma.png. Run with the blipr venv python.
from PIL import Image, ImageDraw, ImageFont
import os, math
W, H = 1150, 1500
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
d.text((40, 25), "Target box: hole for the 915 MHz antenna socket", fill=DARK, font=ft)

# 1. top wall from above (x right, depth down the page: back at the top)
S = 6; ox, oy = 80, 170
d.text((ox, oy - 60), "1. Top wall, seen from above", fill=DARK, font=fb)
d.rounded_rectangle([ox, oy, ox + 117 * S, oy + 30.5 * S], 18, fill=(205, 220, 200), outline=DARK, width=3)
d.text((ox + 5, oy - 30), "back (bracket side)", fill=DARK, font=f); d.text((ox + 5, oy + 30.5 * S + 4), "lid side", fill=DARK, font=f)
def hole(x, z, r, col, t):
    cx, cy = ox + x * S, oy + (30.5 - z) * S
    d.ellipse([cx - r * S, cy - r * S, cx + r * S, cy + r * S], fill="white", outline=col, width=4)
    d.text((cx - 40, cy + r * S + 6), t, fill=col, font=f)
    return cx, cy
hx, hy = hole(45, 16, 3.25, RED, "6.5 mm")
hole(95.2, 16, 6.1, DARK, "button")
d.rectangle([ox + 61.7 * S, oy + 12, ox + 78.3 * S, oy + 30.5 * S - 12], outline=GREY, width=2)
d.text((ox + 63 * S, oy + 70), "GPS clip\n(inside)", fill=GREY, font=f)
arrow(ox, oy + 30.5 * S + 70, hx, oy + 30.5 * S + 70, "45 mm", ox + 100, oy + 30.5 * S + 80)
arrow(hx, oy + 30.5 * S + 70, ox + 117 * S, oy + 30.5 * S + 70, "72 mm", hx + 180, oy + 30.5 * S + 80)
d.text((ox, oy + 30.5 * S + 120), "Halfway front-to-back, in line with the power button. Left end = the battery holder end.", fill=DARK, font=f)

# 2. inside, lid off (x right, y up)
s2 = 4.6; ox2, oy2 = 80, 620 + 30
top = oy2 + 60
d.text((ox2, oy2 - 120), "2. Inside, lid off (box standing up)", fill=DARK, font=fb)
def R(x0, y0, x1, y1, **k): d.rectangle([ox2 + x0 * s2, top + (93 - y1) * s2, ox2 + x1 * s2, top + (93 - y0) * s2], **k)
d.rounded_rectangle([ox2, top, ox2 + 117 * s2, top + 93 * s2], 14, fill=(205, 220, 200), outline=DARK, width=3)
R(2.5, 2.5, 114.5, 90.5, fill="white", outline=GREY)
for (x0, y0) in ((2.5, 2.5), (106.5, 2.5), (2.5, 82.5), (106.5, 82.5)): R(x0, y0, x0 + 8, y0 + 8, fill=GREY)
R(12, 6, 33, 80, fill=(230, 210, 120), outline=DARK); d.text((ox2 + 13 * s2, top + 50 * s2), "battery", fill=DARK, font=f)
R(34.5, 32.5, 78.5, 76.5, fill=(200, 160, 90), outline=DARK); d.text((ox2 + 42 * s2, top + 40 * s2), "perfboard", fill=DARK, font=f)
R(62, 72, 78, 90, fill=(90, 120, 90), outline=DARK); d.text((ox2 + 63 * s2, top + 6 * s2), "GPS", fill="white", font=f)
R(80.5, 2.5, 106, 53.5, fill=(60, 60, 70), outline=DARK); d.text((ox2 + 84 * s2, top + 60 * s2), "Heltec", fill="white", font=f)
for x in (49.5, 63.5): d.ellipse([ox2 + x * s2 - 12, top + 93 * s2 - 14, ox2 + x * s2 + 12, top + 93 * s2 + 4], outline=DARK, width=2)
d.text((ox2 + 40 * s2, top + 93 * s2 + 8), "jacks + USB-C (bottom wall)", fill=DARK, font=f)
cx = ox2 + 45 * s2
d.rectangle([cx - 4.5 * s2, top + 2.5 * s2, cx + 4.5 * s2, top + 6 * s2], fill=(200, 170, 60), outline=DARK)
# antenna standing up above the box
d.rectangle([cx - 5 * s2, top - 46 * s2 + 60, cx + 5 * s2, top], fill=(30, 30, 30))
# pigtail
pts = [(45, 87), (52, 80), (80, 80), (88, 62), (93, 52)]
d.line([(ox2 + x * s2, top + (93 - y) * s2) for x, y in pts], fill=RED, width=4)
d.text((ox2 + 117 * s2 + 20, top + 10), "antenna:\nstraight UP\n(7.7 in)", fill=DARK, font=f)
d.text((ox2, top + 93 * s2 + 50), "red: the 6 in pigtail, over the perfboard to the LoRa plug at the top end of the Heltec\n(the end away from its USB-C, on the side toward the back). Plug it in before the Heltec is\nscrewed down. The coiled antenna comes off.\n\nOn the frame (thin side to the shooter) the antenna stands up beside the upright. If that puts\nit in the line of fire, the same socket can go in the bottom wall with the antenna pointing down.", fill=DARK, font=f)
im.save(os.path.join(os.path.dirname(__file__), "img", "mock_target_sma.png")); print("ok")
