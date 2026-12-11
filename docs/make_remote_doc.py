"""Builds docs/SNAPR Target Build Guide.docx: the target unit ("remote", 4 mics), NOT-ASS style like the bench guide.
Needs: pip install python-docx pillow.  Run from docs/: python make_remote_doc.py"""
from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from guide_basics import add_basics, add_glossary, fix_page_breaks
from remote_pictures import all_pictures, RED, ORANGE, BLACK, BLUE, GREEN, YELLOW, PURPLE

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "SNAPR Target Build Guide.docx"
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
para("Build guide: the target unit (4 mics)", bold=True, size=16, align=WD_ALIGN_PARAGRAPH.CENTER, space=14)
picture(pics[-1], 4.6)
para("The box that sits at the target: four mic pods on a frame, plugged into four headphone jacks on the box. Inside: "
     "one LM339 chip, four trim pots, the lit button, an 18650 and a Heltec board with GPS. Build and test the bench "
     "board first: it tells you which way the crack moves the mic signal, and this guide assumes UP.",
     align=WD_ALIGN_PARAGRAPH.CENTER)
para("Parts → Mic pods → Wire the board (7 jobs) → Check → Switch on → Set the levels → Test → Box",
     bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
para("The frame (PVC pipe, the mic fittings, the target sheet) has its own guide: SNAPR Target Frame Guide.",
     align=WD_ALIGN_PARAGRAPH.CENTER)
doc.add_page_break()

# ---------------------------------------------------------------- 1 parts
doc.add_heading("1. Check you have everything", 1)
doc.add_heading("Electronics", 2)
checkbox_list(["Heltec WiFi LoRa 32 V4 with GPS (LoRa antenna, GPS module and the short battery lead it comes with). "
               "Leave its loose pin strips in the bag: wires solder straight into its holes",
               "4 MAX4466 mic boards (purple, from the 10-pack)",
               "4 aux cables, 3.5 mm stereo, 10 ft (one per pod; one plug gets cut off)",
               "4 headphone jacks, 3.5 mm stereo, panel mount",
               "1 LM339 chip and 1 DIP14 socket",
               "4 blue 10k trim pots (multi-turn, 3296W, marked 103)",
               "1 lit push button (latching, 3-6 V)",
               "18650 cell (protected, charged) and a single-cell holder with leads",
               "1 small 100 nF capacitor (marked \"104\")",
               "1 GY-521 tilt sensor board (MPU-6050, from the 6-pack)",
               "1 perfboard, 5 x 7 cm (cut down to 44 x 44 mm), solid hookup wire (22 AWG, several colors), heat shrink"])
doc.add_heading("Tools", 2)
checkbox_list(["Soldering iron with a stand and a damp sponge, and solder; safety glasses",
               "Wire strippers and flush cutters", "Desoldering braid (copper wick, for fixing mistakes)",
               "Lighter or heat gun (for the heat shrink), hot glue gun",
               "Multimeter (volts and continuity beep)", "Small flat screwdriver (trim pots), small Phillips "
               "screwdriver (M2 and M3 screws)", "Drill with a 2 mm bit, a utility knife and a ruler (perfboard)",
               "Marker and masking tape (labels); a spare aux cable (to find the jack lugs with the meter)",
               "A USB-C data cable (some cables only charge) and the Mac"])
doc.add_heading("Printed parts and box hardware", 2)
checkbox_list(["Box (print_box.stl), PETG or ASA: it lives outdoors in the sun, where PLA goes soft",
               "Lid in two colors (print_box_lid_2color.3mf): SNAPR and the jack numbers in the second color",
               "Gasket and USB-C plug in TPU (print_box_gasket_TPU.stl, print_box_usb_plug_TPU.stl)",
               "4 M3 heat-set inserts and 4 M3 x 10 mm screws (lid)",
               "8 M2 x 6 mm self-tapping screws (Heltec and perfboard posts), double-sided tape or hot glue"])
tip("Files are in docs/cad/box. Print the box first: the button and the jacks go into it before they're wired. "
    "Everything else can be built and tested on the bench and go in the box last (section 8).")
add_basics(doc, para, steps, tip, warn, table, battery="18650")
doc.add_page_break()

# ---------------------------------------------------------------- 2 pods
doc.add_heading("2. Make the four mic pods", 1)
para("Each pod is a mic board with an aux cable soldered straight on. The plug on the other end goes into the box.")
steps(["Turn the mic board's gain screw (the tiny screw on the back) gently fully counterclockwise (minimum). It "
       "turns less than one full turn: stop when it stops. Do the same on all four, so they match.",
       "Cut one plug off an aux cable, about 5 cm from that plug, and keep the long piece. Make the pods with the "
       "printed fittings in hand (SNAPR Target Frame Guide): push the cut end in through the fitting's cable hole "
       "BEFORE you solder, because the plug won't fit through later. Mics 1 and 2 go in the elbows, 3 and 4 in the Ts. "
       "Strip the outer jacket back 3 cm.",
       "Inside are two thin insulated wires and a bare braid or third wire (the shield). Strip 5 mm off each thin "
       "wire. Twist the braid tight and slide a bit of heat shrink over it so it can't touch the other pads. Cheap "
       "cables often have lacquered strands: tin each end (coat it with solder) with a hot iron and a blob of solder "
       "until it takes solder properly.",
       "Find which wire is which: meter on beep, one probe on the TIP (the very end) of the plug at the other end of "
       "the cable, touch each wire in turn. That's the tip wire. Then the RING (the middle band) the same way. The "
       "rest is the shield (sleeve).",
       "Solder: tip wire → mic OUT, ring wire → mic VCC, shield → mic GND. Heat shrink each joint.",
       "Check with the meter, from the plug: tip beeps to OUT, ring to VCC, sleeve to GND, and none beep to each other.",
       "Label the plug 1, 2, 3 or 4 with tape."])
table([["Plug part", "Wire", "Mic board pad", "Carries"],
       ["Tip (end)", "tip wire", "OUT", "mic signal"],
       ["Ring (middle band)", "ring wire", "VCC", "3.3 V power"],
       ["Sleeve (by the cable)", "shield", "GND", "ground"]], [1.7, 1.3, 1.5, 1.9])
warn("Plug the pods in only with the box switched OFF. A plug sliding in briefly touches the wrong contacts.")
doc.add_page_break()

# ---------------------------------------------------------------- 3 wiring
doc.add_heading("3. Build the board", 1)
para("Seven small jobs, the same way as the bench board. Wires from earlier jobs are drawn faint; the bright ones are "
     "what you add now. The table under each picture says the same in words.")
doc.add_heading("First: cut the board", 2)
steps(["Count 17 x 17 holes on the perfboard. Score along the row of holes just outside them on all four sides "
       "with a knife and ruler, snap it over a table edge, and sand the edges down to 44 x 44 mm.",
       "Drill a 2 mm hole 3 mm in from each corner (the holes end up 38 x 38 mm apart: the box's four posts). Hold "
       "the board on the posts before you solder anything, to check.",
       "Keep the holes inside the grey circles (round each corner hole) free: the posts sit under them."])
para("The pictures are drawn to scale, hole for hole: put each part in the holes shown. Count holes from a corner. "
     "Lay the socket and the four pots in their places before you solder anything, to check they fit.", bold=True)
warn("If the bench test showed the crack goes DOWN (not up), each mic and pot swap pins at the chip and the levels "
     "go BELOW rest. Ask Claude to redraw these pictures for that before you start.")
doc.add_heading("How to read the pictures", 2).paragraph_format.page_break_before = True
table([["Wire color", "Means"], ["Red", "BAT+: battery power, after the button"], ["Orange", "3V3: from the Heltec"],
       ["Black", "GND (ground)"], ["Purple", "Mic signals (jack tips)"], ["Green", "Pot middle legs (trigger levels)"],
       ["Blue, yellow", "Signals to the Heltec"]], [1.8, 4.6])
steps([("Yellow dots ", "are pads, pins, legs and jack lugs: where you solder."),
       ("A big dot on a wire ", "is a join: the wires there are soldered together."),
       ("A little hump ", "where one wire crosses another (or a rail) means they cross without touching. Wires only "
                         "join at big dots."),
       ("Solid wires ", "are on top of the board (the side the parts go on). Push the bare end through its "
                        "hole and solder it on the copper side underneath."),
       ("Dashed wires ", "are underneath, on the copper side: bare wire laid flat from hole to hole, soldered at "
                         "each end (and at each corner). Use a piece of solid wire with the insulation stripped "
                         "off. Keep each one clear of the pads it passes; they must touch only where the picture "
                         "has a pad. Two holes side by side can also be joined with a blob of solder."),
       ("Rails ", "are long bare wires soldered along a row of holes on top (lay it along the row, solder it every "
                  "few holes). The 3V3 rail is one wire bent into a U round the chip. Anything that goes \"to the "
                  "GND rail\" is soldered to that wire anywhere along it."),
       ("The GND spine ", "is a bare wire underneath, down the middle of the board under the socket, from the 5th row "
                          "down to the GND rail. The pots' ground ends and socket pin 12 join it."),
       ("Pins with a wire: ", "a wire can't go into a hole the socket uses, so each pin that takes a wire is joined "
                              "underneath to the empty hole beside it, and the wire solders into that hole."),
       ("Heltec pins ", "go by the names printed on the board. Most are on J3, the row with GND and 3V3 at the top. "
                        "Push each wire's bare end into its hole from the front and solder it on the back. Leave the "
                        "wires to the Heltec about 10 cm long: in the box it sits just right of the board.")],
      style="List Bullet")
doc.add_page_break()

JOB_TABLES = [
    [("BAT+ rail", "bare wire along the top row of holes (row 2 from the top)", RED),
     ("3V3 rail", "one bare wire bent into a U round the chip's place, as drawn", ORANGE),
     ("GND rail", "bare wire along the bottom row of holes", BLACK),
     ("Battery holder red (+)", "Button tab C", RED),
     ("Button tab NO", "BAT+ rail", RED),
     ("Button tab +  (the light)", "BAT+ rail", RED),
     ("Button tab −  (the light)", "GND rail (round the left edge)", BLACK),
     ("Battery holder black (−)", "GND rail (round the left edge)", BLACK),
     ("Heltec battery lead, red", "BAT+ rail (right end)", RED),
     ("Heltec battery lead, black", "GND rail (right end, from below)", BLACK),
     ("Heltec GND", "GND rail (right end)", BLACK),
     ("Heltec 3V3 (the first one)", "3V3 rail (top right corner)", ORANGE)],
    [("Sleeve lugs", "one black wire: jack 1 S, 2 S, 3 S, 4 S, then up to the GND rail", BLACK),
     ("Ring lugs", "one orange wire: jack 1 R, 2 R, 3 R, 4 R, then up to the bottom of the 3V3 rail's left side",
      ORANGE)],
    [("GND spine (underneath)", "bare wire from the 5th row down to the GND rail, under the middle of the socket", BLACK),
     ("Socket pin 12 (underneath)", "the GND spine, next to it", BLACK),
     ("100 nF capacitor", "socket pin 3 to socket pin 12, on the copper side", None),
     ("Socket pin 3 (underneath)", "the empty hole to its left", RED),
     ("That hole, on top", "BAT+ rail", RED)],
    [("P1 top leg (underneath)", "up 5 holes, then right to the top of the GND spine", BLACK),
     ("P4 top leg (underneath)", "left to socket pin 12", BLACK),
     ("P2 and P3 bottom legs (underneath)", "down to the GND rail", BLACK),
     ("P1 bottom + P2 top legs (underneath)", "joined, then left to the 3V3 rail", ORANGE),
     ("P4 bottom + P3 top legs (underneath)", "joined, then right to the 3V3 rail", ORANGE),
     ("P1 middle leg (underneath)", "Socket pin 5", GREEN),
     ("P2 middle leg (underneath)", "Socket pin 7 (round the corner, as drawn)", GREEN),
     ("P3 middle leg (underneath)", "Socket pin 9 (round the corner, as drawn)", GREEN),
     ("P4 middle leg (underneath)", "Socket pin 11", GREEN)],
    [("Socket pins 4 and 6 (underneath)", "the empty hole to the left of each", PURPLE),
     ("Socket pins 8 and 10 (underneath)", "the empty hole to the right of each", PURPLE),
     ("Jack 1 T", "the hole beside socket pin 4", PURPLE),
     ("Jack 2 T", "the hole beside socket pin 6", PURPLE),
     ("Jack 3 T", "the hole beside socket pin 8", PURPLE),
     ("Jack 4 T", "the hole beside socket pin 10", PURPLE)],
    [("Socket pins 1 and 2 (underneath)", "the empty hole to the left of each", BLUE),
     ("Socket pins 13 and 14 (underneath)", "the empty hole to the right of each", BLUE),
     ("Beside pin 2 (mic 1)", "Heltec 6", BLUE),
     ("Beside pin 1 (mic 2)", "Heltec 45", YELLOW),
     ("Beside pin 14 (mic 3)", "Heltec 3", BLUE),
     ("Beside pin 13 (mic 4)", "Heltec 4", YELLOW)],
]
JOB_NOTES = [
    [("Rails first, ", "while the board is empty. Count the holes from the corners in the picture."),
     ("Battery OUT ", "of the holder while you solder."),
     ("The button first: ", "take its nut off, push it through the hole in the box's top wall from outside, and "
                           "tighten the nut inside, then solder its wires. Go by the letters printed beside the tabs (C, NO, +, −), not by where they sit in the "
                           "picture. An NC tab, if there is one, stays empty. Heat shrink on each wire first."),
     ("Heltec battery lead: ", "the short lead with a tiny white plug. Keep the plug end; strip 5 mm off the other "
                              "end's two wires and solder them as shown. Plug it in last (section 5).")],
    [("Find the lugs first: ", "each jack has three solder lugs: tip (T), ring (R) and sleeve (S), and which is "
                               "which depends on the jack. Push a spare aux cable's plug into the jack, meter on "
                               "beep, one probe on the plug's tip and touch each lug: the one that beeps is T. Same "
                               "for the ring (middle band) and the sleeve."),
     ("The jacks ", "go in the box's bottom wall (out of the rain), by the raised numbers 1 to 4. Easiest: put them in "
                    "the box now (section 8, step 2) and wire them there. The picture shows them in a row; in the "
                    "box they're a 2 x 2 square right under the board, so cut the links to fit."),
     ("Daisy-chain: ", "one black wire goes lug to lug along all four sleeve lugs, then up to the GND rail. One "
                       "orange wire does the same for the ring lugs, up to the 3V3 rail. Strip a little insulation "
                       "where it passes each lug and solder it there."),
     ("Tip lugs ", "stay empty for now (job 5). Any extra lugs: leave empty.")],
    [("The socket ", "goes in with its notch toward the top (the BAT+ rail). The chip stays out until section 5."),
     ("The GND spine ", "runs underneath between the socket's two rows of pins. Lay it flat and keep it off the "
                        "pin pads (only pin 12 joins it, with its own short link)."),
     ("The capacitor ", "is the orange dot. No + or −. On the copper side, lay it across socket pins 3 and 12 "
                        "(they face each other), bend each leg onto its pin, solder and trim. Don't let the bare legs "
                        "touch any other pin. It may sit on the spine; that's fine, the spine is GND like pin 12."),
     ("All four of the chip's comparators are used ", "on this board, so pins 8 to 11 are NOT grounded (unlike the "
                                                      "bench board).")],
    [("Pots: ", "legs in a column, brass screw at the top, in the holes shown. Number them P1 to P4 with a marker: "
                "pot 1 sets mic 1's level, and so on."),
     ("Everything in this job is underneath. ", "The pot bodies cover the holes next to their legs, so the bare "
                                                 "links run on the copper side straight from leg to leg and pin."),
     ("Which end leg goes to 3V3 doesn't matter: ", "it only changes which way you turn the screw to raise the "
                                                    "level, and you set the levels with the meter.")],
    [("These are the mic signals. ", "Keep them away from the Heltec's antenna and the LoRa chip where you can."),
     ("Crack goes DOWN? ", "See the box at the start of this section.")],
    [("Heltec pin 45 ", "is near the top of the J3 row (antenna end); 3, 4 and 6 are down toward the USB end. "
                         "Check the printed numbers."),
     ("Not pin 46: ", "the Heltec uses 46 for its radio's power amplifier. Mic 1 goes on 6."),
     ("Why 45 is safe: ", "it is a start-up pin, but the chip's outputs can only pull it LOW, never high, so they "
                          "can't upset how the Heltec starts up."),
     ("Next: ", "the tilt sensor (job 7).")],
]
for i in range(6):
    picture(pics[i], 3.9)
    wire_table(JOB_TABLES[i])
    steps(JOB_NOTES[i], style="List Bullet")
    doc.add_page_break()

doc.add_heading("Job 7: The tilt sensor", 2)
para("The GY-521 board tells SNAPR which way the frame leans. It sits in a slot in the box later (section 8); wire "
     "it now so you can test it.")
wire_table([("GY-521 VCC", "Heltec 3V3 (the second 3V3 pin)", ORANGE),
            ("GY-521 GND", "Heltec GND (the GND at the top of the other row, J2)", BLACK),
            ("GY-521 SDA", "Heltec 17", BLUE),
            ("GY-521 SCL", "Heltec 18", YELLOW)])
steps([("Wires: ", "four 15 cm wires, soldered straight into the GY-521's holes (don't fit its pin strip)."),
       ("Heltec 17 and 18 ", "are not in the two long rows: they're in the little square of four holes (15 to 18) at "
                            "the antenna end. Check the printed numbers."),
       ("Leave the GY-521 loose ", "until section 8."),
       ("That's all the wiring. ", "Turn the page for the whole board (jobs 1 to 6), then check it.")],
      style="List Bullet")
doc.add_page_break()

picture(pics[6])
para("The whole board. Compare yours with this before you put power on.", align=WD_ALIGN_PARAGRAPH.CENTER)
doc.add_page_break()

# ---------------------------------------------------------------- 4 check
doc.add_heading("4. Check before you put power on", 1)
para("Battery out, chip out of its socket, Heltec lead unplugged, no pods plugged in.")
checkbox_list(["LoRa antenna (the coil) clicked onto the LoRa socket: the tiny round gold socket on the front, at the "
               "end away from the USB-C (not the one underneath). Press straight down until it clicks. GPS module "
               "plugged in",
               "Meter on beep (touch the probes together first: it beeps). A short chirp that stops is OK; a steady "
               "beep means connected",
               "BAT+ rail to GND rail does NOT beep",
               "3V3 rail to GND rail does NOT beep",
               "BAT+ rail to 3V3 rail does NOT beep",
               "Every jack's S lug to the GND rail DOES beep",
               "Every jack's R lug to the 3V3 rail DOES beep",
               "Jack 1, 2, 3, 4 T lugs to socket pins 4, 6, 8, 10 DO beep (touch the solder joints)",
               "Neighboring socket pins do NOT beep to each other (a bare link touching two pads does this)",
               "Socket pin 3 to BAT+ and pin 12 to GND DO beep",
               "Pot 1, 2, 3, 4 middle legs to socket pins 5, 7, 9, 11 DO beep",
               "Socket pins 2, 1, 14, 13 to Heltec 6, 45, 3, 4 DO beep",
               "GY-521 SDA to Heltec 17 and SCL to Heltec 18 DO beep",
               "No T lug beeps to GND or 3V3",
               "No solder bridges between neighboring socket pins (look with a light)"])

# ---------------------------------------------------------------- 5 power
doc.add_heading("5. Switch on for the first time", 1)
steps(["Button off: it sticks out. (Pressed in, it stays in: that's on.) Heltec lead unplugged.",
       "Put the 18650 in: the end with the bump (+) to the holder's + mark, the flat end against the spring.",
       "Button on. Meter on DC volts, black probe on the GND rail, red on the BAT+ rail: 3.7 to 4.2 V. A minus "
       "sign means the battery wires are swapped: button off and fix them.",
       "Button off. On the back of the Heltec, by the USB-C, are two identical tiny sockets. Use the one marked BAT, "
       "not the solar one. Check the lead's red wire lines up with the + printed beside it, then push the plug "
       "straight in.",
       "Button on. The Heltec has no screen: the 3V3 rail reading about 3.3 V is how you know it started.",
       "Button off. Push the LM339 in, notch toward the top. New chips' legs splay out: roll each row gently on the "
       "table first. Check no leg folded under.",
       "Plug in the four pods (power still off), then button on."])
warn("If anything gets warm, smokes or smells, switch off at once and check that part's wires. While the battery is "
     "in, never let a probe or screwdriver touch BAT+ and GND at the same time.")
tip("To charge the battery: button ON, then plug in the USB-C (with the button off, the battery isn't connected). "
    "With USB plugged in, the ring may stay lit even with the button off: the USB is powering the board.")

# ---------------------------------------------------------------- 6 levels
doc.add_heading("6. Set the four trigger levels", 1)
para("Each mic rests at about 1.65 V in a quiet room. Each pot sets a level a little above its own mic's resting "
     "point. Set all four the same distance above rest, so all four mics fire the same way.")
steps(["Quiet room, pods plugged in, button on. Meter on volts, black probe on the GND rail.",
       "Mic 1: red probe on socket pin 4, write down the reading. Red probe on pin 5 (or pot 1's middle leg), turn "
       "pot 1 until it reads 0.10 V more. For example: rest 1.64 V, set 1.74 V. Touch one pin only: a probe "
       "touching two pins at once can short them.",
       "Do the same for the other three (table below)."])
tip("One full turn of the pot moves the level about 0.13 V, so 0.10 V is less than a turn. Turn slowly and watch "
    "the meter.")
table([["Mic", "Rest: measure on", "Pot", "Set to rest + 0.10 V on"],
       ["1", "socket pin 4", "P1", "socket pin 5"],
       ["2", "socket pin 6", "P2", "socket pin 7"],
       ["3", "socket pin 8", "P3", "socket pin 9"],
       ["4", "socket pin 10", "P4", "socket pin 11"]], [0.6, 2.0, 0.8, 3.0])

# ---------------------------------------------------------------- 7 test
doc.add_heading("7. Test it", 1)
para("Load the target program (firmware/SnaprTarget) onto the Heltec over a USB-C data cable: ask Claude to do it "
     "and open the serial monitor (a text window on the Mac where you type commands to the board; 115200 is the "
     "speed it talks at). Then type these:")
table([["Type", "You should see"],
       ["show", "the settings, \"tilt: found\", the GPS (no fix indoors is normal) and the battery"],
       ["test 2 3", "\"put in (2.00, 3.00) in, got (2.000, 3.000) in\": the math works on this board"],
       ["(clap near the pods)", "\"event: mics 1234 ...\" then \"ignored: long pulses\": a clap is a blast, not a "
                                "crack, so it's ignored. All four mics showing means all four are wired right"]],
      [1.6, 4.8])
table([["What happens", "Check"],
       ["Light never comes on", "Battery the right way round; button wires on C and NO; light on + and −"],
       ["3V3 rail reads 0 V, or the Mac can't find the board", "Battery lead plugged into BAT (not solar), red to "
        "BAT+, black to GND; try another USB-C cable"],
       ["A pin reads 0 V at rest", "That pod's plug, its cable joints, the jack's lugs (T/R/S mixed up?)"],
       ["One mic never fires", "Its level too far above rest; its tip wire to the chip"],
       ["One mic fires all the time", "Its level too close to rest (or below it): turn its pot until its level pin "
        "reads a little higher"],
       ["\"tilt: NOT FOUND\"", "The GY-521's four wires (job 7): SDA to 17, SCL to 18"],
       ["Acts up when the battery is low", "Charge it: the chip needs the battery above about 3.4 V"]],
      [2.5, 3.9])
doc.add_page_break()
# ---------------------------------------------------------------- 8 box
doc.add_heading("8. Put it in the box", 1)
picture(ROOT / "img" / "cad_target_box.png", 6.4)
para("The box stands upright behind the frame with the lid facing you, the mounting ears top and bottom, and "
     "everything that plugs in pointing down (out of the rain).")
steps(["Heat-set inserts (brass threads for the lid screws): iron at about 220 °C. Set an insert on a corner-block "
       "hole, rest the iron's tip in it and let it sink in straight under its own weight, with no force, until it's "
       "flush with the top. Let it cool a minute. Do all four.",
       "Jacks: into the 2 x 2 holes in the bottom wall, nut on the outside. Jack 1 goes by the raised 1, and so on: "
       "1 and 2 are the row nearer the lid, 1 and 3 on the left (tip the box to look at its bottom, lid toward you). "
       "Jack 1 must be the one wired to mic 1 on the board.",
       "Button: already in the top wall (job 1).",
       "Heltec: on its four posts, USB-C end down against the charging hole, with M2 x 6 screws (or a dab of hot "
       "glue if the holes don't line up). Its battery and GPS plugs are on the back, under the board.",
       "Perfboard: screw it onto its four posts with M2 x 6 screws, pots facing you.",
       "18650 holder: double-sided tape or hot glue on the back wall, left side.",
       "Tilt sensor (wired in job 7): slide the GY-521 down into the slot on the left wall, its row of holes toward "
       "you (the lid), until it sits on the back wall. A dab of hot glue stops it rattling. Run its wires over the "
       "battery holder to the Heltec.",
       ("GPS module: ", "slide it down into the clip on the inside of the top wall (left of the button), tan "
        "patch flat against the wall so it faces the sky, white plug at the top toward the lid. The lips hold the "
        "board's edges; a dab of hot glue at the top stops it sliding. The cable that comes with it is too short to "
        "reach the Heltec: lengthen it about 10 cm. Cut and rejoin ONE wire at a time (the wires may all be the "
        "same color): cut it, solder in a 10 cm piece, heat shrink both joins, then the next wire. Stagger the "
        "joins so they don't all bunch up. Or, if the cable unplugs at both ends, buy a 15 to 20 cm 8-pin 1.25 mm "
        "\"same-direction\" cable instead. Keep glue off the tan patch."),
       ("LoRa antenna: ", "the coil, on the Heltec's LoRa socket (at the end away from the USB-C). Lay it flat "
        "along the inside of the top wall, running left-right, 2 to 3 cm from the battery and the board, with a "
        "dab of hot glue at each end. Don't stretch or squash the coil."),
       ("Flat antenna: ", "leave it off. It's for Wi-Fi and Bluetooth, which the target box doesn't use."),
       "A small dab of hot glue over each tiny gold antenna plug where it clicks onto the Heltec, so it can't pop "
       "off. It peels off later if you need it out.",
       "Gasket on the rim, lid on, four M3 x 10 screws. Snug, not tight: the gasket only needs a light squeeze.",
       "TPU plug into the USB-C hole whenever it's not charging: push until its two little tabs click into the "
       "notches. Pull the tab to take it out."])
tip("The box bolts by its ears to a printed bracket that zip-ties to the frame's right-hand upright, just below "
    "the bottom T, so the tilt sensor leans exactly as the frame does. Zero it once with the frame plumb. Details: "
    "SNAPR Target Frame Guide.")
tip("Hot glue softens in a hot box in the sun. Use plenty, or a strip of double-sided foam tape under each "
    "antenna part, so nothing comes loose in summer.")
tip("Put the target box where it can't be hit: low, behind the frame, and not behind steel (steel blocks the radio). "
    "The bench box's antenna runs left-right too, so the two are parallel. Plug the pods in with the button off.")
add_glossary(doc, table, ["Perfboard", "Pad", "Pin / leg", "Rail", "Join", "Daisy-chain", "Solder bridge", "Flux",
                          "Continuity (beep) mode", "GND", "3V3", "BAT+", "VCC", "Polarity", "Comparator (LM339)",
                          "Socket (DIP14)", "Notch / pin 1", "Trim pot", "Middle leg", "10k", "Capacitor (104)",
                          "Jack (T / R / S)", "Shield", "18650", "Protected cell", "Latching button", "C / NO / NC",
                          "GPIO", "u.FL", "LoRa", "GPS", "Tilt sensor (GY-521)", "SDA / SCL", "Heat shrink",
                          "Heat-set insert", "Flush cutters", "Solid hookup wire", "Header pins", "Gain",
                          "Serial monitor", "TPU / PETG / PLA / ASA"])

fix_page_breaks(doc)
doc.save(OUT)
print(OUT)
