"""Generic 13.bin / 14.bin record packers driven by ``spec.py``.

Every documented widget is available from YAML: the friendly constructors used by the
demo and the examples are only shortcuts over the same tables.  A project can therefore
use a control that has no Python builder at all:

    display:
      - {type: popup_menu, vp: 0x5000, box: [10, 10, 200, 40], ...}
"""

from __future__ import annotations

import struct

from . import spec


def rgb565(value) -> int:
    if isinstance(value, int):
        if value <= 0xFFFF:
            return value
        value &= 0xFFFFFF
        return (((value >> 19) & 0x1F) << 11) | (((value >> 10) & 0x3F) << 5) | ((value >> 3) & 0x1F)
    s = str(value).lstrip("#")
    if len(s) != 6:
        raise ValueError(f"colour must be #RRGGBB, got {value!r}")
    rgb = int(s, 16)
    r, g, b = (rgb >> 16) & 0xFF, (rgb >> 8) & 0xFF, rgb & 0xFF
    return ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)


def _u(value, size: int) -> bytes:
    return (int(value) & ((1 << (8 * size)) - 1)).to_bytes(size, "big")


def _put(buf: bytearray, off: int, size: int, kind: str, value) -> None:
    if value is None:
        return
    if kind == "area":
        xs, ys, xe, ye = value
        data = struct.pack(">HHHH", int(xs) & 0xFFFF, int(ys) & 0xFFFF,
                           int(xe) & 0xFFFF, int(ye) & 0xFFFF)
    elif kind == "text":
        if isinstance(value, (bytes, bytearray)):
            data = bytes(value)
        else:
            data = str(value).encode("cp1251", errors="replace")
        data = data[:size].ljust(size, b"\x00")
    elif kind == "raw":
        if isinstance(value, int):
            data = bytes([value & 0xFF])
        elif isinstance(value, str):
            data = bytes.fromhex(value.replace(" ", ""))
        elif isinstance(value, (bytes, bytearray)):
            data = bytes(value)
        else:
            data = bytes(int(v) & 0xFF for v in value)
        data = data[:size].ljust(size, b"\x00")
    else:
        data = _u(value, size)
    buf[off:off + len(data)] = data


def _area(props: dict, name: str) -> list | None:
    if name in props:
        return props[name]
    if name in ("area", "tp_area"):
        value = props.get("area") or props.get("box")
        if value is not None and len(value) == 4:
            return value
    if name == "area" and all(k in props for k in ("x", "y", "xe", "ye")):
        return [props["x"], props["y"], props["xe"], props["ye"]]
    return None


def _colour_field(name: str, size: int) -> bool:
    return size == 2 and (name == "color" or name.endswith("_color") or name in ("color0", "color1"))


def _rect(props: dict, prefix: str = "") -> dict:
    """x/y/xe/ye aliases used by the process bar and a few legacy widgets."""
    out = {}
    for dst, src in (("x", "x"), ("y", "y"), ("xe", "xe"), ("ye", "ye")):
        if src in props:
            out[prefix + dst] = props[src]
    return out


def pack_display(name: str | int, props: dict) -> bytes:
    key, entry = spec.display_type(name)
    p = _normalise_display(key, dict(props))
    buf = bytearray(entry["size"])
    buf[0] = 0x5A
    buf[1] = entry["code"]
    buf[2:4] = b"\xff\xff"
    buf[4:6] = _u(entry["len_dsc"], 2)
    allowed = {f["name"] for f in entry["fields"] if f["name"]} | _DISPLAY_META
    unknown = set(p) - allowed
    if unknown:
        raise ValueError(f"display {key}: unknown properties {sorted(unknown)}")
    for field in entry["fields"]:
        fname, off, size, kind = field["name"], field["offset"], field["len"], field["kind"]
        if not fname:
            continue
        value = p.get(fname)
        if value is None and kind == "area":
            value = _area(p, fname)
        if value is None:
            continue
        if _colour_field(fname, size) and isinstance(value, str):
            value = rgb565(value)
        _put(buf, off, size, kind, value)
    return bytes(buf)


