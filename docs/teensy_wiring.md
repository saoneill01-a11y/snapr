# Target box with a Teensy 4.1: wiring plan (Dec 29, 2026)

**Changed Dec 29 (late): Sean chose to wire the box the way it would be built from scratch, so nothing has to be
taken apart and rewired later.** Against the plan he OK'd earlier that day: the tilt sensor moves from the Heltec to
the Teensy, the Teensy works out the hit and stamps it with GPS time, and four signal wires (not three) run between
the boards: the GPS's once-a-second pulse now goes to the Teensy, a new wire tells the Teensy when the radio is
sending, and the old "time mark" wire is gone. Which board does what, and what the boards say to each other:
`firmware/LINK.md`. This new wiring is drawn for him to check; he has not OK'd it yet.

**Still as he OK'd it Dec 29:** wired straight to the Teensy with no board, the power filter in the Teensy's supply
(his idea, as on BLIPR), the four 2.2 nF capacitors fitted from the start. Nothing is built yet. The programs for
both boards are being written (`firmware/SnaprEars` for the Teensy, `firmware/SnaprTargetRadio` for the Heltec);
neither has run on a board. Picture: `img/mock_teensy_wiring.png` (`mockup_teensy_wiring.py`). The case is
`snapr_case_v2.3mf` (not on GitHub yet); the build guide is `Build Guides/SNAPR Target Box Guide (Teensy).docx`.

## Why
The comparator only tells the Heltec the first instant a mic's sound crosses a level. On the first range day sound
through the frame got there ahead of the crack. A Teensy 4.1 can record each mic's whole sound (about 200,000 readings a
second per mic) and pick the crack out by its shape. The Teensy is the measuring board: mics, tilt sensor, the hit
math and the time stamp. The Heltec is the talking board: radio, Bluetooth, the GPS's text, charging, and it keeps
the settings.

## What connects to what
| No. | From | To | Note |
|---|---|---|---|
| 1-4 | Jack tips, mics 1 to 4 | Teensy pins 14, 15, 16, 17 (A0 to A3) | a 1 k resistor in each wire, and 2.2 nF from each of those pins to GND at the Teensy |
| 5 | Teensy 3.3V | Ring lugs of all four jacks | the mics' power now comes from the Teensy, so their signal can't go above what its pins take |
| 6 | Teensy GND | Sleeve lugs of all four jacks | |
| 7 | Button (switched BAT+) | Teensy VIN | no 5 V board; a 22 uH inductor in this wire, then 470 uF + 1 uF from VIN to GND at the Teensy (the power filter) |
| 8 | Battery - | Teensy GND | |
| 9 | Teensy pin 1 (TX1) | Heltec 4 | 1 k resistor; the Teensy's hits and status |
| 10 | Heltec 3 | Teensy pin 0 (RX1) | 1 k resistor; settings, which second it is, commands |
| 11 | Heltec 41 | Teensy pin 2 | 1 k resistor; the GPS's once-a-second pulse. Hole 41 is where the GPS module's pulse already arrives on the Heltec (same row as 3, 4 and 6, between 40 and 42); this wire takes it on to the Teensy |
| 12 | Heltec 6 | Teensy pin 3 | 1 k resistor; high while the Heltec's radio is sending. Teensy hole 3 is clear of the case's holder in the design (2.2 mm above, 1.5 mm below): a small joint underneath |
| 13 | Teensy GND (the corner one, next to 0) | Heltec GND | |
| 14 | Tilt sensor SCL | Teensy pin 24 | |
| 15 | Tilt sensor SDA | Teensy pin 25 | |
| 16 | Tilt sensor VCC | Teensy 3.3V, the hole between 12 and 24 | tight: 1.3 mm underneath to the holder's ledge. Small joint, wire led toward the middle of the board |
| 17 | Tilt sensor GND | the bare ground wire at the G past 13 | |

