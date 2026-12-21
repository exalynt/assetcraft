# Getting started

Without a GPU, you can [explore the example](#explore-the-example-without-a-gpu) in a few minutes. To make your own art, you also need
[ComfyUI and its models](#set-up-comfyui).

## What you need

| | For |
| --- | --- |
| Claude Code, Codex, Cursor, Gemini CLI, GitHub Copilot CLI or Windsurf | Asking for assets. You can also run the commands yourself |
| Python 3.11 or newer, and [uv](https://docs.astral.sh/uv/) or pipx | assetcraft itself |
| Node.js 24 | Effects |
| [ComfyUI](https://www.comfy.org/download), about 67 GB of models, and a GPU | Making pictures, animations, sounds, voices and music |

assetcraft was developed on an NVIDIA RTX 5080 with 16 GB of memory, and animations use nearly all of it. Smaller GPUs are untested.
The GPU can be in [another computer](comfyui.md#on-another-computer).

Everything else works without a GPU: effects, damage, overlays, sequences, retiming and touching up animations, the canvas, scenes and
publishing.

## Install

```bash
uv tool install git+https://github.com/exalynt/assetcraft   # or: pipx install git+https://github.com/exalynt/assetcraft
assetcraft install                                         # for the agents it finds on this computer
assetcraft install --agent claude --agent codex            # or for the agents you name
```

This adds the `assetcraft` command, copies the skills to your home directory so that every project can use them, and downloads
[pixelfx](https://github.com/patch-gg/pixelfx) for the effects. [Agents](agents.md) lists exactly what goes where.

**On Windows with WSL**, install assetcraft in WSL and run your agent there too, since an agent on Windows can't see skills installed in
WSL. ComfyUI can stay on Windows. [ComfyUI](comfyui.md) explains how to connect the two.

## Explore the example without a GPU

[Robot Fight](../examples/robot-fight/README.md) is a small, complete project with art, sounds, states and a scene:

```bash
git clone https://github.com/exalynt/assetcraft
cd assetcraft/examples/robot-fight
assetcraft canvas --scene fight
```

It opens in your browser. Press play, then double-click the scene to open the editor.

You can make changes too. Ask your agent to "make Volt's kick a bit slower", or run it yourself:

```bash
assetcraft animate retime volt/heavy --speed 0.8     # makes a draft. The published version doesn't change
assetcraft clean volt/heavy --yes                    # delete the draft
```

## Set up ComfyUI

1. Install ComfyUI and start it.
2. Download the models. [ComfyUI and its models](comfyui.md#models) says where to get each one and where to put it.
3. If ComfyUI is on another computer, save its address: `assetcraft connect 192.168.1.50:8188`.
4. Run `assetcraft status` to see if anything is missing.

[Aseprite](aseprite.md) is optional. If you have it, you or your agent can use it to fix pixels by hand.

## Make your first asset

Open your agent in your project's repository, and ask:

> Draw a small blue robot, 64 pixels tall, for my game.

Look at the results, pick one, and continue from there:

> I like the second one. Make him jump.

Next, read [Working with your agent](workflow.md).

## Keep it up to date

| Command | Does |
| --- | --- |
| `assetcraft install` | Installs the skills and pixelfx. Run it again with `--agent` to add agents |
| `assetcraft update` | Upgrades assetcraft and its skills |
| `assetcraft remove` | Removes the skills. Your assets, saved voices and pixelfx stay |
| `assetcraft check` | Checks that the skills match the command. Exits 1 if they don't |
| `assetcraft agents` | Lists the supported agents and where their skills go |
| `assetcraft version` | Prints the version and commit. `--check` compares it with the latest |

All of these except `version` accept `--json`. If you used assetcraft before 0.3.0, see
[Moving from an older version](upgrading.md).

## Work on assetcraft itself

```bash
git clone https://github.com/exalynt/assetcraft
cd assetcraft
uv tool install --editable .
assetcraft install
```

Changes to the code take effect at once. The skills are copies, so run `assetcraft update` after you change one. Every command reminds
you until you do. [CLAUDE.md](../CLAUDE.md) explains how the code is organized and how to check a change.
