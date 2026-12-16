"""Picture of the mic board going into the bench box's built-in holder: img/cad_bench_mic.png. Box from docs/cad/bench, the mic
board drawn from its measured sizes (Sean's photos, Dec 16: 20.8 x 13.8 x 1.6, mic 9.7 across, its middle 6.7 from the hole end)."""
import sys, numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
D = Path(__file__).resolve().parent; B = D / "bench"
src = (D / "render_cap.py").read_text().split("import os\nA =")[0]
g = {}; exec(src, g)
tail = (D / "render_cap.py").read_text(); tail = tail[tail.index("def render("):].split("\nO, CV, W =")[0]
exec(tail, g); load, box, render = g["load"], g["box"], g["render"]
bx = load(str(B / "print_bench_box.stl"))
def cyl(cx, cz, r, y0, y1, n=48):
    a = np.linspace(0, 2 * np.pi, n + 1); p = np.c_[cx + r * np.cos(a), cz + r * np.sin(a)]; t = []
    for i in range(n):
        (x1, z1), (x2, z2) = p[i], p[i + 1]
        t += [[[x1, y0, z1], [x2, y0, z2], [x2, y1, z2]], [[x1, y0, z1], [x2, y1, z2], [x1, y1, z1]], [[cx, y0, cz], [x1, y0, z1], [x2, y0, z2]], [[cx, y1, cz], [x1, y1, z1], [x2, y1, z2]]]
    return np.array(t, float)
def mic(up=0):
    u = np.array([0, 0, up]); z = 7.3
    return [(box(71.6, 85.4, 9.9, 11.5, z, z + 20.8) + u, (112, 50, 150)), (cyl(78.5, 14, 4.85, 4.3, 9.9) + u, (200, 205, 212)),
            (cyl(76.8, 24.0, 1.7, 11.5, 12.9) + u, (215, 215, 220))] + [(cyl(78.5 + k * 2.54, z + 19.4, .9, 11.5, 11.8) + u, (215, 178, 60)) for k in (-1, 0, 1)]
GR = (190, 208, 186)
V = dict(eye=(-0.55, 1.0, 1.05), up=(0, 0, 1), scale=11.5, size=(1050, 800))
im1 = render([(bx, GR)] + mic(17), center=(76, 10, 20), **V)
im2 = render([(bx, GR)] + mic(0), center=(76, 10, 20), **V)
f = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 34)
W, H = im1.size; o = Image.new("RGB", (W * 2 + 30, H + 60), "white"); d = ImageDraw.Draw(o)
for i, (im, t) in enumerate(((im1, "1. Slide the mic board down, mic to the wall"), (im2, "2. All the way in, wires at the top"))):
    o.paste(im, (i * (W + 30), 60)); d.text((i * (W + 30) + 20, 10), t, fill="black", font=f)
o.save(D.parent / "img" / "cad_bench_mic.png"); print(o.size)
