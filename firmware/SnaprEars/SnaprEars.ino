// SNAPR ears: the Teensy 4.1 in the Teensy target box. It is the measuring board:
//   - listens to the four mics, 100,000 readings a second each, and never stops (catcher.cpp)
//   - finds the crack in each mic's sound (onset.cpp)
//   - reads the tilt sensor (tiltsense.cpp)
//   - works out where the bullet went (hit.cpp, with the first target box's own hit math, solver.cpp)
//   - stamps the shot with GPS time from the GPS's once-a-second pulse (pulseclock.cpp)
//   - keeps the recordings on the memory card
// and tells the Heltec, which does the radio, Bluetooth, the GPS's text, the charging and keeps the settings.
// Which board does what, the wires and the lines between them: firmware/LINK.md.
//
// Dec 29, 2026: written before the Teensy arrived. It compiles and its parts pass their tests on the Mac
// (test/); it has NOT run on a board.
//
// Wiring (docs/teensy_wiring.md): mic 1-4 through 1 k to pins 14, 15, 16, 17 (2.2 nF to ground at each); mics
// powered from 3.3V; tilt sensor SCL 24, SDA 25; pin 1 (TX1) -> Heltec 4, pin 0 (RX1) <- Heltec 3, pin 2 <- Heltec 41
// (GPS pulse), pin 3 <- Heltec 6 (high while its radio sends); VIN from the switched cell through the filter.
// Board: Teensy 4.1, USB type Serial, 600 MHz.   arduino-cli compile --fqbn teensy:avr:teensy41 firmware/SnaprEars
//
// How it samples: a timer interrupt 100,000 times a second. Each time, the two converters read mics 1 and 2 at the
// same instant, then mics 3 and 4 (a fixed moment later, measured at start-up and taken off again). The GPS pulse and
// the radio wire are read in the same interrupt, so everything is on one clock.
#include <Arduino.h>
#include <ADC.h>
#include <SD.h>
#include "onset.h"
#include "catcher.h"
#include "hit.h"
#include "link.h"
#include "pulseclock.h"
#include "tiltsense.h"

#define FW_VERSION "0.3.0"
static const uint8_t FW[3] = {0, 3, 0};

// ---------------------------------------------------------------- pins
static const uint8_t PIN_MIC[4] = {14, 15, 16, 17};     // A0-A3: every one can be read by both converters
static const uint8_t ADC_CH[4] = {7, 8, 12, 11};        // their channel numbers (the ADC library's table for the 4.1)
static const uint8_t PIN_PPS = 2;                       // the GPS's once-a-second pulse, from Heltec 41
static const uint8_t PIN_RADIO_BUSY = 3;                // HIGH while the Heltec's radio is sending, from Heltec 6
static const uint8_t PIN_LED = 13;
#define LINK Serial1                                    // pin 1 out to the Heltec, pin 0 in from it

// ---------------------------------------------------------------- sizes
static uint32_t FS = 100000;               // samples a second, each mic (lowered at start-up if a sample takes too long)
using ears::RING;                          // the ring and the slot sizes are in catcher.h
using ears::PRE;
using ears::NEV;
using ears::NSLOT;
static const int QUIET = 250;              // of the PRE samples, these are taken as "before the bang"

// ---------------------------------------------------------------- state shared with the interrupt
DMAMEM static uint16_t ring[RING][4];
DMAMEM static ears::Slot slots[NSLOT];                  // recordings waiting to be looked at
static ears::Catcher catcher;                           // the trigger and the recording (catcher.h)
static ears::PulseClock gpsClock;                       // GPS time for a sample (pulseclock.h)
static volatile uint32_t overruns = 0;
static volatile bool ppsWas = false;
static uint32_t pairGapNs = 0, sampleNs = 0;            // mics 3, 4 are read this long after 1, 2; one whole sample takes this long

