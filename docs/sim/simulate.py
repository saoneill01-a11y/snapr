"""SNAPR accuracy simulation: made-up shots with realistic errors, solved the way the firmware will.

Run:  python simulate.py            (writes the pictures to ../img/sim_*.png and prints the numbers)
"""
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import snapr_solve as S

rng = np.random.default_rng(1)
IN, FT, FPS = 0.0254, 0.3048, 0.3048
IMG = "../img/"

# ---------------------------------------------------------------------------------------------- the error sources
BASE = dict(
    jitter_us=2.0,        # random timing noise per mic per shot (threshold crossing on a noisy, slightly rounded crack)
    mic_pos_mm=1.5,       # where each mic really is vs where the program thinks (printed holder + frame measurement)
    mic_z_mm=3.0,         # mic in front of / behind the frame plane
    temp_err_c=1.5,       # air temperature the program uses vs the real one at the target
    speed_err_fps=15.0,   # bullet speed at the target the program uses vs the real one
    loud_delay_us=3.0,    # a quieter (farther) crack crosses the trigger level later: delay at 0.5 m from the path
    mic_sens_db=3.0,      # mic-to-mic sensitivity spread (changes that delay per mic)
    tilt_deg=0.0,         # frame lean the program doesn't know about
)
AMMO = {".308 at 100 yd": (2600, 15.0), "5.56 at 100 yd": (2750, 15.0), ".308 at 500 yd": (1800, 15.0),
        "6.5 CM at 1000 yd": (1350, 15.0)}


def make_shots(mics, hit, n, cfg, v_fps, temp_c=15.0):
    """n noisy shots at one hit point: returns the times and the (wrong) numbers the program will use."""
    v = v_fps * FPS
    c = S.speed_of_sound(temp_c)
    d = S.direction(0.0, cfg["tilt_deg"])
    times = np.empty((n, len(mics)))
    true_mics = np.c_[mics, np.zeros(len(mics))]
    for i in range(n):
        m = true_mics + np.c_[rng.normal(0, cfg["mic_pos_mm"] / 1e3, (len(mics), 2)),
                              rng.normal(0, cfg["mic_z_mm"] / 1e3, len(mics))]
        t = S.arrival_times(m, hit, 0.0, c, v, d)
        # distance from the path, for the loudness delay (shock pressure falls off ~ distance^-3/4)
        r = m - np.array([hit[0], hit[1], 0.0])
        rho = np.sqrt(np.maximum((r * r).sum(1) - (r @ d) ** 2, 1e-4))
        sens = 10 ** (rng.normal(0, cfg["mic_sens_db"], len(mics)) / 20)
        t += cfg["loud_delay_us"] * 1e-6 * (rho / 0.5) ** 0.75 / sens
        t += rng.normal(0, cfg["jitter_us"] * 1e-6, len(mics))
        times[i] = t
    c_used = S.speed_of_sound(temp_c + rng.normal(0, cfg["temp_err_c"], n))
    v_used = (v_fps + rng.normal(0, cfg["speed_err_fps"], n)) * FPS
    return times, S.k_of(c_used, v_used), v_used


