"""Mockup: slip-on marker cap for measuring mic positions with a phone photo (Dec 11, 2026, not built).

A 75 mm square plate with an AprilTag (36h11, ids 1-4) on the front and a round socket on the back that slips over
the mic cover's 14 mm housing. Writes docs/img/mock_marker_cap.png.
Run with ~/Library/Caches/blipr-venv/bin/python (needs OpenCV for the tag patterns).
"""
from pathlib import Path

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle

OUT = Path(__file__).parent / "img" / "mock_marker_cap.png"
DICT = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11)

PLATE = 75.0          # mm, square plate
CELL = PLATE / 10     # 8 tag cells + 1 white cell each side
PLATE_T = 3.0
INLAY = 0.6           # black layer printed into the white face
BOSS_D, BOSS_H = 14.0, 6.1     # the mic cover's housing (cover v2)
BORE = 14.2
SLEEVE_OD = 20.0
SLEEVE_L = 5.0
COVER_T = 1.6
HOLE = 4.0

ORANGE, BLACK, PURPLE, GREY, BLUE = "#c8652a", "#222", "#6a3390", "#9a9a9a", "#2a6fbd"


def tag_cells(i):
    img = DICT.generateImageMarker(i, 8)       # 8 x 8 cells, 1 px each
    return img


def draw_tag(ax, cx, cy, size, i, label=True):
    """Front of the plate: white square, black tag, centered on (cx, cy)."""
    cell = size / 10
    x0, y0 = cx - size / 2, cy - size / 2
    ax.add_patch(Rectangle((x0, y0), size, size, fc="white", ec="#555", lw=1.2, zorder=3))
    img = tag_cells(i)
    for r in range(8):
        for c in range(8):
            if img[r, c] < 128:
                ax.add_patch(Rectangle((x0 + (c + 1) * cell, y0 + (8 - r) * cell), cell, cell,
                                       fc=BLACK, ec=BLACK, lw=0.2, zorder=4))
    if label:
        ax.text(x0 + cell * 0.5, y0 + cell * 0.5, str(i), ha="center", va="center", fontsize=8, zorder=5,
                color="#444")


def dim(ax, x1, y1, x2, y2, text, off=0, side="h", size=9):
    ax.annotate("", (x1, y1), (x2, y2), arrowprops=dict(arrowstyle="<->", lw=0.9, color="#333"))
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    if side == "h":
        ax.text(mx, my + off, text, ha="center", va="bottom", fontsize=size)
    else:
        ax.text(mx + off, my, text, ha="left", va="center", fontsize=size)


def panel_front(ax):
    """What the camera sees: the cap on a top-left PVC corner."""
    ax.set_title("1. On the frame, from the shooter's side (top-left corner)", loc="left", fontsize=11)
    # PVC corner (simplified): block 45 x 45, sleeves right and down, pipes
    ax.add_patch(Rectangle((40, -18), 90, 33, fc="#ddd", ec="#999", zorder=0))          # pipe right
    ax.add_patch(Rectangle((-18, -130), 33, 90, fc="#ddd", ec="#999", zorder=0))        # pipe down
    ax.add_patch(Rectangle((20, -21), 45, 41, fc=ORANGE, ec="#7a3a14", zorder=1))       # sleeve right
    ax.add_patch(Rectangle((-21, -65), 41, 45, fc=ORANGE, ec="#7a3a14", zorder=1))      # sleeve down
    ax.add_patch(FancyBboxPatch((-25, -25), 45, 45, boxstyle="round,pad=0,rounding_size=5",
                                fc=ORANGE, ec="#7a3a14", zorder=1))
    # the cap, centered on the mic (0, 0)
    draw_tag(ax, 0, 0, PLATE, 1, label=False)
    ax.plot([0], [0], marker="+", ms=14, color="#e33", mew=2, zorder=6)
    ax.annotate("tag center = mic center", (1, 1), (45, 55), fontsize=9, color="#c22",
                arrowprops=dict(arrowstyle="->", color="#c22", lw=1))
    dim(ax, -PLATE / 2 - 10, -PLATE / 2, -PLATE / 2 - 10, PLATE / 2, "", side="v")
    ax.text(-PLATE / 2 - 13, 0, "75 mm", rotation=90, ha="right", va="center", fontsize=9)
    ax.text(-PLATE / 2, PLATE / 2 + 5, "white face, black pattern: 2 colors, matte", fontsize=9)
    ax.text(45, -95, "fitting and pipes\n(drawn simplified)", fontsize=9, color="#666")
    ax.set_xlim(-55, 135); ax.set_ylim(-135, 70)


