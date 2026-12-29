# SNAPR radio packets (target box <-> bench box), version 1

LoRa 915 MHz, SF9, 500 kHz, coding 4/5, sync word 0x12 (private). Little-endian, packed, no padding.
Every packet starts with the same 7-byte header; a box ignores packets whose `pairId` isn't its own.

| Field | Type | Notes |
|---|---|---|
| magic | u8 | 0x53 ('S') |
| version | u8 | 1 |
| type | char | 'H' hit, 'S' status, 'P' position (target -> bench); 'A' ack, 'C' config, 'M' mic positions, 'N' new pair number (bench -> target) |
| pairId | u16 | shared by a target box and its bench box (bench command `PAIR N` changes both; `pair N` on the target's USB) |
| seq | u16 | counts up per packet sent; an ack carries the seq it answers |

## 'H' hit (target -> bench, 39 bytes): sent up to 3 times until acked (one at a time)
| Field | Type | Notes |
|---|---|---|
| xMm, yMm | i16, i16 | where the bullet crossed the mic plane, mm from the frame center; x right, y up, as the shooter sees the frame (= paper coordinates; the frame's roll is NOT taken out) |
| flags | u8 | bits 0-3 mics that fired (bit 0 = mic 1); bit 4 bad fit (4 mics, misfit > 15 us); bit 5 solved on 3 mics; bit 6 frame lean used; bit 7 GPS time valid |
| rmsTenthUs | u16 | leftover misfit, 0.1 us (0 with 3 mics) |
| leanCdeg, rollCdeg | i16, i16 | frame tilt at the shot, 0.01 deg; lean + = top back, roll + = clockwise |
| swayTenthDeg | u8 | lean range over the last 4 s, 0.1 deg |
| dtQuarterUs[4] | u16 x 4 | each mic's arrival after the earliest, 0.25 us; 0xFFFF = didn't fire (raw data, so the bench/Range Book can re-solve) |
| pulseUs | u16 | median comparator pulse, us (crack short; long = blast, ignored) |
| utcSecOfDay | u32 | GPS: UTC second the bullet crossed the plane; 0xFFFFFFFF = no GPS |
| usIntoSec | u32 | GPS: microseconds into that second |
| batteryMv | u16 | |

### Test mode "every crossing" (0.6.0)
Switched on with config command 7 (off: 8; bench `EDGES ON` / `EDGES OFF`, target USB `edges on` / `edges off`; kept in
flash under its own key "edges"; status `flags` bit 5). A hit packet then has a tail right behind the 39 bytes: 4 counts
(mic 1 to 4, at most 6 each), then that many 3-byte entries for mic 1, mic 2, mic 3, mic 4: `startHalfUs` u16 (after the
event's first edge, 0.5 us) and `pulse4Us` u8 (how long the signal stayed across the trigger level, in 4 us steps; 0 = it
hadn't ended inside the window, 255 = 1020 us or more). Every crossing inside the 8 ms window is listed, the first one too.
In this mode the target always waits out the whole window. Up to 115 bytes, about 160 ms on air instead of 67.

## 'S' status (target -> bench, 36 bytes): every 30 s for the first 5 min, then every 2 min; also after a config and when a mic starts or stops missing shots; not acked
batteryMv u16, leanCdeg i16, rollCdeg i16, swayTenthDeg u8, flags u8 (bit 0 tilt sensor found, bit 1 tilt zeroed,
bit 2 GPS fix, bit 3 mic positions from a photo, bit 4 Bluetooth on for an update), sats u8, micDead u8 (bits 0-3: missed the last 3 shots the others heard), micRestLow u8 (bits 0-3:
comparator LOW at rest = trigger level too close), frameWMm u16, frameHMm u16, tempTenthC i16, speedFps u16,
shots u16, uptimeS u32, chipTempC i8 (inside the box, not the air), fw u8 x 3 (firmware version, e.g. 0 5 0; added Dec 15, older targets send 33 bytes without it).

## 'P' position (target -> bench, 60 bytes): 0.3 s after each status, once the GPS has a whole minute; not acked (Dec 13)
The target's GPS position averaged over each UTC minute (fixes with HDOP <= 2.5, at least 20 in the minute), its last
up to 4 minutes, newest first, so a lost packet costs nothing. `count` u8, then 4 x { `minute` u16 (UTC minute of the
day, 0-1439), `lat` i32 and `lon` i32 (1e-7 deg), `altDm` i16 (0.1 m), `n` u8 (fixes averaged) }. A minute more than
20 m from the one before means the box was moved: both boxes drop the older minutes. The bench box averages its own
position the same way and compares only the minutes both have (gps.h, design.md "GPS distance to the target").

## 'A' ack (bench -> target, 7 bytes)
Header only; `seq` = the hit received. The target also acks a config with an 'A'.

## 'C' config (bench -> target, 19 bytes): settings from Range Book; saved in flash
| Field | Type | "Leave as is" value |
|---|---|---|
| frameWMm, frameHMm | u16, u16 | 0 (mic 1 to mic 2, mic 1 to mic 3, center to center) |
| tempTenthC | i16 | -32768 |
| speedFps | u16 | 0 (bullet speed AT THE TARGET: Range Book from BLIPR's speed and the BC) |
| descentCdeg | i16 | -32768 (bullet's downward angle at the target, from Range Book's drop table) |
| limitFt | u8 | 255 (ignore hits farther than this from the center; 0 = no limit) |
| command | u8 | 0 none; 1 = zero the tilt (the frame is plumb now); 2 = crack UP, 3 = crack DOWN, 4 = Bluetooth on for 10 min (firmware update, see `../SnaprBench/PROTOCOL.md`), 5 = Bluetooth off, 6 = the frame is tipped straight back right now (2 to 25 degrees, after a zero): learn which way the box faces (fw 0.5.2) (crack is kept in flash; same wiring, the pots set above or below rest) |

Mic positions ('M', bench -> target, acked like a config; Dec 11): `on` u8 (1 = use these, 0 = back to the frame
rectangle), then mic 1-4 x and y, i16 mm from the frame center, x right and y up as seen from the bench. Kept in flash
(key "m"). Status `flags` bit 3 = mic positions from a photo in use.

New pair number ('N', bench -> target, 9 bytes; target fw 0.5.1, Dec 15): `newPair` u16, 1-65535. Sent and acked under the OLD
number. The target changes first and keeps answering repeats under the old number until it's switched off; the bench box
changes only when it gets the ack, so a lost ack can't split them up (send it again).

## What the bench box / Range Book does with it
- Ack hits; drop repeats (same seq).
- Keep a hit only if its GPS time is within a few ms of BLIPR's shot time plus the expected time of flight
  (neighbors' bullets); without GPS, the arrival time of the LoRa packet (~50 ms late) is a rough check.
- Apply the calibration-shot offset (and the frame roll, for sight corrections) before plotting.
- Time of flight = GPS crossing time - shot time (bench mic, corrected for its distance from the muzzle).

## 'L' live tilt on/off (bench -> target) and 'T' live tilt (target -> bench), fw 0.5.3
Not acked. `L`: header, `on` u8 (1 keep sending, 0 stop now). `T`: header, `leanCdeg` i16, `rollCdeg` i16 (0.01 deg), `swayTenthDeg` u8,
`flags` u8 (bit 0 sensor found, bit 1 zeroed); every 350 ms while on. The target stops by itself 10 s after the last `L`, then sends
one normal status.

## Tilt over the target's own Bluetooth (fw 0.5.4)
For a phone standing at the target. Service `bac90010-31a3-4253-8e7f-46e05b0e1f96` (on for 2 min after the box is switched on, longer
while a phone is connected, see `../SnaprBench/PROTOCOL.md` "Firmware update"), characteristic
`bac90008-31a3-4253-8e7f-46e05b0e1f96` (read, write, notify). Write `ON`: `{"tl":[lean,roll,sway,flags]}` every 200 ms (degrees; flags
bit 0 sensor found, bit 1 zeroed) until `OFF` or the phone leaves. `ZERO` answers `{"zero":1}` (0 = no sensor), `TIPPED` answers
`{"tipped":1}` (0 = not zeroed, or not tipped 2 to 25 degrees).
