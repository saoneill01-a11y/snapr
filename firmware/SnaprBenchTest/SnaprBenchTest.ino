// SNAPR bench test (drafted Dec 8, 2026; not yet run on hardware)
//
// Heltec WiFi LoRa 32 V4 (ESP32-S3). Times the LM339's two outputs with the S3's
// hardware capture (MCPWM capture, 80 MHz = 12.5 ns per tick) and prints each "shot"
// over USB serial (115200). Wiring: docs/SNAPR Bench Build Guide.docx.
//
//   GPIO4  <- LM339 pin 2 (OUT1): fires when the crack pushes the mic signal UP
//   GPIO6  <- LM339 pin 1 (OUT2): fires when the crack pushes the mic signal DOWN
//
// The outputs pull LOW, so we time the falling edge. The S3's own pull-ups hold the
// pins HIGH at rest (no resistors on the board).
//
// What it prints, per clap/pop/shot:
//   shot 3: UP first, DOWN 41.2 us later   (or "UP only", "DOWN only")
// That answers the bench question: which way does this mic's signal move first?
// It also warns if a pin sits LOW at rest (its trigger level is set too close to rest).
//
// Build:  arduino-cli compile --fqbn esp32:esp32:heltec_wifi_lora_32_V4:CDCOnBoot=cdc firmware/SnaprBenchTest
// Upload: arduino-cli upload -p /dev/cu.usbmodemXXXX --fqbn esp32:esp32:heltec_wifi_lora_32_V4:CDCOnBoot=cdc firmware/SnaprBenchTest

#include <Arduino.h>
#include "driver/mcpwm_cap.h"
#include "driver/gpio.h"

static const int PIN_UP = 4;     // LM339 OUT1 (pin 2)
static const int PIN_DOWN = 6;   // LM339 OUT2 (pin 1)
static const int PIN_LED = 35;   // Heltec white LED

static const uint32_t WINDOW_US = 5000;    // after the first edge, wait this long for the other one
static const uint32_t LOCKOUT_MS = 300;    // then ignore everything for this long (echoes, ringing)

struct Channel {
  const char *name;
  int pin;
  mcpwm_cap_channel_handle_t handle;
  volatile bool seen;
  volatile uint32_t ticks;   // capture timer value of the first falling edge
  volatile uint32_t count;   // falling edges since last report (shows ringing/chatter)
};

static Channel ch[2] = {
  {"UP", PIN_UP, nullptr, false, 0, 0},
  {"DOWN", PIN_DOWN, nullptr, false, 0, 0},
};

static mcpwm_cap_timer_handle_t capTimer = nullptr;
static uint32_t ticksPerUs = 80;
static volatile bool armed = true;
static volatile uint32_t firstAtUs = 0;   // esp_timer time of the first edge
static volatile bool anySeen = false;
static uint32_t shotNumber = 0;

static bool IRAM_ATTR onCapture(mcpwm_cap_channel_handle_t, const mcpwm_capture_event_data_t *e, void *user) {
  Channel *c = (Channel *)user;
  if (!armed) return false;
  c->count++;
  if (!c->seen) {
    c->seen = true;
    c->ticks = e->cap_value;
    if (!anySeen) {
      anySeen = true;
      firstAtUs = (uint32_t)esp_timer_get_time();
    }
  }
  return false;
}

static void check(esp_err_t err, const char *what) {
  if (err != ESP_OK) {
    Serial.printf("SETUP FAILED: %s (%s)\n", what, esp_err_to_name(err));
    while (true) delay(1000);
  }
}

static void setupCapture() {
  mcpwm_capture_timer_config_t tcfg = {};
  tcfg.group_id = 0;
  tcfg.clk_src = MCPWM_CAPTURE_CLK_SRC_DEFAULT;
  check(mcpwm_new_capture_timer(&tcfg, &capTimer), "capture timer");

  for (auto &c : ch) {
    mcpwm_capture_channel_config_t ccfg = {};
    ccfg.gpio_num = c.pin;
    ccfg.prescale = 1;
    ccfg.flags.neg_edge = 1;
    ccfg.flags.pos_edge = 0;
    ccfg.flags.pull_up = 1;
    check(mcpwm_new_capture_channel(capTimer, &ccfg, &c.handle), "capture channel");
    mcpwm_capture_event_callbacks_t cbs = {};
    cbs.on_cap = onCapture;
    check(mcpwm_capture_channel_register_event_callbacks(c.handle, &cbs, &c), "callback");
    check(mcpwm_capture_channel_enable(c.handle), "channel enable");
    gpio_pullup_en((gpio_num_t)c.pin);   // belt and braces: keep the internal pull-up on
  }

  check(mcpwm_capture_timer_enable(capTimer), "timer enable");
  check(mcpwm_capture_timer_start(capTimer), "timer start");
  uint32_t hz = 0;
  mcpwm_capture_timer_get_resolution(capTimer, &hz);
  if (hz >= 1000000) ticksPerUs = hz / 1000000;
  Serial.printf("Capture clock %lu Hz (%.1f ns per tick)\n", (unsigned long)hz, 1e9 / (double)hz);
}

static void rearm() {
  for (auto &c : ch) {
    c.seen = false;
    c.count = 0;
  }
  anySeen = false;
  armed = true;
}

static void report() {
  shotNumber++;
  bool up = ch[0].seen, down = ch[1].seen;
  Serial.printf("shot %lu: ", (unsigned long)shotNumber);
  if (up && down) {
    int32_t d = (int32_t)(ch[1].ticks - ch[0].ticks);   // wraps safely (timer is 32-bit)
    double us = (double)d / ticksPerUs;
    if (d >= 0) Serial.printf("UP first, DOWN %.2f us later", us);
    else Serial.printf("DOWN first, UP %.2f us later", -us);
  } else if (up) {
    Serial.print("UP only");
  } else {
    Serial.print("DOWN only");
  }
  Serial.printf("   (edges: up %lu, down %lu)\n", (unsigned long)ch[0].count, (unsigned long)ch[1].count);
}

static void restCheck() {
  // At rest both outputs should be HIGH. A LOW pin means its trigger level is too close to
  // the mic's resting voltage (or the wiring is wrong).
  static uint32_t lastWarn = 0;
  if (millis() - lastWarn < 2000) return;
  for (auto &c : ch) {
    if (digitalRead(c.pin) == LOW) {
      Serial.printf("warning: %s pin (GPIO%d) is LOW at rest: turn its pot further from rest\n", c.name, c.pin);
      lastWarn = millis();
    }
  }
}

void setup() {
  pinMode(PIN_LED, OUTPUT);
  digitalWrite(PIN_LED, LOW);
  Serial.begin(115200);
  uint32_t t0 = millis();
  while (!Serial && millis() - t0 < 3000) delay(10);
  Serial.println();
  Serial.println("SNAPR bench test: clap or pop near the mic.");
  setupCapture();
  Serial.printf("Listening on GPIO%d (UP) and GPIO%d (DOWN)\n", PIN_UP, PIN_DOWN);
}

void loop() {
  if (anySeen && armed && (uint32_t)esp_timer_get_time() - firstAtUs > WINDOW_US) {
    armed = false;                 // freeze the readings
    digitalWrite(PIN_LED, HIGH);
    report();
    delay(LOCKOUT_MS);
    digitalWrite(PIN_LED, LOW);
    rearm();
  }
  if (armed && !anySeen) restCheck();
  delay(1);
}
