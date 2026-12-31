---
name: assetcraft-recommend
description: Recommend which art and sound a character, object, place or screen of a game or any other project should have, from a description or a sprite it already has - animations, attacks, effects, damage, ways to be destroyed, sounds, voice and music, each described in full and ready to make - then make the ones the user picks with the other assetcraft skills. Use when the user asks what something needs, wants ideas, suggestions, recommendations or a full set of assets for it, or wants a plan for its assets or to go on with one. When they already said exactly what to make, use the skill that makes it. To write down a theme, a look or how assets are grouped, use assetcraft-organize.
---

# Recommending assets

A description or a sprite goes in, and a numbered list of described assets comes out. The user picks, and then the other assetcraft skills make them.

```text
/assetcraft-recommend troll                          a sprite the project has, or one of its objects
/assetcraft-recommend a bog toad that swallows coins
/assetcraft-recommend troll. He's slow, never runs, and needs two more attacks
/assetcraft-recommend troll, fresh                   without how the project works now
/assetcraft-recommend collection:swamp               a collection, or the whole project: what all of it shares, and still needs
```

That's how it's asked for in an agent with slash commands. In another, the user says "use assetcraft-recommend for the troll", and it's the same.

**Never make anything before the user has picked.** Looking and recommending use no GPU.

## Showing the user: always on the canvas

**Whatever you show the user goes on the canvas, on a board of its own, with the link to that board**, whether it's published, a draft or only an idea being tried: every option of a picture, an animation, an effect or a sound, and the states and scenes they're in. The canvas has boards as a browser has tabs, and the user's own are never changed.

