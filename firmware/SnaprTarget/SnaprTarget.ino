// SNAPR target unit (drafted Dec 8, 2026; NOT yet run on hardware)
//
// Heltec WiFi LoRa 32 V4 (ESP32-S3) with GPS, in the target box. Four mic pods on the frame's corners feed an
// LM339; its four outputs are timed by the S3's capture hardware. Each supersonic crack:
//   1. the four arrival times (12.5 ns ticks)            capture.cpp
//   2. the frame's tilt at that instant                  tilt.cpp (GY-521)
//   3. where the bullet crossed the frame                solver.cpp (docs/hit_math.md)
//   4. sent to the bench box by LoRa, with GPS time      radio.cpp, gps.cpp, PROTOCOL.md
// A crack is told from a muzzle blast by how long the comparator stays LOW (a crack is short); blasts are ignored.
//
// USB serial (115200) prints every event and takes commands; type "help".
//
// Build:  arduino-cli compile --fqbn esp32:esp32:heltec_wifi_lora_32_V4:CDCOnBoot=cdc firmware/SnaprTarget
// Needs the RadioLib library (arduino-cli lib install RadioLib).

#include <Arduino.h>
#include <Preferences.h>
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLE2902.h>
#include <esp_bt.h>
#include "config.h"
#include "capture.h"
#include "solver.h"
#include "tilt.h"
#include "gps.h"
#include "radio.h"
#include "ota.h"

static const char *FW = "0.6.1";
static const char *FW_MARK = "SNAPR-FW:target:";   // an update must carry this, so the bench box's file is refused

Settings settings;
MicPos micPos;
static Preferences prefs;

void loadSettings() {
  prefs.begin("snapr", true);
  if (prefs.getBytesLength("s") == sizeof(Settings)) prefs.getBytes("s", &settings, sizeof(Settings));
  if (prefs.getBytesLength("m") == sizeof(MicPos)) prefs.getBytes("m", &micPos, sizeof(MicPos));
  prefs.end();
}

void saveMicPos() {
  prefs.begin("snapr", false);
  prefs.putBytes("m", &micPos, sizeof(MicPos));
  prefs.end();
}

void micPositions(double out[4][2]) {
  if (micPos.on) {
    for (int i = 0; i < 4; i++) { out[i][0] = micPos.xy[i][0] / 1000.0; out[i][1] = micPos.xy[i][1] / 1000.0; }
    return;
  }
  double W = settings.frameW_mm / 1000.0, H = settings.frameH_mm / 1000.0;
  const double r[4][2] = {{-W / 2, H / 2}, {W / 2, H / 2}, {-W / 2, -H / 2}, {W / 2, -H / 2}};
  for (int i = 0; i < 4; i++) { out[i][0] = r[i][0]; out[i][1] = r[i][1]; }
}

// crack UP/DOWN is kept under its own key, so the Settings layout (and the frame size already saved) stays as it is
static void setCrackDown(bool down, bool save) {
  captureSetDown(down);
  if (save) { prefs.begin("snapr", false); prefs.putBool("down", down); prefs.end(); }
}

// test mode "every crossing", under its own key too
static void setAllEdges(bool on, bool save) {
  captureSetAllEdges(on);
  if (save) { prefs.begin("snapr", false); prefs.putBool("edges", on); prefs.end(); }
}

void saveSettings() {
  prefs.begin("snapr", false);
  prefs.putBytes("s", &settings, sizeof(Settings));
  prefs.end();
}

// ---------------------------------------------------------------- Bluetooth: firmware updates (Dec 15) and the tilt, at the target (Dec 17)
// OFF in normal use (one less radio near the mics). It's on for BT_POWERON_MS after the box is switched on, and for
// BT_WINDOW_MS when Range Book asks through the bench box and LoRa (config command 4); longer while a phone is connected.
#define BT_NAME  "SNAPR target %u"      // with the pair number. Not "RB SNAPR...": Range Book lists those as bench boxes
#define SVC_UUID "bac90010-31a3-4253-8e7f-46e05b0e1f96"
#define OTA_UUID "bac90007-31a3-4253-8e7f-46e05b0e1f96"
static bool btOn = false;
static uint32_t btOffAt = 0, btWindow = BT_WINDOW_MS;
static volatile bool btConnected = false, btAdvertise = false;

// The tilt straight to a phone standing at the target, where the bench box's Bluetooth doesn't reach (Sean, Dec 17).
// The phone writes ON, OFF, ZERO or TIPPED; readings and answers come back as notifications.
#define TILT_UUID "bac90008-31a3-4253-8e7f-46e05b0e1f96"
static const uint32_t BT_TILT_EVERY_MS = 200;
static BLECharacteristic *chTilt = nullptr;
static volatile char btTiltCmd = 0;    // '1' ON, '0' OFF, 'Z' ZERO, 'T' TIPPED: done in loop(), not in the Bluetooth task
static bool btTiltOn = false;
class TiltCB : public BLECharacteristicCallbacks {
  void onWrite(BLECharacteristic *c) override {
    String v = c->getValue();
    v.trim();
    if (v == "ON") btTiltCmd = '1';
    else if (v == "OFF") btTiltCmd = '0';
    else if (v == "ZERO") btTiltCmd = 'Z';
    else if (v == "TIPPED") btTiltCmd = 'T';
  }
};

class ServerCB : public BLEServerCallbacks {
  void onConnect(BLEServer *) override { btConnected = true; Serial.println("Bluetooth: phone connected"); }
  void onDisconnect(BLEServer *) override { btConnected = false; btAdvertise = true; otaLinkLost(); Serial.println("Bluetooth: phone left"); }
};

