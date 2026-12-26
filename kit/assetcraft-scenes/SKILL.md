---
name: assetcraft-scenes
description: Lay out and play a scene, a preview of some part of a game or any other project with any number of its objects in it at their true size - two robots trading blows on a rooftop, a shop with its keeper and its music, a title screen, damage building up until something breaks. Use when the user wants to see how assets look, move and sound together as they would in the project, wants to try a mock fight, a walk-in, a hit with its effect and sound, or where things stand, wants something in a scene moved, timed, mirrored or repeated, or asks for a scene, a mock-up, a staging or a preview of a level, a moment or a screen. It makes no art and no code. To join one object's animation with its own sound and effects, for every scene, write it a state with assetcraft-organize. To make one animation and its sheet out of several things, such as a character falling apart, use the sequence in assetcraft-pixel-animation.
---

# Scenes: part of the project, with its objects in it

A scene shows some of the project's objects together, at the project's own size, and can play a short script of what they do. It's only for looking at. Nothing is made from it, the project never loads it, and nothing in it is published. It always shows the newest drafts, so a new version of a walk is in every scene at once.

It's like a very simple game loop: several things act at once, each can have a queue, and it can repeat. But nothing reacts to anything. There are no hits that count, no input and no physics, and the script says what happens and when.

```bash
# Run it in the project's repository. None of it uses the GPU.
assetcraft list --type scene              # the scenes there are, by ID and name
assetcraft show toad                      # what an object has to show: its states, animations, overlays, effects and sounds
assetcraft validate                       # what's wrong in a scene. Run it after every change to one
assetcraft show scene:pond-fight          # who's in it, and what happens when, in ms
assetcraft look scene:pond-fight          # for you: its moments, as large as they fit. --at 400,460,520 is only these, and --grid has places to read off
assetcraft scene preview pond-fight       # all of it as a moving .webp for the user, without sounds, and a page of its moments
assetcraft left scene:pond-fight          # what's left until all that's in it is published
assetcraft scene place pond-fight toad=140,226 frog=300,226    # where things start, without touching the rest of the file
assetcraft link scene:pond-fight --board "Pond fight"  # for the user: on that board of the canvas, where it plays with its sounds
```

**A scene is made of objects, and an object's states are what it does**: a slap with its sound and its splash, a walk with its footsteps. They're in the object's doc, and `assetcraft-organize` says how to write one. When an animation always comes with the same sound or effect, give the object a state first, and use that here: it's written once, and every scene has it.

## Showing the user: always on the canvas

**Whatever you show the user goes on the canvas, on a board of its own, with the link to that board**, whether it's published, a draft or only an idea being tried: every option of a picture, an animation, an effect or a sound, and the states and scenes they're in. The canvas has boards as a browser has tabs, and the user's own are never changed.

