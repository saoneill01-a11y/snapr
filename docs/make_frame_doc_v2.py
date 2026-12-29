"""Builds docs/Build Guides/SNAPR Target Frame Guide.docx: the frame guide in the cleaner v2 style (Dec 10), like the build
guides v2: a numbered parts picture, then jobs with a picture, short steps and a check each; the "why" notes at the
back. Same sizes and steps as make_frame_doc.py (which stays as it was).
Needs: pip install python-docx pillow.  Run from docs/: python frame_pictures_v2.py; python make_frame_doc_v2.py"""
from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from guide_basics import fix_page_breaks
from frame_pictures_v2 import all_pictures

ROOT = Path(__file__).resolve().parent
IMG = ROOT / "img"
OUT = ROOT / "Build Guides" / "SNAPR Target Frame Guide.docx"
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
    t.autofit = False
    for col_, w in zip(t.columns, widths):
        col_.width = Inches(w)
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



def sub(text, new_page=False):
    p = para(text, bold=True, size=13, space=3)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.keep_with_next = True
    if new_page:
        p.paragraph_format.page_break_before = True
    return p


pics = all_pictures()

# ---------------------------------------------------------------- cover
para("SNAPR", bold=True, size=40, color=(0x1F, 0x4E, 0x9A), align=WD_ALIGN_PARAGRAPH.CENTER, space=0)
para("Supersonic Neighborhood Acoustic Position Recorder", size=14, align=WD_ALIGN_PARAGRAPH.CENTER, space=2)
para("Build guide: the target frame", bold=True, size=16, align=WD_ALIGN_PARAGRAPH.CENTER, space=10)
picture(pics["parts"], 6.9)
para("A 24 x 36 in frame of 1\" PVC pipe. The four mics sit in printed fittings at the corners. The paper goes on a "
     "stand of its own just behind the frame, and the target box hangs on the right-hand upright. The wiring and the "
     "box have their own guide: SNAPR Target Box Build Guide.", align=WD_ALIGN_PARAGRAPH.CENTER)
para("Changed Dec 29, 2026: the plastic sheet no longer hangs on the frame. Job 7 says why.",
     align=WD_ALIGN_PARAGRAPH.CENTER)
