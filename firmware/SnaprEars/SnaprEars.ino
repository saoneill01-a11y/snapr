// SNAPR ears: a Teensy 4.1 that records the four mics' whole sound and finds the crack in it.
//
// FIRST VERSIONS (Dec 29, 2026): written before the Teensy arrived. It compiles; it has NOT run on a board.
// What it is for now: a recorder. Every bang is kept (on the microSD card and as a summary on USB) so we can SEE what
// the mics put out: whether something arrives ahead of the crack, how big it is, and where the crack really starts.
// 0.2.0: it never stops listening. A recording runs on for as long as the mics stay loud, recordings wait in memory,
// and a slow card only means some aren't saved (catcher.h). Made for a range with many shooters (Sean, Dec 29).
// The hit position is still worked out by the Heltec's own program; the link to it (Serial1 and the time mark) is a
// draft that nothing reads yet.
//
// Wiring (docs/teensy_wiring.md): mic 1-4 signals through 1 k to pins 14, 15, 16, 17; mics powered from 3.3V;
// pin 1 (TX1) -> Heltec 4, pin 0 (RX1) <- Heltec 3, pin 2 -> Heltec 6 (time mark); VIN from the switched cell.
// Board: Teensy 4.1, USB type Serial, 600 MHz.   arduino-cli compile --fqbn teensy:avr:teensy41 firmware/SnaprEars
//
// How it samples: a timer interrupt 100,000 times a second. Each time, the two converters read mics 1 and 2 at the
// same instant, then mics 3 and 4 (a fixed moment later, measured at start-up and taken off again). All four mics
// share the one interrupt, so nothing that delays it can shift one mic against another.
#include <Arduino.h>
#include <ADC.h>
#include <SD.h>
#include "onset.h"
#include "catcher.h"

#define FW_VERSION "0.2.0"

// what was found in one event: each mic's crack, its start in microseconds from the start of the recording, how many
// mics have one, and the earliest start (defined up here so the Arduino build sees it before the functions that use it)
struct Found { ears::Onset o[4]; float us[4]; int n; float earliestUs; };

// ---------------------------------------------------------------- pins
static const uint8_t PIN_MIC[4] = {14, 15, 16, 17};     // A0-A3: every one can be read by both converters
static const uint8_t ADC_CH[4] = {7, 8, 12, 11};        // their channel numbers (the ADC library's table for the 4.1)
static const uint8_t PIN_MARK = 2;                      // goes HIGH at the sample that set the recording off
static const uint8_t PIN_LED = 13;

// ---------------------------------------------------------------- sizes
static uint32_t FS = 100000;               // samples a second, each mic (lowered at start-up if a sample takes too long)
using ears::RING;                          // the ring and the slot sizes are in catcher.h
using ears::PRE;
using ears::NEV;
using ears::NSLOT;
static const int QUIET = 250;              // of the PRE samples, these are taken as "before the bang"
static const uint32_t MARK_SAMPLES = 100;  // the time mark stays HIGH for 1 ms

// ---------------------------------------------------------------- state shared with the interrupt
DMAMEM static uint16_t ring[RING][4];
DMAMEM static ears::Slot slots[NSLOT];                  // recordings waiting to be looked at
static ears::Catcher catcher;                           // the trigger and the recording (catcher.h)
static volatile uint32_t overruns = 0, markOffFrame = 0;
static volatile bool markOn = false;
static uint32_t pairGapNs = 0, sampleNs = 0;            // mics 3, 4 are read this long after 1, 2; one whole sample takes this long

