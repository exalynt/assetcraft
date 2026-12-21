# Looking closely, and what's left to do

Two commands for checking your work, for your agent or for you. Neither changes anything in your project, and neither needs a GPU.

- [`assetcraft look`](#assetcraft-look) puts something in one enlarged picture, with its frames numbered.
- [`assetcraft left`](#assetcraft-left) lists what's still to do before something is finished, and the command for it.

You can just ask, too: "Look at the slam. Is the crash on the hit?" or "What's left for the fight?"

## assetcraft look

The [canvas](canvas.md) shows you everything moving, with its sounds. An agent can't watch or listen, so this makes a still picture for it to open. It's also handy when you want
to name an exact frame.

```bash
assetcraft look wrecker/heavy
```

![Two rows of Wrecker's slam, enlarged: 12 numbered frames of the published one, and 11 of the draft. Frame 13, the hit, has a red border](images/look.webp)

Every version is there, the published one first and then the drafts. The hit is in red. A frame's number is the one that cues and `animate retime --keep` and `--drop` take, so
"drop 16 and 17" can be typed as it's read. The command prints where it saved the picture, and then the [link to it on the canvas](canvas.md#links-to-what-your-agent-made), or how to open that.

### What you can look at

| `assetcraft look` | Shows |
| --- | --- |
| `wrecker/heavy` | Every version of an asset, with each of its frames |
| `wrecker/heavy-sound` | A sound's wave, when it's first heard and when it's loudest, for each version |
| `wrecker/heavy-attack` | A state as it plays, and when each of its sounds is loudest |
| `scene:fight` | A scene, moment by moment |
| `wrecker` | One frame of everything Wrecker has, all at the same size |
| `collection:fighters`, `project` | One picture of each object, to see whether they go together |
| A file in `.assetcraft/drafts/` | Only that version |

### Is the sound on time?

A sound file often starts quietly, so starting it on the hit makes the hit sound late. For a state, `look` works out when each sound is loudest, compares that with the cues, and prints the command that
fixes it:

```text
$ assetcraft look wrecker/heavy-attack
heavy-sound comes at 557 ms, is first heard at 592, and is loudest at 722
  that's 40 ms after heavy.hit. If it should be loudest right then: assetcraft scene tune wrecker/heavy-attack heavy-sound.after='heavy.hit - 165'
```

It's a suggestion: a sound that builds up, such as a cannon charging, may be right as it is. Listen to it on the canvas before you settle on it.

### Options

| Option | Does |
| --- | --- |
| `--frame 13` | Only this frame, as large as it fits, with a grid to read places off |
| `--at 0,400,1200` | Only these moments of a state or a scene, in ms |
| `--grid` | Lines with numbers. A place is as `at` in a state and `--at` and `--pos` in a command take it |
| `--mark 99,91` | A cross at that place, to check it before you use it |
| `--on walk` | For an overlay: only on this animation, with all of the overlay's versions |
| `--published` | Only what's published, without the drafts |
| `-o` | The folder for the picture. Otherwise it's `~/.local/share/assetcraft/previews` |

So this is how to find where Volt's boot is when his kick lands, and to check it:

```bash
assetcraft look volt/heavy --frame 8
assetcraft look volt/heavy --frame 8 --mark 95,65
```

An effect goes there by its origin, which isn't always in the middle of what you see. The sparks of that kick are at 99,91 in its state, since their origin is well below the flash. So after
placing one, look at the state too: `assetcraft look volt/heavy-attack --at 310`.

## assetcraft left

A set is finished when all of it is published, and your project has it. `left` goes through the docs and the files, and says what's between now and then:

```text
$ assetcraft left scene:fight
for the user to pick a version of:
  wrecker/heavy-sound, 3 newer versions: assetcraft look wrecker/heavy-sound
ready to publish, once the user likes it:
  combat/shadow, wrecker/heavy: assetcraft publish scene:fight --ready
```

(Shortened.) Without a name, it's about the whole project. It also takes an object, `volt`, or a state, `volt/heavy-attack`. When all is done, it says that nothing is left.

It lists:

- **What's wrong in the docs**, as `assetcraft validate` says it.
- **Assets that there's nothing of on this computer.** Someone else may have drafts of those.
- **Assets with several versions**, for you to pick one.
- **Overlays that are out of date**, since the animation they're on has changed.
- **What's ready to publish**, with the command. It's still for you to say that it's good.
- **Copies in your project** that are missing or older than what's published, and states that aren't in [the file your code reads](in-your-game.md).

`--json` gives the same to a program.

`assetcraft list` is the one for everything there is, finished or not, and `validate` for whether the docs are right.