static void btStartUp(uint32_t forMs) {
  btWindow = forMs;
  btOffAt = millis() + btWindow;
  if (btOn) return;
  char name[24];
  snprintf(name, sizeof name, BT_NAME, settings.pairId);
  if (!BLEDevice::init(name)) { Serial.println("Bluetooth didn't start"); return; }
  BLEDevice::setMTU(185);
  esp_ble_tx_power_set(ESP_BLE_PWR_TYPE_DEFAULT, ESP_PWR_LVL_P9);   // +9 dBm, like the bench box
  esp_ble_tx_power_set(ESP_BLE_PWR_TYPE_ADV, ESP_PWR_LVL_P9);
  static ServerCB cb;
  BLEServer *server = BLEDevice::createServer();
  server->setCallbacks(&cb);
  BLEService *svc = server->createService(BLEUUID(SVC_UUID), 10);
  otaAttach(svc, OTA_UUID);
  static TiltCB tiltCb;
  chTilt = svc->createCharacteristic(TILT_UUID, BLECharacteristic::PROPERTY_READ | BLECharacteristic::PROPERTY_WRITE | BLECharacteristic::PROPERTY_NOTIFY);
  chTilt->addDescriptor(new BLE2902());
  chTilt->setCallbacks(&tiltCb);
  chTilt->setValue("{}");
  btTiltCmd = 0;
  btTiltOn = false;
  svc->start();
  BLEAdvertising *adv = BLEDevice::getAdvertising();
  adv->addServiceUUID(SVC_UUID);
  adv->setScanResponse(true);
  adv->setName(name);                // the library would keep the first name it was given
  BLEDevice::startAdvertising();
  btConnected = false;
  btAdvertise = false;
  btOn = true;
  Serial.printf("Bluetooth on for %lu min (firmware update)\n", (unsigned long)(btWindow / 60000));
}

static void btShutDown() {
  if (!btOn) return;
  otaDetach();
  chTilt = nullptr;
  btTiltOn = false;
  BLEDevice::deinit(false);          // false: it can be switched on again later
  btOn = false;
  btConnected = false;
  btAdvertise = false;
  Serial.println("Bluetooth off");
}

// ---------------------------------------------------------------- state
static uint16_t seq = 0;
static uint16_t shots = 0;
static bool radioUp = false;
static uint8_t micMissRun[4] = {0, 0, 0, 0};
static uint8_t micDead = 0;
static uint32_t lastStatusMs = 0;
static uint32_t statusSoonMs = 0;      // send a status early, at this time (0 = no)

// send queue: hits go one at a time and each goes again until the bench says it got it (3 tries).
// One at a time because the radio can't listen while it sends: a packet sent while the bench is acking the last
// one would drown the ack (found by the shot simulator, firmware/sim).
// On a busy range most bangs are other people's (Dec 27: two of three). Likely bullets (good fit, on the frame) go first,
// with their 3 tries; the others (low) go only when nothing else is waiting, and are dropped if there's no room.
struct Pending { uint8_t buf[PKT_HIT_MAX]; uint8_t len; uint16_t seq; uint8_t tries; uint32_t dueMs; bool used; bool low; uint32_t atMs; };
static Pending pending[8];
static uint32_t lastSendMs = 0, lastAckMs = 0;
static bool lastLow = false;                      // the last one sent was an unlikely one: the bench is answering it

// A stuck radio (see config.h): count packets that got no answer, start over when anything comes from the bench.
static uint8_t radioMissed = 0, radioFixes = 0;
static bool statusAnswered = false;               // this bench box answers statuses (bench 0.5.7 and newer)
static uint16_t statusSeq = 0;
static uint32_t statusDueMs = 0, radioFixAt = 0, radioFixWait = RADIO_FIX_MIN_MS;
static void radioHeard() { radioMissed = 0; radioFixWait = RADIO_FIX_MIN_MS; }
static void radioWatch() {
  if (statusDueMs && (int32_t)(millis() - statusDueMs) >= 0) { statusDueMs = 0; if (statusAnswered) radioMissed++; }
  if (radioMissed < RADIO_MISSES || (radioFixAt && millis() - radioFixAt < radioFixWait)) return;
  if (radioFixAt) radioFixWait = radioFixWait * 2 < RADIO_FIX_MAX_MS ? radioFixWait * 2 : RADIO_FIX_MAX_MS;
  radioFixAt = millis() | 1;
  radioMissed = 0;
  if (radioFixes < 255) radioFixes++;
  bool ok = radioRestart();
  Serial.printf("radio: no answer from the bench, restarted our radio (%s)\n", ok ? "ok" : "it did not start");
}

static void pumpSend() {
  if (lastAckMs && millis() - lastAckMs < ACK_HOLD_MS) return;   // the bench said settings come right behind its ack
  // likely bullets: the ones tried least first, and of those the newest, so a fresh shot isn't stuck behind old bangs
  Pending *next = nullptr, *low = nullptr;
  for (auto &p : pending) {
    if (!p.used) continue;
    if (p.low) {
      if (millis() - p.atMs > LOW_KEEP_MS) { p.used = false; continue; }
      if (!low || p.tries < low->tries || (p.tries == low->tries && (int16_t)(p.seq - low->seq) > 0)) low = &p;
      continue;
    }
    if (p.tries > 0 && (int32_t)(millis() - p.dueMs) < 0) return;   // this one is out there, waiting for its ack
    if (p.tries >= SEND_TRIES) { p.used = false; radioMissed++; Serial.printf("radio: no ack for packet %u\n", p.seq); continue; }
    if (!next || p.tries < next->tries || (p.tries == next->tries && (int16_t)(p.seq - next->seq) > 0)) next = &p;
  }
  if (!next) {
    if (low && millis() - lastSendMs > LOW_GAP_MS) {
      if (++low->tries >= LOW_TRIES) low->used = false;    // its last try
      radioSend(low->buf, low->len);
      lastSendMs = millis();
      lastLow = true;
    }
    return;
  }
  if (lastLow && millis() - lastSendMs < ACK_WAIT_MS) return;   // sending now would drown the bench's ack, and ours in it
  radioSend(next->buf, next->len);
  lastSendMs = millis();
  lastLow = false;
  next->tries++;
  next->dueMs = millis() + 130 + random(130);     // the ack comes within ~70 ms
}

