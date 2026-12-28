// SNAPR shot simulator: stand-ins for the Arduino / ESP-IDF / RadioLib / Bluetooth calls the two programs use,
// so the real SnaprTarget and SnaprBench code builds and runs on the Mac. Everything here is "hardware":
// the simulated world (sim.h) drives it. Each fake header (Arduino.h, RadioLib.h, ...) just includes this file.
#pragma once
#include <stdint.h>
#include <stddef.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <ctype.h>
#include <string>
#include <vector>
#include <map>
#include <functional>
#include <mutex>

namespace sim { struct Board; }

// ---------------------------------------------------------------- Arduino core
#define HIGH 1
#define LOW 0
#define INPUT 0
#define OUTPUT 1
#define INPUT_PULLUP 2
#define IRAM_ATTR
#define SERIAL_8N1 0x800001c
#define constrain(amt, low, high) ((amt) < (low) ? (low) : ((amt) > (high) ? (high) : (amt)))
typedef int portMUX_TYPE;
#define portMUX_INITIALIZER_UNLOCKED 0
#define portENTER_CRITICAL(m) ((void)(m))   // the simulator runs one board at a time: nothing to lock
#define portEXIT_CRITICAL(m) ((void)(m))

uint32_t millis();
uint32_t micros();
void delay(uint32_t ms);
void delayMicroseconds(uint32_t us);
long random(long howBig);
long random(long howSmall, long howBig);
void randomSeed(unsigned long seed);
uint32_t esp_random();
void pinMode(int pin, int mode);
void digitalWrite(int pin, int level);
int digitalRead(int pin);
uint32_t analogReadMilliVolts(int pin);

class String {
 public:
  String() {}
  String(const char *s) : s_(s ? s : "") {}
  String(const std::string &s) : s_(s) {}
  const char *c_str() const { return s_.c_str(); }
  unsigned length() const { return (unsigned)s_.size(); }
  void trim() {
    size_t a = s_.find_first_not_of(" \t\r\n");
    if (a == std::string::npos) { s_.clear(); return; }
    s_ = s_.substr(a, s_.find_last_not_of(" \t\r\n") - a + 1);
  }
  bool operator==(const char *o) const { return s_ == o; }
  bool startsWith(const char *p) const { return s_.rfind(p, 0) == 0; }
  bool operator!=(const char *o) const { return s_ != o; }
  String &operator+=(char c) { s_ += c; return *this; }
  String &operator+=(const char *o) { s_ += o; return *this; }
 private:
  std::string s_;
};

// USB serial (what the board prints goes to the simulator's log) and the GPS's serial port
class HardwareSerial {
 public:
  explicit HardwareSerial(const char *role) : role_(role) {}
  void begin(unsigned long, uint32_t = SERIAL_8N1, int = -1, int = -1) {}
  int available() { return (int)(in_.size() - inAt_); }
  int read();
  size_t printf(const char *fmt, ...) __attribute__((format(printf, 2, 3)));
  size_t print(const char *s);
  size_t println(const char *s = "");
  size_t println(const String &s) { return println(s.c_str()); }
  explicit operator bool() const { return true; }
  void simFeed(const std::string &text) { in_ += text; }   // simulator: text arriving on this port
  sim::Board *board = nullptr;                              // set by the simulator
 private:
  void put(const char *s);
  std::string role_, in_, line_;
  size_t inAt_ = 0;
};

// ---------------------------------------------------------------- flash settings
class Preferences {
 public:
  bool begin(const char *ns, bool = false) { ns_ = ns; return true; }
  void end() {}
  size_t getBytesLength(const char *k) { auto it = m_.find(ns_ + k); return it == m_.end() ? 0 : it->second.size(); }
  size_t getBytes(const char *k, void *buf, size_t n);
  size_t putBytes(const char *k, const void *buf, size_t n);
  uint16_t getUShort(const char *k, uint16_t def);
  size_t putUShort(const char *k, uint16_t v) { return putBytes(k, &v, sizeof v); }
  bool getBool(const char *k, bool def) { uint8_t v = def; if (getBytesLength(k) == 1) getBytes(k, &v, 1); return v != 0; }
  size_t putBool(const char *k, bool v) { uint8_t b = v; return putBytes(k, &b, 1); }
 private:
  std::string ns_;
  std::map<std::string, std::vector<uint8_t>> m_;
};