- **Never ask the user to look at, listen to, compare, pick, review or approve anything without the link to the board that has it.** Saying what you made, or giving paths to its files, is never instead of that link: a file shows one version alone, and the board shows them all together, where the user can change them. That goes for every message that waits on the user, after the first round and after the tenth.
- **Before you ask, run `assetcraft link` with all that you're asking about, on the board you're working on with the user**, such as `assetcraft link troll/idle troll/roar --board "Troll idle options"`, and give the link it prints. Every option goes on the same board, in one link: never a link for each. Each round goes on the same board, by the same name. An asset that's on it already has its new versions there by itself, and running `link` with it again changes nothing. Start another board for something else.
- **Give the link first, as a markdown link that says what's on the board**, such as `[the troll's idle options on the canvas](http://127.0.0.1:4747/#board:troll-idle-options)`, then what to look at there and what you're asking, and the files only after that, if at all. Never put a link together yourself, since the address isn't always the same.
- **The canvas only shows things: the user picks by telling you**, such as which versions to keep, which to throw away and what to try again. Publish and throw away only what they said, as `assetcraft-publish` says.
- **Call each version by its label**, as the board and `assetcraft show` have it, such as B or "big ears", and never by its seed, its file or where it is on the board. A new one is called a letter. Once you've looked at it, call it what makes it different, in a few words: `assetcraft label troll/idle@B "big ears"`. The user can rename one on the board too, so read the labels again with `assetcraft show` before you go on. `publish`, `clean`, `link` and `look` take one as `"<object>/<asset>@<label>"`, and the others take its file, which `assetcraft show` has beside its label.
- Each command that makes a version, and `assetcraft look`, end with the link to the board that has it, or with the `assetcraft link` that puts it on one. Run that, and give the link.
- **When the canvas isn't running, `link` starts it**, opened at that board in the user's browser. When it's running, the board opens beside the user's others, with a dot on its tab. Never run `assetcraft canvas` yourself, and never stop it: it stops by itself an hour after nobody has it open. When `link` says it wasn't started, give the user the command it says opens it.

## What counts most

1. **What the user says.** It wins over the project, without debate. "He never flies" takes flying off the list, with everything that goes with it, such as rockets and their sound.
2. **Facts about the art**: the size of a pixel, frame sizes, the style, the colors, which way things face, and what's already made. Always look these up and keep to them, so that what's new fits in. The same goes for what the project and its collections say.
3. **How the project works now**: how it moves, what it does, which moments have a sound. It's where ideas come from, and never a limit. A project in the making shows what's been built so far, not what's wanted.
   - Never leave an idea out because there's no code for it. Say `needs code` beside it.
   - Never call what the user asked for a mistake because the project does it differently.
   - Always suggest some things the project doesn't have.

With "fresh", "ignore the project" or the like, leave out the third. The second still counts, and so do the world it's set in and who it's for.

## A whole collection, or the whole project

Asked about a collection or the project rather than one object, run `assetcraft show collection:<id>` or `assetcraft show project`, and look at all that's in it. If there isn't one yet, or it says little, draft it first as `assetcraft-organize` says. Then recommend as below: what all of it shares, such as music, ambience, backdrops, common sounds and effects, and which objects it still lacks, one line each. What it shares belongs to an object of its own, such as `swamp`. Each of the others gets a list of its own when its turn comes.

## The steps

1. **Run `assetcraft show <object>`.** It says what the project, its collections and its own doc say it has to fit, and which of its assets are published, are drafts, or are neither. When it has many, only some are printed, with how many there are of each type: `assetcraft list toad --type voice --all` has all of one type. What's written there still holds. If the user wants to go on with what's written down and not published yet, go to "Making them".
2. **Look at the sprite**: `assetcraft look <object>` has one frame of each of its assets, enlarged, and `assetcraft look <object>/<asset>` every frame. Open a picture that isn't one of them as it is. Get its real size from the file. Note the parts it really has, and which side each is on, so that no movement uses a head or a hand it doesn't have. If it's a sheet, work out the size of a frame from the project's code, and say what each row shows. Choose the frame to start animations from: standing, whole, nothing in front of it, and not in the middle of a movement the user doesn't want. Write it down as `--crop x,y,w,h`. With no sprite yet, drawing one is item 1, and there's no crop. Take its frame size, pixel size and the way it faces from the things most like it in the project, and say which.
3. **Look at the project**, as far as it helps:
   - its README and design notes, for what the project is, who it's for and what it has to feel like
   - where the code uses this object, and the list of moments that play an animation or a sound
   - one or two things like it, for what they have and how big they are
   - the effects and sounds it already has, which may only need using. `assetcraft effect list <word>` makes nothing, so run it now and name real ones
   - `assetcraft list`, or `assetcraft list toad` for one object, with `--all` when it says that more aren't shown, for what's been made and the names to use. Say in one short line above the list what's made already, as theirs to keep or make again. None of it goes in the list, so the numbers are all for something new
4. **Recommend**, as below. Ask a question first only if the answer would change most of the list. Otherwise choose, and say what you took for granted.
5. **Stop, and let the user pick.**
6. **Write down what they picked**, then make them.

## What to think of

Go through what applies, and leave out what doesn't. Aim for about 12 items, and no more than 15.

| For | Think of |
| --- | --- |
| A character or an enemy | standing, how it moves, how it arrives, each attack (wind-up, hit, effect, sound), being hit, damage that shows, how it's beaten, a win or a taunt, something only this one would do |
| An object | still, being used or opened, being hit, breaking, empty or used up, being picked up |
| A place | the background, what moves in it, weather, ambience, music, things to stand in it |
| A title screen or a menu | a backdrop, in layers if it moves, the title, one button and one panel for all of it, a shine on the main one, music, sounds for hover, press and back, how it goes over into what comes next |
| How it all comes together | a state for each thing that an object does, with its sound and its effect, and a scene or two once there's enough to show: a fight, an arrival, damage building up to the end, a screen as the player sees it |
| A whole collection or project | music for each kind of moment (title, playing, danger, shop, a win, a loss), ambience, backdrops, sounds and effects that all of it uses, what's missing from it |

- **Start from who it is.** A slow, heavy brute and a nervous thief don't get the same walk, hits or sounds. At least one idea should fit nothing else in the project.
- **Think of each moment whole.** An attack is a movement, perhaps an effect, and a sound. Number them apart, so each can be picked, and say which belong together.
- **Give its sounds one source**: two or three sentences on what it's made of, what drives it, its mood, and what it must not sound like. Every sound is then described as coming from that.
- **Keep to what suits the players.** For children, no blood, gore or full-screen flashes.

## Describing each one

Write what the skill that makes it needs, so it can go straight into the command.

| What | Made by | Describe |
| --- | --- | --- |
| A picture | `assetcraft-pixel-generation` | what it looks like, its pose, which way it faces, how tall, the frame size |
| An animation | `assetcraft-pixel-animation` | one movement, from start to end: getting ready, doing it, and back. Where each thing goes, no fire, smoke or steam, which are effects, what must stay in every frame, its kind (`attack`, `action`, `change`, `loop`), the frame size: the smallest standard square with room for the widest swing (32, 48, 64, 96, 128, 192 or 256) |
| An effect | `assetcraft-pixel-effects` | what it looks like, on which moment, where, in front or behind, how it ends, and the closest one in `assetcraft effect list <word>`, or that it's a new one, written in code, when none comes near |
| A background in layers | `assetcraft-pixel-generation`, with `assetcraft backdrop` | each layer from far to near: what's in it, how high it reaches, how fast it goes by |
| A button, a panel, a title's shine | `assetcraft-pixel-ui` | what it's made of, its outline, where the light comes from, how tall it is. Its states come by themselves |
| Something worn, dirt, damage, on a character with animations | `assetcraft overlay` | what it looks like, where it sits, how many stages |
| Damage on something that stands still, or that the code moves as a whole | `assetcraft damage`, in `assetcraft-pixel-generation` | the color that its holes glow in, whether it cracks, whether it breaks open or is only marked, and which effects go on its holes |
| A machine, an animal, a door or anything else whose parts turn, slide or stretch, exactly, without Wan | a rig with bones, in `assetcraft-pixel-animation`, made with `assetcraft draw` | which parts move, what each turns about and follows, the poses in order with how long each is held, which damage or paint goes over it, and which points the code needs, such as where a cable is held |
| Several things at once, falling apart | `assetcraft sequence`, with `assetcraft parts cut` | what happens in order, which parts come off, how they fly, turn or drift, what glows, how it ends, how long |
| Another color of something there is, a lighter or darker one, an outline | `assetcraft recolor`, in `assetcraft-pixel-code` | which colors become which, or the ramp, and which colors stay |
| Anything drawn by numbers that no command makes | `assetcraft-pixel-code` | what it's made from, what changes from frame to frame, and the frame size |
| An animation with its own sound and effects, as one thing | `assetcraft-organize` | which piece leads, when each of the others comes on, and where. It's a state of the object, for the canvas and the scenes, and makes nothing for the project |
| A thing that floats, rocks, swings or turns as a whole, or part of one, such as a lamp, a turret or a clock's hand | `assetcraft-organize` | the still picture of each part that moves by itself, what it turns around, how far it goes and how slowly. No animation is needed |
| Several of the project's things together, to look at: a mock fight, a screen, a level's start | `assetcraft-scenes` | who's in it and where, what they do in order, how long, and which assets it uses. It makes nothing for the project |
| A sound | `assetcraft-sound-effects` | what makes it, what it does in order, how it ends, its length, 1 s or more |
| Variations of a sound that's heard over and over, such as a footstep | `assetcraft-sound-effects` | which sound, and how many. Only so that it isn't the same each time, never to have a new sound fit the others |
| Spoken lines | `assetcraft-sound-voices` | the voice, and the words. A robot, a droid, a ghost or a giant is a plain voice in its manner, such as deep and deadpan, through filters that its voice keeps: say which |
| A sound, a line or music as it's heard somewhere, such as over a radio, through a wall or in a cave | `assetcraft filter`, in `assetcraft-sound-effects` | which sounds, and where they're heard. Each one that's heard there goes through the same filters |
| A part of a sound, a line or music there is, such as one word, or a hit without the silence before it | `assetcraft cut`, in `assetcraft-sound-effects` | which sound, and what of it is kept |
| Beeps, whirs, clicks or a hum in one file with a line or a sound, such as a droid's beeps between its words | a `layer` filter, in `assetcraft-sound-voices` | the sound to layer, made and published first, or a tone, and where it goes: under all of it, before, after, or in its pauses. When it goes with an animation, a state is better |
| Music | `assetcraft-sound-music` | where it plays, the style, the instruments, the mood, its tempo, its length, and whether it loops |

What's needed around that makes nothing itself:

| For | Run |
| --- | --- |
| Seeing an asset, a state, a scene or a whole object yourself | `assetcraft look <what>` |
| Showing the user any of those on a board of the canvas, with one link to the board, which starts it when it isn't running | `assetcraft link <what> <what> ... --board <name>` |
| What's left until an object, a scene or all of it is a finished set | `assetcraft left <what>` |
| How loud the project's sounds are beside each other | `assetcraft balance`, as `assetcraft-sound-effects` says |
| Changing one part of a published picture, and leaving the rest as it is | `assetcraft remake <object>/<asset>`, then as `assetcraft-pixel-generation` says |
| Fixing a few pixels of a still picture by hand | `assetcraft touchup <object>/<asset>` |

What's in the project already and needs changing, rather than making, is changed from how it was published: see `assetcraft-publish`. When only where or when something comes on is off, the asset is fine: that's in its state, which `assetcraft-organize` tunes.

Don't recommend what these can't do, or what isn't needed:

- **Mirrored copies.** The code flips the sprite as it draws it.
- **The same character drawn again** with other clothes, gear or damage. That's an overlay, on all of its animations at once.
- **A fall or a break where the parts come off in the animation itself.** Cut them off first, animate the rest, and put them together in a sequence.
- **Several movements in one animation.** Any past the first two or so get dropped. Make two items of it.
- **Anything see-through, glowing or blurred** in a picture, an animation or an overlay. Their pixels are solid or empty. A ghost is drawn in solid pale colors, and the code can make it see-through. A glow is an effect, with `light: true` in its entry, or the code's.
- **Each state of a button, or a button for each word.** One drawing gives all of its states and sizes, and the code writes the words.
- **A louder or quieter version of a sound.** All of them are made equally loud, and `assetcraft balance` says how loud each is beside the others.
- **The same tune in several versions.** The model can't play one again. Tracks can share their instruments.
- **A scene in place of something the project loads.** A scene is only for looking at. What the project plays as one animation is a sequence.
- **A paid or cloud service.** All of it runs on the user's own computers.

## The list

Short enough to pick from in a minute. Start with one or two sentences on who it is, what you took for granted, the frame the animations start from, and the one source of its sounds. Then three groups, with the numbers running on through all of them: **Needed**, **Worth adding**, **Optional**. For each:

- its number, its name, and one to three sentences that describe it
- its length or size, when it matters
- where it comes from: **you asked**, for what they named or wanted more of, **in the project now** or **new idea**
- `with 1`, when it belongs to another item
- `needs code`, when the project has no moment for it yet, or `have it`, when an effect or a sound the project has will do

```text
A fat, patient bog toad who sits still until coins come near. I took it that he faces
right and never leaves his puddle. Animations start from his sitting pose (--crop 0,0,64,64).
His sounds are wet, slow and heavy: all mud, skin and air, never cute.

NEEDED
1. Tongue grab (attack, 96x96) · you asked · needs code
   He leans back and holds it, then his long pink tongue shoots straight out to the right
   and snaps back into his mouth, and he sits as before.
2. Tongue grab sound (about 1 s), with 1 · you asked · needs code
   A wet, stretchy slap, a quick slurp back, then one fat gulp.
3. Sitting (loop, 96x96) · in the project now
   ...

WORTH ADDING
5. Coin belly (overlay, 3 stages) · new idea · needs code
   His belly shows more and more coin-shaped bumps as he swallows them.
```

End by asking which to make, with an example of an answer: "all of Needed, and 5, but no tongue sound". Don't ask again about what they've already said. Where the project does it differently now, say so in one line, as settled: "He flies in now. That's off the list, and his arrival needs code."

## Writing it down

Once they've picked, write it in the object's doc, as `assetcraft-organize` describes, for this session or a later one. It has to make sense to someone who hasn't seen the conversation. If it has none, start `.assetcraft/objects/<id>.md`.

```markdown
---
assetcraft: object
id: toad
name: Bog toad
description: A fat, patient toad who sits still until coins come near.
collections: [collection:swamp]
look: A fat green bog toad with gold eyes, a pale belly and short webbed feet.
sound: Wet, slow and heavy, all mud, skin and air. Never cute, no words.
never: He never jumps. No sound for sitting still.
assets:
  - id: grab
    type: animation
    description: 96x96, an attack. He leans back and holds it, then his long pink tongue shoots straight out to the right and snaps back.
  - id: grab-hit
    type: sfx
    description: 1 s. A wet, stretchy slap, a quick slurp back, then one fat gulp.
    with: object:toad#grab
---

Animations start from `art/toad.webp`, `--crop 0,0,64,64`, facing right.
```

- **`look`** is the `--character` for every animation, in the same words each time.
- **`never`** has what the user ruled out for good, in their words, so it isn't suggested again. What they say about the whole project or a whole level goes in the project's doc or the collection's.
- **`assets`** has what they picked, in the order to make it. Give each a name of its own. Leave out what they didn't pick. Change a description when they change their mind, and take out what they drop.
- Run `assetcraft validate` after it. `assetcraft list --status "not published"` has what's left. If others work on the project too, somebody may have drafts of those: ask the user before making one.

## Making them

Use the skill in the table for each item, and follow it: this one only says what to make, and in which order. Picking an effect, an overlay or a sequence from the list counts as asking for it.

1. **The sprite**, if there's none, or the first layer, button or panel, which the others take their colors from. The user approves it before anything is made from it.
2. **Animations**, one at a time, showing each as it's done. Those that others build on come first.
3. **Effects, overlays and sequences**, once the animation they go with is approved, since they follow its frames. A sequence with no animation in it can come sooner.
4. **Sounds** don't wait for anything, so make them while the user looks at something else, but never two jobs at once, and all of one kind together, such as every effect and then every line, since ComfyUI loads another model each time the kind changes. Two or three versions of each.
5. **See it together**: once there are a few, give the user the link to the object on the canvas, `assetcraft link <object> --board "<object>"`, which shows all of it beside what the project has. When two or more of them belong to one moment, such as an attack, its hit and its sound, offer to put them together as a state of the object, with `assetcraft-organize`: that's the best way to judge timing, size and volume. Add the `cues` it needs to the attacks' entries. For several objects together, offer a scene, with `assetcraft-scenes`.

Check `assetcraft status` before the first one. Nothing is published before they approve it, with `assetcraft-publish`, and none of the code marked `needs code` gets written, until the user says so.
