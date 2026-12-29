// SNAPR target capture. See capture.h.
#include "capture.h"
#include "config.h"
#include "driver/mcpwm_cap.h"
#include "driver/gpio.h"
#include "esp_timer.h"

struct Chan {
  int mic;                 // 0-3, or -1 for PPS
  int group;
  mcpwm_cap_channel_handle_t h;
  volatile bool seen;      // start edge seen this event (falling for crack UP, rising for DOWN)
  volatile bool rose;      // and the end edge after it
  volatile uint32_t fall, rise;   // start and end edge (names from crack UP)
  volatile int64_t at;     // esp_timer time of the start edge
  // test mode "every crossing": all the start edges inside the window (the first one too) and their end edges
  volatile uint8_t nx, xdone;   // how many; bit i: crossing i has its end edge
  volatile bool xopen;          // the latest one hasn't ended yet
  volatile uint32_t xf[PKT_EDGE_MAX], xr[PKT_EDGE_MAX];
};

// order: g0 mic1, g0 mic2, g0 mic3, g1 mic3 copy, g1 mic4, g1 PPS
static Chan ch[6] = {
  {0, 0, nullptr, false, false, 0, 0, 0}, {1, 0, nullptr, false, false, 0, 0, 0}, {2, 0, nullptr, false, false, 0, 0, 0},
  {2, 1, nullptr, false, false, 0, 0, 0}, {3, 1, nullptr, false, false, 0, 0, 0}, {-1, 1, nullptr, false, false, 0, 0, 0},
};
static mcpwm_cap_timer_handle_t timer[2] = {nullptr, nullptr};
static uint32_t ticksPerUs = 80;
static volatile bool armed = false;
static volatile bool anySeen = false;
static volatile int64_t firstAt = 0;
static int64_t takenEnd = 0;              // when the window of the event last taken ended
static volatile int64_t quietUntil = 0;   // ignore new edges until then (ringing and echoes after an event)
// ... and after that until the mics have gone quiet (see QUIET_GAP_US in config.h), but not past quietMax
static volatile int64_t quietMax = 0;
static volatile int64_t lastEdgeAt = 0;   // the latest start edge on any mic, heard or ignored (only the interrupt uses it)
static volatile uint32_t ppsTicksG1 = 0, ppsCount = 0;
static int32_t groupOffset = 0;      // g0 ticks = g1 ticks + groupOffset
static bool offsetKnown = false;
static volatile bool softMode = false;   // measuring the offset by software catches (see measureOffset)
static volatile bool softSeen = false;
static volatile uint32_t softValue = 0;
static volatile bool crackDown = false;  // DOWN: levels set below rest, the comparators rest LOW and go HIGH on a crack
static volatile bool allEdges = false;   // test mode: keep every crossing
// `radio` test on USB: every mic edge around our own sends, heard or ignored, to see what the radio does to the mics
struct EdgeLog { int64_t at; uint8_t mic, start; };
static const int EDGE_LOG_MAX = 40;
static EdgeLog elog[EDGE_LOG_MAX];
static volatile uint8_t elogN = 0;
static volatile bool elogOn = false;
static volatile int64_t txFrom = 0, txEnd = 0;   // our radio's latest send: when it started and when it was over
// the same start as a 32-bit count of microseconds: the interrupt reads it, and a 64-bit one could change half-way through
static volatile uint32_t txFromUs = 0;
static volatile bool txAny = false;
static volatile uint32_t onBlips = 0;            // start edges thrown out because our transmitter was switching on
static inline void forget(Chan &c) { c.seen = false; c.rose = false; c.nx = 0; c.xdone = 0; c.xopen = false; }

