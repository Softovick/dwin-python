"""Compile a declarative project into DGUS download files, and optionally upload them."""

from __future__ import annotations

import struct
import json
from pathlib import Path

from . import cfg as cfg_mod
from . import fonts as fonts_mod
from . import display as disp_mod
from . import icl as icl_mod
from . import image as image_mod
from . import record as record_mod
from . import touch as touch_mod
from .project import Project, color, _num

FILE_13 = 13
FILE_14 = 14
FILE_22 = 22
INIT_SIZE = 0x20000 + 4  # 128 KiB of VP RAM as words, plus the 4 trailing bytes vendor files carry


def build_13(project: Project) -> bytes:
    recs = []
    for page in sorted(project.pages, key=lambda p: p.id):
        for w in page.touch:
            if w.get("type") == "keyboard":
                recs.extend(keyboard_records(page, w))
            else:
                recs.append(_touch_record(page, w, project))
    return touch_mod.build_13(recs)


def _area(w: dict):
    a = w.get("area")
    if not a or len(a) != 4:
        raise ValueError(f"touch {w.get('type')} needs area [xs, ys, xe, ye]")
    return tuple(_num(x) for x in a)


KEY_ROWS = ("1234567890", "qwertyuiop", "asdfghjkl", "zxcvbnm")
# Shift pairs for the top row; letters use their own upper case.
_SHIFT = {"1": "!", "2": "@", "3": "#", "4": "$", "5": "%",
          "6": "^", "7": "&", "8": "*", "9": "(", "0": ")"}
# Function keys from the manual's table 6.7: space, backspace, return (confirm & save).
KEY_EXTRA = [(" ", 0x2020), ("<-", 0x00F2), ("OK", 0x00F1)]


def key_code(ch: str) -> int:
    """Key codes are two-byte: low byte is the normal character, high byte its shifted
    pair. A key whose high byte is 0x00 is treated as disabled by the panel."""
    shifted = ch.upper() if ch.isalpha() else _SHIFT.get(ch, ch)
    return (ord(shifted) << 8) | ord(ch)


def keyboard_records(page, w: dict) -> list:
    """A QWERTY pad: every character becomes a basic touch key that feeds the input.

    The text input control reads key codes from the panel's exchange area, so the keys
    only have to carry the two-byte pair - the host sees nothing of this.
    """
    xs, ys, xe, ye = _area(w)
    extra = w.get("extra") or KEY_EXTRA
    rows = list(KEY_ROWS) + [None]                      # None = the extra row
    key_h = (ye - ys) // len(rows)
    out = []
    for r, row in enumerate(rows):
        y0, y1 = ys + r * key_h, ys + (r + 1) * key_h - 2
        cells = len(row) if row else len(extra)
        key_w = (xe - xs) // cells
        for i in range(cells):
            x0, x1 = xs + i * key_w, xs + (i + 1) * key_w - 2
            code = key_code(row[i]) if row else _num(extra[i][1])
            out.append(touch_mod.Touch.key(page.id, (x0, y0, x1, y1), code))
    return out