def pack_touch(name: str | int, props: dict) -> bytes:
    if str(name) in ("key", "basic"):
        return _basic_touch(props)
    if str(name) == "keyboard":
        raise ValueError("keyboard is expanded into key records by the compiler")
    key, entry = spec.touch_type(name)
    p = _normalise_touch(key, entry, dict(props))
    buf = bytearray(entry["size"])
    allowed = {f["name"] for f in entry["fields"] if f["name"]} | _TOUCH_META
    unknown = set(p) - allowed
    if unknown:
        raise ValueError(f"touch {key}: unknown properties {sorted(unknown)}")
    for field in entry["fields"]:
        fname, off, size, kind = field["name"], field["offset"], field["len"], field["kind"]
        value = p.get(fname)
        if fname == "marker_fe":
            value = 0xFE
        elif fname in ("zero", "null", "reserved", "undefined"):
            value = 0 if value is None else value
        if value is None and kind == "area":
            value = _area(p, fname)
        if value is None:
            continue
        if _colour_field(fname, size) and isinstance(value, str):
            value = rgb565(value)
        _put(buf, off, size, kind, value)
    return bytes(buf)


def _basic_touch(props: dict) -> bytes:
    area = props.get("area")
    if not area or len(area) != 4:
        raise ValueError("touch key needs area [xs, ys, xe, ye]")
    pic = int(props.get("page_id", props.get("pic_id", props.get("page", 0)))) & 0x3FF
    ivr = int(props.get("ivr", 0)) & 0x3F
    code = int(props.get("key", 0x30)) & 0xFFFF
    nxt = props.get("page", props.get("pic_next"))
    nxt = 0xFF00 if nxt is None else int(nxt)
    on = props.get("pic_on", 0xFF00)
    hi = ((pic >> 8) & 0x03) | ((ivr & 0x3F) << 2)
    rec = bytearray(16)
    rec[0:2] = bytes([hi, pic & 0xFF])
    rec[2:10] = struct.pack(">HHHH", *(int(v) & 0xFFFF for v in area))
    rec[10:12] = _u(nxt, 2)
    rec[12:14] = _u(on, 2)
    rec[14:16] = _u(code, 2)
    return bytes(rec)


_DISPLAY_META = {
    "type", "comment", "note", "lang", "raw", "box", "area", "text", "value",
    "size", "size_y", "lib", "min", "max", "digits", "decimals", "align", "zeros",
    "unit", "spacing", "encode", "channel", "step", "width", "points_only", "dashed",
    "format", "bytes", "bcd", "direction", "report_percent", "icon", "layer", "filter",
    "x", "y", "xe", "ye", "h_align", "v_align", "fg", "bg", "border", "sub_type",
    "scale", "animation", "start", "end", "file", "vid", "rate", "content",
    "var_type", "vp_rt", "line_height", "speed", "font", "text_dis", "reserved",
}

_TOUCH_META = {
    "type", "comment", "note", "area", "box", "page", "page_id", "pic_id", "key",
    "vp", "auto_upload", "words", "lib", "size", "size_y", "color", "cursor_x",
    "cursor_y", "cursor_color", "kb_page", "kb_area", "kb_x", "kb_y", "x", "y",
    "limit", "v_min", "v_max", "min", "max", "decrease", "wrap", "once", "bit",
    "mode", "prev", "next", "vertical", "step", "hold", "digits", "decimals",
    "var_type", "report_length", "hidden", "layer", "font", "font_ver", "speed",
    "distance", "ivr", "scan_mode", "extra",
}

# -- normalisation: friendly names -> schema fields ---------------------------