def panel_section(ax):
    """Cut through the middle: cap socket over the cover housing."""
    ax.set_title("2. Cut through the middle (side view, enlarged)", loc="left", fontsize=11)
    # pod / fitting below the cover
    ax.add_patch(Rectangle((-30, -12), 60, 12 - COVER_T, fc=ORANGE, ec="#7a3a14", alpha=0.85))
    ax.add_patch(Rectangle((-5, -9), 10, 7.4, fc=PURPLE, ec="#3a1a55"))                # mic capsule (approx)
    # cover plate and housing (cut): two halves left/right of the 4 mm sound hole
    ax.add_patch(Rectangle((-30, -COVER_T), 30 - BOSS_D / 2, COVER_T, fc=BLACK))
    ax.add_patch(Rectangle((BOSS_D / 2, -COVER_T), 30 - BOSS_D / 2, COVER_T, fc=BLACK))
    for x0 in (-BOSS_D / 2, BOSS_D / 2 - 2.0):                                 # housing walls, 2 mm
        ax.add_patch(Rectangle((x0, -COVER_T), 2.0, BOSS_H + COVER_T, fc=BLACK))
    for x0 in (-BOSS_D / 2, HOLE / 2):                                         # housing top, 4 mm sound hole
        ax.add_patch(Rectangle((x0, BOSS_H - 1.2), BOSS_D / 2 - HOLE / 2, 1.2, fc=BLACK))
    # screw heads on the cover
    for x in (-24, 24):
        ax.add_patch(Rectangle((x - 2.75, 0), 5.5, 2.0, fc=GREY, ec="#555"))
    # the cap: sleeve around the housing, plate on top
    gap = (BORE - BOSS_D) / 2
    sl_bot = BOSS_H - SLEEVE_L
    for s in (-1, 1):
        x_in = s * (BORE / 2)
        w = (SLEEVE_OD - BORE) / 2
        ax.add_patch(Rectangle((x_in if s > 0 else x_in - w, sl_bot), w, SLEEVE_L, fc="white", ec=BLUE, lw=1.5,
                               hatch="///"))
    ax.add_patch(Rectangle((-PLATE / 2, BOSS_H), PLATE, PLATE_T, fc="white", ec=BLUE, lw=1.5, hatch="///"))
    ax.add_patch(Rectangle((-PLATE / 2 + CELL, BOSS_H + PLATE_T - INLAY), PLATE - 2 * CELL, INLAY, fc=BLACK))
    # labels
    ax.annotate("cap plate 3 mm, rests on top of the housing", (-20, BOSS_H + 1.5), (-38, 19), fontsize=9,
                arrowprops=dict(arrowstyle="->", lw=0.8))
    ax.annotate("black pattern 0.6 mm (2nd color)", (12, BOSS_H + PLATE_T - 0.3), (6, 15.5), fontsize=9,
                arrowprops=dict(arrowstyle="->", lw=0.8))
    ax.annotate("socket 14.2 mm, snug over the\n14 mm housing (3 small crush ribs)", (BORE / 2 + 1, 3),
                (14, -7), fontsize=9, arrowprops=dict(arrowstyle="->", lw=0.8))
    ax.annotate("mic cover housing\n(as it is now)", (-BOSS_D / 2 + 1, 2), (-38, -7.5), fontsize=9,
                arrowprops=dict(arrowstyle="->", lw=0.8))
    ax.annotate("screw heads clear (4 mm gap)", (-24, 2.0), (-38, -12.5), fontsize=8.5, color="#555",
                arrowprops=dict(arrowstyle="->", lw=0.8, color="#555"))
    ax.text(-3, -10.8, "mic", fontsize=8.5, color="white")
    ax.set_xlim(-40, 40); ax.set_ylim(-14, 22)


def panel_set(ax):
    ax.set_title("3. A set of four: each pattern says which mic it is", loc="left", fontsize=11)
    for k, i in enumerate((1, 2, 3, 4)):
        cx = k * 95
        draw_tag(ax, cx, 0, PLATE, i)
        ax.text(cx, -PLATE / 2 - 12, f"mic {i}", ha="center", fontsize=11, weight="bold")
    ax.text(-PLATE / 2, -PLATE / 2 - 32, "Big number on the back too, so each goes on the right mic. Reused on any "
            "target; kept in the bench box bag.", fontsize=9)
    ax.set_xlim(-45, 330); ax.set_ylim(-80, 45)


def panel_use(ax):
    ax.set_title("4. Using it on a big target (6 x 6 ft steel, mics not square)", loc="left", fontsize=11)
    mics = [(-35, 37), (34, 36), (-37, -34), (36, -35.5)]
    ax.add_patch(Rectangle((-40, -40), 80, 80, fc="#f3f3f3", ec="#bbb", ls="--"))
    ax.add_patch(Circle((0, 2), 14, fc="#5b6670", ec="#333"))              # steel plate
    ax.text(0, 2, "steel", ha="center", va="center", color="white", fontsize=9)
    for n, (x, y) in enumerate(mics, 1):
        draw_tag(ax, x, y, 7, n, label=False)
        ax.text(x + (6 if x > 0 else -6), y + 5, str(n), fontsize=10, weight="bold",
                ha="left" if x > 0 else "right")
    ax.annotate("", mics[0], mics[1], arrowprops=dict(arrowstyle="<->", color="#c22", lw=1.2))
    ax.text(0, 41, "tape: mic 1 to mic 2", ha="center", fontsize=9, color="#c22")
    steps = ["1. Caps on, one per mic.", "2. Tape-measure mic 1 to mic 2,", "    type it in the app.",
             "3. One photo, straight on,", "    from 10-12 ft.", "4. App works out all four", "    positions, sends them",
             "    to the target. Caps off."]
    for k, s in enumerate(steps):
        ax.text(52, 34 - k * 8, s, fontsize=9.5)
    ax.set_xlim(-48, 115); ax.set_ylim(-45, 48)


def main():
    fig = plt.figure(figsize=(16, 13), dpi=110)
    fig.suptitle("Marker cap (mockup, Dec 11): slips over each mic cover for the photo, then comes off",
                 x=0.02, ha="left", fontsize=15, weight="bold")
    axs = [fig.add_axes(r) for r in ([0.02, 0.50, 0.44, 0.42], [0.50, 0.50, 0.48, 0.42],
                                     [0.02, 0.05, 0.50, 0.38], [0.55, 0.05, 0.43, 0.38])]
    for ax, f in zip(axs, (panel_front, panel_section, panel_set, panel_use)):
        ax.set_aspect("equal"); ax.axis("off"); f(ax)
    OUT.parent.mkdir(exist_ok=True)
    fig.savefig(OUT, facecolor="white")
    print(OUT)


if __name__ == "__main__":
    main()
