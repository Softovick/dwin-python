# YAML project reference

The compiler turns one YAML file into a `DWIN_SET/` directory and two manifests:
`lang.json` (translations) and `ui.json` (page → background library). The same file is
accepted by the Python, Go and Rust implementations.

```yaml
project:
  name: demo
  screen: {width: 480, height: 320}   # UI canvas; `auto` reads VP 0x007A/0x007B
  direction: 90                       # CFG rotation, 0/90/180/270
  notice_page: 250                    # generated "updating" page, false to disable
  background_icl: 32
  background_icl2: 33                 # optional second background library
  background_split: 2                 # page ids >= 2 use background_icl2
  auto_split: false                   # or let the compiler choose the split
  icon_icl: 48
  jpeg_quality: 90
  jpeg_quality_icons: 90
  jpeg_min_quality: 60
  image_limit: t5l1                   # t5l1 (248 KiB/image) or t5l2 (760 KiB)
  version: 11103                      # one 16-bit word at version_vp
  version_vp: 0x63A0
  keep_slots: [30]                    # slots written after the notice appears, before redraw
  theme: {bg: "#0841", accent: "#07e0", track: "#2104", ink: "#ffffff"}

settings:
  baud: 115200
  auto_upload: true
  load_22: true
  touch_sound: false
  crc: false
  brightness: 100
  standby_brightness: 10
  wake_10ms: 3000

variables:                            # initial VP values, written into 22.bin
  0x5001: 0
  0x5010: "hello"

libraries:
  cfg_base: vendor/T5LCFG.CFG         # panel-specific CFG, patched, not invented
  background: {0: assets/page0.png}
  icons: {0: assets/led.png}
  fonts: {31: assets/prebuilt_font.bin}

fonts:
  - {id: 30, ttf: assets/LiberationSans-Regular.ttf, width: 14, height: 16, table: cp1251}
  - {id: 31, file: assets/font31.bin}

languages:
  default: ru
  vp_base: 0x6000
  vp_words: 40
  table:
    en: {title: "Hello"}
    ru: {title: "Привет"}

pages:
  - id: 0
    image: assets/page0.png
    touch:
      - {type: key, area: [8, 260, 150, 310], page: 1}
      - {type: inc, vp: 0x5001, area: [120, 40, 190, 70], step: 10, min: 0, max: 1000}
    display:
      - {type: text, lang: title, x: 14, y: 30, box: [14, 28, 400, 46],
         size: 14, size_y: 16, lib: 30, encode: 0, spacing: true}
      - {type: data, vp: 0x5001, x: 290, y: 40, size: 32, digits: 4}
      - {type: curve, box: [20, 50, 460, 250], channel: 0, color: "#3ba7ff",
         step: 2, y_central: 150, vd_central: 500, mul_y: 20}
```

## Page and widget rules

* `pages[].image` is the background for that page. `libraries.background` can also name
  images by page id. Every background is resized to the canvas and encoded as baseline
  JPEG.
* `display` and `touch` entries accept every type listed in `widgets.md`. The short names
  (`data`, `text`, `bar`, `curve`, `popup`, ...) are aliases for the full table names.
* Schema field names are used verbatim (`v_min`, `font_x_dots`, `tp_area`, ...). Friendly
  aliases are also accepted: `box` → `area`, `size` → font width, `size_y` → font height,
  `digits`/`decimals`, `lib`, `min`/`max`, `key`, `page`, `words`, `kb_page`.
* `lang: <key>` is a shortcut for `type: text` with the VP assigned from `languages`.
  Switching a language is then a burst of VP writes; the panel itself has no locale.
* `raw: "5A 00 FF ..."` on a widget replaces the generated description bytes. It is an
  escape hatch for a vendor-specific control whose record you already have.

## Fonts

* `ttf:` rasterises a CP1251 (or GB2312 with `table: gb2312`) 8-bit library at build time.
  `width`/`height` must equal the text widget's `size`/`size_y`; the kernel reads glyphs
  at the library stride and renders solid blocks on a mismatch.
* `file:` loads an already built library (the Go/Rust ports also accept `ttf:`).
* `file:` loads an already built library. Declare `width`/`height` for it: they are used
  for the cell check below; without them the compiler cannot know the stride.
* Build-time check: a text widget using a generated/declared library must have matching
  `size`/`size_y` (and `encode: 0` for CP1251). A foreign font in the slot is fixed by the
  full update; there is no on-panel readback/`doctor` equivalent yet.
* Half-width cells (`W == H/2`) are common but not enforced: 14x16 works on the T5L1 panel.

* Cyrillic needs `encode: 0` and a real library (`lib: 30`). Encode mode 2 (GBK) is the
  right choice for ASCII with the built-in `0#` font.

