---
name: assetcraft-pixel-generation
description: Make still pixel art for free on the user's own GPU through ComfyUI (FLUX.2 klein with a pixel-art LoRA) - characters, sprites, items, icons, backgrounds, layered backgrounds that scroll without a seam (parallax), concept art and image edits - and turn any picture into true pixels at a standard size, on transparency. Use for any new picture or sprite, a character's starting pose before it's animated, a change to a picture, or cutting out a background. To make a character move, use assetcraft-pixel-animation. For explosions, sparks, smoke and magic, use assetcraft-pixel-effects, and for buttons and panels assetcraft-pixel-ui.
---

# Pixel-art pictures with ComfyUI

This is the first of three skills: **assetcraft-pixel-generation** draws the still picture, **assetcraft-pixel-animation** makes it move, and **assetcraft-pixel-effects** adds explosions, dust and the like. **assetcraft-pixel-ui** turns a drawing into buttons and panels. For what they sound like, there are **assetcraft-sound-effects**, **assetcraft-sound-voices** and **assetcraft-sound-music**.

**Run `assetcraft show <object>` first**, such as `assetcraft show toad`. It says what there is of it already, and everything it has to fit: what the whole project, its level or other collections, and the object itself say about how things look, move and sound. When it has many assets, only some are printed, and `assetcraft list toad --find "<words>"` finds any other. Put its `look` in the prompt word for word, the project's and the object's, the same in every prompt, since other words draw another style. Take from its `theme` only what can be seen, or the model draws that too. Give `pixelate` the `--palette` it names, and keep to its `never`. What the user says wins. With nothing written down, go on without: `assetcraft-organize` writes it.

It all runs on the user's own GPU, in their ComfyUI, on this computer unless `assetcraft connect` says where else. If `status` can't reach it, ask the user to start it, or where it is. `docs/comfyui.md` in the assetcraft repository has its setup and models. If another program, such as LM Studio, has a model on the GPU, ask before making anything (this needs about 12 GB); `unload` frees it. ComfyUI does one job at a time, and each time it's given one for another model than the last, it loads that one, which takes seconds. So make all of one kind together, such as every line and then every picture, rather than a line and a picture for each character in turn, and give each command all that it's to make at once: what one command sends runs together, even while something else is using ComfyUI.

```bash
assetcraft status                                   # up? GPU memory, models present
assetcraft image "PROMPT" --name chest/closed -n 4         # seeds 1-4, 1024x1024, plus a contact sheet
assetcraft image "PROMPT" --name shop/room -W 1920 -H 1088 --lora 0.8
assetcraft image "Make the potion purple. Keep the rest the same" --name potion/purple --ref .assetcraft/drafts/potion/idea-s3.png --keep-box 150,170,220,260   # only in that box
assetcraft pixelate .assetcraft/drafts/troll/idea-s1.png .assetcraft/drafts/troll/idea-s3.png -o .assetcraft/drafts/troll/troll.png --size 128 --tall 96 --transparent model --each   # troll-s1.png and troll-s3.png, to choose from: sprites 96 tall, in 128x128 frames
assetcraft remake troll/troll                       # a published one's large picture again, to change a part of it
assetcraft pixelate .assetcraft/drafts/troll/troll-edit-s2.png -o .assetcraft/drafts/troll/troll.png --like troll/troll   # and that, in the published one's size, place and colors
assetcraft touchup troll/troll                      # out to be fixed by hand, and back with --done
assetcraft pixelate .assetcraft/drafts/chest/key-s1.png -o .assetcraft/drafts/chest/key.png --size 64 --transparent model --palette .assetcraft/drafts/chest/chest.png   # in the chest's colors
assetcraft pixelate .assetcraft/drafts/shop/room-s2.png -o .assetcraft/drafts/shop/room.png -w 640  # a whole scene
assetcraft pixelate .assetcraft/drafts/guide/face-s2.png -o .assetcraft/drafts/guide/portrait.png --size 192 --tall 162 --transparent model --crop 0,0,1024,880   # only that box of it: a head and shoulders cut off straight, on the frame's bottom edge
assetcraft backdrop repeat .assetcraft/drafts/swamp/hills-s2.png       # a layer whose right edge runs on into its left
assetcraft backdrop scroll .assetcraft/drafts/swamp/sky.png:0.1 .assetcraft/drafts/swamp/hills.png:0.4 --name swamp/parallax   # watch the layers go by
assetcraft cutout portrait.png -o portrait-cut.png  # only the background goes, at full size
assetcraft unload                                   # free the GPU now
```