- **Never ask the user to look at, listen to, compare, pick, review or approve anything without the link to the board that has it.** Saying what you made, or giving paths to its files, is never instead of that link: a file shows one version alone, and the board shows them all together, where the user can change them. That goes for every message that waits on the user, after the first round and after the tenth.
- **Before you ask, run `assetcraft link` with all that you're asking about, on the board you're working on with the user**, such as `assetcraft link troll/idle troll/roar --board "Troll idle options"`, and give the link it prints. Every option goes on the same board, in one link: never a link for each. Each round goes on the same board, by the same name. An asset that's on it already has its new versions there by itself, and running `link` with it again changes nothing. Start another board for something else.
- **Give the link first, as a markdown link that says what's on the board**, such as `[the troll's idle options on the canvas](http://127.0.0.1:4747/#board:troll-idle-options)`, then what to look at there and what you're asking, and the files only after that, if at all. Never put a link together yourself, since the address isn't always the same.
- **The canvas only shows things: the user picks by telling you**, such as which versions to keep, which to throw away and what to try again. Publish and throw away only what they said, as `assetcraft-publish` says.
- **Call each version by its label**, as the board and `assetcraft show` have it, such as B or "big ears", and never by its seed, its file or where it is on the board. A new one is called a letter. Once you've looked at it, call it what makes it different, in a few words: `assetcraft label troll/idle@B "big ears"`. The user can rename one on the board too, so read the labels again with `assetcraft show` before you go on. `publish`, `clean`, `link` and `look` take one as `"<object>/<asset>@<label>"`, and the others take its file, which `assetcraft show` has beside its label.
- Each command that makes a version, and `assetcraft look`, end with the link to the board that has it, or with the `assetcraft link` that puts it on one. Run that, and give the link.
- **When the canvas isn't running, `link` starts it**, opened at that board in the user's browser. When it's running, the board opens beside the user's others, with a dot on its tab. Never run `assetcraft canvas` yourself, and never stop it: it stops by itself an hour after nobody has it open. When `link` says it wasn't started, give the user the command it says opens it.

## Writing one

It's a doc like the project's others: Markdown in `.assetcraft/scenes/`, named after its ID. Write the file, then run `validate`. The user can start one on the canvas too, and change all of it there, so read a file again before you change it.

```markdown
---
assetcraft: scene
id: pond-fight
name: Fight at the pond
description: The toad hops over, slaps the frog, and hops off again, leaving it muddy.
size: [427, 240]
repeat: true
objects:
  - {shows: object:pond#pond}
  - {shows: object:toad, at: [60, 226]}
  - {shows: object:frog, at: [300, 226], flip: true}
  - {id: rain, shows: object:pond#rain, volume: 0.3}
script:
  - toad: {play: hopping, to: [240, 226], ms: 1600}
  - wait: 300
  - toad: {play: slapping}
    frog: {play: getting-hurt, after: toad.hit, wears: {mud: 1}}
    add: {shows: object:pond#splash, at: [270, 190], after: toad.hit}
  - toad:
      - {play: hopping, flip: true, to: [60, 226], ms: 1600}
      - {flip: false}
    add: {shows: object:pond#flies, follows: frog.head, ms: 1500}
---
```

- **`id`, `name` and `description` are needed.** The ID is lowercase words joined by hyphens, and the project has only one scene with it: it's what every command takes, and `scene:pond-fight` names it anywhere. The name is what the user calls it, and the description says what's seen. Make all three say which moment of the project it is, not `test` or `scene-2`: the user finds it on the canvas by them, and by who's in it.
- **`size`** is the project's screen, or the part of it that's shown, in the project's own pixels. Take it from the project's code or its backdrop.
- **`objects`** is what's in it from the start, **from back to front**, so the backdrop comes first. Each `shows` what it goes back to whenever it isn't doing something else: `object:toad` is the toad in its first state, `object:toad#croaking` in another, and `object:toad#idle` only that asset, without what goes with it.
- **`at`** is where it stands: the middle of the bottom of its own frame. An effect is put by its origin, and without `at` it fills the scene, as rain does. A backdrop needs none.
- **`turn: 30`** has it turned that many degrees to the right, around its asset's `pivot`, or else the place it's put by.
- **`repeats: true`** has it go on sideways without end: the ground, a row of hills, a fence. One picture is enough, made with `assetcraft backdrop repeat` so that no seam shows.
- **`scroll`** is how far it goes by when the view moves, as below. Without it, that's 1, with the view. `0.25` is far away, `1.5` is nearer than everything else, and `0` stays where it is in the picture, such as the sky or a menu.
- **`flip: true`** mirrors it. Art that faces right walks left that way. It stays mirrored until it's told otherwise: walking left doesn't turn it around.
- **`wears: {damage: 2}`** puts version 2 of an overlay on it, and it stays on through everything it does next. `0` takes it off.
- **An `id` of an object** is only needed when the script has to tell two of the same object apart. Without one, the script uses the object's own.
- **A sound among the `objects`** plays all the time, as ambience or music. `volume` is from 0 to 1, and is only for this scene, on top of how loud the sound is in the project's balance.
- **`repeat: true`** starts it over. Without it, it stops on its last moment.

## The script

A list of steps, one after the other. **Everything in a step starts together**, and the next step starts when all its objects are done. `wait: 300` is a pause.

| What an object does | |
| --- | --- |
| `play: slapping` | Plays that state of its own once, or that asset, then goes back to what it `shows`. With `stay: true`, it keeps its last frame instead |
| `to: [240, 226], ms: 1600` | Goes there in that time. With `play: walking`, it walks there |
| `at: [240, 226]` | Is there at once |
| `turn: 90, ms: 400` | Turns until it's at 90 degrees, clockwise, and stays so. Without a time, at once |
| `ease: out` | With `to` or `turn`: slows down at its end, as a car that stops. `in` starts slowly, `both` does both, and without it, it goes at one speed |
| `flip: true`, `wears: {damage: 2}` | As above, from now on |
| `after: 400`, `after: toad.hit` | Starts that many ms later, or when that cue comes. `toad.hit - 40` is 40 ms before it, and `toad.hit + 40` after |
| A list of them | A queue: one after the other, while others in the same step do something else |

A loop or a still picture goes on forever, and so does a state that starts with one, so say for how many `ms`.

**`add`** is for what comes on, plays once and is gone, and isn't part of what any object does: a shot that flies across, a blast, thunder. It takes assets, not states.

| What's added | |
| --- | --- |
| `at: [270, 190]` | Where its origin is |
| `at: [120, 180], to: [300, 180], ms: 500` | Flies from one to the other |
| `follows: toad` | Goes along with the toad, also when it's mirrored. With `at`, it's a place in the toad's own frame |
| `follows: toad.head` | Goes along with a spot on its body |
| `behind: toad` | Is drawn behind the toad, and not in front of everything |
| `ms: 2000`, `stay: true` | For that long, or to the end. A loop needs one of the two |
| `turn: 45`, `ease: out`, `scroll: 0.25` | As above. `turn` is how it's turned all the time, and `ease` goes with a `to` |

What's added holds nothing up, unless it's alone in its step.

**`view`** moves what's seen of the scene, as a camera does, when there's more of it than fits in the picture: a street that someone walks down, a train that comes into a station, a long page.

```yaml
objects:
  - {shows: object:pond#sky, scroll: 0}
  - {shows: object:pond#hills, scroll: 0.25, repeats: true}
  - {shows: object:pond#shore, repeats: true}
  - {shows: object:toad, at: [120, 226]}
script:
  - view: {to: [400, 0], ms: 3000, ease: both}
    toad: {play: hopping, to: [520, 226], ms: 3000, ease: both}
```

It starts at `[0, 0]`, and takes `to` with `ms`, `at`, `after` and `ease`, or a list of them. Places are the scene's, wherever the view is, so the toad above stays 120 from the left of the picture. The next step waits for it too. **Never have the ground, the hills and everything else move the other way instead**: that takes a line for each of them, and they never stop together. An object whose ID is `view` needs another `id`.

## What moves without an animation

Try these before you make an animation for it. They need only a still picture, and cost nothing:

- **It floats, rocks, swings or trembles**: `sways`, in the object's state, which `assetcraft-organize` has. It goes on through whatever the object does here, and the project's code gets the same numbers.
- **It turns**, such as the hand of a clock, a crane or a wheel: `turn` here, or in the state when it's always so. Its asset's `pivot` is where it's fixed.
- **It shines**, such as a flame, a lamp or a flash: `light: true` in its asset's entry, and it brightens what's behind it.

## Cues: hits that land when they should

A cue names a frame of an animation, in its object's doc, beside the asset:

```yaml
  - id: slap
    type: animation
    cues: {hit: 13}
```

Then `after: toad.hit` in a scene is that moment, and it's still right after the animation is made faster. The toad has to play the slap in the same step, by itself or in a state that starts with it. A state's own pieces wait for it as `slap.hit`.

- **Look for the frame. Don't guess it.** `assetcraft look toad/slap` has each frame with its number, which is what a cue takes, and the hit is the first one where the arm is all the way out.
- Name what happens, such as `hit`, `fire`, `land` or `step`, the same for every object that does it.

## Spots that effects follow

`follows: toad.head` needs to know where the head is in every frame. `assetcraft overlay toad/head --point 78,50` finds that out, from that pixel of the starting sprite, without any art. Put it in the object's doc too, as an `animation`. `assetcraft-pixel-animation` has more. It's worth it for sparks from a wound, a flame on a torch or a muzzle flash. For a single hit, `at` will do.

## The steps

1. **Look for one that's there already**, with `assetcraft list --type scene`, and change that when it's the same moment of the project. Then **`assetcraft show`** for each object that's to be in it. Use only what's there, and never make art for a scene without being asked. What an object does with a sound or an effect of its own is a state: write the ones that are missing. What there's nothing of here can be in it all the same: it's an outline with its name, which shows what's still missing.
2. **Set the stage first**: the backdrop, and who stands where. Put feet on the floor that's drawn, and look at how far an attack reaches to see how close two fighters have to be.
3. **Then the script, a step at a time**: who comes in, what they do, what answers it. Keep it under about 20 s. Two short scenes say more than one long one.
4. **`validate`, then look at it yourself**, with `assetcraft look scene:<id>`. When the view has moved, `--grid` still counts from the picture's left top, so add where the view is for a place in the scene. Check that feet stay on the floor, that each hit touches what it hits, that nobody slides while standing, and that whoever goes left faces left. Fix that before the user sees it.
5. **Show the user**, with the link to it on the canvas: `assetcraft link scene:<id> --board <name>` prints it, and then so does the last line of `look`. It shows every change by itself, and has every scene under *Scenes* in its sidebar. To give one another ID, use `assetcraft rename scene:pond-fight scene:pond-duel`.

`note:` lines say what isn't shown as it will be, such as an asset that isn't published and has no drafts on this computer. They aren't mistakes. What waits for a cue of one of those comes when it starts, until there are frames to say when.

## What the user can do there

A scene goes on the canvas like everything else, at the same size, so it can be seen beside its assets, and branches out to the objects in it. They select it, and then play it, stop it at any moment, and turn its sounds off. It has the newest drafts. They can click anything in it to see all that it's made of, try another of its states or assets, or another stage of damage, in its place, hear its sounds, and go from there to any of it on the canvas.

A double-click opens it in the editor, where they can change all that its file says: what's in it and what's in front, each step, who does what in it, when, where to and for how long, and the effects and sounds that come on by themselves. From there they can open an object's state, and change when, where and how loud its effects and sounds come on, for every scene that has it. *Add scene* in the sidebar starts a new one.

**Whatever they change in the editor is written in the scene's file at once**, and so is where things stand when they drag them on the canvas. So read that file again before you change it, and leave what they changed as it is. What they only try in the details on the canvas isn't written anywhere: when they say "keep that one", you write it.

## What to change when something's off

| They say | Change |
| --- | --- |
| "He stands too high", "move him left" | `assetcraft scene place`, for where he starts. The `to` of the steps after that, in the file |
| "The hit comes too late" | Its cue, if that's the wrong frame. Otherwise `after`, such as `toad.hit - 40`, here or in the object's state, wherever the hit is. For a state, `assetcraft scene tune` writes both |
| "His punch is too slow" | The animation, for every scene and the project: `assetcraft animate retime` |
| "It stops too suddenly" | `ease: out`, on the `to` of whatever stops, and on the `view` that goes along with it |
| "The hills should go by more slowly" | Their `scroll`: less is farther away |
| "It should bob a little", "it's stiff" | `sways`, in its state: `assetcraft scene tune boat/afloat hull.sways.by=0,2 hull.sways.ms=2600` |
| "It should glow" | `light: true`, in its asset's entry |
| "He slides on the ice" | `ms` of his walk: a step of the animation has to cover about as much as the ground he makes |
| "The blast is too quiet" | Everywhere: `assetcraft balance combat/blast=0.8`, or make the others quieter, since 1 is the most. Only in one place: its `volume`, in the object's state or here, which the project doesn't get from a scene |
| "Now make it work like this in the game" | The project's code, from each object's state: `assetcraft-organize` says how. Who does what, and when, is the game's to decide, and not the script's |
| "I like that" about an asset | Publish the asset, with `assetcraft-publish`. A scene has no status of its own |
| "I like all of it", "publish what's in this fight" | `assetcraft publish scene:<id> --ready`, once they've agreed to what that is: `assetcraft-publish` says how |

It's committed with the project, as the other docs are. Don't commit it unless the user asks.
