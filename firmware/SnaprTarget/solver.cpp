// SNAPR hit solver. See solver.h.
#include "solver.h"
#include <math.h>

namespace snapr {

static const double DEG = 3.14159265358979323846 / 180.0;

double speedOfSound(double tempC) { return 331.3 * sqrt(1.0 + tempC / 273.15); }

double kOf(double c, double v) {
  double a = 1.0 / (c * c) - 1.0 / (v * v);
  return a > 0 ? sqrt(a) : 0;   // v <= c: subsonic, no shock wave
}

Vec3 bulletDirection(double leanDeg, double descentDeg, double turnDeg) {
  // Frame leaning back by `lean` and a bullet coming down by `descent` act on the same axis.
  double dx = -tan(turnDeg * DEG), dy = tan((leanDeg - descentDeg) * DEG), dz = -1.0;
  double n = sqrt(dx * dx + dy * dy + dz * dz);
  return {dx / n, dy / n, dz / n};
}

// distance downrange (s) and from the path (rho) of mic (mx, my, 0) for a path through (hx, hy, 0) along d
static inline void geom(double mx, double my, double hx, double hy, const Vec3 &d, double &s, double &rho,
                        double &px, double &py, double &pz) {
  double rx = mx - hx, ry = my - hy;           // rz = 0
  s = rx * d.x + ry * d.y;
  px = rx - s * d.x; py = ry - s * d.y; pz = -s * d.z;   // perpendicular part
  rho = sqrt(px * px + py * py + pz * pz);
  if (rho < 1e-6) rho = 1e-6;
}

void arrivalTimes(const double mic[][2], int n, double hx, double hy, double t0, double c, double v, Vec3 d,
                  double out[]) {
  double k = kOf(c, v);
  for (int i = 0; i < n; i++) {
    double s, rho, px, py, pz;
    geom(mic[i][0], mic[i][1], hx, hy, d, s, rho, px, py, pz);
    out[i] = t0 + s / v + rho * k;
  }
}

// Solve the 3 x 3 system A p = g (Gaussian elimination with pivoting). Returns false if singular.
static bool solve3(double A[3][3], double g[3], double p[3]) {
  int idx[3] = {0, 1, 2};
  for (int c = 0; c < 3; c++) {
    int best = c;
    for (int r = c + 1; r < 3; r++)
      if (fabs(A[idx[r]][c]) > fabs(A[idx[best]][c])) best = r;
    int tmp = idx[c]; idx[c] = idx[best]; idx[best] = tmp;
    double piv = A[idx[c]][c];
    if (fabs(piv) < 1e-30) return false;
    for (int r = c + 1; r < 3; r++) {
      double f = A[idx[r]][c] / piv;
      for (int j = c; j < 3; j++) A[idx[r]][j] -= f * A[idx[c]][j];
      g[idx[r]] -= f * g[idx[c]];
    }
  }
  for (int c = 2; c >= 0; c--) {
    double sum = g[idx[c]];
    for (int j = c + 1; j < 3; j++) sum -= A[idx[c]][j] * p[j];
    p[c] = sum / A[idx[c]][c];
  }
  return true;
}

// Sum of squared misfits for a hit point, with t0 chosen best (the mean).
static double misfit(const SolveInput &in, double k, const double tt[], double hx, double hy, double *t0out) {
  double pred[4], mean = 0;
  for (int i = 0; i < in.n; i++) {
    double s, rho, px, py, pz;
    geom(in.mic[i][0], in.mic[i][1], hx, hy, in.d, s, rho, px, py, pz);
    pred[i] = s / in.v + rho * k;
    mean += tt[i] - pred[i];
  }
  mean /= in.n;
  double ss = 0;
  for (int i = 0; i < in.n; i++) {
    double r = tt[i] - pred[i] - mean;
    ss += r * r;
  }
  if (t0out) *t0out = mean;
  return ss;
}

// Same as misfit(), in float: the S3 has a float unit but does doubles in software, so the 6561-point grid
// start search runs ~10x faster this way (a few ms).
static float misfitF(const SolveInput &in, float k, const float tt[], float hx, float hy) {
  float pred[4], mean = 0;
  float dx = (float)in.d.x, dy = (float)in.d.y, dz = (float)in.d.z, iv = 1.0f / (float)in.v;
  for (int i = 0; i < in.n; i++) {
    float rx = (float)in.mic[i][0] - hx, ry = (float)in.mic[i][1] - hy;
    float s = rx * dx + ry * dy;
    float px = rx - s * dx, py = ry - s * dy, pz = -s * dz;
    pred[i] = s * iv + sqrtf(px * px + py * py + pz * pz) * k;
    mean += tt[i] - pred[i];
  }
  mean /= in.n;
  float ss = 0;
  for (int i = 0; i < in.n; i++) {
    float r = tt[i] - pred[i] - mean;
    ss += r * r;
  }
  return ss;
}

// Damped Gauss-Newton (Levenberg-Marquardt) from (sx, sy). Returns the iterations used; p = (x, y, t0).
static int polish(const SolveInput &in, double k, const double tt[], double sx, double sy, double p[3], bool &ok) {
  p[0] = sx; p[1] = sy;
  double cost = misfit(in, k, tt, p[0], p[1], &p[2]);
  double lam = 1e-3;
  ok = false;
  int it;
  for (it = 0; it < 40; it++) {
    double A[3][3] = {{0}}, g[3] = {0};
    for (int i = 0; i < in.n; i++) {
      double s, rho, px, py, pz;
      geom(in.mic[i][0], in.mic[i][1], p[0], p[1], in.d, s, rho, px, py, pz);
      double r = tt[i] - (p[2] + s / in.v + rho * k);
      double J[3];
      const double ex[2][2] = {{1, 0}, {0, 1}};
      for (int j = 0; j < 2; j++) {                       // moving the hit point by e (x or y)
        double ed = ex[j][0] * in.d.x + ex[j][1] * in.d.y;   // e . d
        double dex = -(ex[j][0] - ed * in.d.x), dey = -(ex[j][1] - ed * in.d.y), dez = ed * in.d.z;
        J[j] = -ed / in.v + k * (px * dex + py * dey + pz * dez) / rho;
      }
      J[2] = 1.0;
      for (int a = 0; a < 3; a++) {
        g[a] += J[a] * r;
        for (int b = 0; b < 3; b++) A[a][b] += J[a] * J[b];
      }
    }
    for (int a = 0; a < 3; a++) A[a][a] *= (1.0 + lam);
    A[2][2] += 1e-18;
    double step[3];
    if (!solve3(A, g, step)) break;
    double len = sqrt(step[0] * step[0] + step[1] * step[1]);
    if (len > 0.5) { step[0] *= 0.5 / len; step[1] *= 0.5 / len; }   // at most 0.5 m a step: no running away
    double qx = p[0] + step[0], qy = p[1] + step[1], t0q;
    double cq = misfit(in, k, tt, qx, qy, &t0q);
    if (cq <= cost) {
      p[0] = qx; p[1] = qy; p[2] = t0q; cost = cq;
      lam *= 0.3;
      if (len < 1e-7) { ok = true; break; }
    } else {
      lam *= 10;
      if (lam > 1e6) { ok = true; break; }   // can't improve: at the minimum
    }
  }
  return it;
}

SolveResult solve(const SolveInput &in) {
  SolveResult res = {false, 0, 0, 0, 0, 0};
  if (in.n < 3 || in.n > 4) return res;
  double k = kOf(in.c, in.v);
  if (k <= 0) return res;

  // work in small numbers: times relative to the earliest
  double tref = in.t[0];
  for (int i = 1; i < in.n; i++) if (in.t[i] < tref) tref = in.t[i];
  double tt[4];
  for (int i = 0; i < in.n; i++) tt[i] = in.t[i] - tref;

  // 1. Start points: a coarse grid +/- 4 m in 0.1 m steps; keep the best few (not next to each other).
  //    Hits within ~2 in of a mic sit on a sharp crease in the fit, and the grid's best point can be on the
  //    wrong side of it, so each mic's own spot (nudged toward the frame) is also tried as a start.
  float ttf[4];
  for (int i = 0; i < in.n; i++) ttf[i] = (float)tt[i];
  const int NB = 4;
  float bestSS[NB];
  float bestX[NB], bestY[NB];
  for (int b = 0; b < NB; b++) { bestSS[b] = 3.4e38f; bestX[b] = bestY[b] = 0; }
  for (int iy = -40; iy <= 40; iy++) {
    for (int ix = -40; ix <= 40; ix++) {
      float hx = ix * 0.1f, hy = iy * 0.1f;
      float ss = misfitF(in, (float)k, ttf, hx, hy);
      if (ss >= bestSS[NB - 1]) continue;
      // replace a near neighbour if it is worse, else insert in order
      int slot = -1;
      for (int b = 0; b < NB; b++)
        if (fabsf(bestX[b] - hx) < 0.25f && fabsf(bestY[b] - hy) < 0.25f && bestSS[b] < 3e38f) { slot = b; break; }
      if (slot >= 0) {
        if (ss >= bestSS[slot]) continue;
        for (int b = slot; b < NB - 1; b++) { bestSS[b] = bestSS[b + 1]; bestX[b] = bestX[b + 1]; bestY[b] = bestY[b + 1]; }
        bestSS[NB - 1] = 3.4e38f;
      }
      int pos = NB - 1;
      while (pos > 0 && bestSS[pos - 1] > ss) {
        bestSS[pos] = bestSS[pos - 1]; bestX[pos] = bestX[pos - 1]; bestY[pos] = bestY[pos - 1];
        pos--;
      }
      bestSS[pos] = ss; bestX[pos] = hx; bestY[pos] = hy;
    }
  }
  double cx = 0, cy = 0;
  for (int i = 0; i < in.n; i++) { cx += in.mic[i][0] / in.n; cy += in.mic[i][1] / in.n; }
  double starts[NB + 4][2];
  int ns = 0;
  for (int b = 0; b < NB; b++) if (bestSS[b] < 3e38f) { starts[ns][0] = bestX[b]; starts[ns][1] = bestY[b]; ns++; }
  for (int i = 0; i < in.n; i++) {
    double dx = cx - in.mic[i][0], dy = cy - in.mic[i][1], L = sqrt(dx * dx + dy * dy) + 1e-9;
    starts[ns][0] = in.mic[i][0] + 0.01 * dx / L;
    starts[ns][1] = in.mic[i][1] + 0.01 * dy / L;
    ns++;
  }

  // 2. Polish each start with damped Gauss-Newton on (x, y, t0).
  double fx[NB + 4], fy[NB + 4], ft0[NB + 4], frms[NB + 4];
  int fit[NB + 4];
  bool fok[NB + 4];
  double bestRms = 1e300;
  for (int st = 0; st < ns; st++) {
    double p[3];
    fit[st] = polish(in, k, tt, starts[st][0], starts[st][1], p, fok[st]);
    double t0;
    double cost = misfit(in, k, tt, p[0], p[1], &t0);
    fx[st] = p[0]; fy[st] = p[1]; ft0[st] = t0; frms[st] = sqrt(cost / in.n) * 1e6;
    if (frms[st] < bestRms) bestRms = frms[st];
  }
  // 3. Keep the best fit. If two answers fit about equally well (always possible with 3 mics for a far miss:
  //    the times then fit a near point and a far one), take the one nearer the frame centre.
  double tol = bestRms + 0.5;
  double bestD = 1e300;
  for (int st = 0; st < ns; st++) {
    if (frms[st] > tol) continue;
    double dd = (fx[st] - cx) * (fx[st] - cx) + (fy[st] - cy) * (fy[st] - cy);
    if (dd < bestD) {
      bestD = dd;
      res.x = fx[st]; res.y = fy[st]; res.t0 = ft0[st] + tref; res.rmsUs = frms[st];
      res.iterations = fit[st]; res.ok = fok[st] || frms[st] < 2.0;
    }
  }
  return res;
}

}  // namespace snapr
