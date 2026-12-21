# The format: the project, its collections, objects, assets and scenes

What a project's assets are is written down in its repository, in `.assetcraft/`, as
Markdown files with a few fields at the top. You and your agent write them, and
assetcraft reads them.

| | Is | Such as |
| --- | --- | --- |
| **Project** | All of it, and what's true everywhere. There's one | Bog and Ember |
| **Collection** | Any way you want to divide it up. An object can be in several | The swamp, level 2, enemies, power-ups |
| **Object** | One character, place, thing or screen, put together from its assets | The toad, the swamp's scenery, the main menu |
| **Asset** | One piece of an object, which the project loads | The toad's croak |
| **Scene** | A preview of some part of the project, with any number of objects in it | The fight at the pond |

An asset has **drafts** while you're trying versions of it, and is **published** once you
say one is good. Drafts stay on the computer they're made on, and what's published goes in
git, where it can still be changed and published again. None of that is written in these files.

## A small example

```text
.assetcraft/
  .gitignore                 written by assetcraft: git leaves the drafts out
  project.md
  collections/swamp.md
  collections/enemies.md
  objects/toad.md
  objects/swamp.md
  scenes/pond-fight.md
  drafts/toad/               what you're trying. Git leaves it out
    croak-s1.mp3             one of the versions you're choosing from
    croak-s2.mp3             another
    prompts.jsonl            how each was made
  published/toad/
    idle.webp                the finished one
  sources/toad/
    animation/idle/          what that's made from, to change it later
public/assets/toad/
  idle.webp                  the project's copy, which it loads
```

`drafts/`, `published/` and `sources/` are assetcraft's own: nothing in them is moved or renamed by hand.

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

The project is the nearest folder with a `.assetcraft/` in it, from where you run `assetcraft`
up to the top of the git repository. With none in the repository, it's all of it. So for a project in
a folder of its own, run `assetcraft init --here` there first, and then everything in that
folder. Every path in its docs starts from there.

Once a repository has one like that, a command that's run outside of them starts nothing: it says
which there are.

## What makes a file a doc

Its frontmatter, the part between the two lines of `---`, starts with what it is:
`assetcraft: project`, `collection`, `object` or `scene`. Then comes its `id`, but for the project,
which there's only one of.

- **Where the file is, and what it's called, say nothing.** Move, rename and sort the
  docs in `.assetcraft/` as you like. Nothing breaks. The folders above are only where
  assetcraft puts a doc that it starts itself. Only `drafts/`, `published/` and `sources/` aren't read.
- **An ID is lowercase words joined by hyphens**, such as `bog-toad`. There's one doc of
  each type with an ID, so a collection and an object can both be `swamp`.
- **Anything else is named by its reference**, its type and its ID, the same everywhere:
  `collection:swamp`, `object:toad`, `scene:pond-fight`. An asset is its object's
  reference, `#` and its own ID: `object:toad#croak`. So is a state: `object:toad#croaking`.
- **The body is yours.** Whatever more there is to say goes under the frontmatter, in any
  shape. No tool reads anything out of it, but `show` has it, for an object also what's under its project and
  its collections. Nothing is said in both places.
- Text can be Markdown. Use `>-` for longer text over several lines.

To change an ID, run `assetcraft rename object:toad object:bog-toad`. It changes every
doc that names it, scenes too, and an object's files. A state's goes the same way:
`assetcraft rename object:toad#croaking object:toad#grumbling`.

## The fields

Every doc has these, and needs them, but that the project has no `id`:

| Field | Is |
| --- | --- |
| `assetcraft` | `project`, `collection`, `object` or `scene` |
| `id` | Its ID |
| `name` | What people call it |
| `description` | What it is, in a sentence or two |

Any of them but a scene can have these, for everything that belongs to it. Use the ones that say something:

| Field | Says |
| --- | --- |
| `theme` | The mood, and who it's for |
| `look` | How it's drawn. An object's is what it looks like, in the words that every picture and animation of it uses |
| `colors` | What `--palette` takes: a finished picture, by its path from the project's folder, or a list of hex colors in quotes, `['#203010', '#80a040']` |
| `move` | How things move |
| `sound` | What its sounds are made of |
| `music` | The style, the instruments and the tempo |
| `never` | What to stay away from |

