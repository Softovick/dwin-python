from pathlib import Path

import pytest

from dwin.adv.disk import PART_START, SECTOR, image_from_dwin_set, make_image


def test_image_has_mbr_and_fat32_boot_sector(tmp_path):
    img = make_image(tmp_path / "fw.img", {"13_touch.bin": b"abc"}, size_mb=16)
    data = img.read_bytes()
    assert data[510:512] == b"\x55\xaa"
    assert data[446 + 4] == 0x0C
    base = PART_START * SECTOR
    assert data[base:base + 3] == b"\xeb\x58\x90"
    assert data[base + 82:base + 90] == b"FAT32   "


def test_files_are_readable_through_a_fat_driver(tmp_path):
    fs = pytest.importorskip("fs")
    img = make_image(tmp_path / "fw.img",
                     {"13_touch.bin": b"hello", "T5LCFG.CFG": bytes(range(48)),
                      "32_background.icl": b"x" * 9000}, size_mb=16)
    with fs.open_fs(f"fat://{img}?offset={PART_START * SECTOR}&read_only=true") as root:
        assert root.listdir("/") == ["DWIN_SET"]
        assert root.readbytes("/DWIN_SET/13_TOUCH.BIN") == b"hello"
        assert root.readbytes("/DWIN_SET/32_BACKG.ICL") == b"x" * 9000


def test_dwin_set_directory_packs(tmp_path):
    root = tmp_path / "DWIN_SET"
    root.mkdir()
    (root / "14_display.bin").write_bytes(b"display")
    path = image_from_dwin_set(root, tmp_path / "fw.img", size_mb=16)
    assert path.stat().st_size == 16 * 1024 * 1024
