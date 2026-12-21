# Agents and what assetcraft writes

assetcraft's skills are for you, not for one project, so they go in your home
directory, where each agent reads its own skills for every repository you open.
Agents read different folders, so assetcraft installs to **targets**, one for
each folder, and `--agent` names the agents you use.

A first install with no `--agent` installs for the agents it finds here, by
their folders in your home directory, and says which. With none of them, it
installs the `agents` target. On an existing install, `install --agent` adds
targets. `assetcraft agents` lists every name.

| Target     | `--agent` names                              | Skills                                     |
| ---------- | -------------------------------------------- | ------------------------------------------ |
| `agents`   | `codex`, `cursor`, `gemini`, `copilot`, `agents` | `~/.agents/skills/<name>/`             |
| `claude`   | `claude`                                     | `~/.claude/skills/<name>/`, or under `CLAUDE_CONFIG_DIR` |
| `windsurf` | `windsurf`                                   | `~/.codeium/windsurf/skills/<name>/`       |

## What assetcraft writes

| Written                                     | What for                                                                 |
| ------------------------------------------- | ------------------------------------------------------------------------ |
| `<target>/assetcraft-<name>/`               | A copy of each skill, the same as the one in the command                 |
| `~/.local/share/assetcraft/install.json`    | The lock: the version that wrote it, each target's folder and its skills |
| `~/.local/share/assetcraft/pixelfx/`        | pixelfx, at the commit assetcraft uses, with its patch                   |

pixelfx is assetcraft's own copy, so a new version of assetcraft can replace it.
It only does that if nothing in it was changed. To use another copy, which is then
never changed, set `PIXELFX_DIR` to its folder. An older assetcraft had it in
`~/pixelfx`. That one isn't used anymore, and isn't deleted either, since something
else of yours may use it.

Nothing goes in your projects. What the skills make there is in `.assetcraft/`, as
[format.md](format.md) says.

assetcraft changes only its own: the skill folders it installed, which it makes
match the command exactly, and its lock. If a folder with one of its names is
already in a target and assetcraft didn't put it there, it stops and changes
nothing. Links that an assetcraft from before made to a clone are replaced by
copies, and links to skills it no longer has are taken away.

The skills are copies, so they can be older than the command. Every
`assetcraft` command checks, and says to run `assetcraft update --skills-only`
when they don't match. `assetcraft status` says so too, and `assetcraft check`
exits 1.

## Supported agents

Last checked against each agent's docs on 2026-12-19. These change often.
`assetcraft agents` prints the same list from the code.

| Agent                    | `--agent`  | Reads its own skills from                      | Target     | Note                                                         |
| ------------------------ | ---------- | ---------------------------------------------- | ---------- | ------------------------------------------------------------ |
| Claude Code              | `claude`   | `~/.claude/skills/`                            | `claude`   |                                                              |
| Codex                    | `codex`    | `~/.agents/skills/`                            | `agents`   |                                                              |
| Cursor                   | `cursor`   | `~/.cursor/skills/`, `~/.agents/skills/`       | `agents`   | Also reads `~/.claude/skills/`                                |
| Gemini CLI               | `gemini`   | `~/.gemini/skills/`, or `~/.agents/skills/`    | `agents`   |                                                              |
| GitHub Copilot CLI       | `copilot`  | `~/.copilot/skills/`, `~/.agents/skills/`      | `agents`   | Can also read `~/.claude/skills/`                             |
| Windsurf                 | `windsurf` | `~/.codeium/windsurf/skills/`                  | `windsurf` |                                                              |
| Any agent that reads `~/.agents/skills/` | `agents` | `~/.agents/skills/`              | `agents`   |                                                              |

## What an agent needs

- **A shell**, to run `assetcraft`, which has to be on its `PATH`.
- **To look at pictures.** The skills read the frames and sprites they make
  before they show you anything. An agent that can't see images can still run
  the commands, but it can't tell a bad frame from a good one, so you look.
- **Skills.** assetcraft writes no instructions file, since everything is in
  the skills. An agent that doesn't load skills from a folder in your home
  directory, such as Aider, isn't supported.

## Known gaps

- **Some skills can be listed twice.** Cursor, and Copilot in some versions, read
  `~/.claude/skills/` as well as `~/.agents/skills/`, so with both targets
  installed, they can show each skill twice. They're the same, so it does no
  harm. Cursor can turn off reading Claude's folders in its settings.
- **Asking for a skill by name differs.** Claude Code and Copilot CLI have
  `/assetcraft-recommend`. In the others, say "use assetcraft-recommend".
- **WSL and Windows have different home directories.** An agent on Windows
  doesn't read the skills installed in WSL. Install assetcraft in WSL, as
  [Getting started](getting-started.md#install) says, and run the agent there too.