static bool IRAM_ATTR onCap(mcpwm_cap_channel_handle_t, const mcpwm_capture_event_data_t *e, void *user) {
  Chan *c = (Chan *)user;
  if (softMode) {                                // a software catch, not an edge
    if (c->mic >= 0) { softValue = e->cap_value; softSeen = true; }
    return false;
  }
  if (c->mic < 0) {                              // GPS PPS: rising edge each second
    if (e->cap_edge == MCPWM_CAP_EDGE_POS) { ppsTicksG1 = e->cap_value; ppsCount = ppsCount + 1; }
    return false;
  }
  const bool start = e->cap_edge == (crackDown ? MCPWM_CAP_EDGE_POS : MCPWM_CAP_EDGE_NEG);
  int64_t now = 0, since = 0;
  if (start || elogOn) now = esp_timer_get_time();
  if (elogOn && c != &ch[3] && elogN < EDGE_LOG_MAX) {
    elog[elogN].at = now; elog[elogN].mic = (uint8_t)c->mic; elog[elogN].start = start;
    elogN = elogN + 1;
  }
  if (start && txAny) {                          // our own transmitter switching on (see RADIO_ON_FROM_US in config.h)
    const uint32_t tx = (uint32_t)now - txFromUs;
    if (tx >= RADIO_ON_FROM_US && tx <= RADIO_ON_TO_US) { onBlips = onBlips + 1; return false; }
  }
  if (start) { since = now - lastEdgeAt; lastEdgeAt = now; }
  if (!armed) return false;
  if (start) {
    if (!anySeen && now < quietUntil) return false;
    // Echoes (Dec 27: 444 of 915 bangs were followed by a second "hit" the instant the lockout ended): while edges keep
    // coming less than QUIET_GAP_US apart, it's still the last bang ringing on. Start a new event only after a gap.
    if (!anySeen && now < quietMax && since < (int64_t)QUIET_GAP_US) return false;
    if (anySeen && now - firstAt > (int64_t)EVENT_WINDOW_US) return false;   // too late for this event (the loop can be busy sending)
    if (!c->seen) {
      c->seen = true;
      c->fall = e->cap_value;
      c->at = now;
      if (!anySeen) { anySeen = true; firstAt = now; }
      if (allEdges) { c->xf[0] = e->cap_value; c->nx = 1; c->xdone = 0; c->xopen = true; }
    } else if (allEdges && c->nx > 0 && c->nx < PKT_EDGE_MAX) {      // it crossed the level again inside the window
      c->xf[c->nx] = e->cap_value;
      c->nx = c->nx + 1;
      c->xopen = true;
    }
  } else if (c->seen) {
    if (!c->rose) { c->rose = true; c->rise = e->cap_value; }
    if (c->xopen) { c->xr[c->nx - 1] = e->cap_value; c->xdone = c->xdone | (uint8_t)(1 << (c->nx - 1)); c->xopen = false; }
  }
  return false;
}

static bool ok(esp_err_t err, const char *what) {
  if (err != ESP_OK) Serial.printf("capture: %s failed (%s)\n", what, esp_err_to_name(err));
  return err == ESP_OK;
}

// Back-up for when mic 3's pin can't feed a channel in both groups: read both timers by software, in the order
// g0, g1, g1, g0, and average, so the time between the reads cancels. Both timers run from one clock, so once is enough.
static bool softCatch(Chan &c, uint32_t &v) {
  softSeen = false;
  if (mcpwm_capture_channel_trigger_soft_catch(c.h) != ESP_OK) return false;
  int64_t t0 = esp_timer_get_time();
  while (!softSeen) if (esp_timer_get_time() - t0 > 1000) return false;
  v = softValue;
  return true;
}

static bool measureOffset() {
  Chan &a = ch[0], &b = ch[4];                   // mic 1 (group 0) and mic 4 (group 1)
  int32_t best[7];
  int n = 0;
  softMode = true;
  for (int k = 0; k < 7; k++) {
    uint32_t a1, b1, b2, a2;
    bool ok = softCatch(a, a1) && softCatch(b, b1) && softCatch(b, b2) && softCatch(a, a2);   // median below drops a try an interrupt upset
    if (ok) best[n++] = (int32_t)(a1 + (uint32_t)((int32_t)(a2 - a1) / 2) - (b1 + (uint32_t)((int32_t)(b2 - b1) / 2)));
  }
  softMode = false;
  if (n < 3) return false;
  for (int i = 1; i < n; i++) for (int j = i; j > 0 && best[j] < best[j - 1]; j--) { int32_t t = best[j]; best[j] = best[j - 1]; best[j - 1] = t; }
  groupOffset = best[n / 2];                     // median of the tries
  offsetKnown = true;
  return true;
}

