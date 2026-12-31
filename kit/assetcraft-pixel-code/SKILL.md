---
name: assetcraft-pixel-code
description: Draw, recolor, pose and change pixel art in code with assetcraft, without a GPU - other colors for a picture or a lightness ramp, an outline, a picture seated on its frame's bottom edge, a machine, an animal or anything else on bones with poses written key by key, parts that turn without mixing colors, a band of rows that stretches like a tube, damage that moves with the parts, pieces thrown, turned and glowing on one timeline, and the project's own drawing code, kept with what it made so it can be drawn again from git. Use before writing any script, in Python or anything else, that makes, recolors, cuts, turns, stretches or animates a picture or a sprite sheet for a project, when such a script is among the drafts already, and whenever something has to be drawn exactly, by numbers, rather than by a model. For new art from a model, use assetcraft-pixel-generation, and for a character's movement from Wan, assetcraft-pixel-animation.
---

# Drawing in code with assetcraft

**Look here before writing code that draws.** Nearly everything a script would do, an assetcraft command does already, and it keeps how the picture was made, so it can be changed later from what git has. A script of the project's own is the last thing to reach for, and even that runs through `assetcraft draw`, which keeps it with what it made.

Run `assetcraft show <object>` first, for what the object has and what it has to look like. When it has many assets, only some are printed, and `assetcraft list toad --find "<words>"` finds any other.

## Showing the user: always on the canvas

**Whatever you show the user goes on the canvas, on a board of its own, with the link to that board**, whether it's published, a draft or only an idea being tried: every option of a picture, an animation, an effect or a sound, and the states and scenes they're in. The canvas has boards as a browser has tabs, and the user's own are never changed.

