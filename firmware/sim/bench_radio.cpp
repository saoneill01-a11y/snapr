// SNAPR shot simulator: builds the real SnaprBench/radio.cpp unchanged, inside namespace bnch (so the two programs can share one Mac program).
#include "fake/fake.h"
namespace bnch {
extern HardwareSerial Serial, Serial1;
#include "../SnaprBench/radio.cpp"
}  // namespace bnch
