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
      now.utcSecOfDay = hh * 3600 + mm * 60 + ss;   // the RMC after a PPS edge names that edge's second
      now.ppsCount = capturePpsCount();
      now.fix = true;
    } else {
      now.fix = false;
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
