// SNAPR ears: GPS time for a sample. See pulseclock.h.
#include "pulseclock.h"

namespace ears {

static int32_t wrapDay(int64_t v) { return (int32_t)((v % 86400 + 86400) % 86400); }

void PulseClock::second(uint32_t sec, bool fix) {
  if (gapped) { gapped = false; have = false; nOffs = iOffs = 0; }
  if (!fix || count == 0) { have = false; nOffs = iOffs = 0; return; }
  const uint32_t c = count;
  // the line names the latest pulse's second. Read after the NEXT pulse it reads one too low, so the highest of the
  // last few readings is the right one (the same cure as gps.cpp, where the Dec 27 one-second slips came from).
  int32_t d = wrapDay((int64_t)sec - (int64_t)(c - 1));
  offs[iOffs] = d;
  iOffs = (iOffs + 1) % 5;
  if (nOffs < 5) nOffs++;
  int32_t up = 0;
  for (int i = 0; i < nOffs; i++) {
    int32_t more = wrapDay((int64_t)offs[i] - d);
    if (more <= 3 && more > up) up = more;
  }
  offset = wrapDay((int64_t)d + up);
  have = nOffs >= 3;                              // the very first line may be a late one: wait for three
  lineAt = c;
}

double PulseClock::samplesPerSecond() const {
  uint32_t c, a, b;
  do { c = count; a = pf[(c - 1) & 3]; b = pf[(c - 2) & 3]; } while (c != count);
  if (c < 2) return fs;
  double d = (double)(uint32_t)(a - b);
  return (d > fs * 0.99 && d < fs * 1.01) ? d : fs;
}

bool PulseClock::stamp(uint32_t frame, double fraction, uint32_t &sec, uint32_t &us) const {
  uint32_t c, p[4];
  do { c = count; for (int i = 0; i < 4; i++) p[i] = pf[i]; } while (c != count);
  if (!have || gapped || c == 0 || c - lineAt > 3) return false;   // no fix, a missed pulse, or no line lately
  // the latest pulse at or before that moment. A pulse first seen in sample f happened between f - 1 and f, so it is
  // taken as f - 0.5. Sample numbers wrap after 11 hours: the difference is taken as a signed 32-bit step.
  for (uint32_t back = 0; back < 4 && back < c; back++) {
    const uint32_t i = c - 1 - back;
    const double since = (double)(int32_t)(frame - p[i & 3]) + fraction + 0.5;
    if (since < 0) continue;
    // the real length of this second, from the pulse after it or the one before it
    double len = fs;
    if (back > 0) { double d = (double)(uint32_t)(p[(i + 1) & 3] - p[i & 3]); if (d > fs * 0.99 && d < fs * 1.01) len = d; }
    else if (c >= 2) { double d = (double)(uint32_t)(p[i & 3] - p[(i - 1) & 3]); if (d > fs * 0.99 && d < fs * 1.01) len = d; }
    const double u = since * 1e6 / len;
    if (u >= 1000000.0) return false;                        // a pulse was missed: don't guess
    sec = (uint32_t)wrapDay((int64_t)offset + (int64_t)i);
    us = (uint32_t)u;
    return true;
  }
  return false;
}

}  // namespace ears
