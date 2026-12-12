# Mockup: SNAPR hits plot with shots outside the frame (Dec 11, 2026).
# Three views (Paper / Whole frame / Everything); shots outside the frame get a dashed ring sized to how rough
# their position is (from docs/hit_math.md: 3 ft frame, .308 at 100 yd: ~0.45 in at 2 ft out, 1.3 in at 3 ft,
# 7 in at 5 ft; worse at long range). Off-screen shots show as an arrow at the edge with the distance.
# Run: ~/Library/Caches/blipr-venv/bin/python docs/mockup_plot_misses.py  ->  docs/img/mock_plot_misses.png
import math
from PIL import Image, ImageDraw, ImageFont

BG, PANEL, GRID, AXIS = (17, 21, 24), (27, 32, 36), (45, 52, 57), (95, 105, 112)
ACC, RED, MUTED, TXT, PAPER = (110, 196, 210), (229, 72, 77), (140, 150, 156), (225, 230, 232), (200, 205, 208)
AIM = (232, 150, 160)
F = "/System/Library/Fonts/Supplemental/Arial.ttf"
FB = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
font = lambda s, b=False: ImageFont.truetype(FB if b else F, s)

FW, FH = 24, 36                        # frame (in), mics at the corners
PW, PH = 8.5, 11                       # Letter long-range target, aim point in the middle
AIMP = (0.0, 0.0)
FAR = 4.0                              # 1000 yd: misses come out rougher than at 100 yd


def outside(x, y):
    """How far outside the frame rectangle (in), 0 inside."""
    dx, dy = max(0, abs(x) - FW / 2), max(0, abs(y) - FH / 2)
    return math.hypot(dx, dy)


def rough(x, y):
    """Rough size of the position error (in) for a shot outside the frame."""
    d = outside(x, y)
    return 0.2 + FAR * 0.45 * (d / 24) ** 3


# shots (in, y up): a group a bit right and low at 1000 yd, plus misses; #9 is the newest
shots = [(1, 2.6, -1.2), (2, 3.4, -2.0), (3, 2.1, -2.4), (4, 15.5, -10.0), (5, 3.0, -1.6), (6, -31, -44),
         (7, 2.8, -2.9), (8, 58, 14), (9, 3.6, -1.1)]
NEW = 9


def panel(title, sel, cx, cy, R, note, W=520):
    im = Image.new("RGB", (W, W + 150), BG)
    d = ImageDraw.Draw(im)
    # view buttons
    x = 16
    for i, t in enumerate(["Paper", "Whole frame", "Everything"]):
        w = d.textlength(t, font=font(15)) + 26
        d.rounded_rectangle([x, 14, x + w, 44], 8, fill=ACC if i == sel else PANEL, outline=GRID)
        d.text((x + 13, 21), t, fill=BG if i == sel else TXT, font=font(15, i == sel))
        x += w + 6
    d.text((16, 54), note, fill=MUTED, font=font(13))
    ox, oy, S = 16, 80, W - 32
    k = S / (2 * R)
    P = lambda X, Y: (ox + (X - (cx - R)) * k, oy + ((cy + R) - Y) * k)
    d.rounded_rectangle([ox, oy, ox + S, oy + S], 10, fill=PANEL)
    # grid
    step = next(s for s in [0.5, 1, 2, 3, 6, 12, 24, 48] if R / s <= 7)
    v = math.ceil((cx - R) / step) * step
    while v <= cx + R:
        X = P(v, 0)[0]; d.line([X, oy, X, oy + S], fill=AXIS if abs(v) < 1e-9 else GRID); v += step
    v = math.ceil((cy - R) / step) * step
    while v <= cy + R:
        Y = P(0, v)[1]; d.line([ox, Y, ox + S, Y], fill=AXIS if abs(v) < 1e-9 else GRID); v += step
    clip = Image.new("L", im.size, 0); ImageDraw.Draw(clip).rectangle([ox, oy, ox + S, oy + S], fill=255)
    layer = im.copy(); L = ImageDraw.Draw(layer)
    # frame with the 4 mics, the paper, the aim point
    a, b = P(-FW / 2, FH / 2), P(FW / 2, -FH / 2)
    L.rectangle([a, b], outline=(235, 235, 235), width=2)
    for i, (mx, my) in enumerate([(-1, 1), (1, 1), (-1, -1), (1, -1)]):
        X, Y = P(mx * FW / 2, my * FH / 2); L.rectangle([X - 5, Y - 5, X + 5, Y + 5], fill=(235, 235, 235))
    a, b = P(-PW / 2, PH / 2), P(PW / 2, -PH / 2)
    L.rectangle([a, b], fill=(52, 58, 62), outline=PAPER, width=1)
    X, Y = P(*AIMP); r = max(4, 0.5 * k)
    L.ellipse([X - r, Y - r, X + r, Y + r], fill=AIM)
    L.line([X - 2 * r, Y, X + 2 * r, Y], fill=(240, 240, 240)); L.line([X, Y - 2 * r, X, Y + 2 * r], fill=(240, 240, 240))
    # shots
    dot = 11
    arrows = []
    for n, x, y in sorted(shots, key=lambda s: s[0] == NEW):
        X, Y = P(x, y)
        col = RED if n == NEW else ACC
        if not (ox + 4 < X < ox + S - 4 and oy + 4 < Y < oy + S - 4):
            arrows.append((n, x, y)); continue
        if outside(x, y) > 0:          # outside the frame: dashed ring as big as the error, number in a hollow dot
            rr = max(dot * 1.6, rough(x, y) * k)
            L.ellipse([X - rr, Y - rr, X + rr, Y + rr], fill=(60, 45, 30))
            for t in range(0, 360, 20):
                L.arc([X - rr, Y - rr, X + rr, Y + rr], t, t + 11, fill=(255, 160, 60), width=2)
            L.ellipse([X - dot, Y - dot, X + dot, Y + dot], outline=(255, 160, 60), width=2, fill=PANEL)
            L.text((X, Y), str(n), fill=(255, 160, 60), font=font(12, True), anchor="mm")
        else:
            L.ellipse([X - dot, Y - dot, X + dot, Y + dot], fill=col)
            L.text((X, Y), str(n), fill=(255, 255, 255) if n == NEW else BG, font=font(12, True), anchor="mm")
    # off-screen shots: arrow at the edge, pointing at them, with the distance from the aim point
    for n, x, y in arrows:
        X, Y = P(x, y); Cx, Cy = ox + S / 2, oy + S / 2
        dx, dy = X - Cx, Y - Cy; t = min((S / 2 - 22) / abs(dx) if dx else 9e9, (S / 2 - 22) / abs(dy) if dy else 9e9)
        ex, ey = Cx + dx * t, Cy + dy * t; ang = math.atan2(dy, dx)
        tip = (ex + 14 * math.cos(ang), ey + 14 * math.sin(ang))
        L.polygon([tip, (ex + 10 * math.cos(ang + 2.5), ey + 10 * math.sin(ang + 2.5)),
                   (ex + 10 * math.cos(ang - 2.5), ey + 10 * math.sin(ang - 2.5))], fill=(255, 160, 60))
        rx, ry = x - AIMP[0], y - AIMP[1]
        lab = f"#{n}: {abs(rx):.0f} in {'right' if rx > 0 else 'left'}, {abs(ry):.0f} in {'high' if ry > 0 else 'low'}"
        tw = L.textlength(lab, font=font(12, True))
        lx = min(max(ex - tw / 2 - 2 * math.cos(ang) * 40, ox + 6), ox + S - tw - 6)
        ly = min(max(ey + 16 if math.sin(ang) < -0.3 else ey - 34, oy + 6), oy + S - 22)
        L.rounded_rectangle([lx - 4, ly - 3, lx + tw + 4, ly + 16], 5, fill=(60, 45, 30))
        L.text((lx, ly), lab, fill=(255, 175, 90), font=font(12, True))
    im.paste(layer, (0, 0), clip)
    d.text((16, oy + S + 12), title, fill=TXT, font=font(16, True))
    return im


