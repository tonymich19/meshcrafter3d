# SPDX-License-Identifier: GPL-3.0-or-later
"""Look for defects that a nice picture hides.   python blender.py check.py

1. The inside of a surface showing (holes, faces the wrong way round), seen from 14 directions. Red in work/check.png.
2. Parts that float without touching anything.   3. Parts under the ground.   Ends with CLEAN, or a list and exit code 2.
"""
import collections
import pathlib
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import assemble  # noqa: E402
import project  # noqa: E402
import render_setup as R  # noqa: E402

PX = 600


def signal():
    """Grey from outside, red from inside."""
    m = bpy.data.materials.new("signal")
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    o, e, g, x, f, c = (t.nodes.new(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeEmission", "ShaderNodeNewGeometry", "ShaderNodeMix", "ShaderNodeLayerWeight", "ShaderNodeMix"))
    x.data_type = c.data_type = "RGBA"
    c.inputs[6].default_value, c.inputs[7].default_value, x.inputs[7].default_value = (.4, .4, .4, 1), (.05, .05, .05, 1), (1, 0, 0, 1)
    for a, b in ((f.outputs["Facing"], c.inputs[0]), (g.outputs["Backfacing"], x.inputs[0]), (c.outputs[2], x.inputs[6]), (x.outputs[2], e.inputs[0]), (e.outputs[0], o.inputs[0])):
        t.links.new(a, b)
    return m


def world_mesh(o):
    v = np.empty(len(o.data.vertices) * 3)
    o.data.vertices.foreach_get("co", v)
    M = np.array(o.matrix_world)
    return v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]


def loose(size):
    """Groups of objects that touch nothing else."""
    obs = [o for o in bpy.data.objects if o.type == "MESH"]
    if len(obs) > 3000:
        print("too many objects for the floating test, skipped")
        return []
    P = [world_mesh(o) for o in obs]
    trees = [BVHTree.FromPolygons(p.tolist(), [list(q.vertices) for q in o.data.polygons]) for p, o in zip(P, obs)]
    lo, hi = np.array([p.min(0) for p in P]), np.array([p.max(0) for p in P])
    tol, up = size * 0.003, list(range(len(obs)))

    def root(i):
        while up[i] != i:
            i = up[i]
        return i
    for i in range(len(obs)):
        for j in np.flatnonzero((lo[i] < hi + tol).all(1) & (lo < hi[i] + tol).all(1)):
            if j <= i or root(i) == root(j):
                continue
            touch = bool(trees[i].overlap(trees[j]))
            for a, b in ((i, j), (j, i)):
                if touch:
                    break
                near = P[a][((P[a] > lo[b] - tol) & (P[a] < hi[b] + tol)).all(1)]
                touch = any(trees[b].find_nearest(q.tolist(), tol)[0] is not None for q in near[::max(1, len(near) // 400)])
            if touch:
                up[root(j)] = root(i)
    groups = collections.defaultdict(list)
    for i in range(len(obs)):
        groups[root(i)].append(i)
    big = max(groups.values(), key=lambda g: sum(np.prod(hi[i] - lo[i] + 1e-9) for i in g))
    return [sorted({obs[i]["part"] for i in g}) for g in groups.values() if g is not big]


def main():
    assemble.build()
    for o in [o for o in bpy.data.objects if "outline" in o.data.attributes]:      # drawn lines are inside out on purpose
        bpy.data.objects.remove(o)
    lo, hi = R.bounds()
    size, mid, bad = max(hi - lo), (lo + hi) / 2, []
    for g in loose(size):
        bad.append(f"floating, touches nothing: {', '.join(g[:6])}")
    if project.config().get("stands_on_ground", True) and lo.z < -size * 0.004:
        bad.append(f"goes {-lo.z:.3f} m under the ground")
    sig = signal()
    for m in {o.data for o in bpy.data.objects if o.type == "MESH"}:
        m.materials.clear()
        m.materials.append(sig)
    s = R.cycles(4, "Raw", transparent=False, denoise=False)
    s.cycles.max_bounces = 0
    R.world(s, (0.3, 0.3, 0.3), 1)
    tiles, who = [], collections.Counter()
    tmp = project.WORK / "check-tmp.png"
    for yaw, pitch in [(g, 4) for g in range(0, 360, 45)] + [(0, 55), (120, 55), (240, 55), (30, -35), (150, -35), (270, -35)]:
        R.clear(s)
        cam = R.camera(s, mid, yaw, pitch, size * 1.45, (PX, PX))
        R.snap(s, tmp)
        im = bpy.data.images.load(str(tmp))
        A = np.empty(PX * PX * 4, np.float32)
        im.pixels.foreach_get(A)
        bpy.data.images.remove(im)
        A = A.reshape(PX, PX, 4)
        red = (A[..., 0] > 0.6) & (A[..., 1] < 0.35)
        if red.sum() > 12:
            bpy.context.view_layer.update()
            M, W, dg = cam.matrix_world, cam.data.ortho_scale, bpy.context.evaluated_depsgraph_get()
            q = np.argwhere(red)
            for y, x in q[::max(1, len(q) // 50)]:
                hit = s.ray_cast(dg, M @ Vector((((x + .5) / PX - .5) * W, ((y + .5) / PX - .5) * W, 0)), -(M.to_3x3() @ Vector((0, 0, 1))))
                if hit[0]:
                    who[hit[4]["part"]] += 1
            print(f"yaw {yaw:3d} pitch {pitch:3d}: {red.sum()} red pixels")
        tiles.append(A[::-1])
    tmp.unlink()
    if who:
        bad.append("inside showing: " + ", ".join(k for k, _ in who.most_common()))
    L = np.concatenate([np.concatenate(tiles[i:i + 7], 1) for i in (0, 7)], 0)[::2, ::2]
    im = bpy.data.images.new("check", L.shape[1], L.shape[0])
    im.pixels.foreach_set(L[::-1].ravel().astype(np.float32))
    im.filepath_raw, im.file_format = str(project.WORK / "check.png"), "PNG"
    im.save()
    print("\n".join(f"DEFECT {b}" for b in bad) or "CLEAN")
    if bad:
        sys.exit(2)


main()
