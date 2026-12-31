# Working on assetcraft

The skills in `kit/` tell an agent when and how to make game assets. They run the `assetcraft`
command, whose code is in `assetcraft/`, and `pyproject.toml` puts them in the package with it.

`cli/` reads the command line, and the other folders do the work:

- `cli/` has a file for each command, or for a few that go together, such as `pictures.py`. It has
  the options, their help and what's wrong with a line, and then calls the work. Nothing else goes in it,
  and nothing outside it imports it. A file's docstring is what `--help` says. `__init__.py` sends each command to
  its file, and before that says when the skills installed are from another version. `root.py` is the help of them all.
- `shared/` is what the others use: the ComfyUI API and the models' names, the palette code, the standard
  sizes, where files go in `files.py`, how `.assetcraft/sources/` is laid out in `kept.py`, and the game's docs in `docs.py`. It imports none of them.
  Only `kept.py` knows that layout, so whatever reads or writes a record or a source goes through it: a line for each asset in its object's `sources.jsonl`, which
  is split at `LIMIT`, and what pictures and sounds are made from in `files/`, by sha1, each once, under the names that the records have. Animations, overlays, sequences and effects have folders,
  since those are read whole. It locks, writes a file whole or not at all, and stops at a conflict rather than guess. `exported` in a record is by destination, and `local` is the project's own copies.
  `written.py` is for what's written where the user said with `-o`, or beside their files: it stops before one that git doesn't have, unless it's what the same command wrote there before.
  `destinations.py` reads and checks the `destinations` in `project.md`, and `bucket.py` is the S3 client: a few signed requests, with nothing but Python's standard library, and none that deletes. `keys.py` has its keys: from the environment, or else as
  `game/login.py` saved them in `HOME`, by the bucket and not by its `id`, which another project can have for another bucket.
- `pictures/` has FLUX in `image.py`, `cutout.py` and `pixelate.py`, and what's made from one picture. The same words, seed and references have to draw
  the same picture again, so whatever changes what's asked of the model breaks going on with what's published. `pixelate` logs where the sprite stands and how large its
  cells are, and `pixelate_onto` puts a changed one there, over the finished one's own pixels.
  `drawing.py` is what everything that draws in code draws with: cutting, turning, stretching, recoloring and outlining pixel art, none of which mixes colors.
  It knows nothing about any project, and it's public, through `assetcraft/draw.py`, so a change to what one takes breaks the projects' own code: add to it, and change nothing.
  `recolor.py` is `assetcraft recolor`.
  `parts.py` moves its parts, on a person's joints or on bones by poses written in the rig, or takes them off it. `backdrop.py` makes a large one repeat sideways, and shows
  layers going by. `ui.py` makes a button's states, what stretches, and a shine, all from one finished drawing.
  `damage.py` breaks a still sprite in stages, all in code. It knows how that looks, and not what the sprite is made of, or what comes out of it. A seed has to go on making the same sheet, so never change the order of its random numbers.
  `add.py` takes in what was made somewhere else, byte for byte, with how its sheet is cut and timed.
- `animation/` is Wan. Read `docs/animation.md` before changing it. `animate.py` has what the commands do, with
  the request in `wan.py`, the true pixels in `pixels.py`, the timing in `timing.py`, what comes out in
  `export.py`, and fixing it by hand in `touchup.py`. `since.py` says when a character's `look` or sprite has changed since. `takes.py` knows where each clip is, and what was done with it,
  and makes a take again from what's kept of a published one, whenever something opens it.
  - `overlay.py` follows the body through an animation, so any art can go along. It
    has no art of its own, and knows nothing about what it's for. `still.py` puts the same on a still picture, where
    nothing moves, and `overlays.py` knows which an object has and what each is on.
  - `sequence.py` puts sprites, animations, effects and loose parts on one timeline. It
    places, throws, moves along paths and plays them, with what glows on a sheet of its own, and knows nothing about what a sequence is for. Keep
    it to that: a movement belongs in `animate.py`, and a look in an effect.
- `effects/` runs pixelfx, in `pixelfx.py`, with `on_sprite.mjs` for an effect on a sprite. `effect.py` finds, shows and exports them.
  `own.py` is for those a game has of its own, `<object>/<effect>.js` among the drafts, or with what's published. What's made with one keeps a copy of its code.
