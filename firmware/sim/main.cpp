// SNAPR shot simulator: runs the real target and bench programs side by side on the Mac and shoots at them.
//
// A made-up range: the shooter at the bench, the frame RANGE yards away. For each shot the world works out, from
// its own physics (not the firmware's), when each of the target's four mics hears the bullet's crack and the
// muzzle blast, and when the bench mic hears the shot. Those become comparator edges on the boards' capture
// pins. The GPS gives each board a pulse each second and its NMEA text; the radio carries packets with real
// LoRa air time; a fake phone connects over Bluetooth, sends settings and reads what the bench sends.
// At the end every hit Range Book would get is checked against the truth.
//
// Build and run:  make -C firmware/sim && firmware/sim/snapr_sim          (options: snapr_sim --help)
#include <algorithm>
#include "sim.h"
#include <cstring>

namespace tgt {
extern int tippedCalls;
extern HardwareSerial Serial, Serial1;
void setup();
void loop();
#include "../SnaprTarget/config.h"
}
namespace bnch {
extern HardwareSerial Serial, Serial1;
void setup();
void loop();
#include "../SnaprBench/config.h"
}

static const char *HIT = "bac90002-31a3-4253-8e7f-46e05b0e1f96";
static const char *STATUS = "bac90003-31a3-4253-8e7f-46e05b0e1f96";
static const char *CMD = "bac90004-31a3-4253-8e7f-46e05b0e1f96";
static const char *SHOT = "bac90005-31a3-4253-8e7f-46e05b0e1f96";

static const double IN = 0.0254, FT = 0.3048, YD = 0.9144, DEG = M_PI / 180;
static const int64_t S = 1000000000LL, MS = 1000000LL;

// ---------------------------------------------------------------- options
struct Opts {
  int shots = 12;
  uint64_t seed = 1;
  double rangeYd = 100, speedFps = 2600, muzzleFps = 2800, tempC = 15;
  double frameMm = 914.4;        // real mic spacing, width (Range Book sends whole mm: 914)
  double frameHMm = 914.4;       // height
  double jitterUs = 0.3;         // each mic's timing scatter (comparator, wind)
  double leanDeg = 1.5;          // the frame leans back this much after it was zeroed
  double benchMicM = 1.0;        // bench mic to the muzzle
  double loss = 0;
  int startSec = 86400 - 60;     // UTC second of day at the start (default: crosses midnight mid-run)
  bool verbose = false;
  bool restart = false;          // --ota-restart: the target restarted by itself: no Bluetooth
  bool ota = false;              // --ota: firmware updates instead of shots (ota_test.cpp)
  bool mics = false;             // odd mic layout (a big target, not square); the phone sends MICS from a photo
  bool down = false;             // the mics' signal jumps DOWN: comparators rest LOW, pulse HIGH; phone sends CRACK DOWN
  int stuck = 0;                 // --stuck-target / --stuck-bench: 40 s in, the target's radio goes deaf (1) / the bench's stops sending (2)
  double others = 0;             // --others N: other shooters' muzzle blasts at the target, N a second (a busy range)
  bool edges = false;            // --edges: the phone switches the target's test mode on: every hit lists every crossing
  double gpsLate = 0;            // --gps-late P: this share of the GPS's text lines is read after the NEXT pulse (the loop was busy)
  double ringMs = 0, ringGapUs = 400;   // --ring MS: after every bang the target's mics keep giving choppy edges this long (echoes)
  double busyMs = 0;             // --busy: make the target send a status this often (shots land during sends)
  int level = 0;                 // --level: the phone asks for live tilt through the first shots, then stops it (1) or vanishes (2)
  double distMin = 0;            // --dist: keep running this many minutes after the shots and check the GPS distance
  double gpsCommonM = 2.0;       // GPS error both boxes share (same satellites, same air), meters, wanders over ~2 min
  double gpsOwnM = 0.6;          // each box's own GPS error (multipath, its antenna), meters, wanders over ~30 s
} O;

