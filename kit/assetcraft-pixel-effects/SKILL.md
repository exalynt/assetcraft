---
name: assetcraft-pixel-effects
description: Add animated pixel-art effects to a game, an app or a site from pixelfx's 244 ready-made ones - explosions, sparks, hits, fire, smoke, magic, coins, chests, pickups, confetti, level-ups, weather, portals, shields, status effects and screen transitions. Finds them, previews them over the project's own art, recolors them, and exports them as .webp sheets for Phaser or runs them live. Use when a project needs an effect, or a hit, a reward or a win should feel better, before drawing one from scratch, or write a new one in code when none fits. For characters, objects and backgrounds, use assetcraft-pixel-generation, and to make a character move, or add an effect to its animation, assetcraft-pixel-animation.
---

# Pixel-art effects with pixelfx

[pixelfx](https://github.com/patch-gg/pixelfx) draws effects in code: no GPU, no credits, and the same frames every time. The user can watch all of them at <https://patch-gg.github.io/pixelfx/>.

```bash
assetcraft effect list coin                                  # by words; with none, all of them
assetcraft effect preview pickups/coin-spin ui/confetti --name coin/win
assetcraft effect preview explosions/small-explosion --name robot/blast --seconds 1.5 --bg screenshot.png --scale 2
assetcraft effect preview fire/torch --name shop/torch --opts '{"palette": ["#0d1f5c", "#1474e0", "#22c8f5", "#ffffff"], "seed": 4}'
assetcraft effect sheet pickups/coin-spin -o path/to/art/effects/coin-spin.webp --fps 12
assetcraft effect preview impacts/ground-slam --name robot/slam --seconds 0.7 --fade 0.8    # cut short, without stopping dead
assetcraft effect list --on                                                              # the 37 that draw on a character
assetcraft effect preview status/frozen --on .assetcraft/drafts/robot/robot.png --name robot/frozen # played on the project's own sprite
```

**Run `assetcraft show <object>` first**, such as `assetcraft show toad`. It says what there is of it already, and everything it has to fit: what the whole project, its level or other collections, and the object itself say about how things look, move and sound. When it has many assets, only some are printed, and `assetcraft list toad --find "<words>"` finds any other. Choose effects that suit its `theme` and `never`, and take their `palette` from its `colors`. What the user says wins. With nothing written down, go on without: `assetcraft-organize` writes it.

## Showing the user: always on the canvas

**Whatever you show the user goes on the canvas, on a board of its own, with the link to that board**, whether it's published, a draft or only an idea being tried: every option of a picture, an animation, an effect or a sound, and the states and scenes they're in. The canvas has boards as a browser has tabs, and the user's own are never changed.

- **Never ask the user to look at, listen to, compare, pick, review or approve anything without the link to the board that has it.** Saying what you made, or giving paths to its files, is never instead of that link: a file shows one version alone, and the board shows them all together, where the user can change them. That goes for every message that waits on the user, after the first round and after the tenth.
- **Before you ask, run `assetcraft link` with all that you're asking about, on the board you're working on with the user**, such as `assetcraft link troll/idle troll/roar --board "Troll idle options"`, and give the link it prints. Every option goes on the same board, in one link: never a link for each. Each round goes on the same board, by the same name. An asset that's on it already has its new versions there by itself, and running `link` with it again changes nothing. Start another board for something else.
- **Give the link first, as a markdown link that says what's on the board**, such as `[the troll's idle options on the canvas](http://127.0.0.1:4747/#board:troll-idle-options)`, then what to look at there and what you're asking, and the files only after that, if at all. Never put a link together yourself, since the address isn't always the same.
- **The canvas only shows things: the user picks by telling you**, such as which versions to keep, which to throw away and what to try again. Publish and throw away only what they said, as `assetcraft-publish` says.
- **Call each version by its label**, as the board and `assetcraft show` have it, such as B or "big ears", and never by its seed, its file or where it is on the board. A new one is called a letter. Once you've looked at it, call it what makes it different, in a few words: `assetcraft label troll/idle@B "big ears"`. The user can rename one on the board too, so read the labels again with `assetcraft show` before you go on. `publish`, `clean`, `link` and `look` take one as `"<object>/<asset>@<label>"`, and the others take its file, which `assetcraft show` has beside its label.
- Each command that makes a version, and `assetcraft look`, end with the link to the board that has it, or with the `assetcraft link` that puts it on one. Run that, and give the link.
- **When the canvas isn't running, `link` starts it**, opened at that board in the user's browser. When it's running, the board opens beside the user's others, with a dot on its tab. Never run `assetcraft canvas` yourself, and never stop it: it stops by itself an hour after nobody has it open. When `link` says it wasn't started, give the user the command it says opens it.

## Choosing one

1. Look first at what the project has: its `stage/effects.ts` or `game/effects.ts`, and `art/effects/`. Its own blast or spark may only need a color.
2. Preview two or three, over the project's art with `--bg` when there's a picture of it. Look at the `-frames.png` it prints yourself, or at `assetcraft look <object>/<asset>`, which has all the versions there are, then put them all on the board with `assetcraft link <object>/<asset> --board <name>` and give the user its link, where they play beside each other, and the moving `.webp` files only after it. The files go to `.assetcraft/drafts/<object>/`, for `--name <object>/<asset>`, with everything else made for that character, object or place: run `assetcraft list` first and use the name that's there.
3. Let the user pick on the board before it goes in the project. Then publish that one, as below, which makes its sheet.

To have one always come with the attack that causes it, and its sound, put them together as a state of the object, with `assetcraft-organize`. To see it with whoever it hits, put that in a scene: `assetcraft-scenes`.

What to watch for:

- **Standard sizes.** `sheet` puts the effect in the smallest standard square it fits (16, 24, 32, 48, 64, 96, 128, 192, 256, 384 or 512), or keeps 320x180 for a full screen. `--size` asks for a bigger one.
- **Pixel size.** Export at 1x and let the code scale it by the same amount as its other art. Never scale an effect by a fraction.
- **Length.** Many last 3 to 7 seconds. Cut them with `--start` and `--seconds`, so the player isn't kept waiting. A cut while there's still dust in the air stops dead, so add `--fade`: full speed up to `--seconds`, then the rest hurried through in that many more, getting thinner. It also gives a loop an end.
- **Fire, flashes, sparks and beams are light.** With `light: true` in its entry in the object's doc, an effect brightens what's behind it, on the canvas, in scenes and in what the project's code reads. Dark smoke in it then can't be seen, so not for a blast with much of that.
- **Bright scenes.** Glow is made for dark ones. On light wood or sky it looks washed out, and `--opts '{"light": 0}'` is often better.
- **Colors.** `palette` runs from dark to bright, but the fire and smoke of some effects keep their own colors, so look at the preview. An effect's other options are in `options` at the top of its code, whose file `assetcraft effect where <id>` prints.
- **Extras drawn in.** Some have a counter, text or a floor shadow that the project may already have, such as `ui/coin-collect`.
- **Children and motion.** Avoid full-screen flashes and strobing, and no blood or gore. Anyone who asks for less motion gets a still frame or nothing, the way the project already does it.

## On a character's animation

When the user asks for an effect on an animation made with `assetcraft-pixel-animation`, or picked one from `assetcraft-recommend`'s list, add it there with `assetcraft animate fx`, so it starts on the right frame and they see both in one file. Choose it yourself from `list` and a `preview` in the scratchpad (`-o`), and show only the animation.

## On a sprite's own pixels

With `--on`, an effect recolors, outlines, covers or breaks up the sprite it's given, instead of pixelfx's stand-in: frozen, poisoned, healed, hit, teleported, burnt away. `assetcraft effect list --on` has those that can, and words narrow it down. `--on` takes a finished sprite, or a frame of an animation, such as `goblin/turn@24`. `preview` and `sheet` both have it.

- **The sprite is in the frames**, so the code shows the sheet in its place, and hides the sprite while it plays. The origin that `sheet` prints is the middle of the sprite's feet.
- **It's one still pose.** For a character that keeps moving, use an effect without `--on`, or color it in the code.
- **They were drawn for a character of 24x38.** What follows the outline fits any size. What's drawn at a fixed place or size doesn't: on one of 84x79, `holy/halo` was at its waist, and `holy/divine-shield` and `lightning/charge-up` only reached its legs. Some have an option for it, such as the shield's `radius`. Look at the frames before showing them.

## When they like it, or it's finished

`assetcraft-publish` has the rest: `assetcraft publish` keeps the picked version, copies it to where the project loads it, deletes the others, and keeps what it's made from, so it can be changed whenever they like. Use that skill when the user likes a version, says it's good enough for now, or wants one dropped. Never copy a file into the project yourself, or delete versions by hand.

## A sheet, which is the usual way

A `.webp` sheet is loaded by the size of a frame, and `sheet` makes one and prints `w`, `h`, `frames`, how long it lasts and its origin, for `load.spritesheet`, `anims.create` and `setOrigin`. `assetcraft publish .assetcraft/drafts/<object>/<asset>.webp` makes the same sheet from a preview they picked, prints the same, and keeps its settings, so it can be made again. Use `sheet` by itself only for an effect with no preview.

Keep it small: a blast is usually 2 to 22 KB. `--fps 12` suits the art, and glow takes the most room (one blast was 205 KB with it and 67 KB without). Past about 150 KB, cut it down or run it live.

## Live, for what's too big or has to change as it plays

Weather and other full-screen loops make sheets of over 1 MB, but their code is about 18 KB zipped, most of it shared by every effect. `live/` here has what's needed:

1. From pixelfx's folder, which `assetcraft effect where` prints, copy `src/core` to `ui/src/games/kit/pixelfx/core`, with its `LICENSE` and `NOTICE.md` beside `core`, and `live/index.d.ts` into `core`.
2. Copy the effect to `kit/pixelfx/fx/<category>/`, or one of the project's own to `kit/pixelfx/fx/<object>/`, with its category's `_lib.js` if it imports it, and `live/effect.d.ts` beside it as `<name>.d.ts`.
3. Copy `live/LiveEffect.ts` to `kit/`. In the scene: `new LiveEffect(this, rain, x, y, { seed: 4 })`, then `update(delta)` each step until it returns false, then `destroy()`.

It compiles with the app's TypeScript and Vite, and was run against a stand-in scene, but hasn't been in a real project yet. Drawing the rain took about 4 ms a frame on the user's PC, so a school laptop may struggle: collect `delta` and update about 15 times a second, which also suits the art.

## Making a new one

When nothing fits, also not with other colors, write one. It's the project's own, like everything in `.assetcraft/drafts/`: a file of code, `.assetcraft/drafts/<object>/<effect>.js`.

```bash
assetcraft effect new slime/burst                              # .assetcraft/drafts/slime/burst.js, from a template. --loop for one that goes on
assetcraft effect preview slime/burst.js --name slime/burst    # look, fix the worst thing, and look again
assetcraft effect where impacts/hit-spark                      # the code of one of pixelfx's, to learn from or start with
assetcraft effect where                                        # pixelfx's folder: docs/AUTHORING.md in it says how to write one
```

- **`slime/burst.js` is its name wherever an effect goes:** `preview`, `sheet`, `--on`, `assetcraft animate fx` and a sequence. The `.js` is what makes it the project's own.
- **Where AUTHORING.md runs pixelfx's tools** or writes to `src/fx/`, use these commands instead. Never change anything in pixelfx's folder.
- **It's one file, and imports only from pixelfx**, as from `src/fx/<category>/`: `"../../core/index.js"`, or another effect's, such as `"../fire/_lib.js"`. In a copy of one of pixelfx's, change `"./_lib.js"` to that.
- **Each preview keeps the code it was made with**, so the one they pick is the one they get, even after more changes. So does an animation: after changing the code, put it on again, with `animate fx <name> --clear <effect>.js` and the same `--at` and `--pos`.
- **Publishing it keeps its code in git**, so it works on any computer, by the same name. To change it, `assetcraft effect new slime/burst` puts the published code back among the drafts. For another project, copy the `.js` to `.assetcraft/drafts/<object>/` there.
- If it's adapted from one of pixelfx's, leave the credit at the top of the file.

## pixelfx itself

`assetcraft install` gets it: a fixed copy, at commit 5294518 (2026-11-13), with one change: the fix from its pull request 17, without which sheets have dark glows. `assetcraft effect where` prints its folder. With `PIXELFX_DIR`, the user can have another copy used, which assetcraft never changes.

- Update it only when the user asks. Read what changed first, since it's code that will run here and in the user's projects.
- Don't install its own plugin for agents or follow its own skill: that one clones the latest code, and offers to publish the game on Patch.
- The effects run in a Node that can read only pixelfx and the effect, and write only to a temporary folder. It can still reach the network, so look at the code of an effect that came from someone else before running it.

The code and the effects are MIT licensed, so they can ship with a project. Copied code has to keep `LICENSE` and `NOTICE.md`.
