# The Teensy target box: which board does what, and how they talk

Decided Dec 29, 2026 (Sean: wire it once, the way it would be built from scratch). Nothing is built yet; both
programs compile and pass Mac tests, neither has run on a board.

## Which board does what
| Job | Board | Program |
|---|---|---|
| Listen to the four mics, 100,000 readings a second each | Teensy 4.1 | `firmware/SnaprEars` |
| Find the crack in each mic's sound | Teensy | |
| Read the tilt sensor (GY-521) | Teensy | |
| Work out where the bullet went | Teensy | |
| Stamp the shot with GPS time (from the GPS's once-a-second pulse) | Teensy | |
| Keep recordings on the memory card | Teensy | |
| LoRa radio to the bench box | Heltec V4 | `firmware/SnaprTargetRadio` |
| Bluetooth (firmware updates, live tilt) | Heltec | |
| Read the GPS's text: which second it is, where the box is | Heltec | |
| Charge the battery, read its voltage | Heltec | |
| Keep the settings (frame size, bullet speed ...) and hand them to the Teensy | Heltec | |

The bench box and Range Book don't change: the Heltec sends the same radio packets as the first target box
(`SnaprTarget/PROTOCOL.md`), built from what the Teensy tells it.

## The wires between the boards
Every signal wire has a 1 k resistor in it.

| Teensy hole | Heltec hole | Carries |
|---|---|---|
| 1 (TX1) | 4 | lines from the Teensy: hits, status |
| 0 (RX1) | 3 | lines to the Teensy: settings, which second it is, commands |
| 2 | 41 | the GPS's pulse, once a second. Hole 41 is where the GPS module's pulse already arrives on the Heltec; this wire takes it on to the Teensy |
| 3 | 6 | HIGH while the Heltec's radio is sending (from just before a packet goes out until it is out) |
| G (the corner one, next to 0) | GND | ground |

Heltec 45, 17 and 18 stay empty. The tilt sensor is on the Teensy: SCL to 24, SDA to 25, VCC to the 3.3V hole
between 12 and 24, GND to the ground wire.

Teensy hole 3 is clear of the case's holder in the design (checked Dec 29: 2.2 mm above the board, 1.5 mm below);
not yet tried on a printed box. The program's pin for it is one line (`PIN_RADIO_BUSY`).

## The lines (firmware/SnaprEars/link.h, the same file in both programs)
115200 baud, text, one line each: `$<letter>,<fields>*<check>`. A line with a wrong check is dropped and never
asked for again.

Teensy to Heltec:
- `H` a hit: number, x, y (mm from the frame's middle), which mics, fit, tilt at the shot, each mic's time after the
  earliest, pulse length, GPS time of the crossing, flags. Sent once. The Heltec packs it into the radio's hit packet
  and decides "likely bullet" (fast lane) or not, as before.
- `S` status, 3 times a second: version, tilt (found, zeroed, lean, roll, sway), mics whose rest level is wrong,
  counts, card, GPS pulse seen, and the check sum of the settings it is using.
- `R` the answer to a command.

Heltec to Teensy:
- `C` all the settings. Sent whenever the Teensy's status shows a different check sum, and every 10 s.
- `G` which second it is, once a second: the UTC second the GPS's latest pulse started. The Heltec sends it as soon
  as its own count of pulses moves on (the last text's second plus the pulses since), so it usually arrives a moment
  after the pulse; with no fix it sends `G,0,...`. The Teensy times the pulse itself on hole 2 and takes the highest
  of the last 5 "second minus its own pulse count" readings, the same cure for a late line as in gps.cpp; it gives
  no time until it has had three lines, or after a missed pulse.
- `X` a command: `Z` zero the tilt (frame is plumb now), `K` frame is tipped back now, `T` send a made-up hit.
  A made-up hit comes back as an `H` with its made-up flag set and goes on to the bench box by radio like a real
  one (the radio's hit packet has no bit for it), so the whole chain can be tried without a gun.

## Who keeps what
- The Heltec keeps the settings in its flash, as now. The Teensy keeps none of them: it uses what the last `C` said,
  and reports no hits until it has had one.
- The Teensy keeps the tilt sensor's zero and facing in its own memory (EEPROM), because the sensor is on it.

## Time
The Teensy samples the GPS pulse on the same timer as the mics, so a pulse is placed to within one sample (10
millionths of a second) and the mics need no second clock. It counts samples between pulses to know its own clock's
error. A hit's time is the second its pulse started plus the samples since, turned into microseconds.

## What is not done
- Neither program has run on a board.
- Range Book can't update either of these over Bluetooth yet: the Heltec's update file is marked for this box
  (`SNAPR-FW:target2:`) so the first box's file can't be put on it by mistake, and Range Book doesn't offer that
  kind yet. The Teensy is loaded with its USB cable.
- A second shot inside the echoes of another is recorded but not reported as a hit of its own.