static void usage() {
  printf("snapr_sim [options]\n"
         "  --shots N      shots to fire (default 12)\n"
         "  --seed N       random seed (default 1; same seed = same run)\n"
         "  --range YD     target distance (default 100)\n"
         "  --speed FPS    bullet speed at the target (default 2600)\n"
         "  --jitter US    timing scatter on each mic, microseconds (default 0.3)\n"
         "  --lean DEG     frame lean after zeroing (default 1.5)\n"
         "  --frame W H    mic spacing, inches (default 36 36)\n"
         "  --loss P       chance each radio packet is lost, 0-1 (default 0)\n"
         "  --no-shared-pin  the S3 refuses a 2nd capture channel on mic 3's pin\n"
         "  --no-tilt      no tilt sensor fitted\n"
         "  --level        live tilt (LEVEL ON) from 15 s to 40 s, shots included, then LEVEL OFF; --level-lost: no OFF\n"
         "  --mics         mics not on a rectangle (a ~6 ft target); the phone sends their positions (MICS)\n"
         "  --down         crack DOWN: comparators rest LOW and pulse HIGH; the phone sends CRACK DOWN first\n"
         "  --no-blip      the target's radio doesn't put a blip on the mics (mics 2 and 4 as it switches on, 1 and 3 as it switches off)\n"
         "  --stuck-target / --stuck-bench   40 s in, the target's radio goes deaf / the bench's stops sending: they must fix it themselves\n"
         "  --others N     a busy range: N other shooters' choppy muzzle blasts a second; counts how many of ours get through\n"
         "  --ring MS      echoes: after every bang the target's mics keep firing for MS ms (Dec 27: over 48, under 96)\n"
         "  --ring-gap US  ... about this far apart (default 400 us)\n"
         "  --busy MS      the target sends a status every MS ms during the shots, so some land as it sends\n"
         "  --ota          try firmware updates on both boxes instead of shooting (good, broken off, wrong file ...)\n"
         "  --ota-restart  the target restarted by itself: its Bluetooth must stay off\n"
         "  --dist MIN     run MIN more minutes after the shots (GPS averaging) and check the distance to the target\n"
         "  --edges        test mode: the phone sends EDGES ON, each hit must list every crossing of every mic (add --ring 3)\n"
         "  --gps-late P   this share of the GPS's seconds have their text read after the next pulse (1 s time slip, Dec 27)\n"
         "  --gps-err C O  GPS error shared by both boxes / each box's own, meters (default 2 0.6)\n"
         "  -v             print everything both boards print, every packet and every Bluetooth message\n");
}

// ---------------------------------------------------------------- truth for each shot
struct Shot {
  int n;                          // 1, 2, 3 ... (the bench numbers shots the same way)
  double x, y;                    // where it crosses the frame plane, meters (frame coordinates)
  int missing = -1;               // a mic that doesn't hear it (0-3), or -1
  bool expectHit = true;          // false: beyond the 8 ft limit
  const char *note = "";
  int64_t fireNs;
  double crossNs, benchNs;        // bullet crosses the frame; bench mic hears the shot
  double crackFirstNs = 1e30, blastFirstNs = 1e30;
};
static std::vector<Shot> shots;

static double soundSpeed(double tC) { return 331.3 * sqrt(1 + tC / 273.15); }

// NMEA sentence with its checksum
static std::string nmea(const std::string &body) {
  uint8_t cs = 0;
  for (char ch : body) cs ^= (uint8_t)ch;
  char t[8];
  snprintf(t, sizeof t, "*%02X\r\n", cs);
  return "$" + body + t;
}

// GPS position error, meters north and east, one value per UTC second: a slow wander (each second keeps most of the
// last one) scaled to sd meters
static std::vector<std::pair<double, double>> wander(int n, double sd, double tauS) {
  std::vector<std::pair<double, double>> v(n);
  double a = exp(-1 / tauS), k = sd * sqrt(1 - a * a), x = sim::gauss(sd), y = sim::gauss(sd);
  for (int i = 0; i < n; i++) { x = a * x + sim::gauss(k); y = a * y + sim::gauss(k); v[i] = {x, y}; }
  return v;
}
static std::vector<std::pair<double, double>> gpsCommon;   // shared by both boxes
static const double LAT0 = 45.5, LON0 = -122.75;           // the bench (somewhere in Oregon)
static const double BEARING = 33 * DEG;                    // the target from the bench: a bit east of north
static std::string nmeaLatLon(double n, double e) {        // meters north/east of the bench -> "ddmm.mmmm,N,dddmm.mmmm,W"
  const double p = LAT0 * DEG;   // meters per degree on the WGS84 ellipsoid (a textbook formula, as in gps.cpp)
  double lat = LAT0 + n / (111132.92 - 559.82 * cos(2 * p) + 1.175 * cos(4 * p));
  double lon = LON0 + e / (111412.84 * cos(p) - 93.5 * cos(3 * p));
  char t[64];
  double alat = fabs(lat), alon = fabs(lon);
  snprintf(t, sizeof t, "%02d%07.4f,%c,%03d%07.4f,%c", (int)alat, (alat - (int)alat) * 60, lat < 0 ? 'S' : 'N', (int)alon,
           (alon - (int)alon) * 60, lon < 0 ? 'W' : 'E');
  return t;
}

