"""Backgrounds in layers that scroll past at different speeds, and start over without a seam.

  assetcraft backdrop repeat .assetcraft/drafts/swamp/hills-s2.png      hills-s2-repeat.png, whose right edge runs on into its left. The cut is in its middle
  assetcraft backdrop scroll sky.png:0.1 hills.png:0.4 reeds.png:1 --name swamp/parallax     watch finished layers go by, the farthest first

`repeat` takes the large picture, before pixelate. Draw it a fifth wider than it has to be, such as 2304x1088 for 1920x1088: it keeps the stretch
whose two ends are most alike, and cuts along the line between them that shows the least.
"""
from pathlib import Path
from typing import Annotated

import typer

from ..pictures import backdrop
from . import command

app = command.app(__doc__)


@app.command("repeat", help="make a large picture's right edge run on into its left")
def repeat(
    input: Annotated[list[Path], typer.Argument(show_default=False)],
    output: Annotated[Path | None, typer.Option("-o", "--output", help="default: the input's name with -repeat, beside it")] = None,
):
    if len(input) > 1 and output:
        command.wrong("-o is for one picture.")
    command.run(backdrop.repeat, locals())


@app.command("scroll", help="watch finished layers go by")
def scroll(
    layers: Annotated[list[str], typer.Argument(metavar="LAYER:SPEED[:DOWN]", show_default=False,
                                                help="from far to near, such as hills.png:0.4. 1 moves with the "
                                                     "ground. DOWN is how many pixels lower it stands")],
    name: Annotated[str, typer.Option("--name", help="<object>/<asset>, such as swamp/parallax")],
    out: Annotated[str | None, typer.Option("-o", "--out", help="another folder (default: <repo>/.assetcraft/drafts/<object>)")] = None,
    seconds: Annotated[float, typer.Option("--seconds")] = 6,
    fps: Annotated[int, typer.Option("--fps")] = 15,
    step: Annotated[int, typer.Option("--step", help="pixels that speed 1 moves in each frame")] = 8,
):
    command.run(backdrop.scroll, locals())


def main():
    command.start(app, "backdrop")
