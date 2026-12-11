// SNAPR bench: timing the bench mic and the GPS PPS with the S3's capture hardware (one MCPWM group, 80 MHz).
#pragma once
#include <Arduino.h>

struct ShotTimes {
  uint32_t ticks;          // start edge (the bang arrives), timer ticks
  float pulseUs;           // how long the comparator pulse lasted (0 = still on when the window closed)
  int64_t atUs;            // esp_timer time of the edge
  uint32_t ppsTicks;       // last GPS PPS edge, same timer (valid if ppsCount > 0)
  uint32_t ppsCount;
};

bool captureBegin();
bool captureEventReady();
void captureTake(ShotTimes &out);
void captureRearm();
uint32_t captureTicksPerUs();
uint32_t capturePpsCount();
bool captureRestBad();     // the mic's comparator is in its bang state at rest (level too close to rest)
// Crack UP (default): pot ABOVE rest, output rests HIGH, goes LOW on a bang. DOWN: pot BELOW rest, rests LOW, goes HIGH.
void captureSetDown(bool down);
bool captureDown();
