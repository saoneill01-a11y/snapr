// Mac test of the firmware solver against made-up shots (exact and noisy), same cases as docs/sim.
// Build and run:  c++ -O2 -std=c++17 -I.. ../solver.cpp solver_test.cpp -o /tmp/solver_test && /tmp/solver_test
#include "solver.h"
#include <cmath>
#include <cstdio>
#include <random>
#include <vector>
#include <algorithm>
using namespace snapr;

int main() {
  const double IN = 0.0254, FT = 0.3048;
  double W = 3 * FT;
  double mic[4][2] = {{-W / 2, W / 2}, {W / 2, W / 2}, {-W / 2, -W / 2}, {W / 2, -W / 2}};
  double c = speedOfSound(15), v = 2600 * 0.3048;
  int fails = 0;
  // 1. exact times: must come back exactly, straight on and with a 3 deg lean entered, 4 and 3 mics
  double pts[][2] = {{0, 0}, {4, 2}, {-5, 5.5}, {17, -17.5}, {24, 0}, {60, 12}, {-90, -40}};
  for (double lean : {0.0, 3.0}) {
    Vec3 d = bulletDirection(lean, 0, 0);
    for (auto &p : pts) {
      for (int n : {4, 3}) {
        double t[4];
        arrivalTimes(mic, 4, p[0] * IN, p[1] * IN, 0.123, c, v, d, t);
        SolveInput in{};
        in.n = n; in.c = c; in.v = v; in.d = d;
        for (int i = 0; i < n; i++) { in.mic[i][0] = mic[i][0]; in.mic[i][1] = mic[i][1]; in.t[i] = t[i]; }
        SolveResult r = solve(in);
        double e = std::hypot(r.x - p[0] * IN, r.y - p[1] * IN) / IN;
        bool bad = !r.ok || e > 0.001;
        fails += bad;
        printf("%s lean %.0f, %d mics, hit (%6.1f, %6.1f) in: got (%8.4f, %8.4f)  err %.5f in  rms %.3f us  it %d\n",
               bad ? "FAIL" : "ok  ", lean, n, p[0], p[1], r.x / IN, r.y / IN, e, r.rmsUs, r.iterations);
      }
    }
  }
  // 2. noisy shots (2 us timing noise, 1.5 mm mic place): 95 % error on paper, like docs/hit_math.md
  std::mt19937 rng(1);
  std::normal_distribution<double> nt(0, 2e-6), np(0, 1.5e-3);
  for (auto &p : pts) {
    std::vector<double> errs;
    for (int k = 0; k < 400; k++) {
      double m2[4][2], t[4];
      for (int i = 0; i < 4; i++) { m2[i][0] = mic[i][0] + np(rng); m2[i][1] = mic[i][1] + np(rng); }
      arrivalTimes(m2, 4, p[0] * IN, p[1] * IN, 0, c, v, bulletDirection(0, 0, 0), t);
      SolveInput in{};
      in.n = 4; in.c = c; in.v = v; in.d = bulletDirection(0, 0, 0);
      for (int i = 0; i < 4; i++) { in.mic[i][0] = mic[i][0]; in.mic[i][1] = mic[i][1]; in.t[i] = t[i] + nt(rng); }
      SolveResult r = solve(in);
      errs.push_back(std::hypot(r.x - p[0] * IN, r.y - p[1] * IN) / IN);
    }
    std::sort(errs.begin(), errs.end());
    printf("noisy, hit (%6.1f, %6.1f) in: 95 %% within %.3f in\n", p[0], p[1], errs[errs.size() * 95 / 100]);
  }
  printf(fails ? "\n%d FAILED\n" : "\nall exact cases passed\n", fails);
  return fails != 0;
}
