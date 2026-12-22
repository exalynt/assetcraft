"""Give a finished picture's colors others, an outline, or a place on its frame's bottom edge. No GPU, and no color is mixed.

  assetcraft recolor robot.png --name robot/blue --map "#ff8022=#5a9de0,#d35f11=#4683c6"             these colors, each for another
  assetcraft recolor troll.png --name troll/stone --ramp "#131d29,#235066,#4690b0" --among "#c86428,#e08040"
                                                     those pixels in the colors of a ramp, the darkest first, by how light each one is
  assetcraft recolor robot.png --name robot/lined --outline "#222430" --seat                           a line around it, and down on the edge

The changes are made in that order: --map, --ramp, --outline and then --seat. A sheet stays a sheet, cut and timed as it was. What it makes is
a draft, which says what it was made from, so it's published and made again like the rest. For a picture that code draws, `draw.recolor`,
`draw.ramp`, `draw.outline` and `draw.seat` are the same.
"""
import argparse
from pathlib import Path
from typing import Annotated

import typer

from ..pictures import recolor
from ..shared.docs import HEX
from . import command


def changes(text):
    pairs = [p.strip().split("=") for p in text.split(",") if p.strip()]
    if not pairs or not all(len(p) == 2 and all(HEX.fullmatch(c) for c in p) for p in pairs):
        raise argparse.ArgumentTypeError(f"{text} isn't colors that change, such as #ff8022=#5a9de0,#d35f11=#4683c6")
    return [(a.lower(), b.lower()) for a, b in pairs]


def colors(text):
    found = [c.strip().lower() for c in text.split(",") if c.strip()]
    if not found or not all(HEX.fullmatch(c) for c in found):
        raise argparse.ArgumentTypeError(f"{text} isn't colors, such as #131d29,#235066,#4690b0")
    return found


def one_color(text):
    if not HEX.fullmatch(text.strip()):
        raise argparse.ArgumentTypeError(f"{text} isn't a color, such as #222430")
    return text.strip().lower()


app = command.app()


@app.command(help=command.text(__doc__))
def make(
    picture: Annotated[Path, typer.Argument(help="a finished picture or sheet, such as a draft or a published one's file", show_default=False)],
    name: Annotated[str, typer.Option("--name", help="<object>/<asset>, such as robot/blue")],
    map: Annotated[str | None, typer.Option("--map", parser=command.parser(changes), metavar="HEX=HEX,...",
                                            help="each color given another, exactly")] = None,
    ramp: Annotated[str | None, typer.Option("--ramp", parser=command.parser(colors), metavar="HEX,HEX,...",
                                             help="colors from dark to light, for the pixels by how light they are")] = None,
    among: Annotated[str | None, typer.Option("--among", parser=command.parser(colors), metavar="HEX,HEX,...",
                                              help="the colors that --ramp is for (default: all)")] = None,
    outline: Annotated[str | None, typer.Option("--outline", parser=command.parser(one_color), metavar="HEX",
                                                help="a line a pixel wide just outside it")] = None,
    corners: Annotated[bool, typer.Option("--corners", help="the outline goes round its corners diagonally too")] = False,
    seat: Annotated[bool, typer.Option("--seat", help="moved down until its lowest pixel is on the bottom edge")] = False,
    gap: Annotated[int, typer.Option("--gap", min=0, help="with --seat, rows to leave under it")] = 0,
):
    command.run(recolor.run, locals())


def main():
    command.start(app, "recolor")
