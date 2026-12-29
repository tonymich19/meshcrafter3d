# Your first 3D model in five steps

You do not need to know 3D. You need a picture, a computer, and an AI that can work on it.

## 1. Install two free programs

- **Blender**, from [blender.org](https://www.blender.org/download/). It makes the 3D. You never have to open it.
- **Python**, from [python.org](https://www.python.org/downloads/). On Windows, tick the box that adds Python to PATH while installing.

## 2. Give the skill to your AI

Download this repository and unzip it. Open your AI (Claude Code, Codex, Gemini CLI or another one that can run commands) in that folder and send:

```text
Install the skill in the folder skills/meshcrafter3d for yourself, then check that my computer has everything it needs.
```

It answers READY, or tells you what is missing. Close the AI and open it again, so that it finds the new skill.

## 3. Send your picture

Attach it and write:

```text
Use the meshcrafter3d skill to make a complete 3D model of this. It is for a game.
```

**Which pictures work best?**

| Good | Better | Best |
|---|---|---|
| One clear picture, with the whole body or object visible | Front, side and back of the same design | The same, plus the face or main detail up close |

Only have one? Send it. The AI gives you a finished prompt to create the other views in an image generator. You copy, paste, and bring the result back. Or you tell it to go on without them.

## 4. Answer and approve

The AI asks a few short questions, such as the real size. Then it stops twice for your yes:

1. **The grey version.** Look only at the shape: is it too wide, too short, is something on the wrong side? This is the cheapest moment to change your mind.
2. **A small sample with colour.** Look at the finish: metal, cloth, drawn lines or no lines.

Answer in your own language and in your own words. "The horns are too thin" is a perfect answer.

## 5. Receive your model

You get pictures, the Blender file and, if you asked, a GLB file for games and websites. The AI also tells you what does not match yet.

Then it writes a short feedback text for you. [Sending it](https://github.com/tonymich19/meshcrafter3d/issues/new/choose) helps to make the skill better. It is your choice.

Happy with the result? [Leave a star on GitHub](https://github.com/tonymich19/meshcrafter3d), or tell your AI to do it for you. It helps other people find the project.

## Questions people ask

**How long does it take?** The very detailed sorcerer in our example took 2 h 36 min. Simple objects take less. You do not have to sit and watch.

**What does it cost?** The skill is free. The AI's work uses your plan or your API credit. The sorcerer would cost about US$31 at API prices, as a minimum.

**It stopped in the middle.** Send "continue". The work is saved in files, part by part.

**The result does not look like my picture.** Say which part. If your pictures disagree with each other, no model can match them all. The AI should tell you so at the start. If it did not, please send feedback.

**Can I sell the model?** The model is yours. The design in the picture must be yours too, or you need permission from its owner.
