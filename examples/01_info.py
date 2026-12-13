#!/usr/bin/env python3
"""Read the panel identity and show the current page."""
from dwin import DWIN

with DWIN("auto") as d:
    print("version   ", d.version())
    print("resolution", d.resolution())
    print("page      ", d.current_page())
    print("backlight ", d.brightness())
    print("config    ", d.system_config())
