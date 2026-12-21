"""What `--help` says."""
import re
from importlib import import_module

import pytest
from typer.main import get_command

from assetcraft.cli import OWN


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
