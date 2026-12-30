// SNAPR target box with a Teensy 4.1: the Heltec's program (drafted Dec 29, 2026; NOT yet run on hardware)
//
// Heltec WiFi LoRa 32 V4 (ESP32-S3) with GPS, in the second kind of target box. The Teensy beside it listens to the
// mics, reads the tilt sensor and works out each hit (firmware/SnaprEars). This board is the talking half:
//   1. takes each hit from the Teensy as a line of text      link.cpp (the same file on the Teensy), firmware/LINK.md
//   2. sends it to the bench box by LoRa                     radio.cpp, the same packets as the first box (PROTOCOL.md there)
//   3. reads the GPS's text and tells the Teensy the second  gps.cpp
//   4. keeps the settings and hands them to the Teensy
//   5. Bluetooth for firmware updates and the live tilt, the battery
// It is the first box's program (firmware/SnaprTarget) with the measuring taken out: no capture, no solver, no tilt
// sensor code. The bench box and Range Book can't tell the two boxes apart.
//
// USB serial (115200) prints every hit and takes commands; type "help".
//
// Build:  arduino-cli compile --fqbn esp32:esp32:heltec_wifi_lora_32_V4:CDCOnBoot=cdc firmware/SnaprTargetRadio
// Needs the RadioLib library (arduino-cli lib install RadioLib).

#include <Arduino.h>
#include <Preferences.h>
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLE2902.h>
#include <esp_bt.h>
#include "config.h"
#include "capture.h"
#include "gps.h"
#include "radio.h"
#include "ota.h"
#include "link.h"
#include "hitpacket.h"

static const char *FW = "1.0.0";                    // above every 0.x, so the first box's file never looks newer
static const char *FW_MARK = "SNAPR-FW:target2:";   // an update must carry this: the first box's file and the bench's are refused

// the tilt as the Teensy last reported it (up here so the Arduino build sees it before the functions that use it)
struct Tilt { float leanDeg, rollDeg, swayDeg, tempC; };

Settings settings;
MicPos micPos;
static Preferences prefs;
static bool cfgChanged = true;       // the settings were changed here: tell the Teensy now, don't wait for its next status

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
  cfgChanged = true;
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

void saveSettings() {
  prefs.begin("snapr", false);
  prefs.putBytes("s", &settings, sizeof(Settings));
  prefs.end();
  cfgChanged = true;
}

// ---------------------------------------------------------------- the Teensy (firmware/LINK.md)
static HardwareSerial &linkSerial = Serial2;   // Serial is USB, Serial1 is the GPS (gps.cpp)
static snaprlink::Reader linkReader;
static snaprlink::Status teensy = {};          // the latest status line
static uint32_t teensyAtMs = 0;                // when it came (0 = none yet)
static bool teensySeen = false;                // it was answering last time we looked (for the one line on USB)
static uint32_t cfgSentMs = 0, gpsSentMs = 0;
static bool cfgDiffers = false;                // the Teensy's latest status named other settings than ours
static uint32_t gpsSentSec = 0xFFFFFFFF;
static uint32_t statusSoonMs = 0;              // send a status early, at this time (0 = no)

static bool teensyUp() { return teensyAtMs && millis() - teensyAtMs < TEENSY_GONE_MS; }
static bool tiltPresent() { return teensyUp() && (teensy.tilt & 1); }
static bool tiltZeroed() { return teensyUp() && (teensy.tilt & 2); }
// what the first box's tiltNow() gave, from the Teensy's latest status (never more than a third of a second old)
static Tilt tiltNow() {
  if (!tiltPresent()) return {0, 0, 0, 0};
  return {teensy.leanCdeg / 100.0f, teensy.rollCdeg / 100.0f, teensy.swayTenthDeg / 10.0f, (float)teensy.chipTempC};
}

static void linkWrite(const char *line, int len) {
  if (len > 0) linkSerial.write((const uint8_t *)line, len);
}

