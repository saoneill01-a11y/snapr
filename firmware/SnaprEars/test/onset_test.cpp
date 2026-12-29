// Mac test for the crack finder:  c++ -std=c++17 -O1 -I.. onset_test.cpp ../onset.cpp -o /tmp/onset_test && /tmp/onset_test
// A made-up crack (an N-shaped wave through the mic's low-pass), with a smaller wiggle ahead of it like the frame noise
// of Dec 27, at different loudness, some of it off the scale. The finder must put the crack's start in the same place
// whatever the loudness, and must not be fooled by the wiggle.
#include "onset.h"
#include <cmath>
#include <cstdio>
#include <random>
#include <vector>

static const double FS = 100000;   // samples a second per mic, as the Teensy program runs
static std::mt19937 rng(7);

// the pressure of an N-wave starting at t0 (seconds), lasting dur, peak 1
static double nwave(double t, double t0, double dur) {
  double u = (t - t0) / dur;
  return (u < 0 || u > 1) ? 0 : 1 - 2 * u;
}

// one mic: crack at t0 with size amp (counts), a wiggle of size pre (counts) starting leadUs before it, mic low-pass at fc
static std::vector<uint16_t> record(double t0, double amp, double pre, double leadUs, int n, double fc = 20000) {
  const int over = 50;                         // work at 5 MHz, then take every 50th
  const double dt = 1 / (FS * over), a = dt / (dt + 1 / (2 * M_PI * fc));
  std::normal_distribution<double> noise(0, 2.0);
  std::vector<uint16_t> out;
  double y1 = 0, y2 = 0;
  for (int i = 0; i < n * over; i++) {
    double t = i * dt, x = amp * nwave(t, t0, 200e-6);
    double tp = t - (t0 - leadUs * 1e-6);
    if (pre > 0 && tp > 0) x += pre * sin(2 * M_PI * 6000 * tp) * exp(-tp / 400e-6);
    y1 += a * (x - y1);                        // two poles: the capsule and the amplifier
    y2 += a * (y1 - y2);
    if (i % over == 0) {
      double v = 2048 + y2 + noise(rng);
      out.push_back((uint16_t)fmin(fmax(lround(v), 0), 4095));
    }
  }
  return out;
}

int main() {
  int fails = 0;
  const int N = 1800, QUIET = 250;
  printf("crack starts 3.2 ms in; times in microseconds, error = found minus true (plus a fixed lag of the mic's low-pass)\n");
  printf("%-34s %9s %9s %9s %6s %s\n", "case", "start", "half", "first", "dir", "clipped");
  struct Case { const char *name; double amp, pre, lead; };
  const Case cases[] = {
    {"quiet crack, nothing ahead", 600, 0, 0},     {"loud crack, nothing ahead", 1800, 0, 0},
    {"off the scale, nothing ahead", 9000, 0, 0},  {"loud crack, wiggle 400 us ahead", 1800, 350, 400},
    {"off the scale, wiggle 400 us ahead", 9000, 350, 400}, {"loud crack, wiggle 1.2 ms ahead", 1800, 500, 1200},
    {"crack going DOWN", -1800, 0, 0},
  };
  double ref = 0;
  for (const Case &c : cases) {
    double worst = 0, first = 0, half = 0, mean = 0;
    int dir = 0;
    bool clip = false;
    const int TRIES = 40;
    for (int k = 0; k < TRIES; k++) {
      double t0 = 3.2e-3 + (k % 10) * 1e-6;       // the crack falls anywhere between two samples
      auto x = record(t0, c.amp, c.pre, c.lead, N);
      ears::Onset o = ears::findOnset(x.data(), N, QUIET, 273);
      if (!o.found) { printf("  not found\n"); fails++; continue; }
      double e = o.at / FS * 1e6 - t0 * 1e6;
      mean += e / TRIES;
      first = o.first / FS * 1e6 - t0 * 1e6; half = o.half / FS * 1e6 - t0 * 1e6; dir = o.dir; clip = o.clipped;
      if (fabs(e) > fabs(worst)) worst = e;
    }
    if (&c == &cases[1]) ref = mean;
    printf("%-34s %+8.1f  %+8.1f  %+8.1f  %4d   %s   (start: mean %+.1f, worst %+.1f)\n", c.name, mean, half, first, dir,
           clip ? "yes" : "no", mean, worst);
    if ((c.amp > 0) != (dir > 0)) { printf("  WRONG direction\n"); fails++; }
  }
  // what matters for the hit: the DIFFERENCE between two mics, one loud and near, one quieter and far, with a wiggle ahead
  printf("\ntwo mics, the second 500 us later and quieter: found difference minus 500 us\n");
  // (a wiggle more than half the size of the crack itself would be taken for the crack: the last pair stays clear of that)
  const double amps[][2] = {{1800, 900}, {9000, 2500}, {9000, 9000}, {2500, 900}};
  for (auto &ab : amps) {
    double worst = 0, mean = 0;
    const int TRIES = 60;
    for (int k = 0; k < TRIES; k++) {
      double t0 = 3.2e-3 + (k % 10) * 1e-6, t1 = t0 + 500e-6 + (k % 7) * 1.3e-6;
      auto a = record(t0, ab[0], 300, 400, N), b = record(t1, ab[1], 300, 700, N);
      ears::Onset oa = ears::findOnset(a.data(), N, QUIET, 273), ob = ears::findOnset(b.data(), N, QUIET, 273);
      if (!oa.found || !ob.found) { fails++; continue; }
      double e = (ob.at - oa.at) / FS * 1e6 - (t1 - t0) * 1e6;
      mean += e / TRIES;
      if (fabs(e) > fabs(worst)) worst = e;
    }
    printf("  sizes %5.0f and %5.0f counts: mean %+5.1f us, worst %+5.1f us\n", ab[0], ab[1], mean, worst);
    // at 100,000 samples a second an edge that runs off the scale is only a sample or two long: allow it more
    const double limit = ab[0] > 4000 ? 9 : 5;
    if (fabs(worst) > limit) { printf("  TOO FAR OFF (limit %.0f us)\n", limit); fails++; }
  }
  (void)ref;
  printf("\n%s (%d problem%s)\n", fails ? "FAILED" : "ALL GOOD", fails, fails == 1 ? "" : "s");
  return fails ? 1 : 0;
}
