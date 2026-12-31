# The canvas, the editor and scenes

`assetcraft canvas` opens all your project's assets in the browser. Use it to:

- **Check that everything fits together.** Put a hero on the backdrop they walk on, beside the enemies they fight, or play a whole
  [scene](#scenes) with its interface and music.
- **Line up the pieces of a state.** In the [editor](#the-editor), put a kick's sparks on the boot and its sound on the frame that hits.
  Your game [reads those positions and times](in-your-game.md#play-a-state) from a file.
- **Decide what to keep.** Each new version appears beside the one your game has now, under its [label](publishing.md#versions-and-their-labels),
  such as B or "big ears". Tell your agent which ones you like by their labels, and it [publishes](publishing.md) those and throws the rest away.

You don't draw or publish here. To change the art itself, or to keep a version, ask your agent.

![The canvas: the rooftop fight, everyone in it, Volt's states, and the animation, sound and effect that his kick is made of](images/canvas.webp)

To try it without a GPU, open [the example](../examples/robot-fight/README.md).

## Find your way around

The canvas starts empty. Add things to it from the sidebar.

**In the sidebar**

- **Add something** by clicking it or dragging it onto the canvas. Click it again to go to it, or click its minus to remove it. *Add all*
  and *Remove all* do this for a whole group.
- **Open an object** to list its states and assets. An asset with several versions lists each of them, so you can add just one. Click the
  asset itself to add them all.
- **Search and filter** by type, by collection, or by status: changed, published or not published. You can also group the list by
  collection. Filters only affect the list, not the canvas.
- **Create something new** with *Add object* or *Add scene*.

**On the canvas**

- **See what something is made of** with the round button beside it. A scene opens to its objects, an object to its [states](#states) and
  other assets, and a state to its animation, effects and sounds. *Open to* does this for everything at once. Drag something off its
  branch to keep it on the canvas by itself.
- **Compare things** by dragging them next to each other. Everything is shown at its true size. *Tidy* lines everything up.
- **Zoom** in small steps, such as 1.2x or 1.8x, with the buttons at the bottom, or with Ctrl and the mouse wheel. Pixels are all
  equally large only at whole ones, such as 1x or 2x, which is what *Fit* goes to.
- **Select something** to see its size and colors. Colors outside the palette in your docs are ringed. The selection is highlighted
  everywhere it appears, and the sidebar opens to it. *Fold all*, at the top of the sidebar, closes its list again.
- **Minimize the details** with the button at their top right, to see more of the canvas. They stay that way, showing only the name of
  whatever you select, until you maximize them.
- **Do something with what's selected** at the bottom, right over the tools: play it, edit it, remove it from the canvas or delete it. It's
  always there, however far you zoom out.
- **Edit a scene or an object** with *Edit* or a double-click. Double-clicking a state or an asset opens its object at that point. While
  the editor is open, clicking something in the sidebar opens it in the editor: an asset or a state in its object's.
- **Hear a sound** with the play button on it. Sounds have one everywhere they're listed, also in the details and in the editor.
- **Jump to any part of a sound** by selecting it, and clicking or dragging along its wave in the details. The buttons below that go back and
  forward.
- **Rename a version** with *Rename* at the bottom, for what makes it different. Your agent calls it that too. The details say whether what you
  selected is a draft, which is only on your computer, or what your project has.
- **Delete** an asset, a state, a scene, or an object with all its assets. If you picked a draft, it asks whether to delete only that
  version, all the drafts, or the whole asset. If that deletes files, it lists them and asks first. Undo restores the docs, and a scene, until the canvas starts again, but no other deleted files.

A blue dot marks everything that has a draft, or contains something that does. New drafts from your agent appear in the sidebar, and
beside the other versions if those are on the canvas.

| Shortcut | Does |
| --- | --- |
| Ctrl+Z | Undoes a change |
| Ctrl and the mouse wheel | Zooms |
| Space | Plays the scene or the state that's selected, or pauses it |
| Shift and drag | Selects several things |
| Left and right arrow | Skip back and forward 5 seconds in the sound that's playing, or a tenth of a short one |

The canvas is only available on your own computer, and runs until you press Ctrl+C, or run `assetcraft canvas --stop`. Your boards are
saved outside the project.

## Boards

The canvas has boards, as a browser has tabs. Each board has its own things on it, its own Undo, and its
own editor, which stays open on that board while you look at another. The board you're on is always in the address, so the address is a link
to it.

- **Start a board** with **+**. Double-click a tab to rename it.
- **Right-click a tab** to rename it, duplicate it, close it, or close all the others.
- **Close a board** with its **×**. *Undo* in the message that comes up brings it back.

## Links from your agent

Your agent keeps what it's working on with you on a board of its own, and gives you the link to that board. It never changes your own
boards, unless it's told to by a board's name. A board it opens while you're working appears as a new tab with a dot, and your view stays where it is:

```text
$ assetcraft link wrecker/idle wrecker/heavy --board "Wrecker idle options"
on the board Wrecker idle options: http://127.0.0.1:4747/#board:wrecker-idle-options
```

Each round of changes goes on the same board, where new versions of what's already on it appear by themselves. Each command that makes
something new, and `assetcraft look`, ends with the link to the board that has it.

| `assetcraft link` | Puts on the board |
| --- | --- |
| `wrecker/heavy` | An asset, with all its versions side by side |
| A file in `.assetcraft/drafts/` | Only that version |
| `wrecker/heavy-attack`, `scene:fight` | A state or a scene, to play |
| `wrecker` | An object, opened to show everything it has |

Links only show things. They never publish or change anything. Each project keeps its address, so old links work again whenever its canvas
is running.

If the canvas isn't running, `assetcraft link` starts it in the background, and opens it in your browser at that board. A canvas that starts like this stops by itself an hour after it was last open in your browser. A tab that's open but hidden counts as
open. When it stops, a page that's still open picks up again by itself once the canvas is back. Your agent never stops the canvas.

Once assetcraft is updated, or its code changes in the repository of an editable install, the canvas starts again with the new code by itself, at the same
address, and a page that's open shows what that one says. One that's been started with `assetcraft canvas` does too.

To never have it start by itself, as on a computer without a browser, set `ASSETCRAFT_CANVAS=off`. Then
`assetcraft canvas --show wrecker/heavy` opens it at a board with that asset on it.

## States

An object's animations, effects and sounds are separate files. A state combines them. The first piece leads, and the others follow it:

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

States aren't only for characters. A campfire can burn with its crackle, and a menu can open with its music. Ask your agent to "put Volt's
kick together with its sound", or add a state in the editor. A change to a state applies in every scene that uses it.

### The editor

Double-click a state to fix sparks that are too far left, or a crash that comes too late. The editor shows the animation's frames in a
row, with a line below for each effect and sound:

![The editor: Volt's kick frame by frame, with its sound and its sparks on lines below, and the sparks placed at X 99, Y 91](images/editor.webp)

**Change the pieces**

- **Add a piece** with *Add to*, below the lines. It starts at the frame you're on. If the asset doesn't exist yet, describe it there for
  your agent to make.
- **Change its timing** by dragging it to another frame, or with its arrows. A piece that waits for a cue, such as the hit, stays tied to
  that cue.
- **Change its position** by dragging it in the picture, with the arrow keys, or by typing X and Y. A piece that follows a spot on the
  body keeps its distance from that spot.
- **Turn it, or have it sway**, in the panel on the right: a boat that rocks, a sign that swings, a lamp that hovers. Select the first piece,
  or no piece at all, to do that to the whole state.
- **Say what an asset turns around**, or that it's drawn *As light*, so that it brightens what's behind it. Open the asset by itself for that.
  Both belong to the asset, so they apply everywhere. Without a place of its own, it turns around the middle of its bottom edge.
- **Change anything else** in the panel on the right: the asset, volume, mirroring, layer order, and what it follows. *Remove* takes the
  piece out of the state, but keeps the asset.
- **Name a moment** with *Add cue*, such as *hit*, so that effects and sounds can wait for it. If you drag the cue, everything that waits
  for it moves too, in every state and scene.

**Look around**

- **Play** with Space, and step through the frames with the comma and period keys.
- **Jump to any moment** by clicking or dragging along the top of the lines. If it's playing, it plays on from there with its sounds. This
  works in the scene editor too.
- **Go through a sound** by opening it by itself, and clicking its wave in place of the picture. A sound that you select in a state or a
  step has its own wave and buttons in the panel, as in the details on the canvas.
- **Zoom** with the buttons at the top right, or with Ctrl and the mouse wheel, in the same small steps as on the canvas. Drag to move the picture. *Fit* shows all of it.
- **Select a layer** in the list beside the picture, or click the same spot again to reach the one behind.
- **Read positions** on the grid, which is numbered along X and Y and has a point on each axis to drag.

**Manage states**

- *Add state*, above the list of states, asks for a name and the animation or picture that leads the state.
- The panel on the right renames, copies or deletes a state, or changes its lead. You can't delete a state that a scene uses.
- Drag states to reorder them. The first one is the object's default.
- Click the object's name to change its name, description or collections.

Each change is saved to the object's file at once, and leaves the rest of the file alone. Undo reverts the file too. If a change would
break a scene, it isn't saved, and the editor says why.

You can make the same changes from the command line:

```bash
assetcraft scene tune volt/heavy-attack heavy-hit.at=99,91 heavy-hit.after='heavy.hit - 40'   # 40 ms before the hit
assetcraft scene tune volt/heavy-attack heavy-sound.volume=0.5
assetcraft scene tune volt/heavy-attack heavy.cues.hit=9     # move the hit itself, with everything that waits for it
```

**Your game can use the same numbers.** Set `manifest` in `project.md`, and assetcraft writes each published state to a file for your
code, and updates it when you change the state here. See [In your game](in-your-game.md#play-a-state).

## Scenes

A scene shows objects together at your project's real size, and can play a short script. Ask your agent for one: "show me Volt and Wrecker
fighting, with the damage building up until Wrecker falls apart." It's a small file in `.assetcraft/scenes/`:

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

Open one with `assetcraft canvas --scene <id>`, or add it from the sidebar. Select it, and then:

- **Play it** at the bottom of the canvas, or with Space, or drag the bar there to any moment. It keeps playing while you select other things. Scenes and states play
  the newest versions.
- **Click something in it** to see its states, animations, damage, effects and sounds. You can try another version, mirror it or add
  damage. These experiments aren't saved.
- **Drag something in it** while it's stopped, to change where it starts. This is saved to the scene's file. To move the scene itself, drag
  its name.
- **Double-click it** to open the scene editor.

### The scene editor

- **Objects** are on the left, front to back. *Add* puts any state or asset in the scene. Drag a row to change the order. Click one to set
  how it starts: what it shows, its position, direction, overlays and volume. It can also repeat sideways without end, and scroll more slowly
  than the view, as hills in the distance do.
- **Steps** are below the picture. *All of it* shows the whole scene, and clicking anything there opens its step. An open step repeats
  until you turn off *Play only step*. *Add step* adds one.
- **Each thing in a step has a line.** Drag its bar to change when it starts, or the end of the bar to change its length, if the length is
  set. Drag the thing itself in the picture to change where it goes. The arrow keys work too.
- **Move the view** with the button of that name in *Add*, for a scene that's larger than the picture. It gets a line in the step, like an
  object, and the panel says where it goes and how fast.
- **The panel on the right** has everything else: what it plays, when it starts and ends, how it moves and turns, whether it starts and stops
  smoothly, which way it faces and which overlays it wears. It can start with the step, after a delay, or on a cue such as Volt's hit. Something you add can also follow an
  object, or a spot on one.
- **Resize the picture** by dragging the line below it. Double-click the line to reset it. This works in the object editor too.

Changes are saved to the scene's file at once, and Undo reverts them.

A scene is only a preview. Your project doesn't load it, and nothing in it reacts: the script decides what happens and when. An asset with
no files yet is shown as an outline with its name.

[The file format](format.md#scenes) describes every field, and the example has
[a complete round](../examples/robot-fight/.assetcraft/scenes/fight.md).

## Balance the sounds

*Balance*, in the editor of an object or a scene, opens a slider for each of its sounds, so that a footstep can be quieter than a crash, and
the music quieter than both:

- **Drag a slider** to change one sound. If something is playing, you hear the change at once.
- **Move several together** by clicking their names, with Shift for more than one. *All*, *Music*, *Voice* and *SFX* pick them
  for you, and so does the name above a group. They keep their relation to each other.
- **Play one by itself** with the button beside it.

The balance belongs to the sound, so it applies in every state, scene and object that uses it. To make a sound quieter in only one place,
select it there and use its own *Volume*, which comes on top. The panel shows how loud it is with both.

[Your code can read the result](in-your-game.md#play-the-sounds), and [Balance the sounds](making.md#balance-the-sounds) has the command.
