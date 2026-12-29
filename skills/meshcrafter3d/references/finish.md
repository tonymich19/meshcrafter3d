# Colour and finish

Decide it with the person before colouring everything: **drawn outline, or smooth?** Then finish one small area that has several materials (a shoulder, a wheel with a piece of body), show it beside the image, and wait for a yes.

`materials.py` in the project folder:

```python
from matkit import *

def get(name):
    if name == "armour": return metal("armour", rgb(142, 138, 130), wear=0.6)
    if name == "cape":   return cloth("cape", rgb(120, 22, 34))
    if name == "eyes":   return glow("eyes", rgb(255, 90, 40), power=6)
```

The name is the one given in `save()`. Take each colour from a mid-tone area of the main image, not from a highlight or a shadow.

| Style in the images | What to do |
|---|---|
| Realistic or painted fantasy | `metal`, `cloth`, `leather`, `skin`, `bone`, `glass`, `glow`. Worn edges on metal, dirt in creases |
| Smooth science fiction, vehicles | `painted` with little wear, panel lines as real shallow gaps, small lights with `glow` |
| Anime, cartoon | `toon` with two flat tones, and `ink` on `outline(mesh, width)` for the drawn line |
| Mixed | Material by material. Follow the image, not the category |

- **Patterns** (embroidery, runes, stripes) are traced from the image. Thin raised `trim` or `tube` on a `Guide` for gold thread; a per-point attribute (`mesh.a["stripe"] = ...`, read with `Nodes(...).attribute("stripe")`) for paint.
- **Wear** that looks good on metal turns into stains on light cloth. Keep it weak there.
- **Outline width:** about 0.1 to 0.2% of the height. Pictures from far need a thicker line. Leave it out where two surfaces touch.
- **Skin** needs the real size of the asset, because light goes a few millimetres under it.
- **Pictures for the person:** `shoot.py -- beauty --name front --yaw 25 --color --px 1600 --samples 96`. Show front, back and close-ups. Compare colours with `shoot.py -- views --color`, never with the beauty picture: its light changes them.