// the GPS: a pulse at the start of each UTC second (once it has a fix) and RMC + GGA text a bit later.
// (northM, eastM): where this box really is, from the bench
static void scheduleGps(sim::Board *b, int ppsPin, double fixAfterS, int64_t endNs, double northM, double eastM) {
  auto own = wander((int)(endNs / S) + 2, O.gpsOwnM, 30);
  const double utcAtZero = O.startSec + 0.3;   // the sim clock's zero is 0.3 s into a UTC second
  for (int k = 1; ; k++) {
    double secNs = (k - 0.3) * 1e9;            // UTC second boundary
    if (secNs > endNs) break;
    if (secNs < b->bootNs) continue;
    int sod = ((int)lround(utcAtZero - 0.3) + k) % 86400;
    bool fix = secNs > b->bootNs + fixAfterS * 1e9;
    char tm[16];
    snprintf(tm, sizeof tm, "%02d%02d%02d.000", sod / 3600, sod / 60 % 60, sod % 60);
    std::string text;
    if (fix) {
      double edge = secNs + sim::gauss(20);    // the L76K's pulse: ~20 ns scatter
      sim::at((int64_t)edge, b, [b, ppsPin, edge] { sim::pinEdge(b, ppsPin, HIGH, edge); });
      sim::at((int64_t)edge + 100 * MS, b, [b, ppsPin, edge] { sim::pinEdge(b, ppsPin, LOW, edge + 100e6); });
      double n = northM + gpsCommon[k].first + own[k].first, e = eastM + gpsCommon[k].second + own[k].second;
      std::string ll = nmeaLatLon(n, e);
      char alt[16];
      snprintf(alt, sizeof alt, "%.1f", 60.0 + (b->name == "target" ? 2.0 : 0.0) + 1.5 * gpsCommon[k].first + own[k].second);
      text = nmea(std::string("GNRMC,") + tm + ",A," + ll + ",0.00,0.00,091226,,,A") +
             nmea(std::string("GNGGA,") + tm + "," + ll + ",1,09,0.9," + alt + ",M,-20.0,M,,");
    } else {
      text = nmea(std::string("GNRMC,") + tm + ",V,,,,,,,091226,,,N") +
             nmea(std::string("GNGGA,") + tm + ",,,,,0,00,99.9,,,,,,");
    }
    // read late: after the next pulse has been counted (never two late ones in a row, so the next line still comes after it)
    static std::map<sim::Board *, bool> wasLate;
    const bool late = O.gpsLate > 0 && !wasLate[b] && sim::uniform(0, 1) < O.gpsLate;
    wasLate[b] = late;
    int64_t at = (int64_t)(secNs + (late ? sim::uniform(1010, 1150) : sim::uniform(250, 450)) * MS);
    sim::at(at, b, [b, text] { b->gps->simFeed(text); });
  }
}

// a comparator pulse on a pin: LOW at t, back HIGH after widthUs
static void pulse(sim::Board *b, int pin, double tNs, double widthUs) {
  const int on = O.down ? HIGH : LOW, off = O.down ? LOW : HIGH;   // crack DOWN: the comparator rests LOW, pulses HIGH
  sim::at((int64_t)tNs, b, [b, pin, tNs, on] { sim::pinEdge(b, pin, on, tNs); });
  double up = tNs + widthUs * 1000;
  sim::at((int64_t)up, b, [b, pin, up, off] { sim::pinEdge(b, pin, off, up); });
}

// --ring: echoes. On Dec 27 the mics were still firing when the target listened again 48 ms after a bang (not at 96 ms).
static void ring(sim::Board *b, int pin, double tNs) {
  if (O.ringMs <= 0) return;
  double t = tNs + 250e3, end = tNs + O.ringMs * 1e6;
  for (;;) {
    t += -log(sim::uniform(1e-9, 1)) * O.ringGapUs * 1000;
    if (t > end) break;
    double w = sim::uniform(25, 150);
    pulse(b, pin, t, w);
    t += w * 1000 + 5000;
  }
}

// where the mics really are, meters: the frame rectangle, or with --mics an odd quad on a ~6 ft target
static const double ODD_MM[4][2] = {{-890, 905}, {915, 880}, {-905, -920}, {870, -895}};
static void micLayout(double m[4][2]) {
  const double W = O.frameMm / 1000, H = O.frameHMm / 1000;
  const double r[4][2] = {{-W / 2, H / 2}, {W / 2, H / 2}, {-W / 2, -H / 2}, {W / 2, -H / 2}};
  for (int i = 0; i < 4; i++)
    for (int k = 0; k < 2; k++) m[i][k] = O.mics ? ODD_MM[i][k] / 1000 : r[i][k];
}

