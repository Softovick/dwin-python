# Development

## Layout

```
src/dwin/                 protocol, transport, client, values, discovery, screens
src/dwin/adv/             YAML compiler: spec, records, display, touch, ICL, fonts, cfg,
                          build, image, charts, disk, preview
src/dwin/spec/widgets.json  field tables for all 28+13 controls
demo/                     standalone project, assets, runtime
examples/                 small scripts for each feature
tests/                    pytest suite (no hardware needed)
docs/                     technical documentation, English and Russian
```

## Commands

```sh
pip install -e ".[test]"
python -m pytest -q
python demo/build.py --image
python demo/demo.py --port COM3
dwin build demo/project.yaml out
dwin disk  out/DWIN_SET out/firmware.img --size 64
dwin push  demo/project.yaml --port COM3
```

## Adding or changing a widget

1. Update `src/dwin/spec/widgets.json` (offsets, length, kind).
2. Add a friendly alias or a computed field in `adv/record.py` if needed.
3. Add a test that checks the record length and the interesting bytes.
4. Rebuild the demo and verify on hardware.

All three implementations share the same `widgets.json` schema, so a new control is added
once and ported mechanically.

## Byte-exactness

`display.py` / `touch.py` contain the hand-written constructors used by the demo. The
generic packer in `record.py` reads the same tables; `tests/test_widgets.py` keeps the two
paths byte-identical for the common widgets. The Go and Rust ports are expected to produce
the same `13.bin`, `14.bin`, `22.bin`, `T5LCFG.CFG` and font libraries; only the JPEG
encoder may differ (any valid baseline JPEG is accepted).

## Hardware

The reference panel is a 320×480 T5L1 with `GUI V65 / OS V22`, running a 480×320 canvas
with `direction: 90`, on `COM3`/`/dev/ttyUSB0` at 115200. Measured quirks are listed in
`hardware.md` and in the protocol document. Keep the update notice page test on real
hardware: a panel without a visible progress screen is a bug.