def _touch_record(page, w: dict, project: Project) -> bytes:
    t = w["type"]
    area = _area(w)
    vp = _num(w.get("vp", 0))
    nxt = w.get("page")
    nxt = None if nxt is None else _num(nxt)
    up = bool(w.get("auto_upload", True))
    if t == "key":
        return touch_mod.Touch.key(page.id, area, _num(w.get("key", 0x30)), nxt)
    if t == "return_key":
        return touch_mod.Touch.return_key(page.id, area, vp, _num(w.get("key", 0x30)),
                                          vp_mode=_num(w.get("vp_mode", 0)),
                                          hold_10ms=_num(w.get("hold", 0)),
                                          auto_upload=up, page=nxt)
    if t == "text_input":
        return touch_mod.Touch.text_input(
            page.id, area, vp, max_words=_num(w.get("words", 16)),
            lib=_num(w.get("lib", 0)), font=_num(w.get("size", 16)),
            font_ver=_num(w.get("size_y", 0)),
            color=color(w.get("color", "#ffffff")),
            kb_page=_num(w.get("kb_page", page.id)),
            report_length=bool(w.get("report_length", True)), page=nxt)
    if t == "input":
        limit = w.get("limit") or (0, 0)
        return touch_mod.Touch.input(
            page.id, area, vp,
            var_type=_num(w.get("var_type", 0)),
            n_int=_num(w.get("digits", 5)), n_dot=_num(w.get("decimals", 0)),
            cursor_xy=(_num(w.get("cursor_x", w.get("x", 0))),
                       _num(w.get("cursor_y", w.get("y", 0)))),
            color=color(w.get("color", "#ffffff")),
            font=_num(w.get("size", 32)),
            kb_page=_num(w.get("kb_page", page.id)),
            v_min=_num(limit[0]), v_max=_num(limit[1]),
            limit=bool(w.get("limit")), auto_upload=up, page=nxt)
    if t == "inc":
        return touch_mod.Touch.incremental(
            page.id, area, vp, step=_num(w.get("step", 1)),
            v_min=_num(w.get("min", 0)), v_max=_num(w.get("max", 0xFFFF)),
            decrease=bool(w.get("decrease", False)), wrap=bool(w.get("wrap", False)),
            auto_upload=up, page=nxt)
    if t == "bit":
        return touch_mod.Touch.bit(page.id, area, vp, _num(w.get("bit", 0)),
                                   mode=w.get("mode", "toggle"), auto_upload=up, page=nxt)
    if t == "slide":
        return touch_mod.Touch.page_slide(page.id, area, _num(w.get("prev", page.id)),
                                          _num(w.get("next", page.id)),
                                          vertical=bool(w.get("vertical", False)))
    # every other documented control is packed from the widget tables in spec.json
    return record_mod.pack_touch(t, w)


def language_vps(project: Project) -> dict:
    """Assign one VP block per translation key, in a stable order.

    Widgets say `lang: <key>` instead of carrying text and a VP; the host app then
    writes every key of the chosen language in one go (see `lang.json`).
    """
    keys = sorted(set().union(*(t.keys() for t in project.languages.values())))
    return {key: project.lang_vp_base + i * project.lang_vp_words
            for i, key in enumerate(keys)}


def check_reserved_vps(project: Project) -> None:
    """Fail loudly when the version VP lands on a language block or a reserved area.

    The panel overwrites a VP silently, so a collision shows up as "the version reads as
    a label" only after a flash - cheaper to refuse the build.
    """
    vp = project.version_vp
    if vp < 0x1000:
        raise ValueError(f"version_vp 0x{vp:04X} is inside the system area (0x0000-0x0FFF)")
    if 0x1000 <= vp <= 0x4FFF:
        raise ValueError(f"version_vp 0x{vp:04X} is inside the curve buffers (0x1000-0x4FFF)")
    for key, addr in language_vps(project).items():
        if addr <= vp < addr + project.lang_vp_words:
            raise ValueError(f"version_vp 0x{vp:04X} overlaps the language block for "
                             f"{key!r} (0x{addr:04X}+{project.lang_vp_words} words)")
    # explicit VPs from the project must not be reused either: a text widget there would
    # render the version word as characters, and its updates would erase the version
    taken = set(project.variables)
    shown = []
    for page in project.pages:
        for w in page.display:
            if "vp" in w and _num(w["vp"]) == vp:
                shown.append(w)
        for w in page.touch:                     # a touch control would overwrite the version
            if "vp" in w and _num(w["vp"]) == vp:
                raise ValueError(f"version_vp 0x{vp:04X} is written by a touch control")
        taken |= {_num(w["vp"]) for w in page.display if "vp" in w
                  and _num(w["vp"]) != vp}
    if len(shown) > 1:
        raise ValueError(f"version_vp 0x{vp:04X} is shown by {len(shown)} widgets")
    if shown and shown[0].get("type") not in ("data", "hex"):
        raise ValueError(f"version_vp 0x{vp:04X} is displayed by a "
                         f"{shown[0].get('type')!r} widget; a numeric one is required")
    taken |= {project.notice_progress_vp, project.notice_text_vp, project.notice_clear_vp}
    taken |= {project.notice_line_vp(i) for i in range(len(project.notice_lines))}
    if vp in taken:
        raise ValueError(f"version_vp 0x{vp:04X} is already used by a widget or variable")


