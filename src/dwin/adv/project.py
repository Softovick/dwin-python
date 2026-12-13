"""Declarative DGUS project description (YAML) -> in-memory model.

Example
-------
    project:
      name: demo
      screen: {width: 320, height: 480}
      direction: 90
    variables: {0x1000: 0, 0x1010: 1}
    pages:
      - id: 0
        image: assets/page0.png
        touch:
          - {type: key, key: 0x31, vp: 0x1010, area: [10, 10, 100, 60], page: 1}
        display:
          - {type: data, vp: 0x1000, x: 20, y: 200, color: "#ffffff", digits: 6}

The model is deliberately a plain dict tree: the same file is read by the Go and Rust
implementations, so nothing language-specific may leak in here.
"""

from __future__ import annotations

from pathlib import Path

from . import spec as widget_spec


class ProjectError(ValueError):
    pass


def _num(v) -> int:
    if isinstance(v, bool):
        raise ProjectError("expected a number, got a boolean")
    if isinstance(v, int):
        return v
    if isinstance(v, str):
        return int(v, 0)
    raise ProjectError(f"expected a number, got {v!r}")


def color(v) -> int:
    """'#RRGGBB', 'RRGGBB', 0xRRGGBB or an already-packed RGB565 integer below 0x10000."""
    if isinstance(v, int):
        if v <= 0xFFFF:
            return v                      # already RGB565
        v &= 0xFFFFFF                     # RGB888 -> RGB565
        return (((v >> 19) & 0x1F) << 11) | (((v >> 10) & 0x3F) << 5) | ((v >> 3) & 0x1F)
    s = str(v).lstrip("#")
    if len(s) != 6:
        raise ProjectError(f"colour must be #RRGGBB, got {v!r}")
    rgb = int(s, 16)
    r, g, b = (rgb >> 16) & 0xFF, (rgb >> 8) & 0xFF, rgb & 0xFF
    return ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)


# Colours the compiler itself paints with (the generated "updating" page). A project can
# override them under `project.theme`; the look ships with the library, not with a demo.
THEME_DEFAULT = {"bg": 0x0841, "accent": 0x07E0, "track": 0x2104, "ink": 0xFFFF}


def theme(top: dict) -> dict:
    """`project.theme` merged over THEME_DEFAULT.

    `bg`/`accent`/`track`/`ink` are what the compiler draws with; other keys (logo, font,
    dim, button ...) are free for the application's own asset scripts.
    """
    raw = top.get("theme") or {}
    if not isinstance(raw, dict):
        raise ProjectError("project.theme must be a mapping")
    return {**THEME_DEFAULT, **{k: color(v) for k, v in raw.items() if k in THEME_DEFAULT}}


class Page:
    def __init__(self, raw: dict, base: Path):
        self.id = _num(raw.get("id", 0))
        if not 0 <= self.id <= 255:
            raise ProjectError(f"page id {self.id} out of range 0..255 (the runtime page "
                               f"switch command carries the id in one byte)")
        self.image = (base / raw["image"]) if raw.get("image") else None
        self.touch = list(raw.get("touch") or [])
        self.display = list(raw.get("display") or [])
        for w in self.touch:
            kind = w.get("type")
            if kind in ("key", "keyboard"):
                continue
            try:
                widget_spec.touch_type(kind)
            except (KeyError, ValueError, TypeError) as exc:
                raise ProjectError(f"page {self.id}: {exc}") from exc
        for w in self.display:
            try:
                widget_spec.display_type(w.get("type"))
            except (KeyError, ValueError, TypeError) as exc:
                raise ProjectError(f"page {self.id}: {exc}") from exc


def scale_pages(raw: dict, size: tuple[int, int], design: tuple[int, int]) -> None:
    """Rewrite every widget coordinate from the design canvas onto `size`.

    One project then builds for any panel: `screen` in the YAML is the space the
    coordinates were written in, and `--screen WxH` states the panel it will run on.
    Font cells, sizes, digit counts and curve scaling stay untouched - only where a
    widget sits changes. Rounding is integer round-half-up, the same expression in all
    three compilers, so the ports keep producing identical bytes.
    """
    (w, h), (dw, dh) = size, design
    if (w, h) == (dw, dh) or not dw or not dh:
        return

    def at(v, num, den):
        return (2 * int(v) * num + den) // (2 * den)

    def x(v):
        return at(v, w, dw)

    def y(v):
        return at(v, h, dh)

    for page in raw.get("pages") or []:
        for kind in ("touch", "display"):
            for widget in page.get(kind) or []:
                if "x" in widget:
                    widget["x"] = x(widget["x"])
                if "y" in widget:
                    widget["y"] = y(widget["y"])
                for key in ("area", "box"):
                    box = widget.get(key)
                    if isinstance(box, (list, tuple)) and len(box) == 4:
                        widget[key] = [x(box[0]), y(box[1]), x(box[2]), y(box[3])]


