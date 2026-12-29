"""Builds docs/Build Guides/SNAPR Bench Test Guide (breadboard).docx: the bench test on a full-size BREADBOARD (Dec 10, Sean has
not used perfboard before and will breadboard the test). v2 style: per job a "what connects to what" picture, a
numbered wire table with the exact holes, steps, a meter check and a breadboard picture. Same wiring as
make_build_doc.py; the breadboard layout is new. Pictures: bench_bb_pictures.py.
Needs: pip install python-docx pillow.  Run from docs/: python make_build_doc_bb.py"""
from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import guide_basics
from guide_basics import add_basics, add_glossary, fix_page_breaks
from bench_bb_pictures import all_pictures
from remote_pictures_v2 import RED, ORANGE, BLACK, BLUE, GREEN, YELLOW, PURPLE

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "Build Guides" / "SNAPR Bench Test Guide (breadboard).docx"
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


def bb_picture(path):
    """As large as fits a page under its heading."""
    from PIL import Image
    w, h = Image.open(path).size
    picture(path, min(6.9, 8.2 * w / h))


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
para("Bench test guide: on a breadboard", bold=True, size=16, align=WD_ALIGN_PARAGRAPH.CENTER, space=14)
picture(pics["overview"], 6.6)
para("One microphone, the LM339 chip, two trim pots, the lit button, an 18650 and a Heltec board. The chip and pots "
     "push into a breadboard; the mic, button, battery and Heltec sit beside it on wires. This test answers the "
     "first questions: does the timing work, and which way does the mic's signal move first (UP or DOWN)?",
     align=WD_ALIGN_PARAGRAPH.CENTER)
