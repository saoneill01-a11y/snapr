# SNAPR design notes (from the Dec 7, 2026 discussion)

The numbers in the early sections are estimates from that talk, not measurements. Since then both boxes and the frame
have been built and shot at once (Dec 27, 2026): see "First range day" just below, and the dated notes further down.

## First range day (Dec 27, 2026) and what it changed
- Shots were heard and timed, but hits came out 3 to 6 in too close to the middle. The mics fired BEFORE the crack
  could reach them through the air (two shots at the top right: mic 4 only 53 us after mic 2, where air needs about
  575 us). Sound ran through the plastic sheet zip-tied to the pipes, and maybe through the pipes, to the mics.
  Shots beside the frame (missing the sheet) were off too: the far mics fired 100 to 450 us early.
- So nothing the bullet goes through may touch the frame: the paper goes on a stand of its own about a foot behind it
  (frame guide, job 7). The notes below that say the sheet is tied to the pipes are history. Whether the pipes alone
  carry sound isn't known yet: the next test needs dots 3 to 4 in from an upright, not only near the middle.
- The trigger is very sensitive (about a hand clap at 6 in; a crack is far louder), so echoes and other shooters'
  bangs set it off too. Since then: the target waits for the mics to go quiet (0.5.8), Range Book's time window is
  tighter, a one-second GPS slip is fixed (0.5.9), and the radio's amplifier is switched to sending on the V4.3 board.

## How it works
- A supersonic bullet's shock-wave cone reaches 4 sensors at slightly different times. The time differences, the speed
  of sound (temperature) and the bullet's speed give where it passed through the target plane.
- Sound moves ~1 mm every 3 us, so placing hits to a few mm means timing each sensor's crack to ~1 us.
- Supersonic only: no shock wave, no reading. Subsonic 300 BLK and .38 Special won't work; .308 is fine and stays
  supersonic to ~800-900 yd.

## Coverage and misses
- **Simulated Dec 8 (`docs/hit_math.md`, code `docs/sim/`):** ~0.15 in (95 %) on paper for any 2-4 ft frame at 100 yd,
  0.2 in at 500 yd; 3 mics 0.23 in. Misses 5 ft out: 2 ft frame 21 in, 3 ft 7 in, 4 ft 3 in. Needs the bullet speed
  (BLIPR or typed in) and temperature. Biggest risk: frame not square to the bullet (1 degree = 0.2 in shift of every
  hit), so plumb it or enter the lean. Timing noise up to ~5 us barely shows: no Teensy needed for paper.
- The sensors span a frame, e.g. ~1 m (3-4 ft) square, at the corners (not in a row, so it can tell high/low as well
  as left/right). The frame's span, not the paper, sets the useful area. Inside it: a few mm.
- Misses outside the paper still reach all four sensors. Hearing isn't the limit (a .308's crack is loud tens of feet
  from its path; military shot detectors hear passing bullets 30+ yd away); precision is. With sensors ~3 ft apart,
  roughly: 5 ft out within ~6"; 10 ft out within ~1 ft; 20-30 ft out the direction is good but the distance rough.
- Range Book could show "missed 5 ft right, 4 in low, come left" to get back on paper.
- Neighbors' bullets get heard too (a shot on a target 10 ft away reads as a ~10 ft miss). Sorting them out (Sean,
  Dec 8):
  - **Time window:** use BLIPR's shot time and count only a crack arriving at the expected time of flight (a few ms
    window) after Sean's own shot. Without BLIPR this check is lost, so run SNAPR with BLIPR.
  - **Distance limit:** a setting, e.g. "ignore anything more than 5 ft from the target". At 100 yd nobody is 5 ft
    off; at 500 yd a big miss past the limit just isn't recorded (fine when other targets are close).
  - **Two cracks within a few ms** (both rifles fired together): mark the shot "unsure" rather than plot it wrong.
  - **Two SNAPRs side by side:** each target box and bench box are paired with a shared ID, so a bench ignores other
    targets' radio messages. LoRa messages are short, so a whole line of pairs can share the air. The same scheme
    scales to one pair per lane for a range-wide setup.

## Boards (decided direction)
- **Heltec LoRa board with GPS** (ESP32-S3, LoRa, Bluetooth, LiPo charger on board; Sean found the WiFi LoRa 32 V4,
  HTIT-WB32LAF; the GPS version is ~$7 more) at the target, and another at the bench. No Teensy for the first build.
- The ESP32-S3's hardware capture inputs (MCPWM capture) timestamp pin edges to ~1/80 us. The mic boards give an analog
  signal, so an **LM339 quad comparator** (~$1) turns each crack into a clean edge. A loud crack crosses the threshold
  sooner than a faint one: a few mm of extra error, fine for misses and probably for paper.
- Faster comparators (e.g. Microchip MCP6564, ~50 ns, 3.3 V, surface-mount only) were looked at Dec 7: the LM339's delay
  (~0.3-1 us with a loud crack) is the same on all four channels, and the spread between them is a fraction of a mm.
  The crack's own rise and the threshold matter more. Keep the LM339; if timing falls short, the Teensy (whole
  waveform) is the bigger step.
- If that isn't tight enough: add a Teensy as the "ears" (records the whole wave from each mic for a sharper fix and for
  looking at recordings) and keep the Heltec for the radios, the same split as BLIPR (Teensy + ESP32).
- Other boards looked at: Heltec T114 / RAK4631 (nRF52840; no better for timing), Raspberry Pi Pico 2 W + LoRa add-on,
  Arduino Portenta H7 + LoRa carrier ($150+, overkill). No common board has Teensy speed plus LoRa and Bluetooth.

## GPS: for time, not position
- GPS position (+/-3-5 yd) is too rough for BC (1 yd of distance ~1.3 % BC at 500 yd).
- GPS's pulse-per-second keeps both boards' clocks within ~1 us, 500 yd apart. Then:
  - the **bench board's mic** hears the shot (a spare mic pod a measured distance from the muzzle, ~1 ms per foot);
  - the **target unit** hears the crack as the bullet passes;
  - the difference is the true **time of flight**, to ~0.1 ms (1 ms ~ 1 % BC at 500 yd);
  - ~~the target unit also hears the muzzle blast: distance from the speed of sound~~ Dropped Dec 9 (Sean): not
    reliable at distance, suppressed or beside other shooters. Distance comes from the shooter (rangefinder / Range Book).
  - With BLIPR's muzzle velocity: hit position, time of flight, distance and BC every shot, no phones.
- Not the tablet's mic: Bluetooth adds tens of ms of unknown delay.
- On paper there's no clang that travels back to the bench, so the "each device times its own gap" trick (see
  `bc_from_sound.md`) doesn't work: BC needs synced clocks. GPS is simple and reliable (needs open sky, a minute or two
  to lock, a bit more battery); syncing over the LoRa link (~0.05 ms) also works but is more fiddly code.
- Hit marking alone doesn't need GPS.
- BC is only measurable at long range: at 100 yd, 1 % BC is 0.04 ms of flight time. 500 yd or more.

