"""Leave the boot splash once the host is connected.

Build first:  python -m dwin.cli build demo/splash.yaml out_splash
Then run:     python demo/splash_demo.py --port COM3
"""
import argparse
from pathlib import Path

from dwin import DWIN
from dwin.screens import Screens


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", default="auto")
    ap.add_argument("--ui", default="out_splash/ui.json")
    args = ap.parse_args()
    screens = Screens.load(args.ui)
    with DWIN(args.port) as d:
        screens.show_work_page(d)
        d.write_vp(0x5010, [123])
        d.write_vp(0x5020, [75])
        print(f"connected: page {d.current_page()}, panel {d.resolution()}")


if __name__ == "__main__":
    main()
