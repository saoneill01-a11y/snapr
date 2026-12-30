// Mac test for the whole Teensy chain:
//   c++ -std=c++17 -O1 -I.. chain_test.cpp ../catcher.cpp ../hit.cpp ../onset.cpp ../solver.cpp ../link.cpp ../pulseclock.cpp -o /tmp/chain && /tmp/chain
// A stream of samples as the interrupt would see it: quiet, GPS pulses once a second on a clock that runs 30 parts in a
// million fast, the Heltec's 'G' lines, the radio wire going high now and then, and made-up bullets through known points
// at known GPS times. Each sample goes through the catcher exactly as on the board; each recording is then worked out
// as takeSlot() does. Every shot must come out as a hit at the right place AND with the right GPS time, and the hit
// line must survive the trip through the link's writer and reader.
#include "catcher.h"
#include "hit.h"
#include "link.h"
#include "pulseclock.h"
#include <cmath>
#include <cstdio>
#include <vector>
using namespace ears;

static int problems = 0;
#define CHECK(c, ...) do { if (!(c)) { problems++; printf("FAIL: "); printf(__VA_ARGS__); printf("\n"); } } while (0)

static uint16_t ringMem[RING][4];
static Slot slotMem[NSLOT];
static const int QUIET = 250;

struct Shot { uint32_t at; double x, y; std::vector<uint16_t> m[4]; double crossFrame; };

