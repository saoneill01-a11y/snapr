# SNAPR bench box Bluetooth API (version 0.1, drafted Dec 8, 2026, not yet run on hardware)

Same style as BLIPR's (`rangebook-blipr/firmware/PROTOCOL.md`): one BLE service, UTF-8 JSON / text, MTU 185.
Device name **RB SNAPR n**, n = the pair number (fw 0.5.1; plain "RB SNAPR" before); find it by the service UUID. Positions are **always mm** on the wire, times in us.
Status is longer than one notification: if a notification doesn't parse, read the characteristic (as for BLIPR).
The radio link between the bench box and the target box is in `../SnaprTarget/PROTOCOL.md`.

| Characteristic | UUID | Properties | Contents |
|---|---|---|---|
| Service | `bac90001-31a3-4253-8e7f-46e05b0e1f96` | | |
| Hit | `bac90002-31a3-4253-8e7f-46e05b0e1f96` | read, notify | one JSON per hit |
| Status | `bac90003-31a3-4253-8e7f-46e05b0e1f96` | read, notify (every 2 s, and when the target reports) | bench + target health |
| Command | `bac90004-31a3-4253-8e7f-46e05b0e1f96` | write, write without response | a text command |
| Shot | `bac90005-31a3-4253-8e7f-46e05b0e1f96` | read, notify | the bench mic heard a shot go off |
| Update | `bac90007-31a3-4253-8e7f-46e05b0e1f96` | read, write, write without response | firmware update (fw 0.5.0, below) |

## Hit
```json
{"n":12,"x":-31,"y":48,"m":15,"f":1.8,"bad":0,"m3":0,"ln":0.42,"rl":-0.10,"sw":0.3,"dt":[0.00,212.25,388.50,601.75],"pw":95,"tof":131250,"s":12,"b":"1a2b3c4d"}
```
- `n` hit number since the bench box was switched on, `b` its boot id: hits are unique by (`b`, `n`).
- `x`, `y` mm from the frame center where the bullet crossed, x right, y up as the shooter sees it. The frame's
  roll and the calibration-shot offset are NOT taken out: Range Book does that.
- `m` mics that heard it (bits, 15 = all four), `f` fit (us; small is good), `bad` 1 = poor fit (show it grayed),
  `m3` 1 = only 3 mics (less sure, especially for misses), `ln`/`rl`/`sw` frame lean, roll and sway (deg),
  `dt` each mic's arrival after the first (us, `null` = didn't hear it), `pw` comparator pulse (us).
- `tof` time of flight (us) from the bench mic's shot `s` to the bullet crossing the frame, both on GPS time.
  The bench mic is a little in front of or behind the muzzle: Range Book corrects with the distance the shooter
  types in (sound ~0.9 ms per foot). Without GPS on both boxes there is no `tof`; instead `ago` = ms from the bench
  shot `s` to the hit arriving by radio (~50-100 ms more than the time of flight; enough to match the shot).
- Neither means the hit was the shooter's own bullet: Range Book keeps it only if BLIPR saw a shot at the right time.
- `"test":1`: a made-up hit from `TEST`.

## Shot
```json
{"n":12,"gs":51234,"gus":482113,"pw":2400,"b":"1a2b3c4d"}
```
`n` bench shot number, `gs`/`gus` GPS time (UTC second of the day, us into it; missing without a GPS fix), `pw`
comparator pulse (us). Every loud bang counts, including a neighbor's shot: Range Book matches against BLIPR.

