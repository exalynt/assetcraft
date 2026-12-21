# Agents

assetcraft installs its skills in your home directory, so your agents can use them in every project. Agents read different folders, so
assetcraft copies the skills to one or more **targets**:

| Target | `--agent` names | Skills go in |
| --- | --- | --- |
| `agents` | `codex`, `cursor`, `gemini`, `copilot`, `agents` | `~/.agents/skills/<name>/` |
| `claude` | `claude` | `~/.claude/skills/<name>/`, or under `CLAUDE_CONFIG_DIR` |
| `windsurf` | `windsurf` | `~/.codeium/windsurf/skills/<name>/` |

The first `assetcraft install` looks for agents' folders in your home directory and installs for the agents it finds. If it finds none, it
uses the `agents` target. Run `assetcraft install --agent <name>` to add more later. `assetcraft agents` lists every name.

## Supported agents

Last checked against each agent's docs on 2026-12-19. These change often.

| Agent | `--agent` | Reads skills from | Target | Note |
| --- | --- | --- | --- | --- |
| Claude Code | `claude` | `~/.claude/skills/` | `claude` | |
| Codex | `codex` | `~/.agents/skills/` | `agents` | |
| Cursor | `cursor` | `~/.cursor/skills/`, `~/.agents/skills/` | `agents` | Also reads `~/.claude/skills/` |
| Gemini CLI | `gemini` | `~/.gemini/skills/` or `~/.agents/skills/` | `agents` | |
| GitHub Copilot CLI | `copilot` | `~/.copilot/skills/`, `~/.agents/skills/` | `agents` | Can also read `~/.claude/skills/` |
| Windsurf | `windsurf` | `~/.codeium/windsurf/skills/` | `windsurf` | |
| Any other agent that reads `~/.agents/skills/` | `agents` | `~/.agents/skills/` | `agents` | |

An agent needs:

- **A shell**, with `assetcraft` on its `PATH`.
- **Skills**, loaded from a folder in your home directory. assetcraft doesn't write an instructions file, so agents without skills, such
  as Aider, aren't supported.
- **To see images.** The skills check frames and sprites before they show you anything. An agent that can't see images can still run the
  commands, but you have to check the results yourself.

## What assetcraft installs

| Path | What it is |
| --- | --- |
| `<target>/assetcraft-<name>/` | A copy of each skill |
| `~/.local/share/assetcraft/install.json` | A record of the version, the target folders and the installed skills |
| `~/.local/share/assetcraft/pixelfx/` | pixelfx, at a fixed commit, with assetcraft's patch |

Installing doesn't change your projects. Assets go in a project's `.assetcraft/` folder, as [the file format](format.md) describes.

**Your own files are safe.** assetcraft only changes the skill folders it installed. If a folder with the same name is already there and
assetcraft didn't create it, the install stops without changing anything. Links to a clone, from older versions of assetcraft, are
replaced with copies or removed.

**Skills can become outdated**, since they're copies. Every command tells you if they don't match, and `assetcraft update --skills-only`
fixes it. In a script, use `assetcraft check`, which exits 1 if they don't match.

**pixelfx is replaced when assetcraft needs a newer commit**, but only if you haven't changed anything in it. To use your own copy, set
`PIXELFX_DIR` to its folder, and assetcraft never changes it. Old versions of assetcraft kept pixelfx in `~/pixelfx`. That copy is no
longer used, and you can delete it if nothing else needs it.

## Known issues

- **Skills can appear twice.** Cursor and some versions of Copilot read both `~/.claude/skills/` and `~/.agents/skills/`. The copies are
  identical, so this is harmless. Cursor has a setting to ignore Claude's folders.
- **Not every agent has slash commands.** Claude Code and Copilot CLI have `/assetcraft-recommend`. In others, say "use
  assetcraft-recommend".
- **Windows and WSL have separate home directories.** An agent on Windows can't read skills installed in WSL. Install assetcraft in WSL
  and run your agent there too.