static ADC *adc = new ADC();
static IntervalTimer sampler;
static uint16_t ev[4][NEV];                             // the recording being looked at, one row per mic (12-bit)
static uint8_t evTag[NEV];                              // per sample: bit0 the radio was sending, bit1 the GPS pulse was high
static bool sdOk = false;
static uint32_t fileNo = 1, eventNo = 0, bootId = 0;    // eventNo: the bang the recording in ev belongs to
static int evPart = 0, evTrigMic = -1, evMore = 0;      // ... which part of it, what set it off, whether more follows
static uint32_t evFrame = 0, partsSeen = 0, notSaved = 0;
static bool evRadio = false;                            // the radio was sending somewhere in this recording
static bool live = false;

// the settings come from the Heltec ('C' lines). Until the first one, these stand in so a Teensy on its own can be
// tried on the bench; no hit is sent to the Heltec before it has given its own.
static snaprlink::Config cfg = {610, 914, 150, 2600, 0, 4, 0, {}};
static bool haveCfg = false;
static snaprlink::Reader reader;
static uint32_t hitsSent = 0, lastLineMs = 0, linesIn = 0;

// one conversion on both converters at once; returns false if they never finished (should not happen)
static inline bool readPair(uint8_t chA, uint8_t chB, uint16_t &a, uint16_t &b) {
  ADC1_HC0 = chA;
  ADC2_HC0 = chB;
  for (int guard = 0; guard < 4000; guard++) {
    if ((ADC1_HS & ADC_HS_COCO0) && (ADC2_HS & ADC_HS_COCO0)) {
      a = (uint16_t)ADC1_R0;
      b = (uint16_t)ADC2_R0;
      return true;
    }
  }
  a = (uint16_t)ADC1_R0;
  b = (uint16_t)ADC2_R0;
  return false;
}

static FASTRUN void sampleIsr() {
  uint16_t x[4];
  bool ok = readPair(ADC_CH[0], ADC_CH[1], x[0], x[1]);
  ok &= readPair(ADC_CH[2], ADC_CH[3], x[2], x[3]);
  if (!ok) overruns = overruns + 1;
  for (int i = 0; i < 4; i++) x[i] &= ears::SAMPLE_MASK;
  const bool pps = digitalReadFast(PIN_PPS), radio = digitalReadFast(PIN_RADIO_BUSY);
  if (pps && !ppsWas) gpsClock.pulse(catcher.frameNo);
  ppsWas = pps;
  catcher.feed(x, (uint16_t)((radio ? ears::TAG_RADIO : 0) | (pps ? ears::TAG_PULSE : 0)));
}

static uint32_t frameNow() { return catcher.frameNo; }

// ---------------------------------------------------------------- start-up
static void adcBegin() {
  for (uint8_t p : PIN_MIC) pinMode(p, INPUT_DISABLE);    // no pull or keeper on a pin that's being measured
  ADC_Module *mods[2] = {adc->adc0, adc->adc1};
  for (ADC_Module *m : mods) {
    m->setAveraging(1);
    m->setResolution(12);
    m->setConversionSpeed(ADC_CONVERSION_SPEED::VERY_HIGH_SPEED);
    m->setSamplingSpeed(ADC_SAMPLING_SPEED::VERY_HIGH_SPEED);
  }
  // one ordinary read of each pin on each converter: sets the pins up and shows both converters answer
  for (uint8_t p : PIN_MIC) { adc->adc0->analogRead(p); adc->adc1->analogRead(p); }
  // how long a sample takes, and how long after mics 1, 2 the mics 3, 4 are read
  uint32_t gap = 0, whole = 0;
  const int N = 2000;
  noInterrupts();
  for (int k = 0; k < N; k++) {
    uint16_t a, b;
    uint32_t c0 = ARM_DWT_CYCCNT;
    readPair(ADC_CH[0], ADC_CH[1], a, b);
    uint32_t c1 = ARM_DWT_CYCCNT;
    readPair(ADC_CH[2], ADC_CH[3], a, b);
    uint32_t c2 = ARM_DWT_CYCCNT;
    gap += c1 - c0;
    whole += c2 - c0;
  }
  interrupts();
  const double nsPerCycle = 1e9 / (double)F_CPU_ACTUAL;
  pairGapNs = (uint32_t)(gap / (double)N * nsPerCycle);
  sampleNs = (uint32_t)(whole / (double)N * nsPerCycle);
  // The interrupt must leave the rest of the program time to run: if a sample takes more than 55% of the time between
  // two, sample less often (otherwise USB and the card would stop answering).
  uint32_t periodUs = 1000000 / FS;
  while (sampleNs > periodUs * 550) periodUs += 2;
  FS = 1000000 / periodUs;
  gpsClock.setNominal(FS);
  // start each rest level where the mic sits now
  for (int i = 0; i < 4; i++) {
    uint32_t s = 0;
    for (int k = 0; k < 64; k++) {
      uint16_t v[4];
      readPair(ADC_CH[0], ADC_CH[1], v[0], v[1]);
      readPair(ADC_CH[2], ADC_CH[3], v[2], v[3]);
      s += v[i] & ears::SAMPLE_MASK;
    }
    catcher.restQ8[i] = (int32_t)(s / 64) << 8;
  }
}

