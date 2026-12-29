// SNAPR simulator: firmware updates over Bluetooth, on the real ota.cpp of both programs (snapr_sim --ota).
#include "sim.h"

static const char *OTA = "bac90007-31a3-4253-8e7f-46e05b0e1f96";
static const char *CMD = "bac90004-31a3-4253-8e7f-46e05b0e1f96";
static const char *STATUS = "bac90003-31a3-4253-8e7f-46e05b0e1f96";
static const int64_t S = 1000000000LL, MS = 1000000LL;
static int fails = 0;

static void check(bool ok, const char *what) {
  printf("%s  %s\n", ok ? "ok  " : "FAIL", what);
  if (!ok) fails++;
}
static void wait(double s) { sim::run(sim::nowNs + (int64_t)(s * S)); }

// a made-up program file: an ESP32 header with the chip's number, filler, and the box's mark part way in
static std::string image(int chip, const std::string &mark, size_t size) {
  std::string f(size, 0);
  for (size_t i = 0; i < size; i++) f[i] = (char)(sim::rng() & 0xFF);
  f[0] = (char)0xE9;
  f[12] = (char)chip;
  f[13] = 0;
  f.replace(size / 2, 6, "SNAPR-");                // a false start just before the real one
  f.replace(size / 2 + 6, mark.size(), mark);
  return f;
}
static std::string value(sim::Board &b) { auto it = b.chars.find(OTA); return it == b.chars.end() ? "" : it->second->value; }
static bool says(sim::Board &b, const char *state) { return value(b).find(std::string("{\"ota\":\"") + state + "\"") == 0; }

// what Range Book does: B, the pieces (from `off`, stopping after `upTo` bytes), every piece a few ms apart
static void begin(sim::Board &b, const std::string &f, const std::string &md5) {
  sim::phoneWrite(&b, OTA, "B" + std::to_string(f.size()) + " " + md5);
}
static void pieces(sim::Board &b, const std::string &f, size_t upTo, int dropEvery = 0) {
  size_t off = 0;
  int k = 0;
  while (off < upTo) {
    size_t n = std::min<size_t>(176, f.size() - off);
    std::string p = "D";
    for (int i = 0; i < 4; i++) p += (char)(off >> (8 * i));
    if (!(dropEvery && ++k % dropEvery == 0)) sim::phoneWrite(&b, OTA, p + f.substr(off, n));   // else: lost on the way
    wait(0.004);
    if (says(b, "error") || value(b).empty()) return;
    off += n;
    size_t at = strtoul(value(b).c_str() + value(b).find("\"got\":") + 6, nullptr, 10);
    if (at != off) off = at;                       // a piece went missing: go back
  }
}
static void bang(sim::Board &b, std::initializer_list<int> pins) {
  for (int p : pins) { sim::pinEdge(&b, p, LOW, sim::nowNs); sim::pinEdge(&b, p, HIGH, sim::nowNs + 100000); }
}
static bool logged(sim::Board &b, const char *text, int64_t since = 0) {
  for (auto &l : b.log) if (l.first >= since && l.second.find(text) != std::string::npos) return true;
  return false;
}
static std::string lastStatus() {
  for (size_t i = sim::phoneNotes.size(); i-- > 0;)
    if (sim::phoneNotes[i].uuid == STATUS && sim::phoneNotes[i].value.find("\"t\":{") != std::string::npos) return sim::phoneNotes[i].value;
  return "";
}

static void tryBox(sim::Board &b, const char *mine, const char *other, std::initializer_list<int> micPins, const char *heard) {
  printf("\n%s box\n", b.name.c_str());
  const std::string good = image(9, mine, 200000), wrong = image(9, other, 200000), blipr = image(5, "BLIPR", 200000);
  check(says(b, "idle") && value(b).find("\"box\":\"" + b.name + "\"") != std::string::npos, "says which box it is and its version");
  printf("      %s\n", value(b).c_str());

  begin(b, wrong, sim::fakeMd5(wrong)); pieces(b, wrong, wrong.size());
  sim::phoneWrite(&b, OTA, "E"); wait(0.5);
  check(says(b, "error") && !b.bootNew, "the other box's file is refused");
  begin(b, blipr, sim::fakeMd5(blipr)); pieces(b, blipr, blipr.size());
  check(says(b, "error") && !b.bootNew && !b.slotSize, "BLIPR's file is refused at the first piece");
  begin(b, good, sim::fakeMd5(wrong)); pieces(b, good, good.size());
  sim::phoneWrite(&b, OTA, "E"); wait(0.5);
  check(says(b, "error") && !b.bootNew, "a damaged file is refused (checksum)");
  begin(b, good, sim::fakeMd5(good)); pieces(b, good, 100000);
  sim::phoneWrite(&b, OTA, "E"); wait(0.5);
  check(says(b, "error") && !b.bootNew, "half a file is refused");
  begin(b, std::string(1400000, 'x'), std::string(32, '0'));
  check(says(b, "error"), "a file too big for the slot is refused");

  begin(b, good, sim::fakeMd5(good)); pieces(b, good, 100000);
  sim::phoneConnect(&b, false); wait(1);
  check(!b.slotSize && !b.bootNew && !b.restarted, "phone leaves half way: dropped, the old program runs on");
  sim::phoneConnect(&b, true); wait(1);
  begin(b, good, sim::fakeMd5(good)); pieces(b, good, 100000); wait(22);
  check(says(b, "idle") && !b.slotSize && !b.restarted, "phone goes silent for 20 s: dropped");

  int64_t t0 = sim::nowNs;
  bang(b, micPins); wait(0.5);
  check(logged(b, heard, t0), "still hears shots after all that");

  begin(b, good, sim::fakeMd5(good)); pieces(b, good, 50000);
  t0 = sim::nowNs;
  bang(b, micPins); wait(0.5);
  check(!logged(b, heard, t0), "ignores its mics during an update");
  begin(b, good, sim::fakeMd5(good)); pieces(b, good, good.size(), 37);
  check(b.slot == good, "every 37th piece lost: sent again, the file arrives whole");
  sim::phoneWrite(&b, OTA, "E"); wait(0.5);
  check(says(b, "done") && b.bootNew && !b.restarted, "says done");
  wait(3);
  check(b.restarted, "and restarts into the new program");
}

