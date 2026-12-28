// SNAPR radio (same file in SnaprTarget and SnaprBench: keep them identical). See radio.h.
//
// 915 MHz, LoRa SF9, 500 kHz wide, coding 4/5: a ~40-byte packet takes ~67 ms on air (shot simulator, Semtech formula) and reaches far past
// 1000 yd. A channel 500 kHz wide is the usual way to use one fixed US channel (FCC part 15.247, digital
// modulation); check the rules before raising the power. The SX1262 puts out 10 dBm and the V4's front end
// lifts it to ~21 dBm.
#include "radio.h"
#include "config.h"
#include <RadioLib.h>
#include <SPI.h>

static SX1262 radio = new Module(PIN_LORA_CS, PIN_LORA_DIO1, PIN_LORA_RST, PIN_LORA_BUSY);
static volatile bool rxFlag = false;
static bool up = false;
static float lastRssi = 0;
void (*radioSentHook)() = nullptr;

#if defined(ESP32)
IRAM_ATTR
#endif
static void onIrq() { rxFlag = true; }

bool radioBegin() {
  // front end: power, enable, full power amp (V4.2), receive through the low-noise amp (V4.3)
  pinMode(PIN_VEXT, OUTPUT);      digitalWrite(PIN_VEXT, LOW);
  pinMode(PIN_FEM_POWER, OUTPUT); digitalWrite(PIN_FEM_POWER, HIGH);
  pinMode(PIN_FEM_CSD, OUTPUT);   digitalWrite(PIN_FEM_CSD, HIGH);
  pinMode(PIN_FEM_CPS, OUTPUT);   digitalWrite(PIN_FEM_CPS, HIGH);
  pinMode(PIN_FEM_CTX, OUTPUT);   digitalWrite(PIN_FEM_CTX, LOW);
  delay(10);

  SPI.begin(PIN_LORA_SCK, PIN_LORA_MISO, PIN_LORA_MOSI, PIN_LORA_CS);
  radio.tcxoVoltage = RadioLibTCXOVoltage_t::Voltage1V8;
  ConfigLoRa_t cfg;
  cfg.frequency = RADIOLIB_UNIT_MEGA(915);
  cfg.bandwidth = RADIOLIB_UNIT_KILO(500);
  cfg.spreadingFactor = 9;
  cfg.codingRate = 5;
  cfg.syncWord = RADIOLIB_LORA_SYNC_WORD_PRIVATE;
  cfg.power = 10;
  cfg.preambleLength = 8;
  int st = radio.begin(cfg);
  if (st != RADIOLIB_ERR_NONE) {
    Serial.printf("radio: start failed, code %d\n", st);
    return false;
  }
  radio.setDio2AsRfSwitch(true);
  radio.setCurrentLimit(140);
  radio.setIrqAction(onIrq);
  radio.startReceive();
  up = true;
  return true;
}

// On the first day at the range (Dec 27) one box couldn't be reached until both were switched off and on. Each program now
// does this by itself when its packets go unanswered: front end off, then everything started fresh (begin() resets the SX1262).
bool radioRestart() {
  up = false;
  digitalWrite(PIN_FEM_CSD, LOW);
  digitalWrite(PIN_FEM_POWER, LOW);
  delay(20);
  rxFlag = false;
  bool ok = radioBegin();
  if (radioSentHook) radioSentHook();             // the switching can put a blip on the mics, like the end of a packet
  return ok;
}

bool radioSend(const void *pkt, size_t len) {
  if (!up) return false;
  int st = radio.transmit((const uint8_t *)pkt, len);
  if (radioSentHook) radioSentHook();
  rxFlag = false;
  radio.startReceive();
  if (st != RADIOLIB_ERR_NONE) Serial.printf("radio: send failed, code %d\n", st);
  return st == RADIOLIB_ERR_NONE;
}

int radioReceive(uint8_t *buf, size_t maxLen) {
  if (!up || !rxFlag) return 0;
  rxFlag = false;
  size_t n = radio.getPacketLength();
  if (n == 0 || n > maxLen) { radio.startReceive(); return 0; }
  int st = radio.readData(buf, n);
  lastRssi = radio.getRSSI();
  radio.startReceive();
  return st == RADIOLIB_ERR_NONE ? (int)n : 0;
}

float radioLastRssi() { return lastRssi; }