## Status
```json
{"bat":3950,"gps":1,"sat":9,"pair":1,"shots":12,"hits":12,"low":0,"fw":"0.3.0","b":"1a2b3c4d","crack":"up",
 "t":{"age":4,"rssi":-92,"bat":3880,"ln":0.40,"rl":-0.12,"sw":0.2,"tilt":3,"gps":1,"sat":8,"dead":0,"low":0,
      "w":914,"h":914,"temp":15.0,"spd":2600,"shots":12,"up":1800,"mics":0,"fw":"0.5.0","bt":0},
 "gd":{"n":8,"bm":9,"tm":8,"m":321.9,"pm":2.4,"dz":1.8,"age":12}}
```
Bench: `bat` mV, `gps` fix, `sat` satellites, `pair` id, `low` 1 = bench mic level too close to rest (turn its pot
up; with crack DOWN, down), `crack` "up" or "down" (see `CRACK`). `t` the target's last report (every 30 s for its first 5 min, then every 2 min; missing until one arrives): `age` s since, `rssi` signal (dBm),
`tilt` bit 0 sensor found, bit 1 zeroed; `dead` mics (bits) that missed the last 3 shots; `low` mics whose level is
too close to rest; `w`/`h` frame (mm), `temp` C, `spd` bullet speed at the target (fps), `up` target uptime (s), `fw` the target's firmware and `bt` 1 = its Bluetooth is on (both missing if the target is older than 0.5.0). `rr` (bench 0.5.7; its own at the top level, the target's inside `t`) = how often that box restarted its own radio since power-on because its packets went unanswered.
`gd` GPS distance to the target (fw 0.4.0, Dec 13): `n` minutes both boxes averaged (0 = no distance yet; then only
`bm`/`tm`, the minutes each box has), `m` horizontal distance bench box to target box (meters), `pm` +/- (meters: two
standard errors of the minute-by-minute distances plus 1 m for what the two GPSes don't share; at least 8 m until 3
minutes), `dz` how much higher the target box is (m, GPS height: rough), `age` s since the target's last position.
Best after ~10 minutes with both boxes still. After a `SET`/`ZERO`, Status also sends `{"cfg":"ok"}` or `{"cfg":"no answer"}` once.

