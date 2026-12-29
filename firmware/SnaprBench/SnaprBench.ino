// SNAPR bench box (drafted Dec 8, 2026; NOT yet run on hardware)
//
// Heltec WiFi LoRa 32 V4 (ESP32-S3) with GPS, in the bench box beside BLIPR. It:
//   1. hears each shot go off with its built-in mic and stamps it on GPS time (start of the time of flight)
//   2. receives the target box's hits by LoRa, acknowledges them, and works out the time of flight
//   3. passes everything to Range Book over Bluetooth (Bluetooth API: PROTOCOL.md)
//   4. passes settings from Range Book on to the target (frame size, temperature, bullet speed, ...)
// Range Book does the rest: BLIPR's time window, the calibration offset, plotting, BC.
//
// USB serial (115200) prints everything and takes the same commands as Bluetooth; type HELP.
//
// Build:  arduino-cli compile --fqbn esp32:esp32:heltec_wifi_lora_32_V4:CDCOnBoot=cdc firmware/SnaprBench
// Needs RadioLib (arduino-cli lib install RadioLib).

#include <Arduino.h>
#include <Preferences.h>
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLEUtils.h>
#include <BLE2902.h>
#include <esp_bt.h>
#include "config.h"
#include "capture.h"
#include "gps.h"
#include "radio.h"
#include "ota.h"

static const char *FW = "0.6.0";
static const char *FW_MARK = "SNAPR-FW:bench:";   // an update must carry this, so the target box's file is refused
static const char *DEVICE_NAME = "RB SNAPR %u";     // with the pair number, so two SNAPRs side by side can be told apart
#define SVC_UUID    "bac90001-31a3-4253-8e7f-46e05b0e1f96"
#define HIT_UUID    "bac90002-31a3-4253-8e7f-46e05b0e1f96"
#define STATUS_UUID "bac90003-31a3-4253-8e7f-46e05b0e1f96"
#define CMD_UUID    "bac90004-31a3-4253-8e7f-46e05b0e1f96"
#define SHOT_UUID   "bac90005-31a3-4253-8e7f-46e05b0e1f96"
#define OTA_UUID    "bac90007-31a3-4253-8e7f-46e05b0e1f96"   // firmware update (ota.h)

static Preferences prefs;
static uint16_t pairId = 1;
static char bootId[9];

// ---------------------------------------------------------------- Bluetooth
static BLECharacteristic *chHit, *chStatus, *chCmd, *chShot;
static volatile bool connected = false, needAdvertise = false;
static bool bleUp = false;

class ServerCB : public BLEServerCallbacks {
  void onConnect(BLEServer *) override { connected = true; Serial.println("Bluetooth: phone connected"); }
  void onDisconnect(BLEServer *) override { connected = false; needAdvertise = true; otaLinkLost(); Serial.println("Bluetooth: phone left"); }
};

static const int QN = 8;
static char cmdQueue[QN][160];
static volatile int qHead = 0, qTail = 0;
static portMUX_TYPE qMux = portMUX_INITIALIZER_UNLOCKED;
class CmdCB : public BLECharacteristicCallbacks {
  void onWrite(BLECharacteristic *c) override {
    String v = c->getValue();
    portENTER_CRITICAL(&qMux);
    int next = (qHead + 1) % QN;
    if (next != qTail) {
      size_t n = v.length() < 159 ? v.length() : 159;
      memcpy(cmdQueue[qHead], v.c_str(), n);
      cmdQueue[qHead][n] = 0;
      qHead = next;
    }
    portEXIT_CRITICAL(&qMux);
  }
};

static void notifyText(BLECharacteristic *ch, const char *s) {
  ch->setValue((uint8_t *)s, strlen(s));
  if (connected) ch->notify();
}

// ---------------------------------------------------------------- small helpers
static uint16_t batteryMv() {
  pinMode(PIN_ADC_CTRL, OUTPUT);
  digitalWrite(PIN_ADC_CTRL, HIGH);
  delayMicroseconds(200);
  uint32_t mv = analogReadMilliVolts(PIN_BATT);
  digitalWrite(PIN_ADC_CTRL, LOW);
  return (uint16_t)(mv * 4.9f * 1.045f);   // the V4's divider (Meshtastic's figure; check with a meter)
}

static void header(PktHeader &h, char type, uint16_t s) {
  h.magic = PKT_MAGIC; h.version = PKT_VERSION; h.type = type; h.pairId = pairId; h.seq = s;
}

// GPS time difference b - a in microseconds (handles midnight)
static int64_t gpsDiffUs(uint32_t aSec, uint32_t aUs, uint32_t bSec, uint32_t bUs) {
  int64_t ds = ((int64_t)bSec - (int64_t)aSec + 86400) % 86400;
  if (ds > 43200) ds -= 86400;
  return ds * 1000000 + (int64_t)bUs - (int64_t)aUs;
}

// ---------------------------------------------------------------- bench shots (the bench mic)
struct BenchShot { uint32_t n; bool gps; uint32_t sec, us; uint32_t ms; float pulseUs; };
static BenchShot lastShot = {0, false, 0, 0, 0, 0};
static uint32_t shotCount = 0;

