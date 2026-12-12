"""Made-up photos of the four marker caps on a target, with the true mic positions, for testing snapr_caps.js.

Each photo: a ~6 ft target face (grey, uneven light, grain), caps 1-4 at known spots (each turned a little), seen by a
phone camera from 4-8 ft (the target filling most of the photo), a few degrees off straight-on, slightly blurred. Writes test_N.gray (raw 8-bit) and
test_N.json (size, true positions in mm from the mics' middle, x right y up; tape mic 1 to mic 2) to the folder given.
Run: ~/Library/Caches/blipr-venv/bin/python make_test_photos.py OUTDIR
"""
import json, math, sys
from pathlib import Path
import cv2
import numpy as np

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
D = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11)
PX_MM = 2.0                                     # plane raster resolution
PLANE = 2400                                    # mm square
CASES = [
    # mics (mm, plane coords centred, y up), cap turn (deg) each, camera: distance mm, tilt, pan, roll (deg), blur, noise
    dict(mics=[(-890, 905), (915, 880), (-905, -920), (870, -895)], turn=[0, 0, 0, 0], cam=(2600, 4, -3, 1), blur=1.0, noise=3),
    dict(mics=[(-890, 905), (915, 880), (-905, -920), (870, -895)], turn=[12, -20, 35, 90], cam=(2800, 10, 8, -4), blur=1.5, noise=5),
    dict(mics=[(-457, 457), (457, 457), (-457, -457), (457, -457)], turn=[0, 0, 0, 0], cam=(1200, 3, 2, 0), blur=1.0, noise=3),
    dict(mics=[(-700, 820), (760, 760), (-820, -690), (690, -780)], turn=[5, 170, -8, 45], cam=(2300, -6, 12, 2), blur=2.0, noise=6),
]


def plane_image(case, rng):
    n = int(PLANE * PX_MM)
    yy, xx = np.mgrid[0:n, 0:n]
    img = 120 + 40 * (xx / n) - 25 * (yy / n) + rng.normal(0, 6, (n, n))           # uneven light, texture
    img = cv2.GaussianBlur(img.astype(np.float32), (0, 0), 3)
    tag = D.generateImageMarker(0, 8)                                              # placeholder, replaced per cap
    for i, ((mx, my), turn) in enumerate(zip(case["mics"], case["turn"])):
        tag = D.generateImageMarker(i + 1, 8)
        cap_px = int(75 * PX_MM * 4)                                               # draw at 4x then shrink
        cap = np.full((cap_px, cap_px), 235, np.float32)
        cell = cap_px / 10
        for r in range(8):
            for c in range(8):
                if tag[r, c] < 128:
                    cap[int((r + 1) * cell):int((r + 2) * cell), int((c + 1) * cell):int((c + 2) * cell)] = 25
        cap = cv2.resize(cap, (int(75 * PX_MM), int(75 * PX_MM)), interpolation=cv2.INTER_AREA)
        # place it: centre at (mx, my) mm, turned by `turn` deg (counter-clockwise as seen from the front)
        h = cap.shape[0]
        M = cv2.getRotationMatrix2D((h / 2, h / 2), turn, 1.0)
        cx, cy = (mx + PLANE / 2) * PX_MM, (PLANE / 2 - my) * PX_MM
        M[0, 2] += cx - h / 2
        M[1, 2] += cy - h / 2
        mask = cv2.warpAffine(np.ones_like(cap), M, (n, n), flags=cv2.INTER_LINEAR)
        warped = cv2.warpAffine(cap, M, (n, n), flags=cv2.INTER_LINEAR)
        img = img * (1 - mask) + warped * mask
    return np.clip(img, 0, 255).astype(np.float32)


def camera_h(case, W, H):
    dist, tilt, pan, roll = case["cam"]
    f = 0.8 * W                                     # a phone's main camera, roughly
    K = np.array([[f, 0, W / 2], [0, f, H / 2], [0, 0, 1]])
    a, b, c = map(math.radians, (tilt, pan, roll))
    Rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Rz = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    R = Rz @ Ry @ Rx
    # plane point (X right, Y up, mm) -> camera coords (x right, y down, z forward): flip Y, push out by dist
    flip = np.diag([1, -1, 1])
    t = np.array([0, 0, dist])
    Hplane = K @ np.column_stack([(R @ flip)[:, 0], (R @ flip)[:, 1], t])        # plane (X, Y, 1) -> image
    # raster pixel (u, v) -> plane mm
    S = np.array([[1 / PX_MM, 0, -PLANE / 2], [0, -1 / PX_MM, PLANE / 2], [0, 0, 1]])
    return Hplane @ S


rng = np.random.default_rng(7)
for k, case in enumerate(CASES, 1):
    W, H = 4000, 3000
    plane = plane_image(case, rng)
    Hm = camera_h(case, W, H)
    photo = cv2.warpPerspective(plane, Hm, (W, H), flags=cv2.INTER_LINEAR, borderValue=90)
    photo = cv2.GaussianBlur(photo, (0, 0), case["blur"])
    photo = np.clip(photo + rng.normal(0, case["noise"], photo.shape), 0, 255).astype(np.uint8)
    (OUT / f"test_{k}.gray").write_bytes(photo.tobytes())
    cv2.imwrite(str(OUT / f"test_{k}.jpg"), photo, [cv2.IMWRITE_JPEG_QUALITY, 85])
    m = np.array(case["mics"], float)
    # true positions in the frame's own axes (as snapr_caps.js reports them)
    L, R = (m[0] + m[2]) / 2, (m[1] + m[3]) / 2
    ax = (R - L) / np.linalg.norm(R - L)
    ay = np.array([-ax[1], ax[0]])
    o = m.mean(0)
    true = [[float((p - o) @ ax), float((p - o) @ ay)] for p in m]
    tape = float(np.linalg.norm(m[1] - m[0]))
    json.dump(dict(w=W, h=H, mics=true, tape=tape, case=case), open(OUT / f"test_{k}.json", "w"))
    print(f"test_{k}: {W}x{H}, tape {tape:.1f} mm")