para("Parts → Wire (5 jobs) → Check → Switch on → Set the levels → Test",
     bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
doc.add_page_break()

# ---------------------------------------------------------------- 1 parts
doc.add_heading("1. Check you have everything", 1)
doc.add_heading("Electronics", 2)
checkbox_list(["Full-size breadboard (rows 1 to 63, power strips down both sides)",
               "Heltec WiFi LoRa 32 V4 (with its LoRa antenna and the short battery lead it comes with). Leave its "
               "loose pin strips in the bag: wires solder straight into its holes",
               "1 MAX4466 mic board (purple, from the 10-pack)",
               "1 LM339 chip (no socket needed: it pushes straight into the breadboard)",
               "2 blue 10k trim pots (multi-turn, 3296W, marked 103, from the 20-pack)",
               "1 lit push button (latching, 3-6 V)",
               "18650 cell (protected, charged) and a single-cell holder with leads",
               "1 small 100 nF capacitor (BLIPR leftovers; marked \"104\")",
               "Solid hookup wire (22 AWG, several colors), heat shrink"])
doc.add_heading("Tools", 2)
checkbox_list(["Soldering iron with a stand and a damp sponge, and solder (only for the wires onto the loose parts)",
               "Safety glasses", "Wire strippers and flush cutters",
               "Lighter or heat gun (for the heat shrink)",
               "Multimeter (volts and continuity beep)", "Small flat screwdriver (for the trim pots)",
               "A USB-C data cable (some cables only charge) and the Mac (for the test program)"])
tip("No resistors are needed: the Heltec has its own built-in ones on the two input pins.")
tip("Not soldered before? Read \"New to electronics?\" near the back of this guide first. The last pages explain "
    "the words used.")

# ---------------------------------------------------------------- 2 wiring
doc.add_heading("2. Build it", 1).paragraph_format.page_break_before = True
para("Five small jobs, one at a time. Every job is laid out the same way: a picture of what connects to what, a "
     "table of the wires, short steps and a quick check, then a picture of the breadboard showing the exact hole "
     "for every wire. A wire has the same number in all of them.")
doc.add_heading("How a breadboard works", 2)
steps([("Rows: ", "the five holes a, b, c, d, e of one numbered row are joined together inside. So are f, g, h, i, j "
                  "of that row. The two halves are not joined across the middle gap. A hole is named by its letter "
                  "and row: a12 is column a, row 12."),
       ("Power strips: ", "the two long columns down each side (red line +, blue line −) are each joined along "
                          "their length. We use them as the three rails."),
       ("Which strip is which: ", "left red = BAT+ rail. Left blue = GND rail. Right red = 3V3 rail. Right blue = "
                                  "GND rail too. Write BAT+, GND, 3V3, GND on bits of tape at the top so you can't "
                                  "mix them up. The two red strips carry different voltages: never join them."),
       ("Only rows 1 to 30 are used. ", "On many boards the power strips are split in the middle (around row 31); "
                                        "staying in the top half means that doesn't matter."),
       ("Wires: ", "strip 6 to 7 mm of insulation off each end of a piece of solid wire and push it straight down "
                   "into the hole until it stops. No solder on the breadboard."),
       ("The loose parts ", "(button, battery holder, mic board, Heltec) get solid wires soldered onto them; the "
                            "other end pushes into the breadboard. Thin stranded leads (battery holder, Heltec "
                            "battery lead) won't push in: solder a short piece of solid wire onto each and cover "
                            "the join with heat shrink.")], style="List Bullet")
doc.add_heading("How to read the pictures", 2)
table([["Wire color", "Means"], ["Red", "BAT+: battery power, after the button"], ["Orange", "3V3: from the Heltec"],
       ["Black", "GND (ground)"], ["Purple", "The mic's signal"], ["Green", "Pot middle legs (trigger levels)"],
       ["Blue, yellow", "Signals to the Heltec"]], [1.8, 4.6])
steps([("What connects to what: ", "boxes are parts, lines are wires, each with a number. It calls the strips rails."),
       ("The breadboard picture: ", "yellow dots are the holes this job's wires go in. A wire that runs off the "
                                    "edge goes to the part named beside it. Wires from earlier jobs are drawn "
                                    "faint. Dashed outlines are parts that come later.")], style="List Bullet")
tip("Colors are only a suggestion. Use whatever wire you have, but keep red, orange and black for power if you can.")

JOBS = [
    dict(title="Job 1: Power",
         add="You add: power from the battery, the button and the Heltec onto the strips, and a link that joins the "
             "two GND strips.",
         rows=[(1, "Battery holder red (+)", "Button tab C (soldered directly)", RED),
               (2, "Button tab NO", "BAT+ rail, row 2", RED), (3, "Button tab + (the light)", "BAT+ rail, row 3", RED),
               (4, "Button tab − (the light)", "left GND rail, row 6", BLACK),
               (5, "Battery holder black (−)", "left GND rail, row 7", BLACK),
               (6, "Heltec battery lead, red", "BAT+ rail, row 4", RED), (7, "Heltec 3V3", "3V3 rail, row 3", ORANGE),
               (8, "Heltec GND", "right GND rail, row 5", BLACK),
               (9, "Heltec battery lead, black", "left GND rail, row 8", BLACK),
               (10, "Left GND rail, row 30", "right GND rail, row 30", BLACK)],
         steps=[("Solder first: ", "wires onto the button's four tabs (go by the letters printed beside them: C, NO, "
                                   "+, −; an NC tab stays empty; heat shrink on each, and be quick: the plastic "
                                   "melts), solid tails onto the battery holder's black lead and both wires of the "
                                   "Heltec's battery lead, and wires into the Heltec's 3V3 and GND holes."),
                ("Wire 1: ", "the battery holder's red lead soldered straight to button tab C."),
                ("Wires 2 to 9: ", "push each into its strip. Any hole in the right strip works; the rows given "
                                   "just keep it tidy."),
                ("Wire 10: ", "one long black wire across the bottom, joining the two GND strips."),
                ("Heltec battery lead: ", "the short lead with the tiny white plug. Leave it unplugged from the "
                                          "Heltec, and the battery out of its holder, until section 4.")],
         check=["BAT+, 3V3 and GND rails: no beep between any two",
                "Left GND rail to right GND rail: beeps"]),
    dict(title="Job 2: The chip's power",
         add="You add: power and ground for the chip, which will sit in rows 10 to 16 across the middle gap. The "
             "chip itself goes in later (section 4).",
         rows=[(1, "a12 (chip pin 3)", "BAT+ rail, row 12", RED), (2, "j12 (chip pin 12)", "right GND rail, row 12", BLACK),
               (3, "j13, j14, j15, j16 (chip pins 11, 10, 9, 8)", "right GND rail, same rows: four short wires", BLACK),
               (4, "100 nF capacitor", "one leg in the BAT+ rail, the other in the GND rail beside it, row 14", None)],
         steps=[("Wire 1 (red): ", "a12 to the BAT+ rail."),
                ("Wires 2 and 3 (black): ", "five short wires, j12 to j16, each to the right GND rail. They hop "
                                            "over the 3V3 strip: that's fine, they're insulated."),
                ("Part 4, the capacitor: ", "it has no + or −. One leg in the BAT+ strip, the other in the GND "
                                            "strip next to it, at row 14. Bend the legs a little closer if needed.")],
         check=["A spare wire in e12 to the BAT+ rail: beeps", "A spare wire in f12, then f13, f14, f15, f16, to the GND rail: all beep",
                "BAT+ rail to GND rail: still no steady beep (a short chirp from the capacitor is fine)"]),
    dict(title="Job 3: The microphone",
         add="You add: three wires from the mic board, and a short link between the rows of chip pins 4 and 7.",
         rows=[(1, "Mic VCC", "3V3 rail, row 18", ORANGE), (2, "Mic OUT", "a13 (chip pin 4)", PURPLE),
               (3, "b13 (chip pin 4)", "b16 (chip pin 7): a short link", PURPLE), (4, "Mic GND", "left GND rail, row 18", BLACK)],
         steps=[("Gain screw first: ", "the tiny screw on the back of the mic board. It has no stop, so you can't "
                                       "feel where minimum is: use the meter. Meter on ohms (200k), one probe on the "
                                       "OUT pad, the other on the end of the small black part marked 223 nearest the "
                                       "GND and VCC letters. Turn the screw slowly and lightly and stop at the LOWEST "
                                       "reading (about 0.1, or anything under 1). There's a picture of this in the "
                                       "Target Box Build Guide, section 2."),
                ("Solder three wires ", "about 10 cm long into the mic board's holes (VCC, OUT, GND)."),
                ("Wires 1, 2 and 4: ", "push the other ends into the breadboard."),
                ("Wire 3, the purple link: ", "b13 to b16.")],
         check=["Mic OUT to a spare wire in e13, and in e16: beeps", "Mic VCC to the 3V3 rail: beeps", "Mic GND to the GND rail: beeps"]),
    dict(title="Job 4: The two trigger-level pots",
         add="You add: two pots. Each has one end to 3V3, the other end to GND, and its middle leg to the chip.",
         rows=[(1, "j20 (pot A, top leg)", "3V3 rail, row 20", ORANGE), (2, "f21 (pot A, middle leg)", "d14 (chip pin 5)", GREEN),
               (3, "j22 (pot A, bottom leg)", "right GND rail, row 22", BLACK),
               (4, "j25 (pot B, top leg)", "right GND rail, row 25", BLACK),
               (5, "f26 (pot B, middle leg)", "c15 (chip pin 6)", GREEN), (6, "j27 (pot B, bottom leg)", "3V3 rail, row 27", ORANGE)],
         steps=[("Pots in: ", "each pot's three legs go down column h. Pot A in h20, h21, h22. Pot B in h25, h26, "
                              "h27. Brass screw up, either way round. Label them A and B."),
                ("Pot A: ", "wires 1, 2 and 3."), ("Pot B: ", "wires 4, 5 and 6."),
                ("The green wires ", "cross the middle gap and run up to the chip's rows, as drawn."),
                ("Multi-turn pots ", "take about 25 turns end to end. They slip or click at the ends, so don't "
                                     "force them. Which end goes to 3V3 only changes which way you turn the screw.")],
         check=["A spare wire in g21 to one in e14: beeps (pot A's middle leg to chip pin 5)",
                "A spare wire in g26 to one in e15: beeps (pot B's middle leg to chip pin 6)"]),
    dict(title="Job 5: Outputs to the Heltec",
         add="You add: two wires from the chip's rows to the Heltec. That's the last of them.",
         rows=[(1, "a11 (chip pin 2)", "Heltec 4", BLUE), (2, "a10 (chip pin 1)", "Heltec 6", YELLOW)],
         steps=[("Solder ", "a blue wire into the Heltec's hole 4 and a yellow one into hole 6 (from the front, "
                            "soldered on the back)."),
                ("Finding the pins: ", "4 and 6 are on the same row as GND and 3V3 (header J3), down toward the USB "
                                       "end. Check the printed numbers."),
                ("Wires 1 and 2: ", "blue into a11, yellow into a10.")],
         check=["A spare wire in e11 to Heltec 4: beeps", "A spare wire in e10 to Heltec 6: beeps"]),
]
for j, job in enumerate(JOBS, 1):
    doc.add_heading(job["title"], 2).paragraph_format.page_break_before = True
    para(job["add"], space=8)
    sub("What connects to what")
    picture(pics[f"conn{j}"], 4.5 if j == 1 else 6.4)
    wire_table2([r + ("",) for r in job["rows"]])
    sub("Do it in this order")
    steps(job["steps"])
    sub(f"Check before {'the next job' if j < 5 else 'you go on'} (meter on beep)")
    checkbox_list(job["check"])
    sub(f"Job {j}: on the breadboard", new_page=True)
    bb_picture(pics[f"bb{j}"])


doc.add_heading("The finished breadboard", 2).paragraph_format.page_break_before = True
para("With the chip in (section 4). Compare yours with this.")
bb_picture(pics["all"])
doc.add_page_break()

# ---------------------------------------------------------------- 3 check
doc.add_heading("3. Check before you put power on", 1)
para("Battery out of its holder, chip not in yet, Heltec lead unplugged. To probe a hole, push a spare bit of wire "
     "into it and touch the meter probe to the wire.")
checkbox_list(["LoRa antenna (the coil) clicked onto the LoRa socket: the tiny round gold socket at the end away from "
               "the USB-C. Press straight down until it clicks (a LoRa board can damage itself sending without one)",
               "Meter on beep (touch the probes together first: it beeps). A short chirp that stops is OK; a steady "
               "beep means connected",
               "BAT+ rail to GND rail does NOT beep",
               "3V3 rail to GND rail does NOT beep",
               "BAT+ rail to 3V3 rail does NOT beep",
               "e12 (chip pin 3) to the BAT+ rail DOES beep",
               "f12 to f16 (chip pins 12 to 8) to the GND rail DO beep",
               "Mic OUT to e13 and e16 (chip pins 4 and 7) DOES beep",
               "Pot A middle leg (g21) to e14, and pot B middle leg (g26) to e15, DO beep",
               "e11 to Heltec 4, and e10 to Heltec 6, DO beep",
               "Every wire pushed fully home, and no bare wire ends touching each other"])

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
       "Button off. Push the LM339 into the breadboard across the middle gap: notch toward row 1, pin 1 (by the "
       "notch or dot) in e10, its two rows of legs in e10 to e16 and f10 to f16. New chips' legs splay out: roll "
       "each row gently on the table first. Press it down evenly and check no leg folded under.",
       "Button on again."])
