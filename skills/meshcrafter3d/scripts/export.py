# SPDX-License-Identifier: GPL-3.0-or-later
"""Light version with textures, for games.   python blender.py export.py -- --triangles 50000 --texture 2048   ->  output/<name>.glb

Reduces every part, opens the UVs, bakes colour, roughness, metal, relief and glow from the detailed model and writes one GLB.
The detailed model and the part files are not changed. Static: no bones. Options: --name x  --samples 8
"""
import argparse
import pathlib
import sys

import bpy
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import assemble  # noqa: E402
import project  # noqa: E402
import render_setup as R  # noqa: E402


def only(*obs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[-1]


def tris(o):
    o.data.calc_loop_triangles()
    return len(o.data.loop_triangles)


def merge_copies():
    """One detailed object per part name."""
    groups = {}
    for o in bpy.data.objects:
        groups.setdefault(o["part"], []).append(o)
    out = []
    for name, g in groups.items():
        for o in g:
            o.data = o.data.copy() if o.data.users > 1 else o.data
        only(*g)
        if len(g) > 1:
            bpy.ops.object.join()
        o = bpy.context.view_layer.objects.active
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        o.name = name
        o["part"] = name
        out.append(o)
    return out


def reduce(high, budget):
    """Share the triangles by area and by detail, so small parts keep their shape."""
    area = np.array([sum(p.area for p in o.data.polygons) for o in high])
    count = np.array([tris(o) for o in high], float)
    share = np.sqrt(area / area.sum() * count / count.sum())
    goal = np.minimum(share / share.sum() * budget, count)
    for _ in range(8):                           # give what small parts do not use to the others
        spare, open_ = budget - goal.sum(), goal < count
        if spare < 1 or not open_.any():
            break
        goal[open_] = np.minimum(goal[open_] + spare * share[open_] / share[open_].sum(), count[open_])
    low = []
    for o, g, n in zip(high, goal, count):
        c = o.copy()
        c.data = o.data.copy()
        c.name = o.name + "_low"
        bpy.context.scene.collection.objects.link(c)
        if g < n:
            m = c.modifiers.new("reduce", "DECIMATE")
            m.ratio, m.use_collapse_triangulate = max(g, 12) / n, True
            only(c)
            bpy.ops.object.modifier_apply(modifier=m.name)
        low.append(c)
    return low


def principled(m):
    return next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)


def emit(mats, channel):
    """Make every material shine with one of its own channels. Returns how to undo it."""
    undo = []
    for m in mats:
        t, p = m.node_tree, principled(m)
        out = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL")
        old = out.inputs["Surface"].links[0].from_socket
        if m.get("unlit") and channel == "color":
            continue
        e = t.nodes.new("ShaderNodeEmission")
        k = 1.0
        if m.get("unlit") or p is None:
            e.inputs[0].default_value = {"rough": (1, 1, 1, 1)}.get(channel, (0, 0, 0, 1))
        else:
            s = p.inputs[{"color": "Base Color", "rough": "Roughness", "metal": "Metallic", "glow": "Emission Color"}[channel]]
            if channel == "glow":
                k = 1.0 if p.inputs["Emission Strength"].default_value > 0 else 0.0
            if s.links:
                t.links.new(s.links[0].from_socket, e.inputs[0])
            else:
                v = s.default_value
                e.inputs[0].default_value = tuple(v) if hasattr(v, "__len__") else (v, v, v, 1)
        e.inputs[1].default_value = k
        t.links.new(e.outputs[0], out.inputs["Surface"])
        undo.append((t, e, old, out))
    return undo


