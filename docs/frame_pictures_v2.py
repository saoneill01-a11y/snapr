"""Pictures for the SNAPR target frame guide, v2 style (Dec 10), like the build guides v2:
  frame_v2_parts.png    : the whole frame from the bench, every part numbered (same numbers as the guide's table)
  frame_v2_cutlist.png  : the two 10 ft sticks, each piece numbered, large
  frame_v2_assembly.png : putting it together, three numbered steps
  frame_v2_paper.png    : seen from above: the paper on a stand of its own behind the frame (Dec 29, 2026: on the first
                          range day the sheet tied to the pipes carried sound to the mics and the hits came out wrong)
Sizes as in make_frame_doc.py and design.md "Frame plan" (24 x 36 in, 1" PVC). The old pictures
(frame_pictures.py) are left as they were; the feet, marking and sheet pictures are reused as they are.
Needs pillow.  Run from docs/: python frame_pictures_v2.py"""
from remote_pictures_v2 import Pic, INK, GREY

PIPE, PIPE_E = (232, 232, 226), (120, 120, 112)
FIT, FIT_E = (235, 125, 40), (130, 60, 10)
SHEET, SHEET_E = (205, 165, 105), (140, 105, 55)
FOOT, FOOT_E = (200, 200, 196), (100, 100, 96)
STAND, STAND_E = (170, 140, 100), (110, 85, 50)
GROUND = (190, 220, 160)
MIC = (150, 80, 190)
BOXC = (70, 110, 190)
RED_L = (200, 40, 40)


def pipe(p, x0, y0, x1, y1, d=30):
    """A pipe from (x0, y0) to (x1, y1), straight, d px across."""
    if x0 == x1:
        p.d.rectangle([x0 - d / 2, min(y0, y1), x0 + d / 2, max(y0, y1)], fill=PIPE, outline=PIPE_E, width=3)
    else:
        p.d.rectangle([min(x0, x1), y0 - d / 2, max(x0, x1), y0 + d / 2], fill=PIPE, outline=PIPE_E, width=3)


def block(p, x, y, s=64, col=FIT, edge=FIT_E):
    p.d.rectangle([x - s / 2, y - s / 2, x + s / 2, y + s / 2], fill=col, outline=edge, width=4)


def mic(p, x, y, n):
    p.d.ellipse([x - 13, y - 13, x + 13, y + 13], fill=(40, 40, 40))
    r = 26
    tx, ty = x + (-80 if n in (1, 3) else 80), y
    p.d.ellipse([tx - r, ty - r, tx + r, ty + r], fill=(240, 225, 250), outline=MIC, width=4)
    p.text((tx, ty), f"M{n}", 26, True, fill=MIC, anchor="mm")


def callout(p, n, part_xy, lab_xy, text, side="l"):
    """Badge n at lab_xy with a thin leader line to the part, the words beside it."""
    p.d.line([part_xy, lab_xy], fill=(90, 90, 90), width=4)
    p.d.ellipse([part_xy[0] - 8, part_xy[1] - 8, part_xy[0] + 8, part_xy[1] + 8], fill=(90, 90, 90))
    p.badge(lab_xy[0], lab_xy[1], n, r=34, size=40)
    lines = text.split("\n")
    for i, s in enumerate(lines):
        y = lab_xy[1] + (i - (len(lines) - 1) / 2) * 44
        if side == "l":
            p.text((lab_xy[0] + 50, y), s, 36, i == 0, fill=INK if i == 0 else GREY)
        else:
            p.text((lab_xy[0] - 50, y), s, 36, i == 0, fill=INK if i == 0 else GREY, anchor="rm")


