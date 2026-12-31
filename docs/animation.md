# How animation works

This page explains how `assetcraft animate make` turns one sprite into an animation, and why, for anyone who changes that code. To learn
how to use it, see [Working with your agent](workflow.md) or the `assetcraft-pixel-animation` skill.

## From a sprite to a sheet

1. **Place.** The sprite goes on a flat grey square of a standard size, with its feet one sixteenth above the bottom. Each pixel becomes a
   block, such as 5x5, so that Wan gets a picture about 640 pixels wide.
2. **Animate.** Wan 2.2 makes one clip of 25 to 33 frames. The prompt tells it to finish the whole movement within them. For an attack or
   a wave, the sprite is also the last frame, so that the clip ends where it began.
3. **Convert back to pixels.** The grey is removed, and each block becomes one pixel in its most common color, from a palette of at most
   40 colors taken from the sprite. Then stray pieces are removed, such as the shadow that Wan draws under a jump, and pale pixels on the
   outline take the darkest color beside them.
4. **Time.** An attack keeps about 12 drawings, with the wind-up and the hit held for about 280 ms each. A loop keeps 8, from the part of
   the clip that repeats most smoothly.
5. **Write.** The preview and the sheet go in `.assetcraft/drafts/`. The frames and settings are kept, so `retime`, `touchup` and `fx`
   don't need a new clip.

## Overlays

For each pixel of each drawing, `assetcraft overlay` finds where that pixel was in the starting picture, and takes the art from there.

- **It tracks from one frame to the next**, by comparing small patches, first at a reduced size. It uses every frame of Wan's clip, not
  only the kept ones, because less moves between them.
- **Uncertain pixels follow certain ones.** In a flat color or along a straight edge, every position looks the same. Without this, only
  about half of a plain sprite was tracked, although a detailed one worked well.
- **It then compares with the starting picture**, because small errors add up. Each pixel also tries its neighbors' result and the starting
  pose, which recovers parts that were hidden and came back.
- **It tracks from both ends.** An attack ends in its starting pose, so it's also tracked backwards. A strike can cross half the frame in
  one drawing, which can't be tracked, but the slow return can.
- **Attached items** use the rotation and position that best fit the pixels around their spot. In a test with a body turned up to 30
  degrees in known steps, the spot was never more than one pixel off. Items turn in steps of 7.5 degrees, because smaller steps made them
  shiver.
- **`TORN`** means that many neighboring pixels came from far apart. The threshold is based on a single character, so check the pages by
  eye too.

Two ideas were tried and dropped:

- **Removing parts.** Whatever was behind an arm was never drawn. Filling it in from the starting sprite worked only until the body
  twisted.
- **Coloring the parts before Wan sees them**, so that each pixel shows which part it belongs to. This tracks much better through a twist,
  and 25 colors worked better than 40, which blurred together. But every animation would have to be made again, and the sprite's own
  colors restored.

## Effects on a sprite

`assetcraft effect --on` gives pixelfx your sprite in place of its own character. pixelfx's own tool can't do that, so `on_sprite.mjs` runs
the effect, with the same limits on what it can read and write.

- **Margin.** pixelfx's frames were sized for a 24x38 character. assetcraft adds a margin as big as the sprite, and doubles it until
  nothing reaches the edge.
- **No scaling.** A scaled effect would have pixels of a different size than the sprite's. So anything an effect draws at a fixed size
  stays small on a large sprite.

## Custom effects

A project's own effect is a code file, `.assetcraft/drafts/<object>/<effect>.js`. It isn't in pixelfx's folder, so pixelfx can be replaced
and the code stays with the project.

- **It runs in a copy.** pixelfx's tools only run effects in their own `src/fx`, and an effect imports `../../core/index.js` from there. So
  `pixelfx.py` copies `src` and `tools` to a temporary folder, and puts the effect in it under `game/`.
- **Everything made with an effect keeps a copy of its code**: a preview in `.code/` beside it, an animation in its take, and a published
  asset in its sources. Otherwise, editing the code would change versions you'd already picked. A sequence is different. It reads the file
  itself, as it does its pictures, and has to be made again before it's published.
- **Its access is limited**, since the code can come from any repository. Node's permissions block other files and programs, and your
  environment variables are removed first. Node 24 can't block network access. Node 25 can, according to its docs, but this is untested
  here.

## Sequences

`assetcraft sequence` uses one coordinate system, the pixels of the sprite's own frame. So parts from `parts cut` land where they were,
without any positions.

- **An animation lines up with its picture.** `animate make` centers a sprite in its frame, and a sprite without an arm has a different
  center. If the take's first picture is in the sequence, the animation is moved to lie over it.
- **Any angle, without new colors.** Each pixel of what's turned takes the color that most of it has, so nothing blurs. A throw can also turn
  by quarters only, with `spin`, which changes no pixel.
- **A throw is defined by where it lands and how high it goes**, not by its speed, because you can read those off a picture.
- **Frames last 62 ms**, the same as Wan's. Things fall at the same speed if you use another length.

## What was learned

- **Use 640x640, not 768x768.** At 768, the character flashed dark and bright with every prompt, and each clip took half as long again.
- **Use 25 to 33 frames.** With 17, an attack never reached the ground. With 41 or more, it was too smooth.
- **Leave the speed LoRA out of the high-noise model for attacks.** That model decides the movement. It runs 8 steps at cfg 3.5 there. With
  the LoRA, movement is small and soft. Walks and waves are fine with it, at 4 steps.
- **The negative prompt does nothing at cfg 1**, so put everything that matters in the prompt.
- **Use one picture for every view.** A side view drawn separately has different proportions. Let Wan turn the character, then start the
  next animation from a frame of that clip, such as `goblin/turn@24`.
- **Protect rare colors.** A pale edge can be closest to a lamp's green, so a color that's rare in the sprite is only used where Wan drew
  it.
- **Don't mention flames or smoke**, even to rule them out for something that flies by rocket. Wan draws what it reads.

## What was dropped

- **3D models rendered as pixel art**, with Blender or SpriteKiln, didn't look like pixel art.
- **Cutting a person into jointed parts** moves too stiffly for most movements. It's still available as `assetcraft parts`, which is the
  way to move a machine or anything else that's rigid, on bones.
- **Drawing each pose with FLUX** doesn't work, because it can't keep a character the same from one pose to the next.