warn("If anything gets warm, smokes or smells, switch off at once and check that part's wires. While the battery is "
     "in, never let a probe or a loose wire end touch BAT+ and GND at the same time.")
tip("With the USB-C cable plugged in, the ring may stay lit even with the button off: the USB is powering the board "
    "and charging the battery. That's normal.")

# ---------------------------------------------------------------- 5 levels
doc.add_heading("5. Set the two trigger levels", 1)
para("The mic board's output rests at about 1.65 V in a quiet room. A crack makes it jump up or down. Pot A sets a "
     "level just above the resting point, pot B one just below. Whichever level the crack crosses first fires.")
steps(["Quiet room, button on. Meter on volts, black probe on a spare wire in the GND rail.",
       "Push a spare wire into d13 (the mic OUT row) and put the red probe on it. Write down the reading (about "
       "1.65 V).",
       "Move the spare wire to a14 (chip pin 5's row). Turn pot A until it reads 0.10 V MORE than your number "
       "(about 1.75 V).",
       "Move the spare wire to a15 (chip pin 6's row). Turn pot B until it reads 0.10 V LESS (about 1.55 V)."])
tip("One full turn of the pot moves the level about 0.13 V, so 0.10 V is less than a turn. Turn slowly and watch "
    "the meter.")
table([["Pot", "Sets", "Start at", "Measure on"],
       ["A", "upper level (crack goes up)", "rest + 0.10 V", "row 14, left half (chip pin 5)"],
       ["B", "lower level (crack goes down)", "rest − 0.10 V", "row 15, left half (chip pin 6)"]], [0.6, 2.3, 1.3, 2.2])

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
     "A's level is too close to rest: turn it so row 14 reads higher. \"DOWN pin\" means pot B: turn it so row 15 "
     "reads lower.")
