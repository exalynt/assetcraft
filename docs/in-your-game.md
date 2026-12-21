# In your game

Your code loads two things: the art and sounds you published, and one JSON file that describes them. This page is for whoever writes that code, or
for asking your agent to.

1. [Say where the files go](#say-where-the-files-go)
2. [Read the sizes and times from the manifest](#read-the-sizes-and-times-from-the-manifest)
3. [Play a state](#play-a-state)
4. [When something changes](#when-something-changes)

## Say where the files go

Once, in `.assetcraft/project.md`:

```yaml
export: public/assets/{object}/{asset}
manifest: src/assets.json
```

From then on, `publish` copies each asset there, so Volt's kick goes to `public/assets/volt/heavy.webp`, and it writes the manifest. If you've published
things already, run `assetcraft export` once. Without `export`, what's published only stays in `.assetcraft/published/`, which your code shouldn't load from.

```bash
assetcraft export                                            # copy all that's published, such as after changing those lines
assetcraft export robot/jump                                 # or one asset, an object, or collection:swamp
assetcraft publish robot/jump --to art/robot-jump.webp       # a place of its own for one asset, which is remembered
assetcraft publish robot/jump --no-export                    # leave the copy your project has as it is
```

If you changed a copy by hand and git doesn't have that, it stays as it is, and you're told. The review on the canvas
has a button to replace it, and so has the command line, once the new version is published:
`assetcraft publish robot/jump --no-export`, and then `assetcraft export robot/jump --replace`.

Git stores two files that are the same only once, so the copies hardly make your repository bigger.

## Read the sizes and times from the manifest

An animation is one picture with all of its frames in rows, a sprite sheet. The manifest says how it's cut, how long each frame is shown, and on which
one the hit comes, so your code has none of those numbers in it:

```json
"volt/heavy": {
  "type": "animation",
  "file": "../public/assets/volt/heavy.webp",
  "sheet": {"width": 128, "height": 128, "columns": 13, "loop": false, "frames": [[0, 31], [1, 62], [2, 155], [3, 31], [4, 31], [5, 186], [6, 93]]},
  "cues": {"hit": {"frame": 5, "ms": 310}}
}
```

(Its last six frames are left out here.) `file` is a path from the manifest's own folder, and `frames` has each frame, counted from 0, with its ms. The cue is
yours to use: that's when Volt's kick should do its damage.

## Play a state

A [state](canvas.md#states) is several assets that belong together. This is the kick, as it was put together in the editor:

```json
"volt/heavy-attack": {"loop": false, "ms": 961, "pieces": [
  {"asset": "volt/heavy"},
  {"asset": "volt/heavy-sound", "volume": 0.6, "starts": 250, "lasts": 1490, "on_frame": 3},
  {"asset": "combat/heavy-hit", "place": [99, 91], "starts": 310, "lasts": 871, "on_frame": 5}
]}
```

- **The first piece leads.** It's the animation, and the others go along with it.
- **`starts` is when a piece comes on**, in ms after the first one began. The sound starts at 250, so that its loudest moment is right at the hit.
- **`place` is where it goes**, in pixels from the top left of the first piece's frame. An effect's `origin`, which is in its `sheet`, goes there. A piece with `follows`
  goes along with a spot instead, such as the end of Volt's pistol.
- **To mirror it, mirror all of it at once**, and the sparks stay on the boot.

So this is about all it takes to draw one, here for a plain browser canvas:

```js
/** Which frame of a sheet is shown after so many ms. */
function frameAt({ frames, loop }, ms) {
  if (loop) ms %= frames.reduce((sum, [, lasts]) => sum + lasts, 0);
  for (const [frame, lasts] of frames) if ((ms -= lasts) < 0) return frame;
  return frames.at(-1)[0];
}

/** Draws a state as it is after so many ms, with the top left of its first frame at x, y. */
function draw(ctx, { assets, states }, pictures, name, ms, x, y) {
  for (const { asset, starts = 0, lasts = Infinity, place = [0, 0] } of states[name].pieces) {
    const { sheet } = assets[asset], ago = ms - starts;
    if (!sheet || ago < 0 || ago >= lasts) continue; // a sound, or not now
    const { width: w, height: h, columns, origin = [0, 0] } = sheet, frame = frameAt(sheet, ago);
    ctx.drawImage(pictures[asset], (frame % columns) * w, Math.floor(frame / columns) * h, w, h, x + place[0] - origin[0], y + place[1] - origin[1], w, h);
  }
}
```

[The example's player](../examples/robot-fight/web/play.js) is the whole of it, in about 100 lines: sounds, footsteps in a loop, spots that something follows, and mirroring.
[Run it](../examples/robot-fight/README.md#played-from-the-manifest) to see both robots do everything from the manifest alone. In an engine, it's the same numbers: a second sprite whose frame,
place and start come from the file.

You can also have your agent do it: "Make Volt's heavy attack work in the game, from its state in the manifest."

[The file format](format.md#what-the-projects-code-needs-to-know) has every field.

## When something changes

| You | Your game |
| --- | --- |
| Move, retime or mute a piece of a state, on the canvas or in its doc | Has it with the next build, without publishing anything. After changing a doc by hand, run `assetcraft export` |
| Publish a slower or better animation | Plays it with its new times, and whatever waits for the hit still comes on the hit |
| Make a draft | Changes nothing |
| Publish with `--no-export` | Keeps the art it has. If only the timing is different, that does change, since it's in the manifest and the pictures are the same |
| Use an asset in a state before it's published | Doesn't get that state yet, or keeps it as it was. `assetcraft validate` says which piece is missing |

Commit the copies and the manifest with `.assetcraft/`. The manifest is the same on every computer, so never change it by hand.

**One thing isn't in the manifest yet:** a [sequence](making.md#sequences), such as a robot falling apart, can have bigger frames than the object's other animations. Where the object's own frame is in
those, `assetcraft show wrecker/destroyed --json` says, as `own`.
