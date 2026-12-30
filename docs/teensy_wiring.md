# Target box with a Teensy 4.1: wiring plan (Dec 29, 2026)

**Sean OK'd the wiring Dec 29 (wired straight to the Teensy, no board), and later that day the picture with the
power filter in the Teensy's supply (his idea, as on BLIPR) and the four 2.2 nF capacitors fitted from the start.
Nothing is built yet. A first Teensy program exists (`firmware/SnaprEars`, a recorder; compiles, not run on a
board).** Picture: `img/mock_teensy_wiring.png`
(`mockup_teensy_wiring.py`). The case for it is a separate concept (3D design, not in this repository).

## Why
The comparator only tells the Heltec the first instant a mic's sound crosses a level. On the first range day sound
through the frame got there ahead of the crack. A Teensy 4.1 can record each mic's whole sound (about 200,000 readings a
second per mic) and pick the crack out by its shape. Same split as BLIPR: the Teensy listens, the Heltec does the radio,
GPS, tilt sensor and Bluetooth.

## What connects to what
| No. | From | To | Note |
|---|---|---|---|
| 1-4 | Jack tips, mics 1 to 4 | Teensy pins 14, 15, 16, 17 (A0 to A3) | a 1 k resistor in each wire, and 2.2 nF from each of those pins to GND at the Teensy |
| 5 | Teensy 3.3V | Ring lugs of all four jacks | the mics' power now comes from the Teensy, so their signal can't go above what its pins take |
| 6 | Teensy GND | Sleeve lugs of all four jacks | |
| 7 | Button (switched BAT+) | Teensy VIN | no 5 V board; a 22 uH inductor in this wire, then 470 uF + 1 uF from VIN to GND at the Teensy (the power filter) |
| 8 | Battery - | Teensy GND | |
| 9 | Teensy pin 1 (TX1) | Heltec 4 | 1 k resistor; the Teensy's results |
| 10 | Heltec 3 | Teensy pin 0 (RX1) | 1 k resistor; settings |
| 11 | Teensy pin 2 | Heltec 6 | 1 k resistor; a pulse the Heltec times against GPS, so a hit still gets its GPS time |
| 12 | Teensy GND | Heltec GND | |

**No board (Sean, Dec 29):** every wire is soldered straight into the Teensy's hole, and the Teensy sits in a mount that
is part of the case (it has no mounting holes, so the case holds it by its edges). The seven 1 k resistors are soldered
into their wires and covered with heat shrink. On the Teensy itself: a 10 uF capacitor across the 3.3V and GND holes
that sit side by side at the VIN end. The four 2.2 nF capacitors go from pins 14 to 17 to GND (the nearest GND hole
is two along from 14, past 13; one way: a short bare wire from that GND hole laid along the four pins, each capacitor
from its pin's hole to that wire; to be tried on the real board). Hole order along that
edge, from the USB end (PJRC's card, seen Dec 29): VIN, GND, 3.3V, 23 ... 17, 16, 15, 14, 13, GND. The other edge
starts GND, 0, 1, 2. The card also shows the VIN-VUSB pads to cut, on the underside by the USB end ("Cut to separate
VIN from VUSB if using external power").
The Heltec keeps its battery lead, GPS cable, tilt sensor (17, 18)
and antennas. Heltec hole 45 stays empty (a signal held high there at power-on can stop the Heltec starting).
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
| 7 resistors 1 k, 1 capacitor 10 uF, 4 capacitors 2.2 nF, heat shrink | to check in the parts drawer |
| Power filter: 1 inductor 22 uH, 1 capacitor 470 uF (10 V or more), 1 capacitor 1 uF | Sean has all three, left over from BLIPR (Dec 29). From his photos against a ruler, roughly (give or take 1 mm): capacitor (the 10 V one) 6 to 7 mm across and 12 to 13 mm long, inductor 9 to 10 mm long. The inductor is 6.7 mm at its widest by his calipers (Dec 29); the rest is not measured with calipers |
| A Teensy WITHOUT pins soldered on is the easier one to wire this way | to check when it arrives |
| microSD card, 32 GB (BLIPR: a 32 GB A1 card worked, an 8 GB one wasn't read; Sean's Samsung 8 GB Class 2 card is probably that one, and the slowest kind) | optional, for keeping recordings |
| Hookup wire, 4 jacks, button, 18650 and holder, tilt sensor | as in the box now, or spares |
| A second Heltec V4 with GPS, button and holder | only if the present target box is to stay in one piece |

## Not decided / not done
- The Teensy program: a first version records and finds the crack (`firmware/SnaprEars`); not run on a board. The
  Heltec's side of the link: not written.
- Whether pins 14 to 17 are the best four for reading two mics at the same instant: to confirm when the program is
  written (they are next to each other, so a change would be small).
- Whether the 1 k + 2.2 nF on each mic line is right for the mic boards: to try on the bench with one mic first.
- Whether the power filter removes the radio's blip: to see in the Teensy's first recordings beside the Heltec's
  radio (with and without it, if it's easy to bridge).
- Room in the case for the 470 uF capacitor (a can about 8 to 10 mm across) and the inductor near the Teensy's VIN
  end: the case design has to be told.
- A first try before the lid goes on: one mic plugged in, a clap (the program has to exist first).
