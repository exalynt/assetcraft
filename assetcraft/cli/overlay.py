"""Put your own art on a character, so it moves with all of its animations, or on a still picture. No GPU.

  --paint     flat on the body, such as clothes, dirt, a badge or damage: draw it over start.png
  --attach    something that sits on one spot and can stick out, such as a hat, a flag or a backpack
  --point     no art, only where one spot is in every frame, for your code to put something of its own there

Every pixel of the body is followed through each animation, and the art goes along. <repo>/.assetcraft/drafts/<character>/ gets
<move>-<overlay>-sheet.webp, a layer with the same frames as the animation's own sheet, for your code to draw on top,
and <move>-<overlay>.webp, to see it moving. The animations themselves don't change.

With --on, it goes on a still picture instead, or on a sheet of damage, at the same place in each frame: `assetcraft overlay ship/flag --on hull
--attach flag.png --at 40,12` makes hull-flag-sheet.webp. The picture can be of any size, and --at and --point can be anywhere in it.
"""
from typing import Annotated

import typer

from ..animation.overlays import overlay_all
from . import command

app = command.app()
AGAIN = "It remembers each overlay. After an animation or a picture changes, `assetcraft overlay <character>` makes them all again."


@app.command(help=command.text(__doc__), epilog=command.text(AGAIN))
def overlay(
    what: Annotated[str, typer.Argument(help="<character>/<overlay>, such as wrecker/hat. Only the character gives its start.png, "
                                             "and makes all its overlays again", show_default=False)],
    paint: Annotated[list[str] | None, typer.Option("--paint", metavar="PNG", help="art of start.png's size, drawn on a copy of it or on an "
                                                                                     "empty one. Several are versions of it")] = None,
    attach: Annotated[list[str] | None, typer.Option("--attach", metavar="PNG", help="an item, as small as it is or drawn in place over "
                                                                                       "start.png. Several are versions of it")] = None,
    point: Annotated[str | None, typer.Option("--point", metavar="X,Y", help="a spot of start.png")] = None,
    at: Annotated[str | None, typer.Option("--at", metavar="X,Y", help="the spot of start.png the item sits on")] = None,
    grip: Annotated[str | None, typer.Option("--grip", metavar="X,Y", help="the pixel of the item that goes on that spot "
                                                                              "(default: the middle of its bottom, or where it was drawn)")] = None,
    behind: Annotated[bool | None, typer.Option("--behind/--no-behind", help="the item is behind the character")] = None,
    upright: Annotated[bool | None, typer.Option("--upright/--no-upright", help="the item moves with the spot but doesn't turn")] = None,
    on: Annotated[str | None, typer.Option("--on", metavar="ASSET", help="the still picture of the same object that it goes on, such as hull. "
                                                                            "Without an overlay's name, it only gives that one's start picture")] = None,
    remove: Annotated[bool, typer.Option("--remove", help="forget this overlay, and delete what it made")] = False,
):
    if sum(x is not None for x in (paint, attach, point)) > 1:
        command.wrong("--paint, --attach and --point go one at a time.")
    command.run(overlay_all, locals())


def main():
    command.start(app, "overlay", ["--paint", "--attach"])
