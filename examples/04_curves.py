#!/usr/bin/env python3
"""Stream a sine wave into two curve channels."""
import math
import time

from dwin import DWIN

with DWIN("auto") as d:
    d.set_page(1)
    phase = 0.0
    while True:
        d.write_curve(0x01, [int(500 + 400 * math.sin(phase))])
        d.write_curve(0x02, [int(500 + 400 * math.sin(phase * 1.7))])
        phase += 0.12
        time.sleep(0.12)