def language_payload(project: Project) -> dict | None:
    """The mapping the demo app needs: key -> VP, plus the text of every language."""
    if not project.languages:
        return None
    payload = {"default": project.lang_default,
               "vps": language_vps(project),
               "languages": project.languages,
               # the runtime compares this with the panel before flashing
               "version": project.version,
               "version_vp": project.version_vp,
               # the canvas the firmware draws: a runtime refuses a panel of another size
               "screen": [project.width, project.height]}
    if project.notice_page is not None:
        payload["notice_page"] = project.notice_page
        payload["notice_progress_vp"] = project.notice_progress_vp
        payload["keep_slots"] = sorted(project.keep_slots)
    return payload


def build_notice_14(project: Project) -> bytes | None:
    """A 14.bin containing only the update notice page.

    Uploading this one-block file first makes the progress screen exist even on a panel
    that never ran this project; the full 14.bin replaces it during the update.
    """
    if project.notice_page is None:
        return None
    return disp_mod.build_14({project.notice_page: notice_records(project)})


def check_text_origins(project: Project) -> None:
    """Reject text widgets the panel would draw as nothing.

    The kernel starts drawing at (x, y) and needs a box at least one pixel taller than the
    glyph cell; a box whose height equals the cell renders empty (measured). Keeping this
    a build error saves a confusing round-trip to hardware.
    """
    for page in project.pages:
        for w in page.display:
            if w.get("type") not in ("text", "text_display"):
                continue
            box = w.get("box") or w.get("area")
            if not box or len(box) != 4:
                continue
            x, y = _num(w.get("x", 0)), _num(w.get("y", 0))
            cell = _num(w.get("size_y", w.get("size", 16)))
            xs, ys, xe, ye = (_num(v) for v in box)
            if not (xs <= x <= xe and ys <= y <= ye):
                raise ValueError(
                    f"page {page.id}: text at ({x},{y}) is outside its box {box}")
            if y + cell + 4 > ye:
                raise ValueError(
                    f"page {page.id}: text box {box} is not taller than the {cell} px cell "
                    f"plus a 4 px margin; the panel draws nothing (raise ye to {y + cell + 4})")


def check_text_font_cells(project: Project) -> None:
    """Text widgets must use the exact cell of the library they name.

    The kernel reads glyphs at a fixed stride from the library; a widget whose Font_X/Font_Y
    differs from the rasterised cell shows shifted fragments (the other half of the field
    reports: "some panels render Russian garbage"). Prebuilt `file:` libraries are checked
    only when the project declares both width and height; otherwise the stride is unknown.
    """
    cells = {}
    for spec in project.font_specs:
        # A prebuilt library has no dimensions in the file; only trust what the project
        # declares, otherwise a 16x16 default would reject or accept the wrong stride.
        if spec.get("file") and ("width" not in spec or "height" not in spec):
            continue
        cell = (_num(spec.get("width", spec.get("height", 16))),
                _num(spec.get("height", spec.get("width", 16))))
        cells[_num(spec.get("id"))] = cell
    if not cells:
        return
    for page in project.pages:
        for w in page.display:
            if w.get("type") not in ("text", "text_display"):
                continue
            lib = _num(w.get("lib", 0))
            if lib not in cells:
                continue
            size = _num(w.get("size", 32))
            got = (size, _num(w.get("size_y", size)))
            if got != cells[lib]:
                raise ValueError(
                    f"page {page.id}: text uses font {lib} cell {cells[lib]} but size "
                    f"{got}; the kernel would read glyphs at the wrong stride")

def build_14(project: Project) -> bytes:
    pages = {}
    if project.splash_page is not None:
        pages[0] = splash_records(project)
    lang_vps = language_vps(project) if project.languages else None
    for page in sorted(project.pages, key=lambda p: p.id):
        recs = [_display_record(w, lang_vps) for w in page.display]
        if recs:
            pages[page.id] = recs
    if project.notice_page is not None:
        busy = {p.id for p in project.pages}
        if project.notice_page in busy:
            raise ValueError(f"notice_page {project.notice_page} collides with a project page")
        pages[project.notice_page] = notice_records(project)
    return disp_mod.build_14(pages) if pages else disp_mod.build_14({0: []})


NOTICE_TEXT = "UPDATING - DO NOT POWER OFF"  # default, overridable via `notice_text`