class Project:
    def __init__(self, raw: dict, base: Path | None = None, detect=None, screen=None):
        base = Path(base or ".")
        top = raw.get("project") or {}
        self.name = top.get("name", "project")
        screen_cfg = top.get("screen") or {}
        self.direction = _num(top.get("direction", 0))
        width, height = screen_cfg.get("width", 320), screen_cfg.get("height", 480)
        auto = "auto" in (str(width), str(height))
        if auto:
            if detect is None:
                raise ProjectError("screen: auto needs a connected display (build with --detect)")
            width, height = canvas_size(detect.resolution(), self.direction)
        design = (_num(width), _num(height))
        if screen is not None and auto:
            raise ProjectError("screen: auto already takes the size from the panel")
        self.design = design
        self.width, self.height = (_num(screen[0]), _num(screen[1])) if screen else design
        if (self.width, self.height) != design:
            # the YAML coordinates are the design space; the panel gets a scaled copy
            scale_pages(raw, (self.width, self.height), design)
        self.background_icl = _num(top.get("background_icl", 32))
        self.theme = theme(top)
        # Page shown while the firmware is being written ("don't touch"). Text-only, so it
        # keeps rendering while the image library is replaced. Set `notice_page: false`
        # to omit it (then uploads just freeze the GUI on the current page).
        notice = top.get("notice_page", 250)
        self.notice_page = None if notice in (False, "false", "off") else _num(notice)
        if self.notice_page is not None and not 1 <= self.notice_page <= 255:
            raise ProjectError("notice_page must be 1..255: the runtime page switch only "
                               "carries the low byte of the id")
        self.notice_progress_vp = _num(top.get("notice_progress_vp", 0x5F00))
        self.notice_text_vp = _num(top.get("notice_text_vp", 0x5F10))
        self.notice_clear_vp = _num(top.get("notice_clear_vp", 0x5E00))
        # The data widget clips the last column of its unit; the "%" is a separate
        # one-character text widget with a wider box instead.
        self.notice_unit_vp = _num(top.get("notice_unit_vp", 0x5E80))
        # separate one-character VP for the "%" unit (the data widget clips its own)
        # Text shown while the project is being written. `notice_font` selects a generated
        # 8-bit (CP1251) library, which is what makes a Russian title possible; 0 keeps the
        # kernel ASCII font, which alone survives having its library rewritten mid-upload.
        self.notice_text = str(top.get("notice_text", "UPDATING - DO NOT POWER OFF"))
        # extra px between glyphs; 0 lets the kernel trim each glyph's blank columns, which
        # packs Cyrillic tightly together (measured on hardware)
        self.notice_dis = _num(top.get("notice_dis", 0))
        self.notice_font = _num(top.get("notice_font", 0))
        # (width, height) in pixels - it has to equal the cell of the `fonts:` entry used for
        # the notice, otherwise the kernel reads glyph bytes at the wrong stride (solid blocks).
        size = top.get("notice_size", [16, 16] if self.notice_font else [24, 24])
        if not isinstance(size, (list, tuple)):
            size = [size, size]
        self.notice_size = (_num(size[0]), _num(size[1]))
        # Slots the uploader must leave alone - a font that renders the notice page itself
        # belongs here, otherwise the title breaks while its own library is being written.
        self.keep_slots = {_num(x) for x in (top.get("keep_slots") or [])}
        self.notice_lines = [ln for ln in self.notice_text.split("\n") if ln.strip()]
        if len(self.notice_lines) > 3:
            raise ProjectError("notice_text supports at most 3 lines")
        for ln in self.notice_lines:
            # two lines sit 0x20 words (64 bytes) apart; 30 bytes leaves a gap and cannot
            # overwrite the next line or the dedicated clear/unit VPs
            if len(ln.encode("cp1251", errors="replace")) > 30:
                raise ProjectError("each notice_text line must fit 30 bytes")
        self.icon_icl = _num(top.get("icon_icl", 48))
        # A slot is 256 KiB: when the background art outgrows it, pages from
        # `background_split` on go into a second ICL and the runtime switches libraries
        # before showing such a page (VP 0x00DE). `auto_split` picks the split itself.
        self.background_icl2 = _num(top.get("background_icl2", 0))
        self.background_split = _num(top.get("background_split", 0))
        self.auto_split = bool(top.get("auto_split", False))
        self.jpeg_quality = _num(top.get("jpeg_quality", 90))
        self.jpeg_quality_icons = _num(top.get("jpeg_quality_icons", self.jpeg_quality))
        self.jpeg_min_quality = _num(top.get("jpeg_min_quality", 60))
        self.image_limit = str(top.get("image_limit", "t5l1")).lower()
        if not 1 <= self.jpeg_quality <= 100 or not 1 <= self.jpeg_quality_icons <= 100:
            raise ProjectError("jpeg quality must be 1..100")
        if not 1 <= self.jpeg_min_quality <= 100:
            raise ProjectError("jpeg_min_quality must be 1..100")
        if self.image_limit not in ("t5l1", "t5l2"):
            raise ProjectError("image_limit must be t5l1 or t5l2")
        # Firmware version: written into a VP at build time so a host can ask the panel
        # "which build are you running?" and skip flashing when it already matches.
        # Version as one number, the scheme DWIN users tend to use: 11109 = v1, month 11,
        # 9th build of that month. One word in a VP, so comparing it costs one read and
        # it renders on screen as plain digits. "1.11.09" is accepted and folded to 11109.
        raw_version = top.get("version", 0)
        if isinstance(raw_version, str) and "." in raw_version:
            # "1.11.9" means major 1, month 11, build 9 -> 11109; the parts are padded so
            # that 11109 (Nov, 9th) really sorts above 11101 (Nov, 1st) and 10209 is older.
            parts = [p for p in raw_version.replace("-", ".").split(".") if p]
            if len(parts) > 3:
                raise ProjectError(f"version {raw_version!r} has more than three parts")
            major = int(parts[0])
            month = int(parts[1]) if len(parts) > 1 else 0
            build = int(parts[2]) if len(parts) > 2 else 0
            if not (0 <= major <= 9 and 0 <= month <= 99 and 0 <= build <= 99):
                raise ProjectError(f"version {raw_version!r} does not fit major.mm.bb")
            raw_version = int(f"{major}{month:02d}{build:02d}")
        self.version = _num(raw_version)
        if not 0 <= self.version <= 0xFFFF:
            raise ProjectError("version must fit one 16-bit word (0..65535)")
        self.version_vp = _num(top.get("version_vp", 0x63A0))
        # Translations: every `lang: <key>` widget gets its own VP from this pool, and the
        # build drops a lang.json next to DWIN_SET so the host app can switch languages.
        lang = raw.get("languages") or {}
        table = {str(k): {str(kk): str(vv) for kk, vv in (v or {}).items()}
                 for k, v in (lang.get("table") or {"en": {}}).items()}
        keys = set().union(*table.values()) if table else set()
        for name, texts in table.items():
            missing = keys - set(texts)
            if missing:
                raise ProjectError(f"language {name!r} misses {sorted(missing)}")
        self.languages = table
        self.lang_default = str(lang.get("default") or (next(iter(table), "en")))
        if self.lang_default not in table:
            raise ProjectError(f"languages.default {self.lang_default!r} is not in the table")
        self.lang_vp_base = _num(lang.get("vp_base", 0x6000))
        self.lang_vp_words = _num(lang.get("vp_words", 40))
        self.settings = dict(top.get("settings") or {})
        self.variables = {_num(k): v for k, v in (raw.get("variables") or {}).items()}
        self.pages = [Page(p, base) for p in (raw.get("pages") or [])]
        if not self.pages:
            raise ProjectError("project has no pages")
        # two blocks with the same id silently keep the last one; that already cost us a
        # page that looked updated but built as the old layout
        ids = [page.id for page in self.pages]
        duplicate = next((i for i in ids if ids.count(i) > 1), None)
        if duplicate is not None:
            raise ProjectError(f"page id {duplicate} is defined twice")
        # Optional boot splash: the kernel always powers up on page 0, so the compiler
        # generates an information page there and the host leaves it with `show_work_page`
        # once its UART session is up. Page 0 must therefore stay free in `pages`.
        splash = top.get("splash")
        self.splash_page = None
        self.splash_work_page = None
        if splash:
            if not isinstance(splash, dict):
                raise ProjectError("splash must be a mapping")
            page = _num(splash.get("page", 0))
            if page != 0:
                raise ProjectError("splash.page must be 0: the kernel always boots page 0")
            if 0 in ids:
                raise ProjectError("splash uses page 0; move the first project page to id 1")
            work = _num(splash.get("work_page", 1))
            if work == 0 or work not in ids:
                raise ProjectError(f"splash.work_page {work} is not a defined page")
            if self.notice_page == 0:
                raise ProjectError("splash and notice_page cannot both use page 0")
            self.splash_page = 0
            self.splash_work_page = work
            self.splash_title = str(splash.get("title", self.name))
            self.splash_text = str(splash.get("text", "Waiting for the application..."))
            self.splash_color = color(splash.get("color", top.get("theme", {}).get("ink", "#ffffff")))
            self.splash_bg = color(splash.get("bg", top.get("theme", {}).get("bg", "#000000")))
            self.splash_font = _num(splash.get("font", 0))
            self.splash_text_vp = _num(splash.get("text_vp", 0x5F60))
            self.splash_clear_vp = _num(splash.get("clear_vp", 0x5EF0))
            self.splash_x = _num(splash.get("x", 20))
            self.splash_y = _num(splash.get("y", self.height // 3))
            raw_size = splash.get("size")
            if raw_size is None:
                self.splash_size = None
            elif isinstance(raw_size, (list, tuple)):
                self.splash_size = (_num(raw_size[0]), _num(raw_size[1]))
            else:
                self.splash_size = (_num(raw_size), _num(raw_size))
            self.splash_lines = [self.splash_title] + [
                ln for ln in self.splash_text.split("\n") if ln.strip()]
            if len(self.splash_lines) > 4:
                raise ProjectError("splash title+text supports at most 4 lines")
            for ln in self.splash_lines:
                if len(ln.encode("cp1251", errors="replace")) > 30:
                    raise ProjectError("each splash line must fit 30 bytes")
                if not self.splash_font and any(ord(ch) > 0x7F for ch in ln):
                    raise ProjectError(
                        "splash text is non-ASCII; set splash.font to a generated font")
            self.splash_line_gap = _num(splash.get("line_gap", 0))
        libs = raw.get("libraries") or {}
        self.backgrounds = {_num(k): base / v
                            for k, v in (libs.get("background") or {}).items()}
        self.icons = {_num(k): base / v for k, v in (libs.get("icons") or {}).items()}
        # font slots: prebuilt libraries (already in DGUS 8-bit/GBK layout)
        self.fonts = {_num(k): base / v for k, v in (libs.get("fonts") or {}).items()}
        # fonts generated from a TTF at build time (CP1251 coverage), e.g.
        # fonts: [{id: 30, ttf: NotoSans.ttf, width: 16, height: 16}]
        self.font_specs = list(raw.get("fonts") or [])
        if self.notice_font:
            spec = next((f for f in self.font_specs if _num(f.get("id")) == self.notice_font), None)
            if spec is None:
                raise ProjectError(f"notice_font {self.notice_font} has no matching `fonts:` entry")
            cell = (_num(spec.get("width", spec.get("height", 16))),
                    _num(spec.get("height", spec.get("width", 16))))
            if cell != self.notice_size:
                raise ProjectError(
                    f"notice_size {self.notice_size} != font {self.notice_font} cell {cell}")
        for spec in self.font_specs:
            # `ttf:` is rasterised here; `file:` names an already built library (what the Go
            # and Rust compilers can do, since they have no font rasteriser).
            for key in ("ttf", "file"):
                if not spec.get(key):
                    continue
                path = Path(spec[key])
                if not path.is_absolute():
                    path = base / path
                spec[key] = str(path)
            if spec.get("ttf"):
                if not Path(spec["ttf"]).exists():
                    raise ProjectError(f"font {spec.get('id')}: ttf not found: {spec['ttf']}")
            elif spec.get("file"):
                if not Path(spec["file"]).exists():
                    raise ProjectError(f"font {spec.get('id')}: file not found: {spec['file']}")
            else:
                raise ProjectError(f"font {spec.get('id')}: needs `ttf:` or `file:`")
        if self.splash_page is not None:
            if self.splash_font:
                spec = next((f for f in self.font_specs
                             if _num(f.get("id")) == self.splash_font), None)
                if spec is None:
                    raise ProjectError(
                        f"splash.font {self.splash_font} has no matching `fonts:` entry")
                cell = (_num(spec.get("width", spec.get("height", 16))),
                        _num(spec.get("height", spec.get("width", 16))))
                if self.splash_size is not None and self.splash_size != cell:
                    raise ProjectError(
                        f"splash.size {self.splash_size} != font {self.splash_font} cell {cell}")
                self.splash_size = cell
            elif self.splash_size is None:
                self.splash_size = (24, 24)
            self.splash_line_gap = self.splash_line_gap or (self.splash_size[1] + 8)
            last_vp = self.splash_text_vp + (len(self.splash_lines) - 1) * 0x20
            if last_vp >= self.lang_vp_base:
                raise ProjectError(
                    f"splash text VPs reach {last_vp:#06x}, at/after languages.vp_base "
                    f"{self.lang_vp_base:#06x}; lower splash.text_vp")
        self.base = base
        self.base_cfg = (base / libs.get("cfg_base")) if libs.get("cfg_base") else None
        for name, icl in (("background_icl", self.background_icl),
                          ("background_icl2", self.background_icl2),
                          ("icon_icl", self.icon_icl)):
            if icl and not 16 <= icl <= 63:
                raise ProjectError(f"{name} {icl} out of range 16..63 (font/data slots)")
        if self.background_icl2:
            if self.background_icl2 == self.background_icl:
                raise ProjectError("background_icl2 equals background_icl")
            if not self.background_split and not self.auto_split:
                raise ProjectError("background_split is required when background_icl2 is set")
        elif self.background_split:
            raise ProjectError("background_split is set but background_icl2 is zero")
        if self.auto_split and not self.background_icl2:
            self.background_icl2 = 33 if self.background_icl != 33 else 34
        for page in self.pages:
            if page.image and not page.image.exists():
                raise ProjectError(f"page {page.id}: image not found: {page.image}")
        self._check_screen(detect)

    def notice_line_vp(self, index: int) -> int:
        """VP holding notice line `index`; 0x20 apart, which skips the graphics list at +0x10."""
        return self.notice_text_vp + index * 0x20

    def splash_line_vp(self, index: int) -> int:
        """VP holding splash line `index`; same spacing as the notice lines."""
        return self.splash_text_vp + index * 0x20

    def _check_screen(self, detect) -> None:
        """Catch a UI canvas that does not match the panel it will run on.

        The size is taken from the connected display (VP 0x007A/0x007B) when one is given,
        otherwise from the vendor CFG's native resolution (0x16/0x1B). A mismatch renders the
        project half off-screen instead of failing, so it is worth an error.
        """
        native = None
        source = ""
        if detect is not None:
            native, source = detect.resolution(), "the connected panel"
        elif self.base_cfg:
            data = Path(self.base_cfg).read_bytes()
            if len(data) >= 0x1D:
                native = (int.from_bytes(data[0x16:0x18], "big"),
                          int.from_bytes(data[0x1B:0x1D], "big"))
                source = f"libraries.cfg_base ({self.base_cfg})"
        if not native or 0 in native:
            return
        expect = canvas_size(native, self.direction)
        if expect != (self.width, self.height):
            raise ProjectError(
                f"screen {self.width}x{self.height} does not match {source}: native "
                f"{native[0]}x{native[1]}, direction {self.direction} -> canvas "
                f"{expect[0]}x{expect[1]}; set `screen` to auto or to that size")

    @classmethod
    def load(cls, path, detect=None, screen=None) -> "Project":
        """Load a project file. `detect` is a connected DWIN used when `screen` says `auto`;
        `screen=(w, h)` builds the same layout for a panel of that canvas size."""
        import yaml

        path = Path(path)
        with open(path, encoding="utf-8") as fh:
            raw = yaml.safe_load(fh)
        return cls(raw, path.parent, detect=detect, screen=screen)


def canvas_size(panel: tuple[int, int], direction: int) -> tuple[int, int]:
    """UI canvas from the panel's native size and the CFG display direction.

    The panel reports its native (horizontal, vertical) size at VP 0x007A/0x007B; a 90 or
    270 degree direction swaps the axes, which is how this 320x480 panel runs a 480x320 UI.
    """
    hor, ver = panel
    return (ver, hor) if direction % 360 in (90, 270) else (hor, ver)
