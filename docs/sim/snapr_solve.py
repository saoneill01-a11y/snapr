"""SNAPR hit-position maths: the shock-wave model and the solver.

Plain numpy, no scipy, so the same steps can be copied into the ESP32 firmware.

Coordinates (meters, seconds):
  x right, y up, both in the plane of the four mics (the frame), as seen by the shooter.
  z toward the shooter. A straight-on bullet travels along -z.
  The hit point is where the bullet crosses the mic plane (z = 0).

The shock wave (Mach cone) from a bullet on a straight line reaches a mic at
    t = t0 + s / V + rho * sqrt(1/c^2 - 1/V^2)
  t0  = time the bullet crosses the mic plane
  s   = how far the mic is "downrange" of the crossing point, measured along the bullet's path
  rho = the mic's distance from the bullet's path (the miss distance for that mic)
  V   = bullet speed at the target, c = speed of sound
For a straight-on bullet s = 0 for every mic, so only the distances rho matter.
k = sqrt(1/c^2 - 1/V^2) is "seconds per meter of distance from the path" (~2.6 us/mm for .308 at 100 yd).
"""
import numpy as np


def speed_of_sound(temp_c):
    """Dry air, m/s. Humidity adds well under 1 m/s at range temperatures."""
    return 331.3 * np.sqrt(1.0 + temp_c / 273.15)


def k_of(c, v):
    """Seconds per meter of path distance, for sound speed c and bullet speed v (both m/s)."""
    return np.sqrt(1.0 / c**2 - 1.0 / v**2)


def direction(tilt_x_deg=0.0, tilt_y_deg=0.0):
    """Unit vector of the bullet's travel. tilt_y: the frame leans back (or the bullet comes down) by this angle,
    so the bullet moves -y as it goes. tilt_x: the same sideways (frame turned, or wind)."""
    d = np.array([-np.tan(np.radians(tilt_x_deg)), -np.tan(np.radians(tilt_y_deg)), -1.0])
    return d / np.linalg.norm(d)


def arrival_times(mics, hit, t0, c, v, d=None):
    """Exact shock arrival time at each mic. mics: (n,3) or (n,2) meters; hit: (x, y)."""
    mics = np.asarray(mics, float)
    if mics.shape[1] == 2:
        mics = np.c_[mics, np.zeros(len(mics))]
    d = direction() if d is None else d
    r = mics - np.array([hit[0], hit[1], 0.0])
    s = r @ d
    rho = np.sqrt(np.maximum((r * r).sum(1) - s * s, 0.0))
    return t0 + s / v + rho * k_of(c, v)


def frame_mics(width, height=None):
    """Four mics at the corners of a frame centered on (0, 0): 1 top-left, 2 top-right, 3 bottom-left, 4 bottom-right
    (the same numbering as the jacks)."""
    h = width if height is None else height
    w2, h2 = width / 2, h / 2
    return np.array([[-w2, h2], [w2, h2], [-w2, -h2], [w2, -h2]])


# ----------------------------------------------------------------------------------------------------- the solver
def _model(p, mics, k, v, d):
    """Predicted times and their derivatives for unknowns p = (x, y, t0[, k])."""
    x, y, t0 = p[0], p[1], p[2]
    kk = p[3] if len(p) > 3 else k
    m = np.c_[mics, np.zeros(len(mics))] if mics.shape[1] == 2 else mics
    r = m - np.array([x, y, 0.0])
    s = r @ d
    perp = r - np.outer(s, d)                       # mic minus its nearest point on the path
    rho = np.maximum(np.linalg.norm(perp, axis=1), 1e-6)
    t = t0 + s / v + rho * kk
    # d rho / d(x, y): moving the hit by e moves perp by -(e - (e.d) d)
    J = np.zeros((len(mics), len(p)))
    for j, e in enumerate((np.array([1.0, 0, 0]), np.array([0, 1.0, 0]))):
        de = -(e - (e @ d) * d)
        J[:, j] = -(e @ d) / v + kk * (perp @ de) / rho
    J[:, 2] = 1.0
    if len(p) > 3:
        J[:, 3] = rho
    return t, J


