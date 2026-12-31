---
name: assetcraft-sound-music
description: Make music for a game, a video or any other project for free on the user's own GPU through ComfyUI (ACE-Step 1.5) - themes, background tracks, battle, shop, title and menu music, jingles, with or without lyrics - and make it loop without a gap - as MP3 files to play in VS Code. Use for any music the user wants. For noises use assetcraft-sound-effects, and for speech assetcraft-sound-voices.
---

# Music

```bash
assetcraft music "cozy fantasy shop, acoustic guitar and flute, calm" --name shop/theme -d 60 --bpm 90 --key "D major"
assetcraft music "..." --name shop/theme --lyrics lyrics.txt     # sung. Without it, instrumental
assetcraft loop .assetcraft/drafts/shop/theme-s1.mp3           # theme-s1-loop.mp3, which the code repeats, and -loop-join.mp3 to hear the join
assetcraft loop .assetcraft/drafts/shop/theme-s1.mp3 --pick 2  # the next best place to join it
assetcraft cut .assetcraft/drafts/shop/theme-s1.mp3 --to 8000 --fade 0,1500   # only its first 8 s, fading out, theme-s1-cut.mp3. For what plays once
assetcraft level .assetcraft/drafts/shop/*.mp3                 # how loud each one is
assetcraft balance shop/theme=0.4                              # how loud it is beside the project's other sounds. Without any, it lists them all
assetcraft status                                   # is ComfyUI up?
```

- About 5 s for 20 s of music once loaded, in stereo at 48 kHz. Make one, then change it as the user says, unless they ask for several (`-n 3`).
- Say where it plays, the style, the instruments and the mood. `--bpm` (default 110) and `--key` (default C major) steer it.
- It doesn't always keep to `--bpm`, and often ends before `-d`, with silence after it.
- **Music that plays in the world**, from a radio, a jukebox or the room next door, is made as it would sound in the room, and then put through filters: `--filter 'highpass hz=300' --filter 'lowpass hz=3400'` for a radio, `--filter 'lowpass hz=600'` through a wall. `assetcraft filter <file> --filter ...` does it to music there is, as another version of it. `--filter 'layer <object>/<asset> place=under mix=0.2'` puts a sound that's published under it, such as a record's crackle. `assetcraft filter --list` has them all.

## Showing the user: always on the canvas

**Whatever you show the user goes on the canvas, on a board of its own, with the link to that board**, whether it's published, a draft or only an idea being tried: every option of a picture, an animation, an effect or a sound, and the states and scenes they're in. The canvas has boards as a browser has tabs, and the user's own are never changed.

