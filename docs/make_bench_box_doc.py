"""Builds docs/SNAPR Bench Box Build Guide.docx: the finished bench box (built-in mic, LiPo, LoRa, GPS, Bluetooth).
Same NOT-ASS style as the bench-test and target guides.
Needs: pip install python-docx pillow.  Run from docs/: python make_bench_box_doc.py"""
from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from guide_basics import add_basics, add_glossary, fix_page_breaks
from bench_box_pictures import all_pictures
from build_pictures import RED, ORANGE, BLACK, BLUE, GREEN, YELLOW, PURPLE

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "SNAPR Bench Box Build Guide.docx"
NAME = {RED: "red", ORANGE: "orange", BLACK: "black", BLUE: "blue", GREEN: "green", YELLOW: "yellow", PURPLE: "purple"}
TEAL = RGBColor(0x1F, 0x4E, 0x9A)

pics = all_pictures()

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
for m in ("left_margin", "right_margin"):
    setattr(sec, m, Inches(0.8))
sec.top_margin = sec.bottom_margin = Inches(0.7)
st = doc.styles["Normal"]
st.font.name, st.font.size = "Arial", Pt(12)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
for lvl, size in ((1, 20), (2, 15)):
    h = doc.styles[f"Heading {lvl}"]
    h.font.name, h.font.size, h.font.color.rgb = "Arial", Pt(size), TEAL


def para(text, bold=False, size=None, color=None, align=None, space=6):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = bold
    if size:
        r.font.size = Pt(size)
    if color:
        r.font.color.rgb = RGBColor(*color)
    if align is not None:
        p.alignment = align
    p.paragraph_format.space_after = Pt(space)
    return p


def _restart_numbering():
    """A fresh numbering instance for each numbered list, so every list starts at 1."""
    numbering = doc.part.numbering_part.element
    style_num = doc.styles["List Number"].element.pPr.numPr.numId.val
    abstract = numbering.xpath(f'w:num[@w:numId="{style_num}"]/w:abstractNumId')[0].get(qn("w:val"))
    new_id = max(int(n.get(qn("w:numId"))) for n in numbering.xpath("w:num")) + 1
    num = OxmlElement("w:num")
    num.set(qn("w:numId"), str(new_id))
    a = OxmlElement("w:abstractNumId")
    a.set(qn("w:val"), abstract)
    num.append(a)
    ov = OxmlElement("w:lvlOverride")
    ov.set(qn("w:ilvl"), "0")
    so = OxmlElement("w:startOverride")
    so.set(qn("w:val"), "1")
    ov.append(so)
    num.append(ov)
    numbering.append(num)
    return new_id


def steps(items, style="List Number"):
    num_id = _restart_numbering() if style == "List Number" else None
    for it in items:
        p = doc.add_paragraph(style=style)
        if num_id is not None:
            numPr = p._p.get_or_add_pPr().get_or_add_numPr()
            numPr.get_or_add_ilvl().val = 0
            numPr.get_or_add_numId().val = num_id
        if isinstance(it, tuple):
            p.add_run(it[0]).bold = True
            p.add_run(it[1])
        else:
            p.add_run(it)
        p.paragraph_format.space_after = Pt(4)


def checkbox_list(items):
    for it in items:
        p = doc.add_paragraph()
        p.add_run("☐  ").font.size = Pt(14)
        p.add_run(it)
        p.paragraph_format.space_after = Pt(2)


def shade(cell, hexcol):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear")
    sh.set(qn("w:color"), "auto")
    sh.set(qn("w:fill"), hexcol)
    tcPr.append(sh)


