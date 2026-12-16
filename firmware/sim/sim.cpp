// SNAPR shot simulator: the clock, the scheduler and the fake hardware. See sim.h.
#include "sim.h"
#include <queue>
#include <memory>
#include <climits>

namespace sim {

int64_t nowNs = 0;
Board *cur = nullptr;
std::mt19937_64 rng(1);
bool verbose = false, noSharedPin = false;
int blipPins[2] = {-1, -1};
bool radioBlip = true, blipLow = true;
double radioLoss = 0;
double leanDeg = 0;
bool tiltFitted = true;
std::vector<Note> phoneNotes;
bool phoneConnected = false;

static std::vector<Board *> boards;
static std::mutex m;
static std::condition_variable mainCv;

struct Event { int64_t ns; uint64_t seq; Board *ctx; std::function<void()> fn; };
struct Later { bool operator()(const Event &a, const Event &b) const { return a.ns != b.ns ? a.ns > b.ns : a.seq > b.seq; } };
static std::priority_queue<Event, std::vector<Event>, Later> events;
static uint64_t eventSeq = 0;

double gauss(double sd) { return sd > 0 ? std::normal_distribution<double>(0, sd)(rng) : 0; }
double uniform(double a, double b) { return std::uniform_real_distribution<double>(a, b)(rng); }

void addBoard(Board *b) { b->wakeNs = b->bootNs; boards.push_back(b); }

void at(int64_t ns, Board *ctx, std::function<void()> fn) { events.push({ns, eventSeq++, ctx, std::move(fn)}); }

static void boardMain(Board *b) {
  {
    std::unique_lock<std::mutex> lk(m);
    b->cv.wait(lk, [&] { return b->go; });
  }
  cur = b;
  b->setup();
  for (;;) b->loop();
}

void sleepUntil(int64_t ns) {
  Board *me = cur;
  me->wakeNs = ns > nowNs ? ns : nowNs;
  std::unique_lock<std::mutex> lk(m);
  me->go = false;
  mainCv.notify_one();
  me->cv.wait(lk, [&] { return me->go; });
  cur = me;
}

static void resume(Board *b) {
  std::unique_lock<std::mutex> lk(m);
  b->go = true;
  if (!b->started) { b->started = true; std::thread(boardMain, b).detach(); }
  else b->cv.notify_one();
  mainCv.wait(lk, [&] { return !b->go; });
}

void run(int64_t untilNs) {
  for (;;) {
    int64_t te = events.empty() ? INT64_MAX : events.top().ns;
    Board *nb = nullptr;
    for (Board *b : boards) if (!nb || b->wakeNs < nb->wakeNs) nb = b;
    int64_t tb = nb ? nb->wakeNs : INT64_MAX;
    int64_t tn = te < tb ? te : tb;
    if (tn > untilNs) { nowNs = untilNs; return; }
    if (te <= tb) {
      Event e = events.top();
      events.pop();
      if (e.ns > nowNs) nowNs = e.ns;
      Board *save = cur;
      cur = e.ctx;
      e.fn();
      cur = save;
    } else {
      if (tb > nowNs) nowNs = tb;
      cur = nb;
      resume(nb);
    }
  }
}

// ---------------------------------------------------------------- capture timers
}  // namespace sim

struct SimCapTimer { sim::Board *b; int group; uint32_t phase; int64_t startNs = -1; int nchan = 0; };
struct SimCapChannel {
  sim::Board *b; SimCapTimer *t; int gpio; bool pos, neg;
  mcpwm_capture_event_cb_t cb = nullptr; void *user = nullptr; bool enabled = false;
};

static uint32_t ticksAt(const SimCapTimer *t, double tNs) {
  // 80 MHz from when the timer started; starts at a random count, so it wraps (every 53.7 s) at a random moment
  return t->phase + (uint32_t)(int64_t)floor((tNs - (double)t->startNs) * 0.08);
}

