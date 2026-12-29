# SPDX-License-Identifier: GPL-3.0-or-later
"""The search for Blender never picks a program from the project folder.

    python tests/test_find.py            (takes a second; Blender is not started)
"""
import os
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/meshcrafter3d/scripts"))
import blender

EXE = "blender.exe" if os.name == "nt" else "blender"


def fake(folder):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / EXE).write_bytes(b"")
    (folder / EXE).chmod(0o755)
    return folder


with tempfile.TemporaryDirectory(prefix="meshcrafter3d-") as t:
    t = pathlib.Path(t).resolve()
    project, installed = fake(t / "project"), fake(t / "installed")
    fake(project / "bin")
    os.environ.pop("BLENDER", None)
    blender.PLACES = {}
    start = os.getcwd()
    os.chdir(project)
    try:
        for path in ("", ".", "bin", str(project), os.pathsep.join(["", ".", "bin", str(project)])):
            os.environ["PATH"] = path
            try:
                got = blender.find()
            except SystemExit:
                got = None
            assert got is None, f"PATH={path!r} picked {got}"
        print("ok  ignores a program in the project folder")
        os.environ["PATH"] = os.pathsep.join([".", str(project), str(installed)])
        got = pathlib.Path(blender.find())
        assert got.is_absolute() and got.parent.resolve() == installed, got
        print("ok  finds the installed program through PATH")
    finally:
        os.chdir(start)
print("ALL PASSED")