static snaprlink::Config linkConfig() {
  snaprlink::Config c = {};
  c.frameWMm = (uint16_t)lroundf(settings.frameW_mm);
  c.frameHMm = (uint16_t)lroundf(settings.frameH_mm);
  c.tempTenthC = (int16_t)lroundf(settings.tempC * 10);
  c.speedFps = (uint16_t)lroundf(settings.speedFps);
  c.descentCdeg = (int16_t)lroundf(settings.descentDeg * 100);
  c.limitFt = (uint8_t)constrain(lroundf(settings.limitFt), 0L, 255L);
  c.micsOn = micPos.on ? 1 : 0;
  for (int i = 0; i < 4; i++) { c.micXyMm[i][0] = (int16_t)lroundf(micPos.xy[i][0]); c.micXyMm[i][1] = (int16_t)lroundf(micPos.xy[i][1]); }
  return c;
}

static void sendConfig() {
  char b[snaprlink::MAX_LINE + 8];
  linkWrite(b, snaprlink::write(b, sizeof b, linkConfig()));
  cfgSentMs = millis() | 1;
  cfgChanged = false;
}

// zero / tipped are done by the Teensy and take it half a second. Who is waiting for the answer:
static struct { uint32_t askedMs; bool bt; } waitFor[2];   // [0] zero ('Z'), [1] tipped ('K')
static void sendCommand(char what, int32_t a = 0, int32_t b = 0, bool fromBt = false) {
  char line[64];
  linkWrite(line, snaprlink::write(line, sizeof line, snaprlink::Command{what, a, b}));
  if (what == 'Z' || what == 'K') {
    auto &w = waitFor[what == 'K'];
    w.askedMs = millis() | 1;
    w.bt = w.bt || fromBt;
  }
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
static bool radioUp = false;
static uint8_t micMissRun[4] = {0, 0, 0, 0};
static uint8_t micDead = 0;
static uint32_t lastStatusMs = 0;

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
  digitalWrite(PIN_RADIO_BUSY, LOW);              // nothing is being sent while the radio starts over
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

static uint32_t ledOffMs = 0;

// ---------------------------------------------------------------- one hit from the Teensy
static void handleHit(const snaprlink::Hit &m) {
  const int n = hitMics(m.mask);
  const bool madeUp = m.flags & 2;
  Serial.printf("hit %lu from the Teensy%s: x %+.2f in, y %+.2f in, mics %c%c%c%c, fit %.1f us%s%s\n", (unsigned long)m.n,
                madeUp ? " (made up: test)" : "", m.xMm / 25.4, m.yMm / 25.4, m.mask & 1 ? '1' : '-', m.mask & 2 ? '2' : '-',
                m.mask & 4 ? '3' : '-', m.mask & 8 ? '4' : '-', m.fitTenthUs / 10.0f, m.gps ? "" : ", no GPS time",
                m.flags & 4 ? ", our radio was sending while it was recorded" : "");
  if (n < 3) { Serial.println("  ignored: fewer than 3 mics"); return; }   // the Teensy shouldn't send these at all
  double micXY[4][2];
  micPositions(micXY);
  PktHit h = {};
  const bool likely = hitToPacket(m, micXY, RMS_MAX_US, LIKELY_MARGIN_MM, h);
  if (!likely) Serial.println("  not a likely bullet: sent when the radio is free");

  // mic health: a mic that keeps missing while the others hear the crack is probably shot or unplugged
  if (!madeUp) {
    const uint8_t deadBefore = micDead;
    for (int i = 0; i < 4; i++) {
      if (m.mask & (1 << i)) { micMissRun[i] = 0; micDead &= ~(1 << i); }
      else if (++micMissRun[i] >= 3) micDead |= 1 << i;
    }
    if (micDead != deadBefore) statusSoonMs = millis() + 2000;   // tell the bench now (after the hit and its ack)
  }

  header(h.h, 'H', ++seq);
  h.batteryMv = batteryMv();
  queueSend(&h, sizeof h, h.h.seq, !likely);
  digitalWrite(PIN_LED, HIGH);
  ledOffMs = millis() + 30;                      // the loop turns it off: no waiting here, the next bang may be close
}

// ---------------------------------------------------------------- Bluetooth tilt answers (also used by linkPoll)
static void btTiltSay(const char *j) {
  if (!btOn || !chTilt || !btConnected) return;
  chTilt->setValue(j);
  chTilt->notify();
}

// the Teensy's answer to zero / tipped (ok = false also when it never answered)
static void commandDone(char what, bool ok) {
  auto &w = waitFor[what == 'K'];
  if (what == 'Z') Serial.println(ok ? "tilt zeroed: this is plumb" : "no tilt sensor");
  else Serial.println(ok ? "learned which way the box faces" : "not learned: zero it plumb first, then tip it back 2 to 25 degrees");
  if (w.bt) btTiltSay(what == 'Z' ? (ok ? "{\"zero\":1}" : "{\"zero\":0}") : (ok ? "{\"tipped\":1}" : "{\"tipped\":0}"));
  w.askedMs = 0;
  w.bt = false;
  statusSoonMs = (millis() + 500) | 1;
}

// ---------------------------------------------------------------- lines from and to the Teensy
static void linkPoll(bool hitsToo) {
  while (linkSerial.available()) {
    if (!linkReader.feed((char)linkSerial.read())) continue;
    const char *l = linkReader.line();
    snaprlink::Status s;
    snaprlink::Hit h;
    snaprlink::Reply r;
    if (snaprlink::read(l, s)) {
      const bool first = !teensyAtMs;
      teensy = s;
      teensyAtMs = millis() | 1;
      cfgDiffers = s.cfgSum != snaprlink::configSum(linkConfig());   // it is using other settings than ours (or none yet)
      if (first) statusSoonMs = (millis() + 500) | 1;     // the first status went out before the Teensy had spoken
    } else if (snaprlink::read(l, h)) {
      if (hitsToo) handleHit(h);
    } else if (snaprlink::read(l, r)) {
      if (r.what == 'Z' || r.what == 'K') commandDone(r.what, r.ok);
      else Serial.printf("the Teensy answered command %c: %s\n", r.what, r.ok ? "done" : "it didn't work");
    } else Serial.printf("a line from the Teensy this program doesn't know: %s\n", l);
  }
  const bool up = teensyUp();
  if (up != teensySeen) {
    teensySeen = up;
    if (up) Serial.printf("the Teensy is answering (its program %u.%u.%u)\n", teensy.fw[0], teensy.fw[1], teensy.fw[2]);
    else { Serial.println("NOTHING FROM THE TEENSY for 3 s: no hits, no tilt. Is it switched on, and are holes 4 and 3 wired to it?"); statusSoonMs = millis() | 1; }
  }
  for (int i = 0; i < 2; i++)
    if (waitFor[i].askedMs && millis() - waitFor[i].askedMs > COMMAND_WAIT_MS) commandDone(i ? 'K' : 'Z', false);

  // the settings: whenever the Teensy is using other ones (or none), and every 10 s anyway
  if (cfgChanged || !cfgSentMs || millis() - cfgSentMs > CONFIG_EVERY_MS || (up && cfgDiffers && millis() - cfgSentMs > 400)) sendConfig();

  // which second it is: once for every new second the GPS's text gives, and once a second while there is no fix
  // The second of the latest pulse = the second the text last named, plus the pulses counted since. More than 3
  // pulses with no text: the GPS has stopped talking, don't guess (the first box's rule for stamping a hit).
  GpsTime g = gpsTime();
  const uint32_t since = capturePpsCount() - g.ppsCount;
  const bool fix = g.fix && since <= 3;
  const uint32_t sec = fix ? (g.utcSecOfDay + since) % 86400 : 0xFFFFFFFF;
  if ((fix && sec != gpsSentSec) || (!fix && millis() - gpsSentMs > 1000)) {
    char line[48];
    linkWrite(line, snaprlink::write(line, sizeof line, snaprlink::Gps{(uint8_t)(fix ? 1 : 0), fix ? sec : 0, g.sats}));
    gpsSentSec = sec;
    gpsSentMs = millis();
  }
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
  s.flags = (tiltPresent() ? 1 : 0) | (tiltZeroed() ? 2 : 0) | (g.fix ? 4 : 0) | (micPos.on ? 8 : 0) | (btOn ? 16 : 0);
  s.sats = g.sats;
  s.micDead = micDead;
  s.micRestLow = teensyUp() ? (teensy.restBad & 0x0F) : 0;
  s.frameWMm = (uint16_t)settings.frameW_mm;
  s.frameHMm = (uint16_t)settings.frameH_mm;
  s.tempTenthC = (int16_t)lroundf(settings.tempC * 10);
  s.speedFps = (uint16_t)settings.speedFps;
  s.shots = (uint16_t)teensy.hits;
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
  t.flags = (tiltPresent() ? 1 : 0) | (tiltZeroed() ? 2 : 0);
  radioSend(&t, sizeof t);
}

static void btTiltPump() {
  static uint32_t sentMs = 0;
  if (!btOn || !chTilt || !btConnected) { btTiltOn = false; btTiltCmd = 0; return; }
  const char c = btTiltCmd;
  btTiltCmd = 0;
  if (c == '1' || c == '0') btTiltOn = c == '1';
  else if (c == 'Z') sendCommand('Z', 0, 0, true);     // the answer goes back from commandDone()
  else if (c == 'T') sendCommand('K', 0, 0, true);
  if (!btTiltOn || millis() - sentMs < BT_TILT_EVERY_MS) return;
  sentMs = millis();
  Tilt t = tiltNow();
  char j[72];
  snprintf(j, sizeof j, "{\"tl\":[%.2f,%.2f,%.1f,%d]}", t.leanDeg, t.rollDeg, t.swayDeg, (tiltPresent() ? 1 : 0) | (tiltZeroed() ? 2 : 0));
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
    if (c->command == 1) sendCommand('Z');         // the Teensy has the tilt sensor: its answer comes in half a second
    if (c->command == 6) sendCommand('K');
    if (c->command == 2 || c->command == 3) Serial.println("crack up / down from the bench: this box doesn't use it (the Teensy finds the crack either way)");
    if (c->command == 7 || c->command == 8) Serial.println("test mode from the bench: this box doesn't use it (the Teensy records every bang)");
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
  Serial.printf("firmware %s (target box with a Teensy) | Bluetooth %s | radio set up for a Heltec V4.%d\n", FW, btOn ? "on" : "off", radioBoard());
  Serial.printf("pair %u | frame %.1f x %.1f mm | temp %.1f C | speed %.0f fps | descent %.2f deg | limit %.0f ft\n",
                settings.pairId, settings.frameW_mm, settings.frameH_mm, settings.tempC, settings.speedFps,
                settings.descentDeg, settings.limitFt);
  if (micPos.on)
    Serial.printf("mics from a photo (mm from the center, x right, y up): 1 (%.0f, %.0f)  2 (%.0f, %.0f)  3 (%.0f, %.0f)  4 (%.0f, %.0f); the frame size isn't used\n",
                  micPos.xy[0][0], micPos.xy[0][1], micPos.xy[1][0], micPos.xy[1][1], micPos.xy[2][0], micPos.xy[2][1],
                  micPos.xy[3][0], micPos.xy[3][1]);
  if (teensyUp()) {
    Serial.printf("Teensy: answering, program %u.%u.%u | bangs %lu, hits %lu, lost %u | card %s | GPS pulse %s | settings %s\n",
                  teensy.fw[0], teensy.fw[1], teensy.fw[2], (unsigned long)teensy.bangs, (unsigned long)teensy.hits, teensy.lost,
                  teensy.card ? "ok" : "none", teensy.pps ? "seen" : "NOT seen (hole 41 to its hole 2)",
                  teensy.cfgSum == snaprlink::configSum(linkConfig()) ? "taken" : "not taken yet");
    for (int i = 0; i < 4; i++)
      if (teensy.restBad & (1 << i)) Serial.printf("warning: mic %d's rest level is wrong: is its pod plugged in?\n", i + 1);
  } else Serial.println(teensyAtMs ? "Teensy: NOT ANSWERING (nothing for 3 s): no hits, no tilt" : "Teensy: NOT ANSWERING (nothing since switch-on): no hits, no tilt");
  Serial.printf("lines from the Teensy thrown away (damaged): %lu\n", (unsigned long)linkReader.bad);
  Serial.printf("tilt (on the Teensy): %s%s, lean %.2f deg, roll %.2f deg, sway %.1f deg | GPS %s, %u sats | battery %u mV\n",
                tiltPresent() ? "found" : "NOT FOUND", tiltZeroed() ? "" : " (not zeroed)", tl.leanDeg,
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
}

static void command(String s) {
  s.trim();
  float a = 0, b = 0;
  if (s == "help") {
    Serial.println("show | frame W H (mm, mic center to center) | temp C | speed FPS (at the target) | descent DEG");
    Serial.println("limit FT (0 = none) | pair N | zero (frame is plumb now) | tipped (frame is tipped straight back now) | status");
    Serial.println("test X Y (inches: the Teensy makes up a hit there and it goes all the way to the bench box, like a real one)");
    Serial.println("bt on | bt off (Bluetooth for a firmware update; goes off by itself after 10 min; on by itself for 2 min at power-on)");
    Serial.println("mics X1 Y1 X2 Y2 X3 Y3 X4 Y4 (mm from the center, x right, y up, from a photo) | mics off (back to the frame)");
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
  else if (s == "bt on") btStartUp(BT_WINDOW_MS);
  else if (s == "bt off") btShutDown();
  else if (s == "zero") { sendCommand('Z'); Serial.println("asked the Teensy to zero the tilt..."); }
  else if (s == "tipped") { sendCommand('K'); Serial.println("asked the Teensy to learn which way the box faces..."); }
  else if (sscanf(s.c_str(), "test %f %f", &a, &b) == 2) {
    sendCommand('T', (int32_t)lroundf(a * 25.4f), (int32_t)lroundf(b * 25.4f));
    Serial.printf("asked the Teensy for a made-up hit at (%.2f, %.2f) in%s\n", a, b, teensyUp() ? "" : " (but it isn't answering)");
  }
  else if (s == "status") { statusSoonMs = millis() | 1; Serial.println("status sent"); }
  else if (s.length()) Serial.println("? type help");
}

// ---------------------------------------------------------------- setup / loop
static void radioBusyOn() { digitalWrite(PIN_RADIO_BUSY, HIGH); }
static void radioBusyOff() { digitalWrite(PIN_RADIO_BUSY, LOW); }

void setup() {
  pinMode(PIN_LED, OUTPUT);
  digitalWrite(PIN_LED, LOW);
  pinMode(PIN_RADIO_BUSY, OUTPUT);
  digitalWrite(PIN_RADIO_BUSY, LOW);
  Serial.begin(115200);
  uint32_t t0 = millis();
  while (!Serial && millis() - t0 < 2000) delay(10);
  Serial.printf("\nSNAPR target unit %s (with a Teensy)\n", FW);
  otaBegin("target2", FW, FW_MARK);
  loadSettings();
  randomSeed(esp_random());
  ppsBegin();
  gpsBegin();
  linkSerial.setRxBufferSize(1024);    // a radio send holds the loop for ~75 ms: room for what the Teensy says meanwhile
  linkSerial.begin(snaprlink::BAUD, SERIAL_8N1, PIN_LINK_RX, PIN_LINK_TX);
  radioSendingHook = radioBusyOn;      // the Teensy sees on this wire when our radio is sending
  radioSentHook = radioBusyOff;
  radioUp = radioBegin();
  if (!radioUp) Serial.println("radio not working: hits only on USB");
  digitalWrite(PIN_RADIO_BUSY, LOW);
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
  if (otaBusy()) {           // nothing else while an update comes in: hits from the Teensy are thrown away, nothing is sent
    linkPoll(false);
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
  gpsPoll();
  linkPoll(true);
  if (ledOffMs && (int32_t)(millis() - ledOffMs) >= 0) { ledOffMs = 0; digitalWrite(PIN_LED, LOW); }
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
