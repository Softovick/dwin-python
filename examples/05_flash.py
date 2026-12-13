#!/usr/bin/env python3
"""Compile a project, write it over UART and verify the version word."""
from pathlib import Path
import sys

from dwin import DWIN
from dwin.adv.build import build_all, upload
from dwin.adv.project import Project

project_path = Path(sys.argv[1] if len(sys.argv) > 1 else "demo/project.yaml")
project = Project.load(project_path)
with DWIN("auto", timeout=2.0, retries=3) as d:
    print("panel version:", d.read_vp(project.version_vp)[0],
          "project:", project.version)
    files = build_all(project)
    upload(d, project, files=files,
           progress=lambda n, t: print(f"\r{n}/{t} bytes", end="", flush=True))
    print("\nreset and wait")
    d.end_update(wait=15)
    print("panel now:", d.read_vp(project.version_vp)[0])