static void sdBegin() {
  sdOk = SD.begin(BUILTIN_SDCARD);
  if (!sdOk) return;
  if (!SD.exists("/ears")) SD.mkdir("/ears");
  char name[40];
  for (fileNo = 1; fileNo < 100000; fileNo++) {
    snprintf(name, sizeof name, "/ears/e%05lu.bin", (unsigned long)fileNo);
    if (!SD.exists(name)) break;
  }
}

// ---------------------------------------------------------------- one recording
static ears::HitSetup setup_() {
  ears::HitSetup s = {(double)FS, pairGapNs / 1000.0, (int)catcher.trigCounts, cfg};
  return s;
}

static void saveEvent(const ears::HitWork &w) {
  if (!sdOk) return;
  char name[40];
  snprintf(name, sizeof name, "/ears/e%05lu.bin", (unsigned long)fileNo);
  File f = SD.open(name, FILE_WRITE);
  if (!f) { sdOk = false; return; }
  // 512-byte text header (JSON), then NEV samples of mic 1, then mic 2, mic 3, mic 4 (uint16, little-endian), like
  // BLIPR. Mic 1's samples carry two extra bits: 0x8000 the radio was sending, 0x4000 the GPS pulse was high.
  char hdr[512];
  memset(hdr, ' ', sizeof hdr);
  int len = snprintf(hdr, sizeof hdr,
    "{\"fmt\":\"snaprears1\",\"fw\":\"" FW_VERSION "\",\"boot\":\"%08lx\",\"event\":%lu,\"part\":%d,\"more\":%d,\"frame\":%lu,\"fs\":%lu,\"n\":%d,\"pre\":%d,"
    "\"mics\":4,\"gap_ns\":%lu,\"trig\":%d,\"trig_mic\":%d,\"ms\":%lu,\"radio\":%d,\"verdict\":%d,\"x_mm\":%ld,\"y_mm\":%ld,\"fit_us\":%.1f,"
    "\"start_us\":[%.1f,%.1f,%.1f,%.1f],\"first_us\":[%.1f,%.1f,%.1f,%.1f],\"size\":[%d,%d,%d,%d],\"dir\":[%d,%d,%d,%d]}",
    (unsigned long)bootId, (unsigned long)eventNo, evPart, evMore, (unsigned long)evFrame, (unsigned long)FS, NEV,
    evPart ? 0 : PRE, (unsigned long)pairGapNs, (int)catcher.trigCounts, evTrigMic + 1, (unsigned long)millis(), evRadio ? 1 : 0,
    (int)w.v, w.v == ears::V_HIT ? lround(w.r.x * 1000) : 0L, w.v == ears::V_HIT ? lround(w.r.y * 1000) : 0L, w.r.rmsUs,
    w.us[0], w.us[1], w.us[2], w.us[3],
    w.o[0].first * 1e6f / FS, w.o[1].first * 1e6f / FS, w.o[2].first * 1e6f / FS, w.o[3].first * 1e6f / FS,
    w.o[0].size, w.o[1].size, w.o[2].size, w.o[3].size, w.o[0].dir, w.o[1].dir, w.o[2].dir, w.o[3].dir);
  if (len > 0 && len < 511) hdr[len] = ' ';
  hdr[510] = '\r'; hdr[511] = '\n';
  f.write(hdr, sizeof hdr);
  static uint16_t row[NEV];
  for (int k = 0; k < NEV; k++)
    row[k] = (uint16_t)(ev[0][k] | ((evTag[k] & 1) ? ears::TAG_RADIO : 0) | ((evTag[k] & 2) ? ears::TAG_PULSE : 0));
  f.write((const uint8_t *)row, NEV * 2);
  for (int i = 1; i < 4; i++) f.write((const uint8_t *)ev[i], NEV * 2);
  f.close();
  fileNo++;
}

