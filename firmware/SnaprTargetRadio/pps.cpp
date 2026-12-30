// SNAPR target box with a Teensy: counts the GPS's once-a-second pulses. See capture.h.
#include "capture.h"
#include "config.h"

static volatile uint32_t pulses = 0;

static void IRAM_ATTR onPulse() { pulses = pulses + 1; }

void ppsBegin() {
  pinMode(PIN_GPS_PPS, INPUT);       // the GPS drives it; the wire to the Teensy hangs on the same hole
  attachInterrupt(PIN_GPS_PPS, onPulse, RISING);
}

uint32_t capturePpsCount() { return pulses; }
