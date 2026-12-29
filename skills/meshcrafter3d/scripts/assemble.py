# SPDX-License-Identifier: GPL-3.0-or-later
"""Join the parts in work/parts into one model.   python blender.py assemble.py -- [--color]   ->  output/<name>.blend

Without --color every part is grey. With it, materials come from materials.py in the project folder.
"""
import argparse
import pathlib
import sys

import bpy
import numpy as np
from mathutils import Matrix

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import project  # noqa: E402
from render_setup import arguments  # noqa: E402


def grey(name):
    m = bpy.data.materials.get(name)
    if not m:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        v = (0.42, 0.16, 0.65, 0.27, 0.08, 0.52)[(len(bpy.data.materials) - 1) % 6]      # each material its own grey, so parts can be told apart
        b.inputs["Base Color"].default_value = (v, v, v, 1)
        b.inputs["Roughness"].default_value = 0.55
    return m


def colour(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    import materials
    m = materials.get(name)
    if m is None:
        raise SystemExit(f"materials.py has no material called '{name}'")
    m.name = name
    return m


def mesh(name, d):
    v, f = d[f"{name}|v"], d[f"{name}|f"]
    m = bpy.data.meshes.new(name)
    n = np.where(f[:, 3] >= 0, 4, 3)
    m.vertices.add(len(v))
    m.vertices.foreach_set("co", v.ravel())
    m.loops.add(int(n.sum()))
    m.loops.foreach_set("vertex_index", f.ravel()[f.ravel() >= 0].astype(np.int32))
    m.polygons.add(len(f))
    m.polygons.foreach_set("loop_start", np.r_[0, np.cumsum(n)[:-1]].astype(np.int32))
    m.update(calc_edges=True)
    m.validate()
    m.shade_smooth()
    m.set_sharp_from_angle(angle=np.radians(40))
    for k in d.files:
        if k.startswith(f"{name}|a|"):
            x = d[k]
            a = m.attributes.new(k.split("|")[2], "FLOAT" if x.ndim == 1 else "FLOAT_VECTOR", "POINT")
            a.data.foreach_set("value" if x.ndim == 1 else "vector", x.ravel())
    return m


def build(color=False, only=None):
    """Build the scene in memory. only = list of part files."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if color:
        if not (project.ROOT / "materials.py").exists():
            print("no materials.py in the project folder: using plain grey")
            color = False
        else:
            sys.path.insert(0, str(project.ROOT))
    files = [f for f in sorted(project.PARTS.glob("*.npz")) if not only or f.stem in only]
    if not files:
        raise SystemExit("no parts found in work/parts: run the part files first")
    total = 0
    for f in files:
        d = np.load(f)
        col = bpy.data.collections.new(f.stem)
        bpy.context.scene.collection.children.link(col)
        for name in dict.fromkeys(k.split("|")[0] for k in d.files):
            m = mesh(name, d)
            m.materials.append((colour if color else grey)(str(d[f"{name}|m"])))
            copies = d[f"{name}|i"] if f"{name}|i" in d.files else [None]
            for k, x in enumerate(copies):
                o = bpy.data.objects.new(name if len(copies) == 1 else f"{name}.{k:03d}", m)
                o["part"] = name
                if x is not None:
                    o.matrix_world = Matrix(x.tolist())
                col.objects.link(o)
            total += len(m.polygons) * len(copies)
    bpy.context.view_layer.update()
    print(f"FACES {total} in {len(bpy.data.objects)} objects")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--color", action="store_true")
    build(p.parse_args(arguments()).color)
    project.OUTPUT.mkdir(exist_ok=True)
    out = project.OUTPUT / f"{project.config()['name']}.blend"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print("saved", out)
