---
name: assetcraft-organize
description: Write and keep the docs that say what the art and sound of a game or any other project are - its collections (the whole project's theme, look, colors, movement, sound), its groups (levels, chapters, enemies, power-ups), and its objects with their assets, and with the states that put those together, such as a kick with its sound and its spark - as Markdown in .assetcraft/. Use to set a project up for assetcraft, when the user wants several assets to share a style or theme, describes the look or feel of the project or of part of it, wants assets grouped, sorted, renamed, split or listed, rules something out ("nothing in the swamp is metal", "he never jumps"), wants an animation, its effects and its sounds joined into one thing ("the walk needs its footsteps"), asks what the project has, what's a draft and what's published, or wants old plan.md or collection files brought over. To get ideas for what something needs, use assetcraft-recommend, and to show several objects together in a scene, assetcraft-scenes.
---

# Organizing a project's assets

Four things, from the widest to the smallest, each written down once:

- **A collection** is all that should look, feel and sound like one thing. Most often that's the whole project.
- **A group** is any way the user wants to divide it up: a level, a chapter, enemies, power-ups.
- **An object** is one character, place, thing or screen.
- **An asset** is one piece of it that the project loads: a sprite, an animation, an effect, a backdrop, UI, a sound effect, music or a voice.

An object can also have **states**, which put its assets together as people will see and hear them: a walk with its footsteps, a fire with its crackle.

Beside them, **a scene** is a preview of some part of the project with any number of its objects in it. It's a doc here too, and `assetcraft-scenes` says how to write one. It only shows what there is, so nothing has to fit it, and it has no status.

An asset has drafts while versions of it are being tried, only on the computer they're made on, and is published once the user says one is good. That's told by its files, so nothing about it is written in a doc. Nothing else is kept track of: no version numbers, no history, no reasons why something was dropped. Git has the history.

```bash
# Run it in the project's repository. None of it uses the GPU.
assetcraft init "Bog and Ember"          # starts .assetcraft/ and the project's collection, to fill in. Moves what an older assetcraft left
assetcraft list                          # every object with its states and its assets, and whether each is published. And the scenes
assetcraft list --group swamp --status draft     # also --collection and --type. --type scene is only the scenes
assetcraft canvas                        # all of it in the user's browser, grouped by any kind of group. Runs until it's stopped
assetcraft show toad                     # one object, with all it has to fit from its collection and groups. Also group:swamp, scene:pond-fight, toad/croak, or a state, toad/croaking
assetcraft scene preview toad/croaking   # a state by itself: a page of its moments, to look at yourself, and all of it as a moving .webp
assetcraft canvas --state toad/croaking  # for the user: it plays in their browser, with its sounds
assetcraft validate                      # what's wrong in the docs. Run it after every change to one
assetcraft rename object:toad object:bog-toad    # an ID, everywhere it's written, and an object's files
```

There's no command to write a doc. Write the Markdown yourself, then run `validate`.

## The docs

Markdown files in `.assetcraft/`, with a few fields in the frontmatter. `assetcraft:` says what a file is and `id:` which one. Where it is and what it's called say nothing, so leave the user's folders as they are. New ones go in `collections/`, `groups/`, `objects/` and `scenes/`, named after their ID.

```markdown
---
assetcraft: collection
id: bog-and-ember
name: Bog and Ember
description: A slow puzzle game for children, about a lantern that's afraid of the dark.
theme: A sleepy bog that's up to something. Funny and a little creepy, never scary.
look: Fat, round shapes with dark outlines, 2 to 3 shades each. Match `art/toad-idle.webp`.
colors: art/palette.png
move: Long, lazy waits, then one sudden snap.
sound: Mud, skin, reeds and air.
music: Slow and plucky, with bass clarinet, banjo and wood blocks, about 80 bpm.
never: Blood, neon, anything sleek.
---
```

```markdown
---
assetcraft: group
id: swamp
name: The swamp
kind: level
within: collection:bog-and-ember
description: The first level. Murky greens, and fog that never quite lifts.
never: Metal.
---
```

```markdown
---
assetcraft: object
id: toad
name: Bog toad
description: A fat toad that blocks the path until it's fed.
within: collection:bog-and-ember
groups: [group:swamp, group:enemies]
look: A fat green bog toad with gold eyes, a pale belly and short webbed feet.
sound: Wet, slow and heavy. Never cute, no words.
never: It never jumps.
assets:
  - id: idle
    type: animation
    description: Slow breathing, with a blink now and then.
  - id: croak
    type: sfx
    description: Low and wet, half a second.
    with: object:toad#idle
states:
  - id: waiting
    pieces:
      - {shows: object:toad#idle}
  - id: croaking
    description: It croaks as it breathes, once in each round.
    pieces:
      - {shows: object:toad#idle}
      - {shows: object:toad#croak, after: 400, volume: 0.7}
---

Animations start from `art/toad.webp`, `--crop 0,0,64,64`, facing right.
```

- **Everything is named by its type and its ID**, the same everywhere: `collection:bog-and-ember`, `group:swamp`, `object:toad`, an asset as `object:toad#croak`, and a state as `object:toad#croaking`. IDs are lowercase words joined by hyphens. In a command that takes `--name`, the toad's croak is `toad/croak`.
- **`id`, `name` and `description` are needed** in each, scenes too. `kind` is too, in a group: what groups like it are called, in one word of the user's own, such as `level`, `chapter` or `role`.
- **`theme`, `look`, `colors`, `move`, `sound`, `music` and `never` go in any of them**, for all that belongs to it. Only the ones that say something.
- **`colors` is what `--palette` takes**: a finished picture, by its path from the top of the repository, or a list of hex colors in quotes: `['#203010', '#80a040']`. When no one sprite has them all, make a small picture with one pixel for each, and keep it with the art.
- **An asset's `type`** is `sprite`, `animation`, `effect`, `backdrop`, `ui`, `sfx`, `music` or `voice`. An overlay or a sequence is an `animation`.
- **An asset's `cues`** name moments of it by their frame, such as `cues: {hit: 13}`, for scenes to time other things by. The number is the drawing's in an animation's `frames.png`, so look there.
- **There's no `status` to write.** `assetcraft list` says whether an asset is published, a draft, or `not published`: in its doc, with no drafts on this computer. If a doc has a `status` from an older assetcraft, `assetcraft init` takes it out.
- **Quote a value that has `: ` or ` #` in it**, or put it under `>-`.
- **No other fields.** Whatever more there is to say goes under the frontmatter, in any shape, such as the sprite and the crop that animations start from, or which moment in the code plays it. Don't say anything there that a field says, or that `show` can tell: sizes, how many versions there are, which files the project has.

## States: an object's assets, put together

An animation, its sound and its effect are three files, and nothing in them says when the sound comes or where the effect goes. A state says it once, and every scene uses that. Any object can have them, whatever it is. One that's a single picture, or a shelf of effects that others use, needs none.

```yaml
states:
  - id: waiting                 # the first is how it is, whenever a scene says nothing else
    pieces:
      - {shows: object:toad#idle}
  - id: hopping
    pieces:
      - {shows: object:toad#hop}
      - {shows: object:toad#splat-sound, after: hop.land, volume: 0.6}
      - {shows: object:pond#splash, at: [32, 60], after: hop.land}
```

- **The first piece leads.** It's one that's seen, the state lasts as long as it does, and it takes only `shows` (and `size`, for UI that stretches). The others go along with it, wherever it goes and whichever way it faces.
- **`at`** is a place in the first piece's own frame, from its top left. **`follows: belly`** is a spot on it, from `assetcraft overlay toad/belly --point`. Without either, it's where the object stands. `behind: true` puts it behind.
- **`after`** is so many ms, or a cue of another piece, by its asset's ID: `hop.land`. Add the cue to that asset's entry, from its frames. Don't guess it.
- **In a loop, a piece with an `after` or an `ms` comes in every round**, such as a footstep, and one without goes on and on by itself, such as rain. When the first piece plays once, so do the others.
- **Its ID can't be one of its object's assets' too.** Say what the object is doing: `walking` for the one that plays `walk`.
- **Only what's always part of it.** Who gets hurt, or how far a shot flies, is up to a scene.
- **Offer one when an animation and what goes with it are there**, and write it when the user agrees or asks. Then `validate`, look at `scene preview`, and show them. A state has no status, and nothing in it is published: its assets are.

## Where something goes

Write each thing once, at the widest place where it's true. "Nothing is ever scary" is the collection's, "nothing metal in the swamp" the swamp's, "he never jumps" the toad's. An object has to fit all three, and where they differ the nearest to it counts.

- **What the user says about a whole part of the project** changes the collection or the group, and what they say about one thing changes that object. Write it when they say it, in their words, without being asked to.
- **One collection does for a project.** Make a second only for another project in the same repository, or for a part that should look like something else altogether, such as a small game inside a larger one. With only one, an object needn't name it.
- **Make a group when the user thinks in one**, or when a part of the project has something of its own to say. One without anything to say is fine: it's for sorting too. An object can be in several, and their `kind` is what they're sorted by, so use one word for all of a sort.
- **What belongs to a whole place or to the whole project is an object too**: `swamp` for its backdrops, music and ambience, `menu` for the buttons and their sounds. It can have the same ID as the group.
- **Keep it short.** Only what can't be seen at once in the art. Link to a style guide or a README instead of repeating it. Change a line in place, and don't add to the end.
- **What the user doesn't want anymore comes out**: delete its entry. Don't write why. If it says something lasting, such as "no words, ever", that's a `never`.

## Setting a project up

1. `assetcraft init`, with a name for the collection if the folder's won't do. For one of several projects in a repository, first make a `.assetcraft` folder in that project's own, and run every command in there.
2. **Draft the collection from what's there**: the art, the README and design notes, the sounds and the code. Say what you guessed, and write it once the user agrees.
3. **Objects come as they're worked on.** Don't write docs for all the art there is, unless they ask. `assetcraft publish` starts one for an object that has none, with nothing but its name: write its description then.
4. `assetcraft validate`.

It's committed with the project. Don't commit it unless the user asks.

## Bringing over what's older

`assetcraft init` moves the files, and names what it can't turn into docs:

- **A collection file with no frontmatter**: `# Swamp` is its `name`, `Covers:` goes in its `description`, and `Theme:`, `Look:`, `Colors:`, `Move:`, `Sound:`, `Music:` and `Never:` are the fields of the same names. If it only covers a part of the project, it's a group now.
- **A `plan.md`**: `Looks:` is the object's `look`, `Sounds:` its `sound`, `Start:` goes in its body, what's ruled out is its `never`, and each thing still to make is an asset. What it says is done, or not now, stays out. Delete the plan when the doc has it.

Show the user what you made of them before deleting anything.
