"""Builds docs/SNAPR Target Frame Guide.docx: the 24 x 36 in PVC frame with the printed mic fittings (Dec 9, 2026),
NOT-ASS style like the other guides. Sizes from the CAD (docs/cad/pvc) and design.md "Frame plan".
Needs: pip install python-docx pillow matplotlib.  Run from docs/: python frame_pictures.py; python make_frame_doc.py"""
from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from guide_basics import fix_page_breaks

ROOT = Path(__file__).resolve().parent
IMG = ROOT / "img"
OUT = ROOT / "SNAPR Target Frame Guide.docx"
TEAL = RGBColor(0x1F, 0x4E, 0x9A)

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
para("Build guide: the target frame", bold=True, size=16, align=WD_ALIGN_PARAGRAPH.CENTER, space=10)
picture(IMG / "mock_frame.png", 6.9)
para("A 24 x 36 in frame of 1\" PVC pipe. The four mics sit in printed fittings at the corners: two elbows on top, "
     "two Ts at the bottom. A 2 x 3 ft plastic sheet zip-ties to the pipes and holds the paper. The target box bolts "
     "to a printed bracket zip-tied to the right-hand upright. The wiring and the box have their own guide: SNAPR Target Build Guide.",
     align=WD_ALIGN_PARAGRAPH.CENTER)