bool captureBegin() {
  for (int g = 0; g < 2; g++) {
    mcpwm_capture_timer_config_t tc = {};
    tc.group_id = g;
    tc.clk_src = MCPWM_CAPTURE_CLK_SRC_DEFAULT;
    if (!ok(mcpwm_new_capture_timer(&tc, &timer[g]), "timer")) return false;
  }
  for (auto &c : ch) {
    mcpwm_capture_channel_config_t cc = {};
    cc.gpio_num = c.mic < 0 ? PIN_GPS_PPS : PIN_MIC[c.mic];
    cc.prescale = 1;
    cc.flags.neg_edge = 1;
    cc.flags.pos_edge = 1;
    cc.flags.pull_up = c.mic >= 0;     // comparator outputs only pull LOW
    if (!ok(mcpwm_new_capture_channel(timer[c.group], &cc, &c.h), "channel")) {
      if (&c == &ch[3]) { Serial.println("capture: mic 3 copy failed; measuring the timer offset by software"); c.h = nullptr; continue; }
      return false;
    }
    mcpwm_capture_event_callbacks_t cb = {};
    cb.on_cap = onCap;
    ok(mcpwm_capture_channel_register_event_callbacks(c.h, &cb, &c), "callback");
    ok(mcpwm_capture_channel_enable(c.h), "enable");
    if (c.mic >= 0) gpio_pullup_en((gpio_num_t)PIN_MIC[c.mic]);
  }
  // start both timers back to back; the mic 3 copy then measures the exact offset on every shot
  for (int g = 0; g < 2; g++) ok(mcpwm_capture_timer_enable(timer[g]), "timer enable");
  ok(mcpwm_capture_timer_start(timer[0]), "timer start");
  ok(mcpwm_capture_timer_start(timer[1]), "timer start");
  uint32_t hz = 0;
  mcpwm_capture_timer_get_resolution(timer[0], &hz);
  if (hz >= 1000000) ticksPerUs = hz / 1000000;
  if (!ch[3].h) {
    if (measureOffset()) Serial.printf("capture: timer offset %ld ticks (software)\n", (long)groupOffset);
    else Serial.println("CAPTURE: couldn't measure the timer offset: mic 4 and GPS time won't work");
  }
  armed = true;
  return true;
}

bool captureEventReady() {
  if (!armed || !anySeen) return false;
  int64_t now = esp_timer_get_time();
  if (now - firstAt > (int64_t)EVENT_WINDOW_US) return true;
  if (allEdges) return false;                    // test mode: the whole window, so nothing that comes later is cut off
  // all 4 mics have it and have gone quiet again (their pulse lengths are known: a long one is a blast): no need to
  // wait out the window
  int64_t last = 0;
  for (int k = 0; k < 5; k++) {
    if (k == 3) continue;
    if (!ch[k].seen || !ch[k].rose) return false;
    if (ch[k].at > last) last = ch[k].at;
  }
  return now - last > (int64_t)ALL_HEARD_US;
}

void captureTake(ShotTimes &out) {
  armed = false;
  // group offset from mic 3, seen by both groups
  out.offsetFresh = false;
  if (ch[2].seen && ch[3].h && ch[3].seen) {
    groupOffset = (int32_t)(ch[2].fall - ch[3].fall);
    offsetKnown = true;
    out.offsetFresh = true;
  }
  out.mask = 0;
  for (int i = 0; i < 4; i++) { out.ticks[i] = 0; out.pulseUs[i] = 0; out.nEdges[i] = 0; }
  for (int k = 0; k < 5; k++) {
    Chan &c = ch[k];
    if (k == 3 || !c.seen) continue;                 // skip the mic 3 copy
    uint32_t t = c.fall;
    if (c.group == 1) {
      if (!offsetKnown) continue;                    // can't place mic 4 in time yet
      t += (uint32_t)groupOffset;
    }
    out.mask |= 1 << c.mic;
    out.ticks[c.mic] = t;
    if (c.rose) out.pulseUs[c.mic] = (float)(uint32_t)(c.rise - c.fall) / ticksPerUs;
    const int nx = c.nx < PKT_EDGE_MAX ? c.nx : PKT_EDGE_MAX;
    for (int e = 0; e < nx; e++) {
      out.edgeTicks[c.mic][e] = c.xf[e] + (c.group == 1 ? (uint32_t)groupOffset : 0);
      out.edgePulseUs[c.mic][e] = (c.xdone & (1 << e)) ? (float)(uint32_t)(c.xr[e] - c.xf[e]) / ticksPerUs : 0;
    }
    out.nEdges[c.mic] = nx;
  }
  out.firstUs64 = firstAt;
  out.firstUs = (uint32_t)firstAt;
  out.ppsCount = ppsCount;
  out.ppsTicks = ppsTicksG1 + (uint32_t)groupOffset;
}