steps(["Clap near the mic: one line per clap.",
       "Write down whether most lines say UP first or DOWN first. That's the answer the target unit needs "
       "(its guide assumes UP).",
       "Misses quiet claps: move both levels closer to the rest reading (0.05 V from it). Fires on nothing: move "
       "them further away (0.15 to 0.20 V).",
       "Then pop a balloon (or slap two boards together) at 1, 3 and 10 ft. Note whether each line still says the "
       "same UP first or DOWN first as the claps. If it's DOWN: send CRACK DOWN from the bench box (it sets the "
       "target too) and set the levels below rest. No rewiring."])
table([["What happens", "Check"],
       ["Light never comes on", "Battery in the right way round; button wires on C and NO; light on + and −"],
       ["3V3 rail reads 0 V, or the Mac can't find the board", "Battery lead plugged into BAT (not solar), red to "
        "BAT+, black to GND; Heltec 3V3 wire; try another USB-C cable"],
       ["Never fires", "Levels too far from rest: move them closer; mic OUT wire in a13, and the purple link b13 to b16; every wire pushed fully home"],
       ["Fires all the time", "Levels too close to rest: move them apart; check the four black wires j13 to j16; a loose wire can do this too"],
       ["Acts up when the battery is low", "Charge it: the chip needs the battery above about 3.4 V"]],
      [2.5, 3.9])
