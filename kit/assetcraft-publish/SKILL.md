---
name: assetcraft-publish
description: Publish finished art and sounds made with assetcraft, copy them to where the project loads them, clear the other versions away, keep what they're made from so they can be changed later, and throw away drafts that aren't wanted. Also takes in finished art that was made somewhere else. Use when the user likes, picks, approves, accepts or publishes a version of an asset ("I like this one", "use the second", "good enough for now"), wants one dropped or removed ("no tongue sound after all"), wants to clean up, asks what's published or still open, wants the published files somewhere else in the project, or wants to change or go on with an asset that's already in the project ("make the troll's club swing faster"). To make a new version of something, go on with the skill that makes it.
---

# Publishing, changing and throwing away assets

Versions are tried in `.assetcraft/drafts/<object>/`, which git ignores: those are drafts. When the user says one is good enough, publish it, and the others are deleted. It commits and pushes nothing, and it isn't final: the asset can be changed and published again as often as they like.

What's published is in three places, all for git to keep:

- `.assetcraft/published/<object>/` has the finished file.
- `.assetcraft/sources/<object>/` has what it's made from, so that it can be changed. Never open or change anything in there: `assetcraft show troll/club` says how one was made, and the commands under it bring back what it's made from.
- **The project's copy** is what its code loads. It's made when the docs have an `export`, or with `--to`. Without either, there's none yet, and that's fine.

**When any command says that this is kept as an older assetcraft did it**, run `assetcraft convert`, which only tries and checks it, and tell the user what it says. It's a change to the whole project, and everybody who works on it needs the new assetcraft from then on, so run it with `--yes` only once they agree. It needs the old files committed first.

**When git has a conflict in a `sources.jsonl`**, each line is one asset. For different assets, keep the lines of both sides. For the same one, ask the user which version stays, and keep that line, with the published file that goes with it. That's the only time to change that file yourself. Then run `assetcraft validate`.

```bash
# Run it in the project's repository.
assetcraft list                                                           # what there is, and whether each is published. Some of it when there's a lot: --all is everything
assetcraft list troll --find "low growl"                                  # one by any words in its name, its description or what it was made with. Also without troll, and with --type or --status
assetcraft left                                                           # what's left until it's all published and in place, and how to do each. Also troll or scene:pond-fight
assetcraft look troll/club                                                # for you: one picture of its versions and their frames. Also troll/clubbing or scene:pond-fight
assetcraft link troll/club --board "Club swing"                          # for the user: on that board of the canvas, started if it isn't running. Also a version's file, troll/clubbing, troll or scene:pond-fight
assetcraft publish troll/club                                             # an animation, an overlay or a sequence, by name. A newer one replaces the one before
assetcraft publish "troll/roar@low growl"                                 # a picture, an effect or a sound, by the version they picked: its label
assetcraft publish .assetcraft/drafts/troll/roar-s2.mp3                   # or its file
assetcraft label troll/roar@B "low growl"                                 # call a version what makes it different, which the board and show say too
assetcraft publish troll --ready                                          # what the troll and its states have one draft of. Also a state's: troll/clubbing
assetcraft publish scene:pond-fight --ready                               # what there's one draft of in a scene, whichever objects it belongs to
assetcraft publish troll/club --to art/troll-club.webp                    # with a place of its own for the project's copy, which is remembered
assetcraft publish troll/club --no-export                                 # and leave the project's copy as it is
assetcraft export                                                         # copy all that's published to the project. Also troll/club, troll or collection:swamp
assetcraft pull                                                           # get published files that git leaves out from where they went. --check only looks
assetcraft show troll/club                                                # how the published one was made, and how to change it
assetcraft remake troll/troll                                             # the large picture that a published one was made from, to change a part of it
assetcraft clean troll/tongue --yes                                       # throw its drafts away. If it was published, it's that one again
assetcraft clean "troll/roar@short bark" --yes                           # only this version. Also its file
assetcraft delete troll/tongue                                            # what would go if it left the project for good. --yes does it. object:troll is all of it
assetcraft clean --comfyui --yes                                          # the copies ComfyUI keeps
```

## Showing the user: always on the canvas

**Whatever you show the user goes on the canvas, on a board of its own, with the link to that board**, whether it's published, a draft or only an idea being tried: every option of a picture, an animation, an effect or a sound, and the states and scenes they're in. The canvas has boards as a browser has tabs, and the user's own are never changed.