static void scheduleShot(Shot &s, sim::Board *T, sim::Board *B) {
  const double c = soundSpeed(O.tempC), V = O.speedFps * FT, R = O.rangeYd * YD;
  const double tof = R / ((O.muzzleFps + O.speedFps) / 2 * FT);
  double mic[4][2];
  micLayout(mic);
  s.crossNs = s.fireNs + tof * 1e9;
  s.benchNs = s.fireNs + O.benchMicM / c * 1e9;
  const double cmpNs = 3000;   // the LM339's delay, the same on both boxes (it cancels out of the time of flight)
  // bench mic: the muzzle blast (a long pulse), then an echo off the range roof inside the lockout
  pulse(B, bnch::PIN_MIC, s.benchNs + cmpNs, sim::uniform(1200, 2500));
  pulse(B, bnch::PIN_MIC, s.benchNs + 45 * MS, 80);
  // target: the crack. Frame coordinates (x right, y up, z toward the shooter). The frame leans back by
  // `lean`, so in its own coordinates a level bullet climbs: d = (0, sin lean, -cos lean).
  const double ln = sim::leanDeg * DEG;
  const double d[3] = {0, sin(ln), -cos(ln)};
  const double k = sqrt(1 / (c * c) - 1 / (V * V));
  for (int i = 0; i < 4; i++) {
    if (i == s.missing) continue;
    double r[3] = {mic[i][0] - s.x, mic[i][1] - s.y, 0};
    double along = r[0] * d[0] + r[1] * d[1] + r[2] * d[2];            // mic's distance downrange of the crossing
    double px = r[0] - along * d[0], py = r[1] - along * d[1], pz = r[2] - along * d[2];
    double rho = sqrt(px * px + py * py + pz * pz);                      // mic's distance from the path
    double t = s.crossNs + (along / V + rho * k) * 1e9 + cmpNs + sim::gauss(O.jitterUs * 1000);   // +3 us comparator
    s.crackFirstNs = fmin(s.crackFirstNs, t);
    pulse(T, tgt::PIN_MIC[i], t, sim::uniform(80, 200));
    ring(T, tgt::PIN_MIC[i], t);
  }
  // target: the muzzle blast, straight from the shooter (on the frame's axis, R away)
  for (int i = 0; i < 4; i++) {
    double dist = sqrt(mic[i][0] * mic[i][0] + mic[i][1] * mic[i][1] + R * R);
    double t = s.fireNs + dist / c * 1e9 + sim::gauss(2000);
    s.blastFirstNs = fmin(s.blastFirstNs, t);
    pulse(T, tgt::PIN_MIC[i], t, O.others > 0 ? sim::uniform(25, 150) : sim::uniform(1200, 3000));   // choppy, as measured Dec 27
  }
}

// another shooter's muzzle blast (Dec 27 recordings): a flat wave from up to 20 deg to the side, often choppy, so each mic
// can time a different ripple; short pulses; half the time a second bang from it some 50 ms later
static void otherBlast(double atNs, sim::Board *T) {
  const double c = soundSpeed(O.tempC);
  double mic[4][2];
  micLayout(mic);
  double a = sim::uniform(-20, 20) * DEG, e = sim::uniform(-3, 3) * DEG, rough = sim::uniform(0, 1) < 0.6 ? 120e3 : 4e3;
  for (int k = 0; k < 2; k++) {
    for (int i = 0; i < 4; i++) {
      double at = atNs + (mic[i][0] * sin(a) + mic[i][1] * sin(e)) / c * 1e9 + 1e6 + sim::gauss(rough);
      pulse(T, tgt::PIN_MIC[i], at, sim::uniform(25, 150));
      ring(T, tgt::PIN_MIC[i], at);
    }
    if (sim::uniform(0, 1) < 0.5) break;
    atNs += sim::uniform(20, 90) * MS;
    rough = 150e3;
  }
}

// ---------------------------------------------------------------- reading the phone's messages
static bool num(const std::string &j, const char *key, double &out) {
  std::string k = std::string("\"") + key + "\":";
  size_t p = j.find(k);
  if (p == std::string::npos) return false;
  out = strtod(j.c_str() + p + k.size(), nullptr);
  return true;
}

extern int64_t stuckFixedNs;
int otaTest(sim::Board &T, sim::Board &B, bool restart);   // ota_test.cpp