def table(rows, widths):
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.style = "Table Grid"
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = t.cell(i, j)
            c.width = Inches(widths[j])
            r = c.paragraphs[0].add_run(str(val))
            if i == 0:
                r.bold = True
                shade(c, "DCE6F2")
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def wire_table(rows):
    """rows: (from, to, color or None for a note row)."""
    t = doc.add_table(rows=1 + len(rows), cols=3)
    t.style = "Table Grid"
    widths = (2.9, 2.6, 1.0)
    for j, h in enumerate(("From", "To", "Wire")):
        c = t.cell(0, j)
        c.width = Inches(widths[j])
        c.paragraphs[0].add_run(h).bold = True
        shade(c, "DCE6F2")
    for i, (a, b, col) in enumerate(rows, start=1):
        cells = [t.cell(i, j) for j in range(3)]
        for c, w in zip(cells, widths):
            c.width = Inches(w)
        cells[0].paragraphs[0].add_run(a).bold = True
        cells[1].paragraphs[0].add_run(b)
        if col is None:
            cells[2].paragraphs[0].add_run("part")
            continue
        shade(cells[2], "%02X%02X%02X" % col)
        r = cells[2].paragraphs[0].add_run(NAME[col])
        r.bold = True
        r.font.color.rgb = RGBColor(0, 0, 0) if col in (YELLOW, ORANGE) else RGBColor(255, 255, 255)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def picture(path, width=6.9):
    doc.add_picture(str(path), width=Inches(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER


def tip(text, label="Tip: "):
    p = para("", space=8)
    r = p.add_run(label)
    r.bold = True
    r.font.color.rgb = TEAL
    p.add_run(text)


def warn(text):
    p = para("", space=8)
    r = p.add_run("Careful: ")
    r.bold = True
    r.font.color.rgb = RGBColor(0xC6, 0x28, 0x28)
    p.add_run(text)


# ---------------------------------------------------------------- cover
para("SNAPR", bold=True, size=40, color=(0x1F, 0x4E, 0x9A), align=WD_ALIGN_PARAGRAPH.CENTER, space=0)
para("Supersonic Neighborhood Acoustic Position Recorder", size=14, align=WD_ALIGN_PARAGRAPH.CENTER, space=2)
para("Build guide: the bench box", bold=True, size=16, align=WD_ALIGN_PARAGRAPH.CENTER, space=14)
picture(ROOT / "img" / "cad_bench_box.png", 5.6)
para("The small box that lies on the bench beside BLIPR. Its built-in mic hears each shot go off. Its radio gets "
     "the hits from the target box downrange, and it passes everything to Range Book on your phone by Bluetooth. "
     "One LM339 chip, one trim pot, one mic, the lit button, a flat LiPo and a Heltec board with GPS.",
     align=WD_ALIGN_PARAGRAPH.CENTER)
para("Parts → Wire (5 jobs) → Check → Switch on → Set the level → Program → Box → Test with the target",
     bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
doc.add_page_break()

# ---------------------------------------------------------------- 1 parts
doc.add_heading("1. Check you have everything", 1)
doc.add_heading("Electronics", 2)
checkbox_list(["Heltec WiFi LoRa 32 V4 with its GPS module and GPS cable, the coiled LoRa antenna, the flat "
               "Wi-Fi/Bluetooth antenna, and the short battery lead it comes with. Leave its loose pin strips in "
               "the bag: wires solder straight into its holes",
               "1 MAX4466 mic board (purple, from the 10-pack) and 1 foam mic cover (you cut a disc from it)",
               "1 LM339 chip and 1 DIP14 socket",
               "1 blue 10k trim pot (multi-turn, 3296W, marked 103)",
               "1 lit push button (the second of the two; latching, 3-6 V)",
               "The 2000 mAh flat LiPo (52 x 34 x 10 mm)",
               "1 small 100 nF capacitor (marked \"104\")",
               "1 perfboard, 5 x 7 cm (cut down to 25 x 38 mm), solid hookup wire (22 AWG, several colors), heat shrink, electrical tape"])
doc.add_heading("Printed parts and box hardware", 2)
checkbox_list(["Box (print_bench_box.stl) and lid in two colors (print_bench_lid_2color.3mf), PETG or PLA. "
               "One color only? print_bench_lid.stl works too",
               "TPU gasket (print_bench_gasket_TPU.stl)",
               "4 TPU feet (print_bench_foot_TPU_x4.stl, print it 4 times)",
               "4 M3 heat-set inserts, 4 M3 x 10 mm screws (lid), 8 M2 x 6 mm self-tapping screws (Heltec and perfboard)",
               "Double-sided tape and hot glue"])
tip("Files are in docs/cad/bench. Build and test the wiring on the bench first; it goes into the box in section 7.")
doc.add_heading("Tools", 2)
checkbox_list(["Soldering iron with a stand and a damp sponge, and solder; safety glasses",
               "Wire strippers and flush cutters", "Desoldering braid (copper wick, for fixing mistakes)",
               "Lighter or heat gun (for the heat shrink), hot glue gun",
               "Multimeter (volts and continuity beep)", "Small flat screwdriver (trim pot), small Phillips "
               "screwdriver (M2 and M3 screws)", "Drill with a 2 mm bit, a utility knife and a ruler (perfboard)",
               "A USB-C data cable (some cables only charge) and the Mac (for the program)"])
doc.add_page_break()
add_basics(doc, para, steps, tip, warn, table, battery="lipo")
doc.add_page_break()

# ---------------------------------------------------------------- 2 wiring
doc.add_heading("2. Build it", 1)
para("Five small jobs. The pictures show the inside of the box seen from above with the lid off, front wall at the "
     "bottom, so each part is drawn about where it will sit. Wires from earlier jobs are drawn faint; the bright "
     "ones are what you add now.")
doc.add_heading("First: cut the board", 2)
steps(["Count 10 x 15 holes on the perfboard (10 across, 15 front to back). Score along the row of holes just "
       "outside them on all four sides with a knife and ruler, snap it over a table edge, and sand the edges down to "
       "25 x 38 mm.",
       "Drill a 2 mm hole 3 mm in from each corner (the holes end up about 19.5 x 32 mm apart: the box's four posts). "
       "Hold the board on the posts before you solder anything, to check.",
       "Keep the holes inside the grey circles (round each corner hole) free: the posts sit under them."])
para("The small board is drawn to scale, hole for hole: put each part in the holes shown, counting from a corner. "
     "Lay the socket and the pot in their places before you solder anything, to check they fit. The other parts "
     "are drawn about where they sit in the box.", bold=True)
table([["Wire color", "Means"], ["Red", "BAT+: battery power, after the button"], ["Orange", "3V3: from the Heltec"],
       ["Black", "GND (ground)"], ["Purple", "The mic's signal"], ["Green", "Pot middle leg (trigger level)"],
       ["Blue", "Signal to the Heltec"]], [1.8, 4.6])
doc.add_page_break()
doc.add_heading("How to read the pictures", 2)
steps([("Yellow dots ", "are pads, pins and legs: where you solder."),
       ("A big dot on a wire ", "is a join: the wires there are soldered together."),
       ("A little hump ", "where one wire crosses another means they cross without touching."),
       ("Solid wires ", "are on top of the board (the side the parts go on). Push the bare end through its "
                        "hole and solder it on the copper side underneath."),
       ("Dashed wires ", "are underneath, on the copper side: bare wire laid flat from hole to hole, soldered at "
                         "each end (and at each corner). Use a piece of solid wire with the insulation stripped "
                         "off. Keep each one clear of the pads it passes, unless the picture shows it soldered "
                         "there. Two holes side by side can also be joined with a blob of solder."),
       ("Rails ", "are three bare wires on top: BAT+ along the 2nd row from the back, 3V3 across the whole 4th "
                  "row, GND along the front row. Anything that goes \"to the 3V3 rail\" is soldered to that wire "
                  "anywhere along it."),
       ("Pins with a wire: ", "a wire can't go into a hole the socket uses, so each pin that takes a wire is joined "
                              "underneath to the empty hole beside it, and the wire solders into that hole."),
       ("Heltec pins ", "are named the way they're printed on the board. Go by the printed names and check them "
                        "against your board. Push each wire's bare end into its hole from the front and solder it "
                        "on the back.")], style="List Bullet")
tip("Leave the wires that run off the small board (to the mic, button, battery and Heltec) about 10 cm long, so "
    "each part can reach its place in the box. Trim them when it's all in.")
doc.add_page_break()

JOB_TABLES = [
    [("BAT+ rail", "bare wire along the 2nd row from the back, between the back corner holes", RED),
     ("3V3 rail", "bare wire across the whole 4th row from the back", ORANGE),
     ("GND rail", "bare wire along the front row, between the front corner holes", BLACK),
     ("Socket pin 3 (underneath)", "the empty hole to its left", RED),
     ("That hole, on top", "BAT+ rail", RED),
     ("Pins 12, 11, 10, 9, 8 (underneath)", "one bare wire along all five pins and on to the GND rail", BLACK),
     ("Pins 6 and 7 (underneath)", "linked together, then pin 7 across to pin 8", BLACK),
     ("100 nF capacitor", "socket pin 3 to socket pin 12, on the copper side", None)],
    [("Pot back leg (underneath)", "straight back to the 3V3 rail", ORANGE),
     ("Pot middle leg (underneath)", "Socket pin 5", GREEN),
     ("Pot front leg (underneath)", "Socket pin 6 (which is grounded)", BLACK)],
    [("Socket pin 4 (underneath)", "the empty hole to its left", PURPLE),
     ("Mic OUT", "the hole beside socket pin 4", PURPLE),
     ("Mic GND", "GND rail", BLACK),
     ("Mic VCC", "3V3 rail (right end, round the side)", ORANGE)],
    [("LiPo red (+)", "Button tab C", RED),
     ("Button tab NO", "BAT+ rail", RED),
     ("Button tab +  (the light)", "Button tab NO (a short link)", RED),
     ("LiPo black (−)", "GND rail", BLACK),
     ("Button tab −  (the light)", "GND rail", BLACK),
     ("Heltec battery lead, red", "BAT+ rail", RED),
     ("Heltec battery lead, black", "GND rail", BLACK),
     ("Heltec GND", "GND rail", BLACK),
     ("Heltec 3V3", "3V3 rail (left end)", ORANGE)],
    [("Socket pin 2 (underneath)", "the empty hole to its left", BLUE),
     ("That hole", "Heltec 4", BLUE)],
]
JOB_NOTES = [
    [("The socket ", "goes in with its notch toward the back of the box. The chip stays out until section 4."),
     ("Only one of the chip's four comparators is used. ", "The other three have their inputs (pins 6, 7, 8, 9, "
                                                           "10, 11) tied to GND so they sit quiet. The bare "
                                                           "wire along pins 8 to 12 is meant to touch all five."),
     ("The capacitor ", "is the orange dot. No + or −. On the copper side, lay it across socket pins 3 and 12 "
                        "(they face each other), bend each leg onto its pin, solder and trim. Don't let the bare legs "
                        "touch any other pin.")],
    [("Pot: ", "legs in a line front to back, brass screw toward the back, in the holes shown. The middle leg goes "
               "to the chip. Which end goes to 3V3 only changes which way you turn it; you set the level with the meter."),
     ("All three pot links are underneath: ", "the pot's body covers the holes next to its legs.")],
    [("Gain screw: ", "the tiny screw on the back of the mic board. Turn it gently fully counterclockwise (minimum): "
                      "it turns less than a full turn, so stop when it stops. The shot is close and loud."),
     ("Mic wires: ", "about 10 cm, soldered straight into the mic board's holes."),
     ("If the bench test showed the crack goes DOWN ", "(not up): swap the mic and pot wires at the chip (mic OUT → "
                                                       "pin 5, pot middle → pin 4) and set the level BELOW rest in section 5.")],
    [("The button first: ", "take its nut off, push it through the hole in the box's left wall from outside, and "
                           "tighten the nut inside. Then solder its wires (they can't go through the hole later). "
                           "Button off (sticking out) before you go on."),
     ("Button tabs: ", "go by the letters printed beside the tabs (C, NO, +, −), not by where they sit in the picture. "
                       "An NC tab, if there is one, stays empty. Heat shrink on each wire first."),
     ("Heltec battery lead: ", "the short lead with the tiny white plug. Keep the plug end; strip 5 mm off the other "
                              "end's two wires and solder them as shown. Plug it in last (section 4)."),
     ("The LiPo last. ", "Cut its plug off ONE wire at a time, and tape the first cut end before you cut the second, "
                         "so the cutters never short the battery. Check with the meter (DC volts) that red really "
                         "is +: red probe on red, black on black reads 3.7 to 4.2 V with no minus sign. Slide heat "
                         "shrink on, solder each wire, shrink it. Keep the iron away from the soft pouch.")],
    [("Heltec pin 4 ", "is on the same row as GND and 3V3 (J3), down toward the USB end. Check the printed numbers."),
     ("That's all the wiring. ", "Turn the page for the whole box, then check it.")],
]
for i in range(5):
    picture(pics[i], 4.1)
    wire_table(JOB_TABLES[i])
    steps(JOB_NOTES[i], style="List Bullet")
    doc.add_page_break()

picture(pics[5])
para("The whole bench box. Compare yours with this before you put power on.", align=WD_ALIGN_PARAGRAPH.CENTER)
doc.add_page_break()

# ---------------------------------------------------------------- 3 check
doc.add_heading("3. Check before you put power on", 1)
para("Button off (light out), chip out of its socket, Heltec battery lead unplugged.")
checkbox_list(["LoRa antenna (the coil) clicked onto the Heltec's LoRa socket: the tiny round gold socket on the "
               "front, at the end away from the USB-C. Press straight down until it clicks (a LoRa board can damage "
               "itself sending without one)",
               "GPS module plugged into the Heltec's GPS socket with its cable",
               "Flat antenna clicked onto the second small socket (middle of the Heltec's underside)",
               "Meter on beep (touch the probes together first: it beeps). A short chirp that stops is OK; a steady "
               "beep means connected",
               "BAT+ rail to GND rail does NOT beep",
               "3V3 rail to GND rail does NOT beep",
               "BAT+ rail to 3V3 rail does NOT beep",
               "Socket pins 6, 7, 8, 9, 10, 11 and 12 to the GND rail all DO beep (touch the solder joints)",
               "Socket pin 3 to the BAT+ rail DOES beep",
               "Mic OUT to socket pin 4 DOES beep; pot middle leg to socket pin 5 DOES beep",
               "Socket pin 2 to Heltec 4 DOES beep",
               "No solder bridges between neighboring socket pins (look with a light)",
               "No bare LiPo wire touching anything"])

# ---------------------------------------------------------------- 4 power
doc.add_heading("4. Switch on for the first time", 1)
steps(["Button off (sticking out), Heltec lead still unplugged.",
       "Button on. Meter on DC volts, black probe on the GND rail, red on the BAT+ rail: 3.6 to 4.2 V. A minus sign "
       "means the LiPo wires are swapped: button off and fix them.",
       "Button off. On the back of the Heltec, by the USB-C, are two identical tiny sockets. Use the one marked BAT, "
       "not the solar one. Check the lead's red wire lines up with the + printed beside it, then push the plug "
       "straight in.",
       "Button on. The ring lights. The Heltec has no screen: the 3V3 rail reading about 3.3 V is how you know it "
       "started.",
       "Button off. Push the LM339 into its socket, notch toward the back. New chips' legs splay out: roll each row "
       "gently on the table first. Check no leg folded under.",
       "Button on again."])
tip("Charging: plug a USB-C charger into the Heltec with the button ON. The Heltec charges the LiPo. With the "
    "button off, nothing charges and nothing drains. With USB plugged in, the ring may stay lit even with the "
    "button off: the USB is powering the board.")
warn("If anything gets warm, switch off at once and check that part's wires. A warm or puffy LiPo: unplug it, "
     "and don't use it again.")

# ---------------------------------------------------------------- 5 level
doc.add_heading("5. Set the trigger level", 1)
para("The mic's output rests at about 1.65 V in a quiet room. The pot sets a level just above that; a bang that "
     "crosses it fires the chip.")
steps(["Quiet room, button on. Meter on volts, black probe on the GND rail.",
       "Red probe on the mic's OUT pad. Write down the reading (about 1.65 V).",
       "Red probe on socket pin 5 (or the pot's middle leg). Turn the pot until it reads 0.10 V MORE than your "
       "number (about 1.75 V). One full turn moves it about 0.13 V, so that's less than a turn.",
       "If the bench test said DOWN: 0.10 V LESS instead, measured on pin 4."])
tip("At the range, a neighbor's shot will fire it too. That's fine: Range Book only keeps shots that BLIPR saw.")

# ---------------------------------------------------------------- 6 program
doc.add_heading("6. Put the program on", 1)
para("The program is firmware/SnaprBench. It goes on over a USB-C data cable.")
steps(["Plug the Heltec into the Mac with the USB-C cable (button on).",
       "Easiest: ask Claude to upload the program and open the serial monitor (a text window on the Mac where you "
       "type commands to the board). Claude can also install the tools if the Mac doesn't have them.",
       "Or yourself, in Terminal, from the snapr folder: arduino-cli board list shows the board's port (a name like "
       "/dev/cu.usbmodem101). Then: arduino-cli upload -p PORT --fqbn "
       "esp32:esp32:heltec_wifi_lora_32_V4:CDCOnBoot=cdc firmware/SnaprBench (your port's name in place of PORT), "
       "then: arduino-cli monitor -p PORT -c baudrate=115200.",
       "If the upload can't find the board: hold the Heltec's PRG button, tap RST, let go of PRG, and try again.",
       "The serial monitor prints \"SNAPR bench box\" and \"pair 1, listening\".",
       "Clap near the mic: it prints \"shot 1: ...\" and the white LED blinks.",
       "Type TEST: it prints a made-up hit. Type HELP for the other commands."])
table([["Message", "Means"],
       ["warning: the bench mic's comparator is LOW at rest", "The level is too close to rest: turn the pot so pin 5 "
        "reads a little higher"],
       ["radio not working", "Antenna on? Check the Heltec is a V4"],
       ["no \"gs\" in the shot line", "No GPS time yet: give it a few minutes outdoors (it still works without)"]],
      [3.0, 3.4])
tip("Pairing: the bench box and target box both start as pair 1, which is all you need. If someone else at the "
    "range has a SNAPR too, give yours another number: PAIR 2 here, and pair 2 on the target box's USB.")
doc.add_page_break()

# ---------------------------------------------------------------- 7 box
doc.add_heading("7. Put it in the box", 1)
picture(ROOT / "img" / "cad_bench_box.png", 3.4)
para("The box lies flat beside BLIPR, lid up so the GPS sees the sky. It sits under the range roof, so it isn't "
     "sealed against rain; the gasket only keeps the dust out.")
steps(["Heat-set inserts (brass threads for the lid screws): iron at about 220 °C. Set an insert on a corner-block "
       "hole, rest the iron's tip in it and let it sink in straight under its own weight, with no force, until it's "
       "flush with the top. Let it cool a minute. Do all four.",
       "Small perfboard: screw it onto its posts (back right) with M2 x 6 screws.",
       "Heltec: feed the flat antenna's cable out from underneath first, then the Heltec on its four posts, USB-C "
       "end in the front-wall slot, M2 x 6 screws.",
       "LiPo: double-sided tape, flat on the floor on the left, about 4 mm from the left wall so the button's nut "
       "clears it.",
       "Mic: cut a disc about 10 mm wide and 3 mm thick from the foam mic cover. Put it against the inside of the "
       "front-wall mic hole, then the mic board upright behind it with the mic centered on the hole. Hot glue on "
       "the board's edges, not on the mic.",
       ("GPS module: ", "on the inside of the lid, over the Heltec, the tan square patch facing up toward the sky "
        "(through the lid). Stick it on with double-sided foam tape on the back of its green board. The cable it "
        "comes with is long enough here; leave a loop so the lid can lift off. Glue it by "
        "the edges or the back of its green board; keep glue off the tan patch."),
       ("LoRa antenna: ", "the coil, on the Heltec's LoRa socket (at the end away from the USB-C). Lay it flat "
        "along the inside of the back wall, running left-right, the same way as in the target box, as far from "
        "the battery and the board as the box allows. A dab of hot glue at each end; don't stretch or squash the coil."),
       ("Flat antenna: ", "plug it into the second small socket, in the middle of the Heltec's underside: it "
        "carries Bluetooth to your phone. Peel its sticky back and stick it flat on the inside of a side wall, "
        "away from the battery."),
       "A small dab of hot glue over each tiny gold antenna plug where it clicks onto the Heltec, so it can't pop "
       "off. It peels off later if you need it out.",
       "Tuck the wires in so nothing is pinched. Gasket on the rim, lid on, four M3 x 10 screws, snug.",
       "Feet: press the four TPU feet into the round pockets in the bottom corners. They hold by squeeze, no glue."])

# ---------------------------------------------------------------- 8 test with the target
doc.add_heading("8. Test it with the target box", 1)
steps(["Both boxes on, a few meters apart, bench box on USB to the Mac with the serial monitor open.",
       "Within 30 seconds the bench box prints \"target status: battery ... signal ... dBm\". That means the radio "
       "link works and the two are paired.",
       "Try it at a distance: carry the target box away. The status keeps arriving every 30 s; the signal number "
       "drops (-110 dBm or so is the edge).",
       "Range Book: SNAPR isn't in Range Book yet, so skip this step for now. (When it is: Tools → SNAPR, connect "
       "to \"RB SNAPR\"; it shows both boxes' battery, GPS and radio.)"])
para("Real hits need a supersonic bullet through the frame, so the first true test is at the range.")

# ---------------------------------------------------------------- 9 at the range
doc.add_heading("9. At the range", 1)
steps([("Where: ", "on the bench beside BLIPR, mic hole toward the muzzle, about the same spot every time."),
       ("Measure ", "from the muzzle to the mic hole, in feet. Range Book will ask for that distance, to correct the shot "
                    "time for BC (sound takes about 1 ms per foot)."),
       ("GPS: ", "it needs a view of the sky. Under a metal roof it may not get a fix. Hits still work without it; "
                 "only the time of flight (for BC) is lost. Edge of the roof is better than the back wall."),
       ("Switch off ", "when you pack up (light out). Charge it at home from any USB-C charger, button on.")],
      style="List Bullet")
table([["What happens", "Check"],
       ["Light never comes on", "LiPo charged? Button wires on C and NO; light on + and −"],
       ["3V3 rail reads 0 V, or the Mac can't find the board", "Battery lead plugged into BAT (not solar), red to "
        "BAT+, black to GND; try another USB-C cable"],
       ["No \"target status\"", "Both antennas on; both boxes on the same pair number; target box switched on"],
       ["Never hears the shot", "Level too far from rest: set pin 5 to 0.05 V above rest; mic OUT to pin 4"],
       ["Fires all the time", "Level too close to rest: set pin 5 to 0.15 to 0.20 V above rest; pins 6 to 11 "
        "grounded"],
       ["Acts up when the battery is low", "Charge it: the chip needs the battery above about 3.4 V"]],
      [2.5, 3.9])

add_glossary(doc, table, ["Perfboard", "Pad", "Pin / leg", "Rail", "Join", "Solder bridge", "Flux",
                          "Continuity (beep) mode", "GND", "3V3", "BAT+", "Polarity", "Comparator (LM339)",
                          "Socket (DIP14)", "Notch / pin 1", "Trim pot", "Middle leg", "10k", "Capacitor (104)",
                          "LiPo", "Latching button", "C / NO / NC", "u.FL", "LoRa", "GPS", "Heat shrink",
                          "Heat-set insert", "Flush cutters", "Solid hookup wire", "Header pins", "Gain",
                          "Serial monitor", "Port", "PRG / RST", "dBm", "TPU / PETG / PLA / ASA"])
fix_page_breaks(doc)
doc.save(OUT)
print(OUT)