## GPS distance to the target (Sean, Dec 13; mockup `docs/img/mock_gps_distance.html`, OK'd Dec 13)
- Goal: tell the shooter how far the target is (aim ~3 yd) and how much to dial from his zero, without a rangefinder
  (his cheap one isn't trusted past ~200 yd). Not for BC (too rough, see above).
- Each box averages its GGA fixes per UTC minute (HDOP <= 2.5, 5+ sats, 20+ fixes in the minute; `gps.cpp`, same file
  in both). The target sends its last 4 minutes by LoRa (packet 'P', after each status). The bench compares only the
  minutes BOTH boxes have: the error both GPSes share (same satellites, same air, same moment) cancels; what's left is
  each box's own error (multipath, antenna). A minute 20+ m from the one before = moved: start again.
- Distance = length of the average north/east offset over the shared minutes (horizontal, bench box to target box).
  +/- = 2 standard errors of the minute distances plus a 1 m floor; 8 m until 3 minutes. The floor is a guess until
  the outdoor test with the real boards.
- Bench Bluetooth status `gd` (PROTOCOL.md), USB `GPS` prints it; target `show` prints its position and minutes.
- Range Book (Tools > SNAPR): "Distance to target" card; with a Shooting profile picked, the come-up from its zero
  (MOA/MIL, clicks) and the range of come-ups over the +/-; button to use the distance on the dope card.
- Simulator: `snapr_sim --dist 10 --range 350` (shared GPS error 2 m, own 0.6 m; `--gps-err C O`): off by < 1 yd.

## Sensor pods
- A **MAX4466-type electret mic + amplifier board** (purple, 3 pins OUT/GND/VCC, gain screw; 10-pack $16) is the whole
  pod: sensor and amplifier in one, no PCB. Printed shell, foam cover against wind and rain.
- **Board size (seller's drawing, Dec 8):** 20.8 x 13.8 mm, 7.5 mm thick with the mic. Mic capsule ~10 mm across,
  centered side to side, center ~7.4 mm from the top edge (scaled from the photo; check with calipers). Two ~2.5 mm
  holes at the top corners, ~9.4 mm apart, ~2 mm from the top: two M2 screws hold the board in the cap so the mic
  can't shift. Pins (OUT, GND, VCC, 2.54 mm apart) at the other end; the gain screw is on the back.
- Avoid MAX9814 boards: their automatic gain shifts the timing.
- Turn all four gain screws to minimum and the same: the crack is loud; higher gain = narrower bandwidth = slower and
  less even timing between sensors. Clipping is fine: only the instant the crack starts matters.
- Amplifier in the pod, so the cable carries a strong signal. 3 wires: power, ground, signal. Cable delay doesn't matter
  (ns per meter); identical boards and settings do.

- **Corner caps (Sean's idea, Dec 8; mockup `docs/img/mock_corner_caps.png`, Sean OK'd the look Dec 8):** each pod is built
  into a 3-sided cap (front plate + two lips) that pushes onto a frame corner and finds it by itself; a screw hole in each lip (use either or
  both). The cable leaves the pod at the outer corner and runs down the outside of the frame, away from shots. Mic sits a fixed offset in from the two outside edges (15 mm), set by the cap, not the wood. Enter the
  frame's outside width and height once; the program adds the offsets. **One cap fits any square-cornered wood**
  (Sean's point, Dec 8): the lips only touch the outside faces, so keep them short (~15 mm, under a 1x2's 19 mm
  thickness) and the plate small enough not to hang into the shooting area. Round PVC pipe frames: **PVC corner fittings** (Sean, Dec 8; mockup `docs/img/mock_pvc_corners.png`, `docs/mockup_pictures.py pvc`,
  waiting for Sean's yes): printed elbows that ARE the frame corners, sleeves over 1" Sch 40 PVC (33.4 OD; 34.0 bore,
  3.5 wall, 40 long, pipe stop at the corner block so cut pipe = frame size - 41 mm: each end stops 20.5 mm from its corner point; Dec 8 fix, was -40), same pod + cover as the caps with
  the mic on the corner point (frame size = pipe center to center); a 4.5 mm hole front-to-back in each sleeve 40 mm
  from the corner for an M4 x 50 bolt + lock nut, or an M4 x 20 screw into the PVC drilled 3.3 mm. Prints on a flat back.
  **Modeled Dec 8 (Sean's yes):** `docs/cad/pvc/` - `snapr_pvc_corner.sc` (+ `.step`), `print_pvc_corner_x4.stl` (print 4,
  already lying on its flat back), `print_pvc_cover_x4.stl` (the wood cap's right-hand cover with its corners rounded r3: same
  26.5 x 38.5 pod, pocket, standoffs, 4 M3 pilots, mic hole; also fits the wood caps). Rounded (Sean, Dec 8): block's
  outer vertical corner r5, pod corners r3, pocket corners r0.7 (cable hole limits it). Block widened to 45 x 45
  (Sean, Dec 8; 2 mm per side past the sleeves, pipe stop still 20.5 mm from the corner, so the cut rule is unchanged)
  so its other three vertical corners take r1.9 rounds (the most that fits before the sleeves); pod support block
  dropped (the pod overhangs the block by only 1 mm now). Model axes: corner point (pipe center lines meet) at the origin, pipes along
  +x and -y, shooter +z. 45 mm corner block (solid; pipe stop 20.5 mm from the corner), sleeves 40 long, 34.0 bore, 41 OD; pod on the
  front of the block, mic at (0, 0); cable hole out the outer side. Bores plain round (Sean, Dec 8: the pointed roof left a thin,
  weak front wall and its flat still needed support), so print on the back WITH supports in the two bores
  (support only touching the build plate is enough); back flattened at 1.5 mm below the sleeves. Bolt
  holes 4.5 mm front-to-back at 40 mm from the corner. All four corners are the same part, turned. About 104 cm3.
  Picture `docs/img/cad_pvc_corner.png` (`docs/cad/render_pvc.py`).
  **Bottom T fittings** (Sean, Dec 8): for the two bottom corners, so each upright pipe runs in one piece from the
  ground, through the bottom T, up into the top corner elbow. `docs/cad/pvc/snapr_pvc_tee.sc` (+ `.step`),
  `print_pvc_tee_right.stl` (was `print_pvc_tee_x2.stl`; now the RIGHT T only, turned so its short sleeve points up), cover =
  `print_pvc_cover_x4.stl` (same cover). Same 45 mm block, pod, mic on the corner point and flat back as the elbow;
  the upright bore (34.0) goes right through the block, with a 40 mm sleeve below and a bolt hole 40 mm below the
  corner point; side sleeve with the pipe stop 20.5 mm from the corner point and a bolt hole at 40 mm. Cable leaves
  the pod on the outer side (away from the side pipe). Frame: 2 top elbows + 2 bottom Ts; bottom pipe = frame width
  - 41 mm; slide the Ts up or down the uprights to set the height, then measure the top pipe's center to the bottom
  pipe's center and type it in. Supports needed in the bores. Picture `docs/img/cad_pvc_tee.png` (`render_tee.py`). Check the bore on a test print: real 1" PVC
  varies a few tenths; open the bore to 34.3 if it's tight.
  **Left-hand T (Sean, Dec 10):** with one part, the left T's short sleeve hung down and the right one's pointed up.
  New `docs/cad/pvc/snapr_pvc_tee_left.sc` (+ `.step`), `print_pvc_tee_left.stl`: the T's body mirrored top to bottom
  (sleeve, foot, bolt hole and flat back now on the +y side; block's r5 corner at (-22.5, -22.5)), but the pod is the
  original pod turned half round about the mic (pod x -11.5..15, y -22.5..15; pocket y -17..9; standoffs (+-4.7, 5.4);
  pilots x 12/-7, y 12/-19.5), so the SAME cover fits (turned round, like on the right T). Cable hole moved to the
  outer (-x) wall at y -14 (3 mm wall there). Mic still on the corner point. Same volume as the right T plus the
  shorter cable hole (73432 mm3). Both Ts now sleeve UP: mark both uprights 36 1/16 in (916 mm) from the top end,
  block's BOTTOM edge on the line; elbow sleeve end to T sleeve top 31 1/8 in (791 mm). Picture
  `docs/img/cad_pvc_tee_pair.png` (`docs/cad/render_tee_pair.py`); frame guide updated. Old files backed up in the
  scratchpad (cadbak/dec10_tee).
  Check squareness by the diagonals.
- **Corner cap CAD v2 (Dec 8, SolidCraft), prints flat:** v1 (one piece, lips moulded on) needed lots of supports, so
  Sean asked for flat parts with screw-on lips. Files in `docs/cad/wood/` (moved there Dec 8): `snapr_corner_cap_v2.sc` (+ `.step`), print
  files `print_body.stl`, `print_lips.stl` (both lips as one L, printed standing on its back edge), `print_cover.stl` (already laid on their flat
  print faces: no supports); picture `docs/img/cad_corner_cap.png` (made by `docs/cad/render_cap.py`). v1 files deleted Dec 8
  (Sean).
  - Model axes: the frame's outer corner at the origin, wood in +x/+y, front face z=0, shooter at +z.
  - Body: 26.5 x 38.5 plate 2.5 thick (trimmed to the pod, Sean Dec 8) + pod 26.5 x 38.5 x 6.5 with a 17 x 27 pocket; mic center at (15, 15). Board sits
    mic-up on two plain standoffs (4.5 mm, 4.9 tall) at (10.3, 9.6) and (19.7, 9.6); its front is flush with the
    cover's underside, so the cover clamps it. No pins or board screws (pins removed Dec 8, Sean): the mic capsule
    sits in the cover's 10.6 mm hole, which locates it to ~0.5 mm; a dab of hot glue round the mic is fine but don't
    rely on it alone (softens in summer sun). Once the real capsule is measured, tighten the hole to ~0.2 mm over it.
    Solder the cable wires from
    the back of the board and trim the front flush. Cable hole 4.5 mm through the outer side wall at y=30.
  - Lips: one L-shaped piece (Sean, Dec 8), printed standing on its back edge; 3 mm walls, 15 mm deep over the
    wood; held to the body's outer edges by 4 M3 screws (3.4 holes in the lip, 2.5 pilots in the body). The
    flat-to-flat contact sets the corner position. A 4 mm countersunk wood screw hole in each leg (90°, 7.5 mm across; for #6 flat-head wood screws; use either or both). Open
    notch for the cable on the side leg, so it fits after the cable is in.
  - **Print feet (Dec 9, Sean):** the slicer wanted supports along the bottom of the sleeves (the flat back cuts
    only 1.5 mm off a 41 mm sleeve, so the round side overhangs right at the bed). Each sleeve got a 45 deg foot
    (29 mm wide at the 45 deg tangent points, 20 mm on the bed, 4.5 tall), bores and bolt holes cut again after.
    The pod block used to stick 1 mm out past the corner block (elbow +x side, T +y side). Sean's fix, Dec 9: that
    side of the pod and cover moved in 1 mm (pod 37.5 long, flush with the block), its two cover screws to 19.5,
    the board pocket 1 mm shorter (26; ~4 mm left past the board end for the wires), cable hole to 14 (0.75 mm from
    the pocket end as before). Left: only the tops of the small cable holes (bridge fine). Picture `docs/img/cad_pvc_print_feet.png`.
  - **Cover v2 (Sean OK'd Dec 9, mockup `docs/img/mock_mic_cover_v2.png`): no foam.** Mic hole 10.0 (capsule
    measured 9.7 dia; board back to mic face 7.2), closed housing 14 dia x 5.8 tall on the plate, 1.2 mm top 0.6 mm
    above the mic face, 4 mm sound hole. Same in the elbow and T files and the wood corner caps
    (left and right, `docs/cad/wood/print_cover_*.stl`, Dec 9).
  - (v1: 10.6 mm mic hole, 13 mm collar 3 tall for the foam.) Cover 1.6 mm, 4 M3 screws, one per corner (3.4 holes, 2.5 pilots 6.4 deep; 4th added Dec 8,
    Sean, for an even clamp against rain; same on the PVC fittings).
  - Hardware per cap: 8 M3 x 6 mm self-tapping (or machine) screws into plain printed pilot holes, no heat-set
    inserts (Sean: it won't be taken apart), plus 1-2 wood screws. The lip piece could be glued instead; keep the
    cover screwed so a shot board can be swapped.
  - Two hands (Sean, Dec 8, for rain): RIGHT-hand cap (print_*_right.stl) on the top-right and bottom-right corners,
    LEFT-hand mirror image (print_*_left.stl) on the top-left and bottom-left. Bottom caps sit turned a quarter turn
    so the cable points straight down; top caps send it out the outer side, low down. Picture:
    docs/img/cad_corner_caps_frame.png (script docs/cad/render_frame.py). Print 2 of each.
- Weather: the MAX4466 board and electret capsule are not waterproof. Foam covers light drizzle only. Seal the
  board side of the pod (hot glue / silicone / conformal coat), leave only the capsule face open under the foam;
  aim the mic slightly down if it can be. Bring the pods in for real rain. Wet electrets drift and can fail.

- **If a mic gets shot (Sean asked Dec 8):** SNAPR keeps working on 3. Unknowns per shot are x, y and crossing
  time, so 3 arrival times are enough when the bullet speed is known (from BLIPR, or the load's speed entered once);
  the 4th mic is a cross-check. (It can't give the speed by itself: simulation Dec 8, `docs/hit_math.md`.) With 3: a bit less accurate, mostly on the dead mic's side.
  Firmware: spot a mic that stops triggering while the others do, switch to 3-mic solving, tell Range Book
  ("Mic 2 down"). Keep it rare: frame bigger than the paper, steel deflector strip below the bottom caps, box low
  behind the frame or a berm. A spare cap with a mic in it swaps in ~5 min (2 wood screws, plug at the box).

## Heltec V4 board, for the box (from Heltec's product pictures, Sean Dec 8)
- **Sean's boards have no screen** (no OLED): no window in the box lid; status from the Heltec's white LED, the
  button's LED ring and Range Book.
- 51.7 x 25.4 mm (10.7 mm thick with the screen, less without). Two rows of 18 pins, 2.54 mm pitch, rows 22.86 mm
  apart; a 2 x 2 group (GPIO15-18) at the far end. USB-C on one short end, with the PRG and RST buttons beside it.
- LoRa antenna: IPEX 1.0 (u.FL) socket on the front at the end opposite the USB-C, so use a u.FL-to-SMA bulkhead
  pigtail through the box wall for a proper antenna (or the spring antenna it comes with, inside the box).
- Back, by the USB-C: solar socket (SH1.25-2P) and battery socket (SH1.25-2P). Back, far end: GNSS socket (SH1.25-8P,
  GPIO38-42 + 5V/GND), cable to the GPS module.
- Four M2 holes at the screen-bracket corners, roughly 29 x 14 mm apart (scaled from a picture). **Check on the real
  board** (screenless boards may differ), plus its thickness, the GPS module's size and cable length, and the
  antenna that came in the box.
- Pins picked for the drafted wiring (GPIO3, 4, 45, 46; LED 35; GPIO47/48 spare) all show as free in Heltec's V4 pin
  map; the board itself uses 8-14 LoRa, 17/18/21 OLED, 1/37 battery read, 36 Vext, 38-42 GNSS.

## Other box parts (seller pictures, Sean Dec 8)
- **3.5 mm jacks (Xelsluthe):** threaded metal barrel + black body, 16 mm long; solder tabs stick out ~8 mm more
  behind (allow ~28 mm behind the wall with wires). Seller says 1/4 in (6.35 mm) panel hole; knurled nut. Check the
  thread size and the panel thickness the thread allows.
- **On/off button (FOCMKEAS 12 mm):** 12 mm thread (12.2 mm hole), head 13.9 mm across, ring 9.8 mm, 27.8 mm
  overall including 4 mm tabs (~24 mm behind the wall; allow ~32 mm with wires).
- **18650 holder:** 76.15 x 21.2 x 20 mm, one screw hole in the middle of the floor, wires out both ends.

## Target box v2 mockup (Dec 8, shrunk at Sean's request; waiting for his yes)
`docs/img/mock_box_outside.png`, `mock_box_inside.png` (script `docs/mockup_pictures.py`). About 117 x 93 x 33 mm
(4.6 x 3.7 x 1.3 in; first draft was 141 x 121), stands upright low behind the frame. Inside, left to right: 18650
holder standing (1 screw); middle column: GPS module under a thin spot in the top wall, SMA antenna bulkhead in the
top wall (pigtail to the Heltec's u.FL), perfboard cut to ~44 x 36 (LM339 in socket + 4 pots + ~8 resistors, pots
facing the lid), 4 jacks in a 2 x 2 square in the bottom wall (14 mm apart across, 12 mm front-to-back; ~28 mm tall
inside); right column: lit button in the top wall above the Heltec (~32 mm deep inside), Heltec standing on 4 ~8 mm
posts (its battery/solar/GPS plugs are on its back), USB-C through the bottom wall (rubber plug). Plain lid, 4 corner
screws + rubber seal; mounting ears top and bottom on the back, off-center (left) to clear antenna and jacks. Spare
plugged hole in the right wall for a solar lead later. To check on the real parts: Heltec holes/thickness, GPS size
and cable, jack nut size (decides the jack spacing).

### Target box CAD v1 (SolidCraft, Dec 8)
Files in `docs/cad/box/`: `snapr_target_box.sc`, `.step`, `print_box.stl`, `print_box_lid.stl`, `print_box_gasket_TPU.stl`; picture
`docs/img/cad_target_box.png` (`docs/cad/render_box.py`). Axes: x = width, y = up (as it stands), z = depth, back
wall at z 0, lid on top (z 30.5-33). Both parts print flat (box on its back, open side up; lid flat), no supports.
- Walls 2.5 mm. Lid fixing (Sean, Dec 8): 4 square corner blocks 8 x 8 (inside edge rounded r3) with **M3
  heat-set inserts** (hole 4.0 x 8 deep since Dec 16, was 6; centers 4 mm in from the inside walls); lid holes 3.4. Seal (Sean, Dec 8): flat **TPU gasket** 1.5 mm
  thick, the wall outline (2.5 wide) plus corner pads with screw holes (`print_box_gasket_TPU.stl`, prints flat).
  Lid 3.5 mm thick with a 1.5 x 3 mm rib on its underside, 0.4 mm inside the walls (stiffens it so the long sides
  press the gasket, keeps the gasket from squeezing in, lines the lid up). Screws now **M3 x 10** (lid 3.5 + gasket
  1.5 + ~5 into the insert). Closed box ~117 x 93 x 35.5 mm.
- Lid lettering (Sean, Dec 8): "SNAPR" (13 mm, Arial Black) centered near the top, and "MICS" with 1 2 / 3 4 laid
  out like the jack square, just above the jacks. Inlaid 0.6 mm (flush), a separate body for a second color:
  `print_box_lid_2color.3mf` (lid + lettering as one object with 2 parts) or `print_box_lid.stl` +
  `print_box_lid_lettering.stl` (lined up; load together as one object). Jack order seen from the lid side, jacks
  at the bottom: 1 left / 2 right in the row nearer the lid, 3 left / 4 right in the row nearer the back.
  Firmware and the build guide must use the same numbering for the mic corners.
  The same numbers are also raised 0.6 mm on the bottom wall beside each jack, in the box color (Sean, Dec 8):
  1 and 3 left of the left jacks, 2 and 4 right of the right jacks, upright when you tip the box to look at its bottom.
- **USB-C plug** (Dec 8): black TPU, `print_box_usb_plug_TPU.stl`: stem 12.2 x 7.2 x 2.1 (was 6.7, grew with the slot Dec 9) (0.1 mm squeeze per side
  in the 12 x 6.5 slot, stays inside the 2.5 mm wall so it can't hit the connector), 17 x 11 x 1.2 flange, pull tab.
  Snap tabs (Sean, Dec 8): a tab on each end of the stem (sticks out 0.4 mm, 1.0 deep, 3.6 long; underside
  sloped 30 deg from upright so it prints flange-down with no supports) clicks into a 0.6 mm notch cut in each
  end of the slot, 0.8-2.0 mm inside the wall (vertical faces as the box prints, so no supports). Picture
  `docs/img/cad_usb_plug.png` (`docs/cad/render_plug.py`).
  Bench box: no plug and no seal needed (under the range roof, Sean Dec 8); its gasket only keeps dust out.
- Box, lid and gasket outside corners rounded r5; corner blocks' inside joints to the walls filleted r2 (lid rib
  ends stop short of them) (Sean, Dec 8). Board posts widened to d7 so they print well.
- Heltec: 4 posts d7 x 8 mm with 1.8 mm pilots (M2) at 14 x 29 mm, centered x 93.2, y 34.5 (moved 2 mm left to clear
  the corner block). **Checked on the real board Dec 9 (Sean):** 14 x 29 mm is right; the holes nearest the USB-C are
  17.5 mm from the inside of the USB-C wall, so the posts moved 1.9 mm back (y 20.0 / 49.0); **moved 1 mm further back
  Dec 10 (y 21.0 / 50.0, Sean) to make room for the battery cable plug.** Perfboard: 4 posts d7 x 5 at 38 x 38 mm since Dec 10
  (x 37.5/75.5, y 35.5/73.5; were 38 x 30)
  (drill the cut board to match). Battery holder: no hole in the back (Sean, Dec 8): held with double-sided tape or hot
  glue, ~1.5 mm right of the corner blocks.
- Jack holes and button hole checked good on the printed box (Sean, Dec 9).
- Bottom wall: 4 jack holes 6.5 mm (1/4 in) in a square, x 49.5/63.5, z 11.5/23.5; USB-C slot 12 x 7 at x 93.2
  (center z 11; was 6.5, printed ~6.2, opened to 7 by Sean Dec 9). Top wall: button hole 12.2 (x 95.2), antenna hole 6.5
  (x 70.5), both at mid-depth. No solar hole (Sean, Dec 8): drill a 1/4 in hole in the right wall if solar is added. Back: no holes; ears top and bottom at x 28 with 5 mm holes.
- No thin spot for the GPS: plastic doesn't block it. **GPS clip** (Sean OK'd Dec 9, mockup `docs/img/mock_gps_clip.png`):
  two L rails on the inside of the top wall, slot x 61.7-78.3, lips 0.9 mm over the board edges, 4.05 mm from the
  wall (patch 2.1 + board 1.65 + 0.3), z 2.5-16 (stops below the module's plug). Module (Quectel L76K board): 16 x 18
  x 1.65 board, 15 x 15 x 2.1 patch, 8-pin plug on the back along a 16 mm edge (goes at the top).

### Tilt sensor and calibration shot (Sean, Dec 8)
- Why: a frame lean the program doesn't know shifts every hit ~0.2 in per degree (`hit_math.md`).
- **Tilt sensor:** GY-521 (MPU-6050) board, 21 x 16 mm, ~$3, in the target box. It stands on its edge in the ~9 mm
  gap between the left wall and the battery holder, pins toward the lid, in a printed slot (two rails on the left
  wall), with a dab of hot glue. Wires: VCC 3V3, GND, SDA GPIO17, SCL GPIO18 (the screen's I2C pins, free because
  the boards have no screen).
  - The box must be strapped flat to a frame upright (zip ties or hose clamps through the ears) so it leans with the
    frame.
  - Zero it once with the frame plumb; after that it reads the lean at each setup (~0.5 deg; cheap sensors drift a
    little with temperature).
  - It can't see the frame turned left or right (gravity doesn't change).
  - **Which way the box faces (Dec 17, fw 0.5.2):** a zero only teaches the sensor which way is up, not which way the
    shooter is; the program assumed the box flat behind the pipe. Sean's sits beside the pipe, a quarter turn round
    from the guide's picture (lid facing out to the shooter's right, antenna downrange; fine there), so a 3.5 deg tip back read as lean -0.2, roll 3.5. Now the target learns it: zero it plumb, tip the frame
    straight back (a 1 in book under both front legs), `TIPPED` (Range Book: Frame is tipped back now). Works for any
    turn, kept in flash, needed once. Sums in `tilt_math.h`, checked by `test/tilt_test.cpp`.
  - **Live tilt (Sean, Dec 17, fw 0.5.3):** Range Book's Tilt sensor pop-up shows lean and roll about 3 times a second
    while plumbing the frame. The phone repeats `LEVEL ON` every 4 s, the bench box passes it on ('L'), the target sends
    'T' packets and stops by itself when the asking stops (pop-up closed, phone gone), then sends one normal status.
    Simulator: `--level`, `--level-lost`: shots during it are still reported.
  - **Live tilt at the target (Sean's idea, Dec 17, fw 0.5.4):** the phone connects straight to the target box, because the
    bench box's Bluetooth doesn't reach downrange. The box's Bluetooth is on for 2 min after it's switched on and stays on
    while a phone is connected (and 2 min after). Characteristic `bac90008-...`: write `ON`, `OFF`, `ZERO` or `TIPPED`; it
    notifies `{"tl":[lean,roll,sway,flags]}` 5 times a second, `{"zero":1}` and `{"tipped":1}` (0 = didn't work). Quiet
    again as soon as the phone leaves. The way through the bench box (0.5.3) stays, for boxes close together.
    Simulator: in `--ota`.
  - **Wind sway (Sean asked Dec 8):** read the MPU-6050 continuously (~500 Hz; it can do 1 kHz) and keep the tilt
    at the exact moment of each crack. Use its gyro too (complementary filter): the accelerometer alone reads swing
    as tilt, the gyro alone drifts; together ~0.1-0.2 deg while moving. The gyro also sees left-right twist in the
    short term (not long term: it drifts, so the calibration shot stays the reference). Report sway to Range Book
    ("frame moving 2 deg"); better still, stiffen the frame (stakes, guy lines).
  - Mockup `docs/img/mock_box_tilt.png` (`docs/cad/render_tilt.py`). **Ordered Dec 8** (6-pack, $17.99, on the parts
    list). Slot added to the box CAD Dec 8 (Sean): two rails on the left wall, 5.5 mm out
    from it, 4.4 tall (y 32.5-36.9 and 56.1-60.5), 13.5 high from the back wall, each with a 2.0 x 1.2 mm groove
    (x 3.9-5.9) for the board's short ends (sized for 21.2 x 16.4 x 1.6 mm: board in 35.9-57.1, 0.2 mm play each end).
    Prints on the box's back, no supports. Picture `docs/img/cad_box_tilt.png` (`docs/cad/render_tilt.py`).
    **Check the groove against the real board with calipers** (clones vary; components near its ends must clear the
    2.1 mm front lip).
- **Calibration shot (Range Book):** shoot once, compare SNAPR's spot with the real hole, apply the difference to
  every later shot at that setup.
  - It fixes lean, turn and frame-measuring errors at once, because they all shift every hit by the same amount.
  - The aim doesn't matter: any hit on the paper works. One shot is good to ~0.15 in; average 2-3 for better.
  - Ways to give it the real hole:
    - tap it on a picture of the target;
    - type a tape measurement from the frame;
    - Sean's idea: walk down and take a phone picture of the whole frame. The four mic pods are known points, so the
      app can square up the photo and find the hole relative to the pods. That needs all four pods in the shot, or
      the paper's position on the frame known.
  - Redo it if the frame is moved or bumped.

- **Chosen Dec 7: 3.5 mm stereo headphone jacks on the boxes only** (tip/ring/sleeve = signal/power/ground). Each pod
  is hardwired: a ready-made male-male stereo aux cable (10 ft as ordered, shielded) with one plug cut off, soldered into the pod
  and sealed where it enters. Fewer joints, no jack in the pod to get wet. A spare pod = a spare pod with its own lead.
  - Cheap aux cables often have enamel-coated strands: tin the ends with a hot iron and a blob of solder (it burns the
    enamel off) and check each wire with the meter before soldering to the mic board.
  - No lock: loop the cable round the frame so a tug doesn't reach the plug. Not weatherproof: jacks on the box's
    bottom face.
  - **Plug in with the power off**: a plug sliding in briefly touches the wrong contacts and can short power.
- If it needs to be weatherproof later: GX12 4-pin "aviation" plugs (screw-locking, rain-OK with caps; ~$2-3 a pair)
  with shielded 3-core cable, or M8 industrial (IP67, $5-10 with cable). Nothing else changes. Carry a spare pod: one will get shot sooner or later.
- Brain box on perfboard, no custom PCB. A PCB only if several get built or others want them.
- Optional AR500 strip below the sensors to deflect low shots.

## Power
- The Heltec charges a single Li-ion/LiPo cell through its USB-C (battery socket "Bat", 1.25 mm 2-pin; also a solar
  input), so no BLIPR-style holder/charger board.
- Target unit: an 18650 (protected cell) in a plain holder (Sean has holders and spare cells), wired to the board's
  battery lead. Draw ~100-150 mA with GPS: all day.
- Bench box: an 18650 too for the first build; later maybe a flat 1S 3.7 V LiPo, e.g. JLJLUP 103450 2000 mAh
  (34 x 52 x 10 mm, protection circuit built in). It has a PH 2.0 plug: cut it off and solder to the 1.25 mm lead that
  comes with the Heltec (red to red, one wire at a time) or use an adapter lead.
- Always check polarity (red to the board's +) before plugging in: battery plugs vary.
- **On/off switch** (12 mm latching push button with a 3-6 V LED ring that lights when on) in the battery's + wire in each box, ahead of everything (board, LM339, mics). The Heltec has no
  power switch of its own, and the LM339 draws ~1.3 mA all the time (an 18650 flat in 2-3 months on the shelf).
  The switch also sits between the battery and the Heltec's charger, so charge over USB-C with the switch **on**.
- LM339 powered from the battery (~3.7-4.2 V), not the board's 3.3 V: at 3.3 V its inputs only work up to ~1.8 V, too
  tight for the mic signal (centered at ~1.65 V). Its outputs are open-collector, pulled up to 3.3 V, so the S3's pins
  stay safe.

- **Battery life, estimated (Dec 8, measure in the bench test):** target unit ~70-90 mA on (CPU awake to listen,
  GPS ~25 mA), so one 18650 (~3000 mAh) lasts ~30-35 h on; a range unit without GPS ~50 mA, ~50-60 h (about a week
  at 8 h/day); two cells double it. Charging: Heltec's own charger ~6-8 h; a plain 18650 charger at 1-2 A ~2-3 h
  (swap cells).
- **Solar (Sean, Dec 8):** a small 5-6 V panel on top of each target frame to keep the cell topped up, so range
  units never need charging. Confirmed from Heltec's V4 pictures: it has an SH1.25-2P solar panel socket on the back, next to the battery socket.

## Bench-test wiring (drafted Dec 7, waiting for Sean's check)
Full picture and wire list: `docs/bench_wiring.html`; step-by-step guide with a picture per job (NOT-ASS style):
`docs/SNAPR Bench Build Guide.docx`, built by `docs/make_build_doc.py` + `docs/build_pictures.py`. In short:
- Heltec V4 header J3 (from Heltec's V4 datasheet): pin 1 GND, pin 2 3V3, GPIO4 and GPIO6 free (comparator inputs).
  Board uses GPIO8-14 (LoRa), 17/18/21 (OLED), 1+37 (battery read), 35 (LED), 36 (Vext), 38-42 (GNSS: PPS on 41),
  19/20 (USB), 0 (button). Other free-ish pins for the target unit's 4 mics: 33, 47, 48, 45/46/3 with care.
- Mic on 3V3 (rests ~1.65 V). LM339 on switched battery, 100 nF across pins 3/12. Both halves on one mic: pin 4 + pot A
  (above rest, pin 5) fires on an upward crack, pin 7 + pot B (below rest, pin 6) on a downward one. Outputs pull LOW
  (fast edge) to GPIO4 (pin 2) and GPIO6 (pin 1), using the S3's internal pull-ups (no resistors; only the falling
  edge is timed, so the slow rise doesn't matter). Spare halves' inputs (8-11) to GND.
- No hysteresis resistors: firmware takes the first edge and ignores the rest for a while.
- Bench test answers which way this mic's signal moves first; then the target unit uses one half per mic.

## Bench test program (drafted Dec 8, not run on hardware)
`firmware/SnaprBenchTest`: MCPWM capture (group 0, 80 MHz = 12.5 ns ticks) on GPIO4 and GPIO6, falling edge, internal
pull-ups. After the first edge it waits 5 ms for the other, prints `shot N: UP first, DOWN x us later` over USB serial,
blinks the LED, ignores everything for 300 ms. Warns if a pin sits LOW at rest (level too close). Compiles with
`arduino-cli compile --fqbn esp32:esp32:heltec_wifi_lora_32_V4:CDCOnBoot=cdc firmware/SnaprBenchTest`.

## Target-unit wiring (drafted Dec 8, waiting for Sean's check)
Guide: `docs/SNAPR Target Build Guide.docx` (`make_remote_doc.py` + `remote_pictures.py`). Assumes the crack moves the
mic signal UP (bench test confirms): mic on each comparator's - input, pot on its + input at rest + 0.10 V.
- Jacks (3.5 mm stereo, box wall): T = mic signal, R = 3V3, S = GND. Sleeve lugs daisy-chained (GND line) and ring lugs
  daisy-chained (3V3 line) on the jacks themselves; that keeps the tip wires from crossing anything.
- Channels: mic 1 -> pin 4 (pot 1 -> pin 5), OUT1 pin 2 -> **GPIO6** (was GPIO46: the V4 uses 46 for its LoRa power
  amplifier, GC1109 CPS, per Meshtastic's heltec_v4 variant; moved Dec 8); mic 2 -> pin 6 (pot 2 -> 7), OUT2 pin 1 -> GPIO45;
  mic 3 -> pin 8 (pot 3 -> 9), OUT3 pin 14 -> GPIO3; mic 4 -> pin 10 (pot 4 -> 11), OUT4 pin 13 -> GPIO4.
- 45 is a strapping pin but safe here: the LM339 can only pull LOW (its default), never high. All four on header J3.
  If one misbehaves, GPIO47/48 on J2 are the spares. Taken by the board (don't use): 1, 2, 5, 7, 8-14, 17/18 (tilt
  sensor), 34-42, 46.
- Firmware note: an S3 MCPWM group has 3 capture channels, so the 4th mic goes on group 1 with its own timer. Route one
  mic's pin to a capture channel in both groups (or GPS PPS to both) to measure the offset between the two timers.
- If the crack goes DOWN: swap mic and pot at the chip on each channel and set levels below rest.

## Target program (drafted Dec 8, compiles, NOT run on hardware)
`firmware/SnaprTarget` (radio packets: `firmware/SnaprTarget/PROTOCOL.md`). Needs RadioLib (8.0, installed with
`arduino-cli lib install RadioLib`). Compiles for `esp32:esp32:heltec_wifi_lora_32_V4:CDCOnBoot=cdc` (416 KB).
- **Capture** (`capture.cpp`): MCPWM group 0 times mics 1-3, group 1 times mic 3 again (same pin), mic 4 and GPS PPS;
  mic 3 seen by both gives the exact offset between the two timers on every shot. Both edges: the time the comparator
  stays LOW tells a crack (short) from a muzzle blast (long; threshold 400 us, to tune at the range). Window 8 ms
  after the first edge, then 40 ms lockout, timed from the event in `capture.cpp` (so the mics listen again while
  the hit is being sent and the muzzle blast is still caught; changed Dec 9 after the shot simulator found blasts
  lost). Muzzle blasts are recognized (long pulses) and ignored: not sent to the bench (Sean, Dec 9: GPS gives the
  time of flight, and the blast isn't reliable at distance, suppressed or beside other shooters).
  **Echoes (Dec 29, target 0.5.8):** on Dec 27, 444 of 915 bangs were followed by a second "hit" 48 ms later, the instant
  the lockout ended: the mics were still firing on echoes. After the lockout the box now also waits until no mic has
  fired for 5 ms (`QUIET_GAP_US`), at most 150 ms after the event (`QUIET_MAX_MS`), before a new event can start.
  Simulator `--others 2 --ring 60`: junk hits about halved, a few more of our own shots through.
  **Test mode "every crossing" (Dec 29, fw 0.6.0, both boxes):** normally only the FIRST time each mic's signal crosses
  the trigger level is kept, so frame noise that arrives ahead of the crack hides the crack. With `EDGES ON` (Range Book:
  Settings, Test mode) the target keeps up to 6 crossings per mic inside the 8 ms window, with how long each lasted, and
  sends them behind the hit; the bench passes them on as `"e"` (PROTOCOL.md), Range Book shows "fired 2/1/3/1" in the
  shot log and writes them to the CSV. For the no-sheet test: is there anything ahead of the crack, how far ahead, and
  does the crack still show behind it. Hits take about 160 ms on air instead of 67. Simulator `--edges`.
- **Solver** (`solver.cpp`, same maths as `docs/sim/`): float grid start +/- 4 m, then Gauss-Newton from the best 4
  grid points and from each mic's own spot (hits within ~2 in of a mic sat on a crease and the single-start solver
  got them wrong by up to 5 in; found by the Mac test `firmware/SnaprTarget/test/solver_test.cpp`). With 3 mics a far
  miss has two exact answers: it takes the one nearer the center. Uses the frame lean and the bullet's descent angle.
- **Tilt** (`tilt.cpp`): MPU-6050 at 500 Hz in its own task, gyro + accelerometer blended, 0.5 s history so each shot
  gets the tilt at its instant; sway over 4 s. `zero` command (or config packet) stores "up" with the frame plumb.
  Assumes the board sits in the slot with its X axis pointing at the back wall (check: lean the frame back, the lean
  should go +).
- **GPS second (Dec 29, fw 0.5.9, both boxes):** the second belonging to a pulse = pulse count + an offset. Each RMC line
  gives a reading of that offset; a line read late (after the next pulse was counted) reads 1 too low, never too high, so
  the highest of the last 5 readings is used. Before, a late line put a shot exactly 1 s early (4 of 1,309 bench shots on
  Dec 27). A shot is also stamped when the text for the last pulse or two hasn't been read yet. Simulator `--gps-late`.
- **GPS** (`gps.cpp`): PPS edge timed by capture, UTC second from the RMC sentence; each hit carries the GPS time the
  bullet crossed the plane (for time of flight). **Radio**: 915 MHz SF9 500 kHz, ~21 dBm with the V4's front end;
  hits sent one at a time, each resent until the bench acks (3 tries); status every 30 s for
  the first 5 min, then every 2 min (Dec 15). As the radio switches off after each packet it puts one blip on mics 1
  and 3 (measured on the board Dec 15); the target forgets edges from that moment, unless all 4 mics have one.
  **Switch-on blip (Dec 29, target 0.6.1):** on a V4.3 with its amplifier really sending, the transmitter switching ON
  sets off mics 4 and 2 instead: 6.80-6.90 ms after `radioSend()` is called, on every send, for 0.35-0.75 ms (the
  radio chip takes that long to start: 5 ms for its clock). That edge opened an event only the loop can close, and the
  loop is busy sending, so the mics were deaf for the rest of the packet. The capture interrupt now throws out start
  edges 5.5-8.5 ms after a send starts (`RADIO_ON_FROM_US`, `RADIO_ON_TO_US`); on the board 0 of 23 sends make an
  event (12 of 12 before). USB command `radio N` sends N status packets and lists every mic edge around each one:
  run it after changing the board or the radio library, to see the edges still fall in that span. A ~40-byte
  packet is ~67 ms on air (74 ms from call to return). Config from the bench: frame size, temperature,
  bullet speed at the target, descent angle, distance limit, zero tilt.
- USB serial (115200): prints every event; commands `show`, `frame W H`, `temp`, `speed`, `descent`, `limit`, `pair`,
  `zero`, `test X Y` (solves a made-up hit, to check it on the board without a gun), `status`, `radio N`.
- Still to do: tune the crack/blast pulse threshold and RMS limit with real shots; check the battery divider figure
  with a meter.

## Bench program (drafted Dec 8, compiles, NOT run on hardware)
`firmware/SnaprBench` (Bluetooth API: `firmware/SnaprBench/PROTOCOL.md`; 652 KB). `radio.*` and `gps.*` are the same
files in both programs: change both together.
- Bench mic on GPIO4 (LM339 OUT1, as on the bench-test board), timed with GPS PPS by MCPWM; 5 ms window to measure
  the pulse, 250 ms lockout (without stopping the loop, so hits are acked at once). Each bang goes to Range Book as a Shot with its GPS time.
- Receives hits/blasts/status, acks at once, drops resends. Time of flight = hit's GPS crossing time - latest bench
  shot's GPS time (0-4 s); without GPS, `ago` (ms by the local clock, ~50-100 ms late) only for matching.
- Bluetooth "RB SNAPR", same layout as BLIPR (Hit, Status, Command, Shot). Range Book does BLIPR's time window,
  the bench-mic distance correction, calibration offset, roll, plotting and BC. Settings to the target with `SET`
  (resent until acked). Keeps the last 100 hits for `SYNC`.

## Frame plan (Dec 9, mockup `docs/img/mock_frame.png`, `docs/frame_pictures.py`)

Build guide: `docs/SNAPR Target Frame Guide.docx` (`make_frame_doc.py`; step pictures `img/frame_*.png`). Split out of
the Target Build Guide Dec 9, which now covers only the wiring and the box. Marking: 34 5/16 in (871 mm) down from
the upright's top end to the T block's top edge (left upright). The right-hand T goes on upside down (long sleeve up,
which would hide that line), so the right upright is marked 36 1/16 in (916 mm) down and the T block's BOTTOM edge
goes on it (block is 45 mm). Easiest check: sound hole to sound hole 36 in on both sides. Diagonals 43 1/4 in (1099 mm).
Sheet: 2 1/2 in squares cut off its corners to clear the fittings. All four guides reviewed for a beginner Dec 9
(shared "New to electronics?" pages and word list in `docs/guide_basics.py`).
v1 (3 x 3 ft, OK'd by Sean Dec 9) changed the same day to **v2: 24 in wide x 36 in tall** (Sean: a 2 x 3 ft plastic
sheet zip-tied straight to the pipes; 11 x 17 paper; 100 yd for now). Simulated (`snapr_sim --frame 24 36`): every hit
within 0.06 in at 100 yd, same as 3 x 3. **Sean OK'd v2 Dec 9.**
PVC frame on the printed fittings already modeled (`docs/cad/pvc/`): 2 elbows on top, 2 Ts at the bottom.
- Mics 24 in (610 mm) across and 36 in (914 mm) up and down, pipe center to center. In Range Book / `SET`: w=610
  h=914 (measure the real ones). Bottom pipe 30 in up, center 48 in up (slide the Ts to change it). Uprights run in
  one piece from the feet, through the Ts, into the elbows.
- Feet: a store-bought 1" T at the bottom of each upright with two 10 in legs (front and back), dry-fitted, a sandbag
  on each back leg. Where stakes are allowed, 1/2" rebar inside the uprights instead.
- **Changed Dec 29, 2026: no sheet on the frame** (see "First range day" at the top). As first planned:
  the 2 x 3 ft plastic sheet is zip-tied behind all four pipes (its edges land on the pipe centers; holes ~1 in in
  from each edge clear the pipe), ~1 in behind the mics. Paper (11 x 17) in the middle: 6.5 in clear of each upright.
  Sheet in FRONT also works (Sean will do this, Dec 10; guide stays "behind"): cut the corners away so no pod is
  covered (a sheet over a sound hole muffles the crack). Paper depth doesn't matter: 1.5 in in front or behind the
  mic plane shifts a hit only ~0.005 in straight on, ~0.015 in from a bench 3 ft to the side.
- Target box strapped flat behind the right upright just below the bottom T (2 hose clamps): low and behind the pipe;
  the 10 ft cable to mic 1 easily reaches (~5.5 ft needed). Cables run along the back of the pipes.
- Cut list, from two 10 ft sticks of 1" Sch 40 PVC (cut ends square): stick 1 = top pipe 22 3/8 in (569 mm, frame
  width - 41 mm) + upright 64 in + 2 legs 10 in; stick 2 = bottom pipe 22 3/8 in + upright 64 in + 2 legs 10 in
  (~13 in spare on each).
- Buy: 2 x 1" Sch 40 PVC 10 ft, 2 x 1" PVC slip T, 4 x 1" slip caps (leg ends, optional), 8 x M4 x 50 bolts + 8
  lock nuts + 16 washers, 2 hose clamps (~2-3 in), zip ties, the 2 x 3 ft plastic sheet, 2 sandbags; hacksaw or PVC
  cutter.
- Print: 2 elbows (`print_pvc_corner_x4.stl` has 4: print 2), 1 right T (`print_pvc_tee_right.stl`) + 1 left T (`print_pvc_tee_left.stl`), 4 covers. Test-fit the
  bore on real pipe first (open it to 34.3 if tight).
- **Measurements for building (Sean asked Dec 9; from the CAD: corner block 45 mm, its top edge 22.5 mm above the
  mic; each sleeve ends 60.5 mm from the mic):**
  - **Cut the two horizontal pipes (top and bottom) to 22 3/8 in (569 mm) each.** Square ends.
  - **Mark (Dec 12, Sean): 32 13/16 in (833 mm) down from the top of the BARE upright, the TOP of the T's sleeve on it**
    (frame height - 81 mm: the upright's top stops 20.5 mm below the elbow's mic, the T's sleeve ends 60.5 mm above
    its mic). Check: elbow sleeve end to T sleeve top 31 1/4 in (793 mm, height - 121 mm). Range Book's cut list uses the same.
    Before Dec 12:**Up and down, mark the uprights so the T sits right (Dec 10, both Ts sleeve up):** 36 1/16 in (916 mm) down from
    the upright's top end, the T block's BOTTOM edge on the line; elbow sleeve end to T sleeve top 31 1/8 in (791 mm).
    Older numbers (left T sleeve down): from the bottom end of the elbow's sleeve to the top edge of
    the T's orange block = **32 3/4 in (831 mm)**. Same thing measured another way: top edge of the elbow's block to
    top edge of the T's block = **36 in (914 mm)**. The pod and its cover are flush with the block top (pod side moved in 1 mm Dec 9).
  - Check: outside edge of one top elbow block to the other = 25 3/4 in (655 mm); same at the bottom Ts.
- Set up: square it by the diagonals; `ZERO` once at home with the frame plumb (saved in flash; again only if the box moves on the frame; frame guide section 10, Dec 10); at the range just about plumb (lean is measured); type in the real width and height.
- **Other frame sizes (Dec 12, Sean):** cross pipes = W - 41 mm (1 5/8 in), uprights = H + 28 in (bottom pipe ~30 in
  up), mark = H - 81 mm down from the top of the bare upright for the top of the T's sleeve (was H + 2 mm for the block's bottom edge until Dec 12), legs 10 in. Table for 18 x 24 to 48 x 72 in the frame guide ("Other frame
  sizes", `_cuts()` in make_frame_doc_v2.py); calculator popup built in Range Book's SNAPR page Dec 12 (Settings card > PVC cut list; dev 4a068af, mockup `docs/mockup_pvc_calc.html`).
- Wood option (corner caps, `docs/cad/wood/`) stays for frames built from lumber or a range's own stand.

## Shot simulator (Dec 9, `firmware/sim`)
Runs the real target and bench programs together on the Mac (`make -C firmware/sim && firmware/sim/snapr_sim`;
`--help` for options). Fake hardware underneath: the 80 MHz capture timers (they wrap at a random moment), GPS
pulses and NMEA text (the run crosses UTC midnight), the LoRa radio with real air time, half duplex and optional
packet loss, flash, the tilt sensor, and Bluetooth with a fake phone that sends `SET`, `ZERO`, `STATUS`, `SYNC`.
Its own physics makes each shot's mic edges (crack, muzzle blast, bench mic, an echo); at the end every hit the phone
got is checked against the truth: position, time of flight, 3-mic shots, the distance limit, blasts, settings, SYNC.
- Results Dec 9 (after the fixes below): all hits within ~0.06 in (0.3 us mic scatter), time of flight within ~2-4 us,
  50 to 1000 yd, 40 shots, 10-30 % radio loss with no hit lost or doubled.
- Dec 9, after these fixes: the blast message was dropped altogether (see Target program); the simulator still sends
  each blast to the target and checks it never becomes a hit.
- Found and fixed Dec 9: (1) the bench's 250 ms lockout was a `delay()`, so a hit landing in it was acked late and the
  ack collided with the target's blast packet; the resends collided the same way and the blast was lost. (2) The
  target sent the blast while still waiting for the hit's ack; now one packet at a time. (3) The target's lockout
  started after the hit was sent (70 ms on air + 30 ms LED), so blasts were missed at 50 yd and sometimes at 100 yd.
- Found and fixed Dec 9: if the S3 won't let mic 3's pin feed two capture channels (`--no-shared-pin`), the target
  never learned the offset between its two timers (mic 4 unused, no GPS time). Now it reads both timers by software
  catch at start-up (g0, g1, g1, g0, averaged, median of 7) and uses that; same results as the shared pin in the sim.
- What it can't test: the real radio range, real comparator pulses, the MPU-6050 code (`tilt.cpp` is replaced by a
  fake), timing of code that runs long on the real chip (the sim's code takes no time).

## Relation to BLIPR (Sean's plan, Dec 7)
1. First: a **separate small bench box** (Heltec + GPS + mic pod) beside BLIPR; Range Book ties them together.
2. Down the road: an **add-on module that plugs into BLIPR and takes its power** (LoRa + GPS on a small board, a short
   cable to BLIPR's Teensy/ESP32). Then the Teensy stamps the shot on GPS time from the radar trigger (no bench mic),
   one box on the bench, and plain BLIPR stays as it is for builders who don't want SNAPR.
   - Watch radio noise: BLIPR spent weeks fixing interference into its radar (ESP32 Bluetooth bursts, I2C, screen).
     LoRa should send only after the shot result (like BLIPR's quiet mode); the GPS module's clock is a new source.
- Not a combined BLIPR v2 for now: it would risk a proven design and cost every builder more.

## Range Book
- Live target already draws holes; SNAPR feeds hit positions instead of camera photos (works at long range and in
  mirage, and shows misses). Range Book rules are in the BLIPR repo's CLAUDE.md (app work on `dev`, release to `main`
  only when Sean says so).

## Ideas for later (Dec 11, Sean; not built)
- **Marker caps for odd targets** (OK'd by Sean Dec 11; modeled Dec 11 in `docs/cad/marker/`: four .sc files,
  `print_marker_cap_N_2color.3mf` plus white/black STLs, picture `docs/img/cad_marker_cap.png`, made by
  `make_marker_cap.py`; each print file's face decoded as its own tag id, centered; prints face down on textured PEI
  (matte); not printed yet; mockup `docs/img/mock_marker_cap.png`, script `docs/mockup_marker_cap.py`): for
  mics added to an existing target (long-range steel can be 6 x 6 ft and not square); the PVC frame doesn't need it.
  Four reusable 75 mm caps, white face with a black AprilTag 36h11 (ids 1-4), 2-color matte print, socket 14.2 mm
  (3 crush ribs) over the cover's 14 mm housing, resting on the housing top; tag center = mic center; big number on
  the back, in its mic's corner since Dec 16 (looking at the back: 1 top left, 2 top right, 3 bottom left, 4 bottom
  right; all four on one plate: `SNAPR_Target_Corner_Markers.3mf`). Use: caps on, tape mic 1 to mic 2 (sets the scale: a letter-size sheet is too small a baseline for 6 ft),
  one straight-on photo, as close as still fits all four caps, the app finds the four tags and works out the
  positions, caps off.
  **Built Dec 11 (not tried on a real photo yet):** firmware fw 0.3.0: bench `MICS x1 y1 ... x4 y4` (mm) / `MICS OFF`,
  radio packet 'M', kept in the target's flash (key "m"), status `"mics":1`; the target solves with them instead of
  W x H (simulator `--mics`: odd 6 ft layout, all hits within 0.03 in). Reader `tools/caps/snapr_caps.js` (no
  libraries): finds the tags, reads ids 1-4, measures each edge to a fraction of a pixel, then one least-squares fit
  of the target's plane from all 16 corners (a photo a few degrees off straight-on is fine) and scales by the tape.
  It also says how sure it is (corners nudged by the fit's own noise, 24 times). Made-up 12 MP photos
  (`make_test_photos.py`, `test_caps.js`): 6 ft target filling ~2/3 of the photo, 2-7 mm (0.1-0.3 in); 3 ft frame
  close up, under 0.1 mm. Closer = better; the tape keeps the scale right. Range Book: Tools > SNAPR card "Mic
  positions from a photo" (same reader inlined): tape box, photo, found caps drawn, X/Y table, mic-to-mic distances,
  "Send to the target", "Use the frame rectangle"; the hit plot draws the photo positions (dashed); Send settings
  leaves w/h out while photo positions are on; Simulate understands MICS.
- **Paper target in the caps photo, and long-range targets (Dec 11, Sean; built, not tried on a real photo):** the
  same photo also finds a printed Range Book target between the caps (Range Book's own corner-square finder, run on
  the part of the photo inside the caps with the caps painted over), and turns its aim points into mm from the mics'
  middle (the caps' plane, so a photo a little off straight-on is fine). "Use this paper target only" keeps just the
  aim points (PVC frame: mics already exact); "Send to the target" keeps both. Multi-aim pages: pick the aim point
  you shoot at above the hits; each hit keeps the one picked when it came in. Hit log column "From aim" (e.g. 1.87 in
  left, 0.92 in high), a summary line (group middle and last hit from the aim point), the paper and its aim points
  on the plot, CSV columns. Made-up photos: aim points within 0.4-1.4 mm (frame and 6 ft target).
  New Range Book printable targets "Long range: big diamond" (mockup `docs/img/mock_lr_target.png`, OK'd Dec 11 for
  24 x 36, Sean also wanted Letter, 11 x 17 and two Letter pages): black diamond, orange inside, white square with
  the normal RB aim point; on the 24 x 36 poster (new Range Book paper size) also four black bars. They use Range
  Book's corner squares, not the mockup's tags 5-8, so Live target reads them too; a small black square on the right
  side marks a long-range page. Poster corner squares 3 in from the edges so the caps on the frame's corners don't
  cover them; its side bars sit halfway down each side, where no other RB page is dark, which tells it from a Letter
  page. Range Book 2.55.76 (dev).
- **Hits plot views (Dec 11, Sean; built in Range Book dev):** Paper (zoomed to the group once the aim point has 2+
  hits; far strays left out of the zoom), Whole frame (the frame and shots up to 1 ft outside it), Everything (every
  shot since the paper target was picked). Pinch / wheel to zoom, drag, double-tap or Fit to go back; a new shot
  snaps back. Newest shot red, numbers inside the dots. Shots outside the frame: hollow orange dot in a dashed ring
  sized to the rough error from hit_math.md (~0.45 in 2 ft from the middle of a 3 ft frame, 1.3 in at 3 ft, 7 in at
  5 ft; smaller frames worse); shots off the screen: orange arrow at the edge with the distance from the aim point.
  The group summary counts only shots on the paper ("N off the paper, not counted"). Mockup
  `docs/img/mock_plot_misses.png`.
- **Shooting screen (Dec 11, Sean; Range Book dev):** "Open the shooting screen" on the SNAPR page opens a full screen
  laid out like Live target: the hits plot where the camera picture goes (printed target drawn where the photo found
  it), the strip under it (shots, group size in in + MOA/MIL, mean radius, center from aim), and a side panel (aim
  points on a small copy of the paper, shots per aim point, distance, switches for shot numbers and velocities, the
  velocity list with avg/SD/ES). Holes: ring with the shot's order on that aim point inside, velocity on a tag beside
  it. Velocities come from a BLIPR connected on that screen: each hit takes the BLIPR shot heard up to 6 s before it.
  Optional reference sheet on the target face would also place the paper/bull relative to the mics.
- **Steel targets:** the crack still reaches the mics. The shock that reaches a mic r from the bullet's path comes
  from a point r/sqrt(M^2-1) upstream, before the plate, and arrives ahead of the impact noise by
  (1 - sqrt(M^2-1)/M) r/c: ~0.11 r/c at Mach 2.2 (~165 us at 0.5 m), ~0.36 r/c at Mach 1.3. Timing is to
  microseconds, so the crack is still first. Best: mic plane a foot or two IN FRONT of the steel and outside the
  plate, so the bullet crosses the mic plane before it hits, the same as paper. Open: (1) the ring right after the
  crack may stretch the comparator pulse so the target calls it a muzzle blast (long pulse) and ignores it; the
  blast test would need to change for steel. (2) Bullet splash sprays out along the plate face: mics and cables out
  of it (forward of the plate, shielded). (3) Box not behind steel (LoRa). Try on steel before promising it.

## Open questions
- Exact Heltec GPS board model and its capture-capable pins; LoRa sync as a no-GPS fallback.
- The shock-cone solve (published methods; needs care for angled or slower bullets), and calibration of sensor
  positions (~1 mm) and temperature.
- Frame design, sensor protection, how the target unit mounts.
- Bench mic vs BLIPR's trigger for the shot time (first build: mic; add-on: BLIPR).

## Bench (receiver) box v1 (Dec 8; mockup, then modeled in SolidCraft)
- Picture: `docs/img/mock_bench_box.png` (script `docs/mockup_pictures.py bench`). About 102 x 71 x 32 mm, lies flat
  on the bench beside BLIPR, lid up so the GPS (stuck under the lid) sees the sky.
- Inside: the ordered 2000 mAh flat LiPo (52 x 34 x 10, taped down) instead of an 18650; Heltec V4 on 4 posts,
  USB-C at the front wall; small perfboard with the LM339 (1 channel) + 1 pot.
- Walls: front = USB-C + mic hole; left = lit on/off button over the battery.
- **Built-in bench mic** (Sean, Dec 8): MAX4466 board hot-glued behind a 6 mm hole in the front wall, foam
  windscreen between; no jack, cable or pod. It only hears the shot go off (start of time of flight).
- **Mic-to-muzzle distance:** sound takes ~0.9 ms per foot, so 0.5 ft vs 3 ft is ~2.2 ms, about 2-3% in BC at
  500 yd if ignored (half that at 1000 yd). Hit marking is not affected. Range Book gets an input box for the
  distance from the muzzle to the bench box (Sean, Dec 8); within ~6 in keeps the BC error under ~0.5%. The later
  BLIPR add-on uses the radar trigger instead and needs no bench mic.
- Same build as the target box: gasket, heat-set inserts, rounded corners, SNAPR + BENCH inlaid on the lid.
- CAD (`docs/cad/bench/`): `snapr_bench_box.sc`, `.step`, `print_bench_box.stl`, `print_bench_gasket_TPU.stl`,
  `print_bench_lid_2color.3mf` (or `print_bench_lid.stl` + `print_bench_lid_lettering.stl`). 102 x 71 x 29.5 box (was 26.5, Dec 10),
  2.5 mm walls; Heltec posts d7 x 8 at x 48.2/62.2, y 21.0/50.0 (17.5 mm from the inside of the USB-C wall, Sean measured Dec 9, then 1 mm
  further back Dec 10 for the battery cable plug); perf posts d7 x 5 at x 74.5/93.9, y 23.9/56.0 (19.4 x 32.1, Dec 10); USB-C slot
  x 49.2-61.2, z 7.5-14.5 (7 mm high, Sean Dec 9); mic hole d4 at x 78.5, z 14, with the mic board's
  slot behind it (Dec 16); button d12.2 in the left wall at y 32.5, z 20.5 (2 mm up Dec 16, Sean: room for the LiPo);
  antenna SMA hole x 25 (was 55, hit the Heltec; Sean Dec 16), z 17; corner blocks + M3 insert holes 4.0 x 8 deep (was 6, both boxes, Sean Dec 16); gasket 1.5; lid 3.5 + ribs; lid screws M3 x 10.
  Picture `docs/img/cad_bench_box.png` (`docs/cad/render_bench.py`).
- **Build guide** (Dec 8; Sean OK'd the wiring as drawn): `docs/SNAPR Bench Box Build Guide.docx` (`docs/make_bench_box_doc.py`, pictures
  `docs/bench_box_pictures.py` -> `docs/img/benchbox_*.png`). New small 1-channel board (mic on pin 4, pot on pin 5,
  output pin 2 -> GPIO4; pins 6-11 grounded), LiPo through the lit button, program `firmware/SnaprBench`. The bench
  test guide's old section 7 now points to it.
- **Bigger perfboard (OK'd and done Dec 10: posts moved in the CAD, bench box guide redrawn):** the 26 x 30 mm board is too short for 3 rails + the
  DIP14 socket (~19.5 mm long) + pot with the corner screws clear. Proposed 10 x 15 holes (25.4 x 38.1 mm) at box
  x 71.5-96.9, y 20.9-59.0; posts 3 mm in from its corners (x 74.5/93.9, y 23.9/56.0; 19.4 x 32.1 apart). Layout:
  BAT+ (row 1) and 3V3 (row 3) rails at the back, GND rail at the front; socket notch toward the back; pins 8-12 one
  bare wire underneath down to the GND rail; pot left of the chip, its 3 legs wired underneath (3V3, pin 5, pin 6).
  Picture `docs/img/mock_bench_perf.png` (`docs/mockup_pictures.py perf`). After a yes: move the posts in the CAD and
  redraw the bench box guide pictures.
- **Target board too short too: bigger board (OK'd and done Dec 10: lower posts moved in the CAD, target guide
  redrawn hole for hole in `docs/remote_pictures.py`):** 17 x 14 holes can't fit
  BAT+ rail + the DIP14 socket (~8 rows with its ends) + 4 pots (4.8 x 9.5 mm bodies) + 3V3 and GND + screw margins.
  Mockup `docs/img/mock_target_perf.png` (`mockup_pictures.py tperf`): 17 x 17 holes cut to 44 x 44 mm, posts 38 x 38
  (x 37.5/75.5 as now, y 73.5 as now, lower pair y 43.5 -> 35.5); board y 32.5-76.5, ~2 mm above the jack wires
  (~y 30.5). Layout (row 0 at the GPS edge): BAT+ rail row 1; 3V3 rail one bent bare wire (a U: column 2 down to
  row 12, row 3 across, column 15 down to row 11); socket pins in columns 7 and 10, rows 6-12, notch up; pots legs
  in a column (P1 col 4 rows 9-11, P2 col 4 rows 13-15, P4 col 13 rows 8-10, P3 col 13 rows 12-14), all wired
  underneath: each pair shares its 3V3 end in the middle (to the U), outer ends GND, middle legs to pins 5/7/11/9;
  GND spine underneath column 9 (row 4 to the GND rail on row 16) with P1's GND across row 4 and P4's along row 8
  through pin 12; 100 nF under the socket, pin 3 to 12; every other pin used is joined underneath to the hole
  beside it (columns 6 and 11) and its wire solders there. The 3296W body covers the holes next to its legs, so pot
  wires solder underneath (both boxes).
- **TPU feet** (Sean, Dec 8): four black TPU feet, d12.5 x 4 with an r1 round on the bottom edge
  (`print_bench_foot_TPU_x4.stl`, print 4, flat top down), pressed into d12.4 x 0.5 mm pockets in the bottom
  corners (centers 10 mm in from the sides); 3.5 mm stand-off. They damp recoil and bench knocks so the glued-in
  mic isn't jolted into a false trigger, and stop the box creeping (keeps the muzzle distance the same).

## LoRa antennas (Sean, Dec 8)
- **Dec 11: external 915 MHz antennas ordered** (Sean, 4-pack ~$16: 7.7 in 5 dBi rubber antennas, SMA male with a 90 deg
  hinge, plus 6 in u.FL-to-SMA-female bulkhead pigtails). Both antennas stand straight UP (same polarisation; the
  bench box lies flat so its coil couldn't stand up, and the target box goes edge-on to the shooter so its coil
  couldn't lie left-right). Rough range, both low to the ground: matched coils ~900 yd solid, crossed ~300-500 yd;
  two upright 5 dBi antennas well past 1500 yd. 5 dBi is within the FCC 6 dBi limit at this power.
  - Bench box: **6.5 mm SMA hole added to the CAD Dec 11** in the back wall (the wall away from the USB-C/mic),
    x 55, z 17 (behind the Heltec, whose LoRa u.FL is underneath at its back end); `print_bench_box.stl` and `.step`
    re-exported. Mockup `docs/img/mock_bench_sma.png` (`docs/mockup_bench_sma.py`). The bench box is turned round on
    the bench (Sean Dec 11): mic/USB-C end toward the shooter so the lid lettering reads from behind the bench; the
    mic is omnidirectional and the blast is loud, the extra path is <0.3 ms.
  - Target box (Sean's idea Dec 11, v2 mockup `docs/img/mock_target_sma.png`, `docs/mockup_target_sma.py`; **in the
    CAD Dec 11**, print_box.stl and .step re-exported): **right wall**, y 68 (25 mm below the top), z 16 (halfway), between the Heltec's top end and the TR
    corner block, ~2 mm from the power button's body; checked clear inside (x 103-114.5). The hinged antenna folds up
    or down along the box's side, so edge-on it hides behind the box if the right wall faces downrange. (First idea,
    top wall x 45, dropped.)
- **Guides updated Dec 11** for the 915 MHz antennas (target box, shooting bench box, frame): parts and tools (8 mm
  wrench), the check-before-power line (pigtail on the LoRa socket, antenna screwed on), the socket through the wall
  (toothed washer inside, flat washer + nut outside), pigtail plugged in BEFORE the Heltec is screwed down, the Heltec
  CE/FCC side facing the lid (as Sean built it), the flat Bluetooth antenna on the bench box's front wall, antennas
  folded straight up (bench) / down (target, on the frame), bench box placed USB-C/mic end toward the shooter; SMA and
  Pigtail in the word lists. Coils no longer used. Old scripts and guides in docs/backup/2026-12-11/.
- Bench lid (Sean Dec 11): the lid fits either way round; its rib clears the power button nut, the rib gap ("Lid rib
  left 2") wasn't needed.
- The Heltec kit comes with a coiled spring LoRa antenna and a flat Wi-Fi/Bluetooth antenna, both on tiny u.FL
  plugs, no hinge or panel mount. Both go **inside** the boxes (radio passes through plastic): no antenna holes.
  The SMA hole was removed from the target box CAD and the bench box never had one.
- Tape or hot-glue the coil along the top inside of each box, 2-3 cm from the battery and board, **horizontal and
  left-right across the range in both boxes** (parallel, broadside to each other; never pointing at the other box).
- No metal in the path: the target box must not sit behind a steel deflector.
- Dec 9 (real parts): the board has a second u.FL (Wi-Fi/Bluetooth) on its CE/FCC side, ~18 mm from the USB-C end; that
  side faces UP in both boxes (photo Dec 11), so it's easy to reach. The board has no Bluetooth antenna of its own: the flat
  antenna (~38 x 10 mm, ~39 mm of free lead) must go on it in the bench box (fits flat on the inside of the front wall,
  left of the USB-C, above the battery: 38.7 mm between the corner block and the USB-C hole; Dec 11) (Bluetooth to the phone), off in the target box. GPS cable (8-pin 1.25 mm) is
  too short to reach the target box's top wall: lengthen ~10 cm. Antennas and GPS hot-glued (foam tape or plenty of
  glue in the target box, sun); dab of glue over each u.FL plug. Both build guides updated.
- Heights: bench ~3 ft; target box low (raising it exposes it to hits). Fine at 100 yd; at 500+ yd ground loss may
  bite. Fallback: an external 915 MHz antenna on a ~5 ft cable (u.FL-to-SMA bulkhead pigtail in the box wall, SMA
  extension or magnetic-base antenna with a long lead), raised on a stake away from the line of fire.

### Zip-tie box bracket (Dec 9, OK'd by Sean; in the frame guide section 9)
- `docs/cad/box/snapr_box_bracket.sc` (+ .step, `print_box_bracket.stl`), mockup picture `docs/img/mock_box_bracket.png`.
- Plate 5 mm (36 x 123 strip + two ear tabs) that the box's two ears bolt to (M4, holes 107 mm apart, 30.5 mm off the
  pipe line so the nuts clear the saddle); three 14 mm saddle pads with a 33.8 mm groove sit on the 1" PVC upright;
  a 5.5 x 3 mm zip-tie slot through each pad. Box sits centered on the pipe. Prints plate down, no supports. ~35 cm3; Sean's slicer says ~22 g. Replaces the hose clamps;
  M4 x 16 bolts box to bracket. Picture `docs/img/cad_box_bracket.png` (scratchpad render script).
- **Dec 10 (Sean): both boards bigger + Heltec 1 mm back.** Target box: lower perf posts y 43.5 -> 35.5. Bench box:
  perf posts to x 74.5/93.9, y 23.9/56.0. Both boxes: Heltec posts y 20/49 -> 21/50 (1 mm away from the USB-C wall,
  room for the battery cable plug). STLs/STEPs re-exported; **a box already printed needs reprinting.** Both guides'
  board pictures are now to scale, hole for hole (solid = on top, dashed = bare links underneath).
- **Dec 10 (Sean): bench button vs lid rib.** The button hole's top was 1.9 mm below the rim and the lid's left rib
  (down to z 25) would hit the button's nut (16 mm across, Sean measured Dec 10; checked: fits the rib gap even corner to corner, ~18.5). Fix (mockup `docs/img/mock_bench_button_fix.png`,
  OK'd): box 3 mm taller (26.5 -> 29.5; corner blocks 27, inserts from z 23.5; gasket, lid, ribs and lettering up 3 mm;
  closed ~35 mm), button unchanged at z 18.5 (now 4.9 mm below the rim), and the lid's left rib has a gap at
  y 22-43 over the button (two pieces, y 13-22 and 43-58). Lid screws, inserts and gasket unchanged (gasket file not
  re-exported). The nut reaches ~8 mm below the button's center, so the LiPo sits ~4 mm off the left wall (guide says so).
  Box and lid need printing again; gasket and feet don't.

## Firmware updates over Bluetooth (Dec 15)
- Both boxes update from Range Book (hidden page, Firmware card), so no computer is needed at the range. Each needs fw 0.5.0
  put on once by USB. How it works and what is refused: `firmware/SnaprBench/PROTOCOL.md` "Firmware update".
- Target box: its Bluetooth stays off while shooting (one less radio near the mics). It's on for 2 minutes after the box is
  switched on (Sean, Dec 15, fw 0.5.1), so it can be updated without the bench box: off, on, tap Update. Not after a restart by
  itself. Or Range Book asks for it through the bench box and LoRa: 10 minutes. The phone has to be next to the target.
- **Two SNAPRs side by side** (Sean, Dec 15, fw 0.5.1): the Bluetooth names carry the pair number ("RB SNAPR 7", "SNAPR target
  7"); Range Book's Set pair number changes both boxes (target first, the bench box only once it has the answer). Boxes
  start as pair 1: give every new set its own number and a sticker. Two sets on the same number: switch one set off
  while the other changes.
- The target box needs the flat Bluetooth antenna from its Heltec kit. Place (OK'd by Sean Dec 15): inside the right wall beside the
  Heltec (bare there in the CAD, 8.6 mm of room), mockup `docs/img/mock_target_bt.png` (`docs/mockup_target_bt.py`).
  In the target box guide since Dec 15; no CAD change needed.
- Tested in the simulator (`snapr_sim --ota`, `--ota-restart`) and on the boards from Sean's phone Dec 15 (0.5.0): bench box
  good update and one broken off at 56% (old program ran on); target box good update, settings kept. Then 0.5.1 on both
  from the phone, the target's broken-off update, its Bluetooth after power-on, and the pair number 1 -> 2 -> 1 on both boxes:
  all good. Advertising doesn't set off the mics (0 triggers in 250 s on, 250 s off, indoors; no phone connected). Still not
  tried on a board: going back when a new program doesn't start.
