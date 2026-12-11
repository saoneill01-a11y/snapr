# Mockup: tilt sensor (GY-521 / MPU-6050) in the SNAPR target box. argv[1] = output png, argv[2] = folder with asm_box.stl
# The box (with the sensor slot) is the real CAD; boards, battery, jacks, GPS, button and the sensor are simple blocks.
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
out, A = sys.argv[1], sys.argv[2]
src = open(__file__.replace("render_tilt.py", "render_cap.py")).read().split("O, CV, W =")[0]
g = {}; sys.argv = [sys.argv[0], out, A]; exec(src.replace('body = load(A + "/asm_body.stl")', '#').replace('pb = load(CAD', '#').replace('cy = lips', '#').replace('tlip, slip', '#'), g)
load, box, render = g["load"], g["box"], g["render"]
bx = load(A + "/asm_box.stl")
B = (150, 160, 172)
bat = box(12, 33.2, 8.4, 84.6, 2.5, 22.5)
perf = np.concatenate([box(33.5, 77.5, 40.5, 76.5, 7.5, 9.1)])
chip = box(48, 58, 50, 60, 9.1, 14)
pots = np.concatenate([box(37 + 9.5 * i, 44 + 9.5 * i, 66, 73, 9.1, 15) for i in range(4)])
hel = box(80.5, 105.9, 6.7, 58.4, 10.5, 12.1)
jacks = np.concatenate([box(x - 4, x + 4, 2.5, 30.5, z - 4, z + 4) for x in (49.5, 63.5) for z in (11.5, 23.5)])
gps = box(40, 66, 84, 90.5, 2.5, 28)
btn = box(89.2, 101.2, 66.5, 90.5, 9.2, 21.2)
# the tilt sensor: board on its edge against the left wall, slid down into a printed slot from the lid side
sens = box(4.1, 5.7, 35.9, 57.1, 2.5, 18.9)
sens_chip = box(5.7, 6.7, 44, 49, 8, 13)
rails = np.zeros((0, 3, 3))   # the slot is in the box CAD now
pins = box(5.7, 8.2, 36.5, 56.5, 17.0, 18.0)
wire = np.concatenate([box(6.5, 8, 46, 47.5, 18.0, 25.5), box(6.5, 86, 46, 47.5, 24, 25.5), box(84.5, 86, 46, 47.5, 12.1, 25.5)])
P = (106, 61, 154); OR = (230, 126, 34); RD = (200, 40, 40)
inside = [(bx, B), (bat, (43, 95, 179)), (perf, (217, 191, 134)), (chip, (30, 30, 30)), (pots, (60, 110, 200)),
          (hel, (34, 34, 34)), (jacks, (212, 175, 55)), (gps, (60, 141, 90)), (btn, (200, 205, 210)),
          (sens, P), (sens_chip, (25, 25, 25)), (pins, (200, 200, 200)), (wire, RD)]
close = [(bx, B), (bat, (43, 95, 179)), (sens, P), (sens_chip, (25, 25, 25)), (pins, (200, 200, 200)), (wire, RD)]
slot_only = [(bx, B)]
views = [
 ("1. Lid off: tilt sensor (purple) on its edge against the left wall", inside, (0.12, 0.2, 1.0), (0, 1, 0), 6.2, (58.5, 46.5, 14), (900, 760)),
 ("2. Close-up: the board slides down into the slot to the back wall", close, (0.45, 0.15, 1.0), (0, 1, 0), 13.0, (14, 47, 12), (900, 760)),
 ("3. The slot (box CAD): two rails, a 2 mm groove in each holds the board ends", slot_only, (0.45, 0.25, 1.0), (0, 1, 0), 13.0, (14, 47, 10), (900, 760)),
]
tiles = []
F = "/System/Library/Fonts/Supplemental/Arial.ttf"
for title, parts, eye, up, sc, cen, sz in views:
    im = render(parts, eye, up, size=sz, scale=sc, center=cen)
    ImageDraw.Draw(im).text((20, 15), title, fill="black", font=ImageFont.truetype(F, 24))
    tiles.append(im)
W_, H_ = tiles[0].size
img = Image.new("RGB", (W_ * 2, H_ * 2 + 70), "white")
for i, t in enumerate(tiles): img.paste(t, ((i % 2) * W_, 70 + (i // 2) * H_))
d = ImageDraw.Draw(img)
d.text((20, 15), "SNAPR target box (SolidCraft): tilt sensor slot by the left wall", fill="black",
       font=ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 32))
txt = ("Sensor: GY-521 board (MPU-6050), 21 x 16 mm, ~$3.\n\n"
       "4 wires to the Heltec:\n"
       "   VCC -> 3V3      GND -> GND\n"
       "   SDA -> GPIO17   SCL -> GPIO18\n"
       "   (the screen's pins; your boards have no screen)\n\n"
       "Where: in the 9 mm gap between the left wall\n"
       "and the battery holder, on its edge, pins up\n"
       "toward the lid. Slides into the slot; a dab of\n"
       "hot glue stops it rattling. Wires run over the\n"
       "battery to the Heltec.\n\n"
       "The box must be strapped flat to a frame upright\n"
       "(zip ties or hose clamps through the two ears),\n"
       "so it leans exactly as the frame does.\n\n"
       "Slot sized for a 21.2 x 16.4 x 1.6 mm board: measure yours.\n\n"
       "Zero it once: set the frame plumb with a level,\n"
       "press 'zero tilt' in Range Book. After that it reads\n"
       "the lean every time you set up (~0.5 deg).")
d.text((W_ + 40, 70 + H_ + 40), txt, fill="black", font=ImageFont.truetype(F, 25), spacing=8)
img.save(out)
