---
name: assetcraft-sound-effects
description: Make sound effects for a game, an app, a video or any other project for free on the user's own GPU through ComfyUI (Stable Audio 3 Small SFX) - hits, explosions, coins, doors, footsteps, machines, magic, button clicks, ambience - as MP3 files to play in VS Code. Use for any sound effect the user wants. For spoken lines use assetcraft-sound-voices, and for music assetcraft-sound-music.
---

# Sound effects

```bash
assetcraft sfx "wooden chest creaks open, then a bright sparkle" --name chest/open -d 3 -n 3     # seeds 1 to 3
assetcraft sfx "wooden chest creaks open slowly, then one soft chime" --name chest/open -d 3 --seed 2   # changed as they asked
assetcraft loop .assetcraft/drafts/swamp/rain-s1.mp3           # for rain, crickets or a motor, which the code repeats
assetcraft level .assetcraft/drafts/chest/*.mp3                # how loud each one is
assetcraft level .assetcraft/drafts/chest/open-s2.mp3 --to -30 # a quieter copy, open-s2-level.mp3
assetcraft look chest/open                                     # for you: the wave of each version, and when it's first heard and loudest
assetcraft encode some.wav                          # to MP3
assetcraft status                                   # is ComfyUI up?
```

- About 1 second each once the model is loaded, up to 120 s long. Since they're so quick, make 2 or 3 to choose from.
- Say what makes the sound, what it does in order, and how it ends: "a heavy iron ball smashes into the ground, deep thud with a little rubble".
- Set `-d` near its real length. An effect is mostly 1 to 2 s, and ComfyUI makes nothing under 1 s. For a shorter one, describe a short sound, and the rest is mostly silence or its tail, which the code can cut.
- **Ambience that goes on** is made 20 to 60 s long, and then `assetcraft loop` joins its end to its start: rain, wind, crickets, a motor. It also writes `-loop-join.mp3`, the join with 5 s on each side, for the user to hear. Say `continuous, steady` in the words, since one loud frog each time round is soon noticed.
- **For a sound that goes with an animation**, make the two a state of the object, with `assetcraft-organize`, and give the moment of the hit a cue. Most sounds begin with some silence and are loudest later, so one that starts on the hit is heard too late: `assetcraft look <object>/<state>` says when each is loudest beside the cues, and prints the `assetcraft scene tune` command that makes up for it. A sound that swells, such as wind before a blow, may be meant to be off: use your judgment, and let the user hear it.

**Run `assetcraft show <object>` first**, such as `assetcraft show toad`. It says what there is of it already, and everything it has to fit: what the whole project, its level or other collections, and the object itself say about how things look, move and sound. Its `sound` says what its sounds are made of, and its `never` what to leave out. What the user says wins. With nothing written down, go on without: `assetcraft-organize` writes it.

## How loud it is

Every sound effect, spoken line and piece of music comes out equally loud, at -23 LUFS, so the same volume in the code means the same for all of them. That isn't a balance yet: a footstep is as loud as an explosion until **the code sets the volume of each one, where it plays it**. Players' own sliders come on top of that.

- **When you put one in the code, give it a volume**, such as 0.3 for a footstep and 1 for an explosion. Say it's a guess, for the user to change by ear. How loud things are in the project is theirs to decide.
- **To let the user hear one in time with what happens**, put it together with its animation as a state of the object, with `assetcraft-organize`, or in a scene, with `assetcraft-scenes`. Both have volumes of their own, to try some out, and the project's stay as they are.
- **"Too loud" or "too quiet"** is most often about its volume in the project, so change it there. Make the file itself different only when they ask for that, with `--level -30` when making it, or `assetcraft level <file> --to -30` for a copy of one. 6 less is clearly quieter.
- **You can't hear them, but `assetcraft level <files>` measures any sound**, also one from elsewhere: how loud it is, from when to when it's heard, and when it's loudest. Without `--to` it changes nothing.
- **A new version of an old sound:** those made before this, or somewhere else, each have a loudness of their own. Measure the old and the new one, and change the volume in the code by the difference: half for each 6 dB that the new one is louder.
- **"Its peak would clip"** means that a very short, sharp sound, such as a click, can't be as loud as the rest, and stays a little quieter. Nothing is wrong with it. Tell the user, and give it more volume in the project.

## Files to review

- **Everything for one object goes in one folder.** All the pixel and sound skills take `--name <object>/<asset>` and write to `.assetcraft/drafts/<object>/` in the repository. So a robot's picture, animations, sheets, effects, sounds and voice are all in `.assetcraft/drafts/robot/`. They're drafts, which git ignores. Before making anything, run `assetcraft list`, and use the names that are there, also those that aren't published. Give each asset a name of its own: a sound that goes with `jump` is `jump-sound`. A place, such as a shop, is an object too: its background, music and ambience go together.
- Each one is an **MP3**, which VS Code plays in a tab, and is what most projects ship. Always give the user a markdown link to every file, relative to the workspace, with what's different about each, and the link to them on the canvas, to hear one after the other beside what's published: `assetcraft link <object>/<asset>` prints it, or says how the user opens the canvas. Never open or close that yourself. You can't hear them, so the user judges, and never say how one sounds.
- `prompts.jsonl` beside them has what made each. The same words, seed and length make it again.
- Change it as they say and make it again with the same `--name`: a new file never replaces an old one. When they've picked, publish that one, as below.

## When they like it, or it's finished

`assetcraft-publish` has the rest: `assetcraft publish` keeps the picked version, copies it to where the project loads it, deletes the others, and keeps what it's made from, so it can be changed whenever they like. Use that skill when the user likes a version, says it's good enough for now, or wants one dropped. Never copy a file into the project yourself, or delete versions by hand.

## ComfyUI

It runs on the user's own GPU, in their ComfyUI, on this computer unless `assetcraft connect` says where else. If `status` can't reach it, ask the user to start it, or where it is. `docs/comfyui.md` in the assetcraft repository has its setup and models. If another program, such as LM Studio, has a model on the GPU, ask before making anything; `assetcraft unload` frees it.

## License

Stable Audio 3 is under Stability's Community License: commercial use is allowed under USD 1M annual revenue, and Stability may require registering for it (unchecked as of 2026-12-17). Say so before a sound effect ships. Before adding a model, check that its license allows commercial use, and ask before large downloads. A custom node pack is code that runs on the user's PC, so read what it does first.
