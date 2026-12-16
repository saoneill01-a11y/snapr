"""Labeled picture for the target box guide: where the meter's probes go to set the mic board's gain.
Cropped from Sean's photo of the real board (Dec 15); saving the crop drops the photo's hidden data (place, date).
Run with the photo's path to make img/mic_gain.png again."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

src = ImageOps.exif_transpose(Image.open(sys.argv[1])).convert("RGB")
k = src.width / 1500
crop = src.crop([int(v * k) for v in (395, 395, 1245, 1010)]).resize((1700, 1230), Image.LANCZOS)
pad = 560
im = Image.new("RGB", (1700 + 2 * pad, 1230), "white")
im.paste(crop, (pad, 0))
d = ImageDraw.Draw(im)
f = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 46)
f2 = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 40)
at = lambda x, y: (pad + (x - 395) * 2, (y - 395) * 2)


def mark(p, box, title, text, col, r):
    x, y = at(*p)
    for w, c in ((16, "white"), (9, col)):
        d.ellipse([x - r, y - r, x + r, y + r], outline=c, width=w)
    bx, by, left = box
    ex = bx + 520 if left else bx
    sx = x - r if left else x + r
    for w, c in ((14, "white"), (8, col)):
        d.line([(ex, by + 30), (sx, y)], fill=c, width=w)
    d.text((bx, by), title, font=f, fill=col)
    d.multiline_text((bx, by + 58), text, font=f2, fill="#222", spacing=8)


mark((655, 480), (20, 70, True), "Probe 1", "the OUT pad\n(the board is upside\ndown in this photo)", "#c62828", 70)
mark((716, 705), (20, 600, True), "Gain screw", "one turn, no stop.\nTurn it until the\nmeter reads lowest", "#1565c0", 185)
mark((918, 655), (2290, 440, False), "Probe 2", "the end of the part\nmarked 223 nearest\nthe GND and VCC\nletters", "#c62828", 48)
out = Path(__file__).resolve().parent / "img" / "mic_gain.png"
im.save(out, optimize=True)
print(out, im.size)
