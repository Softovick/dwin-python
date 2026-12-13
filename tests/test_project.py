from pathlib import Path

import pytest

from dwin.adv import icl
from dwin.adv.build import build_all, build_14, build_notice_14, ui_manifest
from dwin.adv.project import Project, ProjectError


def project(tmp_path: Path, **project):
    from PIL import Image
    img = tmp_path / "bg.png"
    Image.new("RGB", (100, 50), (10, 20, 30)).save(img)
    raw = {
        "project": {"name": "t", "screen": {"width": 100, "height": 50}, **project},
        "pages": [{"id": 0, "image": str(img), "display": [
            {"type": "data", "vp": 0x5001, "x": 1, "y": 2},
            {"type": "variable_icon", "vp": 0x5002, "x": 1, "y": 2},
        ], "touch": [
            {"type": "key", "area": [1, 2, 10, 20], "key": 0x31, "page": 1},
            {"type": "bit_button", "area": [1, 2, 10, 20], "vp": 0x5001,
             "bit": 2, "mode": "toggle"},
        ]}],
    }
    return Project(raw, tmp_path)


def test_builds_all_containers_and_notice(tmp_path):
    p = project(tmp_path)
    files = build_all(p)
    assert set(files) >= {"13_touch.bin", "14_display.bin", "22_init.bin",
                          "32_background.icl", "T5LCFG.CFG"}
    assert all(len(v) for v in files.values())
    assert b"\x5a\x00" in files["14_display.bin"]
    notice = build_notice_14(p)
    assert notice and len(notice) < len(files["14_display.bin"])


def test_background_split_puts_page_zero_in_both(tmp_path):
    from PIL import Image
    pages = []
    for i in range(4):
        img = tmp_path / f"{i}.png"
        Image.new("RGB", (100, 50), (i * 40, 20, 30)).save(img)
        pages.append({"id": i, "image": str(img)})
    raw = {"project": {"name": "s", "screen": {"width": 100, "height": 50},
                       "background_icl2": 33, "background_split": 2},
           "pages": pages}
    p = Project(raw, tmp_path)
    files = build_all(p)
    assert sorted(icl.parse(files["32_background.icl"])) == [0, 1]
    assert sorted(icl.parse(files["33_background.icl"])) == [0, 2, 3]
    assert ui_manifest(p)["pages"] == {0: 32, 1: 32, 2: 33, 3: 33}


def test_auto_split_is_used_when_one_library_overflows(tmp_path, monkeypatch):
    import dwin.adv.build as build
    from PIL import Image
    pages = []
    for i in range(4):
        img = tmp_path / f"{i}.png"
        Image.new("RGB", (100, 50), (i * 40, 20, 30)).save(img)
        pages.append({"id": i, "image": str(img)})
    raw = {"project": {"name": "a", "screen": {"width": 100, "height": 50},
                       "auto_split": True, "background_icl2": 33},
           "pages": pages}
    p = Project(raw, tmp_path)

    def fake_group(project, files):
        blob = b"x" * (len(files) * 1000)
        if len(blob) > 3500:
            raise ValueError("does not fit")
        return blob

    monkeypatch.setattr(build, "_build_background_group", fake_group)
    libs = build.build_backgrounds(p)
    assert set(libs) == {32, 33}
    assert p.background_split == 2


def test_unknown_widget_is_rejected(tmp_path):
    raw = {"project": {"name": "x"}, "pages": [{"id": 0, "display": [
        {"type": "no_such_widget"}]}]}
    with pytest.raises(ProjectError, match="unknown display type"):
        Project(raw, tmp_path)


def test_text_widget_cell_must_match_generated_font(tmp_path):
    import pytest
    from dwin.adv.project import Project
    (tmp_path / "p.yaml").write_text("""project:
  name: cell
  screen: {width: 100, height: 80}
pages:
  - id: 0
    display:
      - {type: text, vp: 0x5000, x: 1, y: 1, color: "#ffffff", box: [1,1,90,30], length: 4, size: 20, size_y: 24, lib: 30}
fonts:
  - {id: 30, file: font.bin, width: 14, height: 16}
""", encoding="utf-8")
    (tmp_path / "font.bin").write_bytes(b"\0" * 1024)
    with pytest.raises(ValueError, match="wrong stride"):
        build_all(Project.load(tmp_path / "p.yaml"))


def test_undeclared_prebuilt_font_is_not_checked(tmp_path):
    from dwin.adv.project import Project
    (tmp_path / "p.yaml").write_text("""project:
  name: prebuilt
  screen: {width: 100, height: 80}
pages:
  - id: 0
    display:
      - {type: text, vp: 0x5000, x: 1, y: 1, color: "#ffffff", box: [1,1,90,30], length: 4, size: 20, size_y: 24, lib: 31}
fonts:
  - {id: 31, file: font.bin}
""", encoding="utf-8")
    (tmp_path / "font.bin").write_bytes(b"\0" * 1024)
    build_all(Project.load(tmp_path / "p.yaml"))  # no cell metadata -> no false rejection
