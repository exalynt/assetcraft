---
name: assetcraft-publish
description: Put finished art and sounds made with assetcraft into the project and clear the other versions away, keep what they're made from so they can be changed later, and throw away drafts that aren't wanted. Use when the user likes, picks, approves, accepts or publishes a version of an asset ("I like this one", "use the second", "good enough for now"), wants one dropped or removed ("no tongue sound after all"), wants to clean up, asks what's published or still open, or wants to change or go on with an asset that's already in the project ("make the troll's club swing faster"). To make a new version of something, go on with the skill that makes it.
---

# Publishing, changing and throwing away assets

Versions are tried in `.assetcraft/assets/<object>/`, which git ignores: those are drafts. When the user says one is good enough, publish it: it goes in the project, for git to have, and the others are deleted. Publishing is only that. It commits and pushes nothing, and it isn't final: the asset can be changed and published again as often as they like. What it's made from is kept in a folder there that git has, so it can be changed whenever they like.

```bash
# Run it in the project's repository.
assetcraft list                                                           # what there is, and whether each is published
assetcraft canvas                                                         # for the user: everything in their browser, to compare and publish
assetcraft canvas --scene pond-fight                                      # the same, at one of the project's scenes. --state troll/clubbing is a state
assetcraft publish troll/club --to art/troll-club.webp                    # an animation, an overlay or a sequence, by name
assetcraft publish .assetcraft/assets/troll/roar-s2.mp3 --to art/roar.mp3 # a picture, an effect or a sound, by the version they picked
assetcraft publish troll/club                                             # a newer one, in the place of the one before
assetcraft show troll/club                                                # how the published one was made, and how to change it
assetcraft clean troll/tongue --yes                                       # throw its drafts away. If it was published, it's that one again
assetcraft clean --comfyui --yes                                          # the copies ComfyUI keeps
```

## What the user says, and what to do

| They say | Do |
| --- | --- |
| "I like this one", "use the second", "good enough for now" | **Publish it** |
| "Make the club faster", "try another roar", about one in the project | **Change it**: make a new version, which is a draft until they like it |
| "No, the old one was better" | `assetcraft clean <object>/<asset> --yes`, and it's the published one again |
| "Drop the tongue sound" | **Throw it away** |
| "What's still open?" | `assetcraft list --status draft`, which has those with newer drafts than what's published too, and `--status "not published"` for what there's nothing of here |
| "Let me see them", "do these fit together?" | **Open the canvas**, as below |
| "How does it look in the game?", "show me the fight" | Open one of its scenes there, or make one with `assetcraft-scenes` |
| "I want this on my other computer", "the others need it too" | **Publish it**, and tell them to commit and push it with `.assetcraft/`. Drafts never leave this computer |
| "Clean up" | Go through the drafts with them: publish each, throw it away, or leave it |

Liking one thing publishes that one, and not the rest. If it isn't clear which version they mean, ask.

## Letting the user see it all

`assetcraft canvas` opens the project's assets in the user's browser: sprites, animations with their sheets, effects and sounds, to drag beside each other. Suggest it when they want to compare versions, or see whether everything fits together.

- It runs until it's stopped, so start it in the background, or have the user run it in a terminal of their own. It prints its address, and one that's open already is opened again. Start it once: what you make is under *Drafts* in its sidebar by itself, and beside the other versions of anything that's on the canvas.
- It's for the user's eyes. To look at a file yourself, open the file.
- **It starts empty, and they click what they want to see** in its sidebar: the drafts, the scenes, and the objects, which open to their states, such as a kick with its sound and its spark, and their assets. Anything on the canvas expands to what it's made of. `assetcraft-organize` writes states. Only assets are published.
- **It plays the project's scenes too**: parts of the project with several objects in them, with the newest drafts or only with what's published. Its search finds them by name, ID or who's in them. `assetcraft-scenes` makes them. Saving there writes where things stand in the scene's file.
- They can publish a version or throw drafts away there too. So run `assetcraft list` before you go on from what you remember.

## Publishing

