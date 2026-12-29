# Ready prompts for missing images

Every request for an image has four parts:

1. What is missing and why it matters, in one simple sentence.
2. Which images to attach in the generator, and which one rules.
3. **The prompt, finished.** You fill in every `<...>` below from what you see. The person must not have to complete anything.
4. What you will check when it comes back. For a sheet: "one picture with three views is the right result", because people ask.

How to write it:

- Keep the design, style and proportions of the main image. Ask for nothing better or different.
- One subject per sheet: the whole, or the head, or the weapon.
- State side and number of everything that appears on one side only or repeats. Sides get swapped.
- Describe what must appear. Naming a design element you do not want can make it appear.
- When the sheet is meant to settle a conflict, ask for views that agree, but leave the doubtful value itself out of the prompt, and do not attach the images that disagree. If the main picture is part of such a sheet, crop it out and give the person the crop.
- Prompts in English, explanation in the person's language.

Generators often return views that disagree, even when the prompt asks for agreement. Run the checks again on every new sheet. If one thing is wrong, send a correction prompt about that one thing.

## Line guide, for every technical sheet

Include this paragraph in each sheet prompt. It makes the form readable, and it says what each line means.

```text
Draw this sheet as a technical form guide with clear, clean line work over flat, light shading. Use each line type for one purpose only: a thick line for the outer silhouette of each part; a medium line wherever the surface changes direction, such as creases and bevels; a thin double line for real gaps, grooves and seams; very light thin lines that follow the curvature on rounded surfaces. Show painted markings as flat color areas with no line around them. Draw interior details as clearly as the outer edges. Every line must describe real geometry of the design in the main image. Do not add lines for decoration, texture, dirt or shadow.
```

## Character sheet

```text
Use the first attached image as the master design. Redraw this exact same character as a clean turnaround sheet. Keep the face, body proportions, outfit, colors and materials of the master image. Do not redesign, simplify or improve anything.

<line guide>

Draw exactly three full-body views of the same character, side by side, at the same scale, standing on the same ground line, with the top of the head, shoulders, belt, knees and hem at exactly the same height in all three:
1. FRONT VIEW.
2. SIDE VIEW, facing left, showing the character's left side.
3. BACK VIEW.

Pose: standing straight, arms stretched out horizontally to the sides, palms facing forward, fingers slightly apart, legs slightly apart, neutral expression.

Fixed features:
- <each thing that exists on one side only, with the side: "one silver shoulder plate, on the character's right shoulder">
- <each repeated thing with its number: "four horns, two on each side">
- <what the hidden side should have, if the person told you>

Strictly orthographic projection: no perspective, no tilt, no foreshortening. Plain light gray background, even lighting, no floor shadow. No text, no labels, no grid. Wide landscape image at the highest resolution available, with the whole character visible in every view, including <the parts that stick out most>.
```

## Head sheet

Ask for it when the face matters and is under about 300 pixels tall in the images.

```text
Use the first attached image as the master design. Redraw the head and neck of this exact same character as a clean turnaround sheet. Keep the face, proportions, colors and materials of the master image. Do not redesign, simplify or improve anything.

<line guide>

Draw exactly three views of the head and neck, side by side, at the same scale, with the eyes, nose, mouth and chin at exactly the same height in all three:
1. FRONT VIEW.
2. SIDE VIEW, facing left, showing the character's left side.
3. BACK VIEW.

Neutral expression, mouth closed, eyes open and looking straight ahead.

Fixed features:
- <hair: length, parting and on which side, fringe>
- <ornaments, horns, ears, scars: number and side>
- <beard or collar, shown complete>

Strictly orthographic projection: no perspective, no tilt, no foreshortening. Plain light gray background, even lighting. No text, no labels, no grid. Wide landscape image at the highest resolution available, with <the parts that stick out most> complete in every view.
```

## Vehicle, building or large object

```text
Use the first attached image as the master design. Redraw this exact same <ship/car/house> as a clean technical turnaround sheet. Keep the design, proportions, colors and panel layout of the master image. Do not redesign, simplify or improve anything.

<line guide>

Draw exactly three views of the same <object>, all at the same scale, arranged like an engineering drawing:
1. TOP VIEW, in the upper left, front end pointing left.
2. SIDE VIEW, directly below the top view, showing the left side, front end pointing left. It has exactly the same length as the top view, with both ends aligned vertically between the two views.
3. FRONT VIEW, to the right of the side view, on the same baseline, seen from exactly straight ahead at mid height, camera level.

The three views must agree with each other:
- The width in the front view equals the width in the top view.
- The total height in the front view equals the total height in the side view.
- The overall flatness matches the master image.

Fixed features:
- <parts on one side only, with side and position in each view>
- <repeated parts with their number and side>
- <two or three shapes that define the design, in words>

Strictly orthographic projection in all views: no perspective, no tilt, no foreshortening. Plain light gray background. No text, no labels, no dimensions, no grid. Wide landscape image at the highest resolution available, with the whole <object> visible in every view.
```

If the back or the underside matters (engines, exhaust, wheels), ask for them in a second sheet with the same rules and both images attached: BACK VIEW and BOTTOM VIEW.

## Part detail

```text
Use the first attached image as the master design. Draw only <the part> from this design, large, keeping its exact shape, colors and materials. Do not redesign or improve anything.

<line guide>

Draw exactly two views at the same scale, side by side on the same baseline: FRONT VIEW and SIDE VIEW. <For a weapon: the side view shows its thickness.> Show the complete part and a short piece of what it is attached to.

Strictly orthographic projection, plain light gray background, even lighting, no text. Highest resolution available.
```

## Clean-up of a damaged background

```text
Use the attached image. Change only this: replace the whole background, including every patch, block and speck around the figures, with one flat plain light gray. Keep everything else exactly as it is: every view, position, scale, color and line.
```

## Correction

```text
Use the attached sheet. Change only this: <one sentence with the one error and how it must be>. Keep everything else exactly as it is: every view, position, scale, color and line.
```