// the bench may be answering us right now: a status or position can wait those few ms
static bool airFree() {
  if (lastSendMs && millis() - lastSendMs < ACK_WAIT_MS) return false;
  for (auto &p : pending) if (p.used && !p.low && p.tries > 0 && (int32_t)(millis() - p.dueMs) < 0) return false;
  return true;
}

static void queueSend(const void *pkt, uint8_t len, uint16_t s, bool low = false) {
  Pending *drop = nullptr;                        // no room: the oldest unlikely one makes way, else the oldest of all
  int used = 0;
  for (auto &p : pending) {
    used += p.used;
    if (p.used && (!drop || (p.low && !drop->low) || (p.low == drop->low && (int16_t)(p.seq - drop->seq) < 0))) drop = &p;
  }
  if (used == (int)(sizeof pending / sizeof pending[0]) && drop) drop->used = false;
  for (auto &p : pending) {
    if (!p.used) {
      memcpy(p.buf, pkt, len);
      p.len = len; p.seq = s; p.tries = 0; p.used = true; p.low = low; p.atMs = millis();   // sent from the loop, after it has read the radio
      return;
    }
  }
  Serial.printf("radio: queue full, packet %u not sent\n", s);
}

static void header(PktHeader &h, char type, uint16_t s) {
  h.magic = PKT_MAGIC; h.version = PKT_VERSION; h.type = type; h.pairId = settings.pairId; h.seq = s;
}

static uint16_t batteryMv() {
  pinMode(PIN_ADC_CTRL, OUTPUT);
  digitalWrite(PIN_ADC_CTRL, HIGH);
  delayMicroseconds(200);
  uint32_t mv = analogReadMilliVolts(PIN_BATT);
  digitalWrite(PIN_ADC_CTRL, LOW);
  return (uint16_t)(mv * 4.9f * 1.045f);   // the V4's divider (Meshtastic's figure; check with a meter)
}

// GPS time of a moment given in capture ticks
static void gpsStamp(const ShotTimes &st, uint32_t ticks, uint32_t &sec, uint32_t &us, bool &valid) {
  GpsTime g = gpsTime();
  // the GPS's text for the last pulse or two may not have been read yet: the second still follows from the pulse count
  valid = g.fix && st.ppsCount > 0 && st.ppsCount - g.ppsCount <= 3;
  sec = 0xFFFFFFFF; us = 0;
  if (!valid) return;
  int64_t since = (int64_t)(int32_t)(ticks - st.ppsTicks) / (int64_t)captureTicksPerUs();
  int64_t s = (int64_t)g.utcSecOfDay + (int64_t)(st.ppsCount - g.ppsCount);
  if (since < 0) { since += 1000000; s -= 1; }          // crossed just before the latest PPS edge
  if (since >= 1000000) { valid = false; return; }     // missed a PPS: don't guess
  sec = (uint32_t)((s % 86400 + 86400) % 86400);
  us = (uint32_t)since;
}

static float median(float *v, int n) {
  for (int i = 1; i < n; i++) for (int j = i; j > 0 && v[j] < v[j - 1]; j--) { float t = v[j]; v[j] = v[j - 1]; v[j - 1] = t; }
  return n == 0 ? 0 : (n % 2 ? v[n / 2] : 0.5f * (v[n / 2 - 1] + v[n / 2]));
}

static uint32_t ledOffMs = 0;