static void handleShot(const ShotTimes &st) {
  BenchShot s = {};
  s.n = ++shotCount;
  s.ms = millis() - (uint32_t)((esp_timer_get_time() - st.atUs) / 1000);
  s.pulseUs = st.pulseUs;
  GpsTime g = gpsTime();
  // the GPS's text for the last pulse or two may not have been read yet: the second still follows from the pulse count
  if (g.fix && st.ppsCount > 0 && st.ppsCount - g.ppsCount <= 3) {
    int64_t since = (int64_t)(int32_t)(st.ticks - st.ppsTicks) / (int64_t)captureTicksPerUs();
    int64_t sec = (int64_t)g.utcSecOfDay + (int64_t)(st.ppsCount - g.ppsCount);
    if (since < 0) { since += 1000000; sec -= 1; }
    if (since < 1000000) {
      s.gps = true;
      s.sec = (uint32_t)((sec % 86400 + 86400) % 86400);
      s.us = (uint32_t)since;
    }
  }
  lastShot = s;
  char j[160];
  if (s.gps)
    snprintf(j, sizeof j, "{\"n\":%lu,\"gs\":%lu,\"gus\":%lu,\"pw\":%.0f,\"b\":\"%s\"}", (unsigned long)s.n,
             (unsigned long)s.sec, (unsigned long)s.us, s.pulseUs, bootId);
  else
    snprintf(j, sizeof j, "{\"n\":%lu,\"pw\":%.0f,\"b\":\"%s\"}", (unsigned long)s.n, s.pulseUs, bootId);
  notifyText(chShot, j);
  Serial.printf("shot %lu: %s\n", (unsigned long)s.n, j);
}

// ---------------------------------------------------------------- hits from the target
static const int KEEP = 100;                 // hits kept for SYNC after a reconnect
static char kept[KEEP][500];                 // room for the test mode's crossings
static uint32_t keptN[KEEP];
static uint32_t hitCount = 0;
static struct { uint16_t seq; uint32_t ms; } recent[16];
static int recentAt = 0;

static bool seenBefore(uint16_t seq) {
  for (auto &r : recent) if (r.ms && r.seq == seq && millis() - r.ms < 60000) return true;
  recent[recentAt] = {seq, millis() | 1};
  recentAt = (recentAt + 1) % 16;
  return false;
}

// A stuck radio (Dec 27: the target heard nothing from this box until both were restarted). Two signs that it may be ours:
// the target keeps repeating hits we've answered, or settings get no answer although we hear the target.
static uint8_t radioFixes = 0;
static uint32_t radioFixAt = 0;
static bool radioFix(const char *why) {
  if (radioFixAt && millis() - radioFixAt < 30000) return false;
  radioFixAt = millis() | 1;
  if (radioFixes < 255) radioFixes++;
  bool ok = radioRestart();
  Serial.printf("radio: %s, restarted our radio (%s)\n", why, ok ? "ok" : "it did not start");
  return true;
}

static bool cfgWaiting();
static void ack(uint16_t seq) {
  struct __attribute__((packed)) { PktAck a; uint8_t more; } a;   // more = 1: settings come right behind this ack (older targets skip it)
  header(a.a.h, 'A', seq);
  a.more = cfgWaiting();
  delay(5);                                   // let the target get back to listening
  radioSend(&a, sizeof a);
}

static void cfgAfterAck();
static void handleHit(const PktHit &p, const uint8_t *raw, int len, uint32_t rxMs) {
  ack(p.h.seq);
  cfgAfterAck();
  static uint8_t repeats = 0, deafRun = 0;   // repeats of this hit; hits in a row repeated 4 times (it takes our answer 1-2)
  if (seenBefore(p.h.seq)) {                 // a resend of one we already have (our ack got lost)
    if (++repeats == 3 && ++deafRun >= 2) { deafRun = 0; radioFix("the target isn't hearing our answers"); }
    return;
  }
  if (repeats < 3) deafRun = 0;
  repeats = 0;
  uint32_t n = ++hitCount;
  // which bench shot it belongs to, and the time of flight
  long tofUs = -1;
  long agoMs = -1;
  bool gpsHit = p.flags & 0x80;
  if (lastShot.n) {
    agoMs = (long)(rxMs - lastShot.ms);
    if (gpsHit && lastShot.gps) {
      int64_t d = gpsDiffUs(lastShot.sec, lastShot.us, p.utcSecOfDay, p.usIntoSec);
      if (d > 0 && d < (int64_t)HIT_MATCH_MS * 1000) tofUs = (long)d;
    }
  }
  char dt[48] = "";
  int o = 0;
  for (int i = 0; i < 4; i++) {
    if (p.dtQuarterUs[i] == 0xFFFF) o += snprintf(dt + o, sizeof dt - o, "%snull", i ? "," : "");
    else o += snprintf(dt + o, sizeof dt - o, "%s%.1f", i ? "," : "", p.dtQuarterUs[i] / 4.0f);
  }
  char j[500];
  int k = snprintf(j, sizeof j,
                   "{\"n\":%lu,\"x\":%d,\"y\":%d,\"m\":%u,\"f\":%.1f,\"bad\":%d,\"m3\":%d,\"ln\":%.2f,\"rl\":%.2f,"
                   "\"sw\":%.1f,\"dt\":[%s],\"pw\":%u",
                   (unsigned long)n, p.xMm, p.yMm, p.flags & 0x0F, p.rmsTenthUs / 10.0f, (p.flags & 0x10) ? 1 : 0,
                   (p.flags & 0x20) ? 1 : 0, p.leanCdeg / 100.0f, p.rollCdeg / 100.0f, p.swayTenthDeg / 10.0f, dt,
                   p.pulseUs);
  if (tofUs >= 0) k += snprintf(j + k, sizeof j - k, ",\"tof\":%ld,\"s\":%lu", tofUs, (unsigned long)lastShot.n);
  else if (agoMs >= 0) k += snprintf(j + k, sizeof j - k, ",\"ago\":%ld,\"s\":%lu", agoMs, (unsigned long)lastShot.n);
  // when it crossed, UTC microseconds of the day: Range Book times it against every bench shot, not only the latest (0.5.5)
  if (gpsHit) k += snprintf(j + k, sizeof j - k, ",\"u\":%lu%06lu", (unsigned long)p.utcSecOfDay, (unsigned long)p.usIntoSec);
  // test mode "every crossing" (0.6.0): the packet's tail, as "e":[[start us, lasted us, start, lasted, ...] for mic 1 to 4]
  if (len >= (int)sizeof(PktHit) + 4) {
    const uint8_t *cnt = raw + sizeof(PktHit), *x = cnt + 4;
    int total = 0;
    bool good = true;
    for (int i = 0; i < 4; i++) { if (cnt[i] > PKT_EDGE_MAX) good = false; total += cnt[i]; }
    if (good && len >= (int)(sizeof(PktHit) + 4 + total * sizeof(PktEdge))) {
      k += snprintf(j + k, sizeof j - k, ",\"e\":[");
      for (int i = 0; i < 4; i++) {
        k += snprintf(j + k, sizeof j - k, "%s[", i ? "," : "");
        for (int e = 0; e < cnt[i]; e++, x += sizeof(PktEdge)) {
          PktEdge q;
          memcpy(&q, x, sizeof q);
          if (k < (int)sizeof j - 60)   // a Bluetooth value holds about 500 characters: the last ones are left out if it's full
            k += snprintf(j + k, sizeof j - k, "%s%u,%u", e ? "," : "", (q.startHalfUs + 1) / 2, q.pulse4Us * 4);
        }
        k += snprintf(j + k, sizeof j - k, "]");
      }
      k += snprintf(j + k, sizeof j - k, "]");
    }
  }
  snprintf(j + k, sizeof j - k, ",\"b\":\"%s\"}", bootId);
  int slot = (n - 1) % KEEP;
  strncpy(kept[slot], j, sizeof kept[slot]);
  keptN[slot] = n;
  notifyText(chHit, j);
  Serial.printf("hit %lu: x %+.2f in, y %+.2f in  %s\n", (unsigned long)n, p.xMm / 25.4, p.yMm / 25.4, j);
  digitalWrite(PIN_LED, HIGH);
  delay(30);
  digitalWrite(PIN_LED, LOW);
}

