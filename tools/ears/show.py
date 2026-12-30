#!/usr/bin/env python3
"""Look at a SNAPR ears recording (Teensy 4.1, firmware/SnaprEars): draws the four mics' sound around a bang.

    python tools/ears/show.py e00012.bin            a file from the card's /ears folder  -> e00012.png beside it
    python tools/ears/show.py e00012.bin e00013.bin e00014.bin
                                                    the parts of one long bang (0.2.0: a recording runs on while the mics
                                                    stay loud), drawn end to end if they follow on without a gap
    python tools/ears/show.py dump.csv              the text the `dump` command printed on USB
    python tools/ears/show.py --demo out.bin        writes a made-up recording (to try this tool without a Teensy)

The file: a 512-byte line of JSON text, then n samples of mic 1, mic 2, mic 3, mic 4 (16-bit, little-endian).
Needs numpy and matplotlib (the blipr-venv Python has both).
"""
import json, sys
import numpy as np


def read(path):
    """-> (header dict, array of shape (4, n) in counts)"""
    if path.endswith(".csv"):
        rows = [l.split(",") for l in open(path) if l[:1].isdigit()]
        a = np.array(rows, float)
        us = a[:, 1]
        fs = 1e6 / np.median(np.diff(us))
        return {"fs": fs, "pre": int(np.argmin(np.abs(us))), "gap_ns": 0, "trig": 273}, a[:, 2:6].T
    raw = open(path, "rb").read()
    hdr = json.loads(raw[:512].decode("ascii", "replace").strip())
    n = hdr["n"]
    x = np.frombuffer(raw[512:512 + 8 * n], "<u2").reshape(4, n)
    # mic 1's samples carry two extra bits (firmware 0.3.0): 0x8000 the radio was sending, 0x4000 the GPS pulse was high
    hdr["_radio"] = (x[0] & 0x8000) != 0
    hdr["_pulse"] = (x[0] & 0x4000) != 0
    return hdr, (x & 0x0FFF).astype(float)


def demo(path, fs=100000, n=1800, pre=300):
    """A made-up bang: a crack at each mic, the far ones later and weaker, with a small wiggle running ahead of it."""
    rng = np.random.default_rng(3)
    t = np.arange(n * 50) / (fs * 50.0)
    out = np.zeros((4, n))
    for i, (delay_us, amp, lead_us) in enumerate(((0, 9000, 300), (260, 5000, 500), (590, 2600, 800), (760, 1900, 900))):
        t0 = (pre + 20) / fs + delay_us * 1e-6
        u = (t - t0) / 200e-6
        x = np.where((u >= 0) & (u <= 1), amp * (1 - 2 * u), 0.0)
        tp = t - (t0 - lead_us * 1e-6)
        x += np.where(tp > 0, 320 * np.sin(2 * np.pi * 6000 * tp) * np.exp(-np.maximum(tp, 0) / 400e-6), 0.0)
        a = (1 / (fs * 50)) / (1 / (fs * 50) + 1 / (2 * np.pi * 20000))
        y1 = y2 = 0.0
        y = np.empty_like(x)
        for k in range(len(x)):
            y1 += a * (x[k] - y1)
            y2 += a * (y1 - y2)
            y[k] = y2
        out[i] = np.clip(np.round(2048 + y[::50] + rng.normal(0, 2, n)), 0, 4095)
    hdr = {"fmt": "snaprears1", "fw": "demo", "event": 1, "fs": fs, "n": n, "pre": pre, "mics": 4, "gap_ns": 0, "trig": 273}
    h = json.dumps(hdr).encode().ljust(510) + b"\r\n"
    open(path, "wb").write(h + out.astype("<u2").tobytes())
    print("wrote", path)


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--demo":
        return demo(sys.argv[2])
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    path = sys.argv[1]
    hdr, x = read(path)
    whole = False
    if len(sys.argv) > 2:                      # more parts of the same bang: join the ones that follow on
        parts = sorted((read(p) for p in sys.argv[1:]), key=lambda hx: hx[0].get("frame", 0))
        hdr, x = parts[0]
        end = hdr.get("frame", 0) + x.shape[1]
        for h2, x2 in parts[1:]:
            if h2.get("frame") != end:
                sys.exit("these don't follow on without a gap: sample %s comes after %s" % (h2.get("frame"), end))
            x = np.concatenate([x, x2], axis=1)
            for k in ("_radio", "_pulse"):
                if k in hdr and k in h2:
                    hdr[k] = np.concatenate([hdr[k], h2[k]])
            end += x2.shape[1]
        whole = True
    fs, pre, n = float(hdr["fs"]), int(hdr.get("pre", 300)), x.shape[1]
    gap_us = float(hdr.get("gap_ns", 0)) / 1000
    fig, axes = plt.subplots(4, 1, figsize=(11, 9), sharex=True)
    for i, ax in enumerate(axes):
        us = (np.arange(n) - pre) * 1e6 / fs + (gap_us if i >= 2 else 0)
        volts = x[i] * 3.3 / 4096
        rest = np.mean(volts[:max(pre - 50, 8)])
        radio = hdr.get("_radio")
        if radio is not None and radio.any():      # gray band: the Heltec's radio was sending
            ax.fill_between(us / 1000, -0.1, 3.4, where=radio[:n], color="#bbbbbb", alpha=0.45, lw=0)
        ax.plot(us / 1000, volts, lw=0.9, color="#1f4e9a")
        ax.axhline(rest, color="#999999", lw=0.6)
        trig = float(hdr.get("trig", 273)) * 3.3 / 4096
        for lvl in (rest + trig, rest - trig):
            ax.axhline(lvl, color="#d08020", lw=0.6, ls="--")
        if "start_us" in hdr and hdr["start_us"][i] >= 0:
            s = hdr["start_us"][i] - pre * 1e6 / fs
            ax.axvline(s / 1000, color="#c02020", lw=1.2)
            ax.text(s / 1000, ax.get_ylim()[1], " crack starts", color="#c02020", va="top", fontsize=9)
        if "first_us" in hdr and hdr["first_us"][i] >= 0:
            f = hdr["first_us"][i] - pre * 1e6 / fs + (gap_us if i >= 2 else 0)
            ax.axvline(f / 1000, color="#d08020", lw=1.0, ls=":")
        ax.set_ylabel("mic %d (V)" % (i + 1))
        ax.set_ylim(-0.1, 3.4)
        ax.grid(alpha=0.25)
    axes[0].set_title("%s   event %s   %.0f samples a second   (dashed orange: the old trigger level; dotted: where it was first passed%s)"
                      % (path.split("/")[-1], hdr.get("event", "?"), fs,
                         "; gray: the radio was sending" if hdr.get("_radio") is not None and hdr["_radio"].any() else ""), fontsize=10)
    axes[-1].set_xlabel("milliseconds from the sample that set the recording off")
    if whole or pre == 0: axes[-1].set_xlim(-pre * 1000.0 / fs, (n - pre) * 1000.0 / fs)
    else: axes[-1].set_xlim(-1.5, 6)
    out = path.rsplit(".", 1)[0] + ".png"
    fig.tight_layout()
    fig.savefig(out, dpi=110)
    print("wrote", out)


if __name__ == "__main__":
    main()
