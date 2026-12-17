// SNAPR shot simulator: a fake GY-521 for the target (the real tilt.cpp needs I2C and a FreeRTOS task).
// It reads the simulated frame's lean, measured from wherever it was when "zero" was done.
#include "fake/fake.h"
#include "sim.h"
namespace tgt {
extern HardwareSerial Serial, Serial1;
#include "../SnaprTarget/tilt.h"
#include "../SnaprTarget/config.h"
static double zeroLean = 0;
bool tiltBegin() { return sim::tiltFitted; }
bool tiltPresent() { return sim::tiltFitted; }
Tilt tiltAt(int64_t) {
  Tilt t = {false, 0, 0, 0, 24};
  if (!sim::tiltFitted) return t;
  t.leanDeg = (float)(sim::leanDeg - zeroLean);
  t.swayDeg = 0.1f;
  t.ok = settings.tiltZeroed;
  return t;
}
Tilt tiltNow() { return tiltAt(0); }
int tippedCalls = 0;
bool tiltTipped() { tippedCalls++; return sim::tiltFitted && settings.tiltZeroed; }
bool tiltZero() {
  if (!sim::tiltFitted) return false;
  delay(500);
  zeroLean = sim::leanDeg;
  settings.tiltZeroed = true;
  saveSettings();
  return true;
}
}  // namespace tgt
