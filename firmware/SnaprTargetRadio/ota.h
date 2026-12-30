// SNAPR (same file in SnaprTarget and SnaprBench: keep them identical): firmware updates over Bluetooth (Dec 15, 2026).
// Same steps as BLIPR's (rangebook-blipr firmware/PROTOCOL.md "Firmware update"), described in ../SnaprBench/PROTOCOL.md.
//
// The new program goes into the spare one of the board's two program slots, so the running one is untouched until the
// whole file has arrived and checked out. Saved settings are in another part of the flash and aren't touched at all.
// A file is refused if it isn't for this chip (BLIPR's isn't) or doesn't carry this box's own mark (the other box's doesn't).
#pragma once
#include <Arduino.h>
#include <BLEServer.h>

// mark: text found only in this box's program, e.g. "SNAPR-FW:bench:" (one capital S, at the start: see markScan)
void otaBegin(const char *box, const char *fw, const char *mark);
void otaAttach(BLEService *svc, const char *uuid);   // add the update characteristic to a Bluetooth service
void otaDetach();                                    // Bluetooth is about to be switched off
void otaLinkLost();                                  // the phone left: drop a half-done update, keep the old program
void otaLoop();                                      // call every time round loop(); restarts the board after an update
bool otaBusy();                                      // an update is coming in, or the restart is due: leave everything else alone
// After an update: keep the new program once it has run 15 s with `healthy` true (it can be updated again); else go back.
void otaKeepOrGoBack(bool healthy);