p1 = panel("Paper (zoomed to the group)", 0, 1.8, -0.8, 4.6,
           "Zoomed to the group. 3 shots off the paper (arrows).")
p2 = panel("Whole frame", 1, 0, 0, 21,
           "The frame and the shots near it. 2 shots further out (arrows).")
p3 = panel("Everything (every shot this session)", 2, 18, -14, 60,
           "Every shot, however far out.")

W = p1.width * 3 + 60
legend_h = 200
out = Image.new("RGB", (W, p1.height + legend_h + 60), BG)
d = ImageDraw.Draw(out)
d.text((20, 16), "SNAPR hits plot: shots outside the frame (mockup, 1000 yd, 3 ft frame, Letter target)",
       fill=TXT, font=font(22, True))
for i, p in enumerate([p1, p2, p3]):
    out.paste(p, (20 + i * (p.width + 10), 56))
y0 = 56 + p1.height + 10
# legend
L = [("dot", ACC, "Inside the frame: solid dot with its number (about 0.2-0.5 in). Newest shot red."),
     ("ring", None, "Outside the frame: hollow orange dot in a dashed ring. The ring is how far off it could be:"
                    " the further out, the bigger (from the bench tests' maths)."),
     ("arrow", None, "Off the screen: an arrow at the edge pointing at it, with how far it is from the aim point."
                     " Pinch out or tap Everything to see it.")]
for j, (kind, col, t) in enumerate(L):
    y = y0 + 12 + j * 48; x = 40
    if kind == "dot":
        d.ellipse([x - 11, y - 11, x + 11, y + 11], fill=ACC); d.text((x, y), "5", fill=BG, font=font(12, True), anchor="mm")
        d.ellipse([x + 22, y - 11, x + 44, y + 11], fill=RED); d.text((x + 33, y), "9", fill=(255, 255, 255), font=font(12, True), anchor="mm")
    elif kind == "ring":
        rr = 20; d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(60, 45, 30))
        for t0 in range(0, 360, 20): d.arc([x - rr, y - rr, x + rr, y + rr], t0, t0 + 11, fill=(255, 160, 60), width=2)
        d.ellipse([x - 11, y - 11, x + 11, y + 11], outline=(255, 160, 60), width=2, fill=PANEL)
        d.text((x, y), "4", fill=(255, 160, 60), font=font(12, True), anchor="mm")
    else:
        d.polygon([(x + 16, y), (x - 4, y - 10), (x - 4, y + 10)], fill=(255, 160, 60))
    d.text((x + 64, y - 9), t, fill=TXT, font=font(15))
d.text((40, y0 + 160 - 6), "Group summary under the plot counts only the shots on the paper and says how many it left out"
       " (e.g. \"3 off the paper\"). A new shot snaps back to the chosen view.", fill=MUTED, font=font(14))
out.save("docs/img/mock_plot_misses.png")
print(out.size)