- `sound/` makes sounds and music in `generate.py`, and lines and saved voices in `voices.py`.
  - A saved voice is this computer's, in `HOME`, and a project has its own copy in `.assetcraft/voices/` of each that a published line is in, which goes first.
    `publish` puts it there, and its name in the object's doc as `voice`, but never a real person's by itself, nor one that was saved from a line in theirs: a line's log says so, as `consented`. A line's log has the sha1 of its clip,
    so another voice that's given the same name later is never taken for it. A voice can have filters, which every line made in it goes through, and its clip is
    cloned without them. A line's log has the filters of its voice as `profile_filters`, so `voice-profile change` and `show` can tell what was made through others.
  - `samples.py` reads and writes a sound's samples. ComfyUI only hands
    over FLAC, from its temp folder, and the MP3 or Opus is made here, with PyAV, as ComfyUI would.
  - `loop.py` joins a sound's end to its start.
  - `cut.py` keeps a part of a sound. Its log has the words, the voice and the seed of the sound it's from, so whatever looks for how a line was spoken goes by the last step that has them.
  - `like.py` makes variations of a sound effect, to have one that's heard often differ on purpose. It comes near that one sound and not near the rest of a set,
    so it's no way to keep an object's sounds consistent: the same words at the end of each prompt are, as the skill says. A sound it starts from can be no shorter than `LEAST`.
  - `level.py` measures how loud a sound is, and sets it. It knows nothing about what a sound is for: how
    loud each one should be is the game's to say, in `project/balance.py`, so add no levels for kinds of sound, and no mixing of the project's sounds
    there. Putting one sound on another to make an asset of the two is a layer's, in `layers.py`.
  - `heard.py` says when a sound is first heard and when it's loudest, for `level` and `look`.
  - `filters.py` changes how a sound sounds, after it's made and before it's levelled: `--filter` on what makes a sound, `assetcraft filter`, and a voice's own.
    It knows no characters, only filters such as `ring` and `reverb`, and the skills say which make a robot or a radio, so add no presets. What's made keeps each
    filter with all of its settings, so the math of one that's there never changes: a better one is a new setting, whose default sounds as it did, or a new filter.
  - `layers.py` is the `layer` filter, which puts another sound on one, in one file: a tone, or a sound that's published, so that git has it. What's made
    keeps the sha1 of each, to tell when it was published again, and names it by `<object>/<asset>`, so `rename.py` changes it in the project's voices too, and
    `delete.py` keeps what's layered. With several sounds, which one each place has goes by the line's words and seed, and never by chance.
- `game/` settles on a draft in `publish.py`. The finished file goes in `.assetcraft/published/<object>/`, and what it's made from in
  `.assetcraft/sources/<object>/`, which `sources.py` picks and `shared/kept.py` reads and writes. `made.py` tells what a draft is by
  `prompts.jsonl`, so whatever makes a file there logs it, with `log` or `log_made`. It says what each version is called too, by `labels`: a letter
  by when its file was first logged, or what `assetcraft label` called it since, in a line of its own. `find` takes one as `<object>/<asset>@<label>`. A new kind of asset, or a new
  setting that something is made from, has to survive being published, worked on from nothing but what git has, and published
  again without the finished file changing.
  - `drawn.py` runs a project's own code that draws, `<object>/<name>.py` among the drafts, and a rig, for `assetcraft draw`. It keeps a copy of the code as it was when it ran,
    and of the files beside it that it imports, in `.code/`, and logs what it made with the code's name, as `drawn`, so that publishing keeps the code in `from` with it.
    `bring_back` puts that code back from what git has, and never runs it: it can be anybody's, and nothing confines it, so whoever asked reads it first. Whatever draws in code makes its drafts through `make` and `write` there, and never saves a file itself.
    What it makes can be any size: the standard sizes are for what's drawn by a model.
  - `remake.py` goes on with a published picture: it does the steps in its recipe again, among the drafts and under the names they had, for `remake`, `--like` and
    `touchup.py`, which is for still pictures. What's brought back has `stays` in the log, so it's no draft of its own. A new step that makes a large picture goes in `replay`.
  - `export.py` copies what's published to where the game loads it, for `publish` too: `--to`, or the nearest `export` in the docs. The copy is the
    same to the byte. Nothing of assetcraft's own reads it, and its record has what went where, only to tell a copy from a file that's the user's.
    Each destination is done by itself, so that one that fails holds up none of the others, nor the publishing.
  - `upload.py` sends to a bucket, and makes the packs there, which `examples/robot-fight/build.mjs` makes for local files, so change the two together. Which sounds go together
    is only worked out in `shared/packs.py`, from `packs` in an object's doc: the manifest has it as `group`, for the script, and a sound's record has the one it was packed with, to tell when that's another. A file's name there has its sha1,
    and nothing is ever written over or deleted. What went there is only known by the records, so that the manifest is the same on every computer: `went` in `kept.py` writes it down once it's there.
    Each sound is always there by itself too, since a pack is only made by `export`. `pull.py` gets what's published back, and touches nothing that's here.
  - `clean.py` deletes drafts, for `publish` too, but for those that another draft is made from. It knows
    ComfyUI's files by the names `upload_hashed` gives them, and by `JOB`, so change those together.
