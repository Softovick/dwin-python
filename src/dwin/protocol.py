"""Wire protocol for DWIN DGUS II variable-memory serial interface.

Frame:  5A A5 | len | cmd | data... [| crc16]
`len` counts cmd + data + crc bytes.
CRC (optional) is CRC-16/MODBUS over cmd+data, transmitted little-endian.
"""

from __future__ import annotations

import struct

HEADER = b"\x5a\xa5"

# Commands
CMD_WRITE_REG = 0x80  # register page/addr + data      -> 4F 4B
CMD_READ_REG = 0x81  # register page/addr + nbytes    -> data
CMD_WRITE_VP = 0x82  # vp + words                     -> 4F 4B
CMD_READ_VP = 0x83  # vp + nwords                    -> words
CMD_WRITE_CURVE = 0x84  # ch_mode + words             -> 4F 4B
CMD_WRITE_VD = 0x86  # dword vp + dwords              -> 4F 4B
CMD_READ_VD = 0x87  # dword vp + ndwords             -> dwords

ACK = b"OK"  # 4F 4B

# Longest payload the display accepts in one frame (frame length byte is u8).
MAX_PAYLOAD = 249

# System variable interface (0x0000-0x0FFF), see docs/protocol.md
VP_SYSTEM_RESET = 0x0004
VP_OS_UPDATE = 0x0006
VP_NOR_FLASH_RW = 0x0008
VP_UART2_CONFIG = 0x000C
VP_VERSION = 0x000F
VP_RTC = 0x0010
VP_PAGE_NOW = 0x0014
VP_GUI_STATUS = 0x0015
VP_TP_STATUS = 0x0016
VP_TP_KEY = 0x001A
VP_LED_NOW = 0x0031
VP_AD_VALUES = 0x0032
VP_LCD_HOR = 0x007A
VP_LCD_VER = 0x007B
VP_SYSTEM_CONFIG = 0x0080
VP_LED_CONFIG = 0x0082
VP_PAGE_SET = 0x0084
VP_TP_ACCESS = 0x00B0
VP_WAE_PLAY = 0x00A0
VP_EXTERNAL_FLASH = 0x00AA
VP_RTC_SET = 0x009C
VP_BG_ICL_SWITCH = 0x00DE
VP_BG_ICL = 0x00DF
VP_VAR_CHANGE = 0x0F00

RESET_MAGIC = (0x55AA, 0x5AA5)
PAGE_SET_MAGIC = 0x5A01

# Touch states reported in VP_TP_STATUS word 0, low byte
TOUCH_RELEASE = 0x00
TOUCH_FIRST_PRESS = 0x01
TOUCH_LIFT = 0x02
TOUCH_PRESSING = 0x03
TOUCH_UPDATED_FLAG = 0x5A


class DWINError(Exception):
    """Base error."""


class DWINTimeout(DWINError):
    """No (complete) reply within the deadline."""


class DWINProtocolError(DWINError):
    """Malformed or unexpected reply."""


def crc16(data: bytes) -> int:
    """CRC-16/MODBUS (poly 0x8005 reflected, init 0xFFFF)."""
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc & 0xFFFF


def build_frame(cmd: int, payload: bytes = b"", crc: bool = False) -> bytes:
    body = bytes([cmd]) + payload
    n = len(body) + (2 if crc else 0)
    if n > 0xFF:
        raise ValueError(f"frame too long: {n} > 255")
    frame = HEADER + bytes([n]) + body
    if crc:
        frame += struct.pack("<H", crc16(body))
    return frame


def decode_frame(buf: bytes, crc: bool = False):
    """Return (cmd, payload, consumed) for the first complete frame, else None."""
    start = buf.find(HEADER)
    if start < 0:
        return None
    if len(buf) < start + 3:
        return None
    total = 3 + buf[start + 2]
    if len(buf) < start + total:
        return None
    cmd = buf[start + 3]
    payload = bytes(buf[start + 4:start + total])
    if crc and len(payload) >= 2:
        payload = payload[:-2]
    return cmd, payload, start + total


def words_to_bytes(words) -> bytes:
    return b"".join(struct.pack(">H", w & 0xFFFF) for w in words)


def bytes_to_words(data: bytes):
    if len(data) % 2:
        raise ValueError("odd byte count")
    return list(struct.unpack(">%dH" % (len(data) // 2), data))