def notice_clear_words(project: Project) -> list:
    """Basic-graphics command list that fills the whole screen.

    A graphics widget repaints when its VP changes, not when the page is shown again, so the
    uploader has to rewrite this list after switching to the notice page.
    """
    return [0x0004, 1, 0, 0, project.width - 1, project.height - 1,
            project.theme["bg"], 0xFF00]


def notice_records(project: Project) -> list:
    """The "updating, don't touch" screen.

    Deliberately built from text widgets and a bar only: font 0# lives in the kernel, so
    the notice keeps rendering while the background image library is being rewritten.
    """
    w, h = project.width, project.height
    vp = project.notice_progress_vp
    tv = project.notice_text_vp
    mid = h // 2
    # A page without a background image does not clear the framebuffer, so the previous
    # page stays visible underneath. A filled rectangle from the basic-graphics widget
    # clears it - and unlike an image it survives while 32.icl is being rewritten.
    clear = disp_mod.Display.graphics(project.notice_clear_vp, (0, 0, w - 1, h - 1))
    cyr = project.notice_font != 0
    notice_lib = None
    if cyr:
        try:
            notice_lib = build_fonts(project).get(f"{project.notice_font:02d}_font.bin")
        except Exception:      # a stand-in project in tests has no font specs
            notice_lib = None
    step = project.notice_size[1] + 6
    top = max(2, mid - 84)
    titles = []
    for i, line in enumerate(project.notice_lines):
        y = top + i * step
        data = fonts_mod.encode_text(line)
        # h_align="center" does not centre reliably on this firmware, and the kernel trims
        # blank columns, so the offset comes from the real glyph widths of our library.
        if notice_lib:
            width = fonts_mod.text_width(notice_lib, data, *project.notice_size,
                                        text_dis=project.notice_dis)
            x = max(0, (w - width) // 2)
        else:
            x = 0
        # spacing=True sets the fixed-pitch bit: with automatic spacing the kernel trims each
        # glyph's blank columns, which renders "UPDATING" as "UPDATI NG" (seen on hardware).
        # A generated CP1251 library rides in Font1_ID with encode mode 0; ASCII mode 2 reads
        # the kernel font as Font_X/2 wide glyphs.
        titles.append(disp_mod.Display.text(
            project.notice_line_vp(i), x, y, 0xFFFF, (x, y, w, y + step),
            len(data), font_x=project.notice_size[0],
            font_y=project.notice_size[1], font_id=project.notice_font,
            encode=0 if cyr else 2, h_align="left", spacing=True,
            text_dis=project.notice_dis))
    # the percentage and the bar sit below the last title line, whatever its count is
    pct_y = max(2, max(top + len(titles) * step + 4, mid - 20))
    # The percent and the bar are 48 px apart: the bar fills its box opaquely, so anything
    # inside that box disappears (seen on hardware as "indicator shown, number missing").
    # The kernel font at size 24 advances a full 24 px per glyph. The unit is a separate
    # text widget: the data widget clips the last column of its own unit (a half "%").
    pct_x = max(0, (w - 4 * 24) // 2)
    unit_x = pct_x + 3 * 24 + 6
    return [
        clear,
        *titles,
        disp_mod.Display.bar(vp, (max(0, w // 2 - 60), min(h - 1, pct_y + 48),
                                   min(w, w // 2 + 60), min(h - 1, pct_y + 72)),
                             project.theme["accent"], project.theme["track"],
                             project.theme["ink"], 0, 100),
        disp_mod.Display.data(vp, pct_x, pct_y, project.theme["ink"], 24, 3, 0, 0,
                              align="right"),
        # wide box so the glyph is not clipped at its cell edge
        disp_mod.Display.text(project.notice_unit_vp, unit_x, pct_y, project.theme["ink"],
                              (unit_x, pct_y, min(w, unit_x + 40), pct_y + 30), 1,
                              font_x=48, font_y=24, font_id=0, encode=2,
                              h_align="left", spacing=False),
    ]


def splash_clear_words(project: Project) -> list:
    """Basic-graphics command list that fills page 0 with the splash background colour."""
    return [0x0004, 1, 0, 0, project.width - 1, project.height - 1,
            project.splash_bg, 0xFF00]


def splash_records(project: Project) -> list:
    """The optional boot page: solid background plus up to six lines, no image needed.

    The kernel always boots page 0, so this is generated there; the host leaves it with
    `Screens.show_work_page()` after its UART session is open.
    """
    w, h = project.width, project.height
    recs = [disp_mod.Display.graphics(project.splash_clear_vp, (0, 0, w - 1, h - 1))]
    for i, line in enumerate(project.splash_lines):
        y = project.splash_y + i * project.splash_line_gap
        data = fonts_mod.encode_text(line)
        x = project.splash_x
        recs.append(disp_mod.Display.text(
            project.splash_line_vp(i), x, y, project.splash_color,
            (x, y, w, y + project.splash_line_gap), len(data),
            font_x=project.splash_size[0], font_y=project.splash_size[1],
            font_id=project.splash_font, encode=0 if project.splash_font else 2,
            h_align="left", spacing=True))
    return recs


def _display_record(w: dict, lang_vps: dict | None = None) -> bytes:
    if "lang" in w:
        if not lang_vps or w["lang"] not in lang_vps:
            raise ValueError(f"widget uses lang {w['lang']!r}, which is not in languages.table")
        w = dict(w, vp=lang_vps[w["lang"]], type=w.get("type", "text"))
    t = w["type"]
    if t == "icon":
        lo, hi, lib = w.get("icon", (0, 0, 48))
        return disp_mod.Display.icon(
            _num(w["vp"]), _num(w.get("x", 0)), _num(w.get("y", 0)),
            _num(w.get("min", 0)), _num(w.get("max", 100)),
            _num(lo), _num(hi), _num(lib),
            mode=_num(w.get("mode", 0)), layer=_num(w.get("layer", 0)),
            filter_set=_num(w.get("filter", 0)))
    if t == "data":
        return disp_mod.Display.data(
            _num(w["vp"]), _num(w.get("x", 0)), _num(w.get("y", 0)),
            color(w.get("color", "#ffffff")), font_size=_num(w.get("size", 32)),
            digits=_num(w.get("digits", 5)), decimals=_num(w.get("decimals", 0)),
            var_type=_num(w.get("var_type", 0)), align=w.get("align", "left"),
            zeros=bool(w.get("zeros", False)), unit=w.get("unit", ""),
            lib=_num(w.get("lib", 0)))
    if t == "text":
        box = w.get("box") or [w.get("x", 0), w.get("y", 0),
                               w.get("xe", 100), w.get("ye", 40)]
        return disp_mod.Display.text(
            _num(w["vp"]), _num(w.get("x", 0)), _num(w.get("y", 0)),
            color(w.get("color", "#ffffff")), tuple(_num(c) for c in box),
            length=_num(w.get("length", 64)), font_x=_num(w.get("size", 32)),
            font_y=_num(w.get("size_y", w.get("size", 32))),
            font_id=_num(w.get("lib", 0)), encode=_num(w.get("encode", 2)),
            h_align=w.get("align", "left"), v_align=w.get("valign", "top"),
            spacing=bool(w.get("spacing", False)))
    if t == "rtc":
        return disp_mod.Display.rtc(_num(w.get("x", 0)), _num(w.get("y", 0)),
                                    color(w.get("color", "#ffffff")),
                                    font_x=_num(w.get("size", 32)),
                                    fmt=w.get("format", "Y-M-D H:Q:S"))
    if t == "hex":
        return disp_mod.Display.hex_data(_num(w["vp"]), _num(w.get("x", 0)),
                                         _num(w.get("y", 0)),
                                         color(w.get("color", "#ffffff")),
                                         bytes_n=_num(w.get("bytes", 4)),
                                         bcd=bool(w.get("bcd", False)),
                                         font_x=_num(w.get("size", 16)))
    if t == "bar":
        box = w.get("box") or [w.get("x", 0), w.get("y", 0),
                               w.get("xe", 100), w.get("ye", 20)]
        return disp_mod.Display.bar(
            _num(w["vp"]), tuple(_num(c) for c in box),
            fg=color(w.get("fg", "#00ff00")), bg=color(w.get("bg", "#202020")),
            border=color(w.get("border", "#ffffff")),
            v_min=_num(w.get("min", 0)), v_max=_num(w.get("max", 100)),
            direction=w.get("direction", "right"),
            report_percent=bool(w.get("report_percent", False)),
            vp_rt=_num(w.get("vp_rt", 0)))
    if t == "curve":
        box = w.get("box") or [w.get("x", 0), w.get("y", 0),
                               w.get("xe", 100), w.get("ye", 100)]
        return disp_mod.Display.curve(
            tuple(_num(c) for c in box), ch=_num(w.get("channel", 0)),
            color=color(w.get("color", "#ffff00")),
            y_central=_num(w.get("y_central", 0)),
            vd_central=_num(w.get("vd_central", 0)),
            mul_y=_num(w.get("mul_y", 256)), dis_hor=_num(w.get("step", 1)),
            pixel_scale=_num(w.get("width", 0)),
            points_only=bool(w.get("points_only", False)))
    if t == "brightness":
        return disp_mod.Display.brightness(_num(w.get("vp", 0)))
    return record_mod.pack_display(t, w)


def build_22(project: Project) -> bytes:
    """VP initial values: big-endian word at byte offset vp*2."""
    buf = bytearray(INIT_SIZE)
    values = dict(project.variables)
    values.setdefault(project.version_vp, project.version)
    # The default language is preloaded so the panel shows its labels right after a flash,
    # without waiting for the host: init values apply at every power-up.
    default = project.languages.get(project.lang_default, {})
    for key, vp in language_vps(project).items():
        if default.get(key):
            values.setdefault(vp, default[key])
    if project.notice_page is not None:
        for i, line in enumerate(project.notice_lines):
            values.setdefault(project.notice_line_vp(i), line)
        values.setdefault(project.notice_unit_vp, "%")
    if project.splash_page is not None:
        for i, line in enumerate(project.splash_lines):
            values.setdefault(project.splash_line_vp(i), line)
    for vp, value in values.items():
        if not 0 <= vp <= 0xFFFF:
            raise ValueError(f"VP {vp:#06x} out of range")
        if isinstance(value, dict):
            data = fonts_mod.encode_text(str(value["text"]),
                                         str(value.get("encoding", "cp1251")))
        elif isinstance(value, str):
            data = fonts_mod.encode_text(value)
        else:
            data = struct.pack(">H", _num(value) & 0xFFFF)
        at = vp * 2
        buf[at:at + len(data)] = data
    if project.notice_page is not None:
        struct.pack_into(">8H", buf, project.notice_clear_vp * 2, *notice_clear_words(project))
    if project.splash_page is not None:
        struct.pack_into(">8H", buf, project.splash_clear_vp * 2, *splash_clear_words(project))
    return bytes(buf)


def _background_files(project: Project) -> dict[int, object]:
    images = dict(project.backgrounds)
    for page in project.pages:
        if page.image:
            images[page.id] = page.image
    return images


def _build_background_group(project: Project, files: dict) -> bytes:
    if not files:
        raise ValueError("background split leaves an empty image library")
    limit = image_mod.limit_for(project.image_limit)
    encoded = {}
    for image_id, path in files.items():
        img = image_mod.load(path, (project.width, project.height))
        encoded[image_id] = image_mod.encode_optimised(
            img, quality=project.jpeg_quality, max_bytes=limit,
            min_quality=project.jpeg_min_quality, allow_shrink=False)
    blob = icl_mod.build(encoded, limit)
    if len(blob) > SLOT_BYTES:
        raise ValueError(
            f"background library is {len(blob)} bytes, one flash slot is {SLOT_BYTES}; "
            f"lower jpeg_quality or split the pages with background_icl2")
    return blob


def _split_by_capacity(project: Project, files: dict) -> int:
    """Pick the first page id for the second library so both fit a 256 KiB slot."""
    ids = sorted(files)
    if len(ids) < 2:
        raise ValueError("auto_split needs at least two page images")
    for cut in ids[1:]:
        first = {i: files[i] for i in ids if i < cut}
        second = {i: files[i] for i in ids if i >= cut}
        if 0 in files:
            second[0] = files[0]
        try:
            _build_background_group(project, first)
            _build_background_group(project, second)
            return cut
        except (ValueError, RuntimeError):
            continue
    raise ValueError("background art does not fit two flash slots; reduce quality or pages")


def build_backgrounds(project: Project) -> dict[int, bytes]:
    """Return {ICL file id: bytes}.  One library normally, two when the art overflows."""
    files = _background_files(project)
    if not files:
        return {}
    split = project.background_split
    if project.auto_split:
        try:
            one = _build_background_group(project, files)
            project.background_icl2 = 0
            project.background_split = 0
            return {project.background_icl: one}
        except (ValueError, RuntimeError):
            split = _split_by_capacity(project, files)
            project.background_split = split
    if not project.background_icl2 or not split:
        return {project.background_icl: _build_background_group(project, files)}
    first = {i: p for i, p in files.items() if i < split}
    second = {i: p for i, p in files.items() if i >= split}
    # page 0 is the transition page: 0x00DF redraws the current page from the new
    # library, so it has to exist in both while the library is switched.
    if 0 in files:
        second[0] = files[0]
    return {
        project.background_icl: _build_background_group(project, first),
        project.background_icl2: _build_background_group(project, second),
    }


def page_icls(project: Project) -> dict[int, int]:
    """Page id -> background ICL id, for the host runtime."""
    out = {}
    for page in project.pages:
        out[page.id] = project.background_icl
        if project.background_icl2 and page.id >= project.background_split:
            out[page.id] = project.background_icl2
    return out


def ui_manifest(project: Project) -> dict:
    return {
        "screen": [project.width, project.height],
        "direction": project.direction,
        "primary_icl": project.background_icl,
        "background_icl2": project.background_icl2,
        "background_split": project.background_split,
        "pages": page_icls(project),
        "splash": ({"page": project.splash_page, "work_page": project.splash_work_page}
                   if project.splash_page is not None else None),
    }


def build_icons(project: Project) -> bytes | None:
    if not project.icons:
        return None
    limit = image_mod.limit_for(project.image_limit)
    encoded = {}
    for icon_id, path in project.icons.items():
        img = image_mod.load(path)
        encoded[icon_id] = image_mod.encode_optimised(
            img, quality=project.jpeg_quality_icons, max_bytes=limit,
            min_quality=project.jpeg_min_quality, allow_shrink=True)
    return icl_mod.build(encoded, limit)


def build_fonts(project: Project) -> dict:
    """Font slot files: `fonts:` specs rasterised from a TTF, plus prebuilt `libraries.fonts`."""
    out = {}
    for spec in project.font_specs:
        fid = _num(spec["id"])
        if spec.get("file") and not spec.get("ttf"):
            out[f"{fid:02d}_font.bin"] = Path(spec["file"]).read_bytes()
            continue
        w = _num(spec.get("width", spec.get("height", 16)))
        h = _num(spec.get("height", w))
        table = str(spec.get("table", "cp1251"))
        if table == "gb2312":
            data = fonts_mod.build_gb2312_font(str(spec["ttf"]), w, h)
        else:
            data = fonts_mod.build_cp1251_font(str(spec["ttf"]), w, h)
        out[f"{fid:02d}_font.bin"] = data
    for fid, path in project.fonts.items():
        out[f"{fid:02d}_font.bin"] = Path(path).read_bytes()
    return out


def build_cfg(project: Project) -> bytes:
    s = project.settings
    base = project.base_cfg.read_bytes() if project.base_cfg else None
    return cfg_mod.build(
        base=base,
        auto_upload=bool(s.get("auto_upload", True)),
        load_22=bool(s.get("load_22", True)),
        touch_sound=bool(s.get("touch_sound", False)),
        music=bool(s.get("music", False)),
        crc=bool(s.get("crc", False)),
        standby=bool(s.get("standby", False)),
        direction=project.direction,
        background_icl=project.background_icl,
        baud=_num(s.get("baud", 115200)),
        wae_file=_num(s.get("wae", 0)),
        init_file=FILE_22,
        backlight={"on": _num(s.get("brightness", 100)),
                   "off": _num(s.get("standby_brightness", 10)),
                   "wake_10ms": _num(s.get("wake_10ms", 3000))},
        size=0x30,
    )


def build_all(project: Project) -> dict:
    """Return {file name: bytes} ready to be written into DWIN_SET/."""
    check_reserved_vps(project)
    check_text_origins(project)
    check_text_font_cells(project)
    out = {
        "13_touch.bin": build_13(project),
        "14_display.bin": build_14(project),
        "22_init.bin": build_22(project),
        "T5LCFG.CFG": build_cfg(project),
    }
    for icl_id, blob in build_backgrounds(project).items():
        out[f"{icl_id:02d}_background.icl"] = blob
    icons = build_icons(project)
    if icons:
        out[f"{project.icon_icl:02d}_icons.icl"] = icons
    out.update(build_fonts(project))
    out = {k: v for k, v in out.items() if v is not None}
    for name, data in out.items():
        if len(data) > SLOT_BYTES:
            raise ValueError(
                f"{name}: {len(data)} bytes does not fit one {SLOT_BYTES // 1024} KB flash "
                f"slot; the uploader would run into the next slot - shrink the art, drop "
                f"pages or split them into another project")
    return out


def firmware_version(dev, project: Project) -> int:
    """The version word the panel has in flash (0 when it was never written)."""
    return dev.read_vp(project.version_vp)[0]


def write_dwin_set(project: Project, out_dir) -> list:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for name, data in build_all(project).items():
        path = out_dir / name
        path.write_bytes(data)
        written.append(path)
    payload = language_payload(project)
    if payload:
        path = out_dir.parent / "lang.json"
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        written.append(path)
    ui_path = out_dir.parent / "ui.json"
    ui_path.write_text(json.dumps(ui_manifest(project), ensure_ascii=False, indent=2),
                       encoding="utf-8")
    written.append(ui_path)
    # previews live next to DWIN_SET (like lang.json) so a build can be eyeballed
    from . import preview

    written += preview.render(project, out_dir.parent / "preview")
    return written


SLOTS = {"13_touch.bin": 13, "14_display.bin": 14, "22_init.bin": 22}
SLOT_BYTES = 256 * 1024   # one file id is one fixed flash subspace


def upload(dev, project: Project, files: dict | None = None, progress=None,
           delay_ms: int = 20) -> list:
    """Push the built files to the display over UART.

    Shows the project's notice page (unless `notice_page` is disabled) as soon as the
    display table is written, so the update is visible before the big libraries are
    replaced. `keep_slots` (the font the notice title uses) are written before the page is
    redrawn once more with the new font.
    """
    files = files or build_all(project)
    dev.wait_idle()
    slots = dict(SLOTS)
    for icl_id in (project.background_icl, project.background_icl2):
        if icl_id:
            slots[f"{icl_id:02d}_background.icl"] = icl_id
    slots[f"{project.icon_icl:02d}_icons.icl"] = project.icon_icl
    for name in files:
        if name.endswith("_font.bin"):
            slots[name] = int(name.split("_")[0], 10)
    items = [(slots[name], data) for name, data in files.items() if name in slots]
    keep = [(slot, data) for slot, data in items if slot in project.keep_slots]
    items = [(slot, data) for slot, data in items if slot not in project.keep_slots]
    # 14.bin must be the first flash write: the GUI re-reads the display table while it
    # runs, and writing any other slot first can leave the flash controller/parser in a
    # state where the next 14.bin block never completes (0x00AA stays 0x5A02, measured).
    # Freeze the installed notice page first (best effort), write 14, then reboot.
    display = dict(items).get(SLOTS["14_display.bin"])
    if display is not None:
        dev.stop_refresh()
        dev.upload_slot(SLOTS["14_display.bin"], display, delay_ms=20)
        dev.reset()
        dev.wait_ready(15)
        items = [(slot, data) for slot, data in items if slot != SLOTS["14_display.bin"]]
    if project.notice_page is not None:
        line_vps = [(project.notice_line_vp(i), fonts_mod.encode_text(line))
                    for i, line in enumerate(project.notice_lines)]

        def show_notice():
            dev.show_notice(project.notice_page, project.notice_progress_vp,
                            project.notice_clear_vp, notice_clear_words(project),
                            line_vps)

        # The page is already in the freshly written 14.bin: show it before the font so
        # the blank interval is just the 14.bin write, then redraw with the new font.
        show_notice()
    for slot, data in sorted(keep, key=lambda item: item[0]):
        dev.upload_slot(slot, data, delay_ms=delay_ms)
    if project.notice_page is not None:
        show_notice()
    dev.upload_files(items, delay_ms=delay_ms, notice_page=None,
                     progress_vp=project.notice_progress_vp, progress=progress)
    dev.end_update()
    return sorted((slot, name) for name, data in files.items() if name in slots
                  for slot in [slots[name]] if slot in project.keep_slots)
