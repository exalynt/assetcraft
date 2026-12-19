---
name: assetcraft-sound-music
description: Make music for a game for free on the user's own GPU through ComfyUI (ACE-Step 1.5) - themes, background tracks, battle, shop and menu music, jingles, with or without lyrics - as MP3 files to play in VS Code. Use for any music the user wants. For noises use assetcraft-sound-effects, and for speech assetcraft-sound-voices.
---

# Music

```bash
assetcraft music "cozy fantasy shop, acoustic guitar and flute, calm" --name shop/theme -d 60 --bpm 90 --key "D major"
assetcraft music "..." --name shop/theme --lyrics lyrics.txt     # sung. Without it, instrumental
assetcraft status                                   # is ComfyUI up?
```

- About 5 s for 20 s of music once loaded, in stereo at 48 kHz. Make one, then change it as the user says, unless they ask for several (`-n 3`).
- Say where it plays, the style, the instruments and the mood. `--bpm` (default 110) and `--key` (default C major) steer it.
- It doesn't loop by itself. If the game repeats it, trim and crossfade the ends, and say that the join needs a listen.

## Files to review

- **Everything for one thing goes in one folder.** All the pixel and sound skills take `--name <thing>/<what>` and write to `.assets/<thing>/` in the repository, which git ignores. So a robot's picture, animations, sheets, effects, sounds and voice are all in `.assets/robot/`. Before making anything, look at what's in `.assets/`, and use the name that's there. A place, such as a shop, is a thing too: its background, music and ambience go together.
- Each one is an **MP3**, which VS Code plays in a tab, and is what the games ship. Always give the user a markdown link to every file, relative to the workspace, with what's different about each. You can't hear them, so the user judges, and never say how one sounds.
- `prompts.jsonl` beside them has what made each. The same words, seed and length make it again.
- Change it as they say and make it again with the same `--name`: a new file never replaces an old one. When they've picked, copy only that file into the game, by its conventions, and delete the versions they turned down. Leave the rest of the thing's folder alone. Ask first if it isn't clear which was picked.
- When the user says the whole thing is finished, clean up as below.

## When it's finished

Once the picks are in the game and the user says it's done, clear away the rest. Offer it then, and not while they're still choosing.

```bash
assetcraft clean                    # what's left of everything made here, and in ComfyUI
assetcraft clean robot              # what would go: all of .assets/robot/. It marks the files the game has a copy of
assetcraft clean robot --yes        # delete it
assetcraft clean --comfyui --yes    # delete the copies ComfyUI keeps of what was sent and made, for every repository
```

- **Run it without `--yes` first**, tell the user what would go and which files the game doesn't have, and add `--yes` only once they agree. Git has none of it, so it can't be undone.
- `.assets/<thing>/` goes whole, whichever skill made what's in it. Copy anything still wanted into the game first, and the line of `prompts.jsonl` that made it if they may want it again.
- Saved voices, the models and what others made in ComfyUI always stay.

## ComfyUI

It runs on the user's own GPU, and only while the ComfyUI Desktop window is open on Windows. If `status` can't reach it, ask the user to open it. `docs/comfyui.md` in the assetcraft repository has its setup and models. If another program, such as LM Studio, has a model on the GPU, ask before making anything; `assetcraft unload` frees it.

## License

ACE-Step 1.5 is MIT (code) and Apache 2.0 (Comfy-Org's weights). YuE2 isn't for commercial use. Before adding a model, check that its license allows commercial use, and ask before large downloads. A custom node pack is code that runs on the user's PC, so read what it does first.