namespace sim {
void pinEdge(Board *b, int pin, int level, double tNs) {
  b->pinLevel[pin] = level;
  for (SimCapChannel *c : b->chans) {
    if (c->gpio != pin || !c->enabled || !c->cb || c->t->startNs < 0) continue;
    if (level ? !c->pos : !c->neg) continue;
    mcpwm_capture_event_data_t d = {ticksAt(c->t, tNs), level ? MCPWM_CAP_EDGE_POS : MCPWM_CAP_EDGE_NEG};
    Board *save = cur;
    cur = b;
    c->cb(c, &d, c->user);
    cur = save;
  }
}
uint32_t capTicks(Board *b, int pin, double tNs) {
  for (SimCapChannel *c : b->chans) if (c->gpio == pin) return ticksAt(c->t, tNs);
  return 0;
}
}  // namespace sim

esp_err_t mcpwm_new_capture_timer(const mcpwm_capture_timer_config_t *cfg, mcpwm_cap_timer_handle_t *out) {
  for (SimCapTimer *t : sim::cur->timers) if (t->group == cfg->group_id) return ESP_FAIL;   // one per group
  if (cfg->group_id < 0 || cfg->group_id > 1) return ESP_FAIL;                              // the S3 has 2 groups
  auto *t = new SimCapTimer{sim::cur, cfg->group_id, (uint32_t)sim::rng()};
  sim::cur->timers.push_back(t);
  *out = t;
  return ESP_OK;
}
esp_err_t mcpwm_new_capture_channel(mcpwm_cap_timer_handle_t t, const mcpwm_capture_channel_config_t *cfg,
                                    mcpwm_cap_channel_handle_t *out) {
  if (t->nchan >= 3) return ESP_FAIL;                                                       // 3 per group
  if (sim::noSharedPin)
    for (SimCapChannel *c : sim::cur->chans) if (c->gpio == cfg->gpio_num) return ESP_FAIL;
  auto *c = new SimCapChannel{sim::cur, t, cfg->gpio_num, (bool)cfg->flags.pos_edge, (bool)cfg->flags.neg_edge};
  t->nchan++;
  sim::cur->chans.push_back(c);
  *out = c;
  return ESP_OK;
}
esp_err_t mcpwm_capture_channel_register_event_callbacks(mcpwm_cap_channel_handle_t c,
                                                         const mcpwm_capture_event_callbacks_t *cbs, void *user) {
  c->cb = cbs->on_cap;
  c->user = user;
  return ESP_OK;
}
esp_err_t mcpwm_capture_channel_enable(mcpwm_cap_channel_handle_t c) { c->enabled = true; return ESP_OK; }
esp_err_t mcpwm_capture_timer_enable(mcpwm_cap_timer_handle_t) { return ESP_OK; }
esp_err_t mcpwm_capture_timer_start(mcpwm_cap_timer_handle_t t) { t->startNs = sim::nowNs; return ESP_OK; }
esp_err_t mcpwm_capture_timer_get_resolution(mcpwm_cap_timer_handle_t, uint32_t *hz) { *hz = 80000000; return ESP_OK; }
esp_err_t mcpwm_capture_channel_trigger_soft_catch(mcpwm_cap_channel_handle_t c) {
  // the latch happens at the call; code between calls takes ~1.5 us on the real chip (the sim's code takes no time)
  static int64_t calls = 0;
  if (!c->enabled || !c->cb || c->t->startNs < 0) return ESP_FAIL;
  double t = (double)sim::nowNs + 1500.0 * (double)(calls++);   // each read 1.5 us after the one before
  mcpwm_capture_event_data_t d = {ticksAt(c->t, t), MCPWM_CAP_EDGE_POS};
  c->cb(c, &d, c->user);
  return ESP_OK;
}
esp_err_t gpio_pullup_en(gpio_num_t) { return ESP_OK; }
const char *esp_err_to_name(esp_err_t e) { return e == ESP_OK ? "ESP_OK" : "ESP_FAIL"; }

