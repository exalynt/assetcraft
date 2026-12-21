"""Opens every asset of a project on a canvas in the browser, to see whether they look and sound like one thing.

  assetcraft canvas          the project in this folder
  assetcraft canvas <path>   another one
  assetcraft canvas --scene rooftop-fight
                             open at one of its scenes
  assetcraft canvas --state toad/croaking
                             open at one of an object's states

It has the project's assets, its objects in each of their states, and its scenes. Put them beside each other, see an animation's sprite sheet, and
play sounds. What's being worked on and what's published can be shown apart, and the assets sorted by collection, by any kind of group, by object
or by type. New versions appear as they're made. A version can be published
there, and drafts thrown away. A scene can be played, and its objects dragged to where they should stand, which Save writes in its file.
It's only for this computer, and it runs until Ctrl+C. Where you put things on the canvas is kept in ~/.local/share/assetcraft/canvas,
and nothing of that goes in the project.
"""
from pathlib import Path
from typing import Annotated

import typer

from ..canvas.server import PORT
from ..canvas.server import canvas as work
from . import command

app = command.app()


@app.command(help=command.text(__doc__))
def canvas(
    project: Annotated[Path | None, typer.Argument(help="a folder in the project's repository (default: this one)", show_default=False)] = None,
    scene: Annotated[str | None, typer.Option("--scene", metavar="ID", help="open at this scene", show_default=False)] = None,
    state: Annotated[str | None, typer.Option("--state", metavar="OBJECT/STATE", help="open at this state of an object", show_default=False)] = None,
    port: Annotated[int | None, typer.Option("--port", help=f"where to serve it (default: {PORT}, or the next that's free)", show_default=False)] = None,
    no_open: Annotated[bool, typer.Option("--no-open", help="only say the address, and leave the browser alone")] = False,
):
    command.run(work, locals())


def main():
    command.start(app, "canvas")
