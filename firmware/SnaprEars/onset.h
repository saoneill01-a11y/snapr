// SNAPR ears: where in one mic's recording the crack starts. Plain C++ (no Arduino), so it also builds on the Mac for
// tests (test/onset_test.cpp).
//
// The comparator in the first target box timed the FIRST moment a mic's signal left its rest level by a little. On the
// first range day (Dec 27, 2026) something quieter got there ahead of the crack. With the whole sound recorded, the crack
// is the big, steep move: this finds that one, and also says when the first small move was, so the two can be compared.
#pragma once
#include <stdint.h>

namespace ears {

struct Onset {
  bool found;       // a move big enough to be a bang
  float at;         // where the big move starts, in samples from the start of the recording (a fraction of a sample)
  float half;       // where it first reaches half of its largest size (less exact, for comparison)
  float first;      // where the signal first left rest by `smallCounts` (what a comparator would have timed); -1 = never
  int dir;          // +1: the big move went up, -1: down
  int size;         // its largest size, counts from rest
  float rest;       // the rest level, counts
  float noise;      // how much the signal wanders at rest, counts (rms)
  bool clipped;     // the signal hit the top or bottom of the scale
};

// x: n samples of one mic (12-bit, 0..4095). The first `quiet` samples are known to be before the bang.
// smallCounts: how far from rest counts as "left rest" for `first` (the old trigger level: 0.22 V is about 273 counts).
Onset findOnset(const uint16_t *x, int n, int quiet, int smallCounts);

}  // namespace ears