void captureRearm() {
  // listen again at once, but ignore the LOCKOUT_MS after the event's window. Timed from the event itself, not from
  // when the loop gets here: sending the hit can take 100+ ms, and the next shot must still be caught after it.
  int64_t now = esp_timer_get_time();
  takenEnd = firstAt + EVENT_WINDOW_US;
  if (now < takenEnd) takenEnd = now;            // taken early: all 4 mics had it
  quietUntil = takenEnd + (int64_t)LOCKOUT_MS * 1000;
  quietMax = takenEnd + (int64_t)QUIET_MAX_MS * 1000;
  for (auto &c : ch) forget(c);
  anySeen = false;
  armed = true;
}

void captureListenSoon() {
  if (!anySeen) quietUntil = takenEnd + (int64_t)LOCKOUT_SHORT_MS * 1000;
}

// Our own radio puts a blip on some mics as it switches off. Forget start edges from that moment and keep listening, so
// a shot just after it is still timed. If all 4 mics have an edge in there it was a shot: keep it. A mic that heard a
// shot before the blip keeps its time; one that had only the blip is free again to hear the shot.
void captureRadioSending() {
  int64_t t = esp_timer_get_time();
  txFrom = t;
  txAny = false;                                 // so the interrupt never pairs the old flag with a half-written time
  txFromUs = (uint32_t)t;
  txAny = true;
}
uint32_t captureOnBlips() { return onBlips; }

void captureEdgeLog(bool on) { elogOn = false; if (on) { elogN = 0; elogOn = true; } }
int captureEdgeLogCount() { return elogN; }
void captureEdgeLogGet(int i, int64_t &at, int &mic, bool &start) { at = elog[i].at; mic = elog[i].mic; start = elog[i].start; }
void captureLastSend(int64_t &from, int64_t &end) { from = txFrom; end = txEnd; }

void captureRadioSent() {
  int64_t end = esp_timer_get_time();
  txEnd = end;
  delayMicroseconds(RADIO_BLIP_AFTER_US);              // let the blip finish
  bool blip[4];
  int n = 0;
  for (int i = 0; i < 4; i++) {
    Chan &c = ch[i < 3 ? i : 4];
    blip[i] = c.seen && c.at >= end - (int64_t)RADIO_BLIP_BEFORE_US && c.at <= end + (int64_t)RADIO_BLIP_AFTER_US;
    n += blip[i];
  }
  if (n == 0 || n == 4) return;
  armed = false;
  bool any = false;
  int64_t first = 0;
  for (auto &c : ch) {
    if (c.mic < 0) continue;
    if (blip[c.mic]) forget(c);
    else if (c.seen && (!any || c.at < first)) { any = true; first = c.at; }
  }
  anySeen = any;
  if (any) firstAt = first;
  armed = true;
}

uint32_t captureTicksPerUs() { return ticksPerUs; }
uint32_t capturePpsCount() { return ppsCount; }

void captureSetDown(bool down) {
  armed = false;                                 // start clean: an edge half-seen the old way would confuse the next event
  crackDown = down;
  for (auto &c : ch) forget(c);
  anySeen = false;
  armed = true;
}
bool captureDown() { return crackDown; }

void captureSetAllEdges(bool on) {
  armed = false;
  allEdges = on;
  for (auto &c : ch) forget(c);
  anySeen = false;
  armed = true;
}
bool captureAllEdges() { return allEdges; }

uint8_t captureRestBad() {
  uint8_t m = 0;
  for (int i = 0; i < 4; i++) if (digitalRead(PIN_MIC[i]) == (crackDown ? HIGH : LOW)) m |= 1 << i;
  return m;
}