static ADC *adc = new ADC();
static IntervalTimer sampler;
static uint16_t ev[4][NEV];                             // the recording being looked at, one row per mic
static bool sdOk = false;
static uint32_t fileNo = 1, eventNo = 0, bootId = 0;    // eventNo: the bang the recording in ev belongs to
static int evPart = 0, evTrigMic = -1, evMore = 0;      // ... which part of it, what set it off, whether more follows
static uint32_t evFrame = 0, partsSeen = 0, notSaved = 0;
static bool live = false;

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
  const uint32_t f = catcher.frameNo;
  if (catcher.feed(x)) {                    // a bang starts with this sample
    digitalWriteFast(PIN_MARK, HIGH);       // the Heltec times this edge against its GPS clock
    markOn = true;
    markOffFrame = f + MARK_SAMPLES;
  } else if (markOn && f == markOffFrame) {
    digitalWriteFast(PIN_MARK, LOW);
    markOn = false;
  }
}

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
  // start each rest level where the mic sits now
  for (int i = 0; i < 4; i++) {
    uint32_t s = 0;
    for (int k = 0; k < 64; k++) {
      uint16_t v[4];
      readPair(ADC_CH[0], ADC_CH[1], v[0], v[1]);
      readPair(ADC_CH[2], ADC_CH[3], v[2], v[3]);
      s += v[i];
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

// ---------------------------------------------------------------- one event
// Each mic's crack start, microseconds from the start of the recording. Mics 3 and 4 were read pairGapNs later than
// 1 and 2, so their samples really sit that much later in time.
static Found lookAt() {
  Found r = {};
  r.earliestUs = 1e12f;
  for (int i = 0; i < 4; i++) {
    r.o[i] = ears::findOnset(ev[i], NEV, QUIET, catcher.trigCounts);
    r.us[i] = -1;
    if (!r.o[i].found) continue;
    r.us[i] = r.o[i].at * 1e6f / FS + (i >= 2 ? pairGapNs / 1000.0f : 0);
    if (r.us[i] < r.earliestUs) r.earliestUs = r.us[i];
    r.n++;
  }
  return r;
}

static void saveEvent(const Found &r) {
  if (!sdOk) return;
  char name[40];
  snprintf(name, sizeof name, "/ears/e%05lu.bin", (unsigned long)fileNo);
  File f = SD.open(name, FILE_WRITE);
  if (!f) { sdOk = false; return; }
  // 512-byte text header (JSON), then NEV samples of mic 1, then mic 2, mic 3, mic 4 (uint16, little-endian), like BLIPR
  char hdr[512];
  memset(hdr, ' ', sizeof hdr);
  int len = snprintf(hdr, sizeof hdr,
    "{\"fmt\":\"snaprears1\",\"fw\":\"" FW_VERSION "\",\"boot\":\"%08lx\",\"event\":%lu,\"part\":%d,\"more\":%d,\"frame\":%lu,\"fs\":%lu,\"n\":%d,\"pre\":%d,"
    "\"mics\":4,\"gap_ns\":%lu,\"trig\":%d,\"trig_mic\":%d,\"ms\":%lu,"
    "\"start_us\":[%.1f,%.1f,%.1f,%.1f],\"first_us\":[%.1f,%.1f,%.1f,%.1f],\"size\":[%d,%d,%d,%d],\"dir\":[%d,%d,%d,%d]}",
    (unsigned long)bootId, (unsigned long)eventNo, evPart, evMore, (unsigned long)evFrame, (unsigned long)FS, NEV,
    evPart ? 0 : PRE, (unsigned long)pairGapNs, (int)catcher.trigCounts, evTrigMic + 1, (unsigned long)millis(), r.us[0], r.us[1], r.us[2], r.us[3],
    r.o[0].first * 1e6f / FS, r.o[1].first * 1e6f / FS, r.o[2].first * 1e6f / FS, r.o[3].first * 1e6f / FS,
    r.o[0].size, r.o[1].size, r.o[2].size, r.o[3].size, r.o[0].dir, r.o[1].dir, r.o[2].dir, r.o[3].dir);
  if (len > 0 && len < 511) hdr[len] = ' ';
  hdr[510] = '\r'; hdr[511] = '\n';
  f.write(hdr, sizeof hdr);
  for (int i = 0; i < 4; i++) f.write((const uint8_t *)ev[i], NEV * 2);
  f.close();
  fileNo++;
}

static void report(const Found &r, bool saved) {
  const char *kept = saved ? "" : !sdOk ? " (no card: not saved)" : " (not saved: the card is behind)";
  if (evPart > 0) {
    // what followed a bang with no gap. Its first samples are ringing, not quiet, so only a move that stands well out
    // of that ringing is called a bang here: it may be a second shot inside the first one's echoes.
    Serial.printf("event %lu, part %d (%.0f ms on, it was still loud)%s:", (unsigned long)eventNo, evPart + 1,
                  evPart * NEV * 1000.0f / FS, kept);
    bool any = false;
    for (int i = 0; i < 4; i++) {
      if (!r.o[i].found) continue;
      Serial.printf("  mic %d: a new big move %.0f us in, size %d", i + 1, r.us[i], r.o[i].size);
      any = true;
    }
    Serial.println(any ? "  <- maybe another bang" : "  ringing only");
    return;
  }
  Serial.printf("event %lu: set off by %s, %d of 4 mics have a bang%s\n", (unsigned long)eventNo,
                evTrigMic < 0 ? "the rec command" : (String("mic ") + (evTrigMic + 1)).c_str(), r.n, kept);
  for (int i = 0; i < 4; i++) {
    const ears::Onset &o = r.o[i];
    if (!o.found) { Serial.printf("  mic %d: nothing big (largest move %d counts, rest %.0f, noise %.1f)\n", i + 1, o.size, o.rest, o.noise); continue; }
    // "first": when the old trigger level was first passed. Before the start = something came ahead of the crack.
    const float firstUs = o.first < 0 ? -1 : o.first * 1e6f / FS + (i >= 2 ? pairGapNs / 1000.0f : 0);
    Serial.printf("  mic %d: crack starts %+8.1f us after the earliest, goes %s, size %d counts%s | old trigger level passed %.0f us %s\n",
                  i + 1, r.us[i] - r.earliestUs, o.dir > 0 ? "UP" : "DOWN", o.size, o.clipped ? " (off the scale)" : "",
                  fabsf(firstUs - r.us[i]), firstUs < r.us[i] ? "BEFORE its start" : "after its start");
  }
  // draft line for the Heltec (nothing reads it yet): E, event, each mic's start in 0.1 us after the earliest (-1 = none),
  // sizes, directions, and how long after the time mark's edge the earliest start was (us; minus = before it)
  const float markUs = (float)PRE * 1e6f / FS;
  char line[160];
  int k = snprintf(line, sizeof line, "E,%lu", (unsigned long)eventNo);
  for (int i = 0; i < 4; i++) k += snprintf(line + k, sizeof line - k, ",%ld", r.o[i].found ? lroundf((r.us[i] - r.earliestUs) * 10) : -1L);
  for (int i = 0; i < 4; i++) k += snprintf(line + k, sizeof line - k, ",%d", r.o[i].size);
  for (int i = 0; i < 4; i++) k += snprintf(line + k, sizeof line - k, ",%d", r.o[i].dir);
  snprintf(line + k, sizeof line - k, ",%ld", r.n ? lroundf(r.earliestUs - markUs) : 0L);
  Serial1.println(line);
}

// The oldest recording waiting in memory: look at it, report it, save it if the card can keep up, give its slot back.
// The interrupt goes on recording into the other slots all the while.
static void takeSlot() {
  const ears::Slot &s = catcher.front();
  for (int k = 0; k < NEV; k++)
    for (int i = 0; i < 4; i++) ev[i][k] = s.s[k][i];
  eventNo = s.event;
  evPart = s.part;
  evTrigMic = s.trigMic;
  evMore = s.more;
  evFrame = s.firstFrame;
  const bool save = sdOk && ears::worthSaving(evPart, catcher.waiting());
  catcher.pop();                             // everything needed is copied out: the slot is free again
  partsSeen++;
  digitalWriteFast(PIN_LED, HIGH);
  Found r = lookAt();
  report(r, save);
  if (save) saveEvent(r); else if (sdOk) notSaved++;
  digitalWriteFast(PIN_LED, LOW);
}

// ---------------------------------------------------------------- USB commands
static void show() {
  Serial.printf("SNAPR ears %s | %lu samples a second per mic | one sample takes %lu ns (%.0f%% of the time), mics 3 and 4 are read %lu ns after 1 and 2\n",
                FW_VERSION, (unsigned long)FS, (unsigned long)sampleNs, sampleNs * (double)FS / 1e7, (unsigned long)pairGapNs);
  Serial.printf("trigger: %d counts from rest (%.2f V) | card: %s | bangs so far: %lu | samples the converters didn't finish: %lu\n",
                (int)catcher.trigCounts, catcher.trigCounts * 3.3f / 4096, sdOk ? "ok" : "none", (unsigned long)catcher.events, (unsigned long)overruns);
  Serial.printf("recordings waiting in memory: %d of %d | not saved because the card was behind: %lu of %lu | bangs that found no free memory: %lu | recordings cut short: %lu | noise that ran 300 ms: %lu\n",
                catcher.waiting(), NSLOT, (unsigned long)notSaved, (unsigned long)partsSeen, (unsigned long)catcher.missed,
                (unsigned long)catcher.cut, (unsigned long)catcher.longNoise);
  Serial.print("rest levels now (V):");
  for (int i = 0; i < 4; i++) Serial.printf("  mic %d %.2f", i + 1, (catcher.restQ8[i] >> 8) * 3.3f / 4096);
  Serial.println("   (a mic board rests near 1.65 V; 0.00 = nothing plugged in)");
}

static void dump() {
  Serial.println("sample,us,mic1,mic2,mic3,mic4");
  for (int k = 0; k < NEV; k++)
    Serial.printf("%d,%.0f,%u,%u,%u,%u\n", k, (k - (evPart ? 0 : PRE)) * 1e6f / FS, ev[0][k], ev[1][k], ev[2][k], ev[3][k]);
}

static void command(const String &raw) {
  String s = raw;
  s.trim();
  s.toLowerCase();
  int v;
  if (s == "help" || s == "?") {
    Serial.println("show | live (levels twice a second; again to stop) | thr N (trigger level, counts from rest; 273 = 0.22 V)");
    Serial.println("rec (record right now, without a bang) | dump (the last recording as text: sample, us from the trigger, 4 mics)");
  } else if (s == "show") show();
  else if (s == "live") live = !live;
  else if (sscanf(s.c_str(), "thr %d", &v) == 1 && v >= 20 && v <= 2000) { catcher.trigCounts = v; show(); }
  else if (s == "rec") { catcher.forceNow = true; Serial.println("recording now"); }
  else if (s == "dump") dump();
  else if (s.length()) Serial.println("? type help");
}

// ---------------------------------------------------------------- setup / loop
void setup() {
  pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_MARK, OUTPUT);
  digitalWriteFast(PIN_MARK, LOW);
  Serial.begin(115200);
  Serial1.begin(115200);
  uint32_t t0 = millis();
  while (!Serial && millis() - t0 < 2000) delay(10);
  bootId = (uint32_t)micros() ^ (uint32_t)ARM_DWT_CYCCNT;
  catcher.ring = ring;
  catcher.slots = slots;
  adcBegin();
  sdBegin();
  sampler.priority(0);                         // nothing may hold a sample up
  sampler.begin(sampleIsr, 1000000 / FS);
  delay(300);                                  // let the rest levels settle before listening
  catcher.armed = true;
  show();
  Serial.println("listening (type help)");
}

void loop() {
  if (catcher.waiting() > 0) takeSlot();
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
        uint16_t x = ring[k & (RING - 1)][i];
        if (x < lo) lo = x;
        if (x > hi) hi = x;
      }
      Serial.printf("  mic %d %.2f V, swing %.3f V", i + 1, (catcher.restQ8[i] >> 8) * 3.3f / 4096, (hi - lo) * 3.3f / 4096);
    }
    Serial.println();
  }
}
