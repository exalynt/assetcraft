---
name: assetcraft-recommend
description: Recommend which art and sound a game's character, object or place should have, from a description or a sprite it already has - animations, attacks, effects, damage, ways to be destroyed, sounds, voice and music, each described in full and ready to make - then make the ones the user picks with the other assetcraft skills. Also writes down the theme, look and sound that a group of assets shares, as a collection (.assetcraft/collections/). Use when the user asks what something needs, wants ideas, suggestions, recommendations or a full set of assets for it, wants a plan for its assets or to go on with one (plan.md), or wants several assets to share a style or theme. When they already said exactly what to make, use the skill that makes it.
---

# Recommending assets

A description or a sprite goes in, and a numbered list of described assets comes out. The user picks, and then the other assetcraft skills make them.

```text
/assetcraft-recommend troll                          a sprite the game has, or a thing in .assets/
/assetcraft-recommend a bog toad that swallows coins
/assetcraft-recommend troll. He's slow, never runs, and needs two more attacks
/assetcraft-recommend troll, fresh                   without how the game works now
/assetcraft-recommend swamp                          a collection: what a whole group shares, and still needs
```

That's how it's asked for in an agent with slash commands. In another, the user says "use assetcraft-recommend for the troll", and it's the same.

**Never make anything before the user has picked.** Looking and recommending use no GPU.

## What counts most

1. **What the user says.** It wins over the game, without debate. "He never flies" takes flying off the list, with everything that goes with it, such as rockets and their sound.
2. **Facts about the art**: the size of a pixel, frame sizes, the style, the colors, which way things face, and what's already made. Always look these up and keep to them, so that what's new fits in. The same goes for the collection it belongs to, as below.
3. **How the game works now**: how it moves, what it does, which moments have a sound. It's where ideas come from, and never a limit. A game in the making shows what's been built so far, not what's wanted.
   - Never leave an idea out because there's no code for it. Say `needs code` beside it.
   - Never call what the user asked for a mistake because the game does it differently.
   - Always suggest some things the game doesn't have.

With "fresh", "ignore the game" or the like, leave out the third. The second still counts, and so do the world it's set in and who plays it.

## Collections

A collection is a group of assets that belong together: the swamp and what lives in it, all of the menus, the coins and gems that several games share. `.assetcraft/collections/<name>.md`, at the root of the game's repository, says what its theme is, and how it looks, moves and sounds, so that what's made next fits in. Every assetcraft skill reads it first.

```markdown
# Swamp
Covers: the creatures, places and music of the swamp levels, `art/swamp/`
Theme: a sleepy bog that's up to something. Funny and a little creepy, never scary.
Look: fat, round shapes with dark outlines, 2 to 3 shades each. Match `art/swamp/toad.webp`.
Colors: `.assetcraft/collections/swamp.png`
Move: long, lazy waits, then one sudden snap
Sound: mud, skin, reeds and air. Nothing metal.
Music: slow and plucky, with bass clarinet, banjo and wood blocks, about 80 bpm
Never: blood, neon, anything sleek
```

- **Short**: 25 lines at most, with only the lines it needs. It has what can't be seen at once in the art, and links to a style guide or a README instead of repeating it. Change a line in place, and don't add to the end. No list of what to make, which goes in a `plan.md`, and nothing that's true of one thing only.
- **`Colors:` is what `--palette` takes**: a finished sprite in the game, hex colors, or, when no one sprite has them all, a small picture beside the file with one pixel for each color.
- **A thing belongs to one collection**, the one whose `Covers:` fits. If two could, ask. They don't build on each other: two that have to match name the same `Colors:`.
- **Few of them.** One does for a small game. Split it only when a part should look or sound different. In a repository with several games, each has its own, and what they share can have one too.
- **What belongs to all of it goes under its name**: its music, its button sounds and its backdrops are `.assets/swamp/`, made with `--name swamp/music`. So don't give a collection the name of one character or object in it.
- **The user wins**, as always. What they say about the whole group changes the collection. What they say about one thing goes in its plan.

