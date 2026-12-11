# SNAPR parts list (rough prices, Dec 7, 2026)

**All parts ordered Dec 7, 2026** (Amazon): exact items and prices in `parts_ordered.xlsx` ($154.68 paid; full bill of materials incl. parts Sean already had and the screws and inserts still to buy ~$242 bulk, ~$132 net per build). Ask Sean before ordering anything else.

## Target unit
| Part | Price | Notes |
|---|---|---|
| Heltec WiFi LoRa 32 V4 (ESP32-S3), **GPS version** | ~$27-32 | ~$7 more than without GPS |
| MAX4466 mic + amp boards, 10-pack | $16 | 4 used, 6 spares (same pack covers the bench mic) |
| LM339 quad comparator (DIP14), 10-pack, + resistors/trim pots | ~$8.49 + $3 | One chip per box (4 comparators each); the pack covers both boxes plus spares |
| On/off button in the battery wire: 12 mm latching ("self-locking") push button, **3-6 V** LED ring, 304 stainless, waterproof (FOCMKEAS on Amazon, white) | $6.69 each, buy 2 | Ring lights when on. Not the 12 V kind (too dim on one cell) and not "self-reset" (only on while held). Cuts power to everything; without it the LM339 alone (~1.3 mA) empties an 18650 in 2-3 months |
| 3.5 mm stereo panel-mount jacks, 10-pack | ~$7 | On the boxes only (4 target + 1 bench); pods are hardwired |
| 3.5 mm stereo aux cables, male-male, 10 ft, 6-pack (ordered; first planned as 6 ft) | ~$12 | One plug cut off, soldered into each pod (4 target + bench). Plug in with the power off |
| 18650 (protected) + plain holder | $0 | Sean has spares |
| Perfboard, hookup wire, foam mic covers | $8 | |
| GY-521 (MPU-6050) tilt sensor boards, 6-pack (KEAcvise) | $17.99 (ordered Dec 8) | 1 in the target box (slot by the left wall, I2C to GPIO17/18) to read the frame's lean; spares for the bench box or replacements. Solder 4 wires straight into the holes, no header |
| Filament: box and 4 pod shells | $5 | |
| M3 x 6 mm screws, 100-pack (pan or button head) | ~$7 (not bought yet) | Corner caps: 32 (8 per cap: 4 for the L lip, 4 for the cover; PVC fittings: 4 per cover), self-tapping into 2.5 mm printed holes; no heat-set inserts |
| #6 x 3/4 in flat-head wood screws, 100-pack | ~$6 (not bought yet) | Corner caps to the frame: up to 8 (2 per cap), in the countersunk holes |
| M3 heat-set inserts, 50-pack (fit a 4.0 mm hole, ~5-6 mm long) | ~$8 (not bought yet) | Lids: 4 per box (target and bench), in the corner blocks. Check the insert's recommended hole size before printing |
| M3 x 10 mm screws, 50-pack | ~$6 (not bought yet) | Lids: 4 per box (target and bench), through the lid and TPU gasket into the inserts |
| M2 x 6 mm self-tapping screws, 100-pack | ~$7 (not bought yet) | Heltec and perfboard posts: 8 per box (target and bench) |
| Frame for paper and sensors | $20-50 | Wood, PVC or steel tube |
| *Optional:* u.FL to SMA bulkhead pigtail, 2-pack | ~$8 | Only if the built-in LoRa antenna is short on range; bolts through a 6.5 mm hole in the target box wall |
| *Optional:* 915 MHz LoRa antenna, magnetic base, ~5 ft cable | ~$15 | On a stake beside the target, out of the line of fire. Must be 915 MHz, not 868 |

## Bench box
| Part | Price | Notes |
|---|---|---|
| Heltec WiFi LoRa 32 V4, GPS version | ~$27-32 | Bluetooth to Range Book |
| LM339 + mic pod | $0 | Chip from the LM339 10-pack, mic from the mic 10-pack |
| On/off button | (counted above) | Second of the two |
| 18650 + holder (first build) | $0 | Later maybe JLJLUP 103450 2000 mAh LiPo, ~$10 |

## Totals
- About **$135-185** using Sean's 18650s and holders.
- Optional external target antenna: +~$23.
- Optional AR500 deflector strip below the sensors: +$30-60.
- Without GPS (hit marking only, no BC): ~$14 less.
- Later, if timing needs it: a Teensy 4.1 at the target (+$36).

## Earlier versions of the list
- With a Teensy 4.1 at the target instead of the Heltec's capture inputs: ~$160-200 (+ deflector ~$190-260).
- Store-bought acoustic target systems: several hundred dollars and up.
