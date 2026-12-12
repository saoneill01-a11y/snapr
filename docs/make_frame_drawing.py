"""Draws docs/img/frame_drawing.png: the frame with every cut length and the mark, the SAME drawing as Range Book's
SNAPR "PVC cut list" popup (Dec 12, 2026). It lifts cutFrac/cutCalc/cutSvg and the popup's styles straight out of
Range Book's public/index.html, so the guide and the app can't drift apart, and renders them with headless Chrome.
Run from docs/: python make_frame_drawing.py [W H bottom]   (default 24 36 30)"""
import subprocess, sys, tempfile
from pathlib import Path

RB = Path.home() / "Claude/Developer/rangebook/public/index.html"
OUT = Path(__file__).resolve().parent / "img" / "frame_drawing.png"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
W, H, BOT = (float(a) for a in sys.argv[1:4]) if len(sys.argv) >= 4 else (24, 36, 30)

s = RB.read_text()
js = s[s.index("  function cutFrac("):s.index("  function openCut(")]
css = "\n".join(l for l in s[s.index("<style"):s.index("</style>")].splitlines() if ".snc-svg" in l)
page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
:root{{--fs:1;--sunk:#f6f7f4;--fg:#1b201c;--muted:#5b645d;--line:#d3d8d0;--grpline:#bcc4b9;--accent:#0e5a61;--warn:#a2361a}}
html,body{{margin:0;background:#fff;font-family:system-ui,-apple-system,sans-serif}}
{css}
.snc-svg{{margin:0;border-radius:0;background:#fff;width:800px}}
</style></head><body><div id="o"></div><script>
{js}
const W={W},H={H},B={BOT},c=cutCalc(W,H,B);document.getElementById("o").innerHTML=cutSvg(W,H,B,c);
const r=document.querySelector("svg").getBoundingClientRect();document.title=Math.ceil(r.height);
</script></body></html>"""
with tempfile.TemporaryDirectory() as d:
    f = Path(d) / "draw.html"
    f.write_text(page)
    # the svg is 800 px wide; its height follows the frame, so render tall and crop the white off
    raw = Path(d) / "raw.png"
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2.5",
                    "--window-size=800,1400", f"--screenshot={raw}", f.as_uri()], check=True, capture_output=True)
    from PIL import Image, ImageChops
    im = Image.open(raw).convert("RGB")
    box = ImageChops.difference(im, Image.new("RGB", im.size, "white")).getbbox()
    pad = 20
    im.crop((max(0, box[0] - pad), max(0, box[1] - pad), min(im.width, box[2] + pad), min(im.height, box[3] + pad))).save(OUT)
print(OUT)
