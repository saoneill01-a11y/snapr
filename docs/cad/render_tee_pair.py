# SNAPR bottom Ts, left and right (Dec 10); argv[1] = output png, argv[2] = folder with asm_tee*.stl
# (asm_tee.stl / asm_tee_cover.stl from snapr_pvc_tee.sc, asm_tee_left*.stl from snapr_pvc_tee_left.sc)
import sys, os, numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)) + "/"
out, A = sys.argv[1], sys.argv[2]
src = open(HERE + "render_tee.py").read().split("px, py = tube")[0]
src = src.replace('__file__.replace("render_tee.py", "render_cap.py")', repr(HERE + "render_cap.py"))
g = {"__file__": HERE + "render_tee.py"}; exec(src, g)
fit, cov, tube, render, load = g["fit"], g["cov"], g["tube"], g["render"], g["load"]
lft, lcov = load(A + "/asm_tee_left.stl"), load(A + "/asm_tee_left_cover.stl")
def rot_z180(t): t = t.copy(); t[:, :, :2] *= -1; return t
D = 300  # corner points apart (frame shortened for the picture)
O, C, P = (224, 123, 57), (58, 58, 58), (236, 236, 228)
pipe = tube([20.6, 0, 0], [1, 0, 0], D - 41.2)
right, rcov = rot_z180(fit) + [D, 0, 0], rot_z180(cov) + [D, 0, 0]
ups = [tube([x, 170, 0], [0, -1, 0], 230) for x in (0, D)]
F = lambda s: ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", s)
views = [
 ("1. From the bench: left T (new) and right T, both sleeves UP, same cover", [(lft, O), (lcov, C), (right, O), (rcov, C), (pipe, P)] + [(u, P) for u in ups], (0.0, 0.15, 1.0), (0, 1, 0), 1.7, (D / 2, 20, 0)),
 ("2. Left T: pod turned round, cable hole on the outer (left) side", [(lft, O), (lcov + np.array([0, 0, 18]), C)], (-0.6, -0.15, 0.8), (0, 1, 0), 4.6, (0, 2, 22)),
]
tiles = []
for title, parts, eye, up, sc, cen in views:
    im = render(parts, eye, up, scale=sc, center=cen)
    ImageDraw.Draw(im).text((20, 15), title, fill="black", font=F(24))
    tiles.append(im)
W_, H_ = tiles[0].size
img = Image.new("RGB", (W_ * 2, H_ + 70), "white")
for i, t in enumerate(tiles): img.paste(t, (i * W_, 70))
ImageDraw.Draw(img).text((20, 15), "SNAPR PVC bottom Ts (SolidCraft, Dec 10): a left-hand and a right-hand part", fill="black", font=ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 32))
img.save(out)
