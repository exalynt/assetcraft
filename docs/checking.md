# Checking your work

Two commands help you and your agent check your work. Neither changes your project or needs a GPU.

- [`assetcraft look`](#assetcraft-look) makes one enlarged picture of something, with numbered frames.
- [`assetcraft left`](#assetcraft-left) lists what's still to do, and the command for each step.

You can also just ask: "Look at the slam. Is the crash on the hit?" or "What's left for the fight?"

## assetcraft look

The [canvas](canvas.md) plays everything with sound, but an agent can't watch or listen. `look` makes a still picture for it to open. It's
also useful when you want to name an exact frame.

```bash
assetcraft look wrecker/heavy
```

![Two rows of Wrecker's slam, enlarged: 12 numbered frames of the published one with the claw, and 12 of the draft with the fist. Frame 13, the hit, has a red border in both](images/look.webp)

The picture shows the published version first, then the drafts, with the hit in red. The frame numbers are the ones that cues and
`animate retime --keep` and `--drop` use. The command prints where it saved the picture, then a
[link to it on the canvas](canvas.md#links-from-your-agent), which it starts if it isn't running.

### What you can look at

| `assetcraft look` | Shows |
| --- | --- |
| `wrecker/heavy` | Every version of an asset, frame by frame |
| `wrecker/heavy-sound` | Each version of a sound as a wave, with when it's first heard and when it's loudest |
| `wrecker/heavy-attack` | A state as it plays, with when each sound is loudest |
| `scene:fight` | A scene, moment by moment |
| `wrecker` | One frame of each of Wrecker's assets, all at the same scale |
| `collection:fighters`, `project` | One picture of each object, to see whether they match |
| A file in `.assetcraft/drafts/` | Only that version |

### Is the sound on time?

Many sounds start quietly, so a sound that starts on the hit seems late. For a state, `look` finds when each sound is loudest, compares
that with the cues, and prints what fixes it:

```text
$ assetcraft look volt/shooting
shoot-sound comes at 0 ms, is first heard at 249, and is loudest at 294
  that's 46 ms after shoot.fire. Even at the state's start it's 46 ms late, so if it should be loudest right then, its own first 46 ms have to go: assetcraft cut .assetcraft/published/volt/shoot-sound.mp3 --from 46
  and then, with that version: assetcraft scene tune volt/shooting shoot-sound.after='shoot.fire - 248'
```

Here the shot comes so soon that the sound can't start early enough, so a part of it has to go first. With a later hit, it's only the
`scene tune` command.

This is only a suggestion. A sound that builds up, such as a cannon charging, may be right as it is. Listen to it on the canvas before you
decide.

### Options

| Option | Does |
| --- | --- |
| `--frame 13` | Shows only this frame, as large as it fits, with a grid |
| `--at 0,400,1200` | Shows only these moments of a state or scene, in ms |
| `--grid` | Adds numbered lines, for reading coordinates. States, `--at` and `--pos` use the same coordinates |
| `--mark 99,91` | Marks a position with a cross, to check it before you use it |
| `--on walk` | Shows an overlay on only this animation, in all of the overlay's versions |
| `--published` | Leaves the drafts out |
| `-o` | Saves the picture in this folder instead of `~/.local/share/assetcraft/previews` |

For example, to find where Volt's boot is when his kick lands, and then check the position:

```bash
assetcraft look volt/heavy --frame 8
assetcraft look volt/heavy --frame 8 --mark 95,65
```

An effect is placed by its origin, which isn't always the middle of what you see. The sparks of this kick are at 99,91 because their
origin is well below the flash. After you place an effect, check the state too: `assetcraft look volt/heavy-attack --at 310`.

## assetcraft left

A set is finished when all of it is published and copied to your project. `left` lists what's missing:

```text
$ assetcraft left scene:fight
for the user to pick a version of:
  wrecker/heavy-sound, 3 newer versions: assetcraft look wrecker/heavy-sound
ready to publish, once the user likes it:
  combat/shadow, wrecker/heavy: assetcraft publish scene:fight --ready
```

(Shortened.) Without a name, it checks the whole project. You can also name an object, `volt`, or a state, `volt/heavy-attack`.

It lists:

- **Mistakes in the docs**, the same ones as `assetcraft validate`
- **Assets with no files on this computer**, though someone else may have drafts of them
- **Assets with several versions**, for you to pick from
- **Outdated overlays**, whose animation has changed
- **Assets that are ready to publish**, once you approve them
- **Copies in your project** that are missing or outdated, and states that are missing from [the manifest](in-your-game.md)

Use `--json` for output that a program can read. To list everything, finished or not, use `assetcraft list`.