def solve(times, mics, k=None, v=800.0, d=None, guess=None, iters=30):
    """Find the hit point from the arrival times.

    k given  -> "known speed": unknowns x, y, t0 (3 or more mics). k comes from the temperature and the bullet speed.
    k None   -> "speed from the mics": unknowns x, y, t0, k (needs all 4 mics; straight-on bullet only).
    v only matters for the tilt term (s / V); d is the bullet direction if the frame's lean is known.
    Returns (x, y, t0, k, rms_residual_seconds, ok).
    """
    times = np.asarray(times, float)
    mics = np.asarray(mics, float)
    d = direction() if d is None else d
    free_k = k is None
    k_start = k if k is not None else k_of(343.0, 800.0)
    tref = times.min()
    tt = times - tref                                  # work in small numbers
    if guess is None:
        guess = _grid_guess(tt, mics, k_start, v, d)
    p = np.array([guess[0], guess[1], 0.0] + ([k_start] if free_k else []))
    # start t0 from the guess position
    t_pred, _ = _model(p, mics, k_start, v, d)
    p[2] = np.mean(tt - (t_pred - p[2]))
    ok = False
    lam = 1e-3
    for _ in range(iters):                             # Gauss-Newton with a little damping (Levenberg-Marquardt)
        t_pred, J = _model(p, mics, k_start, v, d)
        r = tt - t_pred
        A = J.T @ J
        g = J.T @ r
        step = np.linalg.solve(A + lam * np.diag(np.diag(A) + 1e-30), g)
        p_new = p + step
        r_new = tt - _model(p_new, mics, k_start, v, d)[0]
        if r_new @ r_new <= r @ r:
            p, lam = p_new, lam * 0.3
            if np.abs(step[:2]).max() < 1e-7:
                ok = True
                break
        else:
            lam *= 10
    t_pred, _ = _model(p, mics, k_start, v, d)
    rms = np.sqrt(np.mean((tt - t_pred) ** 2))
    kk = p[3] if free_k else k_start
    return p[0], p[1], p[2] + tref, kk, rms, ok or rms < 2e-6


def _grid_guess(tt, mics, k, v, d, half=4.0, step=0.1):
    """Coarse search for a start point: try a grid of hit points, keep the one whose times fit best.
    (The firmware can do the same with a ~25 x 25 grid; it takes well under a millisecond.)"""
    xs = np.arange(-half, half + step / 2, step)
    X, Y = np.meshgrid(xs, xs)
    P = np.c_[X.ravel(), Y.ravel()]
    m = np.c_[mics, np.zeros(len(mics))] if mics.shape[1] == 2 else mics
    r = m[None, :, :] - np.c_[P, np.zeros(len(P))][:, None, :]
    s = r @ d
    rho = np.sqrt(np.maximum((r * r).sum(2) - s * s, 0))
    pred = s / v + rho * k
    res = tt[None, :] - pred
    res -= res.mean(1, keepdims=True)
    best = np.argmin((res * res).sum(1))
    return P[best]


if __name__ == "__main__":
    # quick self-check: a .308 at 100 yd, 3 ft frame, hit 4 in right and 2 in high
    mics = frame_mics(0.9144)
    c, v = speed_of_sound(15.0), 2600 * 0.3048
    t = arrival_times(mics, (0.1016, 0.0508), 0.0, c, v)
    print("times (us):", np.round((t - t.min()) * 1e6, 2))
    for kk in (k_of(c, v), None):
        x, y, t0, k_fit, rms, ok = solve(t, mics, k=kk, v=v)
        print("known speed" if kk is not None else "speed from mics",
              f"x {x / 0.0254:.4f} in, y {y / 0.0254:.4f} in, k {k_fit * 1e3:.4f} us/mm, ok {ok}")