// latest target status
static PktStatus tgt;
static uint32_t tgtAtMs = 0;

// ---------------------------------------------------------------- GPS distance to the target (Dec 13, gps.h)
// The target sends its average position for each UTC minute; this box averages its own the same way. Only minutes
// both boxes have are compared, so the GPS error they share (same satellites, same moment) mostly cancels.
static GpsMin tgtMins[GPS_KEEP_MIN];   // newest first
static int tgtMinN = 0;
static uint32_t tgtPosAtMs = 0;
static const float DIST_FLOOR_M = 1.0f;   // what the two GPSes don't share, however long they average (to check outdoors)
struct Dist { int n; float m, pm, dz; };   // minutes used, horizontal distance (m), +/- (m), target higher by (m)
static Dist distance();

static void handlePos(const PktPos &p) {
  tgtPosAtMs = millis();
  for (int i = (p.count > POS_MINS ? POS_MINS : p.count) - 1; i >= 0; i--) {   // oldest first
    GpsMin m = {p.m[i].minute, p.m[i].n, p.m[i].lat * 1e-7, p.m[i].lon * 1e-7, p.m[i].altDm / 10.0f};
    bool have = false;
    for (int k = 0; k < tgtMinN; k++) if (tgtMins[k].minute == m.minute) have = true;
    if (have) continue;
    if (tgtMinN && gpsMeters(m, tgtMins[0]) > GPS_MOVED_M) tgtMinN = 0;   // the target box was moved
    memmove(&tgtMins[1], &tgtMins[0], sizeof(GpsMin) * (GPS_KEEP_MIN - 1));
    tgtMins[0] = m;
    if (tgtMinN < GPS_KEEP_MIN) tgtMinN++;
  }
}

static Dist distance() {
  GpsMin mine[GPS_KEEP_MIN];
  int nm = gpsMinutes(mine, GPS_KEEP_MIN);
  Dist d = {0, 0, 0, 0};
  float dn[GPS_KEEP_MIN], de[GPS_KEEP_MIN], dd[GPS_KEEP_MIN];
  double sn = 0, se = 0, sz = 0;
  for (int i = 0; i < nm; i++)
    for (int k = 0; k < tgtMinN; k++)
      if (tgtMins[k].minute == mine[i].minute) {
        gpsOffsetM(tgtMins[k].lat, tgtMins[k].lon, mine[i].lat, mine[i].lon, dn[d.n], de[d.n]);
        dd[d.n] = sqrtf(dn[d.n] * dn[d.n] + de[d.n] * de[d.n]);
        sn += dn[d.n]; se += de[d.n]; sz += tgtMins[k].altM - mine[i].altM;
        d.n++;
      }
  if (!d.n) return d;
  d.m = sqrtf((float)(sn * sn + se * se)) / d.n;
  d.dz = sz / d.n;
  float mean = 0, var = 0;
  for (int i = 0; i < d.n; i++) mean += dd[i];
  mean /= d.n;
  for (int i = 0; i < d.n; i++) var += (dd[i] - mean) * (dd[i] - mean);
  var = d.n > 1 ? var / (d.n - 1) : 0;
  // two standard errors of the minute-by-minute distances, plus the floor; too few minutes to judge: at least 8 m
  d.pm = sqrtf(4 * var / d.n + DIST_FLOOR_M * DIST_FLOOR_M);
  if (d.n < 3 && d.pm < 8) d.pm = 8;
  return d;
}
static float tgtRssi = 0;

