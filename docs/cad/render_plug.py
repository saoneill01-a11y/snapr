# Close-up of the target box's TPU USB-C plug and its notches; argv[1] = output png, argv[2] = folder with asm_box*.stl
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
out, A = sys.argv[1], sys.argv[2]
src = open(__file__.replace("render_plug.py", "render_cap.py")).read().split("O, CV, W =")[0]
g = {}; sys.argv = [sys.argv[0], out, A]; exec(src.replace('body = load(A + "/asm_body.stl")', '#').replace('pb = load(CAD', '#').replace('cy = lips', '#').replace('tlip, slip', '#'), g)
load, render = g["load"], g["render"]
bx, pl = load(A + "/asm_box.stl"), load(A + "/asm_box_plug.stl")
B, G = (91, 107, 122), (40, 40, 40)
near = bx[(np.abs(bx[..., 0] - 93) < 22).all(1) & (bx[..., 1] < 12).all(1) & (bx[..., 2] < 24).all(1)]
views = [
 ("1. Left tab seen end-on (flange at the bottom): 30 deg slope", [(pl, G)], (0.05, 0.02, 1.0), (0, 1, 0), 90, (88.2, 0.9, 11)),
 ("2. The hole, looking in at an angle: a notch in each end", [(bx, B)], (0.9, -1.0, 0.25), (0, 0, 1), 40, (93.2, 1, 11)),
 ("3. Plugged in: the tabs click into the notches", [(bx, B), (pl, G)], (0.5, -1.0, 0.35), (0, 0, 1), 28, (96, 0, 11)),
]
tiles = []
for title, parts, eye, up, sc, cen in views:
    im = render(parts, eye, up, scale=sc, center=cen)
    ImageDraw.Draw(im).text((20, 15), title, fill="black", font=ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 24))
    tiles.append(im)
W_, H_ = tiles[0].size
img = Image.new("RGB", (W_ * 3, H_ + 70), "white")
for i, t in enumerate(tiles): img.paste(t, (i * W_, 70))
ImageDraw.Draw(img).text((20, 15), "Target box USB-C plug (TPU) with snap tabs: tabs stick out 0.4 mm with a 30 deg underside, notches 0.6 mm deep", fill="black", font=ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 32))
img.save(out)
