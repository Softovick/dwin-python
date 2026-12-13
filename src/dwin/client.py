"""DWIN DGUS II display client."""

from __future__ import annotations

import struct
import threading
import time

from . import protocol as p
from .transport import Transport


class Event:
    """Unsolicited frame pushed by the display (auto-upload of a changed VP)."""

    __slots__ = ("vp", "words", "raw")

    def __init__(self, vp: int, words, raw: bytes):
        self.vp = vp
        self.words = words
        self.raw = raw

    def __repr__(self) -> str:
        return f"VarEvent(vp=0x{self.vp:04X}, words={self.words})"


class TouchEvent(Event):
    """Frame for VP 0x0016: touch state and point."""

    __slots__ = ()

    @property
    def state(self) -> int:
        return self.words[0] & 0xFF

    @property
    def x(self) -> int:
        return self.words[1] if len(self.words) > 1 else 0

    @property
    def y(self) -> int:
        return self.words[2] if len(self.words) > 2 else 0

    def __repr__(self) -> str:
        names = {0: "release", 1: "press", 2: "lift", 3: "pressing"}
        return f"TouchEvent({names.get(self.state, self.state)}, x={self.x}, y={self.y})"


class DWIN:
    """Variable-memory client for a DWIN DGUS II display.

    d = DWIN("/dev/ttyUSB0")            # or DWIN(transport=FakeDisplay())
    d.write_vp(0x1000, [123])
    d.set_page(1)
    for ev in d.iter_events(): ...
    """

    def __init__(self, port: str | None = None, baudrate: int = 115200,
                 timeout: float = 0.5, crc: bool = False,
                 transport: Transport | None = None, inter_frame_delay: float = 0.0,
                 retries: int = 2):
        if transport is None:
            from .transport import SerialTransport

            if not port or port == "auto":
                # probe the host once: 0.2-1 s, and it removes the guess from every script
                from .discovery import candidates, find_display, from_env

                port = from_env()
                found = port or find_display(baudrate)
                if not found:
                    raise FileNotFoundError(
                        "no DWIN display answered; tried: " +
                        (", ".join(candidates()) or "none") +
                        "; pass the port explicitly")
                port = found
            transport = SerialTransport(port, baudrate)
        self._t = transport
        self.timeout = timeout
        self.crc = crc
        self.inter_frame_delay = inter_frame_delay
        self.retries = retries
        self._buf = bytearray()
        self._inbox: list[Event] = []
        self._listener: threading.Thread | None = None
        self._listener_stop = threading.Event()
        self._io = threading.RLock()
        self._clock: threading.Thread | None = None
        self._clock_stop = threading.Event()
        self._bg_icl: int | None = None

    # -- plumbing ------------------------------------------------------
    def close(self) -> None:
        self.stop_clock()
        self.stop_listener()
        self._t.close()

    def __enter__(self) -> "DWIN":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def _send(self, cmd: int, payload: bytes = b"") -> None:
        self._t.write(p.build_frame(cmd, payload, self.crc))
        if self.inter_frame_delay:
            time.sleep(self.inter_frame_delay)

    def _next_frame(self, deadline: float):
        while True:
            got = p.decode_frame(self._buf, self.crc)
            if got is not None:
                cmd, payload, used = got
                del self._buf[:used]
                return cmd, payload
            if time.monotonic() >= deadline:
                return None
            chunk = self._t.read(256)
            if chunk:
                self._buf += chunk

    def _dispatch(self, cmd: int, payload: bytes) -> None:
        if cmd == p.CMD_READ_VP and len(payload) >= 3:
            vp = int.from_bytes(payload[0:2], "big")
            words = p.bytes_to_words(payload[3:])
            cls = TouchEvent if vp == p.VP_TP_STATUS else Event
            self._inbox.append(cls(vp, words, payload))

    def transact(self, cmd: int, payload: bytes = b"", want: int | None = None,
                 want_vp: int | None = None, timeout: float | None = None,
                 retries: int | None = None) -> bytes:
        """Send one command and return the payload of the matching reply.

        Read commands are retried on timeout: a busy display (flash write in
        progress, GUI redraw) occasionally drops a frame.
        """
        attempts = (self.retries if retries is None else retries) + 1
        for attempt in range(attempts):
            try:
                with self._io:
                    return self._transact_once(cmd, payload, want, want_vp, timeout)
            except p.DWINTimeout:
                if attempt == attempts - 1:
                    raise
                self._buf.clear()
        raise AssertionError("unreachable")

    def _transact_once(self, cmd, payload, want, want_vp, timeout) -> bytes:
        want = cmd if want is None else want
        deadline = time.monotonic() + (self.timeout if timeout is None else timeout)
        self._send(cmd, payload)
        while True:
            frame = self._next_frame(deadline)
            if frame is None:
                raise p.DWINTimeout(
                    f"no reply to cmd 0x{cmd:02X} within "
                    f"{self.timeout if timeout is None else timeout}s")
            if frame[0] != want:
                self._dispatch(*frame)
                continue
            if want_vp is not None:
                got_vp = int.from_bytes(frame[1][0:2], "big") if len(frame[1]) >= 2 else -1
                if got_vp != want_vp:
                    self._dispatch(*frame)
                    continue
            return frame[1]

    # -- variable memory: words ---------------------------------------
    def read_vp(self, vp: int, words: int = 1, timeout: float | None = None):
        """Read `words` 16-bit words starting at VP."""
        if not 1 <= words <= 0xFFFF:
            raise ValueError("words must be 1..65535")
        vp &= 0xFFFF
        if words > _MAX_READ_WORDS:  # reply buffer is 240 bytes on real hardware
            out = []
            while words:
                n = min(words, _MAX_READ_WORDS)
                out += self.read_vp(vp, n, timeout)
                vp += n
                words -= n
            return out
        payload = struct.pack(">HB", vp, words)
        reply = self.transact(p.CMD_READ_VP, payload, want_vp=vp, timeout=timeout)
        return p.bytes_to_words(reply[3:])

    def write_vp(self, vp: int, words, ack: bool = True) -> None:
        """Write 16-bit words starting at VP; long blocks go out as several frames."""
        words = list(words)
        for i in range(0, len(words), _MAX_WRITE_WORDS):
            chunk = words[i:i + _MAX_WRITE_WORDS]
            reply = self.transact(p.CMD_WRITE_VP,
                                  struct.pack(">H", (vp + i) & 0xFFFF) + p.words_to_bytes(chunk),
                                  timeout=self.timeout)
            if ack and reply[:2] != p.ACK:
                raise p.DWINProtocolError(f"write not acknowledged: {reply!r}")

    def read_bytes(self, vp: int, n: int) -> bytes:
        return p.words_to_bytes(self.read_vp(vp, (n + 1) // 2))[:n]

    def write_text(self, vp: int, text: str, width: int = 40,
                   encoding: str = "cp1251") -> None:
        """Write a CP1251 string to a string VP, NUL-padded to `width` characters."""
        data = text.encode(encoding, errors="replace")[:width * 2 - 1]
        data = data.ljust(width * 2, b"\x00")
        self.write_vp(vp, [int.from_bytes(data[i:i + 2], "big")
                           for i in range(0, len(data), 2)])

    def write_bytes(self, vp: int, data: bytes) -> None:
        if len(data) % 2:
            data += b"\x00"
        self.write_vp(vp, p.bytes_to_words(data))

    # -- variable memory: double words --------------------------------
    def read_vd(self, addr: int, dwords: int = 1) -> bytes:
        """Read `dwords` 32-bit values from the flat byte-addressed space."""
        payload = _u24(addr) + bytes([dwords])
        reply = self.transact(p.CMD_READ_VD, payload)
        return reply[4:]

    def write_vd(self, addr: int, data: bytes) -> None:
        reply = self.transact(p.CMD_WRITE_VD, _u24(addr) + data)
        if reply[:2] != p.ACK:
            raise p.DWINProtocolError(f"write not acknowledged: {reply!r}")

    # -- registers (OS debug interface) -------------------------------
    def read_register(self, page: int, address: int, nbytes: int) -> bytes:
        reply = self.transact(p.CMD_READ_REG, bytes([page, address, nbytes]))
        return reply[3:3 + nbytes]

    def write_register(self, page: int, address: int, data: bytes) -> None:
        reply = self.transact(p.CMD_WRITE_REG, bytes([page, address]) + data)
        if reply[:2] != p.ACK:
            raise p.DWINProtocolError(f"register write not acknowledged: {reply!r}")

    # -- curve ---------------------------------------------------------
    def write_curve(self, ch_mode: int, values) -> None:
        """Push samples into the curve buffers (VP 0x1000-0x4FFF, one word each).

        `ch_mode` is a bitmask of channels, not an index: 0x01 is channel 0, 0x83 sends
        channels 0, 1 and 7 interleaved. Mask 0 sends nothing, so the display stays blank.
        The buffer advances by itself, so a long sample run is just several frames.
        """
        values = list(values)
        for i in range(0, len(values), _MAX_CURVE_WORDS):
            chunk = values[i:i + _MAX_CURVE_WORDS]
            reply = self.transact(p.CMD_WRITE_CURVE,
                                  bytes([ch_mode]) + p.words_to_bytes(chunk))
            if reply[:2] != p.ACK:
                raise p.DWINProtocolError(f"curve write not acknowledged: {reply!r}")

    # -- system --------------------------------------------------------
    def version(self) -> dict:
        """GUI/OS/CTP versions from VP 0x000E-0x000F."""
        w = self.read_vp(0x000E, 2)
        return {
            "ctp": w[0] & 0xFF,
            "gui": (w[1] >> 8) & 0xFF,
            "os": w[1] & 0xFF,
            "raw": w,
        }

    def resolution(self) -> tuple[int, int]:
        return self.read_vp(p.VP_LCD_HOR)[0], self.read_vp(p.VP_LCD_VER)[0]

    def current_page(self) -> int:
        return self.read_vp(p.VP_PAGE_NOW)[0]

    def set_page(self, page: int) -> None:
        """Switch page. The id is carried in one byte, so only 0..255 can be shown."""
        if not 0 <= page <= 255:
            raise ValueError("page id must be 0..255")
        self.write_vp(p.VP_PAGE_SET, [p.PAGE_SET_MAGIC, page])

    def set_background_icl(self, icl: int) -> None:
        """Select the background image library before showing a page that lives in it.

        VP 0x00DE is armed with 0x5A00, VP 0x00DF carries the file id (32, 33, ...).
        """
        self.write_vp(p.VP_BG_ICL_SWITCH, [0x5A00])
        self.write_vp(p.VP_BG_ICL, [icl & 0xFF])
        self._bg_icl = icl

    def show_page(self, page: int, icl: int | None = None) -> None:
        """Switch the background library when needed, then the page."""
        if icl and icl != self._bg_icl:
            self.set_background_icl(icl)
        self.set_page(page)

    def reset(self) -> None:
        """Soft-reset the panel (VP 0x0004). Not a power cycle: ignored by a wedged flash."""
        self.write_vp(p.VP_SYSTEM_RESET, list(p.RESET_MAGIC))
        self._bg_icl = None

    def gui_busy(self) -> bool:
        return self.read_vp(p.VP_GUI_STATUS)[0] != 0

    def rtc(self) -> dict:
        w = self.read_vp(p.VP_RTC, 4)
        b = struct.pack(">4H", *w)
        return {"year": 2000 + b[0], "month": b[1], "day": b[2], "week": b[3],
                "hour": b[4], "minute": b[5], "second": b[6]}

    def set_rtc(self, when) -> None:
        """when: dict with year/month/day/hour/minute/second (and optional week)."""
        y = when["year"] % 100
        week = when.get("week", 0)      # DGUS weeks are 0..6, 0 = Sunday
        data = bytes([y, when["month"], when["day"], week,
                      when["hour"], when["minute"], when["second"], 0])
        self.write_vp(p.VP_RTC, p.bytes_to_words(data))

    def sync_rtc(self, now=None) -> dict:
        """Set the panel clock from the host clock (local time) and return what was set."""
        import datetime as _dt
        now = now or _dt.datetime.now()
        when = {"year": now.year, "month": now.month, "day": now.day,
                "week": now.isoweekday() % 7,   # 0 = Sunday, 7 must not reach the panel
                "hour": now.hour, "minute": now.minute,
                "second": now.second}
        self.set_rtc(when)
        return when

    def brightness(self) -> int:
        return self.read_vp(p.VP_LED_NOW)[0] & 0xFF

    def set_brightness(self, pct: int) -> None:
        """Set backlight 0..100 % (works when standby control is off)."""
        pct = max(0, min(100, int(pct)))
        self.write_vp(p.VP_LED_CONFIG, [(pct << 8) | pct])

    def system_config(self) -> dict:
        """VP 0x0080: D3 D2 | D1 D0 (word0 = D3:D2, word1 = D1:D0)."""
        w0, w1 = self.read_vp(p.VP_SYSTEM_CONFIG, 2)
        d3, d2, d1, d0 = w0 >> 8, w0 & 0xFF, w1 >> 8, w1 & 0xFF
        return {
            "raw": [w0, w1],
            "enable": d3,
            "sensitivity": d2,
            "touch_mode": d1,
            "crc": (d0 >> 7) & 1,
            "load_22": (d0 >> 5) & 1,
            "auto_upload": (d0 >> 4) & 1,
            "touch_sound": (d0 >> 3) & 1,
            "standby": (d0 >> 2) & 1,
            "direction": d0 & 3,
        }

    def set_auto_upload(self, enabled: bool) -> None:
        """Enable the display to push `5A A5 .. 83 vp n data` on touch-driven VP writes.

        Writing D3 = 0x5A arms the one-shot "apply parameters" operation.
        """
        w0, w1 = self.read_vp(p.VP_SYSTEM_CONFIG, 2)
        d0 = w1 & 0xFF
        d0 = (d0 | 0x10) if enabled else (d0 & ~0x10)
        # D3 = 0x5A arms the one-shot apply; D2 (touch sensitivity) must be preserved.
        self.write_vp(p.VP_SYSTEM_CONFIG, [(0x5A << 8) | (w0 & 0xFF), (w1 & 0xFF00) | d0])

    def led_config(self) -> dict:
        """VP 0x0082: D3 = on brightness, D2 = standby brightness, D1:D0 = on time /10 ms."""
        w0, w1 = self.read_vp(p.VP_LED_CONFIG, 2)
        return {"brightness_on": w0 >> 8, "brightness_off": w0 & 0xFF,
                "on_time_10ms": w1, "raw": [w0, w1]}

    # -- events --------------------------------------------------------
    def poll_events(self, timeout: float = 0.0) -> list[Event]:
        """Collect events that arrived, optionally waiting `timeout` for more."""
        deadline = time.monotonic() + timeout
        while True:
            frame = self._next_frame(deadline)
            if frame is None:
                break
            self._dispatch(*frame)
        out, self._inbox = self._inbox, []
        return out

    def iter_events(self, timeout: float | None = None):
        """Yield events as they arrive; `timeout=None` never stops."""
        while True:
            events = self.poll_events(0.05 if timeout is None else timeout)
            for ev in events:
                yield ev
            if timeout is not None and not events:
                return

    def start_listener(self, callback) -> threading.Thread:
        """Call `callback(event)` for every pushed frame from a background thread."""
        if self._listener and self._listener.is_alive():
            return self._listener
        self._listener_stop.clear()

        def run():
            while not self._listener_stop.is_set():
                for ev in self.poll_events(0.05):
                    callback(ev)

        self._listener = threading.Thread(target=run, daemon=True)
        self._listener.start()
        return self._listener

    def start_clock(self, interval: float = 1.0) -> None:
        """Write the host clock to the panel every `interval` seconds, until stopped.

        This panel keeps whatever time it is given and does not advance it, so the only
        way to show a live clock is to push it. `stop_clock()` turns it off.
        """
        if self._clock and self._clock.is_alive():
            return
        self._clock_stop.clear()

        def run():
            while not self._clock_stop.is_set():
                try:
                    self.sync_rtc()
                except Exception:  # noqa: BLE001 - a dropped frame must not kill the clock
                    pass
                self._clock_stop.wait(interval)

        self._clock = threading.Thread(target=run, daemon=True)
        self._clock.start()

    def stop_clock(self) -> None:
        self._clock_stop.set()
        if self._clock:
            self._clock.join(timeout=2.0)
            self._clock = None

    def stop_listener(self) -> None:
        self._listener_stop.set()
        if self._listener:
            self._listener.join(timeout=1.0)
            self._listener = None

    def touch_status(self) -> dict:
        w = self.read_vp(p.VP_TP_STATUS, 3)
        return {"updated": (w[0] >> 8) == p.TOUCH_UPDATED_FLAG,
                "state": w[0] & 0xFF, "x": w[1], "y": w[2]}

    # -- firmware / flash ---------------------------------------------
    # External SPI NOR is addressed in 32 KiB blocks; a "slot" (file id, e.g. 32 for
    # 32.icl) is 256 KiB = 8 blocks. Data is staged in variable memory first, then a
    # 0x00AA command copies a block. The delay field keeps the GUI from redrawing
    # while flash is half-written: 6 s is what DWIN's own AllTool uses and is required
    # for the active 32.icl (a short delay hangs the display; recover via SD card).
    FLASH_BLOCK = 32 * 1024
    FLASH_SLOT = 256 * 1024
    STAGING_VP = 0x8000

    # -- update notice ------------------------------------------------
    # A flash download takes a minute and the panel is unusable meanwhile. The default
    # sequence is: show the project's notice page, freeze the GUI on it, write, reset.
    # The notice page must be built from text widgets only (font 0# lives in the kernel),
    # so it still renders while the image library is being rewritten.

    def wait_idle(self, timeout: float = 2.0) -> None:
        """Refuse to start a second flash operation while the previous one is running."""
        deadline = time.monotonic() + timeout
        while self.read_vp(p.VP_EXTERNAL_FLASH)[0] >> 8 == 0x5A:
            if time.monotonic() > deadline:
                raise p.DWINError(
                    "the panel is still busy with a flash operation; power-cycle it "
                    "before flashing again")
            time.sleep(0.1)

    def begin_update(self, page: int | None = None, progress_vp: int | None = None,
                     settle: float = 0.35, pause: float = 2.0, clear=None) -> None:
        """Show the "updating" page before touching flash.

        With a `progress_vp` the GUI is left running so the page can show a percentage -
        each 32 KiB block already pauses the refresh through the delay field. Without one
        the GUI is frozen on the notice page, which is the safest state while the image
        library is being replaced.
        """
        if page is not None:
            self.set_page(page)
            time.sleep(settle)          # let the page render first
            if clear is not None:
                # A graphics widget repaints when its VP *changes*, and 22.bin already loaded
                # this exact list at boot - so send an empty list (terminator only) first,
                # otherwise the identical bytes can be a silent no-op.
                self.write_vp(clear[0], [0xFF00])
                self.write_vp(clear[0], list(clear[1]))
            if progress_vp is not None:
                self.write_vp(progress_vp, [0])
        if progress_vp is None:
            self.stop_refresh()
            time.sleep(pause)           # let the freeze land on the notice frame

    def end_update(self, wait: float = 6.0) -> None:
        """Reboot into the freshly written project and wait until it answers again."""
        self.reset()
        self.wait_ready(wait)

    def wait_ready(self, timeout: float = 6.0, interval: float = 0.2) -> bool:
        """Block until the panel answers a version read (commands sent during boot are lost)."""
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                if self.read_vp(p.VP_VERSION, 1, timeout=0.3):
                    return True
            except p.DWINError:
                pass
            time.sleep(interval)
        return False

    def upload_files(self, files, delay_ms: int = 20, notice_page: int | None = None,
                     progress_vp: int | None = None, progress=None, clear=None) -> list:
        """Write several files to flash, showing the update notice and reporting progress.

        `files` is an iterable of (slot, bytes) or (slot, bytes, name). Image libraries
        (slot >= 32) are written last, so the notice page and the touch/display tables are
        already valid while the big libraries are being replaced.
        """
        items = []
        for entry in files:
            slot, data = entry[0], entry[1]
            items.append((slot, data))
        items.sort(key=lambda it: (it[0] >= 32, it[0]))
        self.begin_update(notice_page, progress_vp, clear=clear)
        total = sum(len(d) for _, d in items) or 1
        done = 0
        written = []
        for slot, data in items:
            def block_progress(slot_done, slot_total, slot=slot, base=done, length=len(data)):
                overall = base + slot_done
                if progress_vp is not None:
                    self.write_vp(progress_vp, [min(100, 100 * overall // total)])
                if progress:
                    progress(overall, total)

            self.upload_slot(slot, data, delay_ms=delay_ms, progress=block_progress)
            done += len(data)
            written.append(slot)
        return written

    def stop_refresh(self) -> None:
        """Freeze the DGUS GUI refresh (VP 0x00FC) before a flash download."""
        self.write_vp(0x00FC, [0x55AA, 0x5AA5])

    def show_notice(self, page: int, progress_vp: int, clear_vp: int | None = None,
                    clear_words=None, lines=()) -> None:
        """Show the compiler's update page and fill its title/progress VPs.

        The page is generated from text widgets only, so it keeps rendering while the
        image libraries are rewritten. Call it after the full 14.bin was written and the panel reset.
        """
        self.set_page(page)
        time.sleep(0.35)
        # A command sent while the panel is still booting can be lost; one retry makes the
        # early notice reliable after reset.
        if self.current_page() != page:
            self.set_page(page)
            time.sleep(0.35)
        if clear_vp is not None and clear_words:
            # A graphics widget repaints on a VP change; an identical list can be a no-op.
            self.write_vp(clear_vp, [0xFF00])
            self.write_vp(clear_vp, list(clear_words))
        for vp, data in lines:
            if len(data) % 2:
                data += b"\x00"
            self.write_vp(vp, p.bytes_to_words(data))
        self.write_vp(progress_vp, [0])

    def _flash_busy(self) -> bool:
        return self.read_vp(p.VP_EXTERNAL_FLASH)[0] >> 8 == 0x5A

    def _wait_flash(self, timeout: float, what: str) -> None:
        deadline = time.monotonic() + timeout
        time.sleep(0.02)
        while self._flash_busy():
            if time.monotonic() > deadline:
                raise p.DWINTimeout(f"{what} did not finish")
            time.sleep(0.02)

    def flash_write_block(self, block: int, data: bytes, delay_ms: int = 20,
                          poll_timeout: float = 8.0) -> None:
        """Copy up to 32 KiB from staging RAM into external flash block `block`."""
        if len(data) > self.FLASH_BLOCK:
            raise ValueError("block is 32 KiB")
        self._stage(data.ljust(self.FLASH_BLOCK, b"\xff"), self.STAGING_VP)
        self.write_vp(p.VP_EXTERNAL_FLASH,
                      [0x5A02, block & 0xFFFF, self.STAGING_VP, delay_ms & 0xFFFF, 0, 0])
        self._wait_flash(poll_timeout, f"flash block 0x{block:04X} write")

    def _stage(self, data: bytes, vp: int) -> None:
        """Write bytes into variable memory in frame-sized chunks."""
        step = 240  # payload bytes per 0x82 frame
        for off in range(0, len(data), step):
            chunk = data[off:off + step]
            if len(chunk) % 2:
                chunk += b"\x00"
            self.write_vp(vp + off // 2, p.bytes_to_words(chunk))

    def upload_slot(self, slot: int, data: bytes, delay_ms: int = 20, progress=None) -> None:
        """Write a file into its 256 KiB slot (13/14/22/font/icl) via 32 KiB blocks."""
        blocks = (len(data) + self.FLASH_BLOCK - 1) // self.FLASH_BLOCK
        for i in range(blocks):
            chunk = data[i * self.FLASH_BLOCK:(i + 1) * self.FLASH_BLOCK]
            self.flash_write_block(slot * 8 + i, chunk, delay_ms=delay_ms)
            if progress:
                progress(min((i + 1) * self.FLASH_BLOCK, len(data)), len(data))

    def flash_read(self, slot: int, offset: int = 0, nbytes: int = 0x1000,
                   poll_timeout: float = 5.0) -> bytes:
        """Read external flash back over UART. Slots 0-15 are not readable by the kernel."""
        if slot < 16:
            raise ValueError("only slots >= 16 can be read back over UART")
        if offset % 2 or nbytes % 2:
            raise ValueError("offset and nbytes must be even")
        out = bytearray()
        step = 0x2000 * 2  # 16 KiB per read
        for off in range(offset, offset + nbytes, step):
            n = min(step, offset + nbytes - off) // 2
            w = off // 2
            self.write_vp(p.VP_EXTERNAL_FLASH,
                          [0x5A01, (slot << 8) | ((w >> 16) & 0xFF), w & 0xFFFF,
                           self.STAGING_VP, n, 0])
            # Readback reports no busy flag (VP 0x00AA clears at once), so wait for the
            # kernel to finish copying ~4 KB per ms before pulling the data back out.
            time.sleep(0.02 + n * 2 / 1024 * 0.004)
            out += _read_long(self, self.STAGING_VP, n)
        return bytes(out)

    def backup_flash(self, out_dir, slots=range(16, 64), slot_size: int | None = None) -> list:
        """Dump every readable slot to `out_dir/slot_XX.bin`; returns written paths."""
        import os

        size = slot_size or self.FLASH_SLOT
        os.makedirs(out_dir, exist_ok=True)
        written = []
        for slot in slots:
            data = self.flash_read(slot, 0, size)
            if not any(data) or data == b"\xff" * len(data):
                continue
            path = os.path.join(out_dir, f"slot_{slot:02x}.bin")
            with open(path, "wb") as fh:
                fh.write(data)
            written.append(path)
        return written

    def os_update_command(self, sram_addr: int, file_type: int = 0x10) -> None:
        """Ask the OS core to install a program staged at `sram_addr` (0x10 = DWIN OS)."""
        self.write_vp(p.VP_OS_UPDATE, [(0x5A << 8) | file_type, sram_addr & 0xFFFF])

    def upload_dwin_os(self, data: bytes, ram_vp: int | None = None,
                       poll_timeout: float = 15.0) -> None:
        """Stage a DWIN OS / 8051 patch and let the OS core flash it (advanced)."""
        ram_vp = self.STAGING_VP if ram_vp is None else ram_vp
        self._stage(data.ljust(28 * 1024 if len(data) <= 28 * 1024 else len(data), b"\x00"), ram_vp)
        self.os_update_command(ram_vp)
        deadline = time.monotonic() + poll_timeout
        time.sleep(0.05)
        while self.read_vp(p.VP_OS_UPDATE)[0] >> 8 == 0x5A:
            if time.monotonic() > deadline:
                raise p.DWINTimeout("OS update did not finish")
            time.sleep(0.05)


# Largest read the display answers in one frame: 120 words (240 bytes). The guide
# says 125, but the kernel's reply buffer is 240 bytes and longer reads time out.
_MAX_READ_WORDS = 0x78
_MAX_WRITE_WORDS = (p.MAX_PAYLOAD - 2) // 2   # 123: a write frame carries a 2-byte VP
_MAX_CURVE_WORDS = (p.MAX_PAYLOAD - 1) // 2   # 124: the curve frame carries a channel byte


def _u24(v: int) -> bytes:
    return bytes([(v >> 16) & 0xFF, (v >> 8) & 0xFF, v & 0xFF])


def _read_long(dev: "DWIN", vp: int, nwords: int) -> bytes:
    out = bytearray()
    while nwords:
        n = min(nwords, _MAX_READ_WORDS)
        out += p.words_to_bytes(dev.read_vp(vp, n))
        vp += n
        nwords -= n
    return bytes(out)
