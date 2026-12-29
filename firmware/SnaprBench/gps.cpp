// SNAPR GPS (same file in SnaprTarget and SnaprBench). See gps.h.
#include "gps.h"
#include "config.h"
#include "capture.h"

static HardwareSerial &gpsSerial = Serial1;
static char line[100];
static int len = 0;
static GpsTime now = {false, 0, 0, 0};
static GpsDiag diag = {0, 0, 0};
static uint8_t viewBy[6];   // satellites in view per system (GP GL GA GB BD GQ), from the GSV lines
static GpsPos pos = {false, 0, 0, 0, 99, 0, 0};
static GpsMin mins[GPS_KEEP_MIN];   // completed minutes, newest first
static int nMins = 0;
static struct { int minute; uint16_t n; double lat, lon, alt; } cur = {-1, 0, 0, 0, 0};   // the minute being summed

void gpsBegin() {
  pinMode(PIN_GPS_EN, OUTPUT);
  digitalWrite(PIN_GPS_EN, LOW);          // GPS power on
  pinMode(PIN_GPS_STANDBY, OUTPUT);
  digitalWrite(PIN_GPS_STANDBY, HIGH);    // keep it awake
  pinMode(PIN_GPS_RESET, OUTPUT);
  digitalWrite(PIN_GPS_RESET, HIGH);
  gpsSerial.begin(9600, SERIAL_8N1, PIN_GPS_RX, PIN_GPS_TX);
}

static int field(const char *s, int n, char *out, int outLen) {   // n-th comma field
  int f = 0, o = 0;
  for (const char *p = s; *p && *p != '*'; p++) {
    if (*p == ',') { if (f == n) break; f++; continue; }
    if (f == n && o < outLen - 1) out[o++] = *p;
  }
  out[o] = 0;
  return o;
}

void gpsOffsetM(double lat, double lon, double fromLat, double fromLon, float &northM, float &eastM) {
  // meters per degree on the WGS84 ellipsoid at this latitude (good to ~1 cm over a few km)
  double p = (lat + fromLat) * 0.5 * M_PI / 180;
  double mLat = 111132.92 - 559.82 * cos(2 * p) + 1.175 * cos(4 * p);
  double mLon = 111412.84 * cos(p) - 93.5 * cos(3 * p);
  northM = (float)((lat - fromLat) * mLat);
  eastM = (float)((lon - fromLon) * mLon);
}

float gpsMeters(const GpsMin &a, const GpsMin &b) {
  float n, e;
  gpsOffsetM(a.lat, a.lon, b.lat, b.lon, n, e);
  return sqrtf(n * n + e * e);
}

int gpsMinutes(GpsMin *out, int max) {
  int n = nMins < max ? nMins : max;
  for (int i = 0; i < n; i++) out[i] = mins[i];
  return n;
}

GpsPos gpsPos() { return pos; }

static void closeMinute() {
  if (cur.minute >= 0 && cur.n >= GPS_MIN_FIXES) {
    GpsMin m = {(uint16_t)cur.minute, (uint8_t)(cur.n > 255 ? 255 : cur.n), cur.lat / cur.n, cur.lon / cur.n,
                (float)(cur.alt / cur.n)};
    if (nMins && gpsMeters(m, mins[0]) > GPS_MOVED_M) nMins = 0;   // moved: the old minutes are somewhere else
    memmove(&mins[1], &mins[0], sizeof(GpsMin) * (GPS_KEEP_MIN - 1));
    mins[0] = m;
    if (nMins < GPS_KEEP_MIN) nMins++;
  }
  cur.n = 0; cur.lat = cur.lon = cur.alt = 0;
}

static double nmeaDeg(const char *v, const char *hemi) {   // ddmm.mmmm / dddmm.mmmm
  double x = atof(v);
  int d = (int)(x / 100);
  double deg = d + (x - d * 100) / 60;
  return (hemi[0] == 'S' || hemi[0] == 'W') ? -deg : deg;
}

