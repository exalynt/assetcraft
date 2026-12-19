---
name: assetcraft-pixel-effects
description: Add animated pixel-art effects to a game from pixelfx's 244 ready-made ones - explosions, sparks, hits, fire, smoke, magic, coins, chests, pickups, confetti, level-ups, weather, portals, shields, status effects and screen transitions. Finds them, previews them over the game's own art, recolors them, and exports them as .webp sheets for Phaser or runs them live. Use when a game needs an effect, or a hit, a reward or a win should feel better, before drawing one from scratch. For characters, objects and backgrounds, use assetcraft-pixel-generation, and to make a character move, or add an effect to its animation, assetcraft-pixel-animation.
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
assetcraft effect preview status/frozen --on .assets/robot/robot.png --name robot/frozen # played on the game's own sprite
```

**Read its collection first.** `.assetcraft/collections/`, at the root of the game's repository, may have a short file for the group of assets this belongs to: the one whose `Covers:` fits. Choose effects that suit its `Theme:` and `Never:`, and take their `palette` from its `Colors:`. What the user says wins. If there's none, go on without: `assetcraft-recommend` writes them.

## Choosing one

1. Look first at what the game has: its `stage/effects.ts` or `game/effects.ts`, and `art/effects/`. Its own blast or spark may only need a color.
2. Preview two or three, over the game's art with `--bg` when there's a picture of it. Read the `-frames.png` it prints yourself, then give the user links to the moving `.webp` files, which play in a VS Code tab. They go to `.assets/<thing>/`, for `--name <thing>/<what>`, with everything else made for that character, object or place: look in `.assets/` first and use the name that's there.
3. Let the user pick before it goes in the game. Then accept that one, as below, which makes its sheet.

What to watch for:

- **Standard sizes.** `sheet` puts the effect in the smallest standard square it fits (16, 24, 32, 48, 64, 96, 128, 192, 256, 384 or 512), or keeps 320x180 for a full screen. `--size` asks for a bigger one.
- **Pixel size.** Export at 1x and let the game scale it by the same amount as its other art. Never scale an effect by a fraction.
- **Length.** Many last 3 to 7 seconds. Cut them with `--start` and `--seconds`, so the player isn't kept waiting. A cut while there's still dust in the air stops dead, so add `--fade`: full speed up to `--seconds`, then the rest hurried through in that many more, getting thinner. It also gives a loop an end.
- **Bright scenes.** Glow is made for dark ones. On light wood or sky it looks washed out, and `--opts '{"light": 0}'` is often better.
- **Colors.** `palette` runs from dark to bright, but the fire and smoke of some effects keep their own colors, so look at the preview. An effect's other options are in `options` at the top of `~/pixelfx/src/fx/<id>.js`.
- **Extras drawn in.** Some have a counter, text or a floor shadow that the game may already have, such as `ui/coin-collect`.
- **Children and motion.** Avoid full-screen flashes and strobing, and no blood or gore. Anyone who asks for less motion gets a still frame or nothing, the way the game already does it.

## On a character's animation

When the user asks for an effect on an animation made with `assetcraft-pixel-animation`, or picked one from `assetcraft-recommend`'s list, add it there with `assetcraft animate fx`, so it starts on the right frame and they see both in one file. Choose it yourself from `list` and a `preview` in the scratchpad (`-o`), and show only the animation.

## On a sprite's own pixels

With `--on`, an effect recolors, outlines, covers or breaks up the sprite it's given, instead of pixelfx's stand-in: frozen, poisoned, healed, hit, teleported, burnt away. `assetcraft effect list --on` has those that can, and words narrow it down. `--on` takes a finished sprite, or a frame of an animation, such as `goblin/turn@24`. `preview` and `sheet` both have it.

- **The sprite is in the frames**, so the game shows the sheet in its place, and hides the sprite while it plays. The origin that `sheet` prints is the middle of the sprite's feet.
- **It's one still pose.** For a character that keeps moving, use an effect without `--on`, or color it in the game.
- **They were drawn for a character of 24x38.** What follows the outline fits any size. What's drawn at a fixed place or size doesn't: on one of 84x79, `holy/halo` was at its waist, and `holy/divine-shield` and `lightning/charge-up` only reached its legs. Some have an option for it, such as the shield's `radius`. Look at the frames before showing them.

## When they like it, or it's finished

`assetcraft-accept` has the rest: `assetcraft accept` puts the picked version in the game and keeps what it's made from, so it can be changed later, and `assetcraft clean` clears away what's left. Use that skill when the user likes a version, wants one dropped, or says the thing is done. Never copy a file into the game yourself, or delete versions by hand.

## A sheet, which is the usual way

The games load `.webp` sheets by the size of a frame, and `sheet` makes one and prints `w`, `h`, `frames`, how long it lasts and its origin, for `load.spritesheet`, `anims.create` and `setOrigin`. `assetcraft accept .assets/<thing>/<what>.webp --to <game's file>` makes the same sheet from a preview they picked, prints the same, and keeps its settings, so it can be made again. Use `sheet` by itself only for an effect with no preview.

Keep it small: the games' own blasts are 2 to 22 KB. `--fps 12` suits the art, and glow takes the most room (one blast was 205 KB with it and 67 KB without). Past about 150 KB, cut it down or run it live.

## Live, for what's too big or has to change as it plays

Weather and other full-screen loops make sheets of over 1 MB, but their code is about 18 KB zipped, most of it shared by every effect. `live/` here has what's needed:

1. Copy `~/pixelfx/src/core` to `ui/src/games/kit/pixelfx/core`, with `LICENSE` and `NOTICE.md` from `~/pixelfx` beside `core`, and `live/index.d.ts` into `core`.
2. Copy the effect to `kit/pixelfx/fx/<category>/`, with its category's `_lib.js` if it imports it, and `live/effect.d.ts` beside it as `<name>.d.ts`.
3. Copy `live/LiveEffect.ts` to `kit/`. In the scene: `new LiveEffect(this, rain, x, y, { seed: 4 })`, then `update(delta)` each step until it returns false, then `destroy()`.

It compiles with the app's TypeScript and Vite, and was run against a stand-in scene, but hasn't been in a real game yet. Drawing the rain took about 4 ms a frame on the user's PC, so a school laptop may struggle: collect `delta` and update about 15 times a second, which also suits the art.

## Making a new one

When nothing fits, follow `~/pixelfx/docs/AUTHORING.md`: `node tools/new.mjs <category>/<name>` in `~/pixelfx`, then preview, fix the worst thing and look again. Save the finished `.js` with the game's art too, since `~/pixelfx` isn't backed up.

## The copy in ~/pixelfx

It's a fixed one, at commit 5294518 (2026-11-13), with one change: the fix from its pull request 17, without which sheets have dark glows. `assetcraft` runs it in a Node that can only read that folder and write to a temporary one.

- `assetcraft install` gets it: that commit, with `patches/pixelfx-transparent-glow.patch`, which is pull request 17.
- Update it only when the user asks. Read what changed first, since it's code that will run here and in the games.
- Don't install its Claude plugin or follow its own skill: that one clones the latest code, and offers to publish the game on Patch.

The code and the effects are MIT licensed, so they can ship in the games. Copied code has to keep `LICENSE` and `NOTICE.md`.
