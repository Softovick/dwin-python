#!/usr/bin/env python3
"""YAML -> DWIN_SET + a FAT32 image for a manual SD-card update."""
from pathlib import Path
import sys

from dwin.adv.build import write_dwin_set
from dwin.adv.disk import image_from_dwin_set
from dwin.adv.project import Project

project = Project.load(sys.argv[1] if len(sys.argv) > 1 else "demo/project.yaml")
out = Path("out")
write_dwin_set(project, out / "DWIN_SET")
print(image_from_dwin_set(out / "DWIN_SET", out / "firmware.img", size_mb=64))
