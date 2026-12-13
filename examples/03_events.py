#!/usr/bin/env python3
"""Print variable auto-upload frames and raw touch coordinates."""
from dwin import DWIN, TouchEvent

with DWIN("auto") as d:
    d.set_auto_upload(True)
    for ev in d.iter_events(timeout=10):
        if isinstance(ev, TouchEvent):
            print("touch", ev.state, ev.x, ev.y)
        else:
            print(f"VP 0x{ev.vp:04X} = {ev.words}")
