"""Builds docs/Build Guides/SNAPR Shooting Bench Box Guide.docx: the bench box guide in the cleaner v2 style (Dec 10), like the
target guide v2: per job a what-connects-to-what picture, a numbered wire table, large top and underneath pictures
and a meter check. Same wiring as make_bench_box_doc.py (which stays as it was).
Needs: pip install python-docx pillow.  Run from docs/: python make_bench_box_doc_v2.py"""
from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from guide_basics import add_basics, add_glossary, fix_page_breaks
from bench_box_pictures_v2 import all_pictures
from remote_pictures_v2 import RED, ORANGE, BLACK, BLUE, GREEN, YELLOW, PURPLE

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "Build Guides" / "SNAPR Shooting Bench Box Guide.docx"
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


def board_picture(path, max_h=8.6):
    """Board pictures are cropped to what they show, so size them to the page."""
    from PIL import Image
    w = Image.open(path).size[0]
    h = Image.open(path).size[1]
    picture(path, min(6.9, max_h * w / h))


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
para("Build guide: the shooting bench box", bold=True, size=16, align=WD_ALIGN_PARAGRAPH.CENTER, space=14)
picture(ROOT / "img" / "cad_bench_box.png", 4.4)
picture(pics["overview"], 6.0)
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
checkbox_list(["Heltec WiFi LoRa 32 V4 with its GPS module and GPS cable, the flat Wi-Fi/Bluetooth antenna, and "
               "the short battery lead it comes with (its coiled antenna isn't used). Leave its loose pin strips in "
               "the bag: wires solder straight into its holes",
               "1 915 MHz antenna (7.7 in, black, with a fold-over hinge and an SMA plug) and 1 of its 6 in "
               "pigtails (tiny gold u.FL plug on one end, gold threaded SMA socket with a nut and washers on the other)",
               "1 MAX4466 mic board (purple, from the 10-pack)",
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
               "Mic holder (print_bench_mic_holder.stl), PETG or PLA: a small print, standing up the way it loads, no supports",
               "4 M3 heat-set inserts, 4 M3 x 10 mm screws (lid), 8 M2 x 6 mm self-tapping screws (Heltec and perfboard)",
               "Double-sided tape and hot glue"])
tip("Files are in docs/cad/bench. Build and test the wiring on the bench first; it goes into the box in section 7.")
doc.add_heading("Tools", 2)
checkbox_list(["Soldering iron with a stand and a damp sponge, and solder; safety glasses",
               "Wire strippers and flush cutters", "Desoldering braid (copper wick, for fixing mistakes)",
               "Lighter or heat gun (for the heat shrink), hot glue gun",
               "Multimeter (volts and continuity beep)", "8 mm (5/16 in) wrench for the antenna socket's nut", "Small flat screwdriver (trim pot), small Phillips "
               "screwdriver (M2 and M3 screws)", "Drill with a 2 mm bit, a utility knife and a ruler (perfboard)",
               "A USB-C data cable (some cables only charge) and the Mac (for the program)"])
doc.add_page_break()

# ---------------------------------------------------------------- 2 wiring
doc.add_heading("2. Build it", 1)
para("Five small jobs, one at a time. Every job is laid out the same way: a picture of what connects to what, a "
     "table of the wires, then large pictures of the small board showing where each one goes. A wire has the same "
     "number in all of them.")
doc.add_heading("First: cut the board", 2)
steps(["Count 10 x 15 holes on the perfboard (10 across, 15 front to back). Score along the row of holes just "
       "outside them on all four sides with a knife and ruler, snap it over a table edge, and sand the edges down to "
       "25 x 38 mm.",
       "Drill a 2 mm hole 3 mm in from each corner (the holes end up about 19.5 x 32 mm apart: the box's four posts). "
       "Hold the board on the posts before you solder anything, to check.",
       "Keep the holes inside the gray circles (round each corner hole) free: the posts sit under them.",
       "Lay the socket and the pot in their places (pictures in jobs 1 and 2) before you solder anything, to check "
       "they fit."])
