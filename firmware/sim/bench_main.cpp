// SNAPR shot simulator: builds the real SnaprBench/SnaprBench.ino unchanged, inside namespace bnch (so the two programs can share one Mac program).
#include "fake/fake.h"
namespace bnch {
HardwareSerial Serial("usb"), Serial1("gps");
#include "../SnaprBench/SnaprBench.ino"
}  // namespace bnch