- **Never ask the user to look at, listen to, compare, pick, review or approve anything without the link to the board that has it.** Saying what you made, or giving paths to its files, is never instead of that link: a file shows one version alone, and the board shows them all together, where the user can change them. That goes for every message that waits on the user, after the first round and after the tenth.
- **Before you ask, run `assetcraft link` with all that you're asking about, on the board you're working on with the user**, such as `assetcraft link troll/idle troll/roar --board "Troll idle options"`, and give the link it prints. Every option goes on the same board, in one link: never a link for each. Each round goes on the same board, by the same name. An asset that's on it already has its new versions there by itself, and running `link` with it again changes nothing. Start another board for something else.
- **Give the link first, as a markdown link that says what's on the board**, such as `[the troll's idle options on the canvas](http://127.0.0.1:4747/#board:troll-idle-options)`, then what to look at there and what you're asking, and the files only after that, if at all. Never put a link together yourself, since the address isn't always the same.
- **The canvas only shows things: the user picks by telling you**, such as which versions to keep, which to throw away and what to try again. Publish and throw away only what they said, as `assetcraft-publish` says.
- **Call each version by its label**, as the board and `assetcraft show` have it, such as B or "big ears", and never by its seed, its file or where it is on the board. A new one is called a letter. Once you've looked at it, call it what makes it different, in a few words: `assetcraft label troll/idle@B "big ears"`. The user can rename one on the board too, so read the labels again with `assetcraft show` before you go on. `publish`, `clean`, `link` and `look` take one as `"<object>/<asset>@<label>"`, and the others take its file, which `assetcraft show` has beside its label.
- Each command that makes a version, and `assetcraft look`, end with the link to the board that has it, or with the `assetcraft link` that puts it on one. Run that, and give the link.
- **When the canvas isn't running, `link` starts it**, opened at that board in the user's browser. When it's running, the board opens beside the user's others, with a dot on its tab. Never run `assetcraft canvas` yourself, and never stop it: it stops by itself an hour after nobody has it open. When `link` says it wasn't started, give the user the command it says opens it.

## What the user says, and what to do

| They say | Do |
| --- | --- |
| "I like this one", "use the second", "good enough for now" | **Publish it** |
| "It's done, but don't put it in the game yet" | Publish it with `--no-export`, and `assetcraft export <object>/<asset>` when it may go in |
| "Put them all in `public/`", "the files have moved" | Change `export` in the docs, and run `assetcraft export` |
| "Put them in our bucket", "the game loads them from a CDN" | Set up a destination, as below |
| "Make the club faster", "try another roar", about one in the project | **Change it**: make a new version, which is a draft until they like it |
| "No, the old one was better" | `assetcraft clean <object>/<asset> --yes`, and it's the published one again |
| "They're all good" | `assetcraft publish <object> --ready`, `<object>/<state> --ready` for what one state plays, or `scene:<id> --ready` for all that's in a scene |
| "Not the second one" | `assetcraft clean <its file> --yes`, and the others stay |
| "Drop the tongue sound" | **Throw it away** |
| "What's still open?", "is it finished?" | `assetcraft left`, or `assetcraft left <object>` or `scene:<id>` for a part of it |
| "Let me see them", "do these fit together?" | **Give them the link to all of it on the canvas**, as above |
| "Make it work in the game" | Publish it, and build it from its state, as `assetcraft-organize` says |
| "How does it look in the game?", "show me the fight" | Give the link to one of its scenes there, or make one with `assetcraft-scenes` |
| "I want this on my other computer", "the others need it too" | **Publish it**, and tell them to commit and push it with `.assetcraft/`. Drafts never leave this computer |
| "Clean up" | Go through the drafts with them: publish each, throw it away, or leave it |

Liking one thing publishes that one, and not the rest. A version they name by its label is that one: publish it by its label. If it isn't clear which version they mean, ask.

## Letting the user see it all

The canvas has the project's assets in the user's browser: sprites, animations with their sheets, effects and sounds, to drag beside each other. Whatever you show them goes there, with one link, as above.

- What you make is in its sidebar by itself, with a blue dot after its name and after that of all it's in, and beside the other versions of anything that's on the canvas.
- It's for the user's eyes. **Yours is `assetcraft look`**, as below.
- **It starts empty, and they click what they want to see** in its sidebar: the scenes and the objects, which open to their states, such as a kick with its sound and its spark, and their assets. Anything on the canvas branches out to what it's made of, and a double-click opens the editor, with an animation's frames and what comes on in them, where they can put states together themselves. `assetcraft-organize` writes states. Only assets are published.
- **It plays the project's scenes too**: parts of the project with several objects in them, with the newest drafts. Its search finds them by name, ID or who's in them. `assetcraft-scenes` makes them. Dragging things there writes where they stand in the scene's file at once.
- **Nothing is published there.** The user looks, and tells you what to keep, what to throw away and what to try again, and you do it. They can throw an asset's drafts away, or delete it, there too. So run `assetcraft list` before you go on from what you remember.

## Looking at it yourself

`assetcraft look <object>/<asset>` makes one picture for you to open and read: the published one and each draft, enlarged, with every frame, its number and its cues. Do it before you show the user anything new, and before you say what's wrong with something. It takes a version's file too, a state or a scene, which it shows moment by moment, a whole object, a collection, or `project`.

- `--frame 13` is one frame as large as it goes, with a grid to read places off. `--mark 96,60` puts a cross there, to check a place before you use it. The numbers are those that `cues`, `--drop`, `--at` and `--pos` take.
- For a sound it shows the wave, and when it's first heard and loudest. For a state it says that of each sound beside the cues, with the command that puts it right.
- It only shows still pictures. How it moves and sounds is for the user to judge, on the canvas: its last line is the link for them.

## Until it's a finished set

`assetcraft left` goes through the docs and the files, and says what's between now and all of it being published, in the project and in its manifest: what's wrong, what there's nothing of, which versions the user still has to pick from, which overlays were made for an animation as it was before, what's ready, and which copies are missing or old. Under each is the command that does it.

- Run it for the whole project when the user asks how far it is, and for one object or scene at the end of working on that.
- Do what needs no choice yourself, such as `assetcraft overlay troll` or `assetcraft export`. Picking and publishing are the user's to say yes to.
- What there's nothing of here can be a draft on somebody else's computer, so ask before making it.

## Publishing

1. **See that there's a place for the project's copy.** If no `export` is in the docs, and the project has code that will load it, ask the user where such files should go, and write that as `export` in `.assetcraft/project.md`: what the project does already, or else `public/assets/{object}/{asset}`. With no code yet, leave it out.
2. **Run `publish`.** It says where the files went, and prints what the code needs: frames, durations, origins. With a `manifest` in `project.md`, all of that is in the file it names, for the code to read, with the states whose pieces are all published. An effect is put in its sheet here, so `effect sheet` isn't needed first, and `--size` gives it a bigger frame. **When a web project has hundreds of small sounds**, its own build can join them into a few packs, unchanged, with each object's sounds together, and write where each one starts and how long it is into its copy of the manifest. assetcraft's example has a script for it, https://github.com/exalynt/assetcraft/blob/main/examples/robot-fight/build.mjs, to copy into the project: `node build.mjs <manifest> <folder>` copies the manifest's folder with its sounds packed, and with `--packs-only` it writes only `packs/` and the new manifest, for a bundler such as Vite. In that manifest, `pack` is relative to its own folder, and `file` still to the first one's. That's the project's code, so offer it, and never change or pack the published files or the project's copies for it.
3. **Say what it cleared away**, in a few words. It deletes the other versions at once, with an animation's clips, and there's no way back to those. So if they seem torn between two, ask before publishing one.
4. **Tell the user that it's shared once it's committed and pushed**, `.assetcraft/` with the project's copy.
5. If it started a doc for the object, write its description, as `assetcraft-organize` says.

### More places, such as a bucket

Only when the user asks for it: a project needs none, and which provider they use is theirs to say. Write it in `.assetcraft/project.md`, beside `export`:

```yaml
destinations:
  - id: cdn
    bucket: my-assets
    endpoint: https://nyc3.digitaloceanspaces.com   # the provider's, without the bucket. For AWS, give its region instead
    url: https://assets.example.com                 # where everyone loads the files from
    path: bog-and-ember/{object}/{asset}            # starting with the project's name, since several can share a bucket
    manifest: src/cdn-assets.json                   # for the code that loads from there, with each file's address
```

1. **Ask the user to run `assetcraft login cdn` themselves**, in a terminal of their own: it asks for the keys, and saves them on this computer, outside of the project. In CI they're in the environment, as `ASSETCRAFT_CDN_ACCESS_KEY_ID` and `ASSETCRAFT_CDN_SECRET_ACCESS_KEY`. Never ask for a key in the conversation, never read or print one, and never write one in a file. Suggest a key that can only read and write files in that one bucket, since that's all it needs.
2. Run `assetcraft validate`, and then `assetcraft export`, which sends all that's published. From then on `publish` sends each to every place.
3. **When it says `NOT in cdn`, the asset is published all the same**, and the other places have it. Tell the user why, and run `assetcraft export` once that's put right.

- **Nothing in a bucket is ever written over or deleted by assetcraft**, so what's there of older versions is the user's to delete, once no release of theirs loads it. Each file's name has a code for what's in it: take it from the manifest, and never write one in code.
- When the files are sent and can't be loaded, the bucket keeps them private. The user allows reading in its settings, or `public: true` does it for each new file, with a provider that has ACLs. `assetcraft export` doesn't change those that are there already. When only Web Audio or WebGL can't have them, it's the bucket's CORS settings.
- `packs: true` has `assetcraft export` join each object's small sounds into packs, for a game with hundreds of them. In the manifest, those have `pack`, `at` and `bytes` instead of `file`, so change the code that loads sounds first.
- **When only some of an object's sounds are needed at once**, such as a few of a thousand lines, `packs` in its doc says which load together, for a bucket and for the project's own build alike, as `assetcraft-organize` says. After changing it, run `assetcraft export`: until then, a sound that moved is a file of its own in a bucket's manifest.
- **Before git leaves `.assetcraft/published/` out**, which is only ever the user's to decide, run `assetcraft pull --check`, and go on only if it says that every file is there. Never leave out `.assetcraft/sources/`. On another computer, `assetcraft pull` and then `assetcraft export` put it all back.

### What else to know

- **`--to` is for one asset that has to be somewhere else.** Its folder and its name are up to the project, but no version number in it, since a newer one takes its place. A `.png` can go in as `.webp`, without loss. Sounds keep their type. For an overlay on several animations, put `{move}` in it: `--to 'art/troll-{move}-hat.webp'`.
- **`--ready` publishes several at once**, and it's a yes from the user for all of those, so name them first, with the link to them on the canvas: `assetcraft link troll`. An object's has what its states use of other objects too, such as a spark that several share, and a scene's has all that's seen or heard in it. With both come the spots that something follows. It leaves what has several versions, and lists them: ask which one of each. It doesn't take the settings below.
- **To have two versions in the project**, give each a name of its own with `--as`: `--as growl-low`. The others stay then, until you've published the last and thrown the rest away.
- A version that another draft is made from stays until that one is done, and it says so.
- Publishing changes none of the project's code. Wire it in if they asked for that, and load the project's copy, never a file in `.assetcraft/`.
- It refuses to write over a copy that was changed by hand, when git doesn't have that. Don't delete the file to get past it: ask. If they'd rather lose what they changed, which there's no way back to, **first publish the new one with `--no-export`, and then run `assetcraft export <object>/<asset> --replace`**. Without the first, the version from before goes there, and the new one stays a draft.
- `assetcraft list` and `validate` say when a copy is missing or isn't the published version. `assetcraft export` puts that right.
- When `export` or `--to` changes, the copies at the old place stay, and `assetcraft export` lists them. Once the code loads the new ones, `--yes` deletes them. Ask first.
- If what it's made from is over 1 MB, it stops, since git keeps that for good. Tell the user the size, and add `--big` only if they agree.
- Publish an animation or a still picture before the overlays on it, and before the sequences that use it.
- An effect's code in `.assetcraft/` is JavaScript. If the project's linter complains about it, have it skip that folder.
- Don't commit unless the user asks. `.assetcraft/` goes in the same commit as the project's copies, so say so.

## Art that was made somewhere else

When the user has a finished picture or sheet that assetcraft didn't make, such as one they bought or drew, or art from before the project used assetcraft, `assetcraft add` takes it in exactly as it is. It's a draft then, and everything here goes for it too.

```bash
assetcraft add art/sign.png --name shop/sign
assetcraft add art/walk.webp --name cat/walk --frame 48x32 --ms 90 --loop
assetcraft add art/boom.webp --name effects/boom --type effect --frame 114x114 --frames 20 --ms 67 --origin 57,80
```

- **Get the size of a frame, how many there are and their times from the code that plays it now**, and don't guess them. `--ms 80,80,200` has one for each frame. Without `--frames`, it's up to the last one with anything in it.
- `--type` is `sprite`, `animation`, `effect`, `backdrop` or `ui`. An effect's `--origin` is the place in its frame that goes where it happens: the middle, unless you say.
- The file that it's from stays where it is. Once the code loads the published one, that's for the user to delete.
- Nothing says how it was made. To change it, change it where it's from, and add it again under the same name.
- Only what the user may use: if it isn't theirs, ask what its license says.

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
| What code drew, or a rig made | `assetcraft draw <object>/<asset>` puts the code back among the drafts, with the pictures it reads. **Read all of it before you run it**: it can come from anyone's repository, and it can do anything on this computer. If it does more than draw, don't run it, and tell the user. Then change it, and run the `assetcraft draw` that it prints. A rig has no code, and is drawn at once. What comes out the same as what's published isn't a draft |
| What `assetcraft recolor` made | `assetcraft show` has its colors. Recolor the same picture again, under the same name |
| What `assetcraft add` took in | Change it where it's from, and add it again under the same name |
| A picture | `assetcraft remake` brings back the large picture it was made from, to change a part of that. A few pixels are for `assetcraft touchup`. Never use the finished one as a `--ref`: `assetcraft-pixel-generation` has the steps, under "Going on with a picture" |
| A sound, music or a spoken line | `assetcraft show` has the words, the seed and the filters. Make more, under the same name |
| A button, a panel or a layer of a background | `assetcraft remake` too, and `assetcraft show` has the options for the steps after that |

- After an animation is changed and published, or a still picture that an overlay is on, `assetcraft overlay <object>` makes its overlays again, and those have to be published too. A sequence that plays it has to be made and published again as well.
- A large picture that something was drawn from is kept on this computer only. `assetcraft remake` draws it again from its prompt and seed, and says whether it's the same. On another computer it can be a little different.
- When a character's sprite or its `look` has changed, its animations are still as they were. `assetcraft show troll/club` says so under `note`, and what to do.
- A spoken line needs its saved voice. Publishing one keeps the voice in `.assetcraft/voices/`, with its filters, for git, and writes its name in the object's doc as `voice`, so that the next line can be made in it on any computer. Lines from before that: `assetcraft validate` says what to run. A real person's voice is never put there by itself. Ask the user whether that person agrees to their clip being in the repository, and only then run `assetcraft voice-profile keep <name>`.
- When a voice is given other filters, with `voice-profile change`, or a sound that it layers is published again, its published lines are as they were. `voice-profile change` prints the command that makes each again, and `assetcraft show <object>` says it too. Make them, show them, and publish those the user picks.
- A sound that's layered on another has to be published first, so that git has it. One that a voice or a published sound layers can't be deleted.
- **assetcraft keeps no older versions.** If they may want to go back to a published one, it has to be in git: say so before publishing over one that isn't committed, and leave the commit to them.

## Throwing away

- **Only its drafts:** `assetcraft clean <object>/<asset>` lists its files, and `--yes` deletes them. For one version, give its file.
- **All of it, for good:** `assetcraft delete <object>/<asset>` says what would go: what's published, what it's made from, its drafts, the project's copy and its entry in the doc. While a state, a scene or a sequence uses it, anything takes its `colors` from it, code drew something published from it, or a voice or a published sound layers it, it says which, and refuses: ask the user what should be there instead, and change those first. It doesn't look in the code, so find where that uses it, and show the user that too. Once they agree, take that code out, and run it with `--yes`. If it says that git doesn't have something, tell them it can't be brought back.
- `assetcraft clean <object>` is for all of an object's drafts. It names what was never published, and that's gone for good, so tell them before adding `--yes`.
- `assetcraft clean --comfyui` lists the copies ComfyUI keeps, for every repository, and `--yes` deletes them. Offer it once, at the end.
- Never offer to clean up while they're still choosing. Saved voices, the models and what others made in ComfyUI always stay.
