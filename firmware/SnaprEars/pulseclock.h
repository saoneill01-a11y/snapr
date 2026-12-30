// SNAPR ears: GPS time for a sample. Plain C++ (no Arduino), tested on the Mac (test/pulseclock_test.cpp).
//
// The GPS's once-a-second pulse comes in on a pin that the sampling interrupt reads together with the mics, so a pulse
// is known to the sample (10 millionths of a second at 100,000 samples a second) on the mics' own clock. The Heltec
// reads the GPS's text and says which second it is ('G' lines). Counting samples between pulses also shows how far
// this board's clock is off, so a time inside a second is worked out with the real length of that second.
#pragma once
#include <stdint.h>

namespace ears {

class PulseClock {
 public:
  explicit PulseClock(double nominalFs = 100000) : fs(nominalFs) {}
  // from the sampling interrupt: the pulse's rising edge was first seen in this sample
  // (a pulse more than a second and a half after the one before means one was missed: times stop until the Heltec has
  // named the second three times again, so a count that is one behind can't put a hit in the wrong second)
  void pulse(uint32_t frame) {
    if (count && (uint32_t)(frame - pf[(count - 1) & 3]) > (uint32_t)(fs * 1.5)) gapped = true;
    pf[count & 3] = frame;
    count = count + 1;
  }
  // from the main program: a 'G' line says the latest pulse started this UTC second of the day
  void second(uint32_t utcSecOfDay, bool fix);
  // the GPS time of a moment given as a sample number plus a fraction of a sample. False = can't say: no fix, no
  // 'G' line lately, a pulse missed, or the moment is before the oldest pulse still remembered.
  bool stamp(uint32_t frame, double fraction, uint32_t &utcSecOfDay, uint32_t &usIntoSec) const;
  uint32_t pulses() const { return count; }
  uint32_t lastPulseFrame() const { return count ? pf[(count - 1) & 3] : 0; }
  double samplesPerSecond() const;         // measured between the last two pulses; the nominal rate until then
  void setNominal(double f) { fs = f; }

 private:
  double fs;
  volatile uint32_t pf[4] = {0, 0, 0, 0};  // the sample each of the last four pulses was first seen in
  volatile uint32_t count = 0;             // pulses seen since power-on
  int32_t offs[5];                         // recent "second minus pulse number" readings (a line read late reads low)
  int nOffs = 0, iOffs = 0;
  int32_t offset = 0;                      // the one in use
  bool have = false;                       // three readings in a row since the fix or since a missed pulse
  volatile bool gapped = false;            // a pulse was missed since the readings were last cleared
  uint32_t lineAt = 0;                     // the pulse count when the last good line came
};

}  // namespace ears
