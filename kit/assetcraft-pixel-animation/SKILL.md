---
name: assetcraft-pixel-animation
description: Animate a pixel-art character or object from one sprite with Wan 2.2 in ComfyUI, free on the user's own GPU - attacks, walks, flying, turns, waves, jumps, hits, deaths - then clean it to true pixels at a standard frame size, time it, touch up its pixels (in Aseprite, if it's there), put other art on it that moves along, take parts off it, put several things on one timeline, and export its sprite sheet. Use whenever the user wants a sprite to move, wants a change to an animation, wants something added to an animated character that moves with it (clothes, gear, marks, damage), wants something to come off, fall, spill, break or scatter, or wants an animated character that doesn't exist yet (assetcraft-pixel-generation draws its starting pose first). For explosions, dust and magic on their own, use assetcraft-pixel-effects.
---

# Animating pixel art with Wan

One sprite goes in, and one short animation comes out, in about 30 to 60 seconds.

```bash
# Run it in the project's repository.
assetcraft animate make .assetcraft/drafts/troll/troll.png --name troll/club --kind attack --facing left \
  --character "A big green troll with a wooden club in its right hand, brown trousers and bare feet" \
  --does "It swings the club up high behind its head, holds it there, then smashes it down on the ground in front of it, then straightens up"
assetcraft animate again troll/club --does "..."            # a new clip, changing only what's given (--seed, --frames, --size and so on)
assetcraft animate retime troll/club --drop 14              # the same clip, timed another way, in 2 seconds. Also --keep, --speed, --drawings, --auto
assetcraft animate touchup troll/club                       # out to be fixed by hand, and back with --done
assetcraft animate fx troll/club impacts/blunt-hit --at 13 --pos 26,116      # only when the user asks. --clear takes it off
assetcraft publish troll/club                     # only once it's approved: see assetcraft-publish
assetcraft look troll/club                        # for you: the published one and the draft, each frame enlarged with its number. --frame 13 is one, with a grid
assetcraft animate list
assetcraft overlay troll/hat --attach hat.png --at 63,45     # only when the user asks: art that moves with all of its animations, without a GPU
assetcraft sequence .assetcraft/drafts/troll/drops-club.yaml            # only when the user asks: sprites, animations, effects and loose parts on one timeline
assetcraft draw troll/rig.yaml                    # without Wan: its parts moved on joints or bones, by poses written in the rig, below
```

**Run `assetcraft show <object>` first**, such as `assetcraft show toad`. It says what there is of it already, and everything it has to fit: what the whole project, its level or other collections, and the object itself say about how things look, move and sound. When it has many assets, only some are printed, and `assetcraft list toad --find "<words>"` finds any other. Its `move` says how things move here, its `look` is the `--character`, and its `never` what to leave out. What the user says wins. With nothing written down, go on without: `assetcraft-organize` writes it.

## Showing the user: always on the canvas

**Whatever you show the user goes on the canvas, on a board of its own, with the link to that board**, whether it's published, a draft or only an idea being tried: every option of a picture, an animation, an effect or a sound, and the states and scenes they're in. The canvas has boards as a browser has tabs, and the user's own are never changed.

