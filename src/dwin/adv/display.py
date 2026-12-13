"""14.bin: display control records and the page-indexed container.

Layout source: T5L DGUS II guide ch.7 and the DGUS V7.65 editor writer.
Record: 32 bytes: 0x5A, Type, *SP (0xFFFF = none), Len_Dsc (words copied to *SP),
*VP, then a description that starts at offset 0x06.

Container ("DGUS_2" indexed form written by DGUS V7.65):
    0x0000  16 B   b"\\x14DGUS_2\\x10" + u16 max_page + 6 zero bytes
    0x0010  4*4092 B  per page id: [count u8][offset u24 BE]
    0x4000  records, page by page
    tail    32 x 0xFF
"""

from __future__ import annotations

import struct

HEADER_MAGIC = b"\x14DGUS_2\x10"
INDEX_SLOTS = 4092
DATA_BASE = 16 + 4 * INDEX_SLOTS
TAIL = b"\xff" * 32
NO_SP = 0xFFFF


def rgb565(rgb: int) -> int:
    """0xRRGGBB -> RGB565."""
    r, g, b = (rgb >> 16) & 0xFF, (rgb >> 8) & 0xFF, rgb & 0xFF
    return ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)


class Display:
    """Builders for 14.bin records."""

    @staticmethod
    def _rec(type_code: int, desc: bytes, len_dsc: int | None = None,
             sp: int = NO_SP, lead: int = 0x5A) -> bytes:
        """`desc` starts at record offset 0x06 and its first word is the VP by convention."""
        if len(desc) > 26:
            raise ValueError(f"description of type {type_code:#04x} is {len(desc)} bytes, max 26")
        rec = bytearray(32)
        rec[0] = lead
        rec[1] = type_code
        rec[2:4] = struct.pack(">H", sp)
        rec[4:6] = struct.pack(">H", len_dsc if len_dsc is not None else len(desc) // 2)
        rec[6:6 + len(desc)] = desc
        return bytes(rec)

    @classmethod
    def icon(cls, vp: int, x: int, y: int, v_min: int, v_max: int, icon_min: int, icon_max: int,
             icon_lib: int, mode: int = 0, layer: int = 0, icon_gamma: int = 0,
             pic_gamma: int = 0, filter_set: int = 0) -> bytes:
        """Type 0x00: icon chosen by a value range (Len_Dsc 0x0A)."""
        desc = struct.pack(">HHHHHHHBBBBBB", vp, x, y, v_min, v_max, icon_min, icon_max,
                           icon_lib, mode, layer, icon_gamma, pic_gamma, filter_set)
        return cls._rec(0x00, desc, len_dsc=0x0A)

    @classmethod
    def data(cls, vp: int, x: int, y: int, color: int, font_size: int = 32, digits: int = 5,
             decimals: int = 0, var_type: int = 0, align: str = "left", zeros: bool = False,
             unit: str = "", lib: int = 0) -> bytes:
        """Type 0x10: numeric value rendered as text (Len_Dsc 0x0D)."""
        aligns = {"left": 0, "right": 1, "center": 2}
        flags = aligns[align] | (0x40 if zeros else 0)
        desc = struct.pack(">HHHHBBBBBB", vp, x, y, color, lib, font_size, flags, digits,
                           decimals, var_type)
        unit_b = unit.encode("ascii")[:11]
        desc += bytes([len(unit_b)]) + unit_b.ljust(11, b"\x00")
        return cls._rec(0x10, desc, len_dsc=0x0D)

    @classmethod
    def text(cls, vp: int, x: int, y: int, color: int, box, length: int, font_x: int = 32,
             font_y: int = 32, font_id: int = 0, encode: int = 2, h_align: str = "left",
             v_align: str = "top", spacing: bool = False, lib1: int = None,
             text_dis: int = 0) -> bytes:
        """Type 0x11: ASCII/GBK string of `length` bytes from VP (Len_Dsc 0x0D).

        `encode` 2 (GBK) is the right default: it renders plain ASCII with the built-in
        0# font, while mode 0 (8-bit) expects a custom single-byte font library.

        Two library slots exist (MAN:7639-7652): `font_id` is Font0_ID and `lib1`
        (defaults to `font_id`) is Font1_ID. In modes 0 and 5 the whole library is read
        through Font1_ID and Font0_ID must be 0; in modes 1-4 ASCII comes from Font0_ID
        at width Font_X/2 and the double-byte glyphs from Font1_ID.
        """
        # 0 = left/top, 1 = right/bottom, 2 = center/middle (measured; the same order as
        # the data widget's alignment field)
        aligns = {"left": 0, "right": 1, "center": 2}
        vals = {"top": 0, "bottom": 1, "middle": 2}
        mode = (encode | (aligns[h_align] << 5) | (vals[v_align] << 4)
                | (0x80 if spacing else 0))
        lib1 = font_id if lib1 is None else lib1
        font0, font1 = (0, lib1) if encode in (0, 5) else (font_id, lib1)
        xs, ys, xe, ye = box
        desc = struct.pack(">HHHHHHHHHBBBBB", vp, x, y, color, xs, ys, xe, ye, length,
                           font0, font1, font_x, font_y, mode)
        return cls._rec(0x11, desc + bytes([text_dis & 0xFF, 0x00]), len_dsc=0x0D)

    @classmethod
    def rtc(cls, x: int, y: int, color: int, font_x: int = 32, font_id: int = 0,
            fmt: str = "Y-M-D H:Q:S") -> bytes:
        """Type 0x12 with VP=0x0000: text RTC display.

        `fmt` uses DWIN field codes: Y year, M month, D day, H hour, Q minute,
        S second, W weekday - e.g. "Y-M-D H:Q:S" -> "2026-11-01 13:45:02".
        """
        desc = struct.pack(">HHHHBB", 0x0000, x, y, color, font_id, font_x)
        return cls._rec(0x12, desc + fmt.encode("ascii")[:16].ljust(16, b"\x00"),
                        len_dsc=0x0D)

    @classmethod
    def hex_data(cls, vp: int, x: int, y: int, color: int, bytes_n: int = 4, bcd: bool = False,
                 font_x: int = 16, lib: int = 0) -> bytes:
        """Type 0x13: hexadecimal dump of `bytes_n` bytes."""
        desc = struct.pack(">HHHHBBBB", vp, x, y, color, (bytes_n & 0x0F) | (0x80 if bcd else 0),
                           lib, font_x, 0)
        return cls._rec(0x13, desc, len_dsc=0x0D)

    @classmethod
    def bar(cls, vp: int, box, fg: int, bg: int, border: int, v_min: int = 0, v_max: int = 100,
            direction: str = "right", report_percent: bool = False,
            vp_rt: int = 0) -> bytes:
        """Type 0x23: process bar."""
        dirs = {"right": 0, "left": 1, "up": 2, "down": 3}
        xs, ys, xe, ye = box
        desc = struct.pack(">HHHHHHHHHHBBBB", vp, xs, ys, xe, ye, border, fg, bg, v_max, v_min,
                           (0x80 if report_percent else 0), dirs[direction], 0, 0)
        return cls._rec(0x23, desc + struct.pack(">H", vp_rt), len_dsc=0x0D)

    @classmethod
    def curve(cls, box, ch: int = 0, color: int = 0xFFFF, y_central: int = 0,
              vd_central: int = 0, mul_y: int = 256, dis_hor: int = 1, pixel_scale: int = 0,
              mode: int = 0, points_only: bool = False) -> bytes:
        """Type 0x20: real-time curve fed through command 0x84 (no VP field)."""
        xs, ys, xe, ye = box
        desc = struct.pack(">BBHHHHHHHHBBBB", mode, 0x80 if points_only else 0, xs, ys, xe, ye,
                           y_central, vd_central, color, mul_y, ch, dis_hor, pixel_scale, 0)
        return cls._rec(0x20, desc, len_dsc=0x0B)

    @classmethod
    def graphics(cls, vp: int, box, dashed: bool = False) -> bytes:
        """Type 0x21: executes a drawing command list stored at VP.

        The list is a sequence of `cmd(u16) count(u16) payload...` words terminated by
        `0xFF00`; see docs/data-formats.md. Used here to clear the screen on the notice
        page, which has no background image of its own.
        """
        xs, ys, xe, ye = box
        desc = struct.pack(">HHHHHB4sB", vp, xs, ys, xe, ye, 0x5A if dashed else 0,
                           b"\x00" * 4, 0)
        return cls._rec(0x21, desc, len_dsc=0x08)

    @classmethod
    def brightness(cls, vp: int = 0x0000, mode: int = 1, max_level: int = 64) -> bytes:
        """Type 0x26: area brightness."""
        desc = struct.pack(">HBB", vp, mode, max_level)
        return cls._rec(0x26, desc, len_dsc=0x05)


def build_14(pages: dict) -> bytes:
    """`pages` maps page id -> list of 32-byte records (already in creation order)."""
    max_page = max(pages) if pages else 0
    if max_page >= INDEX_SLOTS:
        raise ValueError(f"page id must be < {INDEX_SLOTS}")
    body = bytearray()
    index = bytearray(4 * INDEX_SLOTS)
    for page in sorted(pages):
        recs = pages[page]
        if len(recs) > 255:
            raise ValueError(f"page {page}: at most 255 display controls")
        offset = DATA_BASE + len(body)
        index[4 * page] = len(recs)
        index[4 * page + 1:4 * page + 4] = offset.to_bytes(3, "big")
        body += b"".join(recs)
    header = HEADER_MAGIC + struct.pack(">H", max_page) + b"\x00" * 6
    return header + bytes(index) + bytes(body) + TAIL


def parse_14(data: bytes) -> dict:
    if data[:8] != HEADER_MAGIC:
        raise ValueError(f"not a DGUS_2 indexed 14.bin (magic {data[:8]!r})")
    max_page = struct.unpack_from(">H", data, 8)[0]
    pages = {}
    for page in range(max_page + 1):
        count = data[16 + 4 * page]
        offset = int.from_bytes(data[17 + 4 * page:20 + 4 * page], "big")
        if not count:
            continue
        pages[page] = [data[offset + 32 * i:offset + 32 * (i + 1)] for i in range(count)]
    return pages
