// SNAPR bench capture. See capture.h.
#include "capture.h"
#include "config.h"
#include "driver/mcpwm_cap.h"
#include "driver/gpio.h"
#include "esp_timer.h"

static mcpwm_cap_timer_handle_t timer = nullptr;
static mcpwm_cap_channel_handle_t micCh = nullptr, ppsCh = nullptr;
static uint32_t ticksPerUs = 80;
static volatile bool armed = false, seen = false, rose = false;
static volatile uint32_t fall = 0, rise = 0, ppsTicks = 0, ppsCount = 0;
static volatile int64_t seenAt = 0;
static volatile bool crackDown = false;  // DOWN: level below rest, the comparator rests LOW and goes HIGH on a bang

static bool IRAM_ATTR onMic(mcpwm_cap_channel_handle_t, const mcpwm_capture_event_data_t *e, void *) {
  if (!armed) return false;
  if (e->cap_edge == (crackDown ? MCPWM_CAP_EDGE_POS : MCPWM_CAP_EDGE_NEG)) {
    if (!seen) { seen = true; fall = e->cap_value; seenAt = esp_timer_get_time(); }
  } else if (seen && !rose) {
    rose = true;
    rise = e->cap_value;
  }
  return false;
}

static bool IRAM_ATTR onPps(mcpwm_cap_channel_handle_t, const mcpwm_capture_event_data_t *e, void *) {
  if (e->cap_edge == MCPWM_CAP_EDGE_POS) { ppsTicks = e->cap_value; ppsCount = ppsCount + 1; }
  return false;
}

static bool ok(esp_err_t err, const char *what) {
  if (err != ESP_OK) Serial.printf("capture: %s failed (%s)\n", what, esp_err_to_name(err));
  return err == ESP_OK;
}

static bool channel(int pin, bool pullUp, mcpwm_capture_event_cb_t fn, mcpwm_cap_channel_handle_t &h) {
  mcpwm_capture_channel_config_t cc = {};
  cc.gpio_num = pin;
  cc.prescale = 1;
  cc.flags.neg_edge = 1;
  cc.flags.pos_edge = 1;
  cc.flags.pull_up = pullUp;
  if (!ok(mcpwm_new_capture_channel(timer, &cc, &h), "channel")) return false;
  mcpwm_capture_event_callbacks_t cb = {};
  cb.on_cap = fn;
  ok(mcpwm_capture_channel_register_event_callbacks(h, &cb, nullptr), "callback");
  return ok(mcpwm_capture_channel_enable(h), "enable");
}

bool captureBegin() {
  mcpwm_capture_timer_config_t tc = {};
  tc.group_id = 0;
  tc.clk_src = MCPWM_CAPTURE_CLK_SRC_DEFAULT;
  if (!ok(mcpwm_new_capture_timer(&tc, &timer), "timer")) return false;
  if (!channel(PIN_MIC, true, onMic, micCh)) return false;
  gpio_pullup_en((gpio_num_t)PIN_MIC);
  channel(PIN_GPS_PPS, false, onPps, ppsCh);
  ok(mcpwm_capture_timer_enable(timer), "timer enable");
  ok(mcpwm_capture_timer_start(timer), "timer start");
  uint32_t hz = 0;
  mcpwm_capture_timer_get_resolution(timer, &hz);
  if (hz >= 1000000) ticksPerUs = hz / 1000000;
  armed = true;
  return true;
}

bool captureEventReady() { return armed && seen && (esp_timer_get_time() - seenAt) > (int64_t)SHOT_WINDOW_US; }

void captureTake(ShotTimes &out) {
  armed = false;
  out.ticks = fall;
  out.pulseUs = rose ? (float)(uint32_t)(rise - fall) / ticksPerUs : 0;
  out.atUs = seenAt;
  out.ppsTicks = ppsTicks;
  out.ppsCount = ppsCount;
}

void captureRearm() { seen = false; rose = false; armed = true; }
uint32_t captureTicksPerUs() { return ticksPerUs; }
uint32_t capturePpsCount() { return ppsCount; }
bool captureRestBad() { return digitalRead(PIN_MIC) == (crackDown ? HIGH : LOW); }
void captureSetDown(bool down) { armed = false; crackDown = down; seen = false; rose = false; armed = true; }
bool captureDown() { return crackDown; }
