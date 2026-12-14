// SNAPR bench box: pins and timing. Same Heltec WiFi LoRa 32 V4 (with GPS) as the target box.
#pragma once
#include <Arduino.h>

// Bench mic: LM339 OUT1 (pin 2) -> GPIO4, as on the bench-test board (open collector, pulls LOW on a bang)
static const int PIN_MIC = 4;
static const int PIN_LED = 35;
static const int PIN_VEXT = 36;       // LOW = power on for the LoRa front end
static const int PIN_ADC_CTRL = 37;   // HIGH = battery divider on
static const int PIN_BATT = 1;
// LoRa SX1262 and its front end (same as the target box; radio.cpp)
static const int PIN_LORA_CS = 8, PIN_LORA_SCK = 9, PIN_LORA_MOSI = 10, PIN_LORA_MISO = 11;
static const int PIN_LORA_RST = 12, PIN_LORA_BUSY = 13, PIN_LORA_DIO1 = 14;
static const int PIN_FEM_POWER = 7, PIN_FEM_CSD = 2, PIN_FEM_CPS = 46, PIN_FEM_CTX = 5;
// GPS (L76K)
static const int PIN_GPS_RX = 39, PIN_GPS_TX = 38, PIN_GPS_PPS = 41;   // RX 39 = data from the GPS (checked Dec 13)
static const int PIN_GPS_EN = 34, PIN_GPS_RESET = 42, PIN_GPS_STANDBY = 40;

static const uint32_t SHOT_WINDOW_US = 5000;    // after the first edge, wait this long (to see how long the pulse is)
static const uint32_t SHOT_LOCKOUT_MS = 250;    // then ignore echoes off the bench and the range roof
static const uint32_t HIT_MATCH_MS = 4000;      // a hit belongs to the latest bench shot up to this long before it
static const uint32_t BLE_STATUS_MS = 2000;
