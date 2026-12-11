"""SNAPR case mockups (Dec 8, 2026): target box (outside + inside) and mic pod.
Pictures for Sean to check before anything is printed. Box redrawn Dec 8 to the real part sizes (v2). Sizes are first guesses from the
sellers' listings; measure the real parts before modeling.

Run: python docs/mockup_pictures.py  -> docs/img/mock_box_outside.png, mock_box_inside.png, mock_pod.png
"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

OUT = os.path.join(os.path.dirname(__file__), "img")
plt.rcParams["font.family"] = "Arial"

def cuboid(ax, x, y, z, dx, dy, dz, color, alpha=1.0, edge="#333"):
    v = np.array([[x, y, z], [x + dx, y, z], [x + dx, y + dy, z], [x, y + dy, z],
                  [x, y, z + dz], [x + dx, y, z + dz], [x + dx, y + dy, z + dz], [x, y + dy, z + dz]])
    f = [[0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4], [2, 3, 7, 6], [1, 2, 6, 5], [0, 3, 7, 4]]
    ax.add_collection3d(Poly3DCollection([v[i] for i in f], facecolors=color, edgecolors=edge,
                                         linewidths=0.6, alpha=alpha))


def cylinder(ax, cx, cy, cz, r, h, axis, color, n=28, edge="none"):
    t = np.linspace(0, 2 * np.pi, n + 1)
    a, b = r * np.cos(t), r * np.sin(t)
    if axis == "z":
        bot = np.c_[cx + a, cy + b, np.full_like(a, cz)]; top = bot + [0, 0, h]
    elif axis == "y":
        bot = np.c_[cx + a, np.full_like(a, cy), cz + b]; top = bot + [0, h, 0]
    else:
        bot = np.c_[np.full_like(a, cx), cy + a, cz + b]; top = bot + [h, 0, 0]
    sides = [[bot[i], bot[i + 1], top[i + 1], top[i]] for i in range(n)]
    ax.add_collection3d(Poly3DCollection(sides, facecolors=color, edgecolors=edge, linewidths=0.2))
    ax.add_collection3d(Poly3DCollection([top, bot], facecolors=color, edgecolors="#333", linewidths=0.5))


def setup3d(fig, pos, lim, elev, azim):
    ax = fig.add_subplot(pos, projection="3d")
    ax.set_xlim(*lim[0]); ax.set_ylim(*lim[1]); ax.set_zlim(*lim[2])
    ax.set_box_aspect([lim[i][1] - lim[i][0] for i in range(3)])
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    return ax


def note(fig, x, y, text, size=11, **kw):
    fig.text(x, y, text, fontsize=size, **kw)


# ======================= target box v2 (Dec 8, real part sizes from the sellers) =======================
# Inside layout, looking at the back wall with the lid off (x right, y down from the top wall), mm.
BAT = (7, 4, 21.2, 76.2)             # 18650 holder, standing
PERF = (32, 14, 44, 36)              # perfboard cut down from 5 x 7 cm; LM339 + 4 pots + ~8 resistors
HEL = (80, 36, 25.4, 51.7)          # Heltec V4 (no screen), USB-C end down at the bottom wall
GPS = (33, 0, 26, 7)                 # GPS module stuck flat under the top wall (size to check)
BTN_X, SMA_X = 92.7, 68              # button (above the Heltec) and antenna, in the top wall
JACK_X = (47, 61)                    # jacks: 2 x 2 square in the bottom wall (2 columns, 2 rows deep)
JACK_Z = (9, 21)                     # row centers, mm from the back wall
IN_W, IN_H, IN_D = 112, 88, 28
EAR_X = 28                           # mounting ears (top and bottom), clear of the antenna and jacks
WALL, LID = 2.5, 2.5
OUT_W, OUT_H, OUT_D = IN_W + 2 * WALL, IN_H + 2 * WALL, IN_D + WALL + LID


def box_inside():
    fig, ax = plt.subplots(figsize=(13, 10.6), dpi=150)
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_xlim(-50, OUT_W + 80); ax.set_ylim(OUT_H + 46, -58)   # y down
    fig.text(0.03, 0.955, "SNAPR target box v2: inside, lid off (mockup, to scale)", fontsize=20, weight="bold")
    fig.text(0.03, 0.927, "Real sizes from the sellers' pictures. No screen, so no window. Heltec and GPS sizes "
             "still to check on the real parts.", fontsize=12, color="#444")
    W = WALL
    def part(r, color, text, tc="white", size=10):
        x, y, w, h = r
        ax.add_patch(FancyBboxPatch((W + x, W + y), w, h, boxstyle="round,pad=0,rounding_size=1.2",
                                    fc=color, ec="#222", lw=1))
        ax.text(W + x + w / 2, W + y + h / 2, text, ha="center", va="center", color=tc, fontsize=size)
    ax.add_patch(Rectangle((0, 0), OUT_W, OUT_H, fc="#5b6b7a", ec="#222", lw=1.5))
    ax.add_patch(Rectangle((W, W), IN_W, IN_H, fc="#eef1f4", ec="#222"))
    for sx in (W + 3, OUT_W - W - 3):
        for sy in (W + 3, OUT_H - W - 3):
            ax.add_patch(Circle((sx, sy), 3, fc="#ccc", ec="#333"))
    part(BAT, "#2b5fb3", "18650\nholder\n\n76 x 21\n\n1 screw\nto the\nback", size=9.5)
    part(PERF, "#d9bf86", "perfboard ~44 x 36\nLM339 + 4 pots\n+ ~8 resistors\n(pots face the lid)", "#222", 9.5)
    part(HEL, "#222", "Heltec\nV4\n\n52 x 25\n\non 4\nposts\n~8 mm", size=9.5)
    part(GPS, "#3c8d5a", "GPS", size=9)
    # button (in the top wall, body hangs down ~32 mm with wires)
    ax.add_patch(Rectangle((W + BTN_X - 6.9, -3), 13.8, 3, fc="#c9ced3", ec="#333"))
    ax.add_patch(Rectangle((W + BTN_X - 6, W), 12, 24, fc="#c9ced3", ec="#333"))
    ax.add_patch(Rectangle((W + BTN_X - 5, W + 24), 10, 4, fc="#4a78c2", ec="#333"))
    # antenna: SMA bulkhead in the top wall, pigtail to the Heltec's socket at its top end
    ax.add_patch(Rectangle((W + SMA_X - 3.5, W), 7, 10, fc="#d4af37", ec="#333"))
    ax.plot([W + SMA_X, W + SMA_X], [-2, -40], color="#222", lw=6, solid_capstyle="round")
    ax.plot([W + SMA_X, W + SMA_X + 8, W + HEL[0] + HEL[2] - 4], [W + 10, W + 30, W + HEL[1] + 2],
            color="#888", lw=1.2, ls="--")
    ax.plot([W + 46, W + 60, W + HEL[0] + 6], [W + 7, W + 11, W + HEL[1] + 4], color="#3c8d5a", lw=1.2, ls="--")
    # jacks in the bottom wall, bodies up ~28 mm
    for i, jx in enumerate(JACK_X):
        ax.add_patch(Rectangle((W + jx - 4, W + IN_H - 16), 8, 16, fc="#d4af37", ec="#333"))
        ax.add_patch(Rectangle((W + jx - 4, W + IN_H - 24), 8, 8, fc="#222", ec="#333"))
        ax.add_patch(Rectangle((W + jx - 1, W + IN_H - 28), 2, 4, fc="#bbb", ec="#333"))
        ax.text(W + jx, OUT_H + 6, f"{i+1} ({i+3})", ha="center", fontsize=11, weight="bold")
    ax.add_patch(Rectangle((W + HEL[0] + HEL[2] / 2 - 5, OUT_H - W - 0.5), 10, 3.5, fc="#111"))

    t = dict(fontsize=10.5)
    ax.text(W + BTN_X, -12, "lit on/off\nbutton", ha="center", va="bottom", **t)
    ax.text(W + SMA_X - 4, -36, "LoRa antenna\n(screw-on, SMA)", ha="right", va="center", **t)
    ax.text(W + 30, -12, "GPS module under a\nthin spot in the top wall", ha="center", va="bottom", **t)
    ax.text(W + 54, OUT_H + 16, "jacks 1-4 in a 2 x 2 square in the bottom wall\n(3 and 4 sit right behind 1 and 2; each ~28 mm tall inside)", ha="center", va="top", **t)
    ax.text(OUT_W + 6, OUT_H - 14, "USB-C charging\nhole in the bottom\nwall (rubber plug)", ha="left", va="center", **t)
    ax.text(OUT_W + 6, 40, "Heltec's battery,\nsolar and GPS plugs\nare on its back,\nhence the posts.\n\nSpare hole here\nfor a solar lead\nlater (plugged)", ha="left", va="center", **t)
    ax.text(-6, 45, "4 lid\nscrews\nin the\ncorners", ha="right", va="center", **t)
    def dim(x1, y1, x2, y2, text, off=(0, 0), rot=0):
        ax.annotate("", (x1, y1), (x2, y2), arrowprops=dict(arrowstyle="<->", color="#c0392b", lw=1.3))
        ax.text((x1 + x2) / 2 + off[0], (y1 + y2) / 2 + off[1], text, color="#c0392b", fontsize=11,
                ha="center", va="center", rotation=rot)
    dim(0, OUT_H + 34, OUT_W, OUT_H + 34, f"{OUT_W:.0f} mm ({OUT_W/25.4:.1f} in) wide;  {OUT_D:.0f} mm ({OUT_D/25.4:.1f} in) deep with the lid", (0, 6))
    dim(-42, 0, -42, OUT_H, f"{OUT_H:.0f} mm ({OUT_H/25.4:.1f} in)", (-6, 0), 90)
    fig.savefig(os.path.join(OUT, "mock_box_inside.png"), bbox_inches="tight", pad_inches=0.3)
    plt.close(fig)


def box_outside():
    fig, ax = plt.subplots(figsize=(13, 10), dpi=150)
    ax.set_aspect("equal"); ax.axis("off")
    fig.text(0.03, 0.955, "SNAPR target box v2: outside (mockup)", fontsize=20, weight="bold")
    fig.text(0.03, 0.927, f"About {OUT_W:.0f} x {OUT_H:.0f} x {OUT_D:.0f} mm ({OUT_W/25.4:.1f} x {OUT_H/25.4:.1f} x "
             f"{OUT_D/25.4:.1f} in). Stands upright, low behind the frame; everything that plugs in points down.",
             fontsize=12, color="#444")
    body, lid, red = "#5b6b7a", "#7d8d9c", "#c0392b"
    def lab(x, y, text, tx, ty, ha="left"):
        ax.annotate(text, (x, y), (tx, ty), fontsize=11, ha=ha, va="center",
                    arrowprops=dict(arrowstyle="->", color=red, lw=1.4))
    W = WALL
    # FRONT (lid)
    ax.text(OUT_W / 2, -22, "FRONT (lid)", ha="center", weight="bold", fontsize=13)
    for z in (-14, OUT_H):
        ax.add_patch(Rectangle((EAR_X - 15, z), 30, 14, fc=body, ec="#222"))
        ax.add_patch(Circle((EAR_X, z + 7), 2.6, fc="white", ec="#222"))
    ax.add_patch(Rectangle((0, 0), OUT_W, OUT_H, fc=lid, ec="#222", lw=1.5))
    for sx in (5, OUT_W - 5):
        for sz in (5, OUT_H - 5):
            ax.add_patch(Circle((sx, sz), 2, fc="#ddd", ec="#333"))
    ax.add_patch(Rectangle((W + BTN_X - 6.9, OUT_H), 13.8, 3, fc="#c9ced3", ec="#333"))
    ax.add_patch(Rectangle((W + SMA_X - 3.5, OUT_H), 7, 6, fc="#d4af37", ec="#333"))
    ax.add_patch(Rectangle((W + SMA_X - 2.5, OUT_H + 6), 5, 46, fc="#222"))
    for jx in JACK_X:
        ax.add_patch(Rectangle((W + jx - 4, -3), 8, 3, fc="#d4af37", ec="#333"))
    ax.add_patch(Rectangle((W + HEL[0] + HEL[2] / 2 - 6, -3), 12, 3, fc="#333", ec="#111"))
    lab(EAR_X, OUT_H + 7, "Mounting ears on the back:\nscrew or zip-tie to the frame", -95, OUT_H + 32)
    lab(5, 5, "Front lid, 4 screws,\nrubber seal. Off to\nset the four levels", -95, 22)
    lab(W + SMA_X, OUT_H + 40, "LoRa antenna", OUT_W + 15, OUT_H + 45)
    lab(W + BTN_X + 3, OUT_H + 3, "Lit on/off button\n(lit = on)", OUT_W + 15, OUT_H + 14)
    lab(OUT_W / 2 + 10, OUT_H / 2, "Plain lid: no window\n(boards have no screen)", OUT_W + 15, OUT_H / 2 + 8)
    ax.annotate("", (0, -34), (OUT_W, -34), arrowprops=dict(arrowstyle="<->", color=red))
    ax.text(OUT_W / 2, -40, f"{OUT_W:.0f} mm", color=red, ha="center", fontsize=11)
    ax.annotate("", (-8, 0), (-8, OUT_H), arrowprops=dict(arrowstyle="<->", color=red))
    ax.text(-11, OUT_H / 2, f"{OUT_H:.0f} mm", color=red, ha="right", va="center", fontsize=11, rotation=90)
    # BOTTOM (looking up)
    by = -105
    ax.text(OUT_W / 2, by - 12, "BOTTOM (looking up at it)", ha="center", weight="bold", fontsize=13)
    ax.add_patch(Rectangle((0, by), OUT_W, OUT_D, fc=body, ec="#222", lw=1.5))
    ax.add_patch(Rectangle((0, by), OUT_W, LID, fc=lid, ec="#222"))
    n = 0
    for zr in JACK_Z[::-1]:                       # back wall is at the top of this view
        for jx in JACK_X:
            n += 1
            cx, cy = W + jx, by + OUT_D - W - zr
            ax.add_patch(Circle((cx, cy), 4.5, fc="#d4af37", ec="#333"))
            ax.add_patch(Circle((cx, cy), 1.8, fc="#111"))
            ax.text(cx + (7.5 if jx == JACK_X[1] else -7.5), cy, str(n), ha="center", va="center", fontsize=10, color="white", weight="bold")
    ux = W + HEL[0] + HEL[2] / 2
    ax.add_patch(FancyBboxPatch((ux - 5, by + OUT_D / 2), 10, 4, boxstyle="round,pad=0,rounding_size=1.5", fc="#111"))
    lab(W + JACK_X[0] - 4, by + OUT_D / 2, "4 mic jacks in a square\n(plug in with the\npower off)", -95, by + OUT_D / 2)
    lab(ux, by + OUT_D / 2 + 2, "USB-C charging hole\n(rubber plug)", OUT_W + 15, by + OUT_D / 2)
    ax.text(OUT_W / 2, by - 1, "lid side", ha="center", va="top", fontsize=9, color="#555")
    ax.text(OUT_W / 2, by + OUT_D + 1, "back (mounting ears)", ha="center", va="bottom", fontsize=9, color="#555")
    ax.annotate("", (OUT_W + 6, by), (OUT_W + 6, by + OUT_D), arrowprops=dict(arrowstyle="<->", color=red))
    ax.text(OUT_W + 9, by + OUT_D - 4, f"{OUT_D:.0f} mm", color=red, fontsize=11)
    ax.set_xlim(-100, OUT_W + 100); ax.set_ylim(-122, OUT_H + 62)
    fig.savefig(os.path.join(OUT, "mock_box_outside.png"), bbox_inches="tight", pad_inches=0.3)
    plt.close(fig)


# ======================= bench (receiver) box v1 (Dec 8) =======================
# Lies flat on the bench, lid up. Top view with the lid off: x right, y back from the front wall, mm (inside).
B_IN_W, B_IN_D, B_IN_H = 97, 66, 24
B_LIPO = (2, 6, 34, 52)            # JLJLUP 103450 2000 mAh flat LiPo, 10 mm thick, taped to the floor
B_HEL = (40, 2, 25.4, 51.7)        # Heltec V4, USB-C end at the front wall, LoRa socket at the back
B_PERF = (69, 30, 26, 30)          # small perfboard: LM339 (1 channel used) + 1 pot + 2-3 resistors
B_GPS = (40, 57, 26, 7)            # GPS module (size to check); on the lid's underside, faces the sky
B_JACK_X, B_BTN_Y, B_SMA_X = 76, 30, 58


def bench_box():
    W = WALL
    OW, OD = B_IN_W + 2 * W, B_IN_D + 2 * W
    OH = B_IN_H + 2.5 + 1.5 + 3.5
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(17, 8.4), dpi=150, gridspec_kw=dict(width_ratios=[1.25, 1]))
    fig.text(0.02, 0.955, "SNAPR bench (receiver) box v1: mockup, to scale", fontsize=20, weight="bold")
    fig.text(0.02, 0.885, f"About {OW:.0f} x {OD:.0f} x {OH:.0f} mm ({OW/25.4:.1f} x {OD/25.4:.1f} x {OH/25.4:.1f} in). "
             "Lies flat on the bench beside BLIPR, lid up (GPS sees the sky), mic hole toward the muzzle.\n"
             "Same build as the target box: gasket, inserts, rounded corners. Built-in mic: no jack, cable or pod.", fontsize=12, color="#444")
    red = "#c0392b"
    # ---------- inside, lid off ----------
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_xlim(-60, OW + 70); ax.set_ylim(-48, OD + 40)
    ax.set_title("Inside, lid off (looking down)", fontsize=14, weight="bold", loc="left")
    ax.add_patch(FancyBboxPatch((0, 0), OW, OD, boxstyle="round,pad=0,rounding_size=5", fc="#5b6b7a", ec="#222", lw=1.5))
    ax.add_patch(Rectangle((W, W), B_IN_W, B_IN_D, fc="#eef1f4", ec="#222"))
    for sx in (W + 4, OW - W - 4):
        for sy in (W + 4, OD - W - 4):
            ax.add_patch(Rectangle((sx - 4, sy - 4), 8, 8, fc="#9aa6b2", ec="#333"))
            ax.add_patch(Circle((sx, sy), 2, fc="#555"))
    def part(r, color, text, tc="white", size=9.5):
        x, y, w, h = r
        ax.add_patch(FancyBboxPatch((W + x, W + y), w, h, boxstyle="round,pad=0,rounding_size=1.2", fc=color, ec="#222"))
        ax.text(W + x + w / 2, W + y + h / 2, text, ha="center", va="center", color=tc, fontsize=size)
    part(B_LIPO, "#2b5fb3", "2000 mAh\nflat LiPo\n52 x 34 x 10\n\ndouble-sided\ntape")
    part(B_HEL, "#222", "Heltec\nV4\n\n52 x 25\n\non 4 posts")
    part(B_PERF, "#d9bf86", "perfboard\n~26 x 30\nLM339\n+ 1 pot", "#222")
    ax.add_patch(Rectangle((W + B_GPS[0], W + B_GPS[1]), B_GPS[2], B_GPS[3], fc="#3c8d5a", ec="#222", ls="--", alpha=0.55))
    # built-in mic: MAX4466 board hot-glued upright behind a 6 mm hole in the front wall, foam between
    ax.add_patch(Rectangle((W + B_JACK_X - 5, W), 10, 3, fc="#555", ec="#333"))            # foam windscreen
    ax.add_patch(Rectangle((W + B_JACK_X - 10, W + 3), 20, 2, fc="#1f6f3f", ec="#333"))    # mic board, edge on
    ax.add_patch(Rectangle((W + B_JACK_X - 4.9, W + 0.2), 9.8, 2.8, fc="#bbb", ec="#333"))   # capsule
    # button in the left wall, over the battery (body ~32 mm inside)
    ax.add_patch(Rectangle((-3, W + B_BTN_Y - 6.9), 3, 13.8, fc="#c9ced3", ec="#333"))
    ax.add_patch(Rectangle((W, W + B_BTN_Y - 6), 24, 12, fc="#c9ced3", ec="#333", alpha=0.85))
    ax.add_patch(Rectangle((W + 24, W + B_BTN_Y - 5), 4, 10, fc="#4a78c2", ec="#333"))
    # antenna (SMA) in the back wall
    ax.add_patch(Rectangle((W + B_SMA_X - 3.5, OD - W - 8), 7, 8, fc="#d4af37", ec="#333"))
    ax.plot([W + B_SMA_X, W + B_SMA_X], [OD + 2, OD + 34], color="#222", lw=6, solid_capstyle="round")
    # USB-C slot
    ux = W + B_HEL[0] + B_HEL[2] / 2
    ax.add_patch(Rectangle((ux - 5, -0.5), 10, 3, fc="#111"))
    t = dict(fontsize=10.5)
    def lab(x, y, text, tx, ty, ha="left"):
        ax.annotate(text, (x, y), (tx, ty), fontsize=10.5, ha=ha, va="center", arrowprops=dict(arrowstyle="->", color=red, lw=1.3))
    lab(-2, W + B_BTN_Y, "lit on/off button\nin the left wall,\nabove the battery", -58, W + B_BTN_Y + 22)
    lab(ux, 0, "USB-C charging\n(front wall)", -58, -30)
    lab(W + B_JACK_X, 0, "built-in mic: board hot-glued\nbehind a 6 mm hole in the front\nwall, foam between (no cable)", OW + 8, -30)
    lab(W + B_SMA_X + 3, OD + 22, "LoRa antenna\n(back wall)", OW + 8, OD + 28)
    lab(W + B_GPS[0] + B_GPS[2], W + B_GPS[1] + 3, "GPS module stuck\nunder the lid\n(dashed), faces\nthe sky", OW + 16, OD - 12)
    lab(OW - W - 4, W + 4, "4 corner blocks,\nheat-set inserts\nfor the lid", OW + 16, 14)
    ax.annotate("", (0, -42), (OW, -42), arrowprops=dict(arrowstyle="<->", color=red))
    ax.text(OW / 2, -46, f"{OW:.0f} mm ({OW/25.4:.1f} in)", color=red, ha="center", va="top", fontsize=11)
    ax.annotate("", (OW + 4, 0), (OW + 4, OD), arrowprops=dict(arrowstyle="<->", color=red))
    ax.text(OW + 6, OD / 2 - 6, f"{OD:.0f} mm", color=red, ha="left", va="center", fontsize=11, rotation=90)
    ax.text(OW / 2, -10, "FRONT", ha="center", fontsize=10, color="#555")
    # ---------- outside, front ----------
    ax2.set_aspect("equal"); ax2.axis("off")
    ax2.set_title("Outside: front wall, and the lid from above", fontsize=14, weight="bold", loc="left")
    ax2.set_xlim(-30, OW + 30); ax2.set_ylim(-20, OD + OH + 40)
    # front wall view at the bottom
    ax2.add_patch(FancyBboxPatch((0, 0), OW, OH - 3.5, boxstyle="round,pad=0,rounding_size=2", fc="#5b6b7a", ec="#222"))
    ax2.add_patch(Rectangle((0, OH - 5), OW, 1.5, fc="#222"))
    ax2.add_patch(Rectangle((0, OH - 3.5), OW, 3.5, fc="#7d8d9c", ec="#222"))
    ax2.add_patch(FancyBboxPatch((ux - 5, 2.5 + 8 + 1.6 - 1.5), 10, 3.4, boxstyle="round,pad=0,rounding_size=1.5", fc="#111"))
    ax2.add_patch(Circle((W + B_JACK_X, 16), 3, fc="#222", ec="#111")); ax2.add_patch(Circle((W + B_JACK_X, 16), 2.2, fc="#555", ec="none"))
    ax2.text(W + B_JACK_X + 8, 16, "MIC", va="center", fontsize=9, color="white", weight="bold")
    ax2.add_patch(Rectangle((-3, 18 - 6.9), 3, 13.8, fc="#c9ced3", ec="#333"))
    ax2.text(OW / 2, -8, f"front wall, {OH:.0f} mm tall", ha="center", fontsize=10, color="#555")
    ax2.text(ux, 22, "USB-C", ha="center", fontsize=9, color="white")
    # lid from above
    y0 = OH + 14
    ax2.add_patch(FancyBboxPatch((0, y0), OW, OD, boxstyle="round,pad=0,rounding_size=5", fc="#7d8d9c", ec="#222", lw=1.5))
    for sx in (W + 4, OW - W - 4):
        for sy in (y0 + W + 4, y0 + OD - W - 4):
            ax2.add_patch(Circle((sx, sy), 1.8, fc="#ddd", ec="#333"))
    ax2.text(OW / 2, y0 + OD * 0.62, "SNAPR", ha="center", va="center", fontsize=30, weight="black", color="#f2ead8")
    ax2.text(OW / 2, y0 + OD * 0.33, "BENCH", ha="center", va="center", fontsize=13, weight="bold", color="#f2ead8")
    ax2.add_patch(Rectangle((W + B_SMA_X - 2.5, y0 + OD), 5, 34, fc="#222"))
    ax2.text(OW / 2, y0 - 6, "lid from above: SNAPR + BENCH inlaid in a second color", ha="center", va="center", fontsize=10, color="#555")
    fig.savefig(os.path.join(OUT, "mock_bench_box.png"), bbox_inches="tight", pad_inches=0.3)
    plt.close(fig)


# ======================= mic pod =======================
PB_L, PB_W = 20.8, 13.8       # MAX4466 board, from the seller's drawing (Dec 8); 7.5 mm thick with the mic
MIC_X = 7.4                   # mic center from the board's top (hole) end, scaled from the seller's photo
POD_L, POD_W, POD_H = 36, 20, 11
EAR = 12                      # ear length each side


def pod():
    fig = plt.figure(figsize=(13, 8.6), dpi=150)
    fig.text(0.03, 0.95, "SNAPR mic pod (mockup)", fontsize=20, weight="bold")
    fig.text(0.03, 0.915, f"About {POD_L} x {POD_W} x {POD_H} mm plus the mic nose. One for each corner of the "
             "frame (4) and one spare.", fontsize=12, color="#444")
    # --- top view ---
    ax = fig.add_axes([0.02, 0.10, 0.48, 0.76])
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_xlim(-38, 62); ax.set_ylim(-EAR - 26, POD_W + EAR + 22)
    ax.set_title("From above", fontsize=13, loc="left")
    shell = "#e07b39"; red = "#c0392b"
    mx, my = MIC_X + 3, POD_W / 2
    ax.add_patch(Rectangle((mx - 6, -EAR), 12, POD_W + 2 * EAR, fc=shell, ec="#222"))
    for yc in (-EAR / 2, POD_W + EAR / 2):
        ax.add_patch(Circle((mx, yc), 2.3, fc="white", ec="#222"))
    ax.add_patch(Rectangle((0, 0), POD_L, POD_W, fc="#f09a5c", ec="#222", lw=1.3))
    for sy in (4, POD_W - 4):
        ax.add_patch(Circle((POD_L - 4, sy), 1.1, fc="#888", ec="#333"))
    ax.add_patch(Circle((mx, my), 7.5, fc="#3a3a3a", ec="#111", alpha=0.9))
    ax.add_patch(Rectangle((POD_L, my - 3), 6, 6, fc="#555", ec="#222"))
    ax.plot([POD_L + 6, 60], [my, my], color="#111", lw=3)
    ax.plot([mx, mx], [-EAR / 2, POD_W + EAR / 2], color=red, lw=0.8, ls="--")
    def lab(x, y, text, tx, ty, ha="left"):
        ax.annotate(text, (x, y), (tx, ty), fontsize=11, ha=ha, va="center",
                    arrowprops=dict(arrowstyle="->", color=red, lw=1.3))
    lab(mx - 5, my + 5, "Foam cover\nover the mic", -36, POD_W + 14)
    lab(mx, -EAR / 2, "Ear holes: screw to the frame.\nThe mic is exactly halfway\nbetween them, so measuring\nthe holes gives its position", -36, -EAR - 14)
    lab(POD_L - 4, POD_W - 4, "Lid, 2 small screws", 26, POD_W + 14)
    lab(POD_L + 10, my, "Cable to the box", 40, -12)
    ax.annotate("", (mx - 10, -EAR / 2), (mx - 10, POD_W + EAR / 2), arrowprops=dict(arrowstyle="<->", color=red))
    ax.text(mx - 12, -EAR / 2 + 3, f"{POD_W + EAR:.0f} mm\nbetween\nholes", color=red, fontsize=10, ha="right")

    # --- cutaway side view ---
    ax2 = fig.add_axes([0.53, 0.12, 0.45, 0.72])
    ax2.set_aspect("equal"); ax2.axis("off")
    ax2.set_xlim(-10, 62); ax2.set_ylim(-16, 30)
    ax2.set_title("Cut through the middle (side view)", fontsize=13, loc="left")
    w = 1.6
    ax2.add_patch(Rectangle((0, 0), POD_L, POD_H, fc="#e07b39", ec="#222"))
    ax2.add_patch(Rectangle((w, w), POD_L - 2 * w, POD_H - 2 * w, fc="white", ec="#222", lw=0.6))
    ax2.add_patch(Rectangle((0, POD_H - 2), POD_L, 2, fc="#f09a5c", ec="#222"))
    bx0 = MIC_X + 3 - MIC_X
    ax2.add_patch(Rectangle((bx0, 2.5), PB_L, 1.6, fc="#6a3fb5", ec="#222"))          # board
    ax2.text(bx0 + PB_L / 2 + 3, 1.0, "mic board (purple)", fontsize=9, ha="center", va="center")
    ax2.add_patch(Rectangle((MIC_X + 3 - 5, 4.1), 10, 4.5, fc="#bbb", ec="#222"))   # capsule
    ax2.add_patch(Rectangle((MIC_X + 3 - 6, POD_H), 1, 2.5, fc="#f09a5c", ec="#222"))
    ax2.add_patch(Rectangle((MIC_X + 3 + 5, POD_H), 1, 2.5, fc="#f09a5c", ec="#222"))
    ax2.add_patch(FancyBboxPatch((MIC_X + 3 - 7.5, POD_H - 0.5), 15, 12, boxstyle="round,pad=0,rounding_size=5",
                                 fc="#3a3a3a", ec="#111", alpha=0.85))
    ax2.text(MIC_X + 3, POD_H + 6, "foam", color="white", ha="center", fontsize=10)
    ax2.add_patch(Rectangle((POD_L, POD_H / 2 - 2.5), 6, 5, fc="#555", ec="#222"))
    ax2.plot([bx0 + PB_L, POD_L - 4, POD_L + 20], [3.3, POD_H / 2, POD_H / 2], color="#111", lw=2.5)
    ax2.add_patch(Rectangle((POD_L - 6, POD_H / 2 - 3), 1.5, 6, fc="#ddd", ec="#333"))
    ax2.text(POD_L - 5, -3, "zip tie", fontsize=9.5, ha="center")
    ax2.text(POD_L + 13, POD_H / 2 + 2.5, "aux cable to the box", fontsize=10, ha="center")
    ax2.text(MIC_X + 3, -3, "gain screw: turn to\nminimum before closing", fontsize=9.5, ha="center", va="top")

    def dim(x1, y1, x2, y2, text, off):
        ax2.annotate("", (x1, y1), (x2, y2), arrowprops=dict(arrowstyle="<->", color="#c0392b", lw=1.2))
        ax2.text((x1 + x2) / 2 + off[0], (y1 + y2) / 2 + off[1], text, color="#c0392b", fontsize=10.5, ha="center")
    dim(0, -10, POD_L, -10, f"{POD_L} mm", (0, -3.5))
    dim(-3, 0, -3, POD_H, f"{POD_H}", (-3, 4))
    fig.text(0.53, 0.06, "The foam windscreens have an 8 mm hole; they stretch over the 12 mm collar round the mic.\n"
             "Board 20.8 x 13.8 x 7.5 mm (seller's drawing); two M2 holes at the mic end hold it in place.",
             fontsize=10.5, color="#444")
    fig.savefig(os.path.join(OUT, "mock_pod.png"), bbox_inches="tight", pad_inches=0.3)
    plt.close(fig)


# ======================= corner caps (pods that locate on the frame corners) =======================
# One cap fits any square-cornered wood: it only touches the front face and the two outside edges.
CAP = 50            # cap's front plate, square
LIP = 15            # side lips: shorter than a 1x2's 19 mm thickness, so they fit every common size
MIC_IN = 15         # mic center from both outside edges, set by the cap (not the wood)
WOODS = [("1x2 on edge", 19), ("1x2 flat or 2x2", 38), ("2x4", 89)]   # name, face width toward the shooter (mm)


def corner_caps():
    red, wood, cap, foam = "#c0392b", "#c8a165", "#e07b39", "#3a3a3a"
    fig = plt.figure(figsize=(14, 10.4), dpi=150)
    fig.text(0.03, 0.955, "SNAPR corner caps (mockup)", fontsize=20, weight="bold")
    fig.text(0.03, 0.925, "Each mic pod is built into a cap that pushes onto a corner of the frame. The same cap "
             "fits any square-cornered wood, and there's no measuring to put the mics on.", fontsize=12, color="#444")

    # ---- whole frame, front view ----
    STOCK = 38
    ax = fig.add_axes([0.02, 0.06, 0.42, 0.80]); ax.set_aspect("equal"); ax.axis("off")
    W, H = 1000, 1000
    ax.set_title("The whole frame, from the shooter", fontsize=13, loc="left")
    for r in [(0, 0, W, STOCK), (0, H - STOCK, W, STOCK), (0, 0, STOCK, H), (W - STOCK, 0, STOCK, H)]:
        ax.add_patch(Rectangle(r[:2], r[2], r[3], fc=wood, ec="#7a5a2a"))
    ax.add_patch(Rectangle((STOCK, STOCK), W - 2 * STOCK, H - 2 * STOCK, fc="#f6f6f2", ec="none"))
    ax.add_patch(Rectangle((W / 2 - 150, H / 2 - 150), 300, 300, fc="white", ec="#999"))
    for rr in (120, 80, 40):
        ax.add_patch(Circle((W / 2, H / 2), rr, fc="none", ec="#333"))
    ax.text(W / 2, H / 2 - 190, "paper target", ha="center", fontsize=10, color="#555")
    for cx in (0, W):
        for cy in (0, H):
            sx = -1 if cx == 0 else 1; sy = -1 if cy == 0 else 1
            ax.add_patch(Rectangle((cx if sx < 0 else cx - CAP, cy if sy < 0 else cy - CAP), CAP, CAP,
                                   fc=cap, ec="#222"))
            ax.add_patch(Circle((cx - sx * MIC_IN, cy - sy * MIC_IN), 9, fc=foam, ec="#111"))
            ox, oy = cx + sx * 22, cy + sy * 22
            ax.plot([cx - sx * MIC_IN, ox], [cy - sy * MIC_IN, oy], color="#111", lw=2.2, zorder=3)
            ax.plot([ox, ox], [oy, -45], color="#111", lw=2.2, zorder=3)
    ax.text(W / 2, -80, "cables come out the outer corner and run down the outside of the frame to the box", ha="center", fontsize=9.5, color="#333")
    ax.annotate("", (0, -120), (W, -120), arrowprops=dict(arrowstyle="<->", color=red, lw=1.4))
    ax.text(W / 2, -160, "frame width (type it in once)", color=red, ha="center", fontsize=11)
    ax.annotate("", (-70, 0), (-70, H), arrowprops=dict(arrowstyle="<->", color=red, lw=1.4))
    ax.text(-100, H / 2, "frame height", color=red, ha="center", va="center", fontsize=11, rotation=90)
    ax.annotate("cap + mic on\neach corner", (W - 30, H - 30), (W - 260, H + 120), fontsize=11,
                arrowprops=dict(arrowstyle="->", color=red, lw=1.4))
    ax.text(W / 2, -240, f"Every mic is {MIC_IN} mm in from both outside edges, whatever the wood,\n"
            f"so mic spacing = frame size minus {2 * MIC_IN} mm.", ha="center", fontsize=10.5, color="#444")
    ax.set_xlim(-160, W + 60); ax.set_ylim(-300, H + 200)

    # ---- same cap on three woods (top-left corner, front) ----
    fig.text(0.47, 0.865, "Same cap, three kinds of wood (top-left corner, from the front)", fontsize=13)
    for i, (name, face) in enumerate(WOODS):
        a = fig.add_axes([0.46 + i * 0.13, 0.52, 0.12, 0.32]); a.set_aspect("equal"); a.axis("off")
        a.add_patch(Rectangle((0, -150), face, 150, fc=wood, ec="#7a5a2a"))
        a.add_patch(Rectangle((0, -face), 150, face, fc=wood, ec="#7a5a2a"))
        a.plot([face, face], [-face, -150], color="#7a5a2a", lw=0.8, zorder=0.5)
        a.add_patch(Rectangle((0, -CAP), CAP, CAP, fc=cap, ec="#222", lw=1.3))
        a.add_patch(Rectangle((-3, -CAP), 3, CAP + 3, fc="#b85f25", ec="#222"))
        a.add_patch(Rectangle((-3, 0), CAP + 3, 3, fc="#b85f25", ec="#222"))
        a.add_patch(Circle((MIC_IN, -MIC_IN), 7.5, fc=foam, ec="#111"))
        a.plot([MIC_IN, -8, -8], [-MIC_IN, 8, -150], color="#111", lw=2.2, zorder=3)          # cable: out the corner, down the outside
        a.plot([CAP * 0.6, CAP * 0.6], [7, -9], color="#555", lw=2.4, zorder=4)              # screw in the top lip
        a.plot([-7, 9], [-CAP * 0.6, -CAP * 0.6], color="#555", lw=2.4, zorder=4)            # screw in the side lip
        if i == 0:
            a.annotate("screws (top and side lips:\nuse either or both)", (CAP * 0.6, 7), (40, 32), fontsize=10,
                       arrowprops=dict(arrowstyle="->", color=red))
            a.annotate("", (9, -CAP * 0.6), (70, 26), arrowprops=dict(arrowstyle="->", color=red))
            a.annotate("cable out the corner,\naway from the target", (-8, -100), (30, -110), fontsize=10,
                       arrowprops=dict(arrowstyle="->", color=red))
        a.text(75, -168, name, ha="center", fontsize=13, weight="bold")
        a.text(75, -186, f"{face} mm wide", ha="center", fontsize=10, color="#555")
        a.set_xlim(-15, 155); a.set_ylim(-195, 45)

    # ---- side view (cut through the corner) ----
    a3 = fig.add_axes([0.47, 0.19, 0.22, 0.30]); a3.set_aspect("equal"); a3.axis("off")
    a3.set_title("From the side (a 1x2, the thinnest)", fontsize=12, loc="left")
    T = 19
    a3.add_patch(Rectangle((0, -80), T, 80, fc=wood, ec="#7a5a2a"))
    a3.add_patch(Rectangle((-4, -CAP), 4, CAP + 4, fc=cap, ec="#222"))
    a3.add_patch(Rectangle((-4, 0), LIP + 4, 4, fc=cap, ec="#222"))
    a3.add_patch(Rectangle((-14, -MIC_IN - 9), 10, 18, fc=cap, ec="#222"))
    a3.add_patch(FancyBboxPatch((-26, -MIC_IN - 7.5), 12, 15, boxstyle="round,pad=0,rounding_size=5",
                                fc=foam, ec="#111"))
    a3.plot([LIP - 5, LIP - 5], [4, -6], color="#555", lw=2.5)
    a3.text(-30, -MIC_IN, "shooter\nthis way", fontsize=10, ha="right", va="center")
    a3.annotate(f"lip only {LIP} mm,\nso it fits a 1x2", (LIP / 2, 4), (20, 28), fontsize=10.5,
                arrowprops=dict(arrowstyle="->", color=red))
    a3.annotate("screw hole here\nand in the side lip", (LIP - 5, -4), (30, -30), fontsize=10.5, arrowprops=dict(arrowstyle="->", color=red))
    a3.set_xlim(-80, 70); a3.set_ylim(-95, 45)

    fig.text(0.72, 0.52, "How it works", fontsize=14, weight="bold")
    fig.text(0.72, 0.13,
             "1. Push a cap onto each corner:\n    plate on the front, lips on the\n    two outside edges. Screw\n    through either lip, or both.\n"
             "2. Measure the frame's outside\n    width and height once and type\n    them in. The program knows\n"
             "    where all four mics are.\n"
             "3. Any size frame, any square\n    wood: same caps.\n"
             "4. Check the frame is square: the\n    two diagonals should match\n    within a few mm.\n"
             "5. Cables leave the outer corner\n    and run down the outside of\n    the frame, away from shots.\n"
             "6. Round PVC pipe: an adapter\n    later.",
             fontsize=11, va="bottom")
    fig.savefig(os.path.join(OUT, "mock_corner_caps.png"), bbox_inches="tight", pad_inches=0.3)
    plt.close(fig)


# ======================= PVC corner fittings (Dec 8) =======================
PIPE_OD, BORE, PWALL = 33.4, 34.0, 3.5      # 1" Sch 40 PVC is 33.4 mm (1.315") outside
SOD = BORE + 2 * PWALL                      # sleeve outside, 41 mm
BLK, SLV, BOLT_AT = SOD, 40, 40             # corner block 41 square; sleeves 40 long; bolt 40 mm from the corner point

def pvc_corners():
    red, pvc, fit, foam, pipe_in = "#c0392b", "#f4f4f0", "#e07b39", "#3a3a3a", "#d9d9d2"
    fig = plt.figure(figsize=(14, 10.4), dpi=150)
    fig.text(0.03, 0.955, "SNAPR PVC corner fittings (mockup)", fontsize=20, weight="bold")
    fig.text(0.03, 0.925, "For a 1\" PVC pipe frame: the fittings ARE the corners (in place of store elbows), "
             "with the mic pod built in, right on the corner point.", fontsize=12, color="#444")

    # ---- whole frame ----
    ax = fig.add_axes([0.02, 0.06, 0.40, 0.80]); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("The whole frame, from the shooter", fontsize=13, loc="left")
    W = H = 1000; r = PIPE_OD / 2; h = BLK / 2
    for x0, y0, dx, dy in [(0, 0, W, 0), (0, H, W, 0), (0, 0, 0, H), (W, 0, 0, H)]:
        if dy == 0: ax.add_patch(Rectangle((x0, y0 - r), dx, 2 * r, fc=pvc, ec="#999"))
        else: ax.add_patch(Rectangle((x0 - r, y0), 2 * r, dy, fc=pvc, ec="#999"))
    ax.add_patch(Rectangle((W / 2 - 150, H / 2 - 150), 300, 300, fc="white", ec="#999"))
    for rr in (120, 80, 40): ax.add_patch(Circle((W / 2, H / 2), rr, fc="none", ec="#333"))
    ax.text(W / 2, H / 2 - 190, "paper target", ha="center", fontsize=10, color="#555")
    for cx in (0, W):
        for cy in (0, H):
            sx = 1 if cx == 0 else -1; sy = 1 if cy == 0 else -1
            ax.add_patch(Rectangle((cx - h, cy - h), BLK, BLK, fc=fit, ec="#222"))
            ax.add_patch(Rectangle((cx + (h if sx > 0 else -h - SLV), cy - SOD / 2), SLV, SOD, fc=fit, ec="#222"))
            ax.add_patch(Rectangle((cx - SOD / 2, cy + (h if sy > 0 else -h - SLV)), SOD, SLV, fc=fit, ec="#222"))
            ax.add_patch(Circle((cx, cy), 10, fc=foam, ec="#111", zorder=4))
    ax.plot([0, -45, -45], [0, -45, -60], color="#111", lw=2.2, zorder=3)
    ax.annotate("", (0, -110), (W, -110), arrowprops=dict(arrowstyle="<->", color=red, lw=1.4))
    ax.text(W / 2, -145, "frame size = pipe center to center (type it in once)", color=red, ha="center", fontsize=11)
    ax.annotate("fitting + mic\non each corner", (W - 10, H - 10), (W - 300, H + 120), fontsize=11,
                arrowprops=dict(arrowstyle="->", color=red, lw=1.4))
    ax.text(W / 2, -265, "Each mic sits exactly where the pipe center lines meet.\n"
            "Cut each pipe 41 mm shorter than the frame size: it stops\ninside the fitting, so the frame comes out right.",
            ha="center", fontsize=10.5, color="#444")
    ax.set_xlim(-120, W + 80); ax.set_ylim(-340, H + 200)

    # ---- one corner, front (top-left corner) ----
    a = fig.add_axes([0.44, 0.45, 0.27, 0.42]); a.set_aspect("equal"); a.axis("off")
    a.set_title("One corner, from the front (top-left)", fontsize=12, loc="left")
    L = h + SLV
    a.add_patch(Rectangle((h, -SOD / 2), SLV + 45, SOD, fc="none", ec="none"))
    a.add_patch(Rectangle((h, -PIPE_OD / 2), SLV + 45, PIPE_OD, fc=pipe_in, ec="#999", zorder=0))      # pipe across
    a.add_patch(Rectangle((-PIPE_OD / 2, -h - SLV - 45), PIPE_OD, SLV + 45, fc=pipe_in, ec="#999", zorder=0))  # pipe down
    a.add_patch(Rectangle((-h, -h), BLK, BLK, fc=fit, ec="#222"))
    a.add_patch(Rectangle((h, -SOD / 2), SLV, SOD, fc=fit, ec="#222", alpha=0.92))
    a.add_patch(Rectangle((-SOD / 2, -h - SLV), SOD, SLV, fc=fit, ec="#222", alpha=0.92))
    a.plot([h, h], [-PIPE_OD / 2, PIPE_OD / 2], color="#555", lw=1, ls="--")
    a.plot([-PIPE_OD / 2, PIPE_OD / 2], [-h, -h], color="#555", lw=1, ls="--")
    a.add_patch(Rectangle((-13, -19), 26.5, 38.5, fc="#cf6a2c", ec="#222", zorder=3))                 # pod
    a.add_patch(Circle((0, 0), 7.5, fc=foam, ec="#111", zorder=4))
    for bx, by in [(BOLT_AT, 0), (0, -BOLT_AT)]:
        a.add_patch(Circle((bx, by), 4, fc="#555", ec="#111", zorder=4))
    a.plot([-6, -h - 14, -h - 14], [6, h + 14, h + 30], color="#111", lw=2.2, zorder=5)
    a.annotate("mic pod on the\ncorner point", (5, 6), (-10, 62), fontsize=10, arrowprops=dict(arrowstyle="->", color=red))
    a.annotate("bolt / screw hole\nin each sleeve", (BOLT_AT + 3, 3), (BOLT_AT + 10, 45), fontsize=10,
               arrowprops=dict(arrowstyle="->", color=red))
    a.annotate("and here", (-4, -BOLT_AT), (-h - 60, -BOLT_AT - 4), fontsize=10, arrowprops=dict(arrowstyle="->", color=red))
    a.annotate("pipe stops here\n(dashed)", (h, -12), (h + 25, -55), fontsize=10, arrowprops=dict(arrowstyle="->", color=red))
    a.annotate("cable out the\nouter corner", (-h - 14, h + 20), (-h - 75, h + 2), fontsize=10, arrowprops=dict(arrowstyle="->", color=red))
    a.set_xlim(-h - 85, L + 50); a.set_ylim(-L - 50, h + 70)

    # ---- cut through a sleeve at the bolt: two ways to fix it ----
    for i, (title, bolt) in enumerate([("Fix it: bolt right through", True), ("or: M4 screw into pre-drilled PVC", False)]):
        b = fig.add_axes([0.44 + i * 0.14, 0.08, 0.13, 0.30]); b.set_aspect("equal"); b.axis("off")
        b.set_title(title, fontsize=11, loc="left")
        b.add_patch(Circle((0, 0), SOD / 2, fc=fit, ec="#222"))
        b.add_patch(Circle((0, 0), BORE / 2, fc="white", ec="#222"))
        b.add_patch(Circle((0, 0), PIPE_OD / 2, fc=pipe_in, ec="#777"))
        b.add_patch(Circle((0, 0), PIPE_OD / 2 - 3.4, fc="white", ec="#777"))
        if bolt:
            b.add_patch(Rectangle((-2, -SOD / 2 - 4), 4, SOD + 8, fc="#666", ec="#111", zorder=3))
            b.add_patch(Rectangle((-5, SOD / 2), 10, 3.5, fc="#444", ec="#111", zorder=3))
            b.add_patch(Rectangle((-4, -SOD / 2 - 4), 8, 4, fc="#444", ec="#111", zorder=3))
            b.text(0, -SOD / 2 - 13, "M4 x 50 bolt + nylon\nlock nut (or #8)", ha="center", fontsize=9, va="top")
        else:
            b.add_patch(Rectangle((-2, SOD / 2 - 3.5 - 14), 4, 18, fc="#666", ec="#111", zorder=3))
            b.add_patch(Rectangle((-5, SOD / 2), 10, 3.5, fc="#444", ec="#111", zorder=3))
            b.text(0, -SOD / 2 - 13, "drill the pipe 3.3 mm,\nM4 x 20 screw", ha="center", fontsize=9, va="top")
        b.text(0, SOD / 2 + 9, "shooter side", ha="center", fontsize=9, color="#555")
        b.set_xlim(-32, 32); b.set_ylim(-48, 36)

    fig.text(0.74, 0.86, "How it works", fontsize=14, weight="bold")
    fig.text(0.74, 0.36,
             "1. Four fittings + four lengths of\n    1\" PVC (Sch 40, 33.4 mm outside).\n"
             "    Cut pipe = frame size - 41 mm.\n"
             "2. Push the pipes in until they stop.\n"
             "3. Fix each sleeve: a bolt right\n    through, or drill the PVC and\n    use an M4 screw (one per sleeve\n"
             "    is plenty; both if you like).\n"
             "4. Type in the frame size (pipe\n    center to center) once.\n"
             "5. Same pod and cover as the\n    wood caps; the mic is on the\n    corner point.\n"
             "6. All four corners are the same\n    part (cable out the outer corner).\n"
             "7. Prints lying on its back (flat\n    back), supports in the bores.",
             fontsize=11, va="bottom")
    fig.text(0.74, 0.30, f"Sleeve: {BORE:.0f} mm bore, {PWALL} mm wall\n({SOD:.0f} mm outside), {SLV} mm long.\n"
             f"Hole 4.5 mm, {BOLT_AT} mm from the corner.", fontsize=10, color="#555", va="top")
    fig.savefig(os.path.join(OUT, "mock_pvc_corners.png"), bbox_inches="tight", pad_inches=0.3)
    plt.close(fig)


def bench_perf():
    """Bench box with a bigger perfboard (mockup, Dec 9): 10 x 15 holes instead of 26 x 30 mm, so the rails, the
    LM339 socket and the pot fit with the corner screws clear. Box coordinates from snapr_bench_box.sc (outer corner
    at 0,0; front wall at y = 0)."""
    red, gray = "#c0392b", "#888"
    P = 2.54
    NC, NR = 10, 15                                  # holes across / front to back
    BW, BH = NC * P, NR * P                          # 25.4 x 38.1 mm
    BX, BY = 71.5, 20.9                              # board's front-left corner in the box
    MH = [(3, 3), (BW - 3, 3), (3, BH - 3), (BW - 3, BH - 3)]     # corner screw holes, 3 mm in

    def H(c, r):                                     # hole centre, board mm; row 0 at the back edge
        return (P / 2 + P * c, BH - P / 2 - P * r)

    WC = {"red": "#d62728", "org": "#f28e1c", "blk": "#222", "pur": "#8e44ad", "grn": "#2ca02c", "blu": "#1f5fbf"}

    def board(ax, ox, oy, detail):
        def T(pt): return (ox + pt[0], oy + pt[1])
        def line(pts, col, lw, ls="-", z=5, under=False):
            xs, ys = zip(*[T(q) for q in pts])
            if not under:
                ax.plot(xs, ys, color="#555", lw=lw + 1.6, solid_capstyle="round", zorder=z)
            ax.plot(xs, ys, color=col, lw=lw, ls=ls, solid_capstyle="round", dash_capstyle="round", zorder=z + 0.1)
        ax.add_patch(Rectangle(T((0, 0)), BW, BH, fc="#d9bf86", ec="#8a6a2a", lw=1.2, zorder=2))
        for c in range(NC):
            for r in range(NR):
                ax.add_patch(Circle(T(H(c, r)), 0.42 if detail else 0.3, fc="#a88a52", ec="none", zorder=3))
        for m in MH:
            ax.add_patch(Circle(T(m), 3.5, fc="#9aa3ad", ec="#555", lw=0.8, ls="--", alpha=0.45, zorder=2.5))
            ax.add_patch(Circle(T(m), 1.0, fc="white", ec="#333", lw=0.8, zorder=6))
        lw = 3.2 if detail else 1.6
        # rails on top (bare wire)
        for (c0, c1, r, col) in ((2, 6, 1, WC["red"]), (0, 9, 3, WC["org"]), (2, 7, 14, WC["blk"])):
            line([H(c0 - 0.35, r), H(c1 + 0.35, r)], col, lw)
        # LM339 socket and chip, notch toward the back
        x0, x1 = H(4, 0)[0] - 1.3, H(7, 0)[0] + 1.3
        y0, y1 = H(0, 11)[1] - 2.1, H(0, 5)[1] + 2.1
        ax.add_patch(Rectangle(T((x0, y0)), x1 - x0, y1 - y0, fc="#444", ec="#111", lw=0.8, zorder=7))
        cx = (x0 + x1) / 2
        ax.add_patch(Rectangle(T((cx - 3.2, y0 + 0.6)), 6.4, y1 - y0 - 1.2, fc="#1b1b1b", ec="#000", lw=0.6, zorder=8))
        ax.add_patch(Circle(T((cx, y1 - 0.6)), 1.1, fc="#444", ec="none", zorder=9))     # notch
        for i in range(7):
            for c in (4, 7):
                ax.add_patch(Circle(T(H(c, 5 + i)), 0.5, fc="#d4af37", ec="#7a5a00", lw=0.5, zorder=9))
        # pot, legs in a column left of the chip
        px = H(1, 0)[0]
        ax.add_patch(Rectangle(T((px - 2.42, H(0, 10)[1] - 2.2)), 4.84, 9.53, fc="#2a5bd7", ec="#123", lw=0.8, zorder=7))
        ax.add_patch(Circle(T((px, H(0, 8)[1] + 1.0)), 1.2, fc="#d4af37", ec="#7a5a00", lw=0.6, zorder=8))
        if not detail:
            return
        # under the board (copper side): dashed
        line([H(7, 7), H(7, 14)], WC["blk"], 2.0, "--", under=True)            # pins 12..8 and on to the GND rail
        line([H(4, 10), H(4, 11), H(7, 11)], WC["blk"], 2.0, "--", under=True) # pins 6-7, pin 7 to pin 8
        line([H(1, 10), H(4, 10)], WC["blk"], 2.0, "--", under=True)           # pot bottom leg to pin 6
        line([H(1, 9), H(4, 9)], WC["grn"], 2.0, "--", under=True)             # pot middle leg to pin 5
        line([H(1, 8), H(1, 3)], WC["org"], 2.0, "--", under=True)             # pot top leg to the 3V3 rail
        line([H(4, 7), H(7, 7)], "#b5651d", 1.6, "--", under=True)             # capacitor pin 3 - pin 12
        ax.add_patch(Rectangle(T((H(5.5, 7)[0] - 1.3, H(0, 7)[1] - 0.9)), 2.6, 1.8, fc="#e08a2c", ec="#7a4a10",
                               lw=0.6, alpha=0.8, zorder=6))
        # wires on top: solid
        line([H(3, 7), H(2, 7), H(2, 1)], WC["red"], 2.4, z=11)                # pin 3 to BAT+
        line([H(3, 6), (-7, H(0, 6)[1])], WC["blu"], 2.4, z=11)                # pin 2 to Heltec 4
        line([H(3, 8), (H(3, 0)[0], -6)], WC["pur"], 2.4, z=11)                # mic OUT to pin 4
        for (c, r) in ((3, 6), (3, 7), (3, 8)):
            line([H(c, r), H(c + 0.4, r)], ["", "", "", "", "", "", WC["blu"], WC["red"], WC["pur"]][r], 2.4, z=11)
        # pin numbers
        for i in range(7):
            x, y = T(H(4, 5 + i)); ax.text(x + 1.1, y, str(i + 1), color="white", fontsize=7.5, va="center", zorder=10)
            x, y = T(H(7, 5 + i)); ax.text(x - 1.1, y, str(14 - i), color="white", fontsize=7.5, va="center",
                                           ha="right", zorder=10)

    fig = plt.figure(figsize=(17, 7.6), dpi=150)
    fig.suptitle("Bench box: a bigger perfboard (mockup, Dec 9)", fontsize=17, weight="bold", x=0.02, ha="left", y=0.995)
    fig.text(0.02, 0.925, "Board 10 x 15 holes (about 25 x 38 mm) instead of 26 x 30 mm. The box stays the same; "
             "only its four perfboard posts move.", fontsize=12, color="#444")

    # ---------- the box, lid off ----------
    ax = fig.add_axes([0.02, 0.05, 0.50, 0.83]); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("Inside the box, lid off (real size relative to each other)", fontsize=13, weight="bold", loc="left")
    ax.add_patch(FancyBboxPatch((0, 0), 102, 71, boxstyle="round,pad=0,rounding_size=5", fc="#5b6b7a", ec="#222", lw=1.5))
    ax.add_patch(Rectangle((2.5, 2.5), 97, 66, fc="#eef1f4", ec="#222", lw=1))
    for (x, y) in ((2.5, 2.5), (91.5, 2.5), (2.5, 60.5), (91.5, 60.5)):
        ax.add_patch(Rectangle((x, y), 8, 8, fc="#5b6b7a", ec="#222", lw=0.8))
        ax.add_patch(Circle((x + 4, y + 4), 2, fc="#c9a227", ec="#6b5200", lw=0.6))
    ax.add_patch(FancyBboxPatch((4.5, 8.5), 34, 52, boxstyle="round,pad=0,rounding_size=2", fc="#2b5fb3", ec="#123"))
    ax.text(21.5, 34.5, "2000 mAh\nflat LiPo", ha="center", va="center", color="white", fontsize=10, weight="bold")
    ax.add_patch(Circle((9, 32.5), 7.5, fc="none", ec="white", lw=1.2, ls="--"))
    ax.text(18, 32.5 - 12, "button\n(left wall,\nabove the LiPo)", color="white", fontsize=7.5, ha="center")
    ax.add_patch(FancyBboxPatch((42.5, 2.5), 25.4, 51.7, boxstyle="round,pad=0,rounding_size=1.5", fc="#26282e", ec="#000"))
    for (x, y) in ((48.2, 20.0), (62.2, 20.0), (48.2, 49.0), (62.2, 49.0)):
        ax.add_patch(Circle((x, y), 3.5, fc="#6c7680", ec="#222", lw=0.6))
    ax.add_patch(Rectangle((49.2, 0), 12, 4, fc="#bbb", ec="#555", lw=0.8))
    ax.text(55.2, 34, "Heltec\nV4", ha="center", va="center", color="white", fontsize=10, weight="bold")
    # mic behind the front wall: foam, capsule, board (seen from above)
    ax.add_patch(Rectangle((73.5, 2.5), 10, 3, fc="#cfcfcf", ec="#777", lw=0.6))
    ax.add_patch(Rectangle((73.6, 5.5), 9.8, 5, fc="#333", ec="#000", lw=0.6))
    ax.add_patch(Rectangle((68.5, 10.5), 20, 1.6, fc="#6a2c91", ec="#3b1452", lw=0.6))
    ax.add_patch(Rectangle((74, 12.1), 9, 2, fc="#555", ec="#222", lw=0.5))
    ax.add_patch(Circle((78.5, 1.2), 2.6, fc="#222", ec="none"))
    # old board (dashed red) and its posts
    ax.add_patch(Rectangle((70.5, 30.5), 26, 30, fc="none", ec=red, lw=1.8, ls="--", zorder=20))
    for (x, y) in ((75.5, 36.5), (91.5, 36.5), (75.5, 54.5), (91.5, 54.5)):
        ax.plot([x - 1.6, x + 1.6], [y - 1.6, y + 1.6], color=red, lw=1.6, zorder=21)
        ax.plot([x - 1.6, x + 1.6], [y + 1.6, y - 1.6], color=red, lw=1.6, zorder=21)
    board(ax, BX, BY, detail=False)

    def lab(x, y, text, tx, ty, ha="left", col="#222"):
        ax.annotate(text, (x, y), (tx, ty), fontsize=10, ha=ha, va="center", color=col,
                    arrowprops=dict(arrowstyle="->", color=col, lw=1.2))
    lab(96.5, 60.5, "old board 26 x 30 (dashed):\ntoo short for the rails,\nchip and pot", 106, 74, col=red)
    lab(96.9, 40, "new board 10 x 15 holes\n(about 25 x 38 mm): 3.6 mm\nfrom the Heltec, 2.6 mm\nfrom the wall", 106, 44)
    lab(BX + MH[1][0] + 3.5, BY + MH[1][1], "posts move: 4 screws\n3 mm in from the board's\ncorners, 19.4 x 32.1 mm apart\n(old ones: red x)", 106, 20)
    lab(78.5, 14, "mic: 7 mm clear\nof the board", 106, 4)
    ax.text(51, -7, "FRONT WALL (USB-C, mic hole): faces the muzzle", ha="center", fontsize=10, color="#555", weight="bold")
    ax.set_xlim(-4, 150); ax.set_ylim(-12, 82)

    # ---------- the board, close up ----------
    a2 = fig.add_axes([0.60, 0.05, 0.39, 0.83]); a2.set_aspect("equal"); a2.axis("off")
    a2.set_title("The new board, close up (seen from above)", fontsize=13, weight="bold", loc="left")
    board(a2, 0, 0, detail=True)

    def lab2(x, y, text, tx, ty, ha="left", col="#222"):
        a2.annotate(text, (x, y), (tx, ty), fontsize=9, ha=ha, va="center", color=col,
                    arrowprops=dict(arrowstyle="->", color=col, lw=1.0))
    lab2(H(6.4, 1)[0], H(0, 1)[1], "BAT+ rail", 29, 39.5, col=WC["red"])
    lab2(H(9.3, 3)[0], H(0, 3)[1], "3V3 rail", 29, 33.5, col="#c06a00")
    lab2(H(7.3, 14)[0], H(0, 14)[1], "GND rail (now at the front)", 29, 2, col=WC["blk"])
    lab2(H(7, 5)[0] + 1.6, H(0, 5)[1] + 2, "LM339, notch toward\nthe back (as before)", 29, 27)
    lab2(H(7, 9)[0], H(0, 9)[1], "pins 8-12: one bare wire\nunderneath, on down to\nthe GND rail", 29, 17)
    lab2(H(1, 10)[0] - 2.4, H(0, 10)[1] - 1.5, "pot: its 3 legs wired\nunderneath (dashed):\nto 3V3, pin 5, pin 6", -14, 4, ha="left")
    lab2(H(5.5, 7)[0], H(0, 7)[1] - 1, "100 nF capacitor\nunderneath, pin 3 to 12", 29, 9.5)
    a2.text(-7.6, H(0, 6)[1], "to Heltec 4", ha="right", va="center", fontsize=9, color=WC["blu"])
    a2.text(H(3, 0)[0], -7.2, "from the mic OUT", ha="center", va="top", fontsize=9, color=WC["pur"])
    a2.text(-7.6, H(0, 1)[1], "button NO,\nHeltec lead red", ha="right", va="center", fontsize=8, color="#555")
    a2.text(-7.6, H(0, 3)[1], "Heltec 3V3,\nmic VCC", ha="right", va="center", fontsize=8, color="#555")
    a2.text(BW / 2, -11.5, "GND rail: LiPo -, button -, Heltec lead black, Heltec GND, mic GND", ha="center",
            fontsize=8, color="#555")
    a2.annotate("", (0, BH + 2), (BW, BH + 2), arrowprops=dict(arrowstyle="<->", color="#222", lw=1))
    a2.text(BW / 2, BH + 3, "10 holes, 25.4 mm", ha="center", fontsize=9)
    a2.annotate("", (-2, 0), (-2, BH), arrowprops=dict(arrowstyle="<->", color="#222", lw=1))
    a2.text(-2.6, BH * 0.62, "15 holes\n38.1 mm", ha="right", va="center", fontsize=9)
    a2.text(-14, -16.5, "Solid = wire on top.  Dashed = wire underneath (copper side).  Grey circles = the posts "
            "under the screws: keep those holes free.", fontsize=8.5, color="#444")
    a2.set_xlim(-15, 52); a2.set_ylim(-18, 45)
    fig.savefig(os.path.join(OUT, "mock_bench_perf.png"), bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)


def target_perf():
    """Target box with a bigger perfboard (mockup, Dec 10): 17 x 17 holes (cut to 44 x 44 mm) instead of 17 x 14, so
    the rails, the LM339 socket and the four pots fit with the corner screws clear. Box coordinates from
    snapr_target_box.sc (outer corner at 0,0; jack/USB-C wall at y = 0; seen from the lid)."""
    red, P = "#c0392b", 2.54
    NC, NR = 17, 17
    BW = BH = 44.0                                   # 17 holes, edges sanded to 44 mm
    M0 = (BW - (NC - 1) * P) / 2                     # first hole centre 1.68 mm in from the edge
    BX, BY = 34.5, 76.5 - BH                         # top edge stays at y 76.5; grows toward the jacks
    MH = [(3, 3), (BW - 3, 3), (3, BH - 3), (BW - 3, BH - 3)]     # posts 38 x 38 apart
    WC = {"red": "#d62728", "org": "#f28e1c", "blk": "#222", "pur": "#8e44ad", "grn": "#2ca02c", "blu": "#1f5fbf",
          "yel": "#d4a017"}
    L, R, TOP = 7, 10, 6                             # socket pin columns; pins 1 and 14 on row 6 (notch at the top)

    def H(c, r):                                     # hole centre, board mm; row 0 at the top edge (GPS side)
        return (M0 + P * c, BH - M0 - P * r)

    def pin(n):
        return (L, TOP + n - 1) if n <= 7 else (R, TOP + 14 - n)

    POTS = [(4, 10, "P1"), (4, 14, "P2"), (13, 13, "P3"), (13, 9, "P4")]   # (column, middle-leg row, name)

    def board(ax, ox, oy, detail):
        def T(pt): return (ox + pt[0], oy + pt[1])

        def line(pts, col, lw, ls="-", z=5, under=False):
            xs, ys = zip(*[T(H(*a)) for a in pts])
            if not under:
                ax.plot(xs, ys, color="#555", lw=lw + 1.6, solid_capstyle="round", zorder=z)
            ax.plot(xs, ys, color=col, lw=lw, ls=ls, solid_capstyle="round", dash_capstyle="round", zorder=z + 0.1)
        ax.add_patch(Rectangle(T((0, 0)), BW, BH, fc="#d9bf86", ec="#8a6a2a", lw=1.2, zorder=2))
        for c in range(NC):
            for r in range(NR):
                ax.add_patch(Circle(T(H(c, r)), 0.42 if detail else 0.3, fc="#a88a52", ec="none", zorder=3))
        for m in MH:
            ax.add_patch(Circle(T(m), 3.5, fc="#9aa3ad", ec="#555", lw=0.8, ls="--", alpha=0.45, zorder=2.5))
            ax.add_patch(Circle(T(m), 1.0, fc="white", ec="#333", lw=0.8, zorder=6))
        lw = 3.2 if detail else 1.6
        # rails on top (bare wire): BAT+ along the top, 3V3 as one bent wire (a U), GND along the bottom
        line([(3.65, 1), (12.35, 1)], WC["red"], lw)
        line([(2, 12.3), (2, 3), (15, 3), (15, 11.3)], WC["org"], lw)
        line([(2.65, 16), (13.35, 16)], WC["blk"], lw)
        # LM339 socket and chip, notch at the top
        x0, x1 = H(L, 0)[0] - 1.3, H(R, 0)[0] + 1.3
        y0, y1 = H(0, TOP + 6)[1] - 2.1, H(0, TOP)[1] + 2.1
        al = 0.6 if detail else 1.0
        ax.add_patch(Rectangle(T((x0, y0)), x1 - x0, y1 - y0, fc="#444", ec="#111", lw=0.8, alpha=al, zorder=7))
        cx = (x0 + x1) / 2
        ax.add_patch(Rectangle(T((cx - 3.2, y0 + 0.6)), 6.4, y1 - y0 - 1.2, fc="#1b1b1b", ec="#000", lw=0.6,
                               alpha=al, zorder=8))
        ax.add_patch(Circle(T((cx, y1 - 0.6)), 1.1, fc="#888", ec="none", zorder=9))
        for n in range(1, 15):
            ax.add_patch(Circle(T(H(*pin(n))), 0.5, fc="#d4af37", ec="#7a5a00", lw=0.5, zorder=9))
        # pots: legs in a column, brass screw at the top
        for (c, m, name) in POTS:
            px, py = H(c, m)
            ax.add_patch(Rectangle(T((px - 2.42, py - 4.77)), 4.84, 9.53, fc="#2a5bd7", ec="#123", lw=0.8,
                                   alpha=0.55 if detail else 1.0, zorder=7))
            ax.add_patch(Circle(T((px, py + 3.6)), 0.9, fc="#d4af37", ec="#7a5a00", lw=0.6, zorder=8))
            if detail:
                for k in (-1, 0, 1):
                    ax.add_patch(Circle(T(H(c, m + k)), 0.5, fc="#c8c8c8", ec="#555", lw=0.5, zorder=9))
                ax.text(*T((px + 1.3, py - 3.4)), name, color="white", fontsize=9, ha="center", va="center",
                        weight="bold", zorder=9)
        if not detail:
            return
        u = dict(under=True, z=8.5)
        # under the board (copper side): dashed
        line([(4, 9), (4, 4), (9, 4), (9, 16)], WC["blk"], 2.0, "--", **u)    # P1 GND, across, the GND spine
        line([(13, 8), (9, 8)], WC["blk"], 2.0, "--", **u)                    # P4 GND and pin 12 to the spine
        line([(4, 15), (4, 16)], WC["blk"], 2.0, "--", **u)                   # P2 GND to the GND rail
        line([(13, 14), (13, 16)], WC["blk"], 2.0, "--", **u)                 # P3 GND to the GND rail
        line([(4, 11), (4, 13)], WC["org"], 2.0, "--", **u)                   # P1 + P2 3V3 ends
        line([(4, 12), (2, 12)], WC["org"], 2.0, "--", **u)                   # ... to the 3V3 rail
        line([(13, 10), (13, 12)], WC["org"], 2.0, "--", **u)                 # P4 + P3 3V3 ends
        line([(13, 11), (15, 11)], WC["org"], 2.0, "--", **u)                 # ... to the 3V3 rail
        line([(4, 10), (7, 10)], WC["grn"], 2.0, "--", **u)                   # P1 middle to pin 5
        line([(4, 14), (5, 14), (5, 12), (7, 12)], WC["grn"], 2.0, "--", **u) # P2 middle to pin 7
        line([(13, 9), (10, 9)], WC["grn"], 2.0, "--", **u)                   # P4 middle to pin 11
        line([(13, 13), (12, 13), (12, 11), (10, 11)], WC["grn"], 2.0, "--", **u)  # P3 middle to pin 9
        for (a, b) in (((7, 6), (6, 6)), ((7, 7), (6, 7)), ((7, 8), (6, 8)), ((7, 9), (6, 9)), ((7, 11), (6, 11)),
                       ((10, 6), (11, 6)), ((10, 7), (11, 7)), ((10, 10), (11, 10)), ((10, 12), (11, 12))):
            line([a, b], "#666", 2.0, "--", **u)                              # each pin to the hole beside it
        cxa, cya = H(8.5, 8)
        ax.add_patch(Rectangle(T((cxa - 1.5, cya - 0.9)), 3.0, 1.8, fc="#e08a2c", ec="#7a4a10", lw=0.6, alpha=0.9,
                               zorder=8.4))                                   # 100 nF, pin 3 to pin 12, copper side
        # wires on top: solid
        t = dict(z=11)
        line([(6, 8), (5.2, 8), (5.2, 1)], WC["red"], 2.4, **t)               # pin 3 up to BAT+
        line([(6, 7), (5.6, 7), (5.6, 4.3), (18.6, 4.3)], WC["blu"], 2.0, **t)   # pin 2 -> Heltec 6
        line([(6, 6), (6, 4.85), (18.6, 4.85)], WC["yel"], 2.0, **t)          # pin 1 -> Heltec 45
        line([(11, 6), (11, 5.4), (18.6, 5.4)], WC["blu"], 2.0, **t)          # pin 14 -> Heltec 3
        line([(11, 7), (11.6, 7), (11.6, 5.95), (18.6, 5.95)], WC["yel"], 2.0, **t)  # pin 13 -> Heltec 4
        line([(15, 10.2), (18.6, 10.2)], WC["org"], 2.0, **t)                 # Heltec 3V3 onto the 3V3 rail
        line([(6, 9), (5.85, 9), (5.85, 18.3)], WC["pur"], 2.0, **t)          # mic 1 (jack 1 tip)
        line([(6, 11), (6.2, 11), (6.2, 18.3)], WC["pur"], 2.0, **t)          # mic 2
        line([(11, 12), (10.85, 12), (10.85, 18.3)], WC["pur"], 2.0, **t)     # mic 3
        line([(11, 10), (11.2, 10), (11.2, 18.3)], WC["pur"], 2.0, **t)       # mic 4
        line([(2, 12.3), (2, 18.3)], WC["org"], 2.0, **t)                     # jack rings
        line([(8, 16), (8, 18.3)], WC["blk"], 2.0, **t)                       # jack sleeves
        for n in range(1, 15):
            x, y = T(H(*pin(n)))
            if n <= 7:
                ax.text(x + 1.0, y, str(n), color="white", fontsize=7.5, va="center", zorder=10)
            else:
                ax.text(x - 1.0, y, str(n), color="white", fontsize=7.5, va="center", ha="right", zorder=10)

    fig = plt.figure(figsize=(14, 17.2), dpi=150)
    fig.text(0.02, 0.985, "Target box: a bigger perfboard (mockup, Dec 10)", fontsize=18, weight="bold", va="top")
    fig.text(0.02, 0.966, "Board 17 x 17 holes (cut to 44 x 44 mm) instead of 17 x 14. The box stays the same: the "
             "board grows down toward the jacks,\nand only its two lower posts move (8 mm down).", fontsize=12.5,
             color="#444", va="top")

    # ---------- the box, lid off ----------
    ax = fig.add_axes([0.01, 0.50, 0.98, 0.43]); ax.set_aspect("equal"); ax.axis("off")
    ax.text(-4, 104, "1. Inside the box, lid off, seen from the lid side (to scale)", fontsize=14, weight="bold")
    ax.add_patch(FancyBboxPatch((0, 0), 117, 93, boxstyle="round,pad=0,rounding_size=5", fc="#5b6b7a", ec="#222",
                                lw=1.5))
    ax.add_patch(Rectangle((2.5, 2.5), 112, 88, fc="#eef1f4", ec="#222", lw=1))
    for (x, y) in ((2.5, 2.5), (106.5, 2.5), (2.5, 82.5), (106.5, 82.5)):
        ax.add_patch(Rectangle((x, y), 8, 8, fc="#5b6b7a", ec="#222", lw=0.8))
        ax.add_patch(Circle((x + 4, y + 4), 2, fc="#c9a227", ec="#6b5200", lw=0.6))
    ax.add_patch(FancyBboxPatch((12, 8.4), 21.2, 76.2, boxstyle="round,pad=0,rounding_size=2", fc="#2b2b2e",
                                ec="#000"))
    ax.add_patch(FancyBboxPatch((14, 14), 17.2, 65, boxstyle="round,pad=0,rounding_size=7", fc="#2b5fb3", ec="#123"))
    ax.text(22.6, 46.5, "18650 holder", ha="center", va="center", color="white", fontsize=10, weight="bold",
            rotation=90)
    ax.add_patch(Rectangle((2.5, 32.5), 5.5, 28, fc="#c9ced3", ec="#888", lw=0.6))
    ax.add_patch(Rectangle((3.9, 35.7), 2, 21.6, fc="#1f7a3a", ec="#0b3d1c", lw=0.6))
    ax.add_patch(FancyBboxPatch((80.5, 2.5), 25.4, 51.7, boxstyle="round,pad=0,rounding_size=1.5", fc="#26282e",
                                ec="#000"))
    for (x, y) in ((86.2, 20.0), (100.2, 20.0), (86.2, 49.0), (100.2, 49.0)):
        ax.add_patch(Circle((x, y), 3.5, fc="#6c7680", ec="#222", lw=0.6))
    ax.add_patch(Rectangle((87.2, 0), 12, 4, fc="#bbb", ec="#555", lw=0.8))
    ax.text(93.2, 33, "Heltec\nV4", ha="center", va="center", color="white", fontsize=11, weight="bold")
    ax.add_patch(Rectangle((89.2, 66.5), 12, 24, fc="#b8bcc2", ec="#555", lw=0.8))
    ax.add_patch(Rectangle((59.7, 84.9), 20.6, 5.6, fc="#c9ced3", ec="#888", lw=0.6))
    ax.add_patch(Rectangle((62, 86.4), 16, 1.7, fc="#1f7a3a", ec="#0b3d1c", lw=0.6))
    for x in (49.5, 63.5):
        ax.add_patch(Rectangle((x - 3.8, 2.5), 7.6, 16, fc="#9a9ca0", ec="#444", lw=0.8))
        for dx in (-2.2, 0, 2.2):
            ax.plot([x + dx, x + dx], [18.5, 26.5], color="#c9a227", lw=1.6)
    ax.plot([42, 71], [30.5, 30.5], color="#8e44ad", lw=1.4, ls=":")
    ax.add_patch(Rectangle((34.5, 40.5), 44, 36, fc="none", ec=red, lw=1.8, ls="--", zorder=20))
    for (x, y) in ((37.5, 43.5), (75.5, 43.5)):
        ax.plot([x - 1.6, x + 1.6], [y - 1.6, y + 1.6], color=red, lw=1.8, zorder=21)
        ax.plot([x - 1.6, x + 1.6], [y + 1.6, y - 1.6], color=red, lw=1.8, zorder=21)
    board(ax, BX, BY, detail=False)

    def lab(x, y, text, tx, ty, ha="left", col="#222"):
        ax.annotate(text, (x, y), (tx, ty), fontsize=11, ha=ha, va="center", color=col,
                    arrowprops=dict(arrowstyle="->", color=col, lw=1.2))
    lab(78.5, 76.5, "old board 17 x 14 holes (dashed):\ntoo short for the rails, the\nchip and the 4 pots", 121, 90,
        col=red)
    lab(78.5, 60, "new board 17 x 17 holes,\n44 x 44 mm: same top edge,\n8 mm longer toward the jacks", 121, 68)
    lab(75.5 + 3.5, 35.5, "the two lower posts move\n8 mm down (old: red x); the\ntop two stay. 4 screws, 3 mm\nin "
        "from the corners,\n38 x 38 mm apart", 121, 44)
    lab(67.3, 26.5, "jack lugs end ~27 mm up, their\nwires ~31 (dotted line): the\nboard clears them by ~2 mm", 121,
        16)
    lab(70, 88, "GPS clip", 76, 98, ha="left")
    lab(95.2, 75, "lit button", 101, 98, ha="left")
    ax.text(58.5, -5.5, "BOTTOM WALL: 4 jacks and the USB-C", ha="center", fontsize=11, color="#555",
            weight="bold")
    ax.set_xlim(-4, 172); ax.set_ylim(-9, 108)

    # ---------- the board, close up ----------
    a2 = fig.add_axes([0.01, 0.01, 0.98, 0.47]); a2.set_aspect("equal"); a2.axis("off")
    a2.text(-31, 52.5, "2. The new board, close up (seen from above)", fontsize=14, weight="bold")
    board(a2, 0, 0, detail=True)

    def lab2(x, y, text, tx, ty, ha="left", col="#222"):
        a2.annotate(text, (x, y), (tx, ty), fontsize=10, ha=ha, va="center", color=col,
                    arrowprops=dict(arrowstyle="->", color=col, lw=1.0))
    lab2(*H(4, 1), "BAT+ rail: button NO and\nLED +, Heltec lead red, pin 3", -31, 47, col=WC["red"])
    lab2(*H(2, 6), "3V3 rail, one bent wire:\nthe Heltec's 3V3, the jack\nrings, the 4 pots", -31, 36,
         col="#c06a00")
    lab2(*H(4.4, 11.2), "pots wired underneath\n(dashed): ends to 3V3\nand GND, middle legs to\npins 5, 7, 9, 11",
         -31, 23)
    lab2(*H(6.5, 9), "each pin used is joined\nunderneath to the hole\nbeside it; the wires\nsolder in there", -31, 9)
    lab2(*H(9, 14.6), "GND spine underneath: the\npots' GND ends, pin 12\nand the GND rail", 52, 13)
    lab2(*H(10.3, 5.6), "LM339 in its socket,\nnotch at the top", 52, 39)
    lab2(*H(8.5, 8.2), "100 nF capacitor\nunderneath, pin 3 to pin 12", 52, 23)
    lab2(*H(13.35, 16), "GND rail: battery -, button -,\nHeltec lead black, Heltec\nGND, jack sleeves", 52, 3,
         col=WC["blk"])
    a2.text(H(18.8, 0)[0], H(0, 5.1)[1], "to Heltec 6, 45, 3, 4\n(top to bottom)", va="center", fontsize=10,
            color="#333")
    a2.text(H(18.8, 0)[0], H(0, 10.2)[1], "from Heltec 3V3", va="center", fontsize=10, color="#c06a00")
    a2.text(H(6, 0)[0], -5.6, "jack tips\n1 2", ha="center", va="top", fontsize=10, color=WC["pur"])
    a2.text(H(11, 0)[0], -5.6, "jack tips\n3 4", ha="center", va="top", fontsize=10, color=WC["pur"])
    a2.text(H(2, 0)[0], -5.6, "jack\nrings", ha="center", va="top", fontsize=10, color="#c06a00")
    a2.text(H(8.4, 0)[0], -5.6, "jack\nsleeves", ha="center", va="top", fontsize=10, color=WC["blk"])
    a2.annotate("", (0, BH + 1.6), (BW, BH + 1.6), arrowprops=dict(arrowstyle="<->", color="#222", lw=1))
    a2.text(BW / 2, BH + 2.3, "17 holes, 44 mm", ha="center", fontsize=10)
    a2.annotate("", (-1.6, 0), (-1.6, BH), arrowprops=dict(arrowstyle="<->", color="#222", lw=1))
    a2.text(-2.2, BH * 0.08, "17 holes\n44 mm", ha="right", va="center", fontsize=10)
    a2.text(-31, -13, "Solid = wire on top.  Dashed = wire underneath (copper side).  Grey circles = the posts under "
            "the screws: keep those holes free.\nPots and chip drawn see-through so the wires under them show. "
            "Wires running off the edge of the picture go off the board.", fontsize=9.5, color="#444", va="top")
    a2.set_xlim(-32, 80); a2.set_ylim(-17, 55)
    fig.savefig(os.path.join(OUT, "mock_target_perf.png"), bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)


if __name__ == "__main__":
    import sys
    if "tperf" in sys.argv: target_perf()
    elif "perf" in sys.argv: bench_perf()
    elif "bench" in sys.argv: bench_box()
    elif "pvc" in sys.argv: pvc_corners()
    else: box_outside(); box_inside(); pod(); corner_caps(); bench_box()
    print("done")