def batch_solve(times, mics, k, v, guess, free_k=False, iters=25):
    """Same Gauss-Newton as snapr_solve.solve, run on many shots at once (straight-on model, as the firmware will
    use unless the frame lean is entered). Returns x, y (arrays)."""
    n = len(times)
    m = len(mics)
    tt = times - times.min(1, keepdims=True)
    npar = 4 if free_k else 3
    p = np.zeros((n, npar))
    p[:, 0], p[:, 1] = guess
    k0 = np.broadcast_to(k, (n,)).astype(float)
    if free_k:
        p[:, 3] = k0
    kk = p[:, 3] if free_k else k0
    dx = mics[None, :, 0] - p[:, 0:1]
    dy = mics[None, :, 1] - p[:, 1:2]
    rho = np.hypot(dx, dy)
    p[:, 2] = (tt - kk[:, None] * rho).mean(1)
    for _ in range(iters):
        kk = p[:, 3] if free_k else k0
        dx = mics[None, :, 0] - p[:, 0:1]
        dy = mics[None, :, 1] - p[:, 1:2]
        rho = np.maximum(np.hypot(dx, dy), 1e-6)
        r = tt - (p[:, 2:3] + kk[:, None] * rho)
        J = np.empty((n, m, npar))
        J[:, :, 0] = -kk[:, None] * dx / rho
        J[:, :, 1] = -kk[:, None] * dy / rho
        J[:, :, 2] = 1.0
        if free_k:
            J[:, :, 3] = rho
        A = np.einsum("nmi,nmj->nij", J, J) + 1e-12 * np.eye(npar)[None] * np.einsum("nmi,nmi->ni", J, J)[:, :, None]
        g = np.einsum("nmi,nm->ni", J, r)
        step = np.linalg.solve(A, g[:, :, None])[:, :, 0]
        big = np.maximum(np.hypot(step[:, 0], step[:, 1]) / 0.5, 1.0)   # at most 0.5 m per step (no running away)
        p = p + step / big[:, None]
    return p[:, 0], p[:, 1]


def error_at(mics, hit, cfg, v_fps, n=300, free_k=False, use=None):
    """95 % radial error (inches) and mean offset at one hit point."""
    times, k_used, v_used = make_shots(mics, hit, n, cfg, v_fps)
    sel = slice(None) if use is None else use
    tm, mm = times[:, sel], mics[sel]
    g = S._grid_guess(tm[0] - tm[0].min(), mm, k_used[0], v_used[0], S.direction())
    x, y = batch_solve(tm, mm, k_used, v_used, g, free_k=free_k)
    ex, ey = x - hit[0], y - hit[1]
    e = np.hypot(ex, ey)
    return np.percentile(e, 95) / IN, np.hypot(ex.mean(), ey.mean()) / IN


def only(source):
    """A config with just one error source switched on (all the others zero)."""
    cfg = {k: 0.0 for k in BASE}
    if source == "loud_delay_us":
        cfg["loud_delay_us"] = BASE["loud_delay_us"]
        cfg["mic_sens_db"] = BASE["mic_sens_db"]
    else:
        cfg[source] = BASE[source]
    return cfg


# ------------------------------------------------------------------------------------------------------- pictures
def fig_maps(v_fps=2600):
    sizes = [2, 3, 4]
    fig, axs = plt.subplots(1, 3, figsize=(16, 5.6))
    levels = [0, 0.05, 0.1, 0.15, 0.25, 0.5, 1, 2]
    cmap = plt.get_cmap("viridis", len(levels) - 1)
    for ax, size in zip(axs, sizes):
        mics = S.frame_mics(size * FT)
        half = 3.0 * FT
        xs = np.linspace(-half, half, 25)
        E = np.zeros((len(xs), len(xs)))
        for i, yv in enumerate(xs):
            for j, xv in enumerate(xs):
                E[i, j] = error_at(mics, (xv, yv), BASE, v_fps, n=150)[0]
        cs = ax.contourf(xs / FT, xs / FT, E, levels=levels, cmap=cmap, extend="max")
        ax.contour(xs / FT, xs / FT, E, levels=[0.25, 1], colors="white", linewidths=0.8)
        ax.plot(*np.r_[mics, mics[[1, 3, 2, 0]]][[0, 1, 3, 2, 0]].T / FT, "w-", lw=1.5)
        ax.plot(mics[:, 0] / FT, mics[:, 1] / FT, "o", color="#e07b39", ms=9, mec="k")
        p = 0.5 * 8.5 / 12, 0.5 * 11 / 12
        ax.add_patch(plt.Rectangle((-p[0], -p[1]), 2 * p[0], 2 * p[1], fill=False, ec="w", ls="--"))
        ax.set_title(f"{size} ft frame", fontsize=13)
        ax.set_aspect("equal")
        ax.set_xlabel("feet")
        print(f"map {size} ft: centre {E[12, 12]:.3f} in, paper corner "
              f"{error_at(mics, (p[0] * FT, p[1] * FT), BASE, v_fps, 400)[0]:.3f} in")
    axs[0].set_ylabel("feet")
    cb = fig.colorbar(cs, ax=axs, shrink=0.85, pad=0.02)
    cb.set_label("95 % of shots land within this many inches")
    fig.suptitle(".308 at 100 yd, realistic errors: how close SNAPR puts each hit (dashed = 8.5 x 11 paper, "
                 "dots = mics)", fontsize=13)
    fig.savefig(IMG + "sim_accuracy_maps.png", dpi=110, bbox_inches="tight")