## Showing the user: always on the canvas

**Whatever you show the user goes on the canvas, on a board of its own, with the link to that board**, whether it's published, a draft or only an idea being tried: every option of a picture, an animation, an effect or a sound, and the states and scenes they're in. The canvas has boards as a browser has tabs, and the user's own are never changed.

- **Never ask the user to look at, listen to, compare, pick, review or approve anything without the link to the board that has it.** Saying what you made, or giving paths to its files, is never instead of that link: a file shows one version alone, and the board shows them all together, where the user can change them. That goes for every message that waits on the user, after the first round and after the tenth.
- **Before you ask, run `assetcraft link` with all that you're asking about, on the board you're working on with the user**, such as `assetcraft link troll/idle troll/roar --board "Troll idle options"`, and give the link it prints. Every option goes on the same board, in one link: never a link for each. Each round goes on the same board, by the same name. An asset that's on it already has its new versions there by itself, and running `link` with it again changes nothing. Start another board for something else.
- **Give the link first, as a markdown link that says what's on the board**, such as `[the troll's idle options on the canvas](http://127.0.0.1:4747/#board:troll-idle-options)`, then what to look at there and what you're asking, and the files only after that, if at all. Never put a link together yourself, since the address isn't always the same.
- **The canvas only shows things: the user picks by telling you**, such as which versions to keep, which to throw away and what to try again. Publish and throw away only what they said, as `assetcraft-publish` says.
- **Call each version by its label**, as the board and `assetcraft show` have it, such as B or "big ears", and never by its seed, its file or where it is on the board. A new one is called a letter. Once you've looked at it, call it what makes it different, in a few words: `assetcraft label troll/idle@B "big ears"`. The user can rename one on the board too, so read the labels again with `assetcraft show` before you go on. `publish`, `clean`, `link` and `look` take one as `"<object>/<asset>@<label>"`, and the others take its file, which `assetcraft show` has beside its label.
- Each command that makes a version, and `assetcraft look`, end with the link to the board that has it, or with the `assetcraft link` that puts it on one. Run that, and give the link.
- **When the canvas isn't running, `link` starts it**, opened at that board in the user's browser. When it's running, the board opens beside the user's others, with a dot on its tab. Never run `assetcraft canvas` yourself, and never stop it: it stops by itself an hour after nobody has it open. When `link` says it wasn't started, give the user the command it says opens it.

## Standard sizes

**Everything finished is a standard pixel-art size.** That, and true pixels, is what keeps it looking like pixel art.

- Sprites: a square of 16, 24, 32, 48, 64, 96, 128, 192, 256, 384 or 512. `--size` puts the sprite in one, pixel for pixel, standing in the middle a sixteenth above the bottom, where every frame of its animations will stand. One that `--crop` cuts off at the bottom, such as a bust, sits on the bottom edge instead.
- Scenes: 320x180, 427x240 or 640x360, which `-w` makes from a picture of about 16:9, such as 1920x1088.
- Buttons and panels are the exception. They stretch to any size: see `assetcraft-pixel-ui`. A sheet of damage has frames of the size its sprite is.
- One pixel size in a whole project: every sprite, background and effect is shown enlarged by the same whole number. Choose `--tall` from how tall the character is beside the others in the project, and then the frame that leaves room for its movements. Look at the sizes the project already uses first.
- Never scale or turn a finished sprite, and never leave pixels half clear. For another size, run `pixelate` again on the big picture. A part that has to turn turns in a rig or in `assetcraft draw`, which never mixes its colors.
- **Another color of a finished one**, its outline, or the same picture down on the frame's bottom edge: `assetcraft recolor`, never a script. Anything else drawn by numbers, such as a picture made wider, a cog with its light kept still or one drawn from text: `assetcraft-pixel-code`.

## Where things go

- **Everything for one object goes in one folder.** All the pixel and sound skills take `--name <object>/<asset>` and write to `.assetcraft/drafts/<object>/` in the repository. So a robot's picture, animations, sheets, effects, sounds and voice are all in `.assetcraft/drafts/robot/`. They're drafts, which git ignores. Before making anything, run `assetcraft list`, and use the names that are there, also those that aren't published. Give each asset a name of its own: a sound that goes with `jump` is `jump-sound`. A place, such as a shop, is an object too: its background, music and ambience go together.
- Pictures are `<asset>-s<seed>.png`, and several at once also get `<asset>-choices.png`, with all of them side by side. `pixelate` and `cutout` write where `-o` says, so give them the same folder. `pixelate` never writes over the large picture it reads, or any other in the log: give `-o` the asset's own name, such as `troll.png` for `idea-s1.png`, never the large one's. `prompts.jsonl` there has what made each: the prompt, seed and size make the same output again.
- Look at pictures yourself first: `assetcraft look <object>/<asset>` has all its versions beside each other, enlarged. Then show them to the user: **the link to them on the canvas first**, which is the last line that `look` prints, with all the versions beside the published one at their true size, and then markdown links to the files, relative to the workspace, which VS Code opens in a tab. For several, link the choices first.
- **They pick from finished pixels**, never from the large pictures: what looks best there can fall apart at 64 pixels tall. See "Versions to choose from".
- When they've picked, publish that one, as below. For a sprite, that's the finished one from `pixelate`, and not the big picture.
- To see one at its true size with the project's other things, such as a character in front of its background, put it in a scene: `assetcraft-scenes`.

## Versions to choose from

1. **Draw 3 or 4** with `-n`, and look at `-choices.png` yourself. Drop those that are wrong: cut off, facing the other way, a part too many or missing, something behind them. If all are, change the words, and don't show them.
2. **`pixelate` the rest at once, with `--each`**, and `-o .assetcraft/drafts/troll/troll.png` for `troll-s1.png` and so on, by their seeds. Each gets its own colors, unless the docs or the project name a `--palette`.
3. **`assetcraft look troll/troll`** has them beside each other. Show the user that picture, with the link to them on the canvas, and say in a sentence which one you'd take, and why.
4. **Once they've picked the first sprite, keep its colors.** If the docs have no `colors`, write `colors: .assetcraft/published/troll/troll.png` in the troll's own doc when it's published, so that all that's made for it later matches. One sprite's colors are seldom enough for the whole project: see `assetcraft-organize`.

## Going on with a picture

Now, in a month or on another computer, it's the same: **start from the large picture it was made from, and change only what's wrong.** Never describe it again to change something, not even with the same seed: in a test, other words for a robot's hand redrew all of it.

- **A draft** has its large picture beside it. `assetcraft show troll/troll` says which.
- **A published one** gets it back with **`assetcraft remake troll/troll`**. It's drawn again from what git has, and it says whether it's the same. Don't use the finished sprite in `.assetcraft/published/` as a `--ref`: it's too small, and nearly every pixel comes out different.

Take the smallest step that does it:

| What's wrong | Do |
| --- | --- |
| A few pixels | `assetcraft touchup`, below |
| The size, the colors, or what `--transparent` left or took | `pixelate` the same large picture again |
| Something at an edge that's no part of it, such as a bottom that fades into a pale band | `pixelate` the same large picture again, with `--crop` |
| One part: a hand, a color, something to add or take off | `--ref` the large picture with **`--keep-box`** and `-n 3`, then `pixelate --like` |
| The pose, or most of it | It's another picture: new words, and versions to choose from. Animations and overlays made from the old one don't fit it |
| The words are right, and it came out badly | Other seeds |

1. **Look at the large picture with Read, and give the box in its pixels**: `--keep-box x,y,w,h`, all of the part, and a margin of about its outline's width, or as much more as the new one needs. The model may paint over all that's in the box, so a loose one lets a visor grow over the whole face. Nothing outside it changes.
2. **`pixelate` all the versions at once, with `--like troll/troll`** and nothing else about size or colors: `troll-s1.png` and so on, by their seeds. They get its size, its place in the frame and its colors, and every pixel that wasn't drawn again stays exactly as it's published, those fixed by hand too. It says how many pixels are different, and where.
3. **Colors:** what was drawn again gets up to 3 new ones when it needs them, as for a blue eye on a red robot, and it names them. `--new-colors '#2846e6,#7aa0ff'` gives them yourself, such as another thing's in the project, and `--same-colors` allows none.
4. **Look at them with `assetcraft look troll/troll`**, which has the published one too. A stray pixel or two in the best one is for `touchup`, and no reason to draw more. Publishing one keeps every step, so the next change starts from there.

With `--keep-box`, nothing is lost from one change to the next. Without it, a change redraws everything a little.

After two tries that fail the same way, give the user the link to the board with them, say which is the best and what's wrong, and ask. When a sprite that has animations changes, they still show the old one: `assetcraft-pixel-animation` says what to do.

## Touching up

For a handful of pixels: an eye, a stray dot, a gap in an outline. **Do it before animating**, since every movement is made from this one picture, and it's one fix here and a dozen there.

```bash
assetcraft touchup .assetcraft/drafts/troll/troll-s2.png           # or troll/troll, for the published one or its only draft
assetcraft touchup .assetcraft/drafts/troll/troll-s2.png --done    # a new version beside it: troll-s2-touched.png
```

It writes a `touchup.aseprite` when Aseprite is there, or else a `touchup.png`, at its real size, and prints where. How to change its pixels, with Aseprite's MCP or without, is in `assetcraft-pixel-animation`, under "Touching up", and is the same here, but that its layer is called `picture`. Keep to its colors: `--done` names the new ones.

## When they like it, or it's finished

`assetcraft-publish` has the rest: `assetcraft publish` keeps the picked version, copies it to where the project loads it, deletes the others, and keeps what it's made from, so it can be changed whenever they like. Use that skill when the user likes a version, says it's good enough for now, or wants one dropped. Never copy a file into the project yourself, or delete versions by hand.

## Images

- FLUX.2 klein 4B distilled (fp8): 4 steps, no negative prompts. The pixel-art LoRA is on at 1.0 by default (`--lora 0` turns it off; 0.8-1.2 is useful). Start sprite prompts with `pixel art sprite,` and describe in plain sentences: subject, where it sits, which way it faces, materials, light. Say `no text`.
- For sprites, ask for a `plain flat green background` and then `pixelate --transparent model`, since FLUX can't make transparency. `model` is BiRefNet, which finds the subject whatever is behind it. If it cuts off something thin or held, try `auto`, which removes the corners' color, and raise `--tolerance` if some is left.
- **Crop what the model keeps that's no part of it.** When the bottom of a bust or a portrait fades into a pale band, or something at an edge stays after `--transparent`, don't paint over it with `--keep-box`: the model reads it as background and leaves it. Look at the large picture with Read, and give `pixelate` `--crop x,y,w,h` in its pixels, such as straight across above the band. Only that box is cut out and sized, so `--size` and `--tall` fill the frame with what's left, and a subject it cuts off at the bottom sits on the frame's bottom edge, with no `recolor --seat` after. Publishing keeps the crop, and `--like` and `remake` crop the same.
- Raw output only looks like pixel art. Run `pixelate` before judging it or using it. 640x360 scenes scale evenly to 1280 and 1920 screens.
- **Things that belong together:** give all of a character's frames to one `pixelate`, so they share a palette, and match later sprites to a finished one with `--palette <its file>`.
- Sizes are rounded to multiples of 16. About 2-4 s an image once loaded; the first after a while takes 15-25 s to load.
- **References:** several `--ref`s are "image 1", "image 2" in the prompt; each is scaled to about 1 megapixel for the model. An edit redraws everything slightly, so `--keep-box`, or `--keep-mask`, white where it may change, takes only what's inside, and there only pixels that changed by more than `--threshold` (default 40).
- It can't keep a character identical across poses: in a test, a dwarf kept his look but changed size and dropped what he held. So draw a character **once**, and let `assetcraft-pixel-animation` make every movement from that picture, turns included.

## A background in layers

For a game or a page that scrolls, or a title screen that drifts: 3 or 4 layers, each slower the farther away it is. A background that stands still is one picture.

1. **Draw each layer by itself, a fifth wider than it has to be**: `-W 2304 -H 1088`. The farthest is a whole picture. The others stand on a `plain flat magenta background`, since plants are green. Say where it is and how far it goes: "along the bottom third of the picture, from edge to edge". Two or three seeds of each.
2. **`assetcraft backdrop repeat`** on the large picture. It keeps the stretch whose ends are most alike, 1920 wide, and makes it run on into itself. The cut is in the middle of what it writes, so look there with Read, at full size. Reeds, grass, roots and clouds hide it. A tree or a hill that's cut in half shows, and then another seed is the way. Drawing over the cut with `--ref` left specks around it in a test.
3. **`assetcraft pixelate -w 640`**, with `--transparent auto` for all but the farthest. It reads the color of the top corners when something stands in the bottom ones. If magenta is left between thin things, add `--tolerance 100`.
4. **`assetcraft backdrop scroll`**, from far to near, each with its speed: 0.1 for the sky, 0.3 to 0.5 for hills, 1 for what moves with the ground, and more for what's nearer than that. `reeds.png:1:60` stands 60 pixels lower. Halfway through, all the cuts are in the middle of the view. Give the user that file, and change what they say.
5. **To see them with what's in front**, put them in a scene, each with the same speed as its `scroll`, and `repeats: true`: `assetcraft-scenes`.
6. **Publish each layer**, and not the scroll. In Phaser each one is a `TileSprite`, and `tilePositionX` is the camera's position times its speed, rounded to whole pixels.

- Farther layers are paler, bluer and have less in them, so that what the player has to see stands out.
- For movement in it, such as rain, fog or fireflies, there's `assetcraft effect list weather`.

## Damage for something that stands still

`assetcraft damage` breaks a finished sprite in nine stages, from whole to nearly gone. It's for a crate, a wall, a vehicle: whatever has no animations, or is only moved as a whole. It's drawn by code from the sprite's own pixels, so never ask the model for a broken version, which comes out as something else.

```bash
assetcraft damage .assetcraft/drafts/crate/crate.png --name crate/damaged                                       # damaged-s1-sheet.webp, and damaged-s1-stages.png
assetcraft damage .assetcraft/drafts/crate/crate.png --name crate/damaged --seed 2                              # broken in other places
assetcraft damage .assetcraft/drafts/iceberg/iceberg.png --name iceberg/damaged --glow "#ffffff,#7fd8ff" --cracks "#ffffff,#2f7fd0"
assetcraft damage .assetcraft/drafts/pear/pear.png --name pear/damaged --marks --glow "#c89a5a,#7a4a22"         # it bruises, and keeps its shape
```

- **Choose how it breaks by what it's made of.** `--glow` is the two colors around each hole, the brighter first: orange, as of hot metal, unless you say so. `--cracks` is for what's hard and brittle, such as rock, ice or glass, with its two colors. `--marks` is for what's soft: dark marks with a dotted edge in the second glow color, and no holes.
- **Look at `-stages.png` yourself**, with all the stages enlarged, and show the user that one, after the link to the board that has it. If a hole hides what makes it recognizable, such as a face, try another `--seed`.
- **Publish the sheet**: `assetcraft publish .assetcraft/drafts/crate/damaged-s1-sheet.webp`. The sprite it's made from is kept with it. After changing the sprite, run it again with the same settings, which breaks it alike as long as its outline stays the same.
- **In code**, `assetcraft show crate/damaged --json --published` has `sheet`, and `damage` with the rest. Frame n is for damage from `stages[n]` on, where 0 is whole and 1 is destroyed, so the `ms` in `sheet` only matter for watching it. Each of the `spots` breaks at `at`, and is at `x`,`y` in the frame, for the code to put something there, such as smoke, sparks or a leak. What that is, the project decides. `radius` is how big the holes are.
- **Where the code puts something on it**, such as a wheel, a light or a flag, `assetcraft overlay crate/lamp --on damaged --point 40,12` says for every stage, and `--attach` puts art there: see `assetcraft-pixel-animation`.
- A character with animations gets damage as an overlay instead: see `assetcraft-pixel-animation`.

## A character that will be animated

- Ask for the whole body, standing, arms a little away from the body and legs apart, with nothing cut off, on a plain flat green background, facing the way it'll face where it's used. A separately drawn side view comes out with other proportions, often shorter and wider, so never draw one to go with a front view.
- If it has to face both left and right, draw it facing one way, and the code flips it for the other. Leave out lettering, which would read backward.
- Don't draw it again with other clothes, gear, dirt or damage. `assetcraft overlay` puts such art on all of its animations: see `assetcraft-pixel-animation`.
- Make the big picture, let the user pick on the board, and only then `pixelate --size`. If the project already has the character, use its own sprite and don't draw it again.

## Licenses

FLUX.2 klein 4B and the limbic pixel-art LoRA are Apache 2.0. BiRefNet is MIT. Before adding a model, check that its license allows commercial use, and ask before large downloads.