def parts():
    S = 21                                     # px per inch
    p = Pic(2400, 1800)
    XL, XR, YT = 840, 840 + 24 * S, 170        # pipe center lines (the mic points)
    YB = YT + 36 * S
    YG = YT + 64 * S + 40                      # ground
    # the paper's own stand, behind the frame and not touching it: a backer on two legs (Dec 29: nothing the bullet
    # hits may touch the frame)
    cx, cy = (XL + XR) / 2, (YT + YB) / 2
    for x in (cx - 6 * S, cx + 6 * S):
        p.d.rectangle([x - 9, cy, x + 9, YG], fill=STAND, outline=STAND_E, width=3)
    p.d.rectangle([cx - 8 * S, cy - 11 * S, cx + 8 * S, cy + 11 * S], fill=SHEET, outline=SHEET_E, width=3)
    p.d.rectangle([cx - 5.5 * S, cy - 8.5 * S, cx + 5.5 * S, cy + 8.5 * S], fill="white", outline=(150, 150, 150), width=3)
    for r, col in ((80, (30, 30, 30)), (50, "white"), (24, (30, 30, 30))):
        p.d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)
    # box on its bracket, behind the right upright just below the T
    bx0, by0 = XR - 2.3 * S, YB + 2.2 * S
    p.d.rectangle([bx0, by0, bx0 + 4.6 * S, by0 + 3.7 * S], fill=BOXC, outline=(30, 50, 110), width=4)
    # pipes
    pipe(p, XL, YT, XL, YG - 26)
    pipe(p, XR, YT, XR, YG - 26)
    pipe(p, XL, YT, XR, YT)
    pipe(p, XL, YB, XR, YB)
    # feet (seen end on: the store-bought T, legs running toward you)
    for x in (XL, XR):
        p.d.rectangle([x - 34, YG - 52, x + 34, YG], fill=FOOT, outline=FOOT_E, width=4)
    p.d.rectangle([300, YG, 2100, YG + 30], fill=GROUND)
    # printed fittings: elbows on top, Ts at the bottom corners (the T's long sleeve points up)
    for x in (XL, XR):
        block(p, x, YT)
        block(p, x, YB)
        p.d.rectangle([x - 22, YB - 32 - 70, x + 22, YB - 32], fill=FIT, outline=FIT_E, width=4)
        p.d.rectangle([x - 22, YT + 32, x + 22, YT + 32 + 60], fill=FIT, outline=FIT_E, width=4)
    for n, (x, y) in enumerate(((XL, YT), (XR, YT), (XL, YB), (XR, YB)), 1):
        mic(p, x, y, n)
    # callouts
    callout(p, 1, (cx + 60, YT), (1700, YT + 40), "Top pipe\n22 3/8 in", "l")
    callout(p, 2, (cx + 60, YB), (1700, YB - 120), "Bottom pipe\n22 3/8 in", "l")
    callout(p, 3, (XL, YB + 360), (480, YB + 360), "Uprights (2)\n64 in", "r")
    callout(p, 4, (XL - 30, YT + 10), (480, YT + 70), "Printed elbows (2)\nmics 1 and 2", "r")
    callout(p, 5, (XL - 30, YB + 10), (480, YB - 60), "Printed Ts: left\nand right, mics 3, 4", "r")
    callout(p, 6, (XL - 34, YG - 26), (480, YG - 60), "Feet (2): store T,\ntwo 10 in legs", "r")
    callout(p, 7, (cx + 8 * S, cy - 9.5 * S), (1700, YT + 230), "Backer on its own stand,\nbehind, touching nothing", "l")
    callout(p, 8, (cx + 5.5 * S, cy - 100), (1700, YT + 420), "11 x 17 paper\non the backer", "l")
    callout(p, 9, (bx0 + 4.6 * S, by0 + 50), (1700, by0 + 120), "Target box on its\nbracket, behind", "l")
    p.text((1200, YG + 80), "Seen from the bench. M1 to M4: the mics. Cables (not drawn) run along the back of the pipes to the box.", 32, fill=GREY, anchor="mm")
    return p.save("frame_v2_parts.png")