tip("Same wiring either way. The box starts set for UP. If the crack turns out to go DOWN, you change one setting (CRACK DOWN) and set the level a little BELOW rest instead of above. No rewiring.", label="UP or DOWN: ")
doc.add_heading("How to read the pictures", 2).paragraph_format.page_break_before = True
table([["Wire color", "Means"], ["Red", "BAT+: battery power, after the button"], ["Orange", "3V3: from the Heltec"],
       ["Black", "GND (ground)"], ["Purple", "The mic's signal"], ["Green", "Pot middle leg (trigger level)"],
       ["Blue", "Signal to the Heltec"]], [1.8, 4.6])
steps([("What connects to what: ", "boxes are parts, lines are wires. Each wire has a number. The table and the "
                                   "board pictures use the same numbers."),
       ("On top: ", "the board from the side the parts go on, the way it sits in the box: Heltec side on the left, "
                    "back of the box at the top. The holes are numbered across from the left and down from the "
                    "back. Wires here are insulated: push the bare end through its hole and solder it underneath."),
       ("Underneath: ", "the copper side, drawn the way you see it when you flip the board over left to right, so "
                        "hole 1 is on the right. Links here are bare wire (solid wire with the insulation stripped "
                        "off), laid flat from hole to hole and soldered at each end and each corner. Keep each one "
                        "clear of the pads it passes. Two holes side by side can also be joined with a blob of solder."),
       ("Rails ", "are three bare wires on top: BAT+ along row 2, 3V3 across all of row 4, GND along row 15. "
                  "Anything that goes \"to the GND rail\" goes in a hole of that row and is soldered to the rail "
                  "wire there."),
       ("The hole beside a pin: ", "a wire can't share a hole with a socket pin. So the wire goes in the empty hole "
                                  "next to the pin, and a short link underneath joins the two."),
       ("Heltec pins ", "go by the names printed on the board. Push each wire's bare end into its hole from the "
                        "front and solder it on the back.")],
      style="List Bullet")
tip("Leave the wires that run off the small board (to the mic, button, battery and Heltec) about 10 cm long, so "
    "each part can reach its place in the box. Trim them when it's all in.")

