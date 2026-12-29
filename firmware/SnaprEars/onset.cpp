// SNAPR ears: finding the crack in one mic's recording. See onset.h.
#include "onset.h"
#include <math.h>

namespace ears {

Onset findOnset(const uint16_t *x, int n, int quiet, int smallCounts) {
  Onset o = {false, -1, -1, -1, 0, 0, 0, 0, false};
  if (n < 16 || quiet < 8 || quiet >= n) return o;
  double sum = 0, sq = 0;
  for (int i = 0; i < quiet; i++) sum += x[i];
  const double rest = sum / quiet;
  for (int i = 0; i < quiet; i++) sq += (x[i] - rest) * (x[i] - rest);
  o.rest = (float)rest;
  o.noise = (float)sqrt(sq / quiet);

  // the largest move away from rest, and whether the scale ran out
  int peakI = -1;
  double peak = 0;
  for (int i = 0; i < n; i++) {
    double d = fabs(x[i] - rest);
    if (d > peak) { peak = d; peakI = i; }
    if (x[i] <= 2 || x[i] >= 4093) o.clipped = true;
  }
  o.size = (int)lround(peak);
  // the first small move (either way): what the comparator timed
  for (int i = 1; i < n; i++) {
    double a = fabs(x[i - 1] - rest), b = fabs(x[i] - rest);
    if (b >= smallCounts && a < smallCounts) { o.first = (float)(i - 1 + (smallCounts - a) / (b - a)); break; }
    if (i == 1 && a >= smallCounts) { o.first = 0; break; }
  }
  if (peakI < 0 || peak < smallCounts || peak < 8 * o.noise) return o;   // nothing that stands out

  // the first time it reaches half of the largest move: on the leading edge of the bang, past anything smaller before it
  const double halfLevel = 0.5 * peak;
  int h = -1;
  for (int i = 1; i < n; i++)
    if (fabs(x[i] - rest) >= halfLevel) { h = i; break; }
  if (h < 1) return o;
  {
    double a = fabs(x[h - 1] - rest), b = fabs(x[h] - rest);
    o.half = (float)(b > a ? h - 1 + (halfLevel - a) / (b - a) : h);
  }
  o.dir = x[h] > rest ? 1 : -1;
  // the steepest step on that edge, a few samples either side; the line through it, run back to the rest level, is where
  // the move starts. A louder or quieter bang changes how steep the edge is, not where that line meets rest.
  int k = -1;
  double steep = 0;
  for (int i = (h - 4 > 0 ? h - 4 : 0); i <= h + 1 && i + 1 < n; i++) {
    double s = (x[i + 1] - (double)x[i]) * o.dir;
    if (s > steep) { steep = s; k = i; }
  }
  if (k < 0 || steep <= 0) { o.at = o.half; o.found = true; return o; }
  double dk = (x[k] - rest) * o.dir;            // how far from rest at sample k, toward the bang
  double at = k - dk / steep;
  if (at < k - 4) at = k - 4;                   // never further back than the edge can be
  if (at > k + 1) at = k + 1;
  o.at = (float)at;
  o.found = true;
  return o;
}

}  // namespace ears
