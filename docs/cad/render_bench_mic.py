"""Picture of the bench box's mic holder for the guide: img/cad_bench_mic.png. Holder and box from docs/cad/bench, the mic
board drawn from its measured sizes (Sean's photos, Dec 16: 20.8 x 13.8 x 1.6, mic 9.7 across, its middle 6.7 from the hole end)."""
import sys, numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
D = Path(__file__).resolve().parent; B = D / "bench"
src = (D / "render_cap.py").read_text().split("import os\nA =")[0]
g = {}; exec(src, g)
tail = (D / "render_cap.py").read_text(); tail = tail[tail.index("def render("):].split("\nO, CV, W =")[0]
exec(tail, g); load, box, render = g["load"], g["box"], g["render"]
hold = load(str(B / "print_bench_mic_holder.stl")) + np.array([78.5, 2.5, 2.5]); bx = load(str(B / "print_bench_box.stl"))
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
OR, GR = (240, 138, 36), (190, 208, 186)
A, Bv = [(hold, OR)] + mic(15), [(bx, GR), (hold, OR)] + mic(0)
im1 = render(A, (0.75, 1.0, 0.75), (0, 0, 1), scale=13.5, center=(78.5, 7.5, 22))
im2 = render(Bv, (-0.55, 1.0, 1.15), (0, 0, 1), scale=10.5, center=(76, 12, 12))
im3 = render([(hold, OR)], (0.7, -1.0, 0.6), (0, 0, 1), scale=17, center=(78.5, 6.5, 11))
f = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 30)
im1, im2, im3 = (im.crop((170, 110, 770, 700)) if im is not im2 else im.crop((0, 60, 900, 700)).resize((830, 590)) for im in (im1, im2, im3))
W, H = 700, 590; o = Image.new("RGB", (W * 2 + 830, H + 60), "white"); d = ImageDraw.Draw(o)
for i, (im, t) in enumerate(((im3, "1. The ring goes in the mic hole"), (im1, "2. The board slides down, mic to the wall"), (im2, "3. In the box"))):
    o.paste(im, (i * W, 60)); d.text((i * W + 30, 14), t, fill="black", font=f)
o.save(D.parent / "img" / "cad_bench_mic.png"); print(o.size)
