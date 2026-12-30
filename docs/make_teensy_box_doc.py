"""Builds docs/Build Guides/SNAPR Target Box Guide (Teensy).docx: the target box with a Teensy 4.1 (Dec 29, 2026), in
the v2 style of make_remote_doc_v2.py: per job a "what connects to what" picture, a numbered wire table and a large
picture of where each wire goes (here the Teensy's holes: there is no perfboard in this box).
The "from scratch" wiring (Dec 29, late): tilt sensor on the Teensy, four signal wires to the Heltec; which board does
what is in firmware/LINK.md. Wiring: docs/teensy_wiring.md. Pictures: teensy_box_pictures.py. The box itself: the case design's pictures
(img/cad_teensy_box_*.png), used when they exist.
DRAFT: written before the Teensy arrived; nothing in it has been built.
Needs: pip install python-docx pillow.  Run from docs/: python make_teensy_box_doc.py"""
from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from guide_basics import add_basics, add_glossary, fix_page_breaks
from teensy_box_pictures import all_pictures, RADIO_HOLE, RED, ORANGE, BLACK, BLUE, GREEN, YELLOW, PURPLE

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "Build Guides" / "SNAPR Target Box Guide (Teensy).docx"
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


def picture(path, width=6.9):
    doc.add_picture(str(path), width=Inches(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER


def holes_picture(path, tall=6.3):
    """The Teensy pictures are cropped to what they show: no wider than the page and no taller than `tall` inches."""
    from PIL import Image
    w, h = Image.open(path).size
    k = min(6.9 / w, tall / h)
    picture(path, w * k)


def sub(text, new_page=False):
    p = para(text, bold=True, size=13, space=3)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.keep_with_next = True
    if new_page:
        p.paragraph_format.page_break_before = True
    return p


def wire_table2(rows):
    """rows: (number, from, to, color or None for a part). A small color swatch, not a filled cell."""
    heads = ["No.", "From", "To", "", "Color"]
    widths = [0.5, 2.6, 2.7, 0.25, 0.85]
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
    for n, a, b, col in rows:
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
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def tip(text, label="Tip: "):
    p = para("", space=8)
    r = p.add_run(label)
    r.bold = True
    r.font.color.rgb = TEAL
    p.add_run(text)


def warn(text, label="Careful: "):
    p = para("", space=8)
    r = p.add_run(label)
    r.bold = True
    r.font.color.rgb = RGBColor(0xC6, 0x28, 0x28)
    p.add_run(text)


# ---------------------------------------------------------------- cover
para("SNAPR", bold=True, size=40, color=(0x1F, 0x4E, 0x9A), align=WD_ALIGN_PARAGRAPH.CENTER, space=0)
para("Supersonic Neighborhood Acoustic Position Recorder", size=14, align=WD_ALIGN_PARAGRAPH.CENTER, space=2)
para("Build guide: the target box with a Teensy 4.1 (4 mics)", bold=True, size=16, align=WD_ALIGN_PARAGRAPH.CENTER, space=14)
picture(pics["overview"], 6.6)
para("The second kind of target box. A Teensy 4.1 listens to the four mics and records their whole sound, so the "
     "bullet's crack can be told apart from everything else that reaches a mic. It also reads the tilt sensor and "
     "works out where the bullet went. The Heltec does the radio, Bluetooth, the GPS and the battery charging. There "
     "is no chip, no trim pots and no perfboard: every wire is soldered straight into the Teensy.",
     align=WD_ALIGN_PARAGRAPH.CENTER)
warn("this is a draft from Dec 29, 2026, written before the Teensy arrived. Nothing in it has been built or tested "
     "yet. The programs for both boards are new too (firmware/SnaprEars for the Teensy, firmware/SnaprTargetRadio "
     "for the Heltec): neither has run on a board. Until this box has marked hits at the range, the first target "
     "box (SNAPR Target Box Build Guide) is the one that works.", label="Read this first: ")
para("Parts → Mic pods → Get the Teensy ready → (Breadboard test) → Wire it (5 jobs) → Check → Switch on → Test → Box",
     bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
para("The frame (PVC pipe, the mic fittings, the paper) has its own guide: SNAPR Target Frame Guide.",
     align=WD_ALIGN_PARAGRAPH.CENTER)
doc.add_page_break()

# ---------------------------------------------------------------- 1 parts
doc.add_heading("1. Check you have everything", 1)
doc.add_heading("New for this box", 2)
checkbox_list(["Teensy 4.1 WITHOUT pins soldered on (wires go straight into its holes), and a Micro-USB data cable for it",
               "8 resistors, 1 k (brown, black, red)",
               "4 small capacitors, 2.2 nF (marked 222)",
               "1 capacitor, 10 uF (the can kind, 10 V or more)",
               "The power filter: 1 inductor, 22 uH (under 1 ohm); 1 capacitor, 470 uF, 10 V or more (the can kind, "
               "no bigger than 10 mm across and 16 mm long); 1 capacitor, 1 uF (marked 105). The same three parts as "
               "BLIPR's filter",
               "Optional: a microSD card, 32 GB, A1 class, to keep the recordings. An old 8 GB Class 2 card may not "
               "be read at all"])
doc.add_heading("The same parts as the first target box", 2)
checkbox_list(["Heltec WiFi LoRa 32 V4 with GPS (GPS module, the short battery lead, the flat Bluetooth antenna), "
               "and a USB-C data cable",
               "1 915 MHz antenna and 1 of its 6 in pigtails",
               "4 mic pods: MAX4466 mic boards on 10 ft aux cables (section 2)",
               "4 headphone jacks, 3.5 mm stereo, panel mount",
               "1 lit push button (latching, 3-6 V)",
               "18650 cell (protected, charged) and a single-cell holder with leads",
               "1 GY-521 tilt sensor board",
               "Solid hookup wire (22 AWG, several colors), a little bare solid wire, heat shrink"])
warn("the Heltec, GPS, antennas, jacks, button, battery holder and tilt sensor are the very parts inside the first "
     "target box. Take them out of it and it stops working, and it is the only box that marks hits today. Get a "
     "second set of those parts, or wait until this box has marked hits at the range.",
     label="Before you take anything apart: ")
tip("Not built electronics before? Read \"New to electronics?\" near the back of this guide first. The last pages explain the words used.")
doc.add_heading("Tools", 2)
checkbox_list(["Soldering iron with a stand and a damp sponge, and solder; safety glasses",
               "Wire strippers and flush cutters", "Desoldering braid (copper wick, for fixing mistakes)",
               "A sharp hobby knife (for the Teensy's VIN-VUSB trace)",
               "Lighter or heat gun (for the heat shrink), hot glue gun",
               "Multimeter (volts, ohms and continuity beep)", "8 mm (5/16 in) wrench for the antenna socket's nut",
               "Small Phillips screwdriver (M2 and M3 screws)",
               "Marker and masking tape (labels); a spare aux cable (to find the jack lugs with the meter)",
               "The Mac"])
doc.add_heading("Printed parts and box hardware", 2)
checkbox_list(["Box and the 2 small latches that hold the Teensy (plate 1 of snapr_case_v2.3mf), PETG or ASA: it lives "
               "outdoors in the sun, where PLA goes soft",
               "Lid in two colors (plate 2): SNAPR and the jack numbers in the second color",
               "Gasket and 2 USB covers in TPU (plate 3). The larger cover is the Teensy's",
               "4 M3 heat-set inserts and 4 M3 x 10 mm screws (lid)",
               "4 M2 x 6 mm self-tapping screws (Heltec) and 2 M2 x 8 mm self-tapping screws (latches: 6 mm is too short)",
               "Double-sided tape or hot glue"])
picture(ROOT / "img" / "cad_teensy_box_parts.png", 4.3)
warn("wait for the Teensy before you print the box. Its holder is drawn for a board 61 x 18 x 1.6 mm, and that size "
     "has not been checked on a real one. Measure yours first. The lid, gasket and covers don't depend on it.",
     label="Before you print: ")
tip("The box is the same size outside as the first one and has the same mounting ears, so the first box's bracket "
    "on the frame fits it.")
doc.add_page_break()

# ---------------------------------------------------------------- 2 pods
doc.add_heading("2. The four mic pods", 1)
para("The pods are the same as for the first target box: a mic board with a 10 ft aux cable soldered on, inside its "
     "printed fitting. If you have them, use them as they are. If not, make them from section 2 of the SNAPR Target "
     "Box Build Guide, gain set to minimum with the meter.")
picture(pics["pods"], 6.2)
table([["Plug part", "Wire", "Mic board pad", "Carries"],
       ["Tip (end)", "tip wire", "OUT", "mic signal"],
       ["Ring (middle band)", "ring wire", "VCC", "3.3 V power, from the Teensy in this box"],
       ["Sleeve (by the cable)", "shield", "GND", "ground"]], [1.7, 1.2, 1.4, 2.6])
warn("Plug the pods in only with the box switched OFF. A plug sliding in briefly touches the wrong contacts.")

# ---------------------------------------------------------------- 3 the Teensy
doc.add_heading("3. Get the Teensy ready", 1).paragraph_format.page_break_before = True
para("Two things to do while the Teensy is still bare, before any wire goes on it.")
doc.add_heading("First: load its program and see that it runs", 2)
steps(["If you have the memory card, push it into the slot at the end away from the USB socket, until it clicks.",
       "Plug the Teensy into the Mac with the Micro-USB cable. A small light on it starts to blink: a new Teensy "
       "comes with a blink program on it.",
       "Ask Claude to load the Teensy's program (firmware/SnaprEars) and open the serial monitor.",
       "Type show. You should see \"SNAPR ears\", a version number, about 100,000 samples a second, and \"card: ok\" "
       "if a card is in. The four rest levels can read anything, and it may print events by itself: the mic "
       "holes are empty and pick up stray signals.",
       "Unplug it."])
doc.add_heading("Then: cut the VIN-VUSB trace", 2)
para("The Teensy will run from the battery. If its USB could also feed its power pin, plugging in the cable would "
     "push the Mac's 5 V onto the battery wire. One small cut stops that for good. It is the same cut as on BLIPR.")
picture(pics["cut"], 4.2)
steps(["Turn the Teensy over. By the USB end, next to the VIN corner hole, are two small pads joined by a thin "
       "line of copper. The card that comes with the Teensy shows them (\"Cut to separate VIN from VUSB\").",
       "Cut through that thin line with the knife: 3 or 4 light strokes. Don't nick anything beside it.",
       "Meter on beep, one probe on each pad: no beep means it's cut."])
tip("from now on the Teensy only runs when the box is switched on. Its USB cable still talks to the Mac, but it no "
    "longer powers anything. To load a program later: box on first, then plug in the cable.", label="After the cut: ")
doc.add_heading("Last: try the bare Teensy in the box", 2).paragraph_format.page_break_before = True
para("Before anything is soldered to it. Tip the Teensy into its printed holder (picture below), push the "
     "Micro-USB plug in through the box's opening, and see that it sits flat and the latches turn over its edge. "
     "Try one jack in its hole with its nut, and the Heltec on its posts. If the Teensy doesn't fit, stop: the box "
     "needs changing, and that is far easier to find out now.")
picture(ROOT / "img" / "cad_teensy_box_holder.png", 4.9)
para("While it sits in the holder, look at three holes. All get a wire or a leg later, and these are the ones with the "
     "least room under them:")
steps([("Hole " + RADIO_HOLE + " ", "(the side that starts G, 0, 1, 2): in the case's design the holder's ledge under "
        "holes 4 to 7 starts 1.5 mm from it. Can you see the whole hole from above, and is there room for a small "
        "solder joint underneath? If not, tell Claude before you solder: hole 9 can take its place, and the program "
        "is changed to match."),
       ("The 3V hole between 12 and 24 ", "(the same side): underneath, the ledge ends about 1.3 mm from it. Usable, "
        "but its joint has to be small."),
       ("5V, the corner hole by the USB socket: ", "1.5 mm underneath to one of the small stops.")], style="List Bullet")
# ---------------------------------------------------------------- breadboard test (no number: nothing else moves)
doc.add_heading("Optional: try it all on a breadboard first", 1).paragraph_format.page_break_before = True
para("Not needed, but worth it: both programs are new, and this shows the two boards, the mics and the tilt sensor "
     "working together before anything is soldered into the Teensy for good. It needs a second Teensy 4.1, one WITH "
     "pins, and a full-size solderless breadboard. The Teensy without pins stays in its bag.")
holes_picture(ROOT / "img" / "tb_breadboard.png")     # no taller than the Teensy pictures, so it stays on this page
sub("Do it in this order", new_page=True)
steps([("Make the wires now, the real ones for the box: ", "the jack ends with their 1 k resistors (job 2), the Heltec "
        "ends with theirs (job 4), the tilt sensor's four wires (job 5). Leave the Teensy ends loose and strip 8 mm "
        "off each. Use solid wire: it pushes into a breadboard and later into the Teensy's holes."),
       ("The Teensy with pins ", "across the breadboard's middle gap, USB end at row 1. Each of its pins now owns one "
        "row of holes on its own side of the gap."),
       ("Three jumpers: ", "the G in row 1 to the left GND strip; the G in row 2, on the other side, to the right GND "
        "strip; the 3V in row 3 to the right + strip, which is now 3.3 V."),
       ("Five capacitors: ", "a 2.2 nF from each mic's row (10 to 13, the side with 17, 16, 15, 14) to the right GND "
        "strip, either way round; the 10 uF across the right strips, long leg in +."),
       ("The wire ends, ", "each in the row the picture shows. Any free hole in that row, on that side of the gap."),
       ("Check with the meter on beep, before any cable goes in: ", "the right + strip to either GND strip: no "
        "steady beep. Left GND strip to right GND strip: beeps. Each jack's T lug to its row reads about 1,000 ohms."),
       ("Power: ", "each board from its own USB cable, the Teensy's Micro-USB and the Heltec's USB-C. No battery, "
        "no button, and the Heltec's battery lead stays unplugged. Plug the mic pods in before the cables."),
       ("Test: ", "section 7, the Teensy first, then the Heltec. Everything there applies, except that the Teensy "
        "runs with no switch: it is on whenever its cable is in."),
       ("When it works, ", "pull the wire ends out and go on to section 4: the same ends go into the Teensy without "
        "pins, this time soldered.")])
warn("do NOT cut the VIN-VUSB trace on the Teensy with pins. That cut is only for the one that goes in the box and "
     "runs from the battery; this one runs from its USB cable.", label="On this Teensy: ")
tip("this test has no battery and no power filter in it, so it can't show whether the filter keeps the Heltec's "
    "radio out of the mics. That is found out in the box (section 7).", label="What it can't show: ")
# ---------------------------------------------------------------- 4 wiring
doc.add_heading("4. Wire it", 1).paragraph_format.page_break_before = True
para("Five small jobs, one at a time. Every job is laid out the same way: a picture of what connects to what, a "
     "table of the wires, the steps, a large picture of the Teensy showing where each one goes, then a check with "
     "the meter. A wire has the same number in all of them.")
doc.add_heading("How to read the pictures", 2)
table([["Wire color", "Means"], ["Red", "BAT+: battery power, after the button"],
       ["Orange", "3V: the Teensy's 3.3 V, to the mics and the tilt sensor"],
       ["Black", "GND (ground)"], ["Purple, blue (job 2)", "Mic signals (jack tips)"],
       ["Green, yellow, blue, purple (job 4)", "Signals between the Teensy and the Heltec"],
       ["Yellow, blue (job 5)", "The tilt sensor's two data wires"]], [2.6, 3.8])
steps([("What connects to what: ", "boxes are parts, lines are wires. Each wire has a number. The table and the "
                                   "Teensy picture use the same numbers."),
       ("The Teensy from above: ", "drawn with the USB socket at the top, the way its printing reads. The holes go "
                                   "by the names printed beside them. The bright ones are the ones this job uses."),
       ("The hole printed 5V ", "is the Teensy's power input. Its card calls it VIN. It is the corner hole beside the "
                                "USB socket, on the side that goes 5V, G, 3V, 23, 22 ..."),
       ("Three holes say G. ", "All three are ground. The guide says which one each time: next to 5V, past 13, or "
                               "the corner one on the other side."),
       ("Two holes say 3V. ", "Both are the Teensy's 3.3 V: one beside 5V and G (job 1), one on the other side "
                             "between 12 and 24 (job 5)."),
       ("A white box on a wire ", "is a part soldered into that wire (a resistor or the inductor), covered with heat "
                                  "shrink afterward."),
       ("Heltec pins ", "go by the names printed on the board. Push each wire's bare end into its hole from the "
                        "front and solder it on the back.")],
      style="List Bullet")
warn("One hole takes one wire. Where two or three things meet at a hole, one of them goes through the hole and the "
     "others are soldered onto it just above the board. Each job says which one goes through.", label="One hole, one wire: ")
tip("put wires and legs into the Teensy from the top (the side with the big chip) and solder them underneath. "
    "Trim what sticks out underneath short: the Teensy sits in a printed holder that comes close under its edges.",
    label="Which side: ")

JOBS = [
    dict(title="Job 1: Capacitors and the ground wire, on the Teensy",
         add="You add: the power filter's two capacitors, one more capacitor on the 3.3 V, and a bare wire that the "
             "small parts of job 2 will hang from.",
         rows=[(1, "470 uF capacitor", "+ leg in 5V, − leg (stripe side) in the G next to it", None),
               (2, "1 uF capacitor", "across the 470 uF's two legs, above the board", None),
               (3, "10 uF capacitor", "+ leg in 3V, − leg onto the 470 uF's − leg", None),
               (4, "Bare wire, 4 cm", "the G hole past 13, then laid back beside holes 13 to 17", BLACK)],
         steps=[("Try it dry first: ", "hold each part where it goes before you solder anything. This job was worked "
                                       "out on paper, not on a real Teensy."),
                ("Part 1, the 470 uF: ", "its long leg is +, and the stripe down the can marks the − leg. It lies "
                 "flat on the Teensy between the USB socket and the big chip, its legs toward the USB end. Bend the "
                 "last 4 mm of each leg down. Push the long leg through 5V and the other through the G next to it, "
                 "from the top, and solder underneath. Leave about 5 mm of each leg bare just above its hole: the "
                 "next parts are soldered on there. Where the legs pass the USB socket's metal case, cover them "
                 "with heat shrink."),
                ("Part 2, the 1 uF: ", "lay it across those two bare legs, one of its legs on each, solder and "
                                       "trim. It has no + or −."),
                ("Part 3, the 10 uF: ", "long leg (+) through 3V, soldered underneath. Bend its other leg over onto "
                                        "the 470 uF's − leg and solder it there."),
                ("Wire 4, the ground wire: ", "push one end of the bare wire through the G hole past 13 and solder "
                 "it underneath. Bend the rest back toward the USB end so it runs beside holes 13, 14, 15, 16 and "
                 "17, about 3 mm above the board and just outside them. It must not touch any of those holes."),
                ("Underneath: ", "trim every leg and wire end to under 3 mm. The joint at 5V sits 1.5 mm from part "
                                 "of the holder: keep it small."),
                ("A dot of hot glue ", "between the 470 uF and the board, so its legs don't carry its weight when the "
                                       "box is knocked.")],
         holes="holes1",
         check=["5V to the G next to it: no steady beep. A short chirp that stops is the capacitors filling: fine",
                "3V to G: no steady beep",
                "The bare ground wire to the G next to 5V: beeps (all the G holes are joined inside the Teensy)",
                "The ground wire to holes 13 to 17: no beep"]),
    dict(title="Job 2: The four jacks and the mic wires",
         add="You add: each mic's signal wire, with a resistor in it and a small capacitor at the Teensy, and the two "
             "wires that give all four mics power and ground.",
         rows=[(1, "Jack 1 T, through a 1 k resistor", "Teensy 14", PURPLE), (2, "Jack 2 T, through a 1 k resistor", "Teensy 15", BLUE),
               (3, "Jack 3 T, through a 1 k resistor", "Teensy 16", PURPLE), (4, "Jack 4 T, through a 1 k resistor", "Teensy 17", BLUE),
               (5, "The four R (ring) lugs", "one wire, lug to lug, then to the 10 uF's + leg (3V)", ORANGE),
               (6, "The four S (sleeve) lugs", "one wire, lug to lug, then to the bare ground wire", BLACK),
               ("", "4 capacitors, 2.2 nF", "from each of wires 1 to 4, at the Teensy, to the bare ground wire", None)],
         steps=[("Find the lugs: ", "each jack has three solder lugs: tip (T) (2), ring (R) (3) and sleeve (S) (1). Which is "
                                    "which depends on the jack. Push a spare aux cable's plug into the jack, meter on "
                                    "beep, one probe on the plug's tip, and touch each lug: the one that beeps is T. "
                                    "Same for the ring (middle band) and the sleeve."),
                ("Wire the jacks on the bench, ", "before they go in the box: once they are in, the lower two sit "
                 "under the upper two, 2 mm from the Teensy. Label them 1 to 4 with tape. They go into the wall "
                 "later from the inside, wires and all (section 8)."),
                ("Wire 6 (black): ", "lug to lug along all four S lugs, about 3 cm from jack to jack, then 10 cm on "
                                     "to the bare ground wire on the Teensy. Strip a little insulation where it "
                                     "passes each lug and solder it there."),
                ("Wire 5 (orange): ", "the same along the four R lugs, then 10 cm on to the 10 uF's + leg, soldered "
                                      "onto the bare leg above the board."),
                ("Wires 1 to 4, at the jack: ", "trim a 1 k resistor's legs to 6 mm. Solder one leg to the jack's T "
                 "lug and the wire to the other leg. Slide heat shrink over the resistor and both joints. A resistor "
                 "has no right way round."),
                ("Wires 1 to 4, at the Teensy: ", "each about 10 cm long. Strip 8 mm. Push the bare end through its hole from the top "
                 "(jack 1 to 14, jack 2 to 15, jack 3 to 16, jack 4 to 17) until about 3 mm of bare wire still "
                 "shows above the board. Solder underneath and trim."),
                ("The four 2.2 nF capacitors: ", "one for each mic wire. Solder one leg to the 3 mm of bare wire "
                 "showing above the hole and the other leg to the bare ground wire beside it. They have no + or −. "
                 "No leg may touch the wire or the capacitor next to it."),
                ("Keep these wires away ", "from the Heltec's antennas where you can.")],
         holes="holes2",
         check=["Meter on ohms (the 2k setting): jack 1, 2, 3, 4 T lugs to Teensy 14, 15, 16, 17 each read about 1.00 "
                "(1,000 ohms). They do NOT beep: the resistor is in the way",
                "Every jack's R lug to the Teensy's 3V hole: beeps", "Every jack's S lug to the bare ground wire: beeps",
                "No T lug beeps to the ground wire or to 3V", "3V to the ground wire: still no steady beep"]),
    dict(title="Job 3: Power, with the filter",
         add="You add: the battery, the button, the inductor and the Heltec's own battery lead. The inductor and the "
             "two capacitors from job 1 are the power filter: they keep the jolt the Heltec's transmitter puts on "
             "the battery out of the Teensy and the mics.",
         rows=[(1, "Battery holder red (+)", "Button tab C", RED),
               (2, "Button tab NO, through the 22 uH inductor", "the 470 uF's + leg (5V)", RED),
               (3, "Button tab NO", "Button tab + (the light): a short link", RED),
               (4, "Battery holder black (−)", "Button tab − (the light)", BLACK),
               (5, "Button tab − (the light)", "the 470 uF's − leg (G)", BLACK),
               (6, "Button tab + (the light)", "Heltec battery lead, red", RED),
               (7, "Button tab − (the light)", "Heltec battery lead, black", BLACK)],
         steps=[("Battery out ", "of its holder while you solder."),
                ("The button: ", "take its nut off, push it through its hole in the box's top wall from outside, "
                                 "and tighten the nut inside (section 8, step 2). Wire it there. Go by the letters "
                                 "printed beside the tabs (C, NO, +, −). An NC tab, if there is one, stays empty. "
                                 "Slide heat shrink onto each wire before you solder it."),
                ("Wires 1 and 3: ", "the holder's red lead to C; a short link from NO to +."),
                ("Wire 2, with the inductor: ", "a red wire about 7 cm long from NO; solder one leg of the inductor "
                 "to its end, and a second red wire about 12 cm long from the inductor's other leg to the 470 uF's + "
                 "leg, soldered onto the bare leg above the board. Heat shrink over the inductor and its joints. "
                 "The inductor has no right way round. Keep it and its wire away from Teensy holes 14 to 17."),
                ("Wires 4, 5 and 7 share the − tab: ", "twist the battery holder's black lead and the Heltec lead's "
                 "thin black wire together first, then solder the pair and wire 5 to the tab. Wire 5 goes to the "
                 "470 uF's − leg."),
                ("The Heltec's battery lead: ", "the short one with a tiny white plug. Keep the plug end, strip 5 mm "
                 "off the other end's two wires: red to the + tab (wire 6), black to the − tab (wire 7). Leave it "
                 "unplugged from the Heltec until section 6."),
                ("Only wire 2 goes through the inductor. ", "The Heltec's lead comes off the button before it, so "
                                                            "the Heltec's bursts of current don't pass through it.")],
         holes=None,
         check=["The 470 uF's + leg to its − leg: no steady beep",
                "Battery holder's red lead to the 470 uF's + leg: no beep with the button out, beeps with it in",
                "Battery holder's black lead to the bare ground wire: beeps",
                "Heltec lead's red wire to the 470 uF's + leg: beeps, button in or out (through the inductor)"]),
    dict(title="Job 4: The wires to the Heltec", connw=5.6,     # a little smaller, so the steps stay on one page
         add="You add: four signal wires and a ground between the Teensy and the Heltec. Two carry what the boards "
             "say to each other, one brings the GPS's once-a-second pulse to the Teensy, and one tells the Teensy "
             "when the radio is sending.",
         rows=[(1, "Teensy 1, through a 1 k resistor", "Heltec 4", GREEN), (2, "Heltec 3, through a 1 k resistor", "Teensy 0", YELLOW),
               (3, "Heltec 41, through a 1 k resistor", "Teensy 2", BLUE),
               (4, "Heltec 6, through a 1 k resistor", "Teensy " + RADIO_HOLE, PURPLE),
               (5, "Teensy G (the corner one, next to 0)", "Heltec GND", BLACK)],
         steps=[("The side of the Teensy ", "that starts G, 0, 1, 2 from the USB end: the other side from 5V."),
                ("Wires 1 to 4: ", "about 14 cm each: Heltec 3, 4, 6 and 41 are on its far side from the Teensy. "
                                   "Cut each wire in two and solder a 1 k resistor between the pieces, then heat "
                                   "shrink over the resistor and both joints."),
                ("Mind which is which: ", "Teensy 1 goes to Heltec 4, Teensy 0 to Heltec 3, Teensy 2 to Heltec 41, "
                                          "Teensy " + RADIO_HOLE + " to Heltec 6. The numbers do not match on purpose."),
                ("Heltec 41 ", "is in the same row as 3, 4 and 6, between 40 and 42. It is where the GPS module's "
                               "pulse already arrives on the Heltec. The GPS stays plugged into the Heltec as it "
                               "is; this wire takes the pulse on to the Teensy as well."),
                ("Wire 3's way through the box: ", "bring it to hole 41 from the Teensy's side, across the "
                 "Heltec, not along the box's right wall: the flat Bluetooth antenna is on that wall."),
                ("Teensy hole " + RADIO_HOLE + ": ", "the one you looked at when you tried the bare Teensy in the "
                                                     "box (section 3). Keep its joint small."),
                ("Wire 5 (black): ", "about 12 cm, the Teensy's corner G to a Heltec GND. Heltec 45, 17 and 18 "
                                     "stay empty in this box.")],
         holes="holes4",
         check=["Meter on ohms: Teensy 1 to Heltec 4, Teensy 0 to Heltec 3, Teensy 2 to Heltec 41 and Teensy " +
                RADIO_HOLE + " to Heltec 6 each read about 1.00 (1,000 ohms)",
                "Teensy corner G to Heltec GND: beeps",
                "Teensy 0, 1, 2 and " + RADIO_HOLE + " do not beep to each other or to G"]),
    dict(title="Job 5: The tilt sensor",
         add="The GY-521 board tells SNAPR which way the frame leans. In this box it is wired to the Teensy, not the "
             "Heltec: the Teensy works out the hit, and it needs the lean at the instant of the shot.",
         rows=[(1, "GY-521 SCL", "Teensy 24", YELLOW), (2, "GY-521 SDA", "Teensy 25", BLUE),
               (3, "GY-521 VCC", "Teensy 3V, the hole between 12 and 24", ORANGE),
               (4, "GY-521 GND", "the bare ground wire (at the G past 13)", BLACK)],
         steps=[("Wires: ", "four wires about 17 cm long, soldered straight into the GY-521's holes (don't fit its "
                            "pin strip). Solder their Teensy ends now, before the Teensy goes in the box."),
                ("Their way through the box: ", "from the Teensy, between the battery holder and the Teensy's end "
                 "stop (a gap of about 5.5 mm), round the top end of the battery holder to the slot on the left wall. "
                 "Not over the end stop: the memory card slides out there. Not over the battery: it has to come out."),
                ("Teensy 24 and 25 ", "are on the side that starts G, 0, 1, 2: count on past 12 and 3V. Wire 1 (SCL) "
                                      "goes in 24, wire 2 (SDA) in 25."),
                ("Wire 3 (VCC), the 3V hole between 12 and 24: ", "the tight one. Underneath, the holder's ledge "
                 "ends about 1.3 mm from this hole. Make a small joint, trim it short, and lead the wire toward the "
                 "middle of the board, clear of the latch."),
                ("Wire 4 (GND): ", "onto the bare ground wire, anywhere along it."),
                ("Keep these four wires away ", "from Teensy holes 14 to 17, the mic wires."),
                ("Leave the GY-521 loose ", "until section 8.")],
         holes="holes5",
         check=["GY-521 SCL to Teensy 24, SDA to Teensy 25 and VCC to the Teensy's 3V hole: all beep",
                "GY-521 GND to the bare ground wire: beeps",
                "GY-521 VCC to the bare ground wire: no steady beep",
                "Teensy 24 and 25 do not beep to each other"]),
]
for j, job in enumerate(JOBS, 1):
    doc.add_heading(job["title"], 2).paragraph_format.page_break_before = True
    para(job["add"], space=8)
    sub("What connects to what")
    picture(pics[f"conn{j}"], job.get("connw", 6.9))
    wire_table2(job["rows"])
    sub("Do it in this order")
    steps(job["steps"])
    if job["holes"]:
        sub(f"Job {j}: where it goes on the Teensy", new_page=True)     # a page of its own, so it can be large
        holes_picture(pics[job["holes"]])
    sub(f"Check before {'the next job' if j < 5 else 'you go on'} (meter on beep)")
    checkbox_list(job["check"])

doc.add_heading("Everything on the Teensy", 2).paragraph_format.page_break_before = True
para("For looking back at: every hole that has something in it. All the other holes stay empty.")
holes_picture(pics["holes_all"])
doc.add_page_break()

# ---------------------------------------------------------------- 5 check
doc.add_heading("5. Check before you put power on", 1)
para("Battery out, Heltec lead unplugged, no pods plugged in, both USB cables out.")
checkbox_list(["LoRa antenna on: the pigtail's tiny plug clicked onto the Heltec's LoRa socket (on the side with the "
               "USB-C and the two buttons, at the far end from the USB-C), and the antenna screwed onto the "
               "pigtail's gold socket. GPS module plugged in",
               "The VIN-VUSB trace under the Teensy is cut (section 3)",
               "Meter on beep (touch the probes together first: it beeps). A short chirp that stops is OK; a steady "
               "beep means connected",
               "The 470 uF's + leg to its − leg does NOT beep steadily",
               "Teensy 3V to the bare ground wire does NOT beep steadily",
               "The 470 uF is the right way round: long leg in 5V, stripe toward G. So is the 10 uF: long leg in 3V. "
               "A can capacitor put in backward can burst",
               "Every jack's S lug to the ground wire DOES beep; every R lug to Teensy 3V DOES beep",
               "Jack 1, 2, 3, 4 T lugs to Teensy 14, 15, 16, 17 read about 1,000 ohms",
               "Teensy 1, 0, 2, " + RADIO_HOLE + " to Heltec 4, 3, 41, 6 read about 1,000 ohms; Teensy corner G to "
               "Heltec GND beeps",
               "GY-521 SCL to Teensy 24, SDA to Teensy 25 and VCC to the Teensy's 3V hole DO beep; its GND to the "
               "bare ground wire DOES beep; its VCC to the ground wire does NOT beep steadily",
               "No T lug beeps to ground or to 3V",
               "No bare leg touches the USB socket's metal case or the leg next to it (look with a light)"])

# ---------------------------------------------------------------- 6 power
doc.add_heading("6. Switch on for the first time", 1)
steps(["Button off: it sticks out. (Pressed in, it stays in: that's on.) Heltec lead unplugged, pods unplugged.",
       "Put the 18650 in: the end with the bump (+) to the holder's + mark, the flat end against the spring.",
       "Button on. Meter on DC volts, black probe on the bare ground wire, red on the 470 uF's + leg: 3.7 to 4.2 V. "
       "A minus sign means the battery wires are swapped: button off and fix them.",
       "Red probe on the Teensy's 3V (the 10 uF's + leg): 3.3 V. That is the Teensy's own supply: it shows the "
       "Teensy is running.",
       "Button off. On the back of the Heltec, by the USB-C, are two identical tiny sockets. Use the one marked BAT, "
       "not the solar one. Check the lead's red wire lines up with the + printed beside it, then push the plug "
       "straight in. Button on.",
       "Button off. Plug in the four pods, then button on.",
       "Red probe on the bare wire at Teensy 14, then 15, 16 and 17: each reads about 1.65 V, half of 3.3. That is "
       "a mic at rest."])
warn("If anything gets warm, smokes or smells, switch off at once and check that part's wires. While the battery is "
     "in, never let a probe or screwdriver touch the 470 uF's two legs at the same time.")
tip("To charge the battery: button ON, then plug the USB-C into the Heltec (with the button off, the battery isn't "
    "connected). The Teensy's Micro-USB does not charge anything.")
tip("The Teensy takes its power from the battery through its own regulator, and that needs a little more than "
    "3.3 V to work with. Below about 3.6 V on the battery (roughly its last quarter) the readings can go wrong: "
    "charge it.", label="Low battery: ")

# ---------------------------------------------------------------- 7 test
# ---------------------------------------------------------------- 7 test
doc.add_heading("7. Test it", 1)
para("Each board has its own program and its own USB socket. Ask Claude to load them and to open the serial monitor "
     "(a text window on the Mac where you type commands to a board): firmware/SnaprEars on the Teensy through its "
     "Micro-USB, firmware/SnaprTargetRadio on the Heltec through its USB-C. The box must be switched on for the "
     "Teensy's cable to work.")
doc.add_heading("The Teensy first", 2)
table([["Type", "You should see"],
       ["show", "\"SNAPR ears 0.3.0\", about 100,000 samples a second, the card, and four rest levels near 1.65 V. "
                "\"tilt sensor: found\". \"Heltec: talking\" and \"settings from the Heltec\" with your frame size. "
                "The GPS pulse says NOT arriving indoors: the GPS only sends it once it sees the sky"],
       ["test 2 3", "\"a made-up bullet through (2.00, 3.00) in came out at (2.000, 3.000) in ... a hit\", then a "
                    "HIT line. The Teensy has made up the mics' sound for a bullet there and worked it out like a "
                    "real one. With the bench box on, the same hit shows up in Range Book"],
       ["live", "each mic's level and how far it swings, and the lean, twice a second. In a quiet room the swing is "
                "small. Tip the tilt sensor: the lean moves. Type live again to stop"],
       ["(clap hard 6 in from mic 1, then 2, 3 and 4)", "\"event\", \"4 of 4 mics have a bang\", then a line for "
        "each mic. The mic you clapped at says +0.0 (it heard it first); the others are later, by up to about "
        "3,000. A clap is often called a blast and ignored: that is right, it isn't a bullet"],
       ["(stay quiet for two minutes)", "nothing. The Heltec's radio sends every 30 seconds at first: an event that "
        "says \"the radio was sending during it\" means the radio still reaches the mics, and the filter needs "
        "another look"],
       ["rec", "a recording made right now without any sound, to look at the quiet"]],
      [1.9, 4.5])
para("With a card in, every recording is also saved on it (the /ears folder). Claude can turn any of them into a "
     "picture of the four mics' sound, with a gray band wherever the radio was sending (tools/ears/show.py).")
doc.add_heading("Then the Heltec", 2)
table([["Type", "You should see"],
       ["show", "\"firmware 1.0.0\", \"radio set up for a Heltec V4.3\", your settings, the battery, the GPS, and "
                "the Teensy: answering, with its version and its counts"],
       ["test 2 3", "the same made-up hit, asked for from this side: it goes to the Teensy, comes back as a hit and "
                    "out by radio to the bench box"],
       ["zero  (frame plumb and still)", "\"asked the Teensy to zero the tilt...\", then \"tilt zeroed: this is plumb\""],
       ["status", "\"status sent\": the bench box, if it is on, now shows this box"]],
      [1.9, 4.5])
doc.add_heading("Outdoors, with the GPS seeing the sky", 2)
steps(["Give the GPS a few minutes. The Heltec's show says it has a fix.",
       "The Teensy's show now says the GPS pulse is arriving, about 100,000 samples a second by it, and the time "
       "in UTC. From then on every hit carries its GPS time.",
       "In Range Book the target's status shows as it does for the first box. Set the tilt there the same way: "
       "frame plumb, then tipped back."])
table([["What happens", "Check"],
       ["Button light never comes on", "Battery the right way round; button wires on C and NO; light on + and −"],
       ["The Mac can't find the Teensy", "Box switched on? After the cut the Teensy only runs from the battery. Try "
        "another Micro-USB cable: some only charge"],
       ["Teensy 3V reads 0 V", "The 470 uF's + leg reads battery voltage? If so, the 5V hole's joint; if not, wire 2 "
        "and the inductor's two joints"],
       ["A rest level reads 0.00", "That pod's plug, its cable joints, the jack's lugs (T/R/S mixed up?), its 1 k"],
       ["A rest level reads 3.3", "That mic wire is touching the orange wire or the 10 uF's + leg"],
       ["\"tilt sensor: NOT FOUND\"", "Its four wires (job 5): SCL in 24, SDA in 25, VCC in the 3V hole by 12, GND on "
        "the ground wire. SCL and SDA swapped is the usual one"],
       ["Teensy says \"Heltec: NOTHING heard from it\"", "Job 4, wire 2: Heltec 3 to Teensy 0, and the ground (wire 5). "
        "Is the Heltec running its program?"],
       ["Heltec says the Teensy isn't answering", "Job 4, wire 1: Teensy 1 to Heltec 4. Is the Teensy running?"],
       ["GPS pulse not arriving outdoors, though the Heltec has a fix", "Job 4, wire 3: Heltec 41 to Teensy 2"],
       ["test 2 3 works on the Teensy but nothing reaches Range Book", "The Heltec's show: is the Teensy answering? "
        "Bench box on and paired with this box?"],
       ["Events all the time in a quiet room", "Mic gain at minimum (first guide, section 2)? A 2.2 nF leg touching "
        "its neighbor?"],
       ["Events marked \"the radio was sending\" with no sound", "The Heltec's radio is reaching the mics: tell "
        "Claude, with the lines it printed"],
       ["\"card: none\"", "Card pushed in until it clicks? Try a 32 GB A1 card"]],
      [2.6, 3.8])
doc.add_heading("Where this box stands", 2)
steps([("The programs are new. ", "The Teensy's (firmware/SnaprEars) records the mics, finds the crack, reads the "
        "tilt sensor, works out the hit and stamps it with GPS time. The Heltec's (firmware/SnaprTargetRadio) sends "
        "it by radio and keeps the settings. Both were written before the Teensy arrived. Their parts pass tests on "
        "the Mac with made-up sound; neither has run on a board, and no real shot has been through them."),
       ("Updates go in by cable for now. ", "Range Book can't yet update either of this box's boards over "
                                            "Bluetooth: each is loaded through its own USB cable."),
       ("A second shot inside the echoes of another ", "is recorded, but only flagged, not counted as its own shot."),
       ("Expect changes to this guide ", "after the first build.")],
      style="List Bullet")
doc.add_page_break()

# ---------------------------------------------------------------- 8 box
doc.add_heading("8. Put it in the box", 1)
picture(ROOT / "img" / "cad_teensy_box_open.png", 6.6)
para("The box hangs upright on the frame with the lid facing out, the mounting ears top and bottom, and everything "
     "that plugs in pointing down (out of the rain). \"Top wall\" and \"bottom wall\" below are as it hangs.")
steps([("Heat-set inserts ", "(brass threads for the lid screws), before anything else is in the box: iron at about "
        "220 °C. Set an insert on a corner hole, rest the iron's tip in it and let it sink in straight under its "
        "own weight, with no force, until it's flush with the top. Let it cool a minute. Do all four."),
       ("Button: ", "through the hole in the top wall from outside, nut inside. Wire it now, while there is room "
                    "round it (job 3)."),
       ("Flat Bluetooth antenna: ", "stick it on the inside of the right wall, standing up and down, its bottom end "
        "16 mm up from the outside bottom of the box and about 20 mm from the back. Leave its wire free for now."),
       ("Jacks: ", "from the inside, wires already on, into the four holes in the bottom wall, nut on the outside. "
        "Jack 1 goes by the raised 1, and so on: 1 and 2 are the row nearer the lid, 1 and 3 on the left. The wall "
        "is thin here on purpose, so the nut gets more thread: tighten by hand plus a little, no more."),
       ("Teensy: ", "into its holder, USB end down toward the bottom wall, chips toward the lid (pictures below). "
        "Turn both latches aside. The long edge with 5V on it goes in first: tip the board 20 to 30 degrees and "
        "slide that edge under both hooks. Lower the other edge onto the ledges. Turn both latches a quarter turn "
        "over the edge and snug their M2 x 8 screws: not tight, it's plastic."),
       ("18650 holder: ", "double-sided tape or hot glue on the back wall, left side, about 10 mm from the left "
                          "wall, halfway between top and bottom. Keep the cell out."),
       ("Inductor: ", "on the back wall between the Teensy's latches and the Heltec's posts, under its heat shrink, "
                      "with tape or a dab of glue."),
       ("Heltec and LoRa antenna socket together: ", "click the pigtail's tiny plug onto the Heltec's LoRa socket "
        "first (it's underneath once the board is in). From inside, push the pigtail's gold threaded socket out "
        "through the hole in the right wall: toothed washer inside, flat washer and nut outside, snugged with an "
        "8 mm (5/16 in) wrench. Then the Heltec on its four posts, the side with the CE and FCC marks toward the "
        "lid, USB-C end down, with four M2 x 6 screws."),
       ("Plug in the flat antenna: ", "click its tiny plug onto the small gold socket in the middle of the Heltec, "
                                      "by the CE and FCC marks. Press straight down until it clicks."),
       ("Tilt sensor: ", "slide the GY-521 into the slot on the left wall from the lid side, its row of holes "
                         "toward the lid. A dab of hot glue stops it rattling. Lead its four wires round the top "
                         "end of the battery holder to the Teensy, so the cell can still come out, and keep them "
                         "away from Teensy holes 14 to 17."),
       ("GPS module: ", "slide it into the clip under the top wall from the lid side, tan patch flat against the "
        "wall so it faces the sky. Its cable has to reach the Heltec: see the first target box guide, section 8, "
        "for lengthening it and for which kind of cable to buy."),
       ("Check, ", "section 5 again, now that everything has been moved about. Then the cell goes in."),
       ("Antenna: ", "screw it onto the socket on the right wall, finger tight. Fold its hinge so it stands straight "
                     "down along the box's side (or straight up): never pointing sideways."),
       "A small dab of hot glue over each of the two tiny antenna plugs where they click onto the Heltec, so they "
       "can't pop off.",
       "Gasket on the rim, lid on, four M3 x 10 screws. Snug, not tight: the gasket only needs a light squeeze.",
       "The two TPU covers into the USB openings whenever nothing is plugged in: the larger one is the Teensy's. "
       "Push until the little tabs click into the notches."])
sub("How the Teensy goes into its holder", new_page=True)
picture(ROOT / "img" / "cad_teensy_box_holder.png", 6.2)
para("To take it out, do the same backward. It can't lift straight out, so don't pull. The memory card slides out "
     "over the end stop without taking the Teensy out.")
warn("the holder covers some of the Teensy's holes: 19 to 22 and 35 to 40 on the 5V side, 4 to 7, 10 to 12 and 28 "
     "to 30 on the other. This guide uses none of them (hole " + RADIO_HOLE + " and the 3V hole by 12 sit right "
     "beside covered ones). If you ever add a wire, stay off those.", label="Holes under the holder: ")
tip("Hot glue softens in a hot box in the sun. Use plenty, or a strip of double-sided foam tape, so nothing comes "
    "loose in summer.")
tip("Put the target box where it can't be hit, and not behind steel (steel blocks the radio). Plug the pods in with "
    "the button off. How the box goes on the frame: SNAPR Target Frame Guide.")

doc.add_heading("Why it's done this way", 1).paragraph_format.page_break_before = True
para("You don't need any of this to build it. It's here for the curious.")
steps([("Why a Teensy: ", "the first box only knew the first instant a mic's signal crossed a set level. At the "
        "range on Dec 27, 2026, sound running through the frame got to the mics ahead of the bullet's crack and set "
        "them off early. The Teensy records each mic's whole sound, 100,000 readings a second, so the crack can be "
        "picked out by its shape."),
       ("Why the power filter: ", "when the Heltec's transmitter switches on it pulls a burst of current from the "
        "battery. On the first box that set off two of the mics on every send (measured Dec 29). The inductor and "
        "the two capacitors keep that jolt out of the Teensy and the mics, the same cure that worked on BLIPR. "
        "Whether it cures it here too is not yet proven."),
       ("Why the inductor is in the Teensy's wire only: ", "the Heltec's own lead comes off the button before it, so "
        "the transmitter's current doesn't have to pass through the inductor."),
       ("Why there is no 5 V board: ", "nothing in the box needs 5 V. The Teensy makes its own 3.3 V from the "
        "battery, and on BLIPR a 5 V step-up board was the worst source of noise."),
       ("Why the mics run from the Teensy's 3V: ", "the Teensy's pins must never see more than 3.3 V. Powered from "
        "its own 3.3 V, a mic can't put out more than that."),
       ("Why the 1 k and the 2.2 nF on each mic wire: ", "together they keep radio pickup on the wire out of the "
        "Teensy's pin, and the resistor protects the pin. They slow every mic by the same two millionths of a "
        "second, so the differences between mics, which are what count, don't change."),
       ("Why the VIN-VUSB cut: ", "without it, plugging in the Teensy's USB would connect the Mac's 5 V to the "
                                  "battery."),
       ("Why Teensy 1 goes to Heltec 4, and so on: ", "Heltec 4, 3 and 6 are the holes the first box used for its "
        "mics, and they are free in this one. Heltec 45 is left empty because a signal held high there at power-on "
        "can stop the Heltec starting."),
       ("Why the tilt sensor is on the Teensy: ", "the Teensy works out the hit, and for that it needs the frame's "
        "lean at the instant of the shot. With the sensor on the same board, nothing has to cross a wire and be "
        "matched up afterward."),
       ("Why the GPS's pulse goes to the Teensy: ", "the Teensy times the mics, so it times the GPS's once-a-second "
        "pulse with the same clock. A shot's time is then that pulse plus a count of the Teensy's own readings, with "
        "no second clock to match up. The GPS module stays on the Heltec, which reads its text to know which second "
        "it is and tells the Teensy."),
       ("Why the radio-sending wire: ", "when the Heltec's transmitter switches on, it can put a blip on the mics "
        "(it did on the first box). With this wire the Teensy knows exactly when the radio is sending, marks it in "
        "every recording, and can tell such a blip from a shot."),
       ("Why the jack wall is thin: ", "on the first box the jacks' nuts had too little thread to hold on a 2.5 mm "
                                       "wall. Here it is 1.2 mm at the jacks.")],
      style="List Bullet")
add_basics(doc, para, steps, tip, warn, table, battery="18650", board=False)
add_glossary(doc, table, ["Teensy 4.1", "Pad", "Pin / leg", "Trace", "Solder bridge",
                          "Continuity (beep) mode", "GND", "3V", "VIN", "BAT+", "VCC", "Resistor", "1 k",
                          "Electrolytic capacitor", "2.2 nF (222)", "1 uF (105)", "Inductor (22 uH)",
                          "Jack (T / R / S)", "Shield", "18650", "Protected cell", "Latching button",
                          "C / NO / NC", "u.FL", "SMA", "Pigtail", "LoRa", "GPS", "GPS pulse", "Tilt sensor (GY-521)",
                          "SDA / SCL", "microSD card", "Micro-USB", "Heat shrink", "Heat-set insert", "Flush cutters",
                          "Solid hookup wire", "Header pins", "Gain", "Serial monitor", "TPU / PETG / PLA / ASA"])

for p_ in doc.paragraphs:                      # the word list follows straight on: a short page before it otherwise
    if p_.text == "Words used in this guide":
        p_.paragraph_format.page_break_before = False
fix_page_breaks(doc)
doc.save(OUT)
print(OUT)
