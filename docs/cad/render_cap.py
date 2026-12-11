import struct, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
CAD = "/Users/sean/Claude/Developer/snapr/docs/cad/wood/"
def load(p):
    b = open(p, "rb").read(); n = struct.unpack("<I", b[80:84])[0]
    a = np.frombuffer(b[84:84 + n * 50], dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    return a["v"].astype(float)
def box(x0, x1, y0, y1, z0, z1):
    c = np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)])
    q = [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    t = []
    for a,b_,c_,d in q: t += [[c[a],c[b_],c[c_]],[c[a],c[c_],c[d]]]
    return np.array(t, float)
import os
A = os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), "..", "cad", "asm") if False else sys.argv[2]
body = load(A + "/asm_body.stl"); lips = load(A + "/asm_lips.stl"); cov = load(A + "/asm_cover.stl")
pb = load(CAD + "print_body_right.stl"); plp = load(CAD + "print_lips_right.stl"); pcv = load(CAD + "print_cover_right.stl")
cy = lips.mean(1)[:, 1]
tlip, slip = lips[cy < 0], lips[cy >= 0]
def place(t, dx, dy):
    t = t.copy(); mn = t.reshape(-1, 3).min(0); t -= mn; t += np.array([dx, dy, 0]); return t
wood = np.concatenate([box(0, 90, 0, 38, -38, 0), box(0, 38, 38, 90, -38, 0)])
foam = None
def render(parts, eye, up, size=(900, 760), scale=7.0, center=(20, 20, 0), light=(0.4, -0.5, 0.75), ss=2):
    f = -np.array(eye, float); f /= np.linalg.norm(f)
    r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f)
    L = np.array(light, float); L /= np.linalg.norm(L)
    Wd, Hd = size[0] * ss, size[1] * ss
    zb = np.full((Hd, Wd), np.inf); col = np.full((Hd, Wd, 3), 255.0)
    for tri, c in parts:
        v = tri - np.array(center)
        X = Wd / 2 + scale * ss * (v @ r); Y = Hd / 2 - scale * ss * (v @ u); Z = v @ f
        nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        nl = np.linalg.norm(nrm, axis=1); nl[nl == 0] = 1; nrm /= nl[:, None]
        shade = 0.35 + 0.65 * np.abs(nrm @ L)
        for i in range(len(tri)):
            x, y, z = X[i], Y[i], Z[i]
            x0, x1 = max(int(np.floor(x.min())), 0), min(int(np.ceil(x.max())), Wd - 1)
            y0, y1 = max(int(np.floor(y.min())), 0), min(int(np.ceil(y.max())), Hd - 1)
            if x1 < x0 or y1 < y0: continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
            if abs(den) < 1e-12: continue
            w0 = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / den
            w1 = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / den
            w2 = 1 - w0 - w1
            m = (w0 >= -1e-9) & (w1 >= -1e-9) & (w2 >= -1e-9)
            if not m.any(): continue
            zz = w0 * z[0] + w1 * z[1] + w2 * z[2]
            sub = zb[y0:y1 + 1, x0:x1 + 1]
            m &= zz < sub
            sub[m] = zz[m]
            col[y0:y1 + 1, x0:x1 + 1][m] = np.array(c) * shade[i]
    img = Image.fromarray(col.astype(np.uint8)).resize(size, Image.LANCZOS)
    return img
O, CV, W = (224, 123, 57), (240, 160, 96), (200, 161, 101)
cov_up = cov + np.array([0, 0, 14])
LP = (184, 95, 37)
bed = box(-8, 112, -8, 104, -1.5, 0)
views = [
 ("1. On the frame's top-right corner, from the shooter", [(wood, W), (body, O), (lips, LP), (cov, CV)], (0.6, -0.5, 1.0), (0, -1, 0), 7.0, (20, 20, 0)),
 ("2. From behind, outside: the L-shaped lip piece", [(wood, W), (body, O), (lips, LP), (cov, CV)], (-1.0, -0.7, -0.8), (0, -1, 0), 7.0, (20, 20, 0)),
 ("3. Exploded: L lip piece (4 x M3), cover (4 x M3)", [(body, O), (lips + np.array([-6, -6, -14]), LP), (cov + np.array([0, 0, 12]), CV)], (0.9, -0.8, 0.6), (0, 0, 1), 7.0, (18, 18, 0)),
 ("4. The three parts as they print: no supports (L stands up)", [(bed, (225, 225, 225)), (place(pb, 0, 0), O), (place(pcv, 48, 0), CV), (place(plp, 8, 52), LP)], (0.6, -1.0, 1.3), (0, 0, 1), 5.6, (52, 48, 0)),
]
tiles = []
for title, parts, eye, up, sc, cen in views:
    im = render(parts, eye, up, scale=sc, center=cen)
    ImageDraw.Draw(im).text((20, 15), title, fill="black", font=ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 26))
    tiles.append(im)
W_, H_ = tiles[0].size
out = Image.new("RGB", (W_*2, H_*2 + 70), "white")
for i, t in enumerate(tiles): out.paste(t, ((i % 2) * W_, 70 + (i // 2) * H_))
ImageDraw.Draw(out).text((20, 15), "SNAPR corner cap v2: M3 screws; mic located by the cover hole", fill="black", font=ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 34))
out.save(sys.argv[1])
