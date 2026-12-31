# Publishing, sharing and cleaning up

Every version you make is a draft, which stays on your computer. Publishing a version copies it to where your game loads it, stores it for
git, and deletes the other versions. [In your game](in-your-game.md) explains how your code loads it.

## Versions and their labels

Each version of a picture, an effect or a sound gets a letter when it's made: A, B, C. It keeps that letter while other versions come and
go. Once your agent has looked at a version, it renames it for what makes it different, such as "big ears". You can rename one too, on the
canvas or with:

```bash
assetcraft label robot/boing@B "low"
```

The canvas, `assetcraft show` and `assetcraft look` show these labels, so you and your agent can use them to say which version you mean. A
label is kept with the drafts on your computer, and is deleted with them. Git never has it. An animation, an overlay or a sequence has only
one draft at a time, so it has no label.

## Publish

When a version is good enough, tell your agent, or run:

```bash
assetcraft publish robot/jump
assetcraft publish "robot/boing@low"                         # one version of a sound, by its label
assetcraft publish .assetcraft/drafts/robot/boing-s2.mp3     # or by its file
assetcraft publish robot --ready                             # everything of the robot that has exactly one draft
assetcraft publish scene:rooftop-fight --ready               # the same, for everything in a scene
```

`--ready` skips assets with several versions, so that you can pick. For an object, it includes the assets that its states use from other
objects.

**assetcraft doesn't keep old versions. Git does.** If you may want to go back to a published version, commit it before you publish
another.

## Change it later

Publishing isn't final. Ask for a change, or run any command on the asset again. That makes a new draft from the published version, and
your project keeps the published one until you replace it:

```bash
assetcraft animate retime robot/jump --speed 1.25   # make a new draft
assetcraft publish robot/jump                       # keep it
assetcraft clean robot/jump --yes                   # or throw it away
```

### Change a published picture

A sprite is made from a larger picture, which is too big for git. To redraw part of a sprite, bring that picture back first:

> Give the robot a gripper instead of a claw.

```bash
assetcraft remake robot/robot              # bring back the large picture
assetcraft image "Change the claw to a blunt gripper. Keep the rest the same" --name robot/robot-edit --ref .assetcraft/drafts/robot/idea-s2.png --keep-box 780,340,210,200 -n 3
assetcraft pixelate .assetcraft/drafts/robot/robot-edit-s*.png -o .assetcraft/drafts/robot/robot.png --like robot/robot
```

`--like` keeps the size, position, crop and colors, and every published pixel outside the part you redrew. So the rest of the sprite never
changes, however often you edit it. Pixels you fixed by hand with `assetcraft touchup` stay too.

What code drew, or a rig made, changes with its code: `assetcraft draw robot/spin` puts the code back among the drafts, with the pictures
it reads, and draws it again. Change it, and run `assetcraft draw robot/spin.py`.

`remake` uses the original picture if it's still on your computer. Otherwise it draws it again. The result is identical on the computer
that made it, but can differ slightly with another GPU or version of ComfyUI. `remake` tells you if it does.

## What's kept

The finished file goes in `.assetcraft/published/`, and what it was made from in `.assetcraft/sources/`. Commit both, and you can change
the asset on any computer.

| Published | What's kept | Size |
| --- | --- | --- |
| An animation | Every drawing, including unused ones, the sprite and the settings | about 50 KB at 128x128 |
| An overlay or a sequence | Its settings and art | a few KB |
| A picture, an effect or a sound | The prompt, seed and options | about 1 KB |
| A spoken line | The same, and its saved voice, once for all lines in that voice | about 150 KB for a voice |
| Your own effect | The same, with its code | about 10 KB |
| What code drew, a rig or a recolor | The code or the settings, and the pictures they read | a few KB |

If an asset would add more than 1 MB, nothing is published until you confirm with `--big`.

Each object has one file, `sources.jsonl`, with a line for each of its assets. If several pictures are made from the same drawing, it's stored
once. A records file that would pass 5 MB is split in two.

