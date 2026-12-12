# Pictures of the SNAPR target box; argv[1] = output png, argv[2] = folder with asm_box.stl, asm_box_lid.stl
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
out, A = sys.argv[1], sys.argv[2]
src = open(__file__.replace("render_box.py", "render_cap.py")).read().split("O, CV, W =")[0]
g = {}; sys.argv = [sys.argv[0], out, A]; exec(src.replace('body = load(A + "/asm_body.stl")', '#').replace('pb = load(CAD', '#').replace('cy = lips', '#').replace('tlip, slip', '#'), g)
load, box, render = g["load"], g["box"], g["render"]
bx, lid, gk = load(A + "/asm_box.stl"), load(A + "/asm_box_lid.stl"), load(A + "/asm_box_gasket.stl")
pl = load(A + "/asm_box_plug.stl")
lt = load(A + "/asm_box_lettering.stl") + np.array([0, 0, 0.02])
flip = lid.copy(); flip[..., 0] = 117 - flip[..., 0]; flip[..., 2] = 71 - flip[..., 2]
B, L, G, W = (91, 107, 122), (154, 169, 184), (40, 40, 40), (245, 240, 225)
C = (58.5, 46.5, 16)
views = [
 ("1. Closed: SNAPR and jack numbers inlaid; antenna socket hole in the right wall", [(bx, B), (gk, G), (lid, L), (lt, W)], (0.75, 0.25, 1.0), (0, 1, 0), 4.0, (58.5, 46.5, 18)),
 ("2. Exploded: box, black TPU gasket, lid", [(bx, B), (gk + np.array([0, 0, 18]), G), (lid + np.array([0, 0, 40]), L), (lt + np.array([0, 0, 40]), W)], (0.6, 0.5, 1.0), (0, 1, 0), 3.0, (58.5, 46.5, 40)),
 ("3. Inside: wider board posts, rounded corner blocks", [(bx, B)], (0.15, -0.35, 1.0), (0, 1, 0), 4.0, (58.5, 46.5, 15)),
 ("4. Bottom: raised jack numbers; black TPU plug in the USB-C hole", [(bx, B), (gk, G), (lid, L), (lt, W), (pl, G)], (0.25, -1.0, 0.1), (0, 0, 1), 6.5, (60, 0, 18)),
]
tiles = []
for title, parts, eye, up, sc, cen in views:
    im = render(parts, eye, up, scale=sc, center=cen)
    ImageDraw.Draw(im).text((20, 15), title, fill="black", font=ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 24))
    tiles.append(im)
W_, H_ = tiles[0].size
img = Image.new("RGB", (W_ * 2, H_ * 2 + 70), "white")
for i, t in enumerate(tiles): img.paste(t, ((i % 2) * W_, 70 + (i // 2) * H_))
ImageDraw.Draw(img).text((20, 15), "SNAPR target box (SolidCraft): 117 x 93 x 36 mm; box, lid (2 colors) and TPU gasket print flat, no supports", fill="black", font=ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 32))
img.save(out)
