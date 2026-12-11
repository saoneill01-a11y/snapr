// SNAPR shot simulator: builds the real SnaprTarget/gps.cpp unchanged, inside namespace tgt (so the two programs can share one Mac program).
#include "fake/fake.h"
namespace tgt {
extern HardwareSerial Serial, Serial1;
#include "../SnaprTarget/gps.cpp"
}  // namespace tgt
