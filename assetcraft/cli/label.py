"""Calls a version of an asset by what makes it different, so that you and whoever you're choosing with can say which one is meant.

  assetcraft label .assetcraft/drafts/troll/idle-s2.png "big ears"     that version, by its file
  assetcraft label "troll/idle@B" "big ears"                          or by what it's called now

Each version is called a letter when it's made, A, B, C and so on, and keeps it while the others come and go. Call it something else once
you've looked at it. Then `publish`, `clean`, `link` and `look` take it as <object>/<asset>@<label>, and the canvas and `show` say it.

A label is a few words, without / or @, and two versions of the same asset are never called the same. It's kept with the drafts, on this
computer, and goes with them. Git never has it: what's published is only the asset.
"""
from typing import Annotated

import typer

from ..game.made import relabel
from ..shared.files import repo
from . import command

app = command.app()


@app.command(help=command.text(__doc__))
def label(
    version: Annotated[str, typer.Argument(help="a file in .assetcraft/drafts/, or <object>/<asset>@<label>", show_default=False)],
    to: Annotated[str, typer.Argument(help="what it's called from now on, such as \"big ears\"", show_default=False)],
):
    relabel(repo(), version, to)


def main():
    command.start(app, "label")
