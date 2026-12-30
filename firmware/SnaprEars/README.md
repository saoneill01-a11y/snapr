# SNAPR ears (Teensy 4.1): the measuring board of the Teensy target box

**Version 0.3.0, Dec 29, 2026: it compiles for the Teensy 4.1 and every part of it passes a test on the Mac. It has
NOT run on a board** (written before the Teensy arrived). Wiring: `docs/teensy_wiring.md`. Which board does what and
the lines between them: `firmware/LINK.md`. The Heltec's program for the same box: `firmware/SnaprTargetRadio`.

What it does:
- reads the four mics 100,000 times a second each, and never stops listening (`catcher.cpp`): a recording runs on
  for as long as the mics stay loud, recordings wait in memory, a slow card only means some aren't saved
- finds where the crack starts in each mic's sound (`onset.cpp`)
- reads the tilt sensor (`tiltsense.cpp`; SCL on 24, SDA on 25)
- works out where the bullet went (`hit.cpp`, with the first target box's own hit math, `solver.cpp`), with the
  first box's rules: fewer than 3 mics is no shot, a sound that stays loud too long is a blast, the math must settle,
  the hit must be inside the distance limit
- stamps the hit with GPS time (`pulseclock.cpp`): the GPS's once-a-second pulse comes in on pin 2 and is read in the
  same interrupt as the mics; the Heltec says which second it is
- marks every sample taken while the Heltec's radio was sending (pin 3), so a recording shows it
- sends the hit to the Heltec (`link.cpp`, pin 1 out, pin 0 in), prints everything on USB, saves each recording on the
  card (`/ears/e00001.bin`, ...)

| File | What |
|---|---|
| `SnaprEars.ino` | sampling, the card, the link, the USB commands |
| `catcher.h/.cpp` | the trigger and the recording into slots, one sample at a time |
| `onset.h/.cpp` | finds the crack in one mic's recording |
| `hit.h/.cpp` | from a recording to a hit; also makes up a recording for `test` |
| `solver.h/.cpp`, `tilt_math.h` | the first target box's hit math and tilt sums (the same files as in `SnaprTarget`) |
| `pulseclock.h/.cpp` | GPS time for a sample |
| `link.h/.cpp` | the lines to and from the Heltec (the same files as in `SnaprTargetRadio`) |
| `tiltsense.h/.cpp` | the tilt sensor on the Teensy |
| `test/*.cpp` | Mac tests, one per part plus `chain_test.cpp` for all of it together; the command is at the top of each |
| `../../tools/ears/show.py` | draws a recording (`.bin` from the card, or the text from `dump`); several files = the parts of one long bang, end to end; a gray band = the radio was sending |

Build: `arduino-cli compile --fqbn teensy:avr:teensy41 firmware/SnaprEars` (USB type Serial).

USB (115200): `show` (rates, rest levels, tilt, GPS pulse and time, whether the Heltec is talking, the settings),
`live` (levels and tilt twice a second), `thr N` (trigger level in counts from rest; 273 = 0.22 V), `rec` (record now,
without a bang), `dump` (the last recording as text), `test X Y` (a made-up bullet through X, Y inches: the whole
chain from sound to hit, sent on to the Heltec), `zero` (the frame is plumb now), `tipped` (the frame is tipped
straight back now).

A Teensy on its own (no Heltec) works for trying the mics: it uses stand-in settings (24 x 36 in, 2600 fps) and prints
hits on USB, but sends none on until the Heltec has given it the real settings.

## What the Mac tests show (made-up sound, not real shots)
- `hit_test`: 675 made-up bullets across the frame, three speeds, three leans, quiet to off the scale: every one a
  hit, average miss 0.36 mm, worst 1.3 mm. Two mics only, a long blast and a bullet beyond the limit are refused.
- `chain_test`: 8 shots in a stream of samples with GPS pulses on a clock 30 parts in a million fast: 8 hits, worst
  miss 0.5 mm, every GPS time right to 2 millionths of a second, every hit line read back unchanged.
- `pulseclock_test`: 1,120 moments stamped over a minute across midnight, with late lines and a missed pulse: no
  wrong second; after a missed pulse or with fewer than three lines it says "can't say" instead of guessing.
- `catcher_test`: 351 bangs in 60 s with a slow card: none unheard. `link_test`: every damaged line is thrown away.

## First things to check on the real board
1. `show`: how long one sample takes. If it is more than 55 % of the time between samples the program lowers the rate by
   itself and says so; then the rate, or 10-bit readings, need another look.
2. Rest levels: about 1.65 V on each mic that is plugged in.
3. A clap near one mic: an event, the nearest mic first, the others later by about what the frame size gives.
4. `test 2 3`: comes out at 2.00, 3.00 and, with the Heltec wired, shows up as a hit at the bench.
5. The tilt sensor: `show` says found; tip the board, `live` shows the lean move.
6. With the Heltec and its GPS: `show` says the pulse is arriving and gives the UTC time.
7. `dump` or the card file through `tools/ears/show.py`: does the picture look like a clap.

## Known limits of this version
- Nothing has run on a board. The numbers above are from made-up sound.
- The GPS pulse is placed to the nearest sample: 10 millionths of a second.
- The "blast" rule and the trigger level are the first box's, carried over; real recordings will show whether they suit.
- A second bang inside the ringing of the first is in the recording, but it is only flagged on USB ("maybe another
  bang"); it is not worked out as a hit of its own.
- An edge that runs off the scale is only a sample or two long at this rate: such cracks are found within about
  7 millionths of a second, others within about 3.
- A wiggle ahead of the crack that is more than half the crack's own size would be taken for the crack.
- The trigger level is fixed in the program (`thr` changes it until power-off).
- How long a real card write takes, and whether writing puts noise on the mics, is not measured.
