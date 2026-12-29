# SNAPR shot simulator

Runs the real target and bench programs (`../SnaprTarget`, `../SnaprBench`, unchanged) side by side on the Mac and
shoots made-up shots at them, then checks every hit the phone gets against the truth.

```
make            # in firmware/sim
./snapr_sim     # 12 shots at 100 yd; prints a table and ALL GOOD or FAILED
./snapr_sim --help
./snapr_sim -v  # everything both boards print, every radio packet, every Bluetooth message
```

Useful runs: `--range 50`, `--range 1000 --speed 1500`, `--loss 0.3` (radio drops 30 % of packets),
`--jitter 1` (more timing scatter on the mics), `--shots 40`, `--no-tilt --lean 0`, `--no-shared-pin`
(the S3 refuses a second capture channel on mic 3's pin: shows the open problem), `--seed N` (same seed, same run). `--busy 250 --shots 60`: the target's radio sends
4 times a second, so shots land during sends and on the blips its radio puts on the mics: mics 2 and 4 as it
switches on (6.8 ms after the send starts, V4.3, measured Dec 29) and mics 1 and 3 as it switches off
(`--no-blip` turns both off). A shot landing within a few ms of a blip can still be lost: that run may lose one.

`./snapr_sim --ota-restart`: a target that restarted by itself keeps its Bluetooth off. `./snapr_sim --ota` also tries changing the pair number.
`./snapr_sim --ota`: firmware updates over Bluetooth instead of shots, on both boxes: the other box's file, BLIPR's file, a bad
checksum, the phone leaving half way, going silent, missing pieces, bangs during an update, a good update, the target's
Bluetooth window, and keeping or dropping the new program after the restart (`ota_test.cpp`).

## How it works
- Each program is built inside its own C++ namespace (`target_*.cpp`, `bench_*.cpp` just `#include` the real files),
  over stand-ins for the Arduino, ESP-IDF, RadioLib and Bluetooth calls (`fake/`).
- `sim.cpp`: one clock for both boards. A board's code runs until it calls `delay()` (or sends by radio, which takes
  the packet's air time), then the clock moves to the next thing due: a mic or GPS edge, a radio packet landing, the
  phone writing, or the other board waking. The capture timers count at 80 MHz from a random start (so they wrap
  mid-run) and call the real capture code's interrupt handler with the count at each edge. The radio is half duplex:
  a packet that lands while the receiver is sending is lost.
- `main.cpp`: the world and the checks. Its own physics (not the firmware's) gives each mic's crack time, the muzzle
  blast at the target, the bench mic's bang and an echo. GPS: a pulse each UTC second after a fix, RMC/GGA text
  ~0.3 s later; the run crosses UTC midnight. The phone connects, sends `SET`, `ZERO`, later `STATUS` and `SYNC 0`.
  Each muzzle blast also reaches the target, which must ignore it. Shot 4 misses mic 2, shot 7 is a wide miss, shot 9 is beyond the 8 ft limit, shot 11 is next to mic 2.
- The tilt sensor is a fake (`target_tilt.cpp`): the real `tilt.cpp` needs I2C and a FreeRTOS task.

Not tested here: radio range, real comparator pulses, the MPU-6050 code, how long code takes on the real chip.

`--others N`: a busy range, N other shooters' choppy muzzle blasts a second at the target (as recorded Dec 27). Prints how many of our
own shots reach the phone in the right place, how fast, and how many settings were answered. Add `--loss 0.4` for a poor radio link.
Add `--ring 60` for echoes: after every bang the target's mics keep firing for 60 ms (on Dec 27 about half of all "hits" were
echoes, caught the instant the box listened again). "hits in all" then shows how much junk reaches the phone.
`--edges`: the phone switches the target's test mode on (EDGES ON); every hit must then list each mic's crossings, the first
equal to its `dt`. Add `--ring 3 --ring-gap 300` to give each mic several crossings.
`--gps-late 0.3`: 3 in 10 of the GPS's seconds have their text read only after the next pulse, as when the loop is busy. Before
0.5.9 that stamped a shot exactly 1 s early (4 of 1,309 bench shots on Dec 27); the run fails on any wrong time of flight.
