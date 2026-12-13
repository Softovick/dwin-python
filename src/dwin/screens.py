"""The ``ui.json`` contract written next to DWIN_SET.

It tells a host which background library carries each page, so switching a page with a
split background set is one call: ``Screens.load("out/ui.json").show_page(d, 3)``.
"""

from __future__ import annotations

import json
from pathlib import Path


class Screens:
    def __init__(self, data: dict, path: Path | None = None):
        self.data = data
        self.path = path
        self.width, self.height = data.get("screen", [0, 0])
        self.direction = int(data.get("direction", 0))
        self.primary_icl = int(data.get("primary_icl", 32))
        self.background_icl2 = int(data.get("background_icl2", 0))
        self.split = int(data.get("background_split", 0))
        self.pages = {int(k): int(v) for k, v in (data.get("pages") or {}).items()}
        splash = data.get("splash") or {}
        self.work_page = int(splash.get("work_page", 0)) if splash else 0

    @classmethod
    def load(cls, path) -> "Screens":
        path = Path(path)
        return cls(json.loads(path.read_text(encoding="utf-8")), path)

    def page_icl(self, page: int) -> int:
        return self.pages.get(page, self.primary_icl)

    def show_work_page(self, dev) -> None:
        """Leave the optional boot splash and show the application's first page."""
        self.show_page(dev, self.work_page or (1 if 0 in self.pages else 0))

    def show_page(self, dev, page: int) -> None:
        if not getattr(self, "_checked", False):
            w, h = dev.resolution()
            if self.direction % 180 == 90:
                w, h = h, w
            if self.width and self.height and (w, h) != (self.width, self.height):
                raise ValueError(
                    f"the firmware canvas is {self.width}x{self.height}, the panel "
                    f"reports {w}x{h} in that direction")
            self._checked = True
        dev.show_page(page, self.page_icl(page))
