// SNAPR ears: the tilt sensor on the Teensy. See tiltsense.h.
#include "tiltsense.h"
#include "tilt_math.h"
#include <Wire.h>
#include <EEPROM.h>

static TwoWire &bus = Wire2;                 // SCL2 = pin 24, SDA2 = pin 25
static const uint8_t MPU = 0x68;
static const float RAD = TILT_RAD;
static bool present = false;

struct Kept {                                // in the Teensy's EEPROM
  uint32_t magic;
  float up[3];                               // "up" when the frame is plumb, in the sensor's axes
  float normal[3];                           // the way to the shooter, in the sensor's axes
  uint8_t zeroed, faced;
};
static const uint32_t MAGIC = 0x534E5431;    // "SNT1"
static Kept kept = {MAGIC, {0, 1, 0}, {-1, 0, 0}, 0, 0};

struct Sample { uint32_t frame; float up[3]; };
static const int HIST = 128;                 // 0.64 s at 200 a second
static Sample hist[HIST];
static int head = 0, count = 0;
static float est[3] = {0, 1, 0};             // the filtered "up" (unit)
static float gyroBias[3] = {0, 0, 0};
static float chipTemp = 0;
static float swayRing[100];                  // the lean every 40 ms: the last 4 s
static int swayHead = 0, swayCount = 0;
static uint32_t lastUs = 0;

static void wr(uint8_t reg, uint8_t v) { bus.beginTransmission(MPU); bus.write(reg); bus.write(v); bus.endTransmission(); }

static bool readRaw(float a[3], float g[3], float &temp) {
  bus.beginTransmission(MPU);
  bus.write(0x3B);
  if (bus.endTransmission(false) != 0) return false;
  if (bus.requestFrom((int)MPU, 14) != 14) return false;
  int16_t v[7];
  for (int i = 0; i < 7; i++) { int hi = bus.read(), lo = bus.read(); v[i] = (int16_t)((hi << 8) | lo); }
  for (int i = 0; i < 3; i++) a[i] = v[i] / 16384.0f;              // g (+/-2 g range)
  temp = v[3] / 340.0f + 36.53f;
  for (int i = 0; i < 3; i++) g[i] = v[4 + i] / 131.0f / RAD;      // rad/s (+/-250 deg/s range)
  return true;
}

static void angles(const float up[3], float &lean, float &roll) { tiltAngles(up, kept.up, kept.normal, lean, roll); }

bool tiltBegin() {
  Kept k;
  EEPROM.get(0, k);
  if (k.magic == MAGIC) kept = k;
  bus.begin();
  bus.setClock(400000);
  bus.beginTransmission(MPU);
  if (bus.endTransmission() != 0) return false;
  wr(0x6B, 0x01);   // wake, clock from gyro X
  wr(0x1A, 0x03);   // low-pass ~44 Hz
  wr(0x19, 0x04);   // 200 samples a second
  wr(0x1B, 0x00);   // gyro +/-250 deg/s
  wr(0x1C, 0x00);   // accel +/-2 g
  delay(50);
  float sum[3] = {0, 0, 0}, asum[3] = {0, 0, 0}, a[3], g[3], t;
  int n = 0;
  for (int i = 0; i < 200; i++) {
    if (readRaw(a, g, t)) { for (int k2 = 0; k2 < 3; k2++) { sum[k2] += g[k2]; asum[k2] += a[k2]; } n++; }
    delay(5);
  }
  if (n < 50) return false;
  for (int k2 = 0; k2 < 3; k2++) { gyroBias[k2] = sum[k2] / n; est[k2] = asum[k2] / n; }
  tiltNorm(est);
  lastUs = micros();
  present = true;
  return true;
}

void tiltPoll(uint32_t frame) {
  if (!present) return;
  const uint32_t now = micros();
  if (now - lastUs < 5000) return;
  float dt = (now - lastUs) * 1e-6f;
  lastUs = now;
  if (dt > 0.05f) dt = 0.05f;                 // the loop was held up (a card write): don't swing the estimate
  float a[3], g[3], temp;
  if (!readRaw(a, g, temp)) return;
  chipTemp = temp;
  for (int i = 0; i < 3; i++) g[i] -= gyroBias[i];
  // turn the estimate with the gyro: d(up)/dt = -w x up; then lean a little on the accelerometer (about 0.1 s)
  const float alpha = 0.1f / (0.1f + dt);
  float c0 = g[1] * est[2] - g[2] * est[1], c1 = g[2] * est[0] - g[0] * est[2], c2 = g[0] * est[1] - g[1] * est[0];
  float p[3] = {est[0] - c0 * dt, est[1] - c1 * dt, est[2] - c2 * dt};
  tiltNorm(p);
  float an[3] = {a[0], a[1], a[2]};
  tiltNorm(an);
  for (int i = 0; i < 3; i++) est[i] = alpha * p[i] + (1 - alpha) * an[i];
  tiltNorm(est);
  Sample &s = hist[head];
  s.frame = frame;
  for (int i = 0; i < 3; i++) s.up[i] = est[i];
  head = (head + 1) % HIST;
  if (count < HIST) count++;
  static int every = 0;
  if (++every >= 8) {                         // every 40 ms
    every = 0;
    float l, r;
    angles(est, l, r);
    swayRing[swayHead] = l;
    swayHead = (swayHead + 1) % 100;
    if (swayCount < 100) swayCount++;
  }
}

TiltNow tiltAt(uint32_t frame) {
  TiltNow t = {present, kept.zeroed != 0, kept.faced != 0, 0, 0, 0, chipTemp};
  if (!present || count == 0) return t;
  int best = (head - 1 + HIST) % HIST;
  uint32_t bestD = 0xFFFFFFFF;
  for (int i = 0; i < count; i++) {
    const int k = (head - 1 - i + HIST) % HIST;
    const int32_t d = (int32_t)(hist[k].frame - frame);
    const uint32_t ad = (uint32_t)(d < 0 ? -d : d);
    if (ad < bestD) { bestD = ad; best = k; }
  }
  angles(hist[best].up, t.leanDeg, t.rollDeg);
  float lo = 1e9f, hi = -1e9f;
  for (int i = 0; i < swayCount; i++) { lo = fminf(lo, swayRing[i]); hi = fmaxf(hi, swayRing[i]); }
  t.swayDeg = swayCount ? hi - lo : 0;
  return t;
}

TiltNow tiltLatest() { return tiltAt(count ? hist[(head - 1 + HIST) % HIST].frame : 0); }

// half a second of the filtered "up", averaged (the frame must be still)
static void average(float s[3], uint32_t (*frameNow)()) {
  s[0] = s[1] = s[2] = 0;
  for (int i = 0; i < 25; i++) {
    const uint32_t until = millis() + 20;
    while (millis() < until) tiltPoll(frameNow());
    for (int k = 0; k < 3; k++) s[k] += est[k];
  }
  tiltNorm(s);
}

bool tiltZero(uint32_t (*frameNow)()) {
  if (!present) return false;
  float s[3];
  average(s, frameNow);
  for (int k = 0; k < 3; k++) kept.up[k] = s[k];
  kept.zeroed = 1;
  EEPROM.put(0, kept);
  swayCount = swayHead = 0;
  return true;
}

bool tiltTipped(uint32_t (*frameNow)()) {
  if (!present || !kept.zeroed) return false;
  float s[3];
  average(s, frameNow);
  if (!tiltLearnNormal(s, kept.up, kept.normal)) return false;
  kept.faced = 1;
  EEPROM.put(0, kept);
  swayCount = swayHead = 0;        // the last 4 s of lean were worked out the old way
  return true;
}
