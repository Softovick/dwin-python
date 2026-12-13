"""Create a bootable-looking FAT32 image with a DWIN_SET folder.

The panel's SD-card bootloader reads a plain FAT32 card, so a raw image is the most
convenient artefact for a manual update: ``dd`` it to a USB stick (or use balenaEtcher)
and power the display with the stick inserted.  Only the subset FAT32 needs for a
directory and files is written; there is no journal, no long names and no fragmentation.
"""

from __future__ import annotations

import struct
from pathlib import Path

SECTOR = 512
SPC = 8                 # 4 KiB clusters
RESERVED = 32
FATS = 2
PART_START = 2048       # 1 MiB alignment
ATTR_DIR = 0x10
ATTR_ARCHIVE = 0x20


def _short_name(name: str, used: set[str]) -> str:
    """8.3 upper-case name; collisions get a ~N suffix."""
    name = name.upper()
    base, dot, ext = name.rpartition(".")
    if not dot:
        base, ext = name, ""
    base = "".join(c for c in base if c.isalnum() or c in "_$~!#%&'()-@^`{}")[:8] or "FILE"
    ext = "".join(c for c in ext if c.isalnum())[:3]
    candidate = f"{base}.{ext}" if ext else base
    n = 1
    while candidate in used:
        suffix = f"~{n}"
        candidate = (base[:8 - len(suffix)] + suffix) + (f".{ext}" if ext else "")
        n += 1
    used.add(candidate)
    return candidate


def _entry(name11: bytes, attr: int, cluster: int, size: int) -> bytes:
    e = bytearray(32)
    e[0:11] = name11
    e[11] = attr
    struct.pack_into("<H", e, 20, (cluster >> 16) & 0xFFFF)
    struct.pack_into("<H", e, 26, cluster & 0xFFFF)
    struct.pack_into("<I", e, 28, size)
    return bytes(e)


def _name11(short: str) -> bytes:
    base, dot, ext = short.partition(".")
    return (base.ljust(8) + (ext if dot else "").ljust(3)).encode("ascii")[:11]


def _lba_to_offset(lba: int) -> int:
    return lba * SECTOR


def _fat32_geometry(total_sectors: int) -> tuple[int, int]:
    """Return (fat_sectors, data_sectors) for the partition."""
    fat = 1
    while True:
        clusters = (total_sectors - RESERVED - FATS * fat) // SPC
        need = ((clusters + 2) * 4 + SECTOR - 1) // SECTOR
        if need <= fat:
            return fat, clusters * SPC
        fat = need


