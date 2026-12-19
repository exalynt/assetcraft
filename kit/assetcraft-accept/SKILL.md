---
name: assetcraft-accept
description: Put finished art and sounds made with assetcraft into the game, keep what they're made from so they can be changed later, and clear away the rest. Use when the user likes, picks, approves or accepts a version of an asset ("I like this one", "use the second"), wants one dropped or removed ("no tongue sound after all"), says a character, object or place is finished, wants to clean up .assets/, asks what's accepted or still open, or wants to change an asset that's already in the game or was cleaned away ("make the troll's club swing faster"). To make a new version of something, go on with the skill that makes it.
---

# Accepting, changing and finishing assets

`.assets/` is the workbench: every version, and git ignores it. The game has what's accepted. `.assetcraft/sources/` has what that's made from, small enough to commit, so it can be changed after everything else is gone.

```bash
# Run it in the game's repository.
assetcraft accept                                               # what's accepted, what's made and isn't
assetcraft accept troll/club --to art/troll-club.webp           # an animation, an overlay or a scene, by name
assetcraft accept .assets/troll/roar-s2.mp3 --to art/roar.mp3   # a picture, an effect or a sound, by the version they picked
assetcraft accept troll/club --yes                              # the same, replacing the one before, and deleting what wasn't picked
assetcraft reopen troll/club                                    # back to .assets/ as it was accepted, to change it. Only `troll` is all of it
assetcraft clean troll/tongue --yes                             # drop one thing that's no longer wanted
assetcraft clean troll                                          # what would go once the troll is finished
```

## What the user says, and what to do

| They say | Do |
| --- | --- |
| "Make it slower", "redder", "try another" | Nothing here. Change it with the skill that made it, under the same name. The game keeps the accepted one until they accept the new one |
| "I like this one", "use the second" | **Accept it** |
| "Both are good", for two versions of a sound | Accept both, the second with `--as`, such as `--as roar-low`, before deleting any |
| "The roar is too loud" | Change its volume where the game plays it. Every sound is made equally loud, so the file stays as it is, unless they want that changed |
| "Add a roar" | The same `.assets/<thing>/`, with the skill that makes it. Never a new folder such as `troll-2` or `troll-sounds` |
| "Drop the tongue sound" | **Drop it** |
| "Change the one in the game" | `reopen` it if it isn't in `.assets/`, change it, and accept it again |
| "The troll is done" | **Finish it** |

Liking one thing accepts that one, and not the rest. If it isn't clear which version they mean, ask.

## Accepting

1. **Choose the place by the game's own conventions**: its art folder, its way of naming, its file type. A `.png` can go in as `.webp`, without loss. Sounds keep their type. For an overlay on several animations, put `{move}` in it: `--to 'art/troll-{move}-hat.webp'`.
2. **Run `accept`.** It writes the game's file and the sources, and prints what the code needs: frames, durations, origins. An effect is put in its sheet here, so `effect sheet` isn't needed first, and `--size` gives it a bigger frame.
3. **Tell the user what wasn't picked**, which it lists: other versions, earlier clips, Wan's raw frames. Run it again with `--yes` once they agree. If they said to delete the rest, add `--yes` at once.
4. Tick it in the plan.

- Accepting puts a file in the game and changes none of its code. Wire it in if they asked for that.
- It refuses to write over a file that git doesn't have as it is now. Don't delete that file to get past it: ask.
- If the sources are over 1 MB, it stops, since git keeps them for good. Tell the user the size, and add `--big` only if they agree.
- Accept an animation before the overlays and scenes that use it.
- An effect's code in `.assetcraft/` is JavaScript. If the game's linter complains about it, have it skip that folder.
- Don't commit unless the user asks. `.assetcraft/` goes in the same commit as the art, so say so.

## The plan

`.assets/<thing>/plan.md` has what's wanted, what's decided and what's done, as `assetcraft-recommend` describes. If a thing has none, write a short one when the user rules something out, or leaves something for later. `accept` and `clean` keep a copy in `.assetcraft/sources/<thing>/plan.md`, and `reopen` brings it back. With none in `.assets/`, read that one.

What they decide about a whole group of assets, such as "nothing in the swamp should be metal", goes in its collection instead, `.assetcraft/collections/<name>.md`, as `assetcraft-recommend` describes. It stays when a thing is dropped or finished.

## Dropping something

- **Not accepted yet:** `assetcraft clean <thing>/<what>` lists its files, and `--yes` deletes them. `--takes` also deletes an animation's clips. For an overlay it's `assetcraft overlay <thing>/<what> --remove`.
- **Already in the game:** find where the code uses it, and show the user that first. Once they agree, take out that code, the game's file, and its folder in `.assetcraft/sources/<thing>/<kind>/<what>/`.
- Write it under Decisions in the plan, in their words, so it isn't suggested or made again.

## Finishing

1. `assetcraft accept` lists what isn't accepted. Go through it with the user: accept it, drop it, or leave it. If the plan has something still to make, say so.
2. `assetcraft clean <thing>` lists what would go. Tell them, and above all what it calls `NOT ACCEPTED`: git has none of that, so it can't be undone. Add `--yes` once they agree.
3. `assetcraft clean --comfyui` lists the copies ComfyUI keeps, for every repository, and `--yes` deletes them. Offer it once, at the end.

- `--takes` also deletes its clips, overlays and large original pictures, which are only on this computer. What's accepted comes back with `reopen`, but for the large pictures. Offer it when they want the space.
- Never offer to clean up while they're still choosing.
- Saved voices, the models and what others made in ComfyUI always stay.

## What can be changed later

| Accepted | What's kept | So later |
| --- | --- | --- |
| An animation | every cleaned drawing, its starting sprite, its settings | `retime`, `touchup`, `fx` and `again` all work |
| An overlay | its art and settings | change the art, or put it on new animations |
| A scene | its file, its pictures, and the animations it plays | move or retime anything in it |
| An effect | its name and options, and the sprite it's on. The game's own: its code too | other colors, length or size. The game's own: anything |
| A picture | the prompt, seed and every step to the sprite | edit it, or make it again at another size. A large original is kept on this computer only, and its prompt and seed make it again |
| A sound, music or a spoken line | the words, seed, length and level, and where a loop was joined | make it again, or one like it. With no `level` there, it was made as loud as the model made it: add `--level off` |
| A button, a panel or a layer of a background | the drawing it's from, its options, and how that was drawn | other states, corners or colors |

A picture and a sound come back from the game's own file. A spoken line needs its saved voice, which is only on this computer: tell the user to back up `~/.local/share/assetcraft/voices/` if the game uses one.
