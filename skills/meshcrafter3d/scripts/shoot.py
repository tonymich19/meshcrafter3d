# SPDX-License-Identifier: GPL-3.0-or-later
"""Take pictures of the model without saving a .blend.   python blender.py shoot.py -- <mode> [options]

views                               same framing as every reference image  ->  work/view-<name>.png
close NAME YAW PITCH X Y Z WIDTH    detail, X Y Z and WIDTH in metres      ->  work/close-NAME.png
beauty --name N --yaw 25 --pitch 5  whole asset in a dark studio           ->  output/N.png
Options: --color  --only file,file (names in work/parts)  --scale 2  --samples 32  --px 800  --light (light studio)  --opaque
"""
import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import assemble  # noqa: E402
import project  # noqa: E402
import render_setup as R  # noqa: E402


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mode", choices=("views", "close", "beauty"))
    p.add_argument("place", nargs="*", help="for close: NAME YAW PITCH X Y Z WIDTH")
    for f in ("--color", "--opaque", "--light"):
        p.add_argument(f, action="store_true")
    p.add_argument("--only")
    p.add_argument("--name", default="hero")
    for f, v in (("--scale", 1.0), ("--yaw", 25.0), ("--pitch", 5.0)):
        p.add_argument(f, type=float, default=v)
    p.add_argument("--samples", type=int, default=24)
    p.add_argument("--px", type=int, default=800)
    a = p.parse_args(R.arguments())
    assemble.build(a.color, a.only.split(",") if a.only else None)
    lo, hi = R.bounds()
    size = max(hi - lo)
    if a.mode == "views":
        s = R.cycles(a.samples, transparent=not a.opaque)
        R.world(s)
        project.WORK.mkdir(exist_ok=True)
        for n, v in project.views().items():
            R.clear(s)
            w, h = v["box"][2] - v["box"][0], v["box"][3] - v["box"][1]
            t = project.View(n).at(w / 2, h / 2)
            R.three_lights(s, t, v["yaw"], size, 0.5)
            R.camera(s, t, v["yaw"], v["pitch"], w * v["m_per_px"], (round(w * a.scale), round(h * a.scale)), v["roll"])
            R.snap(s, project.WORK / f"view-{n}.png")
    elif a.mode == "close":
        if len(a.place) != 7:
            raise SystemExit("close needs: NAME YAW PITCH X Y Z WIDTH")
        n, (yaw, pitch, x, y, z, w) = a.place[0], map(float, a.place[1:])
        s = R.cycles(a.samples, transparent=False)
        R.world(s)
        R.three_lights(s, (x, y, z), yaw, max(w, size * 0.25), 0.5)
        R.camera(s, (x, y, z), yaw, pitch, w, (a.px, a.px))
        R.snap(s, project.WORK / f"close-{n}.png")
    else:
        s = R.cycles(a.samples, "AgX", transparent=False)
        R.world(s, (0.80, 0.80, 0.82) if a.light else (0.05, 0.05, 0.055), 0.6 if a.light else 1.0)
        mid = (lo + hi) / 2
        R.three_lights(s, mid, a.yaw, size, 1.1)
        R.camera(s, mid, a.yaw, a.pitch, size * 1.25, (a.px, a.px), ortho=False)
        project.OUTPUT.mkdir(exist_ok=True)
        R.snap(s, project.OUTPUT / f"{a.name}.png")


main()
