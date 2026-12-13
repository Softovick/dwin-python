"""dwin command line utility.

    dwin info                     # version, resolution, page, backlight
    dwin read 0x1000 4            # read 4 words
    dwin write 0x1000 1 2 3       # write words
    dwin write --bytes 0x1000 "Hi"
    dwin page                     # current page
    dwin page 3                   # switch page
    dwin events --seconds 10      # print pushed frames
    dwin backup out/              # dump external flash slots 16..63
    dwin flash-read 32 0 4096 f.bin
    dwin upload 32 32.icl         # write a file to its flash slot
    dwin build project.yaml out/  # YAML -> out/DWIN_SET + preview + lang.json
    dwin push  project.yaml       # build, then write it over UART
    dwin disk  out/DWIN_SET f.img # FAT32 image for a manual SD-card update
    dwin reset
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from .client import DWIN


def _int(s: str) -> int:
    return int(s, 0)


def _parse(rest) -> list:
    out = []
    for item in rest:
        if item.startswith(("0x", "0X")):
            out.append(int(item, 16))
        elif item.startswith("0b"):
            out.append(int(item, 2))
        else:
            out.append(int(item, 0))
    return out


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="dwin", description="DWIN DGUS II display utility")
    ap.add_argument("-p", "--port", default="auto",
                    help="serial port, or auto to probe the host's ports")
    ap.add_argument("-b", "--baudrate", type=int, default=115200)
    ap.add_argument("--crc", action="store_true", help="frame CRC16 is enabled on the display")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("info")
    p = sub.add_parser("read")
    p.add_argument("vp", type=_int)
    p.add_argument("words", type=_int, nargs="?", default=1)
    p = sub.add_parser("write")
    p.add_argument("vp", type=_int)
    p.add_argument("values", nargs="+")
    p.add_argument("--bytes", action="store_true", help="values are a single text/hex string")
    p = sub.add_parser("page")
    p.add_argument("n", type=_int, nargs="?")
    p = sub.add_parser("events")
    p.add_argument("--seconds", type=float, default=5.0)
    p = sub.add_parser("touch")
    p = sub.add_parser("clock")
    p.add_argument("--interval", type=float, default=1.0,
                   help="seconds between host->panel clock writes")
    p = sub.add_parser("reset")
    p = sub.add_parser("brightness")
    p.add_argument("pct", type=_int, nargs="?")
    p = sub.add_parser("backup")
    p.add_argument("outdir")
    p.add_argument("--slots", default="16-64")
    p = sub.add_parser("flash-read")
    p.add_argument("slot", type=_int)
    p.add_argument("offset", type=_int)
    p.add_argument("nbytes", type=_int)
    p.add_argument("outfile")
    p = sub.add_parser("upload")
    p.add_argument("slot", type=_int)
    p.add_argument("file")
    p.add_argument("--delay", type=int, default=20, help="ms the GUI stays paused per block")
    p.add_argument("--notice-page", type=_int, default=250,
                   help="page shown while flashing (0 = off); the compiler generates it")
    p.add_argument("--progress-vp", type=_int, default=0x5F00,
                   help="VP the notice page shows as a percentage (0 = no progress)")
    p = sub.add_parser("build", help="compile a YAML project into DWIN_SET")
    p.add_argument("project")
    p.add_argument("outdir", nargs="?", default="out")
    p.add_argument("--screen", help="target canvas WxH, e.g. 800x480")
    p.add_argument("--detect", action="store_true", help="read the size from the panel")
    p = sub.add_parser("push", help="compile and upload a YAML project")
    p.add_argument("project")
    p.add_argument("--outdir", default="out")
    p.add_argument("--screen")
    p.add_argument("--detect", action="store_true")
    p.add_argument("--delay", type=int, default=20)
    p.add_argument("--force", action="store_true", help="flash even when the version matches")
    p = sub.add_parser("disk", help="pack a DWIN_SET into a FAT32 image")
    p.add_argument("dwin_set")
    p.add_argument("image")
    p.add_argument("--size", type=int, default=64, help="image size in MiB")
    p.add_argument("--with-cfg", action="store_true",
                   help="include T5LCFG.CFG (only with a vendor cfg_base for this panel)")
    return ap


def _slot_range(spec: str):
    lo, _, hi = spec.partition("-")
    return range(int(lo, 0), int(hi, 0) if hi else int(lo, 0) + 1)


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    # build/disk are offline; only --detect needs a panel
    offline = args.cmd in ("build", "disk") and not getattr(args, "detect", False)
    d = None
    if not offline:
        port = args.port
        if not port or port == "auto":
            from dwin.discovery import candidates, find_display

            port = find_display(args.baudrate)
            if not port:
                ap = ", ".join(candidates()) or "none"
                raise SystemExit(f"no DWIN display answered; tried: {ap}\n"
                                 f"pass -p <name> if the panel is on another port")
        d = DWIN(port, args.baudrate, crc=args.crc)
    try:
        if args.cmd == "info":
            print("version   :", d.version())
            print("resolution:", d.resolution())
            print("page      :", d.current_page())
            print("backlight :", d.brightness())
            print("config    :", d.system_config())
        elif args.cmd == "read":
            print(" ".join(f"0x{w:04X}" for w in d.read_vp(args.vp, args.words)))
        elif args.cmd == "write":
            if args.bytes:
                d.write_bytes(args.vp, args.values[0].encode())
            else:
                d.write_vp(args.vp, _parse(args.values))
            print("ok")
        elif args.cmd == "page":
            if args.n is None:
                print(d.current_page())
            else:
                d.set_page(args.n)
                print("page ->", d.current_page())
        elif args.cmd == "events":
            print(f"listening {args.seconds}s ...", file=sys.stderr)
            deadline = time.monotonic() + args.seconds
            while time.monotonic() < deadline:
                for ev in d.poll_events(0.2):
                    print(ev)
        elif args.cmd == "touch":
            print(d.touch_status())
        elif args.cmd == "clock":
            d.start_clock(args.interval)
            print(f"pushing host time every {args.interval}s, Ctrl-C to stop")
            try:
                while True:
                    time.sleep(1.0)
            except KeyboardInterrupt:
                d.stop_clock()
                print("stopped")
        elif args.cmd == "reset":
            d.reset()
            print("reset sent")
        elif args.cmd == "brightness":
            if args.pct is None:
                print(d.brightness())
            else:
                d.set_brightness(args.pct)
                print("backlight ->", d.brightness())
        elif args.cmd == "backup":
            paths = d.backup_flash(args.outdir, slots=_slot_range(args.slots))
            print("\n".join(paths) or "nothing to back up")
        elif args.cmd == "flash-read":
            data = d.flash_read(args.slot, args.offset, args.nbytes)
            with open(args.outfile, "wb") as fh:
                fh.write(data)
            print(f"{len(data)} bytes -> {args.outfile}")
        elif args.cmd in ("build", "push"):
            from .adv.build import upload, write_dwin_set
            from .adv.project import Project

            screen = None
            if args.screen:
                w, h = args.screen.lower().split("x")
                screen = (int(w), int(h))
            p = Project.load(args.project, detect=d if args.detect else None, screen=screen)
            out = Path(args.outdir)
            written = write_dwin_set(p, out / "DWIN_SET")
            for path in written:
                print(path)
            if args.cmd == "push":
                on_panel = d.read_vp(p.version_vp)[0]
                if on_panel == p.version and not args.force:
                    print(f"panel already runs version {on_panel}; use --force to flash")
                else:
                    kept = upload(d, p, delay_ms=args.delay,
                                  progress=lambda n, t: print(f"\r{n}/{t} bytes", end="", flush=True))
                    print("\nreset:", end=" ")
                    d.end_update()
                    print("sent", ("kept slots " + str(kept)) if kept else "")
                    installed = 0
                    for _ in range(25):
                        installed = d.read_vp(p.version_vp)[0]
                        if installed == p.version:
                            break
                        time.sleep(0.2)
                    print(f"panel now runs {installed} "
                          f"({'ok' if installed == p.version else 'MISMATCH'})")
        elif args.cmd == "disk":
            from .adv.disk import image_from_dwin_set

            path = image_from_dwin_set(args.dwin_set, args.image, size_mb=args.size,
                                       include_cfg=args.with_cfg)
            print(path)
        elif args.cmd == "upload":
            with open(args.file, "rb") as fh:
                data = fh.read()
            page = args.notice_page or None
            progress_vp = args.progress_vp or None
            d.upload_files([(args.slot, data)], delay_ms=args.delay, notice_page=page,
                           progress_vp=progress_vp,
                           progress=lambda n, t: print(f"\r{n}/{t} bytes", end="", flush=True))
            print("\nreset:", end=" ")
            d.end_update()
            print("sent")
    finally:
        if d is not None:
            d.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
