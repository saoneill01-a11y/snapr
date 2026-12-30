"""Picture: the Teensy target box's bench test on a solderless breadboard (Dec 29, 2026; Sean asked for it, to try
both boards and their programs before anything is soldered into the Teensy for good). A Teensy 4.1 WITH pins sits
across the middle gap; everything else is pushed in beside it. Same wiring as docs/teensy_wiring.md, except power:
in this test the Teensy runs from its Micro-USB cable, so there is no battery, no button and no power filter here.
Same breadboard look as bench_bb_pictures.py (the first rows of a full-size board, a-e / f-j, strips both sides).
Needs pillow.  Run from docs/: python teensy_bb_picture.py  ->  img/tb_breadboard.png"""
from remote_pictures_v2 import Pic, F, RED, ORANGE, BLACK, BLUE, GREEN, YELLOW, PURPLE, GREY, INK, EDGE
from teensy_box_pictures import LEFT, RIGHT, RADIO_HOLE

BG = (247, 245, 238)
LP, LM, RP, RM = 0, 1, 16, 17                                  # the strips, in hole units
COL = dict(zip("abcde", range(3, 8))); COL.update(zip("fghij", range(10, 15)))
TL, TR = COL["d"], COL["h"]                                    # the Teensy's two rows of pins
PT, BX, BY = 62, 690, 400
NROW = 26                                                       # rows drawn: the Teensy takes 1 to 24


def X(u): return BX + u * PT
def Y(r): return BY + (r - 1) * PT