def _normalise_display(key: str, p: dict) -> dict:
    box = p.get("box") or p.get("area")
    names = {f["name"] for f in spec.display_types()[key]["fields"]}
    if "min" in p:
        for target in ("v_min", "v_begin"):
            if target in names:
                p[target] = p.pop("min")
                break
    if "max" in p:
        for target in ("v_max", "v_end"):
            if target in names:
                p[target] = p.pop("max")
                break
    if "vp" in p and "vp" not in names:
        if key == "image_animation":
            p["fixed"] = p.pop("vp")
        else:
            p.pop("vp")
    if box and "area" in names:
        p["area"] = box if "area" not in p else p["area"]
    if box and all(k in names for k in ("x", "y", "xe", "ye")):
        p.setdefault("x", box[0])
        p.setdefault("y", box[1])
        p.setdefault("xe", box[2])
        p.setdefault("ye", box[3])
    # common aliases
    if "lib" in p:
        for target in ("lib_id", "icon_lib", "font0_id", "font_id", "file_id_icl",
                       "icl_lib_id", "font_lib"):
            if any(f["name"] == target for f in spec.display_types()[key]["fields"]):
                p[target] = p.pop("lib")
                break
    for src, target in (("size", "font_size"), ("size", "font_x_dots"),
                        ("size", "font_width"), ("size", "font_hor"),
                        ("size", "font0_x_dots"), ("size", "wide_x")):
        if src in p and any(f["name"] == target for f in spec.display_types()[key]["fields"]):
            p[target] = p.pop(src)
            break
    for src, target in (("size_y", "font_y_dots"), ("size_y", "font_ver"),
                        ("size_y", "font0_y_dots"), ("size_y", "wide_y")):
        if src in p and any(f["name"] == target for f in spec.display_types()[key]["fields"]):
            p[target] = p.pop(src)
            break

    if key == "data_variables":
        if "var_type" in p:
            p["variable_data_type"] = p.pop("var_type")
        if "digits" in p:
            p["integer_digits"] = p.pop("digits")
        if "decimals" in p:
            p["decimal_places"] = p.pop("decimals")
        if "align" in p:
            aligns = {"left": 0, "right": 1, "center": 2, "centre": 2}
            align = p.pop("align")
            p["alignment"] = aligns[align] if isinstance(align, str) else int(align)
        flags = int(p.get("alignment", 0))
        if p.pop("zeros", False):
            flags |= 0x40
        if p.pop("spacing", False):
            flags |= 0x80
        p["alignment"] = flags
        if "unit" in p:
            unit = str(p.pop("unit")).encode("ascii", errors="replace")[:11]
            p["len_unit"] = len(unit)
            p["string_unit"] = unit
    elif key == "text_display":
        encode = int(p.pop("encode", 2))
        spacing = bool(p.pop("spacing", False))
        h = p.pop("h_align", p.pop("align", "left"))
        v = p.pop("v_align", "top")
        hmap = {"left": 0, "right": 1, "center": 2, "centre": 2}
        vmap = {"top": 0, "bottom": 1, "middle": 2, "center": 2}
        p["encode_mode"] = (encode & 0x7F) | (hmap.get(h, 0) << 5) | (vmap.get(v, 0) << 4) \
            | (0x80 if spacing else 0)
        lib = int(p.get("font0_id", 0))
        font0 = 0 if encode in (0, 5) else lib
        p["font0_id"], p["font1_id"] = font0, lib
        if "length" in p:
            p["text_length"] = p.pop("length")
        p.setdefault("text_length", 64)
    elif key == "process_bar":
        for k in ("x", "y", "xe", "ye"):
            if k in p:
                p[k] = int(p[k])
        if "fg" in p:
            p["fg_color"] = p.pop("fg")
        if "bg" in p:
            p["bg_color"] = p.pop("bg")
        if "border" in p:
            p["border_color"] = p.pop("border")
        if "min" in p:
            p["v_min"] = p.pop("min")
        if "max" in p:
            p["v_max"] = p.pop("max")
        if "report_percent" in p:
            p["mode"] = int(p.get("mode", 0)) | (0x80 if p.pop("report_percent") else 0)
        if isinstance(p.get("direction"), str):
            p["direction"] = {"right": 0, "left": 1, "up": 2, "down": 3}[p["direction"]]
    elif key == "real_time_curves":
        if "channel" in p:
            p["chanel"] = p.pop("channel")
        if "step" in p:
            p["dis_hor"] = p.pop("step")
        if "width" in p:
            p["pixel_scale"] = p.pop("width")
        if "points_only" in p:
            p["display_flags"] = int(p.get("display_flags", 0)) | (0x80 if p.pop("points_only") else 0)
    elif key == "basic_graphics":
        if p.pop("dashed", False):
            p["dashed_line_en"] = 0x5A
    elif key in ("artistic_variables",):
        if "var_type" in p:
            p["vp_mode"] = p.pop("var_type")
        if "digits" in p:
            p["integer_digits"] = p.pop("digits")
        if "decimals" in p:
            p["decimal_digits"] = p.pop("decimals")
    elif key == "hex_data":
        flags = 0
        if "bytes" in p:
            flags = int(p.pop("bytes")) & 0x0F
        if p.pop("bcd", False):
            flags |= 0x80
        if flags or p.get("mode") is None:
            p["mode"] = flags
    elif key in ("rtc_display_text", "rtc_display_watch"):
        if "format" in p:
            p["string_code"] = p.pop("format")
        p.setdefault("sub_type", 0 if key.endswith("text") else 1)
    elif key == "variable_icon" and "icon" in p:
        lo, hi, lib = p.pop("icon")
        p.setdefault("icon_min", lo)
        p.setdefault("icon_max", hi)
        p.setdefault("icon_lib", lib)
    elif key == "video":
        if "rate" in p:
            p["fps_video"] = p.pop("rate")
    elif key == "qr_code":
        if "content" in p:
            p["vp"] = p.pop("content")
    return p


