"""Pictures for the SNAPR bench test guide, v2 style (Dec 10): a "what connects to what" picture per job, with the
same wire numbers as the tables in make_build_doc_v2.py. Same wiring as build_pictures.py (which still draws the
original guide's pictures, and the whole-board picture img/job_all.png that v2 reuses). Writes img/v2b_*.png.
Needs pillow.  Run: python bench_pictures_v2.py"""
from remote_pictures_v2 import (Pic, chip, RED, ORANGE, BLACK, BLUE, GREEN, YELLOW, PURPLE, GREY, C_BLUE, C_GRN,
                                C_TAN, C_PUR, IMG)


def overview():
    p = Pic(2400, 760)

    def arrow(a, b, label=None):
        p.d.line([a, b], fill=(90, 90, 90), width=12)
        dx, dy = (1 if b[0] > a[0] else -1 if b[0] < a[0] else 0), (1 if b[1] > a[1] else -1 if b[1] < a[1] else 0)
        back = (b[0] - 34 * dx, b[1] - 34 * dy)
        p.d.polygon([b, (back[0] - 20 * dy, back[1] - 20 * dx), (back[0] + 20 * dy, back[1] + 20 * dx)], fill=(90, 90, 90))
        if label:
            p.text(((a[0] + b[0]) / 2, a[1] - 40), label, 30, fill=GREY, anchor="mm")

    p.box(60, 330, 480, 630, "Mic board", "job 3", C_PUR)
    p.box(700, 290, 1240, 670, "The board", "jobs 2 and 4", C_TAN)
    p.text((970, 490), "LM339 chip", 40, True, anchor="mm")
    p.text((970, 550), "2 trigger-level pots", 40, True, anchor="mm")
    p.box(1460, 290, 1880, 670, "Heltec", "job 5", C_BLUE)
    p.text((1670, 490), "times the", 40, True, anchor="mm")
    p.text((1670, 550), "two signals", 40, True, anchor="mm")
    p.box(2080, 370, 2360, 590, "Mac", "USB-C", C_GRN)
    p.box(700, 30, 1240, 180, "18650 + lit button", "job 1", C_GRN)
    arrow((480, 480), (700, 480), "mic signal")
    arrow((1240, 480), (1460, 480), "UP and DOWN")
    arrow((1880, 480), (2080, 480))
    arrow((970, 180), (970, 290))
    p.text((1000, 235), "power", 30, fill=GREY)
    return p.save("v2b_overview.png")


def job1():
    p = Pic(2400, 1120)
    p.box(40, 160, 440, 540, "18650 holder", "battery OUT for now", C_GRN)
    p.box(640, 160, 1030, 680, "Lit button", "go by the letters on its tabs", C_GRN)
    p.box(1240, 40, 1620, 1080, "The board", "three bare-wire rails", C_TAN)
    p.box(1860, 40, 2370, 1080, "Heltec", "names are printed on it", C_BLUE)
    p.pill(1262, 290, 1598, 540, "BAT+ rail", RED, 50)
    p.pill(1262, 600, 1598, 720, "3V3 rail", ORANGE, 50)
    p.pill(1262, 780, 1598, 1040, "GND rail", BLACK, 50)
    p.lab(440, 350, "red lead  +", "r"); p.lab(440, 460, "black lead  −", "r")
    p.lab(640, 350, "C", "l"); p.lab(1030, 350, "NO", "r")
    p.lab(1030, 470, "+  (light)", "r"); p.lab(1030, 590, "−  (light)", "r")
    p.lab(1860, 350, "Battery lead, red", "l"); p.lab(1860, 660, "3V3", "l")
    p.lab(1860, 850, "GND", "l"); p.lab(1860, 970, "Battery lead, black", "l")
    for i, s in enumerate(("Battery lead: the short one", "with the tiny white plug.", "Leave it unplugged.")):
        p.text((2115, 200 + 36 * i), s, 28, fill=GREY, anchor="mm")
    p.conn(1, [(440, 350), (640, 350)], RED, (540, 350))
    p.conn(2, [(1030, 350), (1262, 350)], RED, (1146, 350))
    p.conn(3, [(1030, 470), (1262, 470)], RED, (1146, 470))
    p.conn(4, [(1030, 590), (1146, 590), (1146, 840), (1262, 840)], BLACK, (1146, 715), "left")
    p.conn(5, [(440, 460), (540, 460), (540, 970), (1262, 970)], BLACK, (850, 970))
    p.conn(6, [(1860, 350), (1598, 350)], RED, (1729, 350))
    p.conn(7, [(1860, 660), (1598, 660)], ORANGE, (1729, 660))
    p.conn(8, [(1860, 850), (1598, 850)], BLACK, (1729, 850))
    p.conn(9, [(1860, 970), (1598, 970)], BLACK, (1729, 970))
    p.finish_conns()
    return p.save("v2b_job1_conn.png")