// ---------------------------------------------------------------- one event (crack, or a blast / noise to ignore)
static void handleEvent(const ShotTimes &st) {
  const double tpu = captureTicksPerUs();
  int n = 0;
  uint32_t first = 0, last = 0;
  float pulses[4];
  int np = 0;
  for (int i = 0; i < 4; i++) {
    if (!(st.mask & (1 << i))) continue;
    if (n == 0 || (int32_t)(st.ticks[i] - first) < 0) first = st.ticks[i];
    if (n == 0 || (int32_t)(st.ticks[i] - last) > 0) last = st.ticks[i];
    if (st.pulseUs[i] > 0) pulses[np++] = st.pulseUs[i];
    n++;
  }
  float spreadUs = (uint32_t)(last - first) / tpu;
  float pulse = median(pulses, np);
  Serial.printf("event: mics %c%c%c%c, spread %.1f us, pulse %.0f us\n", st.mask & 1 ? '1' : '-',
                st.mask & 2 ? '2' : '-', st.mask & 4 ? '3' : '-', st.mask & 8 ? '4' : '-', spreadUs, pulse);
  // each mic's own time after the first one, and its pulse (for checking mics on the bench, e.g. clap tests)
  Serial.print("  times (us after the first):");
  for (int i = 0; i < 4; i++) {
    if (st.mask & (1 << i)) Serial.printf("  %d: %.1f (pulse %.0f)", i + 1, (uint32_t)(st.ticks[i] - first) / tpu, st.pulseUs[i]);
    else Serial.printf("  %d: -", i + 1);
  }
  Serial.println();
  if (captureAllEdges()) {   // test mode: every time each mic crossed the level in the window
    Serial.print("  every crossing, us after the first (how long it lasted):");
    for (int i = 0; i < 4; i++) {
      Serial.printf("  %d:", i + 1);
      for (int e = 0; e < st.nEdges[i]; e++)
        Serial.printf(" %.0f(%.0f)", (int32_t)(st.edgeTicks[i][e] - first) / tpu, st.edgePulseUs[i][e]);
      if (!st.nEdges[i]) Serial.print(" -");
    }
    Serial.println();
  }
  if (n < 3) { captureListenSoon(); Serial.println("  ignored: fewer than 3 mics"); return; }

  // long pulses: a muzzle blast or other loud noise, not a bullet passing. Ignored (the blast isn't used: GPS gives
  // the time of flight, and at long range, suppressed or beside other shooters it isn't reliable; Sean, Dec 9)
  if (np > 0 && pulse > CRACK_MAX_PULSE_US) { captureListenSoon(); Serial.println("  ignored: long pulses (muzzle blast or noise)"); return; }

  // a crack: solve where it passed
  Tilt tl = tiltAt(st.firstUs64);
  snapr::SolveInput in = {};
  double micXY[4][2];
  micPositions(micXY);
  for (int i = 0; i < 4; i++) {
    if (!(st.mask & (1 << i))) continue;
    in.mic[in.n][0] = micXY[i][0];
    in.mic[in.n][1] = micXY[i][1];
    in.t[in.n] = (int32_t)(st.ticks[i] - first) / tpu * 1e-6;
    in.n++;
  }
  in.c = snapr::speedOfSound(settings.tempC);
  in.v = settings.speedFps * 0.3048;
  in.d = snapr::bulletDirection(tl.ok ? tl.leanDeg : 0, settings.descentDeg, 0);
  uint32_t t0us = micros();
  snapr::SolveResult r = snapr::solve(in);
  uint32_t took = micros() - t0us;

  double distFt = hypot(r.x, r.y) / 0.3048;
  Serial.printf("  hit: x %+.2f in, y %+.2f in (%.1f ft from center), fit %.1f us, lean %.1f deg, %lu us to solve\n",
                r.x / 0.0254, r.y / 0.0254, distFt, r.rmsUs, tl.leanDeg, (unsigned long)took);
  if (!r.ok) { captureListenSoon(); Serial.println("  ignored: solver did not settle"); return; }
  if (settings.limitFt > 0 && distFt > settings.limitFt) { captureListenSoon(); Serial.println("  ignored: beyond the distance limit"); return; }

  // a likely bullet: it fits, and it's on the frame or close to it. Anything else is sent too, but only when the radio is
  // free. (A blast from straight ahead looks like a hit near the middle: Range Book sorts those out by their timing.)
  double ex = 0, ey = 0;
  for (int i = 0; i < 4; i++) { ex = fmax(ex, fabs(micXY[i][0])); ey = fmax(ey, fabs(micXY[i][1])); }
  const bool likely = !(in.n == 4 && r.rmsUs > RMS_MAX_US) && fabs(r.x) < ex + LIKELY_MARGIN_MM / 1000 &&
                      fabs(r.y) < ey + LIKELY_MARGIN_MM / 1000;
  if (!likely) { captureListenSoon(); Serial.println("  not a likely bullet: sent when the radio is free"); }

  // mic health: a mic that keeps missing while the others hear the crack is probably shot or unplugged
  const uint8_t deadBefore = micDead;
  for (int i = 0; i < 4; i++) {
    if (st.mask & (1 << i)) { micMissRun[i] = 0; micDead &= ~(1 << i); }
    else if (++micMissRun[i] >= 3) micDead |= 1 << i;
  }
  if (micDead != deadBefore) statusSoonMs = millis() + 2000;   // tell the bench now (after the hit and its ack)

  PktHit h = {};
  header(h.h, 'H', ++seq);
  h.xMm = (int16_t)constrain(lround(r.x * 1000), -32767, 32767);
  h.yMm = (int16_t)constrain(lround(r.y * 1000), -32767, 32767);
  h.flags = st.mask & 0x0F;
  if (in.n == 4 && r.rmsUs > RMS_MAX_US) h.flags |= 0x10;
  if (in.n == 3) h.flags |= 0x20;
  if (tl.ok) h.flags |= 0x40;
  h.rmsTenthUs = (uint16_t)fminf(r.rmsUs * 10, 65535);
  h.leanCdeg = (int16_t)lroundf(tl.leanDeg * 100);
  h.rollCdeg = (int16_t)lroundf(tl.rollDeg * 100);
  h.swayTenthDeg = (uint8_t)fminf(tl.swayDeg * 10, 255);
  for (int i = 0; i < 4; i++)
    h.dtQuarterUs[i] = (st.mask & (1 << i)) ? (uint16_t)fminf((uint32_t)(st.ticks[i] - first) / tpu * 4, 65534) : 0xFFFF;
  h.pulseUs = (uint16_t)pulse;
  // GPS time of the crossing: first arrival minus how long the shock took to reach that mic
  double lagUs = r.t0 * 1e6;   // times were relative to `first`, so this is negative: crossed before it was heard
  uint32_t crossTicks = first + (uint32_t)(int32_t)lround(lagUs * tpu);
  bool gv;
  gpsStamp(st, crossTicks, h.utcSecOfDay, h.usIntoSec, gv);
  if (gv) h.flags |= 0x80;
  h.batteryMv = batteryMv();
  uint8_t pkt[PKT_HIT_MAX];
  size_t len = sizeof h;
  memcpy(pkt, &h, sizeof h);
  if (captureAllEdges()) {   // test mode: the tail with every crossing (radio.h)
    uint8_t *cnt = pkt + len;
    len += 4;
    for (int i = 0; i < 4; i++) {
      cnt[i] = st.nEdges[i];
      for (int e = 0; e < st.nEdges[i]; e++) {
        PktEdge x;
        x.startHalfUs = (uint16_t)fmin(fmax((int32_t)(st.edgeTicks[i][e] - first) / tpu * 2, 0), 65535);
        float p4 = st.edgePulseUs[i][e] / 4;
        x.pulse4Us = st.edgePulseUs[i][e] <= 0 ? 0 : (uint8_t)fminf(fmaxf(lroundf(p4), 1), 255);
        memcpy(pkt + len, &x, sizeof x);
        len += sizeof x;
      }
    }
  }
  queueSend(pkt, (uint8_t)len, h.h.seq, !likely);

  shots++;
  digitalWrite(PIN_LED, HIGH);
  ledOffMs = millis() + 30;                      // the loop turns it off: no waiting here, the next bang may be close
}

