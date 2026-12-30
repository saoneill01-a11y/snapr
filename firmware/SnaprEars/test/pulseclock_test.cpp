// Mac test for the GPS clock:  c++ -std=c++17 -O1 -I.. pulseclock_test.cpp ../pulseclock.cpp -o /tmp/pc && /tmp/pc
// A board whose clock runs 30 parts in a million fast, a GPS pulse every true second, the Heltec's 'G' line arriving
// 0.3 s after each pulse and sometimes late (after the next pulse). Every moment stamped must come out right to
// within a sample (10 us), across midnight too; a missed pulse or a lost fix must give "can't say", not a wrong time.
#include "pulseclock.h"
#include <cmath>
#include <cstdio>
#include <random>
using namespace ears;

static int problems = 0;
#define CHECK(c, ...) do { if (!(c)) { problems++; printf("FAIL: "); printf(__VA_ARGS__); printf("\n"); } } while (0)

int main() {
  const double fsReal = 100003;                 // samples in one true second on this board
  std::mt19937 rng(5);
  std::uniform_real_distribution<double> uni(0, 1);
  PulseClock pc(100000);
  const uint32_t startSec = 86400 - 20;         // 20 s before midnight, so the day rolls over in the test
  double worst = 0;
  int stamps = 0, cant = 0, wrongSec = 0, late = 0;
  uint32_t frame0 = 4294967295u - 1500000u;     // and the sample count rolls over too
  // pulse k happens at true time k seconds = sample frame0 + k * fsReal (+ a start part of a sample)
  for (int k = 0; k < 60; k++) {
    const double pf = 0.37 + k * fsReal;        // exact sample position of pulse k
    const uint32_t seen = frame0 + (uint32_t)std::ceil(pf);   // first sample at or after it
    if (k == 30) { /* pulse 30 never arrives */ } else pc.pulse(seen);
    // the 'G' line for this second: usually 0.3 s later; one in four comes after the NEXT pulse, as on Dec 27
    const bool isLate = uni(rng) < 0.25 && k != 29 && k != 30;
    const uint32_t sec = (startSec + k) % 86400;
    if (!isLate && k != 30) pc.second(sec, true);
    // moments inside this second, stamped a little later (as a hit would be)
    for (int j = 0; j < 20; j++) {
      const double into = uni(rng);                                  // true seconds into second k
      const double pos = pf + into * fsReal;
      const uint32_t fr = frame0 + (uint32_t)std::floor(pos);
      const double frac = pos - std::floor(pos);
      uint32_t s, us;
      if (!pc.stamp(fr, frac, s, us)) { cant++; CHECK(k <= 4 || (k >= 30 && k <= 35), "second %d: can't say", k); continue; }
      stamps++;
      if (k == 30) { CHECK(false, "second 30 has no pulse but got a time"); continue; }
      if (s != sec) wrongSec++;
      const double err = std::fabs(us - into * 1e6);
      if (err > worst) worst = err;
    }
    if (isLate) {                    // the late line: read after pulse k+1 would have come; simulate by sending it then
      late++;
      const double pfn = 0.37 + (k + 1) * fsReal;
      pc.pulse(frame0 + (uint32_t)std::ceil(pfn));
      pc.second(sec, true);          // names second k, but pulse k+1 is already counted
      // undo the extra pulse by letting the loop's own pulse(k+1) be skipped
      k++;
      const uint32_t sec2 = (startSec + k) % 86400;
      for (int j = 0; j < 20; j++) {
        const double into = uni(rng), pos = pfn + into * fsReal;
        const uint32_t fr = frame0 + (uint32_t)std::floor(pos);
        uint32_t s, us;
        if (!pc.stamp(fr, pos - std::floor(pos), s, us)) { cant++; CHECK(k <= 4 || (k >= 30 && k <= 35), "second %d: can't say", k); continue; }
        stamps++;
        if (s != sec2) wrongSec++;
        const double err = std::fabs(us - into * 1e6);
        if (err > worst) worst = err;
      }
      if (k != 30) pc.second(sec2, true);
    }
  }
  CHECK(wrongSec == 0, "%d of %d stamps named the wrong second", wrongSec, stamps);
  CHECK(worst <= 10.5, "worst error inside a second %.1f us (a sample is 10)", worst);
  CHECK(std::fabs(pc.samplesPerSecond() - fsReal) < 1.5, "measured %.1f samples a second, really %.0f", pc.samplesPerSecond(), fsReal);
  printf("%d moments stamped, %d \"can't say\", %d lines came late: wrong second %d, worst error %.1f us, clock measured %.0f samples a second\n",
         stamps, cant, late, wrongSec, worst, pc.samplesPerSecond());

  // the fix goes away: no more times
  pc.second(0, false);
  uint32_t s, us;
  CHECK(!pc.stamp(pc.lastPulseFrame() + 100, 0, s, us), "a time was given with no fix");
  // the lines stop but the pulses go on: after 3 pulses with no line, no more times
  PulseClock q(100000);
  for (int k = 0; k < 2; k++) { q.pulse(1000 + k * 100000); q.second(100 + k, true); }
  CHECK(!q.stamp(1000 + 1 * 100000 + 500, 0, s, us), "a time was given after only two lines");
  q.pulse(1000 + 2 * 100000); q.second(102, true);
  CHECK(q.stamp(1000 + 2 * 100000 + 500, 0, s, us) && s == 102 && us >= 5000 && us <= 5010, "fresh clock: no time, or wrong: second %u, %u us", s, us);
  for (int k = 3; k < 8; k++) q.pulse(1000 + k * 100000);
  CHECK(!q.stamp(1000 + 7 * 100000 + 500, 0, s, us), "a time was given 5 pulses after the last line");

  printf(problems ? "\n%d PROBLEMS\n" : "\nALL GOOD\n", problems);
  return problems ? 1 : 0;
}
