// SNAPR target: timing the four comparator outputs with the S3's hardware capture (MCPWM, 80 MHz).
//
// An MCPWM group has 3 capture channels, so:
//   group 0: mic 1, mic 2, mic 3
//   group 1: mic 3 again (same pin), mic 4, GPS PPS
// Mic 3 is timed by both groups on every shot, which gives the exact offset between the two timers.
// Both timers run from the same clock, so the offset never drifts; the last good one is kept if mic 3 is out.
#pragma once
#include <Arduino.h>
#include "radio.h"   // PKT_EDGE_MAX

struct ShotTimes {
  uint8_t mask;            // bit i set: mic i+1 fired
  uint32_t ticks[4];       // start edge (crack arrives), group-0 timer ticks
  float pulseUs[4];        // how long the comparator pulse lasted (short = crack, long = blast), 0 if unknown
  uint32_t firstUs;        // esp_timer time of the first edge (for the tilt lookup)
  int64_t firstUs64;
  uint32_t ppsTicks;       // last GPS PPS edge, group-0 ticks (valid if ppsCount > 0)
  uint32_t ppsCount;
  bool offsetFresh;        // the group offset was measured on this shot
  // test mode "every crossing": each time a mic's signal crossed the trigger level inside the window, the first included
  uint8_t nEdges[4];                       // 0 with the mode off
  uint32_t edgeTicks[4][PKT_EDGE_MAX];     // each start, group-0 ticks
  float edgePulseUs[4][PKT_EDGE_MAX];      // how long it lasted; 0 = hadn't ended when the event was taken
};

bool captureBegin();
bool captureEventReady();            // the window after the first edge has passed
void captureTake(ShotTimes &out);    // copy the event out and stop listening (lockout)
void captureRearm();                 // listen again (call right after captureTake; ignores the next LOCKOUT_MS)
void captureRadioSent();             // call right after a packet went out: forgets the blip our own radio put on the mics
void captureRadioSending();          // call right before a packet goes out: mic edges from the transmitter switching on are thrown out
uint32_t captureOnBlips();           // how many were thrown out since power-on
// `radio` test: a list of every mic edge (heard or ignored) while it's on, and when the latest send started and ended
void captureEdgeLog(bool on);
int captureEdgeLogCount();
void captureEdgeLogGet(int i, int64_t &at, int &mic, bool &start);
void captureLastSend(int64_t &from, int64_t &end);
void captureListenSoon();            // the event just taken wasn't a likely bullet: end its lockout early (LOCKOUT_SHORT_MS)
uint32_t captureTicksPerUs();
uint8_t captureRestBad();            // bit i: mic i+1's comparator is in its crack state at rest (level too close to rest)
// Crack UP (default): pots set ABOVE rest, outputs rest HIGH and go LOW on a crack. Crack DOWN: pots set BELOW rest,
// outputs rest LOW and go HIGH. Same wiring either way: only the pot setting and the edge we time change.
void captureSetDown(bool down);
bool captureDown();
// Test mode (0.6.0): keep every crossing of each mic inside the window (up to PKT_EDGE_MAX), and always wait the whole
// window. For seeing whether frame noise comes ahead of the crack and whether the crack still shows behind it.
void captureSetAllEdges(bool on);
bool captureAllEdges();
uint32_t capturePpsCount();