// ---------------------------------------------------------------- status and incoming packets
static uint32_t posDueMs = 0;   // when to send the position (sendPos), 0 = not due
static void sendStatus() {
  PktStatus s = {};
  header(s.h, 'S', ++seq);
  Tilt tl = tiltNow();
  GpsTime g = gpsTime();
  s.batteryMv = batteryMv();
  s.leanCdeg = (int16_t)lroundf(tl.leanDeg * 100);
  s.rollCdeg = (int16_t)lroundf(tl.rollDeg * 100);
  s.swayTenthDeg = (uint8_t)fminf(tl.swayDeg * 10, 255);
  s.flags = (tiltPresent() ? 1 : 0) | (settings.tiltZeroed ? 2 : 0) | (g.fix ? 4 : 0) | (micPos.on ? 8 : 0) | (btOn ? 16 : 0) |
            (captureAllEdges() ? 32 : 0);
  s.sats = g.sats;
  s.micDead = micDead;
  s.micRestLow = captureRestBad();
  s.frameWMm = (uint16_t)settings.frameW_mm;
  s.frameHMm = (uint16_t)settings.frameH_mm;
  s.tempTenthC = (int16_t)lroundf(settings.tempC * 10);
  s.speedFps = (uint16_t)settings.speedFps;
  s.shots = shots;
  s.uptimeS = millis() / 1000;
  s.chipTempC = (int8_t)tl.tempC;
  unsigned v[3] = {0, 0, 0};
  sscanf(FW, "%u.%u.%u", &v[0], &v[1], &v[2]);
  for (int i = 0; i < 3; i++) s.fw[i] = (uint8_t)v[i];
  s.radioFix = radioFixes;
  statusSeq = s.h.seq;
  statusDueMs = (millis() + 1000) | 1;
  radioSend(&s, sizeof s);   // no resend: another comes later
  lastSendMs = millis();     // the bench answers it: hold the next hit a moment, or it drowns the answer
  lastLow = true;
  posDueMs = millis() + 300; // then the position (the bench is busy with Bluetooth for a moment)
}

// the GPS position, minute by minute, for the bench box's distance to the target (gps.h)
static void sendPos() {
  GpsMin m[POS_MINS];
  int n = gpsMinutes(m, POS_MINS);
  if (!n) return;
  PktPos p = {};
  header(p.h, 'P', ++seq);
  p.count = n;
  for (int i = 0; i < n; i++) {
    p.m[i].minute = m[i].minute;
    p.m[i].lat = (int32_t)lround(m[i].lat * 1e7);
    p.m[i].lon = (int32_t)lround(m[i].lon * 1e7);
    p.m[i].altDm = (int16_t)lroundf(constrain(m[i].altM * 10, -32000.0f, 32000.0f));
    p.m[i].n = m[i].n;
  }
  radioSend(&p, sizeof p);
}

// live tilt for plumbing the frame: on while the bench box keeps asking
static uint32_t levelLastMs = 0, levelSentMs = 0;
static bool levelOn = false;
static void levelStop() {
  levelOn = false;
  statusSoonMs = (millis() + 300) | 1;    // one normal report with where it ended up, then the usual pace
  Serial.println("live tilt off");
}
static void levelPump() {
  if (!levelOn) return;
  if (millis() - levelLastMs > LEVEL_HOLD_MS) { levelStop(); return; }
  if (millis() - levelSentMs < LEVEL_EVERY_MS) return;
  levelSentMs = millis();
  PktTilt t = {};
  header(t.h, 'T', ++seq);
  Tilt tl = tiltNow();
  t.leanCdeg = (int16_t)lroundf(tl.leanDeg * 100);
  t.rollCdeg = (int16_t)lroundf(tl.rollDeg * 100);
  t.swayTenthDeg = (uint8_t)fminf(tl.swayDeg * 10, 255);
  t.flags = (tiltPresent() ? 1 : 0) | (settings.tiltZeroed ? 2 : 0);
  radioSend(&t, sizeof t);
}

static void btTiltSay(const char *j) {
  chTilt->setValue(j);
  chTilt->notify();
}
static void btTiltPump() {
  static uint32_t sentMs = 0;
  if (!btOn || !chTilt || !btConnected) { btTiltOn = false; btTiltCmd = 0; return; }
  const char c = btTiltCmd;
  btTiltCmd = 0;
  if (c == '1' || c == '0') btTiltOn = c == '1';
  else if (c == 'Z') { btTiltSay(tiltZero() ? "{\"zero\":1}" : "{\"zero\":0}"); statusSoonMs = (millis() + 500) | 1; }
  else if (c == 'T') { btTiltSay(tiltTipped() ? "{\"tipped\":1}" : "{\"tipped\":0}"); statusSoonMs = (millis() + 500) | 1; }
  if (!btTiltOn || millis() - sentMs < BT_TILT_EVERY_MS) return;
  sentMs = millis();
  Tilt t = tiltNow();
  char j[72];
  snprintf(j, sizeof j, "{\"tl\":[%.2f,%.2f,%.1f,%d]}", t.leanDeg, t.rollDeg, t.swayDeg, (tiltPresent() ? 1 : 0) | (settings.tiltZeroed ? 2 : 0));
  btTiltSay(j);
}

