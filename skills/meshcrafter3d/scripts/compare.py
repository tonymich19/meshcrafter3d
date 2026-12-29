# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare the outline of the model with the outline of the images.

    python compare.py [view ...]
    python compare.py front --zone 60 300 200 420 [--zoom 4]     one area up close: left top right bottom, on the crop

Run shoot.py views first. Writes work/contour.json, work/contour.png (green = image, red = model) and work/side-by-side.png.
"""
import argparse
import json
import sys

import numpy as np
from PIL import Image

from project import ROOT, WORK, views


def border(m):
    return np.argwhere(m & ~(m & np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1)))


def nearest(a, b):
    return np.concatenate([np.sqrt(((a[i:i + 400, None] - b[None]) ** 2).sum(-1).min(1)) for i in range(0, len(a), 400)])


def zone(n, box, k):
    ref, V = np.load(WORK / "masks.npz")[n], views()[n]
    h, w = ref.shape
    c0, r0, c1, r1 = box
    shot = Image.open(WORK / f"view-{n}.png").convert("RGBA")
    m = np.asarray(shot.resize((w, h), Image.BOX))[..., 3] > 127
    A, B = border(ref), border(m)
    inside = lambda P: P[(P[:, 0] >= r0) & (P[:, 0] < r1) & (P[:, 1] >= c0) & (P[:, 1] < c1)]
    a, b = inside(A), inside(B)
    if not len(a) or not len(b):
        raise SystemExit("no outline of both in this zone")
    d = np.r_[nearest(a, B), nearest(b, A)]
    print(f"{n} zone: mean {d.mean():.2f} px   95% within {np.percentile(d, 95):.1f} px   worst {d.max():.1f} px")
    img = Image.open(ROOT / V["image"]).convert("RGB").crop(V["box"]).crop(box)
    s, size = shot.width / w, (int((c1 - c0) * k), int((r1 - r0) * k))
    bg = Image.new("RGB", shot.size, (110, 110, 112))
    bg.paste(shot, (0, 0), shot)
    img = img.resize(size, Image.LANCZOS)
    lines = np.asarray(img).astype(float) * 0.6 + 40
    for P, col in ((a, (0, 255, 0)), (b, (255, 60, 60))):
        for y, x in P - (r0, c0):
            lines[int(y * k):int((y + 1) * k), int(x * k):int((x + 1) * k)] = col
    out = Image.new("RGB", (size[0] * 3 + 16, size[1]), (30, 30, 30))
    for i, t in enumerate((img, bg.crop([round(x * s) for x in box]).resize(size, Image.LANCZOS), Image.fromarray(lines.astype("uint8")))):
        out.paste(t, (i * (size[0] + 8), 0))
    out.save(WORK / f"zone-{n}.png")
    print(f"work/zone-{n}.png: image, model, both outlines")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("views", nargs="*")
    p.add_argument("--zone", nargs=4, type=int)
    p.add_argument("--zoom", type=float, default=4)
    a = p.parse_args()
    if a.zone:
        return zone((a.views or list(views()))[0], a.zone, a.zoom)
    ref, V, out, tops, lines = np.load(WORK / "masks.npz"), views(), {}, [], []
    for n in a.views or V:
        f = WORK / f"view-{n}.png"
        if not f.exists():
            print(f"{n}: no photo of the model, run shoot.py views")
            continue
        r = ref[n]
        h, w = r.shape
        shot = Image.open(f).convert("RGBA")
        m = np.asarray(shot.resize((w, h), Image.BOX))[..., 3] > 127
        if not m.any():
            print(f"{n}: the model is outside the picture")
            continue
        A, B = border(r), border(m)
        d1, d2 = nearest(A, B), nearest(B, A)
        tall = max(np.ptp(A[:, 0]), np.ptp(A[:, 1])) + 1
        d = np.r_[d1, d2]
        pct = d / tall * 100
        iou = (r & m).sum() / (r | m).sum()
        out[n] = dict(mean_pct=pct.mean(), p95_pct=np.percentile(pct, 95), worst_pct=pct.max(), iou=iou)
        print(f"{n:8s} mean {pct.mean():5.2f}% ({d.mean():.1f} px)   95% within {np.percentile(pct, 95):5.2f}%   worst {pct.max():5.2f}%   overlap {iou * 100:5.1f}%")
        worst = []
        for (y, x), q, who in sorted([(p, q, "missing") for p, q in zip(A, d1)] + [(p, q, "extra") for p, q in zip(B, d2)], key=lambda t: -t[1]):
            if q < max(2, tall * 0.003) or len(worst) == 6:
                break
            if all((y - a) ** 2 + (x - b) ** 2 > (tall * 0.05) ** 2 for a, b, *_ in worst):
                worst.append((y, x, q, who))
        if worst:
            print("         fix first (col,row): " + "  ".join(f"({x},{y}) {who} {q:.0f}px" for y, x, q, who in worst))
        img = Image.open(ROOT / V[n]["image"]).convert("RGB").crop(V[n]["box"])
        k = 2 if w < 900 else 1
        o = np.asarray(img.resize((w * k, h * k))).astype(float) * 0.6 + 40
        for pts, c in ((A, (0, 255, 0)), (B, (255, 60, 60))):
            for i in range(k):
                for j in range(k):
                    o[pts[:, 0] * k + i, pts[:, 1] * k + j] = c
        lines.append(Image.fromarray(o.astype("uint8")))
        bg = Image.new("RGB", shot.size, tuple(int(c) for c in np.median(np.asarray(img)[:4].reshape(-1, 3), 0)))
        bg.paste(shot, (0, 0), shot)
        pair = Image.new("RGB", (shot.width, shot.height * 2))
        pair.paste(img.resize(shot.size, Image.LANCZOS), (0, 0))
        pair.paste(bg, (0, shot.height))
        tops.append(pair)
    if not out:
        sys.exit(1)
    for tiles, name in ((lines, "contour"), (tops, "side-by-side")):
        sheet = Image.new("RGB", (sum(t.width for t in tiles), max(t.height for t in tiles)), (30, 30, 30))
        x = 0
        for t in tiles:
            sheet.paste(t, (x, 0))
            x += t.width
        sheet.save(WORK / f"{name}.png")
    print("mean of all views: %.2f%%" % np.mean([v["mean_pct"] for v in out.values()]))
    (WORK / "contour.json").write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