def cutlist():
    S = 17.5                                   # px per inch: 120 in = 2100 px
    p = Pic(2400, 700)
    p.text((1200, 50), "Two 10 ft sticks of 1\" Sch 40 PVC, both cut the same", 42, True, anchor="mm")
    pieces = [(22.375, 1, "22 3/8 in", (255, 215, 140)), (64, 3, "64 in", (170, 205, 245)),
              (10, 6, "10", (190, 230, 175)), (10, 6, "10", (190, 230, 175)), (13.625, None, "spare", (235, 235, 235))]
    for k, y in enumerate((170, 400)):
        p.text((60, y + 50), f"Stick {k + 1}", 38, True)
        x = 240
        for ln, n, s, col in pieces:
            w = ln * S
            p.d.rectangle([x, y, x + w, y + 100], fill=col, outline=(90, 90, 90), width=4)
            p.text((x + w / 2, y + 50), s, 36, True, fill=INK if n else GREY, anchor="mm")
            if n:
                nn = n if n != 1 else (1 if k == 0 else 2)
                p.badge(x + w / 2, y - 38, nn, r=30, size=36)
            x += w
        p.text((x + 20, y + 50), "", 30)
    p.text((240, 610), "Numbers as in the parts picture: 1 top pipe (stick 1), 2 bottom pipe (stick 2), "
           "3 upright, 6 the feet's legs (two per stick).", 32, fill=GREY)
    p.text((240, 655), "The 12 in test piece (section 2) comes out of a spare end.", 32, fill=GREY)
    return p.save("frame_v2_cutlist.png")


def assembly():
    S = 12
    p = Pic(2400, 1280)
    YG = 1150
    titles = ["Feet on the uprights,\nmark both uprights", "Bottom pipe into both Ts,\nslide them down to the marks",
              "Top pipe into both elbows,\ndrop them onto the tops"]
    for k in range(3):
        ox = 140 + k * 780
        XL, XR = ox + 120, ox + 120 + 24 * S
        YT = YG - 64 * S - 30
        YB = YT + 36 * S
        p.badge(ox + 40, 70, k + 1, r=34, size=42)
        for i, s in enumerate(titles[k].split("\n")):
            p.text((ox + 90, 52 + 44 * i), s, 34, i == 0)
        p.d.rectangle([ox, YG, ox + 640, YG + 22], fill=GROUND)
        for x in (XL, XR):
            pipe(p, x, YT, x, YG - 20, 22)
            p.d.rectangle([x - 26, YG - 40, x + 26, YG], fill=FOOT, outline=FOOT_E, width=3)
            if k == 0:
                p.d.line([(x - 40, YB + 26), (x + 40, YB + 26)], fill=RED_L, width=7)
        if k == 0:
            p.text((XR + 50, YB + 26), "mark", 32, True, fill=RED_L)
        if k == 1:
            yy = YB - 170
            pipe(p, XL, yy, XR, yy, 22)
            for x in (XL, XR):
                block(p, x, yy, 46)
                p.d.line([(x - 40, YB + 26), (x + 40, YB + 26)], fill=RED_L, width=7)
            p.d.line([((XL + XR) / 2, yy + 40), ((XL + XR) / 2, YB - 30)], fill=(40, 60, 140), width=7)
            p.d.polygon([((XL + XR) / 2 - 18, YB - 40), ((XL + XR) / 2 + 18, YB - 40), ((XL + XR) / 2, YB - 8)],
                        fill=(40, 60, 140))
            p.text(((XL + XR) / 2 + 30, (yy + YB) / 2), "both together", 30, fill=GREY)
        if k == 2:
            pipe(p, XL, YB, XR, YB, 22)
            for x in (XL, XR):
                block(p, x, YB, 46)
            yy = YT - 110
            pipe(p, XL, yy, XR, yy, 22)
            for x in (XL, XR):
                block(p, x, yy, 46)
            p.d.line([((XL + XR) / 2, yy + 30), ((XL + XR) / 2, YT - 6)], fill=(40, 60, 140), width=7)
            p.d.polygon([((XL + XR) / 2 - 18, YT - 14), ((XL + XR) / 2 + 18, YT - 14), ((XL + XR) / 2, YT + 18)],
                        fill=(40, 60, 140))
    p.text((140, 1235), "Orange: the printed fittings, mic pods facing you (the bench). Push every pipe in to the "
           "stops inside the fittings.", 32, fill=GREY)
    return p.save("frame_v2_assembly.png")


