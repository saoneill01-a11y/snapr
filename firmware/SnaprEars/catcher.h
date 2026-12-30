// SNAPR ears: catching bangs without ever stopping to listen. Plain C++ (no Arduino), so it also builds on the Mac for
// tests (test/catcher_test.cpp).
//
// Every sample goes into a ring (the last 164 ms). When a mic leaves its rest level, a recording starts in a free slot
// of memory: 3 ms from before (copied out of the ring a little at a time) and 15 ms after. If the mics are still loud
// when a slot is full, the recording simply runs on into the next slot with no gap, for as long as it stays loud: so a
// second bang inside the ringing of the first is recorded too. The moment the mics have been quiet for 5 ms it is ready
// for the next bang. The rest of the program (finding the crack, USB, the card) empties the slots in its own time; a
// slow card only means some recordings aren't saved, never that a bang isn't heard.
#pragma once
#include <stdint.h>

namespace ears {

static const int RING = 16384;             // samples kept while waiting (a power of 2): 164 ms at 100,000 a second
static const int PRE = 300;                // kept from before the trigger: 3 ms
static const int POST = 1500;              // and after it: 15 ms (the first target box's window was 8 ms)
static const int NEV = PRE + POST;         // samples in one slot
static const int NSLOT = 16;               // slots: 16 x 18 ms = 288 ms of sound waiting to be looked at

static const uint16_t TAG_RADIO = 0x8000;  // in mic 1's sample: the Heltec's radio was sending
static const uint16_t TAG_PULSE = 0x4000;  // in mic 1's sample: the GPS's pulse was high
static const uint16_t SAMPLE_MASK = 0x0FFF;

struct Slot {
  uint16_t s[NEV][4];        // the samples, 4 mics each
  uint32_t firstFrame;       // which sample since start-up s[0] is
  uint32_t event;            // which bang; the parts of one bang share it
  uint16_t part;             // 0 = where the bang starts; 1, 2, ... = what followed it with no gap
  int8_t trigMic;            // the mic that set it off (0-3), -1 = the rec command
  uint8_t more;              // 1 = the next part follows this one with no gap
};

struct Catcher {
  // the memory, given by the program (so it can sit wherever there is room)
  uint16_t (*ring)[4] = nullptr;           // RING entries
  Slot *slots = nullptr;                   // NSLOT entries
  // settings
  volatile int trigCounts = 273;           // how far from rest sets a recording off (0.22 V)
  uint32_t quietFrames = 500;              // this long with no mic past that level = the bang is over (5 ms)
  uint32_t maxFrames = 30000;              // one bang's recording runs on at most this long (300 ms) ...
  uint32_t settleFrames = 10000;           // ... then the rest levels get this long to catch up (a steady noise, a mic pulled out)
  // what the rest of the program reads
  volatile uint32_t frameNo = 0;           // samples taken since start-up
  volatile uint32_t wr = 0, rd = 0;        // slots filled / slots given back
  volatile uint32_t events = 0;            // bangs caught
  volatile uint32_t missed = 0;            // bangs that found no free slot (the program fell too far behind)
  volatile uint32_t cut = 0;               // recordings that stopped while still loud, for the same reason
  volatile uint32_t longNoise = 0;         // times a recording ran the whole maxFrames
  volatile int32_t restQ8[4] = {0, 0, 0, 0};   // each mic's rest level, counts x 256 (follows slowly while not recording)
  volatile bool armed = false;             // false: samples go into the ring, nothing is recorded
  volatile bool forceNow = false;          // record now, without a bang (the rec command)

  // one sample of all four mics (12-bit); call it from the sampling interrupt. Returns 1 on the sample that starts
  // a bang. `tag` is kept in the spare top bits of mic 1's sample (TAG_ bits below): it rides along into the
  // recording and plays no part in the trigger.
  int feed(const uint16_t x[4], uint16_t tag = 0);

  // for the main program: the oldest slot that is full, and giving it back
  int waiting() const { return (int)(wr - rd); }
  const Slot &front() const { return slots[rd % NSLOT]; }
  void pop() { rd = rd + 1; }
  bool recording() const { return state == CAPTURING; }

 private:
  enum { IDLE, CAPTURING, WAIT_QUIET, SETTLE };
  volatile int state = IDLE;
  Slot *cur = nullptr;
  int idx = 0, preDone = 0;
  uint32_t lastLoud = 0, bangFrom = 0, stateFrom = 0, lastMissed = 0;
  bool anyMissed = false;
  void finish(uint32_t f);
};

// Card too slow to keep up? Then some recordings are not saved. The start of a bang is kept longest; what followed it
// (the ringing) is given up first. `waiting` counts the slot being decided on.
inline bool worthSaving(int part, int waiting) { return part == 0 ? waiting <= NSLOT - 4 : waiting <= 4; }

}  // namespace ears
