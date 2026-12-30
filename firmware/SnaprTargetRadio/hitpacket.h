// SNAPR target box with a Teensy: a hit as the Teensy sends it -> the radio's hit packet. Plain C++ apart from radio.h,
// so it builds on the Mac for a test (test/hitpacket_test.cpp, with a stand-in Arduino.h).
#pragma once
#include "radio.h"
#include "link.h"

// Fills every field of `out` except its header and the battery, the way the first box's handleEvent did.
// micXY: mic 1-4, meters from the frame's middle. Returns true for a likely bullet (a good fit, on the frame or close
// to it): those go by radio first.
bool hitToPacket(const snaprlink::Hit &in, const double micXY[4][2], float rmsMaxUs, float marginMm, PktHit &out);
int hitMics(uint8_t mask);   // how many of the four mics have a crack
