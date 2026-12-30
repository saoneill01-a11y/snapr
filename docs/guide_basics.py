"""Shared beginner pages for the SNAPR electronics guides (bench test board, target box, bench box).
add_basics() writes a "New to electronics? Read this first" section; add_glossary() writes "Words used in this guide".
Each guide passes in its own helpers (doc, para, steps, tip, warn, table), so the look matches the rest of it."""


def add_basics(doc, para, steps, tip, warn, table, battery="18650", board=True):
    """board=False: a guide with no perfboard and no chip (the Teensy target box) leaves those two parts out."""
    doc.add_heading("New to electronics? Read this first", 1)
    para("You don't need to have built electronics before. Everything here is soldering wires onto a board, "
         "then checking it with a meter before the power goes on. Take your time: nothing is in a hurry.")

    doc.add_heading("Stay safe", 2)
    steps(["The soldering iron's tip is about 350 °C (660 °F). Always put it back in its stand, never on the bench. "
           "Don't touch a joint for a few seconds after you solder it.",
           "Wear safety glasses, above all when you snip wire ends: the cut bits fly.",
           "Solder in an airy room, and don't breathe the smoke (it's the flux, a cleaner inside the solder).",
           "Battery out and USB unplugged while you solder."
           + (" Never let a tool or wire touch both ends of the 18650 at once: it can make the wire red-hot."
              if battery == "18650" else
              " Don't bend, dent or poke the soft LiPo battery, keep the iron away from it, and never let its two "
              "wires touch each other."),
           "If anything smokes, gets hot or smells, unplug the battery straight away."])

    if board:
        doc.add_heading("Perfboard", 2)
        steps(["Perfboard is a board full of holes 2.54 mm (1/10 in) apart, each with its own copper ring. Nothing is "
               "joined until you solder it: you make every connection yourself with wire and solder.",
               "Parts go in from the plain side (the top). You solder on the copper side (underneath).",
               "Underneath, everything is a mirror image: what was on the left is now on the right. Look at the top "
               "picture, then flip it in your head, or put a dab of marker on pin 1 to keep your place.",
               "To cut a piece to size: score along a row of holes with a sharp knife, on both sides, then snap it over "
               "the edge of a table. Sand the edge smooth."])

    doc.add_heading("Soldering a joint", 2)
    steps(["Strip about 5 mm of plastic off the wire's end (wire strippers, or carefully with flush cutters).",
           "Push the bare end through a hole next to the leg you're joining it to, and bend it underneath so it touches "
           "the leg.",
           "Hold the iron's tip against both the wire and the leg for about 2 seconds, then feed solder into the joint "
           "(not onto the iron). Stop when it's shiny and shaped like a small volcano. Take the solder away, then the "
           "iron.",
           "Snip the extra wire off just above the solder, holding the loose end so it doesn't fly.",
           "Heat shrink: slide a 2 cm piece onto the wire BEFORE you solder. Afterward, slide it over the joint and "
           "warm it with a lighter or heat gun until it shrinks tight.",
           "Made a mistake? Press desoldering braid (copper wick) onto the joint with the iron: it soaks the solder up."])
    tip("A good joint is shiny and smooth. A dull, lumpy ball that doesn't hug the leg is a cold joint: heat it again. "
        "A blob that joins two neighboring holes is a solder bridge: remove it with the braid.")

    if board:
        doc.add_heading("The chip and its pins", 2)
        steps(["The LM339 chip never gets soldered. You solder its 14-pin socket, then push the chip in at the end.",
               "Pin 1 is next to the notch (or dot) at one end. Looking from the top with the notch at the top, the pins "
               "count down the left side 1 to 7, then up the right side 8 to 14. Pin 8 is opposite pin 7, and pin 14 is "
               "opposite pin 1.",
               "Underneath (mirror image), pin 1 is on the right of the notch end.",
               "A new chip's legs splay out a little. Before pushing it in, rest one row of legs on the table and gently "
               "roll the chip to bend them in, then the other row. Notch the same way as the socket's notch."])

    doc.add_heading("The meter", 2)
    steps(["Beep mode (continuity) is the setting with the sound-wave symbol. Touch the two probes together: it beeps. "
           "Touch them to two points: a beep means they're connected.",
           "A short chirp that stops is OK (parts charging up). A steady beep means connected.",
           "Volts: set it to DC volts (V with a straight line), 20 V range if it asks. Black probe on GND, red probe on "
           "the point you're measuring. A minus sign in front of the number means the two are the wrong way round."])

    doc.add_heading("Plugs and antennas", 2)
    steps(["The small antenna plugs (u.FL) are tiny gold press-on plugs. Line the plug up over the socket and press "
           "straight down with a fingernail until it clicks. Take it off by lifting straight up at the plug, never by "
           "pulling the cable.",
           "Battery plugs only go in one way. Push and pull them by the plastic plug, never by the wires.",
           "Never switch on the radio board without its LoRa antenna plugged in (the antenna screwed onto its "
           "pigtail, the pigtail clicked onto the board): sending without one can damage the radio."])