- **Never ask the user to look at, listen to, compare, pick, review or approve anything without the link to the board that has it.** Saying what you made, or giving paths to its files, is never instead of that link: a file shows one version alone, and the board shows them all together, where the user can change them. That goes for every message that waits on the user, after the first round and after the tenth.
- **Before you ask, run `assetcraft link` with all that you're asking about, on the board you're working on with the user**, such as `assetcraft link troll/idle troll/roar --board "Troll idle options"`, and give the link it prints. Every option goes on the same board, in one link: never a link for each. Each round goes on the same board, by the same name. An asset that's on it already has its new versions there by itself, and running `link` with it again changes nothing. Start another board for something else.
- **Give the link first, as a markdown link that says what's on the board**, such as `[the troll's idle options on the canvas](http://127.0.0.1:4747/#board:troll-idle-options)`, then what to look at there and what you're asking, and the files only after that, if at all. Never put a link together yourself, since the address isn't always the same.
- **The canvas only shows things: the user picks by telling you**, such as which versions to keep, which to throw away and what to try again. Publish and throw away only what they said, as `assetcraft-publish` says.
- **Call each version by its label**, as the board and `assetcraft show` have it, such as B or "big ears", and never by its seed, its file or where it is on the board. A new one is called a letter. Once you've looked at it, call it what makes it different, in a few words: `assetcraft label troll/idle@B "big ears"`. The user can rename one on the board too, so read the labels again with `assetcraft show` before you go on. `publish`, `clean`, `link` and `look` take one as `"<object>/<asset>@<label>"`, and the others take its file, which `assetcraft show` has beside its label.
- Each command that makes a version, and `assetcraft look`, end with the link to the board that has it, or with the `assetcraft link` that puts it on one. Run that, and give the link.
- **When the canvas isn't running, `link` starts it**, opened at that board in the user's browser. When it's running, the board opens beside the user's others, with a dot on its tab. Never run `assetcraft canvas` yourself, and never stop it: it stops by itself an hour after nobody has it open. When `link` says it wasn't started, give the user the command it says opens it.

## What the user wants

- **One clip for each animation asked for, then change it as they say.** Never a batch of seeds to choose from: they want quick rounds, not a long wait. Asked for three movements, make them one after another and show each as it's done.
- **Two files for each, and nothing else**: the animation, `.assetcraft/drafts/<character>/<move>.webp`, and its sprite sheet, `<move>-sheet.webp`, with every drawing in order at 1x. Only that movement is in them: no background, no comparison side by side, no movements joined together. The script writes both, and a new version replaces them. The character's picture, sounds and voice are in the same folder, so use the name that `assetcraft list` has, and put nothing there the user didn't ask for. What it works with is in `~/.local/share/assetcraft/takes/<repo>/`, for you to read and not to show.
- **Effects and overlays only when they ask.** Picking one from `assetcraft-recommend`'s list is asking. An overlay adds two files for each movement, as below.
- **Snappy rather than smooth**, with few drawings and long holds. Wan's own timing is too smooth for pixel art.
- **Standard sizes and a true pixel look**, as below.

## The steps

1. **The starting pose.** If the project has the character, use its own sprite: `--crop x,y,w,h` takes one frame out of a sheet. Fix any wrong pixel in it first, with `assetcraft touchup`, or it's in every drawing. If there's none, draw one with `assetcraft-pixel-generation`, and let the user pick it before animating. Every movement of a character comes from that one picture.
2. **Make one clip** with `make`. Tell the user what's being made, and that ComfyUI shows its progress in its Logs panel (Ctrl+`), if they want to watch.
3. **Look at `frames.png`**, at the path it prints: every frame of the clip with its number, and the kept ones in red. `assetcraft look` has only the kept ones, larger, with how long each is shown, and an overlay on what it goes with. Check that the movement is complete, nothing is broken or missing, and the holds are on the right poses. Act on any warning it prints.
4. **Fix what's wrong with the smallest step that does it:**
   - Broken frames (a third arm, a second ball, a flash): `retime --drop`, or `--keep` with other frames.
   - A hold on the wrong pose, too slow or too fast: `retime --keep 0:2,3:3,8:9,12:9,...`, where each is a frame and its ticks of 31 ms, or `--speed`.
   - A few wrong pixels: `touchup`, as below.
   - A wrong movement: `again` with a clearer `--does`. It keeps the words, the seed and the sprite it was made with, so read its notes. See "Coming back to one". Change the seed only when the words are already right. After two tries that fail the same way, show the user the best and say what's wrong.
5. **Show it**: the link to it on the canvas first, where it plays beside the published one, which is the last line of `assetcraft look troll/club`, then a link to the animation and one to its sheet. Add a sentence on anything that still isn't right. You only see still frames, so the user judges the motion.
6. **Publish it** once they approve: `assetcraft publish` puts the same sheet where the project loads it, prints each frame's duration for `anims.create`, and keeps every drawing, so it can still be changed later. Never change a project's art before that.

## Coming back to one

`again`, `retime`, `touchup` and `fx` go on from a published animation as from a draft, on any computer. **Only `again` can go wrong**, since it uses the character's words and its sprite as they were back then. `assetcraft show troll/club` has a `note` when either has changed since, and `again` says it before it starts:

- **The `look` in its doc is another now:** give it as `--character`, word for word. Read the old `--does` too: it can still name a claw that's a fist by now.
- **The sprite is another now:** add `--sprite .assetcraft/published/troll/troll.png`. The others of its animations still show the old one, so tell the user which those are, and let them say whether to make them all again. When the change is small and lies flat on the body, an overlay does it without.
- Change one thing at a time: the words, or the seed.

## Asking for a movement

- **Something that only floats, rocks, swings or turns as a whole needs no animation**: `sways` and `turn` in its object's state do that with a still picture, as `assetcraft-organize` says.
- `--kind attack` has a wind-up, a hit, and ends where it began. `action` also ends where it began, such as a wave, a jump or a cheer. `change` ends in another pose, such as a turn, a fall or sitting down. `loop` is a walk, a hover or standing.
- `--frames` is how long Wan's shot is: 25, or 29 or 33 for more than one thing to do. 17 cut the movement short, and 41 was too smooth. The script tells Wan to finish the whole movement within it.
- One movement to a clip is safest. "Lifts its arm, waves twice, lowers it" in 25 frames only lifted and lowered the arm. For more than that, try 33 frames and `--strong`.
- `--does` says the whole movement in order, in plain words, with where each thing goes: "up high behind its head, holds it there, then straight down onto the ground in front of it".
- `--character` names each part that must stay, and which hand holds what. Use the same words for all of its movements.
- A walk is "in place, like on a treadmill". The code moves it.
- Don't name fire, rockets or smoke, not even for something that flies, or Wan draws them. Add them with `fx` if they're asked for.
- To start from another animation's pose, give `make` a frame of it: `goblin/turn@24` starts a side-on walk from the end of a turn, so he keeps his proportions.
- For something thrown or dropped, add `--pieces`, or the cleanup takes it for a stray bit.
- For something that comes off the character and has to stay itself, don't have Wan draw it coming off. Take it off the sprite first with `assetcraft parts cut`, below, give `make` the picture of the rest, and put the piece back in with `assetcraft sequence`, or have the code move it.
- Timing: an attack keeps about 12 drawings, with the wind-up and the hit held about 280 ms each and at most one drawing between them. A loop keeps 8. `--drawings` changes it.

## Standard sizes

- `--size` is the finished frame: 32, 48, 64, 96, 128 (the default), 192 or 256 square. Use one size for all of a character's movements, with room for the widest swing. If it says `CUT OFF`, make it again one size up.
- The sprite goes in pixel for pixel, and stands on the same line in every frame. Nothing is ever scaled or turned afterwards. Every pixel is solid or empty, in one of the sprite's own colors, 40 at most.
- Wan works on about 640x640. At 768x768 the character flashed dark and bright. At 256 a pixel is only 2 of the video's, which hasn't been tried, so expect more to clean up.
- One pixel size in a project: check the sizes of its other art first.

## Facing both ways

Make every movement facing the same way, and let the code mirror it for the other. Never run `make` again for the other side: it takes as long, and the character comes out different. Nearly every engine can flip a sprite as it draws it, at no cost and with no more files, and that covers the still picture and all of its animations. In Phaser 4, for example, it's `sprite.setFlipX(true)`. Check how the project's own engine does it.

- Flip each frame in its place, around its middle. Flipping a whole sheet also reverses the order of its frames.
- An effect is a sheet of its own, so flip it too, around its origin. Its `x` in the character's frame becomes the frame's width minus `x`.
- Flipping the picture often leaves the rest where it was: an off-center hitbox, or the point a shot comes from. Check those in the code, and mirror them as well.
- Lettering reads backward, what's in one hand moves to the other, and light from one side comes from the other. Most games accept the last two. Tell the user if the character has lettering, or anything else that has to stay on its side.

## Overlays: art that moves with the character

`assetcraft overlay` takes any art, drawn once for the starting sprite, and makes it move with the body through all of the character's animations. It needs no GPU, and takes a few seconds for each. The code draws the result on top, so the animations don't change. What it's for is up to the user: clothes, gear, dirt, damage, team colors. Never make another version of a character with `make` for something an overlay can do.

```bash
assetcraft overlay troll                                            # where its start.png is, to draw over
assetcraft overlay troll/vest --paint vest.png                      # flat on the body
assetcraft overlay troll/mud --paint mud-1.png mud-2.png mud-3.png  # versions of it, in one sheet
assetcraft overlay troll/hat --attach hat.png --at 63,45            # sits on one spot, and can stick out
assetcraft overlay troll/flag --attach flag.png --at 92,50 --grip 2,44 --behind
assetcraft overlay troll/torch --point 78,50                        # no art: where that spot is in each frame
assetcraft overlay troll                                            # makes them all again, after an animation changes
assetcraft overlay ship/flag --on hull --attach flag.png --at 40,12 # on a still picture instead: ship/hull
```

- **`--paint`** is for what lies flat on the body. Draw it on a copy of `start.png`, or on an empty picture of the same size, so it can also come from the user. With Aseprite's MCP, open `start.png` as one layer, draw on another, and export only that one. Shade it as the sprite is shaded there.
- **`--attach`** is for what sticks out. `--at` is the spot of `start.png` it sits on, and `--grip` the pixel of the item that goes there: the middle of its bottom, unless you say. An item drawn in place over `start.png` needs no `--grip`. `--behind` puts it behind the character, and `--upright` keeps it from tilting. Choose a spot that moves as the item should: a flag on a shoulder leans when the arm swings.
- **`--point`** is for what the code makes itself, such as particles, a light or a held item. It writes `<character>-<overlay>.json`, with `x`, `y`, `turn` in degrees clockwise, and `seen`, for every frame of every movement. In a scene, `follows: troll.torch` keeps an effect on that spot, and in one of the troll's states, `follows: torch`.
- Keep to the sprite's pixel size, with every pixel solid or empty.
- **Look at the page of each movement**, at the path it prints, and above all at frames it calls `TORN` or `OUT OF SIGHT`. Then give the user the link to the board that has the animation, from `assetcraft link <object>/<move> --board <name>`, and the moving previews, `<move>-<overlay>.webp`, after it.
- In the code, draw `<move>-<overlay>-sheet.webp` on top of the character, at the same place, flip and frame. Versions are one under the other, and it prints how to count them. An item that sticks out gets bigger frames with the character's in the middle, so line both up by their middles. In Phaser 4, for example, it's a second sprite whose frame is set from the first one's.

**On a still picture**, `--on` names it, and all three work the same. The picture can be of any size, and so can its overlay. `assetcraft overlay ship --on hull` prints where its `start-hull.png` is. On a sheet of damage from `assetcraft damage`, it's at the same place in every stage, painted art is gone where the picture is, and a point's `seen` says from when what was there is gone. It makes `hull-flag-sheet.webp`, to draw on top of the picture with their middles lined up. `--at` and `--point` can also be beside the picture, such as where a shot leaves a barrel. An overlay is on the animations or on one still picture, not on both.

**What it can't do.** Tell the user before making one that runs into these:

- It only adds. Missing parts, holes to see through and a ragged outline need an animation of their own.
- It only knows what the starting sprite shows. Where the body twists or an arm covers it, painted art tears or lands on the wrong part. Dirt and scratches hide that, while clothes, stripes and lettering don't. What's attached can slip to another part there too, and it doesn't always warn. For such a movement, leave the overlay out, or make the movement again with less of a twist.
- Painted art stays inside the outline, and keeps its own shading as the body turns.
- What's attached is one stiff, flat piece: it doesn't bend, swing or show another side. Lines one pixel wide break up as it turns.
- It's in front of the whole body or behind all of it, so an arm can't pass between.
- It follows movements from `make`, not those from `assetcraft parts` or on other sprite sheets. With `--on`, it can be on a sheet that `assetcraft add` took in, but at the same place in each frame.
- Each overlay is one more sheet for each movement, and goes with one version of it. After `again`, `retime` or `touchup`, run `assetcraft overlay <character>`, which makes those again that need it. A published one has a newer draft then, to publish too.

## When they like it, or it's finished

`assetcraft-publish` has the rest: `assetcraft publish` keeps the picked version, copies it to where the project loads it, deletes the others, and keeps what it's made from, so it can be changed whenever they like. Use that skill when the user likes a version, says it's good enough for now, or wants one dropped. Never copy a file into the project yourself, or delete versions by hand.

## Touching up

`touchup` writes the kept drawings to a file to fix, and prints where it is and which of Wan's frames each drawing is. Then `touchup --done` takes it back. Until then it isn't handed out again, unless `--over` says to start over without the changes. It stops if the size or the number of drawings changed, or if any pixel is half clear, and lists colors the sprite didn't have.

Aseprite is optional, and better when it's there. `touchup` finds it by itself, and `assetcraft status` says whether it did:

- **Aseprite, and its MCP's tools** (such as `view_sprite` and `draw_pixels_at`): use them, on the `touchup.aseprite` it wrote. Give them the first path it prints. If they say the file isn't found, their server runs on Windows, so give them the Windows path.
- **Aseprite, without those tools:** offer once to set up its MCP, and say what it is: someone else's free program, which runs on the user's computer and lets you see and fix the drawings in Aseprite. Only add it if they say yes, as `docs/aseprite.md` in the assetcraft repository says. Its tools are there from the next session. Until then, or if they say no, use `touchup --png`. The user can also open `touchup.aseprite` and fix it themselves.
- **No Aseprite:** it writes `touchup.png`, with the drawings side by side at their real size. Change its pixels with a script or any image editor. That's all it takes, so don't ask the user to get Aseprite.

Whichever it is:

- Look at it enlarged by a whole number, and save it at its real size.
- Keep to the palette, with no soft brushes, no scaling and no turning.
- It's for a handful of pixels. If half a frame is wrong, drop the frame.

With the MCP, `view_sprite`, `read_rows` and `render_onion_skin` are for looking, and `draw_pixels_at`, `erase_region`, `replace_color` and `copy_region` for fixing. The drawings are on the layer `character`, and frames count from 1. Don't start its preview server: it can be reached from the network.

## Effects, when asked

Choose one with `assetcraft-pixel-effects` (`assetcraft effect list dust`), or write one with it when none fits. `--at` is the number in `frames.png` of the frame it starts on, usually the hit. `--pos` is where its origin goes, in the sprite's own pixels: read it off `assetcraft look troll/club --frame 13`, and check it with `--mark 26,116`. `--behind` puts it behind the character, `--seconds` cuts it short, `--fade` then thins it out over that many more seconds instead of stopping it dead, and `--opts '{"light": 0}'` takes off the soft glow. If it goes past the sprite's frame, the preview gets a bigger standard square, and the character doesn't change.

It stays a layer of its own. Both sheets leave it out, and `sheet` prints when and where it plays, and `assetcraft effect sheet` makes the project's file for it.

## When Wan can't do it

- **`assetcraft parts`**, below, for something that must not change by a single pixel: a person standing and breathing, or a machine, an animal, a door, anything whose parts turn, slide or stretch. A person's walk from it is stiff.
- **`assetcraft sequence`**, below, for parts that come off, fly, tumble, drift or glow.
- Anything else drawn by numbers, with `assetcraft-pixel-code`. Never a script of your own that writes the frames, which nobody could make again.
- Tried and dropped, so don't suggest them: 3D models turned into pixel art (Blender, SpriteKiln), and separate drawings for the side view.

Wan 2.2, its speed LoRAs and the pixel-animate LoRA are Apache 2.0. The models and where they came from are in `docs/comfyui.md` in the assetcraft repository, and `docs/animation.md` says why it all works as it does. It runs in the user's ComfyUI, on this computer unless `assetcraft connect` says where else: if it can't be reached, ask the user to start it, or where it is. Wan needs nearly all of the GPU, so if another program, such as LM Studio, has a model loaded, ask first. `assetcraft unload` frees it. ComfyUI does one job at a time, and each time it's given one for another model than the last, it loads that one, which takes seconds. So make all of one kind together, such as every line and then every picture, rather than a line and a picture for each character in turn, and give each command all that it's to make at once: what one command sends runs together, even while something else is using ComfyUI.

## assetcraft parts: moving the parts of one picture

`assetcraft parts` cuts one picture into parts and moves them. A person goes on `joints`, with ready-made movements: `walk`, `idle` and `wave`. Anything else goes on `bones`, with movements written as poses, below. Every frame is made of the picture's own pixels, and a part that turns keeps its colors without mixing them, so it looks the same throughout. It needs no GPU, and takes a few seconds.

Put the rig and its pictures among the object's drafts, as `.assetcraft/drafts/<object>/<rig>.yaml`, and make it with `assetcraft draw`: each movement is then a draft of the object's, to look at and publish, and the rig is kept with it, so `assetcraft draw <object>/<movement>` draws it again from what git has.

```bash
assetcraft parts rig .assetcraft/drafts/dwarf/rig.yaml   # how it's cut, with the joints drawn on. Look at it before making anything
assetcraft draw dwarf/rig.yaml                           # each movement a draft: a sheet, a moving preview and every frame on one page, then what it checked
```

`assetcraft parts make rig.yaml` does the same anywhere else, and writes the sheets beside it.

```yaml
name: dwarf
image: dwarf.png      # a `cutout`, with `width`, or a finished sprite, without
width: 100            # how wide the sprite is. Every position below is in its pixels
facing: right         # `near` is the side closer to us, `far` the other
joints:               # an arm can go without an elbow, and a character that floats without legs
  neck: [50, 30]
  hip_near: [42, 66]
  knee_near: [42, 76]
  ankle_near: [40, 85]
  shoulder_near: [38, 33]
  elbow_near: [31, 46]
  hand_near: [32, 59]
  # and the same for far
parts:                # front to back. A shape is a box [left, top, right, bottom], a list of points, or a list of either
  hand_near: {shape: [26, 54, 38, 61]}
  lower_arm_near: {shape: [[25, 42], [37, 42], [37, 56], [26, 56]]}
  lantern: {shape: [23, 60, 38, 75], follows: hand_near, hang: true}    # hangs and sways
  eyes: {shape: [[52, 18, 55, 20]], follows: head, closed: [50, 14]}    # blinks, in the color at that point
  upper_arm_far: {shape: [60, 28, 74, 50], fill: [69, 46]}              # what's hidden gets the color at that point
  # and upper_arm, thigh, shin and foot for each side, head, body
motions:
  walk: {stride: 0.42, swing: 16, narrow: 0.8, steady: near, ms: 90}    # steady: the arm that carries something
  stand: {kind: idle, ms: 167}
  wave: {arm: far, raised: 110, bend: 30, swing: 18}
```

- To place joints and parts, enlarge the sprite 14 to 24 times, with a grid labeled every 5 pixels, and read the positions off it. Expect two or three rounds: stray bits in a moving frame are nearly always a shape that takes in a pixel of the part next to it.
- Let shapes overlap at the joints, and run on under whatever is in front, so no gap opens as they turn.
- It can't draw what the picture doesn't show: a hidden area is filled in plainly. Ask FLUX for a side or three-quarter view with the arms away from the body and the legs apart.
- Set `stride` so that what `make` says the walk moves, times the frames a second, is the speed the code moves it at. Otherwise its feet slide.
- A person's movement that isn't one of the three is written with bones instead, below.

### Bones: anything that isn't a person

```yaml
image: claw.png
frame: [64, 64]          # each frame's size, when it's bigger than the picture. Drawn things can be any size
place: [10, 4]           # where the picture's top left is in it
bones:                   # each turns about `at`, and moves with the bone it `follows`. `body` is the whole picture, at its middle
  arm: {at: [20, 14]}
  piston: {at: [20, 14], follows: arm, stretches: {rows: [18, 22]}}   # rows 18 to 21 repeat as it stretches, like a tube
  jaw: {at: [22, 30], follows: piston}
parts:                   # front to back, as for a person. A part goes on the bone of its own name, or the one it `follows`
  jaw: {shape: [16, 30, 30, 40], looks: {open: claw-jaw-open.png}}
  piston: {shape: [17, 14, 24, 30]}
  arm: {shape: [10, 8, 30, 16]}
  base: {shape: [0, 16, 40, 40], follows: body}
looks:                   # the same picture, damaged or painted. Each is a layer that goes over every movement
  hurt: claw-hurt.png
spots:                   # points that move with a bone, for the code: where a cable is held, where sparks come from
  tip: {at: [24, 40], follows: jaw}
motions:
  grab:
    loop: false
    keys:                # each key a pose, shown for its ms. A bone is a turn in degrees, clockwise, a move [x, y], or both, with `stretch`
      - {ms: 80, tween: 2, ease: true}                         # tween: frames between it and the next. ease: slow out and in
      - {ms: 60, arm: 20, piston: {stretch: 6}}
      - {ms: 160, arm: 20, piston: {stretch: 6, turn: -10}, jaw: 35, show: {jaw: open}}
      - {ms: 80, hide: [jaw]}
```

- Each frame has every bone at rest unless the key moves it: write the whole pose in every key, not what changed.
- A bone's turn and move are from where it'd be on the one it follows. Parts past the end of a band that stretches move along with it.
- A part's `looks` are pictures of the whole the same size, of which only that part's pixels count. A key `show`s one, and `hide` leaves a part out.
- Every look of the rig is a layer, `<movement>-<look>`, of what that look changes, for the code to draw over the movement, frame for frame. The manifest says what it's `over`. Draw what changes on a copy of the picture, at the same place.
- Every spot is in the manifest, `[x, y, turn]` for each frame, in the frame's pixels.
- `assetcraft parts rig` draws the bones and spots on the picture. Look at it first.

### Taking parts off a sprite

`assetcraft parts cut` saves parts of a finished sprite as pictures of their own, and one of what's left without them. The file needs only `image` and `parts`, with no joints. It works on anything: a lantern that's put down, a lid, a wheel, a crate in pieces.

```bash
assetcraft parts cut dwarf.yaml                  # every part in the file, as dwarf-<part>.png, and dwarf-rest.png
assetcraft parts cut dwarf.yaml --only lantern   # take just this off
```

- Every picture is the sprite's size, so drawn at the same place they make the sprite again. It prints each one's box and middle.
- A pixel goes to the first part in the file that has it, so list them front to back. Crumbs and thin slivers along a cut go with the part.
- Look at the page it prints. If a part says it's in several bits, its shape takes in a pixel of something else.
- It can't know what was behind a part. `fill: [x, y]` on the part behind paints what's covered in the color at that point, if its shape runs on under there. Otherwise it's a hole.
- The edge is cut clean. If it should look torn, worn or finished, draw that on the pictures.

## Sequences: several things on one timeline

`assetcraft sequence` makes one animation and its sheet out of sprites, animations, effects, sheets the project has already and loose parts. Use it when things have to happen together or after each other: coins that fly out of a chest, a hat that falls off, a crate that breaks, a character that falls down and fades away. It needs no GPU, and takes a second or two.

```bash
assetcraft sequence .assetcraft/drafts/dwarf/drops-lantern.yaml   # writes .assetcraft/drafts/<object>/<asset>.webp and <asset>-sheet.webp, for its name
```

```yaml
name: dwarf/drops-lantern
things:                                   # back to front: what's later is in front
  - {sprite: dwarf-rest.png, until: 10}   # from `parts cut`, so it lies where it was
  - {sprite: dwarf-lantern.png, until: 6}
  - {animation: dwarf/kneel, at: 10}      # made from dwarf-rest.png, so it starts where that is
  - {sprite: dwarf-lantern.png, at: 6, throw: {to: 100, high: 8, spin: 4}, lands: impacts/blunt-hit, until: 30, then: spawn/dissolve-burn}
```

**What a thing is**, one of these. Pictures are found from the file's own folder.

- `sprite`: a finished picture, or a frame such as `goblin/turn@24`.
- `animation`: one made with `animate make`, with the timing it has. It holds its last drawing. `grounded: true` keeps its lowest pixel on the floor, for a fall that drifts, and not for a jump.
- `effect`: one of pixelfx's, or the project's own, such as `slime/burst.js`, with `opts`, `start`, `seconds` and `fade_out` (`--fade`, in seconds). Its `pos` is its origin.
- `sheet`: a sprite sheet, with `frame: 32` or `[w, h]`, and `use: [0, 7]` for some of its frames, `ms` for each one's length, `loop: true`, and `origin`, the pixel that goes at `pos` (default: its middle).
- `chips`: a few pixels from anywhere on a picture. `chip: [2, 5]` is how big.

**What happens to it**

- `at` is the frame it comes on, and `until` the frame it's gone. Without `until` it stays, but an effect or a sheet goes when it's over.
- `pos: [x, y]` is where its middle goes. Without it, a picture is where it lies in its own frame. Every position is in the pixels of the first sprite's frame, and can be outside it.
- `throw`: `to` is the x where it comes down, `high` how far up it goes first, `spin` a quarter turn every so many frames (negative is the other way), or `turn` so many degrees a frame, any angle, slowing as it bounces. It ends on the side nearest to how it lands, and `flat: true` on its long side. `bounce` (0.38) and `pull` (1.1) are how lively and how heavy it is. With nothing in it but `{}`, it drops.
- `path: [[frame, x, y], [frame, x, y, degrees], ...]` moves it from key to key instead, evenly, by so many pixels from where it is and turned so far, and it stays at the last. Not with `throw`.
- `drift: [x, y]` moves it along by so many pixels a second, whatever else it does: the wind, a train going by. On the sequence, it's for everything, and a thing's own `drift: [0, 0]` keeps it still.
- `glow: true` puts it on a sheet of its own, `<asset>-glow`, which goes over the sequence frame for frame, for the code to draw lighter: sparks, fire, lamps.
- `lands` plays an effect or a sheet wherever it hits the floor. `then` plays one in its place when it's gone, and one from `effect list --on` plays on it, as it lies there. Both take a name, or the settings of an effect or a sheet.
- `fade: 8` breaks it up over its last 8 frames.
- `count: 12` makes 12 of it. Any number in `at`, `until`, `pos` and `throw` can then be `[low, high]`, and each one gets its own. `seed` on the sequence changes the picks.

**For the whole sequence:** `frames` is how long it is, when nothing in it ends. A frame is 62 ms, unless `ms` says. `ground` is the floor, at the first sprite's feet unless you say. `size` is the standard square, and the smallest that fits without it.

- **Look at the page it prints**, with every frame numbered as `at` and `until` count them. Change one number, and run it again.
- **In the project**, it says where the sprite's own frame is in the bigger one, so the sequence can take the sprite's place without a jump. It prints each drawing's duration, and the frames where things land, for sounds. Everything is in the one sheet, effects too.
- **`sequence -o`, `parts cut` and `animate sheet` stop at a file they'd write over** that git doesn't have, or that was changed since they wrote it. Give another name or folder, and `--replace` only when the user would rather lose that file. A sequence never takes the name of another draft either.
- **Keep the `.yaml` and its pictures** until the sequence is published. It makes the same one again every time. After that, `assetcraft sequence dwarf/drops-lantern` puts them back to change.
- **To have an animation always come with its sound and its effects**, in every scene, write a state of the object, with `assetcraft-organize`. It has no file of its own, and the project's code can read it from the manifest.
- **To only look at several things together**, such as two characters fighting, make a scene with `assetcraft-scenes`. A sequence is one animation that the project loads.
- **Nothing drawn in that belongs to the floor.** Some effects have a shadow under them, such as `pickups/coin-spin`, and it flies along when they're thrown. Erase it from the sheet first.
- **What it can't do:** it places, throws, moves along paths and plays. What's thrown hits nothing but the floor. For a body that moves, use `make` or a rig first. If each time should be different, or things should bounce off the level, give the code the cut pictures and let it throw them.
