# Building the form

## Project folder

```
refs/            the person's images
asset.json       which image is which view
parts/*.py       your code, one file per group of parts
materials.py     colours and materials, later
work/            measurements, crops, test pictures (can be deleted)
output/          what the person gets
```

`asset.json`:

```json
{
  "name": "lantern",
  "main_view": "front",
  "size": {"axis": "z", "meters": 0.45},
  "views": {
    "front": {"image": "refs/sheet.png", "box": [40, 60, 700, 1180], "yaw": 0},
    "side":  {"image": "refs/sheet.png", "box": [760, 60, 1200, 1180], "yaw": 90},
    "top":   {"image": "refs/top.png", "yaw": 0, "pitch": 90}
  }
}
```

- `box` = left, top, right, bottom in the image. One view per box, with some background all around it.
- `yaw`: 0 front, 90 when the asset's front points to the **left** of the picture (you see its left side), 180 back, 270 when it points to the right. `pitch`: 90 from above, -90 from below. `roll` turns the picture clockwise in degrees.
  In a sheet, check which side you are seeing with a part that exists on one side only: if a lantern on the asset's right hangs **in front of** the shaft in the side view, you see its right side, so `yaw` is 270.
- `size.axis`: `z` height, `x` width, `y` depth from front to back. It must appear in the main view.
- `axis_col` in one view: the column (counted in the crop) of the middle of the body. Needed when something sticks out on one side, like a staff. Without it, zero is the middle of the outline.
- `thin` (for example 0.05): ends where the asset fills less than this share of the view are not counted as width or height. For guns, antennas and loose cloth. `size` is then the size of the solid body.
- `threshold` (default 15): lower it when pale parts are lost, raise it when background gets in. `shadow_from_row`: ignore a grey floor shadow from this row down.
- `detail`: for a close-up at another scale (a head sheet, an enlarged part). Give two points that you can find in both pictures: `"head": {"image": "refs/head.png", "yaw": 0, "detail": {"of": "front", "here": [[210, 95], [215, 480]], "there": [[301, 40], [302, 118]]}}`. It is then placed on the model like any other view, and left out of the agreement test.
- `stands_on_ground`: false for things that hang or fly.

Space: metres, Z up, front towards -Y, the asset's own left side is +X.

`refs.py` saves `work/ref-<view>.png`. **Read columns and rows on those crops**: they are the coordinates that `View` uses.

## A part file

```python
import sys; sys.path.insert(0, r"SKILL/scripts")
import numpy as np
from meshkit import *
from project import View

F, S = View("front"), View("side")

# body: half widths read on the front crop, depths on the side crop, row by row
rows  = [1010, 900, 640, 300, 120]                 # bottom to top
left  = [ 180, 214, 236, 250, 300]                 # outline columns on the front crop
right = [ 480, 446, 424, 410, 360]
face  = [ 120, 140, 160, 170, 190]                 # side crop: the front of the body is on the left
back  = [ 330, 320, 300, 290, 260]
z  = F.at(0, rows)[:, 2]
hw = (F.at(right, rows) - F.at(left, rows))[:, 0] / 2
y0, y1 = S.at(face, rows)[:, 1], S.at(back, rows)[:, 1]
zz = np.linspace(z[0], z[-1], 120)
w, a, b = (interp(zz, list(zip(z, v))) for v in (hw, y0, y1))
centre = np.c_[0 * zz, (a + b) / 2, zz]
body = loft(rings(centre, w, (b - a) / 2, (b - a) / 2))

# handle: a curve traced on the front crop, 9 mm thick
handle = tube(curve(F.at([250, 230, 330, 430, 410], [130, 60, 20, 60, 130]), 80), 0.009)

save("lantern", {"body": ("metal", body), "handle": ("metal", handle)})
```

In the side crop above the front of the body is on the left (`yaw` 90). With `yaw` 270 it is on the right, so swap `face` and `back`.

Measure many rows, more where the outline bends. `left, right = outline("front", rows, col=310)` from `project` reads them from the cut-out for you: skip the rows where something else covers the part, and smooth the steps of one pixel. `both((col, row), (col, row))` from `project` joins a point seen in the front and side crops.

## What to use for what

| Shape | Tool |
|---|---|
| Body, robe, vase, tower, barrel: anything with a cross section | `rings` + `loft`; `square=4` for boxy sections |
| Horns, branches, hoses, hair locks, claws | `curve` + `tube` with a radius per point |
| Thorns, spear heads, nails, crystal points | `spike` |
| Straps, blades, borders | `sweep` with a flat profile, `trim` for raised metal edges |
| Hulls, panels, wings, plates, emblems | `extrude` with a traced outline and a bevel; `box` |
| Clothes, belts, armour lying on a body | `Guide(rings(...))`, then `plate` a few millimetres above it; `folds` for cloth relief |
| Hands, faces, creatures, muscles, melted joints | `from_field` with `capsule`, `ellipsoid`, `blend`, `cut` |
| Chains, rivets, windows, scales | one mesh + `place` matrices, or `chain`, as the third item in `save` |
| The other side | `mirror()`, then add by hand what is on one side only |

`python -c "import sys; sys.path.insert(0, r'SKILL/scripts'); import meshkit; help(meshkit)"` prints everything. Write your own helpers in the project when these do not fit; do not change the skill's files.

## What makes a model look right

- **Order:** big masses, then the parts that rest on them, then ornaments. Each layer asks the one below where its surface is, so nothing crosses.
- **Trace, do not scatter.** Hair locks, folds, cracks and torn edges are read from the image one by one. Random ones look random.
- **Vary what repeats:** folds of different depth, uneven tears. Equal copies look like a machine made them. Machines excepted.
- **Real thickness everywhere.** Cloth, plates and blades have two sides and a rounded edge.
- **Cloth hangs.** A skirt goes from the belt to its measured hem. It must not show the legs through it. Folds start under the belt and get wider.
- **Chains hang by their weight** between two fixed points, and touch what is behind them.
- **Hands:** each finger its own length and direction, slightly bent, thumb turned about 45 degrees to the palm.
- **Faces:** measure eyes, nose, mouth and chin on the head sheet, front and side, and compare on a head-only view. The upper lid covers the top of the iris; a full iris looks frightened. Work on the profile and the front separately.
- **Vehicles:** keep wedges as wedges. Take the slope from the front view, not a box with the same width. Give scale with a few small things (windows, hatches, rails), not with tiles all over.
- A drawn front, side and three-quarter view of a face never agree exactly. Front and side rule; the three-quarter view is judged by eye.

## When the numbers are stuck

On a tall, thin object the percentages look good too early: 0.3% of the height can be a fifth of the shaft. Read the pixels, and go through the asset zone by zone: `compare.py front --zone LEFT TOP RIGHT BOTTOM` prints the error there and saves the image, the model and both outlines side by side, enlarged. If the cut-out filled a small gap (a chain link, the space between two cloths), the model is right and the "extra" is false.

`compare.py` prints the worst places as (column,row) with "missing" or "extra". Open `work/contour.png` there: green is the image, red the model. Fix the biggest one, run again. A whole side shifted means `axis_col` or a view angle is wrong. The same error in all views means the size or the box is wrong.
