"""13.bin: touch control records.

Layout source: T5L DGUS II guide ch.6 and the DGUS V7.65 editor's own writer (see
docs/data-formats.md). Records are 16/32/48/64 bytes, big-endian, selected by TP_Code;
the file is the concatenation of records plus a 0xFFFF terminator.
"""

from __future__ import annotations

import struct

NO_PAGE = 0xFF00
NO_EFFECT = 0xFF00


def _u16(v: int) -> bytes:
    return struct.pack(">H", v & 0xFFFF)


def _area(area) -> bytes:
    xs, ys, xe, ye = area
    return struct.pack(">HHHH", xs, ys, xe, ye)


class Touch:
    """Builder helpers; each returns one 13.bin record."""

    @staticmethod
    def base(pic_id: int, area, tp_code: int, pic_next: int = NO_PAGE,
             pic_on: int = NO_EFFECT, ivr: int = 0) -> bytes:
        """16-byte record: the common header with TP_Code = key code (basic touch)."""
        rec = bytearray(16)
        hi = ((pic_id >> 8) & 0x03) | (ivr << 2)
        rec[0:2] = bytes([hi, pic_id & 0xFF])
        rec[2:10] = _area(area)
        rec[10:12] = _u16(NO_PAGE if pic_next is None else pic_next)
        rec[12:14] = _u16(NO_EFFECT if pic_on is None else pic_on)
        rec[14:16] = _u16(tp_code)
        return bytes(rec)

    @classmethod
    def key(cls, pic_id, area, key: int, page: int | None = None) -> bytes:
        """Basic touch: writes the key code into the key-value exchange area."""
        return cls.base(pic_id, area, key, page)

    @classmethod
    def return_key(cls, pic_id, area, vp: int, key: int, vp_mode: int = 0,
                   hold_10ms: int = 0, auto_upload: bool = True, page=None) -> bytes:
        """FE05/FD05 (32 B): write the key code to VP on release."""
        rec = bytearray(cls.base(pic_id, area, (0xFE if auto_upload else 0xFD) << 8 | 0x05, page))
        rec += bytes(32 - len(rec))
        rec[0x10] = 0xFE
        rec[0x11:0x13] = _u16(vp)
        rec[0x13] = vp_mode
        rec[0x14:0x16] = _u16(key)
        rec[0x16] = hold_10ms
        return bytes(rec)

    @classmethod
    def input(cls, pic_id, area, vp: int, var_type: int = 0, n_int: int = 5, n_dot: int = 0,
              cursor_xy=(0, 0), color: int = 0xFFFF, lib: int = 0, font: int = 32,
              cursor_color: int = 0xFFFF, hide: bool = False, kb_page: int = 0,
              kb_area=(0, 0, 0xFFFF, 0xFFFF), kb_xy=(0, 0), v_min: int = 0, v_max: int = 0,
              limit: bool = False, auto_upload: bool = True, page=None) -> bytes:
        """FE00/FD00 (64 B): pop-up numeric keyboard writing to VP."""
        rec = bytearray(cls.base(pic_id, area, (0xFE if auto_upload else 0xFD) << 8, page))
        rec += bytes(64 - len(rec))
        rec[0x10] = 0xFE
        rec[0x11:0x13] = _u16(vp)
        rec[0x13] = var_type
        rec[0x14] = n_int
        rec[0x15] = n_dot
        rec[0x16:0x1A] = struct.pack(">HH", *cursor_xy)
        rec[0x1A:0x1C] = _u16(color)
        rec[0x1C] = lib
        rec[0x1D] = font
        rec[0x1E] = cursor_color & 0xFF
        rec[0x1F] = 0 if hide else 1
        rec[0x20] = 0xFE
        rec[0x21] = 0 if kb_page == pic_id else 1
        rec[0x22:0x24] = _u16(kb_page)
        rec[0x24:0x2C] = _area(kb_area)
        rec[0x2C:0x30] = struct.pack(">HH", *kb_xy)
        rec[0x30] = 0xFE
        rec[0x31] = 0xFF if limit else 0x00
        rec[0x32:0x36] = struct.pack(">i", v_min)
        rec[0x36:0x3A] = struct.pack(">i", v_max)
        rec[0x3A] = 0
        rec[0x3F] = 0xFF
        return bytes(rec)

    @classmethod
    def text_input(cls, pic_id, area, vp: int, max_words: int = 16, lib: int = 0,
                   font: int = 16, font_ver: int = 0, color: int = 0xFFFF, cursor_color: int = 1,
                   scan_mode: int = 0, report_length: bool = True, kb_page: int = 0,
                   kb_area=(0, 0, 0xFFFF, 0xFFFF), kb_xy=(0, 0), hidden: bool = False,
                   layer: int = 0, page=None) -> bytes:
        """FE06 (64 B): ASCII text input; the panel stores the string at VP and appends
        0xFFFF, so the block is `max_words` words wide."""
        rec = bytearray(cls.base(pic_id, area, 0xFE06, page))
        rec += bytes(64 - len(rec))
        rec[0x10] = 0xFE
        rec[0x11:0x13] = _u16(vp)
        rec[0x13] = max_words
        rec[0x14] = scan_mode
        rec[0x15] = lib
        rec[0x16] = font
        # Lib 0 is the kernel font and forces height = 2 x width; a real ASCII font
        # library (30) carries its own cell, so the height is taken as given.
        rec[0x17] = font_ver or (font * 2 if lib == 0 else font)
        rec[0x18] = cursor_color
        rec[0x19:0x1B] = _u16(color)
        xs, ys, xe, ye = area
        rec[0x1B:0x1F] = struct.pack(">HH", xs, ys)   # scan area starts as the touch area
        # Scan_Return_Mode = 0x55: write the "input finished" mark and the byte length
        # into the word just below VP (see 6.7.1); 0x00 leaves it alone.
        rec[0x1F] = 0x55 if report_length else 0
        rec[0x20] = 0xFE
        rec[0x21:0x25] = struct.pack(">HH", xe, ye)
        rec[0x25] = 0 if kb_page == pic_id else 1
        rec[0x26:0x28] = _u16(kb_page)
        rec[0x28:0x30] = _area(kb_area)
        rec[0x30] = 0xFE
        rec[0x31:0x35] = struct.pack(">HH", *kb_xy)
        rec[0x35] = 1 if hidden else 0          # Display_EN: 1 renders the text as "*"
        rec[0x36] = layer
        rec[0x3F] = 0x02                        # ASCII input (0x02 vs GBK), per data-formats
        return bytes(rec)

    @classmethod
    def incremental(cls, pic_id, area, vp: int, step: int = 1, v_min: int = 0,
                    v_max: int = 65535, decrease: bool = False, wrap: bool = False,
                    vp_mode: int = 0, once: bool = True, key_delay: int = 0,
                    auto_upload: bool = True, page=None) -> bytes:
        """FE02/FD02 (32 B): +/- button adjusting VP within limits."""
        rec = bytearray(cls.base(pic_id, area, (0xFE if auto_upload else 0xFD) << 8 | 0x02, page))
        rec += bytes(32 - len(rec))
        rec[0x10] = 0xFE
        rec[0x11:0x13] = _u16(vp)
        rec[0x13] = vp_mode
        rec[0x14] = 0 if decrease else 1
        rec[0x15] = 1 if wrap else 0
        rec[0x16:0x18] = _u16(step)
        rec[0x18:0x1A] = _u16(v_min)
        rec[0x1A:0x1C] = _u16(v_max)
        rec[0x1C] = 1 if once else 0
        rec[0x1D] = key_delay
        return bytes(rec)

    @classmethod
    def bit(cls, pic_id, area, vp: int, bit_pos: int, mode: str = "toggle",
            auto_upload: bool = True, page=None) -> bytes:
        """FE0D/FD0D (32 B): set/clear/toggle one bit of VP."""
        modes = {"clear": 0, "set": 1, "toggle": 2, "momentary": 3}
        rec = bytearray(cls.base(pic_id, area, (0xFE if auto_upload else 0xFD) << 8 | 0x0D, page))
        rec += bytes(32 - len(rec))
        rec[0x10] = 0xFE
        rec[0x11:0x13] = _u16(vp)
        rec[0x13] = bit_pos
        rec[0x14] = modes[mode]
        return bytes(rec)

    @classmethod
    def page_slide(cls, pic_id, area, prev_page: int, next_page: int, vertical: bool = False,
                   speed: int = 0, distance: int = 0) -> bytes:
        """FE0B (32 B): swipe left/right to switch pages."""
        rec = bytearray(cls.base(pic_id, area, 0xFE0B))
        rec += bytes(32 - len(rec))
        rec[0x10] = 0xFE
        rec[0x11] = prev_page & 0xFF
        rec[0x13] = next_page & 0xFF
        rec[0x15] = 0
        rec[0x19] = speed
        rec[0x1A:0x1C] = _u16(distance)
        rec[0x1C] = (0x80 if vertical else 0)
        return bytes(rec)


def build_13(records) -> bytes:
    """Concatenate records (page order, creation order) and append the 0xFFFF terminator."""
    return b"".join(records) + b"\xFF\xFF"


def parse_13(data: bytes):
    """Split a 13.bin into records the way the DGUS editor re-imports it."""
    sizes = {0x00: 64, 0x01: 48, 0x02: 32, 0x03: 32, 0x04: 48, 0x05: 32, 0x06: 64,
             0x07: 32, 0x08: 48, 0x09: 48, 0x0A: 32, 0x0B: 32, 0x0C: 32, 0x0D: 32}
    out, i = [], 0
    while i + 16 <= len(data):
        hi, lo = data[i + 14], data[i + 15]
        if not (hi == 0xFE or hi == 0xFD):
            out.append(data[i:i + 16])
            i += 16
            continue
        n = sizes.get(lo, 16)
        out.append(data[i:i + n])
        i += n
    return out
