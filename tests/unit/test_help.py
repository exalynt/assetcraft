"""What `--help` says, and that every command the skills name is there."""
import re
from importlib import import_module
from pathlib import Path

import pytest
from typer.main import get_command

from assetcraft.cli import INSTALL, OWN


def said(command):
    """All the help of a command, its options and the commands in it."""
    yield command.help or ""
    for param in command.params:
        yield f"{param.name} {getattr(param, 'help', None) or ''}"
    for inner in getattr(command, "commands", {}).values():
        yield from said(inner)


@pytest.mark.parametrize("name", [*OWN, "root"])
def test_the_help_is_for_any_project_and_not_only_a_game(name):
    text = "\n".join(said(get_command(import_module(f"assetcraft.cli.{name}").app)))
    assert not re.findall(r".*\bgames?\b.*", text, re.I)


REPO = Path(__file__).resolve().parents[2]
NAMED = re.compile(r"^assetcraft ((?:(?:animate|effect|voice-profile|backdrop|ui|scene) )?[a-z-]+)", re.M)


def command_at(line):
    """The command that a line runs, or None when there's none."""
    first, *rest = line.split()
    found = get_command(import_module(f"assetcraft.cli.{first if first in OWN else 'root'}").app)
    for name in rest if first in OWN else [first, *rest]:
        found = getattr(found, "commands", {}).get(name)
    return found


def test_every_command_the_skills_name_is_there():
    named = {line for path in (REPO / "kit").glob("*/SKILL.md") for line in NAMED.findall(path.read_text())} - set(INSTALL)
    assert named and not [line for line in sorted(named) if not command_at(line)]
