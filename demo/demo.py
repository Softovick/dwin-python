#!/usr/bin/env python3
"""Run the bilingual demo firmware over UART.

    python demo/build.py                       # out/DWIN_SET, out/lang.json, out/ui.json
    python demo/demo.py --port COM3            # drive the panel

The panel is a thin client: labels, values, the bar, both curves and the system page are
written here. The two background libraries are switched through ``ui.json`` whenever a
page that lives in the second one is shown.
"""

from __future__ import annotations

import argparse
import math
import socket
import subprocess
import sys
import time
from pathlib import Path

from dwin import DWIN
from dwin.adv import charts
from dwin.discovery import candidates, find_display
from dwin.screens import Screens

VP_KEY = 0x6500
VP_VALUE = 0x6510
VP_BAR = 0x6520
VP_PCT = 0x6530
VP_INPUT = 0x6540
SYS_ROWS = (0x6550, 0x6570, 0x6590, 0x65D0)
NET_ROWS = (0x6610, 0x6630, 0x6650)
LANG_KEYS = {0x01: "en", 0x02: "ru"}
QUIET = False


def log(text: str) -> None:
    if not QUIET:
        print(time.strftime("%H:%M:%S") + "  " + text, flush=True)


def put_text(d: DWIN, vp: int, text: str, words: int = 40) -> None:
    data = text.encode("cp1251", errors="replace")[:words * 2 - 1].ljust(words * 2, b"\x00")
    d.write_vp(vp, [int.from_bytes(data[i:i + 2], "big") for i in range(0, len(data), 2)])


def set_language(d: DWIN, lang: dict, name: str) -> None:
    for key, text in lang["languages"][name].items():
        put_text(d, lang["vps"][key], text)


def net_rows(limit: int = 3) -> list[str]:
    lines: list[str] = []
    try:
        out = subprocess.run(["ip", "-j", "addr"], capture_output=True, text=True,
                             timeout=2).stdout
        import json
        for iface in json.loads(out or "[]"):
            name = iface.get("ifname", "")
            if name.startswith(("docker", "br-", "veth", "virbr")):
                continue
            ips = [f"{i.get('local')}/{i.get('prefixlen', '?')}"
                   for i in iface.get("addr_info", []) if i.get("family") == "inet"]
            state = "up" if iface.get("operstate") == "UP" else iface.get("operstate", "?")
            lines.append(f"{name}  {' '.join(ips)}" if ips else f"{name}  ({state})")
    except (OSError, ValueError, subprocess.SubprocessError, ImportError):
        pass
    if not lines:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect(("192.0.2.1", 9))
                lines.append(f"default  {s.getsockname()[0]}")
        except OSError:
            lines.append("no network")
    if len(lines) > limit:
        lines = lines[:limit - 1] + [f"+{len(lines) - limit + 1} more"]
    return [line[:31] for line in lines]


def uptime() -> str:
    try:
        secs = float(Path("/proc/uptime").read_text().split()[0])
    except (OSError, ValueError):
        return time.strftime("booted %H:%M")
    h, m = divmod(int(secs) // 60, 60)
    return f"{h} h {m:02d} min"


def system_rows(d: DWIN) -> list[str]:
    ver = d.version()
    w, h = d.resolution()
    return [
        f"GUI {ver.get('gui', '?')} / OS {ver.get('os', '?')}",
        f"{max(w, h)}x{min(w, h)} px",
        socket.gethostname(),
        uptime(),
    ]


def resolve_port(requested: str, baud: int) -> str:
    if requested and requested != "auto":
        return requested
    found = find_display(baud)
    if not found:
        tried = ", ".join(candidates()) or "none"
        raise SystemExit(f"no DWIN display answered; tried: {tried}\n"
                         f"pass --port <name> if the panel is on another port")
    return found


def main(argv=None) -> int:
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default="auto")
    ap.add_argument("--lang", choices=("en", "ru"), default=None)
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--lang-file", default=str(here.parent / "out" / "lang.json"))
    ap.add_argument("--ui-file", default=str(here.parent / "out" / "ui.json"))
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--curve-period", type=float, default=0.12)
    args = ap.parse_args(argv)
    global QUIET
    QUIET = args.quiet

    import json
    lang = json.loads(Path(args.lang_file).read_text(encoding="utf-8"))
    screens = Screens.load(args.ui_file)
    current_lang = args.lang or lang["default"]
    port = resolve_port(args.port, args.baud)
    d = DWIN(port, timeout=1.0, retries=3)
    print(f"connected on {port}, language {current_lang}")
    try:
        screens.show_page(d, 0)
        set_language(d, lang, current_lang)
        for vp, text in zip(SYS_ROWS, system_rows(d)):
            put_text(d, vp, text, words=16)
        for vp, text in zip(NET_ROWS, net_rows(len(NET_ROWS))):
            put_text(d, vp, text, words=16)
        d.write_vp(VP_INPUT, [ord("h"), ord("i") << 8])

        d.start_clock(1.0)
        value, phase = 0, 0.0
        last_log, frame, last_page = 0.0, 0, 0
        icl_sent = screens.page_icl(0)
        while True:
            frame += 1
            for ev in d.poll_events(0):
                if ev.vp == VP_KEY:
                    code = ev.words[0] & 0xFF
                    if code in LANG_KEYS:
                        current_lang = LANG_KEYS[code]
                        set_language(d, lang, current_lang)
                        log(f"key 0x{code:02X}: language -> {current_lang}")
                    d.write_vp(VP_KEY, [0])
                elif ev.vp == VP_VALUE:
                    value = ev.words[0]
            page = d.current_page()
            if page != last_page:
                # A touch key switches the page; if the new page lives in the other
                # background library, select it and repaint the current page.
                icl = screens.page_icl(page)
                if icl != icl_sent:
                    d.set_background_icl(icl)
                    d.set_page(page)
                    icl_sent = icl
                last_page = page
                log(f"page {page} (background {icl})")
            value = (value + 7) % 1000
            d.write_vp(VP_VALUE, [value])
            percent = value * 100 // 1000
            d.write_vp(VP_BAR, [percent])
            d.write_vp(VP_PCT, [percent])
            phase += args.curve_period
            charts.push(d, 0, [int(500 + 400 * math.sin(phase))])
            charts.push(d, 1, [int(500 + 400 * math.sin(phase * 1.7 + 1.0))])
            if time.monotonic() - last_log >= 1.0:
                log(f"page {page} | value {value} ({percent}%) | lang {current_lang} | "
                    f"frame {frame}")
                last_log = time.monotonic()
            time.sleep(args.curve_period)
    except KeyboardInterrupt:
        print("\nstopped")
    finally:
        d.stop_clock()
        d.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
