# What it can make

Pictures, animations, effects, sounds, voices and music come from your words: ask your agent, as [the workflow](workflow.md) shows. This page is about the rest:
what assetcraft does with art you already have, how loud things are, and the look it keeps to.

| | Made with | GPU |
| --- | --- | --- |
| Characters, items, icons and backgrounds | FLUX.2 klein and a pixel-art LoRA | yes |
| Animations from one sprite | Wan 2.2 and a pixel-animation LoRA | yes |
| Effects: 244 ready-made, or new ones in code | [pixelfx](https://github.com/patch-gg/pixelfx) | no |
| Sound effects | Stable Audio 3 | yes |
| Voices that stay the same in every line | Qwen3-TTS | yes |
| Music that loops | ACE-Step 1.5 | yes |
| [Overlays](#overlays), [sequences](#sequences), [damage](#damage-on-something-that-stands-still), [buttons and panels](#backgrounds-menus-and-music) | Your art, and code | no |

## Overlays

An overlay is your own art on a character, as a layer your code draws on top of
its animations. Draw it once, on the starting sprite, and `assetcraft overlay`
makes it move with the body in every animation. It uses no GPU, and the
animations don't change. What it is doesn't matter: clothes, gear, dirt, damage,
team colors.

```bash
assetcraft overlay robot                                  # where its start.png is, to draw over
assetcraft overlay robot/vest --paint vest.png            # flat on the body
assetcraft overlay robot/hat --attach hat.png --at 64,30  # sits on one spot, and can stick out
assetcraft overlay robot/spark --point 78,50              # no art: where that spot is in each frame, as JSON
assetcraft overlay ship/flag --on hull --attach flag.png --at 40,12  # on a still picture instead, of any size
```

With `--on`, all three work on a still picture too, and on each stage of a damaged one.

What it can't do:

- **Take anything away.** A layer only adds, so a missing arm needs an animation of
  its own.
- **Show a side the starting sprite doesn't.** Where the body twists or is covered,
  what's painted on it can tear. It names those frames. Clothes and lettering show
  it far more than dirt or scratches. What's attached can slip there too, without
  a warning, so look at every frame of a twist.
- **Bend or swing what's attached.** It moves and turns as one stiff, flat piece.
- **Pass an arm in front of it.** What's attached is in front of the whole body, or
  with `--behind`, behind all of it.
- **Use half-clear pixels.** Add a glow or a fade in your code.
- **Follow other sprite sheets.** It follows what `assetcraft animate make` made. On one that
  you brought in, `--on` keeps it at the same place in every frame.
- **Keep up by itself.** There's one sheet for each animation, for that version of
  it. After a change, run `assetcraft overlay robot` again.

## Sequences

A sequence puts several things on one timeline, and makes one animation and one sheet
of them, for your code to load: sprites, animations, effects, sheets you have already, and loose parts that
are thrown, bounce and lie still. It's a short file that says what's in it, from
back to front, and from which frame to which. It uses no GPU, and takes a second or
two. What it shows doesn't matter: coins from a chest, a dropped hat, a crate that
breaks, a robot that falls apart.

```yaml
name: chest/spill
frames: 45
things:
  - {sprite: chest.png}
  - {sheet: coin.webp, frame: 16, loop: true, count: 9, at: [2, 14], pos: [[26, 38], 24], throw: {to: [-30, 94], high: [12, 34]}}
```

It places, throws and plays, and nothing else. For a body that moves, make an
animation first and put that in. The skill has every setting.

## Damage on something that stands still

`assetcraft damage` takes a finished sprite and draws nine stages of it, from whole to nearly
gone: soot, holes that open one by one and grow, and pieces missing from its edge. You choose
the color of the glow around the holes, whether it cracks, and whether it breaks open at all
or only gets marked. It also says where each hole is, so your code can put something there,
such as smoke. Another `--seed` breaks it in other places. It's all code, so it takes a second.

A character with animations gets its damage as an overlay, which you draw.

## Art from somewhere else

`assetcraft add` takes in a finished picture or sheet that you bought, drew or already had, exactly
as it is. You say how big a frame is and how long it's shown, and from then on it's like the
rest: on the canvas, in scenes, published, and in the same file for your code.

```bash
assetcraft add sign.png --name shop/sign
assetcraft add boom.webp --name effects/boom --type effect --frame 114x114 --ms 67 --origin 57,80
```

## Backgrounds, menus and music

Three commands finish what the models start. None of them makes anything up.

- **`assetcraft backdrop`** makes a wide picture run on into itself, so a layer can scroll
  forever, and shows you the layers going by at their own speeds.
- **`assetcraft ui`** turns one drawing of a button into normal, hover, pressed and
  disabled, and a button or a panel into one that stretches to any size. Only its corners
  stay as drawn, so a crack or a nail in the middle of an edge is lost.
- **`assetcraft loop`** finds two moments in a piece of music, or in rain or crickets, that
  sound alike, and joins them, so it plays round and round. It also writes a short file
  with only the join in it, for you to hear.

![One drawing of a button as four states, each stretched to three widths](images/buttons.webp)

## How loud sounds are

Every sound effect, spoken line and piece of music comes out equally loud, at -23 LUFS, the
level that European television uses. A model's own sounds can be over 30 dB apart, so
without this, the same volume in your project would mean something else for each file.

**It doesn't balance your sounds. You do, once, in your code:** a footstep at 0.3 and an
explosion at 1, say. Your agent can suggest the first numbers, and you change them by ear. Any
volume sliders you offer then work on top of that, and everything already sounds right.

```bash
assetcraft level art/*.mp3                           # how loud each one is, also sounds from elsewhere
assetcraft level .assetcraft/drafts/robot/boing-s2.mp3 --to -30 # a quieter copy, beside it
assetcraft sfx "..." --name robot/jump --level -30   # or make it like that. `off` leaves it as the model made it
```

- A sound effect is measured by its loudest moment, speech and music by all of it.
- A short, sharp sound, such as a click, can clip before it's as loud as the rest. It stays a
  little quieter then, and the command says so.
- An MP3's copy loses no quality. Its volume changes in steps of 1.5 dB, without encoding it
  again.
- It never changes a file you have.

## The look it keeps

- **Standard sizes.** Sprites and effects are squares of 16, 24, 32, 48, 64,
  96, 128, 192, 256, 384 or 512 pixels. Scenes are 320x180, 427x240 or 640x360.
  Buttons and panels are any size, since they stretch.
- **True pixels.** Every pixel is solid or empty, in the sprite's own colors.
  Finished sprites are never scaled or turned. Effects are the exception: some
  have a soft glow, which `--opts '{"light": 0}'` takes off.
- **Snappy movement.** Few drawings, with long holds on the wind-up and the hit.

[How the animation works](animation.md) says how, and what was tried first.
