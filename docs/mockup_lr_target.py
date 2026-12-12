"""Mockup: SNAPR long-range target, 24 x 36 in (the frame's sheet size), for Sean's OK. Not the print file.
Left: the target. Right: it and a Range Book Letter target at 300/600/1000 yd, blurred to what a 15x scope still shows.
Run: ~/Library/Caches/blipr-venv/bin/python docs/mockup_lr_target.py  -> docs/img/mock_lr_target.png
"""
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = Path(__file__).parent / "img" / "mock_lr_target.png"
PPI = 22                                   # mockup pixels per inch
W_IN, H_IN = 24, 36
ORANGE = (255, 110, 0)
D = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11)


def font(sz, bold=False):
    for p in (["/System/Library/Fonts/Supplemental/Arial Bold.ttf"] if bold else []) + ["/System/Library/Fonts/Supplemental/Arial.ttf"]:
        try:
            return ImageFont.truetype(p, sz)
        except OSError:
            pass
    return ImageFont.load_default()


def target(ppi):
    w, h = W_IN * ppi, H_IN * ppi
    im = Image.new("RGB", (w, h), "white")
    d = ImageDraw.Draw(im)
    cx, cy = w / 2, h / 2
    P = lambda v: v * ppi
    # faint 1 in grid for close-up checks
    for i in range(1, W_IN):
        d.line([(P(i), 0), (P(i), h)], fill=(225, 225, 225), width=1)
    for j in range(1, H_IN):
        d.line([(0, P(j)), (w, P(j))], fill=(225, 225, 225), width=1)
    # four thick bars pointing at the aim point (seen first at long range)
    bw = P(2)
    d.rectangle([cx - bw / 2, P(3.5), cx + bw / 2, cy - P(8)], fill="black")
    d.rectangle([cx - bw / 2, cy + P(8), cx + bw / 2, h - P(3.5)], fill="black")
    d.rectangle([P(1.5), cy - bw / 2, cx - P(8), cy + bw / 2], fill="black")
    d.rectangle([cx + P(8), cy - bw / 2, w - P(1.5), cy + bw / 2], fill="black")
    # the aim point: black diamond 12 in tip to tip, orange diamond 6 in, white 1 in square in the middle
    dia = lambda r, fill: d.polygon([(cx, cy - P(r)), (cx + P(r), cy), (cx, cy + P(r)), (cx - P(r), cy)], fill=fill)
    dia(6, "black")
    dia(3, ORANGE)
    d.rectangle([cx - P(0.5), cy - P(0.5), cx + P(0.5), cy + P(0.5)], fill="white")
    # corner tags 5-8 (TL, TR, BL, BR), 3 in, so a photo places the target against the mics
    t = P(3)
    for k, (x, y) in enumerate([(P(0.75), P(0.75)), (w - P(0.75) - t, P(0.75)), (P(0.75), h - P(0.75) - t), (w - P(0.75) - t, h - P(0.75) - t)]):
        tag = Image.fromarray(D.generateImageMarker(5 + k, 10 * 8)).convert("RGB").resize((int(t), int(t)), Image.NEAREST)
        im.paste(tag, (int(x), int(y)))
    # small print along the bottom
    f = font(max(10, int(ppi * 0.45)))
    d.text((cx, h - P(1.6)), "SNAPR long range  ·  24 × 36 in  ·  print at Actual size", fill=(120, 120, 120), font=f, anchor="mm")
    return im


def letter_rb(ppi):
    """A rough stand-in for a Range Book Letter target: grid, 1 in corner squares, a small red ring with a black dot."""
    w, h = int(8.5 * ppi), int(11 * ppi)
    im = Image.new("RGB", (w, h), "white")
    d = ImageDraw.Draw(im)
    for i in range(1, 9):
        d.line([(i * ppi, 0), (i * ppi, h)], fill=(200, 200, 200))
    for j in range(1, 11):
        d.line([(0, j * ppi), (w, j * ppi)], fill=(200, 200, 200))
    s = ppi
    for (x, y) in [(0.4, 0.4), (8.1 - 1, 0.4), (0.4, 10.6 - 1), (8.1 - 1, 10.6 - 1)]:
        d.rectangle([x * ppi, y * ppi, x * ppi + s, y * ppi + s], fill="black")
    cx, cy = w / 2, h / 2
    d.ellipse([cx - 1.5 * ppi, cy - 1.5 * ppi, cx + 1.5 * ppi, cy + 1.5 * ppi], fill=(240, 160, 160))
    d.ellipse([cx - 0.4 * ppi, cy - 0.4 * ppi, cx + 0.4 * ppi, cy + 0.4 * ppi], fill="black")
    return im


def far_view(yd, ppi=5):
    """Both targets side by side, zoomed in, blurred by what a 15x scope plus mirage still shows at that distance:
    the eye's ~1 arc-minute / 15 = 4 arc-seconds, plus some mirage: ~0.16 in per 100 yd."""
    blur_in = 0.0016 * yd
    big = target(ppi * 4).resize((W_IN * ppi, H_IN * ppi), Image.LANCZOS)
    small = letter_rb(ppi * 4).resize((int(8.5 * ppi), int(11 * ppi)), Image.LANCZOS)
    view = Image.new("RGB", (big.width + small.width + 30, big.height + 16), (150, 125, 95))
    view.paste(big, (8, 8))
    view.paste(small, (big.width + 22, 8 + (big.height - small.height) // 2))
    return view.filter(ImageFilter.GaussianBlur(blur_in * ppi))


T = target(PPI)
pad = 30
right_w = 230
canvas = Image.new("RGB", (pad * 3 + T.width + right_w, pad * 2 + T.height + 84), (245, 245, 245))
d = ImageDraw.Draw(canvas)
d.text((pad, 14), "SNAPR long-range target (mockup)", fill="black", font=font(22, True))
canvas.paste(T, (pad, pad + 30))
d.rectangle([pad - 1, pad + 29, pad + T.width, pad + 30 + T.height], outline=(160, 160, 160))
notes = ["24 × 36 in: the frame's sheet. One aim point in the middle (= the middle of the mics).",
         "Black diamond 12 in, orange 6 in, white 1 in square to hold on. 2 in bars point at it from far away.",
         "Corner tags 5-8: one close-up photo places the target against the mics (with the caps on).",
         "Black and white works too (the orange prints grey). About $5 as a 24 × 36 engineering print."]
for i, n in enumerate(notes):
    d.text((pad, pad + 40 + T.height + i * 16), n, fill=(60, 60, 60), font=font(13))
x0 = pad * 2 + T.width
d.text((x0, pad + 30), "Seen through a 15x scope", fill="black", font=font(16, True))
d.text((x0, pad + 50), "zoomed in; blur = what the scope and", fill=(90, 90, 90), font=font(12))
d.text((x0, pad + 64), "mirage still let you see. Right: RB Letter", fill=(90, 90, 90), font=font(12))
y = pad + 86
for yd in (300, 600, 1000):
    v = far_view(yd)
    canvas.paste(v, (x0 + 10, y))
    d.text((x0 + 10, y + v.height + 4), f"{yd} yd", fill="black", font=font(14, True))
    y += v.height + 28
OUT.parent.mkdir(exist_ok=True)
canvas.save(OUT)
print(OUT, canvas.size)