## Commands
| Command | Effect |
|---|---|
| `SET w=914 h=914 temp=15 speed=2600 descent=0.10 limit=8` | any of these, sent to the target by radio and kept in its flash: frame mic spacing (mm, center to center), air temp (C), bullet speed AT THE TARGET (fps, from BLIPR's speed and the BC), bullet's descent angle (deg), ignore hits farther than this from the center (ft, 0 = no limit) |
| `ZERO` | the frame is plumb now: the target stores its tilt zero |
| `TIPPED` | the frame is tipped straight back right now, top away from the shooter, 2 to 25 degrees, after a `ZERO` (fw 0.5.2 on both): config command 6; the target learns which way its box faces on the pipe and keeps it in flash. The next status then shows the tip as `ln` (plus) with `rl` near 0; if it doesn't, the frame wasn't tipped enough or wasn't zeroed. Needed once, and again if the box is turned on its pipe |
| `LEVEL ON` / `LEVEL OFF` | live tilt while plumbing the frame (fw 0.5.3 on both): the target sends lean and roll about 3 times a second (radio packets 'L' and 'T') and Status sends `{"tl":[lean,roll,sway,flags]}` for each (degrees; flags bit 0 sensor found, bit 1 zeroed). Repeat `ON` every 4 s or so while you want it: 12 s without one and the bench box stops it; the target also stops by itself 10 s after it last heard the bench box, then sends one normal status |
| `MICS x1 y1 x2 y2 x3 y3 x4 y4` / `MICS OFF` | mic positions measured from a photo (fw 0.3.0, Dec 11; Range Book's marker caps): mm from the frame center, x right, y up as seen from the bench, mic 1 to 4 (1 top left, 2 top right, 3 bottom left, 4 bottom right). Sent to the target by radio (packet 'M', answered by `{"cfg":...}`) and kept in its flash; the target then solves with these instead of the `w` x `h` rectangle (`w`/`h` are kept but not used). `MICS OFF` goes back to the rectangle. The target's status says which: `"mics":1` = from a photo |
| `EDGES ON` / `EDGES OFF` | test mode at the target (fw 0.6.0, both boxes): config command 7/8, answered by `{"cfg":...}`, kept in the target's flash; the status has `t.ev` 1 while it's on. Each hit then also has `"e":[[start,lasted,start,lasted,...],[...],[...],[...]]`: for mic 1 to 4, every time its signal crossed the trigger level inside the 8 ms window (whole us after the event's first edge, and how long it stayed across; lasted 0 = hadn't ended, 1020 = that or more). A mic's first entry is its `dt`. A hit that would pass about 500 characters leaves the last crossings out. |
| `CRACK UP` / `CRACK DOWN` | which way the mics' signal jumps on a crack (fw 0.2.0, Dec 10). Sets this box and sends it to the target (config command 2/3, answered by `{"cfg":...}`); both keep it in flash. UP (default): every pot set a little ABOVE its mic's rest level. DOWN: a little BELOW. Same wiring either way |
| `TARGET BT ON` / `TARGET BT OFF` | the target box's Bluetooth, for a firmware update (fw 0.5.0): config command 4/5 by radio, answered by `{"cfg":...}`; then the target's status says `"bt":1`. It goes off by itself after 10 min without a phone |
| `PAIR 3` | new pair number, 1-65535, for BOTH boxes (fw 0.5.1 on both): asks the target by radio (packet 'N') and changes its own only when the target has answered. `{"cfg":"ok"}` = both changed, `"no answer"` = this box kept its number (send it again). Both Bluetooth names follow |
| `PAIR 3 BENCH` | only this box: for a target that already has the number, or a replacement box |
| `STATUS` | send status now |
| `GPS` (USB) | fix, satellites, data and PPS counts, this box's position and HDOP, minutes averaged, the distance to the target and the target's minutes |
| `SYNC 10` | resend kept hits newer than #10 (last 100 kept) |
| `TEST` | a made-up hit |
The same commands work on USB serial (115200), plus `HELP`.

## Firmware update (both boxes, fw 0.5.0, Dec 15)
Same steps as BLIPR's. The bench box has the Update characteristic in its normal service. The **target box** has Bluetooth
only for updates, normally off. It's on for 2 min after the box is switched on (fw 0.5.1; not after a restart by itself), or 10 min
after the bench box gets `TARGET BT ON`. Then connect to **SNAPR target n** (n = the pair number; "SNAPR target box" in 0.5.0), service
`bac90010-31a3-4253-8e7f-46e05b0e1f96`, with the same Update characteristic and nothing else. Code: `ota.cpp/.h`,
identical in both programs.

Every write starts with one letter:
- `B<size> <md5>`: start; `<size>` bytes, MD5 as 32 hex digits. Answer `"ready"`.
- `D` + 4-byte offset (little-endian) + up to 176 bytes of the app image: one piece. If the offset isn't the next one
  expected it is ignored and the value says `"resend"`: go back to the value's `got`.
- `E`: all sent. The value says `"checking"` while the box checks the file, then `"done"`; it restarts 2.5 s later.
- `A`: abort.

Read the value any time (no notifications): `{"ota":"idle|ready|rx|resend|checking|done|error","got":N,"size":N,"box":"bench|target","fw":"0.5.0","why":"..."}`.

- The file goes into the spare program slot; the running program and the saved settings aren't touched. Too big, wrong MD5,
  incomplete, link dropped or 20 s of silence: dropped, and the old program runs on.
- Refused: a file for another chip (BLIPR's, at the first piece) or without this box's mark (`SNAPR-FW:bench:` /
  `SNAPR-FW:target:` inside the program; checked at `E`).
- While an update comes in the box does nothing else: no shots, no hits, no status, no radio.
- After the restart the new program is kept once it has run 15 s and can be updated again (bench: Bluetooth started;
  target: its radio started). If not, or if it crashes or loses power before that, the box goes back to the old one.
- `python3 firmware/ship.py` builds both and puts them, with `firmware.json`, in Range Book's `public/snapr/`.