def bake(high, low, size, reach, samples):
    s = R.cycles(samples, "Raw", denoise=False)
    s.render.bake.use_selected_to_active = True
    s.render.bake.margin = max(4, size // 128)
    s.render.bake.use_clear = False
    mats = {m for o in high for m in o.data.materials}
    target = bpy.data.materials.new("asset")
    target.use_nodes = True
    node = target.node_tree.nodes.new("ShaderNodeTexImage")
    target.node_tree.nodes.active = node
    for o in low:
        o.data.materials.clear()
        o.data.materials.append(target)
    images = {}
    for ch in ("color", "rough", "metal", "glow", "normal"):
        if ch == "glow" and not any(principled(m) and not m.get("unlit") and principled(m).inputs["Emission Strength"].default_value > 0 for m in mats):
            continue
        im = bpy.data.images.new(ch, size, size, alpha=False)
        im.colorspace_settings.name = "sRGB" if ch in ("color", "glow") else "Non-Color"
        im.generated_color = (0.5, 0.5, 1, 1) if ch == "normal" else (0, 0, 0, 1)
        node.image = images[ch] = im
        undo = [] if ch == "normal" else emit(mats, ch)
        for h, l in zip(high, low):              # part by part: a neighbour must not print its colour here
            for o in high + low:
                o.hide_render = o not in (h, l)
            only(h, l)
            thick = min(reach, max(l.dimensions) * 0.05)
            bpy.ops.object.bake(type="NORMAL" if ch == "normal" else "EMIT", cage_extrusion=thick, max_ray_distance=thick * 2.5)
        for t, e, old, out in undo:
            t.links.new(old, out.inputs["Surface"])
            t.nodes.remove(e)
        im.pack()
        print("baked", ch, flush=True)
    return target, images


def finish(m, images, unlit):
    t = m.node_tree
    t.nodes.clear()
    out = t.nodes.new("ShaderNodeOutputMaterial")

    def tex(im):
        n = t.nodes.new("ShaderNodeTexImage")
        n.image = im
        return n.outputs["Color"]
    if unlit:                                    # drawn style: the light is already in the colour
        b = t.nodes.new("ShaderNodeBackground")
        t.links.new(tex(images["color"]), b.inputs[0])
        t.links.new(b.outputs[0], out.inputs[0])
        return
    p = t.nodes.new("ShaderNodeBsdfPrincipled")
    t.links.new(p.outputs[0], out.inputs[0])
    t.links.new(tex(images["color"]), p.inputs["Base Color"])
    size = images["rough"].size[0]               # glTF wants roughness in green and metal in blue of one image
    a = np.zeros((size * size, 4), np.float32)
    for k, ch in ((1, "rough"), (2, "metal")):
        x = np.empty(size * size * 4, np.float32)
        images[ch].pixels.foreach_get(x)
        a[:, k] = x.reshape(-1, 4)[:, 0]
    a[:, 3] = 1
    orm = bpy.data.images.new("rough_metal", size, size, alpha=False)
    orm.colorspace_settings.name = "Non-Color"
    orm.pixels.foreach_set(a.ravel())
    orm.pack()
    sep = t.nodes.new("ShaderNodeSeparateColor")
    t.links.new(tex(orm), sep.inputs[0])
    t.links.new(sep.outputs[1], p.inputs["Roughness"])
    t.links.new(sep.outputs[2], p.inputs["Metallic"])
    n = t.nodes.new("ShaderNodeNormalMap")
    t.links.new(tex(images["normal"]), n.inputs["Color"])
    t.links.new(n.outputs[0], p.inputs["Normal"])
    if "glow" in images:
        t.links.new(tex(images["glow"]), p.inputs["Emission Color"])
        p.inputs["Emission Strength"].default_value = 1.0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--triangles", type=int, default=50000)
    p.add_argument("--texture", type=int, default=2048)
    p.add_argument("--samples", type=int, default=8)
    p.add_argument("--name", default=project.config()["name"])
    a = p.parse_args(R.arguments())
    assemble.build(color=True)
    lo, hi = R.bounds()
    # the drawn outline is geometry with one flat colour: it is reduced but not baked
    ink = [o for o in bpy.data.objects if o.data.materials[0].get("outline")]
    for o in ink:
        bpy.data.objects.remove(o)
    if ink:
        print("NOTE outline parts are left out of the GLB: most engines draw the outline themselves")
    high = merge_copies()
    unlit = all(m.get("unlit") for o in high for m in o.data.materials)
    low = reduce(high, a.triangles)
    only(*low)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.002, area_weight=0.3)
    bpy.ops.uv.pack_islands(margin=0.002)
    bpy.ops.object.mode_set(mode="OBJECT")
    mat, images = bake(high, low, a.texture, max(hi - lo) * 0.01, a.samples)
    finish(mat, images, unlit)
    for o in high:
        bpy.data.objects.remove(o)
    for o in low:
        o.name = o["part"]
    only(*low)
    project.OUTPUT.mkdir(exist_ok=True)
    out = project.OUTPUT / f"{a.name}.glb"
    bpy.ops.export_scene.gltf(filepath=str(out), export_format="GLB", use_selection=True, export_apply=True, export_image_format="AUTO")
    print(f"GLB {out}  {sum(map(tris, low))} triangles in {len(low)} parts, {a.texture} px textures, {out.stat().st_size / 1e6:.1f} MB")


main()
