"""DWIN image libraries ("DGUS_3" ICL), reverse-engineered format, hardware-verified.

Container:
    0x00  6 B  b"DGUS_3"
    0x06  2 B  CRC-16/MODBUS over bytes[8:], little-endian
    0x08  4 B  file length - 8 (big-endian)
    0x0C  1 B  index entry size (4)
    0x0D  2 B  highest image id (big-endian)
    0x0F  1 B  crypto flag (0)
    0x10  (max_id+1) * 4 B  absolute offset of each image, 0 if absent
    body        per image: >HHHI width, height, header_len, data_len, then the padded JPEG
                (header_len + data_len bytes)

The JPEG is stored with two manipulations the display expects: the SOS segment length is
inflated with zero bytes so the scan data starts at a 4-byte boundary inside the image
block, and the end is padded to 4 bytes plus 8 zero bytes.
"""

from __future__ import annotations

import io
import struct

from ..protocol import crc16

MAGIC = b"DGUS_3"
JPEG_LIMIT_T5L1 = 253_942
JPEG_LIMIT_T5L2 = 778_230


def _find_marker(buf: bytes, marker: int, start: int = 2) -> int:
    i = start
    while i + 4 <= len(buf):
        if buf[i] != 0xFF:
            return -1
        m = buf[i + 1]
        if m == 0xFF:
            i += 1
            continue
        if m == marker:
            return i
        if m in (0xD8, 0x01) or 0xD0 <= m <= 0xD7:
            i += 2
            continue
        i += 2 + ((buf[i + 2] << 8) | buf[i + 3])
    return -1


def prepare(jpeg: bytes, limit: int | None = JPEG_LIMIT_T5L1):
    """Return (width, height, header_len, padded_jpeg) as the display stores them."""
    data = bytearray(jpeg)
    if data[:2] != b"\xff\xd8":
        raise ValueError("not a JPEG")
    sof = _find_marker(data, 0xC0)
    if sof < 0:
        raise ValueError("baseline SOF0 required (progressive JPEG is not accepted)")
    height, width = struct.unpack_from(">HH", data, sof + 5)
    com = _find_marker(data, 0xFE)
    if com >= 0:
        del data[com:com + 2 + ((data[com + 2] << 8) | data[com + 3])]
    if limit is not None and len(data) > limit:
        raise ValueError(f"JPEG is {len(data)} bytes, limit is {limit}")
    sos = _find_marker(data, 0xDA)
    if sos < 0:
        raise ValueError("no SOS marker")
    seglen = (data[sos + 2] << 8) | data[sos + 3]
    r = (sos + 2 + seglen + 10) % 4
    if r:
        # filler is 0xFF, not 0x00: the display's decoder expects JPEG fill bytes here
        data[sos + 2 + seglen:sos + 2 + seglen] = b"\xff" * (4 - r)
        seglen += 4 - r
        data[sos + 2:sos + 4] = struct.pack(">H", seglen)
    r = (len(data) + 10) % 4
    if r:
        data += b"\x00" * (4 - r)
    data += b"\x00" * 8
    return width, height, sos + 2 + seglen, bytes(data)


def encode_image(img, quality: int = 90, size=None) -> bytes:
    """Pillow image -> baseline JPEG bytes (no EXIF, no comment)."""
    if size and img.size != size:
        img = img.resize(size)
    if img.mode != "RGB":
        img = img.convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=quality, progressive=False, optimize=False)
    return buf.getvalue()


def build(images: dict, limit: int | None = JPEG_LIMIT_T5L1) -> bytes:
    """`images` maps image id -> JPEG bytes (already encoded). Returns the .icl bytes."""
    if not images:
        raise ValueError("empty image library")
    max_id = max(images)
    start = 16 + 4 * (max_id + 1)
    index = bytearray(4 * (max_id + 1))
    body = bytearray()
    for i in range(max_id + 1):
        if i not in images:
            continue
        w, h, hl, data = prepare(images[i], limit)
        index[4 * i:4 * i + 4] = (start + len(body)).to_bytes(4, "big")
        body += struct.pack(">HHHI", w, h, hl, len(data) - hl) + data
    total = start + len(body)
    out = bytearray(MAGIC + b"\x00\x00")
    out += struct.pack(">I", total - 8)
    out += bytes([4]) + struct.pack(">H", max_id) + bytes([0])
    out += index + body
    out[6:8] = crc16(bytes(out[8:])).to_bytes(2, "little")
    return bytes(out)


def parse(data: bytes) -> dict:
    """Return {image id: jpeg bytes} restored from an .icl."""
    if data[:6] != MAGIC:
        raise ValueError(f"not a DGUS_3 ICL (magic {data[:6]!r})")
    # The header declares the highest image id, but vendor files are not consistent
    # (some store a count instead), so walk the index until an entry stops looking
    # like a valid image and trust the offsets.
    declared = struct.unpack_from(">H", data, 13)[0]
    out = {}
    for i in range(declared + 2):
        if 20 + 4 * i > len(data):
            break
        off = int.from_bytes(data[16 + 4 * i:20 + 4 * i], "big")
        if not off:
            continue
        if off + 10 > len(data) or off < 16:
            continue
        w, h, hl, dl = struct.unpack_from(">HHHI", data, off)
        out[i] = _restore(data[off + 10:off + 10 + hl], data[off + 10 + hl:off + 10 + hl + dl])
    return out


def _restore(header: bytes, data: bytes) -> bytes:
    """Undo the SOS inflation and trailing padding so the JPEG decodes normally."""
    h = bytearray(header)
    sos = h.rfind(b"\xff\xda")
    if sos >= 0:
        stored = (h[sos + 2] << 8) | h[sos + 3]
        real = 6 + 2 * h[sos + 4]
        if stored > real:
            del h[sos + 2 + real:sos + 2 + stored]
            h[sos + 2:sos + 4] = struct.pack(">H", real)
    out = bytes(h) + bytes(data)
    end = out.rfind(b"\xff\xd9")
    return out[:end + 2] if end > 0 else out