// send one line to the Heltec (a macro, not a template: the Arduino build trips over templates in a sketch)
#define sendLine(m) do { char b_[snaprlink::MAX_LINE + 8]; int n_ = snaprlink::write(b_, sizeof b_, (m)); if (n_ > 0) LINK.write(b_, n_); } while (0)

// the hit goes to the Heltec: the tilt at the shot, its GPS time, and the rest from the recording
static void sendHit(const ears::HitWork &w, const TiltNow &tl, bool madeUp) {
  snaprlink::Hit h = {};
  ears::fill(w, h);
  h.n = ++hitsSent;
  h.tiltOk = tl.found && tl.zeroed;
  h.leanCdeg = (int16_t)lroundf(tl.leanDeg * 100);
  h.rollCdeg = (int16_t)lroundf(tl.rollDeg * 100);
  h.swayTenthDeg = (uint8_t)fminf(tl.swayDeg * 10, 255);
  if (madeUp) h.flags |= 2;
  if (evRadio) h.flags |= 4;
  // when the bullet crossed the mic plane: that many samples into the recording
  const double pos = w.crossUs * 1e-6 * FS;
  const double whole = floor(pos);
  uint32_t sec = 0, us = 0;
  h.gps = !madeUp && gpsClock.stamp(evFrame + (uint32_t)(int32_t)whole, pos - whole, sec, us);
  h.utcSecOfDay = h.gps ? sec : 0;
  h.usIntoSec = h.gps ? us : 0;
  sendLine(h);
  Serial.printf("  HIT %lu: x %+.2f in, y %+.2f in, fit %.1f us, lean %.1f deg%s%s\n", (unsigned long)h.n, w.r.x / 0.0254,
                w.r.y / 0.0254, w.r.rmsUs, tl.leanDeg, h.gps ? "" : ", no GPS time", haveCfg ? "" : " (NOT sent on: no settings from the Heltec yet)");
}

