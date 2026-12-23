"""Opens every asset of a project on a canvas in the browser, to see whether they look and sound like one thing.

  assetcraft canvas          the project in this folder
  assetcraft canvas <path>   another one
  assetcraft canvas --scene rooftop-fight
                             open at a board with one of its scenes on it
  assetcraft canvas --state toad/croaking
                             the same with one of an object's states
  assetcraft canvas --show toad/croak
                             the same with an asset, or with anything else that `assetcraft link` takes

It has boards, as a browser has tabs, each with its own things on it, its own Undo and its own editor. A board starts empty. The sidebar has
the project's scenes, and its objects with their states and assets, to put beside each other. Any of them
branches out to what it's made of: a scene to its objects, an object to its states and assets, and a state to its pieces. The editor has an
animation's frames, with a state's effects and sounds under them, to change when, where and how loud each comes on.
Drafts and what's published can be shown apart, and the sidebar can list one collection, or group by them. New drafts are in the sidebar as
they're made, and beside the other versions of what's on the canvas. Review, at the top right, has all that's changed beside what the project has of it
now, to pick versions of and to publish. In the editor, it's only for that object or scene. Drafts can be thrown away too.
A scene can be played, and its objects dragged to where they should stand, which is written in its file at once.
It's only for this computer, and it runs until Ctrl+C, or `assetcraft canvas --stop`. When it isn't running, `assetcraft link` starts it in the
background, opened at the board it puts things on, and that one stops by itself an hour after nobody has it open. ASSETCRAFT_CANVAS=off has
nothing start it, as on a computer with no browser. The boards are kept in ~/.local/share/assetcraft/canvas, and nothing of
that goes in the project.
"""
from pathlib import Path
from typing import Annotated

import typer

from ..canvas.link import PORTS
from ..canvas.server import canvas as work
from . import command

app = command.app()


@app.command(help=command.text(__doc__))
def canvas(
    project: Annotated[Path | None, typer.Argument(help="a folder in the project's repository (default: this one)", show_default=False)] = None,
    scene: Annotated[str | None, typer.Option("--scene", metavar="ID", help="open at this scene", show_default=False)] = None,
    state: Annotated[str | None, typer.Option("--state", metavar="OBJECT/STATE", help="open at this state of an object", show_default=False)] = None,
    show: Annotated[str | None, typer.Option("--show", metavar="WHAT", show_default=False,
                                             help="open at this asset, version, object, state or scene, such as toad/croak")] = None,
    port: Annotated[int | None, typer.Option("--port", show_default=False,
                                             help=f"where to serve it (default: the one it had before, or from {PORTS[0]} the next that's free)")] = None,
    no_open: Annotated[bool, typer.Option("--no-open", help="only say the address, and leave the browser alone")] = False,
    stop: Annotated[bool, typer.Option("--stop", help="stop the project's canvas, whoever started it")] = False,
    by_itself: Annotated[bool, typer.Option("--by-itself", hidden=True, help="stop once nobody has had it open for an hour")] = False,
):
    command.run(work, locals())


def main():
    command.start(app, "canvas")
