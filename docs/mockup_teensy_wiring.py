"""Mockup: how a Teensy 4.1 would be wired into the SNAPR target box (Dec 29, 2026; for Sean to check, nothing built).
The Teensy listens to the four mics (it records their whole sound); the Heltec keeps the radio, GPS, tilt sensor and
Bluetooth. No LM339, no pots, no 5 V board. Plan and parts: docs/teensy_wiring.md.
Needs pillow.  Run from docs/: python mockup_teensy_wiring.py  ->  img/mock_teensy_wiring.png"""
from remote_pictures_v2 import Pic, INK, GREY, RED, ORANGE, BLACK, BLUE, GREEN, YELLOW, PURPLE, C_PUR, C_GRN, C_TAN, C_BLUE


def resistor(p, x, y, label="1k"):
    p.d.rectangle([x - 62, y - 26, x + 62, y + 26], fill="white", outline=INK, width=5)
    p.text((x, y), label, 30, True, anchor="mm")


def picture():
    p = Pic(2400, 1640)
    p.text((1200, 50), "Target box with a Teensy 4.1: what connects to what", 46, True, anchor="mm")
    # boxes
    p.box(60, 330, 520, 1190, "4 mic jacks", "as now", C_PUR, bottom=True)
    p.box(900, 330, 1500, 1190, "Teensy 4.1", "in its own mount in the case", C_TAN, bottom=True)
    p.box(1880, 330, 2340, 1190, "Heltec", "radio, GPS, tilt: as now", C_BLUE, bottom=True)
    p.box(900, 110, 1500, 240, "18650 + lit button", "", C_GRN)
    # jack side
    mics = [(1, 420, "14", PURPLE), (2, 510, "15", BLUE), (3, 600, "16", PURPLE), (4, 690, "17", BLUE)]
    for n, y, pin, col in mics:
        p.lab(520, y, "Tip, mic %d" % n, "r", 36)
        p.lab(900, y, pin, "l", 44)
        p.conn(n, [(520, y), (900, y)], col, (600, y), name=None)
    p.lab(520, 830, "Ring, all four", "r", 36); p.lab(900, 830, "3.3V", "l", 44)
    p.conn(5, [(900, 830), (520, 830)], ORANGE, (710, 830))
    p.lab(520, 940, "Sleeve, all four", "r", 36); p.lab(900, 940, "GND", "l", 44)
    p.conn(6, [(900, 940), (520, 940)], BLACK, (710, 940))
    # power
    p.conn(7, [(1080, 240), (1080, 330)], RED, (1010, 285), "left", text="BAT+ to VIN")
    p.conn(8, [(1320, 240), (1320, 330)], BLACK, (1390, 285), "right", text="GND")
    p.lab(1080, 372, "VIN", "l", 40); p.text((1320, 372), "GND", 40, True, anchor="mm")
    # link to the Heltec
    link = [(9, 470, "1", "4", GREEN, "data to the Heltec"), (10, 620, "0", "3", YELLOW, "settings to the Teensy"),
            (11, 770, "2", "6", BLUE, "time mark (GPS clock)"), (12, 940, "GND", "GND", BLACK, "ground")]
    for n, y, a, b, col, what in link:
        p.lab(1500, y, a, "r", 44); p.lab(1880, y, b, "l", 44)
        p.conn(n, [(1500, y), (1880, y)], col, (1570, y), name=None)
        p.text((1690, y - 52), what, 28, fill=GREY, anchor="mm")
    p.finish_conns()
    for n, y, pin, col in mics:
        resistor(p, 760, y)
    for n, y, a, b, col, what in link[:3]:
        resistor(p, 1760, y)
    # notes
    notes = [("No board: every wire is soldered straight into the Teensy's hole (Sean, Dec 29).", True),
             ("White boxes on a wire: a 1 k resistor soldered into that wire, under heat shrink (7 in all). They protect the pins.", False),
             ("On the Teensy: 10 uF across the 3.3V and GND holes that sit side by side. Only if readings are noisy: 2.2 nF from 14, 15, 16, 17 to GND.", False),
             ("First, on the bare Teensy: cut the two small VIN-VUSB pads underneath (as on BLIPR), so its USB can never feed the battery.", True),
             ("No 5 V board: the Teensy runs straight from the cell through the button. No LM339 chip and no trigger-level pots.", False),
             ("The Heltec keeps its battery lead, GPS cable, tilt sensor (17, 18) and antennas. Its holes 6, 3 and 4 are reused; 45 stays empty.", False),
             ("A microSD card in the Teensy keeps each shot's recording, like BLIPR.", False)]
    for i, (s, b) in enumerate(notes):
        p.text((60, 1270 + 58 * i), s, 32, b, fill=INK if b else GREY)
    return p.save("mock_teensy_wiring.png")


if __name__ == "__main__":
    print(picture().name)