static void report(const ears::HitWork &w, bool saved) {
  const char *kept = saved ? "" : !sdOk ? " (no card: not saved)" : " (not saved: the card is behind)";
  if (evPart > 0) {
    // what followed a bang with no gap. Its first samples are ringing, not quiet, so only a move that stands well out
    // of that ringing is called a bang here: it may be a second shot inside the first one's echoes.
    Serial.printf("event %lu, part %d (%.0f ms on, it was still loud)%s:", (unsigned long)eventNo, evPart + 1,
                  evPart * NEV * 1000.0f / FS, kept);
    bool any = false;
    for (int i = 0; i < 4; i++) {
      if (!w.o[i].found) continue;
      Serial.printf("  mic %d: a new big move %.0f us in, size %d", i + 1, w.us[i], w.o[i].size);
      any = true;
    }
    Serial.println(any ? "  <- maybe another bang" : "  ringing only");
    return;
  }
  Serial.printf("event %lu: set off by %s, %d of 4 mics have a bang%s%s\n", (unsigned long)eventNo,
                evTrigMic < 0 ? "the rec command" : (String("mic ") + (evTrigMic + 1)).c_str(), w.n, kept,
                evRadio ? " | the radio was sending during it" : "");
  for (int i = 0; i < 4; i++) {
    const ears::Onset &o = w.o[i];
    if (!o.found) { Serial.printf("  mic %d: nothing big (largest move %d counts, rest %.0f, noise %.1f)\n", i + 1, o.size, o.rest, o.noise); continue; }
    // "first": when the old trigger level was first passed. Before the start = something came ahead of the crack.
    const float firstUs = o.first < 0 ? -1 : o.first * 1e6f / FS + (i >= 2 ? pairGapNs / 1000.0f : 0);
    Serial.printf("  mic %d: crack starts %+8.1f us after the earliest, goes %s, size %d counts%s, past the old level for %.0f us | old trigger level passed %.0f us %s\n",
                  i + 1, w.us[i] - w.earliestUs, o.dir > 0 ? "UP" : "DOWN", o.size, o.clipped ? " (off the scale)" : "", w.pulseUs[i],
                  fabsf(firstUs - w.us[i]), firstUs < w.us[i] ? "BEFORE its start" : "after its start");
  }
  if (w.v != ears::V_HIT) {
    Serial.printf("  %s", ears::verdictText(w.v));
    if (w.v == ears::V_FAR || w.v == ears::V_NOFIT)
      Serial.printf(" (worked out at x %+.1f in, y %+.1f in, %.1f ft from the middle, fit %.1f us)", w.r.x / 0.0254, w.r.y / 0.0254, w.distFt, w.r.rmsUs);
    Serial.println();
  }
}

// The oldest recording waiting in memory: look at it, report it, send the hit, save it if the card can keep up,
// give its slot back. The interrupt goes on recording into the other slots all the while.
static void takeSlot() {
  const ears::Slot &s = catcher.front();
  evRadio = false;
  for (int k = 0; k < NEV; k++) {
    const uint16_t a = s.s[k][0];
    ev[0][k] = a & ears::SAMPLE_MASK;
    evTag[k] = (uint8_t)(((a & ears::TAG_RADIO) ? 1 : 0) | ((a & ears::TAG_PULSE) ? 2 : 0));
    if (a & ears::TAG_RADIO) evRadio = true;
    for (int i = 1; i < 4; i++) ev[i][k] = s.s[k][i] & ears::SAMPLE_MASK;
  }
  eventNo = s.event;
  evPart = s.part;
  evTrigMic = s.trigMic;
  evMore = s.more;
  evFrame = s.firstFrame;
  const bool save = sdOk && ears::worthSaving(evPart, catcher.waiting());
  catcher.pop();                             // everything needed is copied out: the slot is free again
  partsSeen++;
  digitalWriteFast(PIN_LED, HIGH);
  const TiltNow tl = tiltAt(evFrame + PRE);
  const uint16_t *rows[4] = {ev[0], ev[1], ev[2], ev[3]};
  ears::HitWork w = ears::workOut(rows, NEV, QUIET, setup_(), tl.found && tl.zeroed ? tl.leanDeg : 0);
  report(w, save);
  if (evPart == 0 && w.v == ears::V_HIT) {
    if (haveCfg) sendHit(w, tl, false);
    else Serial.printf("  a hit at x %+.2f in, y %+.2f in, fit %.1f us, worked out with 24 x 36 in and 2600 fps; NOT sent on: no settings from the Heltec yet\n",
                       w.r.x / 0.0254, w.r.y / 0.0254, w.r.rmsUs);
  }
  if (save) saveEvent(w); else if (sdOk) notSaved++;
  digitalWriteFast(PIN_LED, LOW);
}

