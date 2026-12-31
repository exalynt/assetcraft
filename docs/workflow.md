# Working with your agent

This page follows one attack from the first request to the finished game asset: Wrecker's slam in
[the example](../examples/robot-fight/README.md). It also shows the commands your agent runs, which you can run yourself.

1. [Describe your project](#1-describe-your-project)
2. [Ask for something](#2-ask-for-something)
3. [Check it closely](#3-check-it-closely)
4. [Change only what's wrong](#4-change-only-whats-wrong)
5. [Add the rest and preview it](#5-add-the-rest-and-preview-it)
6. [Publish it](#6-publish-it)

![Wrecker as a still sprite, then slamming its fist down, then with the floor cracking under it](images/slam.webp)

## 1. Describe your project

> It's a one-on-one fight between two robots on a wet rooftop in a neon city. Punchy and a little funny, with sparks and no blood.

Your agent writes this down as short Markdown files in `.assetcraft/`, and reads them before it makes anything:

- **The project** holds what applies everywhere: the theme, look, colors, movement, sound and music, what to avoid, and where your code
  loads files from.
- **A collection** is any group that's useful to you, such as a level, a chapter, enemies or power-ups. It can add its own rules, and an
  object can be in several.
- **An object** is one character, place or screen. It lists its **assets**, and its **states**, which combine assets, such as a kick
  with its sound and sparks.
- **A scene** is a preview with any number of objects in it.

For example, an object:

```markdown
---
assetcraft: object
id: toad
name: Bog toad
description: A fat toad that blocks the path until it's fed.
collections: [collection:swamp, collection:enemies]
look: A fat green bog toad with gold eyes, a pale belly and short webbed feet.
assets:
  - id: idle
    type: animation
  - id: croak
    type: sfx
    description: Low and wet, half a second.
---
```

Tell your agent "the swamp should all be murky", and it adds that in the right place. You can also edit the files yourself.
[The file format](format.md) describes every field. **Commit these files** with your art.

```bash
assetcraft init "Bog and Ember"                     # start project.md
assetcraft list                                     # list every object with its assets and states
assetcraft list toad --find "deep croak"            # find an asset by any words
assetcraft show toad                                # the toad, with everything that applies to it
assetcraft validate                                 # check the files for mistakes
assetcraft rename object:toad object:bog-toad       # change an ID everywhere
assetcraft change object:toad '{look: Fatter.}'     # change a field
```

If your repository has several projects, run `assetcraft init --here` in each project's folder.

## 2. Ask for something

> Animate Wrecker slamming its fist on the ground.

Your agent reads the files that apply to Wrecker, then runs a command like this one. It takes about a minute:

```bash
assetcraft animate make .assetcraft/published/wrecker/wrecker.png --name wrecker/heavy --kind attack \
  --character "A hunched, rust-red scrapyard robot with one big red eye and a three-pronged steel claw on its front arm" \
  --does "It raises its claw arm high above its head and holds it there, then smashes it down onto the ground on the right, then straightens up"
```

The result is a draft in `.assetcraft/drafts/wrecker/`: `heavy.webp` is a preview, and `heavy-sheet.webp` is the sprite sheet. Git ignores
drafts and your game doesn't load them, so you can experiment freely.

## 3. Check it closely

The model draws more frames than an animation needs. assetcraft keeps a few, and holds the wind-up and the hit for longer. Your agent
checks all of them on one page, with the kept ones marked in red:

![25 numbered frames of the first slam, with 12 marked as kept. From frame 3 on, the claw is much larger than at the start](images/frames.webp)

From frame 3 on, the claw is about twice its original size. In motion, you may only notice that something looks wrong. Describe it in your
own words:

> The claw doubles in size as it swings.

Your agent can also use [`assetcraft look`](checking.md#assetcraft-look), which puts every version in one enlarged picture with numbered
frames. For a state, it also compares each sound's loudest moment with the hit:

```bash
assetcraft look wrecker/heavy              # the draft beside the published version
assetcraft look wrecker/heavy-attack       # the state, moment by moment
```

Your agent only sees still frames and can't hear, so you're the judge of how something moves and sounds.

## 4. Change only what's wrong

The claw is wrong in most of the clip, so your agent makes a new one. It describes the hand more clearly, and keeps the same sprite, size
and seed. This takes about a minute on the GPU:

```bash
assetcraft animate again wrecker/heavy \
  --character "A hunched, rust-red scrapyard robot with one big red eye and a small, blunt, clenched steel fist on its front arm" \
  --does "It raises its front arm up high above its head and holds it there, then smashes its fist straight down onto the ground in front of it on the right, then straightens up. Its front hand stays a small, blunt, closed fist of the same size the whole time"
```

![Four drawings before and after: the claw no longer grows as it swings](images/claw.webp)

If the movement is right and only the timing is wrong, you don't need a new clip:

> Hold the fist up a bit longer.

```bash
assetcraft animate retime wrecker/heavy --keep 0:1,3:2,4:2,7:2,9:10,11:1,13:8,14:3,15:2,16:2,18:2,24:2
```

The number after each frame is how long it's shown, in steps of 31 ms. Here, frame 9 went from 7 steps to 10. Retiming takes seconds and
needs no GPU.

The right fix depends on the problem:

| Problem | Fix | GPU |
| --- | --- | --- |
| Too fast, too slow, or a hold on the wrong pose | Retime the same clip: `animate retime` | no |
| A broken frame | Drop or replace it: `animate retime` | no |
| A few wrong pixels in an animation | Fix them by hand, in [Aseprite](aseprite.md) if you have it: `animate touchup` | no |
| The wrong movement, or a part that changes shape | Make a new clip from a clearer description: `animate again` | yes |
| A few wrong pixels in a still picture | Fix them by hand, before you animate it: `touchup` | no |
| One wrong part of a still picture | Redraw only that part: [`remake`](publishing.md#change-a-published-picture), then `pixelate --like` | yes |
| A sound that doesn't fit | Make a few more to choose from: `sfx -n 4` | yes |

## 5. Add the rest and preview it

> Make the floor crack where it lands, with a huge metal sound.

```bash
assetcraft effect preview impacts/ground-slam --name wrecker/slam
assetcraft sfx "one huge heavy iron fist slams into the ground at once, deep metal boom with cracking concrete" --name wrecker/heavy-sound -d 2 -n 6
```

Your agent then combines the three as a state of Wrecker called *heavy attack*, with the cracks timed to the hit and placed under the
fist. Play it with sound, alone or in the fight:

```bash
assetcraft canvas --state wrecker/heavy-attack
assetcraft canvas --scene fight
```

If the crash comes a moment late, drag it to the right frame in [the editor](canvas.md#the-editor).

## 6. Publish it

[`assetcraft left`](checking.md#assetcraft-left) lists the remaining work for the project, or for one object, state or scene:

```bash
assetcraft left scene:fight
```

Look at the drafts on the canvas, beside the version your game has now, and tell your agent which you want:

> I like the fifth sound. Publish the slam.

Publishing copies the asset to where your game loads it, and deletes the other versions. You can still change it a month later, on
another computer, because git also has what it was made from:

> Make the slam a bit faster.

See [Publishing](publishing.md) for the details, and [In your game](in-your-game.md) for loading it in your code.

## When you don't know what it needs

Use `/assetcraft-recommend` with a sprite's name or a description. In an agent without slash commands, say "use assetcraft-recommend".
Your agent suggests a numbered list of animations, effects, damage, sounds and more. Nothing is made until you pick.

```text
/assetcraft-recommend troll
/assetcraft-recommend a bog toad that swallows coins
/assetcraft-recommend troll. He's slow, never runs, and needs two more attacks
/assetcraft-recommend troll, fresh
```

The suggestions match the size and style of your art, and what you say takes priority over what the project does now. Add `fresh` to
ignore the current project's behavior altogether. Your picks are saved in the object's file, so a later session can continue from there.

## More to ask for

- "Draw a troll shopkeeper, 96 pixels tall."
- "Make the hit slower, and add dust when it lands."
- "Put this hat on the wrecker, in all of its animations."
- "Give him a gruff voice and three greetings."
- "Make a title screen: drifting layers, a start button, and slow music that loops."
- "Show me the two of them fighting on the rooftop, with the sounds."
- "Everything in the swamp should look murky, and nothing is metal."

## Commands to run yourself

Every command has `--help`.

```bash
# Pictures
assetcraft image "pixel art sprite, a small blue robot, plain flat green background, no text" --name robot/idea
assetcraft pixelate .assetcraft/drafts/robot/idea-s1.png -o .assetcraft/drafts/robot/robot.png --size 128 --tall 80 --transparent model
assetcraft pixelate .assetcraft/drafts/guide/face-s2.png -o .assetcraft/drafts/guide/portrait.png --size 192 --transparent model \
  --crop 0,0,1024,880                              # only that box: a bust cut off straight, on the frame's bottom edge
assetcraft remake robot/robot                      # bring back a published sprite's large picture, to change part of it
assetcraft touchup robot/robot                     # fix a finished picture by hand
assetcraft damage .assetcraft/drafts/crate/crate.png --name crate/damaged
assetcraft ui button .assetcraft/drafts/menu/button-drawing.png --name menu/button
assetcraft backdrop repeat .assetcraft/drafts/swamp/hills-s1.png

# Animations and effects
assetcraft animate make .assetcraft/drafts/robot/robot.png --name robot/jump --kind action \
  --character "A small blue robot with two arms and short metal legs" \
  --does "It crouches down low, jumps straight up high into the air, then lands back on its feet"
assetcraft animate fx robot/jump impacts/blunt-hit --at 18 --pos 64,120
assetcraft overlay robot/hat --attach hat.png --at 64,30
assetcraft effect preview status/frozen --on .assetcraft/drafts/robot/robot.png --name robot/frozen
assetcraft effect new robot/sparks                 # write your own, when none of the 244 fits
assetcraft parts cut robot.yaml --only arm
assetcraft sequence robot-drops-arm.yaml

# Sound
assetcraft sfx "springy boing, then a light metal landing" --name robot/jump-sound -d 1.5
assetcraft filter .assetcraft/drafts/robot/jump-sound-s1.mp3 --filter 'reverb room=0.8'
assetcraft cut .assetcraft/drafts/robot/jump-sound-s1.mp3 --from 120 --to 900
assetcraft loop .assetcraft/drafts/swamp/theme-s1.mp3
assetcraft level .assetcraft/drafts/swamp/*.mp3

# Scenes
assetcraft scene preview rooftop-fight
```
