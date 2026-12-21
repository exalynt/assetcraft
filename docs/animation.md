# How the animation works

`assetcraft animate make` turns one sprite into an animation. The
`assetcraft-pixel-animation` skill says how to use it. This says what it does, and why, for
whoever changes it.

## From a sprite to a sheet

1. **Place.** The sprite goes pixel for pixel on a flat grey square of a
   standard size, with its feet a sixteenth above the bottom. Each of its pixels
   becomes a block, such as 5x5, so Wan sees a picture about 640 wide.
2. **Animate.** Wan 2.2 makes one clip of 25 to 33 frames. The prompt tells it to
   finish the whole movement within them. For an attack or a wave, the sprite is
   also given as the last frame, so it ends where it began.
3. **Back to pixels.** The grey is removed, and each block becomes one pixel: the
   color most of it has, out of at most 40 from the sprite. Then stray pieces
   go, such as the shadow Wan draws under a jump, and pale pixels on the outline
   take the darkest color beside them.
4. **Time.** About 12 drawings are kept of an attack, with the wind-up and the
   hit held for about 280 ms each. A loop keeps 8, from the stretch that closes
   on itself best.
5. **Write.** The moving preview and the sheet go to `.assetcraft/drafts/`. The frames and
   settings are kept, so `retime`, `touchup` and `fx` need no new clip.

## Overlays

`assetcraft overlay` finds, for each pixel of each drawing, where it was in the
starting picture, and gives it the art that's there.

- **One drawing to the next.** It compares small patches, at a small size first.
  Wan's every frame is used, not only the kept ones, since less moves between them.
- **The unsure go along with the sure.** In one flat color, or along a straight
  edge, every place looks the same. Without this, only about half of a plain
  sprite was followed, though a detailed one was followed well.
- **Then against the starting picture**, or small errors add up. Each pixel also
  tries its neighbors' answer and the starting pose, which finds parts that were
  hidden and came back.
- **From both ends.** An attack ends in its starting pose, so it's followed
  backwards too. A blow can cross half the frame in one drawing, which can't be
  followed, but the way back up is slow.
- **What's attached** takes the turn and the move that best fit the pixels around
  its spot. On a body turned up to 30 degrees in known steps, the spot was never
  more than a pixel off. It turns in steps of 7.5 degrees, or it shivered.
- **`TORN`** is when many pixels next to each other came from far apart. The limit
  comes from one character, so look at the pages as well.

Tried, and left out:

- **Taking parts away.** What was behind an arm was never drawn. Filling it in from
  the starting sprite worked until the body twisted.
- **Coloring the parts before Wan**, so each pixel says which part it is. It's
  followed much better through a twist, and 25 colors did better than 40, which
  blurred into each other. But every animation has to be made again, and the
  sprite's own colors put back.

## Effects on a sprite

`assetcraft effect --on` gives pixelfx the project's sprite where it expects its own
character. pixelfx's own tool can't take one, so `on_sprite.mjs` runs the effect,
with the same limits on what it can read and write.

- **Room.** The frames were sized for a character of 24x38, so there's a margin as
  big as the sprite, which doubles until nothing reaches the edge.
- **Never scaled.** Making the effect bigger would give it other pixels than the
  sprite's. So what an effect draws at a fixed size stays small on a big sprite.

## Effects of the project's own

One is a file of code, `.assetcraft/drafts/<object>/<effect>.js`, and not in pixelfx's folder, so
a new pixelfx can replace the old one, and the code is kept with the project.

- **Run in a copy.** pixelfx's tools only run what's in their own `src/fx`, and an
  effect imports `../../core/index.js` from there. So `pixelfx.py` copies `src` and
  `tools` to a temporary folder, with the effect in it, under `game/`.
- **What's made with one keeps its code:** a preview in `.code/` beside it, an
  animation in its take, and what's published with the rest that's kept of it. Otherwise
  changing the code would change what was already picked. A sequence reads the file, as
  it does its pictures, and has to be made again before it's published.
- **Its limits.** The code can come from any repository. Node's permissions keep it
  from other files and programs, and the user's variables are taken out first. Node
  24 can't keep it off the network (25 can, checked in its docs and not here).

## Sequences

`assetcraft sequence` has one coordinate system, the pixels of the sprite's own frame,
so what `parts cut` made lies where it was with no positions to give.

- **An animation goes back where its picture was.** `animate make` puts a sprite in
  the middle of its frame, and a sprite without an arm has another middle. If the
  take's first picture is in the sequence, the animation is moved to lie over it.
- **Only quarter turns.** Any other angle makes new pixels at this size.
- **What a throw says** is where it lands and how high it goes, not its speed. Those
  can be read off a picture.
- **Frames are 62 ms**, one of Wan's, and falling is the same for any other length.

## What was learned

- **640x640, not 768x768.** At 768 square the character flashed dark and bright,
  with every prompt tried, and it took half as long again.
- **25 to 33 frames.** In 17 an attack never reached the ground. At 41 and over it
  was too smooth.
- **Attacks leave out the speed LoRA on the high-noise model**, which decides the
  movement, and use 8 steps and cfg 3.5 there. With it, movement is small and
  soft. Walks and waves are fine with it, at 4 steps.
- **The negative prompt does nothing at cfg 1**, so what matters has to be in the
  prompt itself.
- **One picture for every view.** A side view drawn separately has other
  proportions. Let Wan turn the character, then start the next animation from a
  frame of that one, such as `goblin/turn@24`.
- **Small lamps need care.** A pale edge can be nearest to a lamp's green, so a
  color that's rare in the sprite is only used where Wan drew it.
- **Don't name flames or smoke**, even to say there are none on something that
  flies by rocket. Wan draws what it reads.

## What was tried and dropped

3D models rendered as pixel art (Blender, SpriteKiln), because it didn't look
like pixel art. Cutting a picture into parts on joints, which is still here as
`assetcraft parts`, moves too stiffly for most things. FLUX can't keep a
character the same from one pose to the next.
