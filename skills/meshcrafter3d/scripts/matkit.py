# SPDX-License-Identifier: GPL-3.0-or-later
"""Materials for Blender built from code. The project's materials.py picks and tunes them:

    from matkit import *
    def get(name):
        if name == "armour": return metal("armour", rgb(142, 138, 130), wear=0.6)
        if name == "cape":   return cloth("cape", rgb(120, 22, 34))

Take colours from the main image (a mid-tone area, not a highlight). Sizes are in metres.
"""
import bpy


def rgb(r, g, b):
    """0-255 colour as read from a picture, converted for Blender."""
    return tuple((x / 255) / 12.92 if x / 255 <= 0.04045 else ((x / 255 + 0.055) / 1.055) ** 2.4 for x in (r, g, b)) + (1.0,)


def shade(c, k):
    return tuple(min(1.0, x * k) for x in c[:3]) + (1.0,)


class Nodes:
    """Short way to write a node tree. Every method returns a socket that can go into the next one."""

    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.p = self.t.nodes["Principled BSDF"]
        self.here = self.node("ShaderNodeTexCoord").outputs["Object"]

    def put(self, socket, value):
        if hasattr(value, "links"):
            self.t.links.new(value, socket)
        else:
            socket.default_value = value

    def node(self, kind, **v):
        x = self.t.nodes.new(kind)
        for k, a in v.items():
            if hasattr(x, k):
                setattr(x, k, a)
            else:
                self.put(x.inputs[k], a)
        return x

    def attribute(self, name):
        """Number saved per point by meshkit (Mesh.a)."""
        return self.node("ShaderNodeAttribute", attribute_name=name).outputs["Fac"]

    def noise(self, size, detail=4.0, rough=0.55, stretch=(1, 1, 1)):
        """Spots about `size` metres wide, 0 to 1."""
        v = self.node("ShaderNodeMapping", Vector=self.here, Scale=stretch).outputs["Vector"]
        return self.node("ShaderNodeTexNoise", Vector=v, Scale=1 / size, Detail=detail, Roughness=rough).outputs["Fac"]

    def cells(self, size):
        return self.node("ShaderNodeTexVoronoi", Vector=self.here, Scale=1 / size).outputs["Distance"]

    def math(self, op, a, b=0.0):
        x = self.node("ShaderNodeMath", operation=op)
        self.put(x.inputs[0], a)
        self.put(x.inputs[1], b)
        return x.outputs[0]

    def ramp(self, x, a, b, low=0.0, high=1.0):
        """a gives low, b gives high, smooth between."""
        n = self.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        for i, v in enumerate((x, a, b, low, high)):
            self.put(n.inputs[i], v)
        return n.outputs[0]

    def mix(self, k, a, b, mode="MIX"):
        n = self.node("ShaderNodeMix", data_type="RGBA", blend_type=mode)
        for i, v in ((0, k), (6, a), (7, b)):
            self.put(n.inputs[i], v)
        return n.outputs[2]

    def edges(self):
        """1 on sharp outer edges, 0 on flat areas. Needs a reasonably dense mesh."""
        return self.ramp(self.node("ShaderNodeNewGeometry").outputs["Pointiness"], 0.51, 0.58)

    def creases(self):
        return self.ramp(self.node("ShaderNodeNewGeometry").outputs["Pointiness"], 0.49, 0.42)

    def bump(self, height, metres, normal=None):
        n = self.node("ShaderNodeBump", Strength=1.0, Distance=metres, Height=height)
        if normal is not None:
            self.put(n.inputs["Normal"], normal)
        return n.outputs["Normal"]

    def done(self, color, rough=0.5, metal=0.0, normal=None, **more):
        for k, v in {"Base Color": color, "Roughness": rough, "Metallic": metal, "Normal": normal, **more}.items():
            if v is not None:
                self.put(self.p.inputs[k], v)
        return self.m


def metal(name, color, rough=0.35, wear=0.5, grain=0.004):
    """Worn metal: bright edges, dark creases, uneven polish. wear 0 to 1."""
    n = Nodes(name)
    dirt = n.ramp(n.noise(grain * 20), 0.42, 0.72)
    c = n.mix(n.math("MULTIPLY", dirt, 0.55 * wear), color, shade(color, 0.35))
    c = n.mix(n.math("MULTIPLY", n.creases(), 0.8 * wear), c, shade(color, 0.12))
    c = n.mix(n.math("MULTIPLY", n.edges(), wear), c, shade(color, 1.9))
    return n.done(c, n.ramp(n.noise(grain * 8), 0.3, 0.7, rough * 0.75, rough * 1.35), 1.0, n.bump(n.noise(grain), 0.00025 * wear))