T, U, B = "top", "under", "top + link under"
JOBS = [
    dict(title="Job 1: Rails and the chip's socket",
         add="You add: the three bare rails, the socket, its power (pin 3), its ground (pins 6 to 12) and a small "
             "capacitor.",
         rows=[(1, "Socket pin 3", "the empty hole beside it (hole 4, row 8)", RED, U),
               (2, "That hole", "BAT+ rail (row 2)", RED, T),
               (3, "Socket pins 12, 11, 10, 9, 8", "one bare wire along all five, on to the GND rail", BLACK, U),
               (4, "Socket pins 6 and 7", "linked together, then pin 7 across to pin 8", BLACK, U),
               (5, "100 nF capacitor", "socket pin 3 to socket pin 12", None, U)],
         steps=[("Rails: ", "three bare wires on top. BAT+ along row 2 from hole 3 to hole 7; 3V3 across all of "
                           "row 4; GND along row 15 from hole 3 to hole 8. Solder each one underneath every few holes."),
                ("The socket: ", "pins in holes 5 and 8, rows 6 to 12, notch toward the back of the box (row 1). "
                                 "Check it against the picture, then solder its 14 pins. The chip stays out until "
                                 "section 4."),
                ("Wires 1 to 4: ", "as in the table. Only one of the chip's four parts is used; the others have their "
                                   "inputs (pins 6 to 11) tied to GND so they sit quiet. Wire 3 is meant to touch "
                                   "all five pins it passes."),
                ("Wire 5, the capacitor: ", "the orange dot, no + or −. On the copper side, lay it across pins 3 and "
                                            "12 (they face each other), bend each leg onto its pin, solder and trim. "
                                            "Don't let the bare legs touch any other pin.")],
         check=["BAT+ rail to GND rail: no beep", "3V3 rail to GND rail: no beep", "BAT+ rail to 3V3 rail: no beep",
                "Socket pins 6, 7, 8, 9, 10, 11 and 12 to the GND rail: all beep",
                "Socket pin 3 to the BAT+ rail: beep",
                "Socket pins 1, 2, 4, 5, 13 and 14 to the GND rail: no beep",
                "No solder bridges between neighboring socket pins (look with a light)"]),
    dict(title="Job 2: The trigger-level pot",
         add="You add: the pot that sets the trigger level. Every wire in this job is underneath.",
         rows=[(1, "Pot back leg", "3V3 rail (straight back, to row 4)", ORANGE, U),
               (2, "Pot middle leg", "Socket pin 5", GREEN, U),
               (3, "Pot front leg", "Socket pin 6 (grounded in job 1)", BLACK, U)],
         steps=[("The pot: ", "legs in hole 2, rows 9, 10 and 11, brass screw toward the back. Solder its legs."),
                ("Wires 1 to 3: ", "bare links underneath (the pot's body covers the holes next to its legs). Which "
                                   "end goes to 3V3 only changes which way you turn it; you set the level with the "
                                   "meter in section 5.")],
         check=["Pot back leg to the 3V3 rail: beep", "Pot middle leg to socket pin 5: beep",
                "Pot front leg to the GND rail: beep"]),
    dict(title="Job 3: The mic",
         add="You add: the mic board's three wires. The mic itself sits upright behind the hole in the front wall.",
         rows=[(1, "Socket pin 4", "the empty hole beside it (hole 4, row 9)", PURPLE, U),
               (2, "Mic OUT", "that hole", PURPLE, T),
               (3, "Mic GND", "GND rail (hole 7, row 15)", BLACK, T),
               (4, "Mic VCC", "3V3 rail, right end (hole 10, row 4)", ORANGE, T)],
         gain=True,
         steps=[("Gain screw first: ", "set it to minimum with the meter before you solder the wires (the picture after "
                                       "these steps shows where the probes go)."),
                ("Mic wires: ", "about 10 cm, soldered straight into the mic board's holes."),
                ("Wires 1 to 4: ", "as in the table. Wire 4 comes round the right side of the board to the end of "
                                   "the 3V3 rail.")],
         check=["Mic OUT to socket pin 4: beep", "Mic GND to the GND rail: beep", "Mic VCC to the 3V3 rail: beep",
                "Socket pin 4 to the GND rail: no beep"]),
    dict(title="Job 4: Power: the LiPo, the button and the Heltec",
         add="You add: the battery, the lit button and the Heltec's power. None of these parts sit on the small "
             "board; their wires come in from the left.",
         rows=[(1, "LiPo red (+)", "Button tab C", RED, ""),
               (2, "Button tab NO", "BAT+ rail (hole 5, row 2)", RED, ""),
               (3, "Button tab +  (the light)", "Button tab NO (a short link)", RED, ""),
               (4, "Button tab −  (the light)", "GND rail (hole 3, row 15)", BLACK, ""),
               (5, "LiPo black (−)", "GND rail (hole 5, row 15)", BLACK, ""),
               (6, "Heltec battery lead, red", "BAT+ rail (hole 7, row 2)", RED, ""),
               (7, "Heltec 3V3", "3V3 rail, left end (hole 1, row 4)", ORANGE, ""),
               (8, "Heltec GND", "GND rail (hole 8, row 15)", BLACK, ""),
               (9, "Heltec battery lead, black", "GND rail (hole 6, row 15)", BLACK, "")],
         steps=[("The button first: ", "take its nut off, push it through the hole in the box's left wall from "
                                       "outside, nut on inside. Then solder its wires. Button off (sticking out)."),
                ("Button tabs: ", "go by the letters printed beside the tabs (C, NO, +, −), not by where they sit in "
                                  "the picture. An NC tab, if there is one, stays empty. Heat shrink on each wire "
                                  "first. Wires 2, 3 and 4."),
                ("Heltec battery lead: ", "the short lead with the tiny white plug. Keep the plug end; strip 5 mm off "
                                          "the other end's two wires and solder them (wires 6 and 9). Plug it in "
                                          "last (section 4)."),
                ("Heltec 3V3 and GND: ", "wires 7 and 8, into the Heltec's holes marked 3V3 and GND."),
                ("Do the first three checks (end of this job), then the LiPo last: ", "wires 1 and 5. Cut its plug "
                 "off ONE wire at a time; tape the first cut end before you cut the second. Meter on DC volts, red "
                 "probe on red: 3.7 to 4.2 V, no minus sign. Heat shrink on, solder, shrink. Keep the iron off the "
                 "soft pouch.")],
         conn_w=6.0,
         check=["Before the LiPo: BAT+ rail to GND rail: no beep",
                "Before the LiPo: button tab NO to the BAT+ rail: beep",
                "Before the LiPo: Heltec 3V3 to the 3V3 rail: beep; Heltec GND to the GND rail: beep",
                "After the LiPo: no bare LiPo wire touching anything. Don't use the beep with the LiPo on; "
                "section 4 checks it with volts"]),
    dict(title="Job 5: The chip's output to the Heltec",
         add="You add: the one signal wire, from the chip's output (pin 2) to the Heltec.",
         rows=[(1, "Socket pin 2", "the empty hole beside it (hole 4, row 7)", BLUE, U),
               (2, "That hole", "Heltec 4", BLUE, T)],
         steps=[("Heltec pin 4 ", "is on the same row as GND and 3V3 (J3), down toward the USB end. Check the printed "
                                  "numbers."),
                ("That's all the wiring. ", "Compare the finished board with the two pictures after this job.")],
         check=["Socket pin 2 to Heltec 4: beep", "Socket pin 2 to the GND rail: no beep"]),
]
for j, job in enumerate(JOBS, 1):
    doc.add_heading(job["title"], 2).paragraph_format.page_break_before = True
    para(job["add"], space=8)
    sub("What connects to what")
    picture(pics[f"conn{j}"], job.get("conn_w", 6.9))
    wire_table2(job["rows"])
    has_under = f"under{j}" in pics
    sub("Do it in this order")
    steps(job["steps"])
    if job.get("gain"):
        sub("Set the mic's gain with the meter", new_page=True)
        para("The gain screw has no stop, so you can't feel where minimum is: the meter shows it. The shot is close and "
             "loud, so minimum is plenty, and high gain makes the box trigger on sounds around the house.")
        picture(ROOT / "img" / "mic_gain.png", 6.2)
        steps(["No power on the mic. If it's already wired in: button off, USB unplugged, and unplug the Heltec's battery "
               "lead. Meter on ohms, 200k.",
               "One probe on the OUT pad, the other on the end of the small black part marked 223 that is nearest the GND "
               "and VCC letters.",
               "Turn the gain screw slowly with a small screwdriver, lightly. Stop at the LOWEST reading: 0.1 on the 200k "
               "setting, or anything under 1. The meter showing nothing means the gain is very high: keep turning. Just "
               "past the lowest point the reading jumps up again: go back a little.",
               "A small dab of nail polish on the screw's edge keeps it there; keep it off the mic."])
    short = 9.4 - 0.27 * (len(job["check"]) + 2) - 0.4
    sub(f"Job {j}: on top of the board", new_page=True)
    board_picture(pics[f"top{j}"], 8.6 if has_under else short)
    if has_under:
        sub(f"Job {j}: underneath (board flipped left to right)", new_page=True)
        board_picture(pics[f"under{j}"], short)
    sub(f"Check before {'the next job' if j < 5 else 'you go on'} (meter on beep)")
    checkbox_list(job["check"])