def picture():
    p = Pic(2560, 2330)
    d = p.d
    p.text((1280, 60), "Bench test on a breadboard: the Teensy target box before anything is soldered", 50, True, anchor="mm")
    p.text((1280, 125), "A Teensy 4.1 WITH pins, USB end at row 1. Every wire end goes in the ROW shown;", 34, fill=GREY, anchor="mm")
    p.text((1280, 168), "any free hole in that row, on that side of the gap, will do.", 34, fill=GREY, anchor="mm")
    # the board
    d.rounded_rectangle([X(-0.9), Y(-0.6), X(17.9), Y(NROW + 1.0)], radius=16, fill=BG, outline=(150, 150, 150), width=4)
    for u, col in ((LP - 0.5, RED), (LM + 0.5, BLUE), (RP - 0.5, RED), (RM + 0.5, BLUE)):
        d.line([(X(u), Y(0.6)), (X(u), Y(NROW + 0.4))], fill=col, width=5)
    p.text((X(LP), BY - 62), "+", 36, True, fill=RED, anchor="mm"); p.text((X(LM), BY - 62), "−", 36, True, fill=BLUE, anchor="mm")
    p.text((X(LP), BY - 150), "not", 26, fill=GREY, anchor="mm"); p.text((X(LP), BY - 120), "used", 26, fill=GREY, anchor="mm")
    p.text((X(LM) + 8, BY - 135), "GND", 30, True, anchor="lm")
    p.text((X(RP), BY - 62), "+", 36, True, fill=RED, anchor="mm"); p.text((X(RM), BY - 62), "−", 36, True, fill=BLUE, anchor="mm")
    p.text((X(RP) + 4, BY - 135), "3.3 V", 30, True, fill=(200, 110, 0), anchor="rm")
    p.text((X(RM) - 4, BY - 135), "GND", 30, True, anchor="lm")
    for ch, u in COL.items():
        p.text((X(u), Y(0.15)), ch, 28, True, fill=(90, 90, 90), anchor="mm")
    for r in range(1, NROW + 1):
        for u in (2, 15):
            p.text((X(u), Y(r)), str(r), 26, r % 5 == 0, fill=(90, 90, 90), anchor="mm")
        for u in [LP, LM, RP, RM] + list(COL.values()):
            d.ellipse([X(u) - 7, Y(r) - 7, X(u) + 7, Y(r) + 7], fill=(120, 120, 120))
    d.line([(X(8.5), Y(0.7)), (X(8.5), Y(NROW + 0.3))], fill=(215, 212, 200), width=10)
    # the Teensy: rows 1 to 24, its pins in columns d and h
    d.rounded_rectangle([X(TL - 0.45), Y(0.5), X(TR + 0.45), Y(24.5)], radius=10, fill=(60, 130, 80), outline=(30, 80, 45), width=4)
    d.rectangle([X(8.5) - 70, Y(0.5) - 46, X(8.5) + 70, Y(1.6)], fill=(200, 200, 205), outline=EDGE, width=4)
    p.text((X(8.5), Y(0.9)), "USB", 30, True, anchor="mm")
    p.text((X(8.5), Y(8)), "Teensy 4.1", 40, True, fill="white", anchor="mm")
    p.text((X(8.5), Y(8.7)), "with pins", 28, fill="white", anchor="mm")
    d.rectangle([X(8.5) - 80, Y(20.4), X(8.5) + 80, Y(24.3)], fill=(214, 214, 218), outline=EDGE, width=3)
    p.text((X(8.5), Y(22.3)), "card", 26, fill=GREY, anchor="mm")
    for i in range(24):
        for u, names in ((TL, LEFT), (TR, RIGHT)):
            d.ellipse([X(u) - 11, Y(i + 1) - 11, X(u) + 11, Y(i + 1) + 11], fill=(240, 200, 70), outline=(110, 80, 0), width=3)
            p.text((X(u) + (30 if u == TL else -30), Y(i + 1)), names[i], 25, True, fill="white", anchor="lm" if u == TL else "rm")

    def wire(pts, col, w=14):
        p.wire([(X(a), Y(b)) for a, b in pts], col, w)
        for a, b in (pts[0], pts[-1]):
            d.ellipse([X(a) - 10, Y(b) - 10, X(a) + 10, Y(b) + 10], fill=col, outline=EDGE, width=3)

    def lead(side, row, col, lines, at=None, hole=None):
        """a wire that comes from off the board: its end in a hole, its name out at the side"""
        u = hole if hole is not None else (COL["a"] if side == "L" else COL["j"])
        x0, y0 = X(u), Y(row)
        y1 = Y(at if at is not None else row)
        x1 = X(-1.6) if side == "L" else X(18.6)
        p.wire([(x0, y0), (x1, y0)] if y1 == y0 else [(x0, y0), (X(-1.3) if side == "L" else X(18.3), y0), (x1, y1)], col, 14)
        d.ellipse([x0 - 10, y0 - 10, x0 + 10, y0 + 10], fill=col, outline=EDGE, width=3)
        for k, s in enumerate(lines):
            p.text((x1 + (-18 if side == "L" else 18), y1 + 40 * (k - (len(lines) - 1) / 2)), s, 34, k == 0, fill=INK if k == 0 else GREY,
                   anchor="rm" if side == "L" else "lm")

    def cap(row, label):
        """a small capacitor from column j of a row to the right GND strip"""
        x0, x1, y = X(COL["j"]), X(RM), Y(row)
        d.line([(x0, y), (x1, y)], fill=INK, width=5)
        cx = (x0 + x1) / 2
        d.rectangle([cx - 44, y - 12, cx + 44, y + 13], fill="white", outline=INK, width=3)
        p.text((cx, y), label, 20, True, anchor="mm")
        for xx in (x0, x1):
            d.ellipse([xx - 8, y - 8, xx + 8, y + 8], fill="white", outline=INK, width=3)

    # jumpers on the board
    wire([(COL["b"], 1), (LM, 1)], BLACK)                          # Teensy G to the left GND strip
    wire([(COL["j"], 2), (RM, 2)], BLACK)                          # Teensy G to the right GND strip
    wire([(COL["i"], 3), (15.4, 3), (15.4, 4), (RP, 4)], ORANGE)   # Teensy 3V to the right 3.3 V strip
    # the Heltec's four wires and its ground
    lead("L", 9, BLACK, ["Heltec GND", "into the left GND strip"], hole=LM)
    lead("L", 2, YELLOW, ["from Heltec 3"], at=2.0)
    lead("L", 3, GREEN, ["to Heltec 4"], at=3.1)
    lead("L", 4, BLUE, ["from Heltec 41: the GPS pulse"], at=4.2)
    lead("L", 4 + (int(RADIO_HOLE) - 2), PURPLE, ["from Heltec 6: radio sending", "(these four wires each have", "a 1 k resistor in them)"], at=6.1)
    # the tilt sensor
    lead("L", 15, ORANGE, ["tilt sensor VCC"], at=14.6)
    lead("L", 16, YELLOW, ["tilt sensor SCL"])
    lead("L", 17, BLUE, ["tilt sensor SDA"], at=17.4)
    lead("L", 20, BLACK, ["tilt sensor GND", "into the left GND strip"], hole=LM)
    # the mics: wire in column i, capacitor from column j to the GND strip
    # each mic wire leaves its hole a little above the row's line, so it and that row's capacitor are two clear things
    for n, row, col in ((4, 10, BLUE), (3, 11, PURPLE), (2, 12, BLUE), (1, 13, PURPLE)):
        x0, y0, yl = X(COL["i"]), Y(row), Y(row) - 21
        p.wire([(x0, y0), (x0 + 22, yl), (X(18.6), yl)], col, 9)
        d.ellipse([x0 - 10, y0 - 10, x0 + 10, y0 + 10], fill=col, outline=EDGE, width=3)
        p.text((X(18.6) + 18, yl + 6), "mic %d: from jack %d's T lug" % (n, n), 34, True, anchor="lm")
    for row in (10, 11, 12, 13):
        cap(row, "2.2 nF")
    lead("R", 17, ORANGE, ["the jacks' R lugs (mic power)", "into the 3.3 V strip"], hole=RP)
    lead("R", 20, BLACK, ["the jacks' S lugs (mic ground)", "into the right GND strip"], hole=RM)
    # 10 uF across the right strips
    y = Y(23)
    d.rounded_rectangle([X(RP) - 16, y - 34, X(RM) + 16, y + 34], radius=14, fill=(40, 60, 150), outline=INK, width=4)
    p.text((X(16.5), y), "10uF", 22, True, fill="white", anchor="mm")
    p.text((X(18.6) + 18, y - 20), "10 uF across the right strips", 34, True, anchor="lm")
    p.text((X(18.6) + 18, y + 20), "long leg in +, striped side in −", 32, fill=GREY, anchor="lm")
    p.text((X(18.6) + 18, Y(1)), "5V: nothing here in this test", 32, fill=GREY, anchor="lm")
    p.text((X(18.6) + 18, Y(2)), "jumper: G to the right GND strip", 32, fill=GREY, anchor="lm")
    p.text((X(18.6) + 18, Y(3.4)), "jumper: 3V to the right + strip,", 32, fill=GREY, anchor="lm")
    p.text((X(18.6) + 18, Y(3.4) + 38), "which is now 3.3 V", 32, fill=GREY, anchor="lm")
    p.text((X(-1.6) - 18, Y(0.9)), "jumper: G to the left GND strip", 32, fill=GREY, anchor="rm")
    p.text((X(18.6) + 18, Y(14.4)), "a 2.2 nF from each mic's row", 34, True, anchor="lm")
    p.text((X(18.6) + 18, Y(14.4) + 40), "to the right GND strip", 32, fill=GREY, anchor="lm")
    p.text((X(18.6) + 18, Y(14.4) + 78), "(either way round)", 32, fill=GREY, anchor="lm")
    p.text((X(18.6) + 18, Y(8.2)), "each mic wire has a 1 k resistor,", 32, fill=GREY, anchor="lm")
    p.text((X(18.6) + 18, Y(8.2) + 38), "on the jack's lug or in the wire", 32, fill=GREY, anchor="lm")
    # the row numbers again, on top of the wires that cross them
    for r in range(1, NROW + 1):
        for u in (2, 15):
            if u == 15 and 10 <= r <= 13:
                continue                       # the capacitors' labels sit there
            x0, y0, x1, y1 = d.textbbox((X(u), Y(r)), str(r), font=F(26, r % 5 == 0), anchor="mm")
            d.rectangle([x0 - 4, y0 - 3, x1 + 4, y1 + 3], fill=BG)
            p.text((X(u), Y(r)), str(r), 26, r % 5 == 0, fill=(90, 90, 90), anchor="mm")
    # notes
    notes = [("Power for this test: each board from its own USB cable. No battery, no button, no power filter.", True),
             ("Do NOT cut the VIN-VUSB pads on this Teensy: that cut is only for the one that goes in the box.", True),
             ("The wires can be the real ones for the box, resistors in place: later the same ends are soldered into the Teensy without pins.", False),
             ("If your Teensy's pins land in other columns than d and h, nothing changes: same rows, same sides.", False)]
    for i, (s, b) in enumerate(notes):
        p.text((70, Y(NROW + 1.9) + 54 * i), s, 34, b, fill=INK if b else GREY)
    return p.save("tb_breadboard.png")


if __name__ == "__main__":
    print(picture().name)
