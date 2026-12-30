// SNAPR ears: from one recording to a hit. See hit.h.
#include "hit.h"
#include <math.h>

namespace ears {

void micXY(const snaprlink::Config &c, double out[4][2]) {
  if (c.micsOn) {
    for (int i = 0; i < 4; i++) { out[i][0] = c.micXyMm[i][0] / 1000.0; out[i][1] = c.micXyMm[i][1] / 1000.0; }
    return;
  }
  const double W = c.frameWMm / 1000.0, H = c.frameHMm / 1000.0;
  const double r[4][2] = {{-W / 2, H / 2}, {W / 2, H / 2}, {-W / 2, -H / 2}, {W / 2, -H / 2}};
  for (int i = 0; i < 4; i++) { out[i][0] = r[i][0]; out[i][1] = r[i][1]; }
}

// how long the sound stays past the old trigger level, from the moment it first passes it (what the first box's
// comparator pulse measured)
static float pulseLength(const uint16_t *x, int n, const Onset &o, int trig, double fs) {
  if (o.first < 0) return 0;
  int i = (int)ceilf(o.first);
  int k = i;
  while (k < n && fabs(x[k] - o.rest) >= trig) k++;
  return (float)((k - o.first) * 1e6 / fs);
}

static float median(float *v, int n) {
  for (int i = 1; i < n; i++) for (int j = i; j > 0 && v[j] < v[j - 1]; j--) { float t = v[j]; v[j] = v[j - 1]; v[j - 1] = t; }
  return n == 0 ? 0 : (n % 2 ? v[n / 2] : 0.5f * (v[n / 2 - 1] + v[n / 2]));
}

HitWork workOut(const uint16_t *const mic[4], int n, int quiet, const HitSetup &s, double leanDeg) {
  HitWork w = {};
  w.earliestUs = 1e12f;
  float pulses[4];
  int np = 0;
  for (int i = 0; i < 4; i++) {
    w.o[i] = findOnset(mic[i], n, quiet, s.trigCounts);
    w.us[i] = -1;
    w.pulseUs[i] = 0;
    if (!w.o[i].found) continue;
    w.us[i] = (float)(w.o[i].at * 1e6 / s.fs + (i >= 2 ? s.pairGapUs : 0));
    w.pulseUs[i] = pulseLength(mic[i], n, w.o[i], s.trigCounts, s.fs);
    if (w.pulseUs[i] > 0) pulses[np++] = w.pulseUs[i];
    if (w.us[i] < w.earliestUs) w.earliestUs = w.us[i];
    if (w.o[i].clipped) w.clipped = true;
    w.n++;
  }
  w.pulse = median(pulses, np);
  if (w.n < 3) { w.v = V_FEW; return w; }
  if (np > 0 && w.pulse > CRACK_MAX_PULSE_US) { w.v = V_BLAST; return w; }

  snapr::SolveInput in = {};
  double xy[4][2];
  micXY(s.cfg, xy);
  for (int i = 0; i < 4; i++) {
    if (!w.o[i].found) continue;
    in.mic[in.n][0] = xy[i][0];
    in.mic[in.n][1] = xy[i][1];
    in.t[in.n] = (w.us[i] - w.earliestUs) * 1e-6;
    in.n++;
  }
  in.c = snapr::speedOfSound(s.cfg.tempTenthC / 10.0);
  in.v = s.cfg.speedFps * 0.3048;
  in.d = snapr::bulletDirection(leanDeg, s.cfg.descentCdeg / 100.0, 0);
  w.r = snapr::solve(in);
  w.distFt = hypot(w.r.x, w.r.y) / 0.3048;
  w.crossUs = w.earliestUs + w.r.t0 * 1e6;      // t0 is negative: it crossed before the first mic heard it
  if (!w.r.ok) { w.v = V_NOFIT; return w; }
  if (s.cfg.limitFt > 0 && w.distFt > s.cfg.limitFt) { w.v = V_FAR; return w; }
  w.v = V_HIT;
  return w;
}

void fill(const HitWork &w, snaprlink::Hit &h) {
  h.xMm = (int32_t)lround(w.r.x * 1000);
  h.yMm = (int32_t)lround(w.r.y * 1000);
  h.mask = 0;
  for (int i = 0; i < 4; i++) {
    if (w.o[i].found) { h.mask |= (uint8_t)(1 << i); h.dtQuarterUs[i] = (int32_t)lroundf((w.us[i] - w.earliestUs) * 4); }
    else h.dtQuarterUs[i] = -1;
  }
  h.fitTenthUs = (uint16_t)fmin(w.r.rmsUs * 10, 65535.0);
  h.pulseUs = (uint16_t)fminf(w.pulse, 65535.0f);
  h.flags = (uint8_t)((h.flags & ~1) | (w.clipped ? 1 : 0));
}

const char *verdictText(Verdict v) {
  switch (v) {
    case V_FEW: return "ignored: fewer than 3 mics have a bang";
    case V_BLAST: return "ignored: the sound lasts too long (a muzzle blast or other noise)";
    case V_NOFIT: return "ignored: the hit math did not settle";
    case V_FAR: return "ignored: beyond the distance limit";
    default: return "a hit";
  }
}

// ---------------------------------------------------------------- a made-up recording
static uint32_t rnd(uint32_t &s) { s ^= s << 13; s ^= s >> 17; s ^= s << 5; return s; }

void synth(uint16_t *const mic[4], int n, int pre, const HitSetup &s, double xM, double yM, double leanDeg,
           double amp, uint32_t seed) {
  double xy[4][2], t[4];
  micXY(s.cfg, xy);
  const double c = snapr::speedOfSound(s.cfg.tempTenthC / 10.0), v = s.cfg.speedFps * 0.3048;
  snapr::arrivalTimes(xy, 4, xM, yM, 0, c, v, snapr::bulletDirection(leanDeg, s.cfg.descentCdeg / 100.0, 0), t);
  double first = t[0];
  for (int i = 1; i < 4; i++) if (t[i] < first) first = t[i];
  const int over = 20;                              // work 20 times finer than the samples, then keep every 20th
  const double dt = 1.0 / (s.fs * over), a = dt / (dt + 1 / (2 * M_PI * 20000));   // the mic and its amplifier: 20 kHz
  uint32_t r = seed ? seed : 1;
  for (int i = 0; i < 4; i++) {
    const double t0 = (pre + 20) / s.fs + (t[i] - first);      // the earliest mic hears it 20 samples after the trigger point
    const double shift = i >= 2 ? s.pairGapUs * 1e-6 : 0;      // mics 3 and 4 are read a little later
    double y1 = 0, y2 = 0;
    for (int k = 0; k < n * over; k++) {
      const double tt = k * dt + shift, u = (tt - t0) / 200e-6;   // an N-shaped wave 200 us long
      const double x = (u < 0 || u > 1) ? 0 : amp * (1 - 2 * u);
      y1 += a * (x - y1);
      y2 += a * (y1 - y2);
      if (k % over == 0) {
        const double noise = (double)(rnd(r) % 9) - 4.0;
        double val = 2048 + y2 + noise * 0.5;
        mic[i][k / over] = (uint16_t)(val < 0 ? 0 : val > 4095 ? 4095 : lround(val));
      }
    }
  }
}

}  // namespace ears
