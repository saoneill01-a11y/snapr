// SNAPR (same file in SnaprTarget and SnaprBench): GPS (L76K on the Heltec V4). Time: the PPS edge is timed by the
// capture hardware (capture.cpp); here we read the NMEA text to know which UTC second each PPS edge started.
// Position (Dec 13): each box averages its fixes minute by minute (UTC minutes); the target sends its minutes to the
// bench, which compares the SAME minutes from both boxes for the distance between them (the GPS error both boxes
// share cancels out). design.md "GPS distance to the target".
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

// the latest position fix (GGA)
struct GpsPos { bool ok; double lat, lon; float altM, hdop; uint8_t quality, sats; };
GpsPos gpsPos();
// one UTC minute's average position (fixes with HDOP <= GPS_MAX_HDOP only; a minute needs GPS_MIN_FIXES of them)
struct GpsMin { uint16_t minute; uint8_t n; double lat, lon; float altM; };
static const float GPS_MAX_HDOP = 2.5f;
static const int GPS_MIN_FIXES = 20;
static const float GPS_MOVED_M = 20;   // a minute this far from the one before: the box was moved, start again
static const int GPS_KEEP_MIN = 16;
int gpsMinutes(GpsMin *out, int max);   // completed minutes, newest first; returns how many
void gpsOffsetM(double lat, double lon, double fromLat, double fromLon, float &northM, float &eastM);
float gpsMeters(const GpsMin &a, const GpsMin &b);