doc.add_heading("The finished board", 2).paragraph_format.page_break_before = True
para("Compare yours with these two pictures before you put power on.")
sub("On top")
board_picture(pics["all_top"])
sub("Underneath (board flipped left to right)", new_page=True)
board_picture(pics["all_under"])
doc.add_page_break()

# ---------------------------------------------------------------- 3 check
doc.add_heading("3. Check before you put power on", 1)
para("Button off (light out), chip out of its socket, Heltec battery lead unplugged.")
checkbox_list(["LoRa antenna on: the pigtail's tiny plug clicked onto the Heltec's LoRa socket (on the side with the "
               "USB-C and the two buttons, at the far end from the USB-C), and the antenna screwed onto the "
               "pigtail's gold socket. Press the tiny plug straight down until it clicks (a LoRa board can damage "
               "itself sending without its antenna)",
               "GPS module plugged into the Heltec's GPS socket with its cable",
               "Flat antenna clicked onto the other small socket: in the middle of the side with the CE and FCC marks",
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
para("The mic's output rests at about 1.67 V in a quiet room. The pot sets a level 0.22 V above that, so about 1.90 V; "
     "a bang that crosses it fires the chip. Set the mic's gain first (job 3).")
steps(["Quiet room, button on. Meter on volts, black probe on the GND rail.",
       "Red probe on socket pin 12 (the chip's ground): it must read 0 V. If it reads anything else, stop and fix "
       "job 1's black wires: without a ground the pot hardly moves the level and the mic fires all the time.",
       "Red probe on the mic's OUT pad. Write down the reading (about 1.67 V).",
       "Red probe on socket pin 5 (or the pot's middle leg). Turn the pot until it reads 0.22 V MORE than your "
       "number (about 1.90 V). One full turn moves it about 0.13 V.",
       "If the crack goes DOWN (CRACK DOWN sent): 0.22 V LESS than your number instead (about 1.45 V), same pin 5."])
tip("Don't set the level much above 1.90 V to stop false triggers: the chip runs from the battery and could miss shots "
    "once the battery gets low. Check the gain instead.")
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
       "Clap hard about 6 inches from the mic: it prints \"shot 1: ...\" and the white LED blinks.",
       "Type TEST: it prints a made-up hit. Type HELP for the other commands."])
