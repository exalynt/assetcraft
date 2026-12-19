# Working on assetcraft

The skills in `assetcraft/skills/` tell an agent when and how to make game assets. They run
the `assetcraft` command, whose code is in `assetcraft/`, and they're in the package with it:

- `cli.py` sends `animate`, `effect`, `parts`, `overlay`, `scene`, `backdrop`, `ui`, `loop`, `level`, `accept`, `reopen` and `clean` to their own modules,
  `install`, `update`, `remove`, `check`, `agents` and `version` to `install.py`, and everything
  else to `assets.py`. Before anything else, it says when the skills installed are from another version.
- `command.py` is what every command is made with. Each module reads its line with a Typer app, and
  hands what it read to the function that does the work, as attributes by the names they've always
  had, such as `a.name`. So a new option is a parameter of the Typer command, with the name the work
  reads, and nothing else changes. `install.py` keeps argparse, since it uses only the standard library.
- `assets.py` has the pictures, sounds, voices and music, the ComfyUI API, the
  palette code, the standard sizes, and where files go. The others use it.
- `animate.py` is Wan. Read `docs/animation.md` before changing it.
- `effect.py` runs pixelfx, with `on_sprite.mjs` for an effect on a sprite, and
  `parts.py` moves the parts of one picture, or takes them off it.
- `overlay.py` follows the body through an animation, so any art can go along. It
  has no art of its own, and knows nothing about what it's for.
- `scene.py` puts sprites, animations, effects and loose parts on one timeline. It
  places, throws and plays them, and knows nothing about what a scene is for. Keep
  it to that: a movement belongs in `animate.py`, and a look in an effect.
- `backdrop.py` makes a large picture repeat sideways, and shows layers going by.
- `ui.py` makes a button's states, what stretches, and a shine, all from one finished drawing.
- `loop.py` joins a sound's end to its start. `flac.mjs` reads the samples, since ComfyUI gives
  nothing else without loss, and WSL has no ffmpeg. It checks them against the file's own checksum.
- `level.py` measures how loud a sound is, and sets it. It knows nothing about what a sound is for: how
  loud each one should be is the game's to say, so add no levels for kinds of sound, and no mixing.
- `accept.py` puts an approved asset in the game and what it's made from in the game's
  `.assetcraft/sources/`, and `reopen` brings it back from there. It tells what a file
  in `.assets/` is by `prompts.jsonl`, so whatever makes a file there logs it, with
  `log` or `log_made`. A new kind of asset, or a new setting that something is made
  from, has to survive accept, clean, reopen and accept without the game's file changing.
- `clean.py` deletes what's left of a finished thing, here and in ComfyUI. It knows
  ComfyUI's files by the names `upload_hashed` and `audio_out` give them, and by
  `JOB`, so change those together.
- `install.py` copies the skills to each agent's folder in the user's home directory, from its
  `TARGETS`, and keeps a lock of what it copied. It works like forge's installer, but for the
  user, not for a repository. A new agent that reads one of its folders is a row there, and one
  that reads somewhere else is a new target, in `docs/agents.md` too. It uses only Python's
  standard library, so that `assetcraft install` works even when the rest has broken.

`assetcraft/skills/assetcraft-recommend` has no code. It says what to make, and the other skills
say how, so a new skill or command, or a new limit, goes in its tables too.

It also says what a collection is, the game's `.assetcraft/collections/<name>.md`. Each
skill that makes something reads that first, and names the lines it uses, so a new line
in it goes in those skills too. No code reads it.

## Rules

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
- Everything runs on the user's own PC, in ComfyUI and pixelfx. Never add or
  suggest a paid or cloud service.
- Skills are for any game, so nothing about one project goes in them.
- A skill's name starts with `assetcraft-`, in its folder and its `name:`.
- Keep to the standard sizes, in `SIZES` and `SCENES` in `assets.py`. Only what `ui.py` makes is any size.
- Every sound, spoken line and piece of music is made at `LEVEL` in `assets.py`, so they're all equally loud.
- Everything made goes to `.assets/<thing>/` through `out_dir` or
  `asset_folder`. Nothing made is committed here.
- What's kept in `.assetcraft/` is committed in the games, for good. Keep it small, and
  never write a path or anything else of this computer in it.
- `clean` deletes nothing without `--yes`, and only what assetcraft made. Saved
  voices always stay.
- A new model needs a license that allows commercial use, and its source and
  license in `docs/comfyui.md`. Ask before a large download.
- pixelfx stays at the commit in `install.py`, with `assetcraft/patches/`. Read what changed before moving it.

## Checking a change

```bash
pipx run ruff==0.17.8 check .
```

CI also installs it and makes an effect. Nothing in CI has a GPU, so for a change
to a picture, animation or sound, make one for real in a scratch repository, one
job at a time, and look at what comes out.
