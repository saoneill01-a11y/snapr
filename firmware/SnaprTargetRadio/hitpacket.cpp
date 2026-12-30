// SNAPR target box with a Teensy: a hit as the Teensy sends it -> the radio's hit packet. See hitpacket.h.
#include "hitpacket.h"
#include <math.h>

int hitMics(uint8_t mask) {
  int n = 0;
  for (int i = 0; i < 4; i++) n += (mask >> i) & 1;
  return n;
}

static long clampL(long v, long lo, long hi) { return v < lo ? lo : v > hi ? hi : v; }

bool hitToPacket(const snaprlink::Hit &in, const double micXY[4][2], float rmsMaxUs, float marginMm, PktHit &out) {
  const int n = hitMics(in.mask);
  const float rmsUs = in.fitTenthUs / 10.0f;
  const bool poor = n == 4 && rmsUs > rmsMaxUs;
  out.xMm = (int16_t)clampL(in.xMm, -32767, 32767);
  out.yMm = (int16_t)clampL(in.yMm, -32767, 32767);
  out.flags = in.mask & 0x0F;
  if (poor) out.flags |= 0x10;
  if (n == 3) out.flags |= 0x20;
  if (in.tiltOk) out.flags |= 0x40;
  if (in.gps) out.flags |= 0x80;
  out.rmsTenthUs = in.fitTenthUs;
  out.leanCdeg = in.leanCdeg;
  out.rollCdeg = in.rollCdeg;
  out.swayTenthDeg = in.swayTenthDeg;
  for (int i = 0; i < 4; i++)
    out.dtQuarterUs[i] = (in.mask & (1 << i)) ? (uint16_t)clampL(in.dtQuarterUs[i], 0, 65534) : 0xFFFF;
  out.pulseUs = in.pulseUs;
  out.utcSecOfDay = in.gps ? in.utcSecOfDay : 0xFFFFFFFF;
  out.usIntoSec = in.gps ? in.usIntoSec : 0;
  // likely: the fit is good, and it's no farther than the margin outside the mics
  double ex = 0, ey = 0;
  for (int i = 0; i < 4; i++) { ex = fmax(ex, fabs(micXY[i][0])); ey = fmax(ey, fabs(micXY[i][1])); }
  return !poor && fabs(in.xMm / 1000.0) < ex + marginMm / 1000 && fabs(in.yMm / 1000.0) < ey + marginMm / 1000;
}
