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
| [Overlays](#overlays), [sequences](#sequences), [rigs](#rigs), [damage](#damage-on-still-sprites), [buttons and panels](#backgrounds-menus-and-music) | Your art, and code | no |
| [Other colors](#other-colors), and [anything you draw in code](#drawing-in-code) | Your art, and your code | no |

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

A thing can also follow a `path` of keys, turn by any angle as it flies, drift with the wind, or `glow`. What glows goes on a sheet of its
own that's drawn over the sequence, frame for frame, so your code can draw it lighter.

A sequence only places, throws and plays things. If a body needs to move, make an animation or a rig first and add it to the sequence. The
`assetcraft-pixel-animation` skill describes every setting.

## Rigs

A rig cuts one picture into parts and moves them, without a GPU, so every frame is made of the picture's own pixels. A part that turns
keeps its colors without mixing them. A person goes on joints and walks, stands or waves. Anything else, such as a machine, an animal or a
door, goes on bones: each turns about a point and follows another, and can stretch by repeating a band of its rows, like a tube. Its
movements are poses you write, each held for so many milliseconds, with frames in between if you like.

```yaml
image: claw.png
bones:
  arm: {at: [20, 14]}
  piston: {at: [20, 14], follows: arm, stretches: {rows: [18, 22]}}
parts:
  piston: {shape: [17, 14, 24, 30]}
  arm: {shape: [10, 8, 30, 16]}
looks:
  hurt: claw-hurt.png
spots:
  tip: {at: [22, 30], follows: piston}
motions:
  grab:
    keys:
      - {ms: 80, tween: 2}
      - {ms: 160, arm: 20, piston: {stretch: 6}}
```

Put it among the object's drafts and run `assetcraft draw claw/rig.yaml`. Each movement is a draft, and each of its `looks`, such as
damage, a layer that's drawn over it, frame for frame. The manifest has each spot's place in every frame. The rig is kept with what it
made, so `assetcraft draw claw/grab` brings it back, from what git has.

## Other colors

`assetcraft recolor` makes a draft from a picture or a sheet with other colors: each color for another, a ramp from dark to light, an
outline, or the picture moved down to the bottom of its frame. Nothing is blended, and a sheet keeps its frames and timing.

```bash
assetcraft recolor .assetcraft/drafts/robot/robot.png --name robot/blue --map "#ff8022=#5a9de0,#d35f11=#4683c6"
```

## Drawing in code

For anything else that's drawn by numbers, such as a cog that turns while its light stays still, write the code, as
`.assetcraft/drafts/<object>/<name>.py`, and run it with `assetcraft draw <object>/<name>.py`. It draws with `assetcraft.draw`, which cuts,
turns, stretches, recolors and outlines pixel art without mixing colors, reads pictures by name, and writes what it makes as drafts, cut
and timed for your code. `assetcraft draw --help` lists all of it.

The code is kept with what it drew when that's published. `assetcraft draw <object>/<asset>` brings it back. Read it before you run
it, since it can do anything on your computer that you can. Only what comes out differently is a draft. Your agent uses the commands first, and writes code only for what they can't do.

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

## Cut a sound

`assetcraft cut` keeps a part of a sound, such as one word of a line, a hit without the silence before it, or a piece of music that ends
sooner. It needs no GPU, and works on sounds from somewhere else too.

```bash
assetcraft level .assetcraft/drafts/guide/hello-s1.mp3                                       # when it's heard, among other things
assetcraft cut .assetcraft/drafts/guide/hello-s1.mp3 --from 665 --to 1420 --fade 10,10       # makes hello-s1-cut.mp3
```

- Times are in milliseconds from the start of the sound. Without `--from` it's kept from its start, and without `--to` up to its end.
- `--fade` is how long it fades in and out, 5 ms each by default, so the cut doesn't click. Use `0,5` for a hit that starts at once.
- What it makes is another version of the same asset, as loud as everything else, even when it's only a tenth of a second. Compare the two
  on the canvas, and publish the one you want.
- The original file is never changed. A cut of a published sound is a new draft of it. When you publish a cut, what it was cut from and where are kept with it.

## Filters

Filters change how a sound sounds after it's made: a robot's voice, a radio, a phone, a wall, a cave, a giant, a ghost. They work on any sound,
spoken line or piece of music, in the order you give them, and each has a `mix`, from 0 for none of it to 1 for all of it.

```bash
assetcraft filter --list                                                          # every filter, what it's for, and its settings
assetcraft sfx "engine hum" --name ship/hum --filter 'lowpass hz=800'             # as it's made
assetcraft filter .assetcraft/drafts/ship/hum-s1.mp3 --filter 'reverb room=0.8'   # another version of a sound you have
```

`assetcraft filter` needs no GPU, and makes another version of the same asset, so you can compare it with the one it came from on the
canvas. It works on sounds from somewhere else too.

**A voice can have filters of its own.** The voice model can't sound like a machine, but a plain, deadpan voice through a robot's filters can.
Save the voice with them, and every line made in it goes through them, on any computer. The clip it's cloned from is kept without them.

```bash
assetcraft voice-profile create "Drone" --from audition-s2.mp3 --filter 'ring hz=55 mix=0.85' --filter 'comb ms=9 feedback=0.6'
assetcraft voice "Target acquired." --name drone/target-acquired                  # through the voice's filters
assetcraft voice "Incoming." --name drone/incoming --filter 'lowpass hz=3400'     # and then through another, this once
assetcraft voice-profile change drone --filter 'ring hz=35 mix=0.55'              # from now on
```

Lines published before a change stay as they were. `voice-profile change` and `assetcraft show <object>` print the command that makes
each one again through the new filters. Everything a sound was made with is kept with it, filters too, so the same command makes the
same file again.

### Layers

The `layer` filter puts another sound on one and makes a single file of the two: a droid's beeps between its words, a whir before a
line, a hum under it, static under a radio call. It layers a sound you've published, or a `tone` made from numbers, and goes where you put
it: `under` all of it, `before` or `after` it, at its `start` or `end`, in its `pauses`, or `at` set times. Because it's a filter, the
order is yours: robot filters, then beeps, then a radio over all of it.

```bash
assetcraft filter line.mp3 --filter 'layer drone/beep,drone/beep-2 place=pauses gap=150'   # one of the two in each pause
assetcraft filter line.mp3 --filter 'layer tone hz=110 ms=2000 wave=saw place=under mix=0.15 duck=0.7'   # a hum that dips under the words
```

With several sounds, each place gets one of them, picked by the line's words and seed, so lines differ and each one comes out the same
again. A layered sound can't be deleted while a voice or a published sound uses it. When it's published again, `assetcraft show`
gives the command that remakes the lines it's in. If the two sounds can play separately in your game, or one goes with an animation,
a [state](format.md) keeps them as separate files instead.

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
