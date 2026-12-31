---
name: assetcraft-sound-effects
description: Make sound effects for a game, an app, a video or any other project for free on the user's own GPU through ComfyUI (Stable Audio 3 Small SFX) - hits, explosions, coins, doors, footsteps, machines, magic, button clicks, ambience - as MP3 files to play in VS Code. Use for any sound effect the user wants. For spoken lines use assetcraft-sound-voices, and for music assetcraft-sound-music.
---

# Sound effects

```bash
assetcraft sfx "wooden chest creaks open, then a bright sparkle" --name chest/open -d 3 -n 3     # seeds 1 to 3
assetcraft sfx "wooden chest creaks open slowly, then one soft chime" --name chest/open -d 3 --seed 2   # changed as they asked
assetcraft sfx --like robot/step --name robot/step-2 -n 3      # variations of a finished one, for what's heard over and over
assetcraft loop .assetcraft/drafts/swamp/rain-s1.mp3           # for rain, crickets or a motor, which the code repeats
assetcraft level .assetcraft/drafts/chest/*.mp3                # how loud each one is
assetcraft level .assetcraft/drafts/chest/open-s2.mp3 --to -30 # a quieter copy, open-s2-level.mp3
assetcraft look chest/open                                     # for you: the wave of each version, and when it's first heard and loudest
assetcraft sfx "engine hum" --name ship/hum --filter 'lowpass hz=800'      # through a filter after it's made, as heard through a wall
assetcraft filter .assetcraft/drafts/ship/hum-s1.mp3 --filter 'reverb room=0.8' # another version of any sound there is, through filters
assetcraft cut .assetcraft/drafts/chest/open-s2.mp3 --from 120 --to 900 --fade 5,100   # only that part of it, in ms, open-s2-cut.mp3
assetcraft encode some.wav                          # to MP3
assetcraft balance chest/open=0.4                              # how loud it is beside the project's other sounds. Without any, it lists them all
assetcraft status                                   # is ComfyUI up?
```

- About 1 second each once the model is loaded, up to 120 s long. Since they're so quick, make 2 or 3 to choose from.
- Say what makes the sound, what it does in order, and how it ends: "a heavy iron ball smashes into the ground, deep thud with a little rubble".
- **End every prompt for an object with the same words**: what its sounds are made of, from its `sound`, and how close or dry they are, from the project's, copied word for word. "One metal footstep, clean servos, tight metal and bright electric snaps, dry and close". That's what makes a set sound like one thing, far more than the seed does. Leave out what it must not sound like, since naming that can bring it in. `assetcraft show <object>/<asset>` has the words of a sound they liked: use its ending again.
- **For a sound that's heard over and over**, such as footsteps, hits or shots, offer two or three variations, so that it isn't the same recording each time: `--like robot/step --name robot/step-2`. Each is an asset of its own, as long as the first, loudest at nearly the same moment, and in its words, so give none. The code plays a random one. **That's all `--like` is for: having it differ on purpose.** Never use it to make a new sound fit the others, since it only comes near that one sound. Those are made from words with the same ending, as above.
- Set `-d` near its real length. An effect is mostly 1 to 2 s, and ComfyUI makes nothing under 1 s. For a shorter one, describe a short sound, and the rest is mostly silence or its tail, which `assetcraft cut` takes off.
- **Ambience that goes on** is made 20 to 60 s long, and then `assetcraft loop` joins its end to its start: rain, wind, crickets, a motor. It also writes `-loop-join.mp3`, the join with 5 s on each side, for the user to hear. Say `continuous, steady` in the words, since one loud frog each time round is soon noticed.
- **A part of a sound is cut out of it**, with `assetcraft cut <file> --from MS --to MS`: one of several knocks, a hit without the silence before it, a tail that's too long. It makes another version of it in a second, without ComfyUI, and the whole one stays. `assetcraft level <file>` says from when to when a sound is heard, and `assetcraft look` shows its wave. `--fade IN,OUT` is in ms too: 5,5 without it, `0,5` for a hit that starts at once, and a longer second one, such as `5,200`, for a tail that dies away.
- **Filters change a sound after it's made**, for where it's heard rather than what makes it: over a radio, through a wall, under water, in a cave. `--filter` on `sfx`, once for each, in the order they go on, or `assetcraft filter <file>` for a sound there is, which makes another version of it in a second, without ComfyUI. `assetcraft filter --list` has them all, with what each is for. Give the same ones to every sound that's heard in the same place. A radio: `--filter 'highpass hz=300' --filter 'lowpass hz=3400'`. A cave: `--filter 'reverb room=0.85 mix=0.4'`.
- **A layer puts another sound on one**, and makes one file of the two: static under a call on a radio, a click before a door's creak, a whir after a lock. `--filter 'layer <object>/<asset> place=under mix=0.2'`, of a sound that's published, or `layer tone hz=1200 ms=80` for a beep made from numbers. `place` is `under`, `before`, `after`, `start`, `end`, `pauses` or `at=500`, and `assetcraft filter --list` has the rest. Beeps and whirs to layer on a voice are made here, and published, as any sound. When the project can play the two at once, or one goes with an animation, make it a state instead, with `assetcraft-organize`, so that each is a file of its own.
- **For a sound that goes with an animation**, make the two a state of the object, with `assetcraft-organize`, and give the moment of the hit a cue. Most sounds begin with some silence and are loudest later, so one that starts on the hit is heard too late: `assetcraft look <object>/<state>` says when each is loudest beside the cues, and prints the `assetcraft scene tune` command that makes up for it, and before it an `assetcraft cut` when the cue comes too soon for that. A sound that swells, such as wind before a blow, may be meant to be off: use your judgment, and let the user hear it.

