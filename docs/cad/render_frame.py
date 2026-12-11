# Front view of a frame with all four corner caps; argv[1] = output png, argv[2] = folder with asm_*.stl (right-hand cap)
import sys, numpy as np
from PIL import ImageDraw, ImageFont
out, A = sys.argv[1], sys.argv[2]
import importlib.util
spec = importlib.util.spec_from_file_location("rc", __file__.replace("render_frame.py", "render_cap.py"))
src = open(spec.origin).read().split("O, CV, W =")[0]          # reuse loader, box() and renderer only
g = {}; exec(src, g)
load, box, render = g["load"], g["box"], g["render"]
body, lips, cov = load(A + "/asm_body.stl"), load(A + "/asm_lips.stl"), load(A + "/asm_cover.stl")
cable = box(-45, -3, 28.8, 31.2, 4.6, 6.9)
F, WD = 300.0, 38.0
maps = {  # model (x, y) -> display (X right, Y up); the two left ones are mirror images = left-hand cap
 "TR": lambda x, y: (F - x, F - y), "TL": lambda x, y: (x, F - y),
 "BR": lambda x, y: (F - y, x),     "BL": lambda x, y: (y, x)}
def tf(t, m):
    t = t.copy(); X, Y = m(t[..., 0].copy(), t[..., 1].copy()); t[..., 0], t[..., 1] = X, Y; return t
O, CV, LP, W, K = (224, 123, 57), (240, 160, 96), (184, 95, 37), (200, 161, 101), (30, 30, 30)
parts = [(box(0, F, F - WD, F, -WD, 0), W), (box(0, F, 0, WD, -WD, 0), W),
         (box(0, WD, WD, F - WD, -WD, 0), W), (box(F - WD, F, WD, F - WD, -WD, 0), W)]
for k, m in maps.items():
    parts += [(tf(body, m), O), (tf(lips, m), LP), (tf(cov, m), CV), (tf(cable, m), K)]
eye, up, sc, cen, size = (0.18, -0.22, 1.0), (0, 1, 0), 2.55, (F / 2, F / 2, 0), (1100, 1050)
im = render(parts, eye, up, size=size, scale=sc, center=cen)
f = -np.array(eye, float); f /= np.linalg.norm(f); r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f)
P = lambda p: (size[0] / 2 + sc * (np.subtract(p, cen) @ r), size[1] / 2 - sc * (np.subtract(p, cen) @ u))
d = ImageDraw.Draw(im); fn = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 24)
fb = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 30)
d.text((20, 15), "SNAPR corner caps on all 4 corners (seen from the shooter)", fill="black", font=fb)
for txt, p, dx in [("LEFT-hand cap", (0, F, 15), 0), ("RIGHT-hand cap", (F, F, 15), -200),
                   ("LEFT-hand cap", (0, 0, 15), 0), ("RIGHT-hand cap", (F, 0, 15), -200)]:
    x, y = P(p); top = p[1] > 0
    d.text((x + dx + (10 if dx == 0 else 0), y - 85) if top else (x + (120 if dx == 0 else -320), y - 120), txt, fill="black", font=fn)
d.text((20, size[1] - 70), "Black = mic cable. Bottom caps: cable points straight down, so rain runs off.\n"
       "Top caps: cable leaves the outer side, low down. Frame not to scale.", fill="black", font=fn)
im.save(out)
