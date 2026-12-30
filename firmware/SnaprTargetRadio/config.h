// SNAPR target box with a Teensy 4.1, the Heltec's side: pins, timing constants and the settings kept in flash.
// The mics, the tilt sensor and the hit math are on the Teensy (firmware/SnaprEars); see firmware/LINK.md.
#pragma once
#include <Arduino.h>

// ---------------------------------------------------------------- pins (Heltec WiFi LoRa 32 V4)
static const int PIN_LED = 35;        // white LED
static const int PIN_VEXT = 36;       // LOW = power on for the LoRa front end (and the screen, not fitted)
static const int PIN_ADC_CTRL = 37;   // HIGH = battery divider on
static const int PIN_BATT = 1;        // battery voltage (divider)
// LoRa SX1262
static const int PIN_LORA_CS = 8, PIN_LORA_SCK = 9, PIN_LORA_MOSI = 10, PIN_LORA_MISO = 11;
static const int PIN_LORA_RST = 12, PIN_LORA_BUSY = 13, PIN_LORA_DIO1 = 14;
// LoRa front end (V4.2 GC1109 / V4.3 KCT8103L), from Meshtastic's heltec_v4 variant
static const int PIN_FEM_POWER = 7;   // HIGH = front-end power on
static const int PIN_FEM_CSD = 2;     // HIGH = front end enabled (read once first: tells a V4.3 from a V4.2)
static const int PIN_FEM_CPS = 46;    // V4.2: HIGH = full power amplifier
static const int PIN_FEM_CTX = 5;     // V4.3: HIGH while sending, LOW = receive through the low-noise amp (radio.cpp)
// GPS (L76K)
static const int PIN_GPS_RX = 39;     // data from the GPS (Heltec: GNSS_TX; checked on the board Dec 13)
static const int PIN_GPS_TX = 38;     // data to the GPS
static const int PIN_GPS_PPS = 41;    // the once-a-second pulse: counted here (pps.cpp), timed by the Teensy (its hole 2)
static const int PIN_GPS_EN = 34;     // LOW = GPS on
static const int PIN_GPS_RESET = 42;  // LOW = reset
static const int PIN_GPS_STANDBY = 40;  // HIGH = keep awake
// The link to the Teensy (firmware/LINK.md). The first box had its mics on these holes.
static const int PIN_LINK_RX = 4;     // lines from the Teensy (its hole 1)
static const int PIN_LINK_TX = 3;     // lines to the Teensy (its hole 0)
static const int PIN_RADIO_BUSY = 6;  // HIGH while our radio is sending (the Teensy's hole 3)

// ---------------------------------------------------------------- timing
static const float LIKELY_MARGIN_MM = 100;      // a likely bullet: good fit, and no farther than this outside the mics
static const uint32_t LOW_GAP_MS = 180;         // after sending anything, leave the bench this long to talk before an unlikely one
// Nothing back from the bench for this many packets in a row (hits after all their tries, and statuses once the bench has
// shown it answers those): restart our own radio. Then wait longer each time, in case the bench is simply off.
static const uint8_t RADIO_MISSES = 3;
static const uint32_t RADIO_FIX_MIN_MS = 30000, RADIO_FIX_MAX_MS = 600000;
static const uint8_t SEND_TRIES = 5;            // a likely bullet is sent this often until the bench says it got it
static const uint32_t ACK_WAIT_MS = 70;         // the bench answers a packet within this
static const uint32_t ACK_HOLD_MS = 70;         // after an ack, leave the bench room to send settings
static const uint8_t LOW_TRIES = 3;
static const uint32_t LOW_KEEP_MS = 3000;       // an unlikely one that couldn't be sent by then is dropped
static const float RMS_MAX_US = 15;             // a 4-mic fit worse than this is flagged "bad fit" (TUNE)
static const uint32_t STATUS_SETUP_MS = 30000, STATUS_SETUP_FOR_MS = 300000;   // every 30 s for the first 5 min ...
static const uint32_t STATUS_EVERY_MS = 120000;                                 // ... then every 2 min (Sean, Dec 15)

static const uint32_t BT_WINDOW_MS = 600000;    // Bluetooth stays on this long when asked for (no phone connected)
static const uint32_t BT_POWERON_MS = 120000;   // and this long after the box is switched on (Sean, Dec 15)

// The Teensy says how it is 3 times a second. Nothing for this long: it counts as missing.
static const uint32_t TEENSY_GONE_MS = 3000;
static const uint32_t CONFIG_EVERY_MS = 10000;  // the settings go to the Teensy this often even when nothing changed
static const uint32_t COMMAND_WAIT_MS = 3000;   // zero / tipped: no answer from the Teensy by then counts as "didn't work"

// ---------------------------------------------------------------- settings (flash)
// The same layout as the first target box's, so a Heltec taken out of that box keeps its pair number and frame size.
struct Settings {
  uint16_t pairId = 1;          // shared with the bench box; packets with another id are ignored
  float frameW_mm = 914.4;      // mic 1 to mic 2 (center to center), mm
  float frameH_mm = 914.4;      // mic 1 to mic 3, mm
  float tempC = 15.0;           // air temperature (from the bench / BLIPR)
  float speedFps = 2600;        // bullet speed AT THE TARGET (Range Book works it out from BLIPR's speed)
  float descentDeg = 0;         // bullet's downward angle at the target (Range Book, from its drop table)
  float limitFt = 8;            // ignore anything farther than this from the frame center (0 = no limit)
  // NOT USED in this box: the tilt sensor is on the Teensy, which keeps its own zero and facing. Left in so the
  // layout doesn't change.
  float up[3] = {0, 1, 0};
  float normal[3] = {-1, 0, 0};
  bool tiltZeroed = false;
};

extern Settings settings;

// mic positions from a photo, kept under their own flash key (the Settings layout stays as it is)
struct MicPos {
  bool on = false;              // false: the mics are the corners of the frame rectangle (W x H)
  float xy[4][2] = {};          // mm, x right, y up from the frame center, as seen from the bench
};
extern MicPos micPos;
void micPositions(double out[4][2]);   // meters, mic 1-4 (photo, or the rectangle)
void saveMicPos();
void loadSettings();
void saveSettings();
