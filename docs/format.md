# The file format

assetcraft describes a project's assets in Markdown files in `.assetcraft/`, with a few fields at the top of each. You and your agent write
them, and assetcraft reads them.

| | Is | For example |
| --- | --- | --- |
| **Project** | Everything, with the rules that apply everywhere. There's only one | Bog and Ember |
| **Collection** | Any group of objects. An object can be in several | The swamp, level 2, enemies, power-ups |
| **Object** | One character, place, thing or screen, with its assets | The toad, the swamp's scenery, the main menu |
| **Asset** | One file of an object, which your project loads | The toad's croak |
| **Scene** | A preview with any number of objects | The fight at the pond |

An asset is a **draft** while you try versions of it, and **published** once you pick one. These files never record which: see
[Publishing](publishing.md).

## A small example

```text
.assetcraft/
  .gitignore                 written by assetcraft, so git ignores the drafts
  project.md
  collections/swamp.md
  collections/enemies.md
  objects/toad.md
  objects/swamp.md
  scenes/pond-fight.md
  drafts/toad/               versions you're trying. Git ignores them
    croak-s1.mp3
    croak-s2.mp3
    prompts.jsonl            how each was made
  published/toad/
    idle.webp                the finished file
  sources/toad/
    sources.jsonl            how each asset was made, one line for each
    files/                   what pictures and sounds were made from
    animation/idle/          what an animation was made from
public/assets/toad/
  idle.webp                  the project's own copy, which it loads
```

`drafts/`, `published/` and `sources/` belong to assetcraft. Don't change, move or rename anything in them by hand. To see how an
asset was made, run `assetcraft show toad/idle`.

`project.md`:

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

The lantern's story is in `design/story.md`.
```

`collections/swamp.md`:

```markdown
---
assetcraft: collection
id: swamp
name: The swamp
description: The first level. Murky greens, and fog that never quite lifts.
never: Metal.
---
```

`objects/toad.md`:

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
  - id: tongue-grab
    type: animation
    description: It leans back and holds it, then its tongue shoots out to the right and snaps back.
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

## Several projects in one repository

assetcraft uses the nearest folder with a `.assetcraft/` in it, starting where you run it and going up to the top of the git repository. If
there is none, the project is the whole repository.

To give a project its own folder, run `assetcraft init --here` in it, and run every later command in that folder. All paths in its files
start there. Once a repository has a project like that, a command run outside of them doesn't start a new project. It lists the existing
ones instead.

## How files are identified

A file's frontmatter, the part between the two `---` lines, starts with its type: `assetcraft: project`, `collection`, `object` or `scene`.
Every type except the project then needs an `id`.

- **File names and folders don't matter.** Organize the files in `.assetcraft/` as you like. The folders above are only where assetcraft
  puts the files it creates. It doesn't read files in `drafts/`, `published/` or `sources/`.
- **An ID is lowercase words joined by hyphens**, such as `bog-toad`. It has to be unique within its type, so a collection and an object can
  both be `swamp`.
- **A reference is a type and an ID**: `collection:swamp`, `object:toad`, `scene:pond-fight`. For an asset or a state, add `#` and its ID
  to its object's reference: `object:toad#croak`, `object:toad#croaking`.
- **The text below the frontmatter is yours.** Use it for anything else worth saying. assetcraft doesn't interpret it, but `show` prints
  it, along with the text of the object's project and collections.
- **Field values can be Markdown.** Use `>-` for text over several lines.

To change an ID everywhere it's used, run `assetcraft rename object:toad object:bog-toad`. This also renames an object's files. It works
for states too: `assetcraft rename object:toad#croaking object:toad#grumbling`.

## Fields

Every file needs these, except that a project has no `id`:

| Field | Is |
| --- | --- |
| `assetcraft` | `project`, `collection`, `object` or `scene` |
| `id` | Its ID |
| `name` | Its name, for people |
| `description` | What it is, in a sentence or two |

A project, a collection or an object can also have these. They apply to everything in it, and all are optional:

