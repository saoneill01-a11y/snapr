// Mac test for turning the Teensy's hit line into the radio's hit packet:
//   c++ -std=c++17 -O1 -Ifake -I.. hitpacket_test.cpp ../hitpacket.cpp ../link.cpp -o /tmp/hp_test && /tmp/hp_test
// The packet must carry what the first box's handleEvent put in it, and "likely bullet" must come out the same way.
#include "hitpacket.h"
#include <cstdio>
#include <cstring>
using namespace snaprlink;

static int problems = 0;
#define CHECK(c, ...) do { if (!(c)) { problems++; printf("FAIL: "); printf(__VA_ARGS__); printf("\n"); } } while (0)

int main() {
  // Sean's frame: 610 x 914 mm
  const double mic[4][2] = {{-0.305, 0.457}, {0.305, 0.457}, {-0.305, -0.457}, {0.305, -0.457}};
  const float RMS = 15, MARGIN = 100;
  PktHit p;

  // a clean 4-mic hit near the middle, sent as a line and read back first, as on the wire
  Hit h = {7, 51, -76, 0x0F, 42, 1, -152, 34, 12, {0, 5310, 2104, 12999}, 260, 1, 43200, 123456, 0};
  char line[300];
  Reader r;
  Hit got = {};
  write(line, sizeof line, h);
  for (const char *c = line; *c; c++) if (r.feed(*c)) CHECK(read(r.line(), got), "the hit line didn't read back");
  memset(&p, 0, sizeof p);
  bool likely = hitToPacket(got, mic, RMS, MARGIN, p);
  CHECK(likely, "a clean hit near the middle isn't likely");
  CHECK(p.xMm == 51 && p.yMm == -76, "x, y: %d, %d", p.xMm, p.yMm);
  CHECK(p.flags == (0x0F | 0x40 | 0x80), "flags 0x%02X (expected all 4 mics, tilt used, GPS time)", p.flags);
  CHECK(p.rmsTenthUs == 42 && p.leanCdeg == -152 && p.rollCdeg == 34 && p.swayTenthDeg == 12 && p.pulseUs == 260, "fit, tilt or pulse wrong");
  CHECK(p.dtQuarterUs[0] == 0 && p.dtQuarterUs[1] == 5310 && p.dtQuarterUs[2] == 2104 && p.dtQuarterUs[3] == 12999, "mic times wrong");
  CHECK(p.utcSecOfDay == 43200 && p.usIntoSec == 123456, "GPS time wrong");

  // 3 mics (mic 3 missing): flagged, its time is "none", a 3-mic hit is never called a poor fit
  h.mask = 0x0B; h.dtQuarterUs[2] = -1; h.fitTenthUs = 0;
  memset(&p, 0, sizeof p);
  likely = hitToPacket(h, mic, RMS, MARGIN, p);
  CHECK(likely && (p.flags & 0x20) && !(p.flags & 0x10) && (p.flags & 0x0F) == 0x0B, "3-mic flags 0x%02X", p.flags);
  CHECK(p.dtQuarterUs[2] == 0xFFFF, "the missing mic's time is %u", p.dtQuarterUs[2]);

  // a poor fit on 4 mics: flagged and not likely; exactly at the limit is still good
  h.mask = 0x0F; h.dtQuarterUs[2] = 2104; h.fitTenthUs = 151;
  CHECK(!hitToPacket(h, mic, RMS, MARGIN, p) && (p.flags & 0x10), "fit 15.1 us should be poor and unlikely");
  h.fitTenthUs = 150;
  CHECK(hitToPacket(h, mic, RMS, MARGIN, p) && !(p.flags & 0x10), "fit 15.0 us should still be good");

  // outside the frame: likely up to 100 mm past the mics, not beyond (x: 305 + 100, y: 457 + 100)
  h.fitTenthUs = 20;
  h.xMm = 404; h.yMm = 0;  CHECK(hitToPacket(h, mic, RMS, MARGIN, p), "99 mm outside the mics sideways should be likely");
  h.xMm = 406;             CHECK(!hitToPacket(h, mic, RMS, MARGIN, p), "101 mm outside the mics sideways should not be likely");
  h.xMm = 0; h.yMm = -556; CHECK(hitToPacket(h, mic, RMS, MARGIN, p), "99 mm below the mics should be likely");
  h.yMm = -558;            CHECK(!hitToPacket(h, mic, RMS, MARGIN, p), "101 mm below the mics should not be likely");

  // no tilt, no GPS: the flags are off and the time says "none"
  h.xMm = 10; h.yMm = 10; h.tiltOk = 0; h.gps = 0;
  hitToPacket(h, mic, RMS, MARGIN, p);
  CHECK(!(p.flags & 0x40) && !(p.flags & 0x80) && p.utcSecOfDay == 0xFFFFFFFF && p.usIntoSec == 0, "no tilt / no GPS not marked");

  // a miss a long way off doesn't wrap round; a very late mic doesn't either
  h.xMm = 250000; h.yMm = -250000; h.dtQuarterUs[3] = 400000;
  hitToPacket(h, mic, RMS, MARGIN, p);
  CHECK(p.xMm == 32767 && p.yMm == -32767 && p.dtQuarterUs[3] == 65534, "far values: %d, %d, %u", p.xMm, p.yMm, p.dtQuarterUs[3]);

  CHECK(hitMics(0x0F) == 4 && hitMics(0x0B) == 3 && hitMics(0x05) == 2 && hitMics(0) == 0, "counting mics");
  printf(problems ? "\n%d PROBLEMS\n" : "ALL GOOD\n", problems);
  return problems ? 1 : 0;
}
