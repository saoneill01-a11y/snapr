# SNAPR bench box Bluetooth API (version 0.1, drafted Dec 8, 2026, not yet run on hardware)

Same style as BLIPR's (`rangebook-blipr/firmware/PROTOCOL.md`): one BLE service, UTF-8 JSON / text, MTU 185.
Device name **RB SNAPR**; find it by the service UUID. Positions are **always mm** on the wire, times in us.
Status is longer than one notification: if a notification doesn't parse, read the characteristic (as for BLIPR).
The radio link between the bench box and the target box is in `../SnaprTarget/PROTOCOL.md`.

| Characteristic | UUID | Properties | Contents |
|---|---|---|---|
| Service | `bac90001-31a3-4253-8e7f-46e05b0e1f96` | | |
| Hit | `bac90002-31a3-4253-8e7f-46e05b0e1f96` | read, notify | one JSON per hit |
| Status | `bac90003-31a3-4253-8e7f-46e05b0e1f96` | read, notify (every 2 s, and when the target reports) | bench + target health |
| Command | `bac90004-31a3-4253-8e7f-46e05b0e1f96` | write, write without response | a text command |
| Shot | `bac90005-31a3-4253-8e7f-46e05b0e1f96` | read, notify | the bench mic heard a shot go off |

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
      "w":914,"h":914,"temp":15.0,"spd":2600,"shots":12,"up":1800,"mics":0},
 "gd":{"n":8,"bm":9,"tm":8,"m":321.9,"pm":2.4,"dz":1.8,"age":12}}
```
Bench: `bat` mV, `gps` fix, `sat` satellites, `pair` id, `low` 1 = bench mic level too close to rest (turn its pot
up; with crack DOWN, down), `crack` "up" or "down" (see `CRACK`). `t` the target's last report (every 30 s for its first 5 min, then every 2 min; missing until one arrives): `age` s since, `rssi` signal (dBm),
`tilt` bit 0 sensor found, bit 1 zeroed; `dead` mics (bits) that missed the last 3 shots; `low` mics whose level is
too close to rest; `w`/`h` frame (mm), `temp` C, `spd` bullet speed at the target (fps), `up` target uptime (s).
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
| `MICS x1 y1 x2 y2 x3 y3 x4 y4` / `MICS OFF` | mic positions measured from a photo (fw 0.3.0, Dec 11; Range Book's marker caps): mm from the frame center, x right, y up as seen from the bench, mic 1 to 4 (1 top left, 2 top right, 3 bottom left, 4 bottom right). Sent to the target by radio (packet 'M', answered by `{"cfg":...}`) and kept in its flash; the target then solves with these instead of the `w` x `h` rectangle (`w`/`h` are kept but not used). `MICS OFF` goes back to the rectangle. The target's status says which: `"mics":1` = from a photo |
| `CRACK UP` / `CRACK DOWN` | which way the mics' signal jumps on a crack (fw 0.2.0, Dec 10). Sets this box and sends it to the target (config command 2/3, answered by `{"cfg":...}`); both keep it in flash. UP (default): every pot set a little ABOVE its mic's rest level. DOWN: a little BELOW. Same wiring either way |
| `PAIR 3` | pair id (the target's must match: `pair 3` on its USB) |
| `STATUS` | send status now |
| `GPS` (USB) | fix, satellites, data and PPS counts, this box's position and HDOP, minutes averaged, the distance to the target and the target's minutes |
| `SYNC 10` | resend kept hits newer than #10 (last 100 kept) |
| `TEST` | a made-up hit |
The same commands work on USB serial (115200), plus `HELP`.