table([["Message", "Means"],
       ["warning: the bench mic's comparator is LOW at rest", "The level is too close to rest: turn the pot so pin 5 "
        "reads a little higher"],
       ["radio not working", "Antenna on? Check the Heltec is a V4"],
       ["no \"gs\" in the shot line", "No GPS time yet: give it a few minutes outdoors (it still works without)"]],
      [3.0, 3.4])
tip("Pairing: the bench box and target box both start as pair 1, which is all you need. If someone else at the "
    "range has a SNAPR too, give yours another number in Range Book (Set pair number) while theirs is switched off: it "
    "changes both boxes, and their Bluetooth names show the number. Put a sticker with it on both.")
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
       ("Antenna socket: ", "from inside, push the pigtail's gold threaded socket out through the small hole in "
        "the back wall (behind where the Heltec goes). Inside: the toothed washer goes on first, behind the wall. "
        "Outside: the flat washer, then the nut. Snug it with an 8 mm (5/16 in) wrench while you hold the socket still."),
       "Heltec: first click the pigtail's tiny plug onto its LoRa socket (underneath when it's in the box, at the "
       "end away from the USB-C): you can't reach it once the board is screwed down. Then the Heltec on its four "
       "posts, the side with the CE and FCC marks facing up, USB-C end in the front-wall slot, M2 x 6 screws.",
       "LiPo: double-sided tape, flat on the floor on the left, about 4 mm from the left wall so the button's nut "
       "clears it.",
       ("Mic holder: ", "try it dry first: its ring goes into the front-wall mic hole and its foot stands on the floor. "
        "Then put double-sided tape or a little glue on its flat face, off the ring, and push it home."),
       ("Mic board: ", "slide it down into the holder's two grooves, the mic toward the wall and the wires at the top, "
        "until it stops (picture below). One small dab of hot glue where the board meets the top of a groove keeps it there; it "
        "peels off if the board has to come out. Keep glue off the mic and the gain screw."),
       ("GPS module: ", "on the inside of the lid, over the Heltec, the tan square patch facing up toward the sky "
        "(through the lid). Stick it on with double-sided foam tape on the back of its green board. The cable it "
        "comes with is long enough here; leave a loop so the lid can lift off. Glue it by "
        "the edges or the back of its green board; keep glue off the tan patch."),
       ("Antenna: ", "screw it onto the socket on the back wall, finger tight, and fold its hinge so it stands "
        "straight up. Take it off for carrying."),
       ("Flat antenna: ", "plug it into the small socket in the middle of the Heltec's top (the side with the CE "
        "and FCC marks): it carries Bluetooth to your phone, and the board has no Bluetooth antenna of its own. "
        "Peel its sticky back and stick it flat on the inside of the front wall, left of the USB-C, above the "
        "battery, as high as it goes without the lid's rib touching it. It's a tight fit: 38 mm of wall for a 38 mm "
        "antenna."),
       ("Coiled antenna: ", "not used; the 915 MHz antenna replaces it."),
       "A small dab of hot glue over each tiny gold plug where it clicks onto the Heltec, so it can't pop "
       "off. It peels off later if you need it out.",
       "Tuck the wires in so nothing is pinched. Gasket on the rim, lid on, four M3 x 10 screws, snug.",
       "Feet: press the four TPU feet into the round pockets in the bottom corners. They hold by squeeze, no glue."])
