// SNAPR (same file in SnaprTarget and SnaprBench): GPS (L76K on the Heltec V4) for time only. The PPS edge is timed by the capture hardware
// (capture.cpp); here we read the NMEA text to know which UTC second each PPS edge started.
#pragma once
#include <Arduino.h>

struct GpsTime {
  bool fix;              // the GPS has a time fix
  uint32_t utcSecOfDay;  // UTC second of the day that the latest PPS edge started
  uint32_t ppsCount;     // capture's PPS count when that second was read
  uint8_t sats;
};

void gpsBegin();
void gpsPoll();          // call often from loop(): reads the serial text
GpsTime gpsTime();
// For checking the GPS on USB: bytes received since power-on, good NMEA lines, satellites it can see (all
// systems, before a fix) and PPS pulses counted.
struct GpsDiag { uint32_t bytes, lines; uint8_t inView; };
GpsDiag gpsDiag();
