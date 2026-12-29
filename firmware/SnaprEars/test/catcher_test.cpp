// Mac test for the bang catcher:  c++ -std=c++17 -O1 -I.. catcher_test.cpp ../catcher.cpp -o /tmp/catcher_test && /tmp/catcher_test
// A made-up stream of samples (100,000 a second, 4 mics) with bangs that ring on, fed one sample at a time, and a
// pretend main program that empties the slots as slowly as a card would. Checks: every slot holds exactly the samples
// that were fed (nothing overwritten, nothing shifted), the parts of a bang join with no gap, and no bang goes unheard
// however slow the card is.
#include "catcher.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <vector>
using namespace ears;

static int problems = 0;
#define CHECK(c, ...) do { if (!(c)) { problems++; printf("FAIL: "); printf(__VA_ARGS__); printf("\n"); } } while (0)

struct Bang { uint32_t at; double amp, ringMs; };
static std::vector<Bang> bangs;
static bool steady = false;            // a noise that never stops
static uint32_t steadyFrom = 0, steadyTo = 0;

// the sample of one mic at one moment: rest 2048, a little noise, and every bang's decaying ring (far mics a bit later)
static uint16_t sig(uint32_t f, int mic) {
  uint32_t h = f * 2654435761u + mic * 40503u;
  h ^= h >> 13; h *= 2246822519u; h ^= h >> 16;
  double v = 2048 + (int)(h % 7) - 3;
  for (const Bang &b : bangs) {
    const uint32_t at = b.at + mic * 20;
    if (f < at || f - at > 40000) continue;
    const double t = (f - at) / 100000.0;
    v += b.amp * exp(-t / (b.ringMs / 1000 / 3)) * cos(2 * M_PI * 3000 * t);
  }
  if (steady && f >= steadyFrom && f < steadyTo) v += 900 * sin(2 * M_PI * 700 * (f / 100000.0));
  return (uint16_t)fmin(fmax(lround(v), 0), 4095);
}

static uint16_t ringMem[RING][4];
static Slot slotMem[NSLOT];

struct Got { uint32_t first, event; int part, more; };

// run `frames` samples; the pretend main program takes a slot whenever it's free, and is then busy for busyFrames(slot)
template <class Busy>
static std::vector<Got> run(Catcher &c, uint32_t frames, Busy busyFrames) {
  std::vector<Got> got;
  uint32_t freeAt = 0;
  for (uint32_t k = 0; k < frames; k++) {
    const uint32_t f = c.frameNo;
    uint16_t x[4];
    for (int i = 0; i < 4; i++) x[i] = sig(f, i);
    c.feed(x);
    if (c.waiting() > 0 && f >= freeAt) {
      const Slot &s = c.front();
      bool same = true;
      for (int n = 0; n < NEV && same; n++)
        for (int i = 0; i < 4; i++)
          if (s.s[n][i] != sig(s.firstFrame + n, i)) { same = false; CHECK(false, "slot of event %u part %d: sample %d of mic %d is not what was fed", s.event, s.part, n, i + 1); break; }
      got.push_back({s.firstFrame, s.event, s.part, s.more});
      freeAt = f + busyFrames(s, c.waiting());
      c.pop();
    }
  }
  return got;
}

static Catcher fresh() {
  Catcher c;
  c.ring = ringMem;
  c.slots = slotMem;
  for (int i = 0; i < 4; i++) c.restQ8[i] = 2048 << 8;
  c.armed = true;
  bangs.clear();
  steady = false;
  return c;
}

// is this moment inside some recording?
static bool heard(const std::vector<Got> &got, uint32_t f) {
  for (const Got &g : got) if (f >= g.first && f < g.first + NEV) return true;
  return false;
}

static void joins(const std::vector<Got> &got, const char *what) {
  for (size_t i = 0; i + 1 < got.size(); i++) {
    if (got[i].more) {
      CHECK(got[i + 1].event == got[i].event && got[i + 1].part == got[i].part + 1 && got[i + 1].first == got[i].first + NEV,
            "%s: the part after event %u part %d doesn't join it", what, got[i].event, got[i].part);
    } else CHECK(got[i + 1].part == 0, "%s: a part %d with nothing before it", what, got[i + 1].part);
  }
}

