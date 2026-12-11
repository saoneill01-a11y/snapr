// SNAPR shot simulator: builds the real SnaprBench/capture.cpp unchanged, inside namespace bnch (so the two programs can share one Mac program).
#include "fake/fake.h"
namespace bnch {
extern HardwareSerial Serial, Serial1;
#include "../SnaprBench/capture.cpp"
}  // namespace bnch