def job2():
    p = Pic(2400, 1010)
    pin = chip(p, 200, used=(3, 8, 9, 10, 11, 12))
    p.pill(160, 330, 540, 470, "BAT+ rail", RED, 50)
    p.conn(1, [(540, 400), pin(3)], RED, (770, 400))
    p.d.line([(1090, 400), (1310, 400)], fill=(120, 120, 120), width=8)
    p.d.ellipse([1160, 366, 1240, 434], fill=(235, 160, 40), outline=(120, 80, 0), width=4)
    p.badge(1200, 318, 4)
    p.text((1200, 452), "100 nF capacitor, underneath", 24, fill=GREY, anchor="mm")
    X = 1560
    p.wire([(X, 400), (X, 800)], BLACK, 22)
    for n in (8, 9, 10, 11):
        p.wire([pin(n), (X, pin(n)[1])], BLACK, 22)
    p.pill(1960, 330, 2340, 470, "GND rail", BLACK, 50)
    p.conn(2, [pin(12), (1960, 400)], BLACK, (1780, 400))
    p.finish_conns()
    for n in (8, 9, 10, 11, 12):
        p.pad(*pin(n)); p.dot(X, pin(n)[1], BLACK)
    p.badge(X + 90, 650, 3)
    p.text((X + 140, 630), "one bare wire underneath,", 30, fill=GREY)
    p.text((X + 140, 670), "soldered to pins 8, 9, 10, 11 and 12", 30, fill=GREY)
    return p.save("v2b_job2_conn.png")


def job3():
    p = Pic(2400, 1040)
    pin = chip(p, 200, used=(4, 7))
    p.box(60, 200, 560, 760, "Mic board", "MAX4466", C_PUR)
    p.lab(560, 380, "VCC", "r"); p.lab(560, 500, "OUT", "r"); p.lab(560, 660, "GND", "r")
    p.pill(620, 40, 900, 150, "3V3 rail", ORANGE, 44)
    p.pill(430, 880, 810, 1000, "GND rail", BLACK, 50)
    p.conn(1, [(560, 380), (760, 380), (760, 150)], ORANGE, (760, 265), "right")
    p.conn(2, [(560, 500), pin(4)], PURPLE, (740, 500), "below")
    p.conn(3, [pin(4), (920, 500), (920, 800), pin(7)], PURPLE, (920, 650), "left", text="short link")
    p.conn(4, [(560, 660), (620, 660), (620, 880)], BLACK, (620, 770), "right")
    p.finish_conns()
    p.dot(920, 500, PURPLE)
    return p.save("v2b_job3_conn.png")


def job4():
    p = Pic(2400, 1040)
    pin = chip(p, 200, used=(5, 6))
    p.box(420, 60, 800, 420, "Pot A", "upper level", C_BLUE)
    p.box(420, 620, 800, 980, "Pot B", "lower level", C_BLUE)
    p.lab(420, 220, "left", "l"); p.lab(420, 360, "right", "l"); p.lab(800, 290, "middle", "r")
    p.lab(420, 780, "left", "l"); p.lab(420, 920, "right", "l"); p.lab(800, 850, "middle", "r")
    p.pill(30, 170, 290, 270, "3V3 rail", ORANGE, 40); p.pill(30, 310, 290, 410, "GND rail", BLACK, 40)
    p.pill(30, 730, 290, 830, "GND rail", BLACK, 40); p.pill(30, 870, 290, 970, "3V3 rail", ORANGE, 40)
    p.conn(1, [(420, 220), (290, 220)], ORANGE, (355, 220), None)
    p.conn(3, [(420, 360), (290, 360)], BLACK, (355, 360), None)
    p.conn(4, [(420, 780), (290, 780)], BLACK, (355, 780), None)
    p.conn(6, [(420, 920), (290, 920)], ORANGE, (355, 920), None)
    p.conn(2, [(800, 290), (900, 290), (900, 600), pin(5)], GREEN, (900, 445), "left")
    p.conn(5, [(800, 850), (900, 850), (900, 700), pin(6)], GREEN, (850, 850), "below")
    p.finish_conns()
    return p.save("v2b_job4_conn.png")


def job5():
    p = Pic(2400, 1010)
    pin = chip(p, 200, used=(1, 2))
    p.box(160, 100, 660, 640, "Heltec", "go by the printed numbers", C_BLUE, bottom=True)
    p.lab(660, 200, "6", "r", 50); p.lab(660, 300, "4", "r", 50)
    p.conn(2, [pin(1), (660, 200)], YELLOW, (830, 200), "above")
    p.conn(1, [pin(2), (660, 300)], BLUE, (830, 300), "below")
    p.finish_conns()
    p.text((1460, 200), "pin 1: the DOWN signal", 32, fill=GREY)
    p.text((1460, 300), "pin 2: the UP signal", 32, fill=GREY)
    return p.save("v2b_job5_conn.png")


def all_pictures():
    d = {"overview": overview(), "all": IMG / "job_all.png"}
    for i, fn in enumerate((job1, job2, job3, job4, job5), 1):
        d[f"conn{i}"] = fn()
    return d


if __name__ == "__main__":
    for k, v in all_pictures().items():
        print(k, v)