// the tilt straight to a phone at the target
static const char *TILT = "bac90008-31a3-4253-8e7f-46e05b0e1f96";
static int tilts(int64_t since, double lean) {           // readings since then; -1 if one is wrong
  int n = 0;
  for (auto &x : sim::phoneNotes) {
    if (x.ns < since || x.uuid != TILT || x.value.find("{\"tl\":[") != 0) continue;
    if (fabs(atof(x.value.c_str() + 7) - lean) > 0.02) return -1;
    n++;
  }
  return n;
}
static bool tiltSaid(const char *text, int64_t since) {
  for (auto &x : sim::phoneNotes) if (x.ns >= since && x.uuid == TILT && x.value == text) return true;
  return false;
}
static void tryTilt(sim::Board &T) {
  printf("\ntilt over the target's own Bluetooth\n");
  sim::leanDeg = 2.5;
  int64_t t0 = sim::nowNs;
  wait(3);
  check(tilts(t0, 2.5) == 0, "quiet until asked");
  sim::phoneWrite(&T, TILT, "TIPPED"); wait(1.5);
  sim::phoneWrite(&T, TILT, "ZERO"); wait(1.5);
  check(tiltSaid("{\"zero\":1}", t0), "ZERO");
  sim::leanDeg = 5.7;
  t0 = sim::nowNs;
  sim::phoneWrite(&T, TILT, "ON"); wait(10);
  int n = tilts(t0, 3.2);
  printf("      %d readings in 10 s\n", n);
  check(n >= 45 && n <= 52, "ON: 5 a second, measured from the zero");
  bang(T, {6, 45, 3, 4}); wait(1);
  check(logged(T, "event: mics 1234", t0), "still hears shots meanwhile");
  sim::phoneWrite(&T, TILT, "TIPPED"); wait(1.5);
  check(tiltSaid("{\"tipped\":1}", t0), "TIPPED");
  sim::phoneWrite(&T, TILT, "OFF"); wait(0.5);
  t0 = sim::nowNs; wait(5);
  check(tilts(t0, 3.2) == 0, "OFF: quiet");
  sim::phoneWrite(&T, TILT, "ON"); wait(130);
  check(T.bleOn, "Bluetooth stays on while the phone is there");
  sim::phoneConnect(&T, false); wait(0.5);
  t0 = sim::nowNs; wait(5);
  check(tilts(t0, 3.2) == 0, "phone leaves: quiet");
  sim::phoneConnect(&T, true); t0 = sim::nowNs; wait(5);
  check(tilts(t0, 3.2) == 0, "back again: quiet until asked");
  sim::leanDeg = 0;
}

static bool statusHas(const char *text) { return lastStatus().find(text) != std::string::npos; }
static bool told(const char *text, int64_t since) {
  for (auto &n : sim::phoneNotes) if (n.ns >= since && n.uuid == STATUS && n.value == text) return true;
  return false;
}

