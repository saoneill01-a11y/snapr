// SNAPR target box with a Teensy: the first box's capture.h timed the mics and the GPS pulse. Here the Teensy does
// both; the Heltec only counts the pulses, because the shared gps.cpp pairs each second's text with a pulse number.
#pragma once
#include <Arduino.h>

void ppsBegin();
uint32_t capturePpsCount();   // GPS pulses since power-on (the name gps.cpp knows it by)