para("Parts → 8 jobs → Zero the tilt sensor at home → At the range", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
doc.add_page_break()

# ---------------------------------------------------------------- key sizes
doc.add_heading("The numbers that matter", 1)
table([["What", "Size"],
       ["Top and bottom pipes (1 and 2): cut each to", "22 3/8 in (569 mm)"],
       ["Uprights (3)", "64 in"],
       ["Foot legs (4 of them)", "10 in"],
       ["Mark on both uprights, measured down from the top end of the bare pipe (the TOP of the T's sleeve goes on it)",
        "32 13/16 in (833 mm)"],
       ["Center of the elbow's sound hole to center of the T's sound hole below it (both sides: the easiest check)",
        "36 in (914 mm)"],
       ["Bottom end of the elbow's sleeve to the top end of the T's sleeve (both sides)", "31 1/4 in (793 mm)"],
       ["Outside edge to outside edge of the two elbow blocks (and of the two Ts)", "25 3/4 in (655 mm)"],
       ["Diagonals, center of one mic hole to the opposite one (both the same)", "43 1/4 in (1099 mm)"],
       ["Mic to mic: across / up and down (pipe center to pipe center)", "24 in (610 mm) / 36 in (914 mm)"],
       ["Type into Range Book (or SET on the bench box)", "w=610  h=914 (or what you measure)"]],
      [4.4, 2.0])
para("Keep this page handy: the checks in jobs 5 and 6 use these numbers.")
doc.add_page_break()

# ---------------------------------------------------------------- parts
doc.add_heading("1. Check you have everything", 1)
sub("The frame's parts (numbers as in the picture on the front page)")
table([["No.", "Part", "How many", "Made from"],
       ["1", "Top pipe, 22 3/8 in", "1", "1\" PVC, stick 1"],
       ["2", "Bottom pipe, 22 3/8 in", "1", "1\" PVC, stick 2"],
       ["3", "Upright, 64 in", "2", "1\" PVC, one per stick"],
       ["4", "Printed elbow (mics 1 and 2)", "2", "print_pvc_corner_x4.stl, printed twice"],
       ["5", "Printed T, left and right (mics 3 and 4)", "1 + 1", "print_pvc_tee_left.stl, print_pvc_tee_right.stl"],
       ["6", "Foot: store-bought 1\" T, two 10 in legs, two caps", "2", "legs from the sticks"],
       ["7", "Backer for the paper, on a stand of its own", "1", "cardboard and a target stand, or the like (job 7)"],
       ["8", "11 x 17 in target paper", "1", "bought"],
       ["9", "Target box on its printed bracket", "1", "Target Box Build Guide; print_box_bracket.stl"]],
      [0.5, 3.0, 0.9, 2.5])
doc.add_heading("Buy", 2)
checkbox_list(["2 sticks of 1\" Schedule 40 PVC pipe, 10 ft",
               "2 plain 1\" PVC Ts (slip, the ordinary store-bought kind) for the feet",
               "4 1\" PVC caps for the leg ends (optional, keeps dirt out)",
               "8 M4 x 50 mm bolts, 8 M4 nylon lock nuts, 16 M4 washers. Or instead: 16 M4 x 8 mm screws (see job 6)",
               "2 M4 x 16 mm bolts, 2 M4 nylon lock nuts, 4 M4 washers (box to bracket)",
               "16 M3 x 6 mm screws (the mic covers)",
               "Zip ties: a pack of 50, about 8 in long and no wider than 5 mm (the bracket's slots are 5.5 mm). "
               "Black UV-proof ones last longer outdoors",
               "11 x 17 in target paper, and something of its own to hold it behind the frame: a cardboard or "
               "corrugated plastic backer on a target stand or two stakes (job 7)",
               "2 sandbags (or old bags of sand)"])
doc.add_heading("Print (files in docs/cad/pvc, PETG or ASA)", 2)
checkbox_list(["2 elbows (print one first: job 1)", "1 right T and 1 left T (both long sleeves point UP on the frame)",
               "4 covers: print_pvc_cover_x4.stl (the file is one cover: print 4)",
               "1 box bracket: docs/cad/box/print_box_bracket.stl (lies flat, plate down, no supports, ~22 g)"])
doc.add_heading("Tools", 2)
checkbox_list(["PVC cutter, or a hacksaw and a miter box; a knife or sandpaper for the burrs",
               "Tape measure, a marker and a level",
               "Drill with a 4.5 mm (or 3/16 in) bit (a 3.2 mm bit for the screw option) and a 1/4 in bit; scrap wood to lay the frame on while you drill",
               "7 mm wrench or socket for the M4 nuts, small Phillips screwdriver",
               "Side cutters (zip-tie tails), hot glue gun or silicone, tape or a stapler (the paper)"])
para("From the Target Box Build Guide: the 4 mic pods (you make them with the fittings in hand, job 4) and the target box.")

# ---------------------------------------------------------------- jobs
doc.add_heading("2. Build it", 1)
para("Eight jobs, one at a time. Each one has a picture, the steps in order, and a check before you go on. Part "
     "numbers are the ones in the picture on the front page. Why things are done the way they are is at the back.")

JOBS = [
    dict(title="Job 1: Print one elbow and test the fit", add="You do: print one elbow and check it fits your pipe "
         "before you print the rest.", pic=IMG / "cad_pvc_corner.png", w=4.6,
         steps=["Print one elbow on its flat back, with supports only inside the two pipe holes.",
                "Cut a 12 in test piece off one stick (from the spare end). If a stick has a flared (belled) end, "
                "cut that off and use it.",
                "Clean the support out and push the elbow onto the test piece.",
                "Too tight? Open the hole in the file to 34.3 mm and print again (Claude can do it). Too loose? "
                "Down to 33.8 mm.",
                "When one fits, print the second elbow, the two Ts, the four covers and the bracket."],
         check=["The elbow slides on with a firm push", "It doesn't wobble on the pipe"]),
    dict(title="Job 2: Cut the pipe", add="You do: cut both 10 ft sticks the same way: a cross pipe, an upright and "
         "two legs from each.", pic=pics["cutlist"], w=6.9,
         steps=["Measure and mark every piece on the stick before you cut any, so you know it all fits.",
                "Cut one piece at a time. Measure each again from the fresh square end, and cut on the waste side of "
                "the line.",
                ("Top and bottom pipes (1, 2): 22 3/8 in (569 mm). ", "This one matters: it sets the distance between "
                 "the mics. Cut both the same and square."),
                "Uprights (3): 64 in. Not critical, but cut both the same.",
                "Legs: 10 in, four of them.",
                "Take the burrs off the cut ends with a knife or sandpaper, so they slide in."],
         check=["Pipes 1 and 2 side by side: the same length (within 1/16 in)",
                "Their ends are square (stand each on end on a flat floor: it doesn't rock)",
                "The two uprights the same length; four legs"]),
    dict(title="Job 3: Make the two feet", add="You do: a store-bought T and two legs per foot, then an upright in "
         "each.", pic=IMG / "frame_feet.png", w=5.8,
         steps=["Push a leg into each end of a store-bought T, so the T's middle socket points up.",
                "Caps on the leg ends.",
                "Push an upright into the middle socket. Do the same for the other foot.",
                "No glue anywhere: it all comes apart for the car."],
         check=["Each upright stands on its own", "The legs point toward and away from the bench, not sideways"]),
    dict(title="Job 4: Put the mics into the fittings", add="You do: one mic pod into each printed fitting, on the "
         "bench, before the frame goes together.", pic=IMG / "cad_pvc_tee_pair.png", w=6.0,
         table=[["Mic", "Fitting", "Corner, as you look from the bench", "Plug goes in"],
                ["1", "elbow", "top left", "jack 1"], ["2", "elbow", "top right", "jack 2"],
                ["3", "left T", "bottom left", "jack 3"], ["4", "right T", "bottom right", "jack 4"]],
         steps=["Make the pods (Target Box Build Guide, section 2) with each fitting in hand: the cable goes in through "
                "the fitting's cable hole BEFORE you solder the mic board on (the plug won't fit through).",
                "Mic board face up on the two little posts, the mic over the middle of the pocket.",
                "Cover on: the mic pokes into the cover's round hole. Four M3 x 6 mm screws.",
                "A dab of hot glue or silicone where the cable comes in.",
                "Label each plug with its mic number."],
         check=["Each mic shows in the middle of its cover's 4 mm sound hole", "All four plugs labeled 1 to 4",
                "Each cable sealed where it enters its fitting"]),
    dict(title="Job 5: Mark the uprights", add="You do: one line on each upright, where the top of the T goes. Do it before anything is put together.",
         pic=IMG / "frame_drawing.png", w=4.6,   # same drawing as Range Book's PVC cut list (make_frame_drawing.py)
         steps=["Write TOP on one end of each upright: that end goes into the elbow. Measure from it.",
                ("Measure 32 13/16 in (833 mm) down from the top end ", "of the bare pipe and draw a line right round "
                 "it. Both uprights."),
                "Both Ts have their long sleeve pointing UP: the TOP of that sleeve goes on the line.",
                "Left T on the left upright, right T on the right. Pods face the bench."],
         check=["Both lines measure 32 13/16 in from the TOP end", "TOP written on both uprights"]),
    dict(title="Job 6: Put it together and drill it", add="You do: the pipes into the fittings, check the numbers, "
         "then drill and bolt each sleeve so it always goes back the same way.", pic=pics["assembly"], w=4.3,
         steps=["Stand the two uprights up in their feet, about 24 in apart.",
                "Push the bottom pipe (2) into the side sleeves of both Ts, all the way to the stops, pods facing the "
                "bench.",
                "Slide both Ts down over the uprights together, until the top of each T's sleeve sits on its line.",
                "Push the top pipe (1) into both elbows, all the way to the stops, and drop the elbows onto the tops "
                "of the uprights, pods facing the bench. (The right elbow is the same part as the left, turned a "
                "quarter turn.) Push down until the uprights hit the stops inside.",
                "Do the checks below. If one diagonal is longer, the T at its bottom end is too low: slide it up a "
                "little and measure again. Write down the real spacing in mm, center to center of the sound holes: mic 1 to mic 2 (w) and mic 1 "
                "to mic 3 (h). You'll type these in at the range.",
                "Drill: pull the feet off and lay the frame on its back on scrap wood, pods up. Check the numbers "
                "again. Drill straight down through each sleeve's 4.5 mm front hole, through the pipe and out the "
                "back (8 holes: 2 per fitting).",
                "Bolt each: M4 x 50, head at the front, washers both sides, lock nut at the back. Snug, don't crush "
                "the sleeve. Feet back on. Mark the pipes and fittings (L, R, top, bottom) for next time."],
         tip=("16 M4 x 8 mm screws instead of the 8 bolts, nuts and washers. Drill the pipe through each sleeve "
              "hole, front and back, with a 3.2 mm bit, then a screw in every hole. It cuts its own thread in the PVC: "
              "snug, don't strip it.", "Or use screws (done on the first frame): "),
         check=["Sound hole to sound hole, top to bottom: 36 in (914 mm), on both sides",
                "Outside of one elbow block to the other: 25 3/4 in",
                "The two diagonals (center of a sound hole to the opposite one): both 43 1/4 in; w and h written down"]),
    dict(title="Job 7: The paper, on a stand of its own", add="You do: put the paper (8) on a backer with its own "
         "stand (7), about a foot behind the frame. Nothing the bullet goes through may touch the frame.",
         pic=pics["paper"], w=6.4,
         steps=["Tape or staple the 11 x 17 paper to a backer: a piece of cardboard or corrugated plastic on a target "
                "stand, or on two stakes of its own.",
                "Stand it about 1 ft behind the frame (anything from 6 in to 2 ft), the paper behind the middle of "
                "the opening.",
                "Make sure nothing of it touches the frame: not the pipes, not the feet, not the cables. Leave a "
                "hand's width of air all round.",
                "Look from where you'll shoot: the whole paper shows through the frame, with room all round it."],
         warn="Don't tie a sheet or the paper to the pipes. On the first range day (Dec 27, 2026) a plastic sheet "
              "was zip-tied to the pipes and every hit came out 3 to 6 in too close to the middle. Sound runs "
              "through the sheet and the pipes to the mics much faster than the bullet's crack gets there through "
              "the air, and the mics time that instead.",
         tip=("the frame with nothing on it hasn't been shot yet (as of Dec 29, 2026). If hits near a pipe still "
              "come out wrong, the mics will need a softer mounting, and this guide will say so.",
              "Still being tested: "),
         check=["Nothing touches the frame but its own feet on the ground",
                "From the bench the whole paper shows through the frame"]),
    dict(title="Job 8: Mount the box and plug in", add="You do: bolt the target box (9) to its bracket, zip-tie it "
         "to the right-hand upright, run the cables and plug them in.", pic=IMG / "cad_box_bracket.png", w=3.9,
         steps=["Box to bracket: an M4 x 16 bolt through each ear and the bracket's matching hole, washers both "
                "sides, lock nut on the saddle side.",
                "Bracket's curved saddle against the BACK of the right-hand upright, just below the bottom T, box "
                "behind it, jacks pointing down.",
                "Antenna (on the box's right wall): fold it straight DOWN along the box's side, out of the way of "
                "bullets. Straight up works too; never sideways.",
                "A zip tie through each of the three slots and round the pipe. Pull them tight; snip the tails.",
                "Run each cable along the back of the pipes to the box, a zip tie every foot or so, a little slack "
                "at each fitting. Mic 1's cable first (the longest way). Coil the extra behind the box.",
                "Box switched OFF, then plug in: mic 1 → jack 1, 2 → 2, 3 → 3, 4 → 4."],
         warn="Plug the pods in only with the box off. A plug sliding in briefly touches the wrong contacts. And a "
              "swapped plug puts every hit in the wrong place.",
         check=["The box can't twist or slide on the pipe (it measures the frame's lean, so it must lean with it)",
                "Each plug in the jack with its own number", "No cable pulled tight at a fitting"]),
]
for j, job in enumerate(JOBS, 1):
    doc.add_heading(job["title"], 2).paragraph_format.page_break_before = True
    para(job["add"], space=8)
    picture(job["pic"], job["w"])
    if "table" in job:
        table(job["table"], [0.7, 1.1, 2.9, 1.3])
    sub("Do it in this order")
    steps(job["steps"])
    if "warn" in job:
        warn(job["warn"])
    if "tip" in job:
        tip(job["tip"][0], label=job["tip"][1])
    sub(f"Check before {'the next job' if j < len(JOBS) else 'you go on'}")
    checkbox_list(job["check"])

# ---------------------------------------------------------------- 3 zero
doc.add_heading("3. Set up the tilt sensor (at home, once)", 1).paragraph_format.page_break_before = True
para("The box measures how far the frame leans, so each hit can be corrected for it. Tell it two things once, at home "
     "on a flat floor: what \"straight up\" is, then which way the shooter is. Both are saved in the box, even with the "
     "power off.")
sub("First: straight up")
steps(["The whole frame together with the box zip-tied on its bracket, exactly as it will be at the range.",
       "Stand it on a flat, level floor (a garage floor is fine). Sandbags or a helper to hold it still.",
       "Level against the side of an upright: bubble centered. Then against the front of the same upright: centered "
       "again. Slip thin card under a foot until both read level. Check the other upright too.",
       "Switch the box on and wait a few seconds without touching the frame.",
       "Send ZERO. The answer should say ok (cfg ok).",
       "Send STATUS and read lean and roll."])
sub("Check")
checkbox_list(["STATUS: lean (ln) and roll (rl) both read close to 0 (degrees)"])
sub("Then: which way the box faces", new_page=True)
para("The sensor can't tell by itself which way the shooter is, because the box can sit behind the pipe or beside it, "
     "turned any way. Tipping the frame straight back shows it. Both boxes need firmware 0.5.2 or newer.")
steps(["Do the ZERO above first, with the frame plumb.",
       "Put a book about 1 in thick under BOTH front legs (the ones pointing at the shooter), so the top tips straight "
       "back, away from the shooter. Not under just one leg: that tips it sideways too.",
       "Let go of the frame and wait a few seconds.",
       "Send TIPPED, with the frame still tipped. The target answers with a new lean and roll within a few seconds.",
       "Take the book out. Wait for the target's next report: every 30 seconds in its first 5 minutes, then every 2 "
       "minutes. STATUS shows the last one, and how old it is."])
sub("Check")
checkbox_list(["With the book in: lean (ln) between +2 and +4, roll (rl) within about half a degree of 0",
               "With the book out: both close to 0 again"])
para("If lean hardly changed, or is minus, or roll is the one that changed, it didn't learn it: check the book is under "
     "both front legs, and do this part again.")
para("Do both parts again only if:", bold=True)
steps(["The box moves on the frame: a new bracket, a reprinted box, or the box sitting differently on the pipe after "
       "you take it off and put it back.",
       "A check shows it's off: frame plumb by the level, but STATUS reads more than about half a degree.",
       "Once a season, as a check."], style="List Bullet")
tip("On Range Book's SNAPR page, tap the buttons: Frame is plumb now (ZERO), Frame is tipped back now (TIPPED) and Ask "
    "for status (STATUS). Without it: plug the bench box into a computer by USB and type ZERO or TIPPED in the serial "
    "monitor. The target's lean and roll print there by themselves with each report.",
    label="How to send it: ")

# ---------------------------------------------------------------- 4 range
doc.add_heading("4. At the range", 1).paragraph_format.page_break_before = True
steps(["Stand the frame square to your bench, so you look straight at it. A sandbag on each back leg.",
       "Stand the paper about 1 ft behind the frame on its own stand, touching nothing (job 7).",
       "Get it about plumb with the level. It doesn't have to be perfect. No ZERO or TIPPED needed (done at home).",
       "Switch the box on.",
       "Send the frame size: SET w=610 h=914 (or the w and h you wrote down in job 6), or type it in on "
       "Range Book's SNAPR page (24 x 36 in) and tap Send settings.",
       "First shot: if it lands somewhere other than the hole, the calibration offset in Range Book fixes it (when "
       "Range Book has it)."])
sub("Check")
checkbox_list(["Frame square to the bench", "Sandbags on both back legs", "The paper's stand touches nothing of the frame",
               "Box on, all four plugs in",
               "SET sent with your w and h"])

# ---------------------------------------------------------------- other sizes
def _frac(inch):
    """Inches to the nearest 1/16, like a tape measure: 22 3/8."""
    import math
    s = round(inch * 16)
    w, f = divmod(s, 16)
    if f == 0:
        return f"{w}"
    g = math.gcd(f, 16)
    return f"{w} {f // g}/{16 // g}"


def _cuts(W, H):
    """Cut sizes for a frame W x H in (mic to mic, pipe center to pipe center), bottom pipe 30 in up.
    Same rules as the 24 x 36 frame: cross pipes W - 41 mm, uprights H + 28 in, mark H - 81 mm down from the top
    (for the top of the T's sleeve: the upright's top stops 20.5 mm below the elbow's mic, the T's sleeve ends 60.5 mm
    above its own mic)."""
    import math
    hor = (W * 25.4 - 41) / 25.4
    up = H + 28
    mark = (H * 25.4 - 81) / 25.4
    # foot legs (Dec 12): 10 in on the 24 x 36 frame (top ~66 in up), longer in step with the frame's height so a tall
    # frame doesn't tip; a rule of thumb, never under 10 in, rounded up to a whole inch
    leg = max(10, math.ceil(10 * (H + 30) / 66 - 1e-9))
    sticks = []                                   # 10 ft sticks, 1/8 in per saw cut, biggest pieces first
    for p in sorted([hor, hor, up, up, leg, leg, leg, leg], reverse=True):
        for s in sticks:
            if sum(s) + len(s) * 0.125 + p <= 120:
                s.append(p)
                break
        else:
            sticks.append([p])
    return [f"{W} x {H}", f"{_frac(hor)} in ({round(hor * 25.4)} mm)", f"{_frac(up)} in",
            f"{_frac(mark)} in ({round(mark * 25.4)} mm)", f"{leg} in", f"{_frac(math.hypot(W, H))} in",
            str(len(sticks))]


doc.add_heading("Other frame sizes", 1).paragraph_format.page_break_before = True
para("Frame size is mic to mic, pipe center to pipe center, width first. This guide builds a 24 x 36 in frame. The same fittings make any size: only the pipe lengths change. Pick the "
     "size by what you want to shoot through it (leave the paper a few inches of room all round inside the pipes), then cut by this table. The "
     "jobs are the same; just use these numbers in place of the 24 x 36 ones.")
table([["Frame W x H (in)", "Top and bottom pipes, 2", "Uprights, 2", "Mark from the top",
        "Foot legs, 4", "Diagonal", "10 ft sticks"]] +
      [_cuts(W, H) for W, H in ((18, 24), (24, 24), (24, 36), (36, 36), (36, 48), (48, 48), (48, 72))],
      [0.85, 1.25, 0.95, 1.25, 0.8, 0.95, 0.85])
sub("For any other size")
steps([("Top and bottom pipes: ", "the width minus 1 5/8 in (41 mm)."),
       ("Uprights: ", "the height plus 28 in. That keeps the bottom pipe about 30 in off the ground; add or take "
        "off length to raise or lower the whole frame (the mark stays the same)."),
       ("Mark: ", "the height minus 3 3/16 in (81 mm), measured down from the top end of the bare upright. The top "
        "of the T's sleeve goes on it."),
       ("Foot legs: ", "four of them: 10 in, times the frame's height plus 30, divided by 66, rounded up to a whole "
        "inch, and never under 10 in. That keeps a taller frame as steady as the 24 x 36 one; it's a rule of thumb, "
        "so go longer if yours rocks. Sandbags on the back legs either way."),
       ("Diagonals: ", "both the same when the frame is square."),
       ("10 ft sticks: ", "how many to buy, with all the pieces laid out end to end (1/8 in allowed per saw cut).")],
      style="List Bullet")
tip("A single pipe can't be longer than the 10 ft stick, so keep the frame under about 7 1/2 ft tall and 10 ft "
    "wide. Bigger frames are fine for SNAPR, but they stand taller and catch more wind: use more sandbags.",
    label="Biggest size: ")

# ---------------------------------------------------------------- why
doc.add_heading("Why it's done this way", 1).paragraph_format.page_break_before = True
steps([("Pipes 1 and 2 are 22 3/8 in, not 24: ", "each mic sits exactly where two pipe center lines cross, and each "
        "pipe end stops 20.5 mm short of its mic. So the cross pipes are 41 mm (1 5/8 in) shorter than 24 in."),
       ("Nothing the bullet goes through touches the frame: ", "sound travels through plastic much faster than "
        "through air. With a sheet tied to the pipes, the knock of the bullet going through it, and the crack "
        "itself, ran through the sheet and the pipes and reached the mics ahead of the crack in the air, so every "
        "hit read too close to the middle (first range day, Dec 27, 2026). With the paper on its own stand the mics "
        "hear only the air."),
       ("The paper is about a foot behind the mics: ", "SNAPR measures where the bullet crosses the mics' plane. From "
        "straight in front, the hole in the paper is in the same place. From a bench off to one side it shifts a "
        "little: at 50 yd about 0.08 in for every foot the bench is to the side and every foot the paper is behind "
        "(half that at 100 yd). So sit straight in front and keep the gap near a foot."),
       ("Drilled and bolted sleeves: ", "once drilled, it always goes back together the same way, so the mic "
        "spacing stays the same every trip."),
       ("The box must not move on the pipe: ", "its tilt sensor measures the frame's lean, so it has to lean with "
        "the frame."),
       ("The box can face any way on the pipe: ", "behind it or beside it, lid in or out. The tip-back step teaches it "
        "which way the shooter is. Without that step, the lean can be read backward or as roll."),
       ("The tilt sensor sees lean, not turn: ", "it can't tell if the frame is turned left or right, so facing it "
        "square to the bench is still up to you."),
       ("Wind: ", "SNAPR reads the lean at the moment of each shot, so a small sway doesn't matter. A frame that "
        "moves a lot (sandbags off, loose bolts) makes every hit a bit off."),
       ("Tilt drift: ", "the sensor drifts a little with temperature, up to about half a degree. Hence the check "
        "once a season."),
       ("Stakes instead of feet: ", "where the range allows them, leave the feet off and slide the uprights over two "
        "1/2 in rebar stakes knocked into the ground."),
       ("Foam over the sound hole (optional): ", "keeps rain, dust and bugs out and softens wind noise. Use soft "
        "open-cell foam that air blows through (a disc 10-12 mm across and 3-5 mm thick cut from a MAX4466 foam "
        "cover, or speaker-grille foam), not closed-cell craft foam, EVA or foam tape: it blocks the sound. Glue only "
        "a thin ring round the edge. Same foam on all four mics, or none.")],
      style="List Bullet")

fix_page_breaks(doc)
doc.save(OUT)
print(OUT)