// ---------------------------------------------------------------- Arduino core
uint32_t millis() { return (uint32_t)((sim::nowNs - sim::cur->bootNs) / 1000000); }
uint32_t micros() { return (uint32_t)((sim::nowNs - sim::cur->bootNs) / 1000); }
int64_t esp_timer_get_time() { return (sim::nowNs - sim::cur->bootNs) / 1000; }
void delay(uint32_t ms) { sim::sleepUntil(sim::nowNs + (int64_t)ms * 1000000); }
void delayMicroseconds(uint32_t us) { sim::sleepUntil(sim::nowNs + (int64_t)us * 1000); }
long random(long howBig) { return howBig > 0 ? (long)(sim::rng() % (uint64_t)howBig) : 0; }
long random(long lo, long hi) { return hi > lo ? lo + random(hi - lo) : lo; }
void randomSeed(unsigned long) {}
uint32_t esp_random() { return (uint32_t)sim::rng(); }
void pinMode(int, int) {}
void digitalWrite(int, int) {}
int digitalRead(int pin) { auto it = sim::cur->pinLevel.find(pin); return it == sim::cur->pinLevel.end() ? HIGH : it->second; }
uint32_t analogReadMilliVolts(int) { return (uint32_t)(sim::cur->battMv / (4.9 * 1.045)); }

int HardwareSerial::read() { return inAt_ < in_.size() ? (unsigned char)in_[inAt_++] : -1; }
void HardwareSerial::put(const char *s) {
  for (; *s; s++) {
    if (*s != '\n') { line_ += *s; continue; }
    sim::Board *b = sim::cur;
    b->log.push_back({sim::nowNs, line_});
    if (sim::verbose) ::printf("%9.4f  %-6s| %s\n", sim::nowNs / 1e9, b->name.c_str(), line_.c_str());
    line_.clear();
  }
}
size_t HardwareSerial::printf(const char *fmt, ...) {
  char buf[512];
  va_list ap;
  va_start(ap, fmt);
  int n = vsnprintf(buf, sizeof buf, fmt, ap);
  va_end(ap);
  put(buf);
  return n;
}
size_t HardwareSerial::print(const char *s) { put(s); return strlen(s); }
size_t HardwareSerial::println(const char *s) { put(s); put("\n"); return strlen(s) + 1; }

size_t Preferences::getBytes(const char *k, void *buf, size_t n) {
  auto it = m_.find(ns_ + k);
  if (it == m_.end()) return 0;
  size_t c = it->second.size() < n ? it->second.size() : n;
  memcpy(buf, it->second.data(), c);
  return c;
}
size_t Preferences::putBytes(const char *k, const void *buf, size_t n) {
  m_[ns_ + k].assign((const uint8_t *)buf, (const uint8_t *)buf + n);
  return n;
}
uint16_t Preferences::getUShort(const char *k, uint16_t def) {
  uint16_t v = def;
  return getBytes(k, &v, sizeof v) == sizeof v ? v : def;
}

// ---------------------------------------------------------------- LoRa radio
SPIClass SPI;

double sim::loraAirtimeNs(const ConfigLoRa_t &c, size_t len) {
  // Semtech's time-on-air formula (explicit header, CRC on)
  double tsym = pow(2.0, c.spreadingFactor) / c.bandwidth;
  int de = tsym > 0.016 ? 1 : 0;
  double num = 8.0 * len - 4.0 * c.spreadingFactor + 28 + 16;
  double payload = 8 + fmax(ceil(num / (4.0 * (c.spreadingFactor - 2 * de))) * c.codingRate, 0);
  return ((c.preambleLength + 4.25) + payload) * tsym * 1e9;
}

static std::map<sim::Board *, std::vector<std::pair<int64_t, int64_t>>> txLog;

