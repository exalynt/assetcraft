---
name: assetcraft-pixel-animation
description: Animate a pixel-art character or object from one sprite with Wan 2.2 in ComfyUI, free on the user's own GPU - attacks, walks, flying, turns, waves, jumps, hits, deaths - then clean it to true pixels at a standard frame size, time it, touch it up in Aseprite, and export the game's sheet. Use whenever the user wants a sprite to move, wants a change to an animation, or wants an animated character that doesn't exist yet (assetcraft-pixel-generation draws its starting pose first). For explosions, dust and magic on their own, use assetcraft-pixel-effects.
---

# Animating pixel art with Wan

One sprite goes in, and one short animation comes out, in about 30 to 60 seconds.

```bash
# Run it in the game's repository.
assetcraft animate make .assets/troll/troll.png --name troll/club --kind attack --facing left \
  --character "A big green troll with a wooden club in its right hand, brown trousers and bare feet" \
  --does "It swings the club up high behind its head, holds it there, then smashes it down on the ground in front of it, then straightens up"
assetcraft animate again troll/club --does "..."            # a new clip, changing only what's given (--seed, --frames, --size and so on)
assetcraft animate retime troll/club --drop 14              # the same clip, timed another way, in 2 seconds. Also --keep, --speed, --drawings, --auto
assetcraft animate touchup troll/club                       # out to an Aseprite file, and back with --done
assetcraft animate fx troll/club impacts/blunt-hit --at 13 --pos 26,116      # only when the user asks. --clear takes it off
assetcraft animate sheet troll/club -o ui/src/games/<id>/art/troll-club.webp  # only once it's approved
assetcraft animate list
```

## What the user wants

- **One clip for each animation asked for, then change it as they say.** Never a batch of seeds to choose from: they want quick rounds, not a long wait. Asked for three movements, make them one after another and show each as it's done.
- **Two files for each, and nothing else**: the animation, `.assets/<character>/<move>.webp`, and its sprite sheet, `<move>-sheet.webp`, with every drawing in order at 1x. Only that movement is in them: no background, no scene, no comparison side by side, no movements joined together. The script writes both, and a new version replaces them. The character's picture, sounds and voice are in the same folder, so use the name that's already in `.assets/`, and put nothing there the user didn't ask for. What it works with is in `~/.local/share/assetcraft/takes/<repo>/`, for you to read and not to show.
- **Effects only when they ask.**
- **Snappy rather than smooth**, with few drawings and long holds. Wan's own timing is too smooth for pixel art.
- **Standard sizes and a true pixel look**, as below.

## The steps

1. **The starting pose.** If the game has the character, use its own sprite: `--crop x,y,w,h` takes one frame out of a sheet. If there's none, draw one with `assetcraft-pixel-generation`, and let the user pick it before animating. Every movement of a character comes from that one picture.
2. **Make one clip** with `make`. Tell the user what's being made, and that ComfyUI shows its progress in its Logs panel (Ctrl+`), if they want to watch.
3. **Look at `frames.png`**, at the path it prints: every frame with its number, and the kept ones in red. Check that the movement is complete, nothing is broken or missing, and the holds are on the right poses. Act on any warning it prints.
4. **Fix what's wrong with the smallest step that does it:**
   - Broken frames (a third arm, a second ball, a flash): `retime --drop`, or `--keep` with other frames.
   - A hold on the wrong pose, too slow or too fast: `retime --keep 0:2,3:3,8:9,12:9,...`, where each is a frame and its ticks of 31 ms, or `--speed`.
   - A few wrong pixels: `touchup`.
   - A wrong movement: `again` with a clearer `--does`. Change the seed only when the words are already right. After two tries that fail the same way, show the user the best and say what's wrong.
5. **Show it**: a link to the animation and one to its sheet, and a sentence on anything that still isn't right. You only see still frames, so the user judges the motion.
6. **Into the game** once they approve: `sheet` writes the same sheet there, and prints each frame's duration for `anims.create`. Never change a game's art before that.

## Asking for a movement

