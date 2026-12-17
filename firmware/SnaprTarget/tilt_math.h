// SNAPR target: the lean and roll sums, on their own so they can be tested on the Mac (test/tilt_test.cpp).
// All vectors are in the sensor's axes. y = the frame's "up" when plumb (from ZERO), normal = the way to the shooter.
#pragma once
#include <math.h>

static const float TILT_RAD = 57.29578f;

inline void tiltNorm(float v[3]) {
  float n = sqrtf(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]);
  if (n > 1e-6f) { v[0] /= n; v[1] /= n; v[2] /= n; }
}

// lean: + = top back, away from the shooter. roll: + = clockwise as the shooter sees it. Degrees.
inline void tiltAngles(const float up[3], const float y[3], const float normal[3], float &lean, float &roll) {
  float z[3] = {normal[0], normal[1], normal[2]};
  float d = z[0] * y[0] + z[1] * y[1] + z[2] * y[2];
  for (int i = 0; i < 3; i++) z[i] -= d * y[i];
  tiltNorm(z);
  float x[3] = {y[1] * z[2] - y[2] * z[1], y[2] * z[0] - y[0] * z[2], y[0] * z[1] - y[1] * z[0]};   // y cross z
  float uz = up[0] * z[0] + up[1] * z[1] + up[2] * z[2];
  float ux = up[0] * x[0] + up[1] * x[1] + up[2] * x[2];
  float uy = up[0] * y[0] + up[1] * y[1] + up[2] * y[2];
  lean = asinf(fmaxf(-1, fminf(1, uz))) * TILT_RAD;      // top back: the frame's normal tips up
  roll = atan2f(-ux, uy) * TILT_RAD;                      // clockwise: the right side drops
}

// The frame is tipped straight back right now: "up" has swung toward the shooter, so that's the way the shooter is,
// however the box sits on its pipe. False (and nothing changed) when it isn't tipped 2 to 25 degrees.
inline bool tiltLearnNormal(const float up[3], const float y[3], float normal[3]) {
  float d = up[0] * y[0] + up[1] * y[1] + up[2] * y[2];
  float n[3] = {up[0] - d * y[0], up[1] - d * y[1], up[2] - d * y[2]};
  float tip = atan2f(sqrtf(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]), d) * TILT_RAD;
  if (!(tip >= 2 && tip <= 25)) return false;
  tiltNorm(n);
  for (int i = 0; i < 3; i++) normal[i] = n[i];
  return true;
}
