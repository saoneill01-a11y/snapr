# SNAPR

**S**upersonic **N**eighborhood **A**coustic **P**osition **R**ecorder: an acoustic target for Range Book, BLIPR's
sibling. Named Dec 7, 2026. Status: **both boxes and the frame are built; first range test Dec 27, 2026. Shots were
heard and timed, but the hit positions came out wrong: a plastic sheet tied to the frame carried sound to the mics ahead
of the crack. Not working yet; the next test is with nothing on the frame.**

A supersonic bullet drags a cone-shaped shock wave (the "snap"). Four small mics around the target hear it at slightly
different times; from those time differences SNAPR works out where the bullet went through, on the paper or as a miss,
and sends it to Range Book's Live target screen over a long-range radio (LoRa). With GPS-timed clocks at the target and
the bench, plus BLIPR's muzzle velocity, it also gets the time of flight, the distance and the real-world BC every shot.

| File | What |
|---|---|
| `docs/design.md` | How it works, accuracy, the decisions and why |
| `docs/hit_math.md` | The hit-position maths, checked in simulation |
| `docs/parts.md`, `docs/parts_ordered.xlsx` | Parts list, prices and bill of materials |
| `docs/Build Guides/SNAPR Target Box Build Guide.docx` | Picture guide: the 4-mic target box (wiring and box) |
| `docs/Build Guides/SNAPR Target Frame Guide.docx` | Picture guide: the 24 x 36 in PVC frame, where the paper goes, range setup |
| `docs/Build Guides/SNAPR Shooting Bench Box Guide.docx` | Picture guide: the receiver box at the shooting bench |
| `docs/Build Guides/SNAPR Bench Test Guide (breadboard).docx` | Optional first test of one mic on a breadboard |
| `docs/cad/` | Printable parts (boxes, frame fittings, mic covers, brackets) |
| `firmware/SnaprTarget/` | Target box program (Heltec WiFi LoRa 32 V4): times the mics, works out the hit, sends it by LoRa |
| `firmware/SnaprBench/` | Shooting bench box program: receives hits, Bluetooth to Range Book (`PROTOCOL.md`) |
| `firmware/sim/` | Runs both programs together on a computer with simulated shots |
| `tools/caps/` | Reads the marker caps in a photo to measure mic positions (also in Range Book), with made-up test photos |
| `docs/make_*_v2.py`, `docs/*_pictures*.py` | Scripts that draw the pictures and write the guides |

Related: [BLIPR](https://github.com/saoneill01-a11y/rangebook-blipr) (radar chronograph) and
[Range Book](https://github.com/saoneill01-a11y/rangebook) (the app).

## License

GNU Affero General Public License v3.0 or later ([LICENSE](LICENSE)), the same as BLIPR and Range Book. It covers the
firmware, simulator, CAD, pictures and documentation.