**When none fits** and there's other art like it, or more is coming, draft one from that art and its docs, sounds and code. Show it under the list, say what you guessed, and save it only once they agree. If they don't want one, write `Collection: none` in the plan, and don't offer it again. Never hold up the list for it.

**Asked about a collection** rather than a thing, look at all that it covers, draft or correct its file first, and then recommend as below: what it shares, such as music, ambience, backdrops and common sounds and effects, and which things it still lacks, one line each. The list goes in `.assets/<collection>/plan.md`. Each of those things gets a list of its own when its turn comes.

It's committed with the game, and `assetcraft clean` never deletes it. Don't commit it unless the user asks.

## The steps

1. **Read its collection**, if there is one, and `.assets/<thing>/plan.md`, or `.assetcraft/sources/<thing>/plan.md` if it was cleaned away. What was decided there still holds. `assetcraft accept` lists what's accepted and what's only made. If the user wants to go on with it, go to "Making them".
2. **Look at the sprite** with Read, enlarged if it's small. Get its real size from the file. Note the parts it really has, and which side each is on, so that no movement uses a head or a hand it doesn't have. If it's a sheet, work out the size of a frame from the game's code, and say what each row shows. Choose the frame to start animations from: standing, whole, nothing in front of it, and not in the middle of a movement the user doesn't want. Write it down as `--crop x,y,w,h`. With no sprite yet, drawing one is item 1, and there's no crop. Take its frame size, pixel size and the way it faces from the things most like it in the game, and say which.
3. **Look at the game**, as far as it helps:
   - its README and design notes, for what the game is, who plays it and what it has to feel like
   - where the code uses this thing, and the list of moments that play an animation or a sound
   - one or two things like it, for what they have and how big they are
   - the effects and sounds it already has, which may only need using. `assetcraft effect list <word>` makes nothing, so run it now and name real ones
   - `.assets/`, for what's been made and the name to use. With no plan there, say in one short line above the list what's made, as theirs to keep or make again. None of it goes in the list, so the numbers are all for something new
4. **Recommend**, as below. Ask a question first only if the answer would change most of the list. Otherwise choose, and say what you took for granted.
5. **Stop, and let the user pick.**
6. **Write the plan**, then make them.

## What to think of

Go through what applies, and leave out what doesn't. Aim for about 12 items, and no more than 15.

| For | Think of |
| --- | --- |
| A character or an enemy | standing, how it moves, how it arrives, each attack (wind-up, hit, effect, sound), being hit, damage that shows, how it's beaten, a win or a taunt, something only this one would do |
| An object | still, being used or opened, being hit, breaking, empty or used up, being picked up |
| A place | the background, what moves in it, weather, ambience, music, things to stand in it |
| A title screen or a menu | a backdrop, in layers if it moves, the title, one button and one panel for all of it, a shine on the main one, music, sounds for hover, press and back, how it goes over into the game |
| A collection | music for each kind of moment (title, playing, danger, shop, a win, a loss), ambience, backdrops, sounds and effects that all of it uses, what's missing from it |

- **Start from who it is.** A slow, heavy brute and a nervous thief don't get the same walk, hits or sounds. At least one idea should fit nothing else in the game.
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
| Something worn, dirt, damage | `assetcraft overlay` | what it looks like, where it sits, how many stages |
| Several things at once, falling apart | `assetcraft scene`, with `assetcraft parts cut` | what happens in order, which parts come off, how it ends, how long |
| A sound | `assetcraft-sound-effects` | what makes it, what it does in order, how it ends, its length, 1 s or more |
| Spoken lines | `assetcraft-sound-voices` | the voice, and the words |
| Music | `assetcraft-sound-music` | where it plays, the style, the instruments, the mood, its tempo, its length, and whether it loops |

What's in the game already and needs changing, rather than making, comes back with `assetcraft reopen`: see `assetcraft-accept`.

Don't recommend what these can't do, or what isn't needed:

- **Mirrored copies.** The game flips the sprite as it draws it.
- **The same character drawn again** with other clothes, gear or damage. That's an overlay, on all of its animations at once.
- **A fall or a break where the parts come off in the animation itself.** Cut them off first, animate the rest, and put them together in a scene.
- **Several movements in one animation.** Any past the first two or so get dropped. Make two items of it.
- **Anything see-through, glowing or blurred** in a picture, an animation or an overlay. Their pixels are solid or empty. A ghost is drawn in solid pale colors, and the game can make it see-through. A glow is an effect, or the game's.
- **Each state of a button, or a button for each word.** One drawing gives all of its states and sizes, and the game writes the words.
- **A louder or quieter version of a sound.** All of them are made equally loud, and the game sets the volume of each.
- **The same tune in several versions.** The model can't play one again. Tracks can share their instruments.
- **A paid or cloud service.** All of it runs on the user's own computers.

## The list

Short enough to pick from in a minute. Start with one or two sentences on who it is, what you took for granted, the frame the animations start from, and the one source of its sounds. Then three groups, with the numbers running on through all of them: **Needed**, **Worth adding**, **Optional**. For each:

- its number, its name, and one to three sentences that describe it
- its length or size, when it matters
- where it comes from: **you asked**, for what they named or wanted more of, **in the game now** or **new idea**
- `with 1`, when it belongs to another item
- `needs code`, when the game has no moment for it yet, or `have it`, when an effect or a sound the game has will do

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
3. Sitting (loop, 96x96) · in the game now
   ...

WORTH ADDING
5. Coin belly (overlay, 3 stages) · new idea · needs code
   His belly shows more and more coin-shaped bumps as he swallows them.
```

End by asking which to make, with an example of an answer: "all of Needed, and 5, but no tongue sound". Don't ask again about what they've already said. Where the game does it differently now, say so in one line, as settled: "He flies in now. That's off the list, and his arrival needs code."

## The plan

Once they've picked, write `.assets/<thing>/plan.md`, for this session or a later one. It has to make sense to someone who hasn't seen the conversation.

```markdown
# Bog toad

Collection: swamp
Start: `art/toad.webp`, `--crop 0,0,64,64`, faces right
Looks: a fat green bog toad with gold eyes, a pale belly and short webbed feet
Sounds: wet, slow and heavy, all mud, skin and air. Never cute, no words.

## Decisions
- He never jumps.
- No sound for sitting still.

## To make
- [ ] 1. **grab** (attack, 96x96): He leans back and holds it, then ...
- [ ] 2. **grab-hit** (sound, 1 s), with 1: A wet, stretchy slap, ...
- [x] 3. **sit** (loop, 96x96): ... Approved: take 2.

## Not now
- 5. Coin belly (overlay, 3 stages): His belly shows ...
```

- **Looks** is the `--character` for every animation, in the same words each time.
- **Decisions** has everything the user ruled in or out, in their words, so that it isn't suggested again. Add to it as they say more.
- Tick an item once it's accepted, not when it's made. Keep the descriptions as they change them.
- What they drop goes under Decisions, and off the list.
- `assetcraft clean <thing>` deletes it with the rest. Once something of the thing is accepted, a copy stays in `.assetcraft/sources/<thing>/plan.md`. If something in it is still to be made, say so before cleaning.

## Making them

Use the skill in the table for each item, and follow it: this one only says what to make, and in which order. Picking an effect, an overlay or a scene from the list counts as asking for it.

1. **The sprite**, if there's none, or the first layer, button or panel, which the others take their colors from. The user approves it before anything is made from it.
2. **Animations**, one at a time, showing each as it's done. Those that others build on come first.
3. **Effects, overlays and scenes**, once the animation they go with is approved, since they follow its frames. A scene with no animation in it can come sooner.
4. **Sounds** don't wait for anything, so make them while the user looks at something else, but never two jobs at once. Two or three versions of each.

Check `assetcraft status` before the first one. Nothing goes into the game before they approve it, with `assetcraft-accept`, and none of the code marked `needs code` gets written, until the user says so.
