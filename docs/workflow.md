# Working with your agent

You say what you want, your agent makes it, and you say what to change. This page follows one attack from the first sentence to the
game: Wrecker's slam in [the example](../examples/robot-fight/README.md). The commands your agent runs are here too, and you can run
any of them yourself.

1. [Say what your project is](#1-say-what-your-project-is)
2. [Ask for something](#2-ask-for-something)
3. [Look at it closely](#3-look-at-it-closely)
4. [Change only what's wrong](#4-change-only-whats-wrong)
5. [Add the rest, and see it together](#5-add-the-rest-and-see-it-together)
6. [Publish it, and go on later](#6-publish-it-and-go-on-later)

![Wrecker as a still sprite, then slamming its claw down, then with the floor cracking under it](images/slam.webp)

## 1. Say what your project is

> It's a one-on-one fight between two robots on a wet rooftop in a neon city. Punchy and a little funny, with sparks and no blood.

Short Markdown files in `.assetcraft/` say what your project's art and sound are, and your
agent reads them before it makes anything:

- **The project** is what's true of all of it: its theme, look, colors, movement, sound and music,
  what to stay away from, and where your code loads things from.
- **A collection** is any part of it you think in: a level, a chapter, enemies, power-ups. It can
  add to what the project says, and an object can be in several.
- **An object** is one character, place or screen, with its **assets**: what each is, and
  how it should look, move or sound. Its **states** say how those go together, such as
  a kick with its sound and its spark.
- **A scene** is a preview of some part of the project, with any number of objects in it.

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

```bash
assetcraft init "Bog and Ember"     # start project.md, for you or your agent to fill in. In a repository with several projects, add --here in each one's folder
assetcraft list                     # every object with its assets and states. --collection, --type and --status narrow it down
assetcraft show toad                # the toad, with all it has to fit
assetcraft validate                 # what's wrong in the files, such as a name that nothing has
assetcraft rename object:toad object:bog-toad
assetcraft change object:toad '{look: Fatter.}'     # some fields, and the rest of the file stays as it is. `new` starts one
```

Tell your agent "the swamp should all be murky", and it writes that down where it belongs.
You can edit the files yourself too, and keep them in any folders you like: what counts is
in the file, not where it is. [The file format](format.md) has every field. **Commit
them** with your art.

## 2. Ask for something

> Animate Wrecker slamming its claw on the ground.

Your agent reads what the project, its collections and Wrecker's doc say, and then runs something like this. It takes about a minute:

```bash
assetcraft animate make .assetcraft/published/wrecker/wrecker.png --name wrecker/heavy --kind attack \
  --character "A hunched, rust-red scrapyard robot with one big red eye and a three-pronged steel claw" \
  --does "It heaves its claw high overhead, holds it, then slams it down on the ground to the right, and straightens up"
```

What comes out is a draft, in `.assetcraft/drafts/wrecker/`: `heavy.webp` to watch, and `heavy-sheet.webp`, its sprite sheet. Git ignores drafts,
and your game doesn't load them, so nothing is at stake yet.

## 3. Look at it closely

The model draws more frames than the animation needs, and assetcraft keeps few of them, with long holds on the wind-up and the hit. Your
agent looks at all of them on one page, with the ones that are kept in red:

![25 numbered frames of the slam, with 12 marked as kept. In 16 and 17 there's a second claw between Wrecker's legs](images/frames.webp)

In 16 and 17, a second claw hangs between Wrecker's legs. In motion that's a flicker you may only half notice. Say what you see, in your own words, and your
agent finds the frames:

> Something's off right after the hit, as if it had three claws.

Your agent has a command for looking, too. [`assetcraft look`](checking.md#assetcraft-look) puts every version of something in one enlarged picture, with each frame's number and the hit
marked. For a state, it also says when each sound is loudest beside the hit, and how to put that right:

```bash
assetcraft look wrecker/heavy              # the draft beside what's published
assetcraft look wrecker/heavy-attack       # moment by moment, with when its sounds are loudest
```

Still, it only sees still frames, and it can't hear. So how something moves and sounds is for you to judge.

## 4. Change only what's wrong

Frame 15 has no second claw, so your agent keeps that one instead of 16 and 17. The number after each frame is how long it's shown, in steps of
31 ms:

```bash
assetcraft animate retime wrecker/heavy --keep 0:2,3:3,4:3,7:3,9:9,11:2,13:9,14:4,15:4,18:4,24:4
```

![Four drawings before and after: the second claw is gone](images/claw.webp)

That takes seconds and no GPU, and everything that was right stays as it was. What to change depends on what's wrong:

| What's wrong | What your agent does | GPU |
| --- | --- | --- |
| Too fast, too slow, or a hold on the wrong pose | Times the same clip another way: `animate retime` | no |
| A broken frame | Drops it, or keeps another: `animate retime` | no |
| A few wrong pixels | Fixes them, in [Aseprite](aseprite.md) if you have it: `animate touchup` | no |
| The wrong movement | Makes a new clip from clearer words: `animate again` | yes |
| A sound that doesn't fit | Makes a few more to choose from: `sfx -n 4` | yes |

## 5. Add the rest, and see it together

> Make the floor crack where it lands, with a huge metal sound.

```bash
assetcraft effect preview impacts/ground-slam --name wrecker/slam
assetcraft sfx "one huge heavy iron claw slams into the ground at once, deep metal boom with cracking concrete" --name wrecker/heavy-sound -d 2 -n 6
```

Your agent then puts the three together as a state of Wrecker's, *heavy attack*: the cracks come on at the hit, where the claw lands. Watch it
with its sound, alone or in the fight:

```bash
assetcraft canvas --state wrecker/heavy-attack
assetcraft canvas --scene fight
```

If the crash comes a moment late, drag it. [The canvas, the editor and scenes](canvas.md) shows how.

## 6. Publish it, and go on later

[`assetcraft left`](checking.md#assetcraft-left) says what's still to do for the project, or for one object, state or scene: which versions to pick from, and what's ready to
publish. It changes nothing.

```bash
assetcraft left scene:fight
```

![The review: the slam as it is now beside the new one, and three versions of its sound to pick from](images/review.webp)

> I like the fifth sound. Publish the slam.

You can say so, or press *Review* on the canvas, which has each draft beside what your game has now. Publishing copies it to where your
game loads it, and deletes the other versions. It isn't final:

> Make the slam hit harder. Hold the claw up a bit longer.

A month later, on another computer, that's the same step as before, since what it was made from is in git with it.
[Publishing](publishing.md) has the details, and [In your game](in-your-game.md) how your code loads it.

## When you don't know what it needs

Type `/assetcraft-recommend` with a sprite's name or a description, or in an agent
without slash commands, say "use assetcraft-recommend" with it. Your agent looks at
the sprite and the project, and gives you a numbered list: animations, effects, damage,
sounds and so on, each described in full. Nothing is made until you pick.

```text
/assetcraft-recommend troll
/assetcraft-recommend a bog toad that swallows coins
/assetcraft-recommend troll. He's slow, never runs, and needs two more attacks
/assetcraft-recommend troll, fresh
```

What you say comes first. What the project does now is only a source of ideas, so one
that isn't finished doesn't hold it back, and `fresh` leaves that out altogether. It
always matches the size and style of the art you have. Your picks are written in the
object's doc, as [above](#1-say-what-your-project-is), so a later session can go on from there.

## More to ask for

- "What should the wrecker have? He walks, never flies, and needs two more attacks."
- "Draw a troll shopkeeper, 96 pixels tall."
- "Animate the wrecker smashing its ball on the ground."
- "Make the hit slower, and add dust when it lands."
- "Put this hat on the wrecker, in all of its animations."
- "Give him a gruff voice and three greetings."
- "Make a title screen: drifting layers, a start button, and slow music that loops."
- "Show me the two of them fighting on the rooftop, with the sounds."
- "Everything in the swamp should look murky, and nothing is metal."
- "I like the second one, use that." Or, a month later: "Make his smash faster."

Or run the command. Each has its own `--help`:

```bash
assetcraft image "pixel art sprite, a small blue robot, plain flat green background, no text" --name robot/idea
assetcraft pixelate .assetcraft/drafts/robot/idea-s1.png -o .assetcraft/drafts/robot/robot.png --size 128 --tall 80 --transparent model
assetcraft animate make .assetcraft/drafts/robot/robot.png --name robot/jump --kind action \
  --character "A small blue robot with two arms and short metal legs" \
  --does "It crouches down low, jumps straight up high into the air, then lands back on its feet"
assetcraft animate fx robot/jump impacts/blunt-hit --at 18 --pos 64,120
assetcraft overlay robot/hat --attach hat.png --at 64,30
assetcraft effect preview status/frozen --on .assetcraft/drafts/robot/robot.png --name robot/frozen
assetcraft effect new robot/sparks                                  # one of the project's own, when none of the 244 fits
assetcraft parts cut robot.yaml --only arm
assetcraft sequence robot-drops-arm.yaml
assetcraft backdrop repeat .assetcraft/drafts/swamp/hills-s1.png
assetcraft ui button .assetcraft/drafts/menu/button-drawing.png --name menu/button
assetcraft damage .assetcraft/drafts/crate/crate.png --name crate/damaged
assetcraft loop .assetcraft/drafts/swamp/theme-s1.mp3
assetcraft level .assetcraft/drafts/swamp/*.mp3
assetcraft scene preview rooftop-fight
assetcraft sfx "springy boing, then a light metal landing" --name robot/jump-sound -d 1.5
```
