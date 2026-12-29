# SPDX-License-Identifier: GPL-3.0-or-later
"""Measure the reference images and check that they agree.   python refs.py [--limit 3]

Reads asset.json. Writes work/ref-<view>.png (the crops: every column and row in the project is counted on them),
work/masks.png (look at it), work/masks.npz and work/views.json (pixels to metres).
Ends with VIEWS AGREE, or with one CONFLICT line per disagreement and exit code 2.
"""
import argparse
import itertools
import json
import sys

import numpy as np
from PIL import Image

from project import ROOT, WORK, basis, config


def blur(a, s):
    """Wide soft blur, computed on a reduced image."""
    h, w = a.shape
    k = 8
    small = np.asarray(Image.fromarray(a.astype(np.float32)).resize((max(1, w // k), max(1, h // k)), Image.BOX))
    r = max(1, s // k)
    x = np.arange(-3 * r, 3 * r + 1)
    g = np.exp(-0.5 * (x / r) ** 2)
    g /= g.sum()
    for e in (0, 1):
        p = np.pad(small, [(3 * r, 3 * r) if e == d else (0, 0) for d in (0, 1)], "edge")
        small = np.apply_along_axis(np.convolve, e, p, g, "valid")
    return np.asarray(Image.fromarray(small.astype(np.float32)).resize((w, h), Image.BILINEAR), float)


def label(m):
    """Connected regions (4 neighbours), joined run by run."""
    h, w = m.shape
    d = np.diff(np.pad(m.astype(np.int8), ((0, 0), (1, 1))), axis=1)
    row, a = np.where(d == 1)
    b = np.where(d == -1)[1]
    parent = list(range(len(row)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    start = np.searchsorted(row, np.arange(h + 1)).tolist()
    A, B = a.tolist(), b.tolist()
    for r in range(1, h):
        i, j, ei, ej = start[r - 1], start[r], start[r], start[r + 1]
        while i < ei and j < ej:
            if A[i] < B[j] and A[j] < B[i]:
                parent[root(j)] = root(i)
            if B[i] < B[j]:
                i += 1
            else:
                j += 1
    _, ids = np.unique([root(i) for i in range(len(parent))], return_inverse=True)
    out = np.zeros((h, w), int)
    out[m] = np.repeat(ids + 1, b - a)
    return out


def keep_big(m, least):
    lab = label(m)
    n = np.bincount(lab.ravel())
    n[0] = 0
    return n[lab] >= least


def mask(im, v):
    """Asset pixels: the alpha channel if there is one, otherwise what differs from the local background."""
    rgba = np.asarray(im.convert("RGBA")).astype(float)
    if (rgba[..., 3] < 20).mean() > 0.05:
        return rgba[..., 3] > 127
    a = rgba[..., :3]
    edge = np.concatenate([a[:6].reshape(-1, 3), a[:, :6].reshape(-1, 3), a[:, -6:].reshape(-1, 3)])
    ref = np.median(edge, 0)
    w = (np.abs(a - ref).max(2) < 14).astype(float)
    den = blur(w, 25) + 1e-3
    bg = np.stack([(blur(a[..., k] * w, 25) + 1e-3 * ref[k]) / den for k in range(3)], -1)
    m = np.abs(a - bg).max(2) > v.get("threshold", 15)
    if v.get("shadow_from_row"):                 # floor shadow: darker but colourless
        low = np.zeros_like(m)
        low[int(v["shadow_from_row"]):] = True
        m &= ~(low & (a.max(2) - a.min(2) < 8) & (a.mean(2) > bg.mean(2) - 48))
    m = sum(np.roll(m, (i, j), (0, 1)).astype(int) for i in (-1, 0, 1) for j in (-1, 0, 1)) >= 5
    m[:2], m[-2:], m[:, :2], m[:, -2:] = False, False, False, False
    least = max(30, int(m.size * 1e-4))
    return ~keep_big(~keep_big(m, least), 8)


def axes(v):
    """World axes along image columns and rows."""
    if abs(v.get("pitch", 0)) == 90:
        a = "xy" if v.get("yaw", 0) % 180 == 0 else "yx"
        return a if v.get("roll", 0) % 180 == 0 else a[::-1]
    if v.get("pitch", 0) or v.get("yaw", 0) % 90 or v.get("roll", 0) % 180:
        return None                              # angled view: compared by eye, not measured
    return "xz" if v.get("yaw", 0) % 180 == 0 else "yz"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--limit", type=float, default=3.0, help="largest disagreement accepted, in percent (default 3)")
    lim = p.parse_args().limit
    cfg = config()
    WORK.mkdir(exist_ok=True)
    masks, table, ext, tiles = {}, {}, {}, []
    for n, v in cfg["views"].items():
        im = Image.open(ROOT / v["image"])
        box = v.get("box") or [0, 0, *im.size]
        im = im.crop(box)
        im.convert("RGB").save(WORK / f"ref-{n}.png")
        m = mask(im, v)
        if not m.any():
            raise SystemExit(f"{n}: nothing found. Check the box, or lower 'threshold' for this view in asset.json.")
        t = v.get("thin", 0)                     # ends thinner than this share do not count: barrels, antennas, loose cloth
        c, r = np.where(m.any(0))[0], np.where(m.any(1))[0]
        floor = r[-1] + 1
        if t:
            c, r = np.where(m.sum(0) > t * len(r))[0], np.where(m.sum(1) > t * len(c))[0]
        c0, c1, r0, r1 = c[0], c[-1] + 1, r[0], r[-1] + 1
        cut = [s for s, t in (("left", c0 <= 2), ("right", c1 >= m.shape[1] - 2), ("top", r0 <= 2), ("bottom", r1 >= m.shape[0] - 2)) if t]
        print(f"{n:8s} {c1 - c0:5d} x {r1 - r0:5d} px" + (f"   touches the {' and '.join(cut)} edge: is something cut off?" if cut else ""))
        masks[n] = m
        ax = None if v.get("detail") else axes(v)
        if ax:
            ext[n] = {ax[0]: c1 - c0, ax[1]: r1 - r0}
        table[n] = dict(v, box=list(map(int, box)), pitch=v.get("pitch", 0), roll=v.get("roll", 0), yaw=v.get("yaw", 0),
                        origin=v.get("origin") or [(c0 + c1) / 2, float(floor) if ax and ax[1] == "z" else (r0 + r1) / 2])
        show = np.asarray(im.convert("RGB")).copy()
        show[~m] = (0, 190, 0)
        tiles.append(Image.fromarray(show))
    if not ext:
        if any("m_per_px" not in v for v in table.values()):
            raise SystemExit("No straight view (front, side, back, top...) to measure. Ask for one, or set m_per_px and origin of the angled view by hand in asset.json.")
        (WORK / "views.json").write_text(json.dumps(table, indent=1))
        np.savez_compressed(WORK / "masks.npz", **masks)
        print("ONLY ANGLED VIEWS: nothing can be measured, compare by eye")
        return

    # one length per axis: start at the main view and pass the scale on through shared axes
    size = cfg.get("size") or {"axis": "z", "meters": 1.0}
    main_v = cfg.get("main_view")
    order = sorted(ext, key=lambda n: n != main_v)
    first = next((n for n in order if size["axis"] in ext[n]), None)
    if first is None:
        raise SystemExit(f"No view shows the {size['axis']} axis, so the real size cannot be applied.")
    metres = {size["axis"]: size["meters"]}
    todo = [first] + [n for n in order if n != first]
    while todo:
        n = next((n for n in todo if set(ext[n]) & set(metres)), None)
        if n is None:
            raise SystemExit(f"These views share no axis with the others: {todo}")
        todo.remove(n)
        a = next(a for a in "zxy" if a in ext[n] and a in metres)
        s = metres[a] / ext[n][a]
        table[n]["m_per_px"] = float(s)
        for b, px in ext[n].items():
            metres.setdefault(b, px * s)
    for n in table:
        table[n].setdefault("m_per_px", float(np.mean([table[k]["m_per_px"] for k in ext])))
    print("size     " + "   ".join(f"{k} = {metres[k]:.3f} m" for k in "xyz" if k in metres))

    # x = 0 and y = 0 are the middle of the outline, or the column marked with axis_col in any one view
    shift = np.zeros(3)
    for n, v in table.items():
        if v.get("axis_col") is not None:
            right = basis(v["yaw"], v["pitch"], v["roll"])[0]
            shift += (v["axis_col"] - v["origin"][0]) * v["m_per_px"] * right
    for n, v in table.items():
        if not cfg["views"][n].get("origin") and not v.get("detail"):
            right, up, _ = basis(v["yaw"], v["pitch"], v["roll"])
            v["origin"] = [v["origin"][0] + float(shift @ right) / v["m_per_px"], v["origin"][1] - float(shift @ up) / v["m_per_px"]]

    # a detail view gets its scale and place from two points that are also in another view
    for n, v in table.items():
        if v.get("detail"):
            o = table[v["detail"]["of"]]
            (a, a2), (b, b2) = (np.array(v["detail"][k], float) for k in ("here", "there"))
            v["m_per_px"] = float(o["m_per_px"] * np.linalg.norm(b2 - b) / np.linalg.norm(a2 - a))
            k = o["m_per_px"] / v["m_per_px"]
            v["origin"] = [float(a[0] - (b[0] - o["origin"][0]) * k), float(a[1] - (b[1] - o["origin"][1]) * k)]

    bad = []
    name = {"x": "width", "y": "depth", "z": "height"}
    for a in "xyz":
        got = {n: ext[n][a] * table[n]["m_per_px"] for n in ext if a in ext[n]}
        for p1, p2 in itertools.combinations(got, 2):
            d = (got[p2] / got[p1] - 1) * 100
            if abs(d) > lim:
                bad.append(f"CONFLICT {name[a]}: {p2} is {abs(d):.0f}% {'larger' if d > 0 else 'smaller'} than {p1}")
    (WORK / "views.json").write_text(json.dumps(table, indent=1))
    np.savez_compressed(WORK / "masks.npz", **masks)
    h = max(t.height for t in tiles)
    sheet = Image.new("RGB", (sum(t.width for t in tiles) + 8 * (len(tiles) - 1), h), (30, 30, 30))
    x = 0
    for t in tiles:
        sheet.paste(t, (x, 0))
        x += t.width + 8
    sheet.save(WORK / "masks.png")
    print("Look at work/masks.png: green must cover all the background and none of the asset. Zoom in on small gaps (chain links, between fingers).")
    if bad:
        print("\n".join(bad))
        print("First look at work/masks.png: a bad cut-out also causes this. If the cut-outs are right, the images disagree:")
        print("show the person and let them choose. Do not pick a side alone.")
        sys.exit(2)
    print("VIEWS AGREE" if len(ext) > 1 else "ONLY ONE STRAIGHT VIEW: nothing to compare it with")


if __name__ == "__main__":
    main()
