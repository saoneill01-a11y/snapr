"""Builds docs/SNAPR Bench Test Guide (perfboard).docx: the bench test board in the v2 style (Dec 10), like the NO-SNITCH
guide: per job a "what connects to what" picture, a numbered wire table, short steps and a meter check. Same
wiring and words as make_build_doc.py, which still builds the original guide. Pictures: bench_pictures_v2.py.
Needs: pip install python-docx pillow.  Run from docs/: python make_build_doc_v2.py"""
from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from guide_basics import add_basics, add_glossary, fix_page_breaks
from bench_pictures_v2 import all_pictures
from remote_pictures_v2 import RED, ORANGE, BLACK, BLUE, GREEN, YELLOW, PURPLE

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "SNAPR Bench Test Guide (perfboard).docx"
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


def sub(text, new_page=False):
    p = para(text, bold=True, size=13, space=3)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.keep_with_next = True
    if new_page:
        p.paragraph_format.page_break_before = True
    return p


def wire_table2(rows):
    """rows: (number, from, to, color or None for a part, side). A small color swatch, not a filled cell."""
    side = any(r[4] for r in rows)
    heads = ["No.", "From", "To", "", "Color"] + (["Side"] if side else [])
    widths = [0.5, 2.15, 2.3, 0.25, 0.75, 0.95] if side else [0.5, 2.6, 2.7, 0.25, 0.85]
    t = doc.add_table(rows=1, cols=len(heads))
    t.style = "Table Grid"
    t.autofit = False
    for col_, w in zip(t.columns, widths):
        col_.width = Inches(w)
    for j, hd in enumerate(heads):
        c = t.rows[0].cells[j]
        c.width = Inches(widths[j])
        c.paragraphs[0].add_run(hd).bold = True
        shade(c, "DCE6F2")
    for n, a, b, col, where in rows:
        cells = t.add_row().cells
        for c, w in zip(cells, widths):
            c.width = Inches(w)
        cells[0].paragraphs[0].add_run(str(n)).bold = True
        cells[1].paragraphs[0].add_run(a)
        cells[2].paragraphs[0].add_run(b)
        if col is None:
            cells[4].paragraphs[0].add_run("part")
        else:
            shade(cells[3], "%02X%02X%02X" % col)
            cells[4].paragraphs[0].add_run(NAME[col])
        if side:
            cells[5].paragraphs[0].add_run(where)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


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
para("Bench test guide: the test board, on perfboard", bold=True, size=16, align=WD_ALIGN_PARAGRAPH.CENTER, space=14)
picture(pics["overview"], 6.6)
para("One microphone, the LM339 chip, two trim pots, the lit button, an 18650 and a Heltec board. The chip, pots "
     "and power rails sit on a piece of perfboard; the mic, button, battery and Heltec sit beside it on wires. This "
     "board answers the first questions: does the timing work, and which way does the mic's signal move first (UP "
     "or DOWN)? The bench box and the target are built the same way once this works.",
     align=WD_ALIGN_PARAGRAPH.CENTER)
