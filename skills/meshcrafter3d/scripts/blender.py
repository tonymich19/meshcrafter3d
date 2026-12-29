# SPDX-License-Identifier: GPL-3.0-or-later
"""Find Blender and run a script in it, without opening a window.

    python blender.py --check                     what is installed on this machine
    python blender.py <script.py> [-- arguments]  run a script inside Blender

Looks at the BLENDER environment variable, then PATH, then the usual install folders.
"""
import glob
import importlib.util
import os
import pathlib
import platform
import shutil
import subprocess
import sys

HOME = pathlib.Path.home()
PLACES = {
    "Windows": [r"C:\Program Files\Blender Foundation\*\blender.exe", str(HOME / r"AppData\Local\Programs\Blender\**\blender.exe"), r"C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe"],
    "Darwin": ["/Applications/Blender*.app/Contents/MacOS/Blender", str(HOME / "Applications/Blender*.app/Contents/MacOS/Blender")],
    "Linux": ["/usr/bin/blender", "/snap/bin/blender", "/opt/blender*/blender", str(HOME / "blender*/blender"), str(HOME / ".local/share/Steam/steamapps/common/Blender/blender")],
}


def on_path():
    """Blender from PATH, but never from the current folder: Windows looks there first, and a project folder can hold anything."""
    here = pathlib.Path.cwd().resolve()
    for folder in os.environ.get("PATH", "").split(os.pathsep):
        folder = pathlib.Path(folder.strip('"'))
        if folder.is_absolute() and folder.resolve() != here:
            found = shutil.which(str(folder / "blender"))
            if found:
                return found
    return None


def find():
    env = os.environ.get("BLENDER")
    if env:
        if pathlib.Path(env).is_file():
            return env
        raise SystemExit(f"BLENDER points to a file that does not exist: {env}")
    found = on_path()
    if found:
        return found
    hits = sorted({h for p in PLACES.get(platform.system(), []) for h in glob.glob(p, recursive=True)})
    if hits:
        return hits[-1]
    raise SystemExit("Blender was not found. Install it from https://www.blender.org/download/ or set the BLENDER environment variable to its full path.")


def run(script, args=(), **kw):
    cmd = [find(), "-b", "--factory-startup", "--python-exit-code", "1",
           "--python-expr", "import sys; sys.dont_write_bytecode = True", "--python", str(script)]      # leave no files in the skill folder
    return subprocess.run(cmd + (["--", *args] if args else []), **kw)


def check():
    ok = sys.version_info >= (3, 10)
    print(f"python   {platform.python_version()}  {'ok' if ok else 'needs 3.10 or newer'}")
    for mod, pip in (("numpy", "numpy"), ("PIL", "pillow")):
        has = importlib.util.find_spec(mod) is not None
        ok &= has
        print(f"{pip:8s} {'ok' if has else 'MISSING - install it with: python -m pip install ' + pip}")
    exe = find()
    probe = pathlib.Path(__file__).with_name("render_setup.py")
    r = run(probe, ["--probe"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    line = next((x for x in r.stdout.splitlines() if x.startswith("PROBE")), None)
    print(f"blender  {exe}\n         {line[6:] if line else 'did not start: ' + (r.stderr or r.stdout)[-400:]}")
    ok &= line is not None
    print("READY" if ok else "NOT READY")
    return 0 if ok else 1


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0)
    if a[0] == "--check":
        sys.exit(check())
    rest = a[1:]
    sys.exit(run(a[0], rest[1:] if rest[:1] == ["--"] else rest).returncode)
