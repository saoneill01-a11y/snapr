"""Writes the SolidCraft steps for marker cap N (1-4): docs/cad/marker/cap_N_steps.json.

Printed face down: the face (z = 0) carries the black AprilTag 36h11 pattern, 0.6 mm deep, as its own body
("Pattern", 2nd color); the white body "Cap" has the 75 mm plate, the socket for the mic cover's 14 mm housing
(bore 14.2, three ribs to 13.9, 0.6 lead-in), and the mic number raised on the back, in
the corner of its own mic (1 top left, 2 top right, 3 bottom left, 4 bottom right, looking at the back).
Seen from the front (from -z) image right is world -x, so columns are mirrored here.
Run: ~/Library/Caches/blipr-venv/bin/python make_marker_cap.py N, then run the JSON as a SolidCraft batch.
SolidCraft only reads files in its own temp folder: copy the JSON and Arial Black.ttf there and point FONT at it.
"""
import json, sys
from pathlib import Path
import cv2

N = int(sys.argv[1])
FONT = sys.argv[2] if len(sys.argv) > 2 else "/System/Library/Fonts/Supplemental/Arial Black.ttf"
PLATE, T, CELL, INLAY, GROW = 75.0, 3.0, 7.5, 0.6, 0.02
BORE, SLEEVE_OD, SLEEVE_L, RIB_IN, RIB_W, RIB_H, LEAD = 14.2, 20.0, 5.0, 13.9 / 2, 1.2, 4.4, 0.6
NUMBER_AT = {1: [-24, 24], 2: [24, 24], 3: [-24, -24], 4: [24, -24]}

img = cv2.aruco.generateImageMarker(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11), N, 8)
runs = []                                    # (row, first col, last col) of black cells
for r in range(8):
    c = 0
    while c < 8:
        if img[r, c] < 128:
            c0 = c
            while c + 1 < 8 and img[r, c + 1] < 128:
                c += 1
            runs.append((r, c0, c))
        c += 1

steps = [
    {"command": "solid.box", "params": {"length": PLATE, "width": PLATE, "height": T, "center": [0, 0, T / 2],
                                         "body_name": "Cap", "name": "Plate", "operation": "new"}},
    {"command": "solid.fillet", "params": {"edges": [[sx * PLATE / 2, sy * PLATE / 2, T / 2] for sx in (1, -1)
                                                     for sy in (1, -1)], "radius": 3, "name": "Plate corners"}},
    {"command": "sketch.create", "params": {"plane": "XY", "offset": T, "name": "Socket sketch"}},
    {"command": "sketch.draw.dimensioned", "params": {"command": "sketch.circle.center",
        "params": {"center": [0, 0], "radius": SLEEVE_OD / 2}, "dimensions": {"diameter": SLEEVE_OD}}},
    {"command": "sketch.draw.dimensioned", "params": {"command": "sketch.circle.center",
        "params": {"center": [0, 0], "radius": BORE / 2}, "dimensions": {"diameter": BORE}}},
    {"command": "sketch.constraint.coincident", "params": {"a": "origin", "b": "c1.center"}},
    {"command": "sketch.constraint.coincident", "params": {"a": "origin", "b": "c2.center"}},
    {"command": "sketch.finish", "params": {}},
    {"command": "solid.extrude", "params": {"distance": SLEEVE_L, "profiles": [{"point": [8.5, 0]}],
                                           "operation": "join", "name": "Socket"}},
    {"command": "solid.chamfer", "params": {"edges": [[BORE / 2, 0, T + SLEEVE_L]], "distance": LEAD,
                                           "name": "Lead-in"}},
    {"command": "solid.box", "params": {"length": 0.5, "width": RIB_W, "height": RIB_H,
                                         "center": [RIB_IN + 0.25, 0, T + RIB_H / 2], "operation": "join",
                                         "targets": ["Cap"], "name": "Rib"}},
    {"command": "solid.pattern.circular", "params": {"features": ["Rib"], "axis": "Z", "count": 3, "name": "Ribs"}},
    {"command": "sketch.create", "params": {"plane": "XY", "offset": T, "name": "Number sketch"}},
    {"command": "sketch.text", "params": {"text": str(N), "at": NUMBER_AT[N], "height": 14, "align": "center",
                                         "vertical_align": "middle", "font": FONT}},
    {"command": "sketch.finish", "params": {}},
    {"command": "solid.extrude", "params": {"distance": 0.8, "operation": "join", "name": "Number"}},
]
black = 0.0
for k, (r, c0, c1) in enumerate(runs):
    # image col c -> world x = -(c - 3.5) * CELL; row r -> y = (3.5 - r) * CELL
    xa, xb = -(c1 - 3.5) * CELL - CELL / 2, -(c0 - 3.5) * CELL + CELL / 2
    yc = (3.5 - r) * CELL
    L, W = xb - xa + 2 * GROW, CELL + 2 * GROW
    p = {"length": round(L, 4), "width": round(W, 4), "height": INLAY,
         "center": [round((xa + xb) / 2, 4), round(yc, 4), INLAY / 2], "name": f"Cells {k + 1}"}
    p.update({"operation": "new", "body_name": "Pattern"} if k == 0 else {"operation": "join", "targets": ["Pattern"]})
    steps.append({"command": "solid.box", "params": p})
steps.append({"command": "solid.combine", "params": {"target": "Cap", "tools": ["Pattern"], "operation": "cut",
                                                     "keep_tools": True, "name": "Pattern pocket"}})
out = Path(__file__).parent / f"cap_{N}_steps.json"
out.write_text(json.dumps({"commands": steps}, indent=1))
cells = int((img < 128).sum())
print(out, f"runs {len(runs)}, black cells {cells}, black area ~{cells * CELL * CELL:.0f} mm2")