static void handlePacket(const uint8_t *buf, int len) {
  if (len < (int)sizeof(PktHeader)) return;
  const PktHeader *h = (const PktHeader *)buf;
  if (h->magic != PKT_MAGIC || h->version != PKT_VERSION) return;
  static uint16_t oldPair = 0;         // the number before the last change (0 = none)
  if (h->type == 'N' && len >= (int)sizeof(PktPair)) {
    const uint16_t want = ((const PktPair *)buf)->newPair;
    const bool repeat = oldPair && h->pairId == oldPair && want == settings.pairId;   // our ack got lost: say it again
    if (!want || (h->pairId != settings.pairId && !repeat)) return;
    PktAck a;
    header(a.h, 'A', h->seq);
    a.h.pairId = h->pairId;            // the bench box is still on the old number
    if (!repeat && want != settings.pairId) {
      oldPair = settings.pairId;
      settings.pairId = want;
      saveSettings();
      Serial.printf("pair number is now %u (was %u)\n", want, oldPair);
    }
    radioSend(&a, sizeof a);
    statusSoonMs = (millis() + 1500) | 1;
    return;
  }
  if (h->pairId != settings.pairId) return;
  radioHeard();
  if (h->type == 'L' && len >= (int)sizeof(PktLevel)) {
    const bool on = ((const PktLevel *)buf)->on != 0;
    levelLastMs = millis();
    if (on && !levelOn) Serial.println("live tilt on");
    if (!on && levelOn) levelStop();
    levelOn = on;
    return;
  }
  if (h->type == 'A') {
    if (len > (int)sizeof(PktAck) && buf[sizeof(PktAck)]) lastAckMs = millis() | 1;   // settings are right behind it: listen
    if (statusSeq && h->seq == statusSeq) { statusAnswered = true; statusDueMs = 0; }
    for (auto &p : pending) if (p.used && p.seq == h->seq) p.used = false;
  } else if (h->type == 'C' && len >= (int)sizeof(PktConfig)) {
    const PktConfig *c = (const PktConfig *)buf;
    if (c->frameWMm) settings.frameW_mm = c->frameWMm;
    if (c->frameHMm) settings.frameH_mm = c->frameHMm;
    if (c->tempTenthC != -32768) settings.tempC = c->tempTenthC / 10.0f;
    if (c->speedFps) settings.speedFps = c->speedFps;
    if (c->descentCdeg != -32768) settings.descentDeg = c->descentCdeg / 100.0f;
    if (c->limitFt != 255) settings.limitFt = c->limitFt;
    if (c->command == 1) tiltZero();
    if (c->command == 6) Serial.println(tiltTipped() ? "learned which way the box faces" : "not learned: zero it plumb first, then tip it back 2 to 25 degrees");
    if (c->command == 2 || c->command == 3) setCrackDown(c->command == 3, true);
    if (c->command == 7 || c->command == 8) setAllEdges(c->command == 7, true);
    saveSettings();
    PktAck a;
    header(a.h, 'A', h->seq);
    radioSend(&a, sizeof a);
    Serial.println("config received from the bench");
    if (c->command == 4) btStartUp(BT_WINDOW_MS);  // after the ack: starting Bluetooth takes a moment
    if (c->command == 5) btShutDown();
    sendStatus();
  } else if (h->type == 'M' && len >= (int)sizeof(PktMics)) {
    const PktMics *m = (const PktMics *)buf;
    micPos.on = m->on != 0;
    if (micPos.on)
      for (int i = 0; i < 4; i++) { micPos.xy[i][0] = m->xyMm[i][0]; micPos.xy[i][1] = m->xyMm[i][1]; }
    saveMicPos();
    PktAck a;
    header(a.h, 'A', h->seq);
    radioSend(&a, sizeof a);
    Serial.println(micPos.on ? "mic positions from a photo received from the bench" : "back to the frame rectangle (bench)");
    sendStatus();
  }
}

// ---------------------------------------------------------------- USB serial commands
static void showSettings() {
  Tilt tl = tiltNow();
  GpsTime g = gpsTime();
  Serial.printf("firmware %s | Bluetooth %s | radio set up for a Heltec V4.%d%s\n", FW, btOn ? "on" : "off", radioBoard(),
                captureAllEdges() ? " | TEST MODE: every crossing reported (edges off ends it)" : "");
  Serial.printf("pair %u | crack %s | frame %.1f x %.1f mm | temp %.1f C | speed %.0f fps | descent %.2f deg | limit %.0f ft\n",
                settings.pairId, captureDown() ? "DOWN" : "UP", settings.frameW_mm, settings.frameH_mm, settings.tempC, settings.speedFps,
                settings.descentDeg, settings.limitFt);
  if (micPos.on)
    Serial.printf("mics from a photo (mm from the center, x right, y up): 1 (%.0f, %.0f)  2 (%.0f, %.0f)  3 (%.0f, %.0f)  4 (%.0f, %.0f); the frame size isn't used\n",
                  micPos.xy[0][0], micPos.xy[0][1], micPos.xy[1][0], micPos.xy[1][1], micPos.xy[2][0], micPos.xy[2][1],
                  micPos.xy[3][0], micPos.xy[3][1]);
  Serial.printf("tilt: %s%s, lean %.2f deg, roll %.2f deg, sway %.1f deg | GPS %s, %u sats | battery %u mV\n",
                tiltPresent() ? "found" : "NOT FOUND", settings.tiltZeroed ? "" : " (not zeroed)", tl.leanDeg,
                tl.rollDeg, tl.swayDeg, g.fix ? "fix" : "no fix", g.sats, batteryMv());
  GpsDiag gd = gpsDiag();
  Serial.printf("GPS data: %lu bytes, %lu lines, %u satellites in view, %lu PPS pulses%s\n", (unsigned long)gd.bytes,
                (unsigned long)gd.lines, gd.inView, (unsigned long)capturePpsCount(),
                gd.bytes == 0 ? " (nothing from the GPS: check its plug and cable)" : "");
  GpsPos p = gpsPos();
  GpsMin gm[GPS_KEEP_MIN];
  int nm = gpsMinutes(gm, GPS_KEEP_MIN);
  if (p.ok)
    Serial.printf("GPS position %.7f, %.7f, %.1f m up, HDOP %.1f | %d minutes averaged%s\n", p.lat, p.lon, p.altM, p.hdop, nm,
                  p.hdop > GPS_MAX_HDOP ? " (HDOP too high: not used)" : "");
  else Serial.println("GPS position: none yet");
  uint8_t bad = captureRestBad();
  for (int i = 0; i < 4; i++)
    if (bad & (1 << i))
      Serial.printf("warning: mic %d's level is too close to rest: turn pot %d %s a little\n", i + 1, i + 1,
                    captureDown() ? "down" : "up");
}

