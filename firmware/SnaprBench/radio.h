// SNAPR (same file in SnaprTarget and SnaprBench: keep them identical): LoRa radio (SX1262 + the V4's front end) and the packets. Packet layout: PROTOCOL.md.
#pragma once
#include <Arduino.h>

static const uint8_t PKT_MAGIC = 0x53;   // 'S'
static const uint8_t PKT_VERSION = 1;

#pragma pack(push, 1)
struct PktHeader {
  uint8_t magic, version;
  char type;            // 'H' hit, 'S' status, 'P' position, 'T' live tilt (target -> bench); 'A' ack, 'C' config,
                        // 'M' mic positions, 'N' new pair number, 'L' live tilt on/off (bench -> target)
  uint16_t pairId;
  uint16_t seq;
};
struct PktHit {
  PktHeader h;
  int16_t xMm, yMm;     // where the bullet crossed the mic plane, frame coordinates (paper), mm
  uint8_t flags;        // bits 0-3 mics that fired; 4 bad fit; 5 solved on 3 mics; 6 tilt used; 7 GPS time valid
  uint16_t rmsTenthUs;  // leftover misfit, 0.1 us
  int16_t leanCdeg, rollCdeg;   // frame tilt at the shot, 0.01 deg
  uint8_t swayTenthDeg; // frame sway over the last 4 s, 0.1 deg
  uint16_t dtQuarterUs[4];      // each mic's arrival after the earliest, 0.25 us; 0xFFFF = didn't fire
  uint16_t pulseUs;     // median comparator pulse length, us (crack vs blast check)
  uint32_t utcSecOfDay; // GPS: UTC second the bullet crossed in (0xFFFFFFFF = no GPS)
  uint32_t usIntoSec;   // GPS: microseconds into that second
  uint16_t batteryMv;
};
// Test mode "every crossing" (0.6.0, target `edges on`, bench `EDGES ON`): a hit packet then carries a tail right behind
// PktHit: 4 counts (mic 1 to 4, at most PKT_EDGE_MAX each), then that many PktEdge for mic 1, mic 2, mic 3, mic 4. Each is
// one time the mic's signal crossed the trigger level inside the event's window; the first of a mic is its dtQuarterUs.
struct PktEdge {
  uint16_t startHalfUs; // after the event's first edge, 0.5 us
  uint8_t pulse4Us;     // how long it stayed across, in 4 us steps: 0 = hadn't ended in the window, 255 = 1020 us or more
};
static const int PKT_EDGE_MAX = 6;
static const int PKT_HIT_MAX = sizeof(PktHit) + 4 + 4 * PKT_EDGE_MAX * sizeof(PktEdge);
struct PktStatus {
  PktHeader h;
  uint16_t batteryMv;
  int16_t leanCdeg, rollCdeg;
  uint8_t swayTenthDeg;
  uint8_t flags;        // bit0 tilt sensor found, bit1 tilt zeroed, bit2 GPS fix, bit3 mic positions from a photo,
                        // bit4 Bluetooth on for an update, bit5 test mode "every crossing" on (0.6.0)
  uint8_t sats;
  uint8_t micDead;      // bits 0-3: mic missed the last 3 shots the others heard
  uint8_t micRestLow;   // bits 0-3: comparator LOW at rest (trigger level too close to rest)
  uint16_t frameWMm, frameHMm;
  int16_t tempTenthC;
  uint16_t speedFps;
  uint16_t shots;
  uint32_t uptimeS;
  int8_t chipTempC;
  uint8_t fw[3];        // the target's firmware version, e.g. 0, 5, 0 (added Dec 15; older targets send the packet without it)
  uint8_t radioFix;     // times the target restarted its own radio since power-on (0.5.6)
};
static const int PKT_STATUS_OLD = sizeof(PktStatus) - 4;   // a status without fw
struct PktAck {
  PktHeader h;          // seq = the packet being acknowledged
};
struct PktConfig {
  PktHeader h;
  uint16_t frameWMm, frameHMm;  // 0 = leave as is
  int16_t tempTenthC;           // -32768 = leave as is
  uint16_t speedFps;            // 0 = leave as is
  int16_t descentCdeg;          // -32768 = leave as is
  uint8_t limitFt;              // 255 = leave as is
  uint8_t command;              // 0 none, 1 zero tilt (frame is plumb now), 2 crack UP, 3 crack DOWN,
                                // 4 Bluetooth on for 10 min (firmware update), 5 Bluetooth off,
                                // 6 the frame is tipped straight back now: learn which way the box faces (0.5.2)
                                // 7 / 8 test mode "every crossing" on / off (0.6.0)
};
// mic positions measured from a photo (Range Book's marker caps, Dec 11); acked like a config
struct PktMics {
  PktHeader h;
  uint8_t on;                   // 1 use these positions; 0 back to the rectangle (frame W x H)
  int16_t xyMm[4][2];           // mic 1-4: x right, y up from the frame center, as seen from the bench, mm
};
// take this pair number (Dec 15, target 0.5.1 and newer). Sent and acked under the OLD number; the bench box changes its own
// only after the ack. The target keeps answering repeats under the old number, in case its ack got lost.
struct PktPair {
  PktHeader h;
  uint16_t newPair;             // 1-65535
};
// live tilt while the frame is being plumbed (0.5.3). The bench box asks with 'L' and keeps asking; the target answers with a
// 'T' every LEVEL_EVERY_MS and stops by itself LEVEL_HOLD_MS after the last 'L', so it can't get stuck talking. Not acked.
struct PktLevel {
  PktHeader h;
  uint8_t on;                   // 1 keep sending the tilt; 0 stop now
};
struct PktTilt {
  PktHeader h;
  int16_t leanCdeg, rollCdeg;   // 0.01 deg
  uint8_t swayTenthDeg;
  uint8_t flags;                // bit0 tilt sensor found, bit1 tilt zeroed
};
static const uint32_t LEVEL_EVERY_MS = 350, LEVEL_HOLD_MS = 10000;
// the target's GPS position, minute by minute (Dec 13): sent 0.3 s after each status; not acked (the next one
// repeats the same minutes). Newest minute first.
struct PktPosMin {
  uint16_t minute;              // UTC minute of the day, 0-1439
  int32_t lat, lon;             // average, 1e-7 deg (~1 cm)
  int16_t altDm;                // average altitude, 0.1 m
  uint8_t n;                    // fixes averaged
};
static const int POS_MINS = 4;
struct PktPos {
  PktHeader h;
  uint8_t count;                // minutes in this packet (0-4)
  PktPosMin m[POS_MINS];
};
#pragma pack(pop)

bool radioBegin();
bool radioRestart();                                  // switch the radio and its front end off and on again
extern void (*radioSendingHook)();                    // called right before a packet goes out (nullptr = none)
extern void (*radioSentHook)();                       // called the moment a packet has gone out (nullptr = none)
bool radioSend(const void *pkt, size_t len);          // transmit now, then back to listening
int radioReceive(uint8_t *buf, size_t maxLen);        // a packet waiting? returns its length, else 0
float radioLastRssi();
int radioBoard();                                     // which front end was found: 2 = V4.2, 3 = V4.3 (0 = radio not started)
