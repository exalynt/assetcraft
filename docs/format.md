# The format: collections, groups, objects, assets and scenes

What a project's assets are is written down in its repository, in `.assetcraft/`, as
Markdown files with a few fields at the top. You and your agent write them, and
assetcraft reads them.

| | Is | Such as |
| --- | --- | --- |
| **Collection** | All that should look, feel and sound like one thing: most often the whole project | Bog and Ember |
| **Group** | Any way you want to divide it up | The swamp, level 2, enemies, power-ups |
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
  collections/bog-and-ember.md
  groups/swamp.md
  groups/enemies.md
  objects/toad.md
  objects/swamp.md
  scenes/pond-fight.md
  assets/                    assetcraft's own. Nothing in it is moved or renamed by hand
    toad/
      croak-s1.mp3           a draft: one of the versions you're choosing from
      croak-s2.mp3           another
      prompts.jsonl          how each was made
      animation/idle/        what the published one is made from, which git keeps
art/
  toad-idle.webp             the published one, which the project loads
```

`collections/bog-and-ember.md`:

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

The lantern's story is in `design/story.md`.
```

`groups/swamp.md`:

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

`objects/toad.md`:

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
up to the top of the git repository. With none, it's the whole repository. So for a project in
a folder of its own, make one there first, `mkdir .assetcraft`, and run everything in that
folder. "The top of the repository" then means the top of that folder.

## What makes a file a doc

Its frontmatter, the part between the two lines of `---`, starts with what it is:
`assetcraft: collection`, `group`, `object` or `scene`. Then comes its `id`.

- **Where the file is, and what it's called, say nothing.** Move, rename and sort the
  docs in `.assetcraft/` as you like. Nothing breaks. The folders above are only where
  assetcraft puts a doc that it starts itself. Only `.assetcraft/assets/` isn't read.
- **An ID is lowercase words joined by hyphens**, such as `bog-toad`. There's one doc of
  each type with an ID, so a group and an object can both be `swamp`.
- **Anything else is named by its reference**, its type and its ID, the same everywhere:
  `collection:bog-and-ember`, `group:swamp`, `object:toad`, `scene:pond-fight`. An asset is its object's
  reference, `#` and its own ID: `object:toad#croak`. So is a state: `object:toad#croaking`.
- **The body is yours.** Whatever more there is to say goes under the frontmatter, in any
  shape. No tool reads anything out of it, and nothing is said in both places.
- Text can be Markdown. Use `>-` for longer text over several lines.

To change an ID, run `assetcraft rename object:toad object:bog-toad`. It changes every
doc that names it, scenes too, and an object's files.

## The fields

Every doc has these, and needs them:

| Field | Is |
| --- | --- |
| `assetcraft` | `collection`, `group`, `object` or `scene` |
| `id` | Its ID |
| `name` | What people call it |
| `description` | What it is, in a sentence or two |

Any of them but a scene can have these, for everything that belongs to it. Use the ones that say something:

| Field | Says |
| --- | --- |
| `theme` | The mood, and who it's for |
| `look` | How it's drawn. An object's is what it looks like, in the words that every picture and animation of it uses |
| `colors` | What `--palette` takes: a finished picture, by its path from the top of the repository, or a list of hex colors in quotes, `['#203010', '#80a040']` |
| `move` | How things move |
| `sound` | What its sounds are made of |
| `music` | The style, the instruments and the tempo |
| `never` | What to stay away from |

They add up. The toad has to fit what its collection says, then what its groups say,
then what its own doc says. Where two can't both be true, the nearest one to the
object counts, and `colors` is always only the nearest.

A **group** also has:

| Field | Is |
| --- | --- |
| `kind` (needed) | What groups like this one are called, in one word of your own, such as `level`, `chapter` or `role`. assetcraft never takes it to mean anything. It's a heading to sort by |
| `within` | The collection it's in |

An **object** also has:

| Field | Is |
| --- | --- |
| `within` | The collection it's in. With only one collection in the repository, that's the one, and this can be left out |
| `groups` | The groups it's in, as a list |
| `assets` | Its assets, as a list |
| `states` | The ways its assets are put together, as a list. See [States](#states) |

Each **asset** has:

| Field | Is |
| --- | --- |
| `id` (needed) | Its ID, the same as in `--name toad/croak`. Each asset of an object has its own, so a sound that goes with `jump` is `jump-sound`, say |
| `type` (needed) | `sprite`, `animation`, `effect`, `backdrop`, `ui`, `sfx`, `music` or `voice`. An overlay or a sequence is an `animation` |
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
| `behind` | `true` draws it behind the first piece, and not in front |
| `after` | When it comes on: so many ms, or a cue of another piece by its asset's ID, such as `kick.hit` |
| `ms` | For how long. Without it, a loop or a still picture is there for as long as the first piece |
| `flip`, `size`, `volume` | As in a scene |

- **When the first piece plays once, so do the others.** One that's longer than it still plays to its end.
- **When it goes on and on, one with an `after` or an `ms` comes in each of its rounds**, as a footstep does, and
  any other goes on and on by itself, as rain or a crackle does.

A state only says what goes together. It has no status and makes no file, and the project doesn't load it. What should
be one animation in the project, such as a robot falling to pieces, is a sequence. What isn't part of the
object is the scene's: how far a shot flies, or who gets hurt.

## Scenes

A scene puts objects together as people will see them, at the project's own size, and can play a
short script of what they do: a fight, an arrival, damage that builds up until something breaks.
The [canvas](../README.md#scenes) plays it. It's only for looking at. The project never loads it,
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
| `objects` (needed) | What's in it from the start, from back to front |
| `script` | What happens: steps, one after the other. Without one, everything stands there and plays by itself |
| `repeat` | `true` starts the script over at its end. Otherwise it stops on its last moment |
| `within` | The collection it's in, as for an object |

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
| `after` | Waits so many ms, or for a cue of something that's playing in the same step, such as `toad.hit`. A state has the cues of its first piece |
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

1. **Every version you try is a draft**, in `.assetcraft/assets/<object>/`. Its number is in
   its name: `croak-s1.mp3`, `croak-s2.mp3`. An animation's earlier takes are kept on your
   computer too.
2. **`assetcraft publish` puts the one you like in the project**, and deletes the other versions
   of that asset at once, with its clips. A version that
   another draft is made from stays until that one is done.
3. **To change it later, work on it again.** The next thing you make of it starts from the
   published one, and is a draft beside it. The project keeps the one it has until you publish
   another. `assetcraft clean toad/croak --yes` throws the draft away, and the published
   one is as it was.

What a published asset is made from is kept in `.assetcraft/assets/<object>/<kind>/<asset>/`:
its prompt, seed and settings, and an animation's drawings. It's small, and each time you
publish another it's replaced.

**assetcraft doesn't keep old versions. Git does.** If you may want to go back to a published
version, commit it before you publish another: the project's file, and `.assetcraft/`. Drafts
are never in git, so a version you didn't publish is gone for good.

### On another computer, or with others

**Publishing is how an asset gets to everyone else**, and to your own other computer. Publish it, commit
the project's file with `.assetcraft/`, and push: `publish` itself does neither. It doesn't have to be final: publish what's good enough for
now, and publish a better one over it later.

Whoever pulls that can use it, play it in the scenes, and go on with it: retime an animation, touch up its
drawings, make its overlays again. None of that needs a GPU. Only making new versions needs ComfyUI.

`assetcraft list` and the canvas say what the files on this computer say:

| | Is |
| --- | --- |
| `not published` | It's in a doc, and there's nothing of it here. Nobody may have started on it, or someone may have drafts of it on another computer: a doc can't tell |
| `draft` | There are drafts of it here, and it was never published |
| `published` | The project has it. With newer drafts here, `list` says so |

Besides drafts, two things stay on the computer they were made on: the large pictures
that a sprite was drawn from, and saved voices.

## Commands

| Command | Does |
| --- | --- |
| `assetcraft init [name]` | Starts a project's collection for you to fill in, and moves what an older assetcraft left in `.assets/` |
| `assetcraft list` | Every object with its assets and states, and the scenes. `--collection`, `--group`, `--type` and `--status` narrow it down, and `--type scene` is only the scenes |
| `assetcraft show object:toad` | The toad, with everything from its collection and groups that it has to fit. Also takes a collection, a group, an asset, a state or a scene, and `toad` or `toad/croak` |
| `assetcraft validate` | What's wrong in the docs, such as a reference to nothing, an ID used twice or a field that isn't one. Exits 1 if anything is |
| `assetcraft canvas` | All of it in the browser, to see beside each other: the assets, the objects in each of their states, and the scenes. Sorts the assets by collection, by each `kind` of group, by object and by type. `--scene pond-fight` opens it at a scene, and `--state toad/croaking` at a state |
| `assetcraft scene preview pond-fight` | The scene as a moving `.webp`, and a page of its moments. Also takes a state, `toad/croaking` |
| `assetcraft scene place pond-fight toad=140,226` | Writes where the toad starts, and leaves the rest of the file as it is. It's what Save does on the canvas |
| `assetcraft rename <old> <new>` | Changes an ID everywhere |

`list`, `show` and `validate` take `--json`. Nothing here needs a GPU. There's no command to
write a doc: open it, or ask your agent, which has the `assetcraft-organize` skill for it.

A project doesn't need any docs to begin with. What has none is still made, listed and
published, and publishing the first asset of an object starts its doc.