para("Parts → Print → Cut → Feet → Mics in → Mark → Put together → Sheet → Box → Zero at home → At the range",
     bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
doc.add_page_break()

# ---------------------------------------------------------------- key sizes
doc.add_heading("The numbers that matter", 1)
table([["What", "Size"],
       ["Top and bottom pipes: cut each to", "22 3/8 in (569 mm)"],
       ["Uprights (2)", "64 in"],
       ["Foot legs (4)", "10 in"],
       ["Mark on both uprights, measured down from the top end (BOTTOM edge of the T's block on it)",
        "36 1/16 in (916 mm)"],
       ["Center of the elbow's sound hole to center of the T's sound hole below it (both sides: the easiest check)",
        "36 in (914 mm)"],
       ["Bottom end of the elbow's sleeve to the top end of the T's sleeve (both sides)", "31 1/8 in (791 mm)"],
       ["Outside edge to outside edge of the two elbow blocks (and of the two Ts)", "25 3/4 in (655 mm)"],
       ["Diagonals, center of one mic hole to the opposite one (both the same)", "43 1/4 in (1099 mm)"],
       ["Mic to mic: across / up and down (pipe center to pipe center)", "24 in (610 mm) / 36 in (914 mm)"],
       ["Type into Range Book (or SET on the bench box)", "w=610  h=914 (or what you measure)"]],
      [4.4, 2.0])
tip("Each mic sits exactly where two pipe center lines cross, and each pipe end stops 20.5 mm short of its mic. "
    "That's why the cross pipes are 41 mm (1 5/8 in) shorter than 24 in.")
doc.add_page_break()

# ---------------------------------------------------------------- 1 parts
doc.add_heading("1. Check you have everything", 1)
doc.add_heading("Buy", 2)
para("From the Target Build Guide: the 4 mic pods (made with these fittings in hand, section 5) and the target box.")
checkbox_list(["2 sticks of 1\" Schedule 40 PVC pipe, 10 ft",
               "2 plain 1\" PVC Ts (slip, the ordinary store-bought kind) for the feet",
               "4 1\" PVC caps for the leg ends (optional, keeps dirt out)",
               "8 M4 x 50 mm bolts, 8 M4 nylon lock nuts, 16 M4 washers",
               "2 M4 x 16 mm bolts, 2 M4 nylon lock nuts, 4 M4 washers (box to bracket)",
               "16 M3 x 6 mm screws (the mic covers)",
               "Zip ties: a pack of 50, about 8 in long and no wider than 5 mm (the bracket's slots are 5.5 mm). "
               "Black UV-proof ones last longer outdoors",
               "11 x 17 in target paper",
               "The 2 x 3 ft plastic sheet (corrugated plastic is fine)",
               "2 sandbags (or old bags of sand)"])
doc.add_heading("Print (files in docs/cad/pvc, PETG or ASA)", 2)
checkbox_list(["2 elbows: print_pvc_corner_x4.stl (the file is one elbow: print 2)",
               "1 right T: print_pvc_tee_right.stl, and 1 left T: print_pvc_tee_left.stl (they print like the "
               "elbows; on the frame both long sleeves point UP)",
               "4 covers: print_pvc_cover_x4.stl (the file is one cover: print 4)",
               "1 box bracket: docs/cad/box/print_box_bracket.stl (lies flat, plate down, no supports, ~22 g)"])
doc.add_heading("Tools", 2)
checkbox_list(["PVC cutter, or a hacksaw and a miter box; a knife or sandpaper for the burrs",
               "Tape measure, a marker and a level",
               "Drill with a 4.5 mm (or 3/16 in) bit and a 1/4 in bit; scrap wood to lay the frame on while you drill",
               "7 mm wrench or socket for the M4 nuts (or the key that fits your bolt heads), small Phillips screwdriver",
               "Side cutters (zip-tie tails), hot glue gun or silicone, tape or a stapler (the paper)"])
doc.add_page_break()

# ---------------------------------------------------------------- 2 print
doc.add_heading("2. Print and test-fit one first", 1)
picture(IMG / "cad_pvc_corner.png", 5.4)
steps(["Print one elbow on its flat back, with supports only inside the two pipe holes.",
       "Cut a 12 in test piece off one stick (it comes out of the spare at the end). If a stick has a flared "
       "(belled) end, cut that off and use it.",
       "Clean the support out and push the elbow onto the test piece. It should slide on with a firm push and not wobble.",
       "Too tight? Real pipe varies a little: open the hole in the file to 34.3 mm and print again (Claude can do it). "
       "Too loose? Down to 33.8 mm.",
       "When one fits, print the second elbow, the two Ts and the four covers."])
doc.add_page_break()

# ---------------------------------------------------------------- 3 cut
doc.add_heading("3. Cut the pipe", 1)
picture(IMG / "frame_cutlist.png", 6.9)
steps(["Measure and mark each piece on the stick before you cut any, so you know it all fits. Then cut one piece "
       "at a time, measuring each again from the fresh square end, and cut on the waste side of the line.",
       ("Top and bottom pipes: 22 3/8 in (569 mm). ", "This one matters: it sets the distance between the mics. Cut "
        "both the same and square."),
       "Uprights: 64 in. Not critical (the Ts slide to the right place), but cut both the same.",
       "Legs: 10 in, four of them.",
       "Take the burrs off the cut ends with a knife or sandpaper, so they slide in."])
doc.add_page_break()

# ---------------------------------------------------------------- 4 feet
doc.add_heading("4. Make the two feet", 1)
picture(IMG / "frame_feet.png", 6.0)
steps(["Push a leg into each end of a store-bought T, so the T's middle socket points up. The legs point toward "
       "and away from the bench, not sideways.",
       "Caps on the leg ends.",
       "Push an upright into the middle socket. Do the same for the other foot.",
       "No glue anywhere: it all comes apart for the car."])
tip("Where the range allows stakes, you can leave the feet off and slide the uprights over two 1/2 in rebar stakes "
    "knocked into the ground instead.")
doc.add_page_break()

# ---------------------------------------------------------------- 5 mics
doc.add_heading("5. Put the mics into the fittings", 1)
picture(IMG / "cad_pvc_tee_pair.png", 6.0)
para("Each fitting has a pocket on its front for one mic board. Do this before the frame goes together: it's easier "
     "on the bench.")
steps(["Make the pods (Target Build Guide, section 2) with each fitting in hand: the cable goes in through the "
       "fitting's cable hole (it leaves the pod on the outer side) BEFORE you solder the mic board on, because the "
       "plug won't fit through. Mics 1 and 2 go in the elbows, 3 and 4 in the Ts.",
       "Mic board face up on the two little posts, the mic over the middle of the pocket.",
       "Cover on: the mic pokes into the cover's round hole, which holds it in place. Four M3 x 6 mm screws.",
       "Seal where the cable comes in with a dab of hot glue or silicone. The cover closes over the mic, with a 4 mm "
       "sound hole in front.",
       ("Which goes where (as you look from the bench): ", "mic 1 top-left elbow, mic 2 top-right elbow, mic 3 "
        "bottom-left T, mic 4 bottom-right T. Label each plug with its number.")])
tip("Foam over the sound hole is optional: it keeps rain, dust and bugs out and softens wind noise. Use soft "
    "open-cell foam that air blows through (cut a disc 10-12 mm across and 3-5 mm thick from one of the MAX4466 foam "
    "mic covers, or speaker-grille foam). Not closed-cell craft foam, EVA or foam tape: it blocks the sound. Glue "
    "only a thin ring round the edge of the hole, none over the middle. Same foam on all four mics, or none.",
    label="Foam (optional): ")
warn("The cable must match its jack on the box: mic 1's plug into jack 1, and so on. Swapped plugs put every hit in "
     "the wrong place.")
doc.add_page_break()

# ---------------------------------------------------------------- 6 mark
doc.add_heading("6. Mark the uprights", 1)
picture(IMG / "frame_marking.png", 3.3)
steps(["Write TOP on one end of each upright: that end goes into the elbow. Measure from it.",
       ("Both uprights: measure 36 1/16 in (916 mm) down from the top end ", "and draw a line right round it. "
        "Both Ts have their long sleeve pointing UP, so the BOTTOM edge of the T's orange block goes on the line."),
       "Left T on the left upright, right T on the right (the left one's cable hole is on its left side).",
       "Pods face the bench on both Ts."])
tip("Easiest check once it's together, on both sides: center of the elbow's sound hole to center of the T's sound "
    "hole below it = 36 in (914 mm). Or: bottom end of the elbow's sleeve to the top end of the T's sleeve = "
    "31 1/8 in (791 mm).")
doc.add_page_break()

# ---------------------------------------------------------------- 7 assemble
doc.add_heading("7. Put it together", 1)
picture(IMG / "frame_assembly.png", 5.6)
steps(["Stand the two uprights up in their feet, about 24 in apart.",
       "Push the bottom pipe into the side sleeves of both Ts, all the way to the stops. Mic pods facing the bench.",
       "Slide both Ts down over the uprights together, until the bottom edge of each block sits on its line.",
       "Push the top pipe into both elbows, all the way to the stops, and drop the elbows onto the tops of the "
       "uprights, pods facing the bench. The top-right elbow is the same part as the top-left, turned a quarter "
       "turn so its sleeves point left and down. Push down until the uprights hit the stops inside.",
       "Check the numbers: sound hole to sound hole 36 in on both sides; outside of one elbow block to the other = "
       "25 3/4 in; the two diagonals (center of a sound hole to the opposite one) both 43 1/4 in. If one diagonal "
       "is longer, the T at its bottom end is too low: slide it up a little and measure again.",
       "Write down the real spacing, in mm, center to center of the sound holes: mic 1 to mic 2 (w) and mic 1 to "
       "mic 3 (h). You'll type these in at the range.",
       "Drill: pull the feet off and lay the frame on its back on scrap wood, pods up. Check the 36 in and the "
       "diagonals again. Drill straight down through each sleeve's 4.5 mm front hole, through the pipe and out the "
       "matching hole in the back (8 holes: 2 per fitting). Bolt heads at the front, washers both sides, lock nut "
       "at the back. Snug, don't crush the sleeve. Feet back on."])
tip("Once drilled, it always goes back together the same way. Mark the pipes and fittings (L, R, top, bottom) so "
    "the holes line up next time.")
doc.add_page_break()

# ---------------------------------------------------------------- 8 sheet
doc.add_heading("8. Hang the target sheet", 1)
picture(IMG / "frame_sheet.png", 4.6)
steps(["Cut a 2 1/2 in square out of each corner of the sheet, so it clears the fittings and the bolt ends.",
       "Punch or drill 1/4 in holes 1 in in from the edges: top and bottom at 3, 12 and 21 in from the left edge; "
       "sides at 8, 18 and 28 in from the top (picture).",
       "Hold the sheet against the BACK of the frame. Its edges line up with the middles of the pipes.",
       "Zip-tie each hole round the pipe behind it. Snip the tails.",
       "Tape or staple the 11 x 17 paper in the middle. It has about 6 1/2 in clear of each upright."])
tip("The sheet sits about 2 in behind the mics. That's fine: SNAPR measures where the bullet crosses the mics' "
    "plane, and a bullet that's traveling straight doesn't move sideways in 2 in.")
doc.add_page_break()

# ---------------------------------------------------------------- 9 box
doc.add_heading("9. Mount the box and plug in", 1)
picture(IMG / "cad_box_bracket.png", 4.6)
steps(["Bolt the box to the bracket: an M4 x 16 bolt through each ear and the bracket's matching hole, washers both "
       "sides, lock nut on the saddle side. The box's back sits flat on the bracket.",
       "Put the bracket's curved saddle against the BACK of the right-hand upright (right as you look from the "
       "bench), just below the bottom T, with the box behind it and the jacks pointing down.",
       "A zip tie through each of the three slots and round the pipe. Pull them tight; snip the tails.",
       "It must not be able to twist or slide: it measures the frame's lean, so it has to lean with the frame.",
       "Run each cable along the back of the pipes to the box, with a zip tie every foot or so. Leave a little slack "
       "at each fitting. Run mic 1's cable first (it has the longest way to go) and plug it in before you tie "
       "anything down. The 10 ft cables reach with room to spare: coil the extra behind the box.",
       "Box switched OFF, then plug in: mic 1 → jack 1, 2 → 2, 3 → 3, 4 → 4."])
warn("Plug the pods in only with the box off. A plug sliding in briefly touches the wrong contacts.")
doc.add_page_break()

# ---------------------------------------------------------------- 10 zero
doc.add_heading("10. Zero the tilt sensor (at home, once)", 1)
para("The box has a tilt sensor that measures how far the frame leans, so each hit can be corrected for it. It "
     "has to be told once what \"straight up\" is. Do it at home on a flat floor: it is saved in the box and "
     "kept when the power is off, so there is nothing to do at the range.")
steps(["Put the whole frame together with the box zip-tied on its bracket, exactly as it will be at the range.",
       "Stand it on a flat, level floor (a garage floor is fine). Sandbags or a helper to hold it still.",
       "Hold a level against the side of an upright: get the bubble centered. Then hold it against the front of the "
       "same upright: centered again. Slip thin card under a foot until both read level. Check the other upright too.",
       "Switch the box on and wait a few seconds without touching the frame.",
       "Send ZERO. The answer should say ok (cfg ok).",
       "Check: wait half a minute, then send STATUS. The lean (ln) and roll (rl) should both read close to 0 (degrees)."])
para("Zero it again only if:", bold=True)
steps(["The box moves on the frame: a new bracket, a reprinted box, or the box sitting differently on the "
               "pipe after you take it off and put it back.",
               "A check shows it's off: frame plumb by the level, but STATUS reads more than about half a degree."],
      style="List Bullet")
tip("Check it about once a season. The sensor drifts a little with temperature, up to about half a degree.")
tip("Until Range Book has its SNAPR page: plug the bench box into the Mac by USB and type ZERO and STATUS in the "
    "serial monitor (Claude can do it), or send them to \"RB SNAPR\" from a Bluetooth serial app on your phone.",
    label="How to send it: ")
warn("The tilt sensor sees lean, not turn. It can't tell if the frame is turned left or right, so facing it square "
     "to the bench is still up to you.")
doc.add_page_break()

# ---------------------------------------------------------------- 11 range
doc.add_heading("11. At the range", 1)
steps(["Stand the frame square to your bench, so you look straight at it. A sandbag on each back leg.",
       "Get it about plumb with the level. It doesn't have to be perfect: the box measures the lean and corrects "
       "for it. No ZERO needed (that was done at home, section 10).",
       "Switch the box on.",
       "Send the frame size: SET w=610 h=914 (or the w and h you wrote down).",
       "Until Range Book has its SNAPR page: plug the bench box into the Mac by USB and type SET in the "
       "serial monitor (Claude can do it), or send them to \"RB SNAPR\" from a Bluetooth serial app on your phone.",
       "First shot: if it lands somewhere other than the hole, the calibration offset in Range Book fixes it (when "
       "Range Book has it)."])
tip("Wind will rock the frame a little. SNAPR reads the lean at the moment of each shot, so a small sway doesn't "
    "matter, but a frame that moves a lot (sandbags off, loose bolts) makes every hit a bit off.")

fix_page_breaks(doc)
doc.save(OUT)
print(OUT)
