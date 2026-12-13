#!/usr/bin/env python3
"""Compile the demo project and, optionally, upload it and build a flash image."""

from __future__ import annotations

import argparse
from pathlib import Path

from dwin import DWIN
from dwin.adv.build import upload, write_dwin_set
from dwin.adv.disk import image_from_dwin_set
from dwin.adv.project import Project


def main(argv=None) -> int:
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", default=str(here / "project.yaml"))
    ap.add_argument("--out", default=str(here.parent / "out"))
    ap.add_argument("--port", default=None, help="upload to this port after building")
    ap.add_argument("--image", action="store_true", help="also write out/firmware.img")
    ap.add_argument("--size", type=int, default=64, help="image size in MiB")
    args = ap.parse_args(argv)
    out = Path(args.out)
    p = Project.load(args.project)
    for path in write_dwin_set(p, out / "DWIN_SET"):
        print(path)
    if args.image:
        print(image_from_dwin_set(out / "DWIN_SET", out / "firmware.img", size_mb=args.size,
                             include_cfg=bool(p.base_cfg)))
    if args.port:
        with DWIN(args.port, timeout=1.0, retries=3) as d:
            upload(d, p, progress=lambda n, t: print(f"\r{n}/{t}", end="", flush=True))
            print("\nreset:", end=" ")
            d.end_update()
            print("sent")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
