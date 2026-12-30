# SNAPR target radio (Heltec V4, in the target box with a Teensy)

**Drafted Dec 29, 2026. It compiles and one part of it passes a test on the Mac. It has NOT run on a board, and it
has never been connected to a Teensy.** Who does what in that box, and the wires: `firmware/LINK.md`.

This is the first target box's program (`firmware/SnaprTarget`) with the measuring taken out. The Teensy beside it
(`firmware/SnaprEars`) listens to the mics, reads the tilt sensor and works out each hit. This board is the talking
half: LoRa to the bench box, Bluetooth, the GPS's text, the battery and the settings. To the bench box and Range
Book it looks like the first box: the same radio packets (`../SnaprTarget/PROTOCOL.md`), the same Bluetooth name.

Version 1.0.0, so no 0.x file of the first box ever looks newer. Its update file is marked `SNAPR-FW:target2:` and
it calls itself `target2` over Bluetooth, so the first box's update file is refused here, and Range Book's present
"update the target box" refuses this box. Until Range Book knows this kind, load it with the USB-C cable.

Build: `arduino-cli compile --fqbn esp32:esp32:heltec_wifi_lora_32_V4:CDCOnBoot=cdc firmware/SnaprTargetRadio`

## Pins used for the Teensy
| Heltec hole | Use |
|---|---|
| 4 | lines FROM the Teensy (its hole 1). Serial2, 115200 |
| 3 | lines TO the Teensy (its hole 0). Serial2 |
| 6 | HIGH while this board's radio is sending, from just before a packet goes out until it is out (the Teensy's hole 3) |
| 41 | the GPS's once-a-second pulse. It arrives here from the GPS module as before; this program only counts the pulses. The wire to the Teensy's hole 2 hangs on the same hole |
| GND | ground |

Serial is the USB, Serial1 is the GPS (as in the first box), Serial2 is the Teensy. Holes 45, 17 and 18 are not used.

## What it does with each line (`link.h`)
From the Teensy:
- `H`, a hit: packed into the radio's hit packet the way the first box did it (`hitpacket.cpp`), with this board's battery
  reading, then queued: a likely bullet (good fit, on the frame or within 100 mm of it) goes first with 5 tries, the
  rest only when the radio is free. Which mics keep missing is tracked here, as before. A hit with fewer than 3 mics
  is dropped. A made-up test hit (the `test` command) goes to the bench box like a real one.
- `S`, the Teensy's status, 3 times a second: the tilt for the status packet, the live tilt (radio and Bluetooth) and
  `show`; mics whose rest level is wrong (sent as the old "level too close to rest" bits); the count of hits.
  Nothing for 3 s: the Teensy counts as missing, the tilt is reported as not found, and USB says so once.
- `R`, the answer to zero or tipped: printed on USB and passed to the phone if the phone asked. No answer in 3 s
  counts as "didn't work".

To the Teensy:
- `C`, every setting: when one changes here, when the Teensy's status shows it is using others, and every 10 s.
- `G`, which second it is: once for each new second (the second the GPS's text last named plus the pulses counted
  since, so it goes out right after each pulse), and once a second with "no fix" while there is none. More than 3
  pulses with no text from the GPS counts as no fix.
- `X`: `Z` for zero (USB, the bench box's "frame is plumb now", the phone), `K` for tipped, `T x y` for `test X Y`.

## What stays as in the first box
The settings in flash (same layout, so a Heltec taken from the first box keeps its pair number and frame size; the
tilt zero in there is no longer used, the Teensy keeps its own), the send queue and retries, the status every 30 s
then 2 min, the position minutes, pairing, the radio restart when the bench stops answering, Bluetooth for updates
(on for 2 min at power-on, or when asked for by radio) and the live tilt.

The bench box's CRACK UP / DOWN and test mode are answered and otherwise ignored: this box doesn't use them.

USB (115200): `help`, `show` (now also the Teensy's version, whether it is answering, its counts, card, GPS pulse,
damaged lines), `frame`, `temp`, `speed`, `descent`, `limit`, `pair`, `mics`, `zero`, `tipped`, `test X Y`, `bt on|off`,
`status`. Gone: `crack`, `edges`, `radio` (the measuring is on the Teensy).

## Files
| File | What |
|---|---|
| `SnaprTargetRadio.ino` | everything above |
| `hitpacket.h`, `hitpacket.cpp` | the Teensy's hit line into the radio's hit packet, and "likely bullet" |
| `pps.cpp`, `capture.h` | counts the GPS pulses (the shared gps.cpp asks for that under the first box's name) |
| `config.h` | pins, timing, the settings kept in flash |
| `radio.*`, `gps.*`, `ota.*` | the same files as in `SnaprTarget` and `SnaprBench`: keep them identical |
| `link.h`, `link.cpp` | the same files as in `SnaprEars`: keep them identical |
| `test/hitpacket_test.cpp` | Mac test: `cd test && c++ -std=c++17 -O1 -Ifake -I.. hitpacket_test.cpp ../hitpacket.cpp ../link.cpp -o /tmp/h && /tmp/h` |

## Not tested
- Nothing has run on a Heltec. Not tried: Serial2 on holes 4 and 3, the pulse count on 41 with a wire to the Teensy
  on the same hole, hole 6 following the radio, Bluetooth, an update over Bluetooth with the new mark.
- The Mac test covers only the hit packet and "likely bullet". The talk with the Teensy (settings going across, the
  second, zero and tipped, the Teensy going missing and coming back) is checked by reading the code, not by running it.
- It isn't in the shot simulator (`firmware/sim`), which builds the first box's programs.
- `firmware/ship.py` doesn't know this program: it isn't put in Range Book.