// a made-up bullet through (x, y) inches: the mics' sound is made up, then everything runs as for a real one
static void madeUpHit(float xIn, float yIn, bool sendOn) {
  uint16_t *rows[4] = {ev[0], ev[1], ev[2], ev[3]};
  const ears::HitSetup s = setup_();
  ears::synth(rows, NEV, PRE, s, xIn * 0.0254, yIn * 0.0254, 0, 1500, micros() | 1);
  memset(evTag, 0, sizeof evTag);
  evRadio = false; evPart = 0; evTrigMic = -1; evMore = 0; evFrame = catcher.frameNo - NEV;
  const uint16_t *ro[4] = {ev[0], ev[1], ev[2], ev[3]};
  const uint32_t t0 = micros();
  ears::HitWork w = ears::workOut(ro, NEV, QUIET, s, 0);
  const uint32_t took = micros() - t0;
  Serial.printf("test: a made-up bullet through (%.2f, %.2f) in came out at (%.3f, %.3f) in, fit %.1f us, %lu us to work out: %s\n",
                xIn, yIn, w.r.x / 0.0254, w.r.y / 0.0254, w.r.rmsUs, (unsigned long)took, ears::verdictText(w.v));
  if (sendOn && w.v == ears::V_HIT && haveCfg) sendHit(w, tiltLatest(), true);
}

// ---------------------------------------------------------------- the link to the Heltec
static uint8_t restBad() {
  uint8_t m = 0;
  for (int i = 0; i < 4; i++) {
    const float v = (catcher.restQ8[i] >> 8) * 3.3f / 4096;
    if (v < 0.8f || v > 2.5f) m |= (uint8_t)(1 << i);          // a mic board rests near 1.65 V
  }
  return m;
}

static void sendStatus() {
  const TiltNow t = tiltLatest();
  snaprlink::Status s = {};
  for (int i = 0; i < 3; i++) s.fw[i] = FW[i];
  s.tilt = (uint8_t)((t.found ? 1 : 0) | (t.zeroed ? 2 : 0) | (t.faced ? 4 : 0));
  s.leanCdeg = (int16_t)lroundf(t.leanDeg * 100);
  s.rollCdeg = (int16_t)lroundf(t.rollDeg * 100);
  s.swayTenthDeg = (uint8_t)fminf(t.swayDeg * 10, 255);
  s.chipTempC = (int8_t)t.chipTempC;
  s.restBad = restBad();
  s.bangs = catcher.events;
  s.hits = hitsSent;
  s.lost = (uint16_t)min((uint32_t)65535, catcher.missed + catcher.cut);
  s.card = sdOk;
  s.pps = gpsClock.pulses() > 0 && catcher.frameNo - gpsClock.lastPulseFrame() < 2 * FS;
  s.cfgSum = haveCfg ? snaprlink::configSum(cfg) : 0;
  sendLine(s);
}

static void linkLine(const char *l) {
  linesIn++;
  lastLineMs = millis();
  snaprlink::Config c;
  snaprlink::Gps g;
  snaprlink::Command x;
  if (snaprlink::read(l, c)) {
    const bool changed = !haveCfg || snaprlink::configSum(c) != snaprlink::configSum(cfg);
    cfg = c;
    haveCfg = true;
    if (changed) Serial.printf("settings from the Heltec: frame %u x %u mm, %.1f C, %u fps, descent %.2f deg, limit %u ft%s\n", c.frameWMm,
                               c.frameHMm, c.tempTenthC / 10.0f, c.speedFps, c.descentCdeg / 100.0f, c.limitFt, c.micsOn ? ", mic positions from a photo" : "");
  } else if (snaprlink::read(l, g)) {
    gpsClock.second(g.utcSecOfDay, g.fix);
  } else if (snaprlink::read(l, x)) {
    snaprlink::Reply r = {x.what, 0};
    if (x.what == 'Z') r.ok = tiltZero(frameNow);
    else if (x.what == 'K') r.ok = tiltTipped(frameNow);
    else if (x.what == 'T') { madeUpHit(x.a / 25.4f, x.b / 25.4f, true); r.ok = 1; }
    Serial.printf("command %c from the Heltec: %s\n", x.what, r.ok ? "done" : "could not");
    sendLine(r);
  }
}