para("Parts → Wire (5 jobs) → Check → Switch on → Set the levels → Test",
     bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
doc.add_page_break()

# ---------------------------------------------------------------- 1 parts
doc.add_heading("1. Check you have everything", 1)
doc.add_heading("Electronics", 2)
checkbox_list(["Heltec WiFi LoRa 32 V4 (with its LoRa antenna and the short battery lead it comes with). Leave its "
               "loose pin strips in the bag: wires solder straight into its holes",
               "1 MAX4466 mic board (purple, from the 10-pack)",
               "1 LM339 chip and 1 DIP14 socket",
               "2 blue 10k trim pots (multi-turn, 3296W, marked 103, from the 20-pack)",
               "1 lit push button (latching, 3-6 V)",
               "18650 cell (protected, charged) and a single-cell holder with leads",
               "1 small 100 nF capacitor (BLIPR leftovers; marked \"104\")",
               "1 perfboard, 5 x 7 cm, solid hookup wire (22 AWG, several colors), heat shrink"])
doc.add_heading("Tools", 2)
checkbox_list(["Soldering iron with a stand and a damp sponge, and solder", "Safety glasses",
               "Wire strippers and flush cutters", "Desoldering braid (copper wick, for fixing mistakes)",
               "Lighter or heat gun (for the heat shrink)",
               "Multimeter (volts and continuity beep)", "Small flat screwdriver (for the trim pots)",
               "A USB-C data cable (some cables only charge) and the Mac (for the test program)"])
tip("No resistors are needed for this board: the Heltec has its own built-in ones on the two input pins.")
tip("Not built electronics before? Read \"New to electronics?\" near the back of this guide first. The last pages explain the words used.")
doc.add_page_break()

# ---------------------------------------------------------------- 2 wiring
doc.add_heading("2. Build the board", 1)
para("Five small jobs, one at a time. Every job is laid out the same way: a picture of what connects to what, a "
     "table of the wires, short steps, then a quick check with the meter. A wire has the same number in the "
     "picture, the table and the steps.")
para("This board has no fixed layout: copy which pin goes to which, not exact holes. Lay the parts out on your "
     "5 x 7 cm board first: socket in the middle, pots below it, the three rails as in the whole-board picture at "
     "the end of this section.", bold=True)
doc.add_heading("How to read the pictures", 2)
table([["Wire color", "Means"], ["Red", "BAT+: battery power, after the button"], ["Orange", "3V3: from the Heltec"],
       ["Black", "GND (ground)"], ["Purple", "The mic's signal"], ["Green", "Pot middle legs (trigger levels)"],
       ["Blue, yellow", "Signals to the Heltec"]], [1.8, 4.6])
steps([("Boxes are parts, lines are wires. ", "Each wire has a number. Yellow dots are where you solder."),
       ("Rails ", "are long bare wires soldered along a row of holes, on top, the full length of the board (strip the "
                  "insulation off a length of solid wire, lay it along the row, solder it every few holes). Leave at "
                  "least one empty row between rails so they can't touch. Anything that goes \"to the 3V3 rail\" "
                  "is soldered to that wire anywhere along it. The GND rail runs down the left edge and along the "
                  "bottom (one L-shaped bare wire)."),
       ("Heltec pins ", "go by the names printed on the board (\"GND\", \"3V3\", \"4\", \"6\"). Push each wire's bare "
                        "end into its hole from the front and solder it on the back.")], style="List Bullet")
tip("Colors are only a suggestion. They just make checking easy. Use whatever wire you have, but keep red, orange "
    "and black for power if you can.")

JOBS = [
    dict(title="Job 1: Rails and power",
         add="You add: the three bare rails, then power from the battery, the button and the Heltec.",
         rows=[(1, "Battery holder red (+)", "Button tab C", RED, ""), (2, "Button tab NO", "BAT+ rail", RED, ""),
               (3, "Button tab + (the light)", "BAT+ rail", RED, ""), (4, "Button tab − (the light)", "GND rail", BLACK, ""),
               (5, "Battery holder black (−)", "GND rail", BLACK, ""), (6, "Heltec battery lead, red", "BAT+ rail", RED, ""),
               (7, "Heltec 3V3", "3V3 rail", ORANGE, ""), (8, "Heltec GND", "GND rail", BLACK, ""),
               (9, "Heltec battery lead, black", "GND rail", BLACK, "")],
         steps=[("The three rails ", "first, while the board is empty. Battery out of its holder until section 4."),
                ("The button, wires 1 to 4: ", "go by the letters printed beside the tabs on the back (C, NO, +, −). "
                 "An NC tab, if there is one, stays empty. Slide heat shrink onto each wire first, and solder each "
                 "tab quickly: the plastic melts."),
                ("Battery holder: ", "its black lead to the GND rail (wire 5)."),
                ("Heltec battery lead, wires 6 and 9: ", "the short lead with a tiny white plug that came with the "
                 "board. Keep the plug end. Strip 5 mm off the other end's two wires and solder them to the rails "
                 "(if they don't reach, solder on extra wire and cover each join with heat shrink). Plug it in "
                 "last (section 4)."),
                ("Heltec 3V3 and GND, wires 7 and 8: ", "push each wire's bare end into the Heltec's hole from the "
                 "front and solder it on the back.")],
         check=["BAT+, 3V3 and GND rails: no beep between any two of them",
                "Battery holder's red lead to the BAT+ rail: no beep with the button out, beeps with it in"]),
    dict(title="Job 2: The chip socket",
         add="You add: the chip's socket, its power (pin 3), its ground (pin 12), the spare pins 8 to 11 to ground, "
             "and a small capacitor.",
         rows=[(1, "Socket pin 3", "BAT+ rail", RED, "top"), (2, "Socket pin 12", "GND rail", BLACK, "top"),
               (3, "Socket pins 8, 9, 10, 11", "socket pin 12 (one bare wire)", BLACK, "under"),
               (4, "100 nF capacitor", "socket pin 3 to socket pin 12", None, "under")],
         steps=[("Socket in, ", "notch toward the top (the BAT+ rail end). Solder all 14 pins underneath. The chip "
                                "itself stays out until section 4."),
                ("Wire 1 (red): ", "socket pin 3 to the BAT+ rail."),
                ("Wire 3, underneath: ", "lay one bare wire along pins 8, 9, 10, 11 and 12, soldering it at each. "
                                         "Stop at 12: pins 13 and 14 must stay free."),
                ("Wire 2 (black): ", "socket pin 12 to the GND rail."),
                ("Part 4, the capacitor: ", "it has no + or −. On the copper side, lay it across socket pins 3 and "
                                            "12 (they face each other), bend each leg onto its pin, solder and "
                                            "trim. Don't let the bare legs touch any other pin.")],
         check=["Socket pin 3 to the BAT+ rail: beeps",
                "Socket pins 8, 9, 10, 11 and 12 to the GND rail: all beep (touch the solder joints)",
                "Socket pins 13 and 14 to the GND rail: no beep"]),
    dict(title="Job 3: The microphone",
         add="You add: three wires from the mic board, and a short link from socket pin 4 to pin 7.",
         rows=[(1, "Mic VCC", "3V3 rail", ORANGE, ""), (2, "Mic OUT", "Socket pin 4", PURPLE, ""),
               (3, "Socket pin 4", "Socket pin 7 (a short link)", PURPLE, ""), (4, "Mic GND", "GND rail", BLACK, "")],
         steps=[("Gain screw first: ", "the tiny screw on the back of the mic board. Turn it gently fully "
                                       "counterclockwise (minimum). It turns less than one full turn: stop when it stops."),
                ("Wires 1, 2 and 4: ", "about 10 cm is fine for this test. Solder them straight into the mic "
                                       "board's holes."),
                ("Wire 3, the purple link: ", "from socket pin 4 to pin 7, on the same side of the socket.")],
         check=["Mic OUT to socket pins 4 and 7: beep", "Mic VCC to the 3V3 rail: beeps", "Mic GND to the GND rail: beeps"]),
    dict(title="Job 4: The two trigger-level pots",
         add="You add: two pots. Each has one end to 3V3, the other end to GND, and its middle leg to the chip.",
         rows=[(1, "Pot A, left leg", "3V3 rail", ORANGE, ""), (2, "Pot A, middle leg", "Socket pin 5", GREEN, ""),
               (3, "Pot A, right leg", "GND rail", BLACK, ""), (4, "Pot B, left leg", "GND rail", BLACK, ""),
               (5, "Pot B, middle leg", "Socket pin 6", GREEN, ""), (6, "Pot B, right leg", "3V3 rail", ORANGE, "")],
         steps=[("Which leg is which: ", "hold the pot with its three legs toward you and its brass screw on top: "
                                         "left, middle, right. The middle leg always goes to the chip. Which end "
                                         "goes to 3V3 only changes which way you turn the screw."),
                ("Pot A: ", "wires 1, 2 and 3."), ("Pot B: ", "wires 4, 5 and 6."),
                ("Multi-turn pots ", "take about 25 turns end to end. They slip or click at the ends, so don't "
                                     "force them.")],
         check=["Pot A middle leg to socket pin 5: beeps", "Pot B middle leg to socket pin 6: beeps"]),
    dict(title="Job 5: Outputs to the Heltec",
         add="You add: two wires from the chip to the Heltec. That's the last of them.",
         rows=[(1, "Socket pin 2", "Heltec 4", BLUE, ""), (2, "Socket pin 1", "Heltec 6", YELLOW, "")],
         steps=[("Wires 1 and 2: ", "from socket pins 2 and 1 to the Heltec's pins 4 and 6."),
                ("Finding the pins: ", "4 and 6 are on the same row as GND and 3V3 (header J3), down toward the USB "
                                       "end. Check the printed numbers.")],
         check=["Socket pin 2 to Heltec 4: beeps", "Socket pin 1 to Heltec 6: beeps"]),
]
for j, job in enumerate(JOBS, 1):
    doc.add_heading(job["title"], 2).paragraph_format.page_break_before = True
    para(job["add"], space=8)
    sub("What connects to what")
    picture(pics[f"conn{j}"], 5.3 if j == 1 else 6.9)
    wire_table2(job["rows"])
    sub("Do it in this order")
    steps(job["steps"])
    sub(f"Check before {'the next job' if j < 5 else 'you go on'} (meter on beep)")
    checkbox_list(job["check"])

doc.add_heading("The whole board", 2).paragraph_format.page_break_before = True
para("One way to lay it out, with every wire drawn. It is not to scale: go by which pin goes to which. Compare "
     "yours with this before you put power on.")
picture(pics["all"])
doc.add_page_break()

# ---------------------------------------------------------------- 3 check
doc.add_heading("3. Check before you put power on", 1)
para("Battery out of its holder, chip out of its socket, Heltec lead unplugged.")
checkbox_list(["LoRa antenna (the coil) clicked onto the LoRa socket: the tiny round gold socket at the end away from "
               "the USB-C. Press straight down until it clicks (a LoRa board can damage itself sending without one)",
               "Meter on beep (touch the probes together first: it beeps). A short chirp that stops is OK; a steady "
               "beep means connected",
               "BAT+ rail to GND rail does NOT beep",
               "3V3 rail to GND rail does NOT beep",
               "BAT+ rail to 3V3 rail does NOT beep",
               "Socket pin 12 to GND rail DOES beep, and so do pins 8, 9, 10 and 11 (touch the solder joints)",
               "Socket pin 3 to BAT+ rail DOES beep",
               "Mic OUT to socket pins 4 and 7 DOES beep",
               "Pot A middle leg to socket pin 5, and pot B middle leg to pin 6, DO beep",
               "Socket pin 2 to Heltec 4, and socket pin 1 to Heltec 6, DO beep",
               "No solder bridges between neighboring socket pins (look with a light)",
               "Nothing bare touching anything it shouldn't"])

# ---------------------------------------------------------------- 4 power
doc.add_heading("4. Switch on for the first time", 1)
steps(["Button off: it sticks out. (Pressed in, it stays in: that's on.) Heltec lead still unplugged.",
       "Put the 18650 in its holder: the end with the bump (+) to the holder's + mark, the flat end against the "
       "spring.",
       "Press the button on. The ring lights. Meter on DC volts, black probe on the GND rail, red on the BAT+ rail: "
       "3.7 to 4.2 V. A minus sign means the battery wires are swapped: button off and fix them.",
       "Button off. On the back of the Heltec, by the USB-C, are two identical tiny sockets. Use the one marked BAT, "
       "not the solar one. Check the lead's red wire lines up with the + printed beside it, then push the plug "
       "straight in.",
       "Button on. The Heltec has no screen: the 3V3 rail reading about 3.3 V is how you know it started.",
       "Button off. Push the LM339 into its socket, its notch toward the top (the notch end matches the socket's "
       "notch). New chips' legs splay out: roll each row gently on the table first. Check every leg went into the "
       "socket and none folded under.",
       "Button on again."])
warn("If anything gets warm, smokes or smells, switch off at once and check that part's wires. While the battery is "
     "in, never let a probe or screwdriver touch BAT+ and GND at the same time.")
tip("With the USB-C cable plugged in, the ring may stay lit even with the button off: the USB is powering the board "
    "and charging the battery. That's normal.")

# ---------------------------------------------------------------- 5 levels
doc.add_heading("5. Set the two trigger levels", 1)
para("The mic board's output rests at about 1.65 V in a quiet room. A crack makes it jump up or down. Pot A sets a "
     "level just above the resting point, pot B one just below. Whichever level the crack crosses first fires.")
steps(["Quiet room, button on. Meter on volts, black probe on the GND rail.",
       "Red probe on the mic's OUT pad. Write down the reading (about 1.65 V).",
       "Red probe on socket pin 5 (or pot A's middle leg: same wire, easier to reach). Turn pot A until it reads "
       "0.10 V MORE than your number (about 1.75 V).",
       "Red probe on socket pin 6 (or pot B's middle leg). Turn pot B until it reads 0.10 V LESS (about 1.55 V)."])
tip("One full turn of the pot moves the level about 0.13 V, so 0.10 V is less than a turn. Turn slowly and watch "
    "the meter.")
table([["Pot", "Sets", "Start at", "Measure on"],
       ["A", "upper level (crack goes up)", "rest + 0.10 V", "socket pin 5"],
       ["B", "lower level (crack goes down)", "rest − 0.10 V", "socket pin 6"]], [0.6, 2.6, 1.4, 1.8])

# ---------------------------------------------------------------- 6 test
doc.add_heading("6. Test it", 1)
para("The test program (firmware/SnaprBenchTest) goes on over the USB-C cable. The Mac then shows each sound the "
     "board hears: whether the mic's signal went UP or DOWN first, and the gap between the two, to a fraction of a "
     "microsecond.")
doc.add_heading("Put the program on", 2)
steps(["Plug the Heltec into the Mac with a USB-C data cable (the battery can stay in; button on).",
       "Easiest: ask Claude to upload the program and open the serial monitor (the window that shows the board's "
       "messages). Claude can also install the tools if the Mac doesn't have them.",
       "Or do it yourself in Terminal, from the snapr folder: arduino-cli board list shows the board's port (a "
       "name like /dev/cu.usbmodem101). Then: arduino-cli upload -p PORT --fqbn "
       "esp32:esp32:heltec_wifi_lora_32_V4:CDCOnBoot=cdc firmware/SnaprBenchTest (put your port's name in place "
       "of PORT). Then: arduino-cli monitor -p PORT -c baudrate=115200 (115200 is the speed the board talks at).",
       "If the upload can't find the board: hold the Heltec's PRG button, tap RST, let go of PRG, and try again.",
       "The monitor prints \"SNAPR bench test: clap or pop near the mic.\""])
doc.add_heading("Listen", 2)
para("Each sound prints one line, for example: shot 3: UP first, DOWN 41.20 us later (us = microseconds, millionths "
     "of a second). The white LED on the Heltec blinks too. If it prints \"warning: UP pin ... LOW at rest\", pot "
     "A's level is too close to rest: turn it so pin 5 reads higher. \"DOWN pin\" means pot B: turn it so pin 6 "
     "reads lower.")
steps(["Clap near the mic: one line per clap.",
       "Write down whether most lines say UP first or DOWN first. That's the answer the target unit needs "
       "(its guide assumes UP).",
       "Misses quiet claps: move both levels closer to the rest reading (0.05 V from it). Fires on nothing: move "
       "them further away (0.15 to 0.20 V).",
       "Then pop a balloon (or slap two boards together) at 1, 3 and 10 ft. Note whether each line still says the "
       "same UP first or DOWN first as the claps. Tell Claude the answer: it sets the target to match."])
table([["What happens", "Check"],
       ["Light never comes on", "Battery in the right way round; button wires on C and NO; light on + and −"],
       ["3V3 rail reads 0 V, or the Mac can't find the board", "Battery lead plugged into BAT (not solar), red to "
        "BAT+, black to GND; Heltec 3V3 wire; try another USB-C cable"],
       ["Never fires", "Levels too far from rest: move them closer; mic OUT wire to pins 4 and 7"],
       ["Fires all the time", "Levels too close to rest: move them apart; check pins 8 to 11 are grounded"],
       ["Acts up when the battery is low", "Charge it: the chip needs the battery above about 3.4 V"]],
      [2.5, 3.9])
doc.add_page_break()

# ---------------------------------------------------------------- 7 bench box
doc.add_heading("7. Next: the shooting bench box", 1)
para("Once this test board has answered UP or DOWN, build the shooting bench box with its own guide: SNAPR Shooting "
     "Bench Box Guide (same folder). It uses a smaller board with one channel, the flat LiPo, and the bench box program. "
     "Keep this test board as it is: it's handy for later tests.")
doc.add_page_break()
add_basics(doc, para, steps, tip, warn, table, battery="18650")
add_glossary(doc, table, ["Perfboard", "Pad", "Pin / leg", "Rail", "Join", "Solder bridge", "Flux",
                          "Continuity (beep) mode", "GND", "3V3", "BAT+", "Polarity", "Comparator (LM339)",
                          "Socket (DIP14)", "Notch / pin 1", "Trim pot", "Middle leg", "10k", "Capacitor (104)",
                          "18650", "Protected cell", "Latching button", "C / NO / NC", "u.FL", "LoRa", "Heat shrink",
                          "Flush cutters", "Solid hookup wire", "Header pins", "Gain", "Serial monitor", "Port",
                          "PRG / RST", "Microsecond (us)"])

fix_page_breaks(doc)
doc.save(OUT)
print(OUT)