def paper():
    """Seen from above: bench at the bottom, the frame, then the paper on its own stand about a foot behind."""
    p = Pic(2400, 1500)
    S = 34                                     # px per inch
    cx, yf = 1200, 880                         # frame: the pipes' line
    XL, XR = cx - 12 * S, cx + 12 * S
    yb = yf - 12 * S                           # backer, 12 in behind
    p.text((cx, 60), "Seen from above", 44, True, anchor="mm")
    # the bullet's path
    p.d.line([(cx, 1380), (cx, yb - 150)], fill=RED_L, width=8)
    p.d.polygon([(cx - 22, yb - 140), (cx + 22, yb - 140), (cx, yb - 190)], fill=RED_L)
    p.text((cx + 40, 1330), "bullet, from your bench", 36, fill=RED_L)
    # the frame: top pipe seen from above, the uprights' ends, mics on the front
    pipe(p, XL, yf, XR, yf, 40)
    for n, x in ((1, XL), (2, XR)):
        block(p, x, yf, 76)
        p.d.ellipse([x - 13, yf + 38, x + 13, yf + 64], fill=(40, 40, 40))
        p.text((x + (60 if n == 1 else -60), yf + 62), "mics %d and %d" % (n, n + 2), 34, True, fill=MIC,
               anchor="lm" if n == 1 else "rm")
    # the frame's feet: legs front and back
    for x in (XL, XR):
        p.d.rectangle([x - 14, yf - 10 * S, x + 14, yf + 10 * S], outline=FOOT_E, width=3)
    block(p, XL, yf, 76); block(p, XR, yf, 76)
    p.text((XR + 70, yf), "The frame: only the mics,", 36, True)
    p.text((XR + 70, yf + 46), "the box and their cables on it", 36, fill=GREY)
    p.text((XR + 70, yf + 10 * S - 10), "frame's legs", 30, fill=GREY)
    # the backer on its own stand, between the frame's back legs but not touching them
    bw = 8 * S
    p.d.rectangle([cx - bw, yb - 10, cx + bw, yb + 10], fill=SHEET, outline=SHEET_E, width=3)
    p.d.rectangle([cx - 5.5 * S, yb + 10, cx + 5.5 * S, yb + 18], fill="white", outline=(120, 120, 120), width=2)
    for x in (cx - 6 * S, cx + 6 * S):
        p.d.rectangle([x - 12, yb - 7 * S, x + 12, yb + 7 * S], fill=STAND, outline=STAND_E, width=3)
    p.text((cx + bw + 190, yb - 80), "The paper on a backer with a", 36, True)
    p.text((cx + bw + 190, yb - 34), "stand of its own", 36, True)
    p.text((cx + bw + 190, yb + 12), "(cardboard, a target stand: anything)", 32, fill=GREY)
    # the gap
    gx = XL - 190
    p.d.line([(gx, yb), (gx, yf)], fill=INK, width=5)
    for y in (yb, yf):
        p.d.line([(gx - 26, y), (gx + 26, y)], fill=INK, width=5)
    p.text((gx - 40, (yb + yf) / 2 - 22), "about 1 ft", 38, True, anchor="rm")
    p.text((gx - 40, (yb + yf) / 2 + 24), "(6 in to 2 ft)", 32, fill=GREY, anchor="rm")
    # nothing touches
    for x in (XL, XR):
        gap = (x + (cx + (bw if x > cx else -bw))) / 2
        p.text((gap, yb), "gap", 30, fill=GREY, anchor="mm")
    p.text((cx, 1440), "Nothing the bullet goes through touches the frame: not the paper, not its backer, not its stand.",
           36, fill=INK, anchor="mm")
    return p.save("frame_v2_paper.png")


def all_pictures():
    return {"parts": parts(), "cutlist": cutlist(), "assembly": assembly(), "paper": paper()}


if __name__ == "__main__":
    for k, v in all_pictures().items():
        print(k, v.name)