// ---------------------------------------------------------------- USB commands
static void show() {
  Serial.printf("SNAPR ears %s | %lu samples a second per mic | one sample takes %lu ns (%.0f%% of the time), mics 3 and 4 are read %lu ns after 1 and 2\n",
                FW_VERSION, (unsigned long)FS, (unsigned long)sampleNs, sampleNs * (double)FS / 1e7, (unsigned long)pairGapNs);
  Serial.printf("trigger: %d counts from rest (%.2f V) | card: %s | bangs so far: %lu | hits sent: %lu | samples the converters didn't finish: %lu\n",
                (int)catcher.trigCounts, catcher.trigCounts * 3.3f / 4096, sdOk ? "ok" : "none", (unsigned long)catcher.events,
                (unsigned long)hitsSent, (unsigned long)overruns);
  Serial.printf("recordings waiting in memory: %d of %d | not saved because the card was behind: %lu of %lu | bangs that found no free memory: %lu | recordings cut short: %lu | noise that ran 300 ms: %lu\n",
                catcher.waiting(), NSLOT, (unsigned long)notSaved, (unsigned long)partsSeen, (unsigned long)catcher.missed,
                (unsigned long)catcher.cut, (unsigned long)catcher.longNoise);
  Serial.print("rest levels now (V):");
  for (int i = 0; i < 4; i++) Serial.printf("  mic %d %.2f", i + 1, (catcher.restQ8[i] >> 8) * 3.3f / 4096);
  Serial.println("   (a mic board rests near 1.65 V)");
  const TiltNow t = tiltLatest();
  if (!t.found) Serial.println("tilt sensor: NOT FOUND (SCL on 24, SDA on 25, power on 3.3V)");
  else Serial.printf("tilt sensor: found, %s, %s | lean %+.2f deg, roll %+.2f deg, sway %.1f deg | chip %.0f C\n", t.zeroed ? "zeroed" : "NOT zeroed (type zero with the frame plumb)",
                     t.faced ? "facing learned" : "facing not learned (type tipped with the frame tipped back)", t.leanDeg, t.rollDeg, t.swayDeg, t.chipTempC);
  uint32_t sec = 0, us = 0;
  const bool pulse = gpsClock.pulses() > 0 && catcher.frameNo - gpsClock.lastPulseFrame() < 2 * FS;
  const bool timeOk = gpsClock.stamp(catcher.frameNo, 0, sec, us);
  Serial.printf("GPS pulse (pin %d): %s, %lu so far, %.1f samples a second by it | GPS time: ", PIN_PPS, pulse ? "arriving" : "NOT arriving",
                (unsigned long)gpsClock.pulses(), gpsClock.samplesPerSecond());
  if (timeOk) Serial.printf("%02lu:%02lu:%02lu UTC\n", (unsigned long)(sec / 3600), (unsigned long)(sec / 60 % 60), (unsigned long)(sec % 60));
  else Serial.println("not known (needs the pulse and the Heltec's 'which second' lines)");
  Serial.printf("Heltec: %s | lines from it: %lu good, %lu thrown away | radio wire (pin %d) is %s now\n",
                linesIn == 0 ? "NOTHING heard from it" : millis() - lastLineMs < 3000 ? "talking" : "gone QUIET", (unsigned long)linesIn,
                (unsigned long)reader.bad, PIN_RADIO_BUSY, digitalReadFast(PIN_RADIO_BUSY) ? "HIGH (sending)" : "low");
  Serial.printf("settings %s: frame %u x %u mm, %.1f C, %u fps, descent %.2f deg, limit %u ft%s\n", haveCfg ? "from the Heltec" : "(stand-ins: none from the Heltec yet)",
                cfg.frameWMm, cfg.frameHMm, cfg.tempTenthC / 10.0f, cfg.speedFps, cfg.descentCdeg / 100.0f, cfg.limitFt, cfg.micsOn ? ", mic positions from a photo" : "");
}

static void dump() {
  Serial.println("sample,us,mic1,mic2,mic3,mic4,radio");
  for (int k = 0; k < NEV; k++)
    Serial.printf("%d,%.0f,%u,%u,%u,%u,%d\n", k, (k - (evPart ? 0 : PRE)) * 1e6f / FS, ev[0][k], ev[1][k], ev[2][k], ev[3][k], evTag[k] & 1);
}

