// SNAPR ears: from one recording to a hit. Plain C++ (no Arduino), tested on the Mac (test/hit_test.cpp).
//
// For each mic: where the crack starts (onset.cpp). Then the same rules as the first target box, in the same order:
// fewer than 3 mics = not a shot; the sound stays past the old trigger level too long = a muzzle blast or other noise;
// then the hit math (solver.cpp, the first box's own); it must settle; it must be inside the distance limit.
#pragma once
#include <stdint.h>
#include "onset.h"
#include "solver.h"
#include "link.h"

namespace ears {

static const float CRACK_MAX_PULSE_US = 400;   // a crack is short; a blast is long (the first box's rule; TUNE)

struct HitSetup {
  double fs;                    // samples a second
  double pairGapUs;             // mics 3 and 4 are read this long after 1 and 2
  int trigCounts;               // the old trigger level, counts from rest
  snaprlink::Config cfg;        // the settings from the Heltec
};

enum Verdict { V_FEW, V_BLAST, V_NOFIT, V_FAR, V_HIT };

struct HitWork {
  Onset o[4];
  float us[4];                  // each mic's crack start, us from the start of the recording (-1 = none)
  float pulseUs[4];             // how long its sound stayed past the old trigger level
  int n;                        // mics with a crack
  float earliestUs;
  float pulse;                  // the middle one of pulseUs
  snapr::SolveResult r;
  double distFt;                // how far from the frame's middle
  double crossUs;               // when the bullet crossed the mic plane, us from the start of the recording
  bool clipped;                 // a mic ran off the scale
  Verdict v;
};

void micXY(const snaprlink::Config &c, double out[4][2]);   // meters, mic 1-4
// mic[i]: n samples of mic i+1 (12-bit). The first `quiet` samples are before the bang.
HitWork workOut(const uint16_t *const mic[4], int n, int quiet, const HitSetup &s, double leanDeg);
// the hit line's fields that come from the recording (the tilt, the GPS time, n and the flags' other bits are added
// by the caller)
void fill(const HitWork &w, snaprlink::Hit &h);
const char *verdictText(Verdict v);

// A made-up recording of a bullet through (xM, yM): what the four mics would put out, with a little noise. For the
// `test` command and the Mac test: the whole chain from samples to hit, without a gun.
void synth(uint16_t *const mic[4], int n, int pre, const HitSetup &s, double xM, double yM, double leanDeg,
           double ampCounts, uint32_t seed);

}  // namespace ears
