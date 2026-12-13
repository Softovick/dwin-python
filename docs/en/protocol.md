# DWIN DGUS II serial protocol

Everything here was verified against a real T5L panel (GUI V65 / OS V22, 320×480 CTP,
UART2 at 115200). Sources: *T5L DGUS II Application Development Guide v2.8* (the extracted field tables are in `docs/widgets.md`), cross-checked by direct measurement — the places where the manual and the
hardware disagree are marked **measured**.

Contents
1. [Physical layer](#1-physical-layer)
2. [Frame format](#2-frame-format)
3. [Commands](#3-commands)
4. [Variable memory (VP)](#4-variable-memory-vp)
5. [System variable interface](#5-system-variable-interface)
6. [Events pushed by the display](#6-events-pushed-by-the-display)
7. [External flash and firmware update](#7-external-flash-and-firmware-update)
8. [Pitfalls](#8-pitfalls)

---

## 1. Physical layer

| Property | Value |
|---|---|
| Interface | UART2 (the "debug" port), 8N1, no flow control |
| Baud rate | configurable; 115200 at the factory. Divisor = `CPU_CLK / (64 * baud)`, `CPU_CLK = 206 438 400 Hz` → 115200 = `0x001C` |
| Voltage | 3.3 V TTL on the serial header (use a level shifter for 5 V MCUs) |
| Max frame | 255 bytes including the 3-byte preamble |

## 2. Frame format

```
+--------+--------+--------+--------+ ... +--------+
| 0x5A   | 0xA5   | length | cmd    | data  | crc  |
+--------+--------+--------+--------+ ... +--------+
```

* `length` counts **cmd + data + crc** (it does *not* include the 2 header bytes or itself).
* `crc` is optional; 2 bytes, CRC-16/MODBUS over **cmd + data only**, transmitted
  *little-endian*. The display sends and expects it only when the CFG bit `0x05.7` is set.
  Verified against the manual's examples: `83 00 0F 01` → `ED 90`; `82 10 00 31 32` → `CC 9B`.
* All multi-byte fields are **big-endian**.

## 3. Commands

| Cmd | Direction | Payload (in) | Reply (out) |
|---|---|---|---|
| `0x80` | write register | page, address, data… | `4F 4B` ("OK") |
| `0x81` | read register | page, address, nbytes | page, address, n, data… |
| `0x82` | **write VP** | vp(2), words… | `4F 4B` |
| `0x83` | **read VP** | vp(2), word count | vp(2), count, words… |
| `0x84` | write curve | channel mask(1), words… | `4F 4B` |
| `0x86` | write dwords | 24-bit address, data… | `4F 4B` |
| `0x87` | read dwords | 24-bit address, count | address, count, data… |

The curve mask is a bitmask, not an index: `01` is channel 0, `83` interleaves
channels 0, 1 and 7; mask `00` writes nothing. A frame carries at most 249 payload
bytes, so longer blocks must be split (the libraries do this for you).

Examples:

```
read one word at VP 0x000F     -> 5A A5 04 83 00 0F 01
reply                          <- 5A A5 06 83 00 0F 01 65 22
write 0x1234 at VP 0x1000       -> 5A A5 05 82 10 00 12 34
reply                          <- 5A A5 03 82 4F 4B
```

The register commands `0x80`/`0x81` reach the OS core's R0–R255 registers (pages 0x00–0x07,
interface page 0x08). They are for DWIN OS debugging; normal applications need only `82`/`83`.

### Limits (**measured**)

* At most **120 words (240 bytes)** per `0x83` read. The manual says 125; a 125-word request
  times out because the kernel's reply buffer is 240 bytes.
* At most **240 data bytes** per `0x82` write, i.e. 119 words.
* Write ack `4F 4B` is not sent by every firmware for every write; the libraries treat a
  missing ack on `0x82` as success only when the driver is explicitly told to (`ack=False`).

## 4. Variable memory (VP)

VP space is 16-bit word-addressed, 128 KiB total (`0x0000–0xFFFF`).

| Range | Use |
|---|---|
| `0x0000–0x0FFF` | system variables (section 5) — do not use for application data |
| `0x1000–0x4FFF` | curve buffers, 8 channels × 2 KWords |
| `0x5000–0xFFFF` | application variable space; the GUI reads it every 20 ms |

A control written in the DGUS editor (or by `dwin.adv`) is bound to a VP; changing the VP
changes the widget, so **once a project exists the protocol is just "write variables"**.

Data types are plain word sequences, high word first:

| Type | Bytes | Encoding |
|---|---|---|
| u16 / s16 | 2 | one word, big-endian; s16 is two's complement |
| u32 / s32 | 4 | `0x12345678` → word0 `0x1234`, word1 `0x5678` |
| float32 | 4 | IEEE-754 big-endian, same word order |
| fixed point | 2 or 4 | integer with an implied decimal count (`12.34` with 2 decimals = `1234`) |
| ASCII / GBK text | n | two characters per word, padded with `0x00` |

## 5. System variable interface

Full table: `docs/kb/system_vp.yaml` (54 registers with sub-fields and examples).
The ones applications actually use:

| VP | Name | Len | Access | Notes |
|---|---|---|---|---|
| `0x0004` | System_Reset | 2 | W | write `55 AA 5A A5` to reboot (same as a power cycle) |
| `0x0006` | OS_Update_CMD | 2 | W | `5A10` = DWIN OS patch, `5AA5` = 8051 code, from an SRAM address |
| `0x0008` | NOR_Flash_RW | 4 | W | on-chip 256 KiB user database, `5A`=read / `A5`=write |
| `0x000C` | UART2 config | 2 | W | `5A80` + divisor: `0x5A` arms it, `0x80` sets the CRC bit |
| `0x000E` | Versions | 2 | R | bytes: `00`, CTP, GUI, OS (`0x465F22` on this unit) |
| `0x000F` | GUI/OS version | 1 | R | `0x6522` = GUI V65, OS V22 |
| `0x0010` | RTC | 4 | R/W | `YY MM DD WW hh mm ss 00`, all hex |
| `0x0014` | PIC_Now | 1 | R | current page id |
| `0x0015` | GUI_Status | 1 | R | 0 = idle, 1 = busy with 13/14.bin |
| `0x0016` | TP_Status | 4 | R | `st 0x5A`/state, X, Y — see section 6 |
| `0x0031` | LED_Now | 1 | R | `5Axx`: `xx` = backlight 0–100 |
| `0x0032` | AD0–AD7 | 8 | R | 12-bit ADC values (or 16-bit per CFG `0x06.2`) |
| `0x007A/0x007B` | LCD_HOR/VER | 1 each | R | panel resolution |
| `0x0080` | System_Config | 2 | R/W | D3 D2 \| D1 D0 — see below |
| `0x0082` | LED_Config | 2 | R/W | D3 on-brightness, D2 standby-brightness, D1:D0 on-time/10 ms |
| `0x0084` | PIC_Set | 2 | R/W | write `5A01` + page id to switch pages; the id is **one byte**, so only pages 0–255 can be shown |
| `0x00A0` | WAE_Play | 4 | W | play sound `id`, volume in 1/64 |
| `0x00AA` | External flash | 6 | R/W | see section 7 |
| `0x00B0` | TP access | 36 | W | enable/disable/modify a touch control by page + sequence |
| `0x00DE` | BG ICL switch | 2 | W | switch the background image library at run time |
| `0x00FC` | Stop refresh | 2 | W | `55 AA 5A A5` freezes the GUI (used before a flash download) |
| `0x0F00` | Variable change | 2 | R | `5A` + VP + word count of the last auto-upload |

`0x0080` is two words, `word0 = D3:D2`, `word1 = D1:D0`:

```
D0 (word1 low byte)   .7 serial CRC on   .6 buzzer/music   .5 load 22.bin at boot
                      .4 variable auto-upload   .3 touch sound   .2 standby
                      .1:0 display direction 0/90/180/270 deg
D1 (word1 high byte)  touch controller mode (read only)
D2 (word0 low byte)   touch sensitivity (read only)
D3 (word0 high byte)  write 0x5A to arm a one-shot "apply configuration"
```

Writing a configuration bit therefore means writing **both** words back, with `D3 = 0x5A`
and the read-only bytes preserved:

```
5A A5 07 82 0080 5A 00 00 30      # arm, D1=0x00, D0=0x30 (auto-upload off ... )
```

## 6. Events pushed by the display

Two independent mechanisms:

1. **Variable auto-upload** (`0x0080` bit `.4`, set at the factory). Whenever a VP changes —
   from a touch control *or from the host* — the display sends a frame shaped exactly like a
   read reply:

   ```
   5A A5 06 83 10 01 01 00 5A      # VP 0x1001 now holds 0x005A
   ```

   Recognizing them: any `0x83` frame whose VP is not the one you are currently waiting
   for. The libraries queue them as `Event(vp, words)`.

2. **Raw touch polling** via VP `0x0016` (4 words):

   ```
   5A A5 04 83 00 16 03
   <- 5A A5 0A 83 00 16 03 5A 02 02 55 00 E5
   ```

   `word0` high byte `0x5A` = coordinates are fresh, low byte = state
   (`0` release, `1` first press, `2` lift, `3` pressing); `word1` = X, `word2` = Y.
   Write `0x0000` to `0x0016` to clear the fresh flag.

Touch controls whose TP_Code starts with `0xFD` never auto-upload; `0xFE` ones follow CFG
bit `0x05.4`.

## 7. External flash and firmware update

The panel stores its project in external SPI NOR (16 MiB on this unit), in 256 KiB "slots":
slot 13 = touch config (`13.bin`), 14 = display config, 22 = initial VP values, 32 =
background image library, 48+ = icon libraries and fonts.

`0x00AA` is a 6-word command (`D11 … D0`):

| Mode | Words | Meaning |
|---|---|---|
| `5A10` | `5A10, font<<8\|start_hi, start_lo, vp, words, 0` | read external flash into VP RAM |
| `5A02` | `5A02, block, vp, delay_ms, 0, 0` | write one 32 KiB block from VP RAM |
| `5A01` | as `5A10` | read-back mode used by this library (see below) |

Notes measured on hardware:

* A 32 KiB block is staged in VP RAM first (240 bytes per `0x82` frame, typically from
  `0x8000`), then the command copies it to flash. The completion flag is `0x00AA` returning
  a value whose **high byte is no longer `0x5A`**.
* The delay field is in 1 ms units. `100 ms` is enough for a block; use **~6000 ms** when overwriting a slot the GUI currently displays and the panel redraws from a half-written library.
  With 100 ms the GUI resumes mid-write, redraws from a half-written image library and
  hangs at every boot — recovery then requires an SD card. This reproduces DWIN's own
  AllTool behaviour.
* Before writing, freeze the GUI: `5A A5 07 82 00FC 55 AA 5A A5`, then wait ~2 s.
* After the last block, reset the panel (`0x0004`).
* **Read-back uses `5A01`, not the `5A10` of the manual**, and only slots ≥ 16 can be read
  (slots 0–15 silently return stale RAM). Verified: pattern written to slot 0x3F reads back
  byte-identical.
* Write throughput is ~4 KB/s at 115200, so a 256 KiB slot takes about a minute.

Full DWIN_SET (SD card) downloads additionally carry `T5LCFG*.CFG` and an optional
`T5*.CRC`; neither can be written over UART. The CFG holds LCD timing and the touch
controller type, so it must come from (or be patched from) the panel vendor.

### Showing progress while updating

A flash download takes ~1 min per slot at 115200 and the panel is unusable meanwhile. The
libraries default to showing a notice page (generated by the compiler at page 250, built from
text widgets only so it keeps rendering while the image library is rewritten):

```
set_page(250)          -> PIC_Now == 250
write_vp(progress_vp, [pct])            # the generated page renders it as " 42 %"
stop_refresh()         # only when no progress VP is used (freezes on the notice)
```

With a progress VP the GUI is left running and each 32 KiB block pauses it through the `0x00AA`
delay field, so the percentage can advance between blocks. Note that a page with no background
image does not clear the framebuffer — the generated notice page therefore begins with a
basic-graphics fill (`0x21`) that wipes the previous frame (see `docs/data-formats.md`). Write order matters: touch (13),
display (14), init (22) and icon libraries first, image libraries last — the notice page lives
in 14.bin, so it must be valid before the background library is touched.

## 8. Pitfalls

1. **Wrong read length.** 125 words per read looks legal but times out; use ≤ 120.
2. **`0x82` needs the CRC bit consistent.** If CFG `0x05.7` is on, every frame carries a
   CRC and the panel ignores frames without one.
3. **Writing system VPs.** Overwriting `0x0000–0x00FF` (other than the documented control
   registers) can freeze the GUI or the touch panel.
4. **Auto-upload frames interleaved with replies.** Any driver that assumes "the next frame
   is my answer" breaks as soon as a button is pressed. Match on VP.
5. **Baud change is one-shot.** `0x000C` must be written with `0x5A` in the high byte *and*
   the sender must switch rate immediately; the setting is not persisted across a power cycle.
6. **Application variables in the curve area.** VP `0x1000–0x4FFF` is the curve buffer
   (2 KWords per channel, ring buffers managed by the GUI core). Widgets placed there have
   their values overwritten by curve traffic — and pushing curve samples by writing VP
   `0x1000` directly corrupts the buffer instead of adding a sample.
7. **`0x5000` on some firmware.** On the tested unit (GUI V65) VP `0x5000` is cleared at
   boot even when `22.bin` initialises it; neighbouring VPs are unaffected. Start application
   variables at `0x5001`.
8. **Page switch is asynchronous.** `PIC_Now` updates after the next refresh cycle (~20 ms);
   read it back with a small delay if you need confirmation.
