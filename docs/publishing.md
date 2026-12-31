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
it reads. Read it, change it, and run `assetcraft draw robot/spin.py`. Code that was just put back never runs by itself: it can come from
anyone who works on the project, and it can do anything on your computer that you can. A rig is only poses, so it's drawn at once.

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
keeps it for good, and neither is a voice saved from a line in that one. If they agree to that, run `assetcraft voice-profile keep <name>`.

Drafts and large pictures stay on the computer that made them, and so do saved voices that no published line uses. An asset that's in the
docs but has no files on this computer is listed as `not published`. Someone else may have drafts of it.

## Publish to a bucket, or to several places

Published assets go to your project's folder, and that's enough for most projects. They can go to more places too, such as a bucket that your
game loads them from. assetcraft works with any S3-compatible provider: AWS, Cloudflare R2, DigitalOcean Spaces, MinIO and others. You need
your own bucket, and assetcraft never requires one.

List the places in `.assetcraft/project.md`:

```yaml
export: public/assets/{object}/{asset}       # your project's folder, as before
manifest: src/assets.json
destinations:
  - id: cdn
    bucket: my-assets
    endpoint: https://nyc3.digitaloceanspaces.com
    url: https://assets.example.com
    path: bog-and-ember/{object}/{asset}
    manifest: src/cdn-assets.json
```

Then save the bucket's keys on your computer, and send everything that's published already:

```bash
assetcraft login cdn                 # asks for the keys, and checks that the bucket accepts them
assetcraft export
```

From then on, `publish` sends each asset to every place. [The file format](format.md#destinations) has all the settings.

- **If one place can't be reached, the others still get the asset**, and it's still published. Run `assetcraft export` to send the rest.
- **A file in a bucket is never overwritten.** Its name has a code for its contents, such as `heavy-3f9c2a71d0.webp`, so a new version is a new
  file. A game that's already released keeps loading the version it was built with, and browsers can cache each file for good.
- **assetcraft never deletes anything in a bucket.** Files you no longer need are yours to delete.
- **Your code finds the files through the manifest**, which has each one's full address. Commit it like the other one.
- **Players have to be able to read the files.** With most providers, you allow that for the whole bucket. If yours keeps each new file
  private, as DigitalOcean Spaces does, add `public: true`.
- **To play sounds from a bucket with Web Audio, or draw its pictures in WebGL**, allow your site's address in the bucket's CORS settings.

### Keys

`assetcraft login cdn` saves the keys in `~/.local/share/assetcraft/keys.json`, which only your user can read. It's plain text, like the files of
other command-line tools. The keys are saved for the bucket, so every project on this computer that uses it has them.
`assetcraft logout cdn` deletes them. Run `login` yourself, in a terminal: an agent can't, so that your keys never end up in its conversation.

In CI, or anywhere without a terminal, set environment variables instead. They're named after the bucket's `id`, and are used before any saved keys:

```bash
ASSETCRAFT_CDN_ACCESS_KEY_ID=...
ASSETCRAFT_CDN_SECRET_ACCESS_KEY=...
ASSETCRAFT_CDN_SESSION_TOKEN=...     # only for temporary keys, such as those from AWS SSO
```

- **Never write keys in `project.md`, or in any file that git has.**
- **Create a key for this project alone**, which can only read and write files in this one bucket. assetcraft never lists or deletes files,
  so the key doesn't need to either. If it leaks, nobody can delete your files with it, but they could overwrite them. If your provider has
  versioning, turn it on.
- **Someone who only needs `assetcraft pull` needs no keys**, if the bucket has a `url`.

### Many small sounds

With `packs: true`, `assetcraft export` also joins each object's small sounds into packs of up to 1 MB, and the manifest says where in a pack
each sound is. [In your game](in-your-game.md#many-small-sounds) shows how to load one. Until you run `export`, a sound you just published is
loaded as a file of its own.

To choose which of an object's sounds load together, or to leave some out, write [`packs`](format.md#packs) in its file. When you change that, a
sound that moved is loaded as a file of its own until the next `export`, which makes the packs it left again without it. The old packs stay in
the bucket, for the releases that load them.

### Keep published files out of git

Git keeps everything you publish, unless you tell it not to. If your repository gets too large, you can leave the finished files to your
buckets:

1. Send everything to a bucket with `assetcraft export`. Two buckets are safer, since git won't have a copy anymore.
2. Run `assetcraft pull --check`. It downloads every published file from each bucket, and checks that it's identical.
   If one is damaged, delete it in the bucket and run `assetcraft export --again`, since assetcraft never overwrites a file there.
3. Add `.assetcraft/published/` to `.gitignore`, and your project's copies too if you like. Run `git rm -r --cached` on those folders, and commit.

On another computer, get them back with:

```bash
assetcraft pull       # the published files. It needs the bucket's keys, or its url
assetcraft export     # your project's own copies
```

Keep `.assetcraft/sources/` in git, since only that knows how each asset was made and where its files are. `assetcraft validate` tells you when
a published file has only one other copy. Earlier commits still have the old files, so the repository doesn't get smaller, but it stops growing.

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

This deletes the published file, what it was made from, its drafts, your project's copy and its entry in the docs. What's in a
bucket stays there. It refuses if a state,
a scene or a sequence still uses the asset, if anything takes its `colors` from it, if [code](making.md#drawing-in-code) drew something published from it, or if a voice or a published sound has it [layered](making.md#layers) on it. It doesn't check your code, so do that first. Git still has everything you committed.

## Where files are stored

**In your project**

| What | Where | In git |
| --- | --- | --- |
| Project, collection, object and scene files | `.assetcraft/` | yes |
| Published assets | `.assetcraft/published/<object>/` | yes |
| What they were made from | `.assetcraft/sources/<object>/` | yes |
| Your project's copies, and the manifest | Wherever `export` and `manifest` in `project.md` say | yes |
| Copies in other places | Wherever `destinations` in `project.md` says | |
| Voices that published lines use | `.assetcraft/voices/` | yes |
| Drafts | `.assetcraft/drafts/<object>/` | no |

**On your computer**, in `~/.local/share/assetcraft/`

| What | Where |
| --- | --- |
| Saved voices, for all your projects | `voices/` |
| Animation clips, for changing an animation later | `takes/<project>/` |
| Overlays, for making them again | `overlays/<project>/` |
| Still pictures being touched up | `touchups/<project>/` |
| What was written where with `-o`, to tell it from a file of yours | `written/` |
| Large pictures that sprites were made from | `originals/<project>/` |
| Pictures that only scenes need. They're made again if they're missing | `scenes/` |
| The canvas's boards and address | `canvas/` |
| ComfyUI's address, if it's on another computer | `settings.json` |
| [The keys of buckets](#keys) | `keys.json` |
| What was installed where | `install.json` |

`<project>` is a unique name for each copy of a project, so clones and worktrees never share clips. It's saved in
`.assetcraft/drafts/.name-here`, so you can move or rename the folder safely.

The skills go in each agent's own folder. See [Agents](agents.md).

These environment variables change the defaults:

| Variable | Sets |
| --- | --- |
| `ASSETCRAFT_HOME` | The folder for assetcraft's own files |
| `COMFYUI_URL` | ComfyUI's address |
| `ASSETCRAFT_<ID>_ACCESS_KEY_ID`, `ASSETCRAFT_<ID>_SECRET_ACCESS_KEY`, `ASSETCRAFT_<ID>_SESSION_TOKEN` | [The keys of a bucket](#keys), by its `id` |
| `PIXELFX_DIR` | The pixelfx folder |
| `ASEPRITE_PATH` | The Aseprite program |
