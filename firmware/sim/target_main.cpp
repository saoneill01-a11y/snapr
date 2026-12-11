// SNAPR shot simulator: builds the real SnaprTarget/SnaprTarget.ino unchanged, inside namespace tgt (so the two programs can share one Mac program).
#include "fake/fake.h"
namespace tgt {
HardwareSerial Serial("usb"), Serial1("gps");
#include "../SnaprTarget/SnaprTarget.ino"
}  // namespace tgt
