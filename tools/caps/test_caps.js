// Runs snapr_caps.js on the made-up photos (make_test_photos.py) and compares with the true mic positions.
// node test_caps.js DIR [--jpeg]   (--jpeg: decode the .jpg instead of the raw grey, needs nothing extra: uses the .gray)
const fs = require("fs"), path = require("path");
const CAPS = require("./snapr_caps.js");
const dir = process.argv[2];
let bad = 0;
for (const f of fs.readdirSync(dir).filter(f => /^test_\d+\.json$/.test(f)).sort()) {
  const info = JSON.parse(fs.readFileSync(path.join(dir, f)));
  const grey = new Uint8Array(fs.readFileSync(path.join(dir, f.replace(".json", ".gray"))));
  const t0 = Date.now();
  const tags = CAPS.find(grey, info.w, info.h);
  const t1 = Date.now();
  for (const tape of [info.tape, 0]) {
    const r = CAPS.solve(tags, tape);
    if (!r.ok) { console.log(f, "FAILED:", r.err, "found", tags.map(t => t.id)); bad++; continue; }
    const errs = r.mics.map((p, i) => Math.hypot(p[0] - info.mics[i][0], p[1] - info.mics[i][1]));
    const worst = Math.max(...errs);
    const limit = Math.max(1, 1.6 * r.accMm);     // within its own estimate (with some room)
    if (worst > limit) bad++;
    console.log(`${f} ${tape ? "with tape" : "no tape  "}: found ${tags.map(t => t.id).join("")} in ${t1 - t0} ms, ` +
      `worst mic error ${worst.toFixed(2)} mm (${(worst / 25.4).toFixed(3)} in), says +-${r.accMm.toFixed(1)} mm, fit ${r.rmsPx.toFixed(2)} px` +
      (r.scaleDiffPct != null ? `, tape vs photo ${r.scaleDiffPct.toFixed(2)}%` : "") + (worst > limit ? "  <-- TOO FAR" : ""));
  }
}
console.log(bad ? `${bad} PROBLEM(S)` : "ALL GOOD");
process.exit(bad ? 1 : 0);
