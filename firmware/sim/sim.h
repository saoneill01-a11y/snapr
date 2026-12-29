// SNAPR shot simulator: the simulated world the two boards live in.
//
// Time is one shared clock in nanoseconds. Each board runs its real setup()/loop() in its own thread, but only one
// thing runs at a time: a board runs until it calls delay() (or waits on the radio), then the clock jumps to the
// next thing due - a world event (a mic edge, a GPS pulse, a radio packet landing, the phone writing a command)
// or another board waking up. So both boards run side by side, in step, and every run with the same seed is the same.
#pragma once
#include "fake/fake.h"
#include <thread>
#include <condition_variable>
#include <mutex>
#include <random>

namespace sim {

struct Board {
  std::string name;
  int64_t bootNs = 0;                    // when it powered on (millis() counts from here)
  std::function<void()> setup, loop;
  HardwareSerial *usb = nullptr, *gps = nullptr;
  std::map<int, int> pinLevel;           // pins driven by the world (mics, PPS); HIGH if never set
  std::vector<SimCapTimer *> timers;
  std::vector<SimCapChannel *> chans;
  SX1262 *radio = nullptr;
  int64_t txUntilNs = 0;                 // transmitting until then (deaf meanwhile)
  std::vector<std::pair<int64_t, std::string>> log;   // what it printed on USB
  uint32_t battMv = 3950;
  // Bluetooth
  bool bleOn = false, bleFails = false, phone = false;   // switched on; its start fails; a phone is connected
  std::string bleName;                   // what a phone sees in its list
  BLEServer ble;
  std::map<std::string, BLECharacteristic *> chars;
  // firmware update
  size_t slotSize = 0;                   // an update is open, this many bytes
  std::string slot, slotMd5, slotErr;    // what has been written to the spare slot
  bool bootedItself = false;             // started by a restart, not by its power button
  bool bootNew = false, restarted = false, pendingVerify = false, wentBack = false;
  // scheduling
  int64_t wakeNs = 0;
  bool started = false, go = false;
  std::condition_variable cv;
};

extern int64_t nowNs;
extern Board *cur;                       // the board whose code is running (or whose interrupt is firing)
extern std::mt19937_64 rng;
extern bool verbose;
extern bool noSharedPin;                 // refuse a second capture channel on a pin that has one (mic 3 copy)
extern int blipPins[2];                  // the target's mic pins that get a blip as its radio switches off
extern int onBlipPins[2];                // and the ones that get one as it switches on (V4.3)
extern bool radioOnBlip;
extern bool radioBlip, blipLow;          // blip on/off; its level (LOW for crack UP)
extern double radioLoss;                 // chance each packet is lost on the way
extern double leanDeg;                   // the frame's real lean now (the fake tilt sensor reads it)
extern bool tiltFitted;

void addBoard(Board *b);
std::vector<Board *> &boardsRef();
void at(int64_t ns, Board *ctx, std::function<void()> fn);   // a world event; ctx = whose interrupts it fires
void sleepUntil(int64_t ns);             // called by a board's code (delay)
void run(int64_t untilNs);

// hardware the world drives
void pinEdge(Board *b, int pin, int level, double tNs);    // a comparator output or the PPS changes level
uint32_t capTicks(Board *b, int pin, double tNs);          // what that pin's capture timer reads at tNs (tests)
double loraAirtimeNs(const ConfigLoRa_t &c, size_t len);

// phone side of Bluetooth
struct Note { int64_t ns; std::string uuid, value; };
extern std::vector<Note> phoneNotes;
extern bool phoneConnected;
void phoneConnect(bool on);                            // to the bench box
void phoneWrite(const char *uuid, const std::string &text);
void phoneConnect(Board *b, bool on);
void phoneWrite(Board *b, const char *uuid, const std::string &text);
std::string fakeMd5(const std::string &data);          // not MD5: 32 hex digits that change with the data

double gauss(double sd);
double uniform(double a, double b);

}  // namespace sim