- **Never ask the user to look at, listen to, compare, pick, review or approve anything without the link to the board that has it.** Saying what you made, or giving paths to its files, is never instead of that link: a file shows one version alone, and the board shows them all together, where the user can change them. That goes for every message that waits on the user, after the first round and after the tenth.
- **Before you ask, run `assetcraft link` with all that you're asking about, on the board you're working on with the user**, such as `assetcraft link troll/idle troll/roar --board "Troll idle options"`, and give the link it prints. Every option goes on the same board, in one link: never a link for each. Each round goes on the same board, by the same name. An asset that's on it already has its new versions there by itself, and running `link` with it again changes nothing. Start another board for something else.
- **Give the link first, as a markdown link that says what's on the board**, such as `[the troll's idle options on the canvas](http://127.0.0.1:4747/#board:troll-idle-options)`, then what to look at there and what you're asking, and the files only after that, if at all. Never put a link together yourself, since the address isn't always the same.
- **The canvas only shows things: the user picks by telling you**, such as which versions to keep, which to throw away and what to try again. Publish and throw away only what they said, as `assetcraft-publish` says.
- **Call each version by its label**, as the board and `assetcraft show` have it, such as B or "big ears", and never by its seed, its file or where it is on the board. A new one is called a letter. Once you've looked at it, call it what makes it different, in a few words: `assetcraft label troll/idle@B "big ears"`. The user can rename one on the board too, so read the labels again with `assetcraft show` before you go on. `publish`, `clean`, `link` and `look` take one as `"<object>/<asset>@<label>"`, and the others take its file, which `assetcraft show` has beside its label.
- Each command that makes a version, and `assetcraft look`, end with the link to the board that has it, or with the `assetcraft link` that puts it on one. Run that, and give the link.
- **When the canvas isn't running, `link` starts it**, opened at that board in the user's browser. When it's running, the board opens beside the user's others, with a dot on its tab. Never run `assetcraft canvas` yourself, and never stop it: it stops by itself an hour after nobody has it open. When `link` says it wasn't started, give the user the command it says opens it.

## Making it loop

Whatever the code repeats goes through `assetcraft loop`, once they like the piece.

1. **Make it long enough**: twice as long as the loop has to be, so 60 to 120 s, and say `steady, no intro, no outro, no fade out`.
2. **Run `loop`.** It finds two moments that sound alike, keeps what's between them, and fades the end into the start. For music at a steady tempo that's most often a whole number of bars, which it prints.
3. **Give the user the link to the board with the loop, and `-loop-join.mp3` after it**: the last 5 seconds and then the first 5, so the join is in the middle. You can't hear it. If they can, try `--pick 2` and `3`, then another seed of the piece.
4. Publish the `-loop` one, and not the join.

- **The numbers say whether it's worth a listen.** With its two sides less than a third as far apart as any two places, it's likely good. Near the same, there's nothing that comes back, which is fine for rain or crickets, and not for a tune.
- `--min` is the shortest it may be. A short loop is soon tiring: 30 s at least for what's heard for minutes.
- In a browser, an MP3 and an Opus file play on without a gap through Web Audio, which Phaser uses. An `<audio>` tag can leave one.
- A jingle for a win or a loss plays once, so it isn't looped.

## What each part of a game wants

Start from the `music` that `assetcraft show` says, and keep some of its instruments in every track, so that they sound like one thing. Then change these:

| Where | Tempo | What suits it | Length |
| --- | --- | --- | --- |
| Title | 60 to 90 | the game's main tune, slow and open, few instruments | loop, 45 s or more |
| Menu, map, shop | 80 to 110 | light and friendly, no big moments, quiet under other sounds | loop, 30 s or more |
| Playing | 100 to 140 | steady, with room for effects and voices, no lead that tires | loop, 60 s or more |
| Danger, boss | 130 to 170 | the same instruments, harder drums, low notes, a minor key | loop, 45 s or more |
| Win | 120 to 150 | bright, rising, ends on a long note | once, 3 to 8 s |
| Loss | 60 to 80 | soft, falling, kind rather than cruel | once, 3 to 6 s |

The model can't play a tune again that it made before, so tracks share a sound, and not a melody. Say so if they ask for one theme in several versions.

**Run `assetcraft show <object>` first**, such as `assetcraft show toad`. It says what there is of it already, and everything it has to fit: what the whole project, its level or other collections, and the object itself say about how things look, move and sound. When it has many assets, only some are printed, and `assetcraft list toad --find "<words>"` finds any other. Its `music` has the instruments, the style and the tempo that its tracks share. Keep the instruments from one track to the next, and change the tempo, the key and the mood. A track for a whole place or the whole project is its own object's, as in `--name swamp/title-music`. What the user says wins. With nothing written down, go on without: `assetcraft-organize` writes it.

## How loud it is

All music comes out equally loud, at -23 LUFS, and so does every sound effect and spoken line. So at the same volume, music is as loud as what it plays under: **the sound balance says how loud it is beside the rest**, from 0 to 1. When the project starts using it, start at 0.3 to 0.5 under effects and voices with `assetcraft balance`, say it's a guess, and let the user change it by ear, with *Balance* in the editor on their canvas. The code plays it at the `volume` that the manifest has for it, and without a manifest, write that in the code. A project whose code sets its own volumes already goes on that way, unless the user wants them in the balance. A loop is as loud as the piece it's from.

- **To let the user hear it under a fight, or a place's other sounds**, put it in a scene, with `assetcraft-scenes`. It can be quieter there than elsewhere, with a `volume` of its own in the scene.
- **"Too loud" or "too quiet"** is most often about its place in the balance, so change it there. When it's only so in one state or scene, change its `volume` in that one, which comes on top. Make the file itself different only when they ask for that, with `--level -30` when making it, or `assetcraft level <file> --to -30` for a copy of one. 6 less is clearly quieter.
- **You can't hear them, but `assetcraft level <files>` measures any sound**, also one from elsewhere. Without `--to` it changes nothing.
- **A new version of an old sound:** those made before this, or somewhere else, each have a loudness of their own. Measure the old and the new one, and change its volume in the balance by the difference: half for each 6 dB that the new one is louder.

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

ACE-Step 1.5 is MIT (code) and Apache 2.0 (Comfy-Org's weights). YuE2 isn't for commercial use. Before adding a model, check that its license allows commercial use, and ask before large downloads. A custom node pack is code that runs on the user's PC, so read what it does first.