| Field | Is |
| --- | --- |
| `theme` | The mood, and who it's for |
| `look` | How it's drawn. For an object, what it looks like, in the words used for all its pictures and animations |
| `colors` | The palette, as `--palette` takes it: the path of a finished picture, from the project's folder, or a list of quoted hex colors, `['#203010', '#80a040']` |
| `move` | How things move |
| `sound` | What its sounds are like |
| `music` | The style, instruments and tempo |
| `never` | What to avoid |
| `export` | Where your project loads its files from. See [Where the project loads it from](#where-the-project-loads-it-from) |
| `manifest` | Only for the project: the file that describes the published assets to your code. See [What the project's code needs to know](#what-the-projects-code-needs-to-know) |
| `destinations` | Only for the project: more places that published assets go to, such as a bucket. See [Destinations](#destinations) |

These rules add up. The toad follows the project, then its collections in the order it lists them, then its own file. If two rules
conflict, the later one wins. `colors` and `export` don't add up: only the last one counts.

**Collections** are optional. Use one to group objects, or when part of the project has its own rules. A small game inside a larger one can
be a collection too.

An **object** also has:

| Field | Is |
| --- | --- |
| `collections` | The collections it's in, as a list |
| `voice` | The name of the saved voice it speaks in, as `assetcraft voice-profile list` shows it. `assetcraft voice` uses it for the object's lines, through the voice's own [filters](making.md#filters), if it has any. An object has one voice, so give a second speaker an object of its own |
| `packs` | Which of its small sounds load together, for a project that joins them into packs. See [Packs](#packs) |
| `assets` | Its assets, as a list |
| `states` | The ways its assets are combined, as a list. See [States](#states) |

Each **asset** has:

| Field | Is |
| --- | --- |
| `id` (required) | Its ID, as in `--name toad/croak`. It has to be unique within the object, so call the sound for `jump` something like `jump-sound` |
| `type` (required) | `sprite`, `animation`, `effect`, `backdrop`, `ui`, `sfx`, `music` or `voice`. Overlays and sequences are `animation`. For an asset from `assetcraft add`, use the same type as its `--type` |
| `description` | What it is, in enough detail to make it |
| `with` | Another asset it belongs with, or a list of them, such as the animation that a sound is for |
| `cues` | Named moments that states and scenes can wait for, each with a frame number: `{hit: 13}`. For an animation, use the number in its `frames.png`. For a sequence, use its own frame numbers. For anything else, count the sheet's frames from 0 |
| `volume` | For a sound: how loud it is beside the project's other sounds, from 0 to 1. Without it, 1. See [Balance the sounds](making.md#balance-the-sounds) |
| `light` | `true` for something that shines, such as a flame, a lamp's glow or a flash. It's added to what's behind it, so it brightens that and never darkens it |
| `pivot` | The point it turns around, in pixels from the top left of its own frame: `[4, 16]`, such as where a clock's hand is fixed. Without it, the middle of its bottom edge, or an effect's origin |

Leave out anything assetcraft can read from the files: an asset's size, frames, length, versions, status, and where your project loads it
from.

### Packs

A project with hundreds of small sounds can [join them into packs](in-your-game.md#many-small-sounds), so that it loads a few files. An object's
sounds all go together, unless its file says which ones do:

```yaml
packs:
  - id: up-front
    sounds: [hello, "good-*"]
  - id: boss
    sounds: ["boss-*"]
```

| Field | Is |
| --- | --- |
| `id` (required) | Its ID, unique within the object |
| `sounds` (required) | The IDs of the object's sound effects and voices that are in it. `*` stands for any letters, so `good-*` is all that start with `good-`. Put those in quotes |

- **Only the sounds you list are packed.** The object's others stay files of their own.
- **`packs: false` packs none of them.** Without `packs`, all of them are packed together.
- **A sound can only be in one pack**, and each name has to match one. `validate` finds what's wrong.
- **Music and sounds over 200 KB are never packed**, and a pack over 1 MB is split into several files.
- **It packs nothing by itself.** The build script or a bucket's `packs: true` does, and both go by this.

## States

An object's animation, its sound and its sparks are separate assets. A **state** combines them into what people see and hear: a campfire
burning with its crackle, an open menu, or a robot that kicks with a crash. States are optional. An object that's a single picture, or a set
of sounds that others use, doesn't need any.

List them in the object's file, after its assets:

```yaml
states:
  - id: standing
    pieces:
      - {shows: object:robot#stand}
  - id: walking
    pieces:
      - {shows: object:robot#walk}
      - {shows: object:robot#step-sound, after: walk.step, volume: 0.5}
  - id: kicking
    description: The kick lands, with its spark and its crash.
    pieces:
      - {shows: object:robot#kick}
      - {shows: object:robot#kick-sound, volume: 0.6}
      - {shows: object:combat#spark, at: [99, 91], after: kick.hit}
```

**The first state is the object's default**, which scenes show unless they say otherwise. Each state has:

| Field | Is |
| --- | --- |
| `id` (required) | Its ID. It can't be the same as one of the object's assets, so the state that plays `kick` could be `kicking` |
| `pieces` (required) | The assets it combines, from any object |
| `description` | Anything worth saying about it |

**The first piece leads.** It has to be something visible. It sets where the object stands and how long the state lasts, and only takes
`shows`, `size` for UI that stretches, and `turn` and `sways`, which then apply to the whole state. The other pieces move with it, and are
turned and mirrored with it:

| Field | Is |
| --- | --- |
| `shows` (required) | The asset |
| `at` | Its position in the first piece's frame, in pixels from the top left. This places the middle of its bottom edge, or an effect's origin. Without it, the piece goes where the object stands |
| `follows` | Instead of `at`, a spot on the first piece to follow, such as `belly`. `assetcraft overlay toad/belly --point` finds the spot |
| `offset` | With `follows`, its distance from that spot in pixels: `[4, -2]` is 4 right and 2 up |
| `behind` | `true` draws it behind the first piece |
| `after` | When it starts: a number of ms, or a cue of another piece, such as `kick.hit`. Use `kick.hit - 40` for 40 ms earlier, or `kick.hit + 40` for later, with a space on both sides of the sign. A piece can't start before the state does |
| `ms` | How long it lasts. Without it, a loop or a still picture lasts as long as the first piece |
| `turn` | How many degrees it's turned clockwise around its `pivot`, such as `-30` |
| `sways` | How it keeps moving back and forth. See [Things that sway](#things-that-sway) |
| `flip`, `size`, `volume` | The same as in a [scene](#scenes). A `volume` here comes on top of the sound's own |

- **If the first piece plays once**, so do the others. A longer one still plays to its end, and one that starts after the first is over still plays.
- **If the first piece loops**, a piece with `after` or `ms` plays once in each round, such as a footstep. Any other piece loops by itself,
  such as rain or a crackle.

### Things that sway

A boat on the water, a balloon, a hanging sign: some things never stop moving a little. `sways` does that without an animation, so a still
picture is enough:

```yaml
states:
  - id: floating
    pieces:
      - {shows: object:airship#hull, sways: {by: [0, 2], ms: 2600}}                          # all of it, 2 pixels up and down
      - {shows: object:airship#flag, at: [90, 12], sways: {turn: 4, ms: 900}}                # the flag, 4 degrees to each side
      - {shows: object:airship#basket, at: [48, 88], sways: {by: [0, 1], ms: 2600, after: 400}}   # the basket, a little later
```

| Field | Is |
| --- | --- |
| `by` | How far it goes to each side of its place, in pixels: `[0, 2]` is 2 down and 2 up |
| `turn` | How many degrees it turns to each side, around its `pivot` |
| `ms` (required) | How long it takes to go both ways and be back |
| `after` | How many ms later it starts, so that things don't all move together |

Use `by`, `turn` or both. It's a smooth movement, in whole pixels. In a scene it goes on by the scene's own time, so it doesn't jump when the
object changes its state.

To change a piece and leave the rest of the file alone, use `scene tune`:

```bash
assetcraft scene tune robot/kicking spark.at=96,93 spark.after='kick.hit - 40'
assetcraft scene tune robot/kicking kick.cues.hit=9     # move the cue itself, for everything that waits for it
assetcraft scene tune airship/floating flag.turn=-10 flag.sways.turn=6 flag.sways.ms=1200
assetcraft scene tune airship/floating flag.sways=      # nothing after the =, so it's taken out
```

Refer to a piece by its asset's ID. If a state uses the same asset twice, the second one is `spark:2`. You can set `at`, `follows`,
`offset`, `after`, `ms`, `volume`, `flip`, `behind`, `turn` and `sways`. The first piece only takes `turn` and `sways`.

A state has no files or status of its own. If something should be a single animation in your project, such as a robot falling to pieces,
make a [sequence](making.md#sequences). If something isn't part of the object, such as how far a shot flies or who gets hurt, put it in a
scene.

### State data for your code

Your code can read states from the [manifest](#what-the-projects-code-needs-to-know). For a single state,
`assetcraft show robot/kicking --json --published` prints the same information, with these fields for each piece:

| Field | Is |
| --- | --- |
| `file` | The file to load: your project's own copy, if it has one of this version. Otherwise it's in `.assetcraft/`, so run `assetcraft export` |
| `sheet` | The frame's width and height, the number of columns, whether it loops, and `frames`: each step's frame and duration in ms. Effects also have an `origin` |
| `cues` | The frame and time in ms of each cue |
| `own` | Where the object's own frame is in a larger one, such as a sequence's: its left, top, width and height |
| `starts`, `lasts` | When it starts, from the start of the state, and how long it lasts, in ms |
| `on_frame` | The first piece's frame when it starts |
| `place` | Its position in the first piece's frame. For a piece that follows a spot, where that spot is when the piece starts, including its `offset` |
| `points` | With `follows`, the file with the spot's position in each frame. Add the `offset`, if there is one |
| `turn`, `sways` | The same as in the state. On the first piece, they apply to all of it |
| `light`, `pivot` | The same as in the asset's doc |

These frame numbers count the sheet's frames from 0. They aren't the same as the cue numbers in the docs, which count an animation's
original drawings.

## Scenes

A scene shows objects together at your project's real size, and can play a short script: a fight, an arrival, or damage that builds up
until something breaks. You play it on the [canvas](canvas.md#scenes).

A scene is only a preview. Your project never loads it, and it has no status. It shows the newest version of everything, or only what's
published if you choose that.

`scenes/pond-fight.md`:

```markdown
---
assetcraft: scene
id: pond-fight
name: Fight at the pond
description: The toad goes up to the frog and slaps it, and leaves.
size: [427, 240]
repeat: true
objects: # from back to front
  - {shows: object:pond#pond}
  - {shows: object:toad, at: [60, 226]}
  - {shows: object:frog, at: [300, 226], flip: true}
script:
  - toad: {play: walking, to: [240, 226], ms: 1600}
  - toad: {play: slapping}
    frog: {play: getting-hurt, after: toad.hit, wears: {mud: 1}}
    add: {shows: object:pond#splash, at: [270, 190], after: toad.hit}
  - wait: 500
  - toad: {play: walking, flip: true, to: [60, 226], ms: 1600}
---
```

| Field | Is |
| --- | --- |
| `id`, `name`, `description` (required) | The same as in every file. The canvas searches them, along with the objects in the scene |
| `size` (required) | Its width and height, in your project's pixels |
| `objects` (required) | What's in it at the start, from back to front. Use `[]` for a scene you've just started |
| `script` | What happens, as a list of steps. Without it, everything stands in place and plays by itself, over and over |
| `repeat` | `true` starts the script again when it ends. Otherwise it stops on the last moment |

Each of the **`objects`** has:

| Field | Is |
| --- | --- |
| `shows` (required) | What it shows when the script doesn't say otherwise: `object:toad` for its first state, `object:toad#croaking` for another, or `object:toad#idle` for a single asset. A sound plays all the time |
| `at` | The position of the middle of its bottom edge, or of an effect's origin. Without it, the object stands at the middle of the scene's bottom edge, and an effect fills the scene |
| `flip` | `true` mirrors it |
| `turn` | How many degrees it's turned clockwise, around its `pivot` |
| `scroll` | How far it moves when [the view](#moving-the-view) does. Without it, 1: as far as the view. A hill in the distance could have `0.25`, something in front of everything `1.5`, and `0` stays where it is in the picture |
| `repeats` | `true` repeats it sideways without end, such as the ground or a row of clouds |
| `wears` | The version of each overlay on it, such as `{damage: 2}` |
| `id` | Its name in the script. The default is its object's ID, so you only need this for a second copy of the same object |
| `size` | The size of UI that stretches, or of an asset with no files yet |
| `volume` | A sound's volume, from 0 to 1 |

Everything in a **step** of the `script` starts together, and the next step begins when every object in it is done. `wait: 500` is a pause.
For each object, give one action, or a list of actions to do in order:

| Field | Does |
| --- | --- |
| `play` | Plays another of the object's states or assets once |
| `to`, with `ms` | Moves it there in that time, in whole pixels |
| `at` | Puts it there at once |
| `turn` | Turns it to that many degrees, clockwise, in the time it has. Without `ms` or something it plays once, at once. It stays turned until you change it again |
| `ease` | With `to` or `turn`, how it starts and stops: `in` starts slowly, `out` slows down at the end, and `both` does both. Without it, it goes at one speed |
| `flip`, `wears` | Mirrors it, or changes its overlays, until you change them again |
| `after` | Waits a number of ms, or for a cue of something playing in the same step, such as `toad.hit` or `toad.hit + 40`. A state has the cues of its first piece |
| `ms` | Sets how long it lasts. Required for a loop or a still picture, and for a state that starts with one |
| `stay` | `true` keeps the last frame, instead of returning to what it `shows` |

Use `add` for things that aren't part of an object's state. It takes one asset or a list of them, and removes each one when it's over. The
next step doesn't wait for them, unless there's nothing else in the step:

| Field | Is |
| --- | --- |
| `shows` (required) | The asset, usually an effect or a sound |
| `at`, `to` | Where it is, and where it moves to |
| `follows` | An object to follow, `toad`, or a spot on one, `toad.head`. `assetcraft overlay toad/head --point` finds the spot |
| `behind` | The object to draw it behind. Otherwise it's in front |
| `after`, `ms`, `flip`, `turn`, `ease`, `stay`, `volume` | The same as above, but `turn` is how it's turned all the time, and `ease` needs a `to`. `stay` keeps it until the end of the scene |
| `scroll` | The same as for an object. Something that `follows` goes along with what it follows |

### Moving the view

A scene can be wider or higher than the picture, such as a street that someone walks down, or a long page. `view` in a step moves what's
seen of it, like a camera:

```yaml
objects:
  - {shows: object:street#sky, scroll: 0}
  - {shows: object:street#hills, scroll: 0.25, repeats: true}
  - {shows: object:street#road, repeats: true}
  - {shows: object:cart, at: [120, 226]}
script:
  - view: {to: [400, 0], ms: 3000, ease: both}
    cart: {play: rolling, to: [520, 226], ms: 3000, ease: both}
```

It starts at `[0, 0]`, and every place is the place in the scene, wherever the view is. The view takes `to` with `ms`, `at`, `after` and
`ease`, the same as an object, or a list of them to do in order. The next step waits for it too.

- **To go somewhere for a long time**, `repeats` keeps the ground and the hills going, so one picture of each is enough.
- **An object with the ID `view`** needs another `id` in a scene with a script.

Nothing in a scene reacts: there's no input, physics or hit detection. An asset with no files on this computer is shown as an outline with
its name. Anything that waits for a cue of that asset starts when the asset does, because the cue's time depends on its frames.

## Drafts and published assets

[Publishing](publishing.md) explains how to publish, change, share and delete assets. `assetcraft list` and the canvas show each asset's
status, based on the files on this computer:

| Status | Means |
| --- | --- |
| `not published` | It's in the docs, but has no files here. Someone may have drafts of it on another computer |
| `draft` | It has drafts here, and was never published |
| `published` | It has a finished version. If there are newer drafts here, `list` says so |

Drafts are numbered in their file names: `croak-s1.mp3`, `croak-s2.mp3`. When you publish one, the others are deleted, except for a version
that another draft is made from.

### Where the project loads it from

`export` in `project.md` says where your project keeps its own copies of published assets:

```yaml
export: public/assets/{object}/{asset}
```

With this, the toad's croak is copied to `public/assets/toad/croak.mp3` each time you publish it. The file extension is added for you.

- **The path starts at the project's folder**, and can lead anywhere in the repository. If the repository has several projects, something
  like `../../public/bog/{object}/{asset}` works.
- **Without `export`, nothing is copied.** You can publish before there's any code to load the assets.
- **A collection or an object can set its own `export`.** An object's only needs `{asset}`. For a single asset, use
  `assetcraft publish toad/croak --to sounds/croak.mp3`, which is remembered.
- **An overlay has one file for each animation it's on**, and `{asset}` becomes `walk-hat`, `idle-hat` and so on. With `--to`, use `{move}`
  for the animation: `--to 'art/toad-{move}-hat.webp'`. An overlay on a still picture has one file, named after the picture: `hull-flag`.
- **After you change `export`, run `assetcraft export`** to copy everything to the new place. Add `--yes` to delete the old copies too.
  `assetcraft list` and `validate` report copies that are missing or outdated.
- **An object with no file of its own may not be copied yet.** If any collection sets its own `export`, assetcraft can't tell whether the
  object belongs to it, and `publish` says so. Give the object a file with a `description`, and `collections` if it's in any, and then run
  `assetcraft export toad/croak`.
- **Files you changed by hand are never overwritten**, unless git has the changes.

### Destinations

`destinations` in `project.md` lists more places for published assets: folders, and buckets of your own at any S3-compatible provider.
[Publish to a bucket](publishing.md#publish-to-a-bucket-or-to-several-places) explains how to use one.

```yaml
destinations:
  - id: cdn
    bucket: my-assets
    endpoint: https://nyc3.digitaloceanspaces.com
    url: https://assets.example.com
    path: bog-and-ember/{object}/{asset}
    manifest: src/cdn-assets.json
  - id: site
    path: ../website/art/{object}/{asset}
```

| Field | Is |
| --- | --- |
| `id` | Its name, such as `cdn`, for `assetcraft login cdn` and the environment variables with [its keys](publishing.md#keys) |
| `path` | Required. Where each asset goes, with `{object}` and `{asset}`: from the project's folder, or in the bucket. Start a bucket's with your project's name, so that several projects can share it. If it's missing, `validate` gives you the line to add |
| `manifest` | A [manifest](#what-the-projects-code-needs-to-know) for the code that loads from there. A bucket needs its `url` too |
| `bucket` | The bucket's name. Without it, the destination is a folder in the repository. The fields below are only for buckets |
| `endpoint` | The provider's address, without the bucket's name. Leave it out for AWS |
| `region` | The bucket's region. AWS needs it, and most others don't |
| `url` | The address that everyone loads the bucket's files from |
| `public` | `true` to make each file readable by everyone as it's sent, for providers that keep new files private. AWS refuses this unless the bucket allows ACLs |
| `packs` | `true` to have `assetcraft export` also join small sounds into [packs](in-your-game.md#many-small-sounds), those that load together by each object's own [`packs`](#packs) |

- **`export` and `manifest` are the short way to write a destination called `local`**, your project's own folder. You can list it here
  instead, but not both. Only `local` follows the `export` of a collection or an object, and `--to`.
- **In a bucket, each file's name ends with a code for its contents**, such as `croak-3f9c2a71d0.mp3`. A new version is a new file.
- **A destination that `validate` finds something wrong with gets nothing** until you fix it. The others still do.

### What the project's code needs to know

`manifest` in `project.md` names a file that describes everything you've published: frame sizes, durations, cues and states. Your code
reads it, so nobody has to copy numbers by hand:

```yaml
manifest: src/assets.json
```

```json
{
 "assetcraft": "manifest",
 "assets": {
  "toad/croak": {"type": "sfx", "file": "toad/croak.mp3"},
  "toad/hop": {"type": "animation", "file": "toad/hop.webp", "sheet": {"width": 64, "height": 64, "columns": 3, "loop": false, "frames": [[0, 93], [1, 62], [2, 124]]}, "cues": {"land": {"frame": 2, "ms": 155}}}
 },
 "states": {
  "toad/croaking": {"loop": false, "ms": 279, "pieces": [{"asset": "toad/hop"}, {"asset": "toad/croak", "volume": 0.7, "starts": 155, "lasts": 510, "on_frame": 2}]}
 }
}
```

`assets` describes each published asset, by name:

| Field | Is |
| --- | --- |
| `type` | Its type, as in the docs |
| `file` | Your project's copy, relative to the manifest's own folder. In a bucket's manifest, the file's full address |
| `pack`, `at`, `bytes` | Instead of `file`, for a sound in a [pack](in-your-game.md#many-small-sounds): the pack, where the sound starts in it, and its length |
| `group` | For a sound effect or a voice of an object with [`packs`](#packs): the ID of the pack it's meant for, or `false` if it stays a file. It's there whether the sound is packed yet or not |
| `sheet` | The frame's width and height, the number of columns, whether it loops, and `frames`: each step's frame, counted from 0, and its duration in ms. Effects also have an `origin` |
| `cues` | The frame and time in ms of each cue |
| `volume` | For a sound: its volume in the sound balance, from 0 to 1. Without it, 1 |
| `light` | `true` if it's added to what's behind it, which most engines call additive blending |
| `pivot` | The point it turns around, in its own frame. Without it, an effect's `origin`, or the middle of the bottom edge |
| `slices` | For stretchable UI from `assetcraft ui`: the size of the piece, and its corners |
| `damage` | For a sheet from `assetcraft damage`: how much damage each frame starts at, and where the holes are |
| `on` | For an overlay: its `file` and `sheet` for each animation or still picture it's on, by name. An overlay with several versions also has `versions`, the first frame of each |
| `points` | For a spot that things follow: the file with its position in each frame, instead of `file` |
| `over` | For a layer that's drawn over another asset frame for frame, such as a rig's damage or what glows in a sequence: that asset's name |
| `spots` | For a rig's movement: each spot's `[x, y, turn]` in every frame, in the frame's pixels, with the turn in degrees, clockwise |

`states` describes how the assets go together. For each state, `loop` says whether it loops, and `ms` is the length of its first piece, or
of one round of a loop. Each of its `pieces` names an `asset` from the list above. The first piece leads. It can have a `size`, and a `turn` and `sways` that apply to the whole state. The
others have:

| Field | Is |
| --- | --- |
| `starts`, `on_frame` | When it starts, in ms after the first piece, and which frame of the first piece is shown then |
| `lasts` | How long it lasts, in ms. Without it, until the first piece is over |
| `each_round` | `true` if it plays again in every round of a loop, such as a footstep. Other pieces in a loop repeat by themselves, such as rain |
| `place` | Its position in the first piece's frame, from the top left. This places an effect's `origin`, or the middle of the bottom edge of anything else |
| `follows`, `offset` | Instead of `place`, the spot it follows, whose asset has the `points`, and its distance from that spot |
| `behind`, `flip`, `size`, `turn`, `sways` | The same as in the state. [In your game](in-your-game.md#things-that-turn-sway-or-shine) has the code for the last two |
| `volume` | How loud to play it, from 0 to 1. The sound balance is already in it, so don't multiply by the asset's own `volume` again. Without it, 1 |

- **The manifest updates by itself** when you publish, export, rename or delete something, or change a state or a cue with a command or on
  the canvas. If you edit a doc by hand, run `assetcraft export`. `validate` tells you when the manifest is out of date. Don't edit it by
  hand.
- **States are complete or left out.** If a piece isn't published, or your project's copy of it is outdated, the state keeps its previous
  version. If there's no previous version that still fits, the state is left out. `validate` and `export` name the piece.
- **It only describes files your project has**, exactly as they are. It never includes drafts, and is the same on every computer.
- **Each name is in it once.** If an animation and a sound share one, only the one in the object's doc is there, and `validate` says so. Give
  the other a name of its own.
- **It never overwrites a file that assetcraft didn't create.**

## Commands

Every command has `--help`. None of these needs a GPU.

**See what's there**

| Command | Does |
| --- | --- |
| `assetcraft list` | Lists every object with its assets and states, and the scenes. Filter with `--collection`, `--type` and `--status`. `--type scene` lists only scenes. For a project with over 150 assets, it lists some of each object's and counts the rest. `--all` lists everything, and `--json` always does |
| `assetcraft list toad --find "deep croak"` | Lists only the toad's assets that have all of these words in their name, their description, or what they were made with, such as a spoken line or a prompt. Without `toad`, it searches the whole project |
| `assetcraft show object:toad` | Shows the toad, with everything that applies to it from the project and its collections. Also takes `project`, a collection, an asset, a state, a scene, or a short name such as `toad` or `toad/croak`. `--published` leaves drafts out. An object with over 150 assets shows some of them, unless you add `--all` |
| `assetcraft validate` | Finds mistakes in the docs, such as a broken reference, a duplicate ID or an unknown field. Exits 1 if there are any |
| `assetcraft left` | Lists [what's still to do](checking.md#assetcraft-left) for the project, or for an object, a state or a scene |
| `assetcraft look toad/croak` | Makes [one enlarged picture](checking.md#assetcraft-look) of every version, for an agent to look at. Also takes a state, `scene:pond-fight`, `toad`, a collection or `project` |
| `assetcraft canvas` | Opens [the canvas](canvas.md). Start at something with `--scene pond-fight`, `--state toad/croaking` or `--show toad/croak` |
| `assetcraft link toad/croak --board "Toad sounds"` | Puts it on [a board](canvas.md#links-from-your-agent) of the canvas, starting the canvas if it isn't running, and prints the link to that board. Also takes a version's file, a state, `toad` or `scene:pond-fight`. Without `--board`, the board is named for what's on it |
| `assetcraft scene preview pond-fight` | Saves a scene or a state as a moving `.webp`, with a page of its moments |

**Change the docs**

| Command | Does |
| --- | --- |
| `assetcraft init [name]` | Starts `project.md`. Use `--here` for one of several projects in a repository |
| `assetcraft new object:toad '{name: The toad, description: It hops.}'` | Starts a file, or adds a state: `object:toad#croaking '{pieces: [{shows: object:toad#croak}]}'`. `--at 1` puts a state first. With a `type`, it adds an entry for an asset that you'll make later |
| `assetcraft change object:toad '{look: Fat.}'` | Replaces the given fields of a file, a state or an asset's entry, and keeps everything else, including comments. `null` removes a field, and `--at 1` puts a state first. It's refused if it would break anything |
| `assetcraft rename <old> <new>` | Changes the ID of a collection, an object, a state or a scene, everywhere |
| `assetcraft scene place pond-fight toad=140,226` | Sets where the toad starts, like dragging it on the canvas |
| `assetcraft scene tune toad/croaking croak.after=300` | Sets where, when and how loud a piece of a state plays |
| `assetcraft balance toad/croak=0.5` | Sets how loud a sound is [beside the others](making.md#balance-the-sounds), everywhere it plays. Takes several at once, and lists them all without any |

**Manage assets**

| Command | Does |
| --- | --- |
| `assetcraft add sign.png --name shop/sign` | Imports a finished picture as a draft. For a sheet, add `--frame 48x32 --ms 90` |
| `assetcraft publish toad --ready` | Publishes every asset that has exactly one draft, for an object and the assets its states use, a state, or a scene |
| `assetcraft export` | Copies published assets to your project. Also takes an asset, an object or a collection. For one asset, `--replace` overwrites a copy that was changed by hand. `--again` also sends what a bucket has lost, and says what's damaged there |
| `assetcraft login cdn` | Saves the keys of a bucket on your computer. `assetcraft logout cdn` deletes them |
| `assetcraft pull` | Gets published files that aren't on this computer from your project's copies or a bucket. `--check` only checks that every bucket has all of them |
| `assetcraft clean <file> --yes` | Deletes one draft in `.assetcraft/drafts/`. With an asset or an object, deletes all its drafts |
| `assetcraft delete toad/croak` | Lists what would be deleted with an asset, a state, a scene or `object:toad`. `--yes` deletes it |

`list`, `show`, `validate` and `left` accept `--json`.

You don't need any docs to start. You can make, list and publish assets without them, and publishing an object's first asset creates its
file. Your agent can write the rest with the `assetcraft-organize` skill.
