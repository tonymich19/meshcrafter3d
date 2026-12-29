# Reading and checking the images

## What each image is for

Give every image one job, and tell the person which job it got.

- **Main image**: the one they like most. It rules the look, the style and the finish.
- **Straight views** (front, side, back or top): they rule the form. Same scale, no perspective.
- **Part details** (face, hand, weapon, engine): they rule that part. The main image rules how large it is on the whole.
- **Technical sheets with line work**: form only. Their lines never go into the model, unless the person wants a drawn style.

What helps most, in this order: main image, front, side, back (characters) or top (vehicles, buildings), details of the important parts, real size and use. More images are not better: each extra sheet can bring a new contradiction.

## Check before building

1. Crop each view and note its width and height in pixels, for the same parts (whole body, head, belt height, tower, wheel).
2. Bring the views to one scale through what they share. Front, side and back share the height. Top and side share the length. Front and top share the width.
3. Compare: front width with top or back width, front height with side height, top length with side length. More than 3% is a conflict. `refs.py` does this for the outline; do the inner parts yourself.
   Compare the solid body. Leave out antennas, barrels, loose cloth and hair. Measured by hand, a difference under 5% may be your own error: measure again, enlarged, before calling it a conflict. Still over 3%: it is one.
4. Count and locate the parts in every view: which side, how many, which height. Image generators often swap sides, and add or drop repeated parts. A part is something you would notice from across the room: tower, engine, horn, sleeve. Smaller things are ornaments.
   Anything smaller that differs: follow the main image, list it in one line, go on.
5. Check that a straight view is straight. If the front view shows the top of the object, or both sides at once, it is tilted: use it for details, not for measures.
6. An angled image is evidence too, by eye: say which version it resembles. The grey form, photographed from that angle, settles it. If the straight views say "tall and narrow" and the main image says "flat and wide", that is a conflict.
7. Written numbers count: a scale bar and a label that give two different sizes are a conflict.

## Showing a conflict

Put it in plain words, with the numbers, the choices and what each one costs:

> The side view makes the wagon 2.1 m tall. The front view, at the same scale, makes it 2.5 m.
> **A (I recommend):** 2.1 m, because your main picture also shows a low wagon. The front view will not match exactly.
> **B:** 2.5 m. It will look taller than in your main picture.
> **C:** make a new sheet that agrees. The prompt is below.
> Answer A, B or C and I start.

Recommend what most of the images support, and say which ones.

Several conflicts go in one message, one line each, all with a recommended answer, so that "all recommended" is a possible reply.

## Difficult files

- **Background with noise, patches or a grid:** ask for the original. Otherwise cut the asset out yourself, save it as a PNG with a transparent background in `refs/`, and use that. `refs.py` reads the transparency.
- **Views that overlap in a sheet:** the same, one transparent PNG per view.
- **Face or key part under about 300 pixels tall:** too small to copy well. Ask for a detail sheet.

## With only one image

Say what cannot be seen (back, depth, underside). Give the prompt for the missing views, and offer to go on without them. If they choose to go on: build what is visible, design the rest in the same style, and show the invented parts from their own angles in grey before detailing them.

A single angled image gives no reliable measurement of depth. Do not report outline numbers for it as if it did.

## Rights

If the character or design looks like it belongs to someone else, or the person plans to sell or publish, mention once that they need the right to use the images. The model belongs to the person; the rights over the design in the image are between them and its owner.
