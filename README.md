# dwin-python

Python toolkit for **DWIN DGUS II / T5L** displays: serial protocol, a declarative
firmware compiler, fonts, images, charts, UART updates and FAT32 flash images.
[Русская версия](README.ru.md).

[![CI](https://github.com/softovick/dwin-python/actions/workflows/ci.yml/badge.svg)](https://github.com/softovick/dwin-python/actions/workflows/ci.yml)

## What it does

| Area | Details |
|---|---|
| Protocol | Frames `5A A5`, commands `0x80–0x87`, optional CRC-16/MODBUS, typed VP access, auto-upload events, touch polling, curves, pages, RTC, backlight, flash |
| Firmware | YAML → `DWIN_SET/`: `13.bin`, `14.bin`, `22.bin`, `T5LCFG.CFG`, image and font libraries |
| Widgets | All 28 display and 13 touch control types from the T5L manual, with every documented field; friendly aliases for the common ones |
| Fonts | TTF → CP1251 8-bit and GB2312 libraries, baseline-aligned, cell-exact; prebuilt libraries supported |
| Images | PNG/JPEG → `DGUS_3` ICL, baseline JPEG, quality ladder, T5L1/T5L2 limits, icon shrinking |
| 256 KiB slot | Second background library (`background_icl2` / `background_split`), automatic split, runtime ICL switch |
| Charts | 8 real-time curve channels, bar charts through the basic-graphics widget |
| Boot splash | optional page 0 information screen; `ui.json` tells the host which page to show after UART connects |
| Updates | UART flash writer with 32 KiB blocks: full `14.bin`, reboot, notice, keep font, redraw, per-block progress; FAT32 `.img` for a manual SD-card update |
| Demo | Bilingual RU/EN project: values, bar, two live curves, text input, system info, two background libraries |

## Install

```sh
pip install dwin-dgus              # core + compiler extras
# or from this checkout:
pip install -e ".[test]"
```

Requires Python 3.9+, `pyserial`, Pillow and PyYAML.

## Quick start

```python
from dwin import DWIN

with DWIN("COM3") as d:                 # or "/dev/ttyUSB0", or "auto"
    print(d.version(), d.resolution())
    d.write_vp(0x5001, [1234])
    d.set_page(1)
    for ev in d.poll_events(0.5):
        print(ev)
```

Compile and flash a project:

```sh
dwin build demo/project.yaml out        # out/DWIN_SET, out/ui.json, out/lang.json, previews
dwin disk  out/DWIN_SET out/firmware.img --size 64
dwin push  demo/project.yaml --port COM3
```

`dwin push` freezes the GUI, writes the full `14.bin` first, reboots the panel, shows the
notice page, writes the notice font, redraws the page with it and streams the rest,
updating the on-screen percentage after every 32 KiB block.

## Demo

```sh
python demo/build.py --image             # firmware + flash image
python demo/demo.py --port COM3          # drive values, language, curves, input
```

The demo is self-contained (YAML, TTF, backgrounds) and uses two background libraries to
exercise the 256 KiB slot workaround.

`dwin disk` skips `T5LCFG.CFG` by default: LCD timing and touch bytes are panel-specific. Use `--with-cfg` only when the project patched a vendor `libraries.cfg_base` from this panel.

## Releases

Every tag builds a GitHub Release with:

* the package/executables for this implementation;
* `firmware.img.gz` (gunzip before writing) and `DWIN_SET.zip` for the 480×320 T5L1 demo panel;
* a demo bundle (`demo/`, `ui.json`, `lang.json`).

The image contains `T5LCFG.CFG` for that demo panel. For another panel replace the CFG
with the vendor file for that exact display before writing it to SD.

## Documentation

* [Protocol](docs/en/protocol.md)
* [Binary formats](docs/en/data-formats.md)
* [YAML, fonts, images, updates, charts](docs/en/compiler.md)
* [All widgets and fields](docs/en/widgets.md)
* [UART update order and recovery](docs/en/update.md)
* [Hardware notes](docs/en/hardware.md)
* [Development](docs/en/development.md)
* Русская документация: [docs/ru](docs/ru)

## Tests

```sh
python -m pytest -q
```

The suite covers CRC/frames, every widget record, compiler output, font/image generation,
background splitting, FAT32 image structure and the UART update order.

## License

MIT OR Apache-2.0.