// ---------------------------------------------------------------- pair number
static void bleName(char *out, size_t n) { snprintf(out, n, DEVICE_NAME, pairId); }
static void setPair(uint16_t n) {
  pairId = n;
  prefs.begin("snapr", false);
  prefs.putUShort("pair", pairId);
  prefs.end();
  tgtAtMs = 0;                       // what we know is about the other target
  tgtMinN = 0;
  char name[20];
  bleName(name, sizeof name);
  BLEDevice::getAdvertising()->setName(name);   // used the next time it advertises
  if (!connected) { BLEDevice::stopAdvertising(); needAdvertise = true; }
  Serial.printf("pair number is now %u\n", pairId);
}

// ---------------------------------------------------------------- settings to the target (resent until acked)
static PktConfig cfgOut;
static uint8_t cfgBuf[48];     // the packet being resent until acked: a config ('C') or mic positions ('M')
static size_t cfgLen = 0;
static_assert(sizeof(PktConfig) <= sizeof(cfgBuf) && sizeof(PktMics) <= sizeof(cfgBuf), "cfgBuf too small");
static bool cfgPending = false;
static uint8_t cfgTries = 0;
static bool cfgLate = false;    // the phone was told "no answer", but plain settings still go when we next hear the target
static uint32_t cfgLateMs = 0;
static bool cfgFixed = false;   // our radio was restarted for these settings
static uint32_t cfgDueMs = 0;
static uint16_t cfgSeq = 0;

static void cfgBlank(PktConfig &c) {
  memset(&c, 0, sizeof c);
  c.tempTenthC = -32768;
  c.descentCdeg = -32768;
  c.limitFt = 255;
}

static void cfgSendPkt(PktHeader *hdr, size_t len, char type) {
  header(*hdr, type, ++cfgSeq);
  memcpy(cfgBuf, hdr, len);
  cfgLen = len;
  radioSend(cfgBuf, cfgLen);
  cfgPending = true;
  cfgTries = 1;
  cfgFixed = cfgLate = false;
  cfgDueMs = millis() + 800;
}
static void cfgSend() { cfgSendPkt(&cfgOut.h, sizeof cfgOut, 'C'); }

static void cfgResend() {
  if (cfgLate) { if (millis() - cfgLateMs > 600000) cfgPending = cfgLate = false; return; }
  if (!cfgPending || (int32_t)(millis() - cfgDueMs) < 0) return;
  if (cfgTries >= 5 && !cfgFixed && tgtAtMs && radioFix("no answer to the settings")) { cfgFixed = true; cfgTries = 0; }   // and try them again
  if (cfgTries >= 5) {
    // sizes, speed, limit and mic positions still go when the target is next heard. Not a zero, a pair number or the other
    // commands: those must not happen later, when nobody expects them.
    const char type = ((PktHeader *)cfgBuf)->type;
    cfgLate = type == 'M' || (type == 'C' && ((PktConfig *)cfgBuf)->command == 0);
    cfgLateMs = millis();
    cfgPending = cfgLate;
    Serial.println("target didn't answer the settings");
    notifyText(chStatus, "{\"cfg\":\"no answer\"}");
    return;
  }
  radioSend(cfgBuf, cfgLen);
  cfgTries++;
  cfgDueMs = millis() + 800 + random(400);
}

// Settings waiting to go: right after a hit is acked the target is sure to be listening (it holds its next packet for
// ACK_HOLD_MS). On a busy range that's the best moment there is; at any other it's often sending itself (Dec 27).
static uint32_t cfgBehindMs = 0;
static bool cfgWaiting() { return cfgPending && millis() - cfgBehindMs > 200; }
static void cfgAfterAck() {
  if (!cfgWaiting()) return;
  radioSend(cfgBuf, cfgLen);
  cfgBehindMs = millis();
  if ((int32_t)(cfgDueMs - millis()) < 300) cfgDueMs = millis() + 300;   // give it time to answer
}