static void selfTest(float xIn, float yIn) {
  // made-up crack through (x, y): exact times, solved the same way as a real one
  double mic[4][2];
  micPositions(mic);
  double c = snapr::speedOfSound(settings.tempC), v = settings.speedFps * 0.3048, t[4];
  snapr::Vec3 d = snapr::bulletDirection(0, 0, 0);
  snapr::arrivalTimes(mic, 4, xIn * 0.0254, yIn * 0.0254, 0, c, v, d, t);
  snapr::SolveInput in = {};
  in.n = 4; in.c = c; in.v = v; in.d = d;
  for (int i = 0; i < 4; i++) { in.mic[i][0] = mic[i][0]; in.mic[i][1] = mic[i][1]; in.t[i] = t[i]; }
  uint32_t t0 = micros();
  snapr::SolveResult r = snapr::solve(in);
  Serial.printf("test: put in (%.2f, %.2f) in, got (%.3f, %.3f) in, %lu us to solve\n", xIn, yIn, r.x / 0.0254,
                r.y / 0.0254, (unsigned long)(micros() - t0));
}

// `radio N` on USB: what our own radio does to the mics. Sends N status packets and lists every mic edge around each
// one, timed from the start and from the end of the send (edges the program ignores are listed too).
static void radioTest(int n) {
  n = constrain(n, 1, 20);
  for (int k = 0; k < n; k++) {
    captureEdgeLog(true);
    delay(40);
    sendStatus();
    delay(40);
    captureEdgeLog(false);
    int64_t from, end;
    captureLastSend(from, end);
    Serial.printf("send %d, %.1f ms long:", k + 1, (end - from) / 1000.0);
    const int cnt = captureEdgeLogCount();
    bool any = false;
    for (int i = 0; i < cnt; i++) {
      int64_t at, endAt = 0;
      int mic;
      bool start;
      captureEdgeLogGet(i, at, mic, start);
      if (!start) continue;
      for (int j = i + 1; j < cnt; j++) {
        int64_t a2;
        int m2;
        bool s2;
        captureEdgeLogGet(j, a2, m2, s2);
        if (m2 != mic) continue;
        if (!s2) endAt = a2;
        break;
      }
      Serial.printf("  mic %d %.2f ms after the start (%+.2f ms from the end)", mic + 1, (at - from) / 1000.0, (at - end) / 1000.0);
      if (endAt) Serial.printf(" for %ld us", (long)(endAt - at));
      any = true;
    }
    Serial.println(any ? "" : "  no mic fired");
    delay(250);
  }
  Serial.printf("edges %.1f to %.1f ms after a send starts are thrown out (%lu so far); the others above would count as sound\n",
                RADIO_ON_FROM_US / 1000.0, RADIO_ON_TO_US / 1000.0, (unsigned long)captureOnBlips());
}