| `export` | Where the project loads its files from. See [Where the project loads it from](#where-the-project-loads-it-from) |
| `manifest` | Only the project's: one file that says how to show all of those. See [What the project's code needs to know](#what-the-projects-code-needs-to-know) |

They add up. The toad has to fit what the project says, then what its collections say, in the
order that it names them, then what its own doc says. Where two can't both be true, the nearest
one to the object counts: its own doc, or else the last of its collections that says anything.
`colors` and `export` are always only the nearest.

A project needs no **collections**. Make one to sort by, or when a part of the project has something of its own to
say. A small game inside a larger one is a collection too.

An **object** also has:

| Field | Is |
| --- | --- |
| `collections` | The collections it's in, as a list |
| `assets` | Its assets, as a list |
| `states` | The ways its assets are put together, as a list. See [States](#states) |

Each **asset** has:

| Field | Is |
| --- | --- |
| `id` (needed) | Its ID, the same as in `--name toad/croak`. Each asset of an object has its own, so a sound that goes with `jump` is `jump-sound`, say |
| `type` (needed) | `sprite`, `animation`, `effect`, `backdrop`, `ui`, `sfx`, `music` or `voice`. An overlay or a sequence is an `animation`. What `assetcraft add` takes in is what its `--type` says |
| `description` | What it is, in enough detail to make it |
| `with` | Another asset it belongs to, or a list of them, such as the animation a sound goes with |
| `cues` | Moments of it that a scene can time other things by, each with the number of its frame: `{hit: 13}`. For an animation that's the number in its `frames.png`, for a sequence its own, and for anything else it counts the sheet's frames from 0 |

What can be worked out isn't written down: an asset's size, its frames, its length, how
many versions there are, whether it's published, and where the project loads it from.

## States

An object's assets are separate files: an animation, the sound that goes with it, the spark where it hits. A
**state** puts them together as people will see and hear them. A campfire burns, with its flames and its
crackle. A menu is open. A robot stands, walks, or kicks with a crash. Any object can have them, whatever it
is, and none has to: one that's a single picture, or a shelf of sounds that others use, does without.

They're in the object's doc, after its assets:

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

**The first state is how the object is** when a scene says nothing else. Each has:

| Field | Is |
| --- | --- |
| `id` (needed) | Its ID, which none of the object's assets can have too: `kicking` for the state that plays `kick` |
| `pieces` (needed) | The assets it's put together from, which can be any object's |
| `description` | What there is to say of it |

**The first piece leads**, and has to be something that's seen. It's where the object stands, and the state
lasts as long as it does. It has only `shows`, and `size` for UI that stretches. The others go along with it,
wherever it goes, and mirrored when it is:

| Field | Is |
| --- | --- |
| `shows` (needed) | The asset |
| `at` | Where it is in the first piece's own frame, in pixels from its top left: the middle of its bottom, or an effect's origin. Without it, it's where the object stands |
| `follows` | A spot on the first piece instead, such as `belly`, which `assetcraft overlay toad/belly --point` finds |
| `offset` | With `follows`, how far it is from that spot, in pixels: `[4, -2]` is 4 to the right and 2 up |
| `behind` | `true` draws it behind the first piece, and not in front |
| `after` | When it comes on: so many ms, or a cue of another piece by its asset's ID, such as `kick.hit`. `kick.hit - 40` is 40 ms before that, and `kick.hit + 40` after it, with a space on both sides of the sign. Nothing comes before the state starts |
| `ms` | For how long. Without it, a loop or a still picture is there for as long as the first piece |
| `flip`, `size`, `volume` | As in a scene |

- **When the first piece plays once, so do the others.** One that's longer than it still plays to its end.
- **When it goes on and on, one with an `after` or an `ms` comes in each of its rounds**, as a footstep does, and
  any other goes on and on by itself, as rain or a crackle does.

`assetcraft scene tune robot/kicking spark.at=96,93 spark.after='kick.hit - 40'` writes such a change, and leaves the rest of the
file as it is. A piece is called by its asset's ID, and the second one of the same asset is `spark:2`. It takes `at`, `follows`, `offset`, `after`, `ms`, `volume`, `flip` and `behind`. `kick.cues.hit=9` moves the cue in the kick's own
entry, for all that waits for it, in the scenes too.

**To build one in the project's code**, `assetcraft show robot/kicking --json --published` has every piece as code needs it:

| | Is |
| --- | --- |
| `file` | What to load: the project's own copy, when it has one |
| `sheet` | How wide and high a frame is, how many are in a row, whether it loops, and `frames`: each step with its frame and its ms. An effect has its `origin` too |
| `cues` | On which frame each comes, and after how many ms |
| `starts`, `lasts` | In ms, from when the state starts |
| `on_frame` | The first piece's frame that it starts on |
| `place` | Where it goes in the first piece's own frame. For one that follows a spot, it's where that is when it comes on, with its `offset` |
| `points` | With `follows`, the file that says where that spot is in each frame. Add the `offset` to it, when there is one |

All frames there are counted from 0 in the sheet. The number of a cue in the docs is a drawing's, which is another one.

A state only says what goes together. It has no status and no file of its own. The project's code can read it from the [manifest](#what-the-projects-code-needs-to-know). What should
be one animation in the project, such as a robot falling to pieces, is a sequence. What isn't part of the
object is the scene's: how far a shot flies, or who gets hurt.

## Scenes

A scene puts objects together as people will see them, at the project's own size, and can play a
short script of what they do: a fight, an arrival, damage that builds up until something breaks.
The [canvas](canvas.md#scenes) plays it. It's only for looking at. The project never loads it,
it has no status, and it always shows the newest version of everything in it, or only what's
published, if you ask for that.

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
| `id`, `name`, `description` (needed) | As in every doc. The canvas finds a scene by them, and by the objects in it |
| `size` (needed) | How wide and high it is, in the project's own pixels |
| `objects` (needed) | What's in it from the start, from back to front. One that's just started has `[]` |
| `script` | What happens: steps, one after the other. Without one, everything stands there and plays by itself |
| `repeat` | `true` starts the script over at its end. Otherwise it stops on its last moment |

Each of the **`objects`** has:

| Field | Is |
| --- | --- |
| `shows` (needed) | What it shows whenever the script has it do nothing else: `object:toad` in its first state, `object:toad#croaking` in another, or `object:toad#idle`, only that asset. A sound plays all the time |
| `at` | Where the middle of its bottom is, or an effect's origin. Without it, it stands in the middle of the scene's bottom, and an effect fills the scene |
| `flip` | `true` mirrors it |
| `wears` | Which version of its overlays is on it, such as `{damage: 2}` |
| `id` | What the script calls it. Without one, that's its object's ID, so only a second one of the same object needs it |
| `size` | For UI that stretches, or something that there's nothing of yet |
| `volume` | A sound's, from 0 to 1 |

In a **step** of the `script`, everything starts together, and the next step begins when every object
in it is done. `wait: 500` is a pause. An object's ID says what it does, as one thing or as a list,
which is a queue:

| Field | Does |
| --- | --- |
| `play` | Plays another of its object's states or assets once |
| `to`, with `ms` | Goes there, by whole pixels, in that time |
| `at` | Puts it there at once |
| `flip`, `wears` | Mirrors it, or changes what it wears, until that's changed again |
| `after` | Waits so many ms, or for a cue of something that's playing in the same step, such as `toad.hit`, or `toad.hit + 40`. A state has the cues of its first piece |
| `ms` | For how long. A loop and a still picture need it, and so does a state that starts with one |
| `stay` | `true` keeps its last frame, instead of going back to what it `shows` |

`add` is for what isn't part of any object's state. It brings on one asset, or a list of them, that's gone when it's over. It doesn't hold the next
step up, unless it's alone in its own:

| Field | Is |
| --- | --- |
| `shows` (needed) | The asset: most often an effect or a sound |
| `at`, and `to` | Where it is, and where it goes, if it moves |
| `follows` | An object it goes along with, `toad`, or a spot on it, `toad.head`, which `assetcraft overlay toad/head --point` finds |
| `behind` | The object it's drawn behind. Otherwise it's in front |
| `after`, `ms`, `flip`, `stay`, `volume` | As above. `stay` keeps it to the end |

Nothing in a scene reacts to anything: there are no hits that count, no input and no physics. What
isn't published and has no drafts on this computer is an outline with its name. What waits for a cue of that
comes when it starts, since only its frames say when the cue is.

## Drafts and published assets

1. **Every version you try is a draft**, in `.assetcraft/drafts/<object>/`. Its number is in
   its name: `croak-s1.mp3`, `croak-s2.mp3`. An animation's earlier takes are kept on your
   computer too.
2. **`assetcraft publish` settles on the one you like**, and deletes the other versions
   of that asset at once, with its clips. The finished file goes in `.assetcraft/published/<object>/`. A version that
   another draft is made from stays until that one is done.
3. **To change it later, work on it again.** The next thing you make of it starts from the
   published one, and is a draft beside it. The project keeps the one it has until you publish
   another. `assetcraft clean toad/croak --yes` throws the draft away, and the published
   one is as it was.
4. **`assetcraft delete toad/croak` takes it out of the project**, with its entry in the doc, once no state, scene or
   sequence uses it anymore. It only says what would go, until `--yes`. A state, a scene and a collection have no files but what's written
   of them, and `assetcraft delete object:toad` takes the toad out with all of its assets.

What a published asset is made from is kept in `.assetcraft/sources/<object>/<kind>/<asset>/`:
its prompt, seed and settings, and an animation's drawings. It's small, and each time you
publish another it's replaced.

### Where the project loads it from

`export` in `project.md` says where the project has its own copy of what's published:

```yaml
export: public/assets/{object}/{asset}
```

The toad's croak goes to `public/assets/toad/croak.mp3` then, each time it's published. Its ending comes by itself.

- **It's from the project's folder**, and can be anywhere in the repository, so `../../public/bog/{object}/{asset}` is fine
  for one of several projects in it.
- **Without it, nothing is copied**: what's published is only in `.assetcraft/published/`. So you can publish before
  there's any code to load it.
- **A collection or an object can have its own**, in its doc. An object's only needs `{asset}`. For one asset, it's
  `assetcraft publish toad/croak --to sounds/croak.mp3`, which is remembered.
- **An overlay has a file for each animation it's on**, and `{asset}` is `walk-hat` and `idle-hat` for those. With `--to`, `{move}` is
  the animation: `--to 'art/toad-{move}-hat.webp'`. One on a still picture has a single file, named after that: `hull-flag`.
- **When it changes, run `assetcraft export`**, which copies everything to its new place. With `--yes`, it also deletes the copies
  that are still at the old one. `assetcraft list` and `validate` say which copies are missing, or aren't the version that's published.
- **An object whose doc isn't written yet waits**, when a collection has its own: it may be in that one. `publish` says so, and once
  the doc has a `description`, with its `collections` if it's in any, `assetcraft export toad/croak` copies it.
- **It never writes over a file that was changed there**, unless git has it as it is.

### What the project's code needs to know

How wide is a frame of the toad's hop, and how long is each one shown? `manifest` in `project.md` is a file that says so for
everything that's published, so nobody has to copy numbers into code:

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

Its `assets` are what's published, by name:

| | Is |
| --- | --- |
| `type` | What it is, as in its doc |
| `file` | The project's copy, by its path from the manifest's own folder |
| `sheet` | How wide and high a frame is, how many are in a row, whether it loops, and `frames`: each step with its frame, counted from 0, and its ms. An effect has its `origin` too |
| `cues` | On which frame each comes, and after how many ms |
| `slices` | For what `assetcraft ui` stretches: how big the piece is, and its corners |
| `damage` | For what `assetcraft damage` made: from how much damage each frame is for, and where the spots are |
| `on` | An overlay has a file for each animation it's on, or one for its still picture, so that's by the name of it: `file`, `sheet`, and with several versions, `versions`: the first frame of each |
| `points` | For a spot that's followed, the file that says where it is in each frame, instead of `file` |

Its `states` say how those go together, as you've put them on the canvas or in the docs. `loop` says whether the state goes on and on, and `ms` how long its
first piece takes, once around for a loop. Each of its `pieces` names its `asset`, whose file and frames are above. The first one leads, and the others have:

| | Is |
| --- | --- |
| `starts`, `on_frame` | When it comes on: how many ms after the first piece begins, and which frame of that is shown then |
| `lasts` | For how many ms. Without it, until the first piece is over |
| `each_round` | `true` when the state loops and this one comes again in every round, such as a footstep. Any other in a loop goes on and on by itself, such as rain |
| `place` | Where it is in the first piece's own frame, from its top left: an effect's `origin`, or else the middle of its bottom |
| `follows`, `offset` | Instead of a `place`, the spot that it goes along with, whose asset has the `points`, and how far from that it is |
| `behind`, `flip`, `volume`, `size` | As in the state |

- **A state is all there, or not at all.** When one of its pieces isn't published, or the project's copy of it is an older version, the state stays as it
  was, or it isn't in the file when there's none from before that still fits. `validate` says which piece it's about, and so does `export`.
- **It's written by itself** whenever something is published, exported, renamed or deleted, or a state or a cue changes, on the canvas too. After changing
  a doc by hand, `assetcraft export` writes it, and `validate` says when it's out of date. Never change it by hand.
- **It has only what the project has a copy of**, as that copy is. Drafts aren't in it, and it's the same on every computer.
- **It never writes over a file that isn't assetcraft's.**

**assetcraft doesn't keep old versions. Git does.** If you may want to go back to a published
version, commit it before you publish another: `.assetcraft/`, and the project's copy. Drafts
are never in git, so a version you didn't publish is gone for good.

### On another computer, or with others

**Publishing is how an asset gets to everyone else**, and to your own other computer. Publish it, commit
`.assetcraft/` with the project's copy, and push: `publish` itself does neither. It doesn't have to be final: publish what's good enough for
now, and publish a better one over it later.

Whoever pulls that can use it, play it in the scenes, and go on with it: retime an animation, touch up its
drawings, make its overlays again. None of that needs a GPU. Only making new versions needs ComfyUI.

`assetcraft list` and the canvas say what the files on this computer say:

| | Is |
| --- | --- |
| `not published` | It's in a doc, and there's nothing of it here. Nobody may have started on it, or someone may have drafts of it on another computer: a doc can't tell |
| `draft` | There are drafts of it here, and it was never published |
| `published` | There's a finished one, in git once it's committed. With newer drafts here, `list` says so |

Besides drafts, two things stay on the computer they were made on: the large pictures
that a sprite was drawn from, and saved voices.

## Commands

| Command | Does |
| --- | --- |
| `assetcraft init [name]` | Starts `project.md`, for you to fill in. With `--here`, in this folder, for one of several projects in a repository |
| `assetcraft list` | Every object with its assets and states, and the scenes. `--collection`, `--type` and `--status` narrow it down, and `--type scene` is only the scenes |
| `assetcraft show object:toad` | The toad, with everything from the project and its collections that it has to fit, and what's written under their frontmatter. Also takes `project`, a collection, an asset, a state or a scene, and `toad` or `toad/croak`. `--published` leaves the drafts out |
| `assetcraft validate` | What's wrong in the docs, such as a reference to nothing, an ID used twice or a field that isn't one. Exits 1 if anything is |
| `assetcraft left` | What's still to do until all of it is published and in the project, and how. Also takes an object, a state or a scene. [More](checking.md#assetcraft-left) |
| `assetcraft look toad/croak` | One enlarged picture of every version, with numbered frames, for an agent to look at. Also takes a state, `scene:pond-fight`, `toad`, a collection or `project`. [More](checking.md#assetcraft-look) |
| `assetcraft canvas` | All of it in the browser, to see beside each other: the assets, the objects in each of their states, and the scenes. Groups the objects and scenes by collection. `--scene pond-fight` opens it at a scene, `--state toad/croaking` at a state, and `--show toad/croak` at anything |
| `assetcraft link toad/croak` | A link that goes right to it on the running canvas. Also takes a version's file, a state, `toad` or `scene:pond-fight`, and with `--review`, goes to the review. [More](canvas.md#links-to-what-your-agent-made) |
| `assetcraft add sign.png --name shop/sign` | Takes in a finished picture that was made somewhere else, as a draft. For a sheet, `--frame 48x32 --ms 90` says how it's cut and timed |
| `assetcraft publish toad --ready` | Publishes what there's one draft of: the toad's own assets, and those of others that its states use. Also takes a state, `toad/croaking`, or a scene, `scene:pond-fight`, for all that's seen or heard in it |
| `assetcraft clean <file> --yes` | Throws away one version, by its file in `.assetcraft/drafts/`. With an asset or an object, all its drafts |
| `assetcraft delete toad/croak` | What would go if it were taken out of the project, and with `--yes`, takes it out. Also takes a state, `toad/croaking`, a scene, or `object:toad` for all of it |
| `assetcraft export` | Copies what's published to where the project loads it. Also takes an asset, an object or a collection. For one asset, `--replace` also writes over a copy that was changed by hand |
| `assetcraft scene preview pond-fight` | The scene as a moving `.webp`, and a page of its moments. Also takes a state, `toad/croaking` |
| `assetcraft scene place pond-fight toad=140,226` | Writes where the toad starts, and leaves the rest of the file as it is. It's what dragging it on the canvas does |
| `assetcraft scene tune toad/croaking croak.after=300` | Writes where, when and how loud a piece of a state comes on, and leaves the rest of the file as it is |
| `assetcraft rename <old> <new>` | Changes an ID everywhere: a collection's, an object's, a state's or a scene's |
| `assetcraft new object:toad '{name: The toad, description: It hops.}'` | Starts a doc, or a state: `object:toad#croaking '{pieces: [{shows: object:toad#croak}]}'`. `--at 1` puts a state first. With a `type`, it's the entry of an asset that's still to be made |
| `assetcraft change object:toad '{look: Fat.}'` | Changes these fields of a doc, a state or an asset's entry, each to all of its new value, and leaves the rest of the file as it is, with its comments. `null` takes one out, and `--at 1` puts a state first. It's refused when it breaks anything, in a scene too |

`list`, `show`, `validate` and `left` take `--json`. Nothing here needs a GPU. You can
always write in a doc yourself too, or ask your agent, which has the `assetcraft-organize` skill for it.

A project doesn't need any docs to begin with. What has none is still made, listed and
published, and publishing the first asset of an object starts its doc.
