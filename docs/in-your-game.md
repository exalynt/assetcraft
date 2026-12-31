# In your game

Your code loads the art and sounds you published, and one JSON file that describes them, called the manifest. This page is for whoever
writes that code, including your agent.

1. [Choose where the files go](#choose-where-the-files-go)
2. [Read sizes and times from the manifest](#read-sizes-and-times-from-the-manifest)
3. [Play a state](#play-a-state)
4. [Play the sounds](#play-the-sounds)
5. [When something changes](#when-something-changes)

## Choose where the files go

Set this once, in `.assetcraft/project.md`:

```yaml
export: public/assets/{object}/{asset}
manifest: src/assets.json
```

From then on, `publish` copies each asset there and updates the manifest. Volt's kick goes to `public/assets/volt/heavy.webp`, for example.
If you've already published assets, run `assetcraft export` once to copy them.

Without `export`, published files are only in `.assetcraft/published/`, which your code shouldn't load from. Your game can also load them from
[a bucket](publishing.md#publish-to-a-bucket-or-to-several-places), which has a manifest of its own.

```bash
assetcraft export                                            # copy everything that's published
assetcraft export robot/jump                                 # or one asset, an object, or collection:swamp
assetcraft publish robot/jump --to art/robot-jump.webp       # use a different path for one asset, and remember it
assetcraft publish robot/jump --no-export                    # publish without updating your project's copy
```

If you edited a copy by hand and didn't commit it, assetcraft tells you and doesn't overwrite it. To replace it, ask your agent, or run
`assetcraft publish robot/jump --no-export` and then `assetcraft export robot/jump --replace`.

The copies barely increase the size of your repository, since git stores identical files only once.

## Read sizes and times from the manifest

An animation is a sprite sheet: one picture with all its frames in rows. The manifest says how to cut it, how long to show each frame,
and when the hit comes, so your code doesn't need any of those numbers:

```json
"volt/heavy": {
  "type": "animation",
  "file": "../public/assets/volt/heavy.webp",
  "sheet": {"width": 128, "height": 128, "columns": 13, "loop": false, "frames": [[0, 31], [1, 62], [2, 155], [3, 31], [4, 31], [5, 186], [6, 93]]},
  "cues": {"hit": {"frame": 5, "ms": 310}}
}
```

(Shortened: the last six frames are left out.)

- `file` is relative to the manifest's own folder.
- `frames` lists each frame, counted from 0, with its duration in ms.
- `cues` are moments you've named. This one is when Volt's kick should do its damage.

## Play a state

A [state](canvas.md#states) combines several assets. This is the kick, as it was set up in the editor:

```json
"volt/heavy-attack": {"loop": false, "ms": 961, "pieces": [
  {"asset": "volt/heavy"},
  {"asset": "volt/heavy-sound", "volume": 0.6, "starts": 250, "lasts": 1490, "on_frame": 3},
  {"asset": "combat/heavy-hit", "place": [99, 91], "starts": 310, "lasts": 871, "on_frame": 5}
]}
```

- **The first piece leads.** Here it's the animation. The other pieces follow it.
- **`volume` is how loud to play a sound**, from 0 to 1, with everything set on the canvas already in it. Without it, play it at 1.
- **`starts` is when a piece begins**, in ms after the first piece. This sound starts at 250 so that its loudest moment falls on the hit.
- **`place` is where a piece goes**, in pixels from the top left of the first piece's frame. An effect is placed by the `origin` in its
  `sheet`. A piece with `follows` tracks a spot instead, such as the end of Volt's pistol.
- **To mirror a state, mirror the whole thing at once**, so that the sparks stay on the boot.

This is nearly all the code you need to draw one on a plain browser canvas:

```js
/** Returns the frame that a sheet shows after `ms`. */
function frameAt({ frames, loop }, ms) {
  if (loop) ms %= frames.reduce((sum, [, lasts]) => sum + lasts, 0);
  for (const [frame, lasts] of frames) if ((ms -= lasts) < 0) return frame;
  return frames.at(-1)[0];
}

/** Draws a state at `ms`, with the top left of its first piece's frame at x, y. */
function draw(ctx, { assets, states }, pictures, name, ms, x, y) {
  for (const { asset, starts = 0, lasts = Infinity, place = [0, 0] } of states[name].pieces) {
    const { sheet } = assets[asset], ago = ms - starts;
    if (!sheet || ago < 0 || ago >= lasts) continue; // a sound, or not now
    const { width: w, height: h, columns, origin = [0, 0] } = sheet, frame = frameAt(sheet, ago);
    ctx.drawImage(pictures[asset], (frame % columns) * w, Math.floor(frame / columns) * h, w, h, x + place[0] - origin[0], y + place[1] - origin[1], w, h);
  }
}
```

[The example's player](../examples/robot-fight/web/play.js) is complete, in about 120 lines. It adds sounds, footsteps in a loop, pieces
that follow a spot, mirroring, and what the next section describes. [Run it](../examples/robot-fight/README.md#the-web-player) to see both robots play from the manifest
alone. In a game engine, use the same numbers: add a second sprite, and take its frame, position and start time from the manifest.

Or ask your agent: "Make Volt's heavy attack work in the game, from its state in the manifest."

[The file format](format.md#what-the-projects-code-needs-to-know) describes every field.

### Things that turn, sway or shine

A piece can be turned, such as the hands of a clock, or [sway](format.md#things-that-sway), such as a boat on the water. Both are in the
state's `pieces`:

```json
{"asset": "airship/flag", "place": [90, 12], "turn": -10, "sways": {"turn": 4, "ms": 900}}
```

Move and turn the piece like this before you draw it. `x, y` is the point it turns around: the `pivot` of its asset, in its own frame, or
else the point you place it by.

```js
/** Moves and turns whatever is drawn next, as this piece does at `ms`. */
function move(ctx, { turn = 0, sways = { ms: 1 } }, ms, x, y) {
  const { by = [0, 0], turn: swing = 0, after = 0 } = sways, out = Math.sin((2 * Math.PI * (ms - after)) / sways.ms);
  ctx.translate(x + Math.round(by[0] * out), y + Math.round(by[1] * out));
  ctx.rotate(((turn + swing * out) * Math.PI) / 180);
  ctx.translate(-x, -y);
}
```

- **On the first piece, they apply to the whole state.** Do that one first, and the other pieces' own on top of it.
- **To keep the pixels sharp** when something is turned, set `ctx.imageSmoothingEnabled` to `false`.
- **For `sways`, use a clock that keeps running** when the object changes its state, or it jumps.
- **An asset with `"light": true` is added to what's behind it.** On a browser canvas, set `ctx.globalCompositeOperation` to `"lighter"`
  while you draw it. In a game engine, it's the additive blend mode.
- **If your code aims or turns a piece itself**, such as a clock that shows the real time, add its angle to `turn`, and keep the `pivot`.

## Play the sounds

For a sound that you play by itself, use the `volume` of its asset. That's its place in the [sound balance](canvas.md#balance-the-sounds):

```js
const { file, volume = 1 } = assets["arena/theme"];
```

A piece of a state has its own `volume`, with the balance already in it, so use only that one. Your players' volume settings come on top.

### Many small sounds

A game with hundreds of spoken lines has hundreds of small files to upload and load. Your build can join them into a few packs. A pack is
only the sound files one after another, unchanged. With under a hundred sounds, you don't need this.

[The example's build.mjs](../examples/robot-fight/build.mjs) does it. It's one file with no dependencies, for Node.js 20.11 or newer. Copy it
into your project, and run it before each build:

```bash
node build.mjs public/assets.json dist                       # copies the manifest's folder to dist/, with its sounds in packs
node build.mjs src/art/assets.json src/packed --packs-only   # writes only src/packed/assets.json and src/packed/packs/
```

Use `--packs-only` when a bundler such as Vite copies your files itself. Have your release build read the manifest in `src/packed/` instead of
your own, and have git ignore that folder. In it, `pack` is relative to the new manifest, and each `file` is as it was, still relative to your own
manifest's folder. Have the bundler leave out the sounds that are packed, or your players' build has them twice.

The script changes none of your project's files. In the manifest it writes, a packed sound has these instead of `file`:

```json
"volt/heavy-sound": {"type": "sfx", "pack": "packs/volt-3f9c2a71d0.bin", "at": 89732, "bytes": 32296}
```

- `pack` is the file it's in, relative to the manifest, or its full address in a bucket's manifest.
- `at` is where the sound starts in it, in bytes, and `bytes` is how long it is.

If your game loads its files from [a bucket](publishing.md#publish-to-a-bucket-or-to-several-places), you don't need the script: with
`packs: true`, `assetcraft export` makes the same packs there, and the bucket's manifest already describes them.

Load a pack once, and take each sound out of it with the browser's Web Audio:

```js
const speakers = new AudioContext(), packs = {};

/** Returns a sound, ready to play. */
async function soundOf({ pack, at, bytes }) {
  packs[pack] ??= fetch(new URL(pack, manifestUrl)).then((r) => r.arrayBuffer());
  return speakers.decodeAudioData((await packs[pack]).slice(at, at + bytes));
}

const source = new AudioBufferSourceNode(speakers, { buffer: await soundOf(assets["volt/heavy-sound"]) });
source.connect(speakers.destination);
source.start();
```

- **Each object has its own packs, of up to 1 MB.** Players only load those of the characters they meet, and a new line for one changes no
  other's.
- **If an object has far more sounds than you need at the start**, say which load together with [`packs`](format.md#packs) in its file. The
  manifest then has a `group` for each of its sounds, such as `"group": "up-front"`, so your code can load all of a group early.
- **Decode a sound shortly before you need it, not all of them at once.** Decoded, a sound takes many times the memory of its MP3.
- **Leave music and long sounds as files**, and play them with `new Audio(file)`, which starts before all of it is loaded. The script packs
  only sound effects and voices of up to 200 KB.
- **Browsers play nothing until the player clicks or presses a key.** Call `speakers.resume()` then.
- **Don't commit the packs.** The build makes them again. A pack that changes gets a new name, so browsers can keep each one for good.

## When something changes

| You | Your game |
| --- | --- |
| Move, retime or mute a piece of a state on the canvas | Updates with the next build. You don't need to publish. If you edit the doc by hand, run `assetcraft export` |
| Change the sound balance | Updates with the next build, like a state |
| Publish a new version of an animation | Uses its new timing. Whatever waits for the hit still starts on the hit |
| Make a draft | Doesn't change |
| Publish with `--no-export` | Keeps its current art. If only the timing changed, that does update, since it's in the manifest |
| Use an unpublished asset in a state | Doesn't get that state yet, or keeps its previous version. `assetcraft validate` names the missing piece |

Commit the copies and the manifest together with `.assetcraft/`. Don't edit the manifest by hand.

**One thing isn't in the manifest yet.** A [sequence](making.md#sequences), such as a robot falling apart, can have larger frames than the
object's other animations. To find where the object's own frame is inside them, see `own` in the output of
`assetcraft show wrecker/destroyed --json`.