// ---------------------------------------------------------------- status
static void pushStatus() {
  GpsTime g = gpsTime();
  char j[640];
  int k = snprintf(j, sizeof j,
                   "{\"bat\":%u,\"gps\":%d,\"sat\":%u,\"pair\":%u,\"shots\":%lu,\"hits\":%lu,\"low\":%d,\"fw\":\"%s\","
                   "\"b\":\"%s\",\"crack\":\"%s\"",
                   batteryMv(), g.fix ? 1 : 0, g.sats, pairId, (unsigned long)shotCount, (unsigned long)hitCount,
                   captureRestBad() ? 1 : 0, FW, bootId, captureDown() ? "down" : "up");
  k += snprintf(j + k, sizeof j - k, ",\"rr\":%u", radioFixes);
  if (tgtAtMs) {
    k += snprintf(j + k, sizeof j - k,
                  ",\"t\":{\"age\":%lu,\"rssi\":%.0f,\"bat\":%u,\"ln\":%.2f,\"rl\":%.2f,\"sw\":%.1f,\"tilt\":%u,"
                  "\"gps\":%d,\"sat\":%u,\"dead\":%u,\"low\":%u,\"w\":%u,\"h\":%u,\"temp\":%.1f,\"spd\":%u,"
                  "\"shots\":%u,\"up\":%lu,\"mics\":%d,\"ev\":%d",
                  (unsigned long)((millis() - tgtAtMs) / 1000), tgtRssi, tgt.batteryMv, tgt.leanCdeg / 100.0f,
                  tgt.rollCdeg / 100.0f, tgt.swayTenthDeg / 10.0f, tgt.flags & 3, (tgt.flags & 4) ? 1 : 0, tgt.sats,
                  tgt.micDead, tgt.micRestLow, tgt.frameWMm, tgt.frameHMm, tgt.tempTenthC / 10.0f, tgt.speedFps,
                  tgt.shots, (unsigned long)tgt.uptimeS, (tgt.flags & 8) ? 1 : 0, (tgt.flags & 32) ? 1 : 0);
    if (tgt.fw[0] | tgt.fw[1] | tgt.fw[2])
      k += snprintf(j + k, sizeof j - k, ",\"fw\":\"%u.%u.%u\",\"bt\":%d", tgt.fw[0], tgt.fw[1], tgt.fw[2], (tgt.flags & 16) ? 1 : 0);
    k += snprintf(j + k, sizeof j - k, ",\"rr\":%u}", tgt.radioFix);
  }
  {
    Dist d = distance();
    GpsMin tmp[GPS_KEEP_MIN];
    int bm = gpsMinutes(tmp, GPS_KEEP_MIN);
    k += snprintf(j + k, sizeof j - k, ",\"gd\":{\"n\":%d,\"bm\":%d,\"tm\":%d", d.n, bm, tgtMinN);
    if (d.n) k += snprintf(j + k, sizeof j - k, ",\"m\":%.1f,\"pm\":%.1f,\"dz\":%.1f,\"age\":%lu", d.m, d.pm, d.dz,
                           (unsigned long)((millis() - tgtPosAtMs) / 1000));
    k += snprintf(j + k, sizeof j - k, "}");
  }
  snprintf(j + k, sizeof j - k, "}");
  notifyText(chStatus, j);
}

// live tilt: LEVEL ON (the phone repeats it every few seconds while its tilt window is open) keeps the target sending its
// lean and roll about 3 times a second; LEVEL OFF, or LEVEL_PHONE_MS without another ON, stops it
static const uint32_t LEVEL_PHONE_MS = 12000;
static bool levelOn = false;
static uint32_t levelPhoneMs = 0, levelAskMs = 0, levelHeardMs = 0;
static uint8_t levelOffs = 0;              // OFF packets still to send
static void levelAsk(bool on) {
  PktLevel l = {};
  header(l.h, 'L', 0);
  l.on = on ? 1 : 0;
  radioSend(&l, sizeof l);
  levelAskMs = millis();
}
static void levelPump() {
  if (levelOn && millis() - levelPhoneMs > LEVEL_PHONE_MS) { levelOn = false; levelOffs = 4; }
  if (levelOn) {
    // until it answers: every 0.7 s; then every 3 s (the target stops by itself 10 s after the last one)
    const bool heard = levelHeardMs && millis() - levelHeardMs < 1500;
    if (millis() - levelAskMs > (heard ? 3000u : 700u) + (uint32_t)random(120)) levelAsk(true);
  } else if (levelOffs && millis() - levelAskMs > 180u + (uint32_t)random(90)) {
    levelOffs--;
    levelAsk(false);
  }
}

static void handlePacket(const uint8_t *buf, int len, uint32_t rxMs) {
  if (len < (int)sizeof(PktHeader)) return;
  const PktHeader *h = (const PktHeader *)buf;
  if (h->magic != PKT_MAGIC || h->version != PKT_VERSION || h->pairId != pairId) return;
  if (h->type == 'H' && len >= (int)sizeof(PktHit)) handleHit(*(const PktHit *)buf, buf, len, rxMs);
  else if (h->type == 'S' && len >= PKT_STATUS_OLD) {
    ack(h->seq);                               // so the target knows it's being heard (0.5.7)
    cfgAfterAck();
    memset(&tgt, 0, sizeof tgt);
    memcpy(&tgt, buf, len < (int)sizeof tgt ? len : sizeof tgt);
    tgtAtMs = millis();
    tgtRssi = radioLastRssi();
    Serial.printf("target status: battery %u mV, lean %.2f, roll %.2f, %u shots, signal %.0f dBm\n", tgt.batteryMv,
                  tgt.leanCdeg / 100.0f, tgt.rollCdeg / 100.0f, tgt.shots, tgtRssi);
    pushStatus();
  } else if (h->type == 'T' && len >= (int)sizeof(PktTilt)) {
    const PktTilt *t = (const PktTilt *)buf;
    levelHeardMs = millis() | 1;
    if (!levelOn) { if (!levelOffs) levelOffs = 2; return; }     // it missed the OFF: say it again
    char j[80];
    snprintf(j, sizeof j, "{\"tl\":[%.2f,%.2f,%.1f,%u]}", t->leanCdeg / 100.0f, t->rollCdeg / 100.0f, t->swayTenthDeg / 10.0f, t->flags);
    notifyText(chStatus, j);
    Serial.printf("tilt now: lean %+.2f, roll %+.2f\n", t->leanCdeg / 100.0f, t->rollCdeg / 100.0f);
  } else if (h->type == 'P' && len >= (int)sizeof(PktPos)) {
    handlePos(*(const PktPos *)buf);
  } else if (h->type == 'A' && cfgPending && h->seq == cfgSeq) {
    cfgPending = cfgLate = false;
    Serial.println("target took the settings");
    const bool newPair = ((PktHeader *)cfgBuf)->type == 'N';
    if (newPair) setPair(((PktPair *)cfgBuf)->newPair);
    notifyText(chStatus, "{\"cfg\":\"ok\"}");
    if (newPair) pushStatus();
  }
}

