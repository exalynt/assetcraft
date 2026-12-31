---
name: assetcraft-organize
description: Write and keep the docs that say what the art and sound of a game or any other project are - the project itself (its theme, look, colors, movement, sound, and where its files go), its collections (levels, chapters, enemies, power-ups), and its objects with their assets, and with the states that put those together, such as a kick with its sound and its spark - as Markdown in .assetcraft/. Use to set a project up for assetcraft, when the user wants several assets to share a style or theme, describes the look or feel of the project or of part of it, wants assets grouped, sorted, renamed, split or listed, rules something out ("nothing in the swamp is metal", "he never jumps"), wants an animation, its effects and its sounds joined into one thing ("the walk needs its footsteps"), asks what the project has, or what's a draft and what's published. To get ideas for what something needs, use assetcraft-recommend, and to show several objects together in a scene, assetcraft-scenes.
---

# Organizing a project's assets

Four things, from the widest to the smallest, each written down once:

- **The project** is all of it, and what's true everywhere. There's one.
- **A collection** is any way the user wants to divide it up: a level, a chapter, enemies, power-ups. An object can be in several, or in none.
- **An object** is one character, place, thing or screen.
- **An asset** is one piece of it that the project loads: a sprite, an animation, an effect, a backdrop, UI, a sound effect, music or a voice.

An object can also have **states**, which put its assets together as people will see and hear them: a walk with its footsteps, a fire with its crackle.

Beside them, **a scene** is a preview of some part of the project with any number of its objects in it. It's a doc here too, and `assetcraft-scenes` says how to write one. It only shows what there is, so nothing has to fit it, and it has no status.

An asset has drafts while versions of it are being tried, only on the computer they're made on, and is published once the user says one is good. That's told by its files, so nothing about it is written in a doc. Nothing else is kept track of: no version numbers, no history, no reasons why something was dropped. Git has the history.

```bash
# Run it in the project's repository. None of it uses the GPU.
assetcraft init "Bog and Ember"          # starts .assetcraft/ and its project.md, to fill in
assetcraft list                          # every object with its states and its assets, and whether each is published. And the scenes
assetcraft list --collection swamp --status draft     # also --type. --type scene is only the scenes
assetcraft list toad --find "deep croak"     # one object's, or without toad everybody's, with all of these words in their name, their description, or what they were made with, such as a spoken line or a prompt
assetcraft show toad                     # one object, with all it has to fit from the project and its collections. Also project, collection:swamp, scene:pond-fight, toad/croak, or a state, toad/croaking
assetcraft look toad/croaking            # a state for you to look at: its moments, enlarged, and when each of its sounds is really heard. Also toad or toad/croak
assetcraft scene preview toad/croaking   # a state by itself as a moving .webp, with a page of its moments
assetcraft left toad                     # what's left until all of it is published and in place. The whole project without a name
assetcraft link toad/croaking --board "Croaking"  # for the user: on that board of the canvas, where it plays with its sounds
assetcraft scene tune toad/croaking croak.after=300 croak.volume=0.5     # where, when and how loud its pieces come on, without touching the rest of the file
assetcraft balance toad/croak=0.5 pond/rain=0.2     # how loud sounds are beside the others, wherever they play. Without any, it lists them all
assetcraft show toad/croaking --json --published     # all that code needs to play it: files, frames, places, ms
assetcraft validate                      # what's wrong in the docs. Run it after every change to one
assetcraft rename object:toad object:bog-toad    # an ID, everywhere it's written, and an object's files. A state's too: object:toad#croaking
assetcraft change object:toad#croaking '{description: It croaks at the moon.}'     # some fields of a doc or a state. null takes one out
assetcraft delete toad/croaking          # what would go: a state, scene:pond-fight, or object:toad with all its assets. --yes does it
```

**In a large project, look for things with `--find`.** `list` and `show` print some of an object's assets when there are many, those with drafts or nothing published first, and say how many more there are. `--find`, `--type` and `--status` narrow that down, and `--all` prints everything, which can be thousands of lines. `--json` always has everything, so never run it for a whole project or a large object without a filter. Once you have the name, `assetcraft show toad/croak` says how it was made.

**Never open, search or change what's in `.assetcraft/sources/` for that.** It's how assetcraft keeps what things are made from, in files that can be very large and are named by what's in them. When a command says that it's kept as an older assetcraft did it, `assetcraft-publish` says what to do.