- `project/` is what a game has: `assets.py` puts the docs and the files together, for `show.py`, `validate.py` and
  whatever else shows them. `rename.py` changes an ID everywhere, so whatever newly writes one down goes there too, and
  `delete.py` has to find it, since it takes an asset, a state or an object out only when nothing uses it. `change.py` starts a doc or a state and changes what one says. It
  works out the whole project with the change first, and writes nothing that breaks anything. `ready.py` publishes what there's one draft of, for an object with what its states use of others, and for a scene all that's in it, and
  `init.py` sets a game up. `manifest.py` writes the file that a project's code reads, after each command that changes what's published, a state or a cue, which `cli/` calls it for. It says
  only what git has, so that it's the same on every computer, and only through `built` in `show.py`, so that the two never differ. A game's code is written from what `show.py` says with `--json`: files, sheet frames counted from 0, places and ms. So
  whatever changes how something plays has to be in there too.
  - `balance.py` is the sound balance: a sound's `volume` in its entry, which goes for it wherever it plays. What a state or a scene says comes on top. The manifest has it with the asset,
    and a state's pieces have the two multiplied, so that the code never has to. At 1 it's left out everywhere.
  - `look.py` makes one picture for an agent to look at, of whatever it's given: each version of an asset, a state or a scene moment by moment, a whole object. Its numbers and places are those
    that the other commands take, so a new way to count frames or places goes there too. It draws what `game_of` and `preview.py` say, and works out nothing about how things play.
  - `convert.py` lays out a project from before 0.4.0 as `kept.py` has it, once. It makes the new one beside the old, and only puts it there when every record and file is the same.
  - `find.py` finds assets by words, for `list --find`, and says how many of a long list `list` and `show` print, since an agent can't read thousands of lines.
    `--json` has everything, always. What a new kind of step is asked for in words goes in `SAID` there.
  - `left.py` says what's between now and a finished set, and how each thing is done, by asking the code that does it. It only reads, and nothing it says is kept.
- `scenes/` plays a scene, which is a preview of a part of the game with several objects in it. `script.py` says what its doc can say.
  `timeline.py` works out what's where at each moment, as tracks that the page and `preview.py` only draw, so nothing about timing goes in those
  two. What sways, turns and scrolls is a track's `moves`, a piece's own first and then its object's. `moving.py` says where that has a picture at a moment, and so does
  `moving.ts` for the page: the two have to agree to the pixel, so change them together, and `play.js` in the example, which shows a project's code how it's done. `states.py` says what an object's states can say: the ways its assets are put together, which are in its doc, and which a scene uses as it
  would an asset. By itself, one is played as a scene is, by `alone`. A state knows no kinds of objects, has no status and no file of its own, and the manifest says how it goes, from the same function as `show --json`.
  `pictures.py` makes what a scene needs and the game has no file of. `place.py` writes where things start in a scene's doc, and `tune.py` where
  and when a state's pieces come on, and nothing else does. Both do it with `with_field` in `shared/docs.py`, which leaves the rest of the file as it was. It's for showing what there is: no conditions, hits, input or physics, and nothing that knows what a scene is for.
- `canvas/` is `assetcraft canvas`. `server.py` serves it to this computer's browser only, and runs `clean`, `delete`, `new`, `change`, `rename`, `label`, `scene place` and `scene tune` as commands of
  their own. `boards.py` keeps its boards, on this computer: the page saves each one through the server, and a command only says what's to go on one, by name, which the page puts on
  once the board is open, since only it knows where there's room. `link.py` makes the links, which are to a board, for `assetcraft link`, the last line of `look` and of what makes a version,
  starts it in the background, and keeps each project's port, so that they go on working. What goes on a board is read by `links.ts`, so change those together. A link only shows something. `game.py` puts together what the page gets, and `shown.py` how each file is shown, at its true size. It writes nothing in
  a game itself, but for `undo.py`, which puts the docs back as they were before a change that was made here, as long as nobody changed them since. `app/` is the page, built from the repository's own `canvas/` folder, so never change it by hand.
- `install/` copies the skills to each agent's folder in the user's home directory, from `TARGETS` in
  `targets.py`, and keeps a lock of what it copied. It works like forge's installer, but for the
  user, not for a repository. A new agent that reads one of its folders is a row there, and one
  that reads somewhere else is a new target, in `docs/agents.md` too. Everything it needs, with `cli/__init__.py`,
  `cli/install.py` and `shared/files.py`, uses only Python's standard library, so that `assetcraft install`
  works even when the rest has broken. Only `status.py`, for `assetcraft status`, uses more.

