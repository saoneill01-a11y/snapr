"""Pictures for the SNAPR target box guide with a Teensy 4.1 (Dec 29, 2026), in the v2 style of remote_pictures_v2.py.
The "from scratch" wiring (Dec 29, late; firmware/LINK.md): tilt sensor on the Teensy, four signal wires to the Heltec.
  tb_overview      what the box is made of
  tb_job{n}_conn   what connects to what, one per job, wires numbered
  tb_job{n}_holes  the Teensy from above with this job's holes bright and what goes in each
  tb_holes_all     the same with everything in
  tb_cut_pads      where the VIN-VUSB trace is cut
There is no perfboard in this box: every wire is soldered straight into the Teensy, so the hole pictures take the place
of the board pictures. Hole order from PJRC's card and the board's own printing (docs/backup/teensy41, not in git).
Used by make_teensy_box_doc.py.  Needs pillow.  Run: python teensy_box_pictures.py"""
from remote_pictures_v2 import (Pic, F, INK, GREY, EDGE, RED, ORANGE, BLACK, BLUE, GREEN, YELLOW, PURPLE, NAME,
                                C_PUR, C_GRN, C_TAN, C_BLUE, IMG)

# the Teensy's holes, from the USB end, as printed on top of the board
RIGHT = ["5V", "G", "3V", "23", "22", "21", "20", "19", "18", "17", "16", "15", "14", "13", "G", "41", "40", "39", "38",
         "37", "36", "35", "34", "33"]
LEFT = ["G", "0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "3V", "24", "25", "26", "27", "28",
        "29", "30", "31", "32"]
R_VIN, R_G, R_3V, R_17, R_16, R_15, R_14, R_13, R_G2 = 0, 1, 2, 9, 10, 11, 12, 13, 14
L_G, L_0, L_1, L_2 = 0, 1, 2, 3
# The Teensy hole for the "radio is sending" wire from Heltec 6. Clear of the case's holder in the design (checked Dec
# 29: 2.2 mm above, 1.5 mm below); 9 is next if the real print says otherwise. THE ONE PLACE to change it: the mockup
# and the guide read it.
RADIO_HOLE = "3"
L_RADIO = LEFT.index(RADIO_HOLE)
L_3V, L_24, L_25 = LEFT.index("3V"), LEFT.index("24"), LEFT.index("25")


def part(p, x, y, label, w=62, h=26, size=30):
    p.d.rectangle([x - w, y - h, x + w, y + h], fill="white", outline=INK, width=5)
    p.text((x, y), label, size, True, anchor="mm")


def arrow(p, a, b, label=None, above=True):
    p.d.line([a, b], fill=(90, 90, 90), width=12)
    dx, dy = (1 if b[0] > a[0] else -1 if b[0] < a[0] else 0), (1 if b[1] > a[1] else -1 if b[1] < a[1] else 0)
    back = (b[0] - 34 * dx, b[1] - 34 * dy)
    p.d.polygon([b, (back[0] - 20 * dy, back[1] - 20 * dx), (back[0] + 20 * dy, back[1] + 20 * dx)], fill=(90, 90, 90))
    if label:
        p.text(((a[0] + b[0]) / 2, a[1] + (-40 if above else 44)), label, 30, fill=GREY, anchor="mm")


def overview():
    p = Pic(2400, 900)
    p.box(40, 330, 380, 590, "4 mic pods", "section 2", C_PUR)
    p.box(530, 330, 850, 590, "4 jacks", "job 2", C_GRN)
    p.box(1010, 270, 1520, 650, "Teensy 4.1", "jobs 1 to 5", C_TAN)
    p.text((1265, 470), "hears the mics", 40, True, anchor="mm")
    p.text((1265, 530), "works out the hit", 40, True, anchor="mm")
    p.box(1720, 270, 2160, 650, "Heltec", "job 4", C_BLUE)
    p.text((1940, 470), "radio + GPS", 40, True, anchor="mm")
    p.text((1940, 530), "charges the battery", 40, True, anchor="mm")
    p.box(1010, 30, 1520, 180, "18650 + lit button", "job 3", C_GRN)
    p.box(1045, 740, 1485, 880, "Tilt sensor", "job 5", C_GRN)
    arrow(p, (380, 460), (530, 460), "aux cables")
    arrow(p, (850, 460), (1010, 460), "mic signals")
    arrow(p, (1520, 460), (1720, 460), "5 wires")
    arrow(p, (1720, 460), (1520, 460))
    arrow(p, (1265, 180), (1265, 270))
    p.text((1295, 225), "power, through a filter", 30, fill=GREY)
    arrow(p, (1265, 740), (1265, 650))
    arrow(p, (2160, 460), (2370, 460))
    p.text((2265, 400), "radio to", 30, fill=GREY, anchor="mm")
    p.text((2265, 520), "the bench", 30, fill=GREY, anchor="mm")
    return p.save("tb_overview.png")


