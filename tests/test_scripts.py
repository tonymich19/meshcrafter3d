# SPDX-License-Identifier: GPL-3.0-or-later
"""End-to-end test of the bundled scripts on a goblet whose true shape is known.

    python tests/test_scripts.py            (needs Blender, numpy and Pillow; about a minute)

A goblet is built from code and photographed. Those photos become the "customer images".
The scripts must then: measure them, find that they agree, score a perfect rebuild as perfect,
score a wrong rebuild as wrong, notice a contradictory sheet, spot a hole and a floating part, and export a GLB.
"""
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
S = ROOT / "skills/meshcrafter3d/scripts"
sys.path.insert(0, str(S))

PART = '''
import sys; sys.path.insert(0, r"{s}")
import numpy as np, meshkit as k
W = {w}
z = np.linspace(0, 0.30, 90)
r = k.interp(z, [(0, .060), (.012, .058), (.03, .014), (.12, .012), (.15, .03), (.20, .062), (.30, .070)]) * W
c = np.stack([0*z, 0*z, z], 1)
body = k.loft(k.rings(c, r, r * .7, r * .7, n=64), caps=True)
if {hole}: body.f = body.f[(body.v[body.f[:, 0], 2] < .2) | (body.v[body.f[:, 0], 0] < .02)]
knob = k.sphere((0.085 * W + {gap}, 0, .24), .02)
k.save("goblet", {{"body": ("metal", body), "knob": ("gem", knob)}})
'''