// ---------------------------------------------------------------- ESP-IDF
typedef int esp_err_t;
#define ESP_OK 0
#define ESP_FAIL (-1)
const char *esp_err_to_name(esp_err_t e);
int64_t esp_timer_get_time();
typedef int gpio_num_t;
esp_err_t gpio_pullup_en(gpio_num_t pin);

// MCPWM capture (the 80 MHz timers that time the mic edges and the GPS PPS)
struct SimCapTimer;
struct SimCapChannel;
typedef SimCapTimer *mcpwm_cap_timer_handle_t;
typedef SimCapChannel *mcpwm_cap_channel_handle_t;
#define MCPWM_CAPTURE_CLK_SRC_DEFAULT 0
struct mcpwm_capture_timer_config_t { int group_id; int clk_src; uint32_t resolution_hz; };
typedef enum { MCPWM_CAP_EDGE_POS, MCPWM_CAP_EDGE_NEG } mcpwm_capture_edge_t;
struct mcpwm_capture_event_data_t { uint32_t cap_value; mcpwm_capture_edge_t cap_edge; };
typedef bool (*mcpwm_capture_event_cb_t)(mcpwm_cap_channel_handle_t, const mcpwm_capture_event_data_t *, void *);
struct mcpwm_capture_channel_config_t {
  int gpio_num;
  uint32_t prescale;
  struct { uint32_t pos_edge : 1, neg_edge : 1, pull_up : 1, pull_down : 1, invert_cap_signal : 1; } flags;
};
struct mcpwm_capture_event_callbacks_t { mcpwm_capture_event_cb_t on_cap; };
esp_err_t mcpwm_new_capture_timer(const mcpwm_capture_timer_config_t *cfg, mcpwm_cap_timer_handle_t *out);
esp_err_t mcpwm_new_capture_channel(mcpwm_cap_timer_handle_t t, const mcpwm_capture_channel_config_t *cfg,
                                    mcpwm_cap_channel_handle_t *out);
esp_err_t mcpwm_capture_channel_register_event_callbacks(mcpwm_cap_channel_handle_t c,
                                                         const mcpwm_capture_event_callbacks_t *cbs, void *user);
esp_err_t mcpwm_capture_channel_enable(mcpwm_cap_channel_handle_t c);
esp_err_t mcpwm_capture_timer_enable(mcpwm_cap_timer_handle_t t);
esp_err_t mcpwm_capture_timer_start(mcpwm_cap_timer_handle_t t);
esp_err_t mcpwm_capture_channel_trigger_soft_catch(mcpwm_cap_channel_handle_t c);
esp_err_t mcpwm_capture_timer_get_resolution(mcpwm_cap_timer_handle_t t, uint32_t *hz);

// ---------------------------------------------------------------- SPI / RadioLib (SX1262)
class SPIClass { public: void begin(int = -1, int = -1, int = -1, int = -1) {} };
extern SPIClass SPI;

#define RADIOLIB_ERR_NONE 0
#define RADIOLIB_ERR_TX_TIMEOUT (-5)
#define RADIOLIB_UNIT_MEGA(x) ((x) * 1000000.0)
#define RADIOLIB_UNIT_KILO(x) ((x) * 1000.0)
#define RADIOLIB_LORA_SYNC_WORD_PRIVATE 0x12
enum class RadioLibTCXOVoltage_t { Voltage1V6, Voltage1V7, Voltage1V8, Voltage2V2, Voltage2V4, Voltage2V7, Voltage3V0, Voltage3V3 };
struct ConfigLoRa_t {
  double frequency = 915e6, bandwidth = 125e3;
  uint8_t spreadingFactor = 9, codingRate = 7, syncWord = RADIOLIB_LORA_SYNC_WORD_PRIVATE;
  int8_t power = 10;
  uint16_t preambleLength = 8;
};
class Module { public: Module(int, int, int, int) {} };
class SX1262 {
 public:
  SX1262(Module *) {}
  bool rxStuck = false, txStuck = false;   // --stuck: hears nothing / its packets don't go out, until started again
  RadioLibTCXOVoltage_t tcxoVoltage = RadioLibTCXOVoltage_t::Voltage1V6;
  int begin(const ConfigLoRa_t &cfg);
  int setDio2AsRfSwitch(bool) { return RADIOLIB_ERR_NONE; }
  int setCurrentLimit(float) { return RADIOLIB_ERR_NONE; }
  void setIrqAction(void (*fn)()) { irq = fn; }
  int startReceive();
  int transmit(const uint8_t *data, size_t len);
  size_t getPacketLength() { return rx.size(); }
  int readData(uint8_t *buf, size_t len);
  float getRSSI() { return rssi; }
  // simulator side
  sim::Board *board = nullptr;
  ConfigLoRa_t cfg;
  void (*irq)() = nullptr;
  bool listening = false;
  std::vector<uint8_t> rx;
  float rssi = 0;
};

