// SNAPR radio (same file in SnaprTarget and SnaprBench: keep them identical). See radio.h.
//
// 915 MHz, LoRa SF9, 500 kHz wide, coding 4/5: a ~40-byte packet takes ~67 ms on air (shot simulator, Semtech formula) and reaches far past
// 1000 yd. A channel 500 kHz wide is the usual way to use one fixed US channel (FCC part 15.247, digital
// modulation); check the rules before raising the power. The V4's front end lifts the SX1262's output to ~21 dBm.
//
// The V4 comes with two front ends (Meshtastic's heltec_v4 variant.h and LoRaFEMInterface.cpp):
//   V4.2, GC1109:   the SX1262's DIO2 switches it between sending and listening; GPIO46 (CPS) HIGH = full amplifier.
//                   +11 dB, so 10 dBm in.
//   V4.3, KCT8103L: DIO2 only goes to its CPS pin. GPIO5 (CTX) must be HIGH while sending and LOW to listen through the
//                   low-noise amp. +13 dB, so 8 dBm in.
// Until Dec 29, 2026 GPIO5 stayed LOW always, so a V4.3 (Sean's boards) sent with its amplifier still listening:
// about -83 dBm at 50 yd where about -45 was due.
#include "radio.h"
#include "config.h"
#include <RadioLib.h>
#include <SPI.h>

static SX1262 radio = new Module(PIN_LORA_CS, PIN_LORA_DIO1, PIN_LORA_RST, PIN_LORA_BUSY);
static volatile bool rxFlag = false;
static bool up = false;
static float lastRssi = 0;
static int8_t fem = -1;                           // front end: -1 not looked at yet, 2 = V4.2 (GC1109), 3 = V4.3 (KCT8103L)
void (*radioSentHook)() = nullptr;
void (*radioSendingHook)() = nullptr;

#if defined(ESP32)
IRAM_ATTR
#endif
static void onIrq() { rxFlag = true; }

bool radioBegin() {
  // front end: power, then see which one it is (once, the way Meshtastic does: with the front end powered and the
  // enable pin left alone, it reads HIGH on a V4.3 and LOW on a V4.2), then enable it, listening
  pinMode(PIN_VEXT, OUTPUT);      digitalWrite(PIN_VEXT, LOW);
  pinMode(PIN_FEM_POWER, OUTPUT); digitalWrite(PIN_FEM_POWER, HIGH);
  if (fem < 0) {
    delay(2);
    pinMode(PIN_FEM_CSD, INPUT);
    delay(2);
    fem = digitalRead(PIN_FEM_CSD) == HIGH ? 3 : 2;
  }
  pinMode(PIN_FEM_CSD, OUTPUT);   digitalWrite(PIN_FEM_CSD, HIGH);
  if (fem == 2) { pinMode(PIN_FEM_CPS, OUTPUT); digitalWrite(PIN_FEM_CPS, HIGH); }   // V4.2: full power amp
  pinMode(PIN_FEM_CTX, OUTPUT);   digitalWrite(PIN_FEM_CTX, LOW);                    // V4.3: listen through the low-noise amp
  delay(10);

  SPI.begin(PIN_LORA_SCK, PIN_LORA_MISO, PIN_LORA_MOSI, PIN_LORA_CS);
  radio.tcxoVoltage = RadioLibTCXOVoltage_t::Voltage1V8;
  ConfigLoRa_t cfg;
  cfg.frequency = RADIOLIB_UNIT_MEGA(915);
  cfg.bandwidth = RADIOLIB_UNIT_KILO(500);
  cfg.spreadingFactor = 9;
  cfg.codingRate = 5;
  cfg.syncWord = RADIOLIB_LORA_SYNC_WORD_PRIVATE;
  cfg.power = fem == 3 ? 8 : 10;                  // ~21 dBm out of either front end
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
  if (radioSendingHook) radioSendingHook();
  if (fem == 3) digitalWrite(PIN_FEM_CTX, HIGH);  // V4.3: amplifier to sending
  int st = radio.transmit((const uint8_t *)pkt, len);
  if (fem == 3) digitalWrite(PIN_FEM_CTX, LOW);   // and back to listening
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
int radioBoard() { return fem < 0 ? 0 : fem; }
