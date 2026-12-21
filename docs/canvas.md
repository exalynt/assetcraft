# The canvas, the editor and scenes

`assetcraft canvas` opens everything your project has in your browser. It's for three things:

- **See whether it all fits.** Theme, look and feel only show when things are together: a hero on the backdrop he walks on, beside the
  enemies he fights, with the interface over it and the music under it. [Scenes](#scenes) play exactly that.
- **Fit the pieces of one thing together.** In the [editor](#the-editor), you put a kick's sparks on the boot, and its sound on the frame that hits. Your
  game [reads those places and times](in-your-game.md#play-a-state) from a file.
- **Decide what goes in.** The [review](#review-and-publish) has each new version beside what your game has now.

You don't draw here. To change the art itself, ask your agent.

![The canvas: the rooftop fight, everyone in it, Volt's states, and the animation, sound and effect that his kick is made of](images/canvas.webp)

To try it with no GPU, open [the example](../examples/robot-fight/README.md).

## Find your way around

It starts empty, and the sidebar has all there is:

- **Click something to put it on the canvas**, or drag it there. Click it again to go to it, and use its minus to
  remove it. What's only on a branch of something else isn't there by itself yet, so a click adds it. The scenes, the objects, and the states and assets of each have *Add all* and *Remove all*.
- **Open something to see what it's made of**, with the round button beside it. A scene branches out to its objects, an object to its
  [states](#states) and other assets, and a state to its animation, effects and sounds. Go as far as you want, close any branch again, or
  have *Open to* do it for everything at once. What you select is highlighted everywhere it is on the canvas, with the lines to it. Drag anything off its branch to have it by itself.
- **Edit a scene or an object** with its *Edit* button, or a double-click. An object gets its [states](#states) there, with whatever effects and sounds they need. A double-click on a
  state or an asset opens its object there, at that one.
- **Add an object or a scene** with *Add object* and *Add scene* in the sidebar. An object gets a name, what it is, and the collections that it's in. A scene gets a name, what it shows and its size.
- **Drag things beside each other**, such as an enemy onto the backdrop it walks in. Everything
  is at its true size, and zooms in whole steps, so pixels stay pixels. Animations and effects play. *Tidy* lines everything up.
- **Open an object in the sidebar** for its states and assets, search through all of it, or list only the scenes, the objects or some types of assets. If your project has
  collections, such as its levels, pick one to list only what's in it, or press the button beside that to group everything by them. The status next to it lists only what
  has *changed*, what's published, or what isn't. That changes the list, and never what's on the canvas.
- **Select something** to see its size and colors. Those outside the palette its docs name are ringed.
- **Play a [scene](#scenes)** right there, beside the art it's made of.
- **Throw drafts away**, one version or all of an asset's. *Delete*, beside *Remove* on whatever you select and at the top of the editor, takes it out of the project: an asset, a state, a scene, or an object with all of its assets. When files go, it shows you which first, and Undo has the rest back.

Ctrl+Z undoes a change. Ctrl and the wheel zoom, and Shift and dragging select several. A blue
dot follows the name of whatever has a draft, and of every object, state and scene with one in it. What your
agent makes is in the sidebar by itself, and beside the other versions when those are on the canvas. It
only runs on your computer, until Ctrl+C, and keeps where you put things outside the project.

## Links to what your agent made

While the canvas is running, your agent gives you a link with whatever it shows you. It goes right to that, with all its versions beside each other:

```text
$ assetcraft link wrecker/heavy
wrecker/heavy: http://127.0.0.1:4747/#wrecker/heavy
```

| `assetcraft link` | Goes to |
| --- | --- |
| `wrecker/heavy` | An asset, with every version of it |
| A file in `.assetcraft/drafts/` | Only that version |
| `wrecker/heavy-attack`, `scene:fight` | A state or a scene, to play |
| `wrecker` | An object, open to all it has |
| `--review wrecker` | The [review](#review-and-publish) of an object, a state or a scene, or without a name, of everything |

Only you open and close the canvas. When it isn't running there's no link, and your agent can tell you how to see it there: `assetcraft canvas --show wrecker/heavy` opens it at that. Each project keeps
its address, so a link from yesterday works once the canvas is running again. A link only shows you something, and never publishes or changes anything in your project.

## Review and publish

*Review*, at the top right, counts what's changed. It has each asset as your project has it now beside the new one, playing. Where there are several
versions, you pick one:

![The review: the slam as it is now beside the new one, and three versions of its sound to pick from](images/review.webp)

*Publish* publishes what's ticked, and says what's left to do. In the editor, the review has only what that object's states or that scene use.
[Publishing](publishing.md) says what happens to the files.

## States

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

### The editor

When the spark is a little too far left, or the crash comes a moment late, double-click the state on the canvas. The editor has its frames in a row,
with each effect and sound on a line under them:

![The editor: Volt's kick frame by frame, with its sound and its sparks on lines below, and the sparks placed at X 99, Y 91](images/editor.webp)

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

**Your game plays it from the same numbers.** With `manifest` in `project.md`, each state is in a file for your code: which files to load, when each effect and
sound starts, and where. It's written again whenever you change a published state here, so your code stays as it is. [In your game](in-your-game.md#play-a-state) shows how.

## Scenes

A scene puts objects together the way people will see them, at the project's own size, and plays a short
script of what they do. Ask your agent for one: "show me Volt and Wrecker fighting, with the
damage building up until Wrecker falls apart." It's a small file in `.assetcraft/scenes/`:

```yaml
size: [427, 240]
repeat: true
objects:
  - {shows: object:arena}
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
Open the canvas there with `assetcraft canvas --scene <id>`, or while it's running, get a link with `assetcraft link scene:<id>`.
Select it, and then:

- **Play it** with the bar under it, with its sounds. Stop it anywhere, and drag the bar to look at any
  moment. It goes on while you select something else, to compare. It shows the newest of everything. When
  there are drafts to compare, *Published* beside the play button shows only what the project has, in all the scenes and states at once.
- **Click anything in it** to see all it's made of: states, animations, stages of damage, effects and sounds, with
  which go together. Try another in its place, turn it around, put damage on it, or go to it on the canvas.
- **Drag things in it** while it's stopped. Where they stand is written in the scene's file at once, and Ctrl+Z puts it back.
  What else you try in the details is only to look at, and isn't written. Drag its name to move the scene itself.
- **Double-click it for the editor**, to change what happens in it.

### The scene editor

- **What's in the scene** is at the left, the front one first. *Add* puts any state or asset of the project in it. Drag a row to put it in front or behind, and click one for how
  it starts: what it shows, its place, which way it faces, what it wears and how loud it is.
- **The steps** are under the picture: *All of it*, one button for each step, and *Add step*. A step that's open plays over and over, unless you turn off *Play only step* over its lines. In *All of it*,
  a click on anything opens its step.
- **Drag the line between the picture and what's under it** to give either more room. It's the same in an object's editor, and stays as you left it. Double-click it to put it back.
- **Each thing in a step has a line.** Drag a bar to change when it comes on, its end to change how long it takes when that's set, or the thing itself in the picture to change where it goes. The arrow keys do the same.
- **All that can be changed of what's picked** is at the right: what it plays, when it starts and ends, where it stays, moves or jumps to, which way it faces and what it wears. It can start with the step, after a time, or
  on a cue, such as Volt's hit. Something added can go along with an object, or with a spot on it.

Each change is written in the scene's file at once, with the rest as it was, and Undo takes it back.

A scene is only for looking at. The project doesn't load it, and nothing in it reacts to anything: the
script says what happens and when. What there's nothing of yet is an outline with its name.
[The file format](format.md#scenes) has every field, and [examples/robot-fight](../examples/robot-fight/.assetcraft/scenes/fight.md)
has a whole round.