## Images and the 256 KiB slot

A flash slot is 256 KiB and one ICL library must fit one slot. Options, in order:

1. `jpeg_quality` / `jpeg_quality_icons` — quality ladder down to `jpeg_min_quality`.
2. `allow_shrink` for icons only: the encoder reduces the raster until it fits.
3. `background_icl2` + `background_split`: pages from the split id live in a second ICL.
   `page 0` is copied into both libraries because the panel repaints the current page when
   the library is switched. The host must switch VP `0x00DE` (arm `0x5A00`) and `0x00DF`
   (library id) before showing such a page; `ui.json` and `Screens.show_page()` do it.
4. `auto_split: true`: the compiler tries one library, then finds the smallest page id at
   which both libraries fit.
5. `image_limit: t5l2` for panels whose decoder accepts 760 KiB JPEGs.

`ui.json` is written next to `DWIN_SET`:

```json
{"screen": [480, 320], "direction": 90, "primary_icl": 32,
 "background_icl2": 33, "background_split": 2,
 "pages": {"0": 32, "1": 32, "2": 33, "3": 33}}
```

## Update notice and progress

`notice_page` (default 250) adds a text-only page to `14.bin`: a full-screen basic-graphics
clear, up to three text lines and a process bar bound to `notice_progress_vp`. It keeps
rendering while the image libraries are being replaced, so the user sees a percentage.

`notice_text` is CP1251 and `\n` splits up to three lines. `notice_font` names a generated
library (this is what makes a Russian title possible), `notice_size` must equal that
library's cell, `notice_dis` adds pixels between glyphs. `keep_slots` is written after the notice page
first appears and before it is redrawn with the new font (the title font lives there).

The uploader freezes the GUI, writes the full `14.bin` first, resets and waits for the
panel, then shows page 250 immediately, writes the notice font (`keep_slots`) and redraws
the page with it. It then writes `13`, `22`, other fonts and the image libraries, updating
the progress VP after every 32 KiB block. Disable
the page with `notice_page: false`. The per-block delay defaults to 20 ms; pass
`--delay 6000` only if a panel redraws from a half-written library. The library refuses to
start while VP `0x00AA` still reports a previous flash operation.

## Boot splash

`project.splash` reserves page 0 for an information screen and stores the page the host
should switch to in `ui.json`. The kernel always boots page 0, so the compiler generates
it there from a solid background and up to six text lines; project pages must start at 1.

```yaml
project:
  splash:
    work_page: 1          # existing page to show once the host connects
    title: DWIN DISPLAY
    text: "WAITING FOR THE APPLICATION\nConnect UART and start the host"
    font: 30              # optional generated CP1251 library; 0 = kernel ASCII
    size: [14, 16]
    color: "#ffffff"
    bg: "#04121f"
```

`font`/`size` must match a `fonts:` entry when non-zero. `x`, `y`, `text_vp`, `clear_vp`
and `line_gap` are optional. The splash lines are preloaded through `22_init.bin`, so the
page is complete at power-on without the host. After opening the port:

```python
from dwin.screens import Screens
Screens.load("out/ui.json").show_work_page(d)
```

The code sends `Screens.show_page(work_page)`; an application can keep the splash until
its own session is ready. This is a soft UI switch, not a panel reset. See `demo/splash.yaml`
and `demo/splash_demo.py`.

## Charts

Use a `curve` widget (type `0x20`) for live lines. The panel owns eight ring buffers at
VP `0x1000–0x4FFF`; the host pushes samples with command `0x84` (bitmask of channels):

```python
d.write_curve(0x01, [value])       # channel 0
d.write_curve(0x03, [a, b])        # channels 0 and 1 interleaved
```

For bars and arbitrary drawing, use a `graphics` widget (type `0x21`) whose command list
lives at a VP. The library helpers in `adv/charts.py` (`push`, `bars`, `clear`) write the
list. A bar chart is therefore ordinary firmware — no host-side image needed.

## Disk image

`dwin disk out/DWIN_SET out/firmware.img` writes a MBR + FAT32 image with `DWIN_SET/` in
the root. Write it to a USB stick (`dd`, balenaEtcher, Rufus in DD mode), power the display
with the stick inserted, wait for `SD Card Process... END!`, power off, remove the stick.

`T5LCFG.CFG` is **excluded by default**: LCD timing and touch-controller bytes belong to the
panel, and a CFG synthesised without `libraries.cfg_base` can leave it with wrong timings.
Include it with `--with-cfg` only when the project patched a vendor CFG taken from this
same panel. Everything except the CFG can also be updated over UART.

See [update.md](update.md) for the exact flash order and recovery from a stuck `0x00AA`.
