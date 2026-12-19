---
name: assetcraft-sound-effects
description: Make sound effects for a game for free on the user's own GPU through ComfyUI (Stable Audio 3 Small SFX) - hits, explosions, coins, doors, footsteps, machines, magic, button clicks, ambience - as MP3 files to play in VS Code. Use for any sound effect the user wants. For spoken lines use assetcraft-sound-voices, and for music assetcraft-sound-music.
---

# Sound effects

```bash
assetcraft sfx "wooden chest creaks open, then a bright sparkle" --name chest/open -d 3 -n 3     # seeds 1 to 3
assetcraft sfx "wooden chest creaks open slowly, then one soft chime" --name chest/open -d 3 --seed 2   # changed as they asked
assetcraft loop .assets/swamp/rain-s1.mp3           # for rain, crickets or a motor, which the game repeats
assetcraft level .assets/chest/*.mp3                # how loud each one is
assetcraft level .assets/chest/open-s2.mp3 --to -30 # a quieter copy, open-s2-level.mp3
assetcraft encode some.wav                          # to MP3
assetcraft status                                   # is ComfyUI up?
```

- About 1 second each once the model is loaded, up to 120 s long. Since they're so quick, make 2 or 3 to choose from.
- Say what makes the sound, what it does in order, and how it ends: "a heavy iron ball smashes into the ground, deep thud with a little rubble".
- Set `-d` near its real length. An effect in a game is mostly 1 to 2 s, and ComfyUI makes nothing under 1 s. For a shorter one, describe a short sound, and the rest is mostly silence or its tail, which the game can cut.
- **Ambience that goes on** is made 20 to 60 s long, and then `assetcraft loop` joins its end to its start: rain, wind, crickets, a motor. It also writes `-loop-join.mp3`, the join with 5 s on each side, for the user to hear. Say `continuous, steady` in the words, since one loud frog each time round is soon noticed.
- For a sound that goes with an animation, `assetcraft animate sheet` prints each frame's duration, so add those before the hit to find when it should play.

**Read its collection first.** `.assetcraft/collections/`, at the root of the game's repository, may have a short file for the group of assets this belongs to: the one whose `Covers:` fits. Its `Sound:` says what this group's sounds are made of, and its `Never:` what to leave out. What the user says wins. If there's none, go on without: `assetcraft-recommend` writes them.

## How loud it is

Every sound effect, spoken line and piece of music comes out equally loud, at -23 LUFS, so the same volume in a game means the same for all of them. That isn't a balance yet: a footstep is as loud as an explosion until **the game sets the volume of each one, where it plays it**. Players' own sliders come on top of that.

- **When you put one in the code, give it a volume**, such as 0.3 for a footstep and 1 for an explosion. Say it's a guess, for the user to change by ear. How loud things are in the game is theirs to decide.
- **"Too loud" or "too quiet"** is most often about its volume in the game, so change it there. Make the file itself different only when they ask for that, with `--level -30` when making it, or `assetcraft level <file> --to -30` for a copy of one. 6 less is clearly quieter.
- **You can't hear them, but `assetcraft level <files>` measures any sound**, also one from elsewhere. Without `--to` it changes nothing.
- **A new version of an old sound:** those made before this, or somewhere else, each have a loudness of their own. Measure the old and the new one, and change the volume in the code by the difference: half for each 6 dB that the new one is louder.
- **"Its peak would clip"** means that a very short, sharp sound, such as a click, can't be as loud as the rest, and stays a little quieter. Nothing is wrong with it. Tell the user, and give it more volume in the game.

## Files to review

- **Everything for one thing goes in one folder.** All the pixel and sound skills take `--name <thing>/<what>` and write to `.assets/<thing>/` in the repository, which git ignores. So a robot's picture, animations, sheets, effects, sounds and voice are all in `.assets/robot/`. Before making anything, look at what's in `.assets/`, and use the name that's there. A place, such as a shop, is a thing too: its background, music and ambience go together.
- Each one is an **MP3**, which VS Code plays in a tab, and is what the games ship. Always give the user a markdown link to every file, relative to the workspace, with what's different about each. You can't hear them, so the user judges, and never say how one sounds.
- `prompts.jsonl` beside them has what made each. The same words, seed and length make it again.
- Change it as they say and make it again with the same `--name`: a new file never replaces an old one. When they've picked, accept that one, as below.

## When they like it, or it's finished

`assetcraft-accept` has the rest: `assetcraft accept` puts the picked version in the game and keeps what it's made from, so it can be changed later, and `assetcraft clean` clears away what's left. Use that skill when the user likes a version, wants one dropped, or says the thing is done. Never copy a file into the game yourself, or delete versions by hand.

## ComfyUI

It runs on the user's own GPU, in their ComfyUI, on this computer unless `assetcraft connect` says where else. If `status` can't reach it, ask the user to start it, or where it is. `docs/comfyui.md` in the assetcraft repository has its setup and models. If another program, such as LM Studio, has a model on the GPU, ask before making anything; `assetcraft unload` frees it.

## License

Stable Audio 3 is under Stability's Community License: commercial use is allowed under USD 1M annual revenue, and Stability may require registering for it (unchecked as of 2026-12-17). Say so before a sound effect ships. Before adding a model, check that its license allows commercial use, and ask before large downloads. A custom node pack is code that runs on the user's PC, so read what it does first.
