// SNAPR link: the lines the Teensy and the Heltec send each other. See link.h.
#include "link.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

namespace snaprlink {

// ---------------------------------------------------------------- writing
// wrap "H,1,2,3" into "$H,1,2,3*5A\n"
static int finish(char *out, size_t cap, const char *body, int len) {
  if (len <= 0 || (size_t)len + 6 > cap || len > MAX_LINE) return 0;
  uint8_t x = 0;
  for (int i = 0; i < len; i++) x ^= (uint8_t)body[i];
  return snprintf(out, cap, "$%s*%02X\n", body, x);
}

int write(char *out, size_t cap, const Hit &m) {
  char b[MAX_LINE + 1];
  int k = snprintf(b, sizeof b, "H,%lu,%ld,%ld,%u,%u,%u,%d,%d,%u,%ld,%ld,%ld,%ld,%u,%u,%lu,%lu,%u", (unsigned long)m.n,
                   (long)m.xMm, (long)m.yMm, m.mask, m.fitTenthUs, m.tiltOk, m.leanCdeg, m.rollCdeg, m.swayTenthDeg,
                   (long)m.dtQuarterUs[0], (long)m.dtQuarterUs[1], (long)m.dtQuarterUs[2], (long)m.dtQuarterUs[3],
                   m.pulseUs, m.gps, (unsigned long)m.utcSecOfDay, (unsigned long)m.usIntoSec, m.flags);
  return finish(out, cap, b, k);
}

int write(char *out, size_t cap, const Status &m) {
  char b[MAX_LINE + 1];
  int k = snprintf(b, sizeof b, "S,%u,%u,%u,%u,%d,%d,%u,%d,%u,%lu,%lu,%u,%u,%u,%u", m.fw[0], m.fw[1], m.fw[2], m.tilt,
                   m.leanCdeg, m.rollCdeg, m.swayTenthDeg, m.chipTempC, m.restBad, (unsigned long)m.bangs,
                   (unsigned long)m.hits, m.lost, m.card, m.pps, m.cfgSum);
  return finish(out, cap, b, k);
}

int write(char *out, size_t cap, const Reply &m) {
  char b[32];
  int k = snprintf(b, sizeof b, "R,%c,%u", m.what, m.ok);
  return finish(out, cap, b, k);
}

int write(char *out, size_t cap, const Config &m) {
  char b[MAX_LINE + 1];
  int k = snprintf(b, sizeof b, "C,%u,%u,%d,%u,%d,%u,%u", m.frameWMm, m.frameHMm, m.tempTenthC, m.speedFps,
                   m.descentCdeg, m.limitFt, m.micsOn);
  for (int i = 0; i < 4; i++) k += snprintf(b + k, sizeof b - k, ",%d,%d", m.micXyMm[i][0], m.micXyMm[i][1]);
  return finish(out, cap, b, k);
}

int write(char *out, size_t cap, const Gps &m) {
  char b[48];
  int k = snprintf(b, sizeof b, "G,%u,%lu,%u", m.fix, (unsigned long)m.utcSecOfDay, m.sats);
  return finish(out, cap, b, k);
}

int write(char *out, size_t cap, const Command &m) {
  char b[64];
  int k = snprintf(b, sizeof b, "X,%c,%ld,%ld", m.what, (long)m.a, (long)m.b);
  return finish(out, cap, b, k);
}

uint16_t configSum(const Config &c) {
  char b[MAX_LINE + 8];
  int n = write(b, sizeof b, c);
  uint32_t a = 1, s = 0;                        // Fletcher's sum over the line as it is sent
  for (int i = 0; i < n; i++) { a = (a + (uint8_t)b[i]) % 255; s = (s + a) % 255; }
  uint16_t v = (uint16_t)((s << 8) | a);
  return v ? v : 1;
}

// ---------------------------------------------------------------- reading
static int hexVal(char c) {
  if (c >= '0' && c <= '9') return c - '0';
  if (c >= 'A' && c <= 'F') return c - 'A' + 10;
  if (c >= 'a' && c <= 'f') return c - 'a' + 10;
  return -1;
}

bool Reader::feed(char c) {
  if (c == '$') { in = true; n = 0; return false; }
  if (!in) return false;
  if (c == '\r') return false;
  if (c != '\n') {
    if (n >= MAX_LINE) { in = false; bad++; return false; }
    buf[n++] = c;
    return false;
  }
  in = false;
  // buf = body*HH
  if (n < 4 || buf[n - 3] != '*') { bad++; return false; }
  int hi = hexVal(buf[n - 2]), lo = hexVal(buf[n - 1]);
  if (hi < 0 || lo < 0) { bad++; return false; }
  uint8_t x = 0;
  for (int i = 0; i < n - 3; i++) x ^= (uint8_t)buf[i];
  if (x != (uint8_t)(hi * 16 + lo)) { bad++; return false; }
  memcpy(done, buf, n - 3);
  done[n - 3] = 0;
  return true;
}

// the numbers after the letter, in order; false when one is missing or isn't a number
struct Fields {
  const char *p;
  bool ok = true;
  explicit Fields(const char *line) : p(line + 1) {}
  long num() {
    if (!ok || *p != ',') { ok = false; return 0; }
    p++;
    char *end;
    long v = strtol(p, &end, 10);
    if (end == p) { ok = false; return 0; }
    p = end;
    return v;
  }
  char letter() {
    if (!ok || *p != ',' || !p[1]) { ok = false; return 0; }
    char c = p[1];
    p += 2;
    return c;
  }
  bool end() const { return ok && *p == 0; }
};

bool read(const char *l, Hit &m) {
  if (l[0] != 'H') return false;
  Fields f(l);
  m.n = (uint32_t)f.num(); m.xMm = (int32_t)f.num(); m.yMm = (int32_t)f.num(); m.mask = (uint8_t)f.num();
  m.fitTenthUs = (uint16_t)f.num(); m.tiltOk = (uint8_t)f.num(); m.leanCdeg = (int16_t)f.num();
  m.rollCdeg = (int16_t)f.num(); m.swayTenthDeg = (uint8_t)f.num();
  for (int i = 0; i < 4; i++) m.dtQuarterUs[i] = (int32_t)f.num();
  m.pulseUs = (uint16_t)f.num(); m.gps = (uint8_t)f.num(); m.utcSecOfDay = (uint32_t)f.num();
  m.usIntoSec = (uint32_t)f.num(); m.flags = (uint8_t)f.num();
  return f.end();
}

bool read(const char *l, Status &m) {
  if (l[0] != 'S') return false;
  Fields f(l);
  for (int i = 0; i < 3; i++) m.fw[i] = (uint8_t)f.num();
  m.tilt = (uint8_t)f.num(); m.leanCdeg = (int16_t)f.num(); m.rollCdeg = (int16_t)f.num();
  m.swayTenthDeg = (uint8_t)f.num(); m.chipTempC = (int8_t)f.num(); m.restBad = (uint8_t)f.num();
  m.bangs = (uint32_t)f.num(); m.hits = (uint32_t)f.num(); m.lost = (uint16_t)f.num(); m.card = (uint8_t)f.num();
  m.pps = (uint8_t)f.num(); m.cfgSum = (uint16_t)f.num();
  return f.end();
}

bool read(const char *l, Reply &m) {
  if (l[0] != 'R') return false;
  Fields f(l);
  m.what = f.letter(); m.ok = (uint8_t)f.num();
  return f.end();
}

bool read(const char *l, Config &m) {
  if (l[0] != 'C') return false;
  Fields f(l);
  m.frameWMm = (uint16_t)f.num(); m.frameHMm = (uint16_t)f.num(); m.tempTenthC = (int16_t)f.num();
  m.speedFps = (uint16_t)f.num(); m.descentCdeg = (int16_t)f.num(); m.limitFt = (uint8_t)f.num();
  m.micsOn = (uint8_t)f.num();
  for (int i = 0; i < 4; i++) { m.micXyMm[i][0] = (int16_t)f.num(); m.micXyMm[i][1] = (int16_t)f.num(); }
  return f.end();
}

bool read(const char *l, Gps &m) {
  if (l[0] != 'G') return false;
  Fields f(l);
  m.fix = (uint8_t)f.num(); m.utcSecOfDay = (uint32_t)f.num(); m.sats = (uint8_t)f.num();
  return f.end();
}

bool read(const char *l, Command &m) {
  if (l[0] != 'X') return false;
  Fields f(l);
  m.what = f.letter(); m.a = (int32_t)f.num(); m.b = (int32_t)f.num();
  return f.end();
}

}  // namespace snaprlink