**Run `assetcraft show <object>` first**, such as `assetcraft show toad`. It says what there is of it already, and everything it has to fit: what the whole project, its level or other collections, and the object itself say about how things look, move and sound. When it has many assets, only some are printed, and `assetcraft list toad --find "<words>"` finds any other. Its `sound` says what its sounds are made of, and its `never` what to leave out. What the user says wins. With nothing written down, go on without: `assetcraft-organize` writes it.

## Showing the user: always on the canvas

**Whatever you show the user goes on the canvas, on a board of its own, with the link to that board**, whether it's published, a draft or only an idea being tried: every option of a picture, an animation, an effect or a sound, and the states and scenes they're in. The canvas has boards as a browser has tabs, and the user's own are never changed.

- **Never ask the user to look at, listen to, compare, pick, review or approve anything without the link to the board that has it.** Saying what you made, or giving paths to its files, is never instead of that link: a file shows one version alone, and the board shows them all together, where the user can change them. That goes for every message that waits on the user, after the first round and after the tenth.
- **Before you ask, run `assetcraft link` with all that you're asking about, on the board you're working on with the user**, such as `assetcraft link troll/idle troll/roar --board "Troll idle options"`, and give the link it prints. Every option goes on the same board, in one link: never a link for each. Each round goes on the same board, by the same name. An asset that's on it already has its new versions there by itself, and running `link` with it again changes nothing. Start another board for something else.
- **Give the link first, as a markdown link that says what's on the board**, such as `[the troll's idle options on the canvas](http://127.0.0.1:4747/#board:troll-idle-options)`, then what to look at there and what you're asking, and the files only after that, if at all. Never put a link together yourself, since the address isn't always the same.
- **The canvas only shows things: the user picks by telling you**, such as which versions to keep, which to throw away and what to try again. Publish and throw away only what they said, as `assetcraft-publish` says.
- **Call each version by its label**, as the board and `assetcraft show` have it, such as B or "big ears", and never by its seed, its file or where it is on the board. A new one is called a letter. Once you've looked at it, call it what makes it different, in a few words: `assetcraft label troll/idle@B "big ears"`. The user can rename one on the board too, so read the labels again with `assetcraft show` before you go on. `publish`, `clean`, `link` and `look` take one as `"<object>/<asset>@<label>"`, and the others take its file, which `assetcraft show` has beside its label.
- Each command that makes a version, and `assetcraft look`, end with the link to the board that has it, or with the `assetcraft link` that puts it on one. Run that, and give the link.
- **When the canvas isn't running, `link` starts it**, opened at that board in the user's browser. When it's running, the board opens beside the user's others, with a dot on its tab. Never run `assetcraft canvas` yourself, and never stop it: it stops by itself an hour after nobody has it open. When `link` says it wasn't started, give the user the command it says opens it.

## How loud it is

Every sound effect, spoken line and piece of music comes out equally loud, at -23 LUFS, so the same volume means the same for all of them. That isn't a balance yet: a footstep is as loud as an explosion until **the sound balance says how loud each one is beside the others**, from 0 to 1. It's written in the sound's entry in its object's doc, goes for it wherever it plays, and is in the manifest for the code. Players' own sliders come on top of that, in the code.

- **When the project starts using one, give it its place in the balance**, with `assetcraft balance`, such as 0.3 for a footstep and 1 for an explosion. Look first at what the others have, and never change those without being asked. Say it's a guess, for the user to change by ear: *Balance*, in the editor of an object or a scene on their canvas, has a slider for each sound, and moves several together. How loud things are in the project is theirs to decide.
- **The code plays it at the `volume` that the manifest has for it**, and at 1 when it has none. A state's pieces have their final volume there, the balance included, so use that one alone. Without a manifest, write the volume in the code, where it plays it. A project whose code sets its own volumes already goes on that way, unless the user wants them in the balance: both at once would make everything quieter twice.
- **To let the user hear one in time with what happens**, put it together with its animation as a state of the object, with `assetcraft-organize`, or in a scene, with `assetcraft-scenes`. Both can have it quieter there than elsewhere, with a `volume` of their own.
- **"Too loud" or "too quiet"** is most often about its place in the balance, so change it there. When it's only so in one state or scene, change its `volume` in that one, which comes on top. Make the file itself different only when they ask for that, with `--level -30` when making it, or `assetcraft level <file> --to -30` for a copy of one. 6 less is clearly quieter.
- **You can't hear them, but `assetcraft level <files>` measures any sound**, also one from elsewhere: how loud it is, from when to when it's heard, and when it's loudest. Without `--to` it changes nothing.
- **A new version of an old sound:** those made before this, or somewhere else, each have a loudness of their own. Measure the old and the new one, and change its volume in the balance by the difference: half for each 6 dB that the new one is louder.
- **"Its peak would clip"** means that a very short, sharp sound, such as a click, can't be as loud as the rest, and stays a little quieter. Nothing is wrong with it. Tell the user, and make the others a little quieter in the balance if it's too soft beside them.

## Files to review

- **Everything for one object goes in one folder.** All the pixel and sound skills take `--name <object>/<asset>` and write to `.assetcraft/drafts/<object>/` in the repository. So a robot's picture, animations, sheets, effects, sounds and voice are all in `.assetcraft/drafts/robot/`. They're drafts, which git ignores. Before making anything, run `assetcraft list`, and use the names that are there, also those that aren't published. Give each asset a name of its own: a sound that goes with `jump` is `jump-sound`. A place, such as a shop, is an object too: its background, music and ambience go together.
- Each one is an **MP3**, which VS Code plays in a tab, and is what most projects ship. Always give the user the link to them on the canvas first, to hear one after the other beside what's published: `assetcraft link <object>/<asset> --board <name>` prints it. Then a markdown link to every file, relative to the workspace, with what's different about each. You can't hear them, so the user judges, and never say how one sounds.
- `prompts.jsonl` beside them has what made each. The same words, seed and length make it again.
- Change it as they say and make it again with the same `--name`: a new file never replaces an old one. When they've picked, publish that one, as below.

## When they like it, or it's finished

`assetcraft-publish` has the rest: `assetcraft publish` keeps the picked version, copies it to where the project loads it, deletes the others, and keeps what it's made from, so it can be changed whenever they like. Use that skill when the user likes a version, says it's good enough for now, or wants one dropped. Never copy a file into the project yourself, or delete versions by hand.

## ComfyUI

It runs on the user's own GPU, in their ComfyUI, on this computer unless `assetcraft connect` says where else. If `status` can't reach it, ask the user to start it, or where it is. `docs/comfyui.md` in the assetcraft repository has its setup and models. If another program, such as LM Studio, has a model on the GPU, ask before making anything; `assetcraft unload` frees it. ComfyUI does one job at a time, and each time it's given one for another model than the last, it loads that one, which takes seconds. So make all of one kind together, such as every line and then every picture, rather than a line and a picture for each character in turn, and give each command all that it's to make at once: what one command sends runs together, even while something else is using ComfyUI.

## License

Stable Audio 3 is under Stability's Community License: commercial use is allowed under USD 1M annual revenue, and Stability may require registering for it (unchecked as of 2026-12-17). Say so before a sound effect ships. Before adding a model, check that its license allows commercial use, and ask before large downloads. A custom node pack is code that runs on the user's PC, so read what it does first.