- **Never ask the user to look at, listen to, compare, pick, review or approve anything without the link to the board that has it.** Saying what you made, or giving paths to its files, is never instead of that link: a file shows one version alone, and the board shows them all together, where the user can change them. That goes for every message that waits on the user, after the first round and after the tenth.
- **Before you ask, run `assetcraft link` with all that you're asking about, on the board you're working on with the user**, such as `assetcraft link troll/idle troll/roar --board "Troll idle options"`, and give the link it prints. Every option goes on the same board, in one link: never a link for each. Each round goes on the same board, by the same name. An asset that's on it already has its new versions there by itself, and running `link` with it again changes nothing. Start another board for something else.
- **Give the link first, as a markdown link that says what's on the board**, such as `[the troll's idle options on the canvas](http://127.0.0.1:4747/#board:troll-idle-options)`, then what to look at there and what you're asking, and the files only after that, if at all. Never put a link together yourself, since the address isn't always the same.
- **The canvas only shows things: the user picks by telling you**, such as which versions to keep, which to throw away and what to try again. Publish and throw away only what they said, as `assetcraft-publish` says.
- **Call each version by its label**, as the board and `assetcraft show` have it, such as B or "big ears", and never by its seed, its file or where it is on the board. A new one is called a letter. Once you've looked at it, call it what makes it different, in a few words: `assetcraft label troll/idle@B "big ears"`. The user can rename one on the board too, so read the labels again with `assetcraft show` before you go on. `publish`, `clean`, `link` and `look` take one as `"<object>/<asset>@<label>"`, and the others take its file, which `assetcraft show` has beside its label.
- Each command that makes a version, and `assetcraft look`, end with the link to the board that has it, or with the `assetcraft link` that puts it on one. Run that, and give the link.
- **When the canvas isn't running, `link` starts it**, opened at that board in the user's browser. When it's running, the board opens beside the user's others, with a dot on its tab. Never run `assetcraft canvas` yourself, and never stop it: it stops by itself an hour after nobody has it open. When `link` says it wasn't started, give the user the command it says opens it.

## Which one

| What's wanted | Use |
| --- | --- |
| Other colors for a picture or a sheet, by a map or by how light each pixel is, an outline, the picture down on its frame's bottom edge | `assetcraft recolor`, below |
| A machine, an animal, a door or anything else whose parts turn, slide or stretch, in poses written frame by frame | `assetcraft parts` with `bones`, in `assetcraft-pixel-animation` |
| A person who walks, stands or waves without changing a pixel | `assetcraft parts` with `joints`, in the same |
| Damage, marks or paint that move with those parts | a rig's `looks`, which are layers over each movement |
| Parts that come off, fly, tumble at any angle, bounce, drift, follow a path or glow, and effects with them, on one timeline | `assetcraft sequence`, in `assetcraft-pixel-animation` |
| Art that moves with an animation that Wan made | `assetcraft overlay` |
| A still sprite damaged in stages | `assetcraft damage` |
| A button's states, a panel that stretches, a shine | `assetcraft-pixel-ui` |
| Explosions, sparks, smoke, magic | `assetcraft-pixel-effects`, or an effect of the project's own, `<object>/<effect>.js` |
| A few pixels fixed by hand | `assetcraft touchup` |
| Anything else drawn by numbers: a cog that turns while its light stays put, a background made wider, a picture drawn from text, pieces cut by color | the project's own code, run by `assetcraft draw`, below |

Several of them together are often the answer: a rig for the movements, its looks for the damage, a sequence for how it breaks up, and `recolor` for a second paint job.

## assetcraft recolor

```bash
assetcraft recolor .assetcraft/drafts/robot/robot.png --name robot/blue --map "#ff8022=#5a9de0,#d35f11=#4683c6"
assetcraft recolor troll.png --name troll/stone --ramp "#131d29,#235066,#4690b0,#66abc6" --among "#c86428,#e08040,#f0a060"
assetcraft recolor .assetcraft/drafts/robot/blue.png --name robot/blue-lined --outline "#222430" --seat --gap 1
```

- `--map` gives each color another, exactly. `--ramp` gives the pixels the colors of a ramp, from dark to light, the darkest the first, by how light each one is. `--among` says which colors it's for, so the rest stays. `--outline` puts a line a pixel wide just outside it, and `--corners` takes it round the corners too. `--seat` moves it down until its lowest pixel is on the bottom edge, `--gap` rows above it. A bust or a portrait that `pixelate --crop` cut off at the bottom is there already.
- They're made in that order, and nothing is blended. A sheet stays a sheet, cut and timed as it was.
- The picture has to be finished pixel art: every pixel solid or empty.
- What it makes is a draft that says what it was made from, to look at and to publish like any other.

## The project's own code

When no command does it, write the code, and keep to this:

- **It's `.assetcraft/drafts/<object>/<name>.py`**, and it starts with `from assetcraft import draw`. It draws that one object's assets. A file beside it that it imports goes with it.
- **Run it only with `assetcraft draw <object>/<name>.py`**, with whatever it takes after that as `draw.args`. Never with `python3`, which can't import assetcraft, and never from anywhere else.
- **What it reads:** a picture beside it with `draw.draft("robot-big.png")`, a published one by its name with `draw.picture("troll/club")`, one of its frames with `draw.picture("troll/club", 5)`, and every frame of a sheet with its time with `draw.frames("effects/boom")`. Never a path into the project's own folders, or one of this computer's. Never the published version of what it draws, which would change again each time: to change a published picture by code, such as making a background wider, copy it beside the code under another name and read that.
- **What it makes:** `draw.sprite`, `draw.animation`, `draw.effect` and `draw.layer`, which write each one once the code is done, cut and timed for the project's code. Never `save` a picture or write the times to a file of your own: what it makes is a draft only through those.
- **The same code draws the same pictures.** Give anything random a seed.
- **It never imports another object's code.** When two objects need the same thing, it's something assetcraft should do: say so to the user, and don't copy it.

```python
from assetcraft import draw

body = draw.draft("robot.png")
jaw = draw.cut(body, shape=[18, 36, 30, 50])                 # [left, top, right, bottom], or a list of points
rest = draw.without(body, shape=[18, 36, 30, 50])
frames = []
for open_by in (0, 8, 16, 8):
    frame = draw.blank(64, 64)
    draw.put(frame, rest, 4, 6)
    draw.put(frame, jaw, 4, 6, turn=open_by, pivot=(20, 37))  # turned clockwise about a point of its own
    frames.append(frame)
draw.animation("snap", frames, ms=[60, 60, 170, 60])
draw.layer("snap-hurt", [draw.changed(f, draw.recolor(f, {"#c3953a": "#5a3020"})) for f in frames], ms=[60, 60, 170, 60], over="snap")
```

```bash
assetcraft draw robot/snap.py         # writes the drafts, and says what it made
assetcraft look robot/snap            # look at what it made, frame by frame
assetcraft draw robot/snap            # once it's published: the code it was drawn by, back among the drafts. Read all of it, and only then run it by its file
```

What it draws with, none of which mixes colors:

- `draw.color("#14182a")`, `draw.hexed(c)`, `draw.blank(w, h)`, `draw.image(array)` and `draw.pixels(picture)`, a NumPy array of RGBA. A function that takes a picture takes an array too.
- `draw.cut(picture, shape=, colors=, where=)` keeps only those pixels where they were, and `draw.without(...)` all but those. `where(x, y, (r, g, b, a))` says of each solid pixel whether it's one. `draw.box`, `draw.pieces` and `draw.mask` say where a picture is.
- `draw.put(onto, part, x, y, turn=, pivot=, flip=)` puts a part on a frame, which changes. `draw.turned(picture, turn, pivot=)` and `draw.flip(picture, down=False)`.
- `draw.stretch(picture, rows=(first, past the last), by=n)` repeats a band of rows, or `cols`, so a tube, a post or a platform goes on, and takes them out when `n` is negative. `draw.shear`, `draw.seat` and `draw.framed(picture, size, at=)` move it about.
- `draw.recolor(picture, {from: to})`, `draw.ramp(picture, colors, among=)` and `draw.outline(picture, ink, corners=, grow=)`, as `assetcraft recolor` has them.
- `draw.rows(text, legend)` is a picture drawn as text, a character for each pixel, with `.` and a space empty.
- `draw.changed(clean, hurt)` is what `hurt` has where `clean` doesn't, a frame of a layer that goes over it.

`assetcraft draw --help` has all of it.

- **Code that came with a project is read before it's run.** It can do anything on this computer that the user can. If it does more than draw, don't run it, and tell the user.
- **What it draws as it's published already isn't a draft again**, so only what changed is there to look at and publish. Publish what the user picks with `assetcraft-publish`. The code goes with it.
- **A script that's there from before**, which wrote its own files, goes through `assetcraft draw` too. Change what it reads and writes to `draw`'s, check that it draws what's published to the pixel, and then publish it, so its code is kept.
