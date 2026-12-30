"""Mockup: how a Teensy 4.1 is wired into the SNAPR target box (Dec 29, 2026; for Sean to check, nothing built).
The "from scratch" wiring (Dec 29, late): the Teensy is the measuring board (the four mics, the tilt sensor, the hit
math, the GPS pulse for the time stamp); the Heltec is the talking board (radio, Bluetooth, the GPS's text, charging,
the settings). No LM339, no pots, no 5 V board. A power filter (22 uH + 470 uF + 1 uF, as on BLIPR) keeps the
Heltec's transmitter out of the Teensy's supply. Plan and parts: docs/teensy_wiring.md; the boards' talk: firmware/LINK.md.
Needs pillow.  Run from docs/: python mockup_teensy_wiring.py  ->  img/mock_teensy_wiring.png"""
from remote_pictures_v2 import Pic, INK, GREY, RED, ORANGE, BLACK, BLUE, GREEN, YELLOW, PURPLE, C_PUR, C_GRN, C_TAN, C_BLUE

TOP = 560                    # top edge of the three big boxes
JX, TX0, TX1, HX = 500, 960, 1540, 1900   # jack box right edge, Teensy left and right edges, Heltec left edge


def part(p, x, y, label, w=62, h=26, size=30):
    """A part soldered into a wire: a white box with its value."""
    p.d.rectangle([x - w, y - h, x + w, y + h], fill="white", outline=INK, width=5)
    p.text((x, y), label, size, True, anchor="mm")


def ground(p, x, y):
    """The ground mark: three short bars."""
    for i, half in enumerate((26, 17, 8)):
        p.d.line([(x - half, y + 11 * i), (x + half, y + 11 * i)], fill=INK, width=5)


def cap_to_ground(p, x, y, label="2.2n"):
    """A small capacitor from a wire down to ground, on the Teensy's side of the resistor."""
    p.d.line([(x, y), (x, y + 20)], fill=INK, width=5)
    part(p, x, y + 37, label, w=44, h=17, size=24)
    p.d.line([(x, y + 54), (x, y + 60)], fill=INK, width=5)
    ground(p, x, y + 60)