def fig_misses(v_fps=2600):
    fig, ax = plt.subplots(figsize=(9, 5.5))
    dist_ft = np.r_[0, 0.25, 0.5, 0.75, 1, 1.5, 2, 3, 4, 5, 6, 8, 10]
    for size, col in zip([2, 3, 4], ["#c0392b", "#2c7fb8", "#27ae60"]):
        mics = S.frame_mics(size * FT)
        for ang, ls in [(0, "-"), (35, "--")]:
            e = [error_at(mics, (d * FT * np.cos(np.radians(ang)), d * FT * np.sin(np.radians(ang))), BASE, v_fps,
                          400)[0] for d in dist_ft]
            ax.plot(dist_ft, e, ls, color=col, lw=2,
                    label=f"{size} ft frame" + (", straight right" if ang == 0 else ", up and right"))
            if ang == 0:
                print(f"misses {size} ft:", " ".join(f"{d}ft:{v:.2f}" for d, v in zip(dist_ft, e)))
    ax.set_yscale("log")
    ax.set_ylim(0.1, 100)
    ax.set_xlabel("how far the bullet passed from the frame centre (feet)")
    ax.set_ylabel("95 % error (inches)")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend()
    ax.set_title(".308 at 100 yd: accuracy on paper and for misses")
    fig.savefig(IMG + "sim_misses.png", dpi=110, bbox_inches="tight")


def fig_sources(v_fps=2600):
    """Which error matters most: each source alone, 3 ft frame, a hit on the paper 4 in right, 3 in up."""
    mics = S.frame_mics(3 * FT)
    hit = (4 * IN, 3 * IN)
    names = {"jitter_us": f"timing noise {BASE['jitter_us']:.0f} us", "mic_pos_mm": f"mic place {BASE['mic_pos_mm']} mm",
             "mic_z_mm": f"mic out of plane {BASE['mic_z_mm']:.0f} mm",
             "temp_err_c": f"temperature off {BASE['temp_err_c']} C",
             "speed_err_fps": f"bullet speed off {BASE['speed_err_fps']:.0f} fps",
             "loud_delay_us": "loud vs quiet crack (guess)"}
    vals = [error_at(mics, hit, only(k), v_fps, 600)[0] for k in names]
    allv = error_at(mics, hit, BASE, v_fps, 600)[0]
    tilt_cfg = {k: 0.0 for k in BASE}
    tilt_cfg["tilt_deg"] = 1.0
    tilt = error_at(mics, hit, tilt_cfg, v_fps, 50)[0]
    labels = list(names.values()) + ["frame leans 1 deg (not entered)", "all of the above (not lean)"]
    vals += [tilt, allv]
    fig, ax = plt.subplots(figsize=(9, 4.8))
    ax.barh(labels[::-1], vals[::-1], color=["#555"] + ["#e07b39"] * (len(vals) - 1))
    for i, v in enumerate(vals[::-1]):
        ax.text(v, i, f" {v:.3f}\"", va="center")
    ax.set_xlabel("95 % error (inches)")
    ax.set_title("3 ft frame, .308 at 100 yd, a hit 4 in right and 3 in up: each error source on its own")
    ax.set_xlim(0, max(vals) * 1.25)
    fig.savefig(IMG + "sim_error_sources.png", dpi=110, bbox_inches="tight")
    for l, v in zip(labels, vals):
        print(f"source {l}: {v:.3f} in")