static void command(String s) {
  s.trim();
  float a = 0, b = 0;
  if (s == "help") {
    Serial.println("show | frame W H (mm, mic center to center) | temp C | speed FPS (at the target) | descent DEG");
    Serial.println("limit FT (0 = none) | pair N | zero (frame is plumb now) | tipped (frame is tipped straight back now) | test X Y (inches) | status");
    Serial.println("bt on | bt off (Bluetooth for a firmware update; goes off by itself after 10 min; on by itself for 2 min at power-on)");
    Serial.println("crack up | crack down (which way the mic signal jumps; DOWN: set the pots below rest)");
    Serial.println("edges on | edges off (test mode: report every time each mic crosses its level, not only the first; hits take longer to send)");
    Serial.println("mics X1 Y1 X2 Y2 X3 Y3 X4 Y4 (mm from the center, x right, y up, from a photo) | mics off (back to the frame)");
    Serial.println("radio N (sends N status packets and lists every mic our own radio set off, and when)");
  } else if (s == "show") showSettings();
  else if (s == "mics off") { micPos.on = false; saveMicPos(); showSettings(); }
  else if (s.startsWith("mics ")) {
    float v[8];
    if (sscanf(s.c_str(), "mics %f %f %f %f %f %f %f %f", &v[0], &v[1], &v[2], &v[3], &v[4], &v[5], &v[6], &v[7]) == 8) {
      for (int i = 0; i < 4; i++) { micPos.xy[i][0] = v[2 * i]; micPos.xy[i][1] = v[2 * i + 1]; }
      micPos.on = true;
      saveMicPos();
      showSettings();
    } else Serial.println("mics X1 Y1 X2 Y2 X3 Y3 X4 Y4 (8 numbers, mm), or mics off");
  }
  else if (sscanf(s.c_str(), "frame %f %f", &a, &b) == 2) { settings.frameW_mm = a; settings.frameH_mm = b; saveSettings(); showSettings(); }
  else if (sscanf(s.c_str(), "temp %f", &a) == 1) { settings.tempC = a; saveSettings(); showSettings(); }
  else if (sscanf(s.c_str(), "speed %f", &a) == 1) { settings.speedFps = a; saveSettings(); showSettings(); }
  else if (sscanf(s.c_str(), "descent %f", &a) == 1) { settings.descentDeg = a; saveSettings(); showSettings(); }
  else if (sscanf(s.c_str(), "limit %f", &a) == 1) { settings.limitFt = a; saveSettings(); showSettings(); }
  else if (sscanf(s.c_str(), "pair %f", &a) == 1) { settings.pairId = (uint16_t)a; saveSettings(); showSettings(); }
  else if (s == "crack up" || s == "crack down") { setCrackDown(s == "crack down", true); showSettings(); }
  else if (s == "edges on" || s == "edges off") { setAllEdges(s == "edges on", true); showSettings(); }
  else if (s == "bt on") btStartUp(BT_WINDOW_MS);
  else if (s == "bt off") btShutDown();
  else if (s == "zero") Serial.println(tiltZero() ? "tilt zeroed: this is plumb" : "no tilt sensor");
  else if (s == "tipped") Serial.println(tiltTipped() ? "learned which way the box faces" : "not learned: zero it plumb first, then tip it back 2 to 25 degrees");
  else if (sscanf(s.c_str(), "test %f %f", &a, &b) == 2) selfTest(a, b);
  else if (s == "status") { statusSoonMs = millis() | 1; Serial.println("status sent"); }
  else if (s == "radio" || sscanf(s.c_str(), "radio %f", &a) == 1) radioTest(a > 0 ? (int)a : 5);
  else if (s.length()) Serial.println("? type help");
}

// ---------------------------------------------------------------- setup / loop
void setup() {
  pinMode(PIN_LED, OUTPUT);
  digitalWrite(PIN_LED, LOW);
  Serial.begin(115200);
  uint32_t t0 = millis();
  while (!Serial && millis() - t0 < 2000) delay(10);
  Serial.printf("\nSNAPR target unit %s\n", FW);
  otaBegin("target", FW, FW_MARK);
  loadSettings();
  randomSeed(esp_random());
  if (!tiltBegin()) Serial.println("tilt sensor not found: hits will assume the frame is plumb");
  gpsBegin();
  radioUp = radioBegin();
  if (!radioUp) Serial.println("radio not working: hits only on USB");
  if (!captureBegin()) Serial.println("CAPTURE FAILED: no mics");
  radioSendingHook = captureRadioSending;
  radioSentHook = captureRadioSent;
  prefs.begin("snapr", true);
  bool down = prefs.getBool("down", false), edges = prefs.getBool("edges", false);
  prefs.end();
  setCrackDown(down, false);
  setAllEdges(edges, false);
  showSettings();
  // just switched on: Bluetooth for 2 min, so it can be updated without the bench box. Not after a restart by itself (an
  // update, a crash, a weak battery): that could be in the middle of shooting.
  if (esp_reset_reason() == ESP_RST_POWERON) btStartUp(BT_POWERON_MS);
  Serial.println("listening (type help)");
  sendStatus();
}

void loop() {
  otaKeepOrGoBack(radioUp);  // Bluetooth is asked for by radio, so a new program whose radio fails couldn't be updated again
  otaLoop();
  if (otaBusy()) {           // nothing else while an update comes in: mic events are thrown away, nothing is sent
    if (captureEventReady()) { ShotTimes st; captureTake(st); captureRearm(); }
    gpsPoll();
    delay(1);
    return;
  }
  if (btOn) {
    if (btConnected) btOffAt = millis() + btWindow;
    if (btAdvertise) { btAdvertise = false; delay(200); BLEDevice::startAdvertising(); }
    if ((int32_t)(millis() - btOffAt) >= 0) { btShutDown(); statusSoonMs = millis() | 1; }
  }
  btTiltPump();
  if (captureEventReady()) {
    ShotTimes st;
    captureTake(st);
    captureRearm();        // listening again now (capture.cpp ignores the next LOCKOUT_MS: ringing, echoes)
    handleEvent(st);       // sending the hit takes ~70 ms; the mics keep listening meanwhile
  }
  if (ledOffMs && (int32_t)(millis() - ledOffMs) >= 0) { ledOffMs = 0; digitalWrite(PIN_LED, LOW); }
  gpsPoll();
  uint8_t buf[64];
  int n = radioReceive(buf, sizeof buf);
  if (n > 0) handlePacket(buf, n);
  pumpSend();
  radioWatch();
  levelPump();
  const uint32_t every = millis() < STATUS_SETUP_FOR_MS ? STATUS_SETUP_MS : STATUS_EVERY_MS;
  if ((millis() - lastStatusMs > every || (statusSoonMs && (int32_t)(millis() - statusSoonMs) >= 0)) && airFree()) {
    lastStatusMs = millis();
    statusSoonMs = 0;
    sendStatus();
  }
  if (posDueMs && (int32_t)(millis() - posDueMs) >= 0 && airFree()) { posDueMs = 0; sendPos(); }
  static String line;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') { command(line); line = ""; }
    else if (line.length() < 80) line += c;
  }
  delay(1);
}