def cloth(name, color, weave=0.0012, faded=0.35):
    """Matte fabric. Creases stay soft: strong darkening turns into stains on light cloth."""
    n = Nodes(name)
    c = n.mix(n.math("MULTIPLY", n.ramp(n.noise(0.12), 0.35, 0.7), faded), color, shade(color, 0.6))
    c = n.mix(n.math("MULTIPLY", n.creases(), 0.3), c, shade(color, 0.45))
    return n.done(c, 0.85, 0.0, n.bump(n.cells(weave), weave * 0.25), **{"Sheen Weight": 0.25, "Sheen Roughness": 0.5})


def leather(name, color, grain=0.0035):
    n = Nodes(name)
    c = n.mix(n.math("MULTIPLY", n.edges(), 0.6), n.mix(n.ramp(n.noise(0.06), 0.35, 0.7), color, shade(color, 0.55)), shade(color, 1.8))
    return n.done(c, n.ramp(n.noise(0.03), 0.3, 0.7, 0.42, 0.68), 0.0, n.bump(n.cells(grain), grain * 0.12))


def skin(name, color, depth=0.004, pores=0.0011):
    """Real scale matters: light travels `depth` metres under the surface."""
    n = Nodes(name)
    red = tuple(min(1, x * k) for x, k in zip(color[:3], (1.05, 0.72, 0.68))) + (1,)
    c = n.mix(n.math("MULTIPLY", n.ramp(n.noise(0.035), 0.4, 0.7), 0.5), color, red)
    n.p.subsurface_method = "RANDOM_WALK"
    n.p.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
    return n.done(c, n.ramp(n.noise(0.012), 0.3, 0.7, 0.42, 0.58), 0.0, n.bump(n.cells(pores), pores * 0.10), **{"Subsurface Weight": 0.8, "Subsurface Scale": depth})


def painted(name, color, wear=0.3, size=1.0):
    """Painted hull, plastic or wood. size = length of the asset in metres: it sets how large the dirt is."""
    n = Nodes(name)
    c = n.mix(n.math("MULTIPLY", n.ramp(n.noise(size * 0.08, stretch=(1, 1, 0.25)), 0.4, 0.75), 0.6 * wear), color, shade(color, 0.45))
    c = n.mix(n.math("MULTIPLY", n.creases(), wear), c, shade(color, 0.2))
    c = n.mix(n.math("MULTIPLY", n.edges(), 0.7 * wear), c, shade(color, 1.5))
    return n.done(c, n.ramp(n.noise(size * 0.03), 0.3, 0.7, 0.45, 0.65))


def bone(name, color, stripe=0.02):
    """Horn, claw, tooth, bone."""
    n = Nodes(name)
    c = n.mix(n.ramp(n.noise(stripe, stretch=(1, 1, 3)), 0.35, 0.65), shade(color, 0.6), color)
    return n.done(n.mix(n.math("MULTIPLY", n.creases(), 0.7), c, shade(color, 0.25)), 0.5, 0.0, n.bump(n.noise(stripe * 0.3), stripe * 0.02))


def glass(name, color, rough=0.05):
    return Nodes(name).done(color, rough, 0.0, None, **{"Transmission Weight": 1.0, "IOR": 1.45})


def glow(name, color, power=5.0):
    return Nodes(name).done(shade(color, 0.3), 0.5, 0.0, None, **{"Emission Color": color, "Emission Strength": power})


def toon(name, color, shadow=None, light=(-0.45, -0.75, 0.5), split=0.1):
    """Flat anime colour in two tones. The light direction is fixed in the material, so scene lights do not change it."""
    n = Nodes(name)
    d = n.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    n.put(d.inputs[0], n.node("ShaderNodeNewGeometry").outputs["Normal"])
    k = sum(x * x for x in light) ** 0.5
    d.inputs[1].default_value = [x / k for x in light]
    e = n.node("ShaderNodeEmission", Color=n.mix(n.ramp(d.outputs["Value"], split - 0.02, split + 0.02), shadow or shade(color, 0.55), color))
    n.t.links.new(e.outputs[0], next(x for x in n.t.nodes if x.type == "OUTPUT_MATERIAL").inputs["Surface"])
    n.m["unlit"] = True
    return n.m


def ink(name="ink", color=(0.02, 0.015, 0.02, 1)):
    """Drawn outline. Give it to a copy of the part made with outline() in the part file."""
    n = Nodes(name)
    g, a, b, x = n.node("ShaderNodeNewGeometry"), n.node("ShaderNodeEmission", Color=color), n.node("ShaderNodeBsdfTransparent"), n.node("ShaderNodeMixShader")
    n.t.links.new(g.outputs["Backfacing"], x.inputs[0])
    n.t.links.new(a.outputs[0], x.inputs[1])
    n.t.links.new(b.outputs[0], x.inputs[2])
    n.t.links.new(x.outputs[0], next(q for q in n.t.nodes if q.type == "OUTPUT_MATERIAL").inputs["Surface"])
    n.m["unlit"] = True
    n.m["outline"] = True
    return n.m