def make_image(path, files: dict[str, bytes], size_mb: int = 64, label: str = "DWIN") -> Path:
    """Write a FAT32 image containing ``DWIN_SET/<files>``.

    Keys may be plain names (put into DWIN_SET) or paths beginning with DWIN_SET/.
    """
    path = Path(path)
    total_bytes = size_mb * 1024 * 1024
    part_sectors = total_bytes // SECTOR - PART_START
    fat_sectors, data_sectors = _fat32_geometry(part_sectors)
    first_data = RESERVED + FATS * fat_sectors
    clusters = data_sectors // SPC
    if clusters < 32:
        raise ValueError("image is too small for FAT32")
    image = bytearray(total_bytes)

    # --- MBR ---------------------------------------------------------
    mbr = bytearray(SECTOR)
    mbr[510:512] = b"\x55\xaa"
    pe = 446
    mbr[pe + 0] = 0x00                 # not bootable
    mbr[pe + 4] = 0x0C                 # FAT32 LBA
    struct.pack_into("<I", mbr, pe + 8, PART_START)
    struct.pack_into("<I", mbr, pe + 12, part_sectors)
    image[0:SECTOR] = mbr

    base = PART_START * SECTOR
    part = memoryview(image)[base:base + part_sectors * SECTOR]
    # --- boot sector -------------------------------------------------
    boot = bytearray(SECTOR)
    boot[0:3] = b"\xeb\x58\x90"
    boot[3:11] = b"MSWIN4.1"
    struct.pack_into("<H", boot, 11, SECTOR)
    boot[13] = SPC
    struct.pack_into("<H", boot, 14, RESERVED)
    boot[16] = FATS
    boot[21] = 0xF8
    struct.pack_into("<H", boot, 24, 63)
    struct.pack_into("<H", boot, 26, 255)
    struct.pack_into("<I", boot, 28, PART_START)
    struct.pack_into("<I", boot, 32, part_sectors)
    struct.pack_into("<I", boot, 36, fat_sectors)
    struct.pack_into("<H", boot, 40, 0)
    struct.pack_into("<H", boot, 42, 0)
    struct.pack_into("<I", boot, 44, 2)          # root cluster
    struct.pack_into("<H", boot, 48, 1)          # FSInfo
    struct.pack_into("<H", boot, 50, 6)          # backup boot
    boot[64] = 0x80
    boot[66] = 0x29
    struct.pack_into("<I", boot, 67, 0x20261213)
    boot[71:82] = label.encode("ascii")[:11].ljust(11)
    boot[82:90] = b"FAT32   "
    boot[510:512] = b"\x55\xaa"
    part[0:SECTOR] = boot
    part[6 * SECTOR:7 * SECTOR] = boot            # backup boot sector

    # --- FSInfo ------------------------------------------------------
    fsinfo = bytearray(SECTOR)
    struct.pack_into("<I", fsinfo, 0, 0x41615252)
    struct.pack_into("<I", fsinfo, 484, 0x61417272)
    struct.pack_into("<I", fsinfo, 488, clusters - 8)
    struct.pack_into("<I", fsinfo, 492, 3)
    struct.pack_into("<I", fsinfo, 508, 0xAA550000)
    part[SECTOR:2 * SECTOR] = fsinfo
    part[7 * SECTOR:8 * SECTOR] = fsinfo          # backup FSInfo

    # --- FAT ---------------------------------------------------------
    fat = bytearray(fat_sectors * SECTOR)
    struct.pack_into("<I", fat, 0, 0x0FFFFFF8)
    struct.pack_into("<I", fat, 4, 0x0FFFFFFF)
    struct.pack_into("<I", fat, 8, 0x0FFFFFFF)   # root directory cluster 2
    next_cluster = 3

    def alloc(data: bytes) -> int:
        nonlocal next_cluster
        if not data:
            return 0
        n = (len(data) + SPC * SECTOR - 1) // (SPC * SECTOR)
        first = next_cluster
        for i in range(n):
            c = first + i
            struct.pack_into("<I", fat, c * 4, 0x0FFFFFFF if i == n - 1 else c + 1)
        next_cluster += n
        if next_cluster >= clusters + 2:
            raise ValueError("image is full")
        for i in range(n):
            off = (first - 2 + i) * SPC * SECTOR
            part[first_data * SECTOR + off:first_data * SECTOR + off + SPC * SECTOR] = \
                data[i * SPC * SECTOR:(i + 1) * SPC * SECTOR].ljust(SPC * SECTOR, b"\x00")
        return first

    # Normalise destinations into DWIN_SET/.
    used: set[str] = set()
    names: dict[str, bytes] = {}
    for name, data in files.items():
        name = name.replace("\\", "/").lstrip("/")
        if name.startswith("DWIN_SET/"):
            name = name[len("DWIN_SET/"):]
        names[name] = data

    # Allocate data before the directories so their cluster numbers are compact.
    file_entries = []
    for name, data in sorted(names.items()):
        if "/" in name:
            raise ValueError(f"DWIN_SET image supports one directory level: {name}")
        short = _short_name(name, used)
        cluster = alloc(data)
        file_entries.append((_name11(short), cluster, len(data)))

    dir_cluster = next_cluster
    struct.pack_into("<I", fat, dir_cluster * 4, 0x0FFFFFFF)
    next_cluster += 1
    set_bytes = bytearray(SPC * SECTOR)
    at = 0
    for name11, cluster, size in file_entries:
        set_bytes[at:at + 32] = _entry(name11, ATTR_ARCHIVE, cluster, size)
        at += 32
    off = first_data * SECTOR + (2 - 2) * SPC * SECTOR
    root = bytearray(SPC * SECTOR)
    label11 = label.encode("ascii")[:11].ljust(11, b"\x00")
    root[0:32] = _entry(label11, 0x08, 0, 0)
    root[32:64] = _entry(_name11("DWIN_SET"), ATTR_DIR, dir_cluster, 0)
    part[off:off + len(root)] = root
    off = first_data * SECTOR + (dir_cluster - 2) * SPC * SECTOR
    # rewrite DWIN_SET directory with files, keeping the volume label in the root only
    part[off:off + len(set_bytes)] = set_bytes

    for i in range(FATS):
        start = (RESERVED + i * fat_sectors) * SECTOR
        part[start:start + len(fat)] = fat

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(image)
    return path


def image_from_dwin_set(dwin_set_dir, out_path, size_mb: int = 64,
                        include_cfg: bool = False) -> Path:
    """Pack a built DWIN_SET directory into a FAT32 image.

    ``T5LCFG.CFG`` is skipped by default: LCD timing and touch-controller bytes are
    panel-specific, and a CFG synthesised without a vendor base can leave a panel with
    wrong timings. Pass ``include_cfg=True`` only when the build used
    ``libraries.cfg_base`` taken from this panel.
    """
    root = Path(dwin_set_dir)
    files = {p.name: p.read_bytes() for p in sorted(root.iterdir()) if p.is_file()}
    if not include_cfg:
        files.pop("T5LCFG.CFG", None)
    return make_image(out_path, files, size_mb=size_mb)
