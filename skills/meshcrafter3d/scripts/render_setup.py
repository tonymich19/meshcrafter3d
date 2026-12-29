# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared render setup: graphics card, camera, lights. Used by shoot.py, check.py and export.py inside Blender."""
import math
import pathlib
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))


def use_gpu():
    """Turn on the best graphics card available. Returns its kind, or CPU."""
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
        except (TypeError, RuntimeError):
            continue
        cards = [d for d in prefs.devices if d.type == kind]
        if cards:
            for d in prefs.devices:
                d.use = d.type == kind
            return kind
    prefs.compute_device_type = "NONE"
    return "CPU"


def cycles(samples=24, transform="Standard", transparent=True, denoise=True):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU" if use_gpu() == "CPU" else "GPU"
    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = True
    s.cycles.use_denoising = denoise
    if denoise:
        s.cycles.denoiser = "OPENIMAGEDENOISE"
    s.render.film_transparent = transparent
    s.view_settings.view_transform = transform
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA"
    return s


def world(s, color=(0.5, 0.5, 0.52), strength=0.4):
    w = bpy.data.worlds.new("studio")
    s.world = w
    w.use_nodes = True
    b = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    b.inputs["Color"].default_value = (*color, 1)
    b.inputs["Strength"].default_value = strength


def basis(yaw, pitch=0.0, roll=0.0):
    """Image right, image up and direction towards the camera, as three vectors."""
    g, h, r = map(math.radians, (yaw, pitch, roll))
    d = Vector((math.sin(g) * math.cos(h), -math.cos(g) * math.cos(h), math.sin(h)))
    right = Vector((math.cos(g), math.sin(g), 0))
    up = d.cross(right)
    return right * math.cos(r) + up * -math.sin(r), up * math.cos(r) + right * math.sin(r), d


def camera(s, target, yaw, pitch, width, res, roll=0.0, ortho=True, lens=70):
    """width = metres seen across the image at the target."""
    right, up, d = basis(yaw, pitch, roll)
    cam = bpy.data.cameras.new("cam")
    o = bpy.data.objects.new("cam", cam)
    s.collection.objects.link(o)
    ratio = max(1.0, res[1] / res[0])
    dist = 20 * width * ratio if ortho else width * ratio * lens / 36
    m = Matrix((right, up, d)).transposed().to_4x4()
    m.translation = Vector(target) + d * dist
    o.matrix_world = m
    cam.clip_start, cam.clip_end = dist * 0.02, dist * 4 + width * 40
    if ortho:
        cam.type, cam.ortho_scale = "ORTHO", width * ratio
    else:
        cam.lens, cam.sensor_width = lens, 36
    s.camera = o
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = *res, 100
    return o


def light(s, target, yaw, pitch, dist, size, power, color=(1, 1, 1)):
    """Square area light. Power is for a one-metre asset; it grows with the distance squared."""
    d = basis(yaw, pitch)[2]
    data = bpy.data.lights.new("light", "AREA")
    data.shape, data.size, data.energy, data.color = "SQUARE", size, power * dist * dist, color
    o = bpy.data.objects.new("light", data)
    o.location = Vector(target) + d * dist
    o.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    s.collection.objects.link(o)


def three_lights(s, target, yaw, size, k=1.0):
    light(s, target, yaw - 25, 35, 2.2 * size, 0.9 * size, 13 * k)
    light(s, target, yaw + 50, 12, 2.2 * size, 1.4 * size, 2.5 * k)
    light(s, target, yaw + 165, 30, 2.2 * size, 1.0 * size, 5 * k)


def clear(s):
    for o in [o for o in s.objects if o.type in ("LIGHT", "CAMERA")]:
        bpy.data.objects.remove(o)


def snap(s, path):
    s.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def bounds():
    """Lowest and highest corner of everything in the scene."""
    p = [o.matrix_world @ Vector(c) for o in bpy.data.objects if o.type == "MESH" for c in o.bound_box]
    return Vector([min(x[i] for x in p) for i in range(3)]), Vector([max(x[i] for x in p) for i in range(3)])


def arguments():
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


if __name__ == "__main__" and "--probe" in arguments():
    print("PROBE", "Blender", bpy.app.version_string, "| rendering on", use_gpu())
