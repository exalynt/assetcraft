"""Puts things on a board of the canvas, for an agent to give the user the link to that board with whatever it shows them.

  assetcraft link troll/idle troll/roar --board "Troll idle options"
                                        both on that board, which is started when there's none
  assetcraft link troll/club            an asset, with all its versions beside each other, on a board named for it
  assetcraft link .assetcraft/drafts/troll/roar-s2.mp3
                                        only this version
  assetcraft link troll/clubbing        a state, to play with its sounds
  assetcraft link scene:pond-fight      a scene
  assetcraft link troll                 an object, open to all it has
  assetcraft link --review troll        the review of an object, a state or a scene. Without a name, it's of the whole project

What's on the user's own boards is never changed, but for one that's named. Another link with the same --board goes to the same board, and
an asset that's on it already shows its new versions there by itself. The board opens beside the user's others, which stay as they are.

When the canvas isn't running, this starts it in the background, opened in the user's browser at that board, and that one stops by itself an
hour after nobody has it open. ASSETCRAFT_CANVAS=off has it never start. A link only shows something: it publishes and changes nothing.
`assetcraft look` and each command that makes a version end with the link to the board that has what they're of.
"""
from typing import Annotated

import typer

from ..canvas.link import link as work
from . import command

app = command.app()


@app.command(help=command.text(__doc__), no_args_is_help=False)
def link(
    what: Annotated[list[str] | None, typer.Argument(help="such as toad/croak, toad, scene:pond or a version's file (default: the canvas as it is)",
                                                     show_default=False)] = None,
    board: Annotated[str | None, typer.Option("--board", metavar="NAME", show_default=False,
                                              help="the board to put it on, started when there's none (default: one named for what's on it)")] = None,
    review: Annotated[bool, typer.Option("--review", help="to the review of it, where the user picks versions and publishes them")] = False,
):
    command.run(work, locals())


def main():
    command.start(app, "link")
