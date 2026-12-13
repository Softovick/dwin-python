"""Font libraries: 8-bit 1-bit-per-pixel matrix fonts with CP1251 (Russian) coverage.

DGUS font libraries are flat arrays of glyph bitmaps, indexed by the character code of the
selected encoding. The built-in `0#` font is ASCII-only and is laid out as 128-char blocks per
size, which is why text widget `Encode_Mode` 0 against font 0 draws garbage. A *custom* 8-bit
library instead holds 256 fixed-size glyphs: code N -> glyph N.

This module builds such a library with **CP1251** in the upper half, so Cyrillic text works:

    font = build_cp1251_font("/usr/share/fonts/ttf/liberation/LiberationSans-Regular.ttf", 16, 16)
    open("30_font.bin", "wb").write(font)

    # text widget: lib = 30, encode = 0, and write CP1251 bytes into its VP
    dev.write_bytes(vp, encode_text("Привет, дисплей!"))

Glyph = ceil(w/8) rows of bytes, row-major, MSB = leftmost pixel, 1 = ink. A 16x16 library is
8 KiB, a 32x32 one 32 KiB - comfortably inside the 256 KiB font slot.
"""

from __future__ import annotations

ENCODING = "cp1251"
GLYPH_COUNT = 256


def fit_size(ttf_path: str, h: int) -> int:
    """Largest pixel size whose ascent+descent fits the cell, so descenders are not clipped."""
    from PIL import ImageFont

    for size in range(h, 5, -1):
        try:
            ascent, descent = ImageFont.truetype(ttf_path, size).getmetrics()
        except OSError:
            break
        if ascent + descent <= h:
            return size
    return max(6, h - 3)


def _cell_draw(font, ch: str, w: int, h: int, baseline: int, ascent: int):
    """Place a glyph in the cell: shared baseline, advance-centred horizontally.

    Centring each glyph by its own ink box makes 'б', 'д' and 'й' sit at different heights,
    which reads as a crooked line - so the vertical offset comes from the font baseline.

    A glyph wider than the cell is squeezed horizontally, never clipped: the panel reads a
    fixed ceil(W/8)*H bytes per glyph, so a cell narrower than the face's advance is normal
    in a half-width library (W = H/2), and cropping such a glyph loses whole strokes.
    """
    from PIL import Image, ImageDraw

    adv = font.getlength(ch)
    # int(adv) truncates, matching the Go rasteriser: a 12.9 px advance in a 14 px cell
    # fits there and must not be squeezed here, or the two ports write different bytes
    if int(adv) + 2 <= w:
        img = Image.new("L", (w, h), 0)
        dx = int(round((w - adv) / 2))
        ImageDraw.Draw(img).text((dx, baseline - ascent), ch, font=font, fill=255)
        return img
    wide = Image.new("L", (int(adv) + 2, h), 0)
    ImageDraw.Draw(wide).text((0, baseline - ascent), ch, font=font, fill=255)
    # downsampling spreads ink over grey pixels, and the library keeps any pixel >= 1 as
    # ink; quantise at the midpoint so the squeezed glyph keeps the weight of an unsqueezed
    # one instead of turning into a blob (same threshold the Go rasteriser uses)
    small = wide.resize((w, h), Image.Resampling.BILINEAR)
    return small.point(lambda v: 255 if v >= 128 else 0)


