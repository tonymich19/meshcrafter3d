# SPDX-License-Identifier: GPL-3.0-or-later
"""Every shape builder makes a closed, right-way-out solid, and the drawn style survives the way to a GLB.

    python tests/test_shapes.py            (needs Blender, numpy and Pillow; under a minute)
"""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
S = ROOT / "skills/meshcrafter3d/scripts"
sys.path.insert(0, str(S))

MATERIALS = '''
from matkit import *
C = rgb(120, 60, 40)
ALL = dict(metal=metal, cloth=cloth, leather=leather, skin=skin, painted=painted, bone=bone, glass=glass, glow=glow, toon=toon)
def get(name):
    if name == "ink": return ink()
    return ALL[name](name, C) if name in ALL else None
'''


def run(*a, cwd):
    p = subprocess.run([sys.executable, *map(str, a)], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode:
        raise SystemExit(f"FAILED {a}\n{p.stdout[-3000:]}\n{p.stderr[-3000:]}")
    return p.stdout + p.stderr


def main():
    d = pathlib.Path(tempfile.mkdtemp(prefix="meshcrafter3d-"))
    try:
        os.chdir(d)
        import numpy as np
        import meshkit as k
        t = np.linspace(0, 2 * np.pi, 40, endpoint=False)
        z = np.linspace(0, 1, 60)
        body = k.rings(np.c_[0 * z, 0 * z, z], .3 - .1 * z, .2, .2)
        g = k.Guide(body)
        star = np.c_[np.cos(t), np.sin(t)] * np.where(np.arange(40) % 2, .1, .05)[:, None]
        arc = np.c_[.3 * np.cos(t[:20]), 0 * t[:20], .3 * np.sin(t[:20])]
        crease = lambda zz, u: k.folds(zz, u, [([(.2, .4), (.6, .5)], .01, .03)])
        hand = lambda p: k.blend(k.capsule(p, (0, 0, 0), (0, 0, .2), .05, .03), k.ellipsoid(p, (0, 0, 0), (.09, .06, .05)), .02)
        solids = {
            "loft": k.loft(body), "box": k.box((0, 0, 0), (.2, .3, .4), .02, 30), "plain_box": k.box((0, 0, 0), (.2, .3, .4)), "sphere": k.sphere((0, 0, 0), .1),
            "tube": k.tube(arc, .02), "horn": k.tube(arc, np.linspace(.04, .001, 20)), "ring": k.tube(np.c_[.2 * np.cos(t), .2 * np.sin(t), 0 * t], .02, closed=True),
            "trim": k.trim(arc, (0, 1, 0)), "thorn": k.spike((0, 0, 0), (0, .1, .3), .04), "spear": k.spike((0, 0, 0), (.3, 0, 0), .08, .02, shoulder=.3), "star": k.extrude(star, .02, bevel=.003), "flat_star": k.extrude(star, .02),
            "belt": g.plate(.45, .55, np.linspace(0, 1, 90, endpoint=False), .004, .005), "apron": g.plate(.1, .5, np.linspace(.4, .6, 50), .004, .003, relief=crease),
            "hand": k.from_field(hand, (-.13, -.13, -.13), (.13, .13, .3), .008), "carved": k.from_field(lambda p: k.cut(k.ellipsoid(p, (0, 0, 0), (.1, .1, .1)), k.capsule(p, (0, -.2, 0), (0, .2, 0), .03), .01), (-.13,) * 3, (.13,) * 3, .006),
        }
        for n, m in solids.items():
            op, bad = k.open_edges(m.f)
            assert not op and bad <= (12 if n == "carved" else 0) and m.volume() > 0, (n, op, bad, m.volume())
        assert abs(solids["plain_box"].volume() - .024) < 1e-6 and abs(solids["box"].volume() - .024) < .001
        assert abs(solids["sphere"].volume() / (4 / 3 * np.pi * .001) - 1) < .03
        assert solids["horn"].mirror().volume() > 0
        c = k.curve([(0, 0, 0), (1, 0, 0), (1, 1, 0)], 41, corners=(1,))
        assert np.abs(c - (1, 0, 0)).sum(1).min() < 1e-6, "a corner must stay sharp"
        link, where = k.chain(np.c_[np.linspace(0, .4, 30), 0 * z[:30], -.1 * np.sin(np.linspace(0, np.pi, 30))], .04)
        assert not k.open_edges(link.f)[0] and np.allclose(np.linalg.det(where[:, :3, :3]), 1) and len(where) > 8
        print(f"ok  {len(solids) + 1} shape builders give closed solids")

        kinds = ["metal", "cloth", "leather", "skin", "painted", "bone", "glass", "glow", "toon"]
        parts = {f"ball_{m}": (m, k.sphere((.09 * i, 0, .1), .05)) for i, m in enumerate(kinds)}
        parts["chain"] = ("metal", link, where)
        k.save("balls", parts)
        (d / "asset.json").write_text(json.dumps(dict(name="balls", views={})))
        (d / "materials.py").write_text(MATERIALS)
        b = S / "blender.py"
        run(b, S / "shoot.py", "--", "close", "low", "-30", "-20", "-0.05", "0", "0.1", "0.3", "--color", "--px", "200", "--samples", "4", cwd=d)
        run(b, S / "shoot.py", "--", "close", "all", "20", "15", "0.36", "0", "0.08", "1.0", "--color", "--px", "900", "--samples", "24", cwd=d)
        assert (d / "work/close-low.png").exists()
        print("ok  all materials render, and a detail photo accepts negative numbers")

        ball = k.sphere((0, 0, .1), .1, 48)
        shutil.rmtree(d / "work/parts")
        k.save("drawn", {"ball": ("toon", ball), "line": ("ink", k.outline(ball, .004))})
        run(b, S / "shoot.py", "--", "close", "ink", "0", "5", "0", "0", "0.1", "0.3", "--color", "--px", "300", "--samples", "8", cwd=d)
        out = run(b, S / "export.py", "--", "--triangles", "800", "--texture", "256", cwd=d)
        glb = (d / "output/balls.glb").read_bytes()
        j = json.loads(glb[20:20 + int.from_bytes(glb[12:16], "little")])
        assert "KHR_materials_unlit" in j.get("extensionsUsed", []), (j.get("extensionsUsed"), out[-800:])
        assert "CLEAN" in run(b, S / "check.py", cwd=d), "a drawn line is not a defect"
        from PIL import Image
        im = np.asarray(Image.open(d / "work/close-ink.png").convert("RGB")).astype(int).reshape(-1, 3)
        dark, lit = (im.max(1) < 40).mean(), (abs(im - (120, 60, 40)).max(1) < 12).mean()
        assert .005 < dark < .2 and lit > .1, (dark, lit)
        print("ok  the drawn style keeps its colour, its line and an unlit GLB")
        print("ALL PASSED")
    finally:
        os.chdir(ROOT)
        if "--keep" in sys.argv:
            print(d)
        else:
            shutil.rmtree(d, ignore_errors=True)


main()
