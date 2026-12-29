# Lighter version, textures and bones

Make it only after the detailed model is approved. It is a copy: the approved files stay as they are.

```
python SKILL/scripts/blender.py SKILL/scripts/export.py -- --triangles 50000 --texture 2048
```

This reduces each part, opens the UVs, bakes colour, roughness, metal, relief and glow, and writes `output/<name>.glb`, without bones. Ask for the limit of their game. If they do not know: about 10,000 triangles for a prop, 30,000 to 60,000 for a main character, 100,000 or more for something seen very close.

Then look at it again **outside** Blender too, in any glTF viewer: layer order and outlines fail there first.

What goes wrong, and the way out:

- **Thin chains and braids break when reduced.** Replace them with a smooth six-sided tube and let the texture carry the detail.
- **Thick borders** stay as mesh. Painted on the part below they look broken.
- **Skin under clothes** pokes through after the reduction. Push the hidden skin in by 5 mm, or delete it.
- **See-through cloth** is drawn in the wrong order by many engines. If it is almost opaque, make it opaque.
- **Drawn style:** `export.py` writes an unlit material, so the look is the same everywhere, and the shadow does not move when the model turns. Outline parts are left out; most engines draw their own.
- **Feathers, fur, beard hair** need flat strips with a transparent texture. The script does not make them.

## Bones

Not automated here. If the person needs movement, say so at the start: arms out and fingers apart make it much easier. Rules:

- Compute the weights in the arms-out pose, where nothing touches, and pose afterwards.
- Layers at the same place get the same weight. Take the weight from the height and angle, not from the distance to the bone, or the lower layer comes through.
- A long skirt follows the thighs by itself. Few games animate cloth for you.
- Hard things (brooch, bead, buckle) take one weight for the whole piece.
- A wrist bends comfortably about 20 degrees sideways. Measure the angle when a hand holds a weapon.
- Common names (Hips, Spine, LeftUpperArm...) help with ready animations.
- Test by moving each joint alone and taking pictures. Then say plainly how far each can go.
