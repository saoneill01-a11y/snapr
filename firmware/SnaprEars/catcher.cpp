// SNAPR ears: catching bangs without ever stopping to listen. See catcher.h.
#include "catcher.h"
#if defined(ARDUINO)
#include <Arduino.h>
#else
#define FASTRUN
#endif

namespace ears {

static_assert((RING & (RING - 1)) == 0, "RING must be a power of 2");
static_assert(PRE <= POST, "the part before the trigger is copied while the part after it comes in");
static_assert(RING > 4 * NEV, "the ring must still hold the part before the trigger while it is copied");

FASTRUN int Catcher::feed(const uint16_t x[4], uint16_t tag) {
  const uint32_t f = frameNo;
  uint16_t *r = ring[f & (RING - 1)];
  bool loud = false;
  int who = -1;
  for (int i = 0; i < 4; i++) {
    r[i] = i ? x[i] : (uint16_t)(x[i] | tag);
    int32_t d = (int32_t)x[i] - (restQ8[i] >> 8);
    if (d < 0) d = -d;
    if (d > trigCounts && !loud) { loud = true; who = i; }
    if (state != CAPTURING) restQ8[i] = restQ8[i] + ((((int32_t)x[i] << 8) - restQ8[i]) >> 12);   // follows over ~40 ms
  }
  if (loud) lastLoud = f;
  int started = 0;
  switch (state) {
    case IDLE:
      if (!armed || f < (uint32_t)PRE || !(loud || forceNow)) break;
      if (wr - rd >= (uint32_t)NSLOT) {                  // nowhere to put it: count it once, not once a sample
        if (!anyMissed || f - lastMissed > 2000) { missed = missed + 1; anyMissed = true; }
        lastMissed = f;
        break;
      }
      cur = &slots[wr % NSLOT];
      cur->firstFrame = f - PRE;
      events = events + 1;
      cur->event = events;
      cur->part = 0;
      cur->trigMic = (int8_t)(forceNow ? -1 : who);
      cur->more = 0;
      forceNow = false;
      idx = PRE;
      preDone = 0;
      bangFrom = f;
      state = CAPTURING;
      started = 1;
      // this sample is the first of the part after the trigger
      [[fallthrough]];
    case CAPTURING: {
      uint16_t *d = cur->s[idx++];
      d[0] = (uint16_t)(x[0] | tag); d[1] = x[1]; d[2] = x[2]; d[3] = x[3];
      for (int k = 0; k < 2 && preDone < PRE; k++, preDone++) {     // the part before the trigger, two samples at a time
        const uint16_t *p = ring[(cur->firstFrame + preDone) & (RING - 1)];
        uint16_t *q = cur->s[preDone];
        q[0] = p[0]; q[1] = p[1]; q[2] = p[2]; q[3] = p[3];
      }
      if (idx >= NEV) finish(f);
      break;
    }
    case WAIT_QUIET:                                     // stopped while still loud: wait for quiet (or long enough)
      if (f - lastLoud >= quietFrames || f - stateFrom >= maxFrames) state = IDLE;
      break;
    case SETTLE:                                         // a noise that never stopped: let the rest levels catch up
      if (f - stateFrom >= settleFrames) state = IDLE;
      break;
  }
  frameNo = f + 1;
  return started;
}

// a slot is full: run on into the next one if it's still loud, else get ready for the next bang
FASTRUN void Catcher::finish(uint32_t f) {
  const bool stillLoud = f - lastLoud < quietFrames;
  const bool tooLong = f - bangFrom >= maxFrames;
  Slot *done = cur;
  if (stillLoud && !tooLong && wr + 1 - rd < (uint32_t)NSLOT) {
    done->more = 1;
    cur = &slots[(wr + 1) % NSLOT];
    cur->firstFrame = f + 1;
    cur->event = done->event;
    cur->part = (uint16_t)(done->part + 1);
    cur->trigMic = done->trigMic;
    cur->more = 0;
    idx = 0;
    preDone = PRE;
    wr = wr + 1;                                         // the full one is the main program's now
    return;
  }
  wr = wr + 1;
  stateFrom = f;
  if (stillLoud && tooLong) { longNoise = longNoise + 1; state = SETTLE; }
  else if (stillLoud) { cut = cut + 1; state = WAIT_QUIET; }
  else state = IDLE;
}

}  // namespace ears
