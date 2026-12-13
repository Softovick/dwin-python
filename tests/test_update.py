from pathlib import Path

from dwin import DWIN
from dwin.adv.build import build_all, upload
from dwin.adv.project import Project
from dwin.transport import FakeDisplay

HERE = Path(__file__).resolve().parents[1]


def test_update_shows_progress_then_writes_everything():
    project = Project.load(HERE / "demo" / "project.yaml")
    fake = FakeDisplay()
    d = DWIN(transport=fake)
    kept = upload(d, project, delay_ms=1)
    assert kept == [(30, "30_font.bin")]
    # 14.bin is the first flash write; the notice font follows after the reset
    assert fake.flash_order[0] == 14 * 8
    assert 30 * 8 in fake.flash_order
    # progress VPs reached 0 and 100, and the notice page was selected
    progress = [words[0] for vp, words in fake.writes if vp == project.notice_progress_vp]
    assert 0 in progress and 100 in progress
    assert any(vp == 0x0084 and words[1] == project.notice_page
               for vp, words in fake.writes)
    # the full display table ends up in slot 14
    files = build_all(project)
    blocks = (len(files["14_display.bin"]) + 32767) // 32768
    slot14 = b"".join(fake.flash[14 * 8 + i] for i in range(blocks))
    assert slot14[:len(files["14_display.bin"])] == files["14_display.bin"]
    d.close()
