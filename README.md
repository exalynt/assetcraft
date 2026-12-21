<h1 align="center">
  <img src="docs/logo/assetcraft-logo.svg" alt="assetcraft" width="560">
</h1>

Pixel art, animations, effects and sounds, for games and anything else that needs
them, made on your own GPU by asking your coding agent for them: Claude Code, Codex,
Cursor, or another that loads skills. There are no credits to buy: the models run
locally in [ComfyUI](https://github.com/comfyanonymous/ComfyUI).

```text
"Make a robot bad guy with a walk, an attack and sounds"

.assetcraft/drafts/robot/
  robot.png           the sprite, 128x128 on transparency
  walk.webp           the animation, to watch
  walk-sheet.webp     its sprite sheet, for your code to load
  smash.webp
  smash-sheet.webp
  smash-sound-s1.mp3  two versions of a sound, to choose from
  smash-sound-s2.mp3
```

Try as many versions as you like. Those are drafts, and git ignores them. Say which
one is good, and it's published for your project to load, while the rest are deleted. You can
go on changing it whenever you want.

## What you get

| Skill                         | What it makes                                                             | With                                      |
| ----------------------------- | ------------------------------------------------------------------------- | ----------------------------------------- |
| `assetcraft-recommend`        | A list of what something could have, described and ready to make          | Your agent, from your words, its sprite and the project |
| `assetcraft-organize`         | Nothing: it writes down your project's look and sound, and what's in it     | no GPU                                    |
| `assetcraft-pixel-generation` | Characters, items, icons and backgrounds, also in layers that scroll, as true pixels at standard sizes | FLUX.2 klein and a pixel-art LoRA         |
| `assetcraft-pixel-animation`  | Attacks, walks, jumps and turns from one sprite, in 30 to 60 seconds      | Wan 2.2 and a pixel-animation LoRA        |
| `assetcraft-pixel-ui`         | Buttons with all their states, panels that stretch, and a shine for a title | FLUX.2 klein for the drawing, and code for the rest |
| `assetcraft-pixel-effects`    | Explosions, sparks, dust, magic and weather                               | [pixelfx](https://github.com/patch-gg/pixelfx), no GPU |
| `assetcraft-sound-effects`    | Hits, doors, coins, machines and ambience                                 | Stable Audio 3                            |
| `assetcraft-sound-voices`     | Characters who keep the same voice in every line                          | Qwen3-TTS                                 |
| `assetcraft-sound-music`      | Themes, background music that loops, and jingles                          | ACE-Step 1.5                              |
| `assetcraft-scenes`           | A preview of part of your project, such as a fight, that plays in your browser | your assets, no GPU                      |
| `assetcraft-publish`          | Nothing: it puts what you like in the project, and clears the rest away      | no GPU                                    |

The skills say when and how to make each thing, and run one command,
`assetcraft`, which you can also run yourself.

## Install

You need Python 3.11 or newer, [uv](https://docs.astral.sh/uv/) or pipx, Node.js 24
for the effects, and a coding agent that loads skills: Claude Code, Codex, Cursor,
Gemini CLI, GitHub Copilot CLI or Windsurf. ComfyUI can be on the same computer, or
on [another one of yours](docs/comfyui.md#on-another-computer) with a better GPU.

```bash
uv tool install git+https://github.com/exalynt/assetcraft   # or: pipx install git+https://github.com/exalynt/assetcraft
assetcraft install                                         # for the agents used here
assetcraft install --agent claude --agent codex            # or for the agents you name
```

That puts the command on your `PATH`, and a copy of each skill where your agents
read them, in your home directory, so every project has them. It also gets a fixed
copy of pixelfx in `~/.local/share/assetcraft/pixelfx`. [docs/agents.md](docs/agents.md)
has each agent and exactly what's written where.

| Command               | Does                                                                        |
| --------------------- | --------------------------------------------------------------------------- |
| `assetcraft install`  | Copies the skills, and gets pixelfx. Run it again to add agents with `--agent`. |
| `assetcraft update`   | Upgrades assetcraft, then copies its skills again for every agent.          |
| `assetcraft remove`   | Takes the skills away. What you made, saved voices and pixelfx stay.        |
| `assetcraft check`    | Says whether the skills match the command, and exits 1 when they don't.     |
| `assetcraft agents`   | The agents it knows, and where their skills go.                             |
| `assetcraft version`  | The version, with its commit. `--check` compares it with the latest.        |

Each takes `--json`, but `version`. Then [set up ComfyUI](docs/comfyui.md), which is
about 67 GB of models, and check it with `assetcraft status`. It's looked for on this
computer, unless you say where else with `assetcraft connect <address>`. The effects
work without it.

[Aseprite](https://www.aseprite.org/) is optional. If you have it, animations are
touched up in it, by you, or by your agent through its MCP server. Without it, your
agent fixes them in a PNG. [docs/aseprite.md](docs/aseprite.md) has how to set it up.

### From a version with groups, or with `.assetcraft/assets/`

The project has a doc of its own now, collections do what groups did, and drafts, published files and what they're made
from each have their own folder. Nothing moves an older project over: ask your agent to do it by hand, by
[docs/format.md](docs/format.md), and to run `assetcraft validate` when it's done.

- The collection that was the whole project is `.assetcraft/project.md`, with `assetcraft: project` and no `id`.
- Each group is a collection. An object's `groups` and `within` are its `collections`, and a doc has no `status`.
- In `.assetcraft/assets/<object>/`, the files are drafts, so they go to `.assetcraft/drafts/<object>/`. What's in
  `<kind>/<asset>/` with a `source.json` goes to `.assetcraft/sources/<object>/<kind>/<asset>/`.
- Then publish each asset again, which puts its finished file in `.assetcraft/published/`.

`assetcraft accept` is `assetcraft publish`, `assetcraft reopen` is gone, and `assetcraft scene <file>.yaml` is
`assetcraft sequence <file>.yaml`.

### From a clone, before 0.2.0

assetcraft used to link the skills and the command to a clone. Run
`./bin/assetcraft remove` in that clone first, so the old command is out of the
way, then install it as above. A link left over is replaced by a copy. You can
delete the clone afterwards.

### Working on assetcraft

```bash
git clone https://github.com/exalynt/assetcraft
cd assetcraft
uv tool install --editable .
assetcraft install
```

The code runs from the clone, so a change to it is live at once. The skills are
copies, so after changing one, run `assetcraft update`, which every command
reminds you of until you do.

## Use

Ask your agent for what you want, in the project's repository:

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

## Not sure what it needs?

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
object's doc, as below, so a later session can go on from there.

## What your project has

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
in the file, not where it is. [docs/format.md](docs/format.md) has every field. **Commit
them** with your art.

## Overlays

An overlay is your own art on a character, as a layer your code draws on top of
its animations. Draw it once, on the starting sprite, and `assetcraft overlay`
makes it move with the body in every animation. It uses no GPU, and the
animations don't change. What it is doesn't matter: clothes, gear, dirt, damage,
team colors.

```bash
assetcraft overlay robot                                  # where its start.png is, to draw over
assetcraft overlay robot/vest --paint vest.png            # flat on the body
assetcraft overlay robot/hat --attach hat.png --at 64,30  # sits on one spot, and can stick out
assetcraft overlay robot/spark --point 78,50              # no art: where that spot is in each frame, as JSON
assetcraft overlay ship/flag --on hull --attach flag.png --at 40,12  # on a still picture instead, of any size
```

With `--on`, all three work on a still picture too, and on each stage of a damaged one.

What it can't do:

- **Take anything away.** A layer only adds, so a missing arm needs an animation of
  its own.
- **Show a side the starting sprite doesn't.** Where the body twists or is covered,
  what's painted on it can tear. It names those frames. Clothes and lettering show
  it far more than dirt or scratches. What's attached can slip there too, without
  a warning, so look at every frame of a twist.
- **Bend or swing what's attached.** It moves and turns as one stiff, flat piece.
- **Pass an arm in front of it.** What's attached is in front of the whole body, or
  with `--behind`, behind all of it.
- **Use half-clear pixels.** Add a glow or a fade in your code.
- **Follow other sprite sheets.** It follows what `assetcraft animate make` made. On one that
  you brought in, `--on` keeps it at the same place in every frame.
- **Keep up by itself.** There's one sheet for each animation, for that version of
  it. After a change, run `assetcraft overlay robot` again.

## See it all together

```bash
assetcraft canvas
```

It opens a canvas in your browser, to see whether what your project has looks and sounds like one thing.
It starts empty, and the sidebar has all there is:

- **Click something to put it on the canvas**, or drag it there. Click it again to go to it, and use its minus to
  remove it. What's only on a branch of something else isn't there by itself yet, so a click adds it. The scenes, the objects, and the states and assets of each have *Add all* and *Remove all*.
- **Open something to see what it's made of**, with the round button beside it. A scene branches out to its objects, an object to its
  [states](#states) and other assets, and a state to its animation, effects and sounds. Go as far as you want, close any branch again, or
  have *Open to* do it for everything at once. What you select is highlighted everywhere it is on the canvas, with the lines to it. Drag anything off its branch to have it by itself.
- **Edit a scene or an object** with its *Edit* button, or a double-click. An object gets its [states](#states) there, with whatever effects and sounds they need. A double-click on a
  state or an asset opens its object there, at that one.
- **Add an object** with *Add object*, over the list: its name, what it is, and the collections that it's in.
- **Drag things beside each other**, such as an enemy onto the backdrop it walks in. Everything
  is at its true size, and zooms in whole steps, so pixels stay pixels. Animations and effects play. *Tidy* lines everything up.
- **Open an object in the sidebar** for its states and assets, search through all of it, or list only the scenes, the objects or some types of assets. If your project has
  collections, such as its levels, pick one to list only what's in it, or press the button beside that to group everything by them. The status next to it lists only what
  has *changed*, what's published, or what isn't. That changes the list, and never what's on the canvas.
- **Select something** to see its size and colors. Those outside the palette its docs name are ringed.
- **Play a [scene](#scenes)** right there, beside the art it's made of.
- **Review what's changed** with the *Review* button at the top right, which counts it. It has each asset as your project has it now beside the
  new one, playing. Where there are several versions, you pick one. *Publish* publishes what's ticked, and says what's left to do. In the editor, it's
  only for what that object's states or that scene use.
- **Throw drafts away**, one version or all of an asset's. *Delete*, beside *Remove* on whatever you select and at the top of the editor, takes it out of the project: an asset, a state, a scene, or an object with all of its assets. When files go, it shows you which first, and Undo has the rest back.

Ctrl+Z undoes a change. Ctrl and the wheel zoom, and Shift and dragging select several. A blue
dot follows the name of whatever has a draft, and of every object, state and scene with one in it. What your
agent makes is in the sidebar by itself, and beside the other versions when those are on the canvas. It
only runs on your computer, until Ctrl+C, and keeps where you put things outside the project.

### States

An object's animations, effects and sounds are separate files. A state puts them together, in the object's
own doc: the first piece leads, and the others go along with it.

```yaml
states:
  - id: standing
    pieces:
      - {shows: object:volt#stand}
  - id: heavy-attack
    pieces:
      - {shows: object:volt#heavy}
      - {shows: object:volt#heavy-sound, volume: 0.6}
      - {shows: object:combat#heavy-hit, at: [99, 91], after: heavy.hit}
```

It isn't only for characters: a campfire burns with its crackle, and a menu is open with its music. Tell your agent "put
Volt's kick together with its sound". On the canvas, select a state and play it with its sounds, or click
anything in it to see which asset that is. Change it once, and it's changed in every scene.

When the spark is a little too far left, or the crash comes a moment late, double-click the state on the canvas. The editor has its frames in a row,
with each effect and sound on a line under them:

- **Add anything** with *Add to* under the lines: any effect, sound or picture of the project. It comes on at the frame that's shown. What isn't made yet, you can describe there, for your agent to make.
- **Pick a piece** to change all that there is to say of it, at the right: what comes on, when it starts and ends, its place or what it goes along with, how loud it is, and whether it's mirrored or behind. *Remove* takes it out of the state, and the asset itself stays.
- **Drag an effect or a sound** to the frame that it should come on, or use its arrows. What waits for a moment of the animation, such as the hit, still does.
- **Name a moment** with *Add cue*, such as *hit*, for effects and sounds to wait for. Drag it, and all that waits for it goes along, in every state and scene.
- **Drag an effect in the picture** to where it should be, use the arrow keys, or type its X and Y. One that follows a spot on the body still goes where that goes, as far from it as you put it.
- **Go from frame to frame** with the buttons beside Play, or with the comma and the period.
- **Zoom in** with the buttons at the top right or with Ctrl and the wheel, to see where each pixel goes. Drag the picture to move it, and *Fit* shows all of it again.
- **Pick any layer** in the list beside the picture, or click the same spot again for what's behind. The grid has numbers for X and Y, and a point on each to drag.
- **Play it all** with Space.

*Add state*, over the list of states, adds another one: give it a name, and pick the animation or the picture that leads it. At the right, a state gets another name, a copy, or something else to lead it, or is
deleted, unless a scene still shows it. Drag the states into order, since the first is how the object looks when nothing else is said. A click on the object's name changes that, what it is, and its collections.

Each change is written in the object's file at once, with the rest of it as it was. *Undo* and Ctrl+Z take it back, one by one, in the file too. What would break a scene isn't written, and it says why. You can also tell your agent, or write it yourself:

```bash
assetcraft scene tune volt/heavy-attack heavy-hit.at=99,91 heavy-hit.after='heavy.hit - 40'   # 40 ms before the hit
assetcraft scene tune volt/heavy-attack heavy-sound.volume=0.5
assetcraft scene tune volt/heavy-attack heavy.cues.hit=9     # the hit itself is on another drawing, for all that waits for it
```

**It's also what your agent builds the real thing from.** Once a state looks and sounds right, ask for it in your code: "make Volt's
heavy attack work, as its state has it". `assetcraft show volt/heavy-attack --json --published` tells it which files to load, on which
frame of the sheet each effect and sound starts, and where. Your project doesn't read the states itself, so after you change one, ask again.

### Scenes

A scene puts objects together the way people will see them, at the project's own size, and plays a short
script of what they do. Ask your agent for one: "show me Volt and Wrecker fighting, with the
damage building up until Wrecker falls apart." It's a small file in `.assetcraft/scenes/`:

```yaml
size: [427, 240]
repeat: true
objects:
  - {shows: object:arena#arena}
  - {shows: object:volt, at: [100, 226]}
  - {shows: object:wrecker, at: [320, 226], flip: true}
script:
  - volt: {play: walking, to: [190, 226], ms: 1500}
    wrecker: {play: walking, to: [250, 226], ms: 1500}
  - volt: {play: heavy-attack}
    wrecker: {play: getting-hurt, after: volt.hit, wears: {damage: 2}}
```

Every scene has an `id`, which is what commands and your agent call it, and a `name` for people. It goes on
the canvas like everything else. The search finds one by its name, its ID, what's said of it, or anyone who's in it.
Open the canvas there with `assetcraft canvas --scene <id>`.
Select it, and then:

- **Play it** with the bar under it, with its sounds. Stop it anywhere, and drag the bar to look at any
  moment. It goes on while you select something else, to compare. It shows the newest of everything. When
  there are drafts to compare, *Published* beside the play button shows only what the project has, in all the scenes and states at once.
- **Click anything in it** to see all it's made of: states, animations, stages of damage, effects and sounds, with
  which go together. Try another in its place, turn it around, put damage on it, or go to it on the canvas.
- **Drag things in it** while it's stopped. Where they stand is written in the scene's file at once, and Ctrl+Z puts it back.
  Nothing else of what you try is written. Drag its name to move the scene itself.
- **Double-click it for the editor**, which has what each object does, the effects and the sounds on lines by the seconds. Click
  one to go to that moment, and open what an object does there to change it. The way back is to the same moment of the scene.

A scene is only for looking at. The project doesn't load it, and nothing in it reacts to anything: the
script says what happens and when. What there's nothing of yet is an outline with its name.
[docs/format.md](docs/format.md#scenes) has every field, and [examples/robot-fight](examples/robot-fight/.assetcraft/scenes/fight.md)
has a whole round.

## Publish it, and change it later

Try as many versions as you like: the project doesn't change. When one is good enough, say
so, or run:

```bash
assetcraft publish robot/jump
assetcraft publish .assetcraft/drafts/robot/boing-s2.mp3     # the second version of a sound
assetcraft publish robot --ready                             # what the robot and its states have one draft of
assetcraft publish scene:rooftop-fight --ready               # what there's one draft of in that scene
```

**The other versions are deleted at once**, so there's only what you picked. Publishing isn't
final. To change it later, just ask, or run any command on it again: the new one starts from
the published one and is a draft, and the project keeps what it has until you publish another.
Don't like where it's going? Throw the draft away, and the published one is as it was:

```bash
assetcraft animate retime robot/jump --speed 1.25   # a newer draft
assetcraft publish robot/jump                       # this one, then
assetcraft clean robot/jump --yes                   # or not
```

**assetcraft keeps no older versions. Git does.** If you may want to go back to a published
version, commit it before you publish another.

The finished file is in `.assetcraft/published/`, and what it's made from in `.assetcraft/sources/`. Git
keeps both, so the asset can be changed on any computer.

| Published              | What's kept                                          | Size                     |
| ---------------------- | ---------------------------------------------------- | ------------------------ |
| An animation           | Every drawing, also those it doesn't use, its sprite and settings | about 50 KB at 128x128 |
| An overlay or a sequence | Its settings and its art                             | a few KB                 |
| A picture, an effect or a sound | How it was made: the words, the seed and the options | about 1 KB      |
| An effect of the project's own | Its code too                                    | about 10 KB              |

It asks before keeping more than 1 MB. The large picture that a sprite was made from stays
on your computer, in `~/.local/share/assetcraft/originals/`. Without it, its prompt and
seed make it again.

### Where your code loads it from

Say it once, in `.assetcraft/project.md`:

```yaml
export: public/assets/{object}/{asset}
```

From then on, `publish` also copies each asset there: the jump goes to `public/assets/robot/jump.webp`. Without it,
what's published only stays in `.assetcraft/published/`.

```bash
assetcraft export                                            # copy all that's published, such as after changing that line
assetcraft export robot/jump                                 # or one asset, an object, or collection:swamp
assetcraft publish robot/jump --to art/robot-jump.webp       # a place of its own for one asset, which is remembered
assetcraft publish robot/jump --no-export                    # leave the copy your project has as it is
```

If you changed your project's copy by hand and git doesn't have that, it stays as it is, and you're told. The review on the canvas
has a button to replace it, and so has the command line, once the new version is published:
`assetcraft publish robot/jump --no-export`, and then `assetcraft export robot/jump --replace`.

Git stores two files that are the same only once, so the copy hardly makes your repository bigger.
[docs/format.md](docs/format.md#where-the-project-loads-it-from) has the rest.

### Work on it together, or on another computer

Drafts stay on your computer: git leaves them out. Publishing puts an asset where git has it,
and commits nothing itself. So to share it, publish it, commit `.assetcraft/` with your project's copies, and
push. Publish what's good enough for now, and a better one over it later.

Whoever pulls it can go on from there: retime an animation, touch it up, play it in a
scene. Only making new versions needs ComfyUI. An asset that's in the docs
and has nothing on a computer is listed there as `not published`: nobody may have started on it,
or someone may have drafts of it that you can't see.

### Throw drafts away

```bash
assetcraft clean                    # the drafts there are, and what's left in ComfyUI
assetcraft clean robot/jump         # what would go
assetcraft clean robot/jump --yes   # delete it
assetcraft clean robot --yes        # all of the robot's drafts
assetcraft clean .assetcraft/drafts/robot/boing-s2.mp3 --yes   # only this version
assetcraft clean --comfyui --yes    # take assetcraft's files off ComfyUI's lists, for every repository
```

What was never published is gone for good then, since git ignores drafts, so it names that
first. What's published, saved voices, the models and what you made in ComfyUI yourself stay.

### Take an asset out of the project

```bash
assetcraft delete robot/boing         # what would go
assetcraft delete robot/boing --yes   # delete it
assetcraft delete object:robot        # the same for all of the robot: its doc, its states and every asset
```

That's all of it: what's published, what it's made from, its drafts, your project's copy and its line in the docs. It won't
while a state, a scene or a sequence still uses it, and says which. It doesn't look through your code, so check that first. Git still has what you committed.

## Sequences

A sequence puts several things on one timeline, and makes one animation and one sheet
of them, for your code to load: sprites, animations, effects, sheets you have already, and loose parts that
are thrown, bounce and lie still. It's a short file that says what's in it, from
back to front, and from which frame to which. It uses no GPU, and takes a second or
two. What it shows doesn't matter: coins from a chest, a dropped hat, a crate that
breaks, a robot that falls apart.

```yaml
name: chest/spill
frames: 45
things:
  - {sprite: chest.png}
  - {sheet: coin.webp, frame: 16, loop: true, count: 9, at: [2, 14], pos: [[26, 38], 24], throw: {to: [-30, 94], high: [12, 34]}}
```

It places, throws and plays, and nothing else. For a body that moves, make an
animation first and put that in. The skill has every setting.

## Damage on something that stands still

`assetcraft damage` takes a finished sprite and draws nine stages of it, from whole to nearly
gone: soot, holes that open one by one and grow, and pieces missing from its edge. You choose
the color of the glow around the holes, whether it cracks, and whether it breaks open at all
or only gets marked. It also says where each hole is, so your code can put something there,
such as smoke. Another `--seed` breaks it in other places. It's all code, so it takes a second.

A character with animations gets its damage as an overlay, which you draw.

## Art from somewhere else

`assetcraft add` takes in a finished picture or sheet that you bought, drew or already had, exactly
as it is. You say how big a frame is and how long it's shown, and from then on it's like the
rest: on the canvas, in scenes, published, and in the same file for your code.

```bash
assetcraft add sign.png --name shop/sign
assetcraft add boom.webp --name effects/boom --type effect --frame 114x114 --ms 67 --origin 57,80
```

## No more frame sizes in your code

With `manifest: src/assets.json` in `.assetcraft/project.md`, assetcraft keeps one file for your
code to read: where each published asset is, how its sheet is cut, how long each frame is shown,
and on which frame the hit comes. Publish a slower jump, and your code plays it right.
[docs/format.md](docs/format.md#what-the-projects-code-needs-to-know) has what's in it.

## Backgrounds, menus and music

Three commands finish what the models start. None of them makes anything up.

- **`assetcraft backdrop`** makes a wide picture run on into itself, so a layer can scroll
  forever, and shows you the layers going by at their own speeds.
- **`assetcraft ui`** turns one drawing of a button into normal, hover, pressed and
  disabled, and a button or a panel into one that stretches to any size. Only its corners
  stay as drawn, so a crack or a nail in the middle of an edge is lost.
- **`assetcraft loop`** finds two moments in a piece of music, or in rain or crickets, that
  sound alike, and joins them, so it plays round and round. It also writes a short file
  with only the join in it, for you to hear.

## How loud sounds are

Every sound effect, spoken line and piece of music comes out equally loud, at -23 LUFS, the
level that European television uses. A model's own sounds can be over 30 dB apart, so
without this, the same volume in your project would mean something else for each file.

**It doesn't balance your sounds. You do, once, in your code:** a footstep at 0.3 and an
explosion at 1, say. Your agent can suggest the first numbers, and you change them by ear. Any
volume sliders you offer then work on top of that, and everything already sounds right.

```bash
assetcraft level art/*.mp3                           # how loud each one is, also sounds from elsewhere
assetcraft level .assetcraft/drafts/robot/boing-s2.mp3 --to -30 # a quieter copy, beside it
assetcraft sfx "..." --name robot/jump --level -30   # or make it like that. `off` leaves it as the model made it
```

- A sound effect is measured by its loudest moment, speech and music by all of it.
- A short, sharp sound, such as a click, can clip before it's as loud as the rest. It stays a
  little quieter then, and the command says so.
- An MP3's copy loses no quality. Its volume changes in steps of 1.5 dB, without encoding it
  again.
- It never changes a file you have.

## The look it keeps

- **Standard sizes.** Sprites and effects are squares of 16, 24, 32, 48, 64,
  96, 128, 192, 256, 384 or 512 pixels. Scenes are 320x180, 427x240 or 640x360.
  Buttons and panels are any size, since they stretch.
- **True pixels.** Every pixel is solid or empty, in the sprite's own colors.
  Finished sprites are never scaled or turned. Effects are the exception: some
  have a soft glow, which `--opts '{"light": 0}'` takes off.
- **Snappy movement.** Few drawings, with long holds on the wind-up and the hit.

[How the animation works](docs/animation.md) says how, and what was tried first.

## Where things are

| What                                      | Where                                          |
| ----------------------------------------- | ---------------------------------------------- |
| What your project has, and how it should look | Markdown in `.assetcraft/`, which you commit  |
| Drafts                                    | `.assetcraft/drafts/<object>/`, which git ignores |
| What's published                          | `.assetcraft/published/<object>/`, which you commit |
| What published assets are made from       | `.assetcraft/sources/<object>/<kind>/<asset>/`, which you commit |
| Your project's copies of what's published | Where `export` in `.assetcraft/project.md` says |
| Saved voices                              | `~/.local/share/assetcraft/voices/`            |
| Each clip, to change an animation later   | `~/.local/share/assetcraft/takes/<project>/`   |
| Each overlay, to make it again            | `~/.local/share/assetcraft/overlays/<project>/` |
| Large pictures that sprites were made from | `~/.local/share/assetcraft/originals/<project>/` |
| The skills, for each agent                | Its own folder, as [docs/agents.md](docs/agents.md) says |
| Where you put things on the canvas        | `~/.local/share/assetcraft/canvas/`            |
| Pictures that only a scene needs, made again when they're gone | `~/.local/share/assetcraft/scenes/` |
| What was installed where                  | `~/.local/share/assetcraft/install.json`       |
| Where ComfyUI is, if not on this computer | `~/.local/share/assetcraft/settings.json`      |

`<project>` is a name for this copy of it, so two clones or worktrees never share clips. It's kept beside the drafts, in
`.assetcraft/drafts/.name-here`, so moving or renaming the folder loses none.

Back up `voices/` if a project uses one. `ASSETCRAFT_HOME`, `COMFYUI_URL`,
`PIXELFX_DIR` and `ASEPRITE_PATH` change where it keeps its files, and finds ComfyUI,
pixelfx and Aseprite.

## License

[MIT](LICENSE), for what's in this repository. What it runs has its own:

- **Models:** every one allows commercial use, but Stable Audio 3 only under USD
  1M annual revenue, and Stability may require registering for it. Check that
  before a sound effect ships. [docs/comfyui.md](docs/comfyui.md#models) has the
  license of each.
- **pixelfx:** MIT, copyright 2026 Patch and Hugo Duprez.
  `assetcraft/install/pixelfx-transparent-glow.patch` is a change to its code, from its
  [pull request 17](https://github.com/patch-gg/pixelfx/pull/17). A project that
  uses its effects needs its `LICENSE` and `NOTICE.md`.
