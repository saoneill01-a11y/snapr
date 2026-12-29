// SNAPR target: pins, timing constants and the settings kept in flash.
#pragma once
#include <Arduino.h>

// ---------------------------------------------------------------- pins (Heltec WiFi LoRa 32 V4)
// Comparator outputs (LM339, open collector, pull LOW on a crack). Mic numbers match the jacks:
// 1 top-left, 2 top-right, 3 bottom-left, 4 bottom-right (as the shooter sees the frame).
// NOTE: mic 1 was on GPIO46 in the first wiring draft, but the V4 uses GPIO46 for its LoRa power amplifier
// (GC1109 "CPS"), so mic 1 moved to GPIO6 (Dec 8; free on the V4, same J3 row as the others).
static const int PIN_MIC[4] = {6, 45, 3, 4};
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
static const int PIN_GPS_PPS = 41;
static const int PIN_GPS_EN = 34;     // LOW = GPS on
static const int PIN_GPS_RESET = 42;  // LOW = reset
static const int PIN_GPS_STANDBY = 40;  // HIGH = keep awake
// Tilt sensor (GY-521 / MPU-6050) on the screen's I2C pins (no screen fitted)
static const int PIN_SDA = 17, PIN_SCL = 18;

// ---------------------------------------------------------------- timing
static const uint32_t EVENT_WINDOW_US = 8000;   // after the first mic fires, wait this long for the others
static const uint32_t LOCKOUT_MS = 40;          // then ignore everything (ringing, echoes off the frame)
// A bang that isn't likely to be a bullet on this frame (blast, noise, poor fit, outside the frame): listen again this soon
// after its window instead. On a busy range (Dec 27) there were 1-4 bangs a second and 40 ms after each cost real shots.
static const uint32_t LOCKOUT_SHORT_MS = 12;
// After the lockout the box still waits for the mics to go quiet: an edge less than QUIET_GAP_US after the one before
// is the last bang's echo, not a new one. Never longer than QUIET_MAX_MS after the event, so a mic that chatters all the
// time (level too close to rest) can't make the box deaf. On Dec 27 echoes lasted past 48 ms and were gone by 96. (TUNE)
static const uint32_t QUIET_GAP_US = 5000;
static const uint32_t QUIET_MAX_MS = 150;
static const uint32_t ALL_HEARD_US = 1500;      // all 4 mics have fired: this long after the last one is enough (pulse lengths)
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
static const float CRACK_MAX_PULSE_US = 400;    // a crack's comparator pulse is short; a blast's is long (TUNE)
static const float RMS_MAX_US = 15;             // a 4-mic fit worse than this is flagged "bad fit" (TUNE)
// The box's own radio: as it switches off at the end of a packet, mics 1 and 3 get one blip (measured on the board
// Dec 15: starts 70-270 us before transmit() returns, over 270 us after it at the latest). Edges in this span around
// that moment are thrown out, unless all 4 mics have one (a shot). See captureRadioSent().
static const uint32_t RADIO_BLIP_BEFORE_US = 600, RADIO_BLIP_AFTER_US = 500;
// A Heltec V4.3 with its amplifier really sending (since 0.5.7): the transmitter switching ON sets off mics 2 and 4
// (measured on the board Dec 29 with `radio 12`: both fire 6.80-6.85 ms after radioSend() is called, 12 of 12, for
// 0.4-0.75 ms, mic 2 chattering until 7.35 ms; nothing at the end of the send any more). An edge there used to start
// an event that only the loop could close, and the loop is busy sending: the mics were deaf for the rest of the packet.
// Start edges in this span after the call are thrown out by the interrupt itself. The 6.8 ms is the radio chip's own
// start-up (5 ms for its clock), the same for every packet length; check it with `radio` after changing the radio
// library or the board.
static const uint32_t RADIO_ON_FROM_US = 5500, RADIO_ON_TO_US = 8500;
static const uint32_t STATUS_SETUP_MS = 30000, STATUS_SETUP_FOR_MS = 300000;   // every 30 s for the first 5 min ...
static const uint32_t STATUS_EVERY_MS = 120000;                                 // ... then every 2 min (Sean, Dec 15)

static const uint32_t BT_WINDOW_MS = 600000;    // Bluetooth stays on this long when asked for (no phone connected)
static const uint32_t BT_POWERON_MS = 120000;   // and this long after the box is switched on (Sean, Dec 15)

// ---------------------------------------------------------------- settings (flash)
struct Settings {
  uint16_t pairId = 1;          // shared with the bench box; packets with another id are ignored
  float frameW_mm = 914.4;      // mic 1 to mic 2 (center to center), mm
  float frameH_mm = 914.4;      // mic 1 to mic 3, mm
  float tempC = 15.0;           // air temperature (from the bench / BLIPR)
  float speedFps = 2600;        // bullet speed AT THE TARGET (Range Book works it out from BLIPR's speed)
  float descentDeg = 0;         // bullet's downward angle at the target (Range Book, from its drop table)
  float limitFt = 8;            // ignore anything farther than this from the frame center (0 = no limit)
  // tilt zero: the "up" direction and the frame's normal in sensor axes, saved by the "zero" command
  float up[3] = {0, 1, 0};
  float normal[3] = {-1, 0, 0}; // sensor axis toward the shooter: -X for a box flat behind the pipe; "tipped" learns it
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