// the pair number: the target first, then the bench box; both names show it
static void tryPair(sim::Board &T, sim::Board &B) {
  const char *OK = "{\"cfg\":\"ok\"}", *NO = "{\"cfg\":\"no answer\"}";
  printf("\npair numbers\n");
  check(B.bleName == "RB SNAPR 1" && T.bleName == "SNAPR target 1", "names show pair 1");
  int64_t t0 = sim::nowNs;
  sim::phoneWrite(&B, CMD, "PAIR 7"); wait(6);
  check(told(OK, t0) && statusHas("\"pair\":7") && logged(T, "pair number is now 7", t0), "PAIR 7: both boxes changed and talk again");
  sim::phoneWrite(&B, CMD, "TARGET BT ON"); wait(5);
  check(B.bleName == "RB SNAPR 7" && T.bleName == "SNAPR target 7", "both names show 7");
  sim::phoneWrite(&B, CMD, "TARGET BT OFF"); wait(5);
  // half of all packets lost: the answer often goes missing, and the two must never end up apart for good
  int split = 0, changed = 0, pair = 7;
  for (int i = 0; i < 40; i++) {
    const int want = 100 + i;
    sim::radioLoss = 0.5;
    sim::phoneWrite(&B, CMD, "PAIR " + std::to_string(want)); wait(9);
    sim::radioLoss = 0;
    t0 = sim::nowNs;
    sim::phoneWrite(&B, CMD, "PAIR " + std::to_string(want)); wait(9);       // "no answer, try again"
    sim::phoneWrite(&B, CMD, "ZERO"); wait(6);
    if (!told(OK, t0)) split++;
    if (B.bleName == "RB SNAPR " + std::to_string(want)) { changed++; pair = want; }
  }
  check(!split && changed == 40, "40 changes with half the packets lost: never split up");
  t0 = sim::nowNs;
  sim::phoneWrite(&B, CMD, "PAIR 5 BENCH"); wait(5);
  check(B.bleName == "RB SNAPR 5" && !logged(T, "pair number is now", t0), "PAIR 5 BENCH: only the bench box");
  t0 = sim::nowNs;
  sim::phoneWrite(&B, CMD, "PAIR 6"); wait(9);
  check(told(NO, t0) && B.bleName == "RB SNAPR 5", "no target on this number: says so, and the bench box stays as it was");
  sim::phoneWrite(&B, CMD, "PAIR 0"); sim::phoneWrite(&B, CMD, "PAIR 70000"); wait(6);
  check(B.bleName == "RB SNAPR 5", "0 and 70000 refused");
  sim::phoneWrite(&B, CMD, "PAIR " + std::to_string(pair) + " BENCH"); wait(2);
  t0 = sim::nowNs;
  sim::phoneWrite(&B, CMD, "PAIR 1"); wait(6);
  check(told(OK, t0) && B.bleName == "RB SNAPR 1", "back together, pair 1 again");
}

int otaTest(sim::Board &T, sim::Board &B, bool restart) {
  printf("SNAPR firmware update test\n");
  if (restart) {
    T.bootedItself = true;
    wait(20);
    check(!T.bleOn, "the target restarted by itself: its Bluetooth stays off");
    printf("\n%s\n", fails ? "FAILED" : "ALL GOOD (0 problems)");
    fflush(stdout);
    return fails ? 1 : 0;
  }
  T.pendingVerify = true;                          // as if just updated
  wait(4);
  sim::phoneConnect(&B, true);
  wait(6);
  check(T.pendingVerify, "new program not kept yet after 10 s");
  wait(8);
  check(!T.pendingVerify && !T.wentBack, "kept after 15 s");

  printf("\nasking for the target's Bluetooth\n");
  check(T.bleOn, "on after it's switched on");
  wait(90);
  check(T.bleOn, "still on after 1 min 40 s");
  wait(20);
  check(!T.bleOn, "off by itself after 2 min");
  sim::phoneWrite(&B, CMD, "TARGET BT ON"); wait(5);
  check(T.bleOn && lastStatus().find("\"bt\":1") != std::string::npos && lastStatus().find("\"mics\":0,\"ev\":0,\"fw\":\"") != std::string::npos,
        "TARGET BT ON: on, and the bench's status says so, with the target's version");
  printf("      status is %zu bytes (at most 512)\n", lastStatus().size());
  sim::phoneWrite(&B, CMD, "TARGET BT OFF"); wait(5);
  check(!T.bleOn && lastStatus().find("\"bt\":0") != std::string::npos, "TARGET BT OFF");
  sim::phoneWrite(&B, CMD, "TARGET BT ON"); wait(590);
  check(T.bleOn, "on again, still on after 9 min 50 s");
  wait(15);
  check(!T.bleOn, "off by itself after 10 min");
  sim::phoneWrite(&B, CMD, "TARGET BT ON"); wait(5);
  sim::phoneConnect(&T, true); wait(700);
  check(T.bleOn, "stays on while a phone is connected");

  sim::phoneConnect(&T, false); wait(1);
  sim::phoneWrite(&B, CMD, "TARGET BT OFF"); wait(5);
  tryPair(T, B);
  sim::phoneWrite(&B, CMD, "TARGET BT ON"); wait(5);
  sim::phoneConnect(&T, true); wait(1);

  tryTilt(T);
  tryBox(T, "SNAPR-FW:target:", "SNAPR-FW:bench:", {6, 45, 3, 4}, "event: mics 1234");
  tryBox(B, "SNAPR-FW:bench:", "SNAPR-FW:target:", {4}, "shot ");

  printf("\n%s (%d problem%s)\n", fails ? "FAILED" : "ALL GOOD", fails, fails == 1 ? "" : "s");
  fflush(stdout);
  return fails ? 1 : 0;
}
