"""SNAPR target frame mockup (Dec 9, 2026): the 3 ft PVC frame on its printed corner fittings, standing on two PVC feet.
A picture for Sean to check before anything is cut. Front view (as the shooter sees it) and side view.

Run: python docs/frame_pictures.py  -> docs/img/mock_frame.png
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch, Polygon

OUT = os.path.join(os.path.dirname(__file__), "img")
plt.rcParams["font.family"] = "Arial"

# all sizes in inches
S = 36.0                    # mic spacing, up and down = pipe center to center (914 mm)
W = 24.0                    # mic spacing, across (610 mm): the 2 x 3 ft sheet ties straight to the pipes
YB = 30.0                   # bottom pipe center above the ground
YT = YB + S                 # top pipe center
P = 1.315                   # 1" Sch 40 PVC outside diameter
BLK = 45 / 25.4             # printed fitting's corner block
SLV = 40 / 25.4             # its sleeves
POD = (26.5 / 25.4, 38.5 / 25.4)
BOX = (93 / 25.4, 117 / 25.4, 33 / 25.4)   # target box: wide, tall, deep
BOXY = YB - 5               # box center height (on the right upright, just below the bottom T)
LEG = 10.0                  # foot legs, front and back
PIPE, FIT, POD_C, BOXC, CARD = "#e9e9e4", "#ff8a1f", "#3b3b3b", "#4a7bd0", "#c8a36a"


def label(ax, x, y, text, **kw):
    kw.setdefault("fontsize", 9)
    ax.text(x, y, text, **kw)


def dim(ax, x1, y1, x2, y2, text, off=(0, 0), **kw):
    ax.annotate("", xy=(x1, y1), xytext=(x2, y2), arrowprops=dict(arrowstyle="<->", lw=0.9, color="#c0392b"))
    ax.text((x1 + x2) / 2 + off[0], (y1 + y2) / 2 + off[1], text, fontsize=9, color="#c0392b", ha="center",
            va="center", bbox=dict(fc="white", ec="none", pad=1), **kw)


fig = plt.figure(figsize=(13, 9.2))
fig.suptitle("SNAPR target frame (mockup v2, Dec 9): 24 x 36 in PVC frame, 2 x 3 ft plastic sheet", fontsize=14,
             fontweight="bold", y=0.98)

# ---------------------------------------------------------------- front view
ax = fig.add_axes([0.03, 0.05, 0.55, 0.86])
ax.set_title("Front (as you see it from the bench)", fontsize=11)
ax.set_aspect("equal")
ax.axis("off")
ax.add_patch(Rectangle((-26, -3), 52, 3, color="#b9d39a"))                      # ground
# cardboard backer behind the pipes, paper on it
ax.add_patch(Rectangle((-W / 2, YB), W, S, color=CARD, zorder=1))
ax.add_patch(Rectangle((-5.5, YB + S / 2 - 8.5), 11, 17, fc="white", ec="#555", zorder=2))
for r in (4.5, 3, 1.5):
    ax.add_patch(Circle((0, YB + S / 2), r, fill=False, ec="#222", lw=0.8, zorder=3))
ax.add_patch(Circle((0, YB + S / 2), 1.5, color="#222", zorder=3))
label(ax, 0, YB + 4.5, "2 x 3 ft plastic sheet, zip-tied\nbehind all four pipes; 11 x 17 paper", ha="center", va="center", fontsize=8.5)
# pipes
for sx in (-W / 2, W / 2):
    ax.add_patch(Rectangle((sx - P / 2, 1.0), P, YT - 1.0, color=PIPE, ec="#888", zorder=4))   # uprights
for y in (YB, YT):
    ax.add_patch(Rectangle((-W / 2, y - P / 2), W, P, color=PIPE, ec="#888", zorder=4))          # top, bottom
# feet (tee + legs seen end on)
for sx in (-W / 2, W / 2):
    ax.add_patch(Rectangle((sx - 1.0, 0), 2.0, 1.9, color="#ddd", ec="#888", zorder=5))
# printed fittings with mic pods
for sx in (-W / 2, W / 2):
    for y, kind in ((YT, "elbow"), (YB, "tee")):
        ax.add_patch(FancyBboxPatch((sx - BLK / 2, y - BLK / 2), BLK, BLK, boxstyle="round,pad=0,rounding_size=0.25",
                                    fc=FIT, ec="#7a3d00", zorder=6))
        ax.add_patch(Rectangle((sx - POD[0] / 2, y - POD[1] / 2), POD[0], POD[1], fc=POD_C, ec="black", zorder=7))
        ax.add_patch(Circle((sx, y), 0.18, color="#ddd", zorder=8))
for (sx, y, n) in ((-W / 2, YT, 1), (W / 2, YT, 2), (-W / 2, YB, 3), (W / 2, YB, 4)):
    label(ax, sx + (-2.6 if sx < 0 else 2.6), y + 1.8, f"mic {n}", ha="right" if sx < 0 else "left",
          fontweight="bold")
label(ax, -W / 2 - 2.6, YT - 1.2, "printed elbow", ha="right", color="#7a3d00")
label(ax, -W / 2 - 2.6, YB - 1.2, "printed T", ha="right", color="#7a3d00")
# box (behind the right upright: its edges show either side) and cables
ax.add_patch(Rectangle((W / 2 - BOX[0] / 2, BOXY - BOX[1] / 2), BOX[0], BOX[1], fc=BOXC, ec="#1d3f7a", alpha=0.55,
                       zorder=3, ls="--"))
label(ax, W / 2 + 2.6, BOXY, "target box on a printed\nbracket, zip-tied behind\nthe right upright, below the T", va="center")
cab = dict(color="#111", lw=1.1, zorder=3.5, ls=(0, (4, 2)))
ax.plot([W / 2 - 1.2, W / 2 - 1.2, -W / 2 + 1, -W / 2 + 1], [BOXY + 1, YT - 1.2, YT - 1.2, YT - 1], **cab)
ax.plot([W / 2 - 1.2, W / 2 - 1.2, -W / 2 + 1], [BOXY - 1, YB + 1.2, YB + 1.2], **cab)
label(ax, 0, YT - 4, "cables along the back\nof the pipes (10 ft cables)", ha="center", fontsize=8)
# dimensions
dim(ax, -W / 2, YT + 4.5, W / 2, YT + 4.5, "24 in (610 mm)")
dim(ax, -W / 2 - 9, YB, -W / 2 - 9, YT, "36 in", off=(0, 3))
dim(ax, -W / 2 - 9, 0, -W / 2 - 9, YB, "30 in", off=(0, 0))
label(ax, -W / 2 - 9, YB + S / 2 - 6, "center\n48 in up", ha="center", fontsize=8, color="#c0392b")
ax.set_xlim(-30, 34)
ax.set_ylim(-4, YT + 8)

# ---------------------------------------------------------------- side view
ax = fig.add_axes([0.6, 0.05, 0.38, 0.86])
ax.set_title("Side (shooter on the left)", fontsize=11)
ax.set_aspect("equal")
ax.axis("off")
ax.add_patch(Rectangle((-16, -3), 32, 3, color="#b9d39a"))
ax.add_patch(Rectangle((-LEG - 0.8, 0), 2 * LEG + 1.6, P, color=PIPE, ec="#888"))                # foot legs
ax.add_patch(Rectangle((-1.0, 0), 2.0, 1.9, color="#ddd", ec="#888"))                          # tee
ax.add_patch(Polygon([[2, P], [9.5, P], [8.5, P + 3.0], [3, P + 3.0]], color="#a58b5e"))       # sandbag
label(ax, 6, P + 4, "sandbag", ha="center")
ax.add_patch(Rectangle((-P / 2, 1.0), P, YT - 1.0, color=PIPE, ec="#888"))                       # upright
for y in (YB, YT):
    ax.add_patch(Rectangle((-BLK / 2, y - BLK / 2), BLK, BLK, fc=FIT, ec="#7a3d00", zorder=3))
    ax.add_patch(Rectangle((-BLK / 2 - 0.45, y - POD[1] / 2), 0.45, POD[1], fc=POD_C, zorder=4))  # pod on the front
label(ax, -2.0, YT + 1.6, "mic pods on the front face", ha="right")
ax.add_patch(Rectangle((P / 2 + 0.05, YB), 0.25, S, color=CARD))                             # backer behind
label(ax, 1.4, YB + 22, "plastic sheet +\npaper, ~2 in\nbehind the mics", va="center")
ax.add_patch(Rectangle((P / 2 + 0.3, BOXY - BOX[1] / 2), BOX[2], BOX[1], fc=BOXC, ec="#1d3f7a"))   # box
label(ax, P / 2 + 0.3 + BOX[2] + 0.4, BOXY, "box on its bracket,\nzip-tied to\nthe upright", va="center")
ax.annotate("", xy=(-12, YB + S / 2), xytext=(-15.5, YB + S / 2),
            arrowprops=dict(arrowstyle="->", lw=1.5, color="#c0392b"))
label(ax, -14, YB + S / 2 + 1.5, "bullet", color="#c0392b", ha="center")
dim(ax, -LEG, -1.6, LEG, -1.6, "two 10 in legs on a T (each upright)", off=(0, -1.4))
ax.set_xlim(-17, 16)
ax.set_ylim(-5, YT + 8)

os.makedirs(OUT, exist_ok=True)
fig.savefig(os.path.join(OUT, "mock_frame.png"), dpi=130)
print("wrote", os.path.join(OUT, "mock_frame.png"))


# ================================================================ step pictures for the frame guide (Dec 9)
MM = 1 / 25.4
UP_TOP_TO_MARK = 833 * MM     # upright's top end to the TOP of the T's sleeve (32 13/16 in; Sean, Dec 12); both Ts sleeve up
SLEEVE_END = 40 * MM          # elbow's down sleeve ends this far below the upright's top end


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=130, bbox_inches="tight")
    plt.close(fig)
    print("wrote", os.path.join(OUT, name))


def cutlist():
    fig, ax = plt.subplots(figsize=(11, 3.6))
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("Cut list: two 10 ft sticks of 1\" Sch 40 PVC (each stick the same)", fontsize=13, fontweight="bold")
    parts = [("top or bottom pipe\n22 3/8 in (569 mm)", 22.375, "#ffd27f"), ("upright\n64 in", 64, "#a8d0ff"),
             ("leg\n10 in", 10, "#b8e6b0"), ("leg\n10 in", 10, "#b8e6b0")]
    for row, y in enumerate((9, 0)):
        x = 0
        for name, L, col in parts:
            ax.add_patch(Rectangle((x, y), L, 4, fc=col, ec="#333"))
            ax.text(x + L / 2, y + 2, name, ha="center", va="center", fontsize=8.5)
            x += L + 0.2
        ax.add_patch(Rectangle((x, y), 120 - x, 4, fc="#eee", ec="#999", hatch="//"))
        ax.text(x + (120 - x) / 2, y + 2, "spare\n~13 in", ha="center", va="center", fontsize=8.5, color="#666")
        ax.text(-2, y + 2, f"stick {row + 1}", ha="right", va="center", fontsize=10, fontweight="bold")
    ax.text(60, -3, "Cut ends square (a PVC cutter or a hacksaw in a miter box). Stick 1 gives the top pipe, stick 2 "
            "the bottom pipe.", ha="center", fontsize=9)
    ax.set_xlim(-12, 122); ax.set_ylim(-5, 14)
    save(fig, "frame_cutlist.png")


def feet():
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("A foot: store-bought 1\" T, two 10 in legs, two caps (side view, shooter on the left)",
                 fontsize=12, fontweight="bold")
    ax.add_patch(Rectangle((-16, -1), 32, 1, color="#b9d39a"))
    ax.add_patch(Rectangle((-11.2, 0), 10, P, fc=PIPE, ec="#888"))
    ax.add_patch(Rectangle((1.2, 0), 10, P, fc=PIPE, ec="#888"))
    for x in (-12.2, 11.2):
        ax.add_patch(Rectangle((x, -0.1), 1.0, P + 0.2, fc="#999", ec="#555"))
    ax.add_patch(Rectangle((-1.6, -0.15), 3.2, 1.75, fc="#ddd", ec="#555"))
    ax.add_patch(Rectangle((-0.9, 1.6), 1.8, 1.2, fc="#ddd", ec="#555"))
    ax.add_patch(Rectangle((-P / 2, 1.8), P, 6, fc=PIPE, ec="#888"))
    ax.text(0, 8.3, "upright pushes into\nthe T's middle socket", ha="center", fontsize=9)
    ax.text(-6.2, -2.4, "front leg 10 in", ha="center", fontsize=9)
    ax.text(6.2, -2.4, "back leg 10 in", ha="center", fontsize=9)
    ax.text(-12, -2.4, "cap", ha="center", fontsize=9); ax.text(12, -2.4, "cap", ha="center", fontsize=9)
    ax.add_patch(Polygon([[3, P], [9, P], [8.2, P + 2.2], [3.8, P + 2.2]], color="#a58b5e"))
    ax.text(6, P + 2.8, "sandbag at the range", ha="center", fontsize=9)
    ax.annotate("", xy=(-13.5, 5), xytext=(-16, 5), arrowprops=dict(arrowstyle="<-", lw=1.4, color="#c0392b"))
    ax.text(-15.5, 5.8, "to the bench", color="#c0392b", fontsize=9)
    ax.text(0, -4, "Push-fit only, no glue, so it comes apart for the car.", ha="center", fontsize=9)
    ax.set_xlim(-17, 15); ax.set_ylim(-5, 10)
    save(fig, "frame_feet.png")


def marking():
    fig, ax = plt.subplots(figsize=(7.5, 9.5))
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("Mark each bare upright, then set the T's top on the mark\n(same on both uprights)", fontsize=13, fontweight="bold")
    fig.text(0.5, 0.05, "Both Ts have their long sleeve pointing UP (left T is its own left-hand part, Dec 10).",
             ha="center", fontsize=9.5, color="#c0392b")
    top = 40.0
    ax.add_patch(Rectangle((-P / 2, top - 44), P, 44, fc=PIPE, ec="#888"))
    ax.text(0, top - 45.5, "(upright carries on down to the foot)", ha="center", fontsize=8.5, color="#666")
    # elbow (dashed, sits on the upright's top end)
    cy = top + 20.5 * MM
    ax.add_patch(Rectangle((-BLK / 2, cy - BLK / 2), BLK, BLK, fc=FIT, ec="#7a3d00", alpha=0.35, ls="--"))
    ax.add_patch(Rectangle((-41 * MM / 2, cy - 60.5 * MM), 41 * MM, 40 * MM, fc=FIT, ec="#7a3d00", alpha=0.35, ls="--"))
    ax.text(2.4, cy, "elbow (on top)", va="center", fontsize=9, color="#7a3d00")
    ax.plot([-3, 3], [top, top], color="#333", lw=0.8)
    ax.text(-3.3, top, "top end of\nthe upright", ha="right", va="center", fontsize=9)
    # mark and T (Dec 12, Sean: TOP of the T's sleeve on the mark, measured on the bare pipe)
    my = top - UP_TOP_TO_MARK
    TSL = 38 * MM                                   # T sleeve above its block (sleeve top 60.5 mm above the mic)
    ax.add_patch(Rectangle((-BLK / 2, my - TSL - BLK), BLK, BLK, fc=FIT, ec="#7a3d00"))
    ax.add_patch(Rectangle((-41 * MM / 2, my - TSL), 41 * MM, TSL, fc=FIT, ec="#7a3d00"))
    ax.plot([-2.2, 2.2], [my, my], color="#c0392b", lw=2.5)
    ax.text(2.6, my - 1.1, "T: TOP of its sleeve\non the line", va="center", fontsize=9, color="#7a3d00")
    ax.text(-2.6, my, "MARK", ha="right", va="center", fontsize=10, color="#c0392b", fontweight="bold")
    dim(ax, -6.5, top, -6.5, my, "32 13/16 in\n(833 mm)\nfrom the\ntop end", off=(0, 0))
    se = top - SLEEVE_END
    dim(ax, 5.5, se, 5.5, my, "31 1/4 in (793 mm):\nelbow sleeve end\nto T sleeve top\n(check, once\nthe elbow is on)",
        off=(1.5, 0))
    ax.set_xlim(-11, 13); ax.set_ylim(top - 47, top + 4)
    save(fig, "frame_marking.png")


def assembly():
    fig, axs = plt.subplots(1, 3, figsize=(12, 6.2))
    titles = ["1. Feet on the uprights", "2. Bottom pipe into both Ts,\nslide down to the marks",
              "3. Top pipe into both elbows,\ndrop onto the upright tops"]
    for i, ax in enumerate(axs):
        ax.set_aspect("equal"); ax.axis("off"); ax.set_title(titles[i], fontsize=11)
        ax.add_patch(Rectangle((-20, -2), 40, 2, color="#b9d39a"))
        for sx in (-W / 2, W / 2):
            ax.add_patch(Rectangle((sx - 1.6, 0), 3.2, 1.8, fc="#ddd", ec="#555"))
            ax.add_patch(Rectangle((sx - P / 2, 1.5), P, 64, fc=PIPE, ec="#888"))
            my = YB - BLK / 2      # both Ts sleeve up: the block's BOTTOM edge on the mark
            ax.plot([sx - 1.3, sx + 1.3], [my] * 2, color="#c0392b", lw=2)
        if i >= 1:
            lift = 12 if i == 1 else 0
            for sx in (-W / 2, W / 2):
                ax.add_patch(Rectangle((sx - BLK / 2, YB + lift - BLK / 2), BLK, BLK, fc=FIT, ec="#7a3d00"))
            ax.add_patch(Rectangle((-W / 2, YB + lift - P / 2), W, P, fc=PIPE, ec="#888"))
            if i == 1:
                ax.annotate("", xy=(0, YB + 2), xytext=(0, YB + lift - 1.5),
                            arrowprops=dict(arrowstyle="->", lw=1.6, color="#1d3f7a"))
                ax.text(0, YB + lift + 2.5, "down over both\nuprights together", ha="center", fontsize=9)
        if i == 2:
            for sx in (-W / 2, W / 2):
                ax.add_patch(Rectangle((sx - BLK / 2, YT + 5 - BLK / 2), BLK, BLK, fc=FIT, ec="#7a3d00"))
            ax.add_patch(Rectangle((-W / 2, YT + 5 - P / 2), W, P, fc=PIPE, ec="#888"))
            ax.annotate("", xy=(0, YT + 1), xytext=(0, YT + 3.6), arrowprops=dict(arrowstyle="->", lw=1.6, color="#1d3f7a"))
        ax.set_xlim(-21, 21); ax.set_ylim(-3, YT + 9)
    axs[0].text(W / 2 + 2.2, YB + 1, "marks", color="#c0392b", fontsize=9)
    save(fig, "frame_assembly.png")


def sheet():
    fig, ax = plt.subplots(figsize=(6.5, 8.5))
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("Zip-tie holes in the 2 x 3 ft sheet (seen from the front)", fontsize=12, fontweight="bold")
    c = 2.5                                                        # corner squares cut out to clear the fittings
    ax.add_patch(Polygon([(c, 0), (24 - c, 0), (24 - c, c), (24, c), (24, 36 - c), (24 - c, 36 - c), (24 - c, 36),
                          (c, 36), (c, 36 - c), (0, 36 - c), (0, c), (c, c)], closed=True, fc=CARD, ec="#7a5b2b"))
    for x in (0, 24):
        ax.add_patch(Rectangle((x - P / 2, -2), P, 40, fc=PIPE, ec="#888", alpha=0.6, ls="--"))
    for y in (0, 36):
        ax.add_patch(Rectangle((-2, y - P / 2), 28, P, fc=PIPE, ec="#888", alpha=0.6, ls="--"))
    holes = [(x, y) for x in (3, 12, 21) for y in (1, 35)] + [(x, y) for x in (1, 23) for y in (8, 18, 28)]
    for (x, y) in holes:
        ax.add_patch(Circle((x, y), 0.35, fc="white", ec="black"))
    ax.add_patch(Rectangle((6.5, 9.5), 11, 17, fc="white", ec="#555"))
    ax.text(12, 18, "11 x 17\npaper", ha="center", va="center", fontsize=10)
    dim(ax, 0, -3.5, 24, -3.5, "24 in")
    dim(ax, 27, 0, 27, 36, "36 in")
    ax.text(12, 33, "holes 1/4 in, 1 in in from the edge:\nthe zip tie goes round the pipe behind",
            ha="center", fontsize=9)
    ax.text(12, 6.8, "the sheet's edges line up with\nthe pipe centers (dashed)", ha="center", fontsize=9)
    ax.text(c + 0.3, c + 0.3, "cut 2 1/2 in\nsquares off\nthe corners", fontsize=8, color="#7a5b2b", va="bottom")
    for x, lab in ((3, "3"), (12, "12"), (21, "21")):
        ax.text(x, 36.6, lab, ha="center", fontsize=7.5, color="#444")
    for y, lab in ((28, "8"), (18, "18"), (8, "28")):
        ax.text(-0.6, y, lab, ha="right", va="center", fontsize=7.5, color="#444")
    ax.text(-0.6, 37.6, "in from the left / from the top", ha="left", fontsize=7.5, color="#444")
    ax.set_xlim(-4, 31); ax.set_ylim(-6, 39)
    save(fig, "frame_sheet.png")


cutlist(); feet(); marking(); assembly(); sheet()