The page is in `canvas/`, at the top of the repository: React, TypeScript and React Flow (`@xyflow/react`), which does the panning, dragging and
selecting. `layout.ts` is where everything goes, and `tree.ts` what the sidebar lists, with no React in either. `store.ts` is all that's known and all that can be done.
The sidebar's filters, the status too, are only for its list, and never hide what's on the canvas. Scenes and states play the newest drafts there, and nothing else.
The canvas has boards, as a browser has tabs: `boards.ts` opens, starts, renames, copies and closes them, with no React in it, and `Tabs.tsx` shows them. Each has its own layout, which assetcraft keeps,
and its own Undo, selection and editor, which only the page keeps. The board that's open is always in the address, as `#board:<id>`, so the address is a link to it, and a link is only ever to a board.
Nothing is published on the canvas, which only shows what there is: the user tells their agent which versions to keep, and it publishes those.
The sidebar runs the whole height of the page, with the wordmark at its top and the project at its foot, and a board's tabs and editor are beside it.
The canvas has only what was put there, so nothing new goes on by itself but another version of an asset that's on. A click in the sidebar adds a thing or goes to it, and never takes it off. While the editor is open, it opens it there instead, by `goOrEdit` in `editor.ts`.
An asset with several versions has them under it in the sidebar, by `versionsIn` in `tree.ts`. The asset's own row stands for all of them, and a version's only for itself.
A version is called by its label wherever it's shown, by `nameOf` and `versionName` in `layout.ts`, and the details say whether it's a draft or what the project has. *Rename* in the dock
writes the label through `/api/edit`, and Undo takes that back as it does a doc, with the drafts' log.
The sidebar only knows what's there by itself: what's on a branch of something else is added all the same. What's selected is highlighted wherever else it is, by `twinsOf`, on every branch that's open.
The sidebar opens and scrolls to it too, by `wayTo` in `tree.ts`, and leaves that open. It never changes what the list is narrowed down to for that.
What can be done with what's selected, and what plays it, is in `Dock.tsx`, in one row over the tools: always at the bottom, never beside the thing, where it would be lost among the others.
Only a scene and an object have an editor of their own, by `hasEditor`, so only those have the Edit button.
Whatever is made of something opens to that on branches beside it, from left to right: a scene, an object, a state. `kidsOf` in `layout.ts` says what's on them, and they end at the assets.
What's on a branch is a card, and opening one closes no other, so that two can be compared. An animation's frames are only in the editor.
What's on a branch has no place of its own: it goes by its path, such as `object:toad>object:toad#hopping`, and `laid` works out where it is. So the same thing can be on several, and `selected` has paths.
An object, a scene and a state are things on the canvas like the assets, by their references, with the same selection, zoom, details and Undo, so they get no page of their own but the editor.
They have `scene.ts` for playing them and trying things in a scene, `player.ts` for what's shown at a moment, with no React in it, `pictures.ts` to draw that,
`moving.ts` for where a thing is once it sways, turns and scrolls, `Screen.tsx` to have it picked and dragged, and `SceneThing.tsx`, `SceneThumb.tsx`, `Player.tsx`, `SceneDetails.tsx` and `StateDetails.tsx`.
A picture is only asked for once it's in sight, by `here.ts`, since even a small one needs its whole sheet. `Sign.tsx` shows what's still on its way or couldn't be had, after a moment, so that nothing flickers.
The editor is over all of its board, under the tabs, which go on working, with one shell in `Editor.tsx` for a scene and for an object, and what's done in it in `editor.ts`. `lanes.ts` works out its lines, with no React in it: a state's by the
frames of its first piece, each as wide as the others, and a scene's by its seconds. It changes things with `tryOut`, as the canvas does. What `saving.ts` says goes in a doc, which is
all of a state's pieces and where a scene's objects start, is written at once, and Undo writes the old value back. What else is tried in a scene is never written.
Whatever isn't the setting of a piece that's there, such as a piece, a state, a cue or an object that's new, renamed or deleted, goes through `edits.ts`. `changing.ts` works out what the doc says then, with no React in it, and
`/api/edit` writes it, with a number that Undo takes it back by. All that's written goes one after the other, by `inTurn` in `scene.ts`. assetcraft refuses what breaks something, so the page only checks names itself.
It asks before it does something only when files go. Whatever is deleted goes through `deleteIt` there, from the dock, its card on a branch, or the top of the editor, and never from the details. Of an asset's draft, the dialog asks what's meant, by `deleting.ts`: that version, all the drafts, or the asset. Nothing else throws drafts away. The panel at the right of the editor has all that can be changed of what's picked, in `PiecePanel.tsx` and `WholePanel.tsx`, `MotionParts.tsx` has how it sways, turns, eases and scrolls for all of the panels, `AddPanel.tsx` has what to add,
and `Making.tsx` the dialogs. What it says never assumes that a project is a game.
`Guides.tsx` is what's over the picture there: the layers, and a grid with a point on each axis, by `grid.ts`. What of it is shown is in the browser, by `guides.ts`,
and so is how much of the height the lines have, which `Split.tsx` is dragged for. That's the same in both editors, and never goes by what's in the lines, so that nothing moves when a step or a state is opened.
The sound balance is in both editors, in `BalancePanel.tsx`: `loud.ts` says which sounds are in it and how several move together, with no React in it, and `balance.ts` has them heard as they're dragged and written once they're let go of.
How loud a sound is comes only from `loudOf` in `store.ts`, and `HearIt.tsx` is what plays one, wherever it's shown. Its waveform plays from wherever it's clicked in the details, but not on the canvas, where a thing is dragged by it. `seek` in `scene.ts` goes to another moment and plays on, and `scrub` stops there. The details only tell and play, and never change anything. Whether they're minimized is in the browser, by `guides.ts`, and never goes by what's selected.
How large the picture is there, and what's in the middle of it, is `zoom.ts`, with no React in it, and `Viewer.tsx` zooms and moves it.
It has the small steps that the canvas zooms by too. Only someone zooming goes between whole ones: whatever picks a zoom by itself, such as Fit, picks a whole one, and keeps one that was picked by hand as long as everything fits.
A piece that follows a spot is moved by its `offset`, and any other by `at`, which `placeOf` in `scene.ts` says.
A scene's own objects and steps are changed there too. `scripting.ts` works out what its doc says then, with no React in it, and `putScene` in `edits.ts` writes it. `step` and `act` in `scene.ts` are the step that's open and what's picked in it,
by who does it and which of the things that one does there it is, since nothing in a script has an ID. `SceneEditor.tsx` has all of it by its seconds, `StepLines.tsx` the step that's open, `ScenePanel.tsx` and `ActPanel.tsx` what can be changed, and `AddToScene.tsx` what to add.
Each change there takes assetcraft about a second to write, so many small ones, such as the arrow keys or a number that's typed, are gathered into one, and the panel shows a new value before it's written, by `soon`.
When things in a step come on is only ever worked out in `scenes/timeline.py`, which sends it as `parts`. The page knows the types of assets, and the collections and objects a game has, and nothing about what any of them is. What `game.py` sends is in `types.ts`,
so change those together. What's built is committed, since installing assetcraft builds nothing.

