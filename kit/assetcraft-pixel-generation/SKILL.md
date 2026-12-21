---
name: assetcraft-pixel-generation
description: Make still pixel art for free on the user's own GPU through ComfyUI (FLUX.2 klein with a pixel-art LoRA) - characters, sprites, items, icons, backgrounds, layered backgrounds that scroll without a seam (parallax), concept art and image edits - and turn any picture into true pixels at a standard size, on transparency. Use for any new picture or sprite, a character's starting pose before it's animated, a change to a picture, or cutting out a background. To make a character move, use assetcraft-pixel-animation. For explosions, sparks, smoke and magic, use assetcraft-pixel-effects, and for buttons and panels assetcraft-pixel-ui.
---

# Pixel-art pictures with ComfyUI

This is the first of three skills: **assetcraft-pixel-generation** draws the still picture, **assetcraft-pixel-animation** makes it move, and **assetcraft-pixel-effects** adds explosions, dust and the like. **assetcraft-pixel-ui** turns a drawing into buttons and panels. For what they sound like, there are **assetcraft-sound-effects**, **assetcraft-sound-voices** and **assetcraft-sound-music**.

**Run `assetcraft show <object>` first**, such as `assetcraft show toad`. It says what there is of it already, and everything it has to fit: what the whole project, its level or other collections, and the object itself say about how things look, move and sound. Put its `theme` and `look` in the prompt, give `pixelate` the `--palette` it names, and keep to its `never`. What the user says wins. With nothing written down, go on without: `assetcraft-organize` writes it.

It all runs on the user's own GPU, in their ComfyUI, on this computer unless `assetcraft connect` says where else. If `status` can't reach it, ask the user to start it, or where it is. `docs/comfyui.md` in the assetcraft repository has its setup and models. If another program, such as LM Studio, has a model on the GPU, ask before making anything (this needs about 12 GB); `unload` frees it.

```bash
assetcraft status                                   # up? GPU memory, models present
assetcraft image "PROMPT" --name chest/closed -n 4         # seeds 1-4, 1024x1024, plus a contact sheet
assetcraft image "PROMPT" --name shop/room -W 1920 -H 1088 --lora 0.8
assetcraft image "Change X to Y. Keep the rest the same" --name chest/blue --ref .assetcraft/drafts/chest/closed-s3.png
assetcraft image "Make the potion purple. Keep the rest the same" --name potion/purple --ref in.png --keep-box 150,170,220,260
assetcraft pixelate .assetcraft/drafts/troll/idea-s3.png -o .assetcraft/drafts/troll/troll.png --size 128 --tall 96 --transparent model   # a sprite 96 tall, in a 128x128 frame
assetcraft pixelate .assetcraft/drafts/chest/key-s1.png -o .assetcraft/drafts/chest/key.png --size 64 --transparent model --palette .assetcraft/drafts/chest/chest.png   # in the chest's colors
assetcraft pixelate .assetcraft/drafts/shop/room-s2.png -o .assetcraft/drafts/shop/room.png -w 640  # a whole scene
assetcraft backdrop repeat .assetcraft/drafts/swamp/hills-s2.png       # a layer whose right edge runs on into its left
assetcraft backdrop scroll .assetcraft/drafts/swamp/sky.png:0.1 .assetcraft/drafts/swamp/hills.png:0.4 --name swamp/parallax   # watch the layers go by
assetcraft cutout portrait.png -o portrait-cut.png  # only the background goes, at full size
assetcraft unload                                   # free the GPU now
```

## Standard sizes

**Everything finished is a standard pixel-art size.** That, and true pixels, is what keeps it looking like pixel art.

- Sprites: a square of 16, 24, 32, 48, 64, 96, 128, 192, 256, 384 or 512. `--size` puts the sprite in one, pixel for pixel, standing in the middle a sixteenth above the bottom, where every frame of its animations will stand.
- Scenes: 320x180, 427x240 or 640x360, which `-w` makes from a picture of about 16:9, such as 1920x1088.
- Buttons and panels are the exception. They stretch to any size: see `assetcraft-pixel-ui`. A sheet of damage has frames of the size its sprite is.
- One pixel size in a whole project: every sprite, background and effect is shown enlarged by the same whole number. Choose `--tall` from how tall the character is beside the others in the project, and then the frame that leaves room for its movements. Look at the sizes the project already uses first.
- Never scale or turn a finished sprite, and never leave pixels half clear. For another size, run `pixelate` again on the big picture.

## Where things go

- **Everything for one object goes in one folder.** All the pixel and sound skills take `--name <object>/<asset>` and write to `.assetcraft/drafts/<object>/` in the repository. So a robot's picture, animations, sheets, effects, sounds and voice are all in `.assetcraft/drafts/robot/`. They're drafts, which git ignores. Before making anything, run `assetcraft list`, and use the names that are there, also those that aren't published. Give each asset a name of its own: a sound that goes with `jump` is `jump-sound`. A place, such as a shop, is an object too: its background, music and ambience go together.
- Pictures are `<asset>-s<seed>.png`, and several at once also get `<asset>-choices.png`, with all of them side by side. `pixelate` and `cutout` write where `-o` says, so give them the same folder. `prompts.jsonl` there has what made each: the prompt, seed and size make the same output again.
- Look at pictures yourself first: `assetcraft look <object>/<asset>` has all its versions beside each other, enlarged. Then show them to the user as markdown links relative to the workspace, which VS Code opens in a tab. For several, link the choices first. **Give the link to it on the canvas too**, which is the last line that `look` prints: it has all the versions there beside the published one, at their true size. Never open or close the canvas yourself. When it isn't running, that line says how the user can, so suggest it when it would help them choose.
- When they've picked, publish that one, as below. For a sprite, that's the finished one from `pixelate`, and not the big picture.
- To see one at its true size with the project's other things, such as a character in front of its background, put it in a scene: `assetcraft-scenes`.

