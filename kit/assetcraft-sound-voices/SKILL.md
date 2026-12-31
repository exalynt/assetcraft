---
name: assetcraft-sound-voices
description: Make spoken lines for the characters or the narrator of a game, a video or any other project, for free on the user's own GPU through ComfyUI (Qwen3-TTS) - design a voice from a description, save it, say every line in that same voice, put it through filters for a robot, a droid, a radio, a ghost, a giant or a cave, and layer beeps, a whir or a hum on it - as MP3 files to play in VS Code. Use for any character voice, narrator, voice line or voice audition the user wants, also one that sounds like a machine or comes over a radio. For noises use assetcraft-sound-effects, and for music assetcraft-sound-music.
---

# Character voices

```bash
assetcraft voice "AUDITION TEXT, 12-20 s" --voice "warm, friendly female storyteller" --name narrator/audition -n 3
assetcraft voice-profile create "Narrator" --from .assetcraft/drafts/narrator/audition-s2.mp3
assetcraft change object:narrator '{voice: Narrator}'           # the narrator speaks in it from now on
assetcraft voice "Congratulations!" "Try again!" --name narrator/lines      # in the object's own voice. --profile takes another
assetcraft voice-profile create "Drone" --from <pick> --filter 'ring hz=55 mix=0.85' --filter 'comb ms=9 feedback=0.6'   # every line in it through a robot's filters
assetcraft voice-profile list                       # or: voice-profile delete NAME
assetcraft cut .assetcraft/drafts/narrator/hello-s1.mp3 --from 665 --to 1420 --fade 10,10   # only that part of a line, in ms, hello-s1-cut.mp3
assetcraft level .assetcraft/drafts/narrator/*.mp3             # how loud each one is
assetcraft balance narrator/lines-1=0.8                        # how loud it is beside the project's other sounds. Without any, it lists them all
assetcraft status                                   # is ComfyUI up?
```

A `--voice` description gives a different-sounding speaker on every request, so it's only for auditions and one-off lines. For any character with more than one line:

1. **See whether it has a voice already**: `assetcraft show <object>` says it under `voice`, and then every line is in that one, so go to step 4, or to step 3 when it adds that the doc names no `voice`. Never pick another from `voice-profile list` because its name fits, or design a new one, unless the user asks for another voice. If it has none, make 2 or 3 auditions, each 12-20 s of speech in the character's manner (6-30 s clones best), and let the user pick.
2. `voice-profile create "<Character>" --from <pick>`. It reads the words from `prompts.jsonl`, and copies the clip to `~/.local/share/assetcraft/voices/`, so the auditions can go afterwards.
3. Have the object speak in it, with the `assetcraft change` command that this prints. With no doc yet, use `--profile <Character>` for the first lines, and publishing one writes it.
4. Make every line without `--voice` or `--profile`, several in one run, since the model takes 10-30 s to load and unloads itself at the end. `--keep-loaded` keeps it for the next run. A saved voice and a `--voice` description are two models, and only one stays loaded, so make the auditions together, and then the lines. Files are `<asset>-<line>-s<seed>.mp3`.

To fix one line, make it again with another `--seed`, or change its punctuation.

**To keep only a part of one**, such as one word, or the line without a breath or silence around it, cut it: `assetcraft cut <file> --from MS --to MS` makes another version of the same line, as loud as the rest, and the whole one stays. `assetcraft level <file>` says from when to when it's heard, and `assetcraft look` shows its wave. Neither says where a word starts, so when that isn't plain from the pauses, make a few cuts and let the user pick by ear.

## Filters: a robot, a radio, a cave

The voice model can't sound like a machine, a radio or a giant: a description that asks for one comes out too human, or too strange. Design a plain voice in the manner the character needs, such as "deep, deadpan, monotone" for a robot, and put it through filters.

- **What the character is goes on its voice**, so that every line has it: `voice-profile create ... --filter`, once for each filter, in the order they go on. Every line made in it goes through them, wherever it's made, and the clip itself is kept and cloned without them.
- **Where it is goes on the line**: `--filter` on `voice` comes after its voice's own, such as a radio for the lines heard over one. `--filter none` leaves out its voice's own, this once.
- **To try some on a line first**, put it through each with `assetcraft filter`, which makes another version of it in a second, without ComfyUI, and let the user hear them side by side on a board. Then give the voice the one they picked.

```bash
assetcraft voice "Incoming." --name drone/incoming --filter 'highpass hz=300' --filter 'lowpass hz=3400'   # through its voice's, then a radio's
assetcraft filter .assetcraft/drafts/drone/incoming-s1.mp3 --filter 'reverb room=0.8'                     # another version of it, in a hall
assetcraft voice-profile change drone --filter 'ring hz=35 mix=0.55' --filter 'comb ms=6 feedback=0.45'   # from now on
assetcraft filter --list                                       # every filter, what it's for, and its settings
```

Where to start, which the user changes by ear:

| For | Filters, in order |
| --- | --- |
| A robot, a droid | `ring hz=55 mix=0.85`, `comb ms=9 feedback=0.6`. Lighter: `ring hz=35 mix=0.55`, `comb ms=6 feedback=0.45` |
| A synth robot | `vocoder hz=110` |
| A radio, an intercom | `highpass hz=300`, `lowpass hz=3400`, `drive db=6`, `static mix=0.03` |
| A phone | `highpass hz=400`, `lowpass hz=3000` |
| Through a wall, under water | `lowpass hz=600` |
| A loudspeaker, a stadium | `echo ms=250 feedback=0.3 mix=0.5`, `reverb room=0.7 mix=0.3` |
| A cave, a hall, a god | `reverb room=0.85 mix=0.4` |
| A giant | `pitch semitones=-7`, `reverb room=0.6 mix=0.2` |
| An imp, a fairy | `pitch semitones=7` |
| A ghost | `tremolo hz=5 mix=0.4`, `reverb room=0.9 mix=0.5` |
| An alien, a swarm, a hive mind | `chorus voices=4 depth=5`, `ring hz=30 mix=0.3` |
| A glitching machine | `crush bits=6 hz=6000` |
| A droid that beeps | the robot's, then `layer <object>/<beep> place=pauses gap=150` |

- **Once a voice has other filters, the lines published in it stay as they were.** `voice-profile change` prints the command that makes each of them again through the new ones, and `assetcraft show <object>` says it too. Make them, and publish those the user picks, as `assetcraft-publish` says.
- Never save a voice from a line that went through filters, since its clone would be poor: `voice-profile create` refuses one. Save it from the plain audition, and give it the filters.
- A line comes out as loud as any other, whatever its filters. Echo and reverb make it longer, by what rings on after it.

## Layers: beeps, whirs, a hum

**A `layer` filter puts another sound on a line**: a droid's beeps between its words, a servo's whir before it, a hum under all of it, a chirp before a call on a radio. It goes where it's put among the other filters, so a robot's beeps can be put on before a radio's filters, and come over the radio with the words. A voice can have one too, and then every line in it has it.

- **What it layers is a sound that's published**, `<object>/<asset>`, so that git has it, or a `tone` that's made from numbers. Make a beep or a whir with `assetcraft-sound-effects`, publish the one the user picks, and layer that. Give it several, as `drone/beep,drone/beep-2,drone/whir`, and each place has one of them, by the line's words and seed: lines differ, and each comes out the same again.
- **`place`**: `under` all of it, over and over, `before` or `after` it, `gap` ms apart, which makes it longer, at its `start` or `end`, in its `pauses` of at least `gap` ms, or `at=500,1200` ms. `mix` is how loud it is beside the line, from 0 to 1, `duck` how much quieter it is while the line is loud, and `fade` its fade in and out, in ms.
- **A tone** is `hz`, sliding `to` another for a chirp or a whir, for `ms`, as a `sine`, `square`, `saw` or `triangle` wave: `layer tone hz=1800 ms=60 wave=square`.

```bash
assetcraft voice-profile create "Drone" --from <pick> --filter 'ring hz=55 mix=0.85' --filter 'comb ms=9 feedback=0.6' \
  --filter 'layer drone/beep,drone/beep-2 place=pauses gap=150'          # every line, with beeps between its words
assetcraft filter .assetcraft/drafts/drone/hello-s1.mp3 --filter 'layer drone/whir place=before gap=50'   # another version of one line
assetcraft voice "Over." --name pilot/over --filter 'layer tone hz=600 to=1400 ms=180 place=after gap=80'   # a chirp after it
assetcraft voice "Hold still." --name drone/hold --filter 'layer tone hz=110 ms=2000 wave=saw place=under mix=0.15 duck=0.7 fade=150'   # a hum under it
```

- **When it goes with an animation, or the project plays two sounds at once, make it a state instead**, with `assetcraft-organize`: the voice and the beep are pieces of it, each in its own file, and the balance has each of them. A layer is for what the project plays as one file, such as a line in its dialogue, and for what has to follow the line itself, such as beeps between its words.
- **Once what a voice layers is published again**, its published lines are as they were: `assetcraft show <object>` prints the command that makes each again. A sound that a voice or a published line layers can't be deleted.

- **Publishing a line puts its voice in the project**, in `.assetcraft/voices/`, for git, with its filters, so that anyone can make the next line in it, and it sounds the same. A name that's taken there can't be given to another voice.
- `voice-profile create` refuses a clip it didn't make. Never clone a real person's voice unless the user confirms that person agreed in writing; only then pass `--consented`. A voice that's saved from a line in theirs is theirs too.

**Run `assetcraft show <object>` first**, such as `assetcraft show toad`. It says what there is of it already, and everything it has to fit: what the whole project, its level or other collections, and the object itself say about how things look, move and sound. When it has many assets, only some are printed, and `assetcraft list toad --find "<words>"` finds any other. Its `theme`, `sound` and `never` say what its characters can sound like. What the user says wins. With nothing written down, go on without: `assetcraft-organize` writes it.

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

Every line comes out equally loud, a whisper as much as a shout, at -23 LUFS, and so does every sound effect and piece of music. **The sound balance says how loud each is beside the rest**, from 0 to 1. Lines are at 1 without anything set, so leave them there and have the music lower, with `assetcraft balance`, say it's a guess, and let the user change it by ear, with *Balance* in the editor on their canvas. The code plays each at the `volume` that the manifest has for it, and at 1 when it has none. Making the music softer only while someone speaks is the code's. A project whose code sets its own volumes already goes on that way, unless the user wants them in the balance.

- **To let the user hear a line in time with what happens**, put it in a scene, with `assetcraft-scenes`. It can be quieter there than elsewhere, with a `volume` of its own in the scene.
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

Qwen3-TTS is Apache 2.0. Before adding a model, check that its license allows commercial use, and ask before large downloads. A custom node pack is code that runs on the user's PC, so read what it does first.