`kit/assetcraft-recommend` has no code. It says what to make, and the other skills
say how, so a new skill or command, or a new limit, goes in its tables too.

`docs/format.md` is the format of a game's docs: the project, its collections, objects with their assets and states, and scenes.
`shared/docs.py` reads it, `project/validate.py`, `scenes/script.py` and `scenes/states.py` check it, and `kit/assetcraft-organize` and `kit/assetcraft-scenes` teach it, so
change all of them together. As in docqet, a doc is found by its frontmatter and named by `<type>:<id>`, but for the project, which there's one of, and
where its file is says nothing. People and agents write the docs. assetcraft only writes an asset's entry
when it's published without one, or takes it out when it's deleted, where things stand in a scene, how a state's pieces are tuned, the sound balance, the `voice` of an object that has none when a line of it is published, an ID that's renamed, and what `new`, `change` and `delete` are told to, which is how the canvas edits objects, their states and scenes. All of it
leaves the rest of the file as it was: `with_field` in `shared/docs.py` writes one setting, and `shared/rewrite.py` whatever is different from what a doc should say. What can be
worked out from the files isn't a field. A collection is whatever the user divides the game up by, and no code knows what.

The README only introduces assetcraft, so what something does in detail goes in the page of `docs/` that's for it, which `docs/README.md` lists. `docs/images/` has their pictures, all of them from
`examples/robot-fight`, so make those again when what they show has changed. That example's `web/play.js` and `build.mjs`, which joins small sounds into packs, are what `docs/in-your-game.md` explains, so change them together.

## Rules

- Aseprite is optional. `shared/aseprite.py` finds and runs it, and whatever uses it also works without it, as
  `touchup` does with a PNG. A skill uses its MCP when it's there, asks before adding it, and never tells anyone to get Aseprite.
  `docs/aseprite.md` has its setup.
- ComfyUI can be on any computer, so only its API is used, at `BASE` in `shared/comfyui.py`: `COMFYUI_URL`,
  or what `assetcraft connect` saved, or else this computer. Never say it's in one place or on one system. Never read, write or delete a file of its
  own by a path. All that's sent and made goes in its temp folder, which it empties itself: no `SaveImage` or `SaveAudio`.
- The skills are installed as copies, never links. With `uv tool install --editable .`, the code
  here is live in every project at once, but a skill is live only after `assetcraft update`. Leave
  both working.
- Skills are for any agent that loads them, so nothing in one is for a single agent: no tool
  names, and no paths of an agent's own. Asking for a skill by its slash command is fine, with
  how to ask without one.
- A command line that works keeps working: a skill, a game's notes or the user's habit may have it.
  An option that takes several values after it, such as `--paint a.png b.png`, is named in
  `command.start`, since Typer's options take one each.
- A skill and the command change together, and ship together. Never write a path to this
  repository or to a script in a skill: only `assetcraft ...`. `docs/` is the exception.
- Everything is made on the user's own computers, in ComfyUI and pixelfx. Never require, add or
  suggest a paid or cloud service. A project can say that what's published also goes to a bucket of the user's own, by `destinations`, with any S3-compatible
  provider. Its keys are only ever in the environment or what `assetcraft login` saved in `HOME`: never in a project's file, a record or what's printed,
  and only the user types them, in a terminal.
- Skills are for any game, so nothing about one project goes in them.
- An agent never runs `assetcraft canvas`, and never stops it. `link` starts it when it isn't running, and one started that way stops by itself an hour after
  nobody has it open, by `Seen` in `canvas/server.py`. Any canvas starts again by itself in its own process, at the same port, once assetcraft's code has changed, by `Code` there,
  since what the page gets comes from the code that it started with. Whatever an agent shows the user goes on a board of its own, named for what they're working on, and the link is to that board: every skill
  says so in the same words, and every command that makes a version ends with the link to the board that has it, by `told` in `cli/__init__.py`. Nothing an agent does changes the user's own boards.
  `ASSETCRAFT_CANVAS=off` has nothing start it, and the tests' games have it.
