"""Put sprites, animations, effects and loose parts on one timeline, and make one animation and its sheet of them.

A sequence is a YAML file that says what's in it, from back to front, and when. The assetcraft-pixel-animation skill has an example.
It knows nothing about what the sequence is for. Pixels are never scaled, and colors never mixed, at whatever angle something turns.
"""
from pathlib import Path
from typing import Annotated

import typer

from ..animation.sequence import make_all
from . import command

app = command.app()


@app.command(help=command.text(__doc__))
def sequence(
    sequence: Annotated[list[Path], typer.Argument(help="the sequence's YAML file. The pictures it names are found from its folder. "
                                              "Or a published one's name, such as robot/smash, which puts its file back to change", show_default=False)],
    out: Annotated[Path | None, typer.Option("-o", "--out", help="another folder (default: <repo>/.assetcraft/drafts/<object>)")] = None,
    replace: Annotated[bool, typer.Option("--replace",
                                               help="with -o, also over files that aren't from here, or were changed since, and git doesn't have")] = False,
):
    command.run(make_all, locals())


def main():
    command.start(app, "sequence")