## When they like it, or it's finished

`assetcraft-publish` has the rest: `assetcraft publish` keeps the picked version, copies it to where the project loads it, deletes the others, and keeps what it's made from, so it can be changed whenever they like. Use that skill when the user likes a version, says it's good enough for now, or wants one dropped. Never copy a file into the project yourself, or delete versions by hand.

## Images

- FLUX.2 klein 4B distilled (fp8): 4 steps, no negative prompts. The pixel-art LoRA is on at 1.0 by default (`--lora 0` turns it off; 0.8-1.2 is useful). Start sprite prompts with `pixel art sprite,` and describe in plain sentences: subject, where it sits, which way it faces, materials, light. Say `no text`.
- For sprites, ask for a `plain flat green background` and then `pixelate --transparent model`, since FLUX can't make transparency. `model` is BiRefNet, which finds the subject whatever is behind it. If it cuts off something thin or held, try `auto`, which removes the corners' color, and raise `--tolerance` if some is left.
- Raw output only looks like pixel art. Run `pixelate` before judging it or using it. 640x360 scenes scale evenly to 1280 and 1920 screens.
- **Things that belong together:** give all of a character's frames to one `pixelate`, so they share a palette, and match later sprites to a finished one with `--palette <its file>`.
- Sizes are rounded to multiples of 16. About 2-4 s an image once loaded; the first after a while takes 15-25 s to load.
- **Tweaking a picture:** start from it with `--ref` rather than describing it again. Several `--ref`s are "image 1", "image 2" in the prompt; each is scaled to about 1 megapixel for the model. A reference edit redraws everything slightly, so to change one thing add `--keep-box x,y,w,h` (or `--keep-mask`, white where it may change): only pixels inside that changed by more than `--threshold` (default 40) are taken from the edit. Leave room around the change. Between rounds, go back to the original every few rounds, since small losses build up.
- It can't keep a character identical across poses: in a test, a dwarf kept his look but changed size and dropped what he held. So draw a character **once**, and let `assetcraft-pixel-animation` make every movement from that picture, turns included.

## A background in layers

For a game or a page that scrolls, or a title screen that drifts: 3 or 4 layers, each slower the farther away it is. A background that stands still is one picture.

1. **Draw each layer by itself, a fifth wider than it has to be**: `-W 2304 -H 1088`. The farthest is a whole picture. The others stand on a `plain flat magenta background`, since plants are green. Say where it is and how far it goes: "along the bottom third of the picture, from edge to edge". Two or three seeds of each.
2. **`assetcraft backdrop repeat`** on the large picture. It keeps the stretch whose ends are most alike, 1920 wide, and makes it run on into itself. The cut is in the middle of what it writes, so look there with Read, at full size. Reeds, grass, roots and clouds hide it. A tree or a hill that's cut in half shows, and then another seed is the way. Drawing over the cut with `--ref` left specks around it in a test.
3. **`assetcraft pixelate -w 640`**, with `--transparent auto` for all but the farthest. It reads the color of the top corners when something stands in the bottom ones. If magenta is left between thin things, add `--tolerance 100`.
4. **`assetcraft backdrop scroll`**, from far to near, each with its speed: 0.1 for the sky, 0.3 to 0.5 for hills, 1 for what moves with the ground, and more for what's nearer than that. `reeds.png:1:60` stands 60 pixels lower. Halfway through, all the cuts are in the middle of the view. Give the user that file, and change what they say.
5. **Publish each layer**, and not the scroll. In Phaser each one is a `TileSprite`, and `tilePositionX` is the camera's position times its speed, rounded to whole pixels.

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
- **Look at `-stages.png` yourself**, with all the stages enlarged, and show the user that one. If a hole hides what makes it recognizable, such as a face, try another `--seed`.
- **Publish the sheet**: `assetcraft publish .assetcraft/drafts/crate/damaged-s1-sheet.webp`. The sprite it's made from is kept with it. After changing the sprite, run it again with the same settings, which breaks it alike as long as its outline stays the same.
- **In code**, `assetcraft show crate/damaged --json --published` has `sheet`, and `damage` with the rest. Frame n is for damage from `stages[n]` on, where 0 is whole and 1 is destroyed, so the `ms` in `sheet` only matter for watching it. Each of the `spots` breaks at `at`, and is at `x`,`y` in the frame, for the code to put something there, such as smoke, sparks or a leak. What that is, the project decides. `radius` is how big the holes are.
- **Where the code puts something on it**, such as a wheel, a light or a flag, `assetcraft overlay crate/lamp --on damaged --point 40,12` says for every stage, and `--attach` puts art there: see `assetcraft-pixel-animation`.
- A character with animations gets damage as an overlay instead: see `assetcraft-pixel-animation`.

## A character that will be animated

- Ask for the whole body, standing, arms a little away from the body and legs apart, with nothing cut off, on a plain flat green background, facing the way it'll face where it's used. A separately drawn side view comes out with other proportions, often shorter and wider, so never draw one to go with a front view.
- If it has to face both left and right, draw it facing one way, and the code flips it for the other. Leave out lettering, which would read backward.
- Don't draw it again with other clothes, gear, dirt or damage. `assetcraft overlay` puts such art on all of its animations: see `assetcraft-pixel-animation`.
- Make the big picture, let the user pick, and only then `pixelate --size`. If the project already has the character, use its own sprite and don't draw it again.

## Licenses

FLUX.2 klein 4B and the limbic pixel-art LoRA are Apache 2.0. BiRefNet is MIT. Before adding a model, check that its license allows commercial use, and ask before large downloads.
