# SNAPR hit-position maths (simulated Dec 8, 2026)

Code: `docs/sim/snapr_solve.py` (model + solver, plain numpy so it ports to the ESP32), `docs/sim/simulate.py` (made-up
shots with errors; `python simulate.py` redraws `docs/img/sim_*.png` and prints the tables). All results are from
simulation with guessed error sizes; the bench test will tell us the real timing noise.

## The model
A supersonic bullet's shock wave reaches a mic at `t = t0 + s/V + rho * sqrt(1/c^2 - 1/V^2)`:
- `t0`: when the bullet crosses the mic plane;
- `rho`: the mic's distance from the bullet's path;
- `s`: how far the mic sits downrange along the path (0 for a straight-on shot with all mics in one plane);
- `V`: the bullet's speed;
- `c`: the speed of sound.

For .308 at 100 yd that is ~2.65 us per mm of distance, so 1 us of timing error is ~0.4 mm.

## The solver (what the firmware will do)
1. Inputs:
   - the 4 capture times;
   - the mic positions (from the frame's measured width and height);
   - the bullet speed at the target (BLIPR, or the load's speed entered once);
   - the air temperature.
2. Unknowns: x, y and t0. Four mics give one spare, which serves as a check (the leftover misfit flags a bad shot).
3. Start point: try a coarse grid of hit points (~25 x 25 is enough) and keep the best fit.
4. Polish: about 5-10 Gauss-Newton steps from that start. Each step is a 3 x 3 linear solve, well under 1 ms on the S3.
   Limit each step to ~0.5 m so far misses can't run away.
5. **Firmware fix (Dec 8):** hits within ~2 in of a mic sit on a sharp crease in the fit. Started from the grid's
   best point, the solver could land on the wrong side of it, off by up to 5 in. The firmware solver
   (`firmware/SnaprTarget/solver.cpp`) therefore also starts from the 4 best grid points and from each mic's own
   spot. It is now 0.14 in there too. The maps above came from the single-start solver, so they look a little worse
   near the mics than the firmware will be.
6. It never picked a wrong answer: out of 3000 random shots out to 10 ft, the grid start gave the same result as
   starting at the true hit.

**Bullet speed can't come from the mics alone.** For a hit near the center all four mics are about the same distance
away, so speed and timing can't be told apart, and the results came out useless. So the bullet speed must be known:
from BLIPR, or typed in.
- 50 fps off: 0.04 in at 100 yd, 0.17 in at 500 yd.
- 100 fps off: 0.09 in at 100 yd, 0.45 in at 500 yd.

## Error sizes used (guesses, per mic)
| Error | Size |
|---|---|
| Random timing noise | 2 us |
| Mic position in the frame | 1.5 mm |
| Mic in front of or behind the frame plane | 3 mm |
| Temperature | 1.5 C off |
| Bullet speed | 15 fps off |
| Loud vs quiet crack delay | 3 us at 0.5 m from the path, growing with distance; mic sensitivity +/-3 dB |

## Results (95 % of shots within)
![maps](img/sim_accuracy_maps.png)

**On the paper: ~0.15 in (4 mm), whatever the frame size.** The paper corner is no worse than the center.

| 3 ft frame | Center | Paper corner | 2 ft out | 5 ft out |
|---|---|---|---|---|
| .308 at 100 yd | 0.15 in | 0.16 in | 0.5 in | 7 in |
| 5.56 at 100 yd | 0.15 in | 0.16 in | 0.4 in | 6 in |
| .308 at 500 yd | 0.20 in | 0.22 in | 0.7 in | 13 in |
| 6.5 CM at 1000 yd (~1350 fps) | 0.34 in | 0.47 in | 2.4 in | unreliable |
| .308 100 yd, mic 4 dead (3 mics) | 0.22 in | 0.24 in | 0.8 in | 8 in |

![misses](img/sim_misses.png)

**Frame size matters for misses only.** .308 at 100 yd, straight out to the side:

| Frame | 2 ft out | 3 ft out | 5 ft out |
|---|---|---|---|
| 2 ft | 1.0 in | 3.3 in | 21 in |
| 3 ft | 0.45 in | 1.3 in | 7 in |
| 4 ft | 0.3 in | 0.75 in | 3 in |

Misses off a corner (up and right) come out about half as bad. A 3-4 ft frame is the sweet spot.

![sources](img/sim_error_sources.png)

## What matters, most first
1. **The frame must face the bullet square.**
   - A 1 degree lean that the program doesn't know about moves every hit ~0.2 in, and 5 degrees moves them ~1 in.
     Group size doesn't change: the whole group shifts.
   - Fix: plumb the frame with a phone level app (within ~0.5 degree), or enter the lean.
   - At long range the bullet comes down at an angle too, which is the same thing. Range Book can work that angle
     out from its drop data and correct for it.
2. **Mic positions: right place and same depth.**
   - Each 1.5 mm out of place costs ~0.1 in, and 3 mm of depth difference about the same.
   - The printed caps and fittings handle this. The frame must be flat (not twisted) and measured to 1-2 mm.
3. **Timing is not the limit.**
   - Up to ~5 us of noise per mic barely shows (0.16 in at 2 us, 0.19 in at 5 us), and 10 us still gives 0.3 in.
   - The LM339 + S3 capture is plenty for paper, so no Teensy is needed for that.
4. **Temperature and bullet speed matter little.**
   - Temperature 5 C off: 0.1 in.
   - Speed 50 fps off: 0.04 in at 100 yd.
   - A weather app's temperature is fine; BLIPR's speed is better than needed.
5. **The loud vs quiet crack delay** came out small (0.04 in), but it is a guess. Measure it on the bench (step 2).
6. **Misses far out get rough fast**, and worse at long range. The distance-limit setting (ignore anything more than
   ~5 ft off) covers it.

## How big can the frame be? (Dec 17, 2026, `docs/sim/big_frames.py`)
Simulated, hits spread over the whole frame, mics placed within 1.5 mm, frame plumb, .308 at 100 yd. 95 % of shots within:

| Frame | No wind | 5 mph side wind | 10 mph side wind |
|---|---|---|---|
| 2 x 3 ft | 0.16 in | 0.25 in | 0.4 in |
| 4 x 4 ft | 0.2 in | 0.35 in | 0.6 in |
| 6 x 6 ft | 0.25 in | 0.5 in | 0.9 in |
| 8 x 8 ft | 0.3 in | 0.7 in | 1.2 in |
| 10 x 10 ft | 0.4 in | 0.8 in | 1.5 in |

- **Wind is the limit, and the program doesn't know about it yet:** the crack rides the wind on its way to the mics. A steady
  wind shifts every hit about the same way (2 x 3 ft: ~0.25 in at 10 mph; 10 x 10 ft: ~1 in), so groups keep their size; gusts
  open them up. A wind setting would take most of it out.
- **The program waits 8 ms for the last mic** (`EVENT_WINDOW_US`). That covers frames up to about 6 x 6 ft. On 10 x 10 ft a hit
  near a corner needs ~12 ms: about 1 hit in 10 would be worked out from 3 mics and the 4th marked as missed. 14 ms fixes it.
- The distance limit must be raised (half the frame's diagonal: 7 ft+ for 10 x 10), and the mic cables need to be longer.