def glyph_bytes(w: int, h: int) -> int:
    return ((w + 7) // 8) * h


CYRILLIC = ("АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ"
            "абвгдеёжзийклмнопрстуфхцчшщъыьэюя")


def encode_text(text: str, table: str = "cp1251") -> bytes:
    """Encode text for a font library. `table` is "cp1251" (8-bit) or "gb2312"."""
    return text.encode(table, errors="replace")


def gb2312_index(ch: str) -> int:
    """Dense glyph index of a double-byte GB2312 character, or -1 for single-byte ones."""
    b = ch.encode("gb2312", errors="ignore")
    if len(b) != 2:
        return -1
    return (b[0] - 0xA1) * 94 + (b[1] - 0xA1)


def build_gb2312_font(ttf_path: str, w: int, h: int, chars: str = CYRILLIC,
                      extra: str = "№·«»—–…", threshold: int = 1) -> bytes:
    """Rasterise two-byte GB2312 glyphs (Cyrillic lives in row 0xA7) into a sparse library.

    Single-byte characters (ASCII) are deliberately omitted: in GB2312 mode the display
    takes them from the built-in 0# font, exactly like the Chinese tooling does.
    """
    from PIL import ImageFont

    font = ImageFont.truetype(ttf_path, fit_size(ttf_path, h))
    ascent, descent = font.getmetrics()
    baseline = (h + ascent - descent) // 2
    cell = glyph_bytes(w, h)
    entries = {}
    for ch in chars + extra:
        idx = gb2312_index(ch)
        if idx < 0 or not ch.strip():
            continue
        img = _cell_draw(font, ch, w, h, baseline, ascent)
        px = img.load()
        entries[idx] = pack_bitmap(
            [[1 if px[x, y] >= threshold else 0 for x in range(w)] for y in range(h)], w, h)
    if not entries:
        raise ValueError("no glyphs rasterised")
    lib = bytearray(cell * (max(entries) + 1))
    for idx, glyph in entries.items():
        lib[idx * cell:(idx + 1) * cell] = glyph
    return bytes(lib)


def decode_text(data: bytes) -> str:
    return data.decode(ENCODING, errors="replace")


def pack_bitmap(rows, w: int, h: int) -> bytes:
    row_bytes = (w + 7) // 8
    out = bytearray(row_bytes * h)
    for y in range(h):
        for x in range(w):
            if rows[y][x]:
                out[y * row_bytes + x // 8] |= 0x80 >> (x % 8)
    return bytes(out)


def build_cp1251_font(ttf_path: str, w: int, h: int, first: int = 0x20,
                      last: int = 0xFF, threshold: int = 1) -> bytes:
    """Rasterise CP1251 codes `first..last` into a flat 256-glyph library of w x h cells."""
    from PIL import ImageFont

    if w < 8 or h < 8:
        raise ValueError("font cell must be at least 8x8")
    font = ImageFont.truetype(ttf_path, fit_size(ttf_path, h))
    ascent, descent = font.getmetrics()
    baseline = (h + ascent - descent) // 2
    cell = glyph_bytes(w, h)
    lib = bytearray(cell * GLYPH_COUNT)
    for code in range(first, last + 1):
        ch = bytes([code]).decode(ENCODING, errors="ignore")
        if not ch or not ch.strip():
            continue  # undefined in CP1251 or whitespace: leave the glyph blank
        img = _cell_draw(font, ch, w, h, baseline, ascent)
        px = img.load()
        rows = [[1 if px[x, y] >= threshold else 0 for x in range(w)] for y in range(h)]
        lib[code * cell:(code + 1) * cell] = pack_bitmap(rows, w, h)
    return bytes(lib)


def text_width(lib: bytes, data: bytes, w: int, h: int, text_dis: int = 0,
               space: int = 5) -> int:
    """Pixel width of `data` as the kernel draws it.

    The kernel trims each glyph's blank columns even with the fixed-pitch bit set (measured
    on hardware), so a cell of `w` pixels does not mean an advance of `w`; the width has to
    come from the glyph ink itself. A space advances about 5 px at a 16 px cell.
    """
    total = 0
    for i, code in enumerate(data):
        if code == 0x20:
            total += space
        else:
            rows = read_glyph(lib, code, w, h)
            cols = [x for x in range(w) if any(row[x] for row in rows)]
            total += (cols[-1] - cols[0] + 1) if cols else 0
            total += 1
        if i:
            total += text_dis
    return total


def read_glyph(lib: bytes, code: int, w: int, h: int):
    """Return a glyph as rows of 0/1 - handy for tests and previews."""
    cell = glyph_bytes(w, h)
    row_bytes = (w + 7) // 8
    g = lib[code * cell:(code + 1) * cell]
    return [[(g[y * row_bytes + x // 8] >> (7 - x % 8)) & 1 for x in range(w)] for y in range(h)]
