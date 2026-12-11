# SNAPR PVC bottom T fitting pictures; argv[1] = output png, argv[2] = folder with asm_tee.stl / asm_tee_cover.stl
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
out, A = sys.argv[1], sys.argv[2]
src = open(__file__.replace("render_tee.py", "render_cap.py")).read().split("O, CV, W =")[0]
g = {}; sys.argv = [sys.argv[0], out, A]; exec(src.replace('body = load(A + "/asm_body.stl")', '#').replace('pb = load(CAD', '#').replace('cy = lips', '#').replace('tlip, slip', '#'), g)
load, render = g["load"], g["render"]
fit, cov = load(A + "/asm_tee.stl"), load(A + "/asm_tee_cover.stl")
cut = fit[fit[:, :, 1].max(1) < -30.5]   # the down sleeve

def tube(p0, axis, length, ro=16.7, ri=13.3, n=48):
    a = np.array(axis, float); a /= np.linalg.norm(a)
    u = np.cross(a, [0, 0, 1.0]) if abs(a[2]) < 0.9 else np.cross(a, [1.0, 0, 0]); u /= np.linalg.norm(u); v = np.cross(a, u)
    t = np.linspace(0, 2 * np.pi, n + 1); tris = []
    for r in (ro, ri):
        ring0 = [np.array(p0) + r * (np.cos(x) * u + np.sin(x) * v) for x in t]
        ring1 = [p + a * length for p in ring0]
        for i in range(n):
            tris += [[ring0[i], ring0[i + 1], ring1[i + 1]], [ring0[i], ring1[i + 1], ring1[i]]]
    for i in range(n):  # end ring
        for p in (np.array(p0) + a * length,):
            o0, o1 = p + ro * (np.cos(t[i]) * u + np.sin(t[i]) * v), p + ro * (np.cos(t[i + 1]) * u + np.sin(t[i + 1]) * v)
            i0, i1 = p + ri * (np.cos(t[i]) * u + np.sin(t[i]) * v), p + ri * (np.cos(t[i + 1]) * u + np.sin(t[i + 1]) * v)
            tris += [[o0, o1, i1], [o0, i1, i0]]
    return np.array(tris)

px, py = tube([20.6, 0, 0], [1, 0, 0], 110), tube([0, 110, 0], [0, -1, 0], 240)
O, C, P = (224, 123, 57), (58, 58, 58), (236, 236, 228)
views = [
 ("1. Bottom-left corner from the shooter: upright pipe runs straight through", [(fit, O), (cov, C), (px, P), (py, P)], (-0.35, 0.3, 1.0), (0, 1, 0), 2.6, (35, -10, 5)),
 ("2. Exploded: T fitting, mic pocket, closed cover (same as the elbows)", [(fit, O), (cov + np.array([0, 0, 22]), C)], (-0.5, 0.75, 0.85), (0, 0, 1), 3.6, (18, -18, 12)),
 ("3. From the back: flat back to print on; bolt holes in both sleeves", [(fit, O)], (0.35, -0.45, -1.0), (0, 1, 0), 3.8, (20, -20, 0)),
 ("4. From above: the upright pipe's hole goes right through", [(fit, O)], (-0.25, 1.0, 0.45), (0, 0, 1), 3.6, (18, -15, 5)),
]
tiles = []
for title, parts, eye, up, sc, cen in views:
    im = render(parts, eye, up, scale=sc, center=cen)
    ImageDraw.Draw(im).text((20, 15), title, fill="black", font=ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 24))
    tiles.append(im)
W_, H_ = tiles[0].size
img = Image.new("RGB", (W_ * 2, H_ * 2 + 70), "white")
for i, t in enumerate(tiles): img.paste(t, ((i % 2) * W_, 70 + (i // 2) * H_))
ImageDraw.Draw(img).text((20, 15), "SNAPR PVC bottom T (SolidCraft): upright pipe slides through, mic on the corner point", fill="black", font=ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 32))
img.save(out)