int main() {
  const double fsReal = 100003;
  HitSetup hs = {100000, 4.3, 273, {610, 914, 150, 2600, 0, 4, 0, {}}};
  Catcher c;
  c.ring = ringMem; c.slots = slotMem;
  for (int i = 0; i < 4; i++) c.restQ8[i] = 2048 << 8;
  c.armed = true;
  PulseClock clock(100000);
  snaprlink::Reader rd;

  // shots: one every 0.73 s from 3.2 s on, at different places
  std::vector<Shot> shots;
  const double pts[][2] = {{0.05, -0.10}, {-0.20, 0.30}, {0.25, 0.40}, {0.0, 0.0}, {-0.28, -0.42}, {0.15, 0.05}, {0.02, 0.35}, {-0.11, -0.2}};
  for (int k = 0; k < 8; k++) {
    Shot s;
    s.at = (uint32_t)(320000 + k * 73000 + k * 137);      // the sample where its made-up recording starts
    s.x = pts[k][0]; s.y = pts[k][1];
    uint16_t *w[4];
    for (int i = 0; i < 4; i++) { s.m[i].assign(NEV, 2048); w[i] = s.m[i].data(); }
    synth(w, NEV, PRE, hs, s.x, s.y, 0, 1500, 100 + k);
    // when did that bullet cross? synth puts the earliest mic's crack PRE + 20 samples in; the bullet crossed before
    // that by the earliest arrival time
    double xy[4][2], t[4];
    micXY(hs.cfg, xy);
    snapr::arrivalTimes(xy, 4, s.x, s.y, 0, snapr::speedOfSound(15.0), 2600 * 0.3048, snapr::bulletDirection(0, 0, 0), t);
    double first = t[0];
    for (int i = 1; i < 4; i++) first = fmin(first, t[i]);
    s.crossFrame = s.at + (PRE + 20) - first * hs.fs;
    shots.push_back(s);
  }

  const uint32_t startSec = 43200;
  uint32_t lastPulse = 0;
  int pulseNo = 0, hits = 0, timed = 0;     // pulseNo: the next pulse to come
  double worstMm = 0, worstUs = 0;
  uint16_t ev[4][NEV];
  for (uint32_t f = 0; f < 950000; f++) {
    // GPS pulse k happens at sample 0.37 + k * fsReal and is first seen in the next sample; the pin stays high for
    // 100 ms; the 'G' line naming its second comes 0.3 s after it
    if (f == (uint32_t)ceil(0.37 + pulseNo * fsReal)) { clock.pulse(f); lastPulse = f; pulseNo++; }
    const bool ppsHigh = pulseNo > 0 && f - lastPulse < 10000;
    if (pulseNo > 0 && f == lastPulse + 30000) clock.second(startSec + pulseNo - 1, true);
    const bool radio = (f % 200000) > 150000 && (f % 200000) < 157000;     // a packet every 2 s
    uint16_t x[4];
    for (int i = 0; i < 4; i++) {
      uint32_t h = f * 2654435761u + i * 40503u;
      h ^= h >> 13; h *= 2246822519u; h ^= h >> 16;
      x[i] = (uint16_t)(2048 + (int)(h % 5) - 2);
    }
    for (const Shot &s : shots)
      if (f >= s.at && f < s.at + (uint32_t)NEV) for (int i = 0; i < 4; i++) x[i] = s.m[i][f - s.at];
    c.feed(x, (uint16_t)((radio ? TAG_RADIO : 0) | (ppsHigh ? TAG_PULSE : 0)));

    while (c.waiting() > 0) {
      const Slot &sl = c.front();
      bool sawRadio = false;
      for (int k = 0; k < NEV; k++) {
        if (sl.s[k][0] & TAG_RADIO) sawRadio = true;
        for (int i = 0; i < 4; i++) ev[i][k] = sl.s[k][i] & SAMPLE_MASK;
      }
      const uint32_t first = sl.firstFrame;
      const int part = sl.part;
      c.pop();
      if (part) continue;
      const uint16_t *rows[4] = {ev[0], ev[1], ev[2], ev[3]};
      HitWork w = workOut(rows, NEV, QUIET, hs, 0);
      // which made-up shot is this?
      const Shot *sh = nullptr;
      for (const Shot &s : shots) if (first + PRE >= s.at && first + PRE < s.at + (uint32_t)NEV) sh = &s;
      CHECK(sh, "a recording at sample %u matches no made-up shot", first);
      if (!sh) continue;
      CHECK(w.v == V_HIT, "shot at sample %u: %s", sh->at, verdictText(w.v));
      if (w.v != V_HIT) continue;
      hits++;
      const double mm = hypot(w.r.x - sh->x, w.r.y - sh->y) * 1000;
      worstMm = fmax(worstMm, mm);
      // the GPS time, worked out as sendHit() does
      const double pos = w.crossUs * 1e-6 * hs.fs, whole = floor(pos);
      uint32_t sec, us;
      snaprlink::Hit h = {};
      fill(w, h);
      h.gps = clock.stamp(first + (uint32_t)(int32_t)whole, pos - whole, sec, us);
      CHECK(h.gps, "shot at sample %u: no GPS time", sh->at);
      if (h.gps) {
        timed++;
        const double trueSecs = (sh->crossFrame - 0.37) / fsReal;           // true seconds since pulse 0
        const double want = fmod(trueSecs, 1.0) * 1e6;
        const uint32_t wantSec = startSec + (uint32_t)floor(trueSecs);
        CHECK(sec == wantSec, "shot at sample %u: second %u, should be %u", sh->at, sec, wantSec);
        worstUs = fmax(worstUs, fabs((double)us - want));
        h.utcSecOfDay = sec; h.usIntoSec = us;
      }
      if (sawRadio) h.flags |= 4;
      h.n = hits;
      // through the link and back
      char line[300];
      int n = snaprlink::write(line, sizeof line, h);
      int got = 0;
      snaprlink::Hit h2 = {};
      for (int k = 0; k < n; k++) if (rd.feed(line[k])) { got++; CHECK(snaprlink::read(rd.line(), h2), "hit line unreadable: %s", line); }
      CHECK(got == 1 && h2.xMm == h.xMm && h2.yMm == h.yMm && h2.usIntoSec == h.usIntoSec && h2.mask == 15, "hit line changed on the way: %s", line);
      if (hits == 1) printf("first hit's line: %s", line);
    }
  }
  CHECK(hits == 8, "%d of 8 made-up shots came out as hits", hits);
  CHECK(timed == 8, "%d of 8 hits got a GPS time", timed);
  CHECK(worstMm < 4.0, "worst miss %.2f mm", worstMm);
  CHECK(worstUs < 25.0, "worst GPS time error %.1f us", worstUs);
  CHECK(c.missed == 0 && c.cut == 0, "catcher lost something: %u, %u", c.missed, c.cut);
  printf("%d of 8 shots came out as hits, %d with a GPS time | worst miss %.2f mm (%.3f in) | worst time error %.1f us | clock measured %.0f samples a second\n",
         hits, timed, worstMm, worstMm / 25.4, worstUs, clock.samplesPerSecond());
  printf(problems ? "\n%d PROBLEMS\n" : "\nALL GOOD\n", problems);
  return problems ? 1 : 0;
}
