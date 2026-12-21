# Publishing, sharing and cleaning up

Everything you try is a draft, which only you have. Publishing picks one: it goes into git and into your game, and the other versions are deleted.
[In your game](in-your-game.md) says how your code loads it.

## Publish it, and change it later

Try as many versions as you like: the project doesn't change. When one is good enough, say
so, or run:

```bash
assetcraft publish robot/jump
assetcraft publish .assetcraft/drafts/robot/boing-s2.mp3     # the second version of a sound
assetcraft publish robot --ready                             # what the robot and its states have one draft of
assetcraft publish scene:rooftop-fight --ready               # what there's one draft of in that scene
```

**The other versions are deleted at once**, so there's only what you picked. Publishing isn't
final. To change it later, just ask, or run any command on it again: the new one starts from
the published one and is a draft, and the project keeps what it has until you publish another.
Don't like where it's going? Throw the draft away, and the published one is as it was:

```bash
assetcraft animate retime robot/jump --speed 1.25   # a newer draft
assetcraft publish robot/jump                       # this one, then
assetcraft clean robot/jump --yes                   # or not
```

**assetcraft keeps no older versions. Git does.** If you may want to go back to a published
version, commit it before you publish another.

The finished file is in `.assetcraft/published/`, and what it's made from in `.assetcraft/sources/`. Git
keeps both, so the asset can be changed on any computer.

| Published              | What's kept                                          | Size                     |
| ---------------------- | ---------------------------------------------------- | ------------------------ |
| An animation           | Every drawing, also those it doesn't use, its sprite and settings | about 50 KB at 128x128 |
| An overlay or a sequence | Its settings and its art                             | a few KB                 |
| A picture, an effect or a sound | How it was made: the words, the seed and the options | about 1 KB      |
| An effect of the project's own | Its code too                                    | about 10 KB              |

It asks before keeping more than 1 MB. The large picture that a sprite was made from stays
on your computer, in `~/.local/share/assetcraft/originals/`. Without it, its prompt and
seed make it again.

## Work on it together, or on another computer

Drafts stay on your computer: git leaves them out. Publishing puts an asset where git has it,
and commits nothing itself. So to share it, publish it, commit `.assetcraft/` with your project's copies, and
push. Publish what's good enough for now, and a better one over it later.

Whoever pulls it can go on from there: retime an animation, touch it up, play it in a
scene. Only making new versions needs ComfyUI. An asset that's in the docs
and has nothing on a computer is listed there as `not published`: nobody may have started on it,
or someone may have drafts of it that you can't see.

## Throw drafts away

```bash
assetcraft clean                    # the drafts there are, and what's left in ComfyUI
assetcraft clean robot/jump         # what would go
assetcraft clean robot/jump --yes   # delete it
assetcraft clean robot --yes        # all of the robot's drafts
assetcraft clean .assetcraft/drafts/robot/boing-s2.mp3 --yes   # only this version
assetcraft clean --comfyui --yes    # take assetcraft's files off ComfyUI's lists, for every repository
```

What was never published is gone for good then, since git ignores drafts, so it names that
first. What's published, saved voices, the models and what you made in ComfyUI yourself stay.

## Take an asset out of the project

```bash
assetcraft delete robot/boing         # what would go
assetcraft delete robot/boing --yes   # delete it
assetcraft delete object:robot        # the same for all of the robot: its doc, its states and every asset
```

That's all of it: what's published, what it's made from, its drafts, your project's copy and its line in the docs. It won't
while a state, a scene or a sequence still uses it, and says which. It doesn't look through your code, so check that first. Git still has what you committed.

## Where things are

| What                                      | Where                                          |
| ----------------------------------------- | ---------------------------------------------- |
| What your project has, and how it should look | Markdown in `.assetcraft/`, which you commit  |
| Drafts                                    | `.assetcraft/drafts/<object>/`, which git ignores |
| What's published                          | `.assetcraft/published/<object>/`, which you commit |
| What published assets are made from       | `.assetcraft/sources/<object>/<kind>/<asset>/`, which you commit |
| Your project's copies of what's published, and the file that describes them | Where `export` and `manifest` in `.assetcraft/project.md` say |
| Saved voices                              | `~/.local/share/assetcraft/voices/`            |
| Each clip, to change an animation later   | `~/.local/share/assetcraft/takes/<project>/`   |
| Each overlay, to make it again            | `~/.local/share/assetcraft/overlays/<project>/` |
| Large pictures that sprites were made from | `~/.local/share/assetcraft/originals/<project>/` |
| The skills, for each agent                | Its own folder, as [Agents](agents.md) says |
| Where you put things on the canvas, and its address | `~/.local/share/assetcraft/canvas/`            |
| Pictures that only a scene needs, made again when they're gone | `~/.local/share/assetcraft/scenes/` |
| What was installed where                  | `~/.local/share/assetcraft/install.json`       |
| Where ComfyUI is, if not on this computer | `~/.local/share/assetcraft/settings.json`      |

`<project>` is a name for this copy of it, so two clones or worktrees never share clips. It's kept beside the drafts, in
`.assetcraft/drafts/.name-here`, so moving or renaming the folder loses none.

Back up `voices/` if a project uses one. `ASSETCRAFT_HOME`, `COMFYUI_URL`,
`PIXELFX_DIR` and `ASEPRITE_PATH` change where it keeps its files, and finds ComfyUI,
pixelfx and Aseprite.
