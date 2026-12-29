# SPDX-License-Identifier: GPL-3.0-or-later
"""The project folder and the link between image pixels and metres.

World: metres, Z up. The front of the asset looks towards -Y, and the asset's own left side is +X.
Views: yaw 0 = front, 90 = the asset's left side (its front points to the left of the image), 180 = back, 270 = its right side. pitch 90 = from above, -90 = from below. roll turns the picture clockwise.
"""
import json
import math
import pathlib

import numpy as np

ROOT = pathlib.Path.cwd()
WORK, PARTS, OUTPUT = ROOT / "work", ROOT / "work/parts", ROOT / "output"


def config():
    f = ROOT / "asset.json"
    if not f.exists():
        raise SystemExit(f"asset.json not found in {ROOT}. Run the scripts from the project folder.")
    return json.loads(f.read_text(encoding="utf-8"))


def views():
    f = WORK / "views.json"
    if not f.exists():
        raise SystemExit("work/views.json not found. Run refs.py first: it measures the images.")
    return json.loads(f.read_text(encoding="utf-8"))


def basis(yaw, pitch=0.0, roll=0.0):
    g, h, r = map(math.radians, (yaw, pitch, roll))
    d = np.array([math.sin(g) * math.cos(h), -math.cos(g) * math.cos(h), math.sin(h)])
    right = np.array([math.cos(g), math.sin(g), 0.0])
    up = np.cross(d, right)
    return right * math.cos(r) - up * math.sin(r), up * math.cos(r) + right * math.sin(r), d


class View:
    """view = View("front"); view.at(col, row, depth) gives the point in metres. depth = metres towards the camera."""

    def __init__(self, name):
        v = views()[name]
        self.m, self.o = v["m_per_px"], v["origin"]
        self.right, self.up, self.dir = basis(v["yaw"], v.get("pitch", 0), v.get("roll", 0))

    def at(self, col, row, depth=0.0):
        c, r, d = np.broadcast_arrays(*(np.asarray(x, float)[..., None] for x in (col, row, depth)))
        return (c - self.o[0]) * self.m * self.right + (self.o[1] - r) * self.m * self.up + d * self.dir

    def pixel(self, p):
        """Metres to (col, row)."""
        p = np.asarray(p, float)
        return np.stack([p @ self.right / self.m + self.o[0], self.o[1] - p @ self.up / self.m], -1)


def outline(name, rows, col=None):
    """Left and right column of the cut-out at each row of a view, read by the machine instead of by eye.
    col = a column inside the part you want when several parts share the row. Empty rows give nan."""
    m = np.load(WORK / "masks.npz")[name]
    left, right = [], []
    for r in np.atleast_1d(rows):
        on = np.flatnonzero(np.diff(np.r_[0, m[int(round(r))].astype(np.int8), 0]))
        a, b = on[::2], on[1::2]
        if col is not None:
            k = (a <= col) & (b > col)
            a, b = a[k], b[k]
        left.append(a[0] if len(a) else np.nan)
        right.append(b[-1] if len(b) else np.nan)
    return np.array(left, float), np.array(right, float)


def both(front, side):
    """One point seen in the front and side images: front=(col, row), side=(col, row). Height comes from the front."""
    f, s = View("front").at(*front), View("side").at(*side)
    return np.stack([f[..., 0], s[..., 1], f[..., 2]], -1)
