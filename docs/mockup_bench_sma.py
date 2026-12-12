# Mockup (Dec 11): where the 915 MHz antenna's SMA socket goes on the bench box. Two views: the back wall seen from
# behind, with sizes, and the box from above with the lid off. Run with the blipr venv python; writes docs/img/mock_bench_sma.png
from PIL import Image, ImageDraw, ImageFont
import os
S = 6  # px per mm
W, H = 1100, 1420
im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im)
def F(n, b=False):
    for p in (["/System/Library/Fonts/Supplemental/Arial Bold.ttf"] if b else []) + ["/System/Library/Fonts/Supplemental/Arial.ttf", "/Library/Fonts/Arial.ttf"]:
        if os.path.exists(p): return ImageFont.truetype(p, n)
    return ImageFont.load_default()
f, fb, ft = F(22), F(24, True), F(30, True)
GREEN, DARK, RED, BLUE, GREY = (120, 150, 110), (40, 40, 40), (210, 40, 40), (40, 90, 200), (170, 170, 170)
def arrow(x1, y1, x2, y2, t, tx, ty, c=BLUE):
    d.line([x1, y1, x2, y2], fill=c, width=3)
    for (a, b, e, g) in ((x1, y1, x2, y2), (x2, y2, x1, y1)):
        import math; an = math.atan2(g - b, e - a)
        d.polygon([(a, b), (a + 14 * math.cos(an + .4), b + 14 * math.sin(an + .4)), (a + 14 * math.cos(an - .4), b + 14 * math.sin(an - .4))], fill=c)
    d.text((tx, ty), t, fill=c, font=f)
d.text((40, 25), "Bench box: hole for the 915 MHz antenna socket", fill=DARK, font=ft)

# --- view 1: back wall from behind (x = 102 at the left, x = 0 at the right) ---
ox, oy = 80, 170
d.text((ox, oy - 60), "1. Back wall, seen from behind", fill=DARK, font=fb)
d.rounded_rectangle([ox, oy, ox + 102 * S, oy + 29.5 * S], 18, fill=(205, 220, 200), outline=DARK, width=3)
hx, hy = ox + (102 - 55) * S, oy + (29.5 - 17) * S
d.ellipse([hx - 3.25 * S, hy - 3.25 * S, hx + 3.25 * S, hy + 3.25 * S], fill="white", outline=RED, width=4)
d.text((hx + 30, hy - 14), "6.5 mm hole", fill=RED, font=fb)
arrow(ox, oy + 29.5 * S + 40, hx, oy + 29.5 * S + 40, "47 mm (perfboard end)", ox + 60, oy + 29.5 * S + 50)
arrow(hx, oy + 29.5 * S + 40, ox + 102 * S, oy + 29.5 * S + 40, "55 mm (battery end)", hx + 70, oy + 29.5 * S + 50)
arrow(ox + 102 * S + 40, oy + 29.5 * S, ox + 102 * S + 40, hy, "17 mm up\nfrom the\nbottom", ox + 102 * S + 55, hy + 10)
arrow(ox + 102 * S + 40, oy, ox + 102 * S + 40, hy, "12.5 mm\ndown from\nthe rim", ox + 102 * S + 55, oy - 30)
d.text((ox, oy + 29.5 * S + 95), "Middle of the wall's height between the floor and the lid; behind the Heltec, away from the\ncorner blocks and the perfboard. The socket's nut and washer (~9 mm) clear the lid and the floor.", fill=DARK, font=f)

# --- view 2: from above, lid off (x right, y up the page = toward the back) ---
ox2, oy2 = 80, 820
d.text((ox2, oy2 - 250), "2. From above, lid off", fill=DARK, font=fb)
s2 = 4.2
def R(x0, y0, x1, y1, **k): d.rectangle([ox2 + x0 * s2, oy2 + (71 - y1) * s2, ox2 + x1 * s2, oy2 + (71 - y0) * s2], **k)
d.rounded_rectangle([ox2, oy2, ox2 + 102 * s2, oy2 + 71 * s2], 14, fill=(205, 220, 200), outline=DARK, width=3)
R(2.5, 2.5, 99.5, 68.5, fill="white", outline=GREY)
for (x0, y0) in ((2.5, 2.5), (91.5, 2.5), (2.5, 60.5), (91.5, 60.5)): R(x0, y0, x0 + 8, y0 + 8, fill=GREY)
R(5, 8, 39, 60, fill=(230, 210, 120), outline=DARK); d.text((ox2 + 9 * s2, oy2 + 35 * s2), "battery", fill=DARK, font=f)
R(42.45, 2.5, 67.95, 53.5, fill=(60, 60, 70), outline=DARK); d.text((ox2 + 44 * s2, oy2 + 40 * s2), "Heltec", fill="white", font=f)
R(71.5, 20.9, 96.9, 59, fill=(200, 160, 90), outline=DARK); d.text((ox2 + 73 * s2, oy2 + 30 * s2), "perfboard", fill=DARK, font=f)
d.text((ox2 + 40 * s2, oy2 + 71 * s2 + 8), "front: USB-C + mic", fill=DARK, font=f)
# socket + antenna out the back
cx = ox2 + 55 * s2
d.rectangle([cx - 4.5 * s2, oy2 + (71 - 68.5) * s2, cx + 4.5 * s2, oy2 + (71 - 66) * s2], fill=(200, 170, 60), outline=DARK)
d.rectangle([cx - 5 * s2, oy2 - 40 * s2, cx + 5 * s2, oy2], fill=(30, 30, 30))
d.ellipse([cx - 6 * s2, oy2 - 46 * s2, cx + 6 * s2, oy2 - 34 * s2], fill=(30, 30, 30))
d.text((cx + 40, oy2 - 40 * s2), "antenna: hinged foot, then\nfolded straight UP (7 in)", fill=DARK, font=f)
# pigtail
d.line([cx, oy2 + (71 - 66) * s2, cx + 8, oy2 + (71 - 60) * s2, cx - 12, oy2 + (71 - 56) * s2, cx, oy2 + (71 - 52) * s2], fill=RED, width=4)
d.text((ox2, oy2 + 71 * s2 + 50), "red: the 6 in pigtail, from the socket to the\nLoRa plug on the underside of the Heltec, at\nthe end away from the USB-C. Plug it in before\nthe Heltec is screwed down; coil the spare\nloosely beside the board.\n\nThe little coiled antenna comes off (not needed).\nThe flat Bluetooth antenna stays on the front wall.", fill=DARK, font=f)
im.save(os.path.join(os.path.dirname(__file__), "img", "mock_bench_sma.png"))
print("ok")
