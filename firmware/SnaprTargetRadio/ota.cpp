// SNAPR firmware updates over Bluetooth (same file in SnaprTarget and SnaprBench: keep them identical). See ota.h.
#include "ota.h"
#include <Update.h>
#include <mutex>
#include "esp_ota_ops.h"

static const char *boxName = "", *fwVer = "", *mark = "";
static BLECharacteristic *chOta = nullptr;
static std::mutex mtx;                 // writes arrive on the Bluetooth task (other core), otaLoop() runs on the main one
static volatile bool active = false, finishing = false;
static volatile uint32_t size = 0, got = 0, lastMs = 0;
static volatile uint32_t rebootAt = 0;
static size_t markAt = 0;              // how much of the mark has matched so far
static bool markFound = false;
static const uint32_t SILENT_MS = 20000, KEEP_AFTER_MS = 15000;
static const uint16_t CHIP_S3 = 9;     // the chip number in an ESP32-S3 program's header

#if defined(ESP32)
// The Arduino core normally accepts a new program as soon as it starts. Ask it to wait: otaKeepOrGoBack() decides.
extern "C" bool verifyRollbackLater() { return true; }
#endif

static void say(const char *state, const char *why = nullptr) {
  if (!chOta) return;
  char m[200];
  int k = snprintf(m, sizeof m, "{\"ota\":\"%s\",\"got\":%lu,\"size\":%lu,\"box\":\"%s\",\"fw\":\"%s\"", state,
                   (unsigned long)got, (unsigned long)size, boxName, fwVer);
  if (why) k += snprintf(m + k, sizeof m - k, ",\"why\":\"%s\"", why);
  snprintf(m + k, sizeof m - k, "}");
  chOta->setValue((uint8_t *)m, strlen(m));
}

// drop whatever came in; the running program stays. Call with mtx held.
static void drop(const char *state, const char *why) {
  if (active) { Update.abort(); Serial.printf("update stopped at %lu of %lu bytes%s%s\n", (unsigned long)got, (unsigned long)size, why ? ": " : "", why ? why : ""); }
  active = false;
  finishing = false;
  say(state, why);
}

// look for this box's mark in the file as it goes by (it can be split over two pieces). Its first letter comes only
// once in it, so after a mismatch a match can only start again at the letter just read.
static void markScan(const uint8_t *d, size_t n) {
  for (size_t i = 0; i < n && !markFound; i++) {
    if (d[i] != (uint8_t)mark[markAt]) markAt = 0;
    if (d[i] == (uint8_t)mark[markAt]) markAt++;
    if (!mark[markAt]) markFound = true;
  }
}

static void start(const char *a) {        // B<size> <md5>
  unsigned long sz = 0;
  char md5[40] = "";
  if (rebootAt) return;
  if (active) drop("idle", "started again");
  size = 0;
  got = 0;
  if (sscanf(a, "%lu %39s", &sz, md5) != 2 || strlen(md5) != 32 || sz < 1024) { drop("error", "bad start message"); return; }
  size = sz;
  markAt = 0;
  markFound = false;
  if (!Update.begin(sz, U_FLASH)) { drop("error", Update.errorString()); return; }
  Update.setMD5(md5);
  active = true;
  Serial.printf("update: %lu bytes coming\n", sz);
  say("ready");
}

static void piece(uint8_t *d, size_t n) {   // D + 4-byte offset (little-endian) + data
  if (!active || finishing || n < 6) { say("error", "not started"); return; }
  uint32_t off = d[1] | (d[2] << 8) | (d[3] << 16) | ((uint32_t)d[4] << 24);
  if (off != got) { say("resend"); return; }            // a piece went missing: Range Book goes back to `got`
  d += 5;
  n -= 5;
  if (got + n > size) { drop("error", "too much data"); return; }
  if (off == 0 && (n < 16 || d[0] != 0xE9 || (d[12] | (d[13] << 8)) != CHIP_S3)) { drop("error", "not a file for this box"); return; }
  markScan(d, n);
  if (Update.write(d, n) != n) { drop("error", Update.errorString()); return; }
  uint32_t before = got;
  got = before + n;
  if ((uint64_t)before * 10 / size != (uint64_t)got * 10 / size) Serial.printf("update %lu%%\n", (unsigned long)((uint64_t)got * 100 / size));
  say("rx");
}

class OtaCB : public BLECharacteristicCallbacks {
  void onWrite(BLECharacteristic *c) override {
    uint8_t *d = c->getData();
    size_t n = c->getLength();
    if (!d || !n) return;
    uint8_t buf[256];                         // say() replaces the characteristic's value: work on a copy
    if (n > sizeof buf - 1) return;
    memcpy(buf, d, n);
    buf[n] = 0;
    std::lock_guard<std::mutex> lock(mtx);
    lastMs = millis();
    if (buf[0] == 'B') start((const char *)buf + 1);
    else if (buf[0] == 'D') piece(buf, n);
    else if (buf[0] == 'E') {                 // all sent: otaLoop() checks it (too much work for the Bluetooth task)
      if (rebootAt) return;
      if (!active || got != size) { drop("error", "incomplete"); return; }
      finishing = true;
      say("checking");
    } else if (buf[0] == 'A' && !rebootAt) drop("idle", nullptr);
  }
};

void otaBegin(const char *box, const char *fw, const char *m) { boxName = box; fwVer = fw; mark = m; }

void otaAttach(BLEService *svc, const char *uuid) {
  static OtaCB cb;
  chOta = svc->createCharacteristic(uuid, BLECharacteristic::PROPERTY_READ | BLECharacteristic::PROPERTY_WRITE |
                                              BLECharacteristic::PROPERTY_WRITE_NR);
  chOta->setCallbacks(&cb);
  say("idle");
}

void otaDetach() {
  std::lock_guard<std::mutex> lock(mtx);
  if (active) drop("idle", "Bluetooth off");
  chOta = nullptr;
}

void otaLinkLost() {
  std::lock_guard<std::mutex> lock(mtx);
  if (active && !finishing) drop("idle", "the phone left");
}

bool otaBusy() { return active || rebootAt; }

void otaLoop() {
  if (rebootAt && (int32_t)(millis() - rebootAt) >= 0) {
    Serial.println("Restarting into the new firmware...");
    delay(100);
    ESP.restart();
  }
  if (!active) return;
  std::lock_guard<std::mutex> lock(mtx);
  if (!active) return;
  if (finishing) {
    if (!markFound) { drop("error", "that file is for another box"); return; }
    active = false;
    finishing = false;
    if (!Update.end()) {                      // checks the MD5 and the program itself, then picks it for the next start
      Serial.printf("update refused: %s\n", Update.errorString());
      say("error", Update.errorString());
      return;
    }
    rebootAt = (millis() + 2500) | 1;         // time for Range Book to read "done"
    say("done");
    Serial.println("update complete");
  } else if ((int32_t)(millis() - lastMs) > (int32_t)SILENT_MS) drop("idle", "nothing came for 20 s");
}

void otaKeepOrGoBack(bool healthy) {
  static bool done = false;
  if (done || millis() < KEEP_AFTER_MS) return;
  done = true;
  esp_ota_img_states_t st;
  if (esp_ota_get_state_partition(esp_ota_get_running_partition(), &st) != ESP_OK || st != ESP_OTA_IMG_PENDING_VERIFY) return;
  if (healthy) {
    esp_ota_mark_app_valid_cancel_rollback();
    Serial.println("New firmware kept.");
  } else {
    Serial.println("New firmware isn't working properly: going back to the old one.");
    delay(100);
    esp_ota_mark_app_invalid_rollback_and_reboot();
  }
}
