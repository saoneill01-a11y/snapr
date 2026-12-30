// SNAPR ears: the frame's lean from the GY-521 (MPU-6050), on the Teensy's third I2C port (SCL 24, SDA 25).
// The same sums as the first target box (tilt_math.h is its own file): accelerometer and gyro blended, a short
// history so each shot uses the tilt at its own instant. The zero ("this is plumb") and the facing ("this way is
// the shooter") are kept in the Teensy's own memory, because the sensor is on the Teensy.
#pragma once
#include <Arduino.h>

struct TiltNow {
  bool found;       // the sensor answers
  bool zeroed;      // "this is plumb" has been set
  bool faced;       // it has learned which way the box faces
  float leanDeg;    // + = frame top leans back (away from the shooter)
  float rollDeg;    // + = frame turned clockwise in its own plane, as the shooter sees it
  float swayDeg;    // how much the lean moved (max - min) over the last 4 s
  float chipTempC;  // the sensor chip's own temperature (inside the box: NOT the air temperature)
};

bool tiltBegin();                 // looks for the sensor and measures the gyro's rest for 1 s (frame must be still)
void tiltPoll(uint32_t frame);    // call every time round the loop with the current sample number: reads 200 times a second
TiltNow tiltAt(uint32_t frame);   // the tilt nearest that sample (the last 0.6 s are kept)
TiltNow tiltLatest();
bool tiltZero(uint32_t (*frameNow)());     // frame is plumb right now (takes 0.5 s)
bool tiltTipped(uint32_t (*frameNow)());   // frame is tipped straight back right now
