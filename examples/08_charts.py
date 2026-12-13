#!/usr/bin/env python3
"""Draw a bar chart through the basic-graphics widget and stream a curve."""
import math
import time

from dwin import DWIN
from dwin.adv import charts

with DWIN("auto") as d:
    # the demo firmware puts a graphics widget on page 1 at VP 0x5F20? use your own VP
    vp = 0x5E00
    values = [int(50 + 40 * math.sin(i / 3)) for i in range(20)]
    charts.bars(d, vp, values, (20, 100, 460, 260), vmax=100,
                colour=0x07E0, background=0x0000)
    for i in range(200):
        charts.push(d, 0, [int(500 + 400 * math.sin(i / 8))])
        time.sleep(0.1)
