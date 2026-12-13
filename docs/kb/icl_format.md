# DWIN image libraries: `.ICL`, legacy `.ICO`, font `.BIN/.HZK/.DZK`, `.UIC`

Knowledge base entry for the on-disk containers that the T5L DGUS II flash holds.
Sources: `the DWIN T5L DGUS II Application Development Guide v2.8` (cited as **V2.8**), `the T5F0 DGUS II Application Guide 6.5`
(**6.5**), `the DGUS Development Guide V4.0 (2014)` (**V4.0**), plus reverse-engineering of the vendor
tools and open-source readers (see *Sources researched*).

## Evidence legend

| Tag | Meaning |
|---|---|
| **DOC** | Stated in one of the three DWIN manuals. Line numbers given. |
| **INF** | Not in the manuals. Taken from independent ICL container observations and a working open-source reader-writer. Believed correct, not confirmed against a real `.ICL`. |
| **UNK** | Unknown. Nothing in the manuals; no public implementation found. |

Everything in this file is ground truth only if tagged DOC; treat INF as a hypothesis to be
validated with one real file (procedure in [§7](#7-reverse-engineering-plan)).

> Note on `0x800000`: that string does **not** occur in any of the three manuals. The only
> numeric layering that exists is 256 KB sectors and 32 KB serial-update blocks (§1).

---

## 1. Flash layout and file ID → address (DOC)

- The NOR flash is split into **fixed 256 KB subspaces**; the *file ID* is the subspace index:
  "The 16 MB Flash memory is divided into 64 fixed 256 KB subspaces, and the file ID ranges from
  0 to 63" (V2.8:575-577).
- Font/other BIN: IDs 0-47. Background + icon ICL: IDs 16-63. **The two ranges overlap**, so the
  user must avoid collisions (V2.8:577-582).
- Address of a file = `ID * 0x40000`. A file occupies `ceil(size / 256 KiB)` consecutive
  subspaces, so the *next* file ID must be advanced by that count (V2.8:1030-1036, 3323-3331):
  > Font position calculation: "x" file size*1024/256=N (occupies several 256KB subspaces) … the
  > "x" file occupies 6 spaces …
- Serial (0xAA) download addresses the same flash in **32 KB blocks**: `block = ID * 8`, i.e.
  `32*256/32 = 256 = 0x0100` is the first packet of `32.ICL` (V2.8:2674-2689).
- NAND expansion: IDs `0xC0-0xFF`, 8 MB each (V2.8:880-883).
- SD card must be FAT32 with **4 KB sectors/clusters** (V2.8:585-586, 6.5:1789).
- For multi-flash products: "one ICL data is saved in one Flash", i.e. **a single ICL must not
  straddle a 16 MB (0x1000000) boundary** (V2.8:843-844, 6.5:1767-1769).

| File | Naming | Notes |
|---|---|---|
| Background / icon images | `ID[_name].ICL` | "Must be a ICL file in DGUSIII format"; kernel ≥ DGUS2 V4.0 needs DGUS software ≥ V7.623 (V2.8:842-847, 6.5:1766-1779) |
| Fonts | `ID[_name].BIN/.DZK/.HZK/.GTF` | IDs 0-47 (V2.8:830-831) |
| UI configuration module | `ID[_name].UIC` | module ID 0x0000-0xFFFF, **32 KB** each (V2.8:851-856, 6.5:1783-1788) |
| HW config | `T5LCFG*.CFG` | — |
| Music | `ID[_name].WAE` | — |

---

## 2. Background ICL selection from the CFG file (DOC)

- CFG byte **0x08 = background ICL ID**, valid range `0x10-0x3F` (16-63). Writing `0x20` makes the
  kernel read `32.ICL` (V2.8:1112-1113, 1477, 900-916).
  > If you name background image ICL as 32.ICL, you need to write 0x20 in the 0x08 address of the
  > CFG file … If the CFG file is empty, the screen will be black (with a weak backlight).
- Runtime override: register **0x00DE** (2 words) switches the background ICL at runtime —
  `D3=0x5A` enables, `D1:D0 = ICL file ID` (V2.8:3274-3312). Used for multi-language image sets.
  Measured on an 800×480 T5L panel (firmware 11127, 2026-11-12): write `0x5A00` to
  `0x00DE`, write the ID to `0x00DF`, then `SetPage`; both libraries 32 (pages 0–6) and
  35 (7–19) render normally after a cold boot and a UART update.
- Icon libraries are *not* selected by a global CFG byte: each icon-bearing control carries its own
  `ICON_Lib` / `Icon_Lib` byte (`0x00` = "use the background icon library", V2.8:6318-6320).
- Picture-replace feature: CFG 0x33 holds `ICL_ID` of the replacement-picture ICL; `0x00` = off
  (V2.8:1264-1275).
- Contrast: 0xDE/0xDF path "no longer supports" power-on specification — the power-on default is
  still CFG 0x08 (V2.8:3298-3299).

Default page after boot is **image 0 of the background ICL** (V2.8:905-906).

---

## 3. `.ICL` — the "DGUS III" / `DGUS_3` container

### 3.1 What the manuals actually say (DOC) — this is *all* of it

| Fact | Ref |
|---|---|
| ICL is required: "the T5L screen cannot read JPEG pictures directly, it is necessary to make pictures and icons into ICL files" | V2.8:1857-1859, 775 |
| "Must be a ICL file in DGUSIII format" | V2.8:843, 6.5:1767 |
| Source images: JPEG, BMP or PNG, 24-bit, same resolution as the panel | V2.8:900-903 |
| Images are named `00_boot, 01_function, …`; page *n* of the ICL = image *n* | V2.8:905-906 |
| Per-image size limit, T5L1 **248 KB** / T5L2 **760 KB** | V2.8:584-586 |
| Same limit restated as "should not exceed 256 KB" / "less than 768 KB", and FAQ "256 KB / 768 KB" | V2.8:917-918, 10697-10701 |
| Icon library images ≤ 1024×1024 (larger are downscaled) | V2.8:926-927 |
| Too large ⇒ lower the JPEG quality percentage; "If scattered dots are displayed … select the image type 4:4:4" | V2.8:919-924 |
| Must be generated by DGUS ≥ V7.623 | V2.8:846-847 |
| One ICL must fit inside a single flash | V2.8:843-844 |

The manuals contain **no** header, magic, index or offset description. The number 248/760 KB vs
256/768 KB is the reconciled size of the *stored block* including its 10-byte header (§3.4).

### 3.2 Container layout (`DGUS_3`) — INF

Reverse-engineered from `ICLGenerator.dll` (the authoritative writer shipped with DGUS V7.651) and
re-implemented in `edward1987/opendgus`. **All multi-byte fields are big-endian.**

File header — 16 bytes:

| Off | Len | Field | Value |
|---|---|---|---|
| 0x00 | 6 | magic | `44 47 55 53 5F 33` = `"DGUS_3"` |
| 0x06 | 2 | `crc` | CRC-16/MODBUS (poly 0xA001 reflected, init 0xFFFF) over **bytes 8..EOF**, stored little-endian |
| 0x08 | 4 | `length` | ICLGenerator writes `file_size - 8`; legacy writers write `4096 + data_len - 8` (a bug) |
| 0x0C | 1 | `entry_size` | always `4`; readers reject any other value |
| 0x0D | 2 | `max_id` | highest image ID present |
| 0x0F | 1 | `crypto` | 0 in every known writer |

Index table — starts at 0x10, `max_id + 1` entries of **u32 absolute file offset**; entry for image
*i* is at `0x10 + 4*i`; `0` = image absent. The table is *not* sector aligned; ICLGenerator places
image data immediately after it (offset `16 + 4*(max_id+1)`, always 4-aligned).

Image block:

| Off (relative) | Len | Field |
|---|---|---|
| 0x00 | 2 | `width` (copied from SOF0) |
| 0x02 | 2 | `height` |
| 0x04 | 2 | `header_len` — JPEG bytes from SOI through the end of the (padded) SOS segment |
| 0x06 | 4 | `data_len` — remaining bytes (entropy data + EOI + pad + 8 zero bytes) |
| 0x0A | header_len | JPEG header part (`FFD8 … FFDA` + scan header) |
| … | data_len | scan/entropy data part |

So the maximum stored size a decoder must handle is `10 + header_len + data_len`.

**JPEG massaging on write** (this is why the limits are "248 KB − 10"):

1. Must start `FFD8` and contain **`FFC0` (baseline SOF0)** — progressive/extended are rejected and
   re-encoded.
2. The first `FFFE` COM segment is stripped.
3. Size checked against 253 942 B (T5L1) / 778 230 B (T5L2) — exactly 248 KiB−10 and 760 KiB−10.
4. Zero bytes are inserted at the end of the SOS segment (its length field is grown) so that
   `(block_off + 10 + header_len) % 4 == 0` — the entropy data starts **4-byte aligned**. The
   legacy writer inserts `0xFF` here instead of `0x00`.
5. Zeros appended so `(10 + len) % 4 == 0`, then **8 more zero bytes**.

To decode, a reader must undo step 4: find the last `FFDA` in the header part, reset its length to
`6 + 2*Ns` (12 for 3-component), and drop the inserted bytes. **The stored JPEG is not decodable by
libjpeg as-is** (bogus SOS length); the T5L hardware decoder evidently ignores it.

**Alignment summary**: 4-byte alignment only. Neither 512-byte nor 4 KB alignment is used inside an
ICL; the *file* is aligned because flash subspaces are 256 KB (§1).

**Legacy 32 KB variant**: `BizDraw.Utils/ICL.cs`, `Movie2ICL`, `Excel2ICL` pad the index area so the
data starts at **0x8000** (max 8188 images for a 4-byte index) and insert zeros so that no image
crosses a 16 MB flash boundary (`addr>>24` changes). ICLGenerator does not do the boundary padding.

**Image ID assignment**: sequential `0..N-1` in **natural sort order of the file names in the
source folder** — one ICL per folder, named after the folder, then renamed to `NN_name.icl` by the
user. IDs are *not* taken from the leading digits of the file names. Max 65 536 images.

### 3.3 Image encoding (INF)

- libjpeg-turbo, always decode + re-encode (even JPEG input), quality **75** default, **4:2:0**
  default, **4:4:4** selectable — matching the manual's "choose 4:4:4 if you see scattered dots".
- On overflow: retry at q−5, q−10, … ≥ 1.
- Images with transparency: flattened, then stored at quality 100 / 4:4:4. The transparent colour is
  a "rare" key colour chosen from per-channel histograms, and **pixel (0,0) is forced to the key
  colour** — the firmware's transparency key is most likely the icon's (0,0) pixel.
  Measured on a T5L panel (check banners, 2026-11-05): the key is the icon's (0,0) pixel —
  an opaque full-rectangle icon whose (0,0) matches its fill colour renders the fill transparent
  (only text visible). Full-rectangle icons must keep a strip of an invisible key colour
  (black on the dark UI) over the fill.

### 3.4 Why the manual says both 248 KB and 256 KB (INF)

`10 + 253 942 = 253 952 = 248 KiB` — the block is exactly 248 KiB, leaving `256 KiB − 248 KiB =
8 KiB` for the index, i.e. at most 2048 images in a file that fills its whole 256 KB subspace.
The 256 KB figure in §3.3.2.1 is the sector, the 248 KB figure in §2.5 is the stored image.

---

## 4. Legacy `.ICO` icon library (pre-T5L DGUS II) — INF

The manuals only say icons are "generated by DWIN Toolbox" with header string `"DWICON"` (V4.0:674-676)
and that 12/13/14/22/23 are fixed IDs (V4.0:404-410). The container itself is documented by the
open-source `b-pub/dwin-ico-tools`:

- 4 KB directory at 0x0000, **16-byte records, big-endian, up to 256 entries**:
  `width(2) height(2) offset(4) len(3) 5×zero`.
- Image *i* data at the offset in record *i*: a bare JFIF (`FFD8 … FFD9`).
- First data offset = 0x1000.
- Earlier/other variant (`DW_ICON.exe`): raw RGB565 big-endian pixels, 6-byte index entries at
  `id*6`, data starting at 0x40000, max ID 43689.

T5L/DGUS II (V4.0+) does **not** load `.ICO` for T5L — only `.ICL`.

---

## 5. Font libraries `.BIN` / `.DZK` / `.HZK` / `.GTF`

### Documented (DOC)

- Supported encodings: 8-bit, ASCII, GBK, GB2312, UNICODE (V2.8:945-950).
- A factory **0# ASCII library** is pre-installed, dot matrix 4×8 … 64×128 (V2.8:945-947, 5116).
- Font files are `ID[_name].BIN|DZK|HZK|GTF`, IDs 0-47, one 256 KB subspace each (V2.8:830-831, 933).
- Text controls carry a font ID (`Font0_ID` for ASCII, `Font1_ID` for the multibyte set) and a
  `Font_X_Dots`/`Font_Y_Dots` size; Y dots must be even (V2.8:5463-5492, 7396).
- GTF icon font (chapter 7.20): key values 0x01-0xFF map to icon rectangles, file ID 0-63.

### Inferred (INF)

- `.BIN`, `.DZK`, `.HZK` are **the same raw glyph matrix with no header**; only the extension differs.
- Glyph = `ceil(W/8) * H` bytes, row-major, **MSB = leftmost pixel**, 1 = ink; glyph *n* at
  `n * glyph_bytes`.
- **`W` is not always `Font_X_Dots`.** Some panel revisions take the glyph pitch from
  `H/2`, the way the factory 0# ASCII library is built (always `W × 2W`); the widget's
  `Font_X_Dots` only positions the first glyph. Measured 2026-11-16 on an 800×480 T5L panel
  (`GUI V65`, Orange Pi 3B): a CP1251 library rasterised `18×28` read back at a 56-byte
  stride instead of 84, so every letter of `УСТРОЙСТВО` came out as horizontal stripes
  while ASCII digits stayed clean (they live in the kernel 0# font). **Build every cell
  with `W = H/2`** — then `ceil(W/8)*H == ceil(H/2/8)*H` on both schemes and one file
  renders everywhere. A compact cell is narrower than most faces' advance, so a glyph wider
  than its cell must be **scaled, not clipped**: clipping at the centred offset loses whole
  strokes.
- Glyph index by encoding mode: `0` = byte value (256 glyphs); `1` = GB2312
  `(hi-0xA1)*94 + (lo-0xA1)`; `2` = GBK `(hi-0x81)*190 + (lo-0x40 | lo-0x41)`; `3` = BIG5; `4` = SJIS;
  `5` = UNICODE = UTF-16 code unit (65 536 glyphs).
- 0# ASCII library: consecutive blocks for W = 4…64, each 128 chars of `W × 2W`; block for width W at
  `Σ_{k=4}^{W-1} 128·2k·ceil(k/8)`; total 3 082 752 B (12 sectors).
- 4-bit grey antialiased Unicode font ("DGUS_2", `UnicodeGrayFont.exe`, `*.bin`, kernel V45+):
  256-byte header (`"DGUS_2\0\0"`, u32 size, `1`, u16 `glyph_count+3`, `01 04 80 00 04`,
  max width, max height, `1`), then 65 536×5-byte index at 256, glyph data at 327 936.
  Index entry = `[width][u32 addr|0xF0000000]`, all-zero = missing glyph.
- `.GTF`: format **UNKNOWN** (tool not public).

---

## 6. `.UIC` configuration module — mostly UNKNOWN

### Documented (DOC) — all of it

- `Configuration module ID + (optional) filename. UIC`, module ID `0x0000-0xFFFF`, **each ID is one
  32 KB block** of memory (V2.8:851-856, 6.5:1783-1788).
- Contents: "CRC status, baud rate modification, touch panel sound control, touch upload mode,
  display direction, etc." — i.e. the same settings family as the CFG file (V2.8:857-859).
- With multi-flash expansion, one module must stay inside a single flash (V2.8:855-856, 6.5:1787-1788).
- Feature list: "Support pre-installed configuration module development mode" (V2.8:551).
- Contrast CFG: it is `T5LCFG*.CFG` named by file, **not** by ID.

### UNK

- Magic/header: unknown.
- Whether a UIC *is* simply a wrapper for a 32 KB control/variable record set (the "13/14-like"
  DGUS II widget blobs) or a different encoding: unknown.
- How the kernel selects which module ID is active at boot: unknown (no CFG byte is documented for it).
- CRCs: unknown algorithm/coverage.

#### Concrete reverse-engineering plan for `.UIC`

1. Take a DGUS project with a UIC module produced at two different settings (e.g. rotate 0° vs 90°)
   and diff the two 32 KB files. Single-byte differences ⇒ that byte is the setting; the layout is
   then a flat CFG-like record and can be mapped byte by byte against §CFG.
2. Check the first 16 bytes for a `"DGUS_x"`/`"T5LC"` magic family (compare against `DGUS_3`,
   `DGUS_2`, `T5LC1`). Check bytes 6-7 for a CRC-16/MODBUS over the remainder (same generator as ICL).
3. Confirm the 32 KB size and the offset block: dump a `UIC` and look for the widget blobs of the
   project (compare with `14.bin`, which uses the documented control record layout) at 0x0000, 0x1000,
   0x2000 or after a 0x100-byte index.
4. If the module is an index + records, the index is probably 4-byte absolute offsets like ICL.

---

## 7. Reverse-engineering plan (to validate everything tagged INF)

Validation is one command away because a reference implementation exists:

```sh
python3 -m opendgus.formats.icl info 32_background.icl   # header, CRC ok, layout, per-image w/h/len
python3 -m opendgus.formats.icl extract 32_background.icl out/
```

Then check on a **real DGUS-produced file**:

| # | Question | Check |
|---|---|---|
| 1 | Magic/header as in §3.2 | hexdump first 16 bytes; expect `DGUS_3` |
| 2 | `length` field = size−8, and CRC endianness | recompute CRC-16/MODBUS over bytes 8..EOF, compare both endiannesses |
| 3 | Index is a u32 offset table at 0x10 | entry *0* should equal `0x10 + 4*(max_id+1)` for an ICLGenerator file |
| 4 | Alignment | all offsets multiple of 4; `off + 10 + header_len` multiple of 4 |
| 5 | Whether the image data starts at 0x1000 or 0x8000 | distinguishes `generator` vs `legacy-32K` layout |
| 6 | Size limits | max `10+header_len+data_len` seen vs 253 942 / 778 230 |
| 7 | 4 KB/512 B alignment | assert no other alignment exists (dump offsets mod 256/512/4096) |
| 8 | ID table at a known offset | corrupt entry *k* in a copy and see whether image *k* alone disappears |

If step 1 fails (no `DGUS_3`), the file is either the legacy `.ICO` layout (§4) or a DWIN variant:
then search for `FFD8` and dump the 16 bytes preceding each occurrence — that region is the block
header (width/height/header_len/data_len), which uniquely identifies the layout.

---

## 8. Sources researched

- `the DWIN T5L DGUS II Application Development Guide v2.8` — DWIN T5L DGUS II Application Development Guide v2.8 (primary).
- `the T5F0 DGUS II Application Guide 6.5` — T5F0 DGUS II Application Guide 6.5 (cross-check).
- `the DGUS Development Guide V4.0 (2014)` — DGUS Development Guide V4.0 2014 (legacy `.ICO`, flash map).
- https://github.com/edward1987/opendgus — **best reference**: independent interoperability notes
  `docs/re/03-assets-icl-fonts.md` + working reader/writer `src/opendgus/formats/icl.py`
  (stdlib-only, round-trip tested).
- https://github.com/b-pub/dwin-ico-tools — `DWIN_ICO.py`: legacy `.ICO` directory format.
- https://github.com/capekoviroboti/creality-dwin-lcd-customizer — README §`.icl` files: states the
  `DGUS_3` magic `44 47 55 53 5F 33`, quotes the 252 KB limit; no layout.
- https://github.com/CR6Community/CR-6-touchscreen — cited by the above as describing ICL as a
  directory of JFIF files in 256 KB sectors.
- https://github.com/gcharles81/DWIN-Guage-creator — ICL *flash-block*
  allocation only (`file size / 256 KB → slots`), no container parsing.
- https://github.com/Quint097/DWIN_Font_Tools — `.HZK` encode/decode (legacy font path).
- https://github.com/ihrapsa/T5UIC1-DWIN-toolset — T5UIC1 (class 1) tooling, no ICL/UIC format.

---

## 9. Summary

| Item | Status |
|---|---|
| 256 KB sector / ID→address / overlap of font and image ranges | **DOC** |
| CFG 0x08 = background ICL ID (0x10-0x3F), 0xDE runtime switch | **DOC** |
| Per-image size limit 248/760 KB (= 256/768 KB keyword), 4:4:4 hint, V7.623+ requirement | **DOC** |
| `DGUS_3` header (16 B), u32 offset index at 0x10, 10-byte block header, 4-byte alignment, SOS padding, JPEG rules | **INF** (independent ICL observations + working implementation) — verify with §7 |
| Legacy 32 KB-index ICL variant, 16 MB boundary rule | **INF** |
| Legacy `.ICO` (4 KB dir, 16-byte BE records) | **INF** (open-source) |
| Font `.BIN/.HZK/.DZK` = headerless raw matrix; 4-bit `DGUS_2` grey font | **INF** |
| `.UIC` internal structure | **UNK** — §6 plan |
| `.GTF` icon font | **UNK** |
