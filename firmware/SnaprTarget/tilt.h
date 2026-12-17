// SNAPR target: frame lean from the GY-521 (MPU-6050) in the box.
// Read ~500 times a second in its own task. Accelerometer + gyro are blended (complementary filter):
// the accelerometer alone reads the frame's swinging as tilt, the gyro alone drifts; together they track the
// lean while the frame sways in the wind. A short history lets each shot use the tilt at its own instant.
#pragma once
#include <Arduino.h>

struct Tilt {
  bool ok;          // sensor present and zeroed
  float leanDeg;    // + = frame top leans back (away from the shooter)
  float rollDeg;    // + = frame turned clockwise in its own plane, as the shooter sees it
  float swayDeg;    // how much the lean moved (max - min) over the last 4 s
  float tempC;      // the sensor chip's own temperature (inside the box: NOT the air temperature)
};

bool tiltBegin();
Tilt tiltAt(int64_t whenUs);   // tilt at that esp_timer time (nearest sample in the last ~0.5 s)
Tilt tiltNow();
bool tiltZero();               // frame is plumb right now: remember "up" (saved to flash)
bool tiltTipped();             // frame is tipped straight back right now: remember which way the box faces (saved)
bool tiltPresent();
