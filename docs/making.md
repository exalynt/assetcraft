# What it can make

To make pictures, animations, effects, sounds, voices and music, describe them to your agent, as in
[Working with your agent](workflow.md). This page covers what assetcraft can do with art you already have, how it handles loudness, and
the rules its art follows.

| | Made with | GPU |
| --- | --- | --- |
| Characters, items, icons and backgrounds | FLUX.2 klein and a pixel-art LoRA | yes |
| Animations from one sprite | Wan 2.2 and a pixel-animation LoRA | yes |
| Effects: 244 ready-made, or new ones in code | [pixelfx](https://github.com/patch-gg/pixelfx) | no |
| Sound effects | Stable Audio 3 | yes |
| Voices that stay consistent across lines | Qwen3-TTS | yes |
| Music that loops | ACE-Step 1.5 | yes |
| [Overlays](#overlays), [sequences](#sequences), [damage](#damage-on-still-sprites), [buttons and panels](#backgrounds-menus-and-music) | Your art, and code | no |

## Overlays

An overlay puts your own art on a character, such as clothes, gear, dirt, damage or team colors. Draw it once, on the starting sprite, and
`assetcraft overlay` makes it move with the body in every animation. The result is a separate layer that your code draws on top, so the
animations themselves don't change.

```bash
assetcraft overlay robot                                  # get the starting sprite, to draw over
assetcraft overlay robot/vest --paint vest.png            # flat on the body
assetcraft overlay robot/hat --attach hat.png --at 64,30  # attached at one spot, and can stick out
assetcraft overlay robot/spark --point 78,50              # no art: writes where that spot is in each frame, as JSON
assetcraft overlay ship/flag --on hull --attach flag.png --at 40,12  # on a still picture
```

With `--on`, all three kinds work on a still picture of any size, and on each stage of a damaged one.

After you change an animation, run `assetcraft overlay robot` to update its overlays.

Overlays have limits:

- **They only add.** To remove an arm, you need a separate animation.
- **They only cover what the starting sprite shows.** Painted art can tear where the body twists or is hidden. assetcraft lists those
  frames. Clothes and lettering show this more than dirt or scratches. Attached items can slip there too, without a warning, so check
  every frame of a twist.
- **Attached items are stiff.** They move and turn as one flat piece, without bending or swinging.
- **Attached items are in front of the whole body**, or behind all of it with `--behind`. An arm can't pass in front of one.
- **Pixels are solid or empty.** Add glows and fades in your code.
- **They only follow animations made with `assetcraft animate make`.** On an imported sheet, use `--on`, which keeps the overlay in the
  same place in every frame.

## Sequences

A sequence combines several things into one animation and one sheet: sprites, animations, effects, existing sheets, and loose parts that
are thrown, bounce and come to rest. Use it for coins spilling from a chest, a dropped hat, or a robot that falls apart. It's a short file
that lists the things in it from back to front, and takes a second or two to build.

```yaml
name: chest/spill
frames: 45
things:
  - {sprite: chest.png}
  - {sheet: coin.webp, frame: 16, loop: true, count: 9, at: [2, 14], pos: [[26, 38], 24], throw: {to: [-30, 94], high: [12, 34]}}
```

A sequence only places, throws and plays things. If a body needs to move, make an animation first and add it to the sequence. The
`assetcraft-pixel-animation` skill describes every setting.

## Damage on still sprites

`assetcraft damage` turns a finished sprite into nine stages, from intact to nearly gone, with soot, growing holes and pieces missing from
the edge. You can choose the color of the glow around the holes, whether it cracks, and whether it breaks open or only gets marked. Use
another `--seed` to break it in different places.

It also reports where each hole is, so your code can add something there, such as smoke.

For a character with animations, draw the damage as an [overlay](#overlays) instead.

## Art from somewhere else

`assetcraft add` imports a finished picture or sheet that you bought, drew or already had, without changing it. For a sheet, say how big
a frame is and how long to show it. After that it works like any other asset: on the canvas, in scenes, when published and in the
manifest.

```bash
assetcraft add sign.png --name shop/sign
assetcraft add boom.webp --name effects/boom --type effect --frame 114x114 --ms 67 --origin 57,80
```

## Backgrounds, menus and music

These commands finish art and sounds that you already have:

- **`assetcraft backdrop`** makes a wide picture repeat seamlessly, so a layer can scroll forever. It can also preview several layers
  moving at different speeds.
- **`assetcraft ui`** turns one drawing of a button into its normal, hover, pressed and disabled states, and makes buttons and panels that
  stretch to any size. Only the corners stay as drawn, so a detail in the middle of an edge, such as a crack or a nail, is lost.
- **`assetcraft loop`** makes music, or a sound such as rain or crickets, loop seamlessly. It finds two moments that sound alike and joins
  them. It also saves a short file with just the join, so you can check it.
- **`assetcraft sfx --like robot/step`** makes variations of a sound effect you already have, so that a footstep or a hit isn't the same
  recording every time. It's for sounds that should differ a little, and not for making a new sound match the others: for that, describe
  each one with the same words for what it's made of.

![One drawing of a button as four states, each stretched to three widths](images/buttons.webp)

## Loudness

Every sound effect, spoken line and piece of music is made equally loud, at -23 LUFS, the level that European television uses. The models'
raw output can differ by over 30 dB, so without this, the same volume setting would mean something different for each file.

```bash
assetcraft level art/*.mp3                                      # measure any sounds, including imported ones
assetcraft level .assetcraft/drafts/robot/boing-s2.mp3 --to -30 # make a quieter copy
assetcraft sfx "..." --name robot/jump --level -30              # make a sound at another level. `off` leaves it as the model made it
```

- Sound effects are measured by their loudest moment, and speech and music by their whole length.
- A short, sharp sound such as a click may clip before it reaches the target. It's left a little quieter, and the command says so.
- An MP3 copy loses no quality, because its volume is changed without encoding it again. That works in steps of 1.5 dB.
- The original file is never changed.

### Balance the sounds

Equally loud isn't balanced yet: a footstep would be as loud as an explosion. Set how loud each sound is beside the others, from 0 to 1, by
ear with *Balance* in [the editor](canvas.md#balance-the-sounds), or from the command line. Your agent can suggest starting values.

```bash
assetcraft balance                                      # list every sound and its volume
assetcraft balance volt/step=0.3 arena/theme=0.4        # change two of them
```

A sound's balance applies wherever it plays. It's saved in its object's file, the sound itself stays as it is, and
[your code reads it](in-your-game.md#play-the-sounds) from the manifest. Players' volume settings are your game's own, on top of that.

## Art rules

- **Standard sizes.** Sprites and effects are squares of 16, 24, 32, 48, 64, 96, 128, 192, 256, 384 or 512 pixels. Scenes are 320x180,
  427x240 or 640x360. Buttons and panels can be any size.
- **True pixels.** Every pixel is solid or empty, in the sprite's own colors. Finished sprites are never scaled or rotated. Some effects
  have a soft glow, which `--opts '{"light": 0}'` removes.
- **Snappy movement.** Animations use few drawings, with long holds on the wind-up and the hit.

[How animation works](animation.md) explains the reasons.