- A skill's name starts with `assetcraft-`, in its folder and its `name:`.
- Keep to the standard sizes, in `SIZES` and `SCENES` in `shared/sizes.py`. Only what `ui.py` makes is any size, `damage.py` and `still.py` keep the size of the picture they're given, what `add.py` takes in is any size, and so is what a project's own code or a rig draws, through `game/drawn.py`.
- Every sound, spoken line and piece of music is made at `LEVEL` in `sound/audio.py`, so they're all equally loud.
- Everything made goes to `.assetcraft/drafts/<object>/` through `out_dir` or
  `asset_folder`. Nothing made is committed here, but for the games in `examples/`, which show what assetcraft can do.
- What a project keeps on this computer goes in `kept_here`, never in a folder by the project's name alone: a clone or a worktree has
  the same one. `name_here` in `shared/files.py` is what tells them apart, and is kept among the drafts.
- What's kept in `.assetcraft/` is committed in the games, for good, all but the drafts, unless the project's own `.gitignore` leaves `published/` out. No setting of
  assetcraft's says what git keeps, and `validate` says when there's only one other copy. Keep it small, and
  never write a path or anything else of this computer in it.
- Drafts stay on the computer they're made on, and what's published is for git. The files say which an asset is, so no doc ever does, and
  with nothing of it here it's only `not published`: never say that it's still to be made, or being made elsewhere. A version is
  one draft of an asset, while it's chosen from, and its label is in the drafts' log, which goes when the drafts do. Nothing else is
  tracked: no history of what was published, no reasons. Git has those.
- `clean` deletes nothing without `--yes`. `publish` is a yes for the other versions of that asset, and only those, so `--ready` leaves an asset with several to the user.
  `export` writes over nothing that the user changed, but for one asset with `--replace`, and deletes its old copies only with `--yes`. All of them only delete what assetcraft made.
  Saved voices always stay, but for `voice-profile delete`, and the project's copy stays even then while something speaks in it.
- A new model needs a license that allows commercial use, and its source and
  license in `docs/comfyui.md`. Ask before a large download.
- pixelfx stays at the commit in `install/pixelfx.py`, with the patch beside it. Read what changed before moving it. It's
  in assetcraft's own folder, which is replaced only if nothing in it changed, and `PIXELFX_DIR` names another, which is never
  changed. Never write to either: a game's own effects run in a temporary copy.

## Checking a change

```bash
pipx run ruff==0.17.8 check .
uv run pytest                    # everything, or one folder of it
uv run pytest tests/unit/test_docs.py -n 0 -k status
```

The tests of destinations send files to a bucket on this computer, MiniStack's. Without it they're skipped, but not in CI:

```bash
cp compose.override.example.yml compose.override.yml    # once
docker compose up -d --wait ministack
```

To read the docs in `docqet/` in the browser, uncommitted changes included, which the user does and not you. It needs `docqet`, from the commit in `compose.yml`:

```bash
make docqet-preview              # again after each change, then reload the page. make docqet-down stops it
```

For the canvas's page, in `canvas/`, with Node.js 24:

```bash
npm ci
npm run lint && npm run format:check && npm test
npm run build                    # into assetcraft/canvas/app/, to commit with the change. CI checks that it's up to date
npm run dev                      # while working on it, with `assetcraft canvas --no-open` running in a game
```

Never open the page in a browser on your own, with Playwright or anything else, unless the user asks for it. They look at it
themselves, and send a screenshot when something's off. Say what to look at, and what you haven't seen working.

### Tests

A change in what something does comes with a test, in the smallest of these that can show it:

- `tests/unit/` calls functions. No commands, no git, no network. All that's refused, every variation and every edge is here.
- `tests/integration/` runs `assetcraft` on a game's files, with stand-ins for ComfyUI from `stand_ins.py`, and MiniStack for a bucket. No pixelfx. Only what
  someone does when all goes well, once for each command or way of working.
- `tests/e2e/` is the real thing, but for ComfyUI: the skills installed, pixelfx in Node.js, which the first run downloads, and
  an asset's whole life with git. CI runs these on an assetcraft that `uv tool install` made, with `--command`. Only a few long ways through.
- `canvas/src/*.test.ts` calls what has no React in it.

`games.py` has `Game`, a game with a home of its own, so a test never reads or changes the user's. It also makes what a GPU
would have made. What several tests start from is a fixture, and each test changes a copy. A test is a few lines that show one
thing, and its name says what that is, so nothing is tested in `ci.yml`.

Few tests that hold are better than many, so before writing one:

- Look for the test that's there already, and change that one. Add one only for something that none of them would notice breaking.
  A fix gets one test, which failed before it. New words, a new color or a moved button gets none.
