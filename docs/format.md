# The format: collections, groups, objects and assets

What a game's assets are is written down in its repository, in `.assetcraft/`, as
Markdown files with a few fields at the top. You and your agent write them, and
assetcraft reads them.

| | Is | Such as |
| --- | --- | --- |
| **Collection** | All that should look, feel and sound like one thing: most often the whole game | Bog and Ember |
| **Group** | Any way you want to divide it up | The swamp, level 2, enemies, power-ups |
| **Object** | One character, place, thing or screen | The toad, the swamp's scenery, the main menu |
| **Asset** | One piece of an object, which the game loads | The toad's croak |

An asset is a **draft** while you're trying versions of it, and **accepted** once you
say one is good. Those are the only two states. An asset that's written down and
has neither is still to be made.

## A small game

```text
.assetcraft/
  .gitignore                 written by assetcraft: git leaves the drafts out
  collections/bog-and-ember.md
  groups/swamp.md
  groups/enemies.md
  objects/toad.md
  objects/swamp.md
  assets/                    assetcraft's own. Nothing in it is moved or renamed by hand
    toad/
      croak-s1.mp3           a draft: one of the versions you're choosing from
      croak-s2.mp3           another
      prompts.jsonl          how each was made
      animation/idle/        what the accepted one is made from, which git keeps
art/
  toad-idle.webp             the accepted one, which the game loads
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
    status: accepted
    description: Slow breathing, with a blink now and then.
  - id: croak
    type: sfx
    status: draft
    description: Low and wet, half a second.
    with: object:toad#idle
  - id: tongue-grab
    type: animation
    description: It leans back and holds it, then its tongue shoots out to the right and snaps back.
---

Animations start from `art/toad.webp`, `--crop 0,0,64,64`, facing right.
```

## Several games in one repository

The game is the nearest folder with a `.assetcraft/` in it, from where you run `assetcraft`
up to the top of the git repository. With none, it's the whole repository. So for a game in
a folder of its own, make one there first, `mkdir .assetcraft`, and run everything in that
folder. "The top of the repository" then means the top of that folder.

## What makes a file a doc

Its frontmatter, the part between the two lines of `---`, starts with what it is:
`assetcraft: collection`, `group` or `object`. Then comes its `id`.

- **Where the file is, and what it's called, say nothing.** Move, rename and sort the
  docs in `.assetcraft/` as you like. Nothing breaks. The folders above are only where
  assetcraft puts a doc that it starts itself. Only `.assetcraft/assets/` isn't read.
- **An ID is lowercase words joined by hyphens**, such as `bog-toad`. There's one doc of
  each type with an ID, so a group and an object can both be `swamp`.
- **Anything else is named by its reference**, its type and its ID, the same everywhere:
  `collection:bog-and-ember`, `group:swamp`, `object:toad`. An asset is its object's
  reference, `#` and its own ID: `object:toad#croak`.
- **The body is yours.** Whatever more there is to say goes under the frontmatter, in any
  shape. No tool reads anything out of it, and nothing is said in both places.
- Text can be Markdown. Use `>-` for longer text over several lines.

To change an ID, run `assetcraft rename object:toad object:bog-toad`. It changes every
doc that names it, and an object's files.

## The fields

Every doc has these, and needs them:

| Field | Is |
| --- | --- |
| `assetcraft` | `collection`, `group` or `object` |
| `id` | Its ID |
| `name` | What people call it |
| `description` | What it is, in a sentence or two |

Any doc can have these, for everything that belongs to it. Use the ones that say something:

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
| `kind` (needed) | What groups like this one are called, in one word of your own, such as `level`, `scene` or `role`. assetcraft never takes it to mean anything. It's a heading to sort by |
| `within` | The collection it's in |

An **object** also has:

| Field | Is |
| --- | --- |
| `within` | The collection it's in. With only one collection in the repository, that's the one, and this can be left out |
| `groups` | The groups it's in, as a list |
| `assets` | Its assets, as a list |

Each **asset** has:

| Field | Is |
| --- | --- |
| `id` (needed) | Its ID, the same as in `--name toad/croak`. Each asset of an object has its own, so a sound that goes with `jump` is `jump-sound`, say |
| `type` (needed) | `sprite`, `animation`, `effect`, `backdrop`, `ui`, `sfx`, `music` or `voice`. An overlay or a sequence is an `animation` |
| `status` | `draft` or `accepted`. **assetcraft writes it.** Without one, it's still to be made |
| `description` | What it is, in enough detail to make it |
| `with` | Another asset it belongs to, or a list of them, such as the animation a sound goes with |

What can be worked out isn't written down: an asset's size, its frames, its length, how
many versions there are, and where the game loads it from.

## Drafts and accepted ones

1. **Every version you try is a draft**, in `.assetcraft/assets/<object>/`. Its number is in
   its name: `croak-s1.mp3`, `croak-s2.mp3`. An animation's earlier takes are kept on your
   computer. None of that is in the doc, which only says `status: draft`.
2. **`assetcraft accept` puts the one you like in the game**, and deletes the other versions
   of that asset at once, with its clips. The doc says `status: accepted`. A version that
   another draft is made from stays until that one is done.
3. **To change it later, work on it again.** The next thing you make of it starts from the
   accepted one, and it's a draft again. The game keeps the one it has until you accept
   another. `assetcraft clean toad/croak --yes` throws the draft away, and you have the
   accepted one back.

What an accepted asset is made from is kept in `.assetcraft/assets/<object>/<kind>/<asset>/`:
its prompt, seed and settings, and an animation's drawings. It's small, and each time you
accept another it's replaced.

**assetcraft doesn't keep old versions. Git does.** If you may want to go back to an accepted
version, commit it before you accept another: the game's file, and `.assetcraft/`. Drafts
are never in git, so a version you didn't accept is gone for good.

## Commands

| Command | Does |
| --- | --- |
| `assetcraft init [name]` | Starts a game's collection for you to fill in, and moves what an older assetcraft left in `.assets/` |
| `assetcraft list` | Every object and its assets. `--collection`, `--group`, `--type` and `--status` narrow it down |
| `assetcraft show object:toad` | The toad, with everything from its collection and groups that it has to fit. Also takes a collection, a group or an asset, and `toad` or `toad/croak` |
| `assetcraft validate` | What's wrong in the docs, such as a reference to nothing, an ID used twice or a field that isn't one. Exits 1 if anything is |
| `assetcraft canvas` | All of it in the browser, to see beside each other. Sorts by collection, by each `kind` of group, by object and by type |
| `assetcraft rename <old> <new>` | Changes an ID everywhere |

`list`, `show` and `validate` take `--json`. Nothing here needs a GPU. There's no command to
write a doc: open it, or ask your agent, which has the `assetcraft-organize` skill for it.

A game doesn't need any docs to begin with. What has none is still made, listed and
accepted, and accepting the first asset of an object starts its doc.