sub("The mic holder")
picture(ROOT / "img" / "cad_bench_mic.png", 6.6)

# ---------------------------------------------------------------- 8 test with the target
doc.add_heading("8. Test it with the target box", 1)
steps(["Both boxes on, a few meters apart, bench box on USB to the Mac with the serial monitor open.",
       "Within 30 seconds the bench box prints \"target status: battery ... signal ... dBm\". That means the radio "
       "link works and the two are paired.",
       "Try it at a distance: carry the target box away. The status keeps arriving every 30 s for the first 5 minutes (then every 2 minutes; switch the target box off and on to start again); the signal number "
       "drops (-110 dBm or so is the edge).",
       "Range Book: SNAPR isn't in Range Book yet, so skip this step for now. (When it is: Tools → SNAPR, connect "
       "to \"RB SNAPR 1\"; it shows both boxes' battery, GPS and radio.)"])
para("Real hits need a supersonic bullet through the frame, so the first true test is at the range.")

# ---------------------------------------------------------------- 9 at the range
doc.add_heading("9. At the range", 1)
steps([("Where: ", "on the bench beside BLIPR, about the same spot every time, the USB-C and mic end toward you "
                  "so the lid reads the right way up; the antenna at the back, standing straight up. The mic "
                  "hears the shot fine through the box."),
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
       ["No \"target status\"", "Both antennas on and standing up (or down), not sideways; both boxes on the same "
        "pair number; target box switched on"],
       ["Never hears the shot", "Level too far from rest: set pin 5 to 0.10 V above rest; mic OUT to pin 4"],
       ["Fires all the time", "Pin 12 reads 0 V? Gain at minimum (job 3)? Pin 5 at 0.22 V above rest? Pins 6 to 11 "
        "grounded?"],
       ["Acts up when the battery is low", "Charge it: the chip needs the battery above about 3.4 V"]],
      [2.5, 3.9])

doc.add_page_break()
add_basics(doc, para, steps, tip, warn, table, battery="lipo")
add_glossary(doc, table, ["Perfboard", "Pad", "Pin / leg", "Rail", "Join", "Solder bridge", "Flux",
                          "Continuity (beep) mode", "GND", "3V3", "BAT+", "Polarity", "Comparator (LM339)",
                          "Socket (DIP14)", "Notch / pin 1", "Trim pot", "Middle leg", "10k", "Capacitor (104)",
                          "LiPo", "Latching button", "C / NO / NC", "u.FL", "SMA", "Pigtail", "LoRa", "GPS", "Heat shrink",
                          "Heat-set insert", "Flush cutters", "Solid hookup wire", "Header pins", "Gain",
                          "Serial monitor", "Port", "PRG / RST", "dBm", "TPU / PETG / PLA / ASA"])
fix_page_breaks(doc)
doc.save(OUT)
print(OUT)
