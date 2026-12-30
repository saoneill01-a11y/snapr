// SNAPR link: the lines the Teensy and the Heltec send each other inside the Teensy target box.
// THE SAME FILE in firmware/SnaprEars (Teensy) and firmware/SnaprTargetRadio (Heltec). Plain C++ (no Arduino), so it
// also builds on the Mac for tests (SnaprEars/test/link_test.cpp). The wires and who does what: firmware/LINK.md.
//
// Serial, 115200 baud, 8N1, 3.3 V. Every line is text, so it can be read with a serial monitor:
//     $<letter>,<field>,<field>,...*<two hex digits>\n
// The two hex digits are the XOR of every character between the $ and the *, as on a GPS. A line whose check doesn't
// match is thrown away; nothing is ever asked for again (everything that matters is sent again by itself).
#pragma once
#include <stdint.h>
#include <stddef.h>

namespace snaprlink {

static const uint32_t BAUD = 115200;
static const int MAX_LINE = 240;

// ---------------------------------------------------------------- Teensy -> Heltec
// 'H': one hit, worked out. Sent once, as soon as the Teensy has it.
struct Hit {
  uint32_t n;                 // the Teensy's count of hits since power-on
  int32_t xMm, yMm;           // where the bullet crossed the mic plane, mm from the frame's middle (x right, y up)
  uint8_t mask;               // bit i: mic i+1 has a crack
  uint16_t fitTenthUs;        // leftover misfit, 0.1 us (0 with 3 mics)
  uint8_t tiltOk;             // 1 = the tilt sensor is there and zeroed (lean was used)
  int16_t leanCdeg, rollCdeg; // frame tilt at the shot, 0.01 deg
  uint8_t swayTenthDeg;       // how much the lean moved over the last 4 s, 0.1 deg
  int32_t dtQuarterUs[4];     // each mic's crack after the earliest, 0.25 us; -1 = that mic has none
  uint16_t pulseUs;           // how long the sound stayed past the old trigger level (middle one of the mics), us
  uint8_t gps;                // 1 = the next two are real
  uint32_t utcSecOfDay;       // UTC second of the day the bullet crossed in
  uint32_t usIntoSec;         // microseconds into that second
  uint8_t flags;              // bit0 a mic ran off the scale, bit1 a made-up test hit, bit2 the radio was sending
                              // while this was recorded
};

// 'S': how the Teensy is, three times a second. Also carries the tilt, so the Heltec always has a fresh one.
struct Status {
  uint8_t fw[3];              // the Teensy program's version
  uint8_t tilt;               // bit0 sensor found, bit1 zeroed, bit2 it has learned which way the box faces
  int16_t leanCdeg, rollCdeg;
  uint8_t swayTenthDeg;
  int8_t chipTempC;           // the tilt sensor chip's own temperature
  uint8_t restBad;            // bit i: mic i+1's rest level is not where a mic rests (unplugged, shorted)
  uint32_t bangs;             // recordings started since power-on
  uint32_t hits;              // hits sent since power-on
  uint16_t lost;              // bangs that found no free memory + recordings cut short
  uint8_t card;               // 1 = the memory card is in and working
  uint8_t pps;                // 1 = a GPS pulse arrived in the last 2 s
  uint16_t cfgSum;            // the check sum of the settings the Teensy is using (configSum), 0 = none yet
};

// 'R': the answer to a command. what = the command's letter, ok = 1 it worked.
struct Reply { char what; uint8_t ok; };

// ---------------------------------------------------------------- Heltec -> Teensy
// 'C': the settings, all of them. Sent when the Teensy's cfgSum isn't this one's, and every 10 s anyway.
struct Config {
  uint16_t frameWMm, frameHMm;  // mic 1 to mic 2, mic 1 to mic 3
  int16_t tempTenthC;           // air temperature, 0.1 C
  uint16_t speedFps;            // bullet speed at the target
  int16_t descentCdeg;          // bullet's downward angle at the target, 0.01 deg
  uint8_t limitFt;              // ignore anything farther than this from the frame's middle (0 = no limit)
  uint8_t micsOn;               // 1 = use micXyMm, 0 = the mics are the corners of the frame rectangle
  int16_t micXyMm[4][2];        // mic 1-4: x right, y up from the frame's middle, mm
};
uint16_t configSum(const Config &c);     // never 0

// 'G': which second it is, once a second, sent after the GPS's text for that second has been read.
struct Gps {
  uint8_t fix;                  // 1 = the GPS has a time fix
  uint32_t utcSecOfDay;         // the UTC second of the day that the GPS's latest pulse started
  uint8_t sats;
};

// 'X': a command. 'Z' = the frame is plumb now (zero the tilt), 'K' = the frame is tipped straight back now (learn
// which way the box faces), 'T' = send one made-up hit at xMm, yMm (to try the whole chain without a gun).
struct Command { char what; int32_t a, b; };

// ---------------------------------------------------------------- writing and reading lines
// Each writes one whole line, with its check and the \n, and returns its length (0 = it didn't fit in cap).
int write(char *out, size_t cap, const Hit &m);
int write(char *out, size_t cap, const Status &m);
int write(char *out, size_t cap, const Reply &m);
int write(char *out, size_t cap, const Config &m);
int write(char *out, size_t cap, const Gps &m);
int write(char *out, size_t cap, const Command &m);

// Feed it every character that arrives. When feed() returns true, line() is a whole line whose check was right: its
// letter and the fields after it, without the $, the *, the check or the \n (for example "G,1,43200,9").
class Reader {
 public:
  bool feed(char c);
  const char *line() const { return done; }
  uint32_t bad = 0;             // lines thrown away (wrong check, too long)
 private:
  char buf[MAX_LINE + 1];
  char done[MAX_LINE + 1];
  int n = 0;
  bool in = false;
};

// Each returns true when the line was that kind and every field was there.
bool read(const char *line, Hit &m);
bool read(const char *line, Status &m);
bool read(const char *line, Reply &m);
bool read(const char *line, Config &m);
bool read(const char *line, Gps &m);
bool read(const char *line, Command &m);

}  // namespace snaprlink
