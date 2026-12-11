// SNAPR target tilt sensor. See tilt.h.
#include "tilt.h"
#include "config.h"
#include <Wire.h>
#include "esp_timer.h"

static const uint8_t MPU = 0x68;
static bool present = false;
static const float RAD = 57.29578f;

// history: filtered "up" direction (sensor axes) with its time
struct Sample { int64_t t; float up[3]; };
static const int HIST = 256;          // ~0.5 s at 500 Hz
static Sample hist[HIST];
static volatile int head = 0;         // next slot to write
static volatile int count = 0;
static float est[3] = {0, 1, 0};      // current filtered up (unit)
static float gyroBias[3] = {0, 0, 0};
static volatile float chipTemp = 0;
static SemaphoreHandle_t lock;
static float swayRing[100];            // lean every 40 ms: the last 4 s, for "how much is it swaying"
static int swayHead = 0, swayCount = 0;
static void angles(const float up[3], float &lean, float &roll);

static void wr(uint8_t reg, uint8_t v) {
  Wire.beginTransmission(MPU); Wire.write(reg); Wire.write(v); Wire.endTransmission();
}

static bool readRaw(float a[3], float g[3], float &temp) {
  Wire.beginTransmission(MPU);
  Wire.write(0x3B);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom((int)MPU, 14) != 14) return false;
  int16_t v[7];
  for (int i = 0; i < 7; i++) v[i] = (int16_t)((Wire.read() << 8) | Wire.read());
  for (int i = 0; i < 3; i++) a[i] = v[i] / 16384.0f;              // g (+/-2 g range)
  temp = v[3] / 340.0f + 36.53f;
  for (int i = 0; i < 3; i++) g[i] = v[4 + i] / 131.0f / RAD;      // rad/s (+/-250 deg/s range)
  return true;
}

static void norm(float v[3]) {
  float n = sqrtf(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]);
  if (n > 1e-6f) { v[0] /= n; v[1] /= n; v[2] /= n; }
}

static void task(void *) {
  const float dt = 0.002f, alpha = 0.98f;
  TickType_t last = xTaskGetTickCount();
  for (;;) {
    float a[3], g[3], temp;
    if (readRaw(a, g, temp)) {
      chipTemp = temp;
      for (int i = 0; i < 3; i++) g[i] -= gyroBias[i];
      // turn the estimate with the gyro: d(up)/dt = -w x up
      float c0 = g[1] * est[2] - g[2] * est[1], c1 = g[2] * est[0] - g[0] * est[2], c2 = g[0] * est[1] - g[1] * est[0];
      float p[3] = {est[0] - c0 * dt, est[1] - c1 * dt, est[2] - c2 * dt};
      norm(p);
      float an[3] = {a[0], a[1], a[2]};
      norm(an);   // the accelerometer at rest reads "up"
      for (int i = 0; i < 3; i++) est[i] = alpha * p[i] + (1 - alpha) * an[i];
      norm(est);
      xSemaphoreTake(lock, portMAX_DELAY);
      Sample &s = hist[head];
      s.t = esp_timer_get_time();
      for (int i = 0; i < 3; i++) s.up[i] = est[i];
      head = (head + 1) % HIST;
      if (count < HIST) count = count + 1;
      static int every = 0;
      if (++every >= 20) {
        every = 0;
        float l, r;
        angles(est, l, r);
        swayRing[swayHead] = l;
        swayHead = (swayHead + 1) % 100;
        if (swayCount < 100) swayCount++;
      }
      xSemaphoreGive(lock);
    }
    vTaskDelayUntil(&last, pdMS_TO_TICKS(2));
  }
}