def tables():
    mics = S.frame_mics(3 * FT)
    print("\nFrame lean (not entered), 3 ft frame, .308 at 100 yd, no other errors: offset at hits")
    for ang in [0.25, 0.5, 1, 2, 5]:
        cfg = {k: 0.0 for k in BASE}
        cfg["tilt_deg"] = ang
        row = [error_at(mics, (x * IN, y * IN), cfg, 2600, 20)[1] for x, y in [(0, 0), (4, 3), (12, 12), (60, 0)]]
        print(f"  {ang:>4} deg: " + "  ".join(f"{v:.2f}" for v in row) + "   (centre, 4/3 in, 12/12 in, 5 ft right)")
    print("\nAmmo, 3 ft frame, realistic errors: 95 % error at centre / 4,3 in / paper corner / 2 ft out / 5 ft out")
    for name, (v, _) in AMMO.items():
        row = [error_at(mics, (x * IN, y * IN), BASE, v, 400)[0] for x, y in
               [(0, 0), (4, 3), (4.25, 5.5), (24, 0), (60, 0)]]
        print(f"  {name:18s} " + "  ".join(f"{e:.2f}" for e in row))
    print("\nSolve methods, 3 ft frame, .308 100 yd: 95 % error at centre / 4,3 in / paper corner / 2 ft / 5 ft out")
    for label, kw in [("known speed, 4 mics", {}), ("speed from mics (no)", {"free_k": True}),
                      ("known speed, mic 4 dead", {"use": [0, 1, 2]}), ("known speed, mic 1 dead", {"use": [1, 2, 3]})]:
        row = [error_at(mics, (x * IN, y * IN), BASE, 2600, 400, **kw)[0] for x, y in
               [(0, 0), (4, 3), (4.25, 5.5), (24, 0), (60, 0)]]
        print(f"  {label:24s} " + "  ".join(f"{e:.2f}" for e in row))
    print("\nTiming noise, 3 ft frame (other errors realistic): 95 % at 4,3 in / 5 ft out")
    for j in [0.5, 1, 2, 5, 10, 20]:
        cfg = dict(BASE, jitter_us=j)
        print(f"  {j:>4} us: {error_at(mics, (4 * IN, 3 * IN), cfg, 2600, 400)[0]:.3f}  "
              f"{error_at(mics, (60 * IN, 0), cfg, 2600, 400)[0]:.2f}")


def check_convergence(n=3000):
    """Random hits out to 10 ft, realistic noise. The full solver (with its own start-point search) is compared with
    the same solver started at the true hit: if they agree, the start-point search never picks a wrong answer."""
    mics = S.frame_mics(3 * FT)
    differ = 0
    rows = []
    for _ in range(n):
        r = 10 * FT * np.sqrt(rng.random())
        a = rng.random() * 2 * np.pi
        hit = (r * np.cos(a), r * np.sin(a))
        times, k_used, v_used = make_shots(mics, hit, 1, BASE, 2600)
        g = S.solve(times[0], mics, k=k_used[0], v=v_used[0])
        t = S.solve(times[0], mics, k=k_used[0], v=v_used[0], guess=hit)
        eg, et = np.hypot(g[0] - hit[0], g[1] - hit[1]), np.hypot(t[0] - hit[0], t[1] - hit[1])
        differ += abs(eg - et) > 0.001
        rows.append((r / FT, eg / IN))
    R = np.array(rows)
    print(f"\nConvergence: start-point search gave a different answer in {differ} of {n} random hits out to 10 ft")
    for lo, hi in [(0, 1), (1, 2), (2, 3), (3, 5), (5, 7), (7, 10)]:
        sel = (R[:, 0] >= lo) & (R[:, 0] < hi)
        print(f"  {lo}-{hi} ft from centre: 95 % error {np.percentile(R[sel, 1], 95):.2f} in, "
              f"median {np.median(R[sel, 1]):.2f} in")


if __name__ == "__main__":
    what = sys.argv[1:] or ["maps", "misses", "sources", "tables", "conv"]
    if "tables" in what: tables()
    if "sources" in what: fig_sources()
    if "misses" in what: fig_misses()
    if "maps" in what: fig_maps()
    if "conv" in what: check_convergence()
