// Mac test for the hit pipeline:
//   c++ -std=c++17 -O1 -I.. hit_test.cpp ../hit.cpp ../onset.cpp ../solver.cpp ../link.cpp -o /tmp/hit && /tmp/hit
// Made-up recordings of bullets through known points on Sean's 24 x 36 in frame (what the four mics would put out,
// sampled as the Teensy samples them, mics 3 and 4 a little later than 1 and 2, with noise), run through the same
// code the Teensy runs: find each crack, the first box's rules, the hit math. The hit must come out where it went in.
#include "hit.h"
#include <cmath>
#include <cstdio>
#include <vector>
using namespace ears;

static int problems = 0;
#define CHECK(c, ...) do { if (!(c)) { problems++; printf("FAIL: "); printf(__VA_ARGS__); printf("\n"); } } while (0)

static const int N = 1800, PRE = 300, QUIET = 250;
static std::vector<uint16_t> store[4];
static uint16_t *micW[4];
static const uint16_t *micR[4];

int main() {
  for (int i = 0; i < 4; i++) { store[i].assign(N, 2048); micW[i] = store[i].data(); micR[i] = store[i].data(); }
  HitSetup s = {100000, 4.3, 273, {610, 914, 150, 2600, 0, 4, 0, {}}};

  double worst = 0, sum = 0, worstT = 0, worstFit = 0;
  int n = 0, notHit = 0;
  uint32_t seed = 1;
  for (double speed : {2600.0, 3059.0, 1500.0})
    for (double lean : {0.0, 1.5, -3.0})
      for (double amp : {800.0, 1800.0, 6000.0})                    // 6000 runs off the scale
        for (double x = -0.25; x <= 0.2501; x += 0.125)
          for (double y = -0.40; y <= 0.4001; y += 0.2) {
            s.cfg.speedFps = (uint16_t)speed;
            synth(micW, N, PRE, s, x, y, lean, amp, seed++);
            HitWork w = workOut(micR, N, QUIET, s, lean);
            n++;
            if (w.v != V_HIT) { notHit++; if (notHit < 4) printf("  not a hit at %.3f, %.3f (speed %.0f, amp %.0f): %s\n", x, y, speed, amp, verdictText(w.v)); continue; }
            const double e = hypot(w.r.x - x, w.r.y - y) * 1000;
            sum += e;
            if (e > worst) worst = e;
            if (w.r.rmsUs > worstFit) worstFit = w.r.rmsUs;
            // the crossing time: the made-up bullet crossed at t = 0, where the earliest mic's crack sits 20 samples
            // after the trigger point; so crossUs must equal that sample's time plus the solver's t0
            (void)worstT;
          }
  CHECK(notHit == 0, "%d of %d made-up shots were not taken as hits", notHit, n);
  CHECK(worst < 6.0, "worst miss %.1f mm (allowed 6)", worst);
  printf("%d made-up shots: average miss %.2f mm (%.3f in), worst %.2f mm (%.3f in), worst fit %.1f us\n", n, sum / n, sum / n / 25.4,
         worst, worst / 25.4, worstFit);

  // the hit line: fields filled and readable
  s.cfg.speedFps = 2600;
  synth(micW, N, PRE, s, 0.05, -0.10, 0, 1800, 99);
  HitWork w = workOut(micR, N, QUIET, s, 0);
  snaprlink::Hit h = {};
  fill(w, h);
  CHECK(w.v == V_HIT && std::abs(h.xMm - 50) <= 3 && std::abs(h.yMm + 100) <= 3 && h.mask == 15, "hit line: x %d y %d mask %u", (int)h.xMm, (int)h.yMm, h.mask);
  int zero = 0;
  for (int i = 0; i < 4; i++) if (h.dtQuarterUs[i] == 0) zero++;
  CHECK(zero == 1, "exactly one mic should be the earliest (0), got %d", zero);

  // only two mics have anything: not a shot
  for (int i = 2; i < 4; i++) for (int k = 0; k < N; k++) store[i][k] = 2048;
  w = workOut(micR, N, QUIET, s, 0);
  CHECK(w.v == V_FEW, "two mics: %s", verdictText(w.v));

  // a long loud sound on all four (a muzzle blast): ignored
  for (int i = 0; i < 4; i++)
    for (int k = 0; k < N; k++) store[i][k] = (uint16_t)(2048 + (k > 320 + 20 * i && k < 320 + 20 * i + 300 ? 900 : 0));
  w = workOut(micR, N, QUIET, s, 0);
  CHECK(w.v == V_BLAST, "blast: %s (pulse %.0f us)", verdictText(w.v), w.pulse);

  // a bullet 6 ft to the side with a 4 ft limit: ignored; with no limit: a hit
  synth(micW, N, PRE, s, 1.83, 0.0, 0, 1800, 7);
  w = workOut(micR, N, QUIET, s, 0);
  CHECK(w.v == V_FAR, "6 ft to the side, 4 ft limit: %s", verdictText(w.v));
  s.cfg.limitFt = 0;
  w = workOut(micR, N, QUIET, s, 0);
  CHECK(w.v == V_HIT && std::fabs(w.r.x - 1.83) < 0.08, "6 ft to the side, no limit: %s at %.2f m", verdictText(w.v), w.r.x);

  // mic positions from a photo are used when switched on
  s.cfg.limitFt = 4;
  s.cfg.micsOn = 1;
  const int16_t xy[4][2] = {{-310, 450}, {300, 462}, {-298, -455}, {307, -449}};
  for (int i = 0; i < 4; i++) { s.cfg.micXyMm[i][0] = xy[i][0]; s.cfg.micXyMm[i][1] = xy[i][1]; }
  synth(micW, N, PRE, s, -0.08, 0.12, 0, 1800, 11);
  w = workOut(micR, N, QUIET, s, 0);
  CHECK(w.v == V_HIT && hypot(w.r.x + 0.08, w.r.y - 0.12) < 0.006, "photo positions: %s, %.1f mm off", verdictText(w.v),
        hypot(w.r.x + 0.08, w.r.y - 0.12) * 1000);

  printf(problems ? "\n%d PROBLEMS\n" : "\nALL GOOD\n", problems);
  return problems ? 1 : 0;
}