GLOSSARY = {
    "Perfboard": "A board full of holes with copper rings. You join things on it with wire and solder.",
    "Pad": "The copper ring round a hole, where the solder sticks.",
    "Pin / leg": "A metal wire or post sticking out of a part. You solder to it.",
    "Rail": "A bare wire along the board that many wires join onto (for example the GND rail).",
    "Join": "A point where two or more wires are soldered together.",
    "Solder bridge": "A blob of solder that wrongly joins two neighboring pins.",
    "Flux": "A cleaner inside the solder that helps it flow. It's what smokes.",
    "Continuity (beep) mode": "The meter setting that beeps when two points are connected.",
    "GND": "Ground: the common minus wire that everything shares.",
    "3V3": "The steady 3.3 volt supply from the Heltec board.",
    "BAT+": "Battery plus, after the on/off button.",
    "Polarity": "Which wire is plus and which is minus. The wrong way round can ruin parts.",
    "Comparator (LM339)": "A chip that switches its output when one voltage passes another. It turns the mic's "
                          "sound into a sharp on/off signal the Heltec can time.",
    "Socket (DIP14)": "A 14-hole holder you solder in, so the chip itself is never heated.",
    "Notch / pin 1": "The notch or dot marks the chip's top end. Pin 1 is beside it.",
    "Trim pot": "A small knob you turn with a screwdriver to set a voltage (the trigger level). Ours are "
                "multi-turn: about 25 turns from end to end, and they click or slip at the ends.",
    "Middle leg": "The trim pot's center leg: its adjustable output.",
    "10k": "10,000 ohms, the size of a resistor or trim pot. Marked 103.",
    "Resistor": "A small part that limits current. It doesn't matter which way round it goes.",
    "Capacitor (104)": "A tiny part that steadies the chip's power. Marked 104 (100 nF). Either way round.",
    "18650": "A rechargeable battery cell, a bit bigger than an AA, 3.7 to 4.2 volts.",
    "Protected cell": "An 18650 with a built-in cut-out against short circuits. Use these.",
    "LiPo": "A soft, flat rechargeable battery pouch. A short or a puncture can start a fire.",
    "Latching button": "Push once and it stays in (on). Push again and it pops out (off).",
    "C / NO / NC": "The button's tabs: common, normally open, normally closed. We use C and NO; leave NC empty.",
    "u.FL": "A tiny gold press-on antenna plug.",
    "SMA": "A screw-on antenna connector, about 6 mm across. The antenna's plug screws onto the socket in the box wall.",
    "Pigtail": "A short thin cable with a tiny u.FL plug on one end (onto the Heltec) and an SMA socket on the "
               "other (through the box wall).",
    "LoRa": "The long-range radio on the Heltec board. It sends the hits from the target to the bench.",
    "Heat shrink": "Plastic tube that shrinks tight over a joint when you warm it.",
    "Heat-set insert": "A small brass threaded sleeve you melt into a printed hole with the iron, so a screw can "
                       "go in and out many times.",
    "Flush cutters": "Small snips that cut wire ends flat.",
    "Solid hookup wire": "Single-strand wire (22 AWG) that holds its shape. Easy to push through holes.",
    "Header pins": "The strips of pins that come loose with some boards. We don't use them: wires solder straight "
                   "into the board's holes.",
    "Gain": "How much the mic board amplifies the sound.",
    "Serial monitor": "A window on the Mac that shows the board's text messages.",
    "Port": "The Mac's name for the plugged-in board, like /dev/cu.usbmodem1101.",
    "Firmware / program": "The program that runs on the Heltec board.",
    "PRG / RST": "The Heltec's two tiny buttons: program and reset.",
    "Microsecond (us)": "A millionth of a second. Sound travels about 1/3 mm in that time.",
    "Tilt sensor (GY-521)": "A small board that measures which way the frame leans.",
    "GPS": "Satellite receiver. SNAPR uses it for its very exact clock, not for maps.",
    "dBm": "Radio signal strength. Closer to 0 is stronger (-60 is strong, -120 is about the limit).",
    "Jack (T / R / S)": "The 3.5 mm headphone socket. Its three lugs: tip, ring and sleeve, matching the three "
                        "parts of the plug.",
    "Shield": "The bare braid (or third wire) wrapped round a cable's inner wires. Here it carries GND.",
    "VCC": "A board's power input.",
    "SDA / SCL": "The tilt sensor's two data wires.",
    "GPIO": "One of the Heltec's numbered pins (GPIO 6 is printed as 6).",
    "Daisy-chain": "One wire running from lug to lug, soldered at each.",
    "Teensy 4.1": "A small, very fast computer board. Here it listens to the four mics and records their whole sound.",
    "Inductor (22 uH)": "A small coil of wire on a core. In a power wire it holds back sudden jolts and lets steady "
                        "power through.",
    "Electrolytic capacitor": "A can-shaped capacitor that stores a lot. It has a + and a − leg: the long leg is +, "
                              "and a stripe down the can marks the − side. It must go in the right way round.",
    "2.2 nF (222)": "A very small capacitor, marked 222. It has no + or −.",
    "1 uF (105)": "A small capacitor, marked 105. The ceramic kind has no + or −.",
    "1 k": "1,000 ohms, the size of a resistor. Color bands: brown, black, red (or brown, black, black, brown).",
    "VIN": "The Teensy's power input. On the board it is printed 5V.",
    "3V": "The Teensy's own steady 3.3 volt supply. The mics run from it.",
    "GPS pulse": "A short electrical pulse the GPS gives at the start of every second, exact to far less than a "
                 "millionth of a second. SNAPR times shots against it.",
    "microSD card": "The small memory card the Teensy keeps its recordings on.",
    "Micro-USB": "The small flat USB plug the Teensy uses (not USB-C).",
    "Trace": "A thin line of copper on a board that joins two points.",
    "TPU / PETG / PLA / ASA": "3D-printer plastics. TPU is the rubbery one; PETG and ASA stand up to sun and heat "
                              "better than PLA.",
}


def add_glossary(doc, table, words):
    doc.add_heading("Words used in this guide", 1).paragraph_format.page_break_before = True
    table([["Word", "What it means"]] + [[w, GLOSSARY[w]] for w in words], [1.9, 5.0])


def fix_page_breaks(doc):
    """Turn each paragraph that holds only a page break into 'start the next paragraph on a new page'. A full page
    then can't push the break onto a page of its own and leave it blank."""
    from docx.oxml.ns import qn
    body = doc.element.body
    for p in list(body.iterchildren(qn("w:p"))):
        brs = p.findall(".//" + qn("w:br"))
        if not brs or any(b.get(qn("w:type")) != "page" for b in brs) or "".join(p.itertext()).strip():
            continue
        nxt = p.getnext()
        if nxt is None or nxt.tag != qn("w:p"):
            continue
        ppr = nxt.get_or_add_pPr()
        if ppr.find(qn("w:pageBreakBefore")) is None:
            el = ppr.makeelement(qn("w:pageBreakBefore"), {})
            ppr.insert(0, el) if ppr.find(qn("w:pStyle")) is None else ppr.find(qn("w:pStyle")).addnext(el)
        body.remove(p)
