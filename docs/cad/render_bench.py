# Pictures of the SNAPR bench box; argv[1] = output png, argv[2] = folder with asm_box.stl, asm_box_lid.stl
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
out, A = sys.argv[1], sys.argv[2]
src = open(__file__.replace("render_bench.py", "render_cap.py")).read().split("O, CV, W =")[0]
g = {}; sys.argv = [sys.argv[0], out, A]; exec(src.replace('body = load(A + "/asm_body.stl")', '#').replace('pb = load(CAD', '#').replace('cy = lips', '#').replace('tlip, slip', '#'), g)
load, box, render = g["load"], g["box"], g["render"]
bx, lid, gk = load(A + "/bench_asm_box.stl"), load(A + "/bench_asm_lid.stl"), load(A + "/bench_asm_gasket.stl")
ft = load(A + "/asm_bench_feet.stl")
lt = load(A + "/bench_asm_lettering.stl") + np.array([0, 0, 0.02])
flip = None
B, L, G, W = (91, 107, 122), (154, 169, 184), (40, 40, 40), (245, 240, 225)
views = [
 ("1. Closed: lies flat, lid up; SNAPR / BENCH inlaid in a second color", [(bx, B), (ft, G), (gk, G), (lid, L), (lt, W)], (0.45, -0.8, 0.75), (0, 0, 1), 5.0, (51, 35.5, 16)),
 ("2. Exploded, from the back: antenna socket hole, TPU feet, gasket, lid", [(ft + np.array([0, 0, -10]), G), (bx, B), (gk + np.array([0, 0, 14]), G), (lid + np.array([0, 0, 32]), L), (lt + np.array([0, 0, 32]), W)], (-0.5, 0.9, 0.9), (0, 0, 1), 3.6, (51, 35.5, 30)),
 ("3. Inside: Heltec posts, perfboard posts, corner blocks", [(bx, B)], (0.1, -0.45, 1.0), (0, 1, 0), 5.2, (51, 35.5, 10)),
 ("4. Front, from a little below: mic hole, USB-C, black TPU feet", [(bx, B), (ft, G), (gk, G), (lid, L), (lt, W)], (-0.45, -1.0, -0.22), (0, 0, 1), 5.2, (51, 35.5, 13)),
]
tiles = []
for title, parts, eye, up, sc, cen in views:
    im = render(parts, eye, up, scale=sc, center=cen)
    ImageDraw.Draw(im).text((20, 15), title, fill="black", font=ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 24))
    tiles.append(im)
W_, H_ = tiles[0].size
img = Image.new("RGB", (W_ * 2, H_ * 2 + 70), "white")
for i, t in enumerate(tiles): img.paste(t, ((i % 2) * W_, 70 + (i // 2) * H_))
ImageDraw.Draw(img).text((20, 15), "SNAPR bench box (SolidCraft): 102 x 71 x 35 mm, antenna socket at the back, TPU feet, prints flat", fill="black", font=ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 32))
img.save(out)