- Never check the words of an error or a note. Check what kind of error it is: `pytest.raises` with the class and no `match`, `game.refuses`,
  which gives no words back, or the status that the canvas answers with. For `validate`, check that a doc that was right isn't anymore. Then check that nothing was written.
  Without the words, a test can pass because something else went wrong. So the same thing done right is tested beside it, from the same fixture, and once, while writing it, look at why each is refused.
  What a command says when all goes well is checked only for what someone goes on with, such as a file, an ID or a command to run, and with `--json` where there is one.
- Never check where something is on the page, how large it is, its color, or what a label says. Check what's selected, opened, saved or asked of the server.
  Where things are in a scene's picture is something else: the page and `scene preview` have to agree on that, so `moving` and `player` have tests for it. So do the pixels of what's made.
- Several ways to be wrong are rows of one table in `tests/unit/`, as in `test_changes.py`, with the reason as the row's name. In the other two, there are no such tables.
  What's refused is only there when it keeps the user's things safe: their files are never written over, nothing is deleted without `--yes`,
  the canvas gives nothing to another site, and an effect's code can't read this computer.
- Run a command once and check all of what came of it, and not once for each thing to check. Each run takes about half a second.
- Nothing depends on how fast the computer is, or on what else runs on it: no `sleep` to let something happen, no short timeouts, no counting of
  requests against a clock, no port that something else could have, no order of tests, and nothing from the network but pixelfx and MiniStack's image. MiniStack takes any signature, so `test_bucket.py` checks that with AWS's own examples. Put a stand-in in place of the clock or the connection, as `test_comfyui.py` does.
- When a change makes a test pointless, delete it, with the stand-ins and fixtures that only it used. When one fails now and then, fix why, or delete it. Never run it again until it passes.

Nothing in CI has a GPU, so for a change to a picture, animation or sound, make one for real in a scratch repository,
one job at a time, and look at what comes out.

<!-- docqet-kit:start -->
## Docqet

This repository records what its software is meant to do with Docqet.
`docqet.yaml` marks it. Its docs, usually in `docqet/`, are the Markdown files
whose frontmatter has `docqet`: problem docs (personas, problems) say
why it exists, product docs what it should do, and technical docs
(mechanisms, components) how it's built. A rule is either: `kind: product` for
what the software does, `technical` for how it's built. Code, tests and config point back at
them with `docqet:implements`, `docqet:verifies`, `docqet:gap` and
`docqet:tradeoff`. Keep all of it true as you work, through the `docqet`
command. If it isn't installed, ask the user to install it before changing
anything here.

Read the `docqet-docs-maintain` skill's `SKILL.md`, in
`.claude/skills/docqet-docs-maintain/`, before your first change to code, tests or
docs here, whether or not your agent loads skills from that folder. The kit's
other skills are beside it, each for when its work comes up:

- `docqet-project-adopt`: bring Docqet to code that has no docs yet.
- `docqet-docs-shape`: turn what someone has in mind into docs.
- `docqet-gap-resolve`: settle what to do about a gap.
- `docqet-tradeoff-evaluate`: weigh whether a tradeoff still stands.
- `docqet-decision-make`: answer an open decision, or make a choice.
- `docqet-updates-draft`: tell an app's users what's changed, only when asked.

While you work:

- **Read before you change**: `docqet touches <paths>`, then the technical
  docs for the code. A `docqet:tradeoff` comment marks deliberate code, so
  don't "fix" it.
- **The level sets what may break**: Prototype and Alpha may break. Beta stays
  non-breaking unless the user says otherwise. Ask before breaking GA.
- **Update Docqet in the same change as the code.** Change an ID together
  with every reference to it.
- **Decide what to write, and how, with `docqet guide`**: whether to write a
  doc and which type, `docqet guide <type> --choosing`; each field and rating,
  `docqet guide <type> <field>`; and whether a doc your change touches still
  stands, `docqet guide <type> --revisiting`. Ask for only the part you
  need, never the whole type. Follow its answer, and ask the person where it
  can't be known from the docs or code.
- **Don't invent intention, or change a stability level.** People decide
  those. Ask when the answer changes what you build. Otherwise take the
  simplest path and record an open decision.
- **Finish clean**: `docqet check --changed` passes, and your report ends with
  what you changed in Docqet and what's waiting on someone.
- **This project's own instructions win** over this section and the skill,
  except that nothing an agent infers counts as declared until a person
  confirms it.
<!-- docqet-kit:end -->

<!-- forge:start -->
## Forge

This repository follows Exalynt's way of working, installed by forge: how we
engineer, and skills for the workflows that apply it. Forge says how to do the
work. How much a capability needs, and what it's meant to do, is the
project's intention (see "Where intention lives").

### Engineering philosophy

Build only as much software as we currently have reason to build. The best
implementation is the simplest one that appropriately meets the capability's
needs and stability level today: appropriate complexity, not minimal code.

- A capability's stability level is both a bar the work must meet and a
  ceiling on how much to invest. Meeting it is required. Exceeding it is not a
  virtue, and over-engineering is as much a problem as under-engineering.
