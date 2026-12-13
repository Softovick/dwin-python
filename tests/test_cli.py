from pathlib import Path

from dwin.cli import main


def test_build_runs_without_a_display(monkeypatch, tmp_path):
    def fail(_baud):
        raise AssertionError("build must not probe a serial port")

    monkeypatch.setattr("dwin.discovery.find_display", fail)
    assert main(["build", "demo/project.yaml", str(tmp_path / "out")]) == 0
    assert (tmp_path / "out" / "DWIN_SET" / "14_display.bin").exists()