// ---------------------------------------------------------------- Bluetooth (ESP32 BLE library)
class BLEUUID { public: BLEUUID(const char *s) : s(s) {} std::string s; };
class BLECharacteristic;
class BLEServer;
class BLECharacteristicCallbacks { public: virtual ~BLECharacteristicCallbacks() {} virtual void onWrite(BLECharacteristic *) {} };
class BLEServerCallbacks {
 public:
  virtual ~BLEServerCallbacks() {}
  virtual void onConnect(BLEServer *) {}
  virtual void onDisconnect(BLEServer *) {}
};
class BLE2902 {};
class BLECharacteristic {
 public:
  static const uint32_t PROPERTY_READ = 1, PROPERTY_WRITE = 2, PROPERTY_NOTIFY = 4, PROPERTY_WRITE_NR = 8;
  BLECharacteristic(const char *uuid) : uuid(uuid) {}
  void setValue(uint8_t *data, size_t len) { value.assign((const char *)data, len); }
  void setValue(const char *s) { value = s; }
  String getValue() { return String(value); }
  uint8_t *getData() { return (uint8_t *)&value[0]; }
  size_t getLength() { return value.size(); }
  void notify();
  void setCallbacks(BLECharacteristicCallbacks *c) { cb = c; }
  void addDescriptor(BLE2902 *) {}
  std::string uuid, value;
  BLECharacteristicCallbacks *cb = nullptr;
};
class BLEService {
 public:
  BLECharacteristic *createCharacteristic(const char *uuid, uint32_t props);
  void start() {}
};
class BLEServer {
 public:
  void setCallbacks(BLEServerCallbacks *c) { cb = c; }
  BLEService *createService(BLEUUID, int = 15) { return &svc; }
  BLEServerCallbacks *cb = nullptr;
  BLEService svc;
};
class BLEAdvertising { public: void addServiceUUID(const char *) {} void setScanResponse(bool) {} void setName(const char *name); };
class BLEDevice {
 public:
  static bool init(const char *name);
  static void deinit(bool release = false);
  static void setMTU(int) {}
  static BLEServer *createServer();
  static BLEAdvertising *getAdvertising();
  static void startAdvertising();
  static void stopAdvertising() {}
};

// ---------------------------------------------------------------- firmware updates
#define U_FLASH 0
class UpdateClass {                       // the spare program slot of whichever board is running
 public:
  bool begin(size_t size, int = U_FLASH);
  void setMD5(const char *md5);
  size_t write(uint8_t *d, size_t n);
  bool end();
  void abort();
  const char *errorString();
};
extern UpdateClass Update;
class EspClass { public: void restart(); };
enum esp_reset_reason_t { ESP_RST_POWERON = 1, ESP_RST_SW = 3 };
esp_reset_reason_t esp_reset_reason();
extern EspClass ESP;
typedef int esp_partition_t;
enum esp_ota_img_states_t { ESP_OTA_IMG_VALID, ESP_OTA_IMG_PENDING_VERIFY };
const esp_partition_t *esp_ota_get_running_partition();
esp_err_t esp_ota_get_state_partition(const esp_partition_t *, esp_ota_img_states_t *st);
esp_err_t esp_ota_mark_app_valid_cancel_rollback();
esp_err_t esp_ota_mark_app_invalid_rollback_and_reboot();
