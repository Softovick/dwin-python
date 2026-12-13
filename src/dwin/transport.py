"""Byte transports. A transport only needs `write(bytes)` and `read(n) -> bytes`."""

from __future__ import annotations

import time


class Transport:
    def write(self, data: bytes) -> None:  # pragma: no cover - interface
        raise NotImplementedError

    def read(self, n: int) -> bytes:  # pragma: no cover - interface
        raise NotImplementedError

    def reset_input(self) -> None:
        """Drop bytes already received (best effort)."""

    def close(self) -> None:  # pragma: no cover - interface
        pass


class SerialTransport(Transport):
    """CPython transport over pyserial."""

    def __init__(self, port: str = "/dev/ttyUSB0", baudrate: int = 115200,
                 timeout: float = 0.01):
        import serial

        self._ser = serial.Serial(port, baudrate, timeout=timeout)

    def write(self, data: bytes) -> None:
        self._ser.write(data)
        self._ser.flush()

    def read(self, n: int) -> bytes:
        return self._ser.read(n)

    def reset_input(self) -> None:
        self._ser.reset_input_buffer()

    def close(self) -> None:
        self._ser.close()

    @property
    def port(self) -> str:
        return self._ser.port

    @property
    def baudrate(self) -> int:
        return self._ser.baudrate


class UARTTransport(Transport):
    """MicroPython transport over machine.UART.

    uart = UART(1, baudrate=115200, tx=17, rx=16)
    """

    def __init__(self, uart):
        self._uart = uart

    def write(self, data: bytes) -> None:
        self._uart.write(data)

    def read(self, n: int) -> bytes:
        return self._uart.read(n) or b""

    def reset_input(self) -> None:
        while self._uart.any():
            self._uart.read()

    def close(self) -> None:
        self._uart.deinit()


class SocketTransport(Transport):
    """Transport over a raw TCP UART bridge (ser2net, ESP-Link, socat)."""

    def __init__(self, host: str, port: int, timeout: float = 0.05):
        import socket

        self._sock = socket.create_connection((host, port), timeout=timeout)
        self._sock.settimeout(timeout)

    def write(self, data: bytes) -> None:
        self._sock.sendall(data)

    def read(self, n: int) -> bytes:
        try:
            return self._sock.recv(n)
        except TimeoutError:
            return b""

    def close(self) -> None:
        self._sock.close()


class FakeDisplay(Transport):
    """In-memory DGUS simulator: a FIFO of 4 KiB words backed by a dict of frames.

    Only used by the test-suite; implements 82/83/84/86/87 and system registers.
    """

    def __init__(self, words=0x10000):
        self.mem = [0] * words
        self.out = bytearray()
        self._pending = bytearray()
        self.flash: dict[int, bytes] = {}
        self.flash_order: list[int] = []
        self.writes: list[tuple[int, list[int]]] = []

    # -- transport -----------------------------------------------------
    def write(self, data: bytes) -> None:
        self._pending += data
        from .protocol import HEADER, decode_frame

        while True:
            got = decode_frame(self._pending)
            if got is None:
                # discard broken prefix if no header left
                if b"\x5a\xa5" not in self._pending and len(self._pending) > 2:
                    self._pending.clear()
                return
            cmd, payload, used = got
            del self._pending[:used]
            self._handle(cmd, payload)

    def read(self, n: int) -> bytes:
        chunk = bytes(self.out[:n])
        del self.out[:n]
        return chunk

    def reset_input(self) -> None:
        self.out.clear()

    # -- device --------------------------------------------------------
    def _reply(self, cmd: int, payload: bytes) -> None:
        from .protocol import build_frame

        self.out += build_frame(cmd, payload)

    def _handle(self, cmd: int, p: bytes) -> None:
        from .protocol import (
            ACK, CMD_READ_VP, CMD_WRITE_VD, CMD_WRITE_VP, bytes_to_words, words_to_bytes,
        )

        if cmd == CMD_WRITE_VP:
            vp = int.from_bytes(p[0:2], "big")
            words = bytes_to_words(p[2:])
            self.mem[vp:vp + len(words)] = words
            self.writes.append((vp, words))
            if vp == 0x0084 and len(words) >= 2 and words[0] == 0x5A01:
                self.mem[0x0014] = words[1]
            if vp == 0x00DE and words and words[0] == 0x5A00:
                self.mem[0x00DE] = 0x5A00
            if vp == 0x00AA and len(words) >= 4 and (words[0] >> 8) == 0x5A:
                mode = words[0] & 0xFF
                if mode == 0x02:
                    block, staging = words[1], words[2]
                    self.flash[block] = words_to_bytes(self.mem[staging:staging + 0x4000])
                    self.flash_order.append(block)
                    self.mem[0x00AA] = 0x0002
                elif mode == 0x01:
                    slot = words[1] >> 8
                    word = ((words[1] & 0xFF) << 16) | words[2]
                    count = words[4]
                    blob = b"".join(self.flash.get(slot * 8 + i, b"\x00" * 0x8000)
                                     for i in range(8))
                    data = blob[word * 2:word * 2 + count * 2].ljust(count * 2, b"\x00")
                    self.mem[staging:staging + count] = bytes_to_words(data)
                    self.mem[0x00AA] = 0x0002
            self._reply(cmd, ACK)
        elif cmd == CMD_READ_VP:
            vp = int.from_bytes(p[0:2], "big")
            n = p[2]
            self._reply(cmd, p[0:2] + bytes([n]) + words_to_bytes(self.mem[vp:vp + n]))
        elif cmd == CMD_WRITE_VD:
            self._reply(cmd, ACK)
        elif cmd == 0x87:
            self._reply(cmd, p[0:3] + bytes([p[3]]) + b"\x00" * (p[3] * 4))
        elif cmd == 0x84:
            self._reply(cmd, ACK)
        else:
            self._reply(cmd, ACK)