bool tiltBegin() {
  lock = xSemaphoreCreateMutex();
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  Wire.beginTransmission(MPU);
  if (Wire.endTransmission() != 0) {
    Serial.println("tilt: no GY-521 found on GPIO17/18");
    return false;
  }
  wr(0x6B, 0x01);   // wake, clock from gyro X
  wr(0x1A, 0x03);   // low-pass ~44 Hz (1 kHz sampling)
  wr(0x19, 0x01);   // 500 samples/s
  wr(0x1B, 0x00);   // gyro +/-250 deg/s
  wr(0x1C, 0x00);   // accel +/-2 g
  delay(50);
  // gyro bias: average 1 s while still (switch on with the frame at rest)
  float sum[3] = {0, 0, 0}, a[3], g[3], t, asum[3] = {0, 0, 0};
  int n = 0;
  for (int i = 0; i < 500; i++) {
    if (readRaw(a, g, t)) { for (int k = 0; k < 3; k++) { sum[k] += g[k]; asum[k] += a[k]; } n++; }
    delay(2);
  }
  if (n < 100) return false;
  for (int k = 0; k < 3; k++) { gyroBias[k] = sum[k] / n; est[k] = asum[k] / n; }
  norm(est);
  present = true;
  xTaskCreatePinnedToCore(task, "tilt", 4096, nullptr, 2, nullptr, 0);
  return true;
}

bool tiltPresent() { return present; }

// lean and roll of a measured up vector, using the zeroed frame axes
static void angles(const float up[3], float &lean, float &roll) {
  const float *y = settings.up;     // frame "up" in sensor axes, when plumb
  float z[3] = {settings.normal[0], settings.normal[1], settings.normal[2]};
  float d = z[0] * y[0] + z[1] * y[1] + z[2] * y[2];
  for (int i = 0; i < 3; i++) z[i] -= d * y[i];
  norm(z);
  float x[3] = {y[1] * z[2] - y[2] * z[1], y[2] * z[0] - y[0] * z[2], y[0] * z[1] - y[1] * z[0]};   // y cross z
  float uz = up[0] * z[0] + up[1] * z[1] + up[2] * z[2];
  float ux = up[0] * x[0] + up[1] * x[1] + up[2] * x[2];
  float uy = up[0] * y[0] + up[1] * y[1] + up[2] * y[2];
  lean = asinf(fmaxf(-1, fminf(1, uz))) * RAD;          // top back: the frame's normal tips up
  roll = atan2f(-ux, uy) * RAD;                          // clockwise: the right side drops
}

Tilt tiltAt(int64_t when) {
  Tilt t = {false, 0, 0, 0, chipTemp};
  if (!present || count == 0) return t;
  xSemaphoreTake(lock, portMAX_DELAY);
  int best = (head - 1 + HIST) % HIST;
  int64_t bestDt = INT64_MAX;
  float lo = 1e9f, hi = -1e9f;
  for (int i = 0; i < swayCount; i++) { lo = fminf(lo, swayRing[i]); hi = fmaxf(hi, swayRing[i]); }
  for (int i = 0; i < count; i++) {
    const Sample &s = hist[(head - 1 - i + HIST) % HIST];
    int64_t dt = s.t > when ? s.t - when : when - s.t;
    if (dt < bestDt) { bestDt = dt; best = (head - 1 - i + HIST) % HIST; }
  }
  float up[3] = {hist[best].up[0], hist[best].up[1], hist[best].up[2]};
  xSemaphoreGive(lock);
  angles(up, t.leanDeg, t.rollDeg);
  t.swayDeg = swayCount ? hi - lo : 0;
  t.ok = settings.tiltZeroed;
  return t;
}

Tilt tiltNow() { return tiltAt(esp_timer_get_time()); }

bool tiltZero() {
  if (!present) return false;
  // average 0.5 s of the filtered "up" (the frame must be still and plumb)
  float s[3] = {0, 0, 0};
  for (int i = 0; i < 25; i++) { for (int k = 0; k < 3; k++) s[k] += est[k]; delay(20); }
  norm(s);
  for (int k = 0; k < 3; k++) settings.up[k] = s[k];
  settings.tiltZeroed = true;
  saveSettings();
  return true;
}