# ---------------------------------------------------------------- what connects to what
def conn_job1():
    """Parts soldered onto the Teensy itself."""
    p = Pic(2400, 1180)
    p.box(120, 60, 760, 1120, "Teensy 4.1", "holes by the names printed on it", C_TAN, bottom=True)
    ys = {"5V": 190, "G": 330, "3V": 470, "17 16 15 14": 690, "G2": 870}
    p.lab(760, ys["5V"], "5V  (this is VIN)", "r"); p.lab(760, ys["G"], "G  (next to 5V)", "r")
    p.lab(760, ys["3V"], "3V", "r"); p.lab(760, ys["17 16 15 14"], "17, 16, 15, 14", "r", fill=GREY)
    p.lab(760, ys["G2"], "G  (past 13)", "r")
    # 470 uF and 1 uF across 5V and G
    for n, x, name, plus in ((1, 1130, "470 uF", True), (2, 1560, "1 uF", False)):
        p.d.line([(760, ys["5V"]), (x, ys["5V"])], fill=INK, width=6)
        p.d.line([(760, ys["G"]), (x, ys["G"])], fill=INK, width=6)
        p.d.line([(x, ys["5V"]), (x, ys["G"])], fill=INK, width=6)
        part(p, x, (ys["5V"] + ys["G"]) // 2, name, w=120, h=40, size=38)
        p.badge(x - 190, (ys["5V"] + ys["G"]) // 2, n)
        if plus:
            p.text((800, ys["5V"] - 34), "+ leg (the longer one)", 28, fill=GREY)
            p.text((800, ys["G"] + 34), "− leg (by the stripe)", 28, fill=GREY)
    p.text((1720, (ys["5V"] + ys["G"]) // 2 - 20), "soldered onto the 470 uF's", 30, fill=GREY)
    p.text((1720, (ys["5V"] + ys["G"]) // 2 + 20), "two legs, above the board", 30, fill=GREY)
    # 10 uF across 3V and G
    x = 1130
    p.d.line([(760, ys["3V"]), (x, ys["3V"])], fill=INK, width=6)
    p.d.line([(x, ys["3V"]), (x, ys["G"])], fill=INK, width=6)
    part(p, x, ys["3V"] - 6, "10 uF", w=120, h=40, size=38)
    p.badge(x - 190, ys["3V"] + 60, 3)
    p.text((x + 140, ys["3V"] - 26), "+ leg in 3V,", 28, fill=GREY)
    p.text((x + 140, ys["3V"] + 14), "− leg onto the 470 uF's − leg", 28, fill=GREY)
    # ground wire
    p.conn(4, [(760, ys["G2"]), (1500, ys["G2"])], BLACK, (1130, ys["G2"]), text="bare wire", pads=False)
    p.finish_conns()
    p.pad(760, ys["G2"])
    for i, s in enumerate(("laid back along the board beside holes 13 to 17,", "a little above it. The four small capacitors and",
                           "the jacks' ground wire are soldered to it in job 2.")):
        p.text((1540, ys["G2"] - 40 + 40 * i), s, 30, fill=GREY)
    for i, s in enumerate(("Nothing in these four yet:", "the mic wires go in them in job 2.")):
        p.text((800, ys["17 16 15 14"] - 20 + 40 * i), s, 30, fill=GREY)
    for y in (ys["5V"], ys["G"], ys["3V"]):
        p.pad(760, y)
    return p.save("tb_job1_conn.png")


def cap_mark(p, x, y, down=True):
    """A small capacitor from a wire to the ground wire."""
    p.d.line([(x, y), (x, y + 20)], fill=INK, width=5)
    part(p, x, y + 37, "2.2n", w=44, h=17, size=24)
    p.d.line([(x, y + 54), (x, y + 60)], fill=INK, width=5)
    for i, half in enumerate((26, 17, 8)):
        p.d.line([(x - half, y + 60 + 11 * i), (x + half, y + 60 + 11 * i)], fill=INK, width=5)


def conn_job2():
    p = Pic(2400, 1170)
    p.box(60, 60, 560, 1040, "4 mic jacks", "in the box wall", C_PUR, bottom=True)
    p.box(1600, 60, 2340, 1040, "Teensy 4.1", "", C_TAN, bottom=True)
    mics = [(1, 170, "14", PURPLE), (2, 280, "15", BLUE), (3, 390, "16", PURPLE), (4, 500, "17", BLUE)]
    for n, y, pin, col in mics:
        p.lab(560, y, "Jack %d  T" % n, "r", 38); p.lab(1600, y, pin, "l", 44)
        p.conn(n, [(560, y), (1600, y)], col, (660, y), name=None)
    yr, ys = 700, 830
    p.lab(560, yr, "R, all four", "r", 38); p.lab(1600, yr, "the 10 uF's + leg (3V)", "l", 38)
    p.conn(5, [(1600, yr), (560, yr)], ORANGE, (1080, yr))
    p.lab(560, ys, "S, all four", "r", 38); p.lab(1600, ys, "the bare ground wire", "l", 38)
    p.conn(6, [(1600, ys), (560, ys)], BLACK, (1080, ys))
    p.finish_conns()
    for n, y, pin, col in mics:
        part(p, 860, y, "1k")
        cap_mark(p, 1270 if n % 2 else 1420, y)
    p.text((1200, 1110), "White box: a 1 k resistor in the wire.   2.2n with the ground mark: a 2.2 nF capacitor from that wire "
                         "to the bare ground wire, at the Teensy.", 30, fill=GREY, anchor="mm")
    return p.save("tb_job2_conn.png")


def conn_job3():
    p = Pic(2400, 1180)
    p.box(40, 160, 440, 560, "18650 holder", "battery OUT for now", C_GRN)
    p.box(640, 160, 1040, 700, "Lit button", "go by the letters on its tabs", C_GRN)
    p.box(1500, 60, 2360, 520, "Teensy 4.1", "", C_TAN)
    p.box(1500, 640, 2360, 1120, "Heltec", "its short battery lead", C_BLUE)
    p.lab(440, 350, "red lead  +", "r"); p.lab(440, 470, "black lead  −", "r")
    p.lab(640, 350, "C", "l"); p.lab(1040, 350, "NO", "r")
    p.lab(1040, 500, "+  (light)", "r")
    p.text((840, 640), "−  (light)", 42, True, anchor="mm")
    p.lab(1500, 250, "the 470 uF's + leg (5V)", "l", 38); p.lab(1500, 420, "the 470 uF's − leg (G)", "l", 38)
    p.lab(1500, 850, "Battery lead, red", "l"); p.lab(1500, 1000, "Battery lead, black", "l")
    p.conn(1, [(440, 350), (640, 350)], RED, (540, 350))
    p.conn(2, [(1040, 350), (1270, 350), (1270, 250), (1500, 250)], RED, (1150, 350))
    p.conn(3, [(1040, 350), (1040, 500)], RED, None, pads=False)
    p.conn(4, [(440, 470), (540, 470), (540, 880), (790, 880), (790, 700)], BLACK, (660, 880), "below")
    p.conn(5, [(890, 700), (890, 780), (1330, 780), (1330, 420), (1500, 420)], BLACK, (1330, 600), "right")
    p.conn(6, [(1040, 500), (1210, 500), (1210, 850), (1500, 850)], RED, (1355, 850), "below")
    p.conn(7, [(840, 700), (840, 1000), (1500, 1000)], BLACK, (1170, 1000), "below")
    p.finish_conns()
    p.badge(1100, 425, 3)
    p.text((1146, 425), "short link", 32, fill=GREY)
    part(p, 1385, 250, "22 uH", w=78, h=30, size=32)
    p.text((1385, 195), "inductor, in this wire only", 28, fill=GREY, anchor="mm")
    p.text((60, 1100), "Three wires meet on the − (light) tab: 4, 5 and 7.", 30, fill=GREY)
    return p.save("tb_job3_conn.png")


def conn_job4():
    p = Pic(2400, 1010)
    p.box(120, 60, 760, 950, "Teensy 4.1", "the row that starts G, 0, 1, 2", C_TAN, bottom=True)
    p.box(1640, 60, 2280, 950, "Heltec", "names are printed on it", C_BLUE, bottom=True)
    link = [(1, 170, "1", "4", GREEN, "hits and status, to the Heltec"),
            (2, 310, "0", "3", YELLOW, "settings and the time, to the Teensy"),
            (3, 450, "2", "41", BLUE, "the GPS's pulse, once a second"),
            (4, 590, RADIO_HOLE, "6", PURPLE, "high while the radio is sending"),
            (5, 730, "G  (the corner one)", "GND", BLACK, "ground")]
    for n, y, a, b, col, what in link:
        p.lab(760, y, a, "r", 44); p.lab(1640, y, b, "l", 44)
        p.conn(n, [(760, y), (1640, y)], col, (880, y), name=None)
        p.text((1130, y - 50), what, 28, fill=GREY, anchor="mm")
    p.finish_conns()
    for n, y, a, b, col, what in link[:4]:
        part(p, 1400, y, "1k")
    return p.save("tb_job4_conn.png")


def conn_job5():
    """The tilt sensor, on the Teensy."""
    p = Pic(2400, 700)
    p.box(160, 40, 760, 660, "GY-521 tilt sensor", "", C_GRN)
    p.box(1560, 40, 2320, 660, "Teensy 4.1", "", C_TAN)
    rows = [(1, 210, "SCL", "24", YELLOW), (2, 320, "SDA", "25", BLUE),
            (3, 430, "VCC", "3V  (between 12 and 24)", ORANGE), (4, 540, "GND", "the bare ground wire", BLACK)]
    for n, y, a, b, col in rows:
        p.lab(760, y, a, "r", 44); p.lab(1560, y, b, "l", 40)
        p.conn(n, [(760, y), (1560, y)], col, (1160, y))
    p.finish_conns()
    return p.save("tb_job5_conn.png")


# ---------------------------------------------------------------- the Teensy from above
BX0, BX1, BY0, PITCH = 950, 1450, 250, 70


def hole_xy(side, i):
    return (BX0 + 50 if side == "L" else BX1 - 50), BY0 + 80 + PITCH * i


def holes(job, name):
    """job 1-5: that job's holes bright, earlier jobs' holes pale; 0: everything."""
    NR = 24 if job == 0 else 19                # the job pictures stop two holes past 25: nothing goes in the rest
    p = Pic(2400, BY0 + 80 + PITCH * (NR - 1) + (120 if NR == 24 else 230))
    d = p.d
    yb = BY0 + 80 + PITCH * (NR - 1) + 70
    d.rounded_rectangle([BX0, BY0, BX1, yb], radius=14, fill=(206, 226, 200), outline=(60, 110, 60), width=5)
    d.rectangle([1110, BY0 - 60, 1290, BY0 + 90], fill=(200, 200, 205), outline=EDGE, width=4)
    p.text((1200, BY0 + 10), "USB", 34, True, anchor="mm")
    if NR == 24:
        d.rectangle([1100, BY0 + 80 + PITCH * 19 - 20, 1300, BY0 + 80 + PITCH * 23 + 40], fill=(214, 214, 218), outline=EDGE, width=3)
        p.text((1200, BY0 + 80 + PITCH * 21 + 10), "card slot", 30, fill=GREY, anchor="mm")
    else:                                      # a torn-off look: the board goes on below
        d.rectangle([BX0 - 6, yb - 22, BX1 + 6, yb + 8], fill="white")
        for x in range(BX0, BX1, 50):
            d.line([(x, yb - 22), (x + 25, yb - 22)], fill=(60, 110, 60), width=5)
        p.text((1200, yb + 40), "the board goes on to the card slot:", 28, fill=GREY, anchor="mm")
        p.text((1200, yb + 78), "nothing goes in those holes", 28, fill=GREY, anchor="mm")
    p.text((1200, BY0 + 80 + PITCH * 5), "Teensy 4.1", 40, True, fill=(60, 110, 60), anchor="mm")
    p.text((1200, BY0 + 80 + PITCH * 5 + 50), "seen from above,", 28, fill=(60, 110, 60), anchor="mm")
    p.text((1200, BY0 + 80 + PITCH * 5 + 86), "USB end at the top", 28, fill=(60, 110, 60), anchor="mm")
    # which holes each job uses: (side, index): job
    used = {("R", R_VIN): 1, ("R", R_G): 1, ("R", R_3V): 1, ("R", R_G2): 1,
            ("R", R_17): 2, ("R", R_16): 2, ("R", R_15): 2, ("R", R_14): 2,
            ("L", L_1): 4, ("L", L_0): 4, ("L", L_2): 4, ("L", L_G): 4, ("L", L_RADIO): 4,
            ("L", L_3V): 5, ("L", L_24): 5, ("L", L_25): 5}
    again = {5: [("R", R_G2)]}                 # holes from an earlier job that this job adds something to
    for side, names in (("L", LEFT), ("R", RIGHT)):
        for i, nm in enumerate(names[:NR]):
            x, y = hole_xy(side, i)
            j = used.get((side, i))
            now = j is not None and (job == 0 or j == job or (side, i) in again.get(job, []))
            before = j is not None and job and j < job
            r = 22 if now else 15
            d.ellipse([x - r, y - r, x + r, y + r], fill=(240, 200, 70) if now else (225, 205, 120) if before else (236, 236, 226),
                      outline=(110, 80, 0) if (now or before) else (150, 150, 140), width=4 if now else 2)
            d.ellipse([x - 7, y - 7, x + 7, y + 7], fill="white")
            p.text((x + (44 if side == "L" else -44), y), nm, 34 if now else 28, now, fill=INK if now else GREY,
                   anchor="lm" if side == "L" else "rm")
    # the extra hole beside the right-hand G: not used, and easy to mistake for it
    x, y = hole_xy("R", R_G)
    d.ellipse([x - 120 - 13, y - 13, x - 120 + 13, y + 13], fill=(236, 236, 226), outline=(150, 150, 140), width=2)

    def call(side, i, n, col, lines, dy=0):
        """a line from a hole out to the side, a numbered badge and what goes in the hole"""
        x, y = hole_xy(side, i)
        if side == "R":
            x1, bx, tx, anchor = 1820, 1860, 1905, "lm"
        else:
            x1, bx, tx, anchor = 580, 540, 495, "rm"
        y1 = y + dy
        p.wire([(x, y), ((x + x1) // 2, y), ((x + x1) // 2, y1), (x1, y1)] if dy else [(x, y), (x1, y)], col, 12)
        if job:
            p.badge(bx, y1, n, r=28, size=34)
        else:                                  # the picture of everything: say which job, wire numbers repeat
            jn = n if isinstance(n, str) else used[(side, i)]
            lines = ["Job %s: %s" % (jn, lines[0])] + lines[1:]
            tx = bx - 28 if side == "R" else bx + 28
        for k, s in enumerate(lines):
            p.text((tx, y1 + 34 * (k - (len(lines) - 1) / 2)), s, 28, k == 0, fill=INK if k == 0 else GREY, anchor=anchor)

    if job in (0, 1):
        call("R", R_VIN, 1, RED, ["470 uF, + leg", "the hole printed 5V: this is VIN"], dy=-60)
        call("R", R_G, 1, BLACK, ["470 uF, − leg (stripe side)", "the 1 uF (2) goes across", "this leg and the + leg"], dy=10)
        call("R", R_3V, 3, ORANGE, ["10 uF, + leg", "its − leg goes onto", "the 470 uF's − leg"], dy=110)
        call("R", R_G2, 4, BLACK, ["bare ground wire", "then laid back beside 13 to 17"] +
             (["the tilt sensor's ground goes onto it (job 5)"] if not job else []), dy=0)
    if job in (0, 2):
        for k, (i, n, col) in enumerate(((R_14, 1, PURPLE), (R_15, 2, BLUE), (R_16, 3, PURPLE), (R_17, 4, BLUE))):
            call("R", i, n, col, ["mic %d, through its 1 k" % n] + (["and a 2.2 nF from it to the ground wire"] if n == 1 else []))
    if job in (0, 4):
        call("L", L_G, 5, BLACK, ["to Heltec GND"])
        call("L", L_0, 2, YELLOW, ["from Heltec 3, through 1 k"])
        call("L", L_1, 1, GREEN, ["to Heltec 4, through 1 k"])
        call("L", L_2, 3, BLUE, ["GPS pulse: from Heltec 41, 1 k"])
        call("L", L_RADIO, 4, PURPLE, ["radio sending: from Heltec 6, 1 k"])
    if job in (0, 5):
        call("L", L_3V, 3, ORANGE, ["tilt sensor VCC", "tight underneath: a small joint,", "wire toward the middle"], dy=-90)
        call("L", L_24, 1, YELLOW, ["tilt sensor SCL"])
        call("L", L_25, 2, BLUE, ["tilt sensor SDA"], dy=60)
    if job == 5:
        call("R", R_G2, 4, BLACK, ["tilt sensor GND", "onto the bare ground wire"])
    if job in (0, 1, 2, 5):
        # the ground wire, drawn beside the board's edge
        gx = BX1 + 70
        y0, y1 = hole_xy("R", R_17)[1] - 20, hole_xy("R", R_G2)[1]
        p.d.line([(gx, y0), (gx, y1)], fill=INK, width=8)
    title = {0: "Everything that goes on the Teensy", 1: "Job 1: capacitors and the ground wire", 2: "Job 2: the four mic wires",
             4: "Job 4: the wires to the Heltec", 5: "Job 5: the tilt sensor"}[job]
    p.text((1200, 70), title, 46, True, anchor="mm")
    p.text((1200, 130), ("every hole that gets used; all the others stay empty" if not job else "bright holes: this job" +
                         ("   |   pale yellow: done in an earlier job" if job > 1 else "")), 28, fill=GREY, anchor="mm")
    p.text((BX1 - 190, hole_xy("R", R_G)[1]), "not this one", 22, fill=GREY, anchor="rm")
    if job in (0, 1, 2, 5):
        p.text((BX1 + 90, hole_xy("R", R_13)[1] - 4), "ground", 24, fill=GREY)
        p.text((BX1 + 90, hole_xy("R", R_13)[1] + 24), "wire", 24, fill=GREY)
    # keep only the part with something in it, plus a margin
    from PIL import ImageChops, Image
    box = ImageChops.difference(p.im, Image.new("RGB", p.im.size, "white")).getbbox()
    p.im = p.im.crop((max(box[0] - 50, 0), 0, min(box[2] + 50, p.im.size[0]), p.im.size[1]))
    return p.save(name)


def cut_pads():
    """The Teensy's underside at the USB end: the two pads to separate."""
    p = Pic(1800, 900)
    d = p.d
    d.rounded_rectangle([200, 200, 1500, 760], radius=14, fill=(206, 226, 200), outline=(60, 110, 60), width=5)
    d.rectangle([1380, 380, 1560, 580], fill=(200, 200, 205), outline=EDGE, width=4)
    p.text((1470, 480), "USB", 34, True, anchor="mm")
    for i in range(9):
        for y in (250, 710):
            d.ellipse([1290 - 130 * i - 15, y - 15, 1290 - 130 * i + 15, y + 15], fill=(236, 236, 226), outline=(150, 150, 140), width=2)
    p.text((1290, 300), "VIN", 28, True, anchor="mm"); p.text((1290, 660), "G", 28, True, anchor="mm")
    for y in (300, 360):
        d.rectangle([1410, y - 16, 1460, y + 16], fill=(240, 200, 70), outline=(110, 80, 0), width=3)
    d.line([(1435, 316), (1435, 344)], fill=(110, 80, 0), width=5)
    d.line([(1385, 330), (1485, 330)], fill=RED, width=8)
    d.ellipse([1345, 240, 1525, 420], outline=RED, width=6)
    p.text((900, 70), "The Teensy turned over, USB end", 44, True, anchor="mm")
    p.text((900, 130), "two small pads by the VIN corner, joined by a thin line of copper: cut that line", 30, fill=GREY, anchor="mm")
    p.text((1340, 330), "cut here", 34, True, fill=RED, anchor="rm")
    p.text((900, 840), "A sketch, not to scale: the card that comes with the Teensy shows the exact spot.", 28, fill=GREY, anchor="mm")
    return p.save("tb_cut_pads.png")


def all_pictures():
    pics = {"overview": overview(), "cut": cut_pads(), "conn1": conn_job1(), "conn2": conn_job2(), "conn3": conn_job3(),
            "conn4": conn_job4(), "conn5": conn_job5(), "holes1": holes(1, "tb_job1_holes.png"),
            "holes2": holes(2, "tb_job2_holes.png"), "holes4": holes(4, "tb_job4_holes.png"),
            "holes5": holes(5, "tb_job5_holes.png"), "holes_all": holes(0, "tb_holes_all.png")}
    pics["pods"] = IMG / "v2_pods_conn.png"
    return pics


if __name__ == "__main__":
    for k, v in all_pictures().items():
        print(k, v.name)
