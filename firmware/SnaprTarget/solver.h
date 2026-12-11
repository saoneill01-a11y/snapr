// SNAPR hit solver: four (or three) shock-wave arrival times -> where the bullet crossed the mic plane.
// Plain C++ (no Arduino), so it also builds on the Mac for tests (firmware/SnaprTarget/test/).
// Same maths as docs/sim/snapr_solve.py; see docs/hit_math.md.
//
// Frame coordinates, metres: x right, y up (as the shooter sees the frame), z toward the shooter.
// The bullet travels along d (mostly -z). Arrival time at a mic:
//   t = t0 + s/V + rho * k,   k = sqrt(1/c^2 - 1/V^2)
// s = mic's distance downrange along the path, rho = mic's distance from the path.
#pragma once
#include <stdint.h>

namespace snapr {

struct Vec3 { double x, y, z; };

struct SolveInput {
  int n;                 // number of mics with a time (3 or 4)
  double mic[4][2];      // mic x, y in metres (frame coordinates; mics in the z = 0 plane)
  double t[4];           // arrival times, seconds (any common zero)
  double c;              // speed of sound, m/s
  double v;              // bullet speed at the target, m/s
  Vec3 d;                // bullet direction (unit), frame coordinates; {0,0,-1} = straight on
};

struct SolveResult {
  bool ok;               // converged
  double x, y;           // hit point, metres
  double t0;             // when the bullet crossed the mic plane (same zero as the input times)
  double rmsUs;          // leftover misfit, microseconds (0 with 3 mics: nothing spare to check)
  int iterations;
};

double speedOfSound(double tempC);
double kOf(double c, double v);                       // seconds per metre from the path
Vec3 bulletDirection(double leanDeg, double descentDeg, double turnDeg);
// leanDeg: frame top leans back (away from the shooter), + ; descentDeg: bullet coming down, + ;
// turnDeg: frame turned so its right side is farther away, +.

// Exact arrival times for a made-up shot (tests and the "test" serial command).
void arrivalTimes(const double mic[][2], int n, double hx, double hy, double t0, double c, double v, Vec3 d,
                  double out[]);

SolveResult solve(const SolveInput &in);

}  // namespace snapr
