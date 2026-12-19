---
name: assetcraft-sound-effects
description: Make sound effects for a game for free on the user's own GPU through ComfyUI (Stable Audio 3 Small SFX) - hits, explosions, coins, doors, footsteps, machines, magic, button clicks, ambience - as MP3 files to play in VS Code. Use for any sound effect the user wants. For spoken lines use assetcraft-sound-voices, and for music assetcraft-sound-music.
---

# Sound effects

```bash
assetcraft sfx "wooden chest creaks open, then a bright sparkle" --name chest/open -d 3 -n 3     # seeds 1 to 3
assetcraft sfx "wooden chest creaks open slowly, then one soft chime" --name chest/open -d 3 --seed 2   # changed as they asked
assetcraft encode some.wav                          # to MP3
assetcraft status                                   # is ComfyUI up?
```

- About 1 second each once the model is loaded, up to 120 s long. Since they're so quick, make 2 or 3 to choose from.
- Say what makes the sound, what it does in order, and how it ends: "a heavy iron ball smashes into the ground, deep thud with a little rubble".
- Set `-d` near its real length. An effect in a game is mostly 0.3 to 2 s.
- For a sound that goes with an animation, `assetcraft animate sheet` prints each frame's duration, so add those before the hit to find when it should play.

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

Stable Audio 3 is under Stability's Community License: commercial use is allowed under USD 1M annual revenue, and Stability may require registering for it (unchecked as of 2026-12-17). Say so before a sound effect ships. Before adding a model, check that its license allows commercial use, and ask before large downloads. A custom node pack is code that runs on the user's PC, so read what it does first.
