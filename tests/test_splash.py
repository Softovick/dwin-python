from pathlib import Path

import pytest

from dwin.adv.build import build_all, ui_manifest
from dwin.adv.display import parse_14
from dwin.adv.project import Project, ProjectError

HERE = Path(__file__).resolve().parents[1]
TTF = HERE / "demo" / "assets" / "LiberationSans-Regular.ttf"


def project(tmp_path, splash="""splash:
    work_page: 1
    title: DWIN
    text: Waiting for the application...
    font: 30
    size: [14, 16]
"""):
    (tmp_path / "p.yaml").write_text(f"""project:
  name: splash
  screen: {{width: 100, height: 80}}
  direction: 0
  {splash}
pages:
  - id: 1
    display:
      - {{type: text, vp: 0x5000, x: 1, y: 1, color: "#ffffff", box: [1, 1, 90, 30], length: 4, size: 14, size_y: 16, lib: 30}}
fonts:
  - {{id: 30, ttf: "{TTF.as_posix()}", width: 14, height: 16}}
""", encoding="utf-8")
    return Project.load(tmp_path / "p.yaml")


def test_splash_is_page_zero_and_manifest_points_to_work_page(tmp_path):
    p = project(tmp_path)
    files = build_all(p)
    pages = parse_14(files["14_display.bin"])
    assert 0 in pages and pages[0]
    assert p.splash_work_page == 1
    assert ui_manifest(p)["splash"] == {"page": 0, "work_page": 1}
    # the title is preloaded, so page 0 is not blank before the host connects
    assert "DWIN".encode("cp1251") in files["22_init.bin"]


def test_splash_rejects_page_zero_collision(tmp_path):
    project(tmp_path)
    (tmp_path / "q.yaml").write_text((tmp_path / "p.yaml").read_text(encoding="utf-8")
                                     .replace("id: 1", "id: 0"), encoding="utf-8")
    with pytest.raises(ProjectError, match="page 0"):
        Project.load(tmp_path / "q.yaml")


def test_screens_leave_splash_for_work_page(tmp_path):
    from dwin.screens import Screens
    p = project(tmp_path)
    manifest = tmp_path / "ui.json"
    import json
    manifest.write_text(json.dumps(ui_manifest(p)), encoding="utf-8")

    class Fake:
        def __init__(self):
            self.shown = None
        def resolution(self):
            return (100, 80)
        def show_page(self, page, icl=None):
            self.shown = (page, icl)

    d = Fake()
    Screens.load(manifest).show_work_page(d)
    assert d.shown == (1, 32)
