# Getting started

There are two ways in. Without a GPU, you can [look around the example](#look-around-first-with-no-gpu) in a few minutes.
To make art of your own, you also need [ComfyUI and its models](#set-up-comfyui).

## What you need

| | For |
| --- | --- |
| A coding agent that loads skills: Claude Code, Codex, Cursor, Gemini CLI, GitHub Copilot CLI or Windsurf | Asking for things. You can run the commands yourself too |
| Python 3.11 or newer, and [uv](https://docs.astral.sh/uv/) or pipx | assetcraft itself |
| Node.js 24 | Effects |
| [ComfyUI](https://www.comfy.org/download), about 67 GB of models, and a GPU to run them | Making pictures, animations, sounds, voices and music |

assetcraft was set up and tried on an NVIDIA RTX 5080 with 16 GB, and animations need nearly all of that. Less hasn't been
tried. The GPU can be in [another computer of yours](comfyui.md#on-another-computer).

Everything else works without a GPU: effects, damage, overlays, sequences, timing and touching up an animation, the canvas,
scenes and publishing.

## Install

```bash
uv tool install git+https://github.com/exalynt/assetcraft   # or: pipx install git+https://github.com/exalynt/assetcraft
assetcraft install                                         # for the agents used here
assetcraft install --agent claude --agent codex            # or for the agents you name
```

That puts the command on your `PATH`, and a copy of each skill where your agents read them, in your home directory, so
every project has them. It also gets a fixed copy of [pixelfx](https://github.com/patch-gg/pixelfx), for the effects.
[Agents](agents.md) has each agent, and exactly what's written where.

**On Windows with WSL**, install assetcraft in WSL and run your agent there too. An agent on Windows doesn't see skills
that are installed in WSL. ComfyUI can stay on Windows: [ComfyUI](comfyui.md) says how the two reach each other.

## Look around first, with no GPU

[The robot fight](../examples/robot-fight/README.md) is a whole small project, with its art, sounds, states and a scene:

```bash
git clone https://github.com/exalynt/assetcraft
cd assetcraft/examples/robot-fight
assetcraft canvas --scene fight
```

It opens in your browser. Press play, then double-click the scene to open the editor.

You can change things there too. Ask your agent "make Volt's kick a bit slower", or run it yourself:

```bash
assetcraft animate retime volt/heavy --speed 0.8     # a draft. What's published stays as it is
assetcraft clean volt/heavy --yes                    # throw the draft away again
```

## Set up ComfyUI

1. Install ComfyUI and start it. [ComfyUI](comfyui.md) lists each model, where to get it, where it goes, and its license.
2. If it's on another computer, say where: `assetcraft connect 192.168.1.50:8188`.
3. Check it. This says what's there and what's missing:

```bash
assetcraft status
```

[Aseprite](aseprite.md) is optional. If you have it, animations are touched up in it, by you or by your agent.

## Make your first asset

Open your agent in your project's repository, and ask:

> Draw a small blue robot, 64 pixels tall, for my game.

Look at what it made, pick one, and go on from there:

> I like the second one. Make him jump.

[Working with your agent](workflow.md) is the next page to read.

## Keep it up to date

| Command | Does |
| --- | --- |
| `assetcraft install` | Copies the skills, and gets pixelfx. Run it again to add agents with `--agent` |
| `assetcraft update` | Upgrades assetcraft, then copies its skills again for every agent |
| `assetcraft remove` | Takes the skills away. What you made, saved voices and pixelfx stay |
| `assetcraft check` | Says whether the skills match the command, and exits 1 when they don't |
| `assetcraft agents` | The agents it knows, and where their skills go |
| `assetcraft version` | The version, with its commit. `--check` compares it with the latest |

Each takes `--json`, but `version`. If you used assetcraft before 0.3.0, see [Moving from an older version](upgrading.md).

## Work on assetcraft itself

```bash
git clone https://github.com/exalynt/assetcraft
cd assetcraft
uv tool install --editable .
assetcraft install
```

The code runs from the clone, so a change to it is live at once. The skills are copies, so after changing one, run
`assetcraft update`, which every command reminds you of until you do. [CLAUDE.md](../CLAUDE.md) says how the code is put
together and how to check a change.