// $GNGGA,hhmmss.sss,ddmm.mmmm,N,dddmm.mmmm,W,quality,sats,hdop,alt,M,...
static void parseGga(const char *s) {
  char t[16], la[16], ns[4], lo[16], ew[4], q[4], hd[8], al[12], sv[6];
  field(s, 1, t, sizeof t);
  field(s, 2, la, sizeof la); field(s, 3, ns, sizeof ns);
  field(s, 4, lo, sizeof lo); field(s, 5, ew, sizeof ew);
  field(s, 6, q, sizeof q); field(s, 7, sv, sizeof sv); field(s, 8, hd, sizeof hd); field(s, 9, al, sizeof al);
  pos.quality = atoi(q);
  pos.sats = atoi(sv);
  pos.ok = pos.quality >= 1 && strlen(la) > 3 && strlen(lo) > 3;
  pos.hdop = hd[0] ? atof(hd) : 99;
  if (pos.ok) { pos.lat = nmeaDeg(la, ns); pos.lon = nmeaDeg(lo, ew); pos.altM = atof(al); }
  if (strlen(t) < 4) return;
  int minute = ((t[0] - '0') * 10 + (t[1] - '0')) * 60 + (t[2] - '0') * 10 + (t[3] - '0');
  if (minute != cur.minute) { closeMinute(); cur.minute = minute; }
  if (pos.ok && pos.hdop <= GPS_MAX_HDOP && pos.sats >= 5) {
    cur.n++; cur.lat += pos.lat; cur.lon += pos.lon; cur.alt += pos.altM;
  }
}

// Which UTC second each PPS pulse starts: second = pulse count + an offset that stays the same while no pulse is missed.
// Each RMC line gives a reading of that offset. A line read late (the loop was busy, so the next pulse has already
// been counted) reads 1 too low, never too high: that put a bench shot exactly 1 s early 4 times in 1,309 on
// Dec 27, 2026. So the offset is the highest of the last few readings.
static const int OFFS = 5;
static int32_t offs[OFFS];
static int nOffs = 0, iOffs = 0;
static int32_t wrapDay(int64_t v) { return (int32_t)((v % 86400 + 86400) % 86400); }
static int32_t pulseOffset(uint32_t sec, uint32_t count) {
  int32_t d = wrapDay((int64_t)sec - (int64_t)count);
  offs[iOffs] = d;
  iOffs = (iOffs + 1) % OFFS;
  if (nOffs < OFFS) nOffs++;
  int32_t up = 0;                                  // how far the highest recent reading is above this one
  for (int i = 0; i < nOffs; i++) {
    int32_t more = wrapDay((int64_t)offs[i] - d);  // 0 = the same; 1 to 3 = this line was read that many pulses late
    if (more <= 3 && more > up) up = more;
  }
  return wrapDay((int64_t)d + up);
}

static void parse(const char *s) {
  // $GNRMC,hhmmss.sss,A,...   (A = valid)    $GNGGA,hhmmss,lat,N,lon,E,fix,sats,...
  char f[16];
  if (strncmp(s + 3, "RMC", 3) == 0) {
    field(s, 1, f, sizeof f);
    char st[4];
    field(s, 2, st, sizeof st);
    if (strlen(f) >= 6 && st[0] == 'A') {
      uint32_t hh = (f[0] - '0') * 10 + (f[1] - '0'), mm = (f[2] - '0') * 10 + (f[3] - '0'),
               ss = (f[4] - '0') * 10 + (f[5] - '0');
      // the RMC after a PPS edge names that edge's second; read late, it's put right by pulseOffset()
      uint32_t count = capturePpsCount();
      now.utcSecOfDay = (uint32_t)wrapDay((int64_t)pulseOffset(hh * 3600 + mm * 60 + ss, count) + (int64_t)count);
      now.ppsCount = count;
      now.fix = true;
    } else {
      now.fix = false;
      nOffs = iOffs = 0;
    }
  } else if (strncmp(s + 3, "GSV", 3) == 0) {
    // $GPGSV,msgs,msgNo,inView,...   one set per system; add the systems up
    static const char *sys[6] = {"GP", "GL", "GA", "GB", "BD", "GQ"};
    for (int i = 0; i < 6; i++)
      if (strncmp(s + 1, sys[i], 2) == 0) {
        field(s, 3, f, sizeof f);
        viewBy[i] = atoi(f);
        int t = 0;
        for (int k = 0; k < 6; k++) t += viewBy[k];
        diag.inView = t > 255 ? 255 : t;
      }
  } else if (strncmp(s + 3, "GGA", 3) == 0) {
    field(s, 7, f, sizeof f);
    now.sats = atoi(f);
    parseGga(s);
  }
}

void gpsPoll() {
  while (gpsSerial.available()) {
    char c = gpsSerial.read();
    diag.bytes++;
    if (c == '$') len = 0;
    if (c == '\r' || c == '\n') {
      if (len > 6 && line[0] == '$') { line[len] = 0; diag.lines++; parse(line); }
      len = 0;
    } else if (len < (int)sizeof(line) - 1) {
      line[len++] = c;
    }
  }
}

GpsTime gpsTime() { return now; }
GpsDiag gpsDiag() { return diag; }
