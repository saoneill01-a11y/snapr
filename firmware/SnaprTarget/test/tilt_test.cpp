// The lean and roll sums, and learning which way the box faces, for a box turned any way on its pipe.
// c++ -std=c++17 -O2 firmware/SnaprTarget/test/tilt_test.cpp -o /tmp/tilt_test && /tmp/tilt_test
#include "../tilt_math.h"
#include <cstdio>
#include <cstdlib>
#include <initializer_list>
static int bad = 0;
static void check(const char *what, float got, float want, float tol) {
  if (!(fabsf(got - want) <= tol)) { printf("BAD %s: got %.3f, expected %.3f\n", what, got, want); bad++; }
}
struct V { float v[3]; };
static float D(float d) { return d / TILT_RAD; }
// sensor axes -> the box's turn on the pipe (about the vertical), plus a bit of crookedness; frame axes x right, y up, z to the shooter
static V toSensor(const float f[3], float turn, float crook) {
  float c = cosf(D(turn)), s = sinf(D(turn)), x = c * f[0] + s * f[2], z = -s * f[0] + c * f[2], y = f[1];
  float cc = cosf(D(crook)), cs = sinf(D(crook));
  return {{-z, cs * x + cc * y, cc * x - cs * y}};   // turn 0, crook 0: -X is toward the shooter, +Y up, +Z right
}
static V upWhen(float lean, float roll, float turn, float crook) {
  float f[3] = {-sinf(D(roll)) * cosf(D(lean)), cosf(D(roll)) * cosf(D(lean)), sinf(D(lean))};
  return toSensor(f, turn, crook);
}
int main() {
  float l, r;
  const float def[3] = {-1, 0, 0};
  {  // the default: a box flat behind the pipe
    V y = upWhen(0, 0, 0, 0), u = upWhen(3, -1.5f, 0, 0);
    tiltAngles(u.v, y.v, def, l, r); check("default lean", l, 3, .02f); check("default roll", r, -1.5f, .02f);
  }
  {  // Sean's box, Dec 16: a quarter turn; tipping back 3.5 deg read as roll, no lean
    V y = upWhen(0, 0, -90, 0), u = upWhen(3.5f, 0, -90, 0);
    tiltAngles(u.v, y.v, def, l, r); printf("quarter turn, not learned: lean %.2f, roll %.2f\n", l, r);
    check("quarter turn lean", l, 0, .05f); check("quarter turn |roll|", fabsf(r), 3.5f, .05f);
  }
  for (float turn = -180; turn < 180; turn += 15) for (float crook : {0.f, 7.4f, -5.f}) for (float tip : {2.2f, 3.5f, 15.f}) {
    V y = upWhen(0, 0, turn, crook), t = upWhen(tip, 0, turn, crook);
    float n[3] = {-1, 0, 0};
    if (!tiltLearnNormal(t.v, y.v, n)) { printf("BAD not learned at turn %.0f tip %.1f\n", turn, tip); bad++; continue; }
    for (float a : {-6.f, 0.f, 4.f}) for (float b : {-5.f, 0.f, 3.f}) {
      V u = upWhen(a, b, turn, crook); tiltAngles(u.v, y.v, n, l, r); check("lean", l, a, .05f); check("roll", r, b, .05f);
    }
    V y2 = upWhen(0.7f, -0.6f, turn, crook), u = upWhen(0.7f + 3, -0.6f, turn, crook);   // zeroed again later, a little different
    tiltAngles(u.v, y2.v, n, l, r); check("lean after a new zero", l, 3, .06f);
  }
  {  // not tipped, or far too much: nothing changes
    V y = upWhen(0, 0, 40, 0); float n[3] = {-1, 0, 0};
    for (float tip : {0.f, 1.5f, 40.f, 120.f}) { V u = upWhen(tip, 0, 40, 0); if (tiltLearnNormal(u.v, y.v, n) || n[0] != -1) { printf("BAD learned at tip %.1f\n", tip); bad++; } }
  }
  puts(bad ? "FAILED" : "ALL GOOD");
  return bad ? 1 : 0;
}
