# DWIN DGUS II data formats

The display is data-driven: every widget is an entry in one of two binary tables that the GUI
core reads every 20 ms, plus image libraries and a small hardware config file. This document
describes those files byte by byte. Machine-readable versions of the same tables live in
`docs/kb/` (`touch_widgets.yaml`, `display_widgets.yaml`, `cfg_file.yaml`, `icl_format.yaml`,
`system_vp.yaml`); the compiler in `src/dwin/adv` implements everything here and is
byte-exact against vendor-produced files.

Contents
1. [Flash map and file names](#1-flash-map-and-file-names)
2. [13.bin — touch controls](#2-13bin--touch-controls)
3. [14.bin — display controls](#3-14bin--display-controls)
4. [22.bin — initial variable values](#4-22bin--initial-variable-values)
5. [Image libraries (.icl, "DGUS_3")](#5-image-libraries-icl-dgus_3)
6. [T5LCFG.CFG — hardware configuration](#6-t5lcfgcfg--hardware-configuration)
7. [Colours and text](#7-colours-and-text)
8. [SD-card download](#8-sd-card-download)

---

## 1. Flash map and file names

The project lives in external SPI NOR, divided into 64 slots of **256 KiB**. A file is stored
at `slot * 0x40000`; the slot number *is* the file-name number, so `32_background.icl` and
`32.icl` are the same file.

| Slot | Content | File |
|---|---|---|
| 0 | ASCII font library (factory) | `0_ascii.bin` |
| 12 | keyboard/input method | `12*.bin` |
| 13 | **touch controls** | `13*.bin` |
| 14 | **display controls** | `14*.bin` |
| 22 | **initial VP values** | `22*.bin` |
| 16–31 | fonts, WAE sounds, icon libraries | `NN*.bin` / `.icl` / `.wae` |
| 32 (also 0x10–0x3F) | **background image library** | `32*.icl` |
| 48 (also 0x10–0x3F) | icon library | `48*.icl` |
| 0xC0–0xFF | NAND expansion, 8 MiB each | — |

Sizes: 13.bin ≤ 256 KiB, 14.bin ≤ 2 MiB (256 KiB on 16 MiB parts), 22.bin = 128 KiB of words
(+4 bytes in vendor files), one image ≤ 248 KiB (T5L1) or 760 KiB (T5L2), icon ≤ 1024×1024.

## 2. 13.bin — touch controls

No header, no page index: a flat concatenation of records followed by `FF FF`. The firmware
scans the whole file, so record order only matters for equal-area overlaps.

**Record length is implied by the TP_Code at bytes 14–15.** The editor re-imports with this
table, and so does every reader here:

| TP_Code (high byte) | Record size |
|---|---|
| not `0xFE`/`0xFD` (a plain key code) | 16 bytes ("basic touch") |
| `0xFE00` / `0xFD00` data input | 64 |
| `0xFE01` popup menu | 48 |
| `0xFE02` incremental adjust | 32 |
| `0xFE03` drag adjust | 32 |
| `0xFE04` RTC input | 48 |
| `0xFE05` return key code | 32 |
| `0xFE06` text input (ASCII or GBK, distinguished by byte 0x3F = `0x02`) | 64 |
| `0xFE07` parameter config | 32 |
| `0xFE08` synchronised data return | 48 |
| `0xFE09` rotation adjust | 48 |
| `0xFE0A` sliding adjust | 32 |
| `0xFE0B` page sliding | 32 |
| `0xFE0C` slide icon select | 32 |
| `0xFE0D` bit button | 32 |

`0xFE..` = may auto-upload the changed value; `0xFD..` = never.

### Common 16-byte header

| Off | Sz | Field |
|---|---|---|
| 0x00 | 2 | `Pic_ID` — page id (bits 0–9; bits 10+ carry an audio id) |
| 0x02 | 8 | `TP_Area`: Xs, Ys, Xe, Ye (BE16 each) |
| 0x0A | 2 | `Pic_Next` — page to switch to, `0xFF00` = none |
| 0x0C | 2 | `Pic_On` — page holding the pressed-state image, `0xFF00` = none |
| 0x0E | 2 | `TP_Code` — see table above |

### Records the compiler emits

`basic touch` (16 B) — TP_Code is the key code, everything else is the common header.

`return key code 0xFE05` (32 B), offsets from 0x10: `0xFE`, VP(2), VP_Mode(1:
0=word, 1=VP_H, 2=VP_L, 0x10–0x1F=write bit), Key_Code(2), Hold_Time(1, 100 ms units).

`data input 0xFE00` (64 B): `0xFE`, VP(2), V_Type(1: 0=i16,1=i32,2=VP_H,3=VP_L,4=i64,5=f32),
N_Int(1), N_Dot(1), cursor (x,y)(4), colour(2), Lib_ID(1), Font_Hor(1), cursor colour(1),
hide flag(1), `0xFE`, KB_Source(1), PIC_KB(2), keyboard area (8), keyboard position (4),
`0xFE`, Limits_En(1: 0xFF), V_min(i32), V_max(i32), Return_Set(1), Return_VP(2),
Return_Data(2), Layer_Gama(1).

`incremental adjust 0xFE02` (32 B): `0xFE`, VP(2), VP_Mode(1), Adj_Mode(1: 0 = down),
Return_Mode(1: 0 = clamp), step(2), min(2), max(2), Key_Mode(1: 1 = once), Key_Delay(1).

`bit button 0xFE0D` (32 B): `0xFE`, VP(2), Bit_Pos(1: 0–15), Adj_Mode(1: 0 clear, 1 set,
2 toggle, 3 momentary).

`page sliding 0xFE0B` (32 B): `0xFE`, Pic_Prev(1), Pic_Next(1), Pic_Area(1), speed(1),
distance(2), flags(1: bit7 = vertical).

Complete tables for all 13 control types: `docs/kb/touch_widgets.yaml`.

## 3. 14.bin — display controls

Two layouts exist. DGUS V7.65 writes the **indexed** one, and it is what modern firmware reads:

```
0x0000  16 B    14 'DGUS_2' 10   + u16 max_page (BE) + 6 zero bytes
0x0010  4*4092  per page id i: [count u8][offset u24 BE] absolute file offset
0x4000  ...     records, 32 bytes each, page by page, no gaps
end     32 x FF tail
```

Pages without controls keep `count = 0` and repeat the running offset. More than 255 controls
per page is an error; page ids must be < 4092. The legacy layout (fixed 2/4/8 KiB per page,
64/128/255 controls) is only produced by older tooling.

### Record (32 bytes)

| Off | Sz | Field |
|---|---|---|
| 0x00 | 1 | `0x5A` (`0x5F` for popup-layer variants) |
| 0x01 | 1 | type code |
| 0x02 | 2 | `*SP` description pointer, `0xFFFF` = none |
| 0x04 | 2 | `Len_Dsc` — words of the description copied to `*SP` |
| 0x06 | 2 | `*VP` (usually; see per-type tables) |
| 0x08 | … | description |

The description starts at **0x06**, i.e. the VP is its first word.

### Type codes

`0x00` variable icon · `0x01` animation icon · `0x02` slider · `0x03` artistic variable ·
`0x04` image animation · `0x05` icon rotation · `0x06` bit icon · `0x07` icon page transition ·
`0x08` icon overlay · `0x09` batch icons · `0x10` **data variable** · `0x11` **text** ·
`0x12` RTC text (VP=0) or analog clock (VP=1) · `0x13` HEX data · `0x14` text scroll ·
`0x15` data window · `0x16` DGUS II text · `0x17` roller · `0x18` GTF font · `0x20`
**real-time curve** · `0x21` basic graphics · `0x23` **process bar** · `0x24` zone scrolling ·
`0x25` QR code · `0x26` area brightness · `0x30` data transmit · `0x31` video/camera.

### Frequently used descriptions

`0x00 variable icon` (Len 0x0A): VP, X, Y, V_Min, V_Max, Icon_Min, Icon_Max, Icon_Lib,
Mode (0 = transparent), Layer_Mode, ICON_Gamma, PIC_Gamma, Filter_Set.

`0x10 data variable` (Len 0x0D): VP, X, Y, colour(2), Lib_ID, font size, flags
(`bit7` spacing, `bit6` show leading zeros, bits 0–5 alignment), integer digits, decimal
digits, var type (0 i16, 1 i32, 2 VP_H, 3 VP_L, 4 i64, 5 u16, 6 u32, 7 f32, 8 f64),
unit length, unit string (≤ 11 bytes).

`0x11 text` (Len 0x0D): VP, X, Y, colour, box (Xs, Ys, Xe, Ye), text length in bytes,
Font0_ID, Font1_ID, font x-dots, font y-dots, `encode | HAlign<<5 | VAlign<<4 | adjust<<7`,
horizontal spacing, vertical spacing. **`encode` must be 2 (GBK) to render ASCII with the
built-in `0#` font**; mode 0 (8-bit) needs a custom single-byte library and draws blocks or
fragments against font 0 (measured).

Library selection (MAN §text control): in encode modes **0 (8-bit) and 5 (UNICODE) every glyph
is fetched through `Font1_ID` and `Font0_ID` must be 0**; in modes 1–4 single-byte ASCII comes
from `Font0_ID` at `Font_X/2` px and double-byte glyphs from `Font1_ID`. Putting the library id
in `Font0_ID` while using mode 0 is the classic bug: the widget silently falls back to the
factory font. `adjust` bit 7 = 1 switches off the kernel's automatic spacing, which otherwise
trims each glyph's blank columns — the reason a fixed-pitch line renders as `UPDATI NG`.

`0x20 real-time curve` (Len 0x0B): Move_Dir, flags(bit7 dots-only, bit6 colour from VP),
window (Xs, Ys, Xe, Ye), Y_Central, VD_Central, colour, MUL_Y (1/256), CHANNEL, Dis_HOR,
Pixel_Scale. **No VP field** — samples go to the curve buffers in VP 0x1000–0x4FFF
(2 KWords per channel) through command `0x84`.

`0x23 process bar` (Len 0x0D): VP, Xs, Ys, Xe, Ye, border colour, foreground, background,
V_Max, V_Min, mode(bit7 = report percent to VP_RT), direction (0 right, 1 left, 2 up, 3 down),
data type, VP_RT.

`0x12 RTC text` (Len 0x0D): VP = `0x0000` selects text mode, X, Y, colour, lib/spacing,
font width, then a format string of up to 16 characters made of DWIN field codes:
`Y` year, `M` month, `D` day, `H` hour, `Q` minute, `S` second, `W` weekday, terminated by
`0x00`. `"Y-M-D H:Q:S"` renders `2026-11-01 13:41:25` (the firmware puts a leading space in
front of the seconds field — cosmetic quirk of this kernel).

All 28 types: `docs/kb/display_widgets.yaml`.

## 4. 22.bin — initial variable values

A flat byte array: the word at VP *n* is stored at **byte offset `n * 2`**, big-endian.
Vendor files are 128 KiB + 4 bytes and mostly zeros. It is only applied at power-up when
CFG bit `0x05.5` is set.

## 5. Image libraries (.icl, "DGUS_3")

```
0x00  6 B   "DGUS_3"
0x06  2 B   CRC-16/MODBUS over bytes[8:], little-endian
0x08  4 B   file size - 8
0x0C  1 B   index entry size = 4
0x0D  2 B   highest image id
0x0F  1 B   crypto flag (0)
0x10  (max_id+1) * 4 B   absolute file offset of each image, 0 = absent
body        images in ascending id order
```

Each image is a 10-byte header followed by the JPEG:

```
>H  width
>H  height
>H  header_len  — bytes from SOI through the end of the SOS segment
>I  data_len    — remaining bytes (entropy data, EOI and padding)
```

Two transformations are applied to the JPEG before storing:

1. The SOS segment length is increased by 0–3 bytes and those bytes are filled with `0xFF`,
   so that the start of the scan data lands on a 4-byte boundary inside the image block
   (`(header_len + 10) % 4 == 0`).
2. The end is padded with `0x00` so that `(jpeg_len + 10) % 4 == 0`, then 8 more `0x00`
   bytes are appended.

The JPEG must be **baseline** (SOF0); progressive is rejected. Restoring a stored image means
deleting the inflated SOS bytes, fixing the length field and cutting at the last `FF D9`.

The compiler's writer reproduces vendor `.icl` files **byte for byte**, so encoder settings
(quality, 4:4:4 subsampling) do not affect validity — only size and look.

Legacy `.ico` libraries used a 4 KiB directory of 16-byte records with JFIF data starting at
0x1000; `< 16` slot reads are also impossible over UART, so older projects must be handled
through SD-card downloads.

### Generated notice page

A page whose id has no image in the background library does **not** clear the framebuffer:
the display keeps the previous frame and draws the page's widgets on top. That is why the
generated notice page starts with a **basic-graphics widget (type `0x21`)** whose command list
fills the whole screen with a solid colour — it is independent of the image library, so it also
works while `32.icl` is being rewritten.

The command list lives in VP RAM (default `0x5F20`) and is part of `22.bin`:
`0004 0001 0000 0000 <xe> <ye> <colour> FF00` = "fill rectangle, 1 rect, whole screen".

The compiler can append a page (default id 250) used as an "updating, do not touch" screen.
It holds only text and a bar — no image — so it keeps rendering while the background library
is being replaced: a text widget bound to a label VP initialised through `22.bin`, a data
widget and a process bar bound to the progress VP.

## 6. T5LCFG.CFG — hardware configuration

This file is consumed by the SD-card bootloader, not by the project, and **cannot be written
over UART**. Vendor files are 46–48 bytes (the table below may be truncated after the last
used byte).

| Off | Field |
|---|---|
| 0x00 | `"T5LC1"` |
| 0x05 | flags: `.7` UART CRC, `.6` music instead of buzzer, `.5` load 22.bin, `.4` variable auto-upload, `.3` touch sound, `.2` standby backlight, `.1:0` direction (0/90/180/270) |
| 0x06 | system config 1 (NAND, flash erase, ADC resolution, OS encryption) |
| 0x07 | WAE sound file id (0–0x3F) |
| 0x08 | **background image library id** (`0x20` = 32.icl) |
| 0x09 | touch report rate = 400 Hz / value |
| 0x0A | UART baud divisor = 3 225 600 / baud (115200 → `0x001C`) |
| 0x0C | normal backlight 0–100 |
| 0x0D | standby backlight 0–100 |
| 0x0E | wake-up time after standby, 10 ms units |
| 0x10 | `0x5AA5` = apply LCD timing block that follows |
| 0x12–0x1E | PCLK phase/divider, H_W/H_S/H_D/H_E, V_W/V_S/V_D/V_E, TCON select |
| 0x20 | `0x5A` = apply touch block |
| 0x21 | touch controller: high nibble `0x0*` 4-wire resistive, `0x1*` GT911/GT9271, `0x2*` ILI9881H, `0x3*`/`0x4*` ILI2117/2130, `0x5*` BL8825, `0x6*` GSL1680, `0x7*` CST340, `0x8*` ILI231x, `0xF*` 5-wire |
| 0x22 | touch sensitivity (0–0x1F, `0xFF` = hardware default) |
| 0x23 | touch frequency (0 = hopping) |
| 0x24–0x26 | clock output enable/divider |
| 0x27–0x2D | buzzer: enable, divider1 (0x6E), divider2 (0x0BB8), duty (0x00F0), time |
| 0x2E | `0x5A` = apply power-on init file id |
| 0x2F | init file id (default 22) |
| 0x30 | `0x5A` = apply system clock trim |

`T5*.CRC` (optional) is a CRC32 container over the OS code and every font/library slot; it is
described in `docs/kb/cfg_file.yaml`.

Because the LCD timing block and the touch-controller type are panel-specific, the compiler
patches a vendor CFG (`libraries.cfg_base` in the project file) instead of inventing those
bytes.

## 7. Colours and text

* Colours are **RGB565**: `0xF800` red, `0x07E0` green, `0x001F` blue, `0xFFFF` white.
  The compiler accepts `#RRGGBB` and converts.
* Text uses the built-in `0#` ASCII font (sizes 4×8 … 64×128) unless a font library id is
  given. Encodings: 0 = 8-bit, 1 = GB2312, 2 = GBK, 3 = BIG5, 4 = SJIS, 5 = UNICODE.
* **Cyrillic (Russian).** The factory `0#` font is ASCII-only, so Russian needs a generated
  library. Verified on a 480×320 panel: build a CP1251 8-bit library, upload it to a font slot
  and point the widget at it with `encode: 0`:

  ```yaml
  fonts:
    - {id: 30, ttf: assets/LiberationSans-Regular.ttf, width: 14, height: 16}
  # text widget:
  - {type: text, vp: 0x5070, size: 14, size_y: 16, lib: 30, encode: 0, ...}
  ```

  * the library is a flat array of 256 glyphs of `ceil(w/8)*h` bytes, index = the CP1251 byte,
    so the string in `22.bin` is CP1251, not UTF-8;
  * `width` is the glyph **advance**: keep it close to the ink width (14 px for 16 px caps).
    Declaring 16 px leaves visible gaps between letters;
  * every glyph shares one baseline derived from the font ascent — centring each glyph by its
    own ink box makes б/д/й sit at different heights;
  * the rasteriser picks the largest pixel size whose `ascent+descent` fits the cell height,
    otherwise descenders are clipped;
  * the widget's `size`/`size_y` must equal the library cell **exactly**, else the kernel reads
    glyph bytes at the wrong stride and draws solid blocks.
  * a prebuilt library can be referenced with `file:` instead of `ttf:` — that is the form the Go
    and Rust compilers accept, as they carry no font rasteriser.
* **One project, any panel.** `project.screen` is the design space the coordinates were
  written in; `-screen WxH` on the compiler (`--screen` for `demo/build.sh`, `--size` for
  the asset generator) builds the same layout for another canvas. Only `x`/`y`/`area`/`box`
  scale — font cells, `digits` and curve `mul_y` stay as written. The manifest gains
  `screen: [w, h]` and the runtime refuses a panel of another size (orientation ignored)
  unless `--force-update`.
* **Theme.** The only screen the compiler paints itself is the update-notice page, so its
  colours come from `project.theme`: `bg` (full-screen fill), `accent` (progress bar fill),
  `track` (bar trough) and `ink` (title and percentage). Defaults are the stock look —
  `#0841`-equivalent near-black blue, green bar, white text. Extra keys in the same block
  (`logo`, `font`, `dim`, `button` …) are ignored by the compiler and are free for the
  application's own asset scripts; `dwin.adv.theme.DEFAULT` holds the matching drawing
  palette and `dwin.adv.theme.load()` merges a project's block over it. Nothing
  theme-specific lives in a library: `examples/rbtk/demo_rbtk.yaml` is one such theme.
* **Update notice page.** `notice_page: 250` generates a page made only of text widgets and a
  bar, so it keeps rendering while the image libraries are being rewritten. `notice_text`
  (CP1251, `\n` splits it into up to 3 lines, each with its own VP `notice_text_vp + i*0x20`),
  `notice_font` (a generated library — this is what makes the title Russian), `notice_size`
  (must match that library's cell, checked at build time), `notice_dis` (extra px between
  glyphs) and `keep_slots: [30]` (the notice page is shown first, then the uploader writes
  that slot and redraws the page: a panel that never ran the project holds another project's
  font there, which renders Cyrillic as boxes, and rewriting under a live page would blank
  its own title — measured on an Orange Pi 3B + 800x480 T5L panel).
* **Notice-page geometry, and two things the kernel does not do.** Widgets are drawn in
  record order and a process bar fills its box opaquely, so the percentage is emitted *after*
  the bar and kept ~48 px below it — otherwise the number disappears behind the frame
  (hardware-verified: the bar showed, the percentage did not). Centring is not left to the
  kernel either: `h_align="center"` for a text widget lands off-centre on this firmware, and
  the kernel advances by each glyph's trimmed ink rather than by `Font_X`, so the compiler
  computes `x = (w - width) // 2` from the glyph ink of the actual library (`fonts.text_width`).
  For a data widget `align="center"` is off too, hence the computed x and left alignment.

### Other screen sizes

The compiler only needs the logical canvas; every widget, page, background and the generated
notice page are laid out from it. Getting the size right has three legs:

* `screen: {width, height}` is the **UI canvas**, i.e. the panel's native size after the
  `direction` rotation. A 320×480 portrait panel with `direction: 90` runs a **480×320** canvas
  (this demo). An 800×480 panel with `direction: 0` uses 800×480.
* `screen: {width: auto, height: auto}` plus `--detect` asks the panel itself: the native size
  is readable at VP `0x007A` (LCD_HOR) / `0x007B` (LCD_VER) — verified on hardware, and the same
  helper exists in the Go and Rust clients (`Resolution()` / `resolution()`).
* A mismatch is caught at build time: `Project` compares the canvas with the connected panel and
  with the vendor CFG's native resolution (`libraries.cfg_base`, bytes `0x16`/`0x1B`) and raises
  instead of producing a project that renders half off-screen.

No CFG base is needed for a different panel: `T5LCFG.CFG` only patches settings (baud, direction,
backlight, init file), so the panel keeps its factory LCD timing. Background art, however, is
rasterised at the canvas size: `python demo/make_assets.py --size 800x480` (without
`--size` the script takes `screen` from `demo_adv.yaml`).

## 8. SD-card download

1. Format a 4 KiB-sector, FAT32 SD card ≤ 32 GB.
2. Create `DWIN_SET/` in the root and put `13*.bin`, `14*.bin`, `22*.bin`, `32*.icl`,
   `48*.icl`, `T5LCFG*.CFG` (and fonts/sounds) in it.
3. Power the display off, insert the card, power on. The bootloader flashes the files.
4. When it reports `SD Card Process... END!`, power off, remove the card, power on.

UART cannot deliver the CFG, so a full re-flash still needs one SD-card pass; afterwards the
project files can be replaced over UART (see `docs/protocol.md` §7).
