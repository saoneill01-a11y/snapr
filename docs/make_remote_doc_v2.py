"""Builds docs/Build Guides/SNAPR Target Box Build Guide.docx: the target unit ("remote", 4 mics) in the v2 style (Dec 10), like
the NO-SNITCH guide: per job a "what connects to what" picture, a numbered wire table, and large board pictures
(top, and the underside drawn mirrored). Same wiring and words as make_remote_doc.py, which still builds the
original guide. Pictures: remote_pictures_v2.py.
Needs: pip install python-docx pillow.  Run from docs/: python make_remote_doc_v2.py"""
from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from guide_basics import add_basics, add_glossary, fix_page_breaks
from remote_pictures_v2 import all_pictures, RED, ORANGE, BLACK, BLUE, GREEN, YELLOW, PURPLE

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "Build Guides" / "SNAPR Target Box Build Guide.docx"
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


def board_picture(path):
    """Board pictures are cropped to what they show, so place them all at one scale (300 px per inch)."""
    from PIL import Image
    w = Image.open(path).size[0]
    picture(path, min(6.9, w / 250))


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
para("Build guide: the target box (4 mics)", bold=True, size=16, align=WD_ALIGN_PARAGRAPH.CENTER, space=14)
picture(pics["overview"], 6.6)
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
checkbox_list(["Heltec WiFi LoRa 32 V4 with GPS (GPS module and the short battery lead it comes with; its flat "
               "antenna is for Bluetooth; the coiled one isn't used). "
               "Leave its loose pin strips in the bag: wires solder straight into its holes",
               "1 915 MHz antenna (7.7 in, black, with a fold-over hinge and an SMA plug) and 1 of its 6 in "
               "pigtails (tiny gold u.FL plug on one end, gold threaded SMA socket with a nut and washers on the other)",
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
               "Multimeter (volts and continuity beep)", "8 mm (5/16 in) wrench for the antenna socket's nut", "Small flat screwdriver (trim pots), small Phillips "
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
tip("Not built electronics before? Read \"New to electronics?\" near the back of this guide first. The last pages explain the words used.")
doc.add_page_break()

# ---------------------------------------------------------------- 2 pods
doc.add_heading("2. Make the four mic pods", 1)
para("Each pod is a mic board with an aux cable soldered straight on. The plug on the other end goes into the box.")
picture(pics["pods"], 6.2)
sub("First, set each mic's gain with the meter")
para("Do this before the boards go in their fittings, while you can reach both sides. The gain screw has no stop, so you "
     "can't feel where minimum is: the meter shows it. High gain makes the box trigger on sounds around the house.")
picture(ROOT / "img" / "mic_gain.png", 6.2)
steps(["No power on the mic: not plugged into the box. Meter on ohms, 200k.",
       "One probe on the OUT pad, the other on the end of the small black part marked 223 that is nearest the GND and "
       "VCC letters.",
       "Turn the gain screw slowly with a small screwdriver, lightly. Stop at the LOWEST reading: 0.1 on the 200k "
       "setting, or anything under 1. That is minimum gain. The meter showing nothing means the gain is very high: "
       "keep turning. Just past the lowest point the reading jumps up again: go back a little.",
       "Do the same on all four, so they match. A small dab of nail polish on the screw's edge keeps it there; keep it "
       "off the mic.",
       ])
sub("Then solder the cables")
steps([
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
para("Seven small jobs, one at a time. Every job is laid out the same way: a picture of what connects to what, a "
     "table of the wires, then large pictures of the board showing where each one goes. A wire has the same number "
     "in all of them.")
doc.add_heading("First: cut the board", 2)
steps(["Count 17 x 17 holes on the perfboard. Score along the row of holes just outside them on all four sides "
       "with a knife and ruler, snap it over a table edge, and sand the edges down to 44 x 44 mm.",
       "Drill a 2 mm hole 3 mm in from each corner (the holes end up 38 x 38 mm apart: the box's four posts). Hold "
       "the board on the posts before you solder anything, to check.",
       "Keep the holes inside the gray circles (round each corner hole) free: the posts sit under them.",
       "Lay the socket and the four pots in their places (pictures in jobs 3 and 4) before you solder anything, to "
       "check they fit."])
tip("These pictures are drawn for a crack that pushes the mic signal UP, the most likely way. " +
    "Same wiring either way. The box starts set for UP. If the crack turns out to go DOWN, you change one setting (CRACK DOWN) and set the four levels a little BELOW rest instead of above. No rewiring.", label="UP or DOWN: ")
doc.add_heading("How to read the pictures", 2).paragraph_format.page_break_before = True
table([["Wire color", "Means"], ["Red", "BAT+: battery power, after the button"], ["Orange", "3V3: from the Heltec"],
       ["Black", "GND (ground)"], ["Purple", "Mic signals (jack tips)"], ["Green", "Pot middle legs (trigger levels)"],
       ["Blue, yellow", "Signals to the Heltec"]], [1.8, 4.6])
steps([("What connects to what: ", "boxes are parts, lines are wires. Each wire has a number. The table and the "
                                   "board pictures use the same numbers."),
       ("On top: ", "the board from the side the parts go on. The holes are numbered across from the left and down "
                    "from the top. Wires here are insulated: push the bare end through its hole and solder it "
                    "underneath."),
       ("Underneath: ", "the copper side, drawn the way you see it when you flip the board over left to right, so "
                        "hole 1 is on the right. Links here are bare wire (solid wire with the insulation stripped "
                        "off), laid flat from hole to hole and soldered at each end and each corner. Keep each one "
                        "clear of the pads it passes. Two holes side by side can also be joined with a blob of solder."),
       ("Rails ", "are long bare wires on top, soldered every few holes. Anything that goes \"to the GND rail\" is "
                  "soldered to that wire anywhere along it."),
       ("The hole beside a pin: ", "a wire can't share a hole with a socket pin. So the wire goes in the empty hole "
                                  "next to the pin, and a short link underneath joins the two."),
       ("Heltec pins ", "go by the names printed on the board. Push each wire's bare end into its hole from the "
                        "front and solder it on the back. Leave the wires to the Heltec about 10 cm long: in the "
                        "box it sits just right of the board.")],
      style="List Bullet")

T, U, B = "top", "under", "top + link under"
JOBS = [
    dict(title="Job 1: Rails and power",
         add="You add: the three bare rails, then power from the battery, the button and the Heltec.",
         rows=[(1, "Battery holder red (+)", "Button tab C", RED, ""), (2, "Button tab NO", "BAT+ rail", RED, ""),
               (3, "Button tab + (the light)", "BAT+ rail", RED, ""), (4, "Button tab − (the light)", "GND rail", BLACK, ""),
               (5, "Battery holder black (−)", "GND rail", BLACK, ""),
               (6, "Heltec battery lead, red", "BAT+ rail, right end", RED, ""),
               (7, "Heltec 3V3 (the first one)", "3V3 rail, top right corner", ORANGE, ""),
               (8, "Heltec GND", "GND rail, right end", BLACK, ""), (9, "Heltec battery lead, black", "GND rail", BLACK, "")],
         steps=[("Battery out ", "of its holder while you solder."),
                ("The three rails: ", "bare wire along the rows shown, soldered every few holes. Do them first, while "
                                      "the board is empty."),
                ("The button: ", "take its nut off, push it through the hole in the box's top wall from outside, and "
                                 "tighten the nut inside. Slide heat shrink onto each wire, then solder wires 1 to 4. "
                                 "Go by the letters printed beside the tabs (C, NO, +, −). An NC tab, if there is "
                                 "one, stays empty."),
                ("Battery holder: ", "its black lead to the GND rail (wire 5)."),
                ("Heltec: ", "wires 6 to 9. The battery lead is the short one with a tiny white plug: keep the plug "
                             "end, strip 5 mm off the other end's two wires and solder them to the rails. Leave it "
                             "unplugged until section 5.")],
         check=["BAT+ rail to GND rail: no beep", "3V3 rail to GND rail: no beep", "BAT+ rail to 3V3 rail: no beep",
                "Battery holder's red lead to the BAT+ rail: no beep with the button out, beeps with it in"]),
    dict(title="Job 2: The four jacks",
         add="You add: one black wire and one orange wire that feed all four jacks.",
         rows=[(1, "The four S (sleeve) lugs", "one wire, lug to lug, then to the GND rail", BLACK, ""),
               (2, "The four R (ring) lugs", "one wire, lug to lug, then to the bottom end of the 3V3 rail's left leg",
                ORANGE, "")],
         steps=[("Find the lugs: ", "each jack has three solder lugs: tip (T) (2), ring (R) (3) and sleeve (S) (1). Which is "
                                    "which depends on the jack. Push a spare aux cable's plug into the jack, meter on "
                                    "beep, one probe on the plug's tip, and touch each lug: the one that beeps is T. "
                                    "Same for the ring (middle band) and the sleeve."),
                ("Fit the jacks ", "in the box's bottom wall now, by the raised numbers 1 to 4 (section 8, step 2), "
                                   "and wire them there. In the box they sit in a 2 x 2 square right under the "
                                   "board, so cut the wire to fit."),
                ("Wire 1 (black): ", "lug to lug along all four S lugs, then up to the GND rail. Strip a little "
                                     "insulation where it passes each lug and solder it there."),
                ("Wire 2 (orange): ", "the same along the four R lugs, then up to the bottom end of the 3V3 rail's "
                                      "left leg."),
                ("T lugs ", "stay empty until job 5. Any extra lugs stay empty.")],
         check=["Every jack's S lug to the GND rail: beeps", "Every jack's R lug to the 3V3 rail: beeps",
                "3V3 rail to GND rail: still no beep"]),
    dict(title="Job 3: The chip socket",
         add="You add: the chip's socket, its power (pin 3), its ground (pin 12) and a small capacitor between them.",
         rows=[(1, "GND spine", "bare wire from row 5 down to the GND rail, between the socket's two rows of pins", BLACK, U),
               (2, "Socket pin 12", "the GND spine beside it", BLACK, U),
               (3, "100 nF capacitor", "socket pin 3 to socket pin 12", None, U),
               (4, "Socket pin 3", "the empty hole beside it", RED, U),
               (5, "That hole", "BAT+ rail", RED, T)],
         steps=[("Socket in, ", "notch toward the BAT+ rail: pin 1 in hole 8, row 7. Its two rows of pins go down "
                                "holes 8 and 11, rows 7 to 13. Solder all 14 pins underneath. The chip itself stays "
                                "out until section 5."),
                ("Flip the board (see the underneath picture). Wire 1, the GND spine: ", "a bare wire from row 5 down to the GND "
                 "rail, between the socket's two rows of pins. Lay it flat and keep it off the pin pads."),
                ("Wire 2: ", "a short link from pin 12 to the spine beside it."),
                ("Part 3, the capacitor: ", "lay it across pins 3 and 12 (they face each other), bend each leg onto "
                                            "its pin, solder and trim. It has no + or −. Its bare legs must not "
                                            "touch any other pin; touching the spine is fine."),
                ("Wire 4: ", "a short link from pin 3 to the empty hole beside it."),
                ("Flip back. Wire 5 (red): ", "from that hole up to the BAT+ rail.")],
         check=["Socket pin 3 to the BAT+ rail: beeps", "Socket pin 12 to the GND rail: beeps",
                "Neighboring socket pins: no beep (a bare link touching two pads does this)"]),
    dict(title="Job 4: The four trigger-level pots",
         add="You add: the four pots that set the trigger levels. Every wire in this job is underneath.",
         rows=[(1, "P1 top leg", "up 5 holes, then across to the top of the GND spine", BLACK, U),
               (2, "P4 top leg", "socket pin 12", BLACK, U), (3, "P2 bottom leg", "GND rail", BLACK, U),
               (4, "P3 bottom leg", "GND rail", BLACK, U),
               (5, "P1 bottom + P2 top legs", "joined, then to the 3V3 rail", ORANGE, U),
               (6, "P4 bottom + P3 top legs", "joined, then to the 3V3 rail", ORANGE, U),
               (7, "P1 middle leg", "socket pin 5", GREEN, U), (8, "P2 middle leg", "socket pin 7", GREEN, U),
               (9, "P3 middle leg", "socket pin 9", GREEN, U), (10, "P4 middle leg", "socket pin 11", GREEN, U)],
         steps=[("Pots in: ", "legs in a column, brass screw toward the top. P1 in hole 5, rows 10 to 12. P2 in "
                              "hole 5, rows 14 to 16. P4 in hole 14, rows 9 to 11. P3 in hole 14, rows 13 to 15. "
                              "Number them with a marker: pot 1 sets mic 1's level, and so on."),
                ("Flip the board (see the underneath picture). ", "All ten links are bare wire underneath, straight from leg to leg "
                                                 "and pin."),
                ("Black, 1 to 4: ", "the pots' ground ends. 1 goes up 5 holes, then across to the top of the GND "
                                    "spine. 2 goes to socket pin 12. 3 and 4 go down to the GND rail."),
                ("Orange, 5 and 6: ", "join the two legs that face each other (P1 bottom and P2 top; P4 bottom and "
                                      "P3 top), then go out to the 3V3 rail."),
                ("Green, 7 to 10: ", "each middle leg to its pin: P1 to pin 5, P2 to pin 7, P3 to pin 9, P4 to pin "
                                     "11. Links 8 and 9 go round a corner, as drawn.")],
         check=["Pot 1, 2, 3, 4 middle legs to socket pins 5, 7, 9, 11: beep",
                "P1 top, P2 bottom, P3 bottom and P4 top legs to the GND rail: beep",
                "P1 bottom, P2 top, P3 top and P4 bottom legs to the 3V3 rail: beep"]),
    dict(title="Job 5: The four mic wires",
         add="You add: the four mic signal wires, from each jack's tip lug to the chip.",
         rows=[(1, "Jack 1 T", "the hole beside socket pin 4", PURPLE, B), (2, "Jack 2 T", "the hole beside socket pin 6", PURPLE, B),
               (3, "Jack 3 T", "the hole beside socket pin 8", PURPLE, B), (4, "Jack 4 T", "the hole beside socket pin 10", PURPLE, B)],
         steps=[("Flip the board (see the underneath picture). Links 1 to 4: ", "join socket pins 4, 6, 8 and 10 each to the empty "
                                                               "hole beside it."),
                ("Flip back. Wires 1 to 4 (purple): ", "from each jack's T lug into the hole beside its pin: jack 1 "
                                                       "to pin 4, jack 2 to pin 6, jack 3 to pin 8, jack 4 to pin 10."),
                ("Keep these wires away ", "from the Heltec's antenna and the LoRa chip where you can.")],
         check=["Jack 1, 2, 3, 4 T lugs to socket pins 4, 6, 8, 10: beep (touch the solder joints)",
                "No T lug beeps to the GND rail or the 3V3 rail"]),
    dict(title="Job 6: Outputs to the Heltec",
         add="You add: the chip's four outputs, one per mic, to the Heltec.",
         rows=[(1, "The hole beside socket pin 2 (mic 1)", "Heltec 6", BLUE, B),
               (2, "The hole beside socket pin 1 (mic 2)", "Heltec 45", YELLOW, B),
               (3, "The hole beside socket pin 14 (mic 3)", "Heltec 3", BLUE, B),
               (4, "The hole beside socket pin 13 (mic 4)", "Heltec 4", YELLOW, B)],
         steps=[("Flip the board (see the underneath picture). Links 1 to 4: ", "join socket pins 2, 1, 14 and 13 each to the empty "
                                                               "hole beside it."),
                ("Flip back. Wires 1 to 4: ", "from those holes to the Heltec's pins 6, 45, 3 and 4."),
                ("Finding the pins: ", "45 is near the top of the J3 row (antenna end); 3, 4 and 6 are down toward "
                                       "the USB end. Go by the printed numbers. Not pin 46: mic 1 goes on 6.")],
         check=["Socket pins 2, 1, 14, 13 to Heltec 6, 45, 3, 4: beep"]),
    dict(title="Job 7: The tilt sensor",
         add="The GY-521 board tells SNAPR which way the frame leans. It sits in a slot in the box later (section 8); "
             "wire it now so you can test it. Nothing in this job touches the perfboard.",
         rows=[(1, "GY-521 VCC", "Heltec 3V3 (the second 3V3 pin)", ORANGE, ""),
               (2, "GY-521 GND", "Heltec GND (the GND at the top of the other row, J2)", BLACK, ""),
               (3, "GY-521 SDA", "Heltec 17", BLUE, ""), (4, "GY-521 SCL", "Heltec 18", YELLOW, "")],
         steps=[("Wires: ", "four 15 cm wires, soldered straight into the GY-521's holes (don't fit its pin strip)."),
                ("Heltec 17 and 18 ", "are not in the two long rows: they're in the little square of four holes "
                                      "(15 to 18) at the antenna end. Check the printed numbers."),
                ("Leave the GY-521 loose ", "until section 8.")],
         check=["GY-521 SDA to Heltec 17 and SCL to Heltec 18: beep"]),
]
for j, job in enumerate(JOBS, 1):
    doc.add_heading(job["title"], 2).paragraph_format.page_break_before = True
    para(job["add"], space=8)
    sub("What connects to what")
    picture(pics[f"conn{j}"], 6.9)
    wire_table2(job["rows"])
    has_top, has_under = f"top{j}" in pics, f"under{j}" in pics
    sub("Do it in this order")
    steps(job["steps"])
    if has_top:
        sub(f"Job {j}: on top of the board", new_page=True)
        board_picture(pics[f"top{j}"])
    if has_under:
        sub(f"Job {j}: underneath (board flipped left to right)", new_page=True)
        board_picture(pics[f"under{j}"])
    sub(f"Check before {'the next job' if j < 7 else 'you go on'} (meter on beep)")
    checkbox_list(job["check"])

doc.add_heading("The finished board", 2).paragraph_format.page_break_before = True
para("Compare yours with these two pictures before you put power on.")
sub("On top")
board_picture(pics["all_top"])
sub("Underneath (board flipped left to right)", new_page=True)
board_picture(pics["all_under"])
doc.add_page_break()

# ---------------------------------------------------------------- 4 check
doc.add_heading("4. Check before you put power on", 1)
para("Battery out, chip out of its socket, Heltec lead unplugged, no pods plugged in.")
checkbox_list(["LoRa antenna on: the pigtail's tiny plug clicked onto the Heltec's LoRa socket (on the side with the "
               "USB-C and the two buttons, at the far end from the USB-C; not the one in the middle of the side with "
               "the CE and FCC marks, that's Bluetooth), and the antenna screwed onto the pigtail's gold socket. "
               "Press the tiny plug straight down until it clicks. GPS module plugged in",
               "Meter on beep (touch the probes together first: it beeps). A short chirp that stops is OK; a steady "
               "beep means connected",
               "BAT+ rail to GND rail does NOT beep",
               "3V3 rail to GND rail does NOT beep",
               "BAT+ rail to 3V3 rail does NOT beep",
               "Every jack's S lug to the GND rail DOES beep",
               "Every jack's R lug to the 3V3 rail DOES beep",
               "Jack 1, 2, 3, 4 T lugs to socket pins 4, 6, 8, 10 DO beep (touch the solder joints)",
               "Neighboring socket pins do NOT beep to each other (a bare link touching two pads does this)",
               "Socket pin 3 to BAT+ and pin 12 to the GND RAIL DO beep. Don't skip this one: if the GND spine under the chip isn't "
               "joined to the rail, the pots barely move the levels and the mics fire all the time",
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
para("Each mic rests at about 1.67 V in a quiet room. Each pot sets a level above its own mic's resting point: 0.22 V "
     "above, so about 1.90 V. Set all four the same distance above rest, so all four mics fire the same way. Set the "
     "gains first (section 2).")
steps(["Quiet room, pods plugged in, button on. Meter on volts, black probe on the GND rail.",
       "Red probe on socket pin 12 (the chip's ground): it must read 0 V. If it reads anything else, stop: the GND spine "
       "isn't joined to the GND rail (job 3).",
       "Mic 1: red probe on socket pin 4, write down the reading. Red probe on pin 5 (or pot 1's middle leg), turn "
       "pot 1 until it reads 0.22 V more. For example: rest 1.68 V, set 1.90 V. Touch one pin only: a probe "
       "touching two pins at once can short them.",
       "Do the same for the other three (table below)."])
tip("One full turn of the pot moves the level about 0.13 V. Which way is up differs: P1 and P4 go up clockwise, P2 and P3 "
    "counterclockwise. If a full turn hardly changes the reading, check pin 12 again.")
tip("Don't set the levels much above 1.90 V to stop false triggers: the chip runs from the battery and could miss shots "
    "once the battery gets low. Check the gains instead.")
tip("set each one 0.22 V LESS than its rest reading instead (rest 1.68 V, set 1.46 V), on the same pins.",
    label="If the crack goes DOWN (crack down sent): ")
table([["Mic", "Rest: measure on", "Pot", "Set to rest + 0.22 V on"],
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
       ["crack up  (or crack down)", "which way the crack moves the mic signal; show prints it. UP to start"],
       ["(stay quiet for a minute)", "nothing, or a blip from one mic now and then"],
       ["(clap hard 6 in from mic 1, then 2, 3 and 4)", "\"event: mics 1234\", then each mic's time: the mic you clapped at shows 0.0 "
        "(it heard it first), the others up to about 3000. All four right means all four are wired right. A clap can "
        "show up as a hit; that's normal"]],
      [1.6, 4.8])
table([["What happens", "Check"],
       ["Light never comes on", "Battery the right way round; button wires on C and NO; light on + and −"],
       ["3V3 rail reads 0 V, or the Mac can't find the board", "Battery lead plugged into BAT (not solar), red to "
        "BAT+, black to GND; try another USB-C cable"],
       ["A pin reads 0 V at rest", "That pod's plug, its cable joints, the jack's lugs (T/R/S mixed up?)"],
       ["One mic never fires", "Its level too far above rest; its tip wire to the chip"],
       ["Mics fire all the time in a quiet room", "Pin 12 reads 0 V? Gain at minimum (section 2)? Level 0.22 V above rest?"],
       ["Turning a pot hardly moves its level", "The chip's ground: socket pin 12 to the GND rail must beep (job 3)"],
       ["\"tilt: NOT FOUND\"", "The GY-521's four wires (job 7): SDA to 17, SCL to 18"],
       ["Acts up when the battery is low", "Charge it: the chip needs the battery above about 3.4 V"]],
      [2.5, 3.9])
tip("The first shots at the range show it. Hits that land where the bullet went: it's UP, nothing to do. Hits all "
    "over the place, or most lines saying poor fit: first make sure nothing the bullet goes through touches the "
    "frame. On the first range day (Dec 27, 2026) that was the cause: a plastic sheet tied to the pipes carried sound "
    "to the mics, and UP or DOWN had nothing to do with it (Target Frame Guide, job 7). Only if the frame is bare "
    "and the hits are still scattered: send CRACK DOWN from the bench box (it sets the target too), then set all four "
    "levels 0.22 V BELOW rest (section 6). As of Dec 29, 2026 neither way has been proven on a real crack.",
    label="UP or DOWN: ")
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
       ("Antenna socket: ", "from inside, push the pigtail's gold threaded socket out through the small hole in "
        "the right wall (near the top, between where the Heltec's top end goes and the corner). Inside: the toothed "
        "washer goes on first, behind the wall. Outside: the flat washer, then the nut. Snug it with an 8 mm (5/16 "
        "in) wrench while you hold the socket still. A thin ring of silicone round it outside keeps the rain out."),
       ("Flat Bluetooth antenna: ", "stick it on the inside of the right wall before the Heltec goes in. Stand it up and "
        "down, its bottom end 15 mm up from the outside bottom of the box, about halfway between the back and the lid (picture "
        "below). Use its own sticky back if it has one, or a little hot glue. Leave its wire free for now."),
       "Heltec: first click the pigtail's tiny plug onto its LoRa socket (underneath when it's in the box, at the "
       "end away from the USB-C): you can't reach it once the board is screwed down. Then the Heltec on its four "
       "posts, the side with the CE and FCC marks and the battery and GPS plugs facing you (the lid), USB-C end "
       "down against the charging hole, with M2 x 6 screws (or a dab of hot glue if the holes don't line up).",
       ("Plug in the flat antenna: ", "click its tiny plug onto the small gold socket in the middle of the Heltec, by the "
        "CE and FCC marks (the side facing you). Press straight down until it clicks. Keep the other wires off the "
        "antenna."),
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
        "\"reverse-direction\" cable instead: its two plugs face opposite ways, like the one that came with it. "
        "A \"same-direction\" cable has to be twisted to plug in, and then pin 1 meets pin 8: power on the "
        "wrong pin. Check before you switch on: lay the Heltec and the GPS side by side, plugs facing each other, "
        "cable plugged in: every wire runs straight across, in the same slot counted from the same side at both "
        "ends, like the cable that came with it. If a color swaps sides, unplug it. Keep glue off "
        "the tan patch."),
       ("Antenna: ", "screw it onto the socket on the right wall, finger tight. Fold its hinge so it stands "
        "straight DOWN along the box's side (or straight up): never pointing sideways."),
       ("Coiled antenna: ", "leave it off. The 915 MHz antenna replaces it."),
       "A small dab of hot glue over each of the two tiny antenna plugs where they click onto the Heltec, so they can't "
       "pop off. It peels off later if you need them out.",
       "Gasket on the rim, lid on, four M3 x 10 screws. Snug, not tight: the gasket only needs a light squeeze.",
       "TPU plug into the USB-C hole whenever it's not charging: push until its two little tabs click into the "
       "notches. Pull the tab to take it out."])
picture(ROOT / "img" / "mock_target_bt.png", 5.2)
tip("The box bolts by its ears to a printed bracket that zip-ties to the frame's right-hand upright, just below "
    "the bottom T, so the tilt sensor leans exactly as the frame does. Zero it once with the frame plumb. Details: "
    "SNAPR Target Frame Guide.")
tip("Hot glue softens in a hot box in the sun. Use plenty, or a strip of double-sided foam tape under each "
    "antenna part, so nothing comes loose in summer.")
tip("Put the target box where it can't be hit: low, behind the frame, and not behind steel (steel blocks the radio). "
    "Both boxes' 915 MHz antennas stand straight up or down (the bench box's stands up), so they match. Plug the pods in with the "
    "button off.")
doc.add_heading("Why it's done this way", 1).paragraph_format.page_break_before = True
para("You don't need any of this to build it. It's here for the curious.")
steps([("Why mic 1 is on Heltec pin 6, not 46: ", "the Heltec uses 46 for its radio's power amplifier."),
       ("Why the antennas stand up or down: ", "two radio antennas hear each other best when they point the same "
        "way. The bench box lies flat and the target box hangs upright, so upright antennas are the one way both "
        "can match. The 915 MHz antennas also reach much further than the little coils: well past 1,000 yd."),
       ("Why there's a Bluetooth antenna: ", "it's only for loading new firmware from your phone. Bluetooth is off the "
        "rest of the time, so it can't bother the mics. It's on for 2 minutes after you switch the box on, or for 10 minutes when you ask for it in Range Book."),
       ("Why pin 45 is safe: ", "it is a start-up pin, but the chip's outputs can only pull it LOW, never high, so "
                                "they can't upset how the Heltec starts up."),
       ("Why pins 8 to 11 are not grounded: ", "all four of the chip's comparators are used on this board (unlike "
                                               "the bench board)."),
       ("Which end leg of a pot goes to 3V3 doesn't matter: ", "it only changes which way you turn the screw to "
                                                               "raise the level, and you set the levels with the meter."),
       ("Why the wires go in the hole beside a pin: ", "the socket's pin already fills its own hole.")],
      style="List Bullet")
doc.add_page_break()
add_basics(doc, para, steps, tip, warn, table, battery="18650")
add_glossary(doc, table, ["Perfboard", "Pad", "Pin / leg", "Rail", "Join", "Daisy-chain", "Solder bridge", "Flux",
                          "Continuity (beep) mode", "GND", "3V3", "BAT+", "VCC", "Polarity", "Comparator (LM339)",
                          "Socket (DIP14)", "Notch / pin 1", "Trim pot", "Middle leg", "10k", "Capacitor (104)",
                          "Jack (T / R / S)", "Shield", "18650", "Protected cell", "Latching button", "C / NO / NC",
                          "GPIO", "u.FL", "SMA", "Pigtail", "LoRa", "GPS", "Tilt sensor (GY-521)", "SDA / SCL", "Heat shrink",
                          "Heat-set insert", "Flush cutters", "Solid hookup wire", "Header pins", "Gain",
                          "Serial monitor", "TPU / PETG / PLA / ASA"])

fix_page_breaks(doc)
doc.save(OUT)
print(OUT)
