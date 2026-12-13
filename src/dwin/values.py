"""Conversions between DWIN variable-memory words and application values.

A DGUS variable is a run of 16-bit big-endian words at a VP address. Multi-word
values are stored high word first (0x1234 at VP, 0x5678 at VP+1 for 0x12345678).
"""

from __future__ import annotations

import struct


def u16(words) -> int:
    return words[0]


def s16(words) -> int:
    return words[0] - 0x10000 if words[0] & 0x8000 else words[0]


def u32(words) -> int:
    return (words[0] << 16) | words[1]


def s32(words) -> int:
    v = u32(words)
    return v - 0x1_0000_0000 if v & 0x8000_0000 else v


def f32(words) -> float:
    return struct.unpack(">f", struct.pack(">HH", words[0], words[1]))[0]


def to_words(value, signed: bool = False, size: int = 2):
    """Encode an int or float into a list of words."""
    if isinstance(value, float):
        if size != 4:
            raise ValueError("floats occupy 4 bytes (size=4)")
        return list(struct.unpack(">HH", struct.pack(">f", value)))
    mask = (1 << (8 * size)) - 1
    v = int(value) & mask
    return [(v >> (16 * i)) & 0xFFFF for i in range(size // 2 - 1, -1, -1)]


def decode(words, signed: bool = False, size: int = 2):
    if size == 4:
        if len(words) < 2:
            raise ValueError("need 2 words")
        return s32(words) if signed else u32(words)
    if len(words) < 1:
        raise ValueError("need 1 word")
    return s16(words) if signed else u16(words)


def fixed(words, decimals: int) -> float:
    """Decode a fixed-point value: raw count / 10**decimals."""
    return decode(words, signed=True) / (10 ** decimals)


def to_fixed(value: float, decimals: int, size: int = 2):
    return to_words(round(value * 10 ** decimals), signed=True, size=size)


def text_to_words(s: str, encoding: str = "ascii"):
    """Pack a string into words; odd length is padded with NUL."""
    data = s.encode(encoding)
    if len(data) % 2:
        data += b"\x00"
    return list(struct.unpack(">%dH" % (len(data) // 2), data))


def words_to_text(words, encoding: str = "ascii") -> str:
    data = struct.pack(">%dH" % len(words), *words)
    return data.rstrip(b"\x00").decode(encoding, errors="replace")


def percent_to_raw(pct: float) -> int:
    """Backlight percentage (0..100) to the 0x00-0x64 raw value."""
    return max(0, min(100, round(pct)))
