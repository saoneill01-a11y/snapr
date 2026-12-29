# SNAPR ears (Teensy 4.1)

**First version, Dec 29, 2026: it compiles for the Teensy 4.1 and its crack finder passes a test on the Mac. It has NOT
run on a board** (written before the Teensy arrived). Wiring: `docs/teensy_wiring.md`.

What it does now: it is a recorder. It reads the four mics 100,000 times a second each, and when one leaves its rest
level it keeps 3 ms from before and 15 ms from after, for all four. For each mic it then finds where the big, steep move
(the crack) starts, and also when the old trigger level was first passed, so the two can be compared. Each event is
printed on USB, saved on the microSD card (`/ears/e00001.bin`, ...) and sent as one draft line on Serial1.

The hit position is still worked out by the Heltec's own program. The link to it (Serial1 and the time mark on pin 2)
is a draft that nothing reads yet.

| File | What |
|---|---|
| `SnaprEars.ino` | sampling, the trigger, the card, the USB commands |
| `onset.h`, `onset.cpp` | finds the crack in one mic's recording; plain C++ |
| `test/onset_test.cpp` | Mac test with made-up cracks: `c++ -std=c++17 -O1 -I.. onset_test.cpp ../onset.cpp -o /tmp/t && /tmp/t` |
| `../../tools/ears/show.py` | draws a recording (`.bin` from the card, or the text from `dump`); `--demo` makes a made-up one |

Build: `arduino-cli compile --fqbn teensy:avr:teensy41 firmware/SnaprEars` (USB type Serial).

USB (115200): `show` (rates, rest levels), `live` (levels twice a second), `thr N` (trigger level in counts from rest;
273 = 0.22 V), `rec` (record now, without a bang), `dump` (the last recording as text).

## First things to check on the real board
1. `show`: how long one sample takes. If it is more than 55 % of the time between samples the program lowers the rate by
   itself and says so; then the rate, or 10-bit readings, need another look.
2. Rest levels: about 1.65 V on each mic that is plugged in.
3. A clap near one mic: an event, the nearest mic first, the others later by about what the frame size gives
   (the same check as the target box's clap test, Dec 15).
4. `dump` or the card file through `tools/ears/show.py`: does the picture look like a clap.

## Known limits of this version
- An edge that runs off the scale is only a sample or two long at this rate: the test finds such cracks within about
  7 millionths of a second, others within about 3.
- A wiggle ahead of the crack that is more than half the crack's own size would be taken for the crack.
- The trigger level is fixed in the program (`thr` changes it until power-off); nothing is kept in memory yet.
- Draft line on Serial1: `E,event,t1,t2,t3,t4,size1..4,dir1..4,mark` (each mic's start in 0.1 us after the earliest, -1 =
  none; size in counts; dir +1 up / -1 down; mark = us from the time mark's edge to the earliest start).
