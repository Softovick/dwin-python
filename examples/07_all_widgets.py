#!/usr/bin/env python3
"""Generate a project that contains every documented widget type.

It is a compile-time smoke test: the output is a valid DWIN_SET even though the layout is
not meant to be pretty.
"""
from pathlib import Path

from dwin.adv import spec
from dwin.adv.build import write_dwin_set
from dwin.adv.project import Project

display = [{"type": name, "vp": 0x5000 + i, "x": 10, "y": 10,
            "box": [0, 0, 40, 20], "text": "x"}
           for i, name in enumerate(spec.display_types())]
touch = [{"type": name, "vp": 0x5000, "area": [0, 0, 20, 20]}
         for name in spec.touch_types()]
raw = {"project": {"name": "all-widgets", "screen": {"width": 480, "height": 320},
                   "direction": 90, "notice_page": False},
       "pages": [{"id": 0, "display": display, "touch": touch}]}
out = Path("out/all-widgets")
write_dwin_set(Project(raw, Path(".")), out / "DWIN_SET")
print(out / "DWIN_SET")
