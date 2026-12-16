#!/usr/bin/env python3
"""Build both SNAPR programs and put them in Range Book, so it can update the boxes over Bluetooth.

    python3 firmware/ship.py            (Range Book in ~/Claude/Developer/rangebook, or give its folder)

Raise FW in SnaprBench.ino / SnaprTarget.ino first: Range Book offers a file only as newer if its version is higher.
"""
import hashlib, json, os, re, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__))
out = os.path.join(os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else "~/Claude/Developer/rangebook"), "public", "snapr")
FQBN = "esp32:esp32:heltec_wifi_lora_32_V4:CDCOnBoot=cdc"
SLOT = 1310720
info = {"note": "Firmware Range Book can install on the bench box and the target box over Bluetooth (app images, not the merged files). Made by snapr/firmware/ship.py."}
for shared in ("radio.h", "radio.cpp", "gps.h", "gps.cpp", "ota.h", "ota.cpp"):
    a, b = (open(os.path.join(here, d, shared), "rb").read() for d in ("SnaprBench", "SnaprTarget"))
    if a != b: sys.exit(f"{shared} isn't the same in both programs")
os.makedirs(out, exist_ok=True)
files = {}
for box, sketch in (("bench", "SnaprBench"), ("target", "SnaprTarget")):
    d = os.path.join(here, sketch)
    ver = re.search(r'\*FW = "(\d+\.\d+\.\d+)"', open(os.path.join(d, sketch + ".ino")).read()).group(1)
    subprocess.run(["arduino-cli", "compile", "--fqbn", FQBN, "--output-dir", os.path.join(d, "build"), d], check=True)
    img = open(os.path.join(d, "build", sketch + ".ino.bin"), "rb").read()
    other = {"bench": b"SNAPR-FW:target:", "target": b"SNAPR-FW:bench:"}[box]
    if img[0] != 0xE9 or f"SNAPR-FW:{box}:".encode() not in img or other in img or len(img) > SLOT: sys.exit(f"{sketch}: something is wrong with the built file")
    name = f"{sketch}-{ver}.bin"
    files[name] = img
    info[box] = {"version": ver, "file": name, "size": len(img), "md5": hashlib.md5(img).hexdigest()}
for f in os.listdir(out):
    if f.endswith(".bin"): os.remove(os.path.join(out, f))
for name, img in files.items(): open(os.path.join(out, name), "wb").write(img)
json.dump(info, open(os.path.join(out, "firmware.json"), "w"), indent=2)
print(json.dumps(info, indent=2))