int SX1262::begin(const ConfigLoRa_t &c) {
  board = sim::cur;
  board->radio = this;
  cfg = c;
  return RADIOLIB_ERR_NONE;
}
int SX1262::startReceive() { listening = true; return RADIOLIB_ERR_NONE; }
int SX1262::readData(uint8_t *buf, size_t len) {
  memcpy(buf, rx.data(), len < rx.size() ? len : rx.size());
  return RADIOLIB_ERR_NONE;
}
int SX1262::transmit(const uint8_t *data, size_t len) {
  int64_t start = sim::nowNs, end = start + (int64_t)sim::loraAirtimeNs(cfg, len);
  listening = false;
  txLog[board].push_back({start, end});
  std::vector<uint8_t> pkt(data, data + len);
  for (sim::Board *o : sim::boardsRef()) {
    if (o == board || !o->radio) continue;
    bool lost = sim::uniform(0, 1) < sim::radioLoss;
    ConfigLoRa_t mine = cfg;
    sim::Board *from = board;
    sim::at(end, o, [o, pkt, start, end, lost, mine, from] {
      SX1262 *r = o->radio;
      bool deaf = false;
      for (auto &iv : txLog[o]) if (iv.first < end && iv.second > start) deaf = true;   // it was sending too
      const char *why = lost ? "lost on the way" : deaf ? "receiver was sending" : !r->listening ? "receiver not listening"
                        : (r->cfg.spreadingFactor != mine.spreadingFactor || r->cfg.bandwidth != mine.bandwidth ||
                           r->cfg.syncWord != mine.syncWord || r->cfg.frequency != mine.frequency) ? "radio settings differ" : nullptr;
      if (sim::verbose)
        printf("%9.4f  air   | %s -> %s: '%c' packet, %zu bytes, %.1f ms on air%s%s\n", sim::nowNs / 1e9,
               from->name.c_str(), o->name.c_str(), pkt.size() > 2 ? pkt[2] : '?', pkt.size(), (end - start) / 1e6,
               why ? ": " : "", why ? why : "");
      if (why) return;
      r->rx = pkt;
      r->rssi = (float)(-70 + sim::gauss(2));
      if (r->irq) r->irq();
    });
  }
  if (sim::radioBlip && board->name == "target")        // as measured on the board: one blip on mics 1 and 3
    for (int pin : sim::blipPins) {
      double t = end - sim::uniform(20, 220) * 1000, up = t + sim::uniform(50, 330) * 1000;
      sim::Board *b = board;
      sim::at((int64_t)t, b, [b, pin, t] { sim::pinEdge(b, pin, sim::blipLow ? LOW : HIGH, t); });
      sim::at((int64_t)up, b, [b, pin, up] { sim::pinEdge(b, pin, sim::blipLow ? HIGH : LOW, up); });
    }
  sim::sleepUntil(end);   // transmit() blocks until the packet is out
  return RADIOLIB_ERR_NONE;
}

// ---------------------------------------------------------------- Bluetooth
static BLEServer theServer;
static BLEAdvertising theAdv;
static std::map<std::string, BLECharacteristic *> chars;
static sim::Board *bleBoard = nullptr;

void BLEDevice::init(const char *) { bleBoard = sim::cur; }
BLEServer *BLEDevice::createServer() { return &theServer; }
BLEAdvertising *BLEDevice::getAdvertising() { return &theAdv; }
void BLEDevice::startAdvertising() {}
BLECharacteristic *BLEService::createCharacteristic(const char *uuid, uint32_t) {
  auto *c = new BLECharacteristic(uuid);
  chars[uuid] = c;
  return c;
}
void BLECharacteristic::notify() {
  if (!sim::phoneConnected) return;
  sim::phoneNotes.push_back({sim::nowNs, uuid, value});
  if (sim::verbose) printf("%9.4f  phone | <- %s %s\n", sim::nowNs / 1e9, uuid.substr(4, 4).c_str(), value.c_str());
}

namespace sim {
void phoneConnect(bool on) {
  if (!bleBoard || on == phoneConnected) return;
  phoneConnected = on;
  Board *save = cur;
  cur = bleBoard;
  if (theServer.cb) { if (on) theServer.cb->onConnect(&theServer); else theServer.cb->onDisconnect(&theServer); }
  cur = save;
}
void phoneWrite(const char *uuid, const std::string &text) {
  auto it = chars.find(uuid);
  if (it == chars.end() || !phoneConnected) return;
  if (verbose) printf("%9.4f  phone | -> %s\n", nowNs / 1e9, text.c_str());
  it->second->value = text;
  Board *save = cur;
  cur = bleBoard;
  if (it->second->cb) it->second->cb->onWrite(it->second);
  cur = save;
}
std::vector<Board *> &boardsRef() { return boards; }
}  // namespace sim
