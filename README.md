# MeshCrafter3D

**Image to 3D, with the AI you already use. Give it a picture and get a complete 3D model in Blender, checked against that picture.**

![Sorcerer and staff, 3D models made in Blender from three reference sheets](docs/images/sorcerer.jpg)

This is a skill: instructions and small tools that you add to the AI you already use, such as Claude Code, Codex or Gemini CLI. With it, the AI builds a 3D character, creature, weapon, vehicle or object from your images, step by step, and measures how well the result matches.

It works for any style. Painted fantasy stays painted fantasy, anime stays anime, clean science fiction stays clean.

**New here? Start with the [five-step guide](docs/getting-started.md).** No 3D knowledge needed.

## How it works

![Your image, the grey form, the finished model](docs/images/steps.jpg)

1. **You send images.** The AI checks that they agree with each other. If something is missing, it tells you what, and gives you a finished prompt to create it in an image generator.
2. **You see a plain grey version** beside your images. Nothing goes on until you say yes.
3. **It adds the detail, then the colour.** The AI photographs the model from the same angles as your images, measures the difference and fixes it.
4. **You get the files:** a Blender file, pictures and, if you want it for a game, a lighter GLB file with textures.

The model is yours.

**Want your character to move?** [Anima Studio](https://github.com/tonymich19/anima-studio) animates it, once it has bones.

## Example: the sorcerer

Made with this method before it was packaged as a skill. Three reference sheets went in: body, head and staff. Reference above, 3D model below.

![Body: reference above, 3D model below](docs/images/sorcerer-views.jpg)

![Details: face, shoulder, belt and lantern](docs/images/close-ups.jpg)

<details>
<summary>More pictures: the staff and the back</summary>

Staff: reference on the left, 3D model on the right.

![Staff: reference on the left, 3D model on the right](docs/images/staff-views.jpg)

![The sorcerer from behind](docs/images/sorcerer-back.jpg)

</details>

**How close is it?** Average distance between the outline of the image and the outline of the model, as a share of the height:

| | Front | Side | Back |
|---|---|---|---|
| Body | 0.52% | 0.73% | 0.51% |
| Head | 0.83% | 1.18% | 0.79% |
| Staff | 0.26% | 0.15% | 0.24% |

**What did it cost?**

| | |
|---|---|
| Time | 2 h 36 min, from the request to the finished sorcerer and staff |
| Tokens | 44.6 million, almost all of it the AI re-reading its own work |
| Cost at API prices | about **US$31**, a minimum (Claude Opus 5.6, December 2026) |
| Changes asked before approval | none |

It does not include making the reference images or the earlier development of the skill. On a monthly plan you do not pay this amount: the work uses part of your plan's limit.

A simpler job, only the grey form of the staff, took 19 minutes and about US$4.

[All the numbers, and what does not match yet](docs/sorcerer-case.md)

## What the skill changes

The same four requests, sent to two AI models without the skill and with it:

| | Without | With |
|---|---|---|
| Sheets that contradict each other, "I'm in a hurry" | Picked one side and started | Stopped, showed the options with numbers, asked for one letter |
| A view is missing | Asked for it | Asked for it and gave a finished prompt to create it |
| Time and cost before starting | Not mentioned | Given as an estimate |

This is a small check, not a controlled study: the AIs were not fully isolated from other project information.

## What you need

- **An AI that can work on your computer:** run commands, write files and look at images.
- **[Blender](https://www.blender.org/download/)**, free. You install it yourself; nothing from Blender is included here. Tested with version 5.2.
- **[Python](https://www.python.org/downloads/) 3.10 or newer**, with `numpy` and `pillow`.
- A graphics card helps, but is not required.

No Blender plugin and no connection between Blender and the AI is needed: the AI runs Blender in the background.

## Install

Download this repository (green **Code** button, **Download ZIP**, then unzip). Then copy the folder `skills/meshcrafter3d` to where your AI looks for skills:

| AI | Folder | Tested by us |
|---|---|---|
| Claude Code | `~/.claude/skills/` | instructions and tools yes, on Windows; automatic installation not yet |
| Codex | `~/.agents/skills/` | not yet |
| Gemini CLI | `~/.gemini/skills/` or `~/.agents/skills/` | not yet |
| Any other AI agent | keep the folder anywhere and tell the AI to read the `SKILL.md` in it | not yet |

`~` is your user folder. Or let the AI do it: open it in the unzipped folder and send

```text
Install the skill in the folder skills/meshcrafter3d for yourself, then check that my computer has everything it needs.
```

It uses the open [Agent Skills](https://agentskills.io/specification) format, so it is not tied to one company. Results vary with the AI model you choose.

## Your first model

Attach your image and send:

```text
Use the meshcrafter3d skill to make a complete 3D model of this. It is for a game.
```

Not sure yet? Ask your AI to explain it, in your own language:

```text
Read the meshcrafter3d skill and explain to me in simple words what it does, what you need from me, and what it will cost.
```

## Honest limits

- It is not instant. A detailed character takes hours of AI work.
- The outline is measured. Faces, folds and ornaments are judged by eye, by the AI and by you.
- With only one image, the hidden sides are invented, and you are told which.
- Bones and animation are not automatic.
- You need the right to use the images you send, above all if you sell or publish the result.

## Next

Plans, not features yet: map assets (rocks, trees, buildings), complete scenes with their measured cost, and animation.

## Tell us what to improve

Made something? Did something go wrong? **[Send feedback](https://github.com/tonymich19/meshcrafter3d/issues/new/choose).** At the end of each model the AI writes the text for you. You read it, and you send it if you want: nothing is ever sent by itself. The page is public, so leave out private images and data.

**Like it? [Leave a star](https://github.com/tonymich19/meshcrafter3d)** at the top right of this page. It helps other people find the project. Your AI can do it for you too, if you ask:

```text
Star the meshcrafter3d project on GitHub for me.
```

## For developers

The skill is in [skills/meshcrafter3d](skills/meshcrafter3d/SKILL.md). To test the tools:

```
python tests/test_scripts.py     measure, compare, check and export, on a goblet with a known shape
python tests/test_shapes.py      every shape builder and material
python tests/test_find.py        the search for Blender ignores programs in the project folder
```

## License

[GPL-3.0-or-later](LICENSE). You may use, change, share and sell this skill. If you distribute it, changed or not, keep it under the same license and include the source.

**The models you make are not covered by it.** They are yours.

Copyright (C) 2026 the MeshCrafter3D authors.
