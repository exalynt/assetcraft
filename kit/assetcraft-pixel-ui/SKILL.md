---
name: assetcraft-pixel-ui
description: Make pixel-art menus and interface art for a game, an app or a site, free on the user's own GPU - buttons with normal, hover, pressed and disabled states, panels, dialog boxes, frames, bars and slots that stretch to any size without blurring, and a shine that runs over a title button or a logo. Use when the user wants a menu, a title screen, a HUD, a button, a panel, a dialog box, a health bar's frame or an inventory slot to look good, or wants button states or a nine-slice from art they have. For icons and pictures without states use assetcraft-pixel-generation, for confetti, level-ups and screen transitions assetcraft-pixel-effects, and for click sounds assetcraft-sound-effects.
---

# Menus and interface art

FLUX draws one button or panel. Everything after that is code: its states, how it stretches, the light that runs over it. So every state is the same button, which a model can't do, and only the drawing uses the GPU.

```bash
# Run it in the project's repository.
assetcraft image "pixel art game user interface, one wide empty wooden button with rounded corners and a thick dark outline, light edge on top, dark edge at the bottom, blank smooth face, front view, centered, plain flat green background, no text" --name menu/button-idea -W 1280 -H 640 -n 3
assetcraft pixelate .assetcraft/drafts/menu/button-idea-s3.png -o .assetcraft/drafts/menu/button-drawing.png --size 128 --tall 32 --transparent auto     # --tall is how tall the button is on the screen
assetcraft ui button .assetcraft/drafts/menu/button-drawing.png --name menu/button      # a sheet with four states, and button-preview.png
assetcraft ui button .assetcraft/drafts/menu/gear-drawing.png --name menu/gear --whole  # its own size and shape: a round or an icon button
assetcraft ui panel .assetcraft/drafts/menu/panel-drawing.png --name menu/panel         # a panel, a dialog box, a bar's frame, a slot
assetcraft ui shine .assetcraft/drafts/menu/button-drawing.png --name menu/start-shine --size 140x32      # light runs over it, then rests
assetcraft publish .assetcraft/drafts/menu/button.webp                                   # only once it's approved: see assetcraft-publish
```

**Run `assetcraft show <object>` first**, such as `assetcraft show toad`. It says what there is of it already, and everything it has to fit: what the whole project, its level or other collections, and the object itself say about how things look, move and sound. When it has many assets, only some are printed, and `assetcraft list toad --find "<words>"` finds any other. Put its `look` in the prompt word for word, the project's and the object's, the same in every prompt, since other words draw another style. Take from its `theme` only what can be seen, or the model draws that too. Give `pixelate` the `--palette` it names, and keep to its `never`. What the user says wins. With nothing written down, go on without: `assetcraft-organize` writes it.

## Showing the user: always on the canvas

**Whatever you show the user goes on the canvas, on a board of its own, with the link to that board**, whether it's published, a draft or only an idea being tried: every option of a picture, an animation, an effect or a sound, and the states and scenes they're in. The canvas has boards as a browser has tabs, and the user's own are never changed.

