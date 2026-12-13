# DWIN panels: hardware notes

## Connector

Most DWIN T5L modules expose a 4-pin serial header (sometimes 5 with a buzzer) next to the
LCD connector:

| Pin | Signal | Connect to |
|---|---|---|
| 1 | GND | host GND (mandatory — a floating ground corrupts frames) |
| 2 | RXD | 3.3 V TTL **TX** of the host |
| 3 | TXD | 3.3 V TTL **RX** of the host |
| 4 | +5 V or +12 V | power supply matching the module (check the label) |

Levels are 3.3 V. A 5 V Arduino must go through a level shifter or a divider on the host's
TX line; DWIN TX into a 5 V MCU RX is usually fine (many MCUs are 5 V tolerant).

Power the panel from its own supply or a beefy 5 V rail — brown-outs during backlight
changes are a common cause of "random" resets that look like protocol bugs.

## Serial settings

* 8N1, no flow control. Factory default is **115200** (the CFG can change it; the divisor is
  `206 438 400 / (64 × baud)`).
* The port used for the protocol is UART2, the same one the debug tool uses, so DWIN's
  DGUS/AllTool software and your program cannot talk at the same time.
* The CH340/CP210x-class USB-serial adapters work out of the box; on Linux add yourself to the
  `uucp` (ALT/openSUSE) or `dialout` (Debian) group to get access to `/dev/ttyUSB0`.

Quick check without any code:

```sh
stty -F /dev/ttyUSB0 115200 raw -echo
printf '\x5a\xa5\x04\x83\x00\x0f\x01' > /dev/ttyUSB0   # read GUI/OS version
timeout 1 cat /dev/ttyUSB0 | xxd                       # expect 5a a5 06 83 00 0f 01 65 22
```

## Identifying the model

The panel reports its resolution, not its part number:

```
5A A5 04 83 00 7A 02      ->  5A A5 08 83 00 7A 02 01 40 01 E0     (320 x 480)
```

Model codes are printed on the back (`DMG48270C043_03WTC`, `DMG80480C070_15WTR`, …):

* `DMG` + `XX` (size) + `YYY` (vertical px) — e.g. `DMG80480C070` = 7.0", 800×480.
* Then the series generation (`C`, `F`, …), the size in tenths of an inch, and the options:
  `W` = wide temperature, `T` = touch, `C` = capacitive, `R` = resistive.
* `T5L` firmware running DGUS II is what all the tooling here assumes. T5UID (older UI
  family) has a different CFG magic (`T5D1`) and is **not** supported.

## SD-card flashing

The only way to change the CFG (LCD timing, touch controller) is the SD-card bootloader:

1. FAT32 card, 4 KiB sectors, ≤ 32 GB.
2. Put the files in a folder named `DWIN_SET` in the card root.
3. Power off → insert card → power on; the panel flashes everything and prints
   `SD Card Process... END!`.
4. Power off, remove the card, power on.

A half-written 32.icl makes the display hang at every boot, and only an SD-card download
recovers it — which is why `dwin` pauses the GUI with a 6 s per-block delay when writing
image libraries over UART.

## Backlight

Backlight brightness is written at run time through VP `0x0082` (see `docs/protocol.md` §5)
and is **not** persisted; the power-on value comes from CFG byte `0x0C`.

## What this workstation has

* Panel: 320×480 capacitive (`CTP V46`, `GUI V65`, `OS V22`), 16 MiB external SPI NOR,
  UART2 at 115200 on `/dev/ttyUSB0` through a CH340 adapter (`1a86:7523`).
* Note the mismatch worth knowing about: the firmware in slot 0x17/0x20 of this unit
  contains 800×480 image libraries, i.e. it was flashed with a demo built for another model.
  That is why the background may look cropped; it says nothing about the protocol.

## Troubleshooting

| Symptom | Cause |
|---|---|
| no answer at all | TX/RX not crossed, missing GND, panel unpowered, or another program holds the port |
| answers at 9600 only | CFG baud was changed; write `5A A5 07 82 000C 5A00 001C` at the current rate |
| replies arrive, all zeros | reading a VP the project does not use |
| every frame times out after a few reads | read length > 120 words |
| display hangs after an image download | block delay too short (use 6000 ms) |
| frames corrupt once a button is pressed | driver not matching replies by VP: auto-upload frames interleave |

## What this particular panel does and does not do

Measured on the board in front of the camera (`/dev/ttyUSB0`), firmware GUI 0x65 / OS 0x22, 480x320:

- **RTC does not tick.** Writing VP `0x0010` (or the `0x009C` = `5AA5` key sequence) sets the
  clock, but the seconds never advance — the module has no 32.768 kHz crystal fitted, so the
  kernel shows whatever was written. `sync_rtc()` is still the right call at startup; treat the
  time as "what the host last said", not as a real clock.
- **Curve data needs a channel mask**, not an index: `0x84` with mask `0x00` is silently ignored.
- **Camera on the rig is VGA/SVGA only** (no PSRAM for UXGA) and its focus is a manual ring.