// ---------------------------------------------------------------- commands (Bluetooth and USB)
static void testHit() {
  char j[200];
  uint32_t n = ++hitCount;
  long x = random(-60, 61), y = random(-60, 61);
  snprintf(j, sizeof j, "{\"n\":%lu,\"x\":%ld,\"y\":%ld,\"m\":15,\"f\":1.2,\"bad\":0,\"m3\":0,\"ln\":0,\"rl\":0,\"sw\":0,"
           "\"test\":1,\"b\":\"%s\"}", (unsigned long)n, x, y, bootId);
  int slot = (n - 1) % KEEP;
  strncpy(kept[slot], j, sizeof kept[slot]);
  keptN[slot] = n;
  notifyText(chHit, j);
  Serial.println(j);
}

static void handleCommand(char *s) {
  while (*s == ' ') s++;
  char word[16] = "";
  sscanf(s, "%15s", word);
  for (char *p = word; *p; p++) *p = toupper(*p);
  const char *rest = s + strlen(word);
  if (!strcmp(word, "HELP")) {
    Serial.printf("firmware %s | radio set up for a Heltec V4.%d\n", FW, radioBoard());
    Serial.println("SET w=914 h=914 temp=15 speed=2600 descent=0.10 limit=8 (any of them; sent to the target)");
    Serial.println("ZERO (frame is plumb now) | TIPPED (frame is tipped straight back now) | PAIR n (target and this box) | PAIR n BENCH (this box only) | STATUS | GPS | SYNC n | TEST");
    Serial.println("LEVEL ON (the target sends its tilt 3 times a second; stops 12 s after the last ON) | LEVEL OFF");
    Serial.println("TARGET BT ON | TARGET BT OFF (the target box's Bluetooth, for a firmware update; off by itself after 10 min)");
    Serial.println("CRACK UP | CRACK DOWN (this box and the target; DOWN: set the pots below rest)");
    Serial.println("EDGES ON | EDGES OFF (test mode at the target: each hit also lists every time each mic crossed its level, \"e\")");
    Serial.println("MICS x1 y1 x2 y2 x3 y3 x4 y4 (mm from the center, x right, y up; from a photo) | MICS OFF (back to w x h)");
  } else if (!strcmp(word, "SET") || !strcmp(word, "ZERO") || !strcmp(word, "TIPPED")) {
    cfgBlank(cfgOut);
    if (!strcmp(word, "ZERO")) cfgOut.command = 1;
    if (!strcmp(word, "TIPPED")) cfgOut.command = 6;
    char key[16];
    float v;
    const char *p = rest;
    int used;
    while (sscanf(p, " %15[a-z]=%f%n", key, &v, &used) == 2) {
      p += used;
      if (!strcmp(key, "w")) cfgOut.frameWMm = (uint16_t)lroundf(v);
      else if (!strcmp(key, "h")) cfgOut.frameHMm = (uint16_t)lroundf(v);
      else if (!strcmp(key, "temp")) cfgOut.tempTenthC = (int16_t)lroundf(v * 10);
      else if (!strcmp(key, "speed")) cfgOut.speedFps = (uint16_t)lroundf(v);
      else if (!strcmp(key, "descent")) cfgOut.descentCdeg = (int16_t)lroundf(v * 100);
      else if (!strcmp(key, "limit")) cfgOut.limitFt = (uint8_t)constrain(lroundf(v), 0, 254);
      else if (!strcmp(key, "zero")) cfgOut.command = v ? 1 : 0;
    }
    cfgSend();
    Serial.println("settings sent to the target");
  } else if (!strcmp(word, "MICS")) {
    PktMics m;
    memset(&m, 0, sizeof m);
    float v[8];
    char off[8] = "";
    if (sscanf(rest, " %7s", off) == 1 && (!strcmp(off, "OFF") || !strcmp(off, "off"))) m.on = 0;
    else if (sscanf(rest, " %f %f %f %f %f %f %f %f", &v[0], &v[1], &v[2], &v[3], &v[4], &v[5], &v[6], &v[7]) == 8) {
      bool okRange = true;
      for (int i = 0; i < 8; i++) okRange = okRange && fabsf(v[i]) < 30000;
      if (!okRange) { Serial.println("MICS: each number in mm, under 30 m"); return; }
      m.on = 1;
      for (int i = 0; i < 4; i++) { m.xyMm[i][0] = (int16_t)lroundf(v[2 * i]); m.xyMm[i][1] = (int16_t)lroundf(v[2 * i + 1]); }
    } else { Serial.println("MICS x1 y1 x2 y2 x3 y3 x4 y4 (mm), or MICS OFF"); return; }
    cfgSendPkt(&m.h, sizeof m, 'M');
    Serial.println(m.on ? "mic positions sent to the target" : "target told to use the frame rectangle");
  } else if (!strcmp(word, "CRACK")) {
    char dir[8] = "";
    sscanf(rest, " %7s", dir);
    for (char *p = dir; *p; p++) *p = toupper(*p);
    if (strcmp(dir, "UP") && strcmp(dir, "DOWN")) { Serial.println("CRACK UP or CRACK DOWN"); return; }
    bool down = !strcmp(dir, "DOWN");
    captureSetDown(down);
    prefs.begin("snapr", false);
    prefs.putBool("down", down);
    prefs.end();
    cfgBlank(cfgOut);
    cfgOut.command = down ? 3 : 2;
    cfgSend();
    Serial.printf("crack %s here; sent to the target\n", down ? "DOWN" : "UP");
    if (captureRestBad()) Serial.printf("warning: the bench mic's level is too close to rest: turn its pot %s a little\n", down ? "down" : "up");
    pushStatus();
  } else if (!strcmp(word, "LEVEL")) {
    char on[8] = "";
    sscanf(rest, " %7s", on);
    for (char *p = on; *p; p++) *p = toupper(*p);
    if (!strcmp(on, "ON")) {
      levelPhoneMs = millis();
      if (!levelOn) { levelOn = true; levelOffs = 0; levelHeardMs = 0; levelAsk(true); Serial.println("live tilt asked for"); }
    } else if (!strcmp(on, "OFF")) {
      if (levelOn) { levelOn = false; levelOffs = 4; levelAskMs = millis() - 1000; Serial.println("live tilt off"); }
    } else Serial.println("LEVEL ON or LEVEL OFF");
  } else if (!strcmp(word, "EDGES")) {
    char on[8] = "";
    sscanf(rest, " %7s", on);
    for (char *p = on; *p; p++) *p = toupper(*p);
    if (strcmp(on, "ON") && strcmp(on, "OFF")) { Serial.println("EDGES ON or EDGES OFF"); return; }
    cfgBlank(cfgOut);
    cfgOut.command = !strcmp(on, "ON") ? 7 : 8;
    cfgSend();
    Serial.printf("target asked to switch the test mode (every crossing) %s\n", cfgOut.command == 7 ? "on" : "off");
  } else if (!strcmp(word, "TARGET")) {
    char what[8] = "", on[8] = "";
    sscanf(rest, " %7s %7s", what, on);
    for (char *p = what; *p; p++) *p = toupper(*p);
    for (char *p = on; *p; p++) *p = toupper(*p);
    if (strcmp(what, "BT") || (strcmp(on, "ON") && strcmp(on, "OFF"))) { Serial.println("TARGET BT ON or TARGET BT OFF"); return; }
    cfgBlank(cfgOut);
    cfgOut.command = !strcmp(on, "ON") ? 4 : 5;
    cfgSend();
    Serial.printf("target asked to switch its Bluetooth %s\n", cfgOut.command == 4 ? "on" : "off");
  } else if (!strcmp(word, "PAIR")) {
    int n = 0;
    char only[8] = "";
    sscanf(rest, " %d %7s", &n, only);
    for (char *p = only; *p; p++) *p = toupper(*p);
    if (n < 1 || n > 65535 || (only[0] && strcmp(only, "BENCH"))) { Serial.println("PAIR n (1-65535), or PAIR n BENCH for this box only"); return; }
    if (n == pairId) { pushStatus(); return; }
    if (only[0]) { cfgPending = false; setPair(n); pushStatus(); return; }
    PktPair m;                       // the target first; this box follows when the target says it has it
    memset(&m, 0, sizeof m);
    m.newPair = n;
    cfgSendPkt(&m.h, sizeof m, 'N');
    Serial.printf("target asked to take pair number %d\n", n);
  } else if (!strcmp(word, "GPS")) {
    GpsTime g = gpsTime();
    GpsDiag gd = gpsDiag();
    Serial.printf("GPS %s, %u sats used, %u satellites in view | %lu bytes, %lu lines, %lu PPS pulses%s\n",
                  g.fix ? "fix" : "no fix", g.sats, gd.inView, (unsigned long)gd.bytes, (unsigned long)gd.lines,
                  (unsigned long)capturePpsCount(), gd.bytes == 0 ? " (nothing from the GPS: check its plug and cable)" : "");
    GpsPos p = gpsPos();
    GpsMin tmp[GPS_KEEP_MIN];
    int bm = gpsMinutes(tmp, GPS_KEEP_MIN);
    if (p.ok) Serial.printf("position %.7f, %.7f, %.1f m up, HDOP %.1f%s\n", p.lat, p.lon, p.altM, p.hdop,
                            p.hdop > GPS_MAX_HDOP ? " (too high: not used)" : "");
    Dist d = distance();
    Serial.printf("minutes averaged: this box %d, target %d, both %d", bm, tgtMinN, d.n);
    if (d.n) Serial.printf(" | distance to the target %.1f m (%.1f yd) +/- %.1f m, target %.1f m higher\n", d.m,
                           d.m / 0.9144f, d.pm, d.dz);
    else Serial.println(" | no distance yet");
    for (int i = 0; i < tgtMinN; i++) {   // the target's minutes, for checking
      Serial.printf("  target minute %02u:%02u %.7f %.7f (%u fixes)\n", tgtMins[i].minute / 60, tgtMins[i].minute % 60,
                    tgtMins[i].lat, tgtMins[i].lon, tgtMins[i].n);
    }
  } else if (!strcmp(word, "STATUS") || !strcmp(word, "STAT")) {
    pushStatus();
  } else if (!strcmp(word, "SYNC")) {
    uint32_t after = strtoul(rest, nullptr, 10);
    for (uint32_t n = after + 1; n <= hitCount; n++) {
      int slot = (n - 1) % KEEP;
      if (keptN[slot] == n) { notifyText(chHit, kept[slot]); delay(20); }
    }
  } else if (!strcmp(word, "TEST")) {
    testHit();
  } else if (word[0]) {
    Serial.println("? type HELP");
  }
}