def _normalise_touch(key: str, entry: dict, p: dict) -> dict:
    area = p.get("area") or p.get("box")
    if area is not None:
        p["tp_area"] = area
    p["pic_id"] = int(p.get("pic_id", p.get("page_id", 0)))
    p["tp_code"] = entry["code"]
    if entry["code"] >> 8 in (0xFE, 0xFD):
        upload = bool(p.pop("auto_upload", True))
        p["tp_code"] = (0xFE if upload else 0xFD) << 8 | (entry["code"] & 0xFF)
    if "page" in p:
        p["pic_next"] = p.pop("page")
    p.setdefault("pic_next", 0xFF00)
    p.setdefault("pic_on", 0xFF00)
    if "key" in p:
        p["key_code"] = p.pop("key")
    if "var_type" in p:
        p["v_type"] = p.pop("var_type")
    if "words" in p:
        p["vp_len_max"] = p.pop("words")
    if "lib" in p:
        for target in ("lib_id", "lib_gbk1", "font_lib"):
            if any(f["name"] == target for f in entry["fields"]):
                p[target] = p.pop("lib")
                break
    for src, target in (("size", "font_hor"), ("size", "font_width"),
                        ("size", "font_scale1"), ("size", "font0_x_dots")):
        if src in p and any(f["name"] == target for f in entry["fields"]):
            p[target] = p.pop(src)
            break
    for src, target in (("size_y", "font_ver"), ("size_y", "font_scale2")):
        if src in p and any(f["name"] == target for f in entry["fields"]):
            p[target] = p.pop(src)
            break
    if "kb_page" in p:
        p["pic_kb"] = p.pop("kb_page")
    if "kb_area" in p:
        p["area_kb"] = p.pop("kb_area")
    if "kb_x" in p or "kb_y" in p:
        p["area_kb_position_x"] = p.pop("kb_x", 0)
        p["area_kb_position_y"] = p.pop("kb_y", 0)
    if "digits" in p:
        p["n_int"] = p.pop("digits")
    if "decimals" in p:
        p["n_dot"] = p.pop("decimals")
    if "min" in p:
        p["v_min"] = p.pop("min")
    if "max" in p:
        p["v_max"] = p.pop("max")
    if key == "data_input":
        if "font" in p:
            p["font_hor"] = p.pop("font")
        if p.pop("limit", False):
            p["limite_en"] = 0xFF
        if "hidden" in p:
            p["hide_en"] = 0 if p.pop("hidden") else 1
    elif key == "ascii_text_input":
        font = int(p.get("font_hor", 16))
        lib = int(p.get("lib_id", 0))
        if "font_ver" not in p:
            p["font_ver"] = font * 2 if lib == 0 else font
        if p.pop("report_length", True):
            p["scan_return_mode"] = 0x55
        if p.pop("hidden", False):
            p["display_en"] = 1
    elif key == "return_key_code":
        if "vp_mode" in p:
            p["tp_mode"] = p.pop("vp_mode")
        if "hold" in p:
            p["hold_time"] = p.pop("hold")
    elif key == "incremental_adjustment":
        if "step" in p:
            p["adj_step"] = p.pop("step")
        p["adj_mode"] = 0 if p.pop("decrease", False) else 1
        p["return_mode"] = 1 if p.pop("wrap", False) else 0
        p["key_mode"] = 1 if p.pop("once", True) else 0
    elif key == "bit_button":
        modes = {"clear": 0, "set": 1, "toggle": 2, "momentary": 3}
        mode = p.pop("mode", "toggle")
        p["adj_mode"] = modes[mode] if isinstance(mode, str) else int(mode)
        if "bit" in p:
            p["bit_pos"] = p.pop("bit")
    elif key == "page_sliding":
        if "prev" in p:
            p["pic_front"] = p.pop("prev")
        if "next" in p:
            p["gest_pic_next"] = p.pop("next")
        if "speed" in p:
            p["push_speed_set"] = p.pop("speed")
        if "distance" in p:
            p["push_dis_set"] = p.pop("distance")
        if p.pop("vertical", False):
            p["fb_en"] = int(p.get("fb_en", 0)) | 0x80
    elif key == "sliding_adjustment":
        if "step" in p:
            p["step_dis"] = p.pop("step")
    elif key == "rotation_adjustment":
        if "min" in p:
            p["v_begin"] = p.pop("min")
        if "max" in p:
            p["v_end"] = p.pop("max")
    elif key == "popup_menu":
        if "menu_page" in p:
            p["pic_menu"] = p.pop("menu_page")
    return p