**If two people publish assets of the same object, git may report a conflict in `sources.jsonl`.** For different assets, keep the lines of both
sides. For the same asset, keep the line that goes with the published file you keep. assetcraft stops until the conflict is resolved, so
nothing is lost without you knowing.

## Share it, or use another computer

Publishing doesn't commit anything. To share an asset, publish it, commit `.assetcraft/` and your project's copies, and push. It doesn't
have to be perfect: you can publish a better version later.

Anyone who pulls it can use it in scenes, retime it, touch it up, or remake its overlays, all without a GPU. Only making new versions
needs ComfyUI.

**Voices are shared too.** When you publish the first line in a saved voice, assetcraft copies the voice to `.assetcraft/voices/` and adds
its name to the object's file, as `voice`. New lines for that object then use the same voice, on any computer, through the same
[filters](making.md#filters), if it has any. A sound that a voice layers is published already, so git has that too. If you published lines
before assetcraft did this, `assetcraft validate` tells you what to run. A clone of a real person's voice isn't copied by itself, since git
keeps it for good. If they agree to that, run `assetcraft voice-profile keep <name>`.

Drafts and large pictures stay on the computer that made them, and so do saved voices that no published line uses. An asset that's in the
docs but has no files on this computer is listed as `not published`. Someone else may have drafts of it.

## Throw drafts away

`clean` only lists what it would delete, until you add `--yes`:

```bash
assetcraft clean                    # list all drafts, and assetcraft's files in ComfyUI
assetcraft clean robot/jump         # list the drafts of one asset
assetcraft clean robot/jump --yes   # delete them
assetcraft clean robot --yes        # delete all of the robot's drafts
assetcraft clean robot/boing@A --yes   # delete one version, by its label or its file
assetcraft clean --comfyui --yes    # remove assetcraft's files and jobs from ComfyUI, for every project
```

Git ignores drafts, so **a deleted draft that was never published can't be recovered**. `clean` lists those first. It never touches
published assets, saved voices, models, or your own work in ComfyUI.

## Delete an asset

```bash
assetcraft delete robot/boing         # list what it would delete
assetcraft delete robot/boing --yes   # delete it
assetcraft delete object:robot        # list what it would delete for the whole robot
```

This deletes the published file, what it was made from, its drafts, your project's copy and its entry in the docs. It refuses if a state,
a scene or a sequence still uses the asset, or a voice or a published sound has it [layered](making.md#layers) on it. It doesn't check your code, so do that first. Git still has everything you committed.

## Where files are stored

**In your project**

| What | Where | In git |
| --- | --- | --- |
| Project, collection, object and scene files | `.assetcraft/` | yes |
| Published assets | `.assetcraft/published/<object>/` | yes |
| What they were made from | `.assetcraft/sources/<object>/` | yes |
| Your project's copies, and the manifest | Wherever `export` and `manifest` in `project.md` say | yes |
| Voices that published lines use | `.assetcraft/voices/` | yes |
| Drafts | `.assetcraft/drafts/<object>/` | no |

**On your computer**, in `~/.local/share/assetcraft/`

| What | Where |
| --- | --- |
| Saved voices, for all your projects | `voices/` |
| Animation clips, for changing an animation later | `takes/<project>/` |
| Overlays, for making them again | `overlays/<project>/` |
| Still pictures being touched up | `touchups/<project>/` |
| Large pictures that sprites were made from | `originals/<project>/` |
| Pictures that only scenes need. They're made again if they're missing | `scenes/` |
| The canvas's boards and address | `canvas/` |
| ComfyUI's address, if it's on another computer | `settings.json` |
| What was installed where | `install.json` |

`<project>` is a unique name for each copy of a project, so clones and worktrees never share clips. It's saved in
`.assetcraft/drafts/.name-here`, so you can move or rename the folder safely.

The skills go in each agent's own folder. See [Agents](agents.md).

These environment variables change the defaults:

| Variable | Sets |
| --- | --- |
| `ASSETCRAFT_HOME` | The folder for assetcraft's own files |
| `COMFYUI_URL` | ComfyUI's address |
| `PIXELFX_DIR` | The pixelfx folder |
| `ASEPRITE_PATH` | The Aseprite program |
