"""The folders in your home directory that agents read skills from."""
import os
from dataclasses import dataclass
from pathlib import Path

from .report import fail


@dataclass(frozen=True)
class Agent:
    name: str
    label: str
    note: str = ""
    twice: bool = False  # it reads ~/.claude/skills too


@dataclass(frozen=True)
class Target:
    """A folder in your home directory that agents read skills from."""
    name: str
    where: str  # how the docs write it
    agents: tuple
    signs: tuple  # folders in your home directory that say one of its agents is used here

    def skills(self):
        if self.name == "claude":
            return claude_home() / "skills"
        return Path.home() / Path(self.where.removeprefix("~/"))

    def found(self):
        return any((claude_home() if s == "$CLAUDE" else Path.home() / s).exists() for s in self.signs)


def claude_home():
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")


# Last checked against each agent's docs on 2026-12-19. A new agent that reads one of these folders is a row here; one
# that reads somewhere else is a new target.
TARGETS = (
    Target("agents", "~/.agents/skills", (
        Agent("codex", "Codex"),
        Agent("cursor", "Cursor", "It reads ~/.claude/skills too.", twice=True),
        Agent("gemini", "Gemini CLI", "It reads ~/.agents/skills as another name for ~/.gemini/skills."),
        Agent("copilot", "GitHub Copilot CLI", "It reads ~/.claude/skills too.", twice=True),
        Agent("agents", "Any agent that reads ~/.agents/skills"),
    ), (".agents", ".codex", ".cursor", ".gemini", ".copilot")),
    Target("claude", "~/.claude/skills", (Agent("claude", "Claude Code", "CLAUDE_CONFIG_DIR moves it."),), ("$CLAUDE",)),
    Target("windsurf", "~/.codeium/windsurf/skills", (Agent("windsurf", "Windsurf"),), (".codeium/windsurf",)),
)


def target(name):
    return next(t for t in TARGETS if t.name == name)


def targets_for(agents):
    names = set()
    for a in agents:
        t = next((t for t in TARGETS if any(x.name == a for x in t.agents)), None)
        if not t:
            fail(f"There's no agent called {a}. assetcraft knows " + ", ".join(x.name for t in TARGETS for x in t.agents) + " (see: assetcraft agents)")
        names.add(t.name)
    return names


def ordered(names):
    return [t.name for t in TARGETS if t.name in names]
