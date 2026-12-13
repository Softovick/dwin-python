"""Find the panel on the serial ports of this host.

Every runtime takes `--port auto` (the default): the candidates below are probed with
the one-word version read, and the first port that answers with a 0x5A 0xA5 frame wins.
A wrong port almost never answers, so the probe costs a few hundred milliseconds.
"""
from __future__ import annotations

import glob
import os
import sys
from pathlib import Path

VERSION_READ = bytes((0x5A, 0xA5, 0x04, 0x83, 0x00, 0x0F, 0x01))


def console_ports(cmdline: str) -> set[str]:
    """`/dev/...` names a kernel `console=` argument prints to: never probe those."""
    names = set()
    for token in cmdline.split():
        if not token.startswith("console="):
            continue
        name = token.split("=", 1)[1].split(",", 1)[0]
        if name.startswith("tty"):
            names.add("/dev/" + name)
    return names


def candidates() -> list[str]:
    """Port names worth probing, most likely first."""
    if sys.platform.startswith("win"):
        return [f"COM{n}" for n in range(1, 21)]
    if sys.platform == "darwin":
        return sorted(glob.glob("/dev/cu.usb*") + glob.glob("/dev/tty.usb*"))
    ports = sorted(glob.glob("/dev/serial/by-id/*"))
    ports += sorted(glob.glob("/dev/ttyUSB*"))
    ports += sorted(glob.glob("/dev/ttyACM*"))
    # boards wire the panel to an on-board UART, which shows up as ttyS*/ttyAMA*
    skip = console_ports(_cmdline())
    ports += [p for p in sorted(glob.glob("/dev/ttyS*") + glob.glob("/dev/ttyAMA*"))
              if p not in skip]
    return ports


def _cmdline() -> str:
    try:
        return Path("/proc/cmdline").read_text()
    except OSError:
        return ""


def probe(port: str, baudrate: int = 115200, timeout: float = 0.25) -> bool:
    """True when the port answers the version read."""
    try:
        import serial
    except ImportError as exc:  # pragma: no cover - reported by the caller
        raise ModuleNotFoundError("pyserial is required for serial access") from exc
    try:
        with serial.Serial(port, baudrate, timeout=timeout) as ser:
            ser.reset_input_buffer()
            ser.write(VERSION_READ)
            answer = ser.read(8)
    except (serial.SerialException, OSError):
        return False
    # a getty on the port echoes our own frame back (7 bytes, length 0x04); the panel
    # answers a read with 5A A5 06 83 <vp> <words> <data>, so match the whole header
    return answer[:6] == b"\x5a\xa5\x06\x83" + VERSION_READ[4:6]


def from_env() -> str | None:
    """`DWIN_PORT` lets a machine pin the port without touching every command line."""
    value = os.environ.get("DWIN_PORT", "").strip()
    return value or None


def find_display(baudrate: int = 115200) -> str | None:
    """The first port that looks like a DWIN panel, or None."""
    for port in candidates():
        if probe(port, baudrate):
            return port
    return None
