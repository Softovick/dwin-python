# Touch variables — 13.BIN (chapter 6)

Structured data: `touch_widgets.yaml` (13 widgets, 230 fields, offsets per each `X.Y.1`
Instruction Storage Format table). Source: `the DWIN T5L DGUS II Application Development Guide v2.8`.

## Instruction layout

Every touch instruction starts with the same 6-part header:

| Off | Field | Len | Meaning |
|---|---|---|---|
| 0x00 | Pic_ID | 2 | page ID; high 4 bits = button audio ID (0x00 = no voice) |
| 0x02 | TP_Area | 8 | (Xs,Ys)(Xe,Ye); outside-screen areas simulate a system key |
| 0x0A | Pic_Next | 2 | target page, 0xFF** = none |
| 0x0C | Pic_On | 2 | press-effect page, 0xFF** = none |
| 0x0E | TP_Code | 2 | touch control code (below) |
| 0x10 | TP_FUN | 0/16/32 | control-specific payload |

The intro says instructions occupy 16, 32 or 48 bytes — i.e. 16 + len(TP_FUN). The source
never says so in a sentence; the three sizes follow only from the TP_FUN length row. Taken as
inference, and several widget tables break it anyway (see *Conflicts*).

## TP_Code numbering

- `0xFF**` invalid key code.
- `0xFE**` touch button / function key; CFG file word `0x05.4` decides whether it uploads on change.
- `0xFD**` touch button; always suppresses the automatic upload after the variable changes.
- `0x00xx` other codes are ASCII key values (e.g. `0x0031` = key `1`).

## Section 6.1 — List of Touch Variables

| No | Code | Name | User var (words) | Widget |
|---|---|---|---|---|
| 01 | 00 | Variable Data Input | 1/2/4 | `data_input` (0xFE00) |
| 02 | 01 | Popup Menu | 1 | `popup_menu` (0xFE01) |
| 03 | 02 | Incremental Adjustment | 1 | `incremental_adjustment` (0xFE02) |
| 04 | 03 | Drag Adjustment | 1 | `drag_adjustment` (0xFE03) |
| 05 | 05 | Return Key Code | 1 | `return_key_code` (0xFE05) |
| 06 | 06 | ASCII Text Input | Max 127 | `ascii_text_input` (0xFE06) |
| 07 | 08 | Synchrodata Return | User defined | `synchrodata_return` (0xFE08) |
| 08 | 09 | Rotation Adjustment | 1 | `rotation_adjustment` (0xFE09) |
| 09 | 0A | Sliding Adjustment | 2 | `sliding_adjustment` (0xFE0A) |
| 10 | 0B | Page Sliding | None | `page_sliding` (0xFE0B) |
| 11 | 0C | Slide Icon Sel | 4 | `slide_icon_sel` (0xFE0C) |
| 12 | 0D | Bit Button | 1 | `bit_button` (0xFE0D) |

Codes 0x04 and 0x07 have no row and no section. GBK input (§6.7.2) reuses `0xFE06` with a
completely different layout, so it is a 13th widget entry not listed in 6.1.

Documented table extents (bytes, `doc_span`): data_input 0x40, popup_menu 0x30,
incremental 0x20, drag 0x20, return_key_code 0x21, ascii_text 0x40, gbk 0x40,
synchrodata 0x30, rotation 0x25, sliding 0x15, page_sliding 0x1E, slide_icon 0x20,
bit_button 0x20.

## 13.BIN composition and runtime access

- `13*.BIN`, fixed in font location 13, size limit 256 KB (§3.3.1, §6.1).
- Contents = the touch instructions "according to the control configurations". Chapter 6 gives
  **no** per-page allocation, ordering, gap or padding rule (contrast 14.BIN: 2/4/8 KB =
  0x0800/0x1000/0x2000 per page in chapter 7).
- Runtime interface at VP `0x00B0` (write 36 bytes): `5AA5 0000 | page(u16) | touch_seq(u8) |
  touch_code(u8) | mode(u16)`, modes 0 off / 1 on / 2 read into SRAM at 0xB4 / 3 replace from 0xB4.
  `0xB0` is cleared by the CPU after execution (poll for 0; 20 ms refresh cycle before the next
  command). `touch_seq` is the DGUS sequence ID minus skipped basic touches (`0x00xx` key buttons
  cannot be toggled). `0x00FC` closes all touches.

## Conflicts and gaps in the source

1. 16/32/48 claim vs. tables spanning 0x40 (6.2, 6.7.1, 6.7.2) and 0x21 (6.6).
2. No document for touch codes 0x04, 0x07.
3. 6.7.1 and 6.7.2 share TP_Code 0xFE06 with different layouts.
4. 6.8 `tp_off_mode` text refers to `*vp2s` while the table names `vp3s`.
5. 6.10 (ends 0x14) and 6.11 (ends 0x1D) leave the rest of the 32-byte slot undocumented.
6. 6.13 `pic_next` row says both "0xFF** means no page switch" and "Must be 0xFF**".
7. No explicit size-selection rule and no 13.BIN per-page map anywhere in the document.