**No board (Sean, Dec 29):** every wire is soldered straight into the Teensy's hole, and the Teensy sits in a mount that
is part of the case (it has no mounting holes, so the case holds it by its edges). The eight 1 k resistors (four mic
wires, four wires to the Heltec) are soldered into their wires and covered with heat shrink. On the Teensy itself: a 10 uF capacitor across the 3.3V and GND holes
that sit side by side at the VIN end. The four 2.2 nF capacitors go from pins 14 to 17 to GND (the nearest GND hole
is two along from 14, past 13; one way: a short bare wire from that GND hole laid along the four pins, each capacitor
from its pin's hole to that wire; to be tried on the real board). Hole order along that
edge, from the USB end (PJRC's card, seen Dec 29): VIN, GND, 3.3V, 23 ... 17, 16, 15, 14, 13, GND. The other edge
goes GND, 0, 1, 2, 3 ... 12, 3.3V, 24, 25. The board itself prints VIN as "5V". The card also shows the VIN-VUSB pads to cut, on the underside by the USB end ("Cut to separate
VIN from VUSB if using external power").
The Heltec keeps its battery lead, GPS cable and antennas. The tilt sensor's four wires go to the Teensy, about
17 cm each, round the top end of the battery holder and kept away from holes 14 to 17; the sensor still slides into
its slot on the box's left wall. Heltec holes 45, 17 and 18 stay empty (a signal held high on 45 at power-on can
stop the Heltec starting).
Not fitted: the LM339 chip, its socket and the four trigger-level pots.

## Power: no 5 V board
- The Teensy runs straight from the cell (3.4 to 4.2 V) into VIN; its own regulator makes its 3.3 V. PJRC's pinout card
  gives VIN as 3.6 to 5.5 V and 250 mA from the 3.3V pin (seen on the card, Dec 29), so below about 3.6 V (roughly the last quarter of the cell) it
  is outside that range. Range Book already warns at 3.7 V.
- Nothing in the box needs 5 V. The Teensy's pins must never see more than 3.3 V, which is why the mics move to the
  Teensy's 3.3 V.
- BLIPR's worst noise came from its battery holder's step-up converter getting into the Teensy's measuring pins. Here the
  mics go straight into those pins, so leaving the converter out removes that problem instead of filtering it.
- **Power filter (added Dec 29, Sean's idea from BLIPR; picture OK'd by him the same day):** a 22 uH inductor in the red
  wire to the Teensy's VIN, then 470 uF + 1 uF from VIN to GND right at the Teensy: the parts that cured BLIPR's
  conducted noise (Nov 11 and Nov 25). The inductor goes in the Teensy's wire only, after the point where the
  Heltec's own battery lead branches off, so the Heltec's bursts of current don't pass through it.
  Why: on the present box the Heltec's transmitter switching on sets off mics 4 and 2 on every send (measured Dec 29,
  see design.md). The likely cause is the jolt it puts on the battery line, which the mic boards pass into their
  signal; not proven. With the filter the Teensy, and the mics on its 3.3 V, sit behind it. It also holds VIN up
  when the cell is low and the transmitter pulls it down. If instead the mic boards pick the radio up from the air
  at the far end of their cables, no filter at the Teensy removes that: the first recordings beside the radio will
  show which it is.
- The inductor should be a low-resistance one (well under 1 ohm): the Teensy draws about 100 mA, so 0.5 ohm costs
  0.05 V of the cell's range. Sean's inductor reads 0.2 ohm (his meter, 200 ohm range, the probes' own 0.2 taken
  off; Dec 29): about 0.02 V lost, which is fine.
- The 1 k + 2.2 nF on each mic line passes sound up to about 70 kHz and delays every mic by the same 2 millionths of
  a second, so the differences between mics, which are what count, don't change.
- **Cut the two VIN-VUSB pads under the Teensy first** (as on BLIPR, Nov 9). Otherwise plugging in its USB puts 5 V on the
  battery line. After the cut it runs, and can be programmed, only with the box switched on.
- If the cell's last quarter is ever needed: a small 5 V step-up board plus BLIPR's filter (22 uH in its output, 470 uF +
  1 uF across the Teensy's VIN and GND). Not planned.
- Rough draw: Heltec ~100 mA + Teensy ~100 mA: about 15 hours from a 3000 mAh cell.

## Parts
| Part | Have it? |
|---|---|
| Teensy 4.1 | ordered Dec 29 |
| 8 resistors 1 k, 1 capacitor 10 uF, 4 capacitors 2.2 nF, heat shrink | to check in the parts drawer |
| Power filter: 1 inductor 22 uH, 1 capacitor 470 uF (10 V or more), 1 capacitor 1 uF | Sean has all three, left over from BLIPR (Dec 29). From his photos against a ruler, roughly (give or take 1 mm): capacitor (the 10 V one) 6 to 7 mm across and 12 to 13 mm long, inductor 9 to 10 mm long. The inductor is 6.7 mm at its widest by his calipers (Dec 29); the rest is not measured with calipers |
| A Teensy WITHOUT pins soldered on is the easier one to wire this way | to check when it arrives |
| microSD card, 32 GB (BLIPR: a 32 GB A1 card worked, an 8 GB one wasn't read; Sean's Samsung 8 GB Class 2 card is probably that one, and the slowest kind) | optional, for keeping recordings |
| Hookup wire, 4 jacks, button, 18650 and holder, tilt sensor | as in the box now, or spares |
| A second Heltec V4 with GPS, button and holder | only if the present target box is to stay in one piece |

## Not decided / not done
- The programs: `firmware/SnaprEars` (Teensy: records, finds the crack, reads the tilt sensor, works out the hit)
  and `firmware/SnaprTargetRadio` (Heltec: radio, Bluetooth, GPS text, settings) are being written Dec 29; neither
  has run on a board.
- Teensy hole 3 (the radio-sending wire): clear in the case design (checked Dec 29: 2.2 mm above the board, 1.5 mm
  below, to the ledge under 4 to 7), not yet on a printed box. Holes 3, the 3.3V by 12 and VIN have the least room:
  look at those three first at the dry fit. If 3 doesn't work on the real print, 9 is next; the program's pin is one line.
- Whether the Teensy's 3.3V hole between 12 and 24 can really be soldered with the holder that close (1.3 mm
  underneath, from the case design, not a print): look at it first at the dry fit.
- Whether pins 14 to 17 are the best four for reading two mics at the same instant: to confirm when the program is
  written (they are next to each other, so a change would be small).
- Whether the 1 k + 2.2 nF on each mic line is right for the mic boards: to try on the bench with one mic first.
- Whether the power filter removes the radio's blip: to see in the Teensy's first recordings beside the Heltec's
  radio (with and without it, if it's easy to bridge).
- Room in the case for the 470 uF capacitor and the inductor: checked in the case design with Sean's part sizes
  (Dec 29); not on a print.
- A first try before the lid goes on: one mic plugged in, a clap (the program has to exist first).