// ---------------------------------------------------------------- setup / loop
void setup() {
  pinMode(PIN_LED, OUTPUT);
  digitalWrite(PIN_LED, LOW);
  Serial.begin(115200);
  uint32_t t0 = millis();
  while (!Serial && millis() - t0 < 2000) delay(10);
  Serial.printf("\nSNAPR bench box %s\n", FW);
  prefs.begin("snapr", true);
  pairId = prefs.getUShort("pair", 1);
  bool down = prefs.getBool("down", false);
  prefs.end();
  randomSeed(esp_random());
  snprintf(bootId, sizeof bootId, "%08lx", (unsigned long)esp_random());

  gpsBegin();
  if (!radioBegin()) Serial.println("radio not working: no hits will arrive");
  if (!captureBegin()) Serial.println("CAPTURE FAILED: no bench mic");
  captureSetDown(down);

  otaBegin("bench", FW, FW_MARK);
  char name[20];
  bleName(name, sizeof name);
  bleUp = BLEDevice::init(name);
  BLEDevice::setMTU(185);
  // Bluetooth at +9 dBm (the S3 starts at +3), like BLIPR: Dec 11 the phone 6 in away showed a weak signal at times
  esp_ble_tx_power_set(ESP_BLE_PWR_TYPE_DEFAULT, ESP_PWR_LVL_P9);
  esp_ble_tx_power_set(ESP_BLE_PWR_TYPE_ADV, ESP_PWR_LVL_P9);
  esp_ble_tx_power_set(ESP_BLE_PWR_TYPE_SCAN, ESP_PWR_LVL_P9);
  BLEServer *server = BLEDevice::createServer();
  server->setCallbacks(new ServerCB());
  BLEService *svc = server->createService(BLEUUID(SVC_UUID), 25);
  chHit = svc->createCharacteristic(HIT_UUID, BLECharacteristic::PROPERTY_READ | BLECharacteristic::PROPERTY_NOTIFY);
  chStatus = svc->createCharacteristic(STATUS_UUID, BLECharacteristic::PROPERTY_READ | BLECharacteristic::PROPERTY_NOTIFY);
  chCmd = svc->createCharacteristic(CMD_UUID, BLECharacteristic::PROPERTY_WRITE | BLECharacteristic::PROPERTY_WRITE_NR);
  chShot = svc->createCharacteristic(SHOT_UUID, BLECharacteristic::PROPERTY_READ | BLECharacteristic::PROPERTY_NOTIFY);
#ifdef CONFIG_BLUEDROID_ENABLED
  chHit->addDescriptor(new BLE2902());
  chStatus->addDescriptor(new BLE2902());
  chShot->addDescriptor(new BLE2902());
#endif
  chCmd->setCallbacks(new CmdCB());
  chHit->setValue("{}");
  chShot->setValue("{}");
  otaAttach(svc, OTA_UUID);
  svc->start();
  BLEAdvertising *adv = BLEDevice::getAdvertising();
  adv->addServiceUUID(SVC_UUID);
  adv->setScanResponse(true);
  BLEDevice::startAdvertising();

  pushStatus();
  Serial.printf("pair %u, listening (type HELP)\n", pairId);
  Serial.printf("crack %s\n", captureDown() ? "DOWN" : "UP");
  if (captureRestBad()) Serial.printf("warning: the bench mic's level is too close to rest: turn its pot %s a little\n",
                                     captureDown() ? "down" : "up");
}

