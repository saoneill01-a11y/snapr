# BC from sound: the earlier ideas (Dec 7, 2026)

How the talk got to SNAPR. Kept for reference; the phone methods still work on steel without any new hardware.

## Why not radar downrange
- BLIPR's 24 GHz module tracks the bullet only ~6 ft; over that a .308 slows ~2 fps, less than the scatter.
- A real BC needs speeds out to 50-100 yd. Radar range grows with the fourth root of power/antenna gain; going from
  ~6 ft to 600 yd needs ~10 billion times more echo (watts, a big dish, a licence; pro units cost tens of thousands).
- Horns: gain counts twice. 46 x 30 mm (printed for BLIPR) ~+10 dB (~10 ft); 60 x 60 mm, ~4" long, ~+20 dB (~20 ft);
  100 mm ~+28 dB (~30 ft) with a ~6 deg beam that must be aimed; 150 mm ~2 ft long ~15 yd. Not a path to 100 yd.
- Range Book already has "True up velocity" (enter the distance and dial that hit at 300+ yd). With BLIPR measuring the
  velocity, a "true up BC" option would be the better fix (idea, not built).

## One phone at the bench, steel target
- Shot -> clang = time of flight + the sound's trip back. With distance, speed of sound (temperature) and BLIPR's
  velocity: solve for BC. One recording holds both sounds, so the gap is good to ~1 ms.
- .308 at 600 yd: flight ~0.85 s, sound back ~1.6 s; 1 % BC ~1.5 ms.
- Errors at 500 yd: 1 yd of range ~3 % BC; 1 F ~1 %; 5 mph wind along the line ~7 %. At 100 yd it's useless
  (1 yd ~100 % BC). Expect +/-3-5 % BC on a calm day at 500+.
- A phone hears a 500 yd hit about as loud as talking; problems are other shooters, wind on the mic, iOS sound
  processing, echoes. Show each recording with the marks so Sean can confirm them.

## Two phones (bench + one beside the steel)
- Bench phone: shot -> clang = TOF + d/c. Target phone: clang -> muzzle blast = d/c - TOF (minus the phone-to-steel
  delay, ~1 ms per foot: tape it; keep the phone level with the steel, 10+ yd to the side behind cover).
- Difference / 2 = TOF; speed of sound and most of the wind cancel; no clock sync needed. Sum / 2 = d/c: the phones also
  measure the distance (~+/-1 yd), so a rangefinder is optional.
- ~+/-1-2 % BC at 500 yd. Only 500 yd or more.
- Sean's Reddit wording (Dec 7): use a tablet's mic and a phone downrange beside the steel; both hear both sounds and
  work out the BC and the distance; needs 500+ yd; no extra hardware.