- **Never ask the user to look at, listen to, compare, pick, review or approve anything without the link to the board that has it.** Saying what you made, or giving paths to its files, is never instead of that link: a file shows one version alone, and the board shows them all together, where the user can change them. That goes for every message that waits on the user, after the first round and after the tenth.
- **Before you ask, run `assetcraft link` with all that you're asking about, on the board you're working on with the user**, such as `assetcraft link troll/idle troll/roar --board "Troll idle options"`, and give the link it prints. Every option goes on the same board, in one link: never a link for each. Each round goes on the same board, by the same name. An asset that's on it already has its new versions there by itself, and running `link` with it again changes nothing. Start another board for something else.
- **Give the link first, as a markdown link that says what's on the board**, such as `[the troll's idle options on the canvas](http://127.0.0.1:4747/#board:troll-idle-options)`, then what to look at there and what you're asking, and the files only after that, if at all. Never put a link together yourself, since the address isn't always the same.
- **The canvas only shows things: the user picks by telling you**, such as which versions to keep, which to throw away and what to try again. Publish and throw away only what they said, as `assetcraft-publish` says.
- **Call each version by its label**, as the board and `assetcraft show` have it, such as B or "big ears", and never by its seed, its file or where it is on the board. A new one is called a letter. Once you've looked at it, call it what makes it different, in a few words: `assetcraft label troll/idle@B "big ears"`. The user can rename one on the board too, so read the labels again with `assetcraft show` before you go on. `publish`, `clean`, `link` and `look` take one as `"<object>/<asset>@<label>"`, and the others take its file, which `assetcraft show` has beside its label.
- Each command that makes a version, and `assetcraft look`, end with the link to the board that has it, or with the `assetcraft link` that puts it on one. Run that, and give the link.
- **When the canvas isn't running, `link` starts it**, opened at that board in the user's browser. When it's running, the board opens beside the user's others, with a dot on its tab. Never run `assetcraft canvas` yourself, and never stop it: it stops by itself an hour after nobody has it open. When `link` says it wasn't started, give the user the command it says opens it.

## The steps

1. **Look at the project's own interface**: its sizes, its colors, how large one pixel is shown, and whether a button there is drawn by a game engine or by HTML. Everything in one menu has the same pixel size and the same outline.
2. **Draw one of each**, and let the user pick from 3, all on one board. One button does for every label, and one panel for every size. Ask for it empty, from the front, with an outline, on a plain flat green background. Say where the light comes from, the same for all of them.
3. **`pixelate`** with `--tall`, how tall it is on the screen: 20 to 32 for a button. `--size` only has to be a frame it fits in. `--transparent auto` keeps straight edges cleaner than `model`. Use the first one's `--palette` for the others.
4. **`assetcraft ui`**, then look at its `-preview.png` yourself, on dark and on light. Show the user that one, and not the sheet, which is too small to see anything in. Give the link to it on the canvas first: `assetcraft link menu/button --board "Menu buttons"` prints it.
5. **Publish** the `.webp` without `-preview`. For a shine it's `-sheet.webp`.

## How it stretches

Its corners never change. One column and one row between them repeat, so the sheet is tiny, and no pixel is ever scaled. It prints each frame's size, its corners, and `press`.

- **What's in the middle of an edge or of the face is lost**: cracks, nails, wood grain, a picture in the middle of the top. Keep decoration in the corners, or use `--whole`.
- **Corners it got wrong** show as a decoration that's cut off or smeared along the edge. Give them yourself: `--corners left,right,top,bottom`, in pixels of the drawing. Larger ones keep more, and make the smallest size larger.
- **The smallest size** is its corners together, which are the `w` and `h` it prints.
- **Show it at whole pixels.** In Phaser, with the sheet loaded in frames of `w` by `h`: `this.add.nineslice(x, y, "button", 0, width, height, left, right, top, bottom).setScale(3)`, with the size before the scale. On hover it's `setFrame(1)`. It needs WebGL, which is what Phaser uses unless it's told not to. In CSS, `border-image` with `image-rendering: pixelated` does it for a picture of one frame.

## The states

| Frame | State | What's different |
| --- | --- | --- |
| 0 | normal | |
| 1 | hover | lighter, with the same outline. Also for the one that's chosen with a keyboard or a gamepad |
| 2 | pressed | darker, and its top is `press` pixels lower. The code moves the label down by as much |
| 3 | disabled | gray and flat |

- **Never draw a state with FLUX**: it comes out as another button. For a button in another color, change the large picture with `assetcraft image "Make the button blue. Keep the rest the same" --ref`, and take that through the same steps.
- **To change one that's published**, `assetcraft remake menu/button` brings back its large drawing, and says how to go on: change a part of that with `--ref` and `--keep-box`, `pixelate --like menu/button`, and `assetcraft ui` again with the options that `assetcraft show menu/button` has.
- Don't let color alone say what's chosen. Add an arrow or an outline in the code.

## Words and titles

- **The code writes the words**, in its own font, so they can change and be translated, and are sharp.
- A title's lettering can be drawn, if it's short and the user wants it: put the exact word in quotes in the prompt, make several, and check every letter. If none is right, use a font, and draw only what's around it.
- A shine suits one thing on a screen: the title, or the main button. `--rest` is how long it waits, 1500 ms if not given.

## What else a menu has

- **Icons**: `assetcraft-pixel-generation`, at 16, 24 or 32. A backdrop: the same, in layers if it moves.
- **Coins, level-ups, confetti, screen transitions**: `assetcraft effect list ui`, and `transitions`.
- **Sounds**: hover, press, back and not allowed, from one source, such as wood. Short and quiet, since they're heard hundreds of times. `assetcraft-sound-effects`.
- **Music**: `assetcraft-sound-music` has what suits a title and a menu.
- **All of it together, as the player sees it**: put the backdrop, the buttons and the music in a scene, with `assetcraft-scenes`.

Where things go, what a pixel size is, and what to do about the GPU are in `assetcraft-pixel-generation`. Once the user likes one, or it's finished, use `assetcraft-publish`.