static void command(const String &raw) {
  String s = raw;
  s.trim();
  s.toLowerCase();
  int v;
  float a, b;
  if (s == "help" || s == "?") {
    Serial.println("show | live (levels twice a second; again to stop) | thr N (trigger level, counts from rest; 273 = 0.22 V)");
    Serial.println("rec (record right now, without a bang) | dump (the last recording as text: sample, us from the trigger, 4 mics, radio)");
    Serial.println("test X Y (a made-up bullet through X, Y inches from the middle: the whole chain from sound to hit; it goes on to the Heltec too)");
    Serial.println("zero (the frame is plumb now) | tipped (the frame is tipped straight back now)");
  } else if (s == "show") show();
  else if (s == "live") live = !live;
  else if (sscanf(s.c_str(), "thr %d", &v) == 1 && v >= 20 && v <= 2000) { catcher.trigCounts = v; show(); }
  else if (s == "rec") { catcher.forceNow = true; Serial.println("recording now"); }
  else if (s == "dump") dump();
  else if (sscanf(s.c_str(), "test %f %f", &a, &b) == 2) madeUpHit(a, b, true);
  else if (s == "zero") Serial.println(tiltZero(frameNow) ? "tilt zeroed: this is plumb" : "no tilt sensor");
  else if (s == "tipped") Serial.println(tiltTipped(frameNow) ? "learned which way the box faces" : "not learned: zero it plumb first, then tip it back 2 to 25 degrees");
  else if (s.length()) Serial.println("? type help");
}

// ---------------------------------------------------------------- setup / loop
void setup() {
  pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_PPS, INPUT_PULLDOWN);            // nothing wired = no pulses, not random ones
  pinMode(PIN_RADIO_BUSY, INPUT_PULLDOWN);
  Serial.begin(115200);
  LINK.begin(snaprlink::BAUD);
  uint32_t t0 = millis();
  while (!Serial && millis() - t0 < 2000) delay(10);
  bootId = (uint32_t)micros() ^ (uint32_t)ARM_DWT_CYCCNT;
  catcher.ring = ring;
  catcher.slots = slots;
  adcBegin();
  sdBegin();
  sampler.priority(0);                         // nothing may hold a sample up
  sampler.begin(sampleIsr, 1000000 / FS);
  if (!tiltBegin()) Serial.println("tilt sensor not found: hits will assume the frame is plumb");
  delay(300);                                  // let the rest levels settle before listening
  catcher.armed = true;
  show();
  Serial.println("listening (type help)");
}

void loop() {
  if (catcher.waiting() > 0) takeSlot();
  tiltPoll(catcher.frameNo);
  while (LINK.available()) if (reader.feed((char)LINK.read())) linkLine(reader.line());
  static uint32_t statusMs = 0;
  if (millis() - statusMs >= 333) { statusMs = millis(); sendStatus(); }
  static String line;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') { command(line); line = ""; }
    else if (line.length() < 60) line += c;
  }
  static uint32_t liveMs = 0;
  if (live && millis() - liveMs > 500) {
    liveMs = millis();
    // the last 50 ms of each mic: where it sits and how far it swings
    Serial.print("live:");
    const uint32_t end = catcher.frameNo;
    for (int i = 0; i < 4; i++) {
      uint32_t lo = 4095, hi = 0;
      for (uint32_t k = end - 5000; k != end; k++) {
        uint16_t x = ring[k & (RING - 1)][i] & ears::SAMPLE_MASK;
        if (x < lo) lo = x;
        if (x > hi) hi = x;
      }
      Serial.printf("  mic %d %.2f V, swing %.3f V", i + 1, (catcher.restQ8[i] >> 8) * 3.3f / 4096, (hi - lo) * 3.3f / 4096);
    }
    const TiltNow t = tiltLatest();
    if (t.found) Serial.printf(" | lean %+.2f, roll %+.2f", t.leanDeg, t.rollDeg);
    Serial.println();
  }
}