1. **Choose the place by the project's own conventions**: its art folder, its way of naming, its file type. No version number in the name, since a newer one takes its place. A `.png` can go in as `.webp`, without loss. Sounds keep their type. For an overlay on several animations, put `{move}` in it: `--to 'art/troll-{move}-hat.webp'`.
2. **Run `publish`.** It writes the project's file, and prints what the code needs: frames, durations, origins. An effect is put in its sheet here, so `effect sheet` isn't needed first, and `--size` gives it a bigger frame.
3. **Say what it cleared away**, in a few words. It deletes the other versions at once, with an animation's clips, and there's no way back to those. So if they seem torn between two, ask before publishing one.
4. **Tell the user that it's shared once it's committed and pushed**, the project's file with `.assetcraft/`.
5. If it started a doc for the object, write its description, as `assetcraft-organize` says.

- **To have two versions in the project**, give each a name of its own with `--as`: `--as growl-low`. The others stay then, until you've published the last and thrown the rest away.
- A version that another draft is made from stays until that one is done, and it says so.
- Publishing puts a file in the project and changes none of its code. Wire it in if they asked for that.
- It refuses to write over a file that git doesn't have as it is now. Don't delete that file to get past it: ask.
- If what it's made from is over 1 MB, it stops, since git keeps that for good. Tell the user the size, and add `--big` only if they agree.
- Publish an animation before the overlays and sequences that use it.
- An effect's code in `.assetcraft/` is JavaScript. If the project's linter complains about it, have it skip that folder.
- Don't commit unless the user asks. `.assetcraft/` goes in the same commit as the art, so say so.

## With others, or on another computer

- **Publishing is how an asset is shared**, since git leaves drafts out. It doesn't have to be final, so say that if they hold back: good enough for now is fine, and a better one can be published over it later.
- **`not published` in `list` is an asset that a doc has, with no drafts on this computer.** That's all it says. Nobody may have started on it, or someone else may have drafts of it, or the user may on another computer. Make it when the user asks for it. If they've said that others work on the project too, ask first whether anyone has it already: a draft can be published where it was made, committed and pushed.
- What's published can be changed on any computer, as below. Only new versions need ComfyUI.

## Changing one that's published

Work on it as if it had never been finished: there's nothing to bring back first. It stays published, with newer drafts beside it on this computer, and the project keeps the one it has until another is published.

| Published | How to go on with it |
| --- | --- |
| An animation | `animate retime`, `again`, `touchup` and `fx` by its name. Every drawing is kept |
| An overlay | `assetcraft overlay troll/hat`, with what's different. It prints where its art is |
| A sequence | `assetcraft sequence troll/fall` puts its file back, with its pictures. Change that, and run it again |
| An effect | `assetcraft show` has its name and options: preview it again with others, under the same name. For one of the project's own, `assetcraft effect new` puts its code back |
| A picture | `assetcraft show` has the prompt, the seed and every step. Edit the project's file with `--ref`, or make it again |
| A sound, music or a spoken line | `assetcraft show` has the words and the seed. Make more, under the same name |
| A button, a panel or a layer of a background | `assetcraft show` has where its drawing is, and the options |

- After an animation is changed and published, `assetcraft overlay <object>` makes its overlays again, and those have to be published too. A sequence that plays it has to be made and published again as well.
- A large picture that something was drawn from is kept on this computer only. Elsewhere, its prompt and seed make it again.
- A spoken line needs its saved voice, which is only on this computer: tell the user to back up `~/.local/share/assetcraft/voices/` if the project uses one.
- **assetcraft keeps no older versions.** If they may want to go back to a published one, it has to be in git: say so before publishing over one that isn't committed, and leave the commit to them.

## Throwing away

- **Not published:** `assetcraft clean <object>/<asset>` lists its files, and `--yes` deletes them. If they don't want it at all anymore, take its entry out of the object's doc too.
- **Already in the project:** find where the code uses it, and show the user that first. Once they agree, take out that code, the project's file, its folder in `.assetcraft/assets/<object>/<kind>/<asset>/`, and its entry in the doc.
- `assetcraft clean <object>` is for all of an object's drafts. It names what was never published, and that's gone for good, so tell them before adding `--yes`.
- `assetcraft clean --comfyui` lists the copies ComfyUI keeps, for every repository, and `--yes` deletes them. Offer it once, at the end.
- Never offer to clean up while they're still choosing. Saved voices, the models and what others made in ComfyUI always stay.