def picture():
    from teensy_box_pictures import RADIO_HOLE          # the Teensy hole for the "radio is sending" wire: one place
    H = 1420                                            # height of the Teensy and Heltec boxes
    p = Pic(2400, TOP + H + 560)
    p.text((1200, 50), "Target box with a Teensy 4.1: what connects to what", 46, True, anchor="mm")
    # boxes
    p.box(60, TOP, JX, TOP + 800, "4 mic jacks", "as now", C_PUR, bottom=True)
    p.box(60, TOP + 870, JX, TOP + H, "Tilt sensor", "GY-521", C_GRN, bottom=True)
    p.box(TX0, TOP, TX1, TOP + H, "Teensy 4.1", "mics, tilt, hit math", C_TAN, bottom=True)
    p.box(HX, TOP, 2340, TOP + H, "Heltec", "radio, GPS, Bluetooth", C_BLUE, bottom=True)
    p.box(TX0, 110, TX1, 240, "18650 + lit button", "", C_GRN)
    # jack side
    mics = [(1, TOP + 90, "14", PURPLE), (2, TOP + 190, "15", BLUE), (3, TOP + 290, "16", PURPLE), (4, TOP + 390, "17", BLUE)]
    for n, y, pin, col in mics:
        p.lab(JX, y, "Tip, mic %d" % n, "r", 36)
        p.lab(TX0, y, pin, "l", 44)
        p.conn(n, [(JX, y), (TX0, y)], col, (580, y), name=None)
    yr, yg = TOP + 520, TOP + 620
    p.lab(JX, yr, "Ring, all four", "r", 36); p.lab(TX0, yr, "3.3V", "l", 44)
    p.conn(5, [(TX0, yr), (JX, yr)], ORANGE, (730, yr))
    p.lab(JX, yg, "Sleeve, all four", "r", 36); p.lab(TX0, yg, "GND", "l", 44)
    p.conn(6, [(TX0, yg), (JX, yg)], BLACK, (730, yg))
    # tilt sensor, on the Teensy
    tilt = [(14, TOP + 940, "SCL", "24", YELLOW), (15, TOP + 1030, "SDA", "25", BLUE),
            (16, TOP + 1120, "VCC", "3.3V (by 12)", ORANGE), (17, TOP + 1210, "GND", "ground wire", BLACK)]
    for n, y, a, b, col in tilt:
        p.lab(JX, y, a, "r", 36); p.lab(TX0, y, b, "l", 40)
        p.conn(n, [(JX, y), (TX0, y)], col, (730, y), name=None)
    # power, with the filter
    xv, xn = 1120, 1380
    p.conn(7, [(xv, 240), (xv, TOP)], RED, (xv - 80, 290), "left", text="BAT+")
    p.conn(8, [(xn, 240), (xn, TOP)], BLACK, (xn + 80, 290), "right", text="GND")
    p.lab(xv, TOP + 42, "VIN", "l", 40); p.text((xn, TOP + 42), "GND", 40, True, anchor="mm")
    # the wires to the Heltec
    link = [(9, TOP + 140, "1", "4", GREEN, "hits and status"),
            (10, TOP + 300, "0", "3", YELLOW, "settings and the time"),
            (11, TOP + 460, "2", "41", BLUE, "GPS pulse, once a second"),
            (12, TOP + 620, RADIO_HOLE, "6", PURPLE, "high while the radio sends"),
            (13, TOP + 780, "GND", "GND", BLACK, "ground")]
    for n, y, a, b, col, what in link:
        p.lab(TX1, y, a, "r", 44); p.lab(HX, y, b, "l", 44)
        p.conn(n, [(TX1, y), (HX, y)], col, (1610, y), name=None)
        p.text((1720, y - 52), what, 26, fill=GREY, anchor="mm")
    p.finish_conns()
    for n, y, pin, col in mics:
        part(p, 700, y, "1k")
        cap_to_ground(p, 826 if n % 2 else 912, y)   # staggered, so one's ground mark doesn't run into the next wire
    for n, y, a, b, col, what in link[:4]:
        part(p, 1790, y, "1k")
    for i, t in enumerate(("The GPS module stays", "plugged into the Heltec.", "Holes 45, 17 and 18", "stay empty.")):
        p.text((2120, TOP + 930 + 40 * i), t, 30, fill=GREY, anchor="mm")
    # the power filter: inductor in the red wire, two capacitors from VIN to GND right at the Teensy
    part(p, xv, 365, "22 uH", w=78, h=30, size=32)
    yc = 470
    p.d.line([(xv, yc), (xn, yc)], fill=INK, width=6)
    for x in (xv, xn):
        p.pad(x, yc)
    part(p, (xv + xn) // 2, yc, "470 uF + 1 uF", w=118, h=30, size=30)
    p.text((xv - 110, 365), "inductor, in the red wire", 30, fill=GREY, anchor="rm")
    p.text((xv - 110, 405), "to the Teensy only", 30, fill=GREY, anchor="rm")
    p.text((xn + 60, yc - 22), "two capacitors across the Teensy's", 30, fill=GREY, anchor="lm")
    p.text((xn + 60, yc + 18), "VIN and GND holes", 30, fill=GREY, anchor="lm")
    # notes
    notes = [("No board: every wire is soldered straight into the Teensy's hole (Sean, Dec 29).", True),
             ("White boxes on a wire: a part soldered into that wire, under heat shrink. Eight 1 k resistors protect the pins.", False),
             ("The Teensy measures: four mics, the tilt sensor, the hit, the time. The Heltec talks: radio, Bluetooth, GPS, charging, settings.", True),
             ("Wire 11 takes the GPS's pulse from Heltec hole 41 (where it already arrives) on to the Teensy. Wire 12 is high while the radio sends.", False),
             ("Teensy holes %s, 3.3V (by 12) and VIN have the least room under the case's holder: small joints there." % RADIO_HOLE, False),
             ("Power filter, as on BLIPR: 22 uH in the Teensy's red wire, then 470 uF + 1 uF from VIN to GND at the Teensy.", False),
             ("Small boxes with the ground mark: 2.2 nF from pins 14, 15, 16, 17 to GND, at the Teensy. Also 10 uF across 3.3V and GND.", False),
             ("First, on the bare Teensy: cut the two small VIN-VUSB pads underneath (as on BLIPR), so its USB can never feed the battery.", True),
             ("No 5 V board, no LM339 chip, no trigger-level pots. The Heltec keeps its battery lead, GPS cable and antennas.", False)]
    for i, (s, b) in enumerate(notes):
        p.text((60, TOP + H + 80 + 50 * i), s, 30, b, fill=INK if b else GREY)
    return p.save("mock_teensy_wiring.png")


if __name__ == "__main__":
    print(picture().name)
