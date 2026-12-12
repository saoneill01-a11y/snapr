/* SNAPR marker caps: find caps 1-4 in a photo and work out where the four mics are. No libraries.
   Each cap is a 75 mm white plate with a black AprilTag 36h11 (ids 1-4), 60 mm across the black square, centered on its
   mic (snapr/docs/cad/marker). Steps: gray picture -> dark blobs -> four-cornered ones -> read the 6 x 6 code -> each
   edge measured to a fraction of a pixel -> the target's plane found from all 16 corners together (the camera may be a
   little off straight-on) -> the four centers, scaled by the tape measurement (mic 1 to mic 2) if given.
   Positions come out in mm from the middle of the four mics, x right and y up as seen from the bench: what the SNAPR
   target's MICS command takes. Same code in Range Book (Tools > SNAPR) and in snapr/tools/caps (tests). */
const SNAPR_CAPS = (function () {
  // the 36 inner cells of tags 1-4, black = 1, row by row from the tag's top-left as printed (from OpenCV, Dec 11)
  const HEX = { 1: "6d2e70164", 2: "8f76feb44", 3: "e6c6861d8", 4: "bbeac2c28" };
  const CODES = {};
  for (const id in HEX) CODES[id] = parseInt(HEX[id], 16).toString(2).padStart(36, "0").split("").map(Number);
  const TAG_MM = 60;                     // the black square
  const LOCAL = [[-30, 30], [30, 30], [30, -30], [-30, -30]];   // its corners TL, TR, BR, BL; y up

  // ---------------------------------------------------------------- small maths
  function solveLin(A, b) {             // Gaussian elimination with pivoting; A n x n (copied), b n
    const n = b.length, M = A.map((r, i) => r.concat([b[i]]));
    for (let c = 0; c < n; c++) {
      let p = c;
      for (let r = c + 1; r < n; r++) if (Math.abs(M[r][c]) > Math.abs(M[p][c])) p = r;
      if (Math.abs(M[p][c]) < 1e-12) return null;
      [M[c], M[p]] = [M[p], M[c]];
      for (let r = 0; r < n; r++) {
        if (r === c) continue;
        const f = M[r][c] / M[c][c];
        if (f) for (let k = c; k <= n; k++) M[r][k] -= f * M[c][k];
      }
    }
    return M.map((r, i) => r[n] / r[i]);
  }
  // homography from 4 point pairs: dst ~ H src (h33 = 1)
  function homog(src, dst) {
    const A = [], b = [];
    for (let i = 0; i < 4; i++) {
      const [x, y] = src[i], [u, v] = dst[i];
      A.push([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.push(u);
      A.push([0, 0, 0, x, y, 1, -v * x, -v * y]); b.push(v);
    }
    const h = solveLin(A, b);
    return h ? h.concat([1]) : null;
  }
  const apply = (h, x, y) => { const w = h[6] * x + h[7] * y + h[8]; return [(h[0] * x + h[1] * y + h[2]) / w, (h[3] * x + h[4] * y + h[5]) / w]; };
  function inv3(h) {
    const [a, b, c, d, e, f, g, i, j] = h, A = e * j - f * i, B = -(d * j - f * g), C = d * i - e * g;
    const det = a * A + b * B + c * C;
    return [A, -(b * j - c * i), b * f - c * e, B, a * j - c * g, -(a * f - c * d), C, -(a * i - b * g), a * e - b * d].map(v => v / det);
  }
  function lineFit(pts) {               // total least squares: point on the line and its direction
    let mx = 0, my = 0;
    pts.forEach(p => { mx += p[0]; my += p[1]; });
    mx /= pts.length; my /= pts.length;
    let sxx = 0, syy = 0, sxy = 0;
    pts.forEach(p => { const dx = p[0] - mx, dy = p[1] - my; sxx += dx * dx; syy += dy * dy; sxy += dx * dy; });
    const th = 0.5 * Math.atan2(2 * sxy, sxx - syy);
    return { p: [mx, my], d: [Math.cos(th), Math.sin(th)] };
  }
  function cross(L1, L2) {
    const den = L1.d[0] * L2.d[1] - L1.d[1] * L2.d[0];
    if (Math.abs(den) < 1e-9) return null;
    const t = ((L2.p[0] - L1.p[0]) * L2.d[1] - (L2.p[1] - L1.p[1]) * L2.d[0]) / den;
    return [L1.p[0] + t * L1.d[0], L1.p[1] + t * L1.d[1]];
  }

  // ---------------------------------------------------------------- the picture
  // grey: Uint8Array w*h. bilinear sample, edge-clamped
  function sampler(g, w, h) {
    return (x, y) => {
      if (x < 0) x = 0; if (y < 0) y = 0; if (x > w - 1.001) x = w - 1.001; if (y > h - 1.001) y = h - 1.001;
      const x0 = x | 0, y0 = y | 0, fx = x - x0, fy = y - y0, i = y0 * w + x0;
      return (g[i] * (1 - fx) + g[i + 1] * fx) * (1 - fy) + (g[i + w] * (1 - fx) + g[i + w + 1] * fx) * fy;
    };
  }
  function shrink(g, w, h, f) {         // average f x f blocks
    const W = Math.floor(w / f), H = Math.floor(h / f), o = new Uint8Array(W * H);
    for (let Y = 0; Y < H; Y++) for (let X = 0; X < W; X++) {
      let s = 0;
      for (let dy = 0; dy < f; dy++) { const r = (Y * f + dy) * w + X * f; for (let dx = 0; dx < f; dx++) s += g[r + dx]; }
      o[Y * W + X] = s / (f * f);
    }
    return { g: o, w: W, h: H };
  }
  // dark pixels: darker than 88% of the local mean (a window bigger than a cap)
  function darkMask(g, w, h) {
    const I = new Float64Array((w + 1) * (h + 1));
    for (let y = 0; y < h; y++) { let s = 0; for (let x = 0; x < w; x++) { s += g[y * w + x]; I[(y + 1) * (w + 1) + x + 1] = I[y * (w + 1) + x + 1] + s; } }
    const r = Math.max(8, Math.round(Math.max(w, h) / 30)), m = new Uint8Array(w * h);
    for (let y = 0; y < h; y++) {
      const y0 = Math.max(0, y - r), y1 = Math.min(h, y + r + 1);
      for (let x = 0; x < w; x++) {
        const x0 = Math.max(0, x - r), x1 = Math.min(w, x + r + 1);
        const mean = (I[y1 * (w + 1) + x1] - I[y0 * (w + 1) + x1] - I[y1 * (w + 1) + x0] + I[y0 * (w + 1) + x0]) / ((x1 - x0) * (y1 - y0));
        m[y * w + x] = g[y * w + x] < mean * 0.88 - 4 ? 1 : 0;
      }
    }
    return m;
  }
  function hull(pts) {                  // monotone chain, counter-clockwise
    pts.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    const cr = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
    const lo = [], up = [];
    for (const p of pts) { while (lo.length >= 2 && cr(lo[lo.length - 2], lo[lo.length - 1], p) <= 0) lo.pop(); lo.push(p); }
    for (let i = pts.length - 1; i >= 0; i--) { const p = pts[i]; while (up.length >= 2 && cr(up[up.length - 2], up[up.length - 1], p) <= 0) up.pop(); up.push(p); }
    return lo.slice(0, -1).concat(up.slice(0, -1));
  }
  const area = q => { let a = 0; for (let i = 0; i < q.length; i++) { const p = q[i], n = q[(i + 1) % q.length]; a += p[0] * n[1] - n[0] * p[1]; } return a / 2; };
  // dark blobs that could be a cap's black square: their outline as 4 corners
  function quads(m, w, h) {
    const lab = new Int32Array(w * h), out = [], stack = new Int32Array(w * h);
    const minS = 10, maxS = Math.min(w, h) * 0.6;
    let next = 0;
    for (let s = 0; s < w * h; s++) {
      if (!m[s] || lab[s]) continue;
      next++;
      let sp = 0, n = 0, x0 = w, x1 = 0, y0 = h, y1 = 0;
      stack[sp++] = s; lab[s] = next;
      const rowMin = new Map(), rowMax = new Map();
      while (sp) {
        const p = stack[--sp], x = p % w, y = (p / w) | 0;
        n++;
        if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
        if (!rowMin.has(y) || x < rowMin.get(y)) rowMin.set(y, x);
        if (!rowMax.has(y) || x > rowMax.get(y)) rowMax.set(y, x);
        if (x > 0 && m[p - 1] && !lab[p - 1]) { lab[p - 1] = next; stack[sp++] = p - 1; }
        if (x < w - 1 && m[p + 1] && !lab[p + 1]) { lab[p + 1] = next; stack[sp++] = p + 1; }
        if (y > 0 && m[p - w] && !lab[p - w]) { lab[p - w] = next; stack[sp++] = p - w; }
        if (y < h - 1 && m[p + w] && !lab[p + w]) { lab[p + w] = next; stack[sp++] = p + w; }
      }
      const bw = x1 - x0 + 1, bh = y1 - y0 + 1;
      if (bw < minS || bh < minS || bw > maxS || bh > maxS || bw > 3 * bh || bh > 3 * bw) continue;
      const pts = [];
      rowMin.forEach((x, y) => { pts.push([x, y], [x + 1, y], [x, y + 1], [x + 1, y + 1]); });
      rowMax.forEach((x, y) => { pts.push([x, y], [x + 1, y], [x, y + 1], [x + 1, y + 1]); });
      const H = hull(pts), ha = Math.abs(area(H));
      if (H.length < 4 || n < 0.4 * ha) continue;
      // four corners: the hull point farthest from the middle, the one farthest from it, then one each side
      let cx = 0, cy = 0;
      H.forEach(p => { cx += p[0]; cy += p[1]; });
      cx /= H.length; cy /= H.length;
      const far = (from) => H.reduce((b, p) => (Math.hypot(p[0] - from[0], p[1] - from[1]) > Math.hypot(b[0] - from[0], b[1] - from[1]) ? p : b));
      const A = far([cx, cy]), C = far(A);
      const side = p => (C[0] - A[0]) * (p[1] - A[1]) - (C[1] - A[1]) * (p[0] - A[0]);
      let B = null, D = null;
      H.forEach(p => { const s = side(p); if (s > 0 && (!B || s > side(B))) B = p; if (s < 0 && (!D || s < side(D))) D = p; });
      if (!B || !D) continue;
      let q = [A, B, C, D];
      if (area(q) < 0) q = [A, D, C, B];              // clockwise on screen (y down) = positive area here
      if (Math.abs(area(q)) < 0.8 * ha) continue;
      out.push(q);
    }
    return out;
  }
  // read a quad as a tag: corners in screen order; tries the 4 turns, returns {id, corners TL TR BR BL, errors}
  function decode(q, smp) {
    for (let turn = 0; turn < 4; turn++) {
      const c = [0, 1, 2, 3].map(k => q[(k + turn) % 4]);
      const H = homog([[0, 0], [8, 0], [8, 8], [0, 8]], c);
      if (!H) return null;
      const cell = (u, v) => { let s = 0; for (const a of [0.3, 0.5, 0.7]) for (const b of [0.3, 0.5, 0.7]) { const p = apply(H, u + a, v + b); s += smp(p[0], p[1]); } return s / 9; };
      let blk = 0, nb = 0, wht = 0, nw = 0;
      for (let k = 0; k < 8; k++) for (const [u, v] of [[k, 0], [k, 7], [0, k], [7, k]]) { blk += cell(u, v); nb++; }
      for (let k = -1; k < 9; k++) for (const [u, v] of [[k, -1], [k, 8], [-1, k], [8, k]]) { const p = apply(H, u + 0.35, v + 0.35); wht += smp(p[0], p[1]); nw++; }
      blk /= nb; wht /= nw;
      if (wht - blk < 25) return null;
      const t = (blk + wht) / 2;
      let borderBad = 0;
      for (let k = 0; k < 8; k++) for (const [u, v] of [[k, 0], [k, 7], [0, k], [7, k]]) if (cell(u, v) > t) borderBad++;
      if (borderBad > 3) return null;
      const bits = [];
      for (let r = 1; r < 7; r++) for (let col = 1; col < 7; col++) bits.push(cell(col, r) < t ? 1 : 0);
      for (const id in CODES) {
        let e = 0;
        for (let i = 0; i < 36; i++) e += bits[i] !== CODES[id][i];
        if (e <= 4) return { id: +id, corners: c, errors: e, black: blk, white: wht };
      }
    }
    return null;
  }
  // each edge of the black square measured where it changes from black to white, to a fraction of a pixel
  function refine(tag, smp, scale) {
    const c = tag.corners.map(p => [p[0] * scale, p[1] * scale]);
    const side = Math.hypot(c[1][0] - c[0][0], c[1][1] - c[0][1]), cellPx = side / 8;
    const lines = [];
    let cx = 0, cy = 0;
    c.forEach(p => { cx += p[0]; cy += p[1]; });
    cx /= 4; cy /= 4;
    for (let e = 0; e < 4; e++) {
      const a = c[e], b = c[(e + 1) % 4], dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy);
      let nx = -dy / L, ny = dx / L;
      if ((a[0] + b[0]) / 2 * nx + (a[1] + b[1]) / 2 * ny < cx * nx + cy * ny) { nx = -nx; ny = -ny; }   // outward
      const reach = Math.max(2, 0.6 * cellPx), step = Math.max(0.1, reach / 40), pts = [];
      for (let k = 0; k < 30; k++) {
        const f = 0.12 + 0.76 * k / 29, px = a[0] + dx * f, py = a[1] + dy * f;
        const prof = [];
        for (let s = -reach; s <= reach; s += step) prof.push(smp(px + nx * s, py + ny * s));
        let lo = Infinity, hi = -Infinity;
        prof.forEach(v => { if (v < lo) lo = v; if (v > hi) hi = v; });
        if (hi - lo < 20) continue;
        const mid = (lo + hi) / 2;
        // the black -> white crossing nearest the guessed edge
        let best = null;
        for (let i = 1; i < prof.length; i++) {
          if (prof[i - 1] < mid && prof[i] >= mid) {
            const s = -reach + step * (i - 1 + (mid - prof[i - 1]) / (prof[i] - prof[i - 1]));
            if (best === null || Math.abs(s) < Math.abs(best)) best = s;
          }
        }
        if (best !== null) pts.push([px + nx * best, py + ny * best]);
      }
      if (pts.length < 8) return null;
      // drop the worst points (a speck of dirt) and fit again
      let L1 = lineFit(pts);
      const dist = p => Math.abs((p[0] - L1.p[0]) * L1.d[1] - (p[1] - L1.p[1]) * L1.d[0]);
      const ds = pts.map(dist).sort((x, y) => x - y), cut = Math.max(0.5, 3 * ds[ds.length >> 1]);
      L1 = lineFit(pts.filter(p => dist(p) <= cut));
      lines.push(L1);
    }
    const out = [];
    for (let k = 0; k < 4; k++) {
      const p = cross(lines[(k + 3) % 4], lines[k]);
      if (!p) return null;
      out.push(p);
    }
    return out;
  }

  /* find the caps. grey: Uint8Array (w*h, 0-255). Returns [{id, corners: [TL, TR, BR, BL] in pixels, centre}] */
  function find(grey, w, h) {
    const f = Math.max(1, Math.ceil(Math.max(w, h) / 1600));
    const sm = f > 1 ? shrink(grey, w, h, f) : { g: grey, w, h };
    const smpF = sampler(grey, w, h);
    const found = {};
    for (const q of quads(darkMask(sm.g, sm.w, sm.h), sm.w, sm.h)) {
      const t = decode(q.map(p => [p[0] * f, p[1] * f]), smpF);   // found on the small copy, read on the full photo
      if (!t) continue;
      const size = Math.abs(area(q));
      if (found[t.id] && found[t.id].size >= size) continue;
      found[t.id] = { id: t.id, q: t.corners, size, errors: t.errors };
    }
    const tags = [];
    for (const id in found) {
      const corners = refine({ corners: found[id].q }, smpF, 1) || found[id].q;
      const centre = cross({ p: corners[0], d: [corners[2][0] - corners[0][0], corners[2][1] - corners[0][1]] },
                           { p: corners[1], d: [corners[3][0] - corners[1][0], corners[3][1] - corners[1][1]] });
      tags.push({ id: +id, corners, centre, errors: found[id].errors });
    }
    return tags.sort((a, b) => a.id - b.id);
  }

  /* where the mics are, from the 4 caps found: the target's plane from all 16 corners (least squares), so a photo
     a little off straight-on is fine. tapeMm: mic 1 to mic 2 measured with a tape (sets the scale; optional).
     Returns {ok, mics: [[x,y] mm] mic 1-4, x right y up from their middle, accMm (90% of the time every mic is
     within this), rmsPx, scaleDiffPct, warn: [], toMic(px, py) -> [x, y] mm for any other point on the target's plane, err}. On a 6 ft target expect 2-4 mm, on the 3 ft frame under 1. */
  function solve(tags, tapeMm) {
    const r = solveOnce(tags, tapeMm);
    if (!r.ok) return r;
    // how sure: the same sums again with the corners nudged by the measuring noise, 24 times; the 90% worst mic
    let s = 0x2545f491;
    const rnd = () => { s ^= s << 13; s ^= s >>> 17; s ^= s << 5; return ((s >>> 0) + 0.5) / 4294967296; };
    const gauss = () => Math.sqrt(-2 * Math.log(rnd())) * Math.cos(2 * Math.PI * rnd());
    const sig = Math.max(0.1, r.rmsPx * Math.sqrt(32 / 15)), worst = [];
    for (let k = 0; k < 24; k++) {
      const q = solveOnce(tags.map(t => ({ id: t.id, errors: 0, corners: t.corners.map(p => [p[0] + sig * gauss(), p[1] + sig * gauss()]) })), tapeMm);
      if (q.ok) worst.push(Math.max(...q.mics.map((p, i) => Math.hypot(p[0] - r.mics[i][0], p[1] - r.mics[i][1]))));
    }
    worst.sort((a, b) => a - b);
    r.accMm = worst.length ? worst[Math.floor(worst.length * 0.9)] : null;
    if (r.accMm > 5) r.warn.push("The positions are only good to about " + (r.accMm / 25.4).toFixed(2) + " in. Take the photo closer, straight on, with the target filling most of the picture (the phone's normal 1x camera).");
    return r;
  }

  function solveOnce(tags, tapeMm) {
    const T = {};
    tags.forEach(t => { T[t.id] = t; });
    const missing = [1, 2, 3, 4].filter(i => !T[i]);
    if (missing.length) return { ok: false, err: "Cap" + (missing.length > 1 ? "s " : " ") + missing.join(", ") + (missing.length > 1 ? " weren't" : " wasn't") + " found in the photo." };
    // image points normalized (center, unit spread) for a well-behaved solve; plane in units of 100 mm
    let mx = 0, my = 0, sp = 0;
    tags.forEach(t => t.corners.forEach(p => { mx += p[0]; my += p[1]; }));
    mx /= 16; my /= 16;
    tags.forEach(t => t.corners.forEach(p => { sp += Math.hypot(p[0] - mx, p[1] - my); }));
    sp /= 16;
    const img = id => T[id].corners.map(p => [(p[0] - mx) / sp, (p[1] - my) / sp]);
    const U = 100, loc = LOCAL.map(p => [p[0] / U, p[1] / U]);
    // start: the plane from cap 1 alone, the others placed on it
    const H1 = homog(loc, img(1));
    if (!H1) return { ok: false, err: "Couldn't work out cap 1's shape." };
    const Hi = inv3(H1), x = H1.slice(0, 8);
    for (const id of [2, 3, 4]) {
      const P = img(id).map(p => apply(Hi, p[0], p[1]));
      let px = 0, py = 0, lx = 0, ly = 0;
      for (let k = 0; k < 4; k++) { px += P[k][0] / 4; py += P[k][1] / 4; lx += loc[k][0] / 4; ly += loc[k][1] / 4; }
      let sc = 0, ss = 0;
      for (let k = 0; k < 4; k++) {
        const ax = loc[k][0] - lx, ay = loc[k][1] - ly, bx = P[k][0] - px, by = P[k][1] - py;
        sc += ax * bx + ay * by; ss += ax * by - ay * bx;
      }
      const th = Math.atan2(ss, sc);
      x.push(px - (Math.cos(th) * lx - Math.sin(th) * ly), py - (Math.sin(th) * lx + Math.cos(th) * ly), th);
    }
    const resid = v => {
      const h = v.slice(0, 8).concat([1]), r = [];
      for (const id of [1, 2, 3, 4]) {
        const tx = id === 1 ? 0 : v[8 + 3 * (id - 2)], ty = id === 1 ? 0 : v[9 + 3 * (id - 2)], th = id === 1 ? 0 : v[10 + 3 * (id - 2)];
        const c = Math.cos(th), s = Math.sin(th), I = img(id);
        for (let k = 0; k < 4; k++) {
          const X = c * loc[k][0] - s * loc[k][1] + tx, Y = s * loc[k][0] + c * loc[k][1] + ty, p = apply(h, X, Y);
          r.push(p[0] - I[k][0], p[1] - I[k][1]);
        }
      }
      return r;
    };
    // Levenberg-Marquardt
    let v = x, r = resid(v), cost = r.reduce((s, e) => s + e * e, 0), lam = 1e-3;
    for (let it = 0; it < 200; it++) {
      const n = v.length, J = [];
      for (let j = 0; j < n; j++) {
        const d = 1e-7 * Math.max(1, Math.abs(v[j])), a = v.slice(), b = v.slice();
        a[j] += d; b[j] -= d;
        const ra = resid(a), rb = resid(b);
        J.push(ra.map((e, i) => (e - rb[i]) / (2 * d)));
      }
      const A = [], g = [];
      for (let i = 0; i < n; i++) {
        A.push([]);
        for (let j = 0; j < n; j++) { let s = 0; for (let k = 0; k < r.length; k++) s += J[i][k] * J[j][k]; A[i].push(s); }
        let s = 0; for (let k = 0; k < r.length; k++) s += J[i][k] * r[k]; g.push(-s);
      }
      let improved = false;
      for (let tries = 0; tries < 10; tries++) {
        const Ad = A.map((row, i) => row.map((e, j) => (i === j ? e * (1 + lam) + 1e-12 : e)));
        const d = solveLin(Ad, g);
        if (!d) { lam *= 10; continue; }
        const nv = v.map((e, i) => e + d[i]), nr = resid(nv), nc = nr.reduce((s, e) => s + e * e, 0);
        if (nc < cost) { v = nv; r = nr; cost = nc; lam = Math.max(1e-12, lam / 5); improved = true; break; }
        lam *= 10;
      }
      if (!improved) break;
    }
    const rmsPx = Math.sqrt(cost / r.length) * sp;
    // the caps' centers on the plane, mm
    let P = [[0, 0]];
    for (const id of [2, 3, 4]) P.push([v[8 + 3 * (id - 2)] * U, v[9 + 3 * (id - 2)] * U]);
    // the frame's own axes: x from the left pair to the right pair, y from the bottom pair to the top pair
    const mid = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
    const L = mid(P[0], P[2]), R = mid(P[1], P[3]), Tp = mid(P[0], P[1]), Bt = mid(P[2], P[3]);
    let ax = [R[0] - L[0], R[1] - L[1]];
    const al = Math.hypot(ax[0], ax[1]);
    ax = [ax[0] / al, ax[1] / al];
    let ay = [-ax[1], ax[0]];
    const mirrored = (Tp[0] - Bt[0]) * ay[0] + (Tp[1] - Bt[1]) * ay[1] < 0;
    const o = [(P[0][0] + P[1][0] + P[2][0] + P[3][0]) / 4, (P[0][1] + P[1][1] + P[2][1] + P[3][1]) / 4];
    let mics = P.map(p => [(p[0] - o[0]) * ax[0] + (p[1] - o[1]) * ax[1], (p[0] - o[0]) * ay[0] + (p[1] - o[1]) * ay[1]]);
    const photo12 = Math.hypot(mics[1][0] - mics[0][0], mics[1][1] - mics[0][1]);
    const warn = [];
    let scaleDiffPct = null, scale = 1;
    if (tapeMm > 0) {
      const s = scale = tapeMm / photo12;
      scaleDiffPct = (s - 1) * 100;
      mics = mics.map(p => [p[0] * s, p[1] * s]);
      if (Math.abs(scaleDiffPct) > 3) warn.push("The photo and your tape measurement differ by " + Math.abs(scaleDiffPct).toFixed(1) + "%. Check the number you typed, that each cap is pushed all the way on, and that the photo was taken straight on.");
    } else warn.push("No tape measurement: the size comes from the caps themselves, which is less exact on a big target.");
    if (rmsPx > 1.5) warn.push("The caps' outlines don't fit together well (" + rmsPx.toFixed(1) + " px). A blurry or bent photo? Take it again, steady, straight on.");
    const layoutOk = !mirrored && mics[0][0] < 0 && mics[0][1] > 0 && mics[1][0] > 0 && mics[1][1] > 0 && mics[2][0] < 0 && mics[2][1] < 0 && mics[3][0] > 0 && mics[3][1] < 0;
    if (!layoutOk) return { ok: false, err: "The caps aren't where mics 1-4 go (1 top left, 2 top right, 3 bottom left, 4 bottom right). Is each cap on the mic with its number?", mics, rmsPx };
    tags.forEach(t => { if (t.errors > 2) warn.push("Cap " + t.id + " was hard to read. Is it clean and in the light?"); });
    // any other point in the photo that lies in the caps' plane (a paper target on the frame), in the same mm as the mics
    const Hinv = inv3(v.slice(0, 8).concat([1]));
    const toMic = (px, py) => {
      const q = apply(Hinv, (px - mx) / sp, (py - my) / sp), X = q[0] * U - o[0], Y = q[1] * U - o[1];
      return [(X * ax[0] + Y * ax[1]) * scale, (X * ay[0] + Y * ay[1]) * scale];
    };
    return { ok: true, mics, rmsPx, scaleDiffPct, photo12, warn, toMic };
  }

  return { find, solve, CODES };
})();
if (typeof module !== "undefined") module.exports = SNAPR_CAPS;