int main(int argc, char **argv) {
  for (int i = 1; i < argc; i++) {
    std::string a = argv[i];
    auto next = [&] { return i + 1 < argc ? atof(argv[++i]) : 0.0; };
    if (a == "--shots") O.shots = (int)next();
    else if (a == "--seed") O.seed = (uint64_t)next();
    else if (a == "--range") O.rangeYd = next();
    else if (a == "--speed") O.speedFps = next();
    else if (a == "--jitter") O.jitterUs = next();
    else if (a == "--lean") O.leanDeg = next();
    else if (a == "--loss") O.loss = next();
    else if (a == "--frame") { O.frameMm = next() * 25.4; O.frameHMm = next() * 25.4; }
    else if (a == "--no-shared-pin") sim::noSharedPin = true;
    else if (a == "--no-tilt") sim::tiltFitted = false;
    else if (a == "--down") O.down = true;
    else if (a == "--ota") O.ota = true;
    else if (a == "--ota-restart") O.ota = O.restart = true;
    else if (a == "--mics") O.mics = true;
    else if (a == "--no-blip") sim::radioBlip = sim::radioOnBlip = false;
    else if (a == "--stuck-target") O.stuck = 1;
    else if (a == "--stuck-bench") O.stuck = 2;
    else if (a == "--others") O.others = next();
    else if (a == "--busy") O.busyMs = next();
    else if (a == "--ring") O.ringMs = next();
    else if (a == "--gps-late") O.gpsLate = next();
    else if (a == "--edges") O.edges = true;
    else if (a == "--ring-gap") O.ringGapUs = next();
    else if (a == "--level") O.level = 1;
    else if (a == "--level-lost") O.level = 2;
    else if (a == "--dist") O.distMin = next();
    else if (a == "--gps-err") { O.gpsCommonM = next(); O.gpsOwnM = next(); }
    else if (a == "-v") O.verbose = true;
    else { usage(); return a == "--help" || a == "-h" ? 0 : 2; }
  }
  sim::rng.seed(O.seed);
  sim::verbose = O.verbose;
  sim::radioLoss = O.loss;
  setvbuf(stdout, nullptr, _IOLBF, 0);

  static sim::Board T, B;
  T.name = "target"; T.bootNs = 0; T.setup = tgt::setup; T.loop = tgt::loop; T.usb = &tgt::Serial; T.gps = &tgt::Serial1;
  B.name = "bench"; B.bootNs = 1300 * MS; B.setup = bnch::setup; B.loop = bnch::loop; B.usb = &bnch::Serial; B.gps = &bnch::Serial1;
  if (O.down) {                                                            // comparators rest LOW from power on
    for (int i = 0; i < 4; i++) T.pinLevel[tgt::PIN_MIC[i]] = LOW;
    B.pinLevel[bnch::PIN_MIC] = LOW;
  }
  sim::addBoard(&T);
  sim::addBoard(&B);
  if (O.ota) _Exit(otaTest(T, B, O.restart));

  // the shots: a group near the middle, plus some awkward ones
  int64_t t = 20 * S;
  for (int i = 0; i < O.shots; i++) {
    Shot s;
    s.n = i + 1;
    s.x = (1 + sim::gauss(1.5)) * IN;
    s.y = (-0.5 + sim::gauss(1.5)) * IN;
    if (i == 3) { s.missing = 1; s.note = "mic 2 didn't hear it"; }
    if (i == 6) { s.x = 30 * IN; s.y = -20 * IN; s.note = "wide miss"; }
    if (i == 8) { s.x = 110 * IN; s.y = 5 * IN; s.expectHit = false; s.note = "beyond the 8 ft limit"; }
    if (i == 10) { s.x = 16.5 * IN; s.y = 16.5 * IN; s.note = "right by mic 2"; }
    s.fireNs = t;
    shots.push_back(s);
    t += (int64_t)(sim::uniform(4.5, 7) * S);
  }
  const int64_t endNs = t + 12 * S + (int64_t)(O.distMin * 60) * S;

  gpsCommon = wander((int)(endNs / S) + 2, O.gpsCommonM, 120);
  const double distM = O.rangeYd * YD;
  scheduleGps(&T, tgt::PIN_GPS_PPS, 6, endNs, distM * cos(BEARING), distM * sin(BEARING));
  scheduleGps(&B, bnch::PIN_GPS_PPS, 9, endNs, 0, 0);

  // the phone (Range Book)
  sim::at(3 * S, &B, [] { sim::phoneConnect(true); });
  sim::at(4 * S, &B, [] {
    char c[120];
    snprintf(c, sizeof c, "SET w=%.0f h=%.0f temp=%.0f speed=%.0f descent=0 limit=8", O.frameMm, O.frameHMm, O.tempC, O.speedFps);
    sim::phoneWrite(CMD, c);
  });
  if (O.down) sim::at(9 * S, &B, [] { sim::phoneWrite(CMD, "CRACK DOWN"); });
  if (O.mics) sim::at(10 * S, &B, [] {   // positions from the photo, whole mm, as Range Book sends them
    char c[160];
    snprintf(c, sizeof c, "MICS %.0f %.0f %.0f %.0f %.0f %.0f %.0f %.0f", ODD_MM[0][0], ODD_MM[0][1], ODD_MM[1][0],
             ODD_MM[1][1], ODD_MM[2][0], ODD_MM[2][1], ODD_MM[3][0], ODD_MM[3][1]);
    sim::phoneWrite(CMD, c);
  });
  sim::at(7 * S, &B, [] { sim::phoneWrite(CMD, "ZERO"); });                // frame is plumb now
  if (O.edges) sim::at(16 * S, &B, [] { sim::phoneWrite(CMD, "EDGES ON"); });
  if (!O.down && !O.mics) sim::at(14 * S, &B, [] { sim::phoneWrite(CMD, "TIPPED"); });
  sim::at(12 * S, &T, [] { sim::leanDeg = O.leanDeg; });                    // then it settles back a little
  for (auto &s : shots) sim::at(s.fireNs - 10 * MS, &T, [&s] { scheduleShot(s, &T, &B); });
  sim::blipPins[0] = tgt::PIN_MIC[0]; sim::blipPins[1] = tgt::PIN_MIC[2];
  sim::onBlipPins[0] = tgt::PIN_MIC[3]; sim::onBlipPins[1] = tgt::PIN_MIC[1]; sim::blipLow = !O.down;
  if (O.stuck) {
    sim::at(40 * S, &T, [] { if (O.stuck == 1) T.radio->rxStuck = true; else B.radio->txStuck = true; });
    sim::at(41 * S, &B, [] { sim::phoneWrite(CMD, "SET limit=8"); });
  }
  if (O.others > 0) {
    for (double b = 18e9; b < t; b += -log(sim::uniform(1e-9, 1)) / O.others * 1e9) sim::at((int64_t)b, &T, [b] { otherBlast(b, &T); });
    for (int64_t b = 30 * S; b < t; b += 20 * S) sim::at(b, &B, [] { sim::phoneWrite(CMD, "SET limit=8"); });
  }
  if (O.busyMs > 0) for (int64_t b = 19 * S; b < t; b += (int64_t)(O.busyMs * MS))
    sim::at(b, &T, [] { tgt::Serial.simFeed("status\n"); });
  if (O.level) {
    for (int k = 15; k < 40; k += 4) sim::at(k * S, &B, [] { sim::phoneWrite(CMD, "LEVEL ON"); });   // last one at 39 s
    if (O.level == 1) sim::at(40 * S, &B, [] { sim::phoneWrite(CMD, "LEVEL OFF"); });
  }
  const int64_t syncAt = t + 7 * S;
  sim::at(t + 6 * S, &B, [] { sim::phoneWrite(CMD, "STATUS"); });
  sim::at(syncAt, &B, [] { sim::phoneWrite(CMD, "SYNC 0"); });

  printf("SNAPR shot simulator: %d shots at %.0f yd, %.0f fps at the target, mic scatter %.2f us, lean %.1f deg, "
         "radio loss %.0f%%, seed %llu\n", O.shots, O.rangeYd, O.speedFps, O.jitterUs, O.leanDeg, O.loss * 100,
         (unsigned long long)O.seed);
  sim::run(endNs);

  // ---------------------------------------------------------------- check what the phone got
  int fails = 0;
  auto fail = [&](const char *fmt, auto... a) { printf("FAIL: "); printf(fmt, a...); printf("\n"); fails++; };

  struct Got { double n, x, y, tof = -1, s = -1, m; std::string json; };
  std::vector<Got> hits;
  int resent = 0;
  std::map<int, int> seenN;
  bool cfgOk = false;
  std::string lastStatus;
  int benchShots = 0;
  for (auto &nt : sim::phoneNotes) {
    if (nt.uuid == SHOT) benchShots++;
    if (nt.uuid == STATUS) {
      if (nt.value.find("\"cfg\":\"ok\"") != std::string::npos) cfgOk = true;
      if (nt.value.find("\"t\":{") != std::string::npos) lastStatus = nt.value;
    }
    if (nt.uuid != HIT) continue;
    if (nt.value.find("\"blast\"") != std::string::npos) { fail("the bench sent a blast message: %s", nt.value.c_str()); continue; }
    Got g;
    g.json = nt.value;
    num(nt.value, "n", g.n);
    if (nt.ns >= syncAt) { resent++; continue; }
    if (seenN[(int)g.n]++) { fail("hit %d sent to the phone twice (resend not caught)", (int)g.n); continue; }
    num(nt.value, "x", g.x); num(nt.value, "y", g.y); num(nt.value, "tof", g.tof); num(nt.value, "s", g.s);
    num(nt.value, "m", g.m);
    hits.push_back(g);
  }

  if (O.others > 0) {      // a busy range: how many of our shots got through, right and how fast
    int want = 0, got = 0, all = 0, asked = 0, answered = 0;
    std::vector<double> late;
    for (auto &nt : sim::phoneNotes) {
      if (nt.uuid == HIT && nt.ns < syncAt) all++;
      if (nt.uuid == STATUS && nt.ns > 30 * S && nt.value.find("\"cfg\":\"ok\"") != std::string::npos) answered++;
    }
    for (int64_t b = 30 * S; b < t; b += 20 * S) asked++;
    for (auto &s : shots) {
      if (!s.expectHit || s.missing >= 0) continue;
      want++;
      for (auto &nt : sim::phoneNotes) {
        if (nt.uuid != HIT || nt.ns < s.crossNs || nt.ns > s.crossNs + 6e9 || nt.ns >= syncAt) continue;
        double x = 1e9, y = 1e9;
        num(nt.value, "x", x); num(nt.value, "y", y);
        if (hypot(x / 1000 - s.x, y / 1000 - s.y) / IN > 0.3) continue;
        got++; late.push_back((nt.ns - s.crossNs) / 1e6);
        break;
      }
    }
    std::sort(late.begin(), late.end());
    auto q = [&](double p) { return late.empty() ? 0.0 : late[std::min(late.size() - 1, (size_t)(p * late.size()))]; };
    printf("busy range, %.1f blasts/s: %d of %d of our shots right on the phone (%.0f%%), half within %.0f ms, 9 in 10 within %.0f ms | %d hits in all | settings answered %d of %d\n",
           O.others, got, want, 100.0 * got / want, q(.5), q(.9), all, answered, asked);
    fflush(stdout);
    _Exit(0);
  }

  {
    int tf = 0, bf = 0;
    for (auto &l : T.log) tf += l.second.find("restarted our radio") != std::string::npos;
    for (auto &l : B.log) bf += l.second.find("restarted our radio") != std::string::npos;
    printf("radio restarts: target %d, bench %d%s\n", tf, bf, O.stuck ? "" : " (none needed)");
    if (O.stuck) {
      if (!stuckFixedNs) fail("the stuck radio was never restarted");
      else printf("stuck at 40 s, working again after %.1f s\n", stuckFixedNs / 1e9 - 40);
      bool ans = false;
      for (auto &nt : sim::phoneNotes) ans |= nt.uuid == STATUS && nt.ns > 41 * S && nt.value.find("\"cfg\":\"ok\"") != std::string::npos;
      if (!ans) fail("the settings sent while it was stuck were never answered");
    } else if (O.loss == 0 && tf + bf) fail("a radio was restarted for nothing");
  }

  if (O.edges) {   // test mode: every hit lists each mic's crossings, and a mic's first one is its "dt"
    int with = 0, total = 0, most = 0;
    for (auto &h : hits) {
      size_t e = h.json.find("\"e\":[["), d = h.json.find("\"dt\":[");
      if (e == std::string::npos) { fail("hit %d has no list of crossings: %s", (int)h.n, h.json.c_str()); continue; }
      with++;
      const char *q = h.json.c_str() + e + 5, *dq = h.json.c_str() + d + 6;
      for (int m = 0; m < 4 && *q == '['; m++) {
        q++;
        double dt = strncmp(dq, "null", 4) ? atof(dq) : -1;
        while (*dq && *dq != ',' && *dq != ']') dq++;
        if (*dq == ',') dq++;
        int n = 0;
        while (*q && *q != ']') {
          double start = atof(q);
          if (n == 0 && dt >= 0 && fabs(start - dt) > 1) fail("hit %d mic %d: first crossing %.0f us but dt %.1f", (int)h.n, m + 1, start, dt);
          while (*q && *q != ',' && *q != ']') q++;
          if (*q == ',') q++;
          while (*q && *q != ',' && *q != ']') q++;   // how long it lasted
          if (*q == ',') q++;
          n++;
        }
        if ((dt >= 0) != (n > 0)) fail("hit %d mic %d: %d crossings but dt %s", (int)h.n, m + 1, n, dt >= 0 ? "set" : "null");
        total += n; most = n > most ? n : most;
        if (*q == ']') q++;
        if (*q == ',') q++;
      }
      if (h.json.size() > 500) fail("hit %d: %d characters, too long for one Bluetooth value", (int)h.n, (int)h.json.size());
    }
    if (lastStatus.find("\"ev\":1") == std::string::npos) fail("the status doesn't say the test mode is on");
    printf("test mode: %d of %d hits list their crossings, %.1f a hit, at most %d on one mic\n", with, (int)hits.size(),
           with ? (double)total / with : 0.0, most);
  }
  printf("\n shot | truth x, y (in)  | SNAPR x, y (in)   | error (in) | time of flight: truth / SNAPR (us) | note\n");
  printf("------+-------------------+-------------------+------------+------------------------------------+------\n");
  const double posTol = 0.05 + 0.6 * O.jitterUs, tofTol = 3 + 3 * O.jitterUs;
  double worst = 0, worstTof = 0;
  for (auto &s : shots) {
    const Got *g = nullptr;
    for (auto &h : hits) if ((int)h.s == s.n) g = &h;
    double tofTrue = (s.crossNs - s.benchNs) / 1000;
    if (!g) {
      printf(" %4d | %+7.2f, %+7.2f  | %-17s |            |                                    | %s\n", s.n, s.x / IN,
             s.y / IN, "none", s.note);
      if (s.expectHit) fail("shot %d: no hit reached the phone", s.n);
      continue;
    }
    double e = hypot(g->x / 1000 - s.x, g->y / 1000 - s.y) / IN;
    printf(" %4d | %+7.2f, %+7.2f  | %+7.2f, %+7.2f  | %10.3f | %15.1f / %-16s | %s\n", s.n, s.x / IN, s.y / IN,
           g->x / 25.4, g->y / 25.4, e, tofTrue, g->tof >= 0 ? std::to_string((long)g->tof).c_str() : "none", s.note);
    if (!s.expectHit) { fail("shot %d: should have been ignored (%s)", s.n, s.note); continue; }
    double tol = s.missing >= 0 ? 2 * posTol : posTol;
    if (e > tol) fail("shot %d: %.3f in off (allowed %.3f)", s.n, e, tol);
    worst = fmax(worst, e);
    if (g->tof < 0) fail("shot %d: no time of flight", s.n);
    else {
      worstTof = fmax(worstTof, fabs(g->tof - tofTrue));
      double tt = tofTol * (1 + hypot(s.x, s.y) / FT);   // a shot far from the center times less well
      if (fabs(g->tof - tofTrue) > tt) fail("shot %d: time of flight %.1f us off", s.n, g->tof - tofTrue);
    }
    if (s.missing >= 0 && (int)g->m == 15) fail("shot %d: says all 4 mics heard it", s.n);
  }
  int expected = 0;
  for (auto &s : shots) expected += s.expectHit;
  printf("\nhits on the phone: %zu of %d expected | worst error %.3f in | worst time-of-flight error %.1f us\n",
         hits.size(), expected, worst, worstTof);
  int blastsIgnored = 0;
  for (auto &l : T.log) blastsIgnored += l.second.find("ignored: long pulses") != std::string::npos;
  printf("bench heard %d shots | muzzle blasts the target ignored: %d\n", benchShots, blastsIgnored);
  if ((int)hits.size() != expected) fail("%zu hits reached the phone, expected %d (a blast or echo taken for a hit?)", hits.size(), expected);
  if (benchShots != (int)shots.size()) fail("bench heard %d shots, fired %zu", benchShots, shots.size());
  if (!cfgOk) fail("the target never confirmed the settings from the phone");
  if (lastStatus.empty()) fail("no target status reached the phone");
  else {
    double w = 0, h = 0, spd = 0, dead = -1;
    std::string ts = lastStatus.substr(lastStatus.find("\"t\":{"));
    num(ts, "w", w); num(ts, "h", h); num(ts, "spd", spd); num(ts, "dead", dead);
    if (lround(w) != lround(O.frameMm) || lround(h) != lround(O.frameHMm) || lround(spd) != lround(O.speedFps))
      fail("target settings not as sent: w %.0f h %.0f speed %.0f", w, h, spd);
    double mics = -1;
    num(ts, "mics", mics);
    if (lround(mics) != (O.mics ? 1 : 0)) fail("target status says mics %.0f, expected %d", mics, O.mics ? 1 : 0);
    printf("target status on the phone: %s\n", ts.c_str());
  }
  if (O.level) {   // live tilt: often enough, right, and quiet again afterwards
    int n = 0, wrong = 0;
    int64_t first = 0, last = 0, gap = 0, statusAfter = 0, talk = 0;
    for (auto &nt : sim::phoneNotes) {
      size_t k = nt.uuid == STATUS ? nt.value.find("{\"tl\":[") : std::string::npos;
      if (k == std::string::npos) continue;
      if (fabs(atof(nt.value.c_str() + k + 7) - O.leanDeg) > 0.02) wrong++;
      if (!first) first = nt.ns; else if (nt.ns - last > gap) gap = nt.ns - last;
      last = nt.ns;
      n++;
    }
    for (auto &l : T.log) if (l.second.find("live tilt off") != std::string::npos) talk = l.first;
    for (auto &l : B.log) if (!statusAfter && talk && l.first > talk && l.second.find("target status:") != std::string::npos) statusAfter = l.first;
    const double secs = (40 * S - first) / 1e9, mustStop = O.level == 1 ? 43 : 63;
    printf("live tilt: %d readings, first %.2f s after asking, %.1f a second, longest gap %.2f s; target quiet at %.1f s, normal report %.1f s later\n",
           n, (first - 15 * S) / 1e9, n / secs, gap / 1e9, talk / 1e9, (statusAfter - talk) / 1e9);
    if (n / secs < (O.loss > 0 ? 1.5 : 2.2)) fail("live tilt: only %.1f readings a second", n / secs);
    if (first - 15 * S > 3 * S) fail("live tilt: took %.1f s to start", (first - 15 * S) / 1e9);
    if (wrong) fail("live tilt: %d wrong readings", wrong);
    if (!talk || talk > mustStop * S) fail("live tilt: the target was still talking at %.0f s", mustStop);
    if (!statusAfter || statusAfter - talk > 3 * S) { if (O.loss == 0) fail("live tilt: no normal report after it stopped"); }
  }
  if (O.distMin > 0) {   // the GPS distance in the last status the phone got
    std::string gd = lastStatus.find("\"gd\":{") != std::string::npos ? lastStatus.substr(lastStatus.find("\"gd\":{")) : "";
    double n = 0, m = -1, pm = 0, dz = 0;
    num(gd, "n", n); num(gd, "m", m); num(gd, "pm", pm); num(gd, "dz", dz);
    double err = m - O.rangeYd * YD;
    printf("GPS distance: %.1f m (%.1f yd) +/- %.1f m from %.0f minutes; truth %.1f m: off by %+.2f m (%+.2f yd); height %+.1f m (truth +2.0)\n",
           m, m / YD, pm, n, O.rangeYd * YD, err, err / YD, dz);
    if (n < 2) fail("GPS distance: only %.0f minutes compared", n);
    else if (fabs(err) > fmax(pm, 1.0)) fail("GPS distance off by %.2f m, more than its +/- %.1f m", err, pm);
  }
  if (resent != (int)hits.size()) fail("SYNC 0 resent %d hits, expected %zu", resent, hits.size());
  if (!tgt::settings.tiltZeroed && sim::tiltFitted) fail("ZERO didn't reach the target");
  if (!O.down && !O.mics && !tgt::tippedCalls) fail("TIPPED didn't reach the target");

  // anything either board printed that looks like trouble
  for (sim::Board *b : {&T, &B})
    for (auto &l : b->log)
      if (l.second.find("FAILED") != std::string::npos || l.second.find("failed") != std::string::npos ||
          l.second.find("no ack") != std::string::npos || l.second.find("didn't answer") != std::string::npos)
        printf("note: %s at %.1f s printed: %s\n", b->name.c_str(), l.first / 1e9, l.second.c_str());

  printf("\n%s (%d problem%s)\n", fails ? "FAILED" : "ALL GOOD", fails, fails == 1 ? "" : "s");
  fflush(stdout);
  _Exit(fails ? 1 : 0);   // the boards' threads never end; leave without waiting for them
}
