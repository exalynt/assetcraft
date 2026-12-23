"""A link that goes right to something on the canvas, for an agent to give the user with whatever it shows them. With several, the first line is
one link to all of them, beside each other.

  assetcraft link troll/club            an asset, with all its versions beside each other
  assetcraft link .assetcraft/drafts/troll/roar-s2.mp3
                                        only this version
  assetcraft link troll/clubbing        a state, to play with its sounds
  assetcraft link scene:pond-fight      a scene
  assetcraft link troll                 an object, open to all it has
  assetcraft link troll/club troll/roar one link to both, and a link to each
  assetcraft link --review troll        the review of an object, a state or a scene. Without a name, it's of the whole project

When the canvas isn't running, this starts it in the background, opened in the user's browser at what it's of, and that one stops by itself an
hour after nobody has it open. ASSETCRAFT_CANVAS=off has it never start. A link only shows something: it publishes and changes nothing.
`assetcraft look` ends with the link to what it's of, and so does each command that makes a version, so this is for the rest, and for several.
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
    review: Annotated[bool, typer.Option("--review", help="to the review of it, where the user picks versions and publishes them")] = False,
):
    command.run(work, locals())


def main():
    command.start(app, "link")