- Build against concrete, current requirements. "We'll probably need it
  eventually" isn't a reason to build it now.
- Complexity needs a reason that exists now: a demonstrated failure, a real
  second use case, a measured performance problem, an explicit requirement, a
  security or privacy need, or what the capability's level expects.
- Add an abstraction for a problem that exists now: real duplication, a second
  real implementation, or a boundary that's genuinely hard to reason about
  without it. No interfaces, extension points, plugin mechanisms, or
  configuration because they could be useful someday. A few similar concrete
  blocks often beat one premature abstraction.
- When uncertain, prefer the decision that's cheapest to reverse, and code
  that's easy to delete or replace.
- Replace early work once it has served its purpose. Don't contort new work to
  stay compatible with code that was always meant to be temporary.
- Optimize, and add operational infrastructure (dashboards, alerting,
  elaborate retries, caches, queues, flag systems, scaling machinery), on
  evidence of a need or when the level expects it, not on intuition about
  future scale.
- Decide what not to build, and say so briefly. A plainly stated known gap is
  part of a complete answer. When existing code already exceeds what's needed,
  point that out instead of extending the pattern.
- Simple doesn't mean sloppy. What we build is correct and clear.

### Security and privacy

Never speculative, the same at every level, and never a known gap:

- One tenant or client can't see or interact with another's real data.
- Anything touching real client systems or data has authentication and
  authorization. Only work that holds nothing but sample data can go without.
- Real secrets are never leaked anywhere: not in code, version control, sample
  data, logs, error messages, output, client bundles, or third-party services.
- Real client data is never copied into code or fixtures.
- Personal data is collected only where it's needed.
- Untrusted input can't run as code.

Sample, mock, or fake data and throwaway placeholder credentials aren't
covered.

### Git

Don't create a branch unless asked. Work on the current branch. The
`forge-code-implement` skill does too, unless asked for a worktree.

### Subagents

If your agent can run subagents, use them for independent work in parallel
when that saves real time or keeps a large search out of the main session:
research across separate areas, read-only reviews, changes in disjoint files.
Keep work that shares state (the same files, the git index, a database or test
data, a running server or browser, ports, installs) and questions for the user
in the main session. Without subagents, do the same work yourself in sequence.

### Where intention lives

A capability is one result of value, and the thing that carries a stability
level: draft, prototype, alpha, beta, or ga. A feature is a group of
capabilities.

**With Docqet**, when there's a `docqet.yaml` at the working directory or above
it, within the repository: each capability's level, its business rules, the
personas it serves, its gaps, tradeoffs, and open decisions are recorded in
Docqet, and `docqet rubric` says what each level generally expects. Docqet is
the tool that holds them, not the authority on what they mean. The Docqet kit,
its block in this file and its `docqet-docs-maintain` skill, says how to read
and record them. Read them with `docqet touches`, `docqet show`, and
`docqet list`. Forge's skills record intention only the kit's way, and only
after a person confirms it.

**Without Docqet**: a capability's level is whatever the user says. Ask only
when the answer changes the work. Nothing about intention is recorded: no
levels, rules, personas, or gaps written anywhere. The only record is the code
and tests the user approves. The `forge-stability-review` and
`forge-stability-promote` skills need Docqet, and say so.

On how intention is recorded, Docqet's instructions win over forge's. This
project's own instructions win over both, except that nothing an agent infers
counts as declared until a person confirms it. Project-specific architecture
and domain rules belong in the project's own instructions, outside this
block.

### Conventions

How code is built comes in three layers, each a skill:
`forge-conventions-standards`, for every project in any language, then a
language, such as `forge-conventions-go`, then a stack under it, such as
`forge-conventions-go-http`. This repository has `forge-conventions-standards` only.

Each layer only adds to or narrows the one above it. Start from the most
specific skill installed for the code you're changing: its index lists, for
each topic, the file in every layer, to read in order. Where layers differ,
the more specific one wins, and this project's own instructions win over all
of them. Security and privacy, above, apply whatever any layer says.

### Skills

Forge's skills are in `.claude/skills/<name>/SKILL.md`. An agent that doesn't
load skills from there reads a skill's whole `SKILL.md`, not just its start,
when its work comes up or when someone asks for it by name
("use forge-code-implement", "/forge-code-implement") or by what it does
("implement", "open a PR").

- **Only when someone asks:** `forge-code-implement`, `forge-code-refactor`,
  `forge-git-commit`, `forge-git-pr`, `forge-test-qa`, `forge-test-ux`,
  `forge-test-usability`, and `forge-stability-promote`, which needs Docqet.
- `forge-stability-review`: review work against a level. Needs Docqet.
- `forge-conventions-standards`, then the language and stack skills installed,
  such as `forge-conventions-go` or `forge-conventions-typescript-react`:
  whenever you write or change code, APIs, schemas, CI, or UI.
- `forge-conventions-testing`, whenever you write or change tests, and
  `forge-conventions-observability`, for traces, logs, and metrics.
<!-- forge:end -->
