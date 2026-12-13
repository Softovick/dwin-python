import struct

import pytest

from dwin import DWIN, DWINTimeout
from dwin.protocol import build_frame, crc16, decode_frame, words_to_bytes
from dwin.transport import FakeDisplay
from dwin.values import decode, f32, fixed, text_to_words, to_words, words_to_text


def test_crc_examples_from_manual():
    assert crc16(b"\x83\x00\x0f\x01") == 0x90ED
    assert crc16(b"\x82\x10\x00\x31\x32") == 0x9BCC


def test_frame_roundtrip_with_and_without_crc():
    for crc in (False, True):
        frame = build_frame(0x82, b"\x10\x00\x31\x32", crc=crc)
        cmd, payload, used = decode_frame(frame + b"tail", crc=crc)
        assert (cmd, payload, used) == (0x82, b"\x10\x00\x31\x32", len(frame))


def test_session_reads_writes_events_and_pages():
    fake = FakeDisplay()
    d = DWIN(transport=fake)
    d.write_vp(0x5001, [1, 2, 3])
    assert d.read_vp(0x5001, 3) == [1, 2, 3]
    d.set_page(7)
    assert d.current_page() == 7
    d.set_background_icl(33)
    assert fake.mem[0x00DE] == 0x5A00 and fake.mem[0x00DF] == 33
    d.reset()
    assert fake.mem[0x0004] == 0x55AA and fake.mem[0x0005] == 0x5AA5


def test_values_roundtrip():
    assert to_words(0x12345678, size=4) == [0x1234, 0x5678]
    assert decode([0x1234, 0x5678], size=4) == 0x12345678
    assert decode([0xFFFF], signed=True) == -1
    assert to_words(-2, signed=True) == [0xFFFE]
    assert to_fixed_words(12.34) == [0x04D2]
    assert fixed([0x04D2], 2) == 12.34
    words = [struct.unpack(">H", struct.pack(">f", 1.5)[i:i + 2])[0] for i in (0, 2)]
    assert f32(words) == 1.5


def to_fixed_words(value):
    return to_words(round(value * 100), signed=True)


def test_text_roundtrip_cp1251():
    words = text_to_words("привет", "cp1251")
    assert words_to_text(words, "cp1251") == "привет"


def test_fake_display_flash_write_and_read():
    fake = FakeDisplay()
    d = DWIN(transport=fake)
    d.upload_slot(16, b"abc")
    assert len(fake.flash[16 * 8]) == 32 * 1024
    assert fake.flash[16 * 8][:3] == b"abc"
    d.close()