def run(*a, cwd, ok=True):
    p = subprocess.run([sys.executable, *map(str, a)], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if ok and p.returncode:
        raise SystemExit(f"FAILED {a}\n{p.stdout[-3000:]}\n{p.stderr[-3000:]}")
    return p.stdout + p.stderr


def build(d, w=1.0, hole=False, gap=0.0):
    (d / "parts").mkdir(exist_ok=True)
    (d / "parts/goblet.py").write_text(PART.format(s=S, w=w, hole=hole, gap=gap))
    run("parts/goblet.py", cwd=d)


def model(d, b):
    build(d)
    out = run(b, S / "check.py", cwd=d)
    assert "CLEAN" in out, out
    build(d, hole=True, gap=0.05)
    out = run(b, S / "check.py", cwd=d, ok=False)
    assert "inside showing" in out and "floating" in out and "CLEAN" not in out, out
    print("ok  spots a hole and a floating part")

    build(d)
    run(b, S / "assemble.py", "--", "--color", cwd=d)
    assert (d / "output/goblet.blend").exists()
    run(b, S / "shoot.py", "--", "beauty", "--name", "hero", "--px", "300", "--samples", "8", cwd=d)
    assert (d / "output/hero.png").exists()
    out = run(b, S / "export.py", "--", "--triangles", "3000", "--texture", "512", cwd=d)
    glb = (d / "output/goblet.glb").read_bytes()
    j = json.loads(glb[20:20 + int.from_bytes(glb[12:16], "little")])
    tri = sum(j["accessors"][p["indices"]]["count"] // 3 for x in j["meshes"] for p in x["primitives"])
    assert 500 < tri <= 3300 and j.get("images"), (tri, out)
    print(f"ok  exports a textured GLB ({tri} triangles)")


def main(part):
    d = pathlib.Path(tempfile.mkdtemp(prefix="meshcrafter3d-"))
    b = S / "blender.py"
    try:
        views = {"front": dict(box=[0, 0, 420, 640], yaw=0), "side": dict(box=[0, 0, 420, 640], yaw=90), "back": dict(box=[0, 0, 420, 640], yaw=180), "top": dict(box=[0, 0, 420, 420], yaw=0, pitch=90)}
        for n, v in views.items():
            v["image"] = f"refs/{n}.png"
        views["front"]["axis_col"] = 210          # the knob sticks out on one side: say where the middle of the goblet is
        cfg = dict(name="goblet", main_view="front", size=dict(axis="z", meters=0.30), views=views)
        (d / "refs").mkdir()
        # the true photos, taken with a hand-made view table
        (d / "work").mkdir()
        m = 0.30 / 560
        table = {n: dict(v, pitch=v.get("pitch", 0), roll=0, m_per_px=m, origin=[210, 210] if n == "top" else [210, 600]) for n, v in views.items()}
        (d / "asset.json").write_text(json.dumps(cfg))
        (d / "work/views.json").write_text(json.dumps(table))
        build(d)
        run(b, S / "shoot.py", "--", "views", cwd=d)
        from PIL import Image
        for n in views:
            shot = Image.open(d / f"work/view-{n}.png")
            page = Image.new("RGB", shot.size, "white")
            page.paste(shot, (0, 0), shot)
            page.save(d / f"refs/{n}.png")

        if part == "model":
            return model(d, b)

        out = run(S / "refs.py", cwd=d)
        assert "VIEWS AGREE" in out, out
        t = json.loads((d / "work/views.json").read_text())
        assert abs(t["front"]["m_per_px"] / m - 1) < 0.01, t["front"]
        print("ok  measures the photos and finds that they agree")

        run(b, S / "shoot.py", "--", "views", cwd=d)
        run(S / "compare.py", cwd=d)
        r = json.loads((d / "work/contour.json").read_text())
        assert all(x["mean_pct"] < 0.35 and x["iou"] > 0.98 for x in r.values()), r
        out = run(S / "compare.py", "front", "--zone", 60, 30, 360, 330, cwd=d)
        assert "zone: mean 0." in out and (d / "work/zone-front.png").exists(), out
        close = Image.open(d / "refs/front.png").crop((60, 30, 360, 330)).resize((900, 900))
        close.save(d / "refs/close.png")
        zoom = json.loads(json.dumps(cfg))
        zoom["views"]["close"] = dict(image="refs/close.png", yaw=0, detail={"of": "front", "here": [[0, 0], [900, 900]], "there": [[60, 30], [360, 330]]})
        (d / "asset.json").write_text(json.dumps(zoom))
        assert "VIEWS AGREE" in run(S / "refs.py", cwd=d)
        run(b, S / "shoot.py", "--", "views", cwd=d)
        run(S / "compare.py", "close", cwd=d)
        r2 = json.loads((d / "work/contour.json").read_text())["close"]
        assert r2["iou"] > 0.98, r2
        (d / "asset.json").write_text(json.dumps(cfg))
        run(S / "refs.py", cwd=d)
        print("ok  scores the true shape as a match, also in a zone and in a close-up at another scale")

        build(d, w=1.25)
        run(b, S / "shoot.py", "--", "views", cwd=d)
        run(S / "compare.py", cwd=d)
        r = json.loads((d / "work/contour.json").read_text())
        assert r["front"]["mean_pct"] > 1.0, r
        print("ok  scores a 25% wider shape as wrong")

        im = Image.open(d / "refs/top.png")
        im.resize((420, 520)).save(d / "refs/tall.png")
        bad = json.loads(json.dumps(cfg))
        bad["views"]["top"].update(image="refs/tall.png", box=[0, 0, 420, 520])
        (d / "asset.json").write_text(json.dumps(bad))
        out = run(S / "refs.py", cwd=d, ok=False)
        assert "CONFLICT" in out and "VIEWS AGREE" not in out, out
        (d / "asset.json").write_text(json.dumps(cfg))
        run(S / "refs.py", cwd=d)
        print("ok  notices a sheet that contradicts the others")

        from PIL import ImageDraw
        im = Image.open(d / "refs/front.png")
        ImageDraw.Draw(im).rectangle((10, 200, 100, 206), fill=(40, 40, 40))      # a thin barrel on one view only
        im.save(d / "refs/barrel.png")
        gun = json.loads(json.dumps(cfg))
        gun["views"]["front"]["image"] = "refs/barrel.png"
        (d / "asset.json").write_text(json.dumps(gun))
        assert "CONFLICT" in run(S / "refs.py", cwd=d, ok=False)
        gun["views"]["front"]["thin"] = 0.03
        (d / "asset.json").write_text(json.dumps(gun))
        out = run(S / "refs.py", cwd=d, ok=False)
        assert "VIEWS AGREE" in out, out
        (d / "asset.json").write_text(json.dumps(cfg))
        run(S / "refs.py", cwd=d)
        print("ok  can leave thin parts out of the measure")
    finally:
        if "--keep" in sys.argv:
            print(d)
        else:
            shutil.rmtree(d, ignore_errors=True)


if sys.argv[1:2] in (["measure"], ["model"]):
    main(sys.argv[1])
else:
    both = [subprocess.Popen([sys.executable, __file__, x, *sys.argv[1:]]) for x in ("measure", "model")]
    if any([p.wait() for p in both]):
        raise SystemExit("FAILED")
    print("ALL PASSED")