void loop() {
  otaKeepOrGoBack(bleUp);   // a new program that can't start Bluetooth couldn't be updated again: go back to the old one
  otaLoop();
  if (otaBusy()) {          // nothing else while an update comes in: bangs are thrown away, the target's packets wait
    if (captureEventReady()) { ShotTimes st; captureTake(st); captureRearm(); }
    gpsPoll();
    delay(1);
    return;
  }
  // after each shot, ignore the mic for SHOT_LOCKOUT_MS without stopping the loop: a hit often lands in that time
  // and must be acked at once (the shot simulator found a blocking delay here made the acks collide)
  static bool locked = false;
  static uint32_t rearmAt = 0;
  if (captureEventReady()) {
    ShotTimes st;
    captureTake(st);
    handleShot(st);
    locked = true;
    rearmAt = millis() + SHOT_LOCKOUT_MS;
  }
  if (locked && (int32_t)(millis() - rearmAt) >= 0) { locked = false; captureRearm(); }
  gpsPoll();
  uint8_t buf[PKT_HIT_MAX + 8];
  int n = radioReceive(buf, sizeof buf);
  if (n > 0) handlePacket(buf, n, millis());
  cfgResend();
  levelPump();

  static uint32_t lastStatus = 0;
  if (millis() - lastStatus > BLE_STATUS_MS) { lastStatus = millis(); pushStatus(); }

  while (qTail != qHead) {
    char c[160];
    portENTER_CRITICAL(&qMux);
    memcpy(c, cmdQueue[qTail], sizeof c);
    qTail = (qTail + 1) % QN;
    portEXIT_CRITICAL(&qMux);
    handleCommand(c);
  }
  static char usb[160];
  static size_t usbLen = 0;
  while (Serial.available()) {
    char ch = Serial.read();
    if (ch == '\n' || ch == '\r') { if (usbLen) { usb[usbLen] = 0; handleCommand(usb); usbLen = 0; } }
    else if (usbLen < sizeof(usb) - 1) usb[usbLen++] = ch;
  }
  if (needAdvertise) { needAdvertise = false; delay(200); BLEDevice::startAdvertising(); }
  delay(1);
}