doc.add_page_break()

# ---------------------------------------------------------------- 7 bench box
doc.add_heading("7. Next: the shooting bench box", 1)
para("Once this test has answered UP or DOWN, build the shooting bench box with its own guide: SNAPR Shooting "
     "Bench Box Guide (same folder). That one is soldered on perfboard. Keep this breadboard as it is: it's handy for later "
     "tests.")
doc.add_page_break()
add_basics(doc, para, steps, tip, warn, table, battery="18650")
guide_basics.GLOSSARY["Breadboard"] = ("A plastic board full of holes with spring contacts inside. Parts and wires "
                                       "push in: no solder.")
guide_basics.GLOSSARY["Power strip"] = "A long column of joined holes down the side of a breadboard. Used as a rail."
add_glossary(doc, table, ["Breadboard", "Power strip", "Pin / leg", "Rail", "Join", "Flux",
                          "Continuity (beep) mode", "GND", "3V3", "BAT+", "Polarity", "Comparator (LM339)",
                          "Notch / pin 1", "Trim pot", "Middle leg", "10k", "Capacitor (104)",
                          "18650", "Protected cell", "Latching button", "C / NO / NC", "u.FL", "LoRa", "Heat shrink",
                          "Flush cutters", "Solid hookup wire", "Header pins", "Gain", "Serial monitor", "Port",
                          "PRG / RST", "Microsecond (us)"])

fix_page_breaks(doc)
doc.save(OUT)
print(OUT)