- `--kind attack` has a wind-up, a hit, and ends where it began. `action` also ends where it began, such as a wave, a jump or a cheer. `change` ends in another pose, such as a turn, a fall or sitting down. `loop` is a walk, a hover or standing.
- `--frames` is how long Wan's shot is: 25, or 29 or 33 for more than one thing to do. 17 cut the movement short, and 41 was too smooth. The script tells Wan to finish the whole movement within it.
- One movement to a clip is safest. "Lifts its arm, waves twice, lowers it" in 25 frames only lifted and lowered the arm. For more than that, try 33 frames and `--strong`.
- `--does` says the whole movement in order, in plain words, with where each thing goes: "up high behind its head, holds it there, then straight down onto the ground in front of it".
- `--character` names each part that must stay, and which hand holds what. Use the same words for all of its movements.
- A walk is "in place, like on a treadmill". The game moves it.
- Don't name fire, rockets or smoke, not even for something that flies, or Wan draws them. Add them with `fx` if they're asked for.
- To start from another animation's pose, give `make` a frame of it: `goblin/turn@24` starts a side-on walk from the end of a turn, so he keeps his proportions.
- For something thrown or dropped, add `--pieces`, or the cleanup takes it for a stray bit.
- Timing: an attack keeps about 12 drawings, with the wind-up and the hit held about 280 ms each and at most one drawing between them. A loop keeps 8. `--drawings` changes it.

## Standard sizes

- `--size` is the finished frame: 32, 48, 64, 96, 128 (the default), 192 or 256 square. Use one size for all of a character's movements, with room for the widest swing. If it says `CUT OFF`, make it again one size up.
- The sprite goes in pixel for pixel, and stands on the same line in every frame. Nothing is ever scaled or turned afterwards. Every pixel is solid or empty, in one of the sprite's own colors, 40 at most.
- Wan works on about 640x640. At 768x768 the character flashed dark and bright. At 256 a pixel is only 2 of the video's, which hasn't been tried, so expect more to clean up.
- One pixel size in a game: check the sizes of its other art first.

## Touching up in Aseprite

`touchup` writes the kept drawings to `touchup.aseprite`, one frame for each, and prints its Windows path and which of Wan's frames each one is. Fix it with the `aseprite` MCP, giving it that path, or ask the user to open it. Then `touchup --done` takes it back. It stops if the size or the number of frames changed, or if any pixel is half clear, and lists colors the sprite didn't have.

- `view_sprite`, `read_rows` and `render_onion_skin` are for looking, `draw_pixels_at`, `erase_region`, `replace_color` and `copy_region` for fixing. Aseprite counts frames from 1.
- Keep to the palette, with no soft brushes, no scaling and no turning. Don't start its preview server: it can be reached from the network.
- It's for a handful of pixels. If half a frame is wrong, drop the frame.
- The MCP is added to Claude Code one project at a time. If its tools aren't there, run Aseprite itself with a Lua script: `"/mnt/c/Program Files/Aseprite/Aseprite.exe" -b --script-param file=<Windows path> --script <Windows path>`.

## Effects, when asked

Choose one with `assetcraft-pixel-effects` (`assetcraft effect list dust`). `--at` is the number in `frames.png` of the frame it starts on, usually the hit. `--pos` is where its origin goes, in the sprite's own pixels. `--behind` puts it behind the character, `--seconds` cuts it short, and `--opts '{"light": 0}'` takes off the soft glow. If it goes past the sprite's frame, the preview gets a bigger standard square, and the character doesn't change.

It stays a layer of its own. Both sheets leave it out, and `sheet` prints when and where it plays, and `assetcraft effect sheet` makes the game's file for it.

## When Wan can't do it

- **PixelLab** (`animate_image_pixminimax` at 132x132, then 2 pixels off each side, up to 28 frames) got a reaching claw right when Wan struggled. It costs credits, so ask first.
- **`assetcraft parts`**, below, for a character that must not change by a single pixel, such as standing and breathing. Its walk is stiff.
- Tried and dropped, so don't suggest them: 3D models turned into pixel art (Blender, SpriteKiln), and separate drawings for the side view.

Wan 2.2, its speed LoRAs and the pixel-animate LoRA are Apache 2.0. The models and where they came from are in `docs/comfyui.md` in the assetcraft repository, and `docs/animation.md` says why it all works as it does. The ComfyUI Desktop window has to be open on Windows: if it can't be reached, ask the user to open it. Wan needs nearly all of the GPU, so if another program, such as LM Studio, has a model loaded, ask first. `assetcraft unload` frees it.

## assetcraft parts: moving the parts of one picture

`assetcraft parts` cuts one picture of a character into parts, puts them on joints, and plays ready-made movements: `walk`, `idle` and `wave`. Every frame is made of the picture's own pixels, so the character looks the same throughout. It needs no GPU, and takes a few seconds.

```bash
assetcraft parts rig dwarf.yaml       # how it's cut, with the joints drawn on. Look at it before making anything
assetcraft parts make dwarf.yaml      # for each movement: a one-row sheet, a moving preview and every frame on one page, then what it checked
```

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
- Set `stride` so that what `make` says the walk moves, times the frames a second, is the speed the game moves it at. Otherwise its feet slide.
- A new movement is a short function beside `walk`, and then every character can use it.
