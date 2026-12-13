"""T5LCFG*.CFG: the hardware configuration the SD-card bootloader writes into the kernel.

Offsets follow the T5L DGUS II guide §3.3.2.5; values below match the factory defaults that
appear in vendor-supplied CFG files. The file may be truncated after the last byte used -
vendor files are 46-48 bytes, not the full 128.

Hardware-specific blocks are *not* invented here: LCD timing (0x10-0x1F) and touch
controller config (0x20-0x23) must come from the panel vendor. Pass `base=` with the
vendor CFG to patch only the documented application fields.
"""

from __future__ import annotations

import struct

MAGIC = b"T5LC1"

DIRECTIONS = {0: 0, 90: 1, 180: 2, 270: 3}
BAUD_CONST = {9600: 0x0150, 19200: 0x00A8, 38400: 0x0054, 57600: 0x0038, 115200: 0x001C}


class Cfg:
    """Mutable byte map of a T5LCFG file."""

    def __init__(self, base: bytes | None = None, size: int = 0x30):
        self.buf = bytearray(base if base else bytes(size))
        if base is None:
            self.buf[0:5] = MAGIC
            # factory buzzer tuning (guide §3.3.2.5, 0x27-0x2D)
            self.buf[0x24] = 0x00          # CKO_Set_En off
            self.buf[0x25] = 0x00          # CKO_En off
            self.buf[0x27] = 0x5A          # BUZZ_Set_En: apply
            self.buf[0x28] = 0x6E          # BUZZ_Freq_DIV1
            self.buf[0x29:0x2B] = struct.pack(">H", 0x0BB8)
            self.buf[0x2B:0x2D] = struct.pack(">H", 0x00F0)
            self.buf[0x2D] = 0x0A          # 100 ms buzz
        elif self.buf[0:5] != MAGIC:
            raise ValueError(f"not a T5L CFG (magic {bytes(self.buf[0:5])!r})")

    # -- 0x05 application flags --------------------------------------
    def flags(self, *, crc: bool = False, music: bool = False, load_22: bool = True,
              auto_upload: bool = True, touch_sound: bool = True, standby: bool = False,
              direction: int = 0) -> "Cfg":
        v = 0
        v |= 0x80 if crc else 0
        v |= 0x40 if music else 0
        v |= 0x20 if load_22 else 0
        v |= 0x10 if auto_upload else 0
        v |= 0x08 if touch_sound else 0
        v |= 0x04 if standby else 0
        v |= DIRECTIONS[direction] & 3
        self.buf[0x05] = v
        return self

    def background_icl(self, file_id: int = 32) -> "Cfg":
        self.buf[0x08] = file_id & 0xFF
        return self

    def wae_file(self, file_id: int = 0) -> "Cfg":
        self.buf[0x07] = file_id & 0x3F
        return self

    def touch_report(self, hz_div: int = 0x28) -> "Cfg":
        """0x09: report rate = 400 Hz / value."""
        self.buf[0x09] = hz_div & 0xFF
        return self

    def baud(self, rate: int = 115200) -> "Cfg":
        self.buf[0x0A:0x0C] = struct.pack(">H", BAUD_CONST[rate])
        return self

    def backlight(self, on: int = 100, off: int = 10, wake_10ms: int = 3000) -> "Cfg":
        self.buf[0x0C] = min(on, 100)
        self.buf[0x0D] = min(off, 100)
        self.buf[0x0E:0x10] = struct.pack(">H", wake_10ms)
        return self

    def init_file(self, file_id: int = 22) -> "Cfg":
        """0x2E/0x2F: which file is loaded into VP RAM at power-up."""
        self.buf[0x2E] = 0x5A
        self.buf[0x2F] = file_id
        return self

    def truncate(self, size: int = 0x30) -> bytes:
        return bytes(self.buf[:size])


def build(**kw) -> bytes:
    """Convenience: build a CFG from keyword arguments (`base=`, `flags` fields, ...)."""
    base = kw.pop("base", None)
    cfg = Cfg(base)
    flags = {k: kw.pop(k) for k in list(kw) if k in
             ("crc", "music", "load_22", "auto_upload", "touch_sound", "standby", "direction")}
    if flags:
        cfg.flags(**flags)
    for key, method in (("background_icl", cfg.background_icl), ("wae_file", cfg.wae_file),
                        ("baud", cfg.baud), ("init_file", cfg.init_file)):
        if key in kw:
            method(kw.pop(key))
    if "backlight" in kw:
        cfg.backlight(**kw.pop("backlight"))
    size = kw.pop("size", 0x30)
    if kw:
        raise TypeError(f"unexpected options: {sorted(kw)}")
    return cfg.truncate(size)
