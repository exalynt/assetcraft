---
name: assetcraft-sound-voices
description: Make spoken lines for the characters or the narrator of a game, a video or any other project, for free on the user's own GPU through ComfyUI (Qwen3-TTS) - design a voice from a description, save it, and say every line in that same voice - as MP3 files to play in VS Code. Use for any character voice, narrator, voice line or voice audition the user wants. For noises use assetcraft-sound-effects, and for music assetcraft-sound-music.
---

# Character voices

```bash
assetcraft voice "AUDITION TEXT, 12-20 s" --voice "warm, friendly female storyteller" --name narrator/audition -n 3
assetcraft voice-profile create "Narrator" --from .assetcraft/drafts/narrator/audition-s2.mp3
assetcraft voice "Congratulations!" "Try again!" --profile narrator --name narrator/lines
assetcraft voice-profile list                       # or: voice-profile delete NAME
assetcraft level .assetcraft/drafts/narrator/*.mp3             # how loud each one is
assetcraft status                                   # is ComfyUI up?
```

A `--voice` description gives a different-sounding speaker on every request, so it's only for auditions and one-off lines. For any character with more than one line:

1. Check `voice-profile list`. If it's new, make 2 or 3 auditions, each 12-20 s of speech in the character's manner (6-30 s clones best), and let the user pick.
2. `voice-profile create "<Character>" --from <pick>`. It reads the words from `prompts.jsonl`, and copies the clip to `~/.local/share/assetcraft/voices/`, so the auditions can go afterwards.
3. Make every line with `--profile <Character>`, several in one run, since the model takes 10-30 s to load and unloads itself at the end. `--keep-loaded` keeps it for the next run. Files are `<asset>-<line>-s<seed>.mp3`.

To fix one line, make it again with another `--seed`, or change its punctuation.

- `voice-profile create` refuses a clip it didn't make. Never clone a real person's voice unless the user confirms that person agreed in writing; only then pass `--consented`.

**Run `assetcraft show <object>` first**, such as `assetcraft show toad`. It says what there is of it already, and everything it has to fit: what the whole project, its level or other collections, and the object itself say about how things look, move and sound. Its `theme`, `sound` and `never` say what its characters can sound like. What the user says wins. With nothing written down, go on without: `assetcraft-organize` writes it.

## How loud it is

Every line comes out equally loud, a whisper as much as a shout, at -23 LUFS, and so does every sound effect and piece of music. **The code sets the volume of each, where it plays it.** When you put lines in the code, start them at 1, with the music lower while they're spoken, say it's a guess, and let the user change it by ear.

- **To let the user hear a line in time with what happens**, put it in a scene, with `assetcraft-scenes`. A scene has volumes of its own, to try some out, and the project's stay as they are.
- **"Too loud" or "too quiet"** is most often about its volume in the project, so change it there. Make the file itself different only when they ask for that, with `--level -30` when making it, or `assetcraft level <file> --to -30` for a copy of one. 6 less is clearly quieter.
- **You can't hear them, but `assetcraft level <files>` measures any sound**, also one from elsewhere. Without `--to` it changes nothing.
- **A new version of an old sound:** those made before this, or somewhere else, each have a loudness of their own. Measure the old and the new one, and change the volume in the code by the difference: half for each 6 dB that the new one is louder.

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

Qwen3-TTS is Apache 2.0. Before adding a model, check that its license allows commercial use, and ask before large downloads. A custom node pack is code that runs on the user's PC, so read what it does first.