int main() {
  const auto fast = [](const Slot &, int) { return 20u; };          // 0.2 ms a slot: no card

  { // 1. one short bang: one slot, starting 3 ms before it
    Catcher c = fresh();
    bangs.push_back({50000, 1500, 2});
    auto got = run(c, 100000, fast);
    CHECK(got.size() == 1, "short bang: %zu slots, expected 1", got.size());
    if (!got.empty()) CHECK(got[0].part == 0 && !got[0].more && 50000 - got[0].first >= (uint32_t)PRE - 2 && 50000 - got[0].first <= (uint32_t)PRE + 2,
                            "short bang: starts %d samples before it (expected %d)", (int)(50000 - got[0].first), PRE);
    CHECK(c.missed == 0 && c.cut == 0 && c.longNoise == 0, "short bang: counters %u %u %u", c.missed, c.cut, c.longNoise);
    printf("1. short bang: %zu slot\n", got.size());
  }
  { // 2. a bang that rings for 60 ms: parts that join, and it's over soon after the ringing
    Catcher c = fresh();
    bangs.push_back({50000, 3000, 60});
    auto got = run(c, 100000, fast);
    joins(got, "ringing bang");
    CHECK(got.size() >= 3 && got.size() <= 6, "ringing bang: %zu parts", got.size());
    CHECK(!got.empty() && !got.back().more, "ringing bang: the last part says more follows");
    printf("2. bang ringing 60 ms: %zu parts, %.0f ms recorded\n", got.size(), got.size() * NEV / 100.0);
  }
  { // 3. a second bang 30 ms into the ringing of the first is inside the same recording; one 300 ms later is its own
    Catcher c = fresh();
    bangs.push_back({50000, 3000, 60});
    bangs.push_back({53000, 3500, 40});
    bangs.push_back({83000, 2000, 10});
    auto got = run(c, 150000, fast);
    joins(got, "two bangs");
    CHECK(heard(got, 53000 + 5), "the bang inside the ringing isn't in any recording");
    CHECK(heard(got, 83000 + 5), "the later bang isn't in any recording");
    uint32_t e1 = 0, e3 = 0;
    for (auto &g : got) { if (53005 >= g.first && 53005 < g.first + NEV) e1 = g.event; if (83005 >= g.first && 83005 < g.first + NEV) e3 = g.event; }
    CHECK(e1 == 1 && e3 == 2, "events: the second bang is in event %u (expected 1), the third in %u (expected 2)", e1, e3);
    printf("3. bang inside the ringing of another: in the same recording; the later one is event %u\n", e3);
  }
  { // 4. a busy range and a slow card: 6 bangs a second for 60 s, each ringing 30-90 ms; the main program saves what
    //    worthSaving() says and each save takes 20-150 ms. Every bang must be inside a recording.
    Catcher c = fresh();
    std::mt19937 rng(11);
    std::uniform_real_distribution<double> gap(0.03, 0.30), ring(30, 90), amp(800, 3500), slow(2000, 15000);
    double t = 0.5;
    while (t < 59) { bangs.push_back({(uint32_t)(t * 100000), amp(rng), ring(rng)}); t += gap(rng); }
    int saved = 0, skipped = 0;
    auto got = run(c, 6000000, [&](const Slot &s, int waiting) {
      if (worthSaving(s.part, waiting)) { saved++; return (uint32_t)slow(rng); }
      skipped++;
      return 20u;
    });
    joins(got, "busy range");
    int unheard = 0;
    for (const Bang &b : bangs) if (!heard(got, b.at + 5)) unheard++;
    CHECK(unheard == 0, "busy range, slow card: %d of %zu bangs are in no recording", unheard, bangs.size());
    CHECK(c.missed == 0 && c.cut == 0, "busy range, slow card: %u bangs found no free slot, %u recordings cut", c.missed, c.cut);
    printf("4. busy range, slow card: %zu bangs, %d unheard | %zu slots, %d saved, %d not saved | missed %u, cut %u\n",
           bangs.size(), unheard, got.size(), saved, skipped, c.missed, c.cut);
  }
  { // 5. a main program that stops for 2 s (a card that hangs): bangs in that time are lost and counted, the slots it
    //    does get are still exactly right, and afterwards everything is heard again
    Catcher c = fresh();
    for (int k = 0; k < 40; k++) bangs.push_back({(uint32_t)(50000 + k * 10000), 2500, 40});     // every 100 ms for 4 s
    bangs.push_back({600000, 2500, 10});
    bool hung = false;
    auto got = run(c, 700000, [&](const Slot &, int) { if (!hung) { hung = true; return 200000u; } return 20u; });
    joins(got, "hung card");
    CHECK(c.missed + c.cut > 0, "hung card: nothing was counted as lost");
    CHECK(heard(got, 600005), "hung card: the bang after it recovered isn't in any recording");
    int late = 0, lateHeard = 0;
    for (const Bang &b : bangs) if (b.at > 300000) { late++; if (heard(got, b.at + 5)) lateHeard++; }
    CHECK(late == lateHeard, "hung card: after it recovered %d of %d bangs were heard", lateHeard, late);
    printf("5. card hangs 2 s: %u bangs found no free slot, %u recordings cut short; afterwards %d of %d heard\n", c.missed, c.cut, lateHeard, late);
  }
  { // 6. a noise that never stops (2 s): recordings of at most 300 ms with a pause between, and a bang 1 s after it
    //    ends is caught
    Catcher c = fresh();
    steady = true; steadyFrom = 50000; steadyTo = 250000;
    bangs.push_back({350000, 2500, 10});
    auto got = run(c, 450000, fast);
    joins(got, "steady noise");
    CHECK(c.longNoise >= 3, "steady noise: only %u long recordings", c.longNoise);
    uint32_t longest = 0, run1 = 0;
    for (auto &g : got) { run1 = g.part == 0 ? 1 : run1 + 1; if (run1 > longest) longest = run1; }
    CHECK(longest * NEV <= 30000 + NEV, "steady noise: one recording ran %u samples", longest * NEV);
    CHECK(heard(got, 350005), "steady noise: the bang after it isn't in any recording");
    printf("6. steady noise for 2 s: %u recordings ran their full 300 ms; the bang afterwards was caught\n", c.longNoise);
  }
  { // 7. the rec command records without a bang; nothing is recorded while not armed
    Catcher c = fresh();
    c.armed = false;
    bangs.push_back({20000, 2500, 5});
    auto a = run(c, 40000, fast);
    c.armed = true;
    c.forceNow = true;
    auto b = run(c, 40000, fast);
    CHECK(a.empty(), "not armed: %zu slots", a.size());
    CHECK(b.size() == 1 && c.slots[(c.rd - 1) % NSLOT].trigMic == -1, "rec command: %zu slots", b.size());
    printf("7. not armed: nothing; rec command: %zu slot\n", b.size());
  }
  printf(problems ? "\n%d PROBLEMS\n" : "\nALL GOOD\n", problems);
  return problems ? 1 : 0;
}