Write the Markdown yourself, then run `validate`. For a small change to a file that's there, `change` leaves everything else in it as it is, and refuses what would break a state or a scene. `assetcraft new` starts a doc or a state in the same way. The user can do all of that on the canvas too, so read a file again before you change it.

## Showing the user: always on the canvas

**Whatever you show the user goes on the canvas, on a board of its own, with the link to that board**, whether it's published, a draft or only an idea being tried: every option of a picture, an animation, an effect or a sound, and the states and scenes they're in. The canvas has boards as a browser has tabs, and the user's own are never changed.

- **Never ask the user to look at, listen to, compare, pick, review or approve anything without the link to the board that has it.** Saying what you made, or giving paths to its files, is never instead of that link: a file shows one version alone, and the board shows them all together, where the user can change them. That goes for every message that waits on the user, after the first round and after the tenth.
- **Before you ask, run `assetcraft link` with all that you're asking about, on the board you're working on with the user**, such as `assetcraft link troll/idle troll/roar --board "Troll idle options"`, and give the link it prints. Every option goes on the same board, in one link: never a link for each. Each round goes on the same board, by the same name. An asset that's on it already has its new versions there by itself, and running `link` with it again changes nothing. Start another board for something else.
- **Give the link first, as a markdown link that says what's on the board**, such as `[the troll's idle options on the canvas](http://127.0.0.1:4747/#board:troll-idle-options)`, then what to look at there and what you're asking, and the files only after that, if at all. Never put a link together yourself, since the address isn't always the same.
- **The canvas only shows things: the user picks by telling you**, such as which versions to keep, which to throw away and what to try again. Publish and throw away only what they said, as `assetcraft-publish` says.
- **Call each version by its label**, as the board and `assetcraft show` have it, such as B or "big ears", and never by its seed, its file or where it is on the board. A new one is called a letter. Once you've looked at it, call it what makes it different, in a few words: `assetcraft label troll/idle@B "big ears"`. The user can rename one on the board too, so read the labels again with `assetcraft show` before you go on. `publish`, `clean`, `link` and `look` take one as `"<object>/<asset>@<label>"`, and the others take its file, which `assetcraft show` has beside its label.
- Each command that makes a version, and `assetcraft look`, end with the link to the board that has it, or with the `assetcraft link` that puts it on one. Run that, and give the link.
- **When the canvas isn't running, `link` starts it**, opened at that board in the user's browser. When it's running, the board opens beside the user's others, with a dot on its tab. Never run `assetcraft canvas` yourself, and never stop it: it stops by itself an hour after nobody has it open. When `link` says it wasn't started, give the user the command it says opens it.

## The docs

Markdown files in `.assetcraft/`, with a few fields in the frontmatter. `assetcraft:` says what a file is and `id:` which one. Where it is and what it's called say nothing, so leave the user's folders as they are. The project's is `project.md`, and new ones go in `collections/`, `objects/` and `scenes/`, named after their ID. `drafts/`, `published/` and `sources/` there are assetcraft's own: change nothing in them by hand.

```markdown
---
assetcraft: project
name: Bog and Ember
description: A slow puzzle game for children, about a lantern that's afraid of the dark.
theme: A sleepy bog that's up to something. Funny and a little creepy, never scary.
look: Fat, round shapes with dark outlines, 2 to 3 shades each. Match the toad.
colors: art/palette.png
move: Long, lazy waits, then one sudden snap.
sound: Mud, skin, reeds and air.
music: Slow and plucky, with bass clarinet, banjo and wood blocks, about 80 bpm.
never: Blood, neon, anything sleek.
export: public/assets/{object}/{asset}
---
```

```markdown
---
assetcraft: collection
id: swamp
name: The swamp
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
collections: [collection:swamp, collection:enemies]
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

- **Everything is named by its type and its ID**, the same everywhere: `collection:swamp`, `object:toad`, an asset as `object:toad#croak`, and a state as `object:toad#croaking`. IDs are lowercase words joined by hyphens. In a command that takes `--name`, the toad's croak is `toad/croak`.
- **`id`, `name` and `description` are needed** in each, scenes too, but that the project has no `id`.
- **`theme`, `look`, `colors`, `move`, `sound`, `music` and `never` go in any of them**, for all that belongs to it. Only the ones that say something.
- **`colors` is what `--palette` takes**: a finished picture, by its path from the project's folder, or a list of hex colors in quotes: `['#203010', '#80a040']`. When no one sprite has them all, make a small picture with one pixel for each, and keep it with the art. An object can have its own, such as `colors: .assetcraft/published/toad/toad.png`, for all that's made for it later. A blue thing in a red thing's colors comes out red, so only write the project's once they cover it.
- **`look` goes in prompts word for word**, so write only what can be seen, in the words that got the result the user liked: outline, shades, where the light comes from. When the user changes how something looks, change it here too, or the next session draws the old one.
- **`sound` goes in prompts too**, at the end of each sound effect's, so start it with a few words for what can be heard: what it's made of, what drives it, how bright or dull. What it must not sound like goes in `never`.
- **`export` is where the project loads its files from**, for `assetcraft publish` to copy them there, by a path from the project's folder. The project's needs `{object}` and `{asset}` in it, and a collection or an object can have its own. Leave the ending out. Without it, what's published is only in `.assetcraft/published/`.
- **`manifest` is only the project's**: a `.json` file, such as `src/assets.json`, that assetcraft writes for the code to read. It has each published asset's file, frames, times, cues and spots, and how each state goes. See below.
- **`destinations` is only the project's, and only when the user asks for more places**: other folders, or a bucket of their own at any S3-compatible provider. Never suggest a bucket or a provider yourself. Each has an `id` and a `path`, and `assetcraft-publish` says how to set one up. `export` and `manifest` stay what they are beside it.
- **`voice` is only an object's**: the name of the saved voice it speaks in, as `assetcraft voice-profile list` has it, and never a description, which goes in `sound`. Every line made for the object is in it, and publishing the first line writes it. A second speaker is an object of its own. Filters that make it a robot's, a radio's or a ghost's are the saved voice's, and never in a doc, as `assetcraft-sound-voices` says.
- **`packs` is only an object's, and only when the project joins small sounds into packs**: which of its sound effects and voices load together, such as `packs: [{id: up-front, sounds: [hello, "good-*"]}]`. Each has an `id` and its `sounds`, by their IDs or with a `*` for several, in quotes. Its other sounds are then files of their own, and with `packs: false` all are. Without it, all of them go together, which is right for most. A sound is only in one, and music in none. The manifest has it as each sound's `group`. Which ones are needed when is in the project's code, so look there, and ask the user before you change it.
- **An asset's `type`** is `sprite`, `animation`, `effect`, `backdrop`, `ui`, `sfx`, `music` or `voice`. An overlay or a sequence is an `animation`.
- **An asset's `cues`** name moments of it by their frame, such as `cues: {hit: 13}`, for scenes to time other things by. The number is the drawing's in an animation's `frames.png`, and over each frame in `assetcraft look toad/croak`, so look there.
- **A sound's `volume`** is its place in the sound balance: how loud it is beside all the others, from 0 to 1, wherever it plays. Without it, 1. Write it with `assetcraft balance`. The user sets it by ear with *Balance*, in the editor of an object or a scene.
- **`light: true`** is for what shines, such as a flame, a glow or a flash: it's added to what's behind it, wherever it's shown, and in the project's code too. Its black parts then can't be seen. Smoke, dust and anything solid aren't light.
- **`pivot: [4, 16]`** is the point in its own frame that it turns around, such as where a clock's hand is fixed. Read it off `assetcraft look clock/hand --grid`. Without it, that's the place it's put by: an effect's origin, or the middle of its bottom.
- **There's no `status` to write.** `assetcraft list` says whether an asset is published, a draft, or `not published`: in its doc, with no drafts on this computer.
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

- **The first piece leads.** It's one that's seen, the state lasts as long as it does, and it takes only `shows`, `size` for UI that stretches, and `turn` and `sways`, which are then for all of the state. The others go along with it, wherever it goes and whichever way it faces.
- **`at`** is a place in the first piece's own frame, from its top left. **`follows: belly`** is a spot on it, from `assetcraft overlay toad/belly --point`, and `offset: [4, -2]` with it is 4 to the right of that and 2 up. Without either, it's where the object stands. `behind: true` puts it behind.
- **`after`** is so many ms, or a cue of another piece, by its asset's ID: `hop.land`. Add the cue to that asset's entry, from its frames. Don't guess it. `hop.land - 40` is 40 ms before it, and `hop.land + 40` after, with the spaces.
- **`turn: 30`** has it turned that many degrees to the right, around its `pivot`.
- **`sways: {by: [0, 2], ms: 2600}`** has it go 2 pixels down and up again, over and over, once in 2600 ms, with no animation: a boat, a balloon, something that hovers. `turn: 4` in it swings it 4 degrees to each side, such as a sign or a lamp. With `after: 400` it comes a little later than the rest, so that not everything moves as one. Keep it small and slow: 1 to 3 pixels, in 2 to 4 s.
- **In a loop, a piece with an `after` or an `ms` comes in every round**, such as a footstep, and one without goes on and on by itself, such as rain. When the first piece plays once, so do the others.
- **Its ID can't be one of its object's assets' too.** Say what the object is doing: `walking` for the one that plays `walk`.
- **Only what's always part of it.** Who gets hurt, or how far a shot flies, is up to a scene.
- **Offer one when an animation and what goes with it are there**, and write it when the user agrees or asks. Then `validate`, look at it with `assetcraft look toad/croaking`, put its sounds right with the commands that it prints, and give the user the link to it on the canvas, which is the last line that `look` prints. A state has no status, and nothing in it is published: its assets are.

### When it's a little off

Change it with `scene tune`, or in the file, and read the file again first: the user can have changed it too. They can do all of this themselves on the canvas, which is quicker for a small move than telling you: `assetcraft link toad/hopping --board "Hopping"` has the link to it, and a double-click on it opens the editor. There they drag each effect and sound to its frame, a cue to another one, and an effect in the picture to its place, or away from the spot that it follows, and each change is written in the object's file at once, just as `scene tune` does. They can also add pieces to a state and take them out, name cues, start, rename, order and delete states, start and delete objects, and describe an asset that isn't made yet, which is then an entry in the doc for you to make.

| They say | Do |
| --- | --- |
| "The splash is too far left" | `assetcraft scene tune toad/hopping splash.at=36,60` |
| "The flash should be more to the front" | It follows a spot, so `flash.offset=4,0`. When it's off in some frames only, the spot is wrong there: that's the overlay's |
| "The splat comes too late" | First look whether the cue is on the right drawing. If it isn't, `hop.cues.land=9` moves it, for everything that waits for it, in every state and scene. If it is, `splat-sound.after='hop.land - 40'`: some sounds take a moment to be heard, and `assetcraft look toad/hopping` says how long each does |
| "It's too loud" | Here only: `splat-sound.volume=0.4`, which comes on top of the balance. Everywhere: `assetcraft balance toad/splat-sound=0.4` |
| "It should be behind him" | `splash.behind=true` |
| "It should bob up and down", "swing a little" | `hull.sways.by=0,2 hull.sways.ms=2600`, or `sign.sways.turn=4 sign.sways.ms=1800`. On the first piece it's for all of them. `hull.sways=` stops it |
| "The hand should point up" | `hand.turn=-90`. When it turns around the wrong place, that's the `pivot` in its asset's entry |

A piece is called by its asset's ID, and the second one of the same asset is `splash:2`. With nothing after the `=`, a setting is taken out. A cue's number is for the newest version of its animation. While that's a draft with other drawings than the published one, the cue can be wrong for one of the two, so say that before you move it.

### The manifest, for the project's code

With `manifest: src/assets.json` in `project.md`, assetcraft keeps that file up to date by itself, whenever something is published, exported, renamed or deleted, or a state or a cue changes. Its `assets` are by name, such as `toad/hop`, each with its `file` from the manifest's own folder, and the same `sheet`, `cues` and `damage` that `show --json --published` gives.

- **Have the code read it** rather than write frame sizes, counts or times in the code, which are wrong once the asset is made again.
- **Never change it by hand.** After changing a doc yourself, run `assetcraft export`. `assetcraft validate` says when it's out of date.
- An overlay's files are in `on`, by the animation each goes with, and a spot that's followed has `points` instead of `file`.
- **Its `states` say how the pieces go together**, by name, such as `toad/hopping`: when each comes on, where, and how loud. So what the user drags on the canvas is in the project's code at once, without changing the code.
- **A state is in it once all its pieces are published and exported.** Until then it stays as it was before, or it isn't there. `assetcraft validate` says which piece it waits for: publish that when the user says yes to it.

### Building a state in the project's code

Once the user is happy with a state and wants it in the project, build it from the state, and not from what you remember or by trying numbers. What it plays has to be published first: `assetcraft publish toad/hopping --ready`, after they've said yes to it.

**With a manifest, write code that plays any state from it, once**, and never copy a state's numbers into the code. It has `loop`, `ms` and `pieces`, each with its `asset` to look up in `assets`. **Without one**, `assetcraft show toad/hopping --json --published` has the same for one state, with each piece's `file` and `sheet` in it. Suggest a manifest when there's more than one state to build.

The first piece leads:

- **`file`** is what to load: the project's own copy. If it's in `.assetcraft/`, there's none yet or it's from another version, so see `assetcraft-publish` for `export`.
- **`sheet`** has the size of a frame, how many are in a row, whether it loops, and `frames`: each step of it, as its frame and its ms. Use those times, and not one frame rate for all.
- **`on_frame`** is the frame of the first piece that this one starts on. Start it when that frame is shown, rather than by a timer, so that it stays right when the game slows down. When `starts` is between two frames, wait for the rest of it. `cues` has the frame of each cue, for what the state doesn't have, such as when a hit counts.
- **`lasts`** is for how many ms, or until the first piece is over when there's none. In a state that loops, a piece with **`each_round`** comes again in every round, and any other goes on and on by itself.
- **`place`** is in the first piece's own frame, from its top left. An effect's `origin`, in its `sheet`, goes there, and otherwise the middle of its bottom. Without a `place`, it's where the object stands. Mirror it with the object.
- **`points`** is the file with a spot's place in every frame, for a piece that `follows` one. In the manifest, that's in the asset that `follows` names. When the piece has an `offset`, add it, and mirror that too.
- **`turn`** is how many degrees it's turned, clockwise, around the `pivot` that's with its asset, or without one around the place it's put by. On the first piece, all of the state turns.
- **`sways`** adds to that, for ever: with `s = sin(2π · (ms - after) / sways.ms)`, it's `by · s` pixels off, rounded to whole ones, and turned `sways.turn · s` degrees more. Take the ms from a clock that runs on when the state changes, or it jumps.
- **`light`**, with its asset, means it's added to what's behind it: `"lighter"` on a browser's canvas, `ADD` in Phaser, additive blending elsewhere.
- **`volume`** is how loud to play it, with the sound balance in it already, so don't multiply it by the asset's own. Without one, it's 1. The players' own settings come on top. A sound that's played by itself, outside of a state, has its `volume` with the asset.

Frames are counted from 0 in the sheet there. **Never use a cue's number from the doc in code**: it's the drawing's in `frames.png`, and mostly another one. Name the state in a comment there, and nothing more. Without a manifest, the project doesn't read it, so when a state changes later, change the code too.

## Where something goes

Write each thing once, at the widest place where it's true. "Nothing is ever scary" is the project's, "nothing metal in the swamp" the swamp's, "he never jumps" the toad's. An object has to fit all three. Where they differ, the nearest to it counts: its own doc, then its collections, the last it names first, then the project.

- **What the user says about a whole part of the project** changes the project's doc or the collection, and what they say about one thing changes that object. Write it when they say it, in their words, without being asked to.
- **Make a collection when the user thinks in one**, or when a part of the project has something of its own to say, such as a small game inside a larger one. One without anything to say is fine: it's for sorting too. A project needs none to begin with.
- **An object names its collections**, the one that says most about its look last. A collection isn't inside another, so name each that it's in.
- **What belongs to a whole place or to the whole project is an object too**: `swamp` for its backdrops, music and ambience, `menu` for the buttons and their sounds. It can have the same ID as the collection.
- **Keep it short.** Only what can't be seen at once in the art. Link to a style guide or a README instead of repeating it. Change a line in place, and don't add to the end.
- **What the user doesn't want anymore comes out**: `assetcraft delete`, as `assetcraft-publish` says, or only its entry, when there's nothing of it yet. Don't write why. If it says something lasting, such as "no words, ever", that's a `never`.

## Setting a project up

1. `assetcraft init`, with a name for the project if the folder's won't do. For one of several projects in a repository, run `assetcraft init --here` in that project's own folder, and every command after it in there too.
2. **Draft `project.md` from what's there**: the art, the README and design notes, the sounds and the code. Say what you guessed, and write it once the user agrees.
3. **Ask where the project should load its files from**, and write it as `export`. Suggest what its code does already, or else `public/assets/{object}/{asset}`. If there's no code yet, leave it out: `assetcraft export` copies everything once there is. If code will play sheets, suggest a `manifest` too, where that code can import it.
4. **Objects come as they're worked on.** Don't write docs for all the art there is, unless they ask. `assetcraft publish` starts one for an object that has none, with nothing but its name: write its description then, and its `collections`. Until you do, what's published isn't copied to where a collection could say it goes, and `assetcraft export` copies it after.
5. `assetcraft validate`.

It's committed with the project. Don't commit it unless the user asks.
